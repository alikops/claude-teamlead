#!/usr/bin/env bash
# Install the versioned git hooks into a repository. Idempotent.
#
# Why: git does not version hooks. "Copy them to .git/hooks" lives in a README,
# gets forgotten, and the guard stays off until someone notices. In one
# incident a leak check sat unused for weeks because the line telling people to
# copy the hook was the only thing that installed it. deploy.sh therefore runs
# this script every time.
#
# Usage:
#   install_hooks.sh            install or update
#   install_hooks.sh --check    only verify; non-zero if something is stale
#
# Environment:
#   HOOKS_REPO   repository to install into (default: the current directory's repo)
#   HOOKS_SRC    directory with the hooks (default: git-hooks/ next to this script)
#
# Target: core.hooksPath if set, else the repository's common hooks directory
# (shared by all worktrees). A hook installed by hand is kept as <name>.local.bak.
set -uo pipefail

usage() { echo "usage: install_hooks.sh [--check]   (environment: HOOKS_REPO, HOOKS_SRC)"; }
# Anything but no argument or --check changes nothing: asking for help must not install.
MODE=install
if [ $# -gt 0 ]; then
    case "$1" in
        --check) MODE=check ;;
        -h|--help) usage; exit 0 ;;
        *) usage >&2; echo "install_hooks: unknown argument \"$1\"; nothing was changed" >&2; exit 2 ;;
    esac
    [ $# -eq 1 ] || { usage >&2; echo "install_hooks: too many arguments; nothing was changed" >&2; exit 2; }
fi

SELF_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
SRC=${HOOKS_SRC:-$SELF_DIR/git-hooks}
REPO=$(git -C "${HOOKS_REPO:-.}" rev-parse --show-toplevel 2>/dev/null) || { echo "install_hooks: not a git repository" >&2; exit 2; }
[ -d "$SRC" ] || { echo "install_hooks: no hooks directory $SRC" >&2; exit 2; }

hp=$(git -C "$REPO" config --get core.hooksPath || true)
if [ -n "$hp" ]; then
    case "$hp" in /*) DST=$hp ;; *) DST="$REPO/$hp" ;; esac
else
    common=$(cd "$REPO" && cd "$(git rev-parse --git-common-dir)" && pwd)
    DST="$common/hooks"
fi

if [ "$MODE" = check ]; then
    stale=0
    for src in "$SRC"/*; do
        cmp -s "$src" "$DST/$(basename "$src")" || { echo "not installed or stale: $(basename "$src")" >&2; stale=1; }
    done
    [ "$stale" = 0 ] && echo "hooks are current: $DST"
    exit "$stale"
fi

mkdir -p "$DST" || exit 2
changed=0
for src in "$SRC"/*; do
    name=$(basename "$src")
    dst="$DST/$name"
    cmp -s "$src" "$dst" && continue
    if [ -f "$dst" ] && [ ! -f "$dst.local.bak" ]; then
        cp -p "$dst" "$dst.local.bak" && echo "  previous $name kept as $name.local.bak"
    fi
    cp "$src" "$dst" || exit 2
    chmod +x "$dst" || exit 2
    echo "  installed $name"
    changed=1
done
[ "$changed" = 1 ] || echo "  hooks already current"
echo "  hooks directory: $DST"
exit 0
