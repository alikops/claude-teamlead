# Changelog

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
