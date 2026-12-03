#!/usr/bin/env bash
# Roll back to the last release that WORKED.
#
# Usage: rollback.sh [RELEASE_NAME_OR_PATH]
#   no argument: the nearest release older than the current one that is not
#   marked .deploy-failed and holds the rollback floor (rollback_default_target
#   in lib_releases.sh).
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
# Rollback floor (lib_releases.sh): a release that lacks a capability listed in
# <releases_dir>/.required_caps is "below the floor". It is marked [BELOW FLOOR]
# in the list, skipped by the default target and refused as a named target,
# before the link is touched. Reason: it does not know a product already on sale
# or data already written in a newer format. Emergency bypass, exactly
#   ROLLBACK_BELOW_FLOOR=1 bash rollback.sh [RELEASE]
# prints a loud line. Needs no database or network.
#
# "Rollback complete" is printed only after the live check passes, and the exit
# code is 0 only then.
#
# Arguments are checked before the config is read or anything is touched:
# -h/--help prints the usage (exit 0); an option, or more than one argument, is
# refused with exit 2 ("NAME --dry-run" must not turn into a real rollback).
set -euo pipefail

usage() { echo "usage: rollback.sh [RELEASE_NAME_OR_PATH]   (no argument: the nearest older release that worked and holds the rollback floor; config: release.conf next to this script, or \$RELEASE_CONF)"; }
for a in "$@"; do
    case "$a" in -h|--help) usage; exit 0 ;; esac
done
case "${1:-}" in
    -*) usage >&2; echo "rollback.sh: unknown option \"$1\"; nothing was done" >&2; exit 2 ;;
esac
if [ $# -gt 1 ]; then
    usage >&2; echo "rollback.sh: too many arguments; nothing was done" >&2; exit 2
fi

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
    release_has_required_caps "$p" || mark="$mark [BELOW FLOOR]"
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
    if [ -z "$TARGET" ] && [ "${ROLLBACK_BELOW_FLOOR:-}" != "1" ]; then
        # Empty not only when nothing older exists but also when EVERY older release
        # is below the floor: say so, instead of sending the operator looking for
        # missing releases.
        below=$(ROLLBACK_BELOW_FLOOR=1 rollback_default_target "$RELEASES_DIR" "$CURRENT_LINK") || below=""
        if [ -n "$below" ]; then
            die "nowhere to roll back to: every older release is below the rollback floor; the nearest, ${below##*/}, lacks: $(release_missing_caps_csv "$below"). Withdraw the product from the external catalogue where it is sold first. Emergency bypass: ROLLBACK_BELOW_FLOOR=1 (owner's word only)"
        fi
    fi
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

# Rollback floor, checked BEFORE the link moves. An unreadable floor counts as
# below it (fail closed). Bypass only with exactly ROLLBACK_BELOW_FLOOR=1.
floor_missing=$(release_missing_caps_csv "$real") || floor_missing="(floor could not be read)"
if [ -n "$floor_missing" ]; then
    if [ "${ROLLBACK_BELOW_FLOOR:-}" = "1" ]; then
        rel_log "ROLLBACK FLOOR BYPASSED (ROLLBACK_BELOW_FLOOR=1): ${real##*/} lacks: $floor_missing. Purchases of these products will not be delivered: withdraw them from the external catalogue where they are sold."
    else
        die "${real##*/} is below the rollback floor: it lacks $floor_missing. Withdraw the product from the external catalogue where it is sold first. Emergency bypass: ROLLBACK_BELOW_FLOOR=1 (owner's word only)"
    fi
fi

echo "Rolling back to $real"
switch_link "$real" "$CURRENT_LINK" || die "could not switch $CURRENT_LINK"
run_in "$APP_DIR" "$real" "$RESTART_CMD" || rel_log "restart reported an error"
if ! run_in "$APP_DIR" "$real" "$LIVE_CHECK_CMD"; then
    die "ROLLBACK DID NOT COME UP: $real is linked but failed the live check. Next step: the service logs."
fi
echo "Rollback complete: $real is live."
