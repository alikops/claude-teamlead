# Memory and documents

A session starts empty. What carries knowledge from one session to the next is
a small set of files, fed back in by hooks: the primer, the lessons log, the
task file, project memory, and plan files. This file says what each holds, how
big it may be, and how to keep it true.

Back to the loop: [../SKILL.md](../SKILL.md). The task file's format:
[task-cycle.md](task-cycle.md). The lessons log's content (patterns from real
incidents): [lessons.md](lessons.md). Owner decisions and how they are applied:
[decisions.md](decisions.md).

### One rule, one place

**Why.** Copies drift. In one project the same rules existed in a global file
and a project file, and several sessions rewrote the same rule in different
words; the files disagreed and a new reader could not tell which won.

**How it works.** Each rule lives in exactly one file. Everywhere else, link to
it. In this plugin the references own the method. The project's instruction file
holds only project facts (commands, paths, environments, domain-specific risk
triggers) and links to the references for the method. When you find a duplicate,
keep the more specific copy as the owner and replace the other with a link.

**What it leads to.** No contradictions. Cost: following links.

**How to verify.** Grep a distinctive phrase of a rule across the repository and
the memory directory; it appears once, and the other hits are links.

### The primer

**Why.** A new session should continue without a retelling. But a primer that
only grows stops working. A session-start hook prints only what fits: since
Claude Code 2.1.89, hook output over 10,000 characters is saved to a file, and
the session gets the file path and a 2,000-character preview, and the model is
not asked to read the file (source: <https://code.claude.com/docs/en/hooks>).
Lesson: one machine's primer grew past 1,100 lines while its start hook printed
only the first 1,600 characters, so sessions started from a random and partly
stale slice of it. An earlier primer on another machine grew past 100 KB and
flooded every session's context.

**How it works.** The primer is an **index**, **under 100 lines**: one line per
topic with a link to its plan. Details live in the plan, not in the primer.
Closed topics move verbatim to an archive file such as
`~/.claude/primer-archive-YYYY-MM-DD.md`; nothing is deleted. Each line looks
like `- [date] topic: status; next step → plans/<file>.md`, under the sections
"Production now" (facts from commands, with UTC), "In progress", "Waiting for
the owner", "Blockers" and "Loose ends"; the template is
[../templates/primer.md](../../../templates/primer.md). Update it after each
task. Keep it per machine if machines differ. Mark stale entries "outdated: see
...".

The session-start hook prints it with defaults of 100 lines and 6,000
characters for the primer, and about 9,000 characters for the whole output, a
safety margin below the 10,000-character limit. When the primer is longer, the
hook prints the first 100 lines and a warning. Do not rely on that: keep the
primer short yourself.

**What it leads to.** Fast, bounded starts that show the whole index. Cost:
constant small edits and an archive file to keep.

**How to verify.** `wc -l` on the primer is below 100, and every line points to
a plan. Start the hook script by hand (see the plugin README), check that the
output is under 9,000 characters (`... | wc -m`) and read what a new session
would see.

### The lessons log

**Why.** The same mistakes recurred (a build command run without its key three
times) until the rule became a recorded line.

**How it works.** After any correction by the owner or any mistake of your own,
append one line:

```text
[2026-03-14] | ran the full suite piped through grep and committed on a red run | run tests as one command, check the exit code, commit as the next command
```

Optionally add a `cause:<tag>` field (for example `haste`, `surface`,
`false_certainty`, `whack_a_mole`, `blamed_env`) so repeats can be counted. The
session-start hook prints only the last N lines (default 12), so the log must be
curated: merge duplicates, promote a repeating lesson into a rule in the right
reference, and archive the old lines. A log that is never pruned shows only its
tail; the 12 lines you see are not the log.

Write the line when it happens, not at the end of the week. Take the date from
`date -u`, not from your head.

**What it leads to.** A short feedback loop. Cost: one line per error, and
occasional curation.

**How to verify.** `tail -n 12` of the log equals what the session-start hook
prints. Search the log for the same cause twice: if it appears, the rule needs
promoting.

### Project memory

**Why.** Facts that outlive a session (owner decisions, validated recipes,
environment quirks) need a home that sessions read.

**How it works.** Memory is a directory of small files, one idea per file,
indexed by a single `MEMORY.md` with one line per entry and a link. Start-up
reads the index only, so keep index lines short and descriptive. Each entry has a
type:

| Type | Content |
|---|---|
| `feedback` | What went wrong, why, and the rule for next time |
| `decision` | An owner decision with its date, a quote and its limits |
| `reference` | A recipe or fact that stays true (how to run a stand, where something lives) |

Each entry carries knowledge status in its metadata:

```yaml
verified: command   # run by a command now or recently
# or: owner   (stated by the owner)
# or: assumed (not yet confirmed)
date: 2026-03-14
```

Status stops an assumption from looking like a fact. When an entry becomes
wrong, mark it "outdated: see <entry>" rather than deleting it silently, so the
reasoning trail remains.

**What it leads to.** Knowledge survives sessions with a visible trust level.
Cost: the index grows; one project reached about a hundred entries, all read at
every start. Consolidate periodically: merge duplicates, fix stale facts, prune
the index.

**How to verify.** Every entry has a status and a date; every file appears in
the index and every index line points to a file.

### Owner decisions in memory

**Why.** A decision made in chat vanishes with the chat.

**How it works.** Record: the quote in quotation marks, the date and "(owner,
date)", the reason, how to apply it, and the boundary (covered / not covered by
your interpretation). Then apply to all carriers
([decisions.md](decisions.md)).

**What it leads to.** The question is asked once. Cost: a short entry.

**How to verify.** A fresh session, asked the same question, finds the entry
instead of asking.

### Plan files hold the state of long work

**Why.** A task longer than a session lives in files, not in a conversation.

**How it works.** The plan file for long work records: done, next step,
blockers, and the release queue if there is one. Update it at checkpoints. For
Team mode the plan directory layout is in [task-cycle.md](task-cycle.md).

**What it leads to.** Resumable work. Cost: upkeep.

**How to verify.** A fresh session reads the plan and states the next step
correctly.

### Shared notes between sessions

**Why.** When several sessions write to one primer or journal, overwritten lines
and wrong timestamps destroy the order of events. Timestamps set "by feel" were
wrong twice; a release journal is used to reconstruct the order of a deploy and
a rollback.

**How it works.**

- Write your own block with a UTC time and your session's name.
- Never rewrite someone else's block. Mark outdated items "outdated: see ...".
- Take the time from a command in the same step as the write: `date -u +"%Y-%m-%dT%H:%MZ"`. For a server event, take the time from that server's log. If no exact time is available, write "around".
- Never estimate a timestamp.

**What it leads to.** A trustworthy timeline. Cost: one command.

**How to verify.** Each block has a name and a UTC time that matches the
command's output; a neighbour's lines are untouched in `git diff`.

### Session hooks

**Why.** Rules and contracts fade in a long session, and a new session knows
nothing. Hooks put the right text in front of the model at the right moment. One
outside methodology used an external server of "gates"; it was rejected because
it checked only artefact length, three checks returned a hard-coded pass, it
needed external API keys, and task text left the machine. Native hooks read real
files and keep data local.

**How it works.** Two hooks cover the need.

- **Session start:** prints the primer, the last N lessons, the git branch and the first 15 lines of `git status`, and the task file. It always exits 0: context is never a reason to block a session. Its output has a budget in characters, not bytes: about 9,000 in total (primer 6,000, lessons 1,500, task file 1,000, git 300), because Claude Code saves hook output over 10,000 characters to a file and shows the session only a 2,000-character preview (see "The primer" for the source). When the lessons are cut, the newest lines stay. The old byte-named variables still work as character caps but are deprecated.
- **Prompt submit:** prints the first 20 lines of the task file (capped at 3000 bytes), or, when none exists, a one-line reminder of the loop (first line is mode and verification; contract before work; judge size after reading; cause with evidence; accept by running; non-trivial work gets a task file). It always exits 0, because exit 2 would block the prompt.

The hooks, their configuration and installation are shipped with the plugin
under `${CLAUDE_PLUGIN_ROOT}/hooks/`; read the plugin README for the exact
files and how they are installed, and the `/teamlead:setup` command to
bootstrap a project. This file does not restate the scripts.

A session-start hook registered with no matcher also fires after a context compaction, so the
primer and the task file come back by themselves and no separate post-compact hook is needed.

An optional guard-rules hook, an option and not shipped: the team also ran a hook driven by a rule
file that refused or warned on a few dangerous commands (force-push, `rm -rf` on a root path,
credentials written into files, a warning on `reset --hard`, a direct edit of the production tree).
Prefer the platform's own `permissions.deny` for banning commands, and the leak guard for
credentials in files. Add a rule-file hook only for a rule those two cannot express, and keep the
rules in one file that the hook reads, so the list is reviewed like code.

An experimental hook that blocks edits until a task file exists was considered
and deliberately not installed; reminders proved enough, and a blocking hook
adds friction on trivial work.

Hooks live outside version control, so they can drift between machines: on one
machine five hooks were registered in settings but their files were missing, so
sessions started without a primer. Check that each registered command exists and
is executable (`test -x`), and sync them as part of machine setup. Keep manual
backups of hooks outside `~/.claude/backups/`: Claude Code rotates its own config
backups there, and it once removed a hook backup.

**What it leads to.** Every session starts from the same base and sees the
contract on every turn. Cost: a few tokens per prompt and per start.

**How to verify.** Run the start hook by hand and check that it prints its
sections and exits with 0:

```bash
bash "${CLAUDE_PLUGIN_ROOT}/hooks/session-context.sh" </dev/null; echo "exit=$?"
```

In a new session the primer is visible in context. With a task file present, the
prompt hook prints its first lines; without one, the single reminder line.

### Without hooks

**Why.** On claude.ai or in another agent no hook runs.

**How it works.** Keep the same files as plain text: paste the primer, the last
lessons and the task file at the beginning of each conversation, and re-paste the
acceptance contract when the conversation gets long. The owner can keep these in
a notes document.

**What it leads to.** The same continuity by hand. Cost: manual effort.

**How to verify.** The first message of a new conversation contains the pasted
primer and task file.
