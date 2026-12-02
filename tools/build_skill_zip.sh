#!/usr/bin/env bash
# Build dist/teamlead-skill.zip: the core skill packaged for upload to claude.ai
# (Settings -> Capabilities -> Skills). The zip holds one folder, teamlead/,
# with SKILL.md and references/. Hooks, agents and slash commands do not work
# outside Claude Code, so they are not packaged.
#
# Fails closed: the leak guard runs on the whole repo first, and any finding or
# config error stops the build. Extra arguments go to the guard
# (e.g. --no-denylist in CI, where the private denylist is absent).
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
skill_dir="$root/plugins/teamlead/skills/teamlead"
out_dir="$root/dist"
out="$out_dir/teamlead-skill.zip"

usage() { echo "usage: tools/build_skill_zip.sh [--no-denylist]" >&2; }
guard_args=()
for arg in "$@"; do
    case "$arg" in
        --no-denylist) guard_args+=("$arg") ;;
        -h|--help) usage; exit 0 ;;
        *) usage; exit 2 ;;
    esac
done

[ -f "$skill_dir/SKILL.md" ] || { echo "build_skill_zip: $skill_dir/SKILL.md not found" >&2; exit 2; }

"$root/tools/check_public.sh" --quiet ${guard_args[@]+"${guard_args[@]}"}

mkdir -p "$out_dir"
rm -f "$out"
python3 - "$skill_dir" "$out" <<'PY'
import re, sys, zipfile
from pathlib import Path

skill_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
text = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
if not m:
    sys.exit("build_skill_zip: SKILL.md has no YAML frontmatter")
front = m.group(1)
for key in ("name", "description"):
    if not re.search(rf"^{key}:\s*\S", front, re.M):
        sys.exit(f"build_skill_zip: frontmatter is missing '{key}'")

skip_names = {".DS_Store"}
skip_dirs = {"__pycache__", "node_modules"}
count = 0
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for path in sorted(skill_dir.rglob("*")):
        rel = path.relative_to(skill_dir.parent)
        if path.is_dir() or path.name in skip_names or skip_dirs & set(rel.parts):
            continue
        z.write(path, rel.as_posix())
        count += 1
print(f"build_skill_zip: {count} file(s) -> {out}")
PY
