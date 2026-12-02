---
name: task
description: Start a non-trivial task. Restates it, reads the touched code, picks the mode from risk triggers, writes the acceptance contract and the task file, and answers with the mode and verification line first.
argument-hint: "<task description>"
allowed-tools: [Read, Glob, Grep, Bash, Write]
---

# /teamlead:task

Task: $ARGUMENTS

Do INTAKE in one pass. The rules are in the references; read the two you need and do not restate them:

- `${CLAUDE_PLUGIN_ROOT}/skills/teamlead/references/modes-and-risk.md` (risk triggers, the three modes)
- `${CLAUDE_PLUGIN_ROOT}/skills/teamlead/references/task-cycle.md` (phases, the task file)

## Steps

1. **Restate** the task in two sentences. If it is unclear what is being asked, mark `[UNCLEAR]` and ask the owner before anything else.
2. **Read the touched path** before judging size: search first, then read the needed fragments. If the path is wide, delegate the reading to one executor with a brief instead of reading ten files yourself.
3. **Pick the mode** by the risk triggers, after reading the code, not before. A mode can be raised later, never lowered. If you start in a lower mode and the change reaches money, data boundaries, schema or release, say so in one line and continue in the higher mode.
4. **Write the acceptance contract**: 3 to 5 observable pass/fail criteria. At least one is a primary signal (what the user of the product sees or the runtime output).
5. **Write `.claude/task.md`** from `${CLAUDE_PLUGIN_ROOT}/templates/task.md` (mode, verification, risk triggers, phase, contract; at most 15 lines). If one already exists, show it and ask whether this replaces it.
6. **Answer** with the first line:

   `Mode: <Solo | Solo + reviewer | Team> · Verification: <how it will be checked>`

   Then: the contract, the plan in a few steps (who does what), open questions that are real forks (cost, risk, consequence for each option; recommended option first). Do not ask about things that can be found by running something.

Do not start implementing until the contract is written. When the work is accepted, `/teamlead:done` closes the task and removes the file.
