#!/usr/bin/env bash
# Release lock: one session at a time moves the release branch, deploys or
# publishes staging.
#
# Why: sessions (people, agents, several machines) see each other only through
# messages, and an offline session reads none. In one incident the release
# branch moved while a validator was still checking an earlier commit, and a
# deploy almost shipped a change nobody had reviewed.
#
# How: the lock is the git ref refs/locks/release in a repository everyone can
# already push to (RELEASE_LOCK_REPO). Taking and releasing it is one atomic
# `git push --force-with-lease`: two sessions cannot both take it, and a lock
# cannot be removed by someone who does not hold it. The lock line is the
# message of an empty commit: "<session> | <action> | <UTC time>". Objects are
# built in a temporary bare repository; no working tree is touched.
#
#   release_lock.sh show
#   release_lock.sh holder                          # holder name, or empty
#   release_lock.sh take <session> <action>         # busy -> exit 1
#   release_lock.sh release <session>               # only your own
#   release_lock.sh break --owner-approved          # only with the owner's yes
#
# A lock older than RELEASE_LOCK_STALE_SEC (default 2 h) is SHOWN as stale and
# is never removed automatically: a human decides, then runs break.
#
# Environment: RELEASE_LOCK_REPO (path or URL; also LOCK_REPO / release.conf).
# For ssh repositories git runs with ConnectTimeout=10 and BatchMode, so an
# unreachable server is a refusal after ~10 s, not a hang. A GIT_SSH_COMMAND
# set by the caller is left alone.
set -euo pipefail

REF=refs/locks/release
STALE_SEC=${RELEASE_LOCK_STALE_SEC:-7200}

die() { echo "[release-lock] $*" >&2; exit 1; }
say() { echo "[release-lock] $*"; }

# Arguments are checked before the lock repository or git is touched: -h/--help
# prints the usage (exit 0); an unknown command or option, or an extra argument,
# is refused with exit 2 ("take s a --dry-run" must not take the lock).
usage() { echo 'usage: release_lock.sh show | holder | take "<session>" "<action>" | release "<session>" | break --owner-approved'; }
bad_args() { usage >&2; echo "[release-lock] $*; nothing was done" >&2; exit 2; }
for a in "$@"; do
    case "$a" in -h|--help) usage; exit 0 ;; esac
done
case "${1:-show}" in
    show|holder) [ $# -le 1 ] || bad_args "too many arguments" ;;
    take|release)
        [ $# -le $([ "$1" = take ] && echo 3 || echo 2) ] || bad_args "too many arguments"
        case "${2:-}" in -*) bad_args "unknown option \"$2\"" ;; esac
        case "${3:-}" in -*) bad_args "unknown option \"$3\"" ;; esac
        ;;
    break)
        [ $# -le 2 ] || bad_args "too many arguments"
        case "${2:-}" in ''|--owner-approved) ;; *) bad_args "unknown option \"$2\"" ;; esac
        ;;
    *) bad_args "unknown command \"$1\"" ;;
esac

if [ -z "${RELEASE_LOCK_REPO:-}" ]; then
    SELF_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
    conf=${RELEASE_CONF:-$SELF_DIR/release.conf}
    if [ -f "$conf" ]; then
        # shellcheck disable=SC1090
        RELEASE_LOCK_REPO=$( . "$conf" >/dev/null 2>&1; printf '%s' "${RELEASE_LOCK_REPO:-${LOCK_REPO:-}}" )
    fi
fi
[ -n "${RELEASE_LOCK_REPO:-}" ] || die "RELEASE_LOCK_REPO is not set (release.conf or environment)"
REPO=$RELEASE_LOCK_REPO

if [ -z "${GIT_SSH_COMMAND:-}" ]; then
    export GIT_SSH_COMMAND="ssh -o ConnectTimeout=10 -o BatchMode=yes"
fi

TMP=$(mktemp -d "${TMPDIR:-/tmp}/release-lock.XXXXXX")
trap 'rm -rf "$TMP"' EXIT
git init -q --bare "$TMP/r.git"
G() { git -C "$TMP/r.git" -c user.name=release-lock -c user.email=release-lock@localhost "$@"; }

# Current lock: prints "sha<TAB>unix time<TAB>line", or nothing when free.
# An unreachable repository is an error, never "free".
current() {
    local sha
    sha=$(git ls-remote "$REPO" "$REF" | cut -f1) || die "lock repository unreachable: $REPO"
    [ -n "$sha" ] || return 0
    G fetch -q "$REPO" "$REF" || die "could not read the lock from $REPO"
    printf '%s\t%s\t%s\n' "$sha" "$(G log -1 --format=%ct FETCH_HEAD)" "$(G log -1 --format=%s FETCH_HEAD)"
}

holder_of() { cut -f3- <<<"$1" | sed 's/ | .*//'; }

describe() {
    local ts line age
    ts=$(cut -f2 <<<"$1")
    line=$(cut -f3- <<<"$1")
    age=$(( $(date +%s) - ts ))
    say "BUSY: $line (held for $((age / 60)) min)"
    if [ "$age" -gt "$STALE_SEC" ]; then
        say "STALE (older than $((STALE_SEC / 60)) min): not removed automatically. Ask the owner, then: break --owner-approved"
    fi
}

cmd=${1:-show}
case "$cmd" in
    show)
        cur=$(current)
        if [ -z "$cur" ]; then say "free"; else describe "$cur"; fi
        ;;
    holder)
        cur=$(current)
        if [ -n "$cur" ]; then holder_of "$cur"; fi
        ;;
    take)
        who=${2:-}
        what=${3:-}
        [ -n "$who" ] && [ -n "$what" ] || die 'usage: take "<session>" "<action>"'
        case "$who$what" in
            *"|"*|*$'\n'*) die "session and action must not contain '|' or a newline" ;;
        esac
        line="$who | $what | $(date -u +%Y-%m-%dT%H:%M:%SZ)"
        sha=$(G commit-tree "$(G hash-object -t tree -w /dev/null)" -m "$line")
        # An empty expected value in --force-with-lease means "the ref must not exist".
        if G push -q --force-with-lease="$REF:" "$REPO" "$sha:$REF" 2>/dev/null; then
            say "taken: $line"
        else
            cur=$(current)
            [ -z "$cur" ] || describe "$cur"
            die "not taken: another session holds the lock. Wait for its release; do not work around it."
        fi
        ;;
    release)
        who=${2:-}
        [ -n "$who" ] || die 'usage: release "<session>"'
        cur=$(current)
        [ -n "$cur" ] || { say "already free"; exit 0; }
        h=$(holder_of "$cur")
        [ "$h" = "$who" ] || { describe "$cur"; die "held by \"$h\", not \"$who\": another session's lock is not released"; }
        G push -q --force-with-lease="$REF:$(cut -f1 <<<"$cur")" "$REPO" ":$REF" \
            || die "not released: the lock changed between reading and releasing; run show again"
        say "released (was held by \"$who\")"
        ;;
    break)
        [ "${2:-}" = "--owner-approved" ] || die "break needs the owner's yes: break --owner-approved"
        cur=$(current)
        [ -n "$cur" ] || { say "already free"; exit 0; }
        describe "$cur"
        G push -q --force-with-lease="$REF:$(cut -f1 <<<"$cur")" "$REPO" ":$REF" \
            || die "not released: the lock changed; run show again"
        say "released by force, with the owner's approval"
        ;;
    *)
        die "commands: show | holder | take <session> <action> | release <session> | break --owner-approved"
        ;;
esac
