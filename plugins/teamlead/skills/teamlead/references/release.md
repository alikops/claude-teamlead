# Release path and deploy

This file owns the rules of releasing: the path, what a deploy ships, what must be verified, who
may deploy, how to roll back. The mechanics of the scripts (snapshot, symlink switch, live check,
lock internals) are in `${CLAUDE_PLUGIN_ROOT}/templates/release/README.md`; this file does not
repeat them. Coordination between sessions (coordinator, lock, "ready for X" messages) is in
`git-and-sessions.md`. Data checks before sending code anywhere are in `data-boundaries.md`.

The release steps are irreversible outward actions, so they sit under the highest risk triggers
(`modes-and-risk.md`). Every claim about the state of production is made from a command run now,
not from memory, a branch name, or an agent's report.

**What was run and what was not.** The team that wrote this ran a validator agent with no write
tools that reported in the chat, and a deploy gate hook that blocked the release script unless the
command carried a marker variable (after testing, narrowed to an env assignment in front of the deploy
command itself; see "The release gate hook"). Where this plugin goes further (an approval file bound to a SHA,
a SHA pin, a lock check, "NOT RUN counts as failure", the preflight command), the section says so.
Those parts are tested in this repository's scenario tests. The team did not run them in production.
The rollback floor is the other case: the team's own release script carried the mechanism, and the
template code here is a rewrite of it with scenario tests.

## The path

### Work branch, then staging, then the owner looks, then the main branch, then production

**Why.** "Production, but few users" is not a test environment. A change that goes live is read by
real accounts and written to the real database. Early in one project the working branch was treated
as production and checked there; a staging environment was added later, and the old wording
("staging does not apply here") stayed in the project file and contradicted the rest. The general
rule is staging first.

**How it works.**
1. Work on a work branch (see `git-and-sessions.md` for branches and worktrees).
2. Publish it to staging. Staging is the owner's preview: its own service, database and prompts,
   with synthetic accounts only. Publishing is fast-forward only; it refuses a commit it did not
   expect.
3. The owner looks. The owner's word is the gate; it is asked once per release, by the coordinator.
4. Merge into the main branch by SHA: note `git rev-parse --short HEAD` of the work branch and
   merge that reference (`git merge --no-ff <sha>`), not the branch name. The branch name would
   carry a neighbour's not-yet-committed moment if it moved.
5. Run the release validator (below) on that exact SHA.
6. Deploy.
7. Take the lock first, before the validator and the merge, and release it only after the deploy,
   the staging publish and any sync are done (`git-and-sessions.md`).

**What it leads to.** Production receives what was looked at. Cost: stages, and a few minutes at
each.

**How to verify.** `git merge-base --is-ancestor <work-sha> <main>` exits 0. The SHA in the
validator report equals the SHA deployed.

### A deploy ships the whole branch, not only your merge

**Why.** In one release, eight commits sat in the range, and five were mine; one of the others
carried a database migration I had not seen. In another, a message to the owner said "nothing
visible changes for people" without counting the range; the range held seven merges and over three
hundred files including a visible feature. The statement was false.

**How it works.**
- Before asking for the go-ahead, and again before deploying, read the live release on the server
  (`readlink -f <current-release-link>`), not from memory, and diff it against the candidate:
  `git log --first-parent <live>..<candidate>` and `git diff --stat <live>..<candidate>`.
- Other people's work in that range is released only with the owner's confirmation. Yours does not
  imply theirs.
- The question to the owner is written after looking at the range: how many releases it contains
  and what users will see.
- Scope the deploy to what is affected. A change that concerns only one of two services or
  languages ships only there; restarting a live service with paying users has a real cost. If the
  other target now lags the main branch, write the lag in the primer: the next deploy there will
  carry the accumulated changes.

**What it leads to.** A predictable range, no surprise migration. Cost: a few commands and a
sentence in the report.

**How to verify.** The report contains the pasted output of `git diff --stat` and the live release
name.

### One SHA is verified and shipped

**Why.** A branch name moves between the check and the merge. In an audit, cleanliness of the tree
had been checked once, tests ran on a tree that could change, and what was copied to the release
was already different.

**How it works.** A release is a snapshot of one commit (`git archive <sha>`), not the working
tree. Untracked and ignored files do not travel. Tests run inside that snapshot. The SHA the
validator approved is the SHA the script deploys; the script takes it once with `git rev-parse
HEAD` after the lock is held.

**What it leads to.** Tests and release are the same bytes. Cost: building a snapshot.

**How to verify.** Reproduce the audit scenario: change the tree while tests run. The release must
not contain the change.

## Who may deploy

### The release validator agent

**Why.** A deploy by an agent "from inertia" skips an independent look. The validator is a fresh
agent that checks a specific SHA before an irreversible step.

**How it works.** After the lock is taken and the merge is done, run the `deploy-validator` agent on
the exact SHA and range. The checks run in a fixed order, and the agent stops at the first blocker:
later checks are then reported as NOT RUN, and the verdict is NO-GO. The order, with the exact
commands, is in `${CLAUDE_PLUGIN_ROOT}/agents/deploy-validator.md`. In short:
1. The range from the live release to the candidate, with other sessions' commits listed apart.
2. The content of the diff (environment files, compiled files, binaries, drafts, a mailing text
   under docs/, a mobile build artifact) and the data-boundary scan of the range
   (`data-boundaries.md`).
3. The full test suite exactly as the release script runs it (same command, clean environment,
   no cache), inside a snapshot. A truncated or partial run gives no verdict.
4. The linter, if the project has one.
5. Environment key names compared between staging and production (names only, never values).
6. Protected files listed in the project rules: any change needs the owner's explicit yes.
7. Migration and schema files: additive only, and an explicit yes from the owner.
8. The front-end bundle is rebuilt in the same range when its source changed, and long-cached
   assets carry a new version.
9. The release lock is held by the requester. The rollback and live-check scripts exist and are
   executable; the rollback target holds the rollback floor (below).
10. Manual steps outside the repository (environment, timers, proxy configuration, prompt or config
    directories kept outside git, mirrors that must agree: a stale mirror once produced a NO-GO
    because new keys would have opened on old text).
11. The scripted user flow on staging, when the project has one. Red is a blocker; its known flaky
    steps are named in advance.

It returns GO or NO-GO with blockers marked 🔴. On NO-GO the deploy does not happen.

**Provenance.** On the team's servers the validator was an agent without write tools that answered
in the chat with a checklist (✓/✗), BLOCKERS, WARNINGS, a "VERDICT: GO / NO-GO" line and the next
step, and stopped at the first blocker. Writing an approval file, pinning the candidate SHA in the
checkout, the lock check, "NOT RUN counts as failure" and the preflight command are this plugin's
stricter design. They are tested in this repository, and the team did not run them in production.

**What it leads to.** A second pair of eyes at the point of no return. Cost: minutes, and the full
test suite runs several times for one SHA (acceptance, validator, the release script). On a small
shared machine, queue those runs (`git-and-sessions.md`, shared resources); there is no rule that
removes the duplicates, so decide consciously which run you can skip, and never skip the one inside
the release script.

**How to verify.** The validator's report names the SHA, the test counts, the list of checks and
the verdict.

### The pre-release flow stand holds no production secrets

**Why.** The scripted user flow on staging needs sign-in and sometimes a payment step. A stand that
reads the production environment file to get its credentials can reach production data and charge
real keys, and a pre-release check is the last place that should be able to.

**How it works.**
- The stand gets throwaway credentials (a synthetic account, the payment provider's test keys) and
  passes them into its own process only, not through a shared shell, a file in the repository or a log.
- It refuses to start unless the database it talks to is the staging database.
- It prints which checks it skips (for example a real payment, or an email that would reach a
  person), so a green run is not read as covering them.
- A pre-release check never holds production payment keys (`surface-checklists.md`, payments).

**What it leads to.** A red flow is a trustworthy blocker, and the check cannot damage production.
Cost: the stand needs its own test accounts and keys.

**How to verify.** Point the stand at the production database name: it must refuse before any
request. Search its output and the process environment for a production key: nothing.

### The release gate hook: a speed bump, not a security boundary

**Why.** The gate the team ran was a hook that parsed the shell command (wrappers, `bash -c`,
`ssh`, `cd`, subshells) and blocked the deploy script unless the command carried a marker variable.
The first version accepted the marker anywhere in the command line, so an `echo` or a comment
carrying the marker passed. After testing, the team narrowed it: the deploy marker counts only as an
environment assignment in front of the deploy command itself, including through `env`, `sudo`,
`timeout` and `bash -c`, but not across `ssh`. The agent still types the marker itself, so even the
narrow form proves only intent, not validation. The gate
also did not exist on machines where the hook file was missing: on one server the settings
referenced hook files that were not there; on a laptop the settings had no pre-tool hook at all.
For an hour a session believed the gate was fake because it could not find the prefix in the
deploy script; the hook then stopped a deploy. Absence of a mechanism is not proven by a search of
one file.

**How it works (the plugin's form).** The approval file with SHA and freshness, which the validator
writes and the hook reads, is this plugin's stricter design. It is tested in this repository, and
the team did not run it in production.
- The validator agent writes an approval file only on GO: the SHA, the verdict, a creation time,
  and the checks run.
- A pre-tool hook on shell commands recognises the guarded commands (the deploy script and any
  other release script you list). It allows the command only if the approval file says GO, is
  fresh (default 60 minutes), and its SHA equals the HEAD of the repository the command runs in.
  Otherwise it blocks with the reason.
- Say plainly to everyone: an agent that wanted to could write that file itself. The hook catches
  accidents and inertia; it does not stop a determined actor. The real gate is inside the release
  script (next section) and, above that, the owner's word.
- A human at a terminal can deploy without the hook. That is deliberate; it is their system.
- Rollback commands are never gated, on any path. A deploy command that only mentions rollback (in
  a log file name, an argument or a comment) is gated. The exact rule is in the header comment of
  `${CLAUDE_PLUGIN_ROOT}/hooks/release-gate.sh`.

**What it leads to.** An agent cannot deploy by accident. Cost: one extra file and a fresh
validation after any new commit.

**How to verify.** From an agent session on a machine with the hook installed, run the deploy
command without an approval file: it must be blocked. With a GO approval for a different SHA: also
blocked. A deploy command that writes its log to `after-rollback.log` is blocked too. The hook state
is exercised by running it, not by grepping the deploy script.

### What the release script guarantees

**Why.** An audit of the release process (run without changing code first, then fixing) found,
each reproducible on a copy of the script with stubs: a failed restart did not trigger a rollback;
there was no immutable snapshot; a deploy could succeed with no tests (the test runner was missing
and the step was silently skipped); the rollback target was chosen as the current directory; the
shipped data products were not rolled back with the code.

**How it works.** The script, in order: checks the branch and a clean tree; installs the git hooks;
runs the data-boundary check on the whole tree; requires every tool it depends on to exist
(refusing, not skipping); takes the release lock; builds the snapshot from the commit; runs the
tests inside the snapshot in a clean environment; runs the new release's start-up preflight
(migrations) while the old symlink is still live; switches the symlink atomically; restarts; runs
the live check (and, when the floor recording is on, records the rollback floor after it passes);
on any failure, including a failed restart, rolls back and runs the same live check
on the previous release; marks the failed directory so it is never a rollback target. The details
are in `${CLAUDE_PLUGIN_ROOT}/templates/release/README.md`.

What it does not do: it does not run your linter, and it does not check the range with the
data-boundary tool; do those before sending code to another place (`data-boundaries.md`).

**What it leads to.** A deploy is atomic in effect: either the new release is live and proven, or
the old one is live and proven. Cost: minutes of gates.

**How to verify.** Use the scenario tests that ship with the template: a restart that fails must
end in rollback; a missing test runner must refuse before touching anything. Run the deploy on a
copy with a stub that breaks restart.

### Protective checks are executable

**Why.** "Install the hook" as a manual step was forgotten from the first day, and a check stayed
off.

**How it works.** An important rule is a hook, a test, or a gate in a script, not a sentence in a
document. Git hooks live in the repository and an idempotent installer (with a `--check` mode that
compares with what is installed, and that keeps a foreign hook as a backup) is called by the
release script on every run.

**What it leads to.** The protection does not depend on a human remembering. **How to verify.**
`install_hooks.sh --check` reports the hooks current, or names the stale one.

### Deploy from a clean shell

**Why.** An environment variable that exists on the server leaked into the test run from the
operator's shell and failed a test about defaults. Another leaked from a different instance's
configuration.

**How it works.** Run the release script from a clean shell. The script also unsets the
variables that identify the instance and the lock inside the test step. Prompts, secrets and other
files kept outside git have their own order: edit, staging, restart, copy to production, restart.
The tool that edits encrypted files decrypts into a directory outside git (refusing if no ignore
rule covers it), re-encrypts only what changed and backs up the previous ciphertext. A restart is
mandatory; until then the process holds the old text.

**How to verify.** The release script's test step prints the same totals from a clean shell.

## After the deploy

### Active checks, not waiting

**Why.** With low traffic, "ten minutes with no errors in the log" shows almost nothing. A
production change was announced healthy while a key endpoint failed for a different cause.

**How it works.** Immediately after the live check, send your own requests to the key endpoints as
a guest with synthetic data, and check the version and the data they return. Read the log once, at
the end, for the whole interval. The main check is the owner opening the product. Do not poll and
do not sit idle; work on something independent while a background job runs.

**What it leads to.** Faster and more informative than waiting. Cost: preparing the request list
beforehand.

**How to verify.** The report quotes the requests and responses.

### Rollback to the last working release

**Why.** After an automatic rollback, the "second from the top" release was the current one, and a
manual rollback refused "already current".

**How it works.** The rollback script with no argument goes to the nearest release older than the
current one that actually worked and holds the rollback floor (next section). A failed or
below-floor release is never a default target. A directory marked as failed is never a target even
if named explicitly (remove the mark by hand if you must). A named below-floor target is refused
before the link moves unless `ROLLBACK_BELOW_FLOOR=1`. Rollback is not blocked by the lock or by the
release gate (`git-and-sessions.md`). It is refused only by the rollback floor, which needs no
database or network. It reverts code only; configuration and prompts outside git have their own
revert (restore the previous ciphertext).

**What it leads to.** A rollback you can trust in a bad moment. **How to verify.** In a sandbox,
mark the latest release failed and run the rollback: the target skips it.

### The rollback floor

**Why.** The hazard: a release adds a product sold through an app store, and the next emergency
rollback goes to the release before it. That release does not know the product. The store takes the
buyer's money, and the old code delivers nothing. The same shape appears when data was already
written in a format the old code would misread. The rollback script cannot see either of these
unless the release says what it knows.

**How it works.** Three plain files, one capability name per line, `#` starts a comment. The
mechanics are in `${CLAUDE_PLUGIN_ROOT}/templates/release/README.md`.
- `release_caps` in the repository says what this release can do. `release_requires` says what must
  exist from this release on.
- `.required_caps` sits in the releases directory on the server, beside the release directories. It is
  the floor: what every rollback target must have. No file means no restriction.
- A release is below the floor when its `release_caps` lacks a line of the floor. The default
  rollback target skips it, a named one is refused before the link moves, and the release list
  marks it.
- Knob one, in `release.conf`: `RECORD_ROLLBACK_FLOOR=1`. After a passing live check, the deploy
  script appends the lines of the snapshot's `release_requires` to `.required_caps`. Turn it on only
  in the environment where products are sold or data is written in the new format.
- Knob two, the emergency bypass: `ROLLBACK_BELOW_FLOOR=1`, only with the owner's word. It prints a
  loud line naming the missing capabilities.
- Lifting the floor by hand, in this order: withdraw the product from the external catalogue where
  it is sold; check that nothing sold or written still needs the capability; only then remove its
  lines from `.required_caps`; then roll back. If recording is on, the next deploy appends the lines
  again while the new release's `release_requires` still lists them.

**Documented limits.** Capability names are a convention: nothing checks that a release really does
what its `release_caps` says. An unreadable floor file fails closed, so every release counts as
below the floor. The automatic rollback inside the deploy script is not stopped by the floor,
because production is already down; it prints a loud warning when the previous release is below the
floor. A failed recording is a loud line, not a failed deploy, so add the lines by hand. Deploying
forward is not floor-checked: a release whose `release_caps` drops a floor capability deploys
silently. The floor is recorded only through the release script. The floor
ships as template code with scenario tests in this repository.

**What it leads to.** An emergency rollback cannot quietly take money it cannot deliver on. Cost:
two small files per release, and a decision about when to lift a floor.

**How to verify.** In a sandbox, write a floor naming a capability the previous release lacks and
run the rollback: the list shows `[BELOW FLOOR]` and the script refuses before the link moves. Run
it with `ROLLBACK_BELOW_FLOOR=1`: it proceeds and prints the loud line. `python3 -m unittest
tests.test_release_templates.RollbackFloorTests`.

### Two streams once a mobile app is in a store

After the first store release, the server ships often and compatibly while the app ships in
versions. The rules are in `mobile.md`. The server must not break any app version still in use,
so a server release also checks compatibility with the last released app.

### Quiet-hours window

A restart means seconds of unavailability. When the audience is small, deploy any time; as it
grows, move production deploys to quiet hours and say so in the project file. An emergency uses the
rollback path, not the window.

## Promises must match code at the moment of release

**Why.** A privacy text promised "we ask the service to delete your data", while the key that
makes this possible was a manual step after the deploy. The independent validator returned NO-GO.

**How it works.** When a legal document, a store description or a user-facing promise ships in a
release, compare each promise with what the live environment will actually do right after the
deploy (keys present, timers running). A promise that depends on a manual step makes that step a
pre-deploy step. See `surface-checklists.md` for legal documents.

**How to verify.** Run the promised flow on staging against the same configuration production will
have.

## Auditing the release process itself

**Why.** A process can look reliable and never have been run against failure.

**How it works.** Commission a separate audit session that changes no code. It states criteria
(what the public site shows; staging isolation; whether a deploy ships tested code and rolls back;
whether backups contain what is needed). It reproduces each finding on a copy of the script with
stubs, classifies it (P1 / P2) with a proposed fix, lists what was positively confirmed, and lists
what was out of scope. Each finding then becomes a rule or a gate in the script, with a scenario
test.

**What it leads to.** Defects found before an incident. Cost: one session. **How to verify.** Each
finding has a reproducing script or test that fails on the old behaviour.
