# Lessons log

One line per mistake or correction, newest at the bottom. The session-start hook shows only the last 12,
so keep the log curated: merge duplicates, mark outdated lines "outdated: see ...", never delete silently.

Format: `[YYYY-MM-DD] | what went wrong | rule for next time`
Optional tag at the end of the rule: `| cause:<tag>` (for example `cause:assumed-env`, `cause:no-evidence`).

[2000-01-01] | Example only: reported a fix as done after the unit tests passed, but the screen still showed the old text | Check the primary signal (what the user sees) before saying done | cause:secondary-only
