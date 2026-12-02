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
#   TEAMLEAD_PRIMER_MAX_BYTES  byte cap applied after the line cap, default 30000
#   TEAMLEAD_LESSONS_MAX_BYTES byte cap for the lessons section, default 8000
#   TEAMLEAD_TASK_MAX_BYTES    byte cap for the task file, default 8000
# A cut section ends with one note line naming the full file. Caps cut at a
# UTF-8 character boundary (python3; without it, head -c).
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

PRIMER_MAX_BYTES=${TEAMLEAD_PRIMER_MAX_BYTES:-30000}
LESSONS_MAX_BYTES=${TEAMLEAD_LESSONS_MAX_BYTES:-8000}
TASK_MAX_BYTES=${TEAMLEAD_TASK_MAX_BYTES:-8000}
# empty, non-numeric or negative: use the default (a negative cap would lift the limit)
case $PRIMER_MAX_BYTES in ""|*[!0-9]*) PRIMER_MAX_BYTES=30000;; esac
case $LESSONS_MAX_BYTES in ""|*[!0-9]*) LESSONS_MAX_BYTES=8000;; esac
case $TASK_MAX_BYTES in ""|*[!0-9]*) TASK_MAX_BYTES=8000;; esac

# cap_stream MAX_BYTES FULL_PATH: stdin -> stdout, at most MAX_BYTES, cut at a
# UTF-8 character boundary, followed by one note line naming the full file.
# Without python3 it falls back to head -c (bounded, may cut a character).
cap_stream() {
  python3 -c '
import sys
cap, name = int(sys.argv[1]), sys.argv[2]
data = sys.stdin.buffer.read()
out = sys.stdout.buffer
if len(data) <= cap:
    out.write(data)
else:
    text = data[:cap].decode("utf-8", "ignore")
    out.write((text.rstrip("\n") + "\n").encode("utf-8"))
    note = "[truncated by the hook: showed %d of %d bytes; full file: %s]\n" % (len(text.encode("utf-8")), len(data), name)
    out.write(note.encode("utf-8"))
' "$1" "$2" 2>/dev/null || head -c "$1"
}

echo "# Session context (teamlead session-context hook)"

primer=""
if [ -f "$proj/.claude/primer.md" ]; then primer="$proj/.claude/primer.md"
elif [ -f "$HOME/.claude/primer.md" ]; then primer="$HOME/.claude/primer.md"; fi
if [ -n "$primer" ]; then
  total=$(wc -l < "$primer" | tr -d ' ')
  echo
  echo "## Primer ($primer)"
  head -n "$primer_max" "$primer" | cap_stream "$PRIMER_MAX_BYTES" "$primer"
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
  tail -n "$lessons_tail" "$lessons" | cap_stream "$LESSONS_MAX_BYTES" "$lessons"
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
  cap_stream "$TASK_MAX_BYTES" "$proj/.claude/task.md" < "$proj/.claude/task.md"
fi
exit 0
