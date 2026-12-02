# The task cycle

Observe first, change second. The cycle has six phases. The mode decides how
formally each one is written down, so a one-line text fix does not produce
seven files and a payment change does not skip the impact analysis.

Back to the loop: [../SKILL.md](../SKILL.md). Which mode to use:
[modes-and-risk.md](modes-and-risk.md). Diagnosis rules used in DISCOVERY:
[diagnostics.md](diagnostics.md).

### The six phases

**Why.** One outside methodology required all seven of its phases, with
artefacts, for every task. For small edits that is seven empty files; for money
the missing step was the one that mattered: the impact analysis *before* code,
rather than a hazard list after it.

**How it works.**

| Phase | Content |
|---|---|
| **INTAKE** | The task in your own words; the acceptance contract; open questions; history (who tried what, what was rejected) |
| **DISCOVERY** | Every file on the touched path; causes proven with evidence (a line, a log, a reproduction) |
| **SOLUTION** | Steps with files; alternatives considered |
| **IMPACT** | What will break, including callers you do not change; compatibility; blast radius; risks as critical / major / minor |
| **SIMULATION** | Scenarios and event order. Mandatory for money, concurrency and migrations |
| **IMPLEMENTATION** | Code per plan; any deviation reported with its reason |

Where each phase lives, by mode:

| Mode | Phases | Where they live |
|---|---|---|
| Solo | INTAKE and DISCOVERY in your head; one line in the answer: what you read and the cause with evidence | Nowhere |
| Solo + reviewer | INTAKE, DISCOVERY, SOLUTION and IMPACT written inside the brief to the executor. The IMPACT section doubles as the reviewer's hazard list | The brief |
| Team | All phases as artefacts | A plans directory in the repository, e.g. `plans/<date>-<task>/` |

**What it leads to.** The impact analysis happens before code. The cost is
planning time in Team mode, which is the point.

**How to verify.** In Team mode the plan directory holds the phase artefacts. In
Solo + reviewer the brief contains an IMPACT block. In Solo there is a single
"read X, cause is Y because Z" line.

### Risk levels and what they block

**Why.** Not every risk found in IMPACT deserves a stop, and not every one can
be waved through.

**How it works.**

| Level | Meaning | Effect |
|---|---|---|
| **critical** | Data loss, money error, security hole, broken contract for shipped clients | Stop. Re-issue the plan before any code |
| **major** | Visible regression risk, wide blast radius, hard to undo | Continue only with the owner's confirmation |
| **minor** | Cosmetic or easily fixed | Write it down and move on |

Write the level next to each risk in the IMPACT section. A critical risk that
turns up mid-implementation is a fork found midway: stop and re-plan
([decisions.md](decisions.md)).

**What it leads to.** Stops happen where they should. Cost: a halted task when
a critical risk appears, which is cheaper than shipping it.

**How to verify.** Each IMPACT list has levels; no "critical" item is open at
implementation start.

### Simulation

**Why.** Money, concurrency and migrations fail on ordering: a webhook arriving
before the redirect, two workers claiming the same job, a migration run twice.
These are not visible by reading a diff.

**How it works.** Before code, list the scenarios and walk the events in order
for each. For a payment: success, duplicate notification, notification before
return, return without notification, 100 percent discount, refund. For a job:
worker crash mid-way, restart, double trigger, timeout. For a migration: empty
table, large table, rerun, rollback. Write the expected state after each.

**What it leads to.** The reviewer's hazard list is concrete. Cost: an hour for
a payment change, which the first double-charge would exceed.

**How to verify.** The simulation scenarios reappear as tests or as live
checks; each scenario has an observed result, not just an expected one.

### The task file

**Why.** In a long session the rules and the contract fade; after context
compaction or a restart, a new context does not know which phase you were in.

**How it works.** Before a non-trivial task, the team lead writes
`.claude/task.md` in the project, outside version control (add it to the ignore
list). Ten to fifteen lines: the mode, the acceptance contract, the current
phase. Move the phase as work advances. Delete the file when the task is done.

Example:

```markdown
# Task: promo code field at checkout
Mode: Team (trigger: money; crosses client, server, payment)
Phase: IMPLEMENTATION (2 of 3 executors done)

Acceptance:
1. Valid code lowers the total on the payment screen (primary)
2. 100 percent code takes the same fulfilment path as a paid order (primary)
3. Invalid code shows an error and the code is not consumed (primary)
4. Endpoint tests pass, exit 0 (secondary)

Plan: plans/2026-03-14-promo-code/
Executors: A client form (done), B endpoint (done), C reconcile job (running)
Open: owner to confirm expiry rules (asked, no answer yet)
```

A session-start hook prints this file at the start and on resume. A
prompt-submit hook prints its first 20 lines with every prompt, or one reminder
line when no file exists. The hooks are shipped in `${CLAUDE_PLUGIN_ROOT}/hooks/`
and described in the repository README; the install steps and the
exact scripts are not repeated here. Hook details and the memory these hooks
read: [memory-and-docs.md](memory-and-docs.md).

Keep lines short. The hook limits the number of lines, not their length; a
file with 300-character lines inflates every prompt.

**What it leads to.** Mode and contract are in front of the model on every turn
and survive compaction and restart. Cost: you have to keep the file true.

**How to verify.** With a task file present, run the prompt hook script by hand
(see its README entry) and see the file's first lines printed. Without one, it
prints the one-line reminder. After finishing, `ls .claude/task.md` finds
nothing.

### Plans directory (Team mode)

**Why.** Large work spans many sessions and executors; the state must be on
disk, not in a conversation.

**How it works.** `plans/<date>-<task>/` holds one short file per phase (intake,
discovery, solution, impact, simulation) and a status file: done, next step,
blockers. Short templates are enough; the point is that a fresh session can
resume from the files. Executor briefs point at the relevant phase files rather
than repeating them.

**What it leads to.** Work survives a lost conversation. Cost: files to
maintain; when the work is done, move conclusions into the project's rules or
memory and archive the directory.

**How to verify.** Open the status file in a fresh session; can you state the
next step without asking?

### History and prior attempts (INTAKE)

**Why.** A rejected approach gets proposed again by a new session, and an
owner decision gets re-asked.

**How it works.** In INTAKE, search the plans directory, memory and recent
commits for earlier attempts and decisions on the same topic. Record: who tried
what, what was rejected, why. If an owner decision applies, quote it with its
date ([decisions.md](decisions.md)).

**What it leads to.** No repeated dead ends, no re-asked questions. Cost: a few
minutes of searching.

**How to verify.** The INTAKE notes cite what was found (or state that
nothing was found).
