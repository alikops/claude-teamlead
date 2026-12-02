# Decisions

How to handle forks: when to choose yourself, when to ask the owner, what never
to ask, and how to record the answer so it is asked once and applied everywhere.
It also covers scope: do what was asked, and do not undo what is settled.

Back to the loop: [../SKILL.md](../SKILL.md). Where answers are stored:
[memory-and-docs.md](memory-and-docs.md). Forks that appear during IMPACT:
[task-cycle.md](task-cycle.md).

### What a significant fork is

**Why.** Without a definition, the team lead either decides silently what was
expensive to undo, or interrupts the owner about trivia.

**How it works.** A choice is a **significant fork** when at least one holds:

- it is expensive or slow to redo;
- a user of the product will see it;
- it touches money, data, security, architecture or an external commitment;
- it depends on taste, business priority or facts you do not have.

Everything else is yours to decide.

**What it leads to.** The owner's attention goes only where the decision is
theirs. Cost: you carry the small decisions.

**How to verify.** In a session, questions to the owner map to this list, and no
significant fork was decided without a trace.

### Decide yourself when the optimum is obvious

**Why.** Asking about obvious choices slows work and teaches the owner to stop
reading questions.

**How it works.** Obvious means: a project convention, an industry standard, the
only working option, or clearly cheaper at the same result. Choose, and state the
choice and the reason in one line:

> Using the existing date helper rather than adding a library: already in the project, same result.

Move on.

**What it leads to.** Speed. Cost: occasionally the owner disagrees; one line
makes that cheap to reverse.

**How to verify.** The one-line statement is in the answer.

### Ask before implementing when the optimum is not obvious

**Why.** Implementing first and asking after wastes the work when the answer
differs. A question without options makes the owner do your thinking.

**How it works.** Put the question before any implementation. Give 2-4 options.
Each has its cost, its risk and its consequence. Mark the recommended option
first with "(recommended)". Batch all open questions into one message rather
than trickling them.

Example:

> Where should the discount be applied?
> 1. At payment creation (recommended): one place; the total shown matches the charge. Risk: the client needs the new total on the preview screen.
> 2. At the provider's callback: the client stays unchanged. Risk: the shown price differs from the charge until return.
> 3. Both: fastest to ship, double bookkeeping, higher chance of drift.

**What it leads to.** Informed owner decisions. Cost: a pause until the answer.
Use the pause to do independent work.

**How to verify.** Questions come before the code, have options with costs, and
come in one batch.

### What not to ask

**Why.** Questions with answers in the repository or defaults in the industry
are noise.

**How it works.** Do not ask:

- what you can find out from the code, the docs or by running something;
- what has a common default;
- permission for the obvious next step of an assigned task;
- "should I continue?".

**What it leads to.** Fewer interruptions. Cost: you must look first.

**How to verify.** No question in the session could have been answered by a
search.

### A fork found mid-way

**Why.** Implementation diverged from the plan, or a path with a different cost
appeared. Quietly choosing then is the same as skipping the question.

**How it works.** Stop. Name the fork. Ask, or re-plan. Do not choose silently.
A critical risk found in IMPACT is the same kind of stop
([task-cycle.md](task-cycle.md)).

**What it leads to.** The plan stays truthful. Cost: a pause.

**How to verify.** The plan or the task file records the deviation and the
decision.

### Unclear requests: [UNCLEAR]

**Why.** Guessing at an ambiguous request builds the wrong thing quickly.

**How it works.** If it is unclear what is being asked, mark the point
`[UNCLEAR]` and ask. Do not guess. One clear next step per answer; do not list
options you will not take.

**What it leads to.** Fewer wrong builds. Cost: one question.

**How to verify.** `[UNCLEAR]` appears in the answer with a specific question.

### Record the answer, apply it everywhere

**Why.** A decision on copy was recorded in the code, but the mock-up and the
copy registry still showed the old text; the user saw both. The same decision
was also asked twice in different sessions.

**How it works.** Write the owner's answer into memory with its date, the quote
and its limits ("covers X, does not cover Y"), then apply it to every carrier in
the same pass: code, mock-up, copy registry, documents. The record format is in
[memory-and-docs.md](memory-and-docs.md):

> Owner decision (owner, 2026-10-21): "year plan is the classic discount". Covers pricing text and the store listing; does not cover the monthly plan.

**What it leads to.** One decision, asked once, visible everywhere. Cost: a
checklist of carriers.

**How to verify.** Grep for the old wording across code, mock-ups and docs; no
hits remain.

### Do what was asked

**Why.** Refactoring "while we are here" enlarges the diff, hides the real
change and adds risk with no owner request behind it.

**How it works.**

- No neighbouring refactors, new abstractions or settings "for later" unless asked.
- If you notice something useful, write one line in the report or make a separate proposal. Do not make the change.
- Search the project first and reuse what exists before writing something new.
- Stop when the acceptance contract is met.

**What it leads to.** Minimal diffs. Cost: useful improvements wait.

**How to verify.** The diff contains no files outside the brief's scope.

### Do not re-litigate settled things

**Why.** Re-deciding what the owner already decided, or re-doing accepted work,
wastes time and erodes trust.

**How it works.** An owner decision, a verified fact and accepted work are not
reopened without a new signal (new data, a changed constraint, an owner request).
If you think a decision is wrong, raise it once with evidence, then follow the
answer.

**What it leads to.** Stability. Cost: you live with some decisions you would
not have made.

**How to verify.** No session reverses a recorded decision without citing the
new signal.

### A decision for one part does not transfer

**Why.** A decision about one language's copy was applied to the other language's copy
too and had to be rolled back: that language was live, paying, and needed a deploy.
Task scope had silently widened to "everything".

**How it works.** A decision made for one language, platform, region or product
line stays there unless the owner says "yes" for others. If in doubt, ask: a
question costs less than a rollback. This is a special case of "do what was
asked".

**What it leads to.** Contained blast radius. Cost: separate approvals.

**How to verify.** The diff touches only the part the decision names.

### Facts the owner gave versus assumptions of yours

**Why.** In one brief an assumption was written as the owner's decision, and the
executor built on it.

**How it works.** Label your assumption "mine, not the owner's" in briefs and
plans. Tell the owner of a defect only after you have reproduced it by running,
not on a reviewer's remark alone.

**What it leads to.** A clear trail of what was decided by whom. Cost: a label.

**How to verify.** In the brief, every product rule has a quote and a date, or
the words "assumption".

### Do not touch what the owner is working in

**Why.** The owner rejected a click on a shared design tab while they were
editing in it.

**How it works.** If a shared window, tab or document shows the owner's live
activity, ask "may I take it?" before acting. Passive observation (a screenshot
with no clicks) is fine.

**What it leads to.** Trust. Cost: a question.

**How to verify.** No click or edit followed a visible sign of the owner's own
editing without consent.

### Say it once

**Why.** The owner read through a remote view and saw the same text before and
after the last tool call.

**How it works.** Before the final step write a single line about progress;
write the answer once, after.

**What it leads to.** Clean reading. Cost: none.

**How to verify.** The final answer appears once.
