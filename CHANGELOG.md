# Changelog

## 0.2.1

Start hook budget, primer template, gate history.

- The skill's own metadata version now says 0.2.1 (it still said 0.1.0), and the
  claude.ai install step builds the zip with `--no-denylist`: without it the
  build needs the maintainer's private denylist and fails for everyone else.

- Session-start hook: its output budget is in characters, not bytes, and stays
  under about 9,000 characters in total. Reason: Claude Code (since 2.1.89) saves
  hook output over 10,000 characters to a file and gives the session only a
  2,000-character preview, so a long primer used to reach the session as almost
  nothing (<https://code.claude.com/docs/en/hooks>). New variables
  `TEAMLEAD_PRIMER_MAX_CHARS` (6000), `TEAMLEAD_LESSONS_MAX_CHARS` (1500) and
  `TEAMLEAD_TASK_MAX_CHARS` (1000); each cap covers its whole section, heading and
  note included. `git status` is limited to 15 lines and 300 characters.
- Cut lessons keep the newest lines, starting at a whole line, with the note before
  them. Before, the oldest were kept.
- The primer line cap defaults to 100 (it was 150), and the warning names the real
  length. The old `TEAMLEAD_*_MAX_BYTES` variables are deprecated: they still work,
  as character caps, when the matching `*_CHARS` variable is unset.
- Primer template is now an index: one line per topic with a link to its plan,
  closed topics move to an archive file, under 100 lines.
- Docs: the history of the team's two gates is told accurately. The first deploy
  gate accepted its marker anywhere in the command line, and the payment commit
  gate searched its audit tag in the whole command. After testing, the team narrowed
  both. Both still prove intent, not validation. Also a note to keep manual hook
  backups outside `~/.claude/backups/`.

## 0.2.0

Code fixes.

- Rollback floor in the release templates. Releases ship `release_caps` and
  `release_requires`; the releases directory keeps `.required_caps`. The default
  rollback target skips a release below the floor, a named one is refused before
  the link moves, and `rollback.sh` marks `[BELOW FLOOR]`. `RECORD_ROLLBACK_FLOOR=1`
  makes `deploy.sh` record the floor after a passing live check; the automatic
  rollback warns but is not stopped. `ROLLBACK_BELOW_FLOOR=1` is the emergency
  bypass.
- Leak guard scans binary files, NUL-containing files and UTF-16 content in every
  mode, and whole binary blobs in `--staged` and range modes. A file over the size
  cap (`--max-file-bytes`, `LEAK_MAX_FILE_BYTES`, 50 MB) is reported NOT SCANNED
  and exits 1; `.leakignore <glob> unscanned` accepts the files the glob matches. The cap
  applies to every file in tree mode and to binary blobs only in `--staged` and range
  modes; an added text line that holds a NUL (UTF-16 inside a text diff) is scanned
  the binary way. Stated limits: content added only in a merge commit and removed
  later in the range, and symlinks in tree mode, are not scanned. The "skipped" counter
  is gone from the summary.
- Release gate hook: the rollback exemption is narrower. Rollback commands are
  never gated on any path, but a deploy command that only mentions rollback (a log
  file name, an argument, a comment) is gated. The rule is in the hook's header.
- Release gate hook, no-python3 path: it judges only the command, not the rest of the
  hook input.
- Every release template script handles `-h/--help` and refuses unknown or extra
  arguments with exit 2 before any side effect. `rollback.sh` and `publish_staging.sh`
  used to act on `--dry-run`.
- The rollback floor fails closed when no temporary file can be written (old bash).
- Release rotation keeps both rollback targets: the default one, which holds the floor,
  and the nearest older release that is not marked failed (where the emergency bypass
  goes), even with `KEEP_RELEASES=1`.
- Release gate: a bad `maxAgeMinutes` (not a positive finite number) falls back to 60,
  and an unexpected error after a guarded command matched blocks the command (exit 2)
  instead of letting it through.
- Test harness: the hook tests no longer wait on an attached stdin.

Documentation.

- README, README_ru and the reference now say which mechanics the team ran and
  which are this plugin's stricter design (approval file, SHA pin, lock check,
  "NOT RUN counts as failure", the preflight command).
- `deploy-validator` and `/teamlead:preflight` gain the checks the team ran:
  linter, environment key-name parity (names only), protected files, migration and
  schema files with an explicit yes, a rebuilt front-end bundle, manual steps
  outside the repository, the staging user flow as a blocker, the test command
  identical to the release script's in a clean environment, no verdict on a partial
  run, and stop at the first blocker. The rollback check also checks the floor.
- `release.md`: the rollback floor, the pre-release flow stand without production
  secrets, the gate rule, provenance.
- `data-boundaries.md`: binary scanning, the size cap, a recipe for transfers by
  push. `git-and-sessions.md` links to it.
- `payment-auditor` and `surface-checklists.md`: the project lists its payment
  files; an optional commit gate is described with its weaknesses and a better
  design (not shipped as code); pre-release checks never hold production payment
  keys.
- `memory-and-docs.md`: a session-start hook with no matcher also fires after
  compaction; an optional guard-rules hook. `mobile.md` and `lessons.md` link the
  new rules.
- `docs/MECHANICS.md`: new cards (rollback floor, flow stand, binary scanning, push
  transfer, payment commit gate) and updated gate, validator and template cards.

## 0.1.0 — unreleased

First public cut of a workflow one team ran daily for months while building and
operating a web app, its backend and an iOS app with Claude Code.

- `teamlead` skill: the operating loop (mode line, acceptance contract, risk
  triggers, delegation, acceptance by execution, review cycle, completion
  report) and references for every mechanic.
- Slash commands: `/teamlead:setup`, `/teamlead:task`, `/teamlead:review`,
  `/teamlead:preflight`, `/teamlead:done`.
- Agents: `context-free-reviewer`, `deploy-validator`, `payment-auditor`.
- Hooks: session context (primer, lessons, git, task file), task re-injection
  on every prompt, release gate on guarded commands.
- Leak guard `check_leaks.py` (tree, staged and range modes; private denylist
  kept outside the repo; masked output).
- Release templates: deploy from a commit snapshot with live check and
  auto-rollback, rollback to the last good release, release lock on a git ref,
  fast-forward-only staging, versioned git hooks.
