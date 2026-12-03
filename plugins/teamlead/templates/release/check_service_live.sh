#!/usr/bin/env bash
# Live check: proves a service WORKS, not just that it is "running".
#
# Why: a process manager reports a service as active the moment the process
# forks. In one incident a release "started" fine while the old process still
# held the port and answered health checks, and the new code was not serving at
# all. Every check below closes one such false green.
#
# Usage: check_service_live.sh [RELEASE_DIR] [TIMEOUT_SEC]
#   RELEASE_DIR  the release that must be live (default: $RELEASE_DIR)
#   TIMEOUT_SEC  keep retrying until this deadline (default LIVE_TIMEOUT_SEC, 60)
#
# Each check runs only if its setting in release.conf is non-empty; all
# configured checks must pass in the SAME round. A config with no check at all
# is refused: a guard that silently checks nothing is worse than none.
#
#   LIVE_UNIT_CMD         exit 0 when the unit/process is active
#   LIVE_RELEASE_CMD      prints the directory the running process works from;
#                         must resolve to RELEASE_DIR (catches "the old process answers")
#   LIVE_PORT_OWNER_CMD   prints the pid/name that listens on the port;
#   LIVE_MAIN_PID_CMD     (optional) prints the expected pid; the two must match
#                         (catches an orphan of the old release holding the port)
#   LIVE_HEALTH_URL       must answer HTTP 200 ...
#   LIVE_HEALTH_MARKER    ... and its body must contain this string (required with the URL;
#                         a bare 200 is what a dead app behind a proxy also returns)
#   LIVE_WORKERS_CMD      prints the number of workers
#   LIVE_WORKERS_EXPECT   exact number expected (empty = at least 1)
#   LIVE_FAIL_DIAG_CMD    run on failure to print diagnostics (e.g. a log tail)
#
# Commands run with RELEASE_DIR exported. Their output is never echoed on
# success, so secrets in command lines or env stay out of logs.
#
# Arguments are checked before the config is read or any check runs: -h/--help
# prints the usage (exit 0); an option, a third argument or a TIMEOUT_SEC that
# is not a whole number is refused with exit 2.
set -euo pipefail

usage() { echo "usage: check_service_live.sh [RELEASE_DIR] [TIMEOUT_SEC]   (defaults: \$RELEASE_DIR; LIVE_TIMEOUT_SEC, else 60; config: release.conf next to this script, or \$RELEASE_CONF)"; }
bad_args() { usage >&2; echo "check_service_live.sh: $*; nothing was checked" >&2; exit 2; }
for a in "$@"; do
    case "$a" in -h|--help) usage; exit 0 ;; esac
done
case "${1:-}" in -*) bad_args "unknown option \"$1\"" ;; esac
[ $# -le 2 ] || bad_args "too many arguments"
if [ $# -eq 2 ]; then
    case "$2" in ''|*[!0-9]*) bad_args "TIMEOUT_SEC must be a whole number of seconds, not \"$2\"" ;; esac
fi

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
# shellcheck source=lib_releases.sh
. "$SCRIPT_DIR/lib_releases.sh"
load_release_conf

WANT=${1:-${RELEASE_DIR:-}}
DEADLINE=${2:-${LIVE_TIMEOUT_SEC:-60}}
INTERVAL=${LIVE_INTERVAL_SEC:-2}
export RELEASE_DIR=$WANT

say() { echo "[live-check] $*"; }
fail() { echo "[live-check] FAIL: $*" >&2; }

configured=0
for v in LIVE_UNIT_CMD LIVE_RELEASE_CMD LIVE_PORT_OWNER_CMD LIVE_HEALTH_URL LIVE_WORKERS_CMD; do
    [ -z "${!v:-}" ] || configured=$((configured + 1))
done
[ "$configured" -gt 0 ] || die "no live check is configured in release.conf; refusing to report a service as live without evidence"
if [ -n "${LIVE_HEALTH_URL:-}" ] && [ -z "${LIVE_HEALTH_MARKER:-}" ]; then
    die "LIVE_HEALTH_URL needs LIVE_HEALTH_MARKER: a status code alone does not prove the app works"
fi
if [ -n "${LIVE_RELEASE_CMD:-}" ] && [ -z "$WANT" ]; then
    die "LIVE_RELEASE_CMD needs a release directory (argument or RELEASE_DIR)"
fi

problem=""

# One round of all configured checks. Sets $problem and returns 1 on the first failure.
check_all() {
    local out want_real got_real owner pid body_file code n
    problem=""

    if [ -n "${LIVE_UNIT_CMD:-}" ]; then
        if ! bash -c "$LIVE_UNIT_CMD" >/dev/null 2>&1; then
            problem="unit/process is not active"
            return 1
        fi
    fi

    if [ -n "${LIVE_RELEASE_CMD:-}" ]; then
        out=$(bash -c "$LIVE_RELEASE_CMD" 2>/dev/null) || out=""
        want_real=$(resolve_dir "$WANT") || want_real=""
        got_real=""
        [ -z "$out" ] || got_real=$(resolve_dir "$out") || got_real=""
        if [ -z "$want_real" ] || [ "$got_real" != "$want_real" ]; then
            problem="the running process works from \"${got_real:-unknown}\", expected \"$want_real\""
            return 1
        fi
    fi

    if [ -n "${LIVE_PORT_OWNER_CMD:-}" ]; then
        owner=$(bash -c "$LIVE_PORT_OWNER_CMD" 2>/dev/null | head -1) || owner=""
        if [ -z "$owner" ]; then
            problem="nothing listens on the expected port"
            return 1
        fi
        if [ -n "${LIVE_MAIN_PID_CMD:-}" ]; then
            pid=$(bash -c "$LIVE_MAIN_PID_CMD" 2>/dev/null | head -1) || pid=""
            if [ -z "$pid" ] || [ "$owner" != "$pid" ]; then
                problem="the port is held by \"$owner\", expected the service's own process \"${pid:-unknown}\""
                return 1
            fi
        fi
    fi

    if [ -n "${LIVE_WORKERS_CMD:-}" ]; then
        n=$(bash -c "$LIVE_WORKERS_CMD" 2>/dev/null | head -1) || n=""
        case "$n" in
            ''|*[!0-9]*) problem="worker count is not a number (\"$n\")"; return 1 ;;
        esac
        if [ -n "${LIVE_WORKERS_EXPECT:-}" ]; then
            if [ "$n" != "$LIVE_WORKERS_EXPECT" ]; then
                problem="$n workers, expected $LIVE_WORKERS_EXPECT"
                return 1
            fi
        elif [ "$n" -lt 1 ]; then
            problem="no workers running"
            return 1
        fi
    fi

    if [ -n "${LIVE_HEALTH_URL:-}" ]; then
        body_file=$(mktemp "${TMPDIR:-/tmp}/live-check.XXXXXX")
        code=$(curl -sS --noproxy '*' --max-time 5 -o "$body_file" -w '%{http_code}' "$LIVE_HEALTH_URL" 2>/dev/null) || code=000
        if [ "$code" != 200 ]; then
            rm -f "$body_file"
            problem="health URL answered HTTP $code"
            return 1
        fi
        if ! grep -qF -- "$LIVE_HEALTH_MARKER" "$body_file"; then
            rm -f "$body_file"
            problem="health answered 200 but its body lacks the expected marker"
            return 1
        fi
        rm -f "$body_file"
    fi
    return 0
}

end=$(( $(date +%s) + DEADLINE ))
while :; do
    if check_all; then
        say "OK${WANT:+: ${WANT##*/}}"
        exit 0
    fi
    [ "$(date +%s)" -lt "$end" ] || break
    sleep "$INTERVAL"
done

fail "did not come up within ${DEADLINE}s: $problem"
if [ -n "${LIVE_FAIL_DIAG_CMD:-}" ]; then
    bash -c "$LIVE_FAIL_DIAG_CMD" >&2 || true
fi
exit 1
