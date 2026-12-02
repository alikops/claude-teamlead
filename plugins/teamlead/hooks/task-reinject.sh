#!/bin/bash
# UserPromptSubmit hook: keeps the task contract in front of the model.
#   - If <project>/.claude/task.md exists: prints "[task file]" and its first
#     20 lines.
#   - Otherwise prints a one-line reminder of the work loop. Turn that off with
#     {"taskReinject": {"reminder": false}} in <project>/.claude/teamlead.json.
# Always exits 0: exit code 2 on this event would block the prompt.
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

if [ -f "$proj/.claude/task.md" ]; then
  echo "[task file]"
  head -n 20 "$proj/.claude/task.md"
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
