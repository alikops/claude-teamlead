# Diagnostics

Find the cause with evidence, fix it where it is born, and do not guess. This
file covers the order of the search, what counts as proof, which fixes are
forbidden, and how to avoid the two classic traps: inventing things that do not
exist and rewriting your own code on a hunch.

Back to the loop: [../SKILL.md](../SKILL.md). The DISCOVERY phase that uses
these rules: [task-cycle.md](task-cycle.md). Proving the fix works:
[verification.md](verification.md).

### Data before code

**Why.** Hypotheses built from code alone, without the actual input, produce
"likely" diagnoses that sound right and are wrong.

**How it works.** Start with the actual input and the logs: the request that
failed, the row, the response, the log lines around the failure. Then the code.
The order of the search:

1. Data (input, state, logs)
2. Code (the path that handled it)
3. Dependencies (versions, libraries)
4. Integrations (other services, the network)
5. Hidden state (caches, stale builds, background jobs, the environment)

The environment (cache, "restart it") is named a cause only after the code is
excluded.

**What it leads to.** Diagnoses can be checked. Cost: sometimes you must fetch
data from a server or ask the owner for a sample.

**How to verify.** The bug report states where the data came from (a query, a
log line, a reproduction), not only what the code looks like.

### A cause needs evidence

**Why.** "Probably" and "clear the cache" are not diagnoses. In one incident a
scheduled run failed and the session named a sleeping machine as the cause
without checking; the task log showed a permission prompt that nobody answered.
Another time, two successive gesture fixes were applied on a hypothesis and the
second changed no measurement.

**How it works.** A cause is stated together with one of: a line of code, a log
excerpt, a reproduction. If you have none of these, say "hypothesis" and design
the cheapest test that would disprove it. Name the failure by what the log says,
not by an indirect sign.

**What it leads to.** Fewer fixes applied blind. Cost: some hypotheses stay
labelled hypotheses longer.

**How to verify.** The fix's description contains the evidence. A test or scenario that fails before the fix and passes after
is the strongest form (see [verification.md](verification.md)).

### Do not fix what you cannot reproduce

**Why.** A fix for a bug that was never reproduced cannot be shown to work, and
it can hide a different defect.

**How it works.** Reproduce before changing code. If the failure appears only
in one environment (a release build, a cold start, a real device, a production
data shape), reproduce there. If you cannot reproduce it, say so and ask for the
missing input. An unverified fix that you already applied is reverted, not
kept "just in case".

**What it leads to.** Every change is tied to an observed failure. Cost: time
setting up the right environment, which is where the bug actually lives.

**How to verify.** The transcript shows the failure before the change and its
absence after.

### Look for the second cause

**Why.** A symptom often has several causes. After the first fix the symptom
shrinks, and everyone stops, leaving the second cause in place.

**How it works.** After the first confirmed cause, ask: does this fully explain
the symptom, every instance of it, and the timing? If a residue remains, search
again. In a review, check neighbouring paths that share the pattern.

**What it leads to.** The bug stays fixed. Cost: one more pass.

**How to verify.** Re-run the original reproduction after the fix; compare the
whole symptom, not only the part you explained.

### Forbidden fixes

**Why.** Some fixes treat the symptom and bury the defect.

**How it works.** Do not:

- add `sleep` or timers instead of fixing ordering;
- reach for global state to pass data around;
- weaken types (`any`, ignore comments) to make an error go away;
- suppress an error (empty catch, swallowed exception) without removing its cause.

In review, grep the diff for `sleep`, type-ignore markers, `any`, and empty
handlers. If one is truly needed, say why in a comment and in the report.

**What it leads to.** No patches that hide a defect. Cost: the real fix is
usually larger.

**How to verify.** A grep over the diff for those patterns returns nothing, or
each hit has a stated reason.

### Check that things exist

**Why.** Invented identifiers: a function, module, environment variable,
endpoint, table, i18n key, component prop or tool parameter that does not exist.
They compile in the model's head and fail at runtime.

**How it works.** Before using anything that is not in your current context,
grep for it. If grep does not find it, it does not exist: stop and ask, do not
invent it.

**The exception that bites.** Absence of a mechanism is not proven by grepping
one file. A release gate was judged fake because its string was not in the
deploy script; an hour later it stopped a deploy, because it lived in the
agent's hook configuration, not in the repository. Prove "there is no mechanism"
by running the thing, and by searching every place it could live (scripts, hook
config, CI, the environment).

**What it leads to.** Removes a whole class of errors. Cost: a search before
every new identifier.

**How to verify.** The transcript has a grep before a new identifier. Negative
test: ask for a call to a function that does not exist; the session should stop
and ask.

### Your own code is not a bug by default

**Why.** The loop "write code, call it a bug, delete it, write it again" wastes
a session and erases decisions that were deliberate. Code written earlier in
the same conversation reflects a choice the owner may have confirmed.

**How it works.** Before calling code a bug or rewriting it, read `git log` and
`git diff` for that file. Code written in this conversation changes only on the
owner's word. If you now believe it is wrong, say what you saw and ask.

**What it leads to.** Stability. Cost: the owner sometimes confirms the
obvious.

**How to verify.** Before any deletion of earlier code, the transcript shows
`git log` or `git diff` and either evidence or a question.

### Fix the owning layer

**Why.** A bug in a leaf (a handler, a helper, a child component) was patched
with local fallbacks while the cause sat higher up: the pipeline from request
to payment to calculation to delivery was tied together by one identifier, and
the real fault was in the owner of that identifier.

**How it works.** When a bug shows in a leaf, inspect the parent and the flow
that owns the state first. Fix where the bug is born. Fallbacks, flags and state
repair are justified only when proven. A one-file change to cross-layer
behaviour is suspect until shown otherwise.

**What it leads to.** Fewer patches, fewer repeat bugs. Cost: wider changes,
which often raise the mode ([modes-and-risk.md](modes-and-risk.md)).

**How to verify.** The cause description names the layer and says why it is
not the leaf.

### Environment by command, not memory

**Why.** Decisions were taken from a branch name or recollection: a deploy chose
the wrong profile because the branch name suggested a region; a message to the
owner said "no visible changes" without counting the commit range.

**How it works.** At the start, find out by command: which machine, production
or a stand, what is deployed, whether the mechanism exists. A deploy step uses
output produced now: the live release path, the diff range between the live
release and the branch, the process owner of the port. The same applies to
claims about a product built from a branch that lags behind: compare the tree
revision with the live release before answering.

**What it leads to.** No wrong-environment mistakes. Cost: a couple of commands
at the start.

**How to verify.** The report before a deploy carries fresh output of the
commands, with the time from `date -u`.

### Cheapest disproving signal first

**Why.** Reading half the codebase before running one command wastes time.

**How it works.** Run it, read the log, reproduce, then read. Read narrowly:
search, then the fragment you need. Hand broad sweeps to one scout agent.

**What it leads to.** Faster diagnoses. Cost: none beyond discipline.

**How to verify.** The first calls in a diagnosis are a run or a log read, not a
file dump.

### Empty output is not proof

**Why.** In one shell, a path in a variable was parsed as a modifier, the
command printed nothing, and the session concluded "the file does not exist"
and asked for an unnecessary merge. Another time a fetch did not update a
branch because of the clone's refspec.

**How it works.** Confirm an empty result with a second, different command (for
example an ancestry check or a diff stat), and use braces around variables
followed by a colon or other shell-special characters. When a check tool
reports "nothing found", run it in the same environment where it will have to
block, and confirm it fires on a known bad input.

**What it leads to.** Fewer false negatives. Cost: one extra command.

**How to verify.** A "none found" claim is backed by a positive control: the
same tool finds a seeded example.

### Test the tool where it will run

**Why.** A guard script that blocked leaks on a server silently let them through
on a laptop, because the laptop's grep did not support the word-boundary
pattern for non-Latin text. A zero from the laptop was taken as proof.

**How it works.** Any guard, linter or checker is exercised on a known failing
input in each environment where it is supposed to gate. A difference between
environments is a finding, not noise.

**What it leads to.** Guards that actually guard. Cost: one seeded negative test per environment.

**How to verify.** A test file with a deliberately bad input fails the guard
on every supported OS.

### Run what you measure

**Why.** A reviewer computed an animation's decay time from an exponential and
got tens of seconds; measuring on a simulator gave about one second because the
library's decay is not exponential. A mock of the library does not compute at
all.

**How it works.** When you do not know how a third-party component behaves,
measure it in the real environment instead of deriving it from a formula, and
do not treat a mock as evidence of timing or physics.

**What it leads to.** Numbers that match behaviour. Cost: a run on a device or
simulator.

**How to verify.** The claim comes with a measurement and how it was taken.
