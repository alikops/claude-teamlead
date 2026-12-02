#!/bin/bash
# SessionStart hook: puts the working state in front of the model before the
# first prompt: primer, last lessons, git state, current task file.
#
# Sources (project file wins over the personal one):
#   primer   <project>/.claude/primer.md   else  ~/.claude/primer.md
#   lessons  <project>/.claude/lessons.md  else  ~/.claude/lessons.md
#   task     <project>/.claude/task.md
# Environment:
#   TEAMLEAD_PRIMER_MAX_LINES  primer cap, default 150 (a warning line is
#                              printed when the primer is cut)
#   TEAMLEAD_LESSONS_TAIL      how many last lessons to show, default 12
# Always exits 0: missing context must never block a session.
set -u

input=""
if [ ! -t 0 ]; then input=$(cat 2>/dev/null || true); fi

proj="${CLAUDE_PROJECT_DIR:-}"
if [ -z "$proj" ] && [ -n "$input" ]; then
  proj=$(printf '%s' "$input" | python3 -c 'import json,sys
try:
    d = json.load(sys.stdin)
    print(d.get("cwd") or "" if isinstance(d, dict) else "")
except Exception:
    pass' 2>/dev/null || true)
fi
[ -z "$proj" ] && proj="$PWD"

num_or_default() {
  case "$1" in
    ''|*[!0-9]*) echo "$2" ;;
    *) if [ "$1" -gt 0 ]; then echo "$1"; else echo "$2"; fi ;;
  esac
}
primer_max=$(num_or_default "${TEAMLEAD_PRIMER_MAX_LINES:-}" 150)
lessons_tail=$(num_or_default "${TEAMLEAD_LESSONS_TAIL:-}" 12)

echo "# Session context (teamlead session-context hook)"

primer=""
if [ -f "$proj/.claude/primer.md" ]; then primer="$proj/.claude/primer.md"
elif [ -f "$HOME/.claude/primer.md" ]; then primer="$HOME/.claude/primer.md"; fi
if [ -n "$primer" ]; then
  total=$(wc -l < "$primer" | tr -d ' ')
  echo
  echo "## Primer ($primer)"
  head -n "$primer_max" "$primer"
  if [ "$total" -gt "$primer_max" ]; then
    echo "[WARNING: primer truncated to the first $primer_max of $total lines. Trim it: keep it under 100 lines.]"
  fi
fi

lessons=""
if [ -f "$proj/.claude/lessons.md" ]; then lessons="$proj/.claude/lessons.md"
elif [ -f "$HOME/.claude/lessons.md" ]; then lessons="$HOME/.claude/lessons.md"; fi
if [ -n "$lessons" ]; then
  echo
  echo "## Lessons, last $lessons_tail ($lessons)"
  tail -n "$lessons_tail" "$lessons"
fi

if git -C "$proj" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo
  echo "## git ($proj)"
  echo "branch: $(git -C "$proj" rev-parse --abbrev-ref HEAD 2>/dev/null || echo '?')"
  git -C "$proj" status --short 2>/dev/null | head -n 20
fi

if [ -f "$proj/.claude/task.md" ]; then
  echo
  echo "## Current task (.claude/task.md)"
  cat "$proj/.claude/task.md"
fi
exit 0
