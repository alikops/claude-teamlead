# Surface checklists

The same classes of bug come back in the same places: payments, asynchronous jobs, contracts between
a writer and a reader, people's data, backups, legal texts. Each surface below has a short checklist.
Use it in two ways: as the **hazard list** you hand to a context-free reviewer (`review-cycle.md`),
and as a self-check before you call the work done (`verification.md`).

Which mode a change belongs to (money and access are risk triggers) is in `modes-and-risk.md`. Data
boundary rules are owned by `data-boundaries.md`; release rules by `release.md`.

Each checklist is stack-agnostic. Replace "the payment provider" with yours.

## Payments and access

### Why

Money and access are the most expensive zone, and green tests do not see business errors. Real
incidents in this class: a one-time code was consumed on an error path; a return from the payment
page granted access that the provider never confirmed (a "phantom success"); a result screen looped
on "result empty"; a rule written for a money change as "regardless of X" was widened by the executor
to states where the owner had decided that selling was correct. All passed the tests while a person
saw a refusal or got something free.

### How it works (the checklist)

1. **Access is granted only by a server-side confirmation** from the provider (a signed callback, not
   the browser's return to your site). Verify the signature on every callback. Do not trust the
   return redirect.
2. **Granting is idempotent**: a marker such as `delivered_at` is written in the same transaction as
   the grant, and a second callback does nothing. Test by sending the same callback twice.
3. **The free path goes through the same pipeline.** A promo code, a 100 percent discount, a gift:
   the same state machine, the same marker, the same grant. No special branch that skips checks.
4. **One-time codes and credits are consumed on success only**, and a failed generation or an error
   restores or never consumes them.
5. **Reconcile lost notifications**: a periodic job compares your records with the provider's and
   completes what was missed. A double start of the reconcile must be harmless (idempotency again).
6. **State tables carry what was bought and for whom**, so a data change (a different person, a
   corrected input) invalidates or regenerates what was derived from it, and no stale copy survives
   deletion.
7. **Rules for money are written as an enumerated table of states** ("yes in states A and C, no in B"),
   with a reference to the owner's decisions, not as a general word like "regardless". After each
   review round, compare the delta with the decision log.
8. Before merge, run the `payment-auditor` agent (`${CLAUDE_PLUGIN_ROOT}/agents/payment-auditor.md`).
   It reads the payment event table, the signature check, the callback, the idempotency marker, the
   free path and the reconcile, and returns PASS or FAIL with 🔴 and 🟡. After fixes, a delta audit.
   Where the agent is unavailable, use a top-tier-model reviewer on this list, state in the report
   that it is a substitute, and have the real audit done before the merge by whoever integrates.
9. Store purchases on a mobile client: `mobile.md`, "Store purchases".
10. Pre-release checks never hold production payment keys. The scripted flow on staging and any
    other check before a release use the provider's test keys and synthetic accounts, passed into
    their own process only (`release.md`, "The pre-release flow stand holds no production secrets").

### What it leads to

Defects that tests cannot see are found before release. Cost: the time of a top-tier model, and
maintaining the checklist when the pipeline changes.

### How to verify

- Replay a signed callback twice: one grant. Send an unsigned one: refused.
- Pay with a 100 percent code: the grant and the marker are the same as with a paid order.
- Kill the callback before it arrives, run the reconcile: the order completes. Run it twice: once.
- The auditor's PASS without 🔴 is attached to the merge note.

### An optional commit gate for payment files

This is a mechanic the team ran. It is described here and not shipped as code. The project lists its
payment trigger files in its `CLAUDE.md`, and the gate reads that list.

**How it worked.**
- The event was `git commit`, recognised after shell parsing, so wrappers, `-C`, `cd` and `bash -c`
  did not hide it.
- It worked out what the commit would take: the index, plus what a `git add` in the same command
  adds (`-A`, `-u`, `.` and globs mean everything), plus everything tracked under `-a`; for
  `commit -- <paths>` only those paths. Renames were detected, so moving a payment file counted.
- A payment file was recognised by a path pattern. For a mixed file (one big server module) it
  counted only when the diff lines matched payment words.
- The commit needed an audit tag. On an error of its own parser the gate failed open
  with a visible message, so a bug in the gate did not stop all work.

**What testing found.**
- The first version searched the tag in the whole command text. An `echo` or a `# comment`
  carrying the tag passed, and `-F <message file>` with the tag in the file was blocked by mistake.
- After testing, the team narrowed it. The tag counts only in the real commit message: every `-m`,
  the `-F` file read the way git reads it, and the message of HEAD for `--amend` or `-C`. An editor
  (no message on the command line) or `-F -` (the message comes from stdin) is blocked, because the
  message cannot be read. A hook that reads `-F` must never open a FIFO or a directory: it would
  hang.
- The agent that commits writes the tag itself, so even the narrowed gate proves intent, not that
  an audit happened.
- Indirection (variables, another interpreter) passes.

**A better design, if you build it.** Do not read the command. A git `commit-msg` hook reads the real
message. Or have the auditor write a verdict file bound to the index tree (`git write-tree`), as the
release approval file is bound to a SHA (`release.md`), and let a `pre-commit` hook compare. Take
the path patterns and payment words from project configuration. Either way it is a speed bump, like
the release gate.

## Asynchronous jobs

### Why

Long calculations and background jobs fail in ways that appear only under repetition and restart: two
workers start the same job; a lock is never freed after a crash; a detached process dies with the
service on restart; a timer fires twice.

### How it works (the checklist)

1. **Idempotency**: the job can run twice for the same input without a second effect. State the key.
2. **A lock with a heartbeat and a time cap**: a holder that is alive refreshes it; a dead holder
   expires; no holder can keep it forever.
3. **Retry** has a limit, a delay, and distinguishes a permanent error from a transient one.
4. **Double start from the reconcile**: the reconcile can start a job that is already running. Check
   the lock first.
5. **A detached process survives a restart** of the service (or is restarted by it): decide which, and
   test the restart in the middle of a job.
6. **Timers and clocks**: a test with a "today" value pins an explicit as-of date; a weekly timer is
   marked as slow and run on a schedule, not on every change.
7. **Observation point prepared in advance** for a one-off live run (a payment, a long calculation):
   a screen or a log that shows progress. When a start request fails, open that view first and look
   for the cause afterwards; once the intermediate "in progress" state was missed because the
   cause was chased first.
8. **No model calls in tests** unless the model is what is being tested, and then once (cost and quota).

### What it leads to

Safe repetition and restart. Cost: tests for failure paths, which are slower to write than a happy path.

### How to verify

Start the job twice at once: one runs. Kill the process mid-job: the lock expires and the job resumes
or is reported failed. Restart the service while a job runs.

## Contracts and databases

### Why

"Written in one place, read in another" is the most common cause of a bug whose symptom is far from
its cause. A new design used a rolling week while the server stored paid orders by the date a week
starts: only the reviewer noticed the key conflict. Changing a value or the format of a field
breaks a consumer nobody searched for.

### How it works (the checklist)

1. **List every producer, consumer, serialiser and migration** on both the write path and the read
   path of the thing you change. A grep for the name is the minimum; a runtime check on the
   consumer is better.
2. **Check the server's storage key against what the client sends before implementing**: the anchor
   of a period, the identifier, the case of an id, the date format. Do it while designing.
3. **A migration only adds**: new columns are nullable or defaulted; destructive changes are split
   into several releases. The new release's start-up preflight runs the migration before the symlink
   switches (`release.md`).
4. **Responses to clients with long-lived versions only gain fields** (`mobile.md`).
5. **Tests that read the source of a file verbatim** (a guard that greps a client file) make a narrow
   test run insufficient: before committing, `grep -l '<changed file name>' tests/` and run those, and
   before saying "ready" run the full suite and compare the failing test names against the base.
6. **Expected values in a fake are built independently of the code under test.** A fake that took its
   catalogue from the code under test hid two cancelling errors. A false refusal in a check can mask a
   real one: compare with the server.
7. **A client change that needs a new endpoint goes after the server** (`git-and-sessions.md`).

### What it leads to

Fewer cross-layer surprises. Cost: reading before writing.

### How to verify

Run the real round trip: write through the producer, read through the consumer, on a staging
database. A single-file edit to cross-layer behaviour is suspect until proved otherwise
(`diagnostics.md`, fix at the owning layer).

## People's data

The rules (what never enters code, tests, fixtures, logs, plans, memory, commit messages; synthetic
recognisably fake data; the guard in three modes; no routing around a refusal) are owned by
`data-boundaries.md`. Checklist for a change that touches personal data:

1. Does the change write, copy, log, or send personal data anywhere new? A debug log line counts.
2. Is any text shown to a person derived from personal data? Check word by word whether the source
   value can be inferred (a notification title on a lock screen once revealed a profile detail through a
   label that matched).
3. Does a deletion path remove every derived copy (generated texts, caches, exports)?
4. Run the guard in range mode on everything about to leave the machine.
5. In briefs to executors: forbid reading environment files and decrypting, and state that reports
   contain counts and flags, never content.

## Security and backups

Rules for what leaves a machine are owned by `data-boundaries.md` (allowlist, own key, fail closed,
no `tar | scp`). Checklist for a change in this area:

1. Read the project's operations document for backups in full first. Backups are a critical subsystem.
2. A script that errors stops. It does not fall back to an unencrypted archive or a disabled check.
3. What leaves is assembled from an **allowed set** in a staging directory; the inventory of the
   result is compared with the allowlist. A deny-list of file extensions let pack files and decrypted
   texts through.
4. Encryption uses the region's own key; keys are not escrowed with each other.
5. Exactly one script writes each backup branch.
6. A destructive command uses explicit paths. A sync with `--delete` is wrapped in a script with
   `set -u` and a non-empty destination check; a cleanup loop with a variable deleted the wrong
   directory once, and the pre-execution gate could not see through the variable.
7. Login, sessions, tokens, CORS and CSP changes are risk triggers: use Solo + reviewer at least
   (`modes-and-risk.md`).

## Legal documents and promises

### Why

A privacy text promised "we ask the service to delete your data". The key that makes the request
possible was a manual step after the deploy. The independent validator caught it as a blocker. A
long-cache static file also keeps the old text in front of people.

### How it works (the checklist)

1. **The promise matches what the code does right after the deploy.** Read each commitment against
   the running behaviour and environment: keys present, jobs scheduled, deletion paths working. A
   promise that depends on a manual step makes that step a pre-deploy step.
2. **Versions and dates are raised**, and every page that links to the document carries the new
   version in the link (`?v=<n>` or a content hash in the name), because such documents are served
   with a long immutable cache. Otherwise people keep seeing the old one.
3. **All languages** the product has: if the change concerns two, both are updated; if it concerns
   one, the other is untouched until the owner says so.
4. **Short and plain** is a decision of the owner (record it with a date): no mechanics, no particulars
   in a general clause, derived calculations are not listed as personal data. Discrepancies with the
   code are raised as questions to the owner, not silently written around.
5. A legal text is not edited by an executor on a guess; the owner or a lawyer decides.

### How to verify

`curl` the page from the address people open it from; `grep` for the new text and for the new `?v=`
in the linking pages. Run the promised flow on staging with the configuration production will have.

## Copy and localisation

### Why

A prompt in one language built from another language's prompt carried calques that no native reader
would write, and interface strings written "from" the other language read as machine translation. In
another incident a fix requested for one language's copy was also applied to the other language's live text; that part
was in use, a change to it needed its own deploy, and the change had to be reverted. Fragments such
as "X - Y" and "X: Y" in product copy read like notes, not like something a person wrote for a
person.

### How it works

1. **Each language is written natively, as an original.** Take only the intent and the list of
   requirements from another language and write the wording again. Never translate or imitate in
   either direction. For English use contractions, natural word order and a conjunction before the
   last item of a list.
2. **A decision for one language or locale stays there.** Wording, tone, a gendered form, a feature:
   it does not carry over to other locales without the owner's explicit yes. When in doubt, ask
   instead of editing. Record the decision with its date and its scope (`decisions.md`).
3. **Prefer finished, plain sentences** over "X - Y" and "X: Y" fragments, in product copy and in
   generated text. Put the rule in the prompt ("how to write") and use ordinary words and one idea
   per sentence in its examples.
4. **Apply a copy decision to every carrier at once**: code, mockup, string registry, documents
   (`memory-and-docs.md`).
5. A change to a live, paid or in-use locale is a release like any other (`release.md`).

### What it leads to

Text that reads as written by a native speaker, and no accidental edits to a locale nobody asked
about. Cost: each language is written and reviewed separately, and a decision has to be repeated per
locale.

### How to verify

Check where the person sees it, in every affected locale: rebuild the bundle, confirm the string is
present in it, open the screen. Confirm the unaffected locales are byte-identical (`git diff --stat`
touches only the intended locale's files). Have a native reader judge the new wording, not a
back-translation.

## Prompts, configuration and other files kept outside git

Files outside version control (prompts, secrets, per-environment configuration) are not touched by a
deploy or a rollback. Each environment reads its own directory; know which one (check the live
process's environment, not a comment). Order: edit, staging, restart, copy to production, restart.
Until the restart, the process holds the old text. Use the project's edit tool, which decrypts into an
ignored directory, writes back only what changed, and backs up the previous ciphertext. See
`release.md` for the clean-shell rule.
