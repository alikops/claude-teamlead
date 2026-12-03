#!/bin/bash
# SessionStart hook: puts the working state in front of the model before the
# first prompt: primer, last lessons, git state, current task file.
#
# Why the output is small. Since Claude Code 2.1.89, hook output longer than
# 10,000 characters is saved to a file, and the session gets the file path and
# a preview of the first 2,000 characters; the model is not asked to read the
# file. The rule covers plain stdout (measured as a whole) and each JSON field
# such as additionalContext (measured per field), and has no setting.
# Source: https://code.claude.com/docs/en/hooks
# A 24 KB start-hook output was seen to arrive as that short preview, so a long
# primer reached the session as almost nothing. This hook therefore budgets its
# whole output in CHARACTERS and keeps it under about 9,000, a safety margin
# below 10,000: 6000 primer + 1500 lessons + 1000 task + 300 git, plus a
# one-line title. Each cap covers its whole section: the heading, the body, the
# cut note and the primer warning.
#
# Sources (project file wins over the personal one):
#   primer   <project>/.claude/primer.md   else  ~/.claude/primer.md
#   lessons  <project>/.claude/lessons.md  else  ~/.claude/lessons.md
#   task     <project>/.claude/task.md
# Environment (positive integers; empty, non-numeric, negative or zero fall
# back to the default):
#   TEAMLEAD_PRIMER_MAX_LINES   primer line cap, default 100 (a warning line
#                               says how long the primer really is)
#   TEAMLEAD_PRIMER_MAX_CHARS   character cap, default 6000
#   TEAMLEAD_LESSONS_TAIL       how many last lessons to read, default 12
#   TEAMLEAD_LESSONS_MAX_CHARS  character cap, default 1500; when it cuts, the
#                               NEWEST lessons are kept, from a whole line
#   TEAMLEAD_TASK_MAX_CHARS     character cap for the task file, default 1000
# Deprecated: TEAMLEAD_PRIMER_MAX_BYTES, TEAMLEAD_LESSONS_MAX_BYTES and
# TEAMLEAD_TASK_MAX_BYTES. They still work, as a CHARACTER cap, only when the
# matching *_CHARS variable is unset. Use the *_CHARS names.
# git status is limited to 15 lines. A cut section carries one note line naming
# the full file. Caps cut by characters (python3 with UTF-8 decoding; without
# python3, head -c / tail -c, which never exceed the character cap).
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

# char_cap NEW_NAME OLD_NAME DEFAULT: the *_CHARS value when set; else the
# deprecated *_BYTES value when set (read as characters); else the default.
# An invalid value falls back to the default.
char_cap() {
  if [ "${!1+x}" = x ]; then
    num_or_default "${!1}" "$3"
  elif [ "${!2+x}" = x ]; then
    num_or_default "${!2}" "$3"
  else
    echo "$3"
  fi
}

primer_max=$(num_or_default "${TEAMLEAD_PRIMER_MAX_LINES:-}" 100)
lessons_tail=$(num_or_default "${TEAMLEAD_LESSONS_TAIL:-}" 12)
PRIMER_MAX_CHARS=$(char_cap TEAMLEAD_PRIMER_MAX_CHARS TEAMLEAD_PRIMER_MAX_BYTES 6000)
LESSONS_MAX_CHARS=$(char_cap TEAMLEAD_LESSONS_MAX_CHARS TEAMLEAD_LESSONS_MAX_BYTES 1500)
TASK_MAX_CHARS=$(char_cap TEAMLEAD_TASK_MAX_CHARS TEAMLEAD_TASK_MAX_BYTES 1000)
GIT_MAX_CHARS=300
GIT_MAX_LINES=15

# section MODE CAP HEADER POST LABEL: stdin -> stdout. Prints HEADER, then the
# body, then POST (a fixed trailer, may be empty), all within CAP characters.
# When the body does not fit it is cut and one note line "[cut by the hook:
# showed N of M chars; LABEL]" is added. MODE head keeps the start of the body
# and puts the note after it; MODE tail keeps the END of the body, starting at
# a whole line, and puts the note before it.
# Without python3 it falls back to head -c / tail -c (bounded, may cut a character).
section() {
  if command -v python3 >/dev/null 2>&1; then
    python3 -c '
import sys
mode, cap, header, post, label = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]
data = sys.stdin.buffer.read().decode("utf-8", "replace")
if data and not data.endswith("\n"):
    data += "\n"
head = header + "\n"
trail = (post + "\n") if post else ""
if len(head) + len(data) + len(trail) <= cap:
    out = head + data + trail
else:
    def note(shown):
        return "[cut by the hook: showed %d of %d chars; %s]\n" % (shown, len(data), label)
    avail = max(0, cap - len(head) - len(trail) - len(note(len(data))))
    if mode == "tail":
        text = data[len(data) - avail:] if avail else ""
        if avail and data[len(data) - avail - 1] != "\n":
            i = text.find("\n")
            if 0 <= i < len(text) - 1:
                text = text[i + 1:]
        out = head + note(len(text)) + text + trail
    else:
        text = data[:avail].rstrip("\n")
        text = text + "\n" if text else ""
        out = head + text + note(len(text)) + trail
sys.stdout.buffer.write(out.encode("utf-8"))
' "$@"
  else
    printf '%s\n' "$3"
    local avail=$(( $2 - ${#3} - ${#4} - 3 ))
    [ "$avail" -lt 0 ] && avail=0
    if [ "$1" = tail ]; then tail -c "$avail"; else head -c "$avail"; fi
    printf '\n'
    [ -n "$4" ] && printf '%s\n' "$4"
  fi
  return 0
}

echo "# Session context (teamlead session-context hook)"

primer=""
if [ -f "$proj/.claude/primer.md" ]; then primer="$proj/.claude/primer.md"
elif [ -f "$HOME/.claude/primer.md" ]; then primer="$HOME/.claude/primer.md"; fi
if [ -n "$primer" ]; then
  total=$(wc -l < "$primer" | tr -d ' ')
  warn=""
  if [ "$total" -gt "$primer_max" ]; then
    warn="[WARNING: the primer has $total lines against the rule of 100; showing the first $primer_max. Move closed topics to an archive file.]"
  fi
  echo
  head -n "$primer_max" "$primer" | section head "$PRIMER_MAX_CHARS" "## Primer ($primer)" "$warn" "full file: $primer"
fi

lessons=""
if [ -f "$proj/.claude/lessons.md" ]; then lessons="$proj/.claude/lessons.md"
elif [ -f "$HOME/.claude/lessons.md" ]; then lessons="$HOME/.claude/lessons.md"; fi
if [ -n "$lessons" ]; then
  echo
  tail -n "$lessons_tail" "$lessons" | section tail "$LESSONS_MAX_CHARS" "## Lessons, last $lessons_tail ($lessons)" "" "full file: $lessons"
fi

if git -C "$proj" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo
  gs=$(git -C "$proj" status --short 2>/dev/null || true)
  {
    echo "branch: $(git -C "$proj" rev-parse --abbrev-ref HEAD 2>/dev/null || echo '?')" | sed 's/^\(.\{0,60\}\).*/\1/'
    if [ -n "$gs" ]; then
      printf '%s\n' "$gs" | head -n "$GIT_MAX_LINES" | sed 's/^\(.\{0,80\}\).*/\1/'
      n=$(printf '%s\n' "$gs" | wc -l | tr -d ' ')
      if [ "$n" -gt "$GIT_MAX_LINES" ]; then echo "[+$((n - GIT_MAX_LINES)) more: git status]"; fi
    fi
  } | section head "$GIT_MAX_CHARS" "## git" "" "run git status"
fi

if [ -f "$proj/.claude/task.md" ]; then
  echo
  section head "$TASK_MAX_CHARS" "## Current task (.claude/task.md)" "" "full file: $proj/.claude/task.md" < "$proj/.claude/task.md"
fi
exit 0
