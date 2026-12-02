---
name: preflight
description: Pre-release checks for one exact commit. Reads the live release, lists and attributes the range, runs the leak guard, pins the SHA, takes the release lock, runs the deploy-validator, and plans the post-deploy active check. Does not deploy.
argument-hint: "[candidate sha, default: HEAD]"
allowed-tools: [Read, Glob, Grep, Bash, Agent]
---

# /teamlead:preflight

Candidate: $ARGUMENTS (default: `git rev-parse HEAD`).

The release path, the shape of a safe release script and the coordinator rules are in `${CLAUDE_PLUGIN_ROOT}/skills/teamlead/references/release.md`. Read it first. This command prepares a release; it never runs the deploy.

## Steps

1. **Pin the SHA.** `git rev-parse <candidate>` and `git status --porcelain`. Everything below is about this one SHA, not a branch name.
2. **Read the live release by running a command** (the project rules file says which; for example the target of a release symlink, or a version endpoint). Do not use memory or the branch name. Show the output.
3. **Show what would ship.** `git diff --stat <live>..<candidate>` and `git log --format='%h %an %s' <live>..<candidate>`. Attribute every commit: yours, another session's, another person's. Work that is not yours ships only with the owner's confirmation; say so in the summary.
4. **Leak guard on the range and the tree** (`scripts/check_leaks.py`, see the data-boundaries reference): both must be clean before anything leaves this machine.
5. **Release lock.** Show the lock; if someone else holds it, wait and do not bypass. Take it before the validator and keep it until the deploy and the live check are finished. Pass your session name to the scripts that take the lock themselves.
6. **Run the deploy-validator** (Agent tool, subagent `deploy-validator`) with the candidate SHA, the target environment and the live release SHA. It returns GO or NO-GO with evidence and writes `.claude/release-approval.json` only on GO. On NO-GO, stop and report the blockers.
7. **One go-ahead per release.** The owner's yes is asked once, by the release coordinator, in the owner's chat, with the SHA, the range summary and the validator verdict. Quote it to whoever runs the deploy. If a permission classifier rejects the quoted approval, do not work around it: ask the owner directly.
8. **Plan the post-deploy active check** before deploying: the live check command, two or three real requests that prove the change works for a user, and where to look at the logs afterwards. After the deploy, run them yourself instead of waiting for the logs to speak.
9. **Rollback readiness.** Name the rollback command and the target release; rollback is never gated by the lock or the release gate.

Report: SHA, live release, range summary with authors, leak guard result, lock state, validator verdict, the post-deploy checks, and what you did not verify. Deploy only when the owner's go-ahead is in hand.
