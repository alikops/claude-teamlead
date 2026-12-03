#!/usr/bin/env bash
# Publish a ref to the staging environment, fast-forward only.
#
# Usage: publish_staging.sh [REF]     (default: STAGING_DEFAULT_REF, else RELEASE_BRANCH)
#
# Why: staging is where the owner looks at changes before production. If staging
# collects commits of its own it stops being a preview of what will ship. The
# staging branch is therefore a fast-forward copy of the release branch: a ref
# that is not a fast-forward means someone committed past the process, and it is
# sorted out by hand, never overwritten.
#
# Under the release lock, because the lock also protects "what the owner is
# looking at". A live check of STAGING decides success.
#
# Config: STAGING_DIR, STAGING_BRANCH (default staging), STAGING_DEFAULT_REF
# (e.g. origin/main when the staging tree is a clone), STAGING_FETCH_CMD
# (optional, e.g. "git fetch -q origin"), STAGING_RESTART_CMD,
# STAGING_LIVE_CHECK_CMD (required). There is deliberately no fallback to
# LIVE_CHECK_CMD: it reads the production LIVE_* settings, so it would report
# staging as live whenever production answers.
#
# Arguments are checked before the config, the lock or git is touched: -h/--help
# prints the usage (exit 0); an option, or more than one argument, is refused
# with exit 2 ("REF --dry-run" must not turn into a real publish).
set -euo pipefail

usage() { echo "usage: publish_staging.sh [REF]   (default: STAGING_DEFAULT_REF, else RELEASE_BRANCH; config: release.conf next to this script, or \$RELEASE_CONF)"; }
for a in "$@"; do
    case "$a" in -h|--help) usage; exit 0 ;; esac
done
case "${1:-}" in
    -*) usage >&2; echo "publish_staging.sh: unknown option \"$1\"; nothing was done" >&2; exit 2 ;;
esac
if [ $# -gt 1 ]; then
    usage >&2; echo "publish_staging.sh: too many arguments; nothing was done" >&2; exit 2
fi

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
# shellcheck source=lib_releases.sh
. "$SCRIPT_DIR/lib_releases.sh"
# shellcheck source=lib_release_lock.sh
. "$SCRIPT_DIR/lib_release_lock.sh"
load_release_conf
require_conf STAGING_DIR RELEASE_BRANCH STAGING_RESTART_CMD STAGING_LIVE_CHECK_CMD

STAGING_BRANCH=${STAGING_BRANCH:-staging}
REF=${1:-${STAGING_DEFAULT_REF:-$RELEASE_BRANCH}}

git -C "$STAGING_DIR" rev-parse --git-dir >/dev/null 2>&1 || die "$STAGING_DIR is not a git repository"
b=$(git -C "$STAGING_DIR" rev-parse --abbrev-ref HEAD)
[ "$b" = "$STAGING_BRANCH" ] || die "the staging tree is on \"$b\", expected \"$STAGING_BRANCH\""
git -C "$STAGING_DIR" diff --quiet HEAD || die "tracked files in the staging tree have local changes"

release_lock_enter "publish_staging $REF"

if [ -n "${STAGING_FETCH_CMD:-}" ]; then
    ( cd "$STAGING_DIR" && bash -c "$STAGING_FETCH_CMD" ) || die "STAGING_FETCH_CMD failed"
fi
sha=$(git -C "$STAGING_DIR" rev-parse --verify "${REF}^{commit}" 2>/dev/null) || die "cannot resolve \"$REF\" in $STAGING_DIR"
git -C "$STAGING_DIR" merge --ff-only "$sha" >/dev/null 2>&1 \
    || die "$REF is not a fast-forward of $STAGING_BRANCH: someone committed to staging directly. Sort it out by hand; do not overwrite."

rel_log "staging is at $(git -C "$STAGING_DIR" rev-parse --short HEAD); restarting"
run_in "$STAGING_DIR" "$STAGING_DIR" "$STAGING_RESTART_CMD" || rel_log "staging restart reported an error"
run_in "$STAGING_DIR" "$STAGING_DIR" "$STAGING_LIVE_CHECK_CMD" || die "staging did not come up (live check failed)"
rel_log "staging published: $(git -C "$STAGING_DIR" rev-parse --short HEAD), live check passed"
