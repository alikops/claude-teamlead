# Lessons catalogue

An index of stories. Each entry is one incident, the rule it produced, and the reference that owns
the rule. This file does not hold the rules; follow the link for those. Add your own incidents to
your project's lessons log (see `memory-and-docs.md`), not here.

Entry form: **incident** → rule → `reference`.

## If you read nothing else

1. A green build and green tests are secondary signals. A fresh toolchain gave a green build and an
   app that crashed at launch. → Done means what the person sees works. `verification.md`
2. A background run's tail was read as "five passes"; a pipe through `grep` ate a red suite's exit
   code and the commit went out. → Success is a finished process, exit code 0, and the runner's
   final line; tests and commit are separate commands. `verification.md`, `git-and-sessions.md`
3. An agent's report said production already had the right model; the process environment did not.
   → A report is a claim. Accept work by running it; state production facts from a command run now.
   `verification.md`, `roles-and-delegation.md`
4. A new test was said to "fail without the fix"; two passed on the parent commit. → Mutate each test
   against the parent before saying so. `verification.md`
5. A mock of a native module did not echo the event the real one emits, and the app looped in a store
   build. → Mocks repeat real side effects. `mobile.md`
6. A neighbour committed the shared index between my `add` and `commit`; my file went into their
   commit. → In a shared tree, `git commit -- <your paths>` in one command. `git-and-sessions.md`
7. A fix was applied to a symptom's file; the cause was in the parent flow. → Prove the cause with
   evidence, fix at the owning layer, do not fix what you cannot reproduce. `diagnostics.md`
8. The main session read a long spec and installed tools itself; the owner stopped it as too
   expensive. → The team lead decides and accepts; cheaper executors type and run; every brief forbids
   `stash`, `checkout --`, `reset`, `add`, `commit`. `roles-and-delegation.md`
9. Three executors ran the type checker and tests with nine workers each; the machine swapped for an
   hour. → Heavy runs one at a time, limited workers, at most two code sessions per machine.
   `git-and-sessions.md`
10. Three sessions asked the owner about one deploy separately; a fix almost shipped twice. → One
    release coordinator, one go-ahead per release, "ready for X: SHA ..." messages. `git-and-sessions.md`
11. A deploy shipped eight commits when five were mine; a message to the owner said "nothing visible"
    without counting the range. → Read the live release, diff against the candidate, ask the owner
    after looking. `release.md`
12. A one-off script carried real emails across a data boundary; fixtures held real people's records.
    → State the boundary as the oldest rule and enforce it in hooks, range scans and the release
    script. `data-boundaries.md`
13. A reviewer read an encryption key; an executor printed a password to its log. → Briefs forbid
    reading env files and decrypting; give complete commands to the owner; a build with a real key is
    run by the human. `data-boundaries.md`
14. The owner's decision on one text was applied to one carrier only; a label vanished from a
    finished screen. → Record decisions with a date, apply to every carrier at once, compare against
    the approved design line by line. `decisions.md`, `memory-and-docs.md`
15. Old app builds live for weeks; a new refusal reason hid a whole card. → The server only adds
    fields; an unknown value degrades only its own element; build the minimum-version mechanism before
    the first submission. `mobile.md`

## Verification and the primary signal

- A simulator build without signing produced empty entitlements and no push token, though it "built".
  → Read entitlements, run the app. `mobile.md`
- A screen lost a label that was on the approved design. → Compare every label of the design with the
  build before showing. `verification.md`
- Three review rounds of fixes missed a blocker that one live question on staging showed. → For
  model-driven or external behaviour, one live run on staging before deploy. `verification.md`
- A live test of hints called the classifier in a form production never uses, and the weekly run
  failed falsely. → A test calls code in the form the production path calls it. `verification.md`
- A one-off live run lost its intermediate state because the observation view was not ready. →
  Prepare the observation point first. `surface-checklists.md`
- A card collapsed at the largest system font after 167 layout tests passed. → Accept layouts by
  screenshots at the largest text size, two screen heights. `mobile.md`
- A formula-based estimate of an animation's decay was off by a factor of thirty. → Measure; a mock
  proves nothing about timing. `mobile.md`
- A test pinned "the current period" and failed when the period ended. → Explicit as-of date.
  `mobile.md`

## Tests and mutation checks

- A mock did not echo a native event. → See top-15, 5. `mobile.md`
- Fixtures from "today" hid a cache loop on first open each day. → Test with yesterday's cached
  responses. `mobile.md`
- A fake took its catalogue from the code under test; two errors cancelled. → Build expectations from
  the source of truth, independent of the code. `surface-checklists.md`
- A 22-test narrow run passed; the full suite failed a guard that reads the source of a file. →
  `grep -l '<file>' tests/` before commit; full suite, compare failures against base, before "ready".
  `surface-checklists.md`
- A full run in parallel with a reviewer's mutations produced three false failures. → Run the full
  suite after the reviewer reports. `git-and-sessions.md`
- A suite that must run on the owner's laptop failed on the laptop without any change. → Know the base
  failures; compare with a run of HEAD. `verification.md`

## Diagnosis

- Two gesture fixes on a guess; the second did not move the measurement. → Reproduce on the release
  build, find the cause, revert what is not proven. `diagnostics.md`
- Edits went to a snapshot while the app ran an hour-old bundle. → Restart the dev server cleared and
  wait for the bundle line; check where the process connects. `mobile.md`
- In zsh `$r:path` printed nothing, and "the file is missing" was concluded. → `${r}:path`; an empty
  result is confirmed by a second command. `git-and-sessions.md`
- A guard worked on the server and silently not on the laptop (different `grep`). → Run a guard in the
  environment where it must block; a mismatch is a signal. `data-boundaries.md`
- A deploy gate was called fake because its string was not in one script; an hour later it stopped a
  deploy. → "The mechanism does not exist" is proved by running, not by grepping one file.
  `diagnostics.md`, `release.md`
- A session described the product from a lagging branch and said a product did not exist. → Compare
  the tree's revision with the live release before answering. `diagnostics.md`
- A client page showed "offline": an old neighbour environment answered 404 to the pre-flight and the
  fetch threw. → Test a new endpoint with a browser fetch against the previous environment.
  `mobile.md`
- A zoom flickered from state written and read on the wrong thread. → Gesture state on the UI thread.
  `mobile.md`

## Git, index and sessions

- `git commit -a` took an agent's edits; a path list from `git status dir/` took six foreign files. →
  Own paths in one command. `git-and-sessions.md`
- `git add -- $FILES` in zsh passed one argument; a runner searched one odd pattern. → Arrays or
  `--pathspec-from-file`; read the runner's file count. `git-and-sessions.md`
- `perl -pi` in double quotes ate `$1`. → Editor tool or an asserting script. `git-and-sessions.md`
- An autosaved change collided with a pull. → `git status`, commit, then pull. `git-and-sessions.md`
- A stray refspec pushed a temporary branch. → One explicit push command, then `ls-remote`.
  `git-and-sessions.md`
- A lock `take | tee` swallowed a refusal; the edit went ahead without the lock. → A refusing step is
  its own command. `git-and-sessions.md`
- A cherry-pick gave a change two SHAs; the next merge carried it twice. → Merge the same SHA.
  `git-and-sessions.md`
- A client that calls a new endpoint reached the integrator before the server did. → Server, shared
  branch, client. `git-and-sessions.md`
- A file write replaced a neighbour's memory file with the same name. → List and grep first; edit
  existing. `git-and-sessions.md`
- A message to the owner claimed no visible change without counting the range. → See top-15, 11.
  `release.md`
- Two sessions fixed the same shared guard differently. → Announce "taking X". `git-and-sessions.md`

## Shared machine

- Nine-worker runs across four trees; a server out of memory from two full runs. → See top-15, 9.
  `git-and-sessions.md`
- Two sessions took one simulator; a dev client switched to a neighbour's dev server. → Own simulator,
  own dev server on its own port from a snapshot. `git-and-sessions.md`
- A new device model on a new Xcode crashed the system UI in a loop and the owner's machine showed
  crash dialogs. → Shut a crashing simulator down at once; announce long or visible actions.
  `mobile.md`
- Automation typing doubled characters. → Type through the UI test tool. `mobile.md`
- A tool install needed an administrator password that did not exist. → Home-directory installs with
  wrappers and a removal command. `git-and-sessions.md`
- A scheduled overnight job with a remote shell stopped at a permission prompt and nobody could
  answer it. → A job without a human runs in a mode without prompts, with sleep prevented, agreed
  before the deadline. `memory-and-docs.md`
- The owner rejected a click on a shared design tab he was working in. → Ask before taking a tab.
  `git-and-sessions.md`

## Mobile builds and the store

- Three build commands to the owner omitted a key and a flag; builds shipped without purchases. →
  Give the full command with `read -rs`; a build with a real key is run by the human. `mobile.md`
- A key typed in one tab and used in another was submitted as a command. → Enter and use it in one
  place; print "set", never the value. `data-boundaries.md`
- An upload failed on the store's CDN. → Retry only the export of the same archive and number.
  `mobile.md`
- A new Expo CLI demanded signing for a simulator build. → Unsigned simulator build and `simctl`.
  `mobile.md`
- A helper built an API path from a variable and broke server guard tests. → Literal paths at call
  sites. `mobile.md`
- A purchase SDK's `logOut` at sign-out broke "the first account keeps the purchases". →
  `logOut` only after account deletion. `mobile.md`
- A new refusal reason hid a card. → See top-15, 15. `mobile.md`
- A repeated real model call per test consumed a test account's quota. → No model calls in tests
  unless they are the subject. `mobile.md`

## Server and deploy

- Eight commits in the range, five mine, a foreign migration. → See top-15, 11. `release.md`
- A privacy text promised a deletion request that depended on a manual key step. → Promises match the
  running code; a manual step becomes a pre-deploy step. `surface-checklists.md`
- With low traffic, "ten quiet minutes" proved nothing. → Send your own requests to key endpoints,
  read the log once at the end. `release.md`
- A cleanup `rm` with a variable in a loop removed the wrong directory; a sync with an empty variable
  went to the root. → Explicit paths; a script with `set -u`. `surface-checklists.md`
- A "regardless of X" in a money brief was widened by the executor. → Enumerated states with the
  owner's decisions. `surface-checklists.md`
- A weekly-view design conflicted with the server's storage key for paid orders. → Check the key
  before implementing. `surface-checklists.md`
- A server environment variable leaked into a test run. → Deploy from a clean shell; unset in the
  test step. `release.md`
- A hook was "installed by hand" and forgotten. → Protections are executable and installed by the
  release script. `release.md`
- An audit found a failed restart without rollback, deploys without tests, a wrong rollback target.
  → Audit the release process with reproductions, then make each finding a gate. `release.md`
- A rollback could land on a release that did not know a product already on sale in a store, so a
  buyer would pay and get nothing. → A rollback floor from capability files; rollback never goes below
  it, and the emergency bypass needs the owner's word. `release.md`

## People's data and secrets

- A test-account id and "user 48 of 48" in plans stopped a privacy guard at merge. → Roles, not ids;
  synthetic data recognisably fake. `data-boundaries.md`
- A notification title revealed a profile detail. → Check derived text for leaking its source.
  `data-boundaries.md`
- A privacy plugin refused a command with a file name; rephrasing and delegating were the same bypass.
  → Never route around; the owner decides and the limits are written. `data-boundaries.md`
- A `<placeholder>` inside a shell block ran literally on a server. → Commands for the owner are
  complete and run where they are clicked. `data-boundaries.md`
- The leak guard skipped binary files, and a database dump or a UTF-16 export is how personal data
  leaves. → Scan binary content too; a file over the size cap (tree mode; binary blobs in staged and range modes) is reported
  NOT SCANNED, never passed silently. `data-boundaries.md`
- A push into another region runs no hook on the receiving side. → Range check before the push, push
  into a namespaced ref, reset only the mirror branch, journal each transfer. `data-boundaries.md`
- Memory outside git carried real references. → Scan memory before any transfer; a finding stops the
  whole transfer. `data-boundaries.md`

## Gates that prove intent

- A commit gate for payment files searched its audit tag in the whole command text: an `echo` with
  the tag passed, and a tag inside a message file was blocked. → Check the tag only in the real commit
  message (every `-m`, the `-F` file, the message of HEAD for `--amend` or `-C`), or bind a verdict
  file to the index tree. `surface-checklists.md`
- A deploy gate passed when a marker variable stood anywhere in the line. → Count the marker only as
  an env assignment in front of the deploy command itself. Even then it proves intent, not
  validation: call it a speed bump and keep the real gate in the release script. `release.md`
- A primer grew past 1,100 lines while the start hook printed only its first 1,600 characters. →
  Keep the primer an index under 100 lines and archive closed topics. `memory-and-docs.md`

## Working with the owner

- The owner's quick "yes" in another window was not accepted by the permission system for a quoted
  approval. → Do not work around it; one line in the right window. `git-and-sessions.md`
- A child session launch was refused from a notification turn. → Start in the owner's turn or instruct
  an existing session with a verbatim quote. `git-and-sessions.md`
- A decision on one language's copy was applied to another language's live text. → A decision for one
  part stays there without a "yes". `decisions.md`
- A fact in a brief was written before the file was read in full; an assumption was presented as the
  owner's decision. → Facts only from what was read; mark your own assumption. `roles-and-delegation.md`
- A neighbour's edit was retold from memory ("removed a line"); it had been shortened. → Pass the
  verbatim before-and-after diff. `roles-and-delegation.md`
- Timestamps in a journal were guessed twice and wrong. → Take time from a command's output.
  `memory-and-docs.md`
- The owner read a duplicated closing text over a remote control. → Say it once. `decisions.md`

## Text and localisation

- A prompt in one language built from another language's prompt carried calques; interface strings
  written "from" the other language read as machine translation. → Each language is written in itself, sharing only the intent.
  `memory-and-docs.md`
- Dashes and colons in user text read as notes; literary models made generated text mannered. →
  Complete sentences, plain register, ordinary words. `memory-and-docs.md`
