---
name: done
description: Close a task. Writes the completion report with primary and secondary signals, records a lesson if there was a mistake or correction, updates the primer, deletes the task file, and offers a commit of the task's own paths.
allowed-tools: [Read, Glob, Grep, Bash, Write, Edit]
---

# /teamlead:done

Close the current task. Rules for what counts as done are in `${CLAUDE_PLUGIN_ROOT}/skills/teamlead/references/verification.md`; rules for the primer and the lessons log are in `${CLAUDE_PLUGIN_ROOT}/skills/teamlead/references/memory-and-docs.md`. Read what you need from them; do not restate them.

## Steps

1. **Read `.claude/task.md`** and check each acceptance criterion by running something now, not from memory. A criterion you cannot run is reported as not verified.
2. **Write the report.** For a non-trivial task:
   - What changed and why
   - Root cause (with the evidence)
   - **Primary signal:** met / not met / partial
   - **Secondary signal:** which checks were run, with the result lines
   - Docs and memory: updated / not needed / need review
   - Residual risks
   - Commit message

   If only secondary signals were checked, say the validation is partial. In Solo mode the report is 2 to 4 lines: what changed, how it was checked, what is left.
3. **Lessons.** If there was a mistake or a correction from the owner during the task, append one line to `.claude/lessons.md` in the format `[YYYY-MM-DD] | what went wrong | rule for next time` (get the date from `date -u`). An owner decision goes to memory or the plan with its date.
4. **Primer.** Update `.claude/primer.md`: done, next step, blockers. Keep it under 100 lines; rewrite, do not append forever.
5. **Delete `.claude/task.md`.**
6. **Offer the commit.** Show `git status --short`. Propose a commit of this task's own paths only (`git commit -- <paths>`; no `git add -A`, no stash, no reset: other sessions may be working in the tree). Commit only if the owner says so. Push and deploy are separate steps that need the owner's word.
