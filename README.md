# claude-teamlead

A way of building apps and websites with Claude Code, packaged as a plugin. One
team used it every day for months to build and run a web app, its backend with
payments, and an iOS app up to its first store release. The plugin holds the
rules, hooks, agents, slash commands and scripts, most of which survived that use. Every
rule exists because skipping it once cost something: a wrong deploy, a leaked
record, a green build that crashed at launch. The incidents are described in
anonymised form, and product names, hosts and people's data are removed.
Where the plugin goes beyond what the team ran, the reference says so.

A Russian summary is in [README_ru.md](README_ru.md). The full catalogue of
mechanics, with the problem each one solves, how it works, what it leads to and
how to check it, is [docs/MECHANICS.md](docs/MECHANICS.md).

## The core idea

- The main Claude session acts as a **team lead**. It understands the task, decides, writes briefs, accepts work, reviews, commits and reports.
- Cheaper **executors** (subagents on mid-tier and small models) read code, type code, and run long commands. The team lead does not.
- Work is **accepted by running it**, never by an executor's report. "Green" is a finished process with exit code 0, and "done" is what the product's user sees, not what the tests print.
- A **risk trigger** (money, sign-in, personal data, schema, concurrency, deploy, irreversible effects) raises the working mode, and risky changes get a **context-free review**: a fresh agent that sees only the diff and a hazard list.
- Releases go through **guarded scripts**: one pinned commit, tests in a snapshot, a live check, automatic rollback, one lock.
- **Hooks feed memory back** into every session: a short primer (an index of topics), the last lessons, the current task file.

## What's inside

| Mechanic | What it gives you | Where |
|---|---|---|
| Mode line and risk triggers | The first line of every answer names the mode and how it will be verified. Size does not decide effort, risk does | [modes-and-risk.md](plugins/teamlead/skills/teamlead/references/modes-and-risk.md) |
| Team lead and executors, briefs | The expensive session thinks and accepts, cheap agents type and run, and every hand-off is self-contained | [roles-and-delegation.md](plugins/teamlead/skills/teamlead/references/roles-and-delegation.md) |
| Task cycle and task file | Observe first, change second. Mode and acceptance contract survive long sessions | [task-cycle.md](plugins/teamlead/skills/teamlead/references/task-cycle.md) |
| Diagnostics | Causes need evidence. No guessing, no invented identifiers, no `sleep` fixes | [diagnostics.md](plugins/teamlead/skills/teamlead/references/diagnostics.md) |
| Verification | Primary and secondary signals, what "green" means, a matrix of checks per change type, mutation-proven tests | [verification.md](plugins/teamlead/skills/teamlead/references/verification.md) |
| Context-free review | Hazard lists, blockers versus notes, delta rounds, a stop rule | [review-cycle.md](plugins/teamlead/skills/teamlead/references/review-cycle.md) |
| Decisions | When to decide, when to ask the owner, how to record the answer and apply it everywhere | [decisions.md](plugins/teamlead/skills/teamlead/references/decisions.md) |
| Memory | Primer, lessons log, project memory, shared notes | [memory-and-docs.md](plugins/teamlead/skills/teamlead/references/memory-and-docs.md) |
| Git beside neighbours | Commit only your paths, a release coordinator, a release lock, shared machine etiquette | [git-and-sessions.md](plugins/teamlead/skills/teamlead/references/git-and-sessions.md) |
| Release path | Staging first, one SHA, deploy from a snapshot, live check, rollback to the last working release that holds the rollback floor, a pre-release flow stand without production secrets | [release.md](plugins/teamlead/skills/teamlead/references/release.md) |
| Data boundaries and leak guard | Rule zero, three scan modes, binary files scanned, a transfer recipe for pushes, synthetic test data, backups that fail closed | [data-boundaries.md](plugins/teamlead/skills/teamlead/references/data-boundaries.md) |
| Mobile apps | Two release streams, a server that only adds fields, a minimum-version screen, builds from a clean snapshot | [mobile.md](plugins/teamlead/skills/teamlead/references/mobile.md) |
| Surface checklists | Payments, async jobs, contracts, personal data, backups, legal texts, localisation | [surface-checklists.md](plugins/teamlead/skills/teamlead/references/surface-checklists.md) |
| Lessons catalogue | Short stories of what broke and which rule followed | [lessons.md](plugins/teamlead/skills/teamlead/references/lessons.md) |
| Hooks | Session context, task reminder, release gate | [hooks/](plugins/teamlead/hooks/) |
| Agents | Context-free reviewer, deploy validator, payment auditor | [agents/](plugins/teamlead/agents/) |
| Slash commands | `/teamlead:setup`, `task`, `review`, `preflight`, `done` | [skills/](plugins/teamlead/skills/) |
| Release templates | Deploy, rollback, release lock, live check, staging publish | [templates/release/](plugins/teamlead/templates/release/README.md) |
| Git hooks | The leak guard on commit, patch apply and merge | [templates/git-hooks/](plugins/teamlead/templates/git-hooks/) |

## Install

### Claude Code

```text
/plugin marketplace add alikops/claude-teamlead
/plugin install teamlead@claude-teamlead
```

Start a new session after installing. To try a local copy without installing:

```bash
claude --plugin-dir ./plugins/teamlead
```

### claude.ai

Hooks, agents and slash commands exist only in Claude Code. On claude.ai you can
upload the core skill, which carries the method without the automation.

```bash
tools/build_skill_zip.sh --no-denylist
```

This writes `dist/teamlead-skill.zip`. Upload it in the Skills section of the
claude.ai settings. The script runs the leak guard first and refuses to build if
the guard finds anything or cannot run. The skill's closing section, "Without
subagents or hooks", says what to do when there is no Agent tool, no shell and no
hooks: do the executor work yourself but keep the roles apart in time, ask the
owner to run commands and paste the output, review in a fresh conversation, and
keep the task file by hand.

## Quick start

Run these inside your own project.

| Command | What it does |
|---|---|
| `/teamlead:setup` | Detects the stack, then creates `CLAUDE.md` (project facts only), `.claude/primer.md`, `.claude/lessons.md` and `.claude/teamlead.json` from templates, never overwriting existing files. Offers the leak guard, git hooks and release templates, and verifies each piece by running it |
| `/teamlead:task <description>` | Restates the task, reads the touched code, picks the mode from the risk triggers, writes the acceptance contract and `.claude/task.md`, and answers with the mode and verification line first |
| `/teamlead:review [range]` | Builds a hazard list for the diff, launches the context-free reviewer on a model chosen by risk, runs the full suite on a cheap executor (not while the reviewer mutates files), and handles blockers and delta rounds |
| `/teamlead:preflight [sha]` | Pins one SHA, reads the live release by command, lists and attributes the range, runs the leak guard, checks the release lock, runs the deploy validator, and plans the post-deploy checks. It never deploys |
| `/teamlead:done` | Checks each acceptance criterion by running something, writes the completion report with primary and secondary signals, records a lesson if there was a mistake, updates the primer, deletes the task file and offers a commit of the task's own paths |

The core skill also activates on its own when you ask to plan, implement, review,
verify or ship a change, or to delegate work.

## Hooks

The plugin registers three hooks in
[hooks/hooks.json](plugins/teamlead/hooks/hooks.json). Per-project settings live
in `.claude/teamlead.json`, which `/teamlead:setup` creates from
[templates/teamlead.json](plugins/teamlead/templates/teamlead.json).

| Hook | Event | What it does | Defaults | Turn it off |
|---|---|---|---|---|
| [session-context.sh](plugins/teamlead/hooks/session-context.sh) | SessionStart | Prints the primer, the last lessons, the git branch with the first 15 lines of `git status`, and the task file | Primer cut at 100 lines with a warning, then capped at 6000 characters; lessons 1500 characters (a cut keeps the newest), task file 1000, `git status` 15 lines. The whole output stays under about 9,000 characters, because Claude Code saves hook output over 10,000 characters to a file and shows the session only a 2,000-character preview ([hooks reference](https://code.claude.com/docs/en/hooks)). A cut section ends with a note naming the full file; last 12 lessons. Project `.claude/primer.md` and `.claude/lessons.md` win over `~/.claude/` copies | Do not create the files, or disable the plugin's hook in your settings. Tune with `TEAMLEAD_PRIMER_MAX_LINES`, `TEAMLEAD_LESSONS_TAIL`, `TEAMLEAD_PRIMER_MAX_CHARS`, `TEAMLEAD_LESSONS_MAX_CHARS` and `TEAMLEAD_TASK_MAX_CHARS` (the old `*_BYTES` names are deprecated, but still read as character caps) |
| [task-reinject.sh](plugins/teamlead/hooks/task-reinject.sh) | UserPromptSubmit | Prints the first 20 lines of `.claude/task.md` with every prompt, capped at 3000 bytes (`TEAMLEAD_TASK_REINJECT_MAX_BYTES`). With no task file it prints a one-line reminder of the loop | Reminder on | `{"taskReinject": {"reminder": false}}` silences the reminder. The task file is still shown while it exists |
| [release-gate.sh](plugins/teamlead/hooks/release-gate.sh) | PreToolUse on Bash | Blocks listed release commands unless `.claude/release-approval.json` says `GO`, is fresh, and names the `HEAD` of the repository the command runs in | Off in the template (`"enabled": false`); when on: approval file `.claude/release-approval.json`, 60 minutes | `{"releaseGate": {"enabled": false}}`, or remove the `releaseGate` key |

Keys of `.claude/teamlead.json`, exactly as the hooks read them:

```json
{
  "taskReinject": { "reminder": true },
  "releaseGate": {
    "enabled": false,
    "commands": ["scripts/deploy.sh"],
    "approvalFile": ".claude/release-approval.json",
    "maxAgeMinutes": 60
  }
}
```

`commands` entries are substring matches on the Bash command. Rollback commands
are never gated, on any path; a deploy command that only mentions rollback (in a
log file name, an argument or a comment) is gated. The exact rule is in the
header comment of [release-gate.sh](plugins/teamlead/hooks/release-gate.sh). A config that is not valid JSON, or whose
`commands` is neither a list nor a string, makes the release gate block only
commands that contain `deploy`; the other hooks ignore
it and keep their defaults. The session and prompt hooks always exit 0, because
missing context must never block a session or a prompt.

Run the hooks by hand from your project to see what a session would see:

```bash
CLAUDE_PROJECT_DIR="$PWD" bash plugins/teamlead/hooks/session-context.sh </dev/null; echo "exit=$?"
CLAUDE_PROJECT_DIR="$PWD" bash plugins/teamlead/hooks/task-reinject.sh </dev/null; echo "exit=$?"
```

Be clear about what the release gate is. It is a **speed bump**, not a security
boundary. It stops an agent from running a deploy by inertia. An agent that
wants to get past it could write the approval file itself or run the script a
different way, and a person at a terminal can always deploy. The real gate is
inside the release script (clean tree, tests in a snapshot, live check,
automatic rollback), and above that the owner's word. **Rollback is never
gated**: it is the emergency path.

## Agents

| Agent | Use it when |
|---|---|
| [context-free-reviewer](plugins/teamlead/agents/context-free-reviewer.md) | A change has a risk trigger. It gets only a diff and a hazard list, runs targeted tests and its own mutations, and returns blockers and notes |
| [deploy-validator](plugins/teamlead/agents/deploy-validator.md) | Before a release. It checks one exact SHA in a fixed order and stops at the first blocker (range, pin, leak guard, tests in a snapshot, linter, environment key names, protected files, migrations, assets, lock, rollback and floor, manual steps, the staging user flow) and writes the approval file only on GO. It never deploys |
| [payment-auditor](plugins/teamlead/agents/payment-auditor.md) | A change touches payments, entitlements, promo or free grants, refunds or webhooks. Read-only audit with PASS or FAIL. The project lists its payment files in `CLAUDE.md` |

## Leak guard

[check_leaks.py](plugins/teamlead/scripts/check_leaks.py) stops private data from
entering a public repository or crossing a data boundary. It finds emails, IPv4
addresses, credentials by shape, private-key headers, and the words in your own
private denylist, which lives outside the repository. It scans binary files and
UTF-16 text too, and a file over the size cap (every file in tree mode, binary
files in staged and range modes) is reported as not scanned, never
passed. It runs on a tree, on the
staged lines (commit hook), or on a commit range (before sending code anywhere),
and it never prints a full match. It needs only Python 3.8 and the standard
library. Usage, the size cap, denylist format, `.leakignore` and exit codes:
[data-boundaries.md](plugins/teamlead/skills/teamlead/references/data-boundaries.md).

## Release templates

[templates/release/](plugins/teamlead/templates/release/README.md) holds a
config-driven set of scripts: `deploy.sh` (one pinned commit as an immutable
snapshot, tests inside it, preflight before the switch, atomic symlink switch,
live check, automatic rollback), `rollback.sh` (to the last release that worked
and holds the rollback floor, never gated), `release_lock.sh` (a lock on a git ref), `check_service_live.sh`
(proves the service works, not just runs), `publish_staging.sh` (fast-forward
only) and `release.conf.example`. The git hooks in
[templates/git-hooks/](plugins/teamlead/templates/git-hooks/) and
[install_hooks.sh](plugins/teamlead/templates/install_hooks.sh) put the leak
guard on commits, patch applies and merges. The rules behind them are in
[release.md](plugins/teamlead/skills/teamlead/references/release.md).

## Repository layout

```text
.claude-plugin/marketplace.json        marketplace entry
.githooks/pre-commit                   leak guard for this repository's own commits
.leakignore                            deliberate exceptions for the guard
CHANGELOG.md
LICENSE
README.md, README_ru.md
docs/MECHANICS.md                      catalogue of every mechanic
tools/check_public.sh                  run the leak guard on this repository
tools/build_skill_zip.sh               build dist/teamlead-skill.zip for claude.ai
tests/                                 hooks, leak guard, release templates
plugins/teamlead/
  .claude-plugin/plugin.json
  agents/                              context-free-reviewer, deploy-validator, payment-auditor
  hooks/                               hooks.json, session-context.sh, task-reinject.sh, release-gate.sh
  scripts/check_leaks.py               the leak guard
  skills/
    teamlead/SKILL.md                  the operating loop
    teamlead/references/               one file per group of rules (14 files)
    setup/ task/ review/ preflight/ done/    the five slash commands
  templates/
    CLAUDE.md, primer.md, lessons.md, task.md, teamlead.json
    install_hooks.sh, git-hooks/       versioned git hooks and their installer
    release/                           deploy, rollback, lock, live check, staging publish
```

## Check this repository yourself

Run these from the repository root. They need Python 3.8 or later and bash;
nothing else.

```bash
python3 -m unittest discover -s tests -v
```

Runs the whole suite (well over a hundred tests) in about a minute and a half: the three hooks (including the gate's
fresh, stale, wrong-SHA, no-GO and rollback cases), the leak guard (generic
rules, denylist, `.leakignore`, git modes), and the release templates in sandbox
repositories with stub services (a failed restart must end in rollback, a
missing test runner must refuse before touching anything, a foreign lock must
refuse). It ends with `OK` and exit 0.

```bash
tools/check_public.sh --no-denylist --quiet
```

Runs the leak guard on this repository's whole tree with the generic checks only
(emails, IPs, credentials, key headers). Expect `check_leaks: clean (tree, N files
scanned)` and exit 0. Without `--no-denylist` the guard also needs a private
denylist, by default `~/.config/claude-teamlead/denylist.txt` or the file named
in `LEAK_DENYLIST`, and exits 2 with "denylist not found" when there is none.
Exit 2 means the guard did not run, never "clean". The repository maintainers run
it with their own denylist; you do not need one to check the generic rules.

```bash
tools/build_skill_zip.sh --no-denylist
```

Runs the same guard first (and refuses on any finding), then validates that
`SKILL.md` has a name and a description and writes `dist/teamlead-skill.zip`
with the `teamlead/` skill folder: `SKILL.md` and `references/`. Extra arguments
go to the guard. Expect `build_skill_zip: 15 file(s) -> .../dist/teamlead-skill.zip`.

To enable the repository's own commit hook: `git config core.hooksPath .githooks`.

## Adapting it

- **Start with `/teamlead:setup`.** The `CLAUDE.md` template holds project facts only: environments, commands, paths, project-specific risk triggers. The method is not copied there; it links to the plugin's references. If the file and a reference disagree about a project fact, the file wins.
- **Model names change.** The references say "mid-tier", "small" and "top-tier", with examples. Pick current models for each tier in your own briefs.
- **The risk triggers are a starting list.** Add the ones your domain has (a domain calculation where a wrong answer looks plausible, the signature step of your payment provider) to your project file.
- **Release templates are templates.** Adapting them needs your answers about environments, test, restart and live-check commands. Do not guess them. Read [release.md](plugins/teamlead/skills/teamlead/references/release.md) first.
- **Stack-specific parts are labelled.** The mobile reference marks Expo, React Native and iOS sections; skip them for other stacks.
- **Keep the denylist private.** It lists exactly what you do not want published, so it never goes into a repository.

## License

MIT. See [LICENSE](LICENSE).
