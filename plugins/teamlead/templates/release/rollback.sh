#!/usr/bin/env bash
# Roll back to the last release that WORKED.
#
# Usage: rollback.sh [RELEASE_NAME_OR_PATH]
#   no argument: the nearest release older than the current one that is not
#   marked .deploy-failed (rollback_default_target in lib_releases.sh).
#
# Why "last worked" and not "second from the top": after an automatic rollback
# the second release from the top was the current one, and the script refused
# with "already current". Failed releases are marked and never become a target,
# not even by explicit argument (to retry one anyway: rm <dir>/.deploy-failed).
#
# Deliberately does NOT take or read the release lock. Rollback is the
# emergency path: the lock may be held by a crashed session, or its repository
# may be unreachable, and an emergency must not wait for either. (It also
# means a rollback can race a running deploy; do not roll back mid-deploy
# unless the deploy is the problem.)
#
# "Rollback complete" is printed only after the live check passes, and the exit
# code is 0 only then.
set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
# shellcheck source=lib_releases.sh
. "$SCRIPT_DIR/lib_releases.sh"
load_release_conf
require_conf APP_DIR RELEASES_DIR CURRENT_LINK RESTART_CMD

LIVE_CHECK_CMD=${LIVE_CHECK_CMD:-bash $(printf '%q' "$SCRIPT_DIR/check_service_live.sh")}
[ -d "$RELEASES_DIR" ] || die "no releases directory: $RELEASES_DIR"

root=$(resolve_dir "$RELEASES_DIR")
cur=""
if [ -e "$CURRENT_LINK" ]; then cur=$(resolve_dir "$CURRENT_LINK") || cur=""; fi

echo "Releases (newest first):"
while IFS= read -r p; do
    [ -n "$p" ] || continue
    mark=""
    [ ! -e "$p/.deploy-failed" ] || mark=" [FAILED]"
    [ "$(resolve_dir "$p")" != "$cur" ] || mark="$mark  <-- CURRENT"
    echo "  ${p##*/}$mark"
done < <(releases_newest_first "$RELEASES_DIR")

if [ -n "${1:-}" ]; then
    arg=${1%/}
    case "$arg" in
        /*) TARGET=$arg ;;
        */*) die "pass a release name or an absolute path, not \"$arg\"" ;;
        *)  TARGET="$RELEASES_DIR/$arg" ;;
    esac
else
    TARGET=$(rollback_default_target "$RELEASES_DIR" "$CURRENT_LINK")
    [ -n "$TARGET" ] || die "nowhere to roll back to: no older release without .deploy-failed"
fi

[ -d "$TARGET" ] || die "no such release: $TARGET"
real=$(resolve_dir "$TARGET")
# The resolved parent must be the releases directory: closes "..", links that
# point outside, and any other spelling of the argument.
[ "$(dirname "$real")" = "$root" ] || die "target is outside the releases directory: $real"
if [ -e "$TARGET/.deploy-failed" ]; then
    die "$TARGET is marked .deploy-failed and will not be a rollback target. To use it anyway: rm \"$TARGET/.deploy-failed\""
fi
[ "$real" != "$cur" ] || die "$TARGET is already the current release"

echo "Rolling back to $real"
switch_link "$real" "$CURRENT_LINK" || die "could not switch $CURRENT_LINK"
run_in "$APP_DIR" "$real" "$RESTART_CMD" || rel_log "restart reported an error"
if ! run_in "$APP_DIR" "$real" "$LIVE_CHECK_CMD"; then
    die "ROLLBACK DID NOT COME UP: $real is linked but failed the live check. Next step: the service logs."
fi
echo "Rollback complete: $real is live."
