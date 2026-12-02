# Review cycle

An author cannot see their own mistakes, and a review based on a "general
impression" is cheap and blind. The cycle here puts a fresh agent with no
context in front of the diff, aims it with a hazard list, and limits the number
of rounds so review does not become the work.

Back to the loop: [../SKILL.md](../SKILL.md). When review is triggered:
[modes-and-risk.md](modes-and-risk.md). Surface-specific hazards (payments,
async jobs, contracts, personal data): [surface-checklists.md](surface-checklists.md).
The reviewer agent and the `/teamlead:review` command ship with the plugin.

### The context-free reviewer

**Why.** Authors and executors share blind spots with the team lead who briefed
them. In one change a fresh reviewer found a blocker before release: a state
change did not clear derived texts, so two states were mixed on screen. The
authors had passed their own tests.

**How it works.**

1. The team lead builds a **hazard list** for this specific change.
2. A new agent receives only the diff (or the commit range) and the hazard list. It does NOT receive the team lead's conclusions, the plan's reasoning, or "I think it is fine".
3. The reviewer reads callers and neighbouring code as needed, runs the affected tests and its own mutations, and returns findings graded as blocker or note.
4. The full test suite is not the reviewer's job; a cheap agent runs it, but never while the reviewer is mutating files (see "Keep working" below).

**What it leads to.** Defects found before users see them. Cost: one round in
one incident took 17 to 32 minutes and 150 to 270 thousand tokens, which is why
rounds are limited.

**How to verify.** The review report answers each hazard, lists the mutations
it ran, and names which tests turned red.

### Building the hazard list

**Why.** "Please review" yields a style review. A list aimed at the change's
real risks yields a defect review.

**How it works.** Write the list from the IMPACT phase of the plan
([task-cycle.md](task-cycle.md)). Pick the items that apply:

- **Races and ordering:** two writers, retry, double trigger, event before its precondition.
- **Transactions:** half-applied state, rollback, partial failure.
- **Validation:** trusting client input, boundaries, empty and huge values.
- **Error paths:** swallowed errors, wrong status codes, messages that lie, a resource consumed on failure.
- **Key contracts:** the key the server stores versus the key the client sends; producers, consumers, serialisers, migrations on both read and write paths.
- **Rollback:** can this be undone? what state remains?
- **Data boundary:** does user data cross a line it must not (region, repository, fixtures, logs)? See [data-boundaries.md](data-boundaries.md).
- **Security:** authentication, authorisation, secrets in logs, injection.
- **Compatibility:** old clients, old data, running processes during restart.

Add one line of context per item: where to look. Do not add your opinion of
whether it is fine.

**What it leads to.** Targeted review. Cost: ten minutes writing the list,
which the IMPACT phase largely already contains.

**How to verify.** Remove the list and give it to a colleague: do they know where
to look?

### Choosing the reviewer's model

**Why.** The top-tier model is the most capable and the most expensive;
using it everywhere defeats delegation.

**How it works.** Use a top-tier model (e.g. Opus) for money, sign-in, database
schema and deployment. Use a mid-tier model (e.g. Sonnet) for everything else.
At most one or two top-tier reviewers at once.

**What it leads to.** Spend follows risk. Cost: mis-picking the tier for a risky
change; if in doubt, go up.

**How to verify.** The round's header states the model and the trigger that
justified it.

### Blockers and notes

**Why.** Without a severity line, reviews never end and trivia crowds out real
defects.

**How it works.**

- 🔴 **blocker:** visible to users, a lie about data, a security hole. Must be fixed.
- 🟡 **note:** style, "could be better". Goes into the report; not fixed in this change.

**What it leads to.** Rounds stay short. Cost: some imperfections ship, by
design.

**How to verify.** Each finding has a colour and a location; no 🟡 is fixed in
the same cycle.

### Rounds: who fixes, who checks, when to stop

**Why.** Reviews of reviews drift: round after round of changes to the previous
round's changes, each with new risk.

**How it works.**

1. After the first round, the **same reviewer** fixes each 🔴.
2. A **new** reviewer, again without context, checks.
3. Second and later rounds are **delta rounds**: the diff of the fix, its callers, and whether the specific 🔴 is closed. The reviewer runs the affected tests and one mutation on the fixed spot. A mid-tier model is enough.
4. A **full round** is repeated only if the fix is wider than 2 files, or changes the schema, a contract or the design.
5. A round with no 🔴 is the last.
6. If **two rounds in a row** are fixing the previous round's fixes, stop. Decide the disputed points yourself in one pass and replace further rounds with a live run. In one package a second "fixes of fixes" round was replaced this way by the coordinator's decision plus a live check.

**What it leads to.** Bounded cost and a clear exit. Cost: the final judgement
call is yours.

**How to verify.** The report records the number of rounds and the type of each
(full or delta).

### Keep working while review runs

**Why.** Waiting idle through a 20-minute round wastes the team lead's time.

**How it works.** Start the review in the background and continue another part
of the work. In parallel, a small-tier executor runs the whole test suite and
returns only the command, exit code, final summary line and names of failing
tests. Do not run the full suite while the reviewer is mutating files: a
concurrent full run once produced three false failures. If the reviewer is
mutating, run the full suite after its report, or forbid mutations for that
window. Re-check any failure individually, then rerun timer-flaky ones as a set.

**What it leads to.** Wall-clock time saved; no false reds from interference.
Cost: scheduling.

**How to verify.** The full-run result in the report is dated after the
reviewer's mutations ended.

### What review does not replace

**Why.** Review reads and reasons; it does not prove that a screen or a live
service works. Three review rounds on one chat feature missed a visible defect
that a single live question on a stand revealed.

**How it works.** After the cycle, still run the live signal from
[verification.md](verification.md). For model-dependent behaviour, one real
question on a stand.

**What it leads to.** Review plus a live signal. Cost: a final run.

**How to verify.** The report's Primary field cites the live check, not the
review.

### When the reviewer is wrong or the brief was

**Why.** A defect reported by a reviewer was passed to the owner before anyone
verified it by running. A brief had also widened a rule (see
[roles-and-delegation.md](roles-and-delegation.md)) and review did not catch the
widening, because the hazard list did not mention the rule.

**How it works.** Report a defect to the owner only after you reproduced it by
running. Put the rules that the brief states into the hazard list as "check that
this universal wording does not widen the rule".

**What it leads to.** Fewer false alarms, fewer silent rule changes. Cost: a
reproduction.

**How to verify.** Every finding relayed to the owner has a reproduction line.

### Review without subagents

**Why.** On claude.ai or in another agent there is no fresh agent to call.

**How it works.** Ask the owner for a new conversation (or open one), paste only
the diff and the hazard list, and ask for blockers and notes. Do not paste your
reasoning. If only one conversation exists, write down the hazards first, then
read the diff once as a stranger, hazard by hazard, before looking at your
notes.

**What it leads to.** A cheaper approximation of independent review. Cost: it is
weaker than a separate agent; say so in the report.

**How to verify.** The report says whether the reviewer had context.
