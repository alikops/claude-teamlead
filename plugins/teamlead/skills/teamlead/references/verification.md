# Verification

"Done" means that what the user sees works. This file defines the acceptance
contract, the difference between primary and secondary signals, what "green"
means, and a matrix of how to check each kind of change.

Back to the loop: [../SKILL.md](../SKILL.md). Mode decides how much of this is
mandatory: [modes-and-risk.md](modes-and-risk.md). Reviewer-side checks:
[review-cycle.md](review-cycle.md).

### Acceptance contract

**Why.** Without written criteria, "done" is decided by mood, and polishing never
ends.

**How it works.** Before non-trivial work write 3-5 observable pass/fail
criteria, at least one primary. Keep them in the task file
([task-cycle.md](task-cycle.md)). When the contract is met, stop; extra polish
only on request. The final report answers each criterion.

**What it leads to.** A clear stopping point and a report that maps to it. Cost:
a few minutes up front.

**How to verify.** The report has one line per criterion with its signal.

### Primary and secondary signals

**Why.** The worst bugs passed their tests while the user saw a failure: a
voucher consumed on an error, a payment return that looked failed after it had
succeeded, a loop showing "result is empty". A mobile build once compiled
cleanly and crashed at launch because the latest SDK needed a new lifecycle
support; another simulator build had empty entitlements, so push tokens were
never issued although everything "built".

**How it works.**

- **Primary:** the behaviour the user sees, or real runtime output. The screen opened. The payment granted access. The email arrived.
- **Secondary:** tests, linters, logs, "Build Succeeded".

Green secondary with a broken primary is not done. If only secondary signals
were checked, say so: the validation is **partial**. In the report:
`Primary: met / not met / partial`, `Secondary: <what ran>`.

**What it leads to.** Honest reports. Cost: checking the live path is slower
than running tests, so it is prepared deliberately ("observation point" below).

**How to verify.** The report contains both fields. When Primary is partial, it
lists what was not checked.

### What "green" means

**Why.** The tail of a still-running end-to-end run was taken for "five passes"
and the next step failed. A commit went out on a red suite because a `grep` in
the pipeline returned 0.

**How it works.** Green is a finished process, exit code 0, and the runner's
final summary line on screen ("N passed, 0 failed"; compare N with the number
of test files you expect). Run tests as one command and look at the result.
Commit as the next command. Never write `tests | grep ... && commit && push`:
the pipe replaces the test's exit code with grep's. Check the exit code in the
same command, for example `cmd; echo "exit=$?"`.

**What it leads to.** No false greens. Cost: waiting for the process to end.

**How to verify.** The acceptance message shows the final summary line and exit
code for each run, taken from a finished process.

### Matrix: change type to verification

**Why.** Verification was chosen for convenience, not where a person would see
the error. Proportionality matters too: a CSS change needs a screenshot, not a
full regression, and the full suite runs once before commit or deploy, not after
each edit.

**How it works.**

| Change | How to verify |
|---|---|
| Text, copy | The string is visible where a person sees it; all locales if it touches several |
| Legal document (policy, terms, consent) | The production URL serves the new text (`curl` plus grep); version and date bumped; links carry the new version parameter; the promise in the text matches what the code does |
| Static asset with long cache | The reference carries a new version (`?v=`, or a hash in the name), otherwise people keep seeing the old file |
| CSS, layout | Screenshots at phone width and desktop width; both themes if colours changed |
| Screen behaviour | Reproduce the bug BEFORE the change; after, walk the user's path AND a neighbouring path the change could affect |
| Server endpoint | The module's tests plus one real request |
| Prompt or config read at startup | Restart (until then the old one is live) plus one live run on a stand |
| Script or utility | Run on harmless data plus one negative case |
| Build | The app is launched and a screen is opened; "Build Succeeded" is not a signal |
| End-to-end scenario | Goes the human path (from the home screen, through navigation), not by a deep link into the middle |
| New test | Fails on the code without the fix; proven by mutation, not assumed |

Notes on the rows that bite:

- **Version parameters.** Documents cached as immutable for a year do not refresh. Verify with `curl` from the address a person uses, grep for the new text and the new `?v=`.
- **Restart.** A process that read its config or prompts at startup serves the old values until it restarts. A change that is correct on disk and wrong in the live process looks identical in the repository.
- **Human path.** A scenario that starts with a deep link into a screen misses reset-on-return bugs that only appear after navigating back.

**What it leads to.** Verification where errors show up. Cost: knowing the
stack's tooling; load [surface-checklists.md](surface-checklists.md) for
payments, async jobs, contracts and personal data.

**How to verify.** The report names the change type and the matching signal.

### Prove a new test with a mutation

**Why.** A commit message said "new tests fail on the old code" without anyone
running that. A reviewer showed that two of them passed on the parent.

**How it works.** For each new test, run it against the code without the fix
(for example check out the parent's version of the file into a scratch copy, or
revert the fix temporarily), see it fail, restore. Write "fails without the
fix" only after this. A reviewer may run its own mutations on the fixed spot.
For navigation tests, start at the root screen and move as a person does; a
deep link into the middle misses reset bugs.

**What it leads to.** Tests that actually catch regressions. Cost: mutation
time.

**How to verify.** The transcript contains a red run against the unfixed code.

### Fixtures that depend on today

**Why.** A test pinned "the current period" without a date and failed on its own
when the period ended. Fixtures that were all "today" hid cache and persistence
bugs: state restored from disk with yesterday's date caused a render loop on
first open each day, and no test had a yesterday.

**How it works.** Give every test with "now" or "today" an explicit reference
date (an `as_of` parameter or a fixed clock). Include yesterday's cached
responses and different cache keys in client tests that restore state.

**What it leads to.** Tests stable over time that catch day-boundary bugs. Cost:
a clock parameter.

**How to verify.** Run the suite with the clock set a day forward and a day
back; no test newly fails for the wrong reason.

### Mocks replay real side effects

**Why.** A client subscribed to a "push token changed" event and re-registered on
every event; the operating system emits that event on every read of the token.
In production this made an endless loop of native calls. The test mock never
emitted the event, so the unit tests could not see it.

**How it works.** When mocking an external or native module, read its source for
the events it really emits and when, and make the mock emit the same ones. Add
a cold-start test with cached state from a previous day. Do not use a mock as
proof of timing, animation or physics.

**What it leads to.** Tests that can see loops. Cost: reading the module.

**How to verify.** Comment out the guard that prevents the loop: the test must
go red.

### Expectations independent of the code under test

**Why.** A fake environment took its catalogue from the code under test, and the
server cut the same data in the same wrong way. The two errors cancelled, tests
were green, and the live check failed on a neighbouring step. A "false" failure
from a check may be covering a real one.

**How it works.** Build the expected values from a source other than the code
being checked: the catalogue file, the server's formula, a captured real
response. When a check reports a false failure, compare with the server before
dismissing it.

**What it leads to.** Tests that disagree with wrong code. Cost: a second
source of truth.

**How to verify.** Break the code under test on purpose; the fake does not
adapt.

### Tests that read source files

**Why.** A change to several files passed the 22 tests chosen for it; the full
suite then failed a guard test that greps a source file verbatim. The deploy
gate would have refused the release.

**How it works.** Before commit, for each changed file run
`grep -l '<file name>' tests/` (adapt the path) to find guards that read the
file. Before "ready for release" run the whole suite and compare failures by
name against the baseline from an unchanged revision. Write API paths as
literals at the call site if guard tests read them.

**What it leads to.** No surprise at the gate. Cost: one grep, one full run.

**How to verify.** The grep command is in the transcript before commit; the
failure list is compared with the baseline by test name.

### Lint and types before "done"

**Why.** Cheap secondary signals still catch real faults and take seconds.

**How it works.** Run the linter and type checker on the touched code before
declaring done. Heavy runs (full type check, full suite, mutation runs) go one
at a time on a shared machine, and not while a reviewer is mutating files:
a full test run concurrent with the reviewer's mutations once produced three
false failures. Re-check failures individually; rerun timer-flaky tests as one
set.

**What it leads to.** Clean handovers. Cost: seconds to minutes.

**How to verify.** Exit codes of lint and type commands are in the report.

### Observation point for one-shot runs

**Why.** A start request's response was lost in a tunnel while the team debugged
the cause; the five-minute computation finished unobserved and the in-progress
state was never seen.

**How it works.** Before a one-shot live run (payment, long calculation, export)
prepare the observation point: the screen that shows progress, the log tail, a
series of screenshots. If the start fails, open the observation point first and
look for the cause second. Do not call a paid model where the thing under test
is not the model; use a stub.

**What it leads to.** No lost runs. Cost: preparing the view.

**How to verify.** The observation channel is named before the run starts.

### Live runs for model-dependent behaviour

**Why.** Three review rounds on a chat feature missed a visible defect that one
live question on a test stand showed. A weekly live test of a classifier failed
falsely because it called the code in a form the real path never used.

**How it works.** For LLM-backed features and limiters, ask one real question on
a stand before deploy. Make tests call code in the form the production path
calls it.

**What it leads to.** Defects that mocks cannot show. Cost: a model call.

**How to verify.** The transcript contains the live answer and the stand's
version.

### Layout checks by screenshot

**Why.** A card collapsed at the largest system font size, passing 167 layout
tests; only simulator screenshots showed it.

**How it works.** Check layouts with screenshots at the largest accessibility
text size and at both a small and a large screen height. Express layout rules as
invariants (always fits, never overlaps), not as minimum sizes.

**What it leads to.** Fewer visual regressions. Cost: screenshots.

**How to verify.** Screenshots are attached for each size.

### Compare against the reference line by line

**Why.** On a finished screen a label from the approved mock-up was missing, noticed by a neighbour. An owner decision about copy was applied to code but not to the mock-up.

**How it works.** Before showing a result, compare every label of the reference
with the build. Apply a decision on text or data to all carriers at once
([decisions.md](decisions.md)).

**What it leads to.** No drift between artefacts. Cost: a comparison pass.

**How to verify.** The comparison list is in the report.

### Fast-moving platforms

**Why.** Model memory about mobile frameworks and cloud SDKs goes stale.

**How it works.** Take the version from the project manifest, then read the
documentation for that version. Install dependencies with the tool that picks
compatible versions (for Expo: `npx expo install`, not `npm add`). Prefer what
the project or platform already provides. Do not edit generated output (native
directories under continuous native generation, codegen, build artefacts); edit
the source: config, plugin, schema. Stack-specific rules live in
[mobile.md](mobile.md).

**What it leads to.** Fewer version mismatches. Cost: reading the docs.

**How to verify.** Versions in the manifest are consistent with the SDK; no
hand edits appear in generated directories in `git diff`.

Tolerance of clients to values a newer server may send is a compatibility rule, owned by [mobile.md](mobile.md); test it there.
