#!/bin/bash
# UserPromptSubmit hook: keeps the task contract in front of the model.
#   - If <project>/.claude/task.md exists: prints "[task file]" and its first
#     20 lines, then a byte cap (TEAMLEAD_TASK_REINJECT_MAX_BYTES, default
#     3000; cut at a UTF-8 character boundary, with a note naming the full file).
#   - Otherwise prints a one-line reminder of the work loop. Turn that off with
#     {"taskReinject": {"reminder": false}} in <project>/.claude/teamlead.json.
# Always exits 0: exit code 2 on this event would block the prompt.
set -u

TASK_MAX_BYTES=${TEAMLEAD_TASK_REINJECT_MAX_BYTES:-3000}
# empty, non-numeric or negative: use the default (a negative cap would lift the limit)
case $TASK_MAX_BYTES in ""|*[!0-9]*) TASK_MAX_BYTES=3000;; esac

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

if [ -f "$proj/.claude/task.md" ]; then
  echo "[task file]"
  head -n 20 "$proj/.claude/task.md" | cap_stream "$TASK_MAX_BYTES" "$proj/.claude/task.md"
  exit 0
fi

reminder_on=1
if [ -f "$proj/.claude/teamlead.json" ]; then
  reminder_on=$(python3 -c 'import json,sys
try:
    c = json.load(open(sys.argv[1]))
    r = c.get("taskReinject", {}).get("reminder", True)
    print(0 if r is False else 1)
except Exception:
    print(1)' "$proj/.claude/teamlead.json" 2>/dev/null || echo 1)
fi

if [ "$reminder_on" = "1" ]; then
  echo "[loop] first line = mode + verification · acceptance contract before work · size is judged after reading the code · a cause needs evidence · accept by running, not by report · non-trivial task: create .claude/task.md"
fi
exit 0
