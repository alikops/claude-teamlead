---
name: setup
description: Bootstrap a project for the team-lead workflow. Creates project rules, primer, lessons log and config from templates without overwriting anything, and offers the leak guard, git hooks and release templates.
argument-hint: "[project path]"
allowed-tools: [Read, Glob, Grep, Bash, Write, Edit]
---

# /teamlead:setup

Bootstrap the project in `$ARGUMENTS` (default: the current project directory) so that the plugin's hooks and agents have something to work with. The method itself lives in the core skill; this command only creates project files.

Templates live in `${CLAUDE_PLUGIN_ROOT}/templates/`. Never overwrite an existing file: if the target exists, show a diff against the template and ask the owner what to do.

## Steps

1. **Detect the stack.** Look for manifests (`package.json`, `pyproject.toml`, `requirements.txt`, `Cargo.toml`, `go.mod`, `Gemfile`, `app.json`), test runner and linter config, deploy scripts, a `scripts/` folder, CI files. Detect whether this is a git repository and which branches exist. Say in two lines what you found.
2. **Project rules.** If `CLAUDE.md` is absent, create it from `templates/CLAUDE.md` and fill in every fact you can prove by running a command or reading a file; leave `<placeholders>` for the rest and list them. If it exists, read it, compare with the template's sections, and offer to add only the missing sections. Rules about method do not go in this file: it links to the plugin.
3. **State files.** Create `.claude/primer.md` and `.claude/lessons.md` from the templates (the lessons example line is fake; keep it as the format reference or delete it). Create `.claude/teamlead.json` from the template with the release gate disabled. Add `.claude/task.md` and `.claude/release-approval.json` to `.gitignore` (or `.git/info/exclude` if the owner prefers not to touch `.gitignore`).
4. **Leak guard (offer).** Explain in two sentences what it does (blocks emails, IPs, credentials and private denylist words from entering the tree, the index or a pushed range). If accepted: copy `${CLAUDE_PLUGIN_ROOT}/scripts/check_leaks.py` to the project's `scripts/`, create a private denylist file OUTSIDE the repository (default `~/.config/claude-teamlead/denylist.txt`, one word or phrase per line, mode 600) and ask the owner to fill it; never write real names into a file inside the repository. Then offer `${CLAUDE_PLUGIN_ROOT}/templates/install_hooks.sh` to install the git hooks. Hooks can be skipped with `--no-verify`; the release script is the real gate.
5. **Release templates (offer).** If the project deploys, explain what `${CLAUDE_PLUGIN_ROOT}/templates/release/` contains (deploy, rollback, release lock, live check) and offer to copy and adapt it. Adapting needs the owner's answers about environments and commands; do not guess them. Mention the optional release gate: set `releaseGate.enabled` in `.claude/teamlead.json` once a deploy script exists.
6. **Verify each piece** by running it, not by reading it. Run the session hook (`bash ${CLAUDE_PLUGIN_ROOT}/hooks/session-context.sh < /dev/null` from the project) and show that the primer appears; run the leak guard on the tree if installed.

## Finish with a checklist

List each item as created / skipped / already existed, with the command that proves it:

| Item | State | How to verify |
|---|---|---|
| Project rules | | open the file; no unfilled placeholders for facts you can prove |
| Primer, lessons, config | | start a new session; the context block shows them |
| Task reminder | | send a prompt; the loop reminder appears |
| Leak guard and git hooks | | stage a file containing a fake email: the commit must be refused |
| Release templates and gate | | `bash -n` each script; with the gate enabled, a guarded command without approval is refused |

Tell the owner what is left to fill in by hand (placeholders, denylist).
