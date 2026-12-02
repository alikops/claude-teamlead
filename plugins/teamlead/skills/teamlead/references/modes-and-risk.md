# Modes and risk

Full process for a CSS tweak is waste. No process for a payment change is a
risk. The mode scales effort to the cost of being wrong, and risk triggers
(not the size of the diff) decide the mode.

Back to the loop: [../SKILL.md](../SKILL.md). What each phase of a mode
produces: [task-cycle.md](task-cycle.md). How the review mode works:
[review-cycle.md](review-cycle.md).

### Risk triggers

**Why.** Size does not predict cost. One changed line in a payment signature
check is more dangerous than a page of copy. Judging by "how much code" or by
feel put the heavy process on the wrong changes.

**How it works.** A fixed list. Any single item raises the mode, whatever the
size of the edit.

| Trigger | Examples |
|---|---|
| Money and access | Payments, billing, subscriptions, vouchers, promo codes, entitlement or permission checks |
| People's data | Personal data, deletion, legal obligations, anything crossing a data boundary |
| Identity and secrets | Sign-in, sessions, tokens, secrets, CORS, CSP |
| Schema and contracts | Database schema, migrations, any contract "written in one place, read in another" (a key the server stores and the client sends) |
| Time and concurrency | Async jobs, locks, idempotency, retries, timers, reconciliation |
| Delivery | Deploy, rollback, backups, git hooks, CI, production infrastructure |
| Hidden maths | Domain calculations where a wrong answer looks plausible (dates and time zones, tax, currency) |
| Irreversible outward effects | Emails to people, broadcasts, publications, calls to external services |

Extend the list for your domain (for example the name of a payment provider's
signature step) and keep it in the project's instructions file as project
facts; the generic list stays here.

**What it leads to.** The mode follows risk, not mood. Cost: a "small" change
sometimes drags in a reviewer. That is intended.

**How to verify.** The first line of the answer names the mode and, when a
trigger raised it, the trigger. Grep recent answers: does each risky task show
a trigger?

### The three modes

**Why.** One process for everything is either too heavy or too light.

**How it works.**

| Mode | When | How |
|---|---|---|
| **Solo** | No trigger, and the change is text, styling, docs, config, or local behaviour in 1-2 files (a screen bug, navigation, form validation, a utility); or the task is "look and tell me" | An executor writes (a few lines you do yourself). You accept with a live signal from [verification.md](verification.md). No reviewer. |
| **Solo + reviewer** | A trigger is present, but the change is narrow: 1-2 files and the whole data path is visible | An executor writes; you accept; ONE context-free reviewer gets the diff and a hazard list you wrote for this change. A new round only if the reviewer found a blocker. |
| **Team** | A trigger AND wider than 2 files or across layers (request, payment, calculation, delivery); a new medium or large feature; architecture | Plan, briefs, executors in parallel, review cycle, live signal. Plan artefacts go into a plans directory. |

Phases per mode (what you write down and where) are in
[task-cycle.md](task-cycle.md).

**What it leads to.** Overhead is proportional to risk. One competing
methodology made a seven-phase cycle mandatory for every task, costing 15-25
minutes of overhead on a trivial change; modes by trigger avoid that. The cost
is that the choice is a judgement call, which is why it is stated aloud on the
first line.

**How to verify.** Artefacts match the mode: in Team mode a plan exists and a
reviewer ran; in Solo neither does. A Solo task with a reviewer-sized change is
a mis-sized mode.

### First line: mode and verification

**Why.** If the check is chosen after the work, it drifts toward whatever the
result already satisfies.

**How it works.** The first line of the answer to a task states the mode and
how it will be verified. Examples:

> Mode: Solo. Verification: screenshot at 390 px width and desktop.
>
> Mode: Solo + reviewer (trigger: schema). Verification: migration on a copy of data, then one context-free review.

A hook can remind the session of this rule on every prompt; see
[memory-and-docs.md](memory-and-docs.md). Without hooks, the rule still holds,
it just rests on you.

**What it leads to.** The verification plan is fixed before work starts, and the
owner can see and object to it. Cost: one line.

**How to verify.** Read the first lines of the session's answers. Each starts
with a mode and a verification.

### Escalation out loud, and the mode only goes up

**Why.** A change started as "small" and then pulled in the server, the schema
or money, but the mode stayed low and nobody reviewed it. In the lessons log,
"small" was often judged before the code was read.

**How it works.**

1. Judge the size after reading the touched path, not before.
2. The mode can be raised. It is never lowered mid-task.
3. When a Solo task grows (a text change turns out to need a server change; a screen bug turns out to need a schema change), stop and name the new mode in one line, then continue in it:
   > Escalating to Solo + reviewer: the fix touches the sign-in token path.
4. A copy or legal document that promises something the code does not do is also an escalation: stop and tell the owner.
5. A self-check that runs longer than about ten minutes is a signal that the mode was set too low.

**What it leads to.** No quiet creep. The occasional extra reviewer is the
price.

**How to verify.** If the scope grew during the task, the transcript contains
the line that says so.

### Mode-sizing examples

| Change | Mode | Why |
|---|---|---|
| Rename a button label in one screen | Solo | Text, no trigger |
| Fix a back-button that goes to the wrong tab | Solo | Local behaviour, 1-2 files |
| Add a field to a form that is stored in the user table | Solo + reviewer, maybe Team | Schema and personal data trigger; widen if client, server and migration all change |
| Change how a discount code is applied at checkout | Team if it crosses client and server | Money trigger across layers |
| "Why is this page slow?" | Solo | Look and tell |
| Change a cron schedule on production | Solo + reviewer | Delivery trigger, one file |
| Change a retry loop on a payment webhook | Team | Money + concurrency + idempotency |

### What the mode does not change

- The acceptance contract is written for any non-trivial task in any mode; in Solo it may live in one line of the answer ([task-cycle.md](task-cycle.md)).
- Accepting by running ([roles-and-delegation.md](roles-and-delegation.md)) is the same in every mode.
- Honest reporting of primary versus secondary signals is the same in every mode ([verification.md](verification.md)).
- Irreversible steps still rest on command output produced now, and releases follow [release.md](release.md).
