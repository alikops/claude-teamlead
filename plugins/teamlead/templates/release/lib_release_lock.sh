# shellcheck shell=bash
# Release lock for scripts that have side effects. Source it, do not run it.
#
# Why: a lock kept by discipline ("take it by hand first") is forgotten. In one
# incident a script moved the release branch in the middle of another session's
# validation because it did not know the lock existed. The scripts now check
# the lock themselves, before their first side effect.
#
#   . "$SCRIPT_DIR/lib_release_lock.sh"
#   release_lock_at_exit 'rm -rf "$TMP"'    # INSTEAD of your own `trap ... EXIT`
#   release_lock_enter "deploy main@abc123" # take / continue under own lock / refuse
#
# What release_lock_enter does:
#   RELEASE_LOCK_SKIP=1      loud warning, continue without the lock (owner's yes only)
#   lock cannot be read      refuse (repository unreachable: wait for it)
#   held by THIS session     continue; do NOT release on exit, its owner does
#   held by another          show it and refuse (exit 1)
#   free                     take it (atomic; losing the race = refuse) and release
#                            on ANY exit of the script
#
# Session name: RELEASE_LOCK_SESSION, else "<host> <user> manual". "This
# session" counts ONLY when RELEASE_LOCK_SESSION is set explicitly: the default
# name is the same for every run on a machine, so matching on it would let
# someone else's release through the lock. After taking the lock the library
# exports RELEASE_LOCK_SESSION so a nested release script enters under the same
# name instead of blocking on its own lock.
#
# The script has exactly ONE EXIT trap, and it is this one. A bare
# `trap ... EXIT` elsewhere would replace it and leave the lock held.
# Release failures never change the script's exit code but are printed loudly.

_RL_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
_RL_SH="$_RL_DIR/release_lock.sh"
_RL_OWNED=""      # session name, if THIS process took the lock
_RL_HOOKS=()      # cleanup commands, in registration order

_rl_say() { echo "[release-lock] $*" >&2; }

release_lock_session() {
    if [ -n "${RELEASE_LOCK_SESSION:-}" ]; then
        printf '%s\n' "$RELEASE_LOCK_SESSION"
    else
        printf '%s %s manual\n' "$(hostname)" "$(id -un)"
    fi
}

# Register a cleanup command (a string, run through eval) for script exit.
release_lock_at_exit() {
    _RL_HOOKS+=("$1")
}

_rl_on_exit() {
    local rc=$? h
    # A second Ctrl-C (or TERM/HUP) during cleanup must not leave the lock held.
    # Children (release_lock.sh, git push) inherit the ignore and finish too.
    trap '' INT TERM HUP
    # `|| ...` on every step: under `set -e` a failing command in a trap would
    # replace the script's exit code.
    for h in ${_RL_HOOKS[@]+"${_RL_HOOKS[@]}"}; do
        eval "$h" || _rl_say "exit cleanup failed: $h"
    done
    if [ -n "$_RL_OWNED" ]; then
        if ! bash "$_RL_SH" release "$_RL_OWNED" >&2; then
            _rl_say "LOCK NOT RELEASED (held by \"$_RL_OWNED\"): other sessions are blocked."
            _rl_say "Release it by hand: bash $_RL_SH release \"$_RL_OWNED\""
        fi
        _RL_OWNED=""
    fi
    exit "$rc"
}
trap _rl_on_exit EXIT

release_lock_enter() {
    local action=${1:?release_lock_enter "<action>"} who holder
    who=$(release_lock_session)

    if [ "${RELEASE_LOCK_SKIP:-}" = 1 ]; then
        _rl_say "RELEASE_LOCK_SKIP=1: \"$action\" runs WITHOUT the release lock. Owner's yes only."
        _rl_say "Another session may be moving the branch, deploying or publishing right now."
        return 0
    fi

    [ -f "$_RL_SH" ] || { _rl_say "$_RL_SH is missing: cannot check the lock, \"$action\" not started"; exit 1; }

    if ! holder=$(bash "$_RL_SH" holder); then
        _rl_say "lock could not be read (reason above): \"$action\" not started."
        _rl_say "Unreachable lock repository: wait for connectivity. Without the lock only with the owner's yes: RELEASE_LOCK_SKIP=1"
        exit 1
    fi

    if [ -n "$holder" ] && [ "$holder" = "$who" ] && [ -n "${RELEASE_LOCK_SESSION:-}" ]; then
        _rl_say "the lock is held by this same session (\"$who\"): continuing; its owner releases it, not this script"
        return 0
    fi

    if [ -n "$holder" ]; then
        bash "$_RL_SH" show >&2 || true
        if [ "$holder" = "$who" ]; then
            _rl_say "\"$who\" is the default name, shared by every run on this machine: probably someone else's run in progress."
            _rl_say "Wait for it. If you are sure it is dead and the lock is stale, ask the owner (release_lock.sh break --owner-approved)."
        fi
        _rl_say "refused: \"$action\" not started, the lock is held by \"$holder\". Wait for its release; do not work around it."
        exit 1
    fi

    if ! bash "$_RL_SH" take "$who" "$action"; then
        _rl_say "refused: lock not taken, \"$action\" not started"
        exit 1
    fi
    _RL_OWNED=$who
    export RELEASE_LOCK_SESSION="$who"
}
