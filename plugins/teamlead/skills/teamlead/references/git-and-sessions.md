# Git and parallel sessions

Several sessions often work in one machine, one working tree, or one repository: the team lead,
its executors, a neighbour session the owner opened for another task, a session on another
machine. They see each other only through the files they touch and the messages they send.
Almost every incident in this file is two sessions stepping on each other without either noticing.

This file owns the rules for the shared tree, shared machine resources, the release coordinator
and the release lock. What the release itself looks like is in `release.md`. What executors are
told in a brief is in `roles-and-delegation.md`.

## The shared working tree

### Commit only your own paths, in one command

**Why.** Three separate incidents. A `git commit -a` carried another agent's uncommitted edits into
a commit. A path list built from `git status <dir>/` swept up six files that belonged to a
neighbour. And once, between `git add` and `git commit`, a neighbour committed the shared index:
my file went into their commit under their message.

**How it works.**
- Know your paths before you start. Print the list and read it before committing.
- Commit with the paths on the same command line, no separate `add`:
  `git commit -m "<message>" -- path/one path/two`.
- Never `git commit -a`, `git add -A`, `git add .`. Never `git stash`, `git reset --hard`,
  `git checkout -- <file>` on files you do not own: they destroy or hide a neighbour's work.
- `git add -N` (intent to add) also writes to the shared index. Avoid it for "just checking".
- To see whether someone else has staged something: `git diff --cached --name-only`. If the list
  contains files that are not yours, commit with explicit paths anyway; the paths form takes only
  what you name.
- Put the same ban in every brief you give an executor (see `roles-and-delegation.md`): no
  `stash`, `checkout --`, `reset`, `add`, `commit`, `push`. The team lead commits.

**What it leads to.** A commit contains exactly what its author meant. The cost is that you must
know which paths are yours; for generated or many-file changes, build the list from a script and
print it.

**How to verify.** `git show --stat HEAD` lists only your files. `git status` afterwards still
shows the neighbour's changes untouched.

### Shell traps that silently corrupt a path list

**Why.** In zsh (the default shell on macOS) an unquoted variable is not split into words. A
command like `git add -- $FILES` received one argument "a b c". A test runner was handed
`dirs $files` and silently searched for a single pattern that matched nothing. In another case
`$r:path` was parsed as a history modifier, the command printed nothing, and the session concluded
"the file does not exist" and asked for an unneeded merge.

**How it works.**
- Pass path lists as a bash array (`"${P[@]}"`), as a file (`--pathspec-from-file=<file>`), or with
  explicit splitting (`${=files}`). Do not rely on word splitting.
- Write `${ref}:path`, never `$ref:path`.
- When a runner takes a list, read its summary: compare the number of files or suites it found
  with the number you expected.
- An empty output from a check is not an answer. Confirm it with a second command of a different
  kind (`git merge-base --is-ancestor`, `git diff --stat`, `git ls-remote`).

**What it leads to.** A class of silent "nothing happened" errors disappears. Cost: a few extra
characters per command.

**How to verify.** Run the command on a deliberately two-element list and confirm both elements
were seen.

### Multi-line and regex edits go through an editor tool or an asserting script

**Why.** `perl -pi -e` with a double-quoted program let the shell eat `$1` and `$2`, and the code
lost the digits of a range. The bug passed a glance at the diff.

**How it works.**
- Use the editor tool (exact-string replacement) for multi-line changes.
- If a script is needed, write it to a file and assert the number of replacements
  (`assert count == N`). Do not hide the assertion in a `&&` chain.
- Run Python helpers in isolated mode (`python3 -I`) when they read files you did not write.

**What it leads to.** A wrong replacement count stops the run instead of producing a plausible
diff. **How to verify.** Run the script once on a copy with a pattern that does not match; it must
fail loudly.

### Tests and commit are separate commands

**Why.** A commit went out on a red suite because the command was `tests | grep ... && commit`:
`grep` returned 0 and ate the test runner's exit code. In another incident `lock take | tee`
swallowed a refusal and an edit to a live system went ahead without the lock.

**How it works.**
- Run the tests as their own command. Read the runner's final line ("N passed, 0 failed") and
  its exit code. Only then run the commit as the next command.
- A step that can refuse (taking a lock, a validation) is never in the same pipeline as the side
  effects that follow it. If you must chain, use `set -o pipefail` and no pipe into `tee`/`grep`.

**What it leads to.** The exit code you see is the exit code of the thing you care about. Cost:
one more tool call. **How to verify.** Run `false | cat; echo $?` in your shell: it prints 0
without `pipefail`. That is the failure mode.

### Pull, push, and moving work between branches

**Why.** An autosaved uncommitted change collided with a pull and produced an autostash conflict.
A push command carried an extra `HEAD:tmp-branch` refspec and a temporary branch landed on the
shared remote. Separately, `cherry-pick` gave one change two SHAs, and the next branch merge
carried the patch a second time.

**How it works.**
- Before `git pull`: `git status`. Commit your own work first.
- Push with one explicit command: `git push origin HEAD:<branch>`. No extra refspecs.
- After a push, verify the remote changed only what you meant:
  `git ls-remote origin <branch>` and compare the SHA with `git rev-parse HEAD`.
- Move work between branches by merging the same SHA (`git merge --no-ff <sha>`), never by
  cherry-pick. A merge keeps one identity per change.
- When a client change needs a new server endpoint, the order is server, then the shared branch,
  then client. Before saying "ready", grep that the needed string is in any built bundle that is
  stored in the repository, otherwise a freshness test will stop the integrator.
- A fetch that did not update a branch (a clone with a narrow refspec) looks like "nothing new".
  Compare with `git ls-remote`.

**What it leads to.** History stays traceable; a patch is never applied twice. Cost: merge commits.

**How to verify.** `git merge-base --is-ancestor <sha> <target-branch>` exits 0 after the move.

### Branches per machine, release branches closed to direct commits

**Why.** A commit made straight onto a release branch bypassed the path to production. The
receiving side of a sync (`reset --hard` to the remote copy) would then silently erase it.

**How it works.**
- Each machine commits to its own branch only. Long work goes on its own branch, in its own
  worktree, and enters the shared branch in one merge.
- Release branches refuse direct commits through a `pre-commit` hook (a merge commit is allowed).
  The refusal message names the correct path. The hook can be skipped with `--no-verify`; that is
  an emergency bypass, and the release script is the real gate (see `release.md`).
- A branch that only mirrors another region is reset to what was pushed, so a commit made on it
  directly is erased without a trace. Close it with the same hook. A push into another region runs
  no hook on the receiving side; the order of checks for that transfer is in `data-boundaries.md`
  ("Sending code to another region by push").
- Install the hooks from the repository (`${CLAUDE_PLUGIN_ROOT}/templates/git-hooks`) with an
  idempotent installer that the release script calls on every run, so a forgotten manual copy
  cannot leave a check off.

**What it leads to.** One path into production. Cost: merges and the discipline of branch names.
**How to verify.** `git commit` on a release branch fails with the explanatory message.

### Shared notes are appended in blocks

**Why.** A file write replaced a neighbour session's memory file that had the same name. In
shared notes, two sessions rewrote the same statement in different words.

**How it works.** Before creating a memory or notes file, list the directory and grep the index for
the topic; if the file exists, edit it with the editor tool. Shared notes (the primer, a release
log) get your entry as your own dated block with your session name. Do not rewrite another
session's block; mark outdated text "outdated: see ..." instead of deleting it.

**What it leads to.** No lost neighbour state. **How to verify.** `git log -p` on the notes shows
only appended blocks from you.

## Announcing before you fix a shared problem

**Why.** Two sessions fixed the same shared test guard in two different ways within the same hour.
A duplicate of a UI key landed in a translation file after both merged.

**How it works.** Before touching a shared thing (a test guard, a script, a config, a common
component) send one line to the other online sessions: "taking <X>". Read the replies before you
start. When you finish, say what changed and at which SHA. If no other session is reachable, note
the claim in the shared notes.

**What it leads to.** One fix, said once. Cost: a message. **How to verify.** The other sessions'
status shows the claim, and `git log` for the file shows one author for the period.

## Shared machine resources

**Why.** Three executors ran the type checker and the test runner with nine workers each, across
four trees, and the machine swapped for an hour. On a server, two sessions each started a full test
run with temporary databases; memory ran out and the kernel killed the staging service's workers.
Two sessions took the same simulator in the same minute, and a dev client switched to a neighbour's
dev server in the middle of a scenario. A cleanup done with a shell variable in a loop deleted the
wrong directory.

**How it works.**
- Heavy runs go one at a time: the type checker, a full test suite, a reviewer's mutation run.
  Limit workers (for example `--maxWorkers=2`). Do not run more than two sessions that execute
  code on one machine. On a production-bearing server, heavy runs start on the coordinator's
  command, queued.
- Do not run a full suite in parallel with a reviewer who mutates files: the mutation produces
  false failures. Run the full suite after the reviewer reports, and re-check any failure with the
  single test.
- Before taking a simulator, a dev server or a port, check who holds it (`lsof -i :<port>`, the
  neighbours' notes). Use your own simulator and your own dev server on another port, started from
  a `git archive` snapshot, and delete them afterwards. Write run output into your own directory,
  never "the newest directory".
- Never `pkill -f <pattern>`; stop your own processes by PID. Do not count `nice` as protection for
  memory.
- Destructive commands use explicit paths, not variables or loops. A sync with `--delete` goes
  through a script with `set -u` and `test -n "$DEST"`; hand the executor the script, not a
  one-liner.
- A long or visible action on the owner's machine (a simulator with a huge font, a long run) is
  announced first: what it is, how long.
- Do not touch a browser tab or window the owner is currently working in; ask "may I take it?".
  A screenshot without clicks is fine.
- Install tools into the home directory without administrator rights, with wrappers and a one-line
  removal command, and report what and where.

**What it leads to.** The production machine survives a heavy test run, scenarios are not broken
by a neighbour. Cost: waiting for your turn.

**How to verify.** `lsof -i :<port>` shows no other holder before you start. During a heavy run,
`ps` shows exactly one type-checker or full-suite process.

## The release coordinator

**Why.** In one release, three sessions asked the owner about the deploy separately. One webhook
fix almost shipped twice and half of a package almost went out alone; each was stopped at the last
moment by hand.

**How it works.**
- Parallel sessions have one coordinator: the team-lead session that launched the work, or the one
  the owner names. Only the coordinator decides what goes to the shared branch, staging and
  production, in what order, and whom to wait for.
- Only the coordinator asks the owner for the go-ahead, once per release. It quotes the owner's
  words to the executing session when it gives the command.
- Every other session, before an irreversible step (merge to the shared branch, sending code to
  another region, resetting a receiver, publishing staging, deploying, pushing to a shared branch),
  sends one message: "ready for X: <SHA>, what it ships, what was verified" and waits for the
  coordinator's answer.
- Status goes to the coordinator too: at start, at hand-in (branch SHA), at a blocker, after an
  irreversible step (SHA and what is now live).
- The owner's word spoken in another session's window is passed on to the coordinator, and acted on
  after the coordinator's go.
- The coordinator keeps the release queue in the plan file: who waits for whom.
- If a session launches child sessions, it is their coordinator and their only channel upward.
- A child session is started in the same turn in which the owner gave the word, or an existing
  session is instructed with a verbatim quote; a launch from a notification or a phone message may
  be refused by the host.
- When the permission system rejects a quoted owner approval, do not rephrase it and do not route
  around the refusal. Tell the coordinator, who asks the owner to write one line in that session's
  window (or to add a permission rule). One release stretched from about one hour to three because
  an approval was bounced this way.

**What it leads to.** One voice, no double deploys. Cost: latency, and a dependency on one session.

**How to verify.** The release log shows the sequence "ready for X: SHA" then "go" then the fact.
No irreversible step appears without it.

## The release lock

**Why.** In one incident the shared branch moved while a validator was still checking the earlier
commit, and a deploy almost shipped a change nobody had reviewed. Sessions on different machines
cannot see each other's terminals.

**How it works.**
- The lock is a single git ref in a repository every session can already push to. Taking and
  releasing it is one atomic `git push --force-with-lease`; two sessions cannot both take it, and
  only the holder can release it. The lock line is the message of an empty commit: session, action,
  UTC time. Scripts: `${CLAUDE_PLUGIN_ROOT}/templates/release/release_lock.sh`; internals in
  `${CLAUDE_PLUGIN_ROOT}/templates/release/README.md`.
- `show`, `take <session> <action>`, `release <session>`, `break --owner-approved`. A busy lock
  means wait, never bypass.
- Take it before the validator runs and before the merge to the shared branch; hold it until the
  deploy, the staging publish and any branch sync are finished; release it with the SHA announced
  to the online sessions.
- Under the lock: merge to the shared branch, sending work between regions, pushing the shared
  branch, deploys, staging publishes, syncing the mobile branch, importing patches from a cloud
  session. A push to a feature or client branch is not under the lock.
- A lock older than 2 hours is shown as stale. It is never broken automatically. Ask the owner,
  then `break --owner-approved`.
- Rollback is not under the lock and does not read it: it is the emergency path, the lock may be
  held by a crashed session, and reading it may need a network.
- The release scripts take the lock themselves before their first side effect and release it on any
  exit, including failure. A session that took the lock earlier passes its name in each call
  (`RELEASE_LOCK_SESSION="<session>"`); otherwise the script meets its own lock. The default name
  ("<host> <user> manual") never counts as "mine": all agent sessions on one host share it. A
  script does not release a lock that was already yours; you do.
- `RELEASE_LOCK_SKIP=1` runs a script without a lock, with a loud warning. Only with the owner's
  yes: the lock host is unreachable and the release cannot wait, or the lock hangs and the owner
  declined a break.
- Tests for the lock use their own bare repository; without it the script refuses under a test
  runner, so a test cannot touch the real lock.
- Merging by hand and pushing a shared branch by hand are not guarded by scripts. They stay on
  discipline: take before, release after.

**What it leads to.** Mutual exclusion for release operations over ordinary git networking.
Cost: you must remember `release`; a forgotten lock blocks others until the 2-hour stale mark.

**How to verify.** `release_lock.sh show` from two machines shows the same holder. A second `take`
exits 1. Starting a deploy under a foreign lock is refused with a message; under your own named
lock it proceeds.

## Cloud and build-only machines

If a session runs where it has no access to production, it still follows the same path: it commits
to its own branch, and a server-side session integrates after the data-boundary check
(`data-boundaries.md`) and the tests. A machine that only builds a mobile client never runs the
release scripts; it learns the server's behaviour through staging only. See `mobile.md`.

## Quick reference

| Situation | Do | Do not |
|---|---|---|
| Commit in a shared tree | `git commit -m ... -- <paths>` | `-a`, `add -A`, separate `add` |
| Move work between branches | merge the same SHA | cherry-pick |
| Push | `git push origin HEAD:<branch>`, then `ls-remote` | extra refspecs |
| Path lists | array or `--pathspec-from-file` | unquoted variable in zsh |
| Heavy run | one at a time, coordinator queue | two full suites at once |
| Release step | "ready for X: SHA ..." then wait | ask the owner separately |
| Lock older than 2 h | show it, ask the owner | break it yourself |
| Permission refused a quoted approval | tell the coordinator | rephrase or delegate around it |
