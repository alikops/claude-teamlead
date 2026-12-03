# shellcheck shell=bash
# Shared helpers for the release scripts. Source it, do not run it.
#
# Why: release order, "which release is the rollback target" and config loading
# must be identical in deploy.sh, rollback.sh and the live check. One copy, one
# behaviour.
#
# Release directories are named <prefix>_<YYYYMMDD>_<HHMMSS>. Order is decided
# by that timestamp in the NAME, never by mtime (a copy, restore or touch
# changes mtime and would silently reorder releases).
# A directory containing the file .deploy-failed never becomes a rollback target.

rel_log() { echo "[release] $*" >&2; }
die() { echo "[release] ERROR: $*" >&2; exit 1; }

# Physical path of an existing directory (follows symlinks). Fails if missing.
# Portable: no `readlink -f` (not on stock macOS).
resolve_dir() {
    ( cd -P "$1" 2>/dev/null && pwd -P )
}

# Source release.conf. Path: $RELEASE_CONF, else release.conf next to the scripts.
load_release_conf() {
    local lib_dir conf
    lib_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
    RELEASE_SCRIPTS_DIR=$lib_dir
    conf=${RELEASE_CONF:-$lib_dir/release.conf}
    [ -f "$conf" ] || die "config not found: $conf (copy release.conf.example to release.conf, or set RELEASE_CONF)"
    # shellcheck disable=SC1090
    . "$conf"
    RELEASE_PREFIX=${RELEASE_PREFIX:-release}
    KEEP_RELEASES=${KEEP_RELEASES:-5}
    RELEASE_LOCK_REPO=${RELEASE_LOCK_REPO:-${LOCK_REPO:-}}
    export RELEASE_LOCK_REPO RELEASE_SCRIPTS_DIR
    export APP_DIR RELEASES_DIR CURRENT_LINK
}

# require_conf VAR...  Fails with a clear line when a needed setting is empty.
require_conf() {
    local v
    for v in "$@"; do
        [ -n "${!v:-}" ] || die "release.conf: $v is not set"
    done
}

# run_in DIR RELEASE_DIR "command string": run a configured command with the
# release directory exported as RELEASE_DIR. Returns the command's status.
run_in() {
    ( cd "$1" && RELEASE_DIR="$2" bash -c "$3" )
}

# Atomic symlink switch: build a new link next to the old one, then rename over it.
switch_link() {
    local target=$1 link=$2 tmp="$2.new.$$"
    if [ -e "$link" ] && [ ! -L "$link" ]; then
        die "$link exists and is not a symlink; refusing to replace it"
    fi
    rm -f "$tmp"
    ln -s "$target" "$tmp" || return 1
    case "$(uname -s)" in
        Linux) mv -T "$tmp" "$link" ;;   # GNU: do not descend into a link to a directory
        *)     mv -fh "$tmp" "$link" ;;  # BSD / macOS: same meaning
    esac
}

# All release directories, newest first (by timestamp in the name).
# Directories without a trailing YYYYMMDD_HHMMSS are not releases.
releases_newest_first() {
    local dir=$1 p name st
    [ -d "$dir" ] || return 0
    for p in "$dir"/*/; do
        [ -d "$p" ] || continue
        p=${p%/}
        name=${p##*/}
        st=$(printf '%s\n' "$name" | grep -oE '[0-9]{8}_[0-9]{6}$') || continue
        printf '%s\t%s\n' "$st" "$p"
    done | sort -r | cut -f2-
}

releases_good_newest_first() {
    local p
    releases_newest_first "$1" | while IFS= read -r p; do
        [ -e "$p/.deploy-failed" ] || printf '%s\n' "$p"
    done
}

# --- Rollback floor (capability floor) ---------------------------------------
# Why: a rollback must never land on a release too old to know something that is
# already on sale (a buyer would pay and get nothing) or already written to data
# in a newer format (old code would misread it). So every release ships
# `release_caps` (what it can do), and the releases directory carries
# `.required_caps` (what must exist from now on): rollback never goes below it.
# Three files, one capability per line, `#` starts a comment:
#   <release>/release_caps       in the repo/snapshot: what this release can do
#   <release>/release_requires   in the repo/snapshot: what must exist from this release on
#   <releases_dir>/.required_caps  server side, BESIDE the release directories
#                                (releases_newest_first only sees directories with a
#                                timestamp, so the file is invisible to it)
# No `.required_caps` file means no restriction (the old behaviour). No database
# or network is needed: rollback must keep working when they are down.
#
# caps_from_file FILE: one capability per line. Strips `#...`, surrounding
# whitespace and `\r` (the file may have visited Windows), skips blank lines and
# reads a last line that has no newline. A missing file prints nothing, status 0.
caps_from_file() {
    local f="${1:-}" line
    [ -f "$f" ] || return 0
    while IFS= read -r line || [ -n "$line" ]; do
        line="${line%%#*}"
        line="${line//$'\r'/}"
        line="${line#"${line%%[![:space:]]*}"}"
        line="${line%"${line##*[![:space:]]}"}"
        [ -n "$line" ] || continue
        printf '%s\n' "$line"
    done < "$f"
}

# _caps_has LIST CAP: status 0 when CAP is one whole line of LIST (literal, not a
# pattern). _caps_next: pops the first line of $_caps_rest into $_caps_line.
# Pure bash on purpose, no here-string and no pipe: on bash < 5.1 a here-string
# needs a temp file, and on a full disk (an incident, exactly when rollback runs)
# a loop fed by one silently never runs, so the floor read as empty and every
# release passed. A pipe would let `grep -q` kill its writer under pipefail.
_caps_has() {
    case $'\n'"$1"$'\n' in *$'\n'"$2"$'\n'*) return 0 ;; esac
    return 1
}
_caps_next() {
    _caps_line=${_caps_rest%%$'\n'*}
    if [ "$_caps_line" = "$_caps_rest" ]; then _caps_rest=""; else _caps_rest=${_caps_rest#*$'\n'}; fi
}

# release_missing_caps RELEASE_DIR: floor capabilities the release does not have.
# The floor file lives in the parent of the release directory. No file: prints
# nothing. A path that exists but is not a readable regular file FAILS CLOSED:
# prints `(unreadable <path>)` and the release counts as below the floor (a floor
# that silently cannot be read is no floor exactly when it is needed). Matching is
# whole-line: `cap_x` does not satisfy `cap_x2`. Needs no writable disk.
release_missing_caps() {
    local rel="${1%/}" floor required have _caps_rest _caps_line
    floor="$(dirname "$rel")/.required_caps"
    if [ ! -e "$floor" ] && [ ! -L "$floor" ]; then
        return 0
    fi
    if [ ! -f "$floor" ] || [ ! -r "$floor" ]; then
        printf '(unreadable %s)\n' "$floor"
        return 0
    fi
    required=$(caps_from_file "$floor") || { printf '(unreadable %s)\n' "$floor"; return 0; }
    have=$(caps_from_file "$rel/release_caps") || have=""
    _caps_rest=$required
    while [ -n "$_caps_rest" ]; do
        _caps_next
        [ -n "$_caps_line" ] || continue
        _caps_has "$have" "$_caps_line" || printf '%s\n' "$_caps_line"
    done
    return 0
}

# Status 0: the release holds the floor (nothing missing).
release_has_required_caps() {
    local missing
    missing=$(release_missing_caps "$1") || return 1
    [ -z "$missing" ]
}

# release_missing_caps on one line, comma separated (for messages).
release_missing_caps_csv() {
    local missing
    missing=$(release_missing_caps "$1") || return 1
    printf '%s' "$missing" | tr '\n' ',' | sed 's/,$//; s/,/, /g'
}

# New content of `.required_caps`: the old file as is (comments survive), a
# newline if the old file did not end with one (otherwise the new capability
# would glue itself to the last old one), then the additions.
_required_caps_compose() {
    local floor="$1" add="$2"
    if [ -f "$floor" ]; then
        cat -- "$floor" || return 1
        if [ -n "$(tail -c1 -- "$floor")" ]; then printf '\n' || return 1; fi
    fi
    printf '%s' "$add"
}

# record_required_caps RELEASE_DIR RELEASES_DIR
# Appends the capabilities from <release>/release_requires that
# <releases_dir>/.required_caps does not have yet. No requirements file or
# nothing to add: touches nothing, status 0. The write is atomic (temp file in the
# same directory, then rename). Any error: status != 0, the old file intact, the
# temp file removed. An existing floor path that is not a readable regular file is
# an error and is never overwritten. A symbolic link to a readable regular file
# passes that check (`-f` and `-r` follow links); the rename then replaces the LINK
# with a regular file holding the old content plus the additions, and the file the
# link pointed to is left as it was. A dangling link, or a link to a directory, is
# an error and is left alone.
record_required_caps() {
    local rel="${1%/}" dir="${2%/}" floor new want have add="" _caps_rest _caps_line
    floor="$dir/.required_caps"
    new="$dir/.required_caps.new"
    [ -f "$rel/release_requires" ] || return 0
    want=$(caps_from_file "$rel/release_requires") || return 1
    have=""
    if [ -e "$floor" ] || [ -L "$floor" ]; then
        { [ -f "$floor" ] && [ -r "$floor" ]; } || return 1
        have=$(caps_from_file "$floor") || return 1
    fi
    _caps_rest=$want
    while [ -n "$_caps_rest" ]; do
        _caps_next
        [ -n "$_caps_line" ] || continue
        if ! _caps_has "$have" "$_caps_line"; then
            add="${add}${_caps_line}"$'\n'
            have="${have}"$'\n'"${_caps_line}"   # no duplicates inside one requirements file either
        fi
    done
    [ -n "$add" ] || return 0
    rm -f -- "$new" || return 1
    if ! _required_caps_compose "$floor" "$add" > "$new"; then
        rm -f -- "$new"
        return 1
    fi
    # `mv -f` is an atomic rename and needs no GNU `-T`: the floor path was checked
    # above to be absent, a regular file, or a link to a regular file (never a
    # directory or a link to one, which mv would move the file into). A link is
    # replaced by the new regular file; its target is not written.
    if ! mv -f -- "$new" "$floor"; then
        rm -f -- "$new"
        return 1
    fi
    return 0
}

# rollback_default_target RELEASES_DIR CURRENT_LINK
# Prints the nearest release OLDER than the current one that is not marked
# .deploy-failed. If the link points outside the list, prints the newest good
# release that is not the current one. Prints nothing when there is none.
# A release below the rollback floor is skipped (after the current release has
# been identified: the current one may itself be below the floor, and an older
# release that holds the floor must still be found). Only ROLLBACK_BELOW_FLOOR=1
# switches that off.
rollback_default_target() {
    local cur seen=0 first_other="" p real
    cur=$(resolve_dir "$2" 2>/dev/null) || cur=""
    while IFS= read -r p; do
        real=$(resolve_dir "$p") || continue
        if [ "$real" = "$cur" ]; then
            seen=1
            continue
        fi
        [ -e "$p/.deploy-failed" ] && continue
        if [ "${ROLLBACK_BELOW_FLOOR:-}" != "1" ] && ! release_has_required_caps "$p"; then
            continue
        fi
        if [ "$seen" = 1 ]; then
            printf '%s\n' "$p"
            return 0
        fi
        [ -n "$first_other" ] || first_other=$p
    done < <(releases_newest_first "$1")
    if [ "$seen" = 0 ] && [ -n "$first_other" ]; then
        printf '%s\n' "$first_other"
    fi
    return 0
}

# rotate_releases RELEASES_DIR CURRENT_LINK KEEP
# Keeps the KEEP newest releases. Never removes the current release or either
# rollback target, whatever the sort order says: the floor-aware default target
# and the nearest older release that is not .deploy-failed, which is where
# ROLLBACK_BELOW_FLOOR=1 goes (without a floor file the two are the same). Both
# are computed the same way whatever ROLLBACK_BELOW_FLOOR is in this environment.
rotate_releases() {
    local dir=$1 link=$2 keep=$3 root cur target target_real bypass bypass_real
    root=$(resolve_dir "$dir") || return 0
    cur=$(resolve_dir "$link" 2>/dev/null) || cur=""
    target=$(ROLLBACK_BELOW_FLOOR="" rollback_default_target "$dir" "$link")
    target_real=""
    [ -z "$target" ] || target_real=$(resolve_dir "$target") || target_real=""
    bypass=$(ROLLBACK_BELOW_FLOOR=1 rollback_default_target "$dir" "$link")
    bypass_real=""
    [ -z "$bypass" ] || bypass_real=$(resolve_dir "$bypass") || bypass_real=""
    releases_newest_first "$dir" | {
        n=0
        while IFS= read -r p; do
            n=$((n + 1))
            [ "$n" -gt "$keep" ] || continue
            real=$(resolve_dir "$p") || continue
            [ "$real" != "$cur" ] || continue
            [ "$real" != "$target_real" ] || continue
            [ "$real" != "$bypass_real" ] || continue
            [ "$(dirname "$real")" = "$root" ] || continue
            rm -rf "$real" && rel_log "rotated out ${p##*/}"
        done
    }
}
