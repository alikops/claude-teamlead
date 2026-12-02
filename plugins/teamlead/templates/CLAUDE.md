# <Project name> — project rules

Project facts only. The method (modes, acceptance contract, review, release discipline) lives in the
teamlead plugin's skill and its references; it is not copied here (one rule, one place). If this file and
a reference disagree about a project fact, this file wins.

Read order: this file, then `.claude/primer.md` (current state), then `.claude/task.md` if it exists.

## Where you are

Detect the environment with a command, never from memory or from a branch name:

```bash
<command that prints the environment, e.g. hostname-based case statement, or `echo "$APP_ENV"`>
```

| | <environment 1, e.g. local> | <environment 2, e.g. staging> | <environment 3, e.g. production> |
|---|---|---|---|
| Working tree / branch | <path, branch> | <path, branch> | <path, branch> |
| Service / port | <name, port> | <name, port> | <name, port> |
| Database | <name> | <name> | <name> |
| Config / secrets file | <path> | <path> | <path> |
| What a change here affects | <only me> | <the owner's preview> | <real users> |

Which branches are closed to direct commits: <list, or "none">.

## Data boundary

<State the line user data must never cross: a region, a public repository, test fixtures, logs, chat. If there is none, write "none" and delete this section's rules.>

- Where user data lives: <location>
- What may cross the boundary: <code, prompts, configs, docs, tests; never user data>
- The guard and when it runs: `scripts/check_leaks.py` (tree, index, range); installed git hooks; the release script.
- Private denylist location (outside the repository): <path>

## Release path

Staging first: working branch, then staging, then the owner looks, then the main branch, then production.

```bash
<command: take the release lock>
<command: publish to staging>
<command: validate the exact SHA>   # the deploy-validator agent writes .claude/release-approval.json on GO
<command: deploy>
<command: roll back>                # never gated
<command: release the lock>
```

- Live release is read with: `<command>`
- Release owner or coordinator: <who>
- Quiet hours for deploys, if any: <window>
- Rollback target rule: the last release that worked, not the one below the current in the list.

## Verification by change type

Primary signal is what the user of the product sees. Fill one row per kind of change this project has.

| Change | How to verify |
|---|---|
| Copy or text | <where a person sees it; all locales if it applies> |
| Styles, layout | <screenshots at a phone width and a desktop width; both themes if colors changed> |
| Screen behaviour | <reproduce before the fix; after it, the user path and a neighbouring path> |
| Server endpoint | <module tests + a real request> |
| Config or prompts read at start | <restart, then one live run on staging> |
| Script, utility | <run on harmless data + one negative case> |
| Build | <app launched and the screen opened; "build succeeded" is not a signal> |
| <project-specific> | <...> |

Before "done": <linter command>, <type check command>, tests of the touched modules. Tests that read a
changed file's source text: `grep -l '<file name>' <tests dir>/*`.

## Architecture

- Entry points: <files>
- Data layer: <files>
- Engine / core logic: <files>
- Scripts: <list with one line each>
- External services: <list>

## Open tails

<Dated list of known unfinished things. Check it against the primer before relying on it.>
