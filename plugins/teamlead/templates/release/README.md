# Release templates

Deploy from a commit snapshot, prove the service works, roll back to the last
good release automatically, and let only one session release at a time.

Everything project-specific lives in one file, `release.conf`. The scripts hold
no service names, ports or paths. They need bash 3.2 or newer (the macOS
default), git, tar, curl and standard BSD or GNU coreutils. Nothing here needs
root, systemd or a specific web server: restart and live-check are commands
you configure.

| File | Job |
|---|---|
| `deploy.sh` | Snapshot, test, bootstrap, switch, restart, live check, auto-rollback, rotate |
| `rollback.sh` | Back to the last release that worked (emergency path, no lock) |
| `check_service_live.sh` | "Works", not "running": process, release, port owner, health body, workers |
| `release_lock.sh` | The lock itself: `show`, `holder`, `take`, `release`, `break --owner-approved` |
| `lib_release_lock.sh` | Take on entry, release on any exit, for scripts with side effects |
| `lib_releases.sh` | Release order, rollback target, rotation, atomic link switch |
| `publish_staging.sh` | Staging is a fast-forward copy of the release branch |
| `release.conf.example` | Every setting, with comments |
| `../install_hooks.sh`, `../git-hooks/*` | Leak guard as git hooks, installed by every deploy |

## Guarantees (invariants)

**Why they exist.** Each one closes a failure that happened to a real team:
unreviewed edits shipped from a working tree, tests that passed only on the
operator's shell, a service "started" while the old process still answered, a
rollback that refused with "already current", a script that moved the release
branch during someone else's validation, a guard hook nobody had installed.

**How they hold.** The scripts enforce them and the tests in
`tests/test_release_templates.py` run them for real.

| Invariant | Enforced by |
|---|---|
| The release is exactly one pinned commit; untracked and ignored files never ship | `git archive <SHA>` into a new directory |
| Every refusal before the switch leaves production unchanged | Order of steps; failed tests or bootstrap remove the half-built directory |
| Tests do not depend on the operator's shell | `TEST_CMD` runs inside the snapshot with `env -u` for `TEST_ENV_UNSET` and the lock variables |
| Migrations run against the new code before it goes live | `BOOTSTRAP_CMD` runs while `CURRENT_LINK` still points at the old release |
| After the switch, any failure becomes a rollback that is itself live-checked | `deploy.sh` step 10; the failed directory gets `.deploy-failed` |
| A failed release is never a rollback target | `rollback_default_target`; explicit targets are refused too |
| A rollback never lands on a release below the rollback floor (see below) | `rollback_default_target` skips it, `rollback.sh` refuses a named one before the link moves |
| "Previous" means older by the timestamp in the directory name, not by mtime | `releases_newest_first` |
| The current release and both rollback targets are never rotated away: the floor-aware default and the nearest older release that is not `.deploy-failed` (where `ROLLBACK_BELOW_FLOOR=1` goes) | `rotate_releases` |
| Asking a script for its usage, or giving it an unknown option or an extra argument, changes nothing | Argument checks at the top of every script, before config, lock, git or checks (see "Arguments") |
| One releaser at a time; a foreign lock refuses, a stale lock is shown but never auto-broken | `release_lock.sh`, `lib_release_lock.sh` |
| A lock taken by a script is released on any exit, including failures and interrupts | The library owns the single EXIT trap |
| Having the same default name does not make a session "own" the lock | Only an explicit `RELEASE_LOCK_SESSION` counts |
| A green live check needs evidence, and a config with no check is refused | `check_service_live.sh` |
| The leak guard cannot stay uninstalled | `deploy.sh` runs `install_hooks.sh` every time |

**What it leads to.** Deploys are boring and reversible. The cost: a deploy
takes as long as your tests plus your live-check timeout, you need a lock
repository, and `RESTART_CMD` should be idempotent because a failed deploy
runs it twice (new release, then the old one).

## deploy.sh order

1. Right branch (`RELEASE_BRANCH`) and a clean tracked tree. Untracked files are listed as "will not ship".
2. Install git hooks (`INSTALL_HOOKS_CMD`, default `../install_hooks.sh`).
3. `LEAK_CHECK_CMD --tree` over the whole tree, if configured. Exit 1 means findings; any other non-zero exit means the guard could not run (missing checker or denylist, bad usage) and says so. Both refuse the deploy.
4. `REQUIRED_TOOLS` exist; `TEST_CMD` and `RESTART_CMD` are set.
5. Take the release lock (foreign: refuse; free: take and release on exit; own: proceed and keep).
6. Pin the SHA; `git archive` it into `RELEASES_DIR/<prefix>_<YYYYMMDD>_<HHMMSS>`; link `SHARED_DIRS`.
7. `TEST_CMD` inside the snapshot with a clean environment.
8. `BOOTSTRAP_CMD` on the new release.
9. Switch `CURRENT_LINK` atomically, run `RESTART_CMD`, then `LIVE_CHECK_CMD`.
10. If restart or live check failed: link back, restart, live-check the old release, mark the new one `.deploy-failed`, exit 1.
11. Rotate to `KEEP_RELEASES`.

The timestamp in the directory name is UTC, so the order of releases does not
change when daylight saving does. `RELEASE_TS=YYYYMMDD_HHMMSS` overrides it
(used by tests and by pipelines that want a fixed name; give it in UTC too).
Without it, two deploys in the same second wait a second instead of colliding.

## Arguments

Every script checks its arguments first, before it reads `release.conf`, takes the
lock, runs git or runs a check. `-h` or `--help` prints the usage and exits 0
(`deploy.sh` and `../install_hooks.sh` look at the first argument, the others at
every argument). Anything the script does not accept is refused with exit 2 and
nothing is done: `rollback.sh NAME --dry-run` must not become a real rollback, and
`release_lock.sh take s a --dry-run` must not take the lock.

| Script | Accepts | Refused with exit 2 |
|---|---|---|
| `deploy.sh` | no argument | any argument |
| `rollback.sh` | one release name or absolute path, or none | an option (`-...`), a second argument |
| `publish_staging.sh` | one ref, or none | an option, a second argument |
| `release_lock.sh` | `show`, `holder`, `take <session> <action>`, `release <session>`, `break --owner-approved` | an unknown command (exit 2, it used to be 1), an extra argument, a session or action that starts with `-`, any other option to `break` |
| `check_service_live.sh` | `[RELEASE_DIR] [TIMEOUT_SEC]` | an option, a third argument, a `TIMEOUT_SEC` that is not a whole number of seconds |
| `../install_hooks.sh` | `--check`, or none | anything else |

A refusal for another reason keeps its exit 1: a busy lock, `take` or `release`
without its names, `break` without `--owner-approved`.

## Configuration

`release.conf` is found in one order, by the release scripts and by the git
hooks alike:

1. `$RELEASE_CONF`, if set. Nothing else is searched. If it is not a file, the scripts refuse; the hooks use the bundled default checker, which blocks when it is missing.
2. `release.conf` in the directory that holds `lib_releases.sh` (next to the
   scripts). The git hooks run from `.git/hooks`, so they find that directory
   among the repository's files; if the scripts are not in the repository
   they fall back to `<repo>/release.conf`.

Copy `release.conf.example` to `release.conf` next to the scripts, or point
`RELEASE_CONF` at it. Commands are strings run with `bash -c`; the directory
they work on is exported as `RELEASE_DIR`.

| Setting | Meaning |
|---|---|
| `APP_DIR`, `RELEASES_DIR`, `CURRENT_LINK` | Git repo, snapshot directory, symlink your service runs from |
| `RELEASE_BRANCH`, `RELEASE_PREFIX`, `KEEP_RELEASES` | Allowed branch, directory prefix, how many releases to keep |
| `SHARED_DIRS` | Paths symlinked from `APP_DIR` into each release; refused if also in the commit |
| `REQUIRED_TOOLS` | Commands (on PATH) or files that must exist, else refuse before touching anything |
| `LEAK_CHECK_CMD` | Leak checker. Must accept `--tree`, `--staged` and `<base>..<head>`; exit 0 clean, 1 findings, anything else "could not run" (all refuse) |
| `INSTALL_HOOKS_CMD` | Default installs `../git-hooks`; `none` disables with a warning |
| `TEST_CMD`, `TEST_ENV_UNSET` | Tests run in the snapshot; variables removed from their environment |
| `BOOTSTRAP_CMD` | Migrations and preflight on the new release, before the switch |
| `RESTART_CMD` | Restart after the switch and after a rollback |
| `LIVE_CHECK_CMD` | Default `check_service_live.sh`; any command that exits non-zero on failure works |
| `LIVE_*` | Individual live checks, see below |
| `RELEASE_LOCK_REPO` (or `LOCK_REPO`) | Repository holding `refs/locks/release`; required, scripts refuse without it |
| `STAGING_*` | `STAGING_DIR`, `STAGING_BRANCH`, `STAGING_DEFAULT_REF`, `STAGING_FETCH_CMD`, `STAGING_RESTART_CMD`, `STAGING_LIVE_CHECK_CMD`. `publish_staging.sh` requires `STAGING_DIR`, `STAGING_RESTART_CMD` and `STAGING_LIVE_CHECK_CMD`; there is no fallback to `LIVE_CHECK_CMD`, because its `LIVE_*` settings describe production and would report a dead staging as live |

Live-check settings (leave one empty to skip that check; at least one is required):

| Setting | Closes this false green |
|---|---|
| `LIVE_UNIT_CMD` | The process is not running at all |
| `LIVE_RELEASE_CMD` | The old process still answers; it must work from the expected release directory |
| `LIVE_PORT_OWNER_CMD` + `LIVE_MAIN_PID_CMD` | An orphan of the old release holds the port |
| `LIVE_HEALTH_URL` + `LIVE_HEALTH_MARKER` | A bare 200 from a proxy in front of a dead app; the body must contain the marker |
| `LIVE_WORKERS_CMD` + `LIVE_WORKERS_EXPECT` | Fewer workers than configured |
| `LIVE_FAIL_DIAG_CMD` | Prints a log tail when the check fails |

## Adapt it, step by step

1. Copy `templates/release/`, `templates/git-hooks/` and `templates/install_hooks.sh` into your repo, keeping that layout (`release/` and `git-hooks/` side by side with `install_hooks.sh`).
2. Copy `release.conf.example` to `release.conf`. Set the four paths and `RELEASE_BRANCH`.
3. Point `TEST_CMD` at your real test runner and run it by hand inside a fresh `git archive` extract. If it fails there, the deploy will refuse; fix that first.
4. Write `RESTART_CMD` and one live check. Start with `LIVE_HEALTH_URL` and a marker that only a working app returns (a count of loaded records, a version string).
5. Add `LIVE_RELEASE_CMD` for your process manager so a stale process cannot pass.
6. Create the lock repository (any repo everyone who releases can push to; a bare repo is enough) and set `RELEASE_LOCK_REPO`.
7. Set `LEAK_CHECK_CMD` to your guard, or drop the line to run without one (the hooks then fall back to `python3 scripts/check_leaks.py` and block if it is missing).
8. Rehearse on staging: a good deploy, then a commit that fails the live check, and confirm the automatic rollback. Then `rollback.sh`.
9. Run the tests of these templates once to confirm your bash and git behave: see below.

## Release lock

`release_lock.sh take <session> <action>` pushes an empty commit to
`refs/locks/release` with `--force-with-lease`, so two sessions cannot both
win. `release <session>` removes it only for the same name. `show` marks a lock
older than `RELEASE_LOCK_STALE_SEC` (default 7200) as stale, and nothing
removes it except `break --owner-approved`, which is the owner's decision.

Scripts take the lock themselves. An agent that holds the lock for a whole
release train passes its name so its own scripts do not block on it:

```bash
bash release_lock.sh take "release train 12" "deploy and staging"
RELEASE_LOCK_SESSION="release train 12" bash deploy.sh
RELEASE_LOCK_SESSION="release train 12" bash publish_staging.sh
bash release_lock.sh release "release train 12"
```

Without `RELEASE_LOCK_SESSION` the name is `<host> <user> manual`. It is shared by
every run on that machine, so it never counts as "own": a second run is refused.
`RELEASE_LOCK_SKIP=1` runs a script without the lock and prints a loud warning;
use it only with the owner's yes, for example when the lock repository is down
and a release cannot wait.

## rollback.sh and the lock

`rollback.sh` does not read or take the lock on purpose. It is the emergency
path: the lock may be held by a crashed session, or the lock repository may be
unreachable, and an emergency must not wait for either. The cost is that a
rollback can race a running deploy. Do not roll back while a deploy is running
unless that deploy is the problem.

## Rollback floor

A rollback must never land on a release too old to know something already on sale
(a buyer would pay and get nothing) or already written to data in a new format (old
code would misread it). Three plain files, one capability name per line, `#` starts
a comment:

| File | Where | Meaning |
|---|---|---|
| `release_caps` | in the repo, so in each snapshot | what this release can do |
| `release_requires` | in the repo | what must exist from this release on |
| `.required_caps` | in `RELEASES_DIR`, beside the release directories | the floor: what every rollback target must have |

- No `.required_caps` means no restriction (the old behaviour). A floor path that is
  not a readable regular file fails closed: every release counts as below the floor
  and the message names the file.
- A release is below the floor when `release_caps` lacks any line of the floor.
  Matching is whole-line (`cap_x` does not satisfy `cap_x2`). Comments, whitespace
  and `\r` are stripped, and a last line without a newline is read.
- `rollback.sh` marks such releases `[BELOW FLOOR]`, the default target skips them,
  and a named one is refused before the link changes. When every older release is
  below the floor the refusal says so, instead of "nothing to roll back to".
- Emergency bypass, exactly `ROLLBACK_BELOW_FLOOR=1`: it prints a loud line naming the
  missing capabilities. Withdraw the product from the external catalogue where it is
  sold first, because purchases will not be delivered on that release.
- With `RECORD_ROLLBACK_FLOOR=1` in `release.conf`, `deploy.sh` appends the lines of
  the snapshot's `release_requires` to `.required_caps` after the live check passes
  and before rotation (deduplicated, written atomically, old file kept on any error).
  A write failure is a loud line, not a failed deploy. A failed deploy records nothing.
  Turn it on only in the environment where products are sold or data is committed.
- The automatic rollback in `deploy.sh` is not stopped by the floor, because
  production is already down. It warns loudly when the previous release is below it.
- Rotation keeps both rollback targets: the floor-aware default and the nearest older
  release that is not `.deploy-failed`, which the bypass would use. So even with
  `KEEP_RELEASES=1` the release left just below a freshly raised floor survives.
  Without a floor file the two are the same release.
- To lift the floor by hand, edit `.required_caps` (remove lines only once nothing sold
  or written needs them). No database or network is needed, so rollback keeps working
  when they are down.
- Limit: capability names are a convention you keep; nothing checks that a release
  really implements what its `release_caps` claims.

## Git hooks

`pre-commit`, `pre-applypatch` and `pre-merge-commit` run
`$LEAK_CHECK_CMD --staged` (from the environment, else `release.conf` found in
the order above, else `python3 scripts/check_leaks.py`) and block on any
non-zero exit, including a missing checker. `git am` does not call `pre-commit`, which is why
`pre-applypatch` exists: it is the guard for code that arrives by patch.
`install_hooks.sh` copies them into the repository's hooks directory (or
`core.hooksPath`), keeps a hand-installed hook as `<name>.local.bak`, and has
`--check` for CI.

## Verify it works

```bash
cd <repo root>
python3 -m unittest tests.test_release_templates -v
```

The tests build a throwaway git repo, a bare lock repo and shell stubs, then run
the real scripts. Expected: the last line is `OK`. For your own project the
equivalent check is a rehearsal on staging (step 8 above): a deploy that passes,
a deploy whose live check fails and rolls back, a `rollback.sh`, a refused
deploy under a foreign lock.

## Deliberately not done

- No linter or formatter step. Run those yourself or put them in `TEST_CMD`.
- No range check before sending code to another environment. Run your leak
  checker with `<base>..<head>` before any transfer; `deploy.sh` only checks the tree.
- No backup of the release. Add it after a successful deploy in your own wrapper; a failed backup should not fail a deploy that is already live.
- No local mutual exclusion between `deploy.sh` and `rollback.sh` on one machine (`flock` is not portable to macOS).
- No migration rollback. `BOOTSTRAP_CMD` runs before the switch, so a failing migration stops the deploy, but a migration that succeeded stays applied after a rollback. Keep migrations backward compatible for one release.
- No bootstrap timeout (`timeout` is not on stock macOS). Wrap the command yourself.
- Not tested against real systemd, Docker or a real load balancer; the process manager is a command you supply.
