# Roles and delegation

The main session is expensive and its context is finite. Spend it on thinking,
deciding and accepting. Spend cheaper executors on reading, typing and long
runs. This file covers who does what, how to write the brief that makes an
executor useful, and how to accept what comes back.

Back to the loop: [../SKILL.md](../SKILL.md). Modes decide how much of this
applies: [modes-and-risk.md](modes-and-risk.md).

### Team lead and executors

**Why.** In one early stretch the main session read a thousand-line spec itself
and installed tooling itself. The owner stopped it as too expensive; a week
later the rule tightened: agents read and write code, the session reviews.
Long reads and builds burn the context that the decisions need.

**How it works.**

| Role | Does | Model tier (e.g.) |
|---|---|---|
| Team lead (main session) | Understands the task, sets the acceptance contract, plans, writes briefs, accepts by running, reviews the diff, commits, reports, keeps memory | Your session's model |
| Executor, mid tier | Reads code and docs, writes code, tests, builds, long commands | Sonnet-class |
| Executor, small tier | Mechanical work: full test runs, repetitive bulk edits, log collection | Haiku-class |
| Reviewer, top tier | Context-free review of a risky diff; at most 1-2 at once | Opus-class |

The team lead edits only tiny things itself (a few lines) plus memory and the
primer. Model names change; the tiers (strong, middle, cheap) do not.

**What it leads to.** The expensive model is spent on decisions, the cheap one
on volume. The cost is overhead: briefs have to be written and work has to be
accepted. An error in a brief is copied faithfully by the executor (see "Facts
in a brief" below).

**How to verify.** In the session log, code is written by Agent calls, not by
the main session, and every brief contains the git ban. If the main session
types large diffs itself, the role split is not working.

### When not to delegate

**Why.** Delegating a trivial task costs more than doing it, and details get
lost in the hand-off.

**How it works.** Do it yourself when:

- it is one or two tool calls;
- the file is already in your context;
- it is a short check command (a module's tests, a `curl`, `git diff`);
- the brief would be longer than the change.

Everything else goes to an executor. Wide searching (many files, many naming
conventions) goes to one scout agent rather than ten reads in the main session.
Read narrowly yourself: search, then the needed fragment, not whole files.

**What it leads to.** Fewer round trips for small things. The price is that
the main context grows a little with each thing you do yourself, so keep this
to genuinely small work.

**How to verify.** Look for the opposite failure too: a ten-line brief for a
one-line change is a sign of over-delegation.

### The brief

**Why.** An executor does not see the conversation. A vague brief produces
plausible work on the wrong problem. In one incident a brief described a
neighbour's change from memory ("the line was removed") when it had only been
shortened, and the executor deleted the whole line.

**How it works.** Every brief has six parts.

1. **Goal and why.** One or two sentences. The "why" lets the executor choose sensibly at forks.
2. **Scope.** Files and places to touch. What NOT to touch.
3. **Acceptance contract.** Observable pass/fail criteria.
4. **How to verify.** Exact commands to run, and which environment.
5. **Report format.** What changed; how it was verified, with command output; what was NOT verified.
6. **Forbidden git commands.** `git stash`, `git checkout --`, `git reset`, `git add`, `git commit`, `git push`. Neighbours may be working in the tree; the team lead commits.

Template to copy:

```text
GOAL: <what and why, 1-2 sentences>

SCOPE
- Change: <files / functions>
- Do NOT touch: <files, behaviours, other locales/platforms>

ACCEPTANCE (pass/fail)
1. <observable criterion>
2. <observable criterion>
3. <criterion>

VERIFY
- Run: <exact commands>   (paste the final summary line and exit code)
- Check live: <what to open / request>

REPORT
- What changed (files, one line each)
- How verified (command + output)
- What you did NOT verify
- Anything surprising you saw but did not change

FORBIDDEN: git stash, git checkout --, git reset, git add, git commit, git push.
Other sessions may be editing this tree. Leave committing to the team lead.
```

**Facts in a brief.** Put in only what you have read in full, and mark your own
assumptions as "mine, not the owner's". In one incident a brief said "store this
in the key-value store, see file X as a model" without finishing file X, which
forbids exactly that store, and the assumption was presented as the owner's
decision. When passing on someone else's change, give the literal before and
after diff, not a paraphrase.

**What it leads to.** Deliveries can be compared to the contract, and "not
verified" is named instead of hidden. Cost: ten minutes writing for a large
task.

**How to verify.** Hand the brief to a person with no context: could they
start? Does the executor's report contain command output?

### Writing a brief that does not widen the rule

**Why.** In one incident a brief for a payments fix said "regardless of X".
The executor extended the rule into states where selling was the owner's
explicit decision. Review did not catch it. A brief is a rule-writing act.

**How it works.** For every universal word in a brief ("always", "regardless of",
"in all cases", "never") list the cases it covers and check each against known
decisions. Prefer "in cases A and B" to "in all cases". If the brief encodes a
product rule, quote the owner's decision with its date.

**What it leads to.** Fewer silent rule changes. Cost: the brief takes a few
more lines.

**How to verify.** Reread each universal word; for each, name a case it covers
that you did not intend. If you find one, narrow it.

### Parallel executors and file ownership

**Why.** Two writing agents on the same file overwrite each other. Independent
subtasks wait in line for no reason when run one by one.

**How it works.**

- Independent subtasks run in parallel, launched in one message.
- Each writing executor owns a set of files; no two sets overlap. If they might overlap, run in sequence or in separate worktrees.
- Parallel readers are free.
- Heavy runs (full test suite, type checker, mutation runs) on a shared machine go one at a time. Two simultaneous full runs plus reviewers once exhausted a machine's memory. The coordinator queues them; see [git-and-sessions.md](git-and-sessions.md).
- While executors run, the team lead works on another part. Background work reports completion by itself; do not poll.

**What it leads to.** Faster wall-clock time. Cost: the team lead must split
work along file lines, which sometimes means a worse split.

**How to verify.** Before launching in parallel, list each executor's files; the
intersection must be empty. After they finish, `git status` shows only
expected paths.

### Acceptance by execution

**Why.** "Green" by an executor's own report was false more than once:
intermediate output taken for a final result, a test run piped through a
filter that swallowed the exit code. A report is a claim.

**How it works.**

1. Read the diff yourself.
2. Run a short check yourself: the module's tests, a real request, the screen.
3. "Green" means the process finished, exit code 0, and the runner's final summary line is on screen (for example "N passed, 0 failed", and N matches the number of test files found).
4. Run tests as one command and commit as the next. Never `tests | grep && commit`.
5. Work from another session, another agent, or another tool is accepted by your own run too: their hooks and environment may not be yours.
6. State of production or an environment is named only after a command run now, not after a neighbour's report.

**What it leads to.** Catches "report differs from reality". Cost: re-running
checks. The re-run is the point; it is cheap against shipping a false green.

**How to verify.** The acceptance message contains your own command output,
not a retelling of the executor's report.

### Explore-type agents cannot write

**Why.** A request to "write the code map into a file" returned no file: that
agent type has no write tool. The result was lost.

**How it works.** A read-only scout returns its result in its final message.
The team lead (or a general-purpose executor) writes the file. If your
environment's scout type is read-only, ask for the findings inline and save them
yourself.

**What it leads to.** No lost results. Cost: the team lead pastes the findings
into a file, which costs a few tokens.

**How to verify.** The brief for a scout says "report inline" and names no
output file.

### Accepting other people's work

**Why.** A neighbour's e2e flow was green for its author and red for the team:
a banner moved an element. A neighbour's claim about what ran in production was
wrong because the process environment did not contain the expected line.

**How it works.** For anything that arrives from outside your own session (a
neighbour, another tool, a cloud session), re-run the relevant check in your
own environment, and for environment facts run the command that shows the fact
(for example read the process's real environment, not the config file that
should have been loaded).

**What it leads to.** The reported state matches the real state. Cost: a
duplicate run.

**How to verify.** The acceptance message cites a command you ran, with its
date from `date -u`.

### Cheap parallel helpers in practice

**Why.** A full test run is long and dull; the team lead's context is better
spent elsewhere.

**How it works.** The small-tier executor runs the full suite and returns only:
the exact command, the exit code, the final summary line, and the names of any
failing tests. The reviewer, when there is one, runs only the affected tests
and its own mutations; see [review-cycle.md](review-cycle.md).

**What it leads to.** A full run happens once per change at acceptance, not
after every edit. Cost: a failing test still needs the team lead to read the
failure.

**How to verify.** The helper's report has the exit code and a summary line,
not a paraphrase.
