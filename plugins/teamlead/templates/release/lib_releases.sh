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

# rollback_default_target RELEASES_DIR CURRENT_LINK
# Prints the nearest release OLDER than the current one that is not marked
# .deploy-failed. If the link points outside the list, prints the newest good
# release that is not the current one. Prints nothing when there is none.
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
# Keeps the KEEP newest releases. Never removes the current release or the
# rollback target, whatever the sort order says.
rotate_releases() {
    local dir=$1 link=$2 keep=$3 root cur target target_real
    root=$(resolve_dir "$dir") || return 0
    cur=$(resolve_dir "$link" 2>/dev/null) || cur=""
    target=$(rollback_default_target "$dir" "$link")
    target_real=""
    [ -z "$target" ] || target_real=$(resolve_dir "$target") || target_real=""
    releases_newest_first "$dir" | {
        n=0
        while IFS= read -r p; do
            n=$((n + 1))
            [ "$n" -gt "$keep" ] || continue
            real=$(resolve_dir "$p") || continue
            [ "$real" != "$cur" ] || continue
            [ "$real" != "$target_real" ] || continue
            [ "$(dirname "$real")" = "$root" ] || continue
            rm -rf "$real" && rel_log "rotated out ${p##*/}"
        done
    }
}
