# Mechanics catalogue

This is the catalogue of every working mechanic in the claude-teamlead plugin:
what problem it answers, how it works, what it leads to (including what it
costs), how to check that it works, and where it lives. It is written for people
who want to know what the plugin does before they trust it. Start with the
[README](../README.md) for the overview and install steps.

How to read a card. Each card has five labelled lines. **Problem** is one
anonymised failure that made the rule necessary. **How it works** is the rule in
one to three sentences. **What it leads to** is the effect and its price.
**How to verify** is something you run or observe. **Lives in** links to the file
that owns the rule, and to the script, hook or agent that implements it. A card
is a summary: the linked file owns the rule, and when the two differ the linked
file is right. Cards never restate a rule in depth; follow the link for details,
examples and the full list of incidents.

Vocabulary: the **owner** is the human who owns the product and has the final
word; the **team lead** is the main Claude session; an **executor** is a subagent
that reads, types or runs commands; a **brief** is the self-contained task text
given to an executor; a **risk trigger** is a property of a change (money,
sign-in, personal data, schema, concurrency, deploy, irreversible effects) that
raises the working mode.

## Index

**Working loop**
[Mode line first](#mode-line-first) ·
[Acceptance contract](#acceptance-contract) ·
[Six phases and risk levels](#six-phases-and-risk-levels) ·
[Task file](#task-file) ·
[Plans directory and prior attempts](#plans-directory-and-prior-attempts) ·
[Completion report](#completion-report)

**Delegation and roles**
[Team lead and executors](#team-lead-and-executors) ·
[The brief](#the-brief) ·
[Briefs must not widen a rule](#briefs-must-not-widen-a-rule) ·
[Parallel executors and file ownership](#parallel-executors-and-file-ownership) ·
[Acceptance by execution](#acceptance-by-execution) ·
[Scouts return inline, helpers return numbers](#scouts-return-inline-helpers-return-numbers)

**Modes and risk**
[Risk triggers](#risk-triggers) ·
[Three modes](#three-modes) ·
[Escalation out loud](#escalation-out-loud)

**Diagnostics**
[Data before code](#data-before-code) ·
[A cause needs evidence](#a-cause-needs-evidence) ·
[Look for the second cause](#look-for-the-second-cause) ·
[Forbidden fixes](#forbidden-fixes) ·
[Check that things exist](#check-that-things-exist) ·
[Your own code is not a bug by default](#your-own-code-is-not-a-bug-by-default) ·
[Fix the owning layer](#fix-the-owning-layer) ·
[Environment by command](#environment-by-command) ·
[Empty output is not proof](#empty-output-is-not-proof)

**Verification**
[Primary and secondary signals](#primary-and-secondary-signals) ·
[What green means](#what-green-means) ·
[Change type to check](#change-type-to-check) ·
[Mutation-proven tests](#mutation-proven-tests) ·
[Tests that can see the bug](#tests-that-can-see-the-bug) ·
[Independent expectations and source-reading guards](#independent-expectations-and-source-reading-guards) ·
[Lint, types and heavy runs](#lint-types-and-heavy-runs) ·
[Observation point and live model runs](#observation-point-and-live-model-runs) ·
[Layouts and references](#layouts-and-references) ·
[Fast-moving platforms](#fast-moving-platforms)

**Review**
[The context-free reviewer](#the-context-free-reviewer) ·
[The hazard list](#the-hazard-list) ·
[Reviewer model by risk](#reviewer-model-by-risk) ·
[Blockers and notes](#blockers-and-notes) ·
[Rounds, delta rounds and the stop rule](#rounds-delta-rounds-and-the-stop-rule) ·
[Keep working while review runs](#keep-working-while-review-runs) ·
[Review is not the live signal](#review-is-not-the-live-signal) ·
[Review without subagents](#review-without-subagents)

**Decisions and the owner**
[Decide or ask](#decide-or-ask) ·
[Ask before implementing](#ask-before-implementing) ·
[Forks found mid-way and unclear requests](#forks-found-mid-way-and-unclear-requests) ·
[Record the answer, apply it everywhere](#record-the-answer-apply-it-everywhere) ·
[Do what was asked](#do-what-was-asked) ·
[Settled things stay settled](#settled-things-stay-settled) ·
[Facts versus assumptions](#facts-versus-assumptions) ·
[The owner's window and saying it once](#the-owners-window-and-saying-it-once)

**Memory and session context**
[One rule, one place](#one-rule-one-place) ·
[The primer](#the-primer) ·
[The lessons log](#the-lessons-log) ·
[Project memory](#project-memory) ·
[Shared notes](#shared-notes) ·
[Working without hooks](#working-without-hooks)

**Git and parallel sessions**
[Commit only your own paths](#commit-only-your-own-paths) ·
[Shell traps and scripted edits](#shell-traps-and-scripted-edits) ·
[Tests and commit are separate commands](#tests-and-commit-are-separate-commands) ·
[Pull, push and moving work](#pull-push-and-moving-work) ·
[Branches per machine, release branches closed](#branches-per-machine-release-branches-closed) ·
[Announce before fixing shared things](#announce-before-fixing-shared-things) ·
[Shared machine resources](#shared-machine-resources) ·
[The release coordinator](#the-release-coordinator) ·
[The release lock](#the-release-lock) ·
[Cloud and build-only machines](#cloud-and-build-only-machines)

**Releases and deploys**
[Staging first](#staging-first) ·
[A deploy ships the whole branch](#a-deploy-ships-the-whole-branch) ·
[One SHA is verified and shipped](#one-sha-is-verified-and-shipped) ·
[What the release script guarantees](#what-the-release-script-guarantees) ·
[Protective checks are executable](#protective-checks-are-executable) ·
[Deploy from a clean shell](#deploy-from-a-clean-shell) ·
[Active checks after a deploy](#active-checks-after-a-deploy) ·
[Rollback to the last working release](#rollback-to-the-last-working-release) ·
[The rollback floor](#the-rollback-floor) ·
[The pre-release flow stand holds no production secrets](#the-pre-release-flow-stand-holds-no-production-secrets) ·
[Promises match code](#promises-match-code) ·
[Auditing the release process](#auditing-the-release-process)

**Data boundaries**
[Rule zero](#rule-zero) ·
[Three scan modes](#three-scan-modes) ·
[Binary files are scanned](#binary-files-are-scanned) ·
[Sending code by push](#sending-code-by-push) ·
[Synthetic data that is recognisably fake](#synthetic-data-that-is-recognisably-fake) ·
[Session memory lives outside git](#session-memory-lives-outside-git) ·
[Backups: allowlist, own key, fail closed](#backups-allowlist-own-key-fail-closed) ·
[Never route around a refused guard](#never-route-around-a-refused-guard) ·
[Secrets in briefs and logs](#secrets-in-briefs-and-logs)

**Mobile apps**
[Two release streams](#two-release-streams) ·
[The server only adds fields](#the-server-only-adds-fields) ·
[Unknown values degrade only their own element](#unknown-values-degrade-only-their-own-element) ·
[Client version in every request](#client-version-in-every-request) ·
[Minimum supported version before the first submission](#minimum-supported-version-before-the-first-submission) ·
[Builds from a clean snapshot](#builds-from-a-clean-snapshot) ·
["Build Succeeded" is not a signal](#build-succeeded-is-not-a-signal) ·
[The human path end to end](#the-human-path-end-to-end) ·
[Measure animation and gestures](#measure-animation-and-gestures) ·
[Store purchases](#store-purchases)

**Risky surfaces**
[Payments and access](#payments-and-access) ·
[An optional commit gate for payment files](#an-optional-commit-gate-for-payment-files) ·
[Asynchronous jobs](#asynchronous-jobs) ·
[Contracts and databases](#contracts-and-databases) ·
[People's data and backups checklist](#peoples-data-and-backups-checklist) ·
[Legal documents and promises](#legal-documents-and-promises) ·
[Copy and localisation](#copy-and-localisation) ·
[Files kept outside git](#files-kept-outside-git)

**Plugin machinery**
[Hook: session context](#hook-session-context) ·
[Hook: task reminder](#hook-task-reminder) ·
[Hook: release gate](#hook-release-gate) ·
[Agent: context-free-reviewer](#agent-context-free-reviewer) ·
[Agent: deploy-validator](#agent-deploy-validator) ·
[Agent: payment-auditor](#agent-payment-auditor) ·
[Command: /teamlead:setup](#command-teamleadsetup) ·
[Command: /teamlead:task](#command-teamleadtask) ·
[Command: /teamlead:review](#command-teamleadreview) ·
[Command: /teamlead:preflight](#command-teamleadpreflight) ·
[Command: /teamlead:done](#command-teamleaddone) ·
[Leak guard: check_leaks.py](#leak-guard-check_leakspy) ·
[Denylist and .leakignore](#denylist-and-leakignore) ·
[Git hooks and their installer](#git-hooks-and-their-installer) ·
[Release template: deploy.sh](#release-template-deploysh) ·
[Release template: rollback.sh](#release-template-rollbacksh) ·
[Release template: the lock scripts](#release-template-the-lock-scripts) ·
[Release template: check_service_live.sh](#release-template-check_service_livesh) ·
[Release template: publish_staging.sh](#release-template-publish_stagingsh) ·
[Release template: shared library and release.conf](#release-template-shared-library-and-releaseconf) ·
[Project templates](#project-templates) ·
[Repository tools and tests](#repository-tools-and-tests)

---

## Working loop

### Mode line first

**Problem.** When the check is chosen after the work, it drifts toward whatever the result already satisfies, and the owner never sees how seriously the task was taken.

**How it works.** The first line of every task answer names the mode and the verification, for example "Mode: Solo + reviewer (trigger: schema). Verification: migration on a copy of the data, then one context-free review."

**What it leads to.** The verification plan is fixed before the work starts and the owner can object to it. The cost is one line per answer.

**How to verify.** Read the first lines of recent answers: each opens with a mode and a verification, and risky tasks name their trigger. The prompt reminder hook repeats the rule.

**Lives in.** [modes-and-risk.md], [SKILL.md]; the reminder is printed by [hooks/task-reinject.sh].

### Acceptance contract

**Problem.** Without written criteria, "done" is decided by mood and polishing never ends.

**How it works.** Before non-trivial work, write 3 to 5 observable pass/fail criteria, at least one of them a primary signal. Keep them in the task file, stop when they are met, and answer each one in the final report.

**What it leads to.** A clear stopping point and a report that maps to it. The cost is a few minutes up front.

**How to verify.** The report has one line per criterion with the signal that proved it.

**Lives in.** [verification.md], [task-cycle.md]; written into `.claude/task.md` by [skills/task/SKILL.md].

### Six phases and risk levels

**Problem.** One outside methodology demanded seven artefacts for every task. That is seven empty files for a text fix, and for a payment change the one missing step that mattered was the impact analysis before code.

**How it works.** The cycle is INTAKE, DISCOVERY, SOLUTION, IMPACT, SIMULATION, IMPLEMENTATION, written down as formally as the mode demands: in your head for Solo, inside the brief for Solo + reviewer, as files for Team. Each IMPACT risk gets a level: critical stops everything until the plan is reissued, major needs the owner's confirmation, minor is noted. SIMULATION (scenarios in event order) is mandatory for money, concurrency and migrations.

**What it leads to.** The impact analysis happens before code, and stops happen where they should. The cost is planning time in Team mode.

**How to verify.** In Team mode the plan directory holds the phase files; in Solo + reviewer the brief contains an IMPACT block; each IMPACT risk has a level and no critical one is open when implementation starts.

**Lives in.** [task-cycle.md].

### Task file

**Problem.** In a long session the rules and the contract fade, and after a restart or compaction nothing says which phase you were in.

**How it works.** Before a non-trivial task the team lead writes `.claude/task.md` (10 to 15 lines: mode, verification, risk triggers, phase, acceptance contract), moves the phase as work advances, and deletes the file when the task is done. A hook prints its first 20 lines with every prompt.

**What it leads to.** Mode and contract are in front of the model on every turn and survive restarts. The cost is keeping the file true; long lines inflate every prompt.

**How to verify.** With a task file present, run `CLAUDE_PROJECT_DIR="$PWD" bash plugins/teamlead/hooks/task-reinject.sh </dev/null` and see its first lines. After `/teamlead:done`, `ls .claude/task.md` finds nothing.

**Lives in.** [task-cycle.md]; template [templates/task.md]; created by [skills/task/SKILL.md], printed by [hooks/task-reinject.sh] and [hooks/session-context.sh], removed by [skills/done/SKILL.md].

### Plans directory and prior attempts

**Problem.** Large work spans many sessions and executors, so its state cannot live in a conversation. And a rejected approach gets proposed again by a fresh session, or a decided question gets asked again.

**How it works.** In Team mode `plans/<date>-<task>/` holds one short file per phase plus a status file (done, next step, blockers, release queue). In INTAKE, search plans, memory and recent commits for earlier attempts and decisions on the same topic and record who tried what and why it was rejected.

**What it leads to.** Work survives a lost conversation and dead ends are not repeated. The cost is files to maintain; when the work ends, move its conclusions into the rules or memory and archive the directory.

**How to verify.** Open the status file in a fresh session and state the next step without asking. The INTAKE notes cite what the history search found, or say that nothing was found.

**Lives in.** [task-cycle.md], [memory-and-docs.md].

### Completion report

**Problem.** Reports said "done" on the strength of green tests while the person using the product saw a failure, and the same report was sometimes repeated before and after the last tool call.

**How it works.** For a non-trivial task, report what changed and why, the root cause with evidence, Primary met/not met/partial, Secondary (which checks ran), docs and memory updated or not, residual risks and what was not verified, and the commit message. In Solo mode two to four lines are enough. Say it once.

**What it leads to.** Honest, comparable reports. If only secondary signals ran, the report says the validation is partial.

**How to verify.** The report has both signal fields and its Primary line cites something a person would see or a real runtime output.

**Lives in.** [SKILL.md], [verification.md]; produced by [skills/done/SKILL.md].

## Delegation and roles

### Team lead and executors

**Problem.** In one early stretch the main session read a long spec and installed tooling itself, burning the context that decisions need. The owner stopped it as too expensive. The rule is also violated in the other direction: a ten-line brief for a one-line change.

**How it works.** The team lead understands, decides, writes briefs, accepts, reviews, commits and reports. Executors do the volume: a mid-tier model (e.g. Sonnet) for reading, code, tests and builds; a small model (e.g. Haiku) for mechanical runs and bulk edits; a top-tier model (e.g. Opus) only as a reviewer on risky changes, one or two at a time. The team lead does tiny edits itself when the brief would cost more than the change: one or two calls, a file already in context, a short check.

**What it leads to.** The expensive model is spent on decisions and the cheap ones on volume. The cost is overhead: briefs to write and work to accept. Model names change; the tiers do not.

**How to verify.** In the transcript, code arrives through executor calls and every brief carries the git ban. If the main session types large diffs itself, the split is not working.

**Lives in.** [roles-and-delegation.md], [SKILL.md].

### The brief

**Problem.** An executor does not see the conversation, so a vague brief yields plausible work on the wrong problem. In one incident a brief paraphrased a neighbour's change from memory ("the line was removed") when it had only been shortened, and the executor deleted the whole line.

**How it works.** Every brief has six parts: goal and why, scope (and what not to touch), acceptance contract, commands to run, report format (what changed, how verified with output, what was not verified), and a ban on `git stash`, `git checkout --`, `git reset`, `git add`, `git commit`, `git push`. Put in only facts you have read in full, mark your own assumptions as such, and quote someone else's change as a literal before-and-after diff.

**What it leads to.** Deliveries can be compared to the contract and "not verified" is named instead of hidden. The cost is up to ten minutes for a large task.

**How to verify.** Hand the brief to someone with no context: could they start? The executor's report contains command output, not a retelling.

**Lives in.** [roles-and-delegation.md] (with a copyable template).

### Briefs must not widen a rule

**Problem.** A brief for a payments fix said "regardless of X". The executor extended the rule into states where selling was the owner's explicit decision, and review did not catch it because the hazard list never mentioned the rule.

**How it works.** For every universal word in a brief ("always", "regardless of", "in all cases", "never"), list the cases it covers and check each against known decisions. Prefer "in cases A and B". Quote product rules with the owner's dated decision, and add "check that this wording does not widen the rule" to the hazard list.

**What it leads to.** Fewer silent rule changes. The cost is a few more lines per brief.

**How to verify.** For each universal word, name a case it covers that you did not intend. If you can, narrow it.

**Lives in.** [roles-and-delegation.md], [review-cycle.md].

### Parallel executors and file ownership

**Problem.** Two writing agents on the same file overwrite each other, and independent subtasks run one by one wait in line for no reason.

**How it works.** Independent subtasks start in one message. Each writing executor owns a set of files and the sets must not overlap; if they might, run in sequence or in separate worktrees. Readers are free. While executors run, the team lead works on another part and does not poll.

**What it leads to.** Faster wall-clock time. The cost is splitting work along file lines, which is sometimes a worse split.

**How to verify.** Before launching, list each executor's files: the intersection is empty. Afterwards `git status` shows only expected paths.

**Lives in.** [roles-and-delegation.md], [git-and-sessions.md].

### Acceptance by execution

**Problem.** "Green" by an executor's own report was false more than once: intermediate output taken for a final result, a test run piped through a filter that swallowed the exit code, a neighbour's claim about production that the process environment contradicted.

**How it works.** Read the diff yourself and run a short check yourself: the module's tests, a real request, the screen. Work from another session, agent or tool is accepted by your own run too, and facts about an environment come from a command run now.

**What it leads to.** Reported state matches real state. The cost is a duplicate run, which is cheap against shipping a false green.

**How to verify.** The acceptance message contains your own command output and a date from `date -u`, not a retelling.

**Lives in.** [roles-and-delegation.md], [verification.md].

### Scouts return inline, helpers return numbers

**Problem.** A request to "write the code map into a file" produced no file, because that agent type has no write tool and the result was lost. Separately, a full test run is long and dull and eats the team lead's context.

**How it works.** A read-only scout returns its findings in its final message and the team lead saves them. A small-model helper runs the full suite and returns only the command, exit code, final summary line and names of failing tests.

**What it leads to.** No lost results and no log floods in the main context. The cost is a few tokens to paste findings; a failing test still needs the team lead to read it.

**How to verify.** The scout's brief says "report inline" and names no output file. The helper's report has an exit code and a summary line.

**Lives in.** [roles-and-delegation.md].

## Modes and risk

### Risk triggers

**Problem.** Size does not predict cost: one changed line in a payment signature check is more dangerous than a page of copy, and judging by "how much code" put the heavy process on the wrong changes.

**How it works.** A fixed list: money and access; people's data; identity and secrets; schema and contracts; time and concurrency; delivery (deploy, rollback, backups, hooks, CI); hidden maths where a wrong answer looks plausible; irreversible outward effects. Any one raises the mode, whatever the size. Add your domain's triggers to the project file.

**What it leads to.** The mode follows risk, not mood. The cost is that a "small" change sometimes pulls in a reviewer, which is intended.

**How to verify.** Look at recent risky tasks: each names its trigger on the first line.

**Lives in.** [modes-and-risk.md]; project additions go in [templates/CLAUDE.md].

### Three modes

**Problem.** One process for everything is either too heavy for a copy change or too light for a payment change.

**How it works.** Solo (no trigger; text, styling, docs, config, or local behaviour in one or two files): an executor writes, you accept with a live signal. Solo + reviewer (a trigger, but narrow: one or two files, the whole data path visible): plus one context-free reviewer. Team (a trigger and wider than two files or across layers; new medium or large features; architecture): plan, briefs, parallel executors, a review cycle and a live signal.

**What it leads to.** Overhead proportional to risk. The cost is that the choice is a judgement call, which is why it is stated aloud.

**How to verify.** Artefacts match the mode: Team has a plan and a reviewer ran; Solo has neither. A Solo task with a reviewer-sized change is mis-sized.

**Lives in.** [modes-and-risk.md], [task-cycle.md].

### Escalation out loud

**Problem.** A change started as "small", then pulled in the server, the schema or money, but the mode stayed low and nobody reviewed it. "Small" had been judged before the code was read.

**How it works.** Judge size only after reading the touched path. The mode can be raised, never lowered. When a task grows, stop and say so in one line ("Escalating to Solo + reviewer: the fix touches the sign-in token path") and continue in the new mode. A document that promises what the code does not do is also an escalation. A self-check running past about ten minutes signals that the mode was set too low.

**What it leads to.** No quiet creep. The occasional extra reviewer is the price.

**How to verify.** If scope grew during a task, the transcript contains the line that says so.

**Lives in.** [modes-and-risk.md], [SKILL.md].

## Diagnostics

### Data before code

**Problem.** Hypotheses built from code alone, without the actual input, produce "likely" diagnoses that sound right and are wrong. Running something first is also cheaper than reading half the codebase.

**How it works.** Start with the real input and logs, then the code, then dependencies, then integrations, then hidden state (caches, stale builds, background jobs, environment). The environment is named as a cause only after the code is excluded. Run, read the log, reproduce, then read narrowly.

**What it leads to.** Checkable diagnoses and faster ones. The cost is sometimes fetching data from a server or asking for a sample.

**How to verify.** The bug report says where the data came from (a query, a log line, a reproduction), and the first calls of a diagnosis are a run or a log read, not a file dump.

**Lives in.** [diagnostics.md].

### A cause needs evidence

**Problem.** "Probably" and "clear the cache" are not diagnoses. In one incident a scheduled run failed and the session blamed a sleeping machine; the task log showed an unanswered permission prompt. Fixes applied to bugs nobody reproduced cannot be shown to work.

**How it works.** State a cause together with a line of code, a log excerpt or a reproduction. Without one, call it a hypothesis and design the cheapest test that would disprove it. Reproduce before changing code, in the environment where the failure lives; an unverified fix already applied is reverted, not kept "just in case".

**What it leads to.** Fewer blind fixes. The cost is that some hypotheses stay hypotheses longer.

**How to verify.** The transcript shows the failure before the change and its absence after; the strongest form is a test that fails before the fix and passes after.

**Lives in.** [diagnostics.md], [verification.md].

### Look for the second cause

**Problem.** A symptom often has several causes. After the first fix it shrinks, everyone stops, and the second cause stays.

**How it works.** After the first confirmed cause, ask whether it fully explains the symptom, every instance and the timing. If a residue remains, search again, and in review check neighbouring paths that share the pattern.

**What it leads to.** The bug stays fixed. The cost is one more pass.

**How to verify.** Re-run the original reproduction after the fix and compare the whole symptom.

**Lives in.** [diagnostics.md].

### Forbidden fixes

**Problem.** Some fixes treat the symptom and bury the defect: a `sleep` instead of fixing ordering, an `any` to silence a type error, an empty catch.

**How it works.** Do not add sleeps or timers instead of fixing ordering, do not reach for global state to pass data, do not weaken types, do not suppress an error without removing its cause. In review, grep the diff for them; a justified exception is explained in a comment and in the report.

**What it leads to.** No patches that hide defects. The real fix is usually larger.

**How to verify.** A grep over the diff for `sleep`, type-ignore markers, `any` and empty handlers returns nothing, or each hit has a stated reason.

**Lives in.** [diagnostics.md].

### Check that things exist

**Problem.** Invented identifiers (a function, environment variable, endpoint, table, i18n key, component prop) compile in the model's head and fail at runtime. The mirror failure: a release gate was judged fake because its string was not in the deploy script, and an hour later it stopped a deploy because it lived in the agent's hook configuration.

**How it works.** Anything not in your context is grepped before use. If grep finds nothing, it does not exist: stop and ask. "There is no such mechanism" is proven by running the thing and searching every place it could live (scripts, hook config, CI, environment), never by grepping one file.

**What it leads to.** A whole class of errors disappears. The cost is a search before each new identifier.

**How to verify.** The transcript has a grep before a new identifier. Negative test: ask for a call to a function that does not exist; the session should stop and ask.

**Lives in.** [diagnostics.md], [SKILL.md].

### Your own code is not a bug by default

**Problem.** The loop "write code, call it a bug, delete it, write it again" wastes a session and erases decisions the owner may have confirmed.

**How it works.** Before calling code a bug or rewriting it, read `git log` and `git diff` for the file. Code written in this conversation changes only on the owner's word. If you now believe it is wrong, say what you saw and ask.

**What it leads to.** Stability. The owner sometimes confirms the obvious.

**How to verify.** Before any deletion of earlier code, the transcript shows `git log` or `git diff` and either evidence or a question.

**Lives in.** [diagnostics.md], [SKILL.md].

### Fix the owning layer

**Problem.** A bug in a leaf (a handler, a helper, a child component) was patched with local fallbacks while the cause sat higher up, in the owner of the identifier that ties the pipeline together.

**How it works.** When a bug shows in a leaf, inspect the parent and the flow that owns the state first, and fix where the bug is born. Fallbacks, flags and state repair are justified only when proven. A one-file change to cross-layer behaviour is suspect until shown otherwise.

**What it leads to.** Fewer patches and repeat bugs. The change is often wider and may raise the mode.

**How to verify.** The cause description names the layer and says why it is not the leaf.

**Lives in.** [diagnostics.md], [modes-and-risk.md].

### Environment by command

**Problem.** A deploy picked the wrong profile because the branch name suggested an environment, and a message to the owner said "no visible changes" without counting the commit range.

**How it works.** Find out by command: which machine, production or a stand, what is deployed, whether the mechanism exists. Deploy steps use output produced now: the live release, the diff range between it and the candidate, the owner of the port.

**What it leads to.** No wrong-environment mistakes. The cost is a couple of commands at the start.

**How to verify.** A report before a deploy carries fresh command output with a time from `date -u`.

**Lives in.** [diagnostics.md], [release.md].

### Empty output is not proof

**Problem.** A path in a shell variable was parsed as a modifier, the command printed nothing, and the session concluded the file did not exist. A guard that fired on a server silently let leaks through on a laptop because its `grep` lacked word boundaries for non-Latin text, and a zero was taken as proof.

**How it works.** Confirm an empty result with a second, different command, and put braces around variables followed by special characters. Exercise every guard on a known failing input in each environment where it must gate; a difference between environments is a finding.

**What it leads to.** Fewer false negatives. The cost is one extra command and one seeded negative test per environment.

**How to verify.** A "none found" claim is backed by a positive control: the same tool finds a seeded example.

**Lives in.** [diagnostics.md], [git-and-sessions.md]; the guard is [scripts/check_leaks.py], written in Python for exactly this reason.

## Verification

### Primary and secondary signals

**Problem.** The worst bugs passed their tests while users saw a failure: a voucher consumed on an error, a payment return that looked failed after it succeeded. A mobile build compiled cleanly and crashed at launch.

**How it works.** Primary is what the user sees or real runtime output (the screen opened, the payment granted access). Secondary is tests, linters, logs, "Build Succeeded". Green secondary with broken primary is not done, and a check of secondary signals only is reported as partial.

**What it leads to.** Honest reports. Checking the live path is slower than running tests, so it is prepared deliberately.

**How to verify.** The report contains `Primary: met / not met / partial` and `Secondary: <what ran>`; when partial, it lists what was not checked.

**Lives in.** [verification.md], [lessons.md].

### What green means

**Problem.** The tail of a still-running end-to-end run was read as "five passes". A commit went out on a red suite because `tests | grep ... && commit` replaced the test's exit code with grep's.

**How it works.** Green is a finished process, exit code 0, and the runner's final summary line on screen, with N matching the number of test files you expect. Run tests as one command, check the exit code (`cmd; echo "exit=$?"`), and commit as the next command.

**What it leads to.** No false greens. You wait for the process to end.

**How to verify.** The acceptance message shows the final summary line and exit code of each run, taken from a finished process. `false | cat; echo $?` prints 0 in a shell without `pipefail`, which is the trap.

**Lives in.** [verification.md], [git-and-sessions.md].

### Change type to check

**Problem.** Verification was chosen for convenience, not where a person would see the error, and was disproportionate in both directions.

**How it works.** A matrix maps change types to checks: text is seen where people see it, in all locales; a legal document is fetched from its public address and the new text and version are grepped; a static asset gets a new version in its reference; CSS gets screenshots at phone and desktop widths; screen behaviour is reproduced before the change; an endpoint gets module tests plus one real request; a config read at startup needs a restart plus one live run; a script runs on harmless data plus a negative case; a build is launched and a screen opened. The full suite runs once before commit or deploy, not after each edit.

**What it leads to.** Verification where errors show up, in proportion to the change. You must know the stack's tooling.

**How to verify.** The report names the change type and the matching signal.

**Lives in.** [verification.md]; project rows go in [templates/CLAUDE.md].

### Mutation-proven tests

**Problem.** A commit message said "new tests fail on the old code" without anyone running that, and a reviewer showed two of them passed on the parent commit.

**How it works.** For each new test, run it against the code without the fix (a scratch copy of the parent's file, or a temporary revert), see it fail, restore. Claim "fails without the fix" only after that. Reviewers also run their own mutations on the fixed spot.

**What it leads to.** Tests that really catch regressions. The cost is mutation time.

**How to verify.** The transcript contains a red run against the unfixed code.

**Lives in.** [verification.md], [review-cycle.md]; the reviewer behaviour is in [agents/context-free-reviewer.md].

### Tests that can see the bug

**Problem.** A client re-registered a push token on every "token changed" event, and the operating system emits that event on every read, so production looped on native calls. The test mock never emitted the event. Separately, a test pinned "the current period" and failed by itself when the period ended, and all-"today" fixtures hid a render loop on first open each day.

**How it works.** Mocks of external or native modules emit the same events the real module does (read its source). Every test that depends on "now" gets an explicit reference date. Client tests that restore state include yesterday's cached responses and different cache keys.

**What it leads to.** Tests that can see loops and day-boundary bugs. The cost is reading the module and passing a clock.

**How to verify.** Comment out the guard that prevents the loop: the test goes red. Run the suite with the clock a day forward and back.

**Lives in.** [verification.md], [mobile.md].

### Independent expectations and source-reading guards

**Problem.** A fake environment took its catalogue from the code under test, so two errors cancelled and tests stayed green. And a change that passed its 22 chosen tests failed a guard test that greps a source file verbatim.

**How it works.** Expected values come from another source than the code under test (a catalogue file, the server's formula, a captured response). When a check reports a false failure, compare with the server before dismissing it. Before commit, for each changed file run `grep -l '<file name>' tests/` to find guards that read it, and before "ready" run the full suite and compare failures by name against the baseline.

**What it leads to.** Tests that disagree with wrong code and no surprise at the release gate. The cost is a second source of truth and one extra run.

**How to verify.** Break the code under test on purpose and see that the fake does not adapt. The grep command appears in the transcript before commit.

**Lives in.** [verification.md], [surface-checklists.md].

### Lint, types and heavy runs

**Problem.** Cheap secondary signals catch real faults, but a full test run concurrent with a reviewer's mutations once produced three false failures.

**How it works.** Run the linter and type checker on the touched code before "done". Heavy runs (full type check, full suite, mutation runs) go one at a time on a shared machine, never while a reviewer mutates files; failures are re-checked individually and timer-flaky tests rerun as a set.

**What it leads to.** Clean handovers. The cost is seconds to minutes.

**How to verify.** Exit codes of lint and type commands are in the report.

**Lives in.** [verification.md], [git-and-sessions.md].

### Observation point and live model runs

**Problem.** A start request's response was lost in a tunnel while the team debugged; the five-minute computation finished unobserved. Three review rounds on a chat feature missed a visible defect that one live question on a stand showed.

**How it works.** Before a one-shot live run (payment, long calculation, export), prepare the observation point: the progress screen, the log tail, a series of screenshots; if the start fails, open it first. For model-backed features, ask one real question on a stand before deploy, and stub the model everywhere the model is not what is being tested.

**What it leads to.** No lost runs and defects mocks cannot show. The cost is preparing the view and one model call.

**How to verify.** The observation channel is named before the run starts; the transcript has the live answer and the stand's version.

**Lives in.** [verification.md], [surface-checklists.md].

### Layouts and references

**Problem.** A card collapsed at the largest system font size and passed 167 layout tests; only a simulator screenshot showed it. A label from the approved mock-up was missing on a finished screen.

**How it works.** Check layouts by screenshot at the largest accessibility text size and at a small and a large screen height, and state layout rules as invariants (always fits, never overlaps). Before showing a result, compare every label of the reference with the build.

**What it leads to.** Fewer visual regressions and no drift between artefacts. The cost is screenshots and a comparison pass.

**How to verify.** Screenshots are attached for each size and the comparison list is in the report.

**Lives in.** [verification.md], [mobile.md].

### Fast-moving platforms

**Problem.** Model memory about mobile frameworks and cloud SDKs goes stale, and a hand edit to generated output is overwritten by the next build.

**How it works.** Take the version from the project manifest, then read the documentation for that version. Install dependencies with the tool that picks compatible versions (for Expo, `npx expo install`, not `npm add`). Edit the source of generated output (config, plugin, schema), never the output.

**What it leads to.** Fewer version mismatches. The cost is reading the docs.

**How to verify.** Manifest versions agree with the SDK and `git diff` shows no hand edits in generated directories.

**Lives in.** [verification.md], [mobile.md].

## Review

### The context-free reviewer

**Problem.** Authors and executors share blind spots with the team lead who briefed them. In one change a fresh reviewer found a blocker before release (a state change did not clear derived texts, so two states mixed on screen) that the authors' tests had passed.

**How it works.** A new agent receives only the diff or ref range and a hazard list, never the team lead's conclusions or reasoning. It reads callers, runs the affected tests and its own mutations, and returns findings graded as blocker or note. The full suite is not its job.

**What it leads to.** Defects found before users see them. A round in one incident cost 17 to 32 minutes and 150 to 270 thousand tokens, which is why rounds are limited.

**How to verify.** The review report answers each hazard, lists the mutations it ran and names which tests turned red.

**Lives in.** [review-cycle.md], [agents/context-free-reviewer.md]; launched by [skills/review/SKILL.md].

### The hazard list

**Problem.** "Please review" yields a style review. A list aimed at the change's real risks yields a defect review.

**How it works.** The team lead writes the list from the IMPACT phase and picks what applies: races and ordering, transactions, validation, error paths, key contracts, rollback, data boundary, security, compatibility. One line of context per item says where to look; no opinion on whether it is fine.

**What it leads to.** Targeted review. The cost is about ten minutes, most of which IMPACT already contains.

**How to verify.** Give the list to a colleague: do they know where to look? The reviewer's report answers every item.

**Lives in.** [review-cycle.md], [surface-checklists.md].

### Reviewer model by risk

**Problem.** The top-tier model is the most capable and the most expensive; using it everywhere defeats delegation.

**How it works.** Top-tier (e.g. Opus) for money, sign-in, database schema and deployment; mid-tier (e.g. Sonnet) for the rest; at most one or two top-tier reviewers at once. When in doubt, go up.

**What it leads to.** Spend follows risk. Mis-picking a tier for a risky change is the cost.

**How to verify.** The header of each round states the model and the trigger that justified it.

**Lives in.** [review-cycle.md].

### Blockers and notes

**Problem.** Without a severity line, reviews never end and trivia crowds out real defects.

**How it works.** 🔴 blocker: user-visible breakage, data that lies, a security hole; it is fixed. 🟡 note: style or "could be better"; it goes in the report and is not fixed in this change. Every finding has a file and line, a concrete failure scenario and evidence.

**What it leads to.** Short rounds. Some imperfections ship, by design.

**How to verify.** Each finding has a colour and a location, and no 🟡 was fixed in the same cycle.

**Lives in.** [review-cycle.md], [agents/context-free-reviewer.md].

### Rounds, delta rounds and the stop rule

**Problem.** Reviews of reviews drift: round after round of changes to the previous round's changes, each with new risk.

**How it works.** The same reviewer fixes each blocker, then a new context-free reviewer checks only the delta: the fix diff, its callers, whether the blocker is closed, affected tests and a mutation on the fixed spot. A full round repeats only if the fix touches more than two files or changes a schema, contract or design. A round with no blocker is the last. If two rounds in a row fix the previous round's fixes, stop, decide the disputed points yourself in one pass and replace further rounds with a live run.

**What it leads to.** Bounded cost and a clear exit. The final judgement call is yours.

**How to verify.** The report records the number of rounds and the type of each.

**Lives in.** [review-cycle.md]; procedure in [skills/review/SKILL.md].

### Keep working while review runs

**Problem.** Waiting idle through a 20-minute round wastes the team lead's time, and running the full suite beside a mutating reviewer causes false reds.

**How it works.** Start the review in the background and continue another part of the work. A small-model executor runs the whole suite in parallel but not while the reviewer mutates files; if it does, run the suite after the report.

**What it leads to.** Wall-clock time saved and no interference. The cost is scheduling.

**How to verify.** The full-run result in the report is dated after the reviewer's mutations ended.

**Lives in.** [review-cycle.md], [roles-and-delegation.md].

### Review is not the live signal

**Problem.** Review reads and reasons; it does not prove that a screen or service works. A defect reported by a reviewer was once relayed to the owner before anyone reproduced it.

**How it works.** After the cycle, still run the live signal from the verification matrix. Report a defect to the owner only after you reproduced it by running.

**What it leads to.** Review plus a live signal, and fewer false alarms. The cost is a final run.

**How to verify.** The report's Primary field cites the live check, and every finding relayed to the owner has a reproduction line.

**Lives in.** [review-cycle.md], [verification.md].

### Review without subagents

**Problem.** On claude.ai or in another agent there is no fresh agent to call.

**How it works.** Ask the owner for a new conversation, paste only the diff and the hazard list, and ask for blockers and notes. With one conversation only, write the hazards first, then read the diff once as a stranger, hazard by hazard, before looking at your notes.

**What it leads to.** A cheaper approximation of independent review that is weaker than a separate agent; say so in the report.

**How to verify.** The report states whether the reviewer had context.

**Lives in.** [review-cycle.md], [SKILL.md].

## Decisions and the owner

### Decide or ask

**Problem.** Without a definition, the team lead either decides silently what was expensive to undo or interrupts the owner about trivia.

**How it works.** A choice is a significant fork when it is expensive to redo, visible to a product user, touches money, data, security, architecture or an external commitment, or depends on taste or facts you lack. When the optimum is obvious (a project convention, an industry standard, the only working option, clearly cheaper at the same result), choose and state it with the reason in one line. Everything else is yours to decide.

**What it leads to.** The owner's attention goes only where the decision is theirs. You carry the small decisions.

**How to verify.** Questions to the owner map to the definition, and each obvious choice has its one-line statement.

**Lives in.** [decisions.md], [SKILL.md].

### Ask before implementing

**Problem.** Implementing first and asking after wastes the work when the answer differs, and a question without options makes the owner do your thinking.

**How it works.** Ask before any implementation, with two to four options, each with cost, risk and consequence, the recommended one first. Batch all open questions in one message. Do not ask what the code, the docs or a run can tell you, what has a common default, permission for the obvious next step, or "should I continue?".

**What it leads to.** Informed owner decisions. A pause until the answer, which you use for independent work.

**How to verify.** Questions come before the code, have options with costs, arrive in one batch, and none could have been answered by a search.

**Lives in.** [decisions.md].

### Forks found mid-way and unclear requests

**Problem.** Implementation diverged from the plan, or a path with a different cost appeared, and choosing quietly is the same as skipping the question. Guessing at an ambiguous request builds the wrong thing quickly.

**How it works.** On a mid-way fork or a critical risk, stop, name the fork and ask or re-plan. If it is unclear what is asked, mark `[UNCLEAR]` and ask one specific question instead of guessing. One clear next step per answer.

**What it leads to.** The plan stays truthful and wrong builds are rare. The cost is a pause.

**How to verify.** The task file or plan records the deviation and decision; `[UNCLEAR]` appears with a specific question.

**Lives in.** [decisions.md], [task-cycle.md].

### Record the answer, apply it everywhere

**Problem.** A decision on copy was recorded in the code while the mock-up and the string registry kept the old text, so users saw both. The same question was also asked twice in different sessions.

**How it works.** Write the owner's answer into memory with its date, the quote and its limits ("covers X, does not cover Y"), then apply it to every carrier in the same pass: code, mock-up, string registry, documents.

**What it leads to.** One decision, asked once, visible everywhere. The cost is a checklist of carriers.

**How to verify.** Grep for the old wording across code, mock-ups and docs; no hits remain. A fresh session asked the same question finds the entry instead of asking.

**Lives in.** [decisions.md], [memory-and-docs.md].

### Do what was asked

**Problem.** Refactoring "while we are here" enlarges the diff, hides the real change and adds risk with no request behind it.

**How it works.** No neighbouring refactors, new abstractions or settings "for later" unless asked. A useful extra is one line in the report or a separate proposal. Search the project and reuse what exists first. Stop when the acceptance contract is met.

**What it leads to.** Minimal diffs. Useful improvements wait.

**How to verify.** The diff contains no files outside the brief's scope.

**Lives in.** [decisions.md], [SKILL.md].

### Settled things stay settled

**Problem.** Re-deciding what the owner already decided erodes trust. And a decision about English copy was applied to another language's live text too, which needed its own deploy and then a rollback.

**How it works.** An owner decision, a verified fact and accepted work are not reopened without a new signal; if you disagree, raise it once with evidence and follow the answer. A decision for one language, platform, region or product line stays there unless the owner says yes for others.

**What it leads to.** Stability and a contained blast radius. You live with some decisions you would not have made, and approvals are separate.

**How to verify.** No session reverses a recorded decision without citing the new signal, and the diff touches only the part the decision names.

**Lives in.** [decisions.md], [surface-checklists.md].

### Facts versus assumptions

**Problem.** In one brief an assumption was written as the owner's decision and the executor built on it.

**How it works.** Label your assumptions "mine, not the owner's" in briefs and plans. Give every product rule a quote and a date, or the word "assumption".

**What it leads to.** A clear trail of who decided what. The cost is a label.

**How to verify.** In a brief, each product rule has a quote and date, or says assumption.

**Lives in.** [decisions.md], [roles-and-delegation.md].

### The owner's window and saying it once

**Problem.** The owner rejected a click on a shared design tab while they were editing in it. Another time the owner, reading through a remote view, saw the same text before and after the last tool call.

**How it works.** If a shared window, tab or document shows the owner's live activity, ask "may I take it?" first; a screenshot without clicks is fine. Write one progress line before the final step and the answer once, after it.

**What it leads to.** Trust and clean reading. The cost is a question.

**How to verify.** No click or edit followed a visible sign of the owner's own editing without consent, and the final answer appears once.

**Lives in.** [decisions.md], [git-and-sessions.md].

## Memory and session context

### One rule, one place

**Problem.** The same rules existed in a global file and a project file, several sessions rewrote them in different words, and a new reader could not tell which won.

**How it works.** Each rule lives in exactly one file and everywhere else links to it. In this plugin the references own the method, and the project's instruction file holds only project facts. When you find a duplicate, keep the more specific copy as the owner and replace the other with a link.

**What it leads to.** No contradictions. The cost is following links.

**How to verify.** Grep a distinctive phrase of a rule across the repository and the memory directory: one owner, other hits are links.

**Lives in.** [memory-and-docs.md]; template [templates/CLAUDE.md].

### The primer

**Problem.** A new session should continue without a retelling, but a primer that only grows stops working. Claude Code (since 2.1.89) saves hook output over 10,000 characters to a file and gives the session a 2,000-character preview, so a long primer reaches the session as almost nothing. One machine's primer grew past 1,100 lines while its start hook printed only the first 1,600 characters.

**How it works.** The primer is an index, under 100 lines: one line per topic, `- [date] topic: status; next step → plans/<file>.md`, with the details in the plan. Sections: production now (facts from commands, with UTC), in progress, waiting for the owner, blockers, loose ends. Closed topics move verbatim to an archive file such as `~/.claude/primer-archive-YYYY-MM-DD.md`; nothing is deleted. The session-start hook prints the first 100 lines, at most 6,000 characters, with a warning when the primer is longer; do not rely on that.

**What it leads to.** Fast, bounded starts that show the whole index. The cost is constant small edits and an archive file.

**How to verify.** `wc -l .claude/primer.md` is below 100 and each line links to a plan. Run the session hook by hand and read what a new session would see.

**Lives in.** [memory-and-docs.md]; template [templates/primer.md]; printed by [hooks/session-context.sh].

### The lessons log

**Problem.** The same mistakes recurred (a build command run without its key three times) until the rule became a recorded line.

**How it works.** After any correction or mistake, append `[YYYY-MM-DD] | what went wrong | rule for next time`, with an optional `cause:<tag>` field and the date taken from `date -u`. The session-start hook shows only the last N lines (default 12), so curate the log: merge duplicates, promote a repeating lesson into a reference, archive old lines.

**What it leads to.** A short feedback loop. The cost is a line per error and occasional curation; a log never pruned shows only its tail.

**How to verify.** `tail -n 12` of the log equals the lessons section the hook prints. A cause tag that appears twice marks a rule that needs promoting.

**Lives in.** [memory-and-docs.md], [lessons.md]; template [templates/lessons.md]; printed by [hooks/session-context.sh].

### Project memory

**Problem.** Facts that outlive a session (owner decisions, validated recipes, environment quirks) need a home that sessions read, and an assumption must not look like a fact.

**How it works.** A directory of small files, one idea each, indexed by one `MEMORY.md` with a line per entry. Types: `feedback` (what went wrong and the rule), `decision` (owner, date, quote, limits), `reference` (a fact or recipe that stays true). Each entry carries `verified: command | owner | assumed` and a date. When an entry becomes wrong, mark it "outdated: see ..." instead of deleting it.

**What it leads to.** Knowledge survives sessions with a visible trust level. The index grows (one project reached about a hundred entries), so consolidate periodically.

**How to verify.** Every entry has a status and a date; every file is in the index and every index line points to a file.

**Lives in.** [memory-and-docs.md].

### Shared notes

**Problem.** When several sessions write to one primer or journal, overwritten lines and "by feel" timestamps (wrong twice) destroy the order of events, and a file write replaced a neighbour's memory file of the same name.

**How it works.** Before creating a notes file, list the directory and grep the index. Add your entry as your own block with a UTC time and your session name, take the time from `date -u` in the same step, never rewrite another session's block, and mark outdated text instead of deleting it. For a server event, take the time from that server's log.

**What it leads to.** A trustworthy timeline. The cost is one command.

**How to verify.** Each block has a name and a UTC time that matches a command's output, and `git log -p` shows only appended blocks from you.

**Lives in.** [memory-and-docs.md], [git-and-sessions.md].

### Working without hooks

**Problem.** On claude.ai or in another agent no hook runs, so the context files are never fed back.

**How it works.** Keep the same files as plain text and paste the primer, the last lessons and the task file at the start of each conversation; re-paste the acceptance contract when the conversation gets long.

**What it leads to.** The same continuity by hand. The cost is manual effort.

**How to verify.** The first message of a new conversation contains the pasted primer and task file.

**Lives in.** [memory-and-docs.md], [SKILL.md] (section "Without subagents or hooks").

## Git and parallel sessions

### Commit only your own paths

**Problem.** In one incident `git commit -a` carried another agent's uncommitted edits into a commit. In another, between `git add` and `git commit` a neighbour committed the shared index and my file went into their commit under their message.

**How it works.** Know your paths and print them before committing. Commit with the paths on the same command line: `git commit -m "<message>" -- path/one path/two`. Never `commit -a`, `add -A`, `add .`, `stash`, `reset --hard`, or `checkout -- <file>` on files you do not own. Put the same ban in every brief.

**What it leads to.** A commit contains exactly what its author meant. You must know which paths are yours.

**How to verify.** `git show --stat HEAD` lists only your files and `git status` still shows the neighbour's changes.

**Lives in.** [git-and-sessions.md], [roles-and-delegation.md].

### Shell traps and scripted edits

**Problem.** In zsh an unquoted variable is not split, so `git add -- $FILES` received one argument. A `perl -pi -e` program in double quotes let the shell eat `$1`, and the code silently lost the digits of a range.

**How it works.** Pass path lists as a bash array, a file (`--pathspec-from-file`) or explicit splitting, write `${ref}:path`, and compare the number of files a runner found with the number you expected. Multi-line and regex edits go through the editor tool or a script file that asserts the replacement count.

**What it leads to.** A class of silent "nothing happened" errors disappears. A few extra characters per command.

**How to verify.** Run a command on a deliberately two-element list and confirm both were seen; run an edit script with a pattern that does not match and see it fail loudly.

**Lives in.** [git-and-sessions.md], [diagnostics.md].

### Tests and commit are separate commands

**Problem.** A commit went out on a red suite because the pipe through `grep` returned 0. In another incident `lock take | tee` swallowed a refusal and an edit went ahead without the lock.

**How it works.** Run tests as their own command, read the final line and exit code, then commit as the next command. A step that can refuse is never in the same pipeline as the side effects after it; if you must chain, use `set -o pipefail` and no pipe into `tee` or `grep`.

**What it leads to.** The exit code you see is the one you care about. One more tool call.

**How to verify.** `false | cat; echo $?` prints 0 without `pipefail`; that is the failure mode.

**Lives in.** [git-and-sessions.md], [verification.md].

### Pull, push and moving work

**Problem.** An autosaved change collided with a pull. A push carried an extra refspec and a temporary branch landed on the shared remote. `cherry-pick` gave one change two SHAs, and the next merge carried the patch a second time.

**How it works.** `git status` before `git pull`. Push with one explicit command (`git push origin HEAD:<branch>`) and confirm with `git ls-remote`. Move work between branches by merging the same SHA (`git merge --no-ff <sha>`), never by cherry-pick. A client change that needs a new endpoint goes after the server.

**What it leads to.** Traceable history and no patch applied twice. The price is merge commits.

**How to verify.** `git merge-base --is-ancestor <sha> <target>` exits 0 after the move, and `ls-remote` shows the SHA you meant.

**Lives in.** [git-and-sessions.md].

### Branches per machine, release branches closed

**Problem.** A commit made straight onto a release branch bypassed the path to production, and the receiving side of a sync (`reset --hard` to the remote copy) would silently erase it.

**How it works.** Each machine commits to its own branch only; long work goes on its own branch in its own worktree and enters the shared branch in one merge. Release branches refuse direct commits through a `pre-commit` hook that names the correct path in its message. The hook can be skipped, so the release script is the real gate.

**What it leads to.** One path into production. The cost is merges and branch-name discipline.

**How to verify.** `git commit` on a release branch fails with the explanatory message.

**Lives in.** [git-and-sessions.md], [release.md].

### Announce before fixing shared things

**Problem.** Two sessions fixed the same shared test guard in different ways within an hour, and a duplicate UI key landed in a translation file after both merged.

**How it works.** Before touching a shared thing (a test guard, script, config, common component), send one line to the other online sessions: "taking <X>". When done, say what changed and at which SHA. If no session is reachable, note the claim in the shared notes.

**What it leads to.** One fix, said once. A message.

**How to verify.** The other sessions' status shows the claim and `git log` for the file shows one author for the period.

**Lives in.** [git-and-sessions.md].

### Shared machine resources

**Problem.** Three executors ran the type checker and tests with nine workers each and the machine swapped for an hour. Two sessions took the same simulator in the same minute. A cleanup loop with a shell variable deleted the wrong directory.

**How it works.** Heavy runs go one at a time with limited workers, and no more than two sessions execute code on one machine. Before taking a simulator, dev server or port, check who holds it (`lsof -i :<port>`), use your own on another port, and write output to your own directory. Never `pkill -f <pattern>`. Destructive commands use explicit paths, and a sync with `--delete` goes through a script with `set -u` and a non-empty destination check. Announce long or visible actions on the owner's machine.

**What it leads to.** The machine survives and scenarios are not broken by a neighbour. The cost is waiting for your turn.

**How to verify.** `lsof -i :<port>` shows no other holder before you start; during a heavy run `ps` shows one type-checker or full-suite process.

**Lives in.** [git-and-sessions.md], [roles-and-delegation.md].

### The release coordinator

**Problem.** In one release, three sessions asked the owner about the deploy separately. A webhook fix almost shipped twice and half a package almost went out alone, each stopped by hand at the last moment.

**How it works.** Parallel sessions have one coordinator: the team-lead session that launched the work, or whoever the owner names. Only the coordinator decides order and asks the owner for the go-ahead, once per release, and quotes it to the executing session. Everyone else sends "ready for X: <SHA>, what it ships, what was verified" before an irreversible step and waits. If a permission system rejects a quoted approval, do not rephrase or route around it; tell the coordinator, who asks the owner.

**What it leads to.** One voice and no double deploys. The cost is latency and a dependency on one session.

**How to verify.** The release log shows "ready for X: SHA", then "go", then the fact; no irreversible step appears without it.

**Lives in.** [git-and-sessions.md], [skills/preflight/SKILL.md].

### The release lock

**Problem.** The shared branch moved while a validator was still checking the earlier commit, and a deploy almost shipped a change nobody had reviewed. Sessions on different machines cannot see each other's terminals.

**How it works.** The lock is one git ref in a repository everyone can push to. Taking and releasing it is one atomic `git push --force-with-lease`, so two sessions cannot both take it and only the holder releases it. Take it before the validator, hold it through deploy and staging publish, release it announcing the SHA. A lock older than two hours is shown as stale and never broken automatically; ask the owner, then `break --owner-approved`. Rollback neither takes nor reads it. The release scripts take it themselves before their first side effect.

**What it leads to.** Mutual exclusion over ordinary git networking. A forgotten `release` blocks others until the stale mark.

**How to verify.** `release_lock.sh show` from two machines shows the same holder; a second `take` exits 1; a deploy under a foreign lock is refused.

**Lives in.** [git-and-sessions.md]; implemented by [templates/release/release_lock.sh] and [templates/release/lib_release_lock.sh]; tested in [tests/test_release_templates.py].

### Cloud and build-only machines

**Problem.** A machine or cloud session with no access to production still produces code, and a client change that reached the integrator before its server change turned the route contract tests red.

**How it works.** Such a session commits to its own branch only and never runs a release script; a server-side session integrates after the data-boundary range check and the tests. Order is server, then shared branch, then client. A build machine learns the server's behaviour only through staging.

**What it leads to.** The same path to production for everyone. Integration is a separate step.

**How to verify.** The range check passes before integration and the needed string is present in any stored built bundle.

**Lives in.** [git-and-sessions.md], [mobile.md], [data-boundaries.md].

## Releases and deploys

### Staging first

**Problem.** "Production, but few users" is not a test environment: a change that goes live is read by real accounts and written to the real database. A stale project-file line ("staging does not apply here") contradicted the rest.

**How it works.** Work branch, then staging (the owner's preview, with its own service, database and synthetic accounts, fast-forward only), then the owner looks, then merge into the main branch by SHA, then validation of that SHA, then deploy. The owner's word is the gate, asked once per release by the coordinator.

**What it leads to.** The owner sees a change before users do. The cost is a step, and a staging environment to maintain.

**How to verify.** `git merge-base --is-ancestor <work-sha> <main>` exits 0, and the SHA in the validator report equals the SHA deployed.

**Lives in.** [release.md]; staging is published by [templates/release/publish_staging.sh].

### A deploy ships the whole branch

**Problem.** In one release eight commits sat in the range and five were mine; another carried a migration I had not seen. A message to the owner said "nothing visible changes" without counting the range, which held seven merges and a visible feature.

**How it works.** Before asking for the go-ahead, and again before deploying, read the live release by command and diff it against the candidate (`git log --first-parent <live>..<candidate>`, `git diff --stat`). Other people's work in the range ships only with the owner's confirmation. Scope the deploy to what is affected, and note a lagging target in the primer.

**What it leads to.** A predictable range and no surprise migration. A few commands and a sentence in the report.

**How to verify.** The report contains the pasted `git diff --stat` and the live release name.

**Lives in.** [release.md], [skills/preflight/SKILL.md].

### One SHA is verified and shipped

**Problem.** A branch name moves between the check and the merge. In an audit, tree cleanliness had been checked once, tests ran on a tree that could change, and what was copied to the release was already different.

**How it works.** A release is a snapshot of one commit (`git archive <sha>`), not the working tree; untracked and ignored files do not travel. Tests run inside that snapshot. The SHA the validator approved is the SHA the script deploys, taken once with `git rev-parse HEAD` after the lock is held.

**What it leads to.** Tests and release are the same bytes. The cost is building a snapshot.

**How to verify.** Change the working tree while the tests run: the release must not contain the change.

**Lives in.** [release.md]; implemented in [templates/release/deploy.sh].

### What the release script guarantees

**Problem.** An audit run on a copy with stubs found: a failed restart did not trigger a rollback, there was no immutable snapshot, a deploy could succeed with no tests (the runner was missing and the step silently skipped), and the rollback target was the current directory.

**How it works.** In order: branch and clean tree, install git hooks, leak guard on the whole tree, required tools exist (refuse, never skip), release lock, snapshot, tests inside it in a clean environment, start-up preflight (migrations) while the old link is live, atomic link switch, restart, live check; any failure rolls back, live-checks the old release too and marks the failed directory. It does not run your linter or the range check.

**What it leads to.** Either the new release is live and proven or the old one is live and proven. The cost is minutes of gates.

**How to verify.** Run the shipped scenario tests: a restart that fails ends in rollback, a missing test runner refuses before touching anything.

**Lives in.** [release.md], [templates/release/deploy.sh]; scenarios in [tests/test_release_templates.py].

### Protective checks are executable

**Problem.** "Install the hook" as a manual step was forgotten from the first day, and a leak check stayed unused for weeks.

**How it works.** An important rule is a hook, a test or a gate in a script, not a sentence in a document. The installer is idempotent, has a `--check` mode (`-h/--help` prints the usage; any other argument is refused with exit 2 and changes nothing), keeps a foreign hook as a backup, and the release script calls it on every run.

**What it leads to.** The protection does not depend on memory. Hooks still can be skipped, so the release script is the gate.

**How to verify.** `install_hooks.sh --check` reports the hooks current or names the stale one.

**Lives in.** [release.md], [data-boundaries.md]; [templates/install_hooks.sh].

### Deploy from a clean shell

**Problem.** An environment variable that exists on the server leaked from the operator's shell into the test run and failed a test about defaults; another leaked from a different instance's configuration.

**How it works.** Run the release script from a clean shell. The script also unsets configured variables (`TEST_ENV_UNSET`) and the lock variables inside the test step.

**What it leads to.** Test results do not depend on who runs them. A little setup.

**How to verify.** The test step prints the same totals from a clean shell and from your normal one.

**Lives in.** [release.md]; [templates/release/deploy.sh], [templates/release/release.conf.example].

### Active checks after a deploy

**Problem.** With low traffic, "ten minutes with no errors in the log" shows almost nothing. A change was announced healthy while a key endpoint failed for another cause.

**How it works.** Right after the live check, send your own requests to the key endpoints as a guest with synthetic data and check the version and the data they return. Read the log once, at the end. Prepare the request list before deploying.

**What it leads to.** Faster and more informative than waiting. The cost is preparing the list.

**How to verify.** The report quotes the requests and responses.

**Lives in.** [release.md], [skills/preflight/SKILL.md].

### Rollback to the last working release

**Problem.** After an automatic rollback, the "second from the top" release was the current one and a manual rollback refused "already current".

**How it works.** With no argument the rollback goes to the nearest release older than the current one that actually worked and holds the rollback floor. A failed or below-floor release is never a default target. A directory marked `.deploy-failed` is never a target even when named explicitly, and a named below-floor target is refused before the link moves unless `ROLLBACK_BELOW_FLOOR=1`. It reverts code only; files kept outside git have their own revert.

**What it leads to.** A rollback you can trust in a bad moment.

**How to verify.** In a sandbox, mark the latest release failed and run the rollback: the target skips it.

**Lives in.** [release.md]; [templates/release/rollback.sh], [templates/release/lib_releases.sh].

### The rollback floor

**Problem.** A release adds a product sold through a store, and an emergency rollback goes to the release before it. That release does not know the product, so a buyer could pay and the old code would deliver nothing.

**How it works.** Each release ships `release_caps` (what it can do) and `release_requires` (what must exist from it on). The server keeps `.required_caps` beside the release directories, and a release that lacks a line of it is below the floor. With `RECORD_ROLLBACK_FLOOR=1` the deploy script appends the release's requirements to the floor after a passing live check. `ROLLBACK_BELOW_FLOOR=1` is the emergency bypass, with the owner's word. Capability names are a convention that nothing checks, deploying forward is not floor-checked (a release whose `release_caps` drops a floor capability deploys silently), the floor is recorded only through the release script, an unreadable floor fails closed, and the automatic rollback inside the deploy script is not stopped by the floor but warns loudly. The manual lift has an order: withdraw the product from the catalogue, check nothing still needs the capability, then remove its lines.

**What it leads to.** An emergency rollback cannot quietly take money it cannot deliver on. The cost is two small files per release and a decision about when to lift a floor. It ships as template code with scenario tests. The team's own release script has carried the same mechanism in production since it began selling a product in a store; it was built before any incident, from the hazard alone.

**How to verify.** `python3 -m unittest tests.test_release_templates.RollbackFloorTests`; in a sandbox, name a capability the previous release lacks in `.required_caps` and run the rollback: it refuses before the link moves.

**Lives in.** [release.md]; [templates/release/lib_releases.sh], [templates/release/rollback.sh], [templates/release/deploy.sh], [templates/release/release.conf.example]; mechanics in [templates/release/README.md].

### The pre-release flow stand holds no production secrets

**Problem.** A scripted user flow on staging needs sign-in and sometimes a payment step. A stand that reads the production environment file to get them can reach production data and real payment keys.

**How it works.** The stand gets throwaway credentials and the provider's test keys, passed into its own process only. It refuses to start unless its database is the staging database, and it prints which checks it skips, so a green run is not read as covering them.

**What it leads to.** A red flow is a trustworthy blocker and the check cannot damage production. The stand needs its own test accounts.

**How to verify.** Point the stand at the production database name: it refuses before any request. Search its output and process environment for a production key: nothing.

**Lives in.** [release.md]; the payments rule in [surface-checklists.md].

### Promises match code

**Problem.** A privacy text promised "we ask the service to delete your data", but the key that makes this possible was a manual step after the deploy. The independent validator returned NO-GO.

**How it works.** When a legal document, store description or user-facing promise ships, compare each promise with what the live environment will do right after the deploy (keys present, timers running). A promise that depends on a manual step makes that step a pre-deploy step.

**What it leads to.** No promises the product does not keep. The cost is a comparison before release.

**How to verify.** Run the promised flow on staging against the configuration production will have.

**Lives in.** [release.md], [surface-checklists.md].

### Auditing the release process

**Problem.** A process can look reliable and never have been run against failure.

**How it works.** Commission a separate session that changes no code. It states criteria, reproduces each finding on a copy of the script with stubs, classifies it, lists what was positively confirmed and what was out of scope. Each finding becomes a rule or a gate in the script with a scenario test.

**What it leads to.** Defects found before an incident. One session.

**How to verify.** Each finding has a reproducing script or test that fails on the old behaviour.

**Lives in.** [release.md].

## Data boundaries

### Rule zero

**Problem.** A product served users in two jurisdictions, and each region's user data had to stay in its own region. The rule was written down and still broken twice without copying a database: a one-off backfill script carried three real email addresses across, and golden fixtures held the records of real, named people.

**How it works.** Write one paragraph: what crosses (code, prompts, configs, docs, tests) and what never does (the user database in any form). Declare it older than every other instruction, apply it in both directions, do not duplicate the data anywhere (an accepted cost: no off-site database copy), and make it executable.

**What it leads to.** The boundary survives new sessions and executors. The cost is accepted risk where redundancy would cross the line, plus maintaining the guard.

**How to verify.** The tree scan returns exit 0, a range scan of everything about to be sent returns 0, and a staged forbidden line is refused by the commit hook.

**Lives in.** [data-boundaries.md]; enforced by [scripts/check_leaks.py].

### Three scan modes

**Problem.** A check that scans only the whole tree blocks every edit of an old file, so people turn it off. A check that runs only in a hook is skipped by `--no-verify` and by `git am`, which does not call `pre-commit`.

**How it works.** Hook mode scans only staged added lines (commit). Range mode (`<base>..<head>`) scans the lines added by the range and by each commit in it before code is sent anywhere, so a secret added and then removed inside the range is still found. Tree mode scans every file inside the release script, which refuses to ship on a finding. Three git hooks call the one gate script: `pre-commit`, `pre-applypatch` and `pre-merge-commit`.

**What it leads to.** Three entrances to history are covered. A hook can be bypassed, so the release script is the real gate, and the range scan must be remembered before sending.

**How to verify.** Stage a line with a forbidden pattern: the commit is refused. Apply a patch containing one with `git am`: refused. Run tree mode in the wrong directory: exit 2, not "clean".

**Lives in.** [data-boundaries.md]; [scripts/check_leaks.py], [templates/git-hooks/pre-commit], [templates/git-hooks/pre-applypatch], [templates/git-hooks/pre-merge-commit].

### Binary files are scanned

**Problem.** A guard that skips binary and large files lets through the usual carriers of personal data: a database dump, an archive, a UTF-16 export.

**How it works.** In tree mode a file with a NUL byte is scanned as UTF-8 text and as UTF-16 (both byte offsets, and big-endian when there is a byte-order mark or alternating NULs). In `--staged` and range modes, when git calls a changed file binary, the whole post-image is scanned (the staged version, or each commit's version in a range). An added line of a text patch that holds a NUL byte (UTF-16 inside a file git diffs as text) gets the same binary views. A file over the cap (`--max-file-bytes` or `LEAK_MAX_FILE_BYTES`, 50 MB by default) is reported NOT SCANNED and the run exits 1. The cap applies to every file in tree mode and to binary blobs only in `--staged` and range modes; text patches are scanned whatever their size. Accept files on purpose with `.leakignore <glob> unscanned` (a glob, so `*.db unscanned` accepts every match, and `<glob> *` accepts NOT SCANNED too). Findings print as `path:(binary): [rule] <masked>`. Limits: non-ASCII words in legacy 8-bit encodings are not detected, content added only in a merge commit and removed later in the range is not scanned per commit, and symlinks are skipped in tree mode. Scanning a large binary costs roughly 20 s and 0.8 GB per 50 MB on a laptop, and a lower cap trades coverage for speed. Random binary data can produce stray email-like matches (about four per 50 MB), which are accepted per file, never by switching binaries off.

**What it leads to.** A dump or an export no longer passes as "skipped". The cost is scan time and memory on large files and a few per-file exceptions.

**How to verify.** `python3 -m unittest tests.test_check_leaks`; commit a small binary with an email inside, and a UTF-16 one: the range scan exits 1 with `path:(binary)` findings. In tree mode, run with `--max-file-bytes 10` over a larger file: exit 1 and NOT SCANNED.

**Lives in.** [data-boundaries.md]; [scripts/check_leaks.py]; tests in [tests/test_check_leaks.py].

### Sending code by push

**Problem.** A push into another repository runs no commit hook on the receiving side, so the sender's range check is the only gate. A transfer that skipped it crossed the line with nothing to stop it.

**How it works.** Scan the range `<base>..<head>` first (exit 0 required). Push into a namespaced ref, `refs/remotes/<source>/<branch>`, not a branch. On the receiver verify the SHA, the target branch and the path, then reset only the receiving mirror branch, which destroys any commit made on it, so protect that branch with a hook. Never `--no-verify` or force-push past a refusal. Journal each transfer: time from a command, range, SHA, who approved.

**What it leads to.** Every transfer has a scan result, a SHA and a person behind it. The cost is three commands and a journal line.

**How to verify.** Put a forbidden pattern in a commit of the range: the scan stops the transfer before the push. The journal's SHA equals the mirror branch's.

**Lives in.** [data-boundaries.md], [git-and-sessions.md]; scanned by [scripts/check_leaks.py].

### Synthetic data that is recognisably fake

**Problem.** Real data does not belong in code, tests, fixtures, docstrings, logs, commit messages or chat. A test account id and a phrase like "user 48 of 48" in a plan file stopped the privacy guard at merge, and a notification title that repeated a profile-derived label revealed a personal profile detail on a lock screen.

**How it works.** Tests use synthetic data only: emails on `example.com`, identifiers with a tail that cannot be real (for example a non-hexadecimal suffix on an id that is normally hexadecimal). Plans and notes name a role, not an id. Text derived from personal data is checked word by word for leaking its source. A named record of a living person cannot be found by the guard; read for it in review.

**What it leads to.** The guard stays strict without false alarms from tests.

**How to verify.** Tree mode returns exit 0.

**Lives in.** [data-boundaries.md], [surface-checklists.md].

### Session memory lives outside git

**Problem.** The agent's memory directory is outside the repository, so every tree scan is blind to it, and syncing memory between machines would carry an identifier or a person across a boundary.

**How it works.** Transfer memory as a separate step with the same scan. A finding stops the entire transfer. Real references to people are scrubbed or made generic; a false positive goes into an ignore list with a reason.

**What it leads to.** Memory cannot become the side door. A sync stays blocked until it is clean.

**How to verify.** A dry run of the transfer prints findings by count and file without copying.

**Lives in.** [data-boundaries.md].

### Backups: allowlist, own key, fail closed

**Problem.** A filter that forbade known file extensions let git pack files and decrypted texts through, and a home-made `tar | scp` left a plain-text copy off the machine.

**How it works.** Assemble anything that leaves the machine from an allowed set in a staging directory, never from "everything except". Encrypt with the region's own key. A failing backup script exits with an error and never falls back to an unencrypted archive or a disabled check. Exactly one script writes each backup branch.

**What it leads to.** Safe by default. The allowlist needs maintenance.

**How to verify.** List the produced archive and diff it against the allowlist.

**Lives in.** [data-boundaries.md], [surface-checklists.md].

### Never route around a refused guard

**Problem.** A privacy plugin refused any command that named a particular server file. Naming it inside a script, assembling the name from parts, using a glob or a variable, or asking an executor to run it are all the same bypass.

**How it works.** When a guard, plugin or hook refuses, do not rephrase, split, glob or delegate. Say what was refused and why it matters, ask the owner, and record the exact limits of any permission given ("covered", "not covered"). The same applies to a permission system that rejects a quoted approval.

**What it leads to.** The owner remains the only source of exceptions.

**How to verify.** The plan or memory lists each permission with its limits and a date.

**Lives in.** [data-boundaries.md], [git-and-sessions.md].

### Secrets in briefs and logs

**Problem.** A reviewer with no instruction to avoid it read an encryption key and decrypted prompts; an executor printed a password to its own log. A key typed in one tab and used in another was submitted as a command and stayed in history.

**How it works.** Briefs forbid reading environment files, decrypting, and writing outside the worktree, and say to mask output. Reports carry counts and flags, never content. Commands for the owner are complete, with no placeholders, and a build with a real key is started by the human, not a child session.

**What it leads to.** Secrets stay out of logs. The cost is a longer brief.

**How to verify.** Scripts print masked or boolean status, and a grep of the logs for a known test secret finds nothing.

**Lives in.** [data-boundaries.md], [roles-and-delegation.md].

## Mobile apps

If you do not ship a mobile app, skip this group. Principles apply to any native client; stack-specific parts are labelled in the linked file.

### Two release streams

**Problem.** Once an app is in a store, people keep old versions for weeks. A server changed freely would break them, and an app released on every commit would wait for store review every time.

**How it works.** Server and content (prompts, texts, prices of in-app items, server-side calculations) ship often through the normal path. The app ships in versions: changes accumulate on a mobile branch, then beta channel, testers, the full end-to-end circle, store review, phased release that can be paused. A feature with a new screen ships the server first, silently. For emergencies, the server rolls back or flips a flag and the app gets a separate small version with a request for expedited review.

**What it leads to.** The server does not wait for review. Two queues, and the server carries a compatibility duty.

**How to verify.** A request with an old client's version header still returns the shape that old client expects.

**Lives in.** [mobile.md], [release.md].

### The server only adds fields

**Problem.** An old build lives for weeks. Removing, renaming, or changing the type or meaning of a field a released version reads breaks real people.

**How it works.** Response fields are only added, and new ones are optional. To change a meaning, add a new field and keep the old one. Clients read enums as strings and narrow them in their own model.

**What it leads to.** The server can evolve without a forced update. Dead fields stay until the last reading version is out of support.

**How to verify.** Contract tests run against the response the last released version expects, not only the current branch. A document saying so is not a check until someone wrote the test.

**Lives in.** [mobile.md], [surface-checklists.md].

### Unknown values degrade only their own element

**Problem.** A new refusal reason from the server hid a whole card in the app because the client treated an unknown value as an error for the screen.

**How it works.** In the client, an unknown reason or code switches off only its own button or row. The whole screen hides only on an unknown top-level `state` or `error`.

**What it leads to.** The server may add values safely.

**How to verify.** A test feeds an unknown reason and expects the card present and the button absent; repeat by hand against a local server that returns one.

**Lives in.** [mobile.md].

### Client version in every request

**Problem.** Without a version, the server cannot tell an old build from a new one, so it can neither shape responses nor ask anyone to update.

**How it works.** Every request carries a client header such as `<Product>-Client: ios/<version>`. The server logs it and may branch on it.

**What it leads to.** Compatibility can be tested and measured.

**How to verify.** `curl -H 'X-Product-Client: ios/1.0.0' <endpoint>` returns the old-format response.

**Lives in.** [mobile.md].

### Minimum supported version before the first submission

**Problem.** Without a "please update" path, compatibility can never be broken: every old build stays supported forever, and the path cannot be added later to builds already in the wild.

**How it works.** Before the first store submission, build in the mechanism: the server returns a minimum supported version (or a flag), the client compares its own version and shows a blocking screen with a store link when lower. Define the policy and the default (nobody is blocked).

**What it leads to.** The option to retire old versions. One screen and one server field built before they are needed.

**How to verify.** Set the minimum above the build's version on staging: the app shows the update screen. Set it equal: it does not.

**Lives in.** [mobile.md].

### Builds from a clean snapshot

**Problem.** A build made from the working tree picks up developer settings (a dev API host, a test key). A build with "success" status reached the beta channel without in-app purchases because the command given to the owner omitted a key and a flag, three times.

**How it works.** The build script snapshots a commit into a separate detached worktree, refuses a local environment file, sets the environment explicitly, validates the store key prefix without printing it, and checks the artifact by content: identifier, version, build number, production host present, dev host and test keys absent, entitlements correct. It exports the package, re-checks, and uploads only if nothing failed; a repeated build number is refused. A build with real keys is started by the owner with a complete command.

**What it leads to.** What is uploaded is what the commit contains. Minutes of checks and a fresh install.

**How to verify.** Break one input on purpose (a dev host in the environment): a check fails and the upload does not run.

**Lives in.** [mobile.md], [data-boundaries.md].

### "Build Succeeded" is not a signal

**Problem.** A fresh SDK on a new IDE version produced a green build and the app crashed at launch. A simulator build without signing exited cleanly with empty entitlements, so no push token was ever issued.

**How it works.** The primary signal for a build is the app launched, the first screen opened and the end-to-end scenario passed. After building, read the entitlements rather than just the exit code. When only secondary signals ran, say "validation partial".

**What it leads to.** Fewer launch-time surprises. Launching costs minutes.

**How to verify.** Launch the build you made and open a screen.

**Lives in.** [mobile.md], [verification.md].

### The human path end to end

**Problem.** A test that deep-links into the middle of the app does not catch a navigation reset when the user comes back by the tab bar. A flow was green for its author and red for the team because a banner shifted an element.

**How it works.** An end-to-end scenario starts at the first screen and moves like a person. The "full circle" (splash, onboarding, home, the main list, sign-in, purchase against a fake store, the main content screen, chat, sign-out) runs in parts, and its exit code and final summary are read. A sign-in script passes the password via the environment only and scrubs it from artifacts. A new test must fail on the parent commit.

**What it leads to.** Navigation and reset bugs surface. Slower scenarios.

**How to verify.** The runner's final line and exit code 0; a grep of the output directory for the test secret finds nothing.

**Lives in.** [mobile.md], [verification.md].

### Measure animation and gestures

**Problem.** A reviewer computed an animation's decay from an exponential and got tens of seconds; measured on a simulator it was about one, because the library's decay is not exponential. A zoom flickered because a value was read right after being written from the wrong thread.

**How it works.** Measure animation and gesture behaviour on a simulator or device; a mock is not evidence. Keep gesture state on the UI thread (a worklet and a shared value, detector on a stationary wrapper).

**What it leads to.** Numbers that match behaviour. A run on a simulator.

**How to verify.** The claim comes with a measurement and how it was taken.

**Lives in.** [mobile.md], [diagnostics.md].

### Store purchases

**Problem.** Access decided from the store's return alone, a purchase-SDK logout at the wrong moment ("the first account keeps the purchases"), and a test key in a release build are each a way to lose money or customers.

**How it works.** The server's confirmation grants access, never the client. With a purchase-management SDK such as RevenueCat, log out only after successful account deletion and release purchases on the provider's side so a person can register again. A provider test key is accepted only in debug builds, and the build script refuses it by mask. Keep one-time items and subscriptions in different offerings, and show the store's price in the store's currency without converting.

**What it leads to.** Fewer entitlement bugs. Some rules are for stores only.

**How to verify.** A release build with a test key is rejected by the SDK and the artifact check; the server, not the client, flips the entitlement in a purchase test.

**Lives in.** [mobile.md], [surface-checklists.md].

## Risky surfaces

### Payments and access

**Problem.** A one-time code was consumed on an error path, a return from the payment page granted access the provider never confirmed, a result screen looped on "result empty". All passed the tests while a person saw a refusal or got something free.

**How it works.** Access comes only from a server-side confirmation with a verified signature; granting is idempotent via a marker written in the same transaction; the free path (promo, 100 percent discount) goes through the same pipeline; codes are consumed on success only; a reconcile job completes missed notifications; money rules are an enumerated table of states, not "regardless". Run the payment auditor before merge.

**What it leads to.** Defects that tests cannot see are found before release. The cost is the top-tier model's time and a checklist to maintain.

**How to verify.** Replay a signed callback twice: one grant; send an unsigned one: refused; pay with a 100 percent code: same grant and marker; kill the callback, run the reconcile: the order completes, twice gives once.

**Lives in.** [surface-checklists.md]; audited by [agents/payment-auditor.md].

### An optional commit gate for payment files

**Problem.** A change to payment code can be committed with no audit. The team ran a commit gate for it. It is described here and not shipped as code.

**How it works.** The gate recognised `git commit` after shell parsing (wrappers, `-C`, `cd`, `bash -c`), worked out what the commit would take (the index plus a `git add` in the same command, `-a`, or only the paths of `commit -- <paths>`, with renames detected), and matched payment files by path pattern. For a mixed file it counted only diffs whose lines match payment words. It required an audit tag and failed open, with a visible message, on a parser error of its own. Testing found that the tag was searched in the whole command, so an `echo` or a comment carrying it passed, that a tag inside a `-F` message file was blocked by mistake, and that variables or another interpreter get past it. The team then narrowed it: the tag counts only in the real commit message (every `-m`, the `-F` file read the way git reads it, the message of HEAD for `--amend` or `-C`); an editor or `-F -` is blocked; and a hook that reads `-F` must never open a FIFO or a directory, which would hang. The agent writes the tag itself, so even the narrowed gate proves intent, not an audit. A better design reads the real message in a `commit-msg` hook, or binds an auditor's verdict file to the index tree (`git write-tree`).

**What it leads to.** A speed bump in front of unaudited payment commits, like the release gate. The cost is a project list of payment paths and words.

**How to verify.** In a sandbox repository, commit a payment path with and without the tag, with `-a`, with `-- <path>`, and with the tag only in an `echo`: the last one must be blocked. It still proves intent, not an audit.

**Lives in.** [surface-checklists.md] ("An optional commit gate for payment files"); the audit itself is [agents/payment-auditor.md].

### Asynchronous jobs

**Problem.** Long calculations fail only under repetition and restart: two workers start one job, a lock is never freed after a crash, a detached process dies with the service, a timer fires twice.

**How it works.** The job is idempotent with a stated key; the lock has a heartbeat and a time cap; retry has a limit and tells permanent from transient errors; a reconcile that starts a job checks the lock first; a detached process either survives a restart or is restarted by it, and the restart is tested mid-job; tests pin an explicit as-of date; no model calls in tests unless the model is under test.

**What it leads to.** Safe repetition and restart. Failure-path tests are slower to write than happy-path ones.

**How to verify.** Start the job twice at once: one runs. Kill the process mid-job: the lock expires and the job resumes or is reported failed.

**Lives in.** [surface-checklists.md], [verification.md].

### Contracts and databases

**Problem.** A new design used a rolling week while the server stored paid orders by the date a week starts, and only the reviewer noticed the key conflict. "Written in one place, read in another" produces bugs far from their cause.

**How it works.** List every producer, consumer, serialiser and migration on both the write and read paths before changing anything. Check the server's storage key against what the client sends before implementing. Migrations only add. Responses to long-lived clients only gain fields. A client change that needs a new endpoint goes after the server.

**What it leads to.** Fewer cross-layer surprises. Reading before writing.

**How to verify.** Run the real round trip on a staging database: write through the producer, read through the consumer.

**Lives in.** [surface-checklists.md], [diagnostics.md], [mobile.md].

### People's data and backups checklist

**Problem.** A debug log line, a notification label, or a derived cache can each carry personal data somewhere new, and a cleanup that misses derived copies leaves them behind.

**How it works.** For a change touching personal data, ask: does it write, copy, log or send data anywhere new; is shown text derived from personal data, word by word; does deletion remove every derived copy; has the range check run on everything about to leave the machine; do briefs forbid reading env files. For backups, read the operations document first, make errors stop the script, and assemble from an allowed set.

**What it leads to.** Leaks are caught at design time. A longer checklist.

**How to verify.** Run the leak guard in range mode on what is about to leave; delete a test account and look for derived copies.

**Lives in.** [surface-checklists.md], [data-boundaries.md].

### Legal documents and promises

**Problem.** A privacy text promised deletion that required a manual post-deploy step, and a long-cache static file kept the old text in front of people.

**How it works.** The promise must match what the code does right after the deploy. Raise versions and dates, and give every linking page the new version in the link (`?v=<n>` or a content hash) because such files are cached immutably. Update all languages the change concerns and leave the others alone. An executor never edits a legal text on a guess; the owner or a lawyer decides. Raise mismatches with the code as questions.

**What it leads to.** Texts people see are the texts in force. More coordination.

**How to verify.** `curl` the page from the address people use and grep for the new text and the new `?v=`; run the promised flow on staging.

**Lives in.** [surface-checklists.md], [release.md], [verification.md].

### Copy and localisation

**Problem.** A prompt built from another language's version carried calques no native reader would write, and an interface string written "from" another language read as machine translation. A fix requested for one language was also applied to another language's live text and had to be reverted.

**How it works.** Each language is written natively, as an original, from the intent and requirements only. A decision for one locale stays there without the owner's yes. Prefer finished plain sentences to "X - Y" and "X: Y" fragments. Apply a copy decision to every carrier at once. A change to a live locale is a release.

**What it leads to.** Text that reads as written by a native speaker and no accidental edits to a locale nobody asked about. Each language is reviewed separately.

**How to verify.** Rebuild the bundle, confirm the string is in it and open the screen, in every affected locale; `git diff --stat` touches only the intended locale; a native reader judges the wording.

**Lives in.** [surface-checklists.md], [decisions.md].

### Files kept outside git

**Problem.** Prompts, secrets and per-environment configuration live outside version control, so a deploy and a rollback do not touch them, and the running process holds the old text until a restart.

**How it works.** Know which directory each environment reads (check the live process's environment, not a comment). Order: edit, staging, restart, copy to production, restart. Use the project's edit tool, which decrypts into an ignored directory, writes back only what changed and backs up the previous ciphertext.

**What it leads to.** Configuration changes are as controlled as code. A rollback of code does not revert them.

**How to verify.** After the restart, one live run on staging shows the new text.

**Lives in.** [surface-checklists.md], [release.md], [verification.md].

## Plugin machinery

### Hook: session context

**Problem.** A new session knows nothing, and Claude Code (since 2.1.89) saves hook output over 10,000 characters to a file and shows the session only a 2,000-character preview (plain stdout is measured as a whole, each JSON field such as `additionalContext` separately; no setting changes it). A 24 KB start output arrived as that preview.

**How it works.** On SessionStart it prints the primer (project `.claude/primer.md`, else `~/.claude/primer.md`), cut at `TEAMLEAD_PRIMER_MAX_LINES` lines (default 100) with a warning that names the real length, the last `TEAMLEAD_LESSONS_TAIL` lessons (default 12), the git branch with at most 15 lines of `git status`, and `.claude/task.md`. Character caps apply to each section, heading and note included: `TEAMLEAD_PRIMER_MAX_CHARS` (default 6000), `TEAMLEAD_LESSONS_MAX_CHARS` (1500) and `TEAMLEAD_TASK_MAX_CHARS` (1000); git gets 300. The total stays under 9,000 characters, a margin below the 10,000 limit. A cut section carries a note naming the full file; cut lessons keep the newest lines, from a whole line. Empty, non-numeric, negative or zero values fall back to the defaults. The old `*_BYTES` names are deprecated: they still work, as character caps, when the matching `*_CHARS` variable is unset. It always exits 0.

**What it leads to.** Every session starts from the same base. A few tokens per start. To turn it off, do not create the files or disable the plugin's hook in your settings.

**How to verify.** `CLAUDE_PROJECT_DIR="$PWD" bash plugins/teamlead/hooks/session-context.sh </dev/null; echo "exit=$?"` prints the sections and `exit=0`; `python3 -m unittest tests.test_hooks.SessionContextTests`.

**Lives in.** [hooks/session-context.sh], wired by [hooks/hooks.json]; tested in [tests/test_hooks.py]; rules in [memory-and-docs.md].

### Hook: task reminder

**Problem.** The contract and the loop fade in a long session. A blocking hook that refused edits without a task file was considered and deliberately not installed, because reminders proved enough and blocking adds friction on trivial work.

**How it works.** On UserPromptSubmit it prints the first 20 lines of `.claude/task.md`, then caps them at `TEAMLEAD_TASK_REINJECT_MAX_BYTES` bytes (default 3000, cut at a character boundary, with a note naming the full file); with no task file it prints a one-line reminder of the loop. `{"taskReinject": {"reminder": false}}` in `.claude/teamlead.json` silences the reminder (the task file is still shown). It always exits 0, because exit 2 on this event would block the prompt.

**What it leads to.** The mode and contract are in front of the model on every turn. A few tokens per prompt.

**How to verify.** Run `CLAUDE_PROJECT_DIR="$PWD" bash plugins/teamlead/hooks/task-reinject.sh </dev/null` with and without a task file; `python3 -m unittest tests.test_hooks.TaskReinjectTests`.

**Lives in.** [hooks/task-reinject.sh], [hooks/hooks.json]; tested in [tests/test_hooks.py]; config in [templates/teamlead.json].

### Hook: release gate

**Problem.** The gate the team ran parsed the shell command (wrappers, `bash -c`, `ssh`, `cd`, subshells) and blocked the deploy script unless the command carried a marker variable. The first version accepted the marker anywhere in the line, so an `echo` or a comment carrying it passed. After testing, the team narrowed it to an env assignment in front of the deploy command itself, including through `env`, `sudo`, `timeout` and `bash -c`, but not across `ssh`. Even then it proved intent, not validation. It also did not exist on machines where the hook file was missing. A session spent an hour believing it was fake, then it stopped a deploy.

**How it works.** On PreToolUse for Bash, a command containing a configured pattern (`releaseGate.commands`, substring match) runs only if `.claude/release-approval.json` says `"verdict": "GO"`, is younger than `maxAgeMinutes` (default 60), and its `sha` equals `git rev-parse HEAD` of the repository the command runs in: the session's working directory, moved by a `cd`/`pushd DIR` earlier on the command line, then by a directory written in front of the pattern (`bash /srv/app/scripts/deploy.sh` is checked against `/srv/app`). Commands run on another machine (ssh) or through a wrapper script are not followed. Rollback commands are never gated, on any path, while a deploy command that only mentions rollback (in a log file name, an argument or a comment) is gated; the exact rule is in the hook's header comment. A `maxAgeMinutes` that is not a positive finite number falls back to 60, and an unexpected error after a guarded command matched blocks it (exit 2). It is off in the template. The approval file with SHA and freshness is this plugin's stricter design: it is tested in this repository, and the team did not run it in production.

**What it leads to.** An agent cannot deploy by accident. It is a speed bump, not a security boundary: an agent could forge the file or run the script another way, and a person at a terminal can always deploy. The real gate is inside the release script, and a fresh validation is needed after any new commit.

**How to verify.** With the gate enabled, run the deploy command with no approval, with a GO for another SHA, with a stale GO, and with a rollback command: the first three are blocked and the last runs; `python3 -m unittest tests.test_hooks.ReleaseGateTests`.

**Lives in.** [hooks/release-gate.sh], [hooks/hooks.json]; written by [agents/deploy-validator.md]; tested in [tests/test_hooks.py]; rationale in [release.md].

### Agent: context-free-reviewer

**Problem.** Authors cannot see their own mistakes, and a reviewer who has read the author's reasoning inherits the blind spots.

**How it works.** It is given only a diff or ref range and a hazard list. It reads callers, goes through every hazard (fine with evidence, broken, or not applicable), looks for hazards the list missed, runs targeted tests and its own mutations, never the full suite, and returns a fixed report ending in `Verdict: BLOCKERS (n) | NO BLOCKERS`. It fixes blockers only when the brief says so, and never fixes notes.

**What it leads to.** An independent read at a bounded cost. One round takes minutes.

**How to verify.** Its report lists mutations and the tests that failed; seed a known defect in a diff and see it reported with a scenario.

**Lives in.** [agents/context-free-reviewer.md]; rules in [review-cycle.md]; launched by [skills/review/SKILL.md].

### Agent: deploy-validator

**Problem.** A deploy by an agent "from inertia" skips an independent look, and a release shipped a change nobody reviewed because the branch moved mid-check.

**How it works.** Given a candidate SHA, a target and the live release, it checks in a fixed order and stops at the first blocker: range (other sessions' commits listed apart), pin and clean tree of the checkout the deploy runs from, diff content and leak guard on tree and range, full tests inside a `git archive` snapshot with the release script's own command in a clean environment (a truncated run gives no verdict), the linter, environment key names compared between staging and production (names only), protected files, migrations and schema (explicit yes), static asset versions and a rebuilt front-end bundle, release lock, rollback and live-check scripts and a rollback target that holds the floor, manual steps outside the repository, the scripted user flow on staging (red is a blocker), and project items. It returns GO or NO-GO with evidence, writes `.claude/release-approval.json` only on GO (time from `date -u`), and deletes an older approval on NO-GO. It never deploys. The team's validator was an agent without write tools that reported in the chat (checklist, blockers, warnings, a verdict line, the next step). The approval file, the SHA pin, the lock check, "NOT RUN counts as failure" and the preflight command are this plugin's stricter design, tested here and not run in production by the team.

**What it leads to.** A second pair of eyes at the point of no return. The full suite runs several times for one SHA; queue those runs on a small machine.

**How to verify.** Its report names the SHA, test counts, each check with evidence and the verdict; after a NO-GO, no approval file exists.

**Lives in.** [agents/deploy-validator.md]; rules in [release.md]; consumed by [hooks/release-gate.sh]; run by [skills/preflight/SKILL.md].

### Agent: payment-auditor

**Problem.** Green tests do not see double grants, forged callbacks or a code consumed on an error.

**How it works.** A read-only audit of the whole path (request, provider call, notification, grant, entitlement read, revoke) against an 11-item checklist: server-side confirmation with the signature verified first, return page not trusted, idempotent grant, same free path, reconcile, idempotent revoke, server-side amounts, separate test and live keys, no personal data in logs, failure behaviour, shown prices matching the charge. The project lists its payment trigger files in its `CLAUDE.md`. It returns PASS or FAIL with findings; after fixes, a delta audit.

**What it leads to.** Money defects found before merge. A top-tier model's time.

**How to verify.** Each checklist item has PASS, FAIL or N/A with file and line evidence; the PASS without blockers is attached to the merge note.

**Lives in.** [agents/payment-auditor.md]; checklist in [surface-checklists.md].

### Command: /teamlead:setup

**Problem.** Hooks and agents need project files to read, and a bootstrap that overwrites existing files destroys work.

**How it works.** It detects the stack and git state, then creates `CLAUDE.md`, `.claude/primer.md`, `.claude/lessons.md` and `.claude/teamlead.json` (release gate off) from templates, never overwriting (it shows a diff and asks instead), adds `.claude/task.md` and the approval file to `.gitignore`, offers the leak guard with a private denylist outside the repository and the git hooks, offers the release templates (it does not guess your commands), and verifies each piece by running it.

**What it leads to.** A working baseline in minutes. Placeholders and the denylist remain for you to fill.

**How to verify.** The closing checklist lists each item as created, skipped or existing with a proving command; a fake email staged in a file is refused at commit once the hooks are installed.

**Lives in.** [skills/setup/SKILL.md]; templates under [templates/CLAUDE.md], [templates/primer.md], [templates/lessons.md], [templates/teamlead.json].

### Command: /teamlead:task

**Problem.** Non-trivial tasks start without a restated goal, a read path, a mode or a contract, and the fit of the check to the result happens afterwards.

**How it works.** Restate the task in two sentences (or mark `[UNCLEAR]`), read the touched path, pick the mode from the risk triggers, write 3 to 5 criteria with at least one primary, write `.claude/task.md`, and answer with `Mode: ... · Verification: ...` first, then the contract, the plan, and real forks with options. It does not start implementing before the contract exists.

**What it leads to.** The loop's first steps happen every time. A few minutes at the start.

**How to verify.** `.claude/task.md` exists with at most 15 lines and the answer's first line has the mode and verification.

**Lives in.** [skills/task/SKILL.md]; rules in [modes-and-risk.md], [task-cycle.md]; template [templates/task.md].

### Command: /teamlead:review

**Problem.** Reviews fall back to "please review" and either miss risks or never end.

**How it works.** Get the diff and the tests that read the touched files, write a hazard list without conclusions, launch the context-free reviewer on a model chosen by risk (top-tier for money, authentication, schema, deploy), hand the full suite to a small-model executor (not while the reviewer is mutating files), work on something else, then handle blockers with a delta round, apply the stop rules, and run the shortest proving check yourself.

**What it leads to.** A bounded review with a clear exit. Tokens and minutes per round.

**How to verify.** The report lists rounds and types, blockers and how they closed, failed mutations, and the full-suite result with its exit code.

**Lives in.** [skills/review/SKILL.md]; rules in [review-cycle.md]; uses [agents/context-free-reviewer.md].

### Command: /teamlead:preflight

**Problem.** Releases went out on memory, a branch name or an agent's report, carrying other people's work and unvalidated commits.

**How it works.** Pin one SHA, read the live release by command, show and attribute the range, run the leak guard on range and tree, check the release lock, run the deploy-validator, remind that the owner's go-ahead is asked once by the coordinator, plan the post-deploy active checks, and name the rollback command. It never deploys.

**What it leads to.** A release candidate with evidence. Several minutes and a full test run.

**How to verify.** Its report names the SHA, live release, range with authors, guard result, lock state, validator verdict and what was not verified.

**Lives in.** [skills/preflight/SKILL.md]; rules in [release.md], [git-and-sessions.md]; uses [agents/deploy-validator.md].

### Command: /teamlead:done

**Problem.** Tasks end with "should work", no lesson recorded, a stale primer and a task file left behind.

**How it works.** Check each acceptance criterion by running something now, write the report with primary and secondary signals, append a lesson line if there was a mistake or correction, update the primer, delete `.claude/task.md`, and offer a commit of the task's own paths. Commit only on the owner's word; push and deploy are separate.

**What it leads to.** Closed tasks leave the next session a true state. A few minutes.

**How to verify.** `.claude/task.md` is gone, the primer's date moved, and the report maps to the contract.

**Lives in.** [skills/done/SKILL.md]; rules in [verification.md], [memory-and-docs.md].

### Leak guard: check_leaks.py

**Problem.** Private data entered code, fixtures and plans without anyone copying a database, and a shell-based guard silently failed on one platform.

**How it works.** A Python 3.8 script using only the standard library, with Unicode-correct regular expressions. It finds emails (except documentation domains), IPv4 addresses (except loopback and documentation ranges), credentials by shape, private-key headers and denylist entries. It scans the tree (default), `--staged` added lines, or a `<base>..<head>` range, scans binary files too (UTF-8 and UTF-16 views), reports a file over the size cap as NOT SCANNED with exit 1 (every file in tree mode, binary blobs in `--staged` and range modes), and prints each finding as `path:line: [rule] <first characters>...(len N)` (at most two characters, never more than half of the match), never the full match. Exit 0 is clean, 1 findings, 2 a configuration or usage error, which is never "clean".

**What it leads to.** The same check at commit, before sending and in the release. A missing denylist is an error unless you pass `--no-denylist`.

**How to verify.** `python3 -m unittest tests.test_check_leaks`; stage an email on a real domain and run `--staged` (exit 1, masked); run with a nonexistent denylist (exit 2).

**Lives in.** [scripts/check_leaks.py]; usage in [data-boundaries.md]; tests in [tests/test_check_leaks.py].

### Denylist and .leakignore

**Problem.** Generic rules cannot know your product names, hosts or people, and a public repository must never contain the list of what it hides. Deliberate exceptions (a localised README) would otherwise force the guard off.

**How it works.** The denylist is a private file outside the repository (default `~/.config/claude-teamlead/denylist.txt`, or `LEAK_DENYLIST`, or `--denylist`): one literal per line, `re:<regex>` for regular expressions, `@<rule-id> <pattern>` to tag a rule. `.leakignore` in the scanned root holds `<glob> <rule-id>[,<rule-id>]` exceptions, narrow and named by rule.

**What it leads to.** Project-specific protection without publishing the list. Keep the denylist backed up privately; a blanket `*` exception hides everything in those files.

**How to verify.** Add a file and rule id to `.leakignore` and see exit 0 for it; run with an empty-matching pattern and get a configuration error naming the line.

**Lives in.** [data-boundaries.md], [.leakignore]; consumed by [scripts/check_leaks.py].

### Git hooks and their installer

**Problem.** Git does not version hooks, so "copy them to `.git/hooks`" was forgotten and a leak check sat unused for weeks. `git am` does not call `pre-commit` at all.

**How it works.** Three hooks run the leak checker: `pre-commit` on staged changes, `pre-applypatch` on a patch applied by `git am`, and `pre-merge-commit` on what a merge brings in. The checker command comes from `LEAK_CHECK_CMD`, else `release.conf`, else a bundled default; a missing checker blocks. `install_hooks.sh` installs them idempotently into `core.hooksPath` or the common hooks directory, keeps a hand-installed hook as a backup, and has a `--check` mode.

**What it leads to.** The guard is on by default after one command, and the release script reinstalls it each run. `--no-verify` still skips hooks, hence the tree scan in the release.

**How to verify.** `templates/install_hooks.sh --check` reports current hooks or names the stale one; stage a fake email and the commit is refused.

**Lives in.** [templates/git-hooks/pre-commit], [templates/git-hooks/pre-applypatch], [templates/git-hooks/pre-merge-commit], [templates/install_hooks.sh]; tests in [tests/test_release_templates.py].

### Release template: deploy.sh

**Problem.** Deploying the working tree ships unreviewed edits, test runs depend on the operator's shell, and a failed start leaves production on a broken release.

**How it works.** Config-driven (`release.conf`). It checks the branch and clean tree, installs git hooks, runs the leak guard on the tree, requires the tools, takes or continues the release lock, pins the SHA and extracts `git archive` into a new timestamped directory, runs tests inside it with unset variables, runs the bootstrap on the new release while the old link is live, switches the link atomically, restarts and live-checks, and on any failure switches back, restarts, live-checks the old release and marks the new directory `.deploy-failed`. With `RECORD_ROLLBACK_FLOOR=1`, after a passing live check it records the rollback floor, and its automatic rollback warns loudly when the previous release is below the floor. On success it rotates old releases (never the current release or either rollback target). It takes no arguments: `-h/--help` prints the usage and anything else is refused with exit 2 before any side effect.

**What it leads to.** The new release is live and proven or the old one is. Minutes of gates. Fill in your own commands; the template does not guess them.

**How to verify.** `bash -n templates/release/deploy.sh`; the sandbox scenarios in `python3 -m unittest tests.test_release_templates.DeployTests`.

**Lives in.** [templates/release/deploy.sh]; rules in [release.md]; fixed names described in [templates/release/README.md].

### Release template: rollback.sh

**Problem.** In an emergency a rollback must work even when the lock is held by a crashed session or its repository is unreachable.

**How it works.** `-h/--help` prints the usage; an unknown option or a second argument is refused with exit 2 before any side effect (it used to act on `--dry-run`). With no argument it goes to the nearest older release that is not marked failed and holds the rollback floor; with an argument it still refuses a failed one, the current one, or one below the floor (unless `ROLLBACK_BELOW_FLOOR=1`). The release list marks `[BELOW FLOOR]`, and when every older release is below the floor the refusal says so. It does not take or read the release lock, and prints "Rollback complete" and exits 0 only after the live check passes.

**What it leads to.** An emergency path that does not wait. It can race a running deploy, so do not use it mid-deploy unless the deploy is the problem.

**How to verify.** `python3 -m unittest tests.test_release_templates.RollbackTests`.

**Lives in.** [templates/release/rollback.sh]; rules in [release.md], [git-and-sessions.md].

### Release template: the lock scripts

**Problem.** A lock kept by discipline is forgotten, and a script moved the release branch in the middle of another session's validation because it did not know the lock existed.

**How it works.** `release_lock.sh` offers `show`, `holder`, `take <session> <action>`, `release <session>` and `break --owner-approved` (`-h/--help` prints the usage; an unknown command or option or an extra argument is refused with exit 2 before git is touched), using the ref `refs/locks/release` and one atomic `git push --force-with-lease`. It shows a lock older than `RELEASE_LOCK_STALE_SEC` as stale and never removes it, and ssh uses a short timeout so an unreachable repository is a refusal. `lib_release_lock.sh` is sourced by the scripts that have side effects: foreign lock refuses, free lock is taken and released on any exit, own named lock continues without releasing, and `RELEASE_LOCK_SKIP=1` bypasses it with a loud warning.

**What it leads to.** Releases serialise across machines. The default session name never counts as "mine", so name your session in `RELEASE_LOCK_SESSION`.

**How to verify.** `python3 -m unittest tests.test_release_templates.ReleaseLockTests tests.test_release_templates.DeployLockTests`.

**Lives in.** [templates/release/release_lock.sh], [templates/release/lib_release_lock.sh]; rules in [git-and-sessions.md].

### Release template: check_service_live.sh

**Problem.** A process manager reports a service active the moment the process forks. In one incident a release "started" fine while the old process still held the port and answered health checks.

**How it works.** It retries until a deadline and requires all configured checks to pass in the same round: unit active, the running process's directory equals the release, the port owner equals the main pid, a health URL answers 200 and its body contains a required marker, and the worker count matches. Each check runs only if configured; a configuration with no check at all is refused. Arguments are `[RELEASE_DIR] [TIMEOUT_SEC]`: `-h/--help` prints the usage, and an option, a third argument or a non-numeric timeout is refused with exit 2 before anything is checked.

**What it leads to.** "Live" means serving the new release with real data. You must configure the checks that fit your service.

**How to verify.** `python3 -m unittest tests.test_release_templates.LiveCheckTests`; point it at a stub that answers 200 with the wrong body and see it fail.

**Lives in.** [templates/release/check_service_live.sh]; settings in [templates/release/release.conf.example].

### Release template: publish_staging.sh

**Problem.** If staging collects commits of its own, it stops being a preview of what will ship.

**How it works.** It publishes a ref to the staging tree fast-forward only, under the release lock, restarts staging and runs a live check of staging itself. `STAGING_LIVE_CHECK_CMD` is required: there is no fallback to the production live check, which would pass while staging is down. A ref that is not a fast-forward is refused and sorted out by hand, never overwritten. It takes at most one argument, the ref: `-h/--help` prints the usage, and an unknown option or a second argument is refused with exit 2 before the config, the lock or git is touched (it used to act on `--dry-run`).

**What it leads to.** The owner looks at what will really ship. A non-fast-forward means someone committed past the process.

**How to verify.** `python3 -m unittest tests.test_release_templates.PublishStagingTests`.

**Lives in.** [templates/release/publish_staging.sh]; rules in [release.md].

### Release template: shared library and release.conf

**Problem.** Release order, the rollback target and config loading must be identical in deploy, rollback and the live check, and a modification time changes on a copy or restore.

**How it works.** `lib_releases.sh` is sourced by the scripts and orders releases by the timestamp in the directory name (`<prefix>_<YYYYMMDD>_<HHMMSS>`), never by mtime, treats `.deploy-failed` directories as unusable targets, answers the rollback floor questions (`release_missing_caps`, `record_required_caps`), avoids `readlink -f` (not on stock macOS) and loads `release.conf`. `release.conf.example` lists every project-specific setting (paths, branch, tools, test, bootstrap and restart commands, live checks, lock repository, staging).

**What it leads to.** One copy of the rules, one behaviour. You copy and edit the example for your project.

**How to verify.** `python3 -m unittest tests.test_release_templates.LibReleasesTests`; `bash -n` each script.

**Lives in.** [templates/release/lib_releases.sh], [templates/release/release.conf.example].

### Project templates

**Problem.** Project facts, state files and task files were improvised each time, and method rules were copied into project files where they drifted.

**How it works.** `CLAUDE.md` holds project facts only (environment detection command, environments table, data boundary, release path commands, verification rows, architecture, open tails) and links to the plugin for method. `primer.md`, `lessons.md` and `task.md` give the formats the hooks read, and `teamlead.json` the hook configuration.

**What it leads to.** A project starts with the right shapes. Placeholders must be filled with facts you can prove.

**How to verify.** Run `/teamlead:setup`, then a new session shows the primer and lessons; no placeholder remains for a fact you can prove by a command.

**Lives in.** [templates/CLAUDE.md], [templates/primer.md], [templates/lessons.md], [templates/task.md], [templates/teamlead.json].

### Repository tools and tests

**Problem.** A public repository needs the same protection it recommends, and its claims need to run.

**How it works.** `tools/check_public.sh` runs the leak guard on this repository (extra arguments such as `--no-denylist` pass through). `tools/build_skill_zip.sh` runs it first (it accepts only `--no-denylist` and `-h/--help` and refuses anything else with exit 2), validates the skill's front matter and writes `dist/teamlead-skill.zip` for claude.ai. `.githooks/pre-commit` (enable with `git config core.hooksPath .githooks`) runs the guard on staged lines. The tests cover the hooks, the guard and the release templates in sandbox repositories.

**What it leads to.** The repository is checked by the same rules it teaches. Contributors need a private denylist to run the full guard, or `--no-denylist` for generic checks.

**How to verify.** `python3 -m unittest discover -s tests -v` (all tests pass, exit 0); `tools/check_public.sh --no-denylist --quiet` (clean, exit 0); `tools/build_skill_zip.sh --no-denylist` (writes the zip).

**Lives in.** [tools/check_public.sh], [tools/build_skill_zip.sh], [.githooks/pre-commit], [tests/test_hooks.py], [tests/test_check_leaks.py], [tests/test_release_templates.py].

<!-- link definitions -->

[SKILL.md]: ../plugins/teamlead/skills/teamlead/SKILL.md
[roles-and-delegation.md]: ../plugins/teamlead/skills/teamlead/references/roles-and-delegation.md
[modes-and-risk.md]: ../plugins/teamlead/skills/teamlead/references/modes-and-risk.md
[task-cycle.md]: ../plugins/teamlead/skills/teamlead/references/task-cycle.md
[diagnostics.md]: ../plugins/teamlead/skills/teamlead/references/diagnostics.md
[verification.md]: ../plugins/teamlead/skills/teamlead/references/verification.md
[review-cycle.md]: ../plugins/teamlead/skills/teamlead/references/review-cycle.md
[decisions.md]: ../plugins/teamlead/skills/teamlead/references/decisions.md
[memory-and-docs.md]: ../plugins/teamlead/skills/teamlead/references/memory-and-docs.md
[git-and-sessions.md]: ../plugins/teamlead/skills/teamlead/references/git-and-sessions.md
[release.md]: ../plugins/teamlead/skills/teamlead/references/release.md
[data-boundaries.md]: ../plugins/teamlead/skills/teamlead/references/data-boundaries.md
[mobile.md]: ../plugins/teamlead/skills/teamlead/references/mobile.md
[surface-checklists.md]: ../plugins/teamlead/skills/teamlead/references/surface-checklists.md
[lessons.md]: ../plugins/teamlead/skills/teamlead/references/lessons.md
[skills/setup/SKILL.md]: ../plugins/teamlead/skills/setup/SKILL.md
[skills/task/SKILL.md]: ../plugins/teamlead/skills/task/SKILL.md
[skills/review/SKILL.md]: ../plugins/teamlead/skills/review/SKILL.md
[skills/preflight/SKILL.md]: ../plugins/teamlead/skills/preflight/SKILL.md
[skills/done/SKILL.md]: ../plugins/teamlead/skills/done/SKILL.md
[agents/context-free-reviewer.md]: ../plugins/teamlead/agents/context-free-reviewer.md
[agents/deploy-validator.md]: ../plugins/teamlead/agents/deploy-validator.md
[agents/payment-auditor.md]: ../plugins/teamlead/agents/payment-auditor.md
[hooks/hooks.json]: ../plugins/teamlead/hooks/hooks.json
[hooks/session-context.sh]: ../plugins/teamlead/hooks/session-context.sh
[hooks/task-reinject.sh]: ../plugins/teamlead/hooks/task-reinject.sh
[hooks/release-gate.sh]: ../plugins/teamlead/hooks/release-gate.sh
[scripts/check_leaks.py]: ../plugins/teamlead/scripts/check_leaks.py
[templates/CLAUDE.md]: ../plugins/teamlead/templates/CLAUDE.md
[templates/primer.md]: ../plugins/teamlead/templates/primer.md
[templates/lessons.md]: ../plugins/teamlead/templates/lessons.md
[templates/task.md]: ../plugins/teamlead/templates/task.md
[templates/teamlead.json]: ../plugins/teamlead/templates/teamlead.json
[templates/install_hooks.sh]: ../plugins/teamlead/templates/install_hooks.sh
[templates/git-hooks/pre-commit]: ../plugins/teamlead/templates/git-hooks/pre-commit
[templates/git-hooks/pre-applypatch]: ../plugins/teamlead/templates/git-hooks/pre-applypatch
[templates/git-hooks/pre-merge-commit]: ../plugins/teamlead/templates/git-hooks/pre-merge-commit
[templates/release/README.md]: ../plugins/teamlead/templates/release/README.md
[templates/release/deploy.sh]: ../plugins/teamlead/templates/release/deploy.sh
[templates/release/rollback.sh]: ../plugins/teamlead/templates/release/rollback.sh
[templates/release/release_lock.sh]: ../plugins/teamlead/templates/release/release_lock.sh
[templates/release/lib_release_lock.sh]: ../plugins/teamlead/templates/release/lib_release_lock.sh
[templates/release/lib_releases.sh]: ../plugins/teamlead/templates/release/lib_releases.sh
[templates/release/check_service_live.sh]: ../plugins/teamlead/templates/release/check_service_live.sh
[templates/release/publish_staging.sh]: ../plugins/teamlead/templates/release/publish_staging.sh
[templates/release/release.conf.example]: ../plugins/teamlead/templates/release/release.conf.example
[tools/check_public.sh]: ../tools/check_public.sh
[tools/build_skill_zip.sh]: ../tools/build_skill_zip.sh
[.githooks/pre-commit]: ../.githooks/pre-commit
[.leakignore]: ../.leakignore
[tests/test_hooks.py]: ../tests/test_hooks.py
[tests/test_check_leaks.py]: ../tests/test_check_leaks.py
[tests/test_release_templates.py]: ../tests/test_release_templates.py
