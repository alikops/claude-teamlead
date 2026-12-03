#!/usr/bin/env bash
# Deploy the committed tree as an immutable release snapshot.
#
# Why: deploying "whatever is in the working tree" ships unreviewed edits, test
# runs depend on the operator's shell, and a failed start leaves production on a
# broken release. This script ships exactly one pinned commit, tests exactly
# those bytes, and turns any failure after the switch into a rollback that is
# live-checked like a deploy.
#
# Order (every refusal exits non-zero and switches nothing):
#   1. right branch, clean tracked tree
#   2. install git hooks (every time: "a forgotten cp once left the guard off")
#   3. leak guard over the whole tree (LEAK_CHECK_CMD --tree), if configured;
#      exit 1 = findings, any other non-zero = the guard could not run; both refuse
#   4. required tools exist
#   5. release lock: foreign -> refuse; free -> take, release on ANY exit;
#      own (RELEASE_LOCK_SESSION matches) -> proceed, do not release
#   6. pin the SHA, `git archive` it into a new timestamped release directory
#      (untracked and ignored files do not ship)
#   7. TEST_CMD inside the snapshot, with a clean environment
#   8. BOOTSTRAP_CMD on the new release while CURRENT_LINK still points at the old one
#   9. switch the link atomically, RESTART_CMD, LIVE_CHECK_CMD
#  10. restart or live check failed: switch back, restart, live-check the old
#      release too, mark the new directory .deploy-failed, exit non-zero
#  11. success: rotate old releases (never the current one or either rollback
#      target: the floor-aware one and the one ROLLBACK_BELOW_FLOOR=1 would use)
#
# Release names carry a UTC timestamp (a local clock repeats an hour when daylight
# saving ends, which would put a newer release before an older one).
#
# Usage: deploy.sh        (config: release.conf next to this script, or $RELEASE_CONF)
# It takes no arguments: -h/--help prints the usage, anything else is refused
# before any side effect (a "--dry-run" must not turn into a real deploy).
set -euo pipefail

if [ $# -gt 0 ]; then
    case "$1" in
        -h|--help) echo "usage: deploy.sh   (no arguments; config: release.conf next to this script, or \$RELEASE_CONF)"; exit 0 ;;
        *) echo "usage: deploy.sh   (no arguments; config: release.conf next to this script, or \$RELEASE_CONF)" >&2
           echo "deploy.sh: unknown argument \"$1\"; nothing was done" >&2
           exit 2 ;;
    esac
fi

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
# shellcheck source=lib_releases.sh
. "$SCRIPT_DIR/lib_releases.sh"
# shellcheck source=lib_release_lock.sh
. "$SCRIPT_DIR/lib_release_lock.sh"   # installs the single EXIT trap
load_release_conf
require_conf APP_DIR RELEASES_DIR CURRENT_LINK RELEASE_BRANCH

LIVE_CHECK_CMD=${LIVE_CHECK_CMD:-bash $(printf '%q' "$SCRIPT_DIR/check_service_live.sh")}
INSTALL_HOOKS_CMD=${INSTALL_HOOKS_CMD:-bash $(printf '%q' "$SCRIPT_DIR/../install_hooks.sh")}

# --- 1. branch and clean tree ------------------------------------------------
git -C "$APP_DIR" rev-parse --git-dir >/dev/null 2>&1 || die "$APP_DIR is not a git repository"
branch=$(git -C "$APP_DIR" rev-parse --abbrev-ref HEAD)
[ "$branch" = "$RELEASE_BRANCH" ] || die "on branch \"$branch\", expected \"$RELEASE_BRANCH\""
git -C "$APP_DIR" diff --quiet HEAD || die "tracked files have uncommitted changes; commit or revert them (the release is a snapshot of a commit)"
untracked=$(git -C "$APP_DIR" ls-files --others --exclude-standard | head -20)
if [ -n "$untracked" ]; then
    rel_log "warning: untracked files are NOT shipped:"
    printf '%s\n' "$untracked" >&2
fi

# --- 2. hooks ----------------------------------------------------------------
if [ "$INSTALL_HOOKS_CMD" = none ]; then
    rel_log "warning: INSTALL_HOOKS_CMD=none, git hooks are not installed by this deploy"
else
    ( cd "$APP_DIR" && HOOKS_REPO="$APP_DIR" bash -c "$INSTALL_HOOKS_CMD" ) || die "installing git hooks failed"
fi

# --- 3. leak guard on the tree -----------------------------------------------
if [ -n "${LEAK_CHECK_CMD:-}" ]; then
    leak_rc=0
    ( cd "$APP_DIR" && bash -c "$LEAK_CHECK_CMD --tree" ) || leak_rc=$?
    case "$leak_rc" in
        0) ;;
        1) die "leak guard found something in the tree; fix it, do not bypass it" ;;
        *) die "leak guard could not run (exit $leak_rc, not a finding): the checker is missing or misconfigured (denylist file, LEAK_CHECK_CMD, usage error). Fix LEAK_CHECK_CMD or its configuration; the deploy is refused, not skipped" ;;
    esac
else
    rel_log "leak guard skipped: LEAK_CHECK_CMD is not configured"
fi

# --- 4. required tools -------------------------------------------------------
for t in ${REQUIRED_TOOLS:-}; do
    case "$t" in
        */*) [ -e "$t" ] || die "required file missing: $t (deploy refused before touching anything)" ;;
        *)   command -v "$t" >/dev/null 2>&1 || die "required tool missing: $t (deploy refused before touching anything)" ;;
    esac
done
[ -n "${TEST_CMD:-}" ] || die "TEST_CMD is not set (use ':' only if you really want to ship untested)"
[ -n "${RESTART_CMD:-}" ] || die "RESTART_CMD is not set"
[ -f "$SCRIPT_DIR/release_lock.sh" ] || die "release_lock.sh is missing next to deploy.sh"
mkdir -p "$RELEASES_DIR"

# --- 5. release lock ---------------------------------------------------------
short=$(git -C "$APP_DIR" rev-parse --short HEAD)
release_lock_enter "deploy $RELEASE_BRANCH@$short"

# Cleanup of a half-built release on any exit before the switch.
PENDING_REL=""
release_lock_at_exit '[ -z "$PENDING_REL" ] || rm -rf "$PENDING_REL"'

# --- 6. pin the SHA, build the snapshot --------------------------------------
SHA=$(git -C "$APP_DIR" rev-parse HEAD)
git -C "$APP_DIR" diff --quiet HEAD || die "the tree changed while waiting for the lock"
ts=${RELEASE_TS:-$(date -u +%Y%m%d_%H%M%S)}
REL="$RELEASES_DIR/${RELEASE_PREFIX}_$ts"
while [ -e "$REL" ] && [ -z "${RELEASE_TS:-}" ]; do
    sleep 1
    ts=$(date -u +%Y%m%d_%H%M%S)
    REL="$RELEASES_DIR/${RELEASE_PREFIX}_$ts"
done
[ ! -e "$REL" ] || die "release directory already exists: $REL"
PENDING_REL=$REL
mkdir -p "$REL"
git -C "$APP_DIR" archive --format=tar "$SHA" | tar -x -C "$REL" || die "git archive failed"
REL=$(resolve_dir "$REL")
PENDING_REL=$REL
rel_log "snapshot of $SHA in $REL"

for shared in ${SHARED_DIRS:-}; do
    [ ! -e "$REL/$shared" ] || die "shared path \"$shared\" is also in the commit; refusing (ln -s would put the link inside it)"
    [ -e "$APP_DIR/$shared" ] || die "shared path missing: $APP_DIR/$shared"
    ln -s "$APP_DIR/$shared" "$REL/$shared"
done

# --- 7. tests inside the snapshot, clean environment -------------------------
env_args=(-u RELEASE_CONF -u RELEASE_LOCK_REPO -u RELEASE_LOCK_SESSION -u RELEASE_LOCK_SKIP)
for v in ${TEST_ENV_UNSET:-}; do
    env_args+=(-u "$v")
done
if ! ( cd "$REL" && env "${env_args[@]}" RELEASE_DIR="$REL" bash -c "$TEST_CMD" ); then
    die "tests failed in the snapshot; nothing was switched (link unchanged)"
fi

# --- 8. bootstrap (migrations, preflight) before the switch ------------------
if [ -n "${BOOTSTRAP_CMD:-}" ]; then
    if ! ( cd "$REL" && RELEASE_DIR="$REL" bash -c "$BOOTSTRAP_CMD" ); then
        die "bootstrap failed on the new release; nothing was switched (link unchanged)"
    fi
else
    rel_log "no BOOTSTRAP_CMD configured"
fi

# --- 9. switch, restart, live check ------------------------------------------
PREVIOUS=""
if [ -e "$CURRENT_LINK" ]; then
    PREVIOUS=$(resolve_dir "$CURRENT_LINK") || PREVIOUS=""
fi
switch_link "$REL" "$CURRENT_LINK" || die "could not switch $CURRENT_LINK"
PENDING_REL=""    # from here the directory is kept, even when it fails
rel_log "switched $CURRENT_LINK -> $REL"

ok=true
if ! run_in "$APP_DIR" "$REL" "$RESTART_CMD"; then
    rel_log "restart failed"
    ok=false
elif ! run_in "$APP_DIR" "$REL" "$LIVE_CHECK_CMD"; then
    rel_log "live check failed"
    ok=false
fi

# --- 10. automatic rollback --------------------------------------------------
if [ "$ok" != true ]; then
    touch "$REL/.deploy-failed"
    if [ -z "$PREVIOUS" ]; then
        die "deploy FAILED and there is no previous release to go back to; $REL is marked .deploy-failed, fix forward"
    fi
    rel_log "rolling back to $PREVIOUS"
    switch_link "$PREVIOUS" "$CURRENT_LINK" || die "ROLLBACK FAILED: could not switch the link back to $PREVIOUS"
    run_in "$APP_DIR" "$PREVIOUS" "$RESTART_CMD" || rel_log "rollback: restart failed"
    # The floor does not stop an automatic rollback: production is already down and
    # getting it back matters more. But the operator is told at once.
    floor_missing=$(release_missing_caps_csv "$PREVIOUS") || floor_missing=""
    if [ -n "$floor_missing" ]; then
        rel_log "PREVIOUS RELEASE IS BELOW THE ROLLBACK FLOOR: ${PREVIOUS##*/} lacks: $floor_missing. Withdraw those products from the external catalogue where they are sold."
    fi
    if run_in "$APP_DIR" "$PREVIOUS" "$LIVE_CHECK_CMD"; then
        die "deploy FAILED and was rolled back; $PREVIOUS is live again, $REL is marked .deploy-failed"
    fi
    die "deploy FAILED, rolled back, and the OLD RELEASE IS NOT LIVE EITHER: $PREVIOUS. Check the service logs now."
fi

# --- 10b. record the rollback floor -------------------------------------------
# Only when RECORD_ROLLBACK_FLOOR=1, only after the live check passed (a failed
# release, which rollback may go past, raises no requirements) and before
# rotation. Read from the release snapshot, not the working tree. A write
# failure is a loud line, not a failed deploy: the release is already live.
if [ "${RECORD_ROLLBACK_FLOOR:-0}" = "1" ] && [ -f "$REL/release_requires" ]; then
    record_required_caps "$REL" "$RELEASES_DIR" \
        || rel_log "ERROR: rollback floor NOT recorded in $RELEASES_DIR/.required_caps; add the lines from release_requires by hand"
fi

# --- 11. rotate ---------------------------------------------------------------
rotate_releases "$RELEASES_DIR" "$CURRENT_LINK" "$KEEP_RELEASES"
rel_log "deployed $SHA ($REL), live check passed"
