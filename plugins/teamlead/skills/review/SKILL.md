---
name: review
description: Run a context-free review of a diff or ref range. Builds the hazard list, launches the context-free-reviewer with the model chosen by risk, runs the full test suite on a cheap executor, and handles blockers and delta rounds.
argument-hint: "[ref-range, default: uncommitted changes]"
allowed-tools: [Read, Glob, Grep, Bash, Agent]
---

# /teamlead:review

Range or diff: $ARGUMENTS (if empty, review the uncommitted changes plus any commits not yet on the shared branch).

The rules of the review cycle, round limits and model choice are in `${CLAUDE_PLUGIN_ROOT}/skills/teamlead/references/review-cycle.md`. Read it first; this command is the procedure.

## Steps

1. **Get the diff.** `git diff --stat` and the diff itself for the range. Note which files were touched and which tests read their source text (`grep -l '<file name>' <tests dir>/*`).
2. **Build the hazard list for this diff.** Only items that apply: races and double execution, transactions and partial failure, validation at the boundary, error paths, keys written in one place and read in another, rollback, security, data boundaries, anything on the project's change-type table. Write it as a short bullet list. Do not include your own conclusions about whether the change is correct.
3. **Launch the context-free-reviewer** (Agent tool, subagent `context-free-reviewer`). The brief contains: the diff or range, the hazard list, the test commands for the touched code, the forbidden git commands, and whether it may fix blockers. Pick the model by risk: top-tier for money, authentication, schema, deploy; mid-tier otherwise. At most 1 to 2 top-tier reviewers at once.
4. **Hand the full test suite to a cheap executor** (small model) as a brief: run the whole suite, report the final runner line and exit code. The reviewer must not run the full suite. The reviewer mutates files, so do not run the suite in the same tree while it works: start it after the reviewer's report, or forbid mutations for that window (`review-cycle.md`, "Keep working while review runs").
5. **While they run**, work on something independent. Do not wait idly.
6. **Handle the result.**
   - 🔴 blocker: the same reviewer fixes it (if the brief allowed it), then a new reviewer without context does a delta round: the fix diff, its callers, whether the blocker is closed, the affected tests and a mutation on the fixed spot. A full round again only if the fix touches more than 2 files or changes a schema, contract or design.
   - 🟡 note: goes into the report, not into the code.
7. **Stop rules.** A round with no 🔴 is the last one. If two rounds in a row fix the previous round's fixes, stop: decide the disputed point yourself in one go and replace further rounds with a live run.
8. **Verify yourself.** Run the shortest check that proves the fixes (the touched tests, then the primary signal) before reporting. A reviewer's report is a claim, not proof.

Report: rounds and their type, blockers found and how closed, notes, mutations that failed tests, the full-suite result with its exit code, what was not checked.
