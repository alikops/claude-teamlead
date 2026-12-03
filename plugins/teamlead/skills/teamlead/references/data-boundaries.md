# Data boundaries

A data boundary is a line that certain data must never cross: from one jurisdiction to another, from
a private repository into a public one, from real accounts into test fixtures, from production into
logs, docstrings, commit messages or an agent's memory. This file describes the pattern ("rule zero"),
how to make it executable, and owns the documentation of the leak guard `check_leaks.py`.

Which surfaces carry which risks (payments, backups, legal documents) is in `surface-checklists.md`.
How release scripts call the guard is in `release.md`. Rules about secrets in briefs to executors are
in `roles-and-delegation.md`.

## The pattern

### Rule zero: state the boundary as the oldest rule

**Why.** A product served users in two jurisdictions, and the law required each region's user data to
stay in its own region. Code could be shared; data could not. The rule was written down, and it was
still broken twice without anyone copying a database. A one-off backfill script went to the other
region carrying three real email addresses with account ids. And golden fixtures in the test suite
held the full records of real, named people. Convenience ("it is only a comment", "restoring is
faster", "mirror it quickly") kept winning over a rule that was only prose.

**How it works.**
1. Decide what must not cross which line. Write one paragraph: what crosses (code, prompts, configs,
   docs, tests) and what never does (the user database, in any form: dump, archive, fixture,
   identifier in a docstring).
2. Declare it older than every other instruction in the project. Convenience, completeness of a port
   and "go faster" lose to it. If a sync and the rule disagree, the sync gives way.
3. State that it applies in both directions.
4. Do not duplicate the data anywhere. If the policy is that the database lives only on its own
   server, then there is no off-site copy of it, and that cost is accepted by the owner on the
   record. A cross-region copy job that ran on a schedule past all the checks was deleted, with its
   copies, on both sides. Do not restore it "temporarily".
5. Make it executable (below). A rule that is only text will be forgotten by the next session.

**What it leads to.** The boundary survives new sessions and new executors. The cost is accepted
risk where redundancy would have crossed the line (no cross-region database backup) and the work of
maintaining the guard.

**How to verify.** The tree scan returns exit 0. A range scan of everything that is about to be sent
returns exit 0. A staged line with a forbidden pattern is refused by the commit hook.

### Make it executable: three scan modes at three moments

**Why.** A check that scans only the whole tree blocks every edit of an old file, and people turn it
off. A check that only runs in a hook is skipped by `--no-verify` and by `git am`, which does not call
the pre-commit hook. The path by which code arrives from another region is exactly the path the rule
exists for.

**How it works.** Run the same guard in three places:
- **Hook mode** (staged lines only): in `pre-commit`, so only what you add is checked. Existing
  content is not re-scanned.
- **Range mode** (`<base>..<head>`): before you send code anywhere (to another region, to a public
  repository, to a cloud session). It scans the lines added by the range as a whole and by every
  commit in it, so a secret added in one commit and removed in a later one is still found: the
  history travels with the range.
- **Tree mode** (whole tree): inside the release script, which refuses to ship if the tree is not
  clean. This is the gate that cannot be skipped from a commit command. Run it once on a baseline to
  learn the inherited state.

Three git hooks call one gate script: `pre-commit` (a commit by hand), `pre-applypatch` (a patch
arriving by `git am`, the most important because no commit hook runs) and `pre-merge-commit` (a merge
of a staging branch). Templates are in `${CLAUDE_PLUGIN_ROOT}/templates/git-hooks`. The gate calls
the checker through the interpreter, not by the executable bit, because a hook file that arrived
without that bit would otherwise silently not run. If the checker script is missing, the hook fails
(exit 1): a silent skip is the worst outcome. Hooks can be skipped with `--no-verify`; call that an
emergency, and rely on the release script re-scanning the whole tree.

The checker must be exercised in the same environment where it will block. In one incident the guard
on a laptop never fired, because the BSD `grep` there does not honour word boundaries on non-Latin
text; the same guard on the server fired. "Zero findings" on the laptop was taken as proof. That is
why `check_leaks.py` is Python with Unicode-correct regular expressions and not a shell pipeline.

**What it leads to.** Three entrances to history are covered. Cost: a hook can be bypassed, so the
release script is the real gate; and a range scan must be remembered before sending (a hook cannot
do it for you).

**How to verify.** Stage a line with a forbidden pattern: the commit is refused. Apply a patch that
contains one with `git am`: refused. Run tree mode in a directory you did not mean to be in: a
configuration error (exit 2), not "clean". (A `cd ""` returns success and a scanner would otherwise
report "nothing found" in the wrong directory.)

### Sending code to another region by push

**Why.** A push into another repository runs no commit hook on the receiving side: `pre-commit` does
not run for a push, and an apply-patch hook covers only patches that arrive by `git am`. Whatever
the receiver's hooks catch, a push does not pass through them. The sender's range check is the only
gate. A transfer that skipped it, or ran it on the wrong range, crossed the line with nothing to
stop it.

**How it works.** Do these in order, each as its own explicit command.
1. Run the range scan on `<base>..<head>`, where `<base>` is what the receiver already has and
   `<head>` is exactly what you send. Exit 0 is required (`check_leaks.py`, below).
2. Push into a namespaced ref of the receiver, `refs/remotes/<source>/<branch>`, not into one of its
   branches. One push command, no extra refspecs.
3. On the receiver, verify before anything moves: the pushed ref is the SHA you sent, and the branch
   and the path you are about to change are the ones you meant.
4. Move only the receiving mirror branch to that ref (`reset --hard` on that branch only). This
   destroys any commit made directly on it. So protect the mirror branch with a hook that refuses
   direct commits (`git-and-sessions.md`, closed branches).
5. Never `--no-verify` and never force-push to get past a refusal. A refusal is a finding: stop and
   ask the owner.
6. Write a journal line for each transfer: the time (from a command, not from memory), the range,
   the SHA and who approved it.

**What it leads to.** Every transfer has a scan result, a SHA and a person behind it. Cost: three
commands and a journal line per transfer.

**How to verify.** Add a line with a forbidden pattern to a commit in the range: step 1 must stop the
transfer before any push. Check that the journal line's SHA equals the receiver's mirror branch.

### Synthetic test data that is recognisably fake

**Why.** The golden fixtures with real people's records were a leak even though no database was
copied. Real data does not belong in code, tests, fixtures, docstrings, logs, commit messages or
chat. A one-off script with real emails and a "golden" fixture with a living person count as leaks.
Another case: a test account id and a phrase like "user 48 of 48" in a plan file stopped the privacy
guard at merge; the id of a tester ended up in a plan and in memory.

**How it works.**
- Tests use synthetic data only. Emails use `example.com`. Identifiers get a tail that cannot be a
  real one, for example a non-hexadecimal suffix on an id that is normally hexadecimal, otherwise the
  guard takes it for a live id and a fake one trips it.
- In plans and notes, name a role ("the test account", "all steps of the user path") and not an id or
  a count tied to a person. Do not quote a guard finding verbatim in a plan.
- Text derived from personal data must be checked word by word for leaking the source value: one
  notification title that repeated a profile-derived label revealed a personal profile detail on a lock
  screen.
- A named record of a living person cannot be found by the guard; read for it in review.

**What it leads to.** The guard stays strict without false alarms from tests. **How to verify.** Tree
mode returns exit 0.

### Session memory lives outside git

**Why.** The agent's memory directory is outside the repository, so every tree scan is blind to it.
Syncing memory between machines would carry an identifier or a person into another region.

**How it works.** Transfer memory as a separate step with the same scan (emails, ids). A finding
stops the entire transfer, not just that file. Real references to people are scrubbed or made
generic; a false positive goes into an ignore list with a reason, the same way the guard's own
exceptions work. A project-level policy file should list this as an open item until it is automated.

**What it leads to.** Memory cannot become the side door. Cost: a blocked sync until cleaned.

**How to verify.** A dry run of the transfer prints the findings by count and file without copying.

### Backups: allowlist, own key, fail closed

**Why.** A filter that forbade known file extensions let git pack files and decrypted texts through.
A home-made `tar | scp` archive left a plain-text copy off the machine.

**How it works.**
- Assemble anything that leaves the machine from an **allowed set**, in a staging directory, not
  from "everything except". Dumps, local databases, plain environment files and key escrow
  directories never enter.
- Encrypt with the **region's own** key, never a neighbour's. Keys of different regions are different
  and are not escrowed with each other.
- A backup script that fails exits with an error. It never falls back to an unencrypted archive or
  to a disabled check.
- No `tar | scp` improvised archives.
- Exactly one script writes each backup branch of a backup repository.
- The inventory of the finished archive is compared to the allowlist.

**What it leads to.** Safe by default. Cost: the allowlist needs maintenance. Details for backup
scripts belong in the project's own operations document; read it entirely before touching them.

**How to verify.** List the produced archive and diff it against the allowlist.

## Never route around a refused guard

**Why.** A privacy plugin on one machine refused any command that named a particular server file.
A script that contained the file's name inside, a name assembled from parts, a glob, or a
variable, or asking an executor to run the same command, all amount to the same bypass. The owner
later gave a narrow permission (commit in a separate worktree, without naming the file in the
command), and its limits were written down as "covered" and "not covered".

**How it works.** When a guard, plugin or hook refuses: do not rephrase, split, glob or delegate. Say
what was refused and why it matters, ask the owner, and record the exact limits of any permission
the owner gives. The same applies to a permission system that refused a quoted approval
(`git-and-sessions.md`).

**What it leads to.** The owner remains the only source of exceptions. **How to verify.** The plan
or the memory lists the permission and its limits with a date.

## Secrets in briefs and logs

**Why.** A reviewer with no instruction to avoid it read an encryption key and decrypted prompts;
an executor printed a password to its own log although the brief forbade reading env files.
A build command given to the owner placeholder-free and complete, because a placeholder inside a
code block ran literally on the server. And a key typed in one tab, used in another, was submitted
as a command and stayed on screen and in history.

**How it works.** In the brief, forbid reading environment files, decrypting, and writing outside the
worktree; provide the supported way in (a script that issues a token) and say to mask output. After
a staging run, check executors' logs for secrets. In results, report only counts and flags, never
content of users' conversations. Give the owner commands in full, with no placeholders:
`read -rs KEY && export KEY && build.sh --upload --ref <sha>`, key entered and used in the same tab;
the build script prints "key set" and never the value. A build that uses a real key is launched by
the human, not by a child session.

**How to verify.** The scripts print masked or boolean status; `grep` of the logs for a known test
secret finds nothing.

## Using `check_leaks.py`

`check_leaks.py` lives at `${CLAUDE_PLUGIN_ROOT}/scripts/check_leaks.py`. It needs Python 3.8 or later
and the standard library only. It reads a tree, the staged index, or a commit range, and reports
anything that looks like private data.

### What it detects

- Email addresses, except documentation domains (`example.com`, `example.org`, `example.net` and their
  subdomains, `.example`, `.test`, `.invalid`, `.localhost`, a no-reply address for a code host and a
  vendor's no-reply address).
- IPv4 addresses, except loopback, the unspecified and broadcast addresses, and the three
  documentation ranges.
- Credentials by shape: API-key prefixes of common providers, cloud access keys, personal access
  tokens, chat tokens, payment-live keys, app-store-style keys, JSON web tokens.
- PEM private key headers.
- Your own **denylist**: project-specific words and patterns (product names, domains, hostnames,
  people, ids, a Cyrillic range when text must be English, and so on).

### Modes

| Command | Scans | Use |
|---|---|---|
| `check_leaks.py` or `--tree` | every file the version-control tool lists (tracked and untracked, ignoring ignored), or a directory walk outside a repository | baseline, release gate, public-repo check |
| `check_leaks.py --staged` | added lines of the staged index | commit hook |
| `check_leaks.py <base>..<head>` | lines added by the range and by each commit in it | before sending code anywhere |

Only one mode per run. Other options:
- `--root DIR`: repository or directory (default current).
- `--denylist FILE`: use this denylist. Default: the `LEAK_DENYLIST` environment variable, otherwise
  `~/.config/claude-teamlead/denylist.txt`.
- `--no-denylist`: run the generic checks only. Without it, a missing denylist is an error: the guard
  fails closed rather than silently doing less.
- `--quiet`: print only findings and the summary.
- `--max-file-bytes N`: size cap per file. The default is 50 MB; the environment variable
  `LEAK_MAX_FILE_BYTES` sets it too. See "Binary files and the size cap" below.

### Binary files and the size cap

Binary files are scanned, not skipped: a database dump or a UTF-16 export is how personal data
usually leaves.
- **Tree mode** scans the bytes of every file. A file that contains a NUL byte is read as UTF-8 text
  (every ASCII byte stays intact, so emails, addresses and keys inside a database or an archive still
  match) and also as UTF-16 (little-endian at both byte offsets; big-endian too when the file has a
  byte-order mark or alternating NULs).
- **`--staged` and range modes** read added lines from git's diff. When git calls a changed file
  binary, it prints no lines, so the guard scans the whole post-image of that file instead: the
  staged version for `--staged`, and each commit's version for every commit in a range. A file added
  and replaced inside the range is still found. An added line of a text patch that holds a NUL byte
  (for example UTF-16 content inside a file git diffs as text) gets the same binary views and is
  reported as `path:(binary)`.
- **A file over the size cap is never read.** It is reported as NOT SCANNED and the run exits 1.
  The cap is `--max-file-bytes` or `LEAK_MAX_FILE_BYTES`, 50 MB by default. In tree mode it applies
  to every file. In `--staged` and range modes it applies to binary blobs only: the added lines of a
  text patch are scanned whatever the file's size (git itself treats a file over
  `core.bigFileThreshold`, 512 MB by default, as binary). A file that cannot be read is reported the
  same way. To accept one on purpose, add its path and the rule id `unscanned` to `.leakignore`:
  `assets/big.db unscanned`. The entry is a glob: `*.db unscanned` accepts every matching file, and
  `<glob> *` accepts NOT SCANNED too.
- **Cost.** Scanning a large binary takes time and memory, roughly 20 seconds and 0.8 GB per 50 MB
  on a laptop. Lowering the cap trades coverage for speed.
- **Limits.**
  - Non-ASCII denylist words stored in a legacy 8-bit encoding (neither UTF-8 nor UTF-16) are not
    detected. ASCII patterns are found in any encoding.
  - Content added only in a merge commit and removed later in the same range is not scanned: per
    commit, only non-merge commits are scanned (the range as a whole still is).
  - Symlinks are skipped in tree mode.
- **Stray matches.** Random binary data, such as images and fonts, can produce email-like strings
  by chance, about four per 50 MB of random bytes. Accept them per file with
  `.leakignore <glob> <rule-id>`. Never switch binaries off to make the noise go away.

### Denylist format

One pattern per line; blank lines and lines beginning with `#` are comments.
- A plain line is matched as a literal, case-insensitively.
- `re:<regex>` is a regular expression, case-insensitive.
- `@<rule-id> <pattern>` tags the finding with your own id. Combine with `re:` after the id:
  `@brand re:acme(corp)?`. The id is how you refer to the rule in `.leakignore`.
- A pattern that can match the empty string is a configuration error. An invalid regex is a
  configuration error naming the line number, not echoing the pattern.

Keep the denylist **outside the repository** (it lists exactly what you do not want published) and
back it up privately. A public repository must never contain its own denylist.

### `.leakignore`

A file in the scanned root. Each non-comment line: `<glob> <rule-id>[,<rule-id>...]` or `<glob> *`.
The glob matches the path relative to the root (shell-style, with `fnmatch`). Use it for deliberate
exceptions, such as a localisation file that must contain non-Latin text (`README_xx.md cyrillic`).
Keep exceptions narrow and named by rule; a blanket `*` hides everything in those files. The rule ids
are `email`, `ipv4`, `secret`, `private-key`, every id you gave a denylist rule, and `unscanned`, which
accepts the files its glob matches that are over the size cap or unreadable.

### Output and exit codes

Findings print as `path:line: [rule-id] <first characters>…(len N)`: at most two characters, and never more than half of the match. A finding in a binary file prints as `path:(binary): [rule-id] <masked>`, because a line number means nothing there. A file that was not scanned prints as `path: [unscanned] NOT SCANNED (<reason>)`. The match is **never printed
in full**, so the guard's own output does not spread what it found, and a log of the run is safe to
paste into a plan. Do not paste the full line the finding is on.

| Exit | Meaning |
|---|---|
| 0 | clean |
| 1 | findings, or a file that was NOT SCANNED |
| 2 | configuration or usage error: bad range, missing denylist, invalid pattern, unreadable root, git unavailable |

Anything other than 0 stops a gate. Exit 2 is never "clean".

### How to verify the guard itself

1. In a scratch repository, stage a line containing an email on a non-documentation domain; run
   `--staged`; expect exit 1 and a masked finding.
2. Run with a nonexistent denylist path; expect exit 2.
3. Add the file and rule id to `.leakignore`; expect exit 0.
4. Commit the line, then commit its removal, and run `<base>..<head>` over both commits; expect
   exit 1 (the history still carries it). A later range that starts after the removal exits 0.
5. Commit a small binary file that contains an email on a non-documentation domain, then one that is
   UTF-16 encoded; run `<base>..<head>`; expect exit 1 and `path:(binary)` findings.
6. In tree mode, run with `--max-file-bytes 10` over a larger file; expect exit 1 and NOT SCANNED.
   Add `<path> unscanned` to `.leakignore`; expect exit 0. (In `--staged` and range modes the cap
   applies to binary blobs only.)
