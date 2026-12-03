#!/bin/bash
# PreToolUse hook (matcher: Bash): a speed bump in front of release commands.
#
# THIS IS NOT A SECURITY BOUNDARY. It stops an agent from running a guarded
# release command by accident or by inertia. An agent that wants to get past
# it can forge the approval file or run the script another way. The real gate
# lives inside the release script itself (clean tree, tests in a snapshot,
# live check, automatic rollback).
#
# Config: <project>/.claude/teamlead.json
#   "releaseGate": {
#     "enabled": true,                        (optional, default true)
#     "commands": ["scripts/deploy.sh"],      (substring match on the command)
#     "approvalFile": ".claude/release-approval.json",
#     "maxAgeMinutes": 60                     (a positive number; anything else,
#                                              NaN, Infinity or too large, means 60)
#   }
# A guarded command is allowed only if the approval file says verdict "GO",
# is fresh (created_at within maxAgeMinutes) and its sha equals `git rev-parse
# HEAD` of the repository the command runs in: the session's working directory,
# moved by any `cd DIR` earlier on the same command line, then by a directory
# written in front of the guarded pattern (`bash /srv/app/scripts/deploy.sh`
# is checked against /srv/app). So an approval for the project's HEAD does not
# cover `cd /srv/app && bash scripts/deploy.sh` in another checkout. Config and
# approval file are always read from the project directory. Not followed:
# commands run on another machine (ssh) or through a wrapper script.
# The deploy-validator agent writes the approval file, and only on GO.
#
# Rollback is the emergency path and is never gated. Two rules, either one
# ignores a hit of a guarded pattern:
#  1. Word rule: the shell word that holds the hit also contains "rollback"
#     (case-insensitive). `bash scripts/deploy-rollback.sh` passes with the
#     pattern "deploy".
#  2. Segment rule: the segment that holds the hit runs a rollback script, that
#     is it has a word whose basename contains "rollback" and ends in `.sh`,
#     or is exactly `rollback` (as the first word or as a path, so `./rollback`
#     counts, `--note rollback` does not). In python a `#` comment is ignored. So `bash scripts/rollback.sh
#     --deploy-previous` and `sudo bash /srv/app/scripts/rollback.sh` pass even
#     with the pattern "deploy", a broken config or no python3.
# Words are cut at whitespace and at ; & | ( ) < > and a backtick. Segments are
# cut at ; & | ( ) and newlines (which covers && and ||). A command that matches
# no pattern is allowed. The mere word elsewhere does not exempt anything:
# `bash scripts/deploy.sh 2>&1 | tee after-rollback.log`, `... --note
# rollback-tested`, `... --note rollback.txt`, `echo rollback; bash
# scripts/deploy.sh`, a trailing `# rollback` comment, and a deploy in another
# segment (`bash scripts/rollback.sh && bash scripts/deploy.sh`,
# `bash scripts/deploy.sh; bash scripts/rollback.sh`) are still gated.
# The same two rules run in bash when python3 is missing (see below).
#
# KNOWN WAYS AROUND (this is a speed bump, not a boundary): indirection through
# variables (`X=scripts/dep; bash ${X}loy.sh`), globs (`scripts/dep*.sh`),
# a copy or symlink under another name, another interpreter or an eval of a
# built string, a wrapper script, a command run on another machine, and a deploy
# in the same segment as a rollback script word (`bash scripts/rollback.sh
# scripts/deploy.sh` passes).
#
# Exit codes: 0 allow, 2 block (stderr is shown to the model).
# No <project>/.claude/teamlead.json: exits 0 in bash, without starting python3.
# Config present but python3 not runnable: blocks only commands containing
# "deploy" in a word without "rollback", and says python3 is required; all
# others pass. Malformed stdin allows. A malformed config (not JSON, or
# "commands" that is neither a list nor a string) blocks only commands that
# contain "deploy" by the same word rule. Any unexpected error in the python part
# after a guarded command matched blocks it (exit 2, the error named), never
# exit 1, which Claude Code would treat as a non-blocking error.
set -u

input=""
if [ ! -t 0 ]; then input=$(cat 2>/dev/null || true); fi

# Fast path, in bash, before python3 starts (this hook runs on every Bash tool
# call): no <project>/.claude/teamlead.json means nothing is guarded. The project
# is CLAUDE_PROJECT_DIR, else the "cwd" of the input, else the current directory.
proj_dir=${CLAUDE_PROJECT_DIR:-}
fast_ok=1
if [ -z "$proj_dir" ]; then
    proj_dir=$(printf '%s' "$input" | sed -n 's/.*"cwd"[[:space:]]*:[[:space:]]*"\([^"\\]*\)".*/\1/p' | head -1)
    if [ -z "$proj_dir" ]; then
        # a "cwd" we cannot read without a JSON parser (escapes): leave it to python3
        case "$input" in *'"cwd"'*) fast_ok=0 ;; esac
        proj_dir=$PWD
    fi
fi
if [ "$fast_ok" = 1 ] && [ ! -f "$proj_dir/.claude/teamlead.json" ]; then exit 0; fi

# A config exists but python3 does not run: the gate cannot judge, so it blocks
# commands that contain "deploy" and lets everything else through. Same two
# rules as the python part, on the "command" string cut out of the JSON by sed
# (still JSON-escaped; the description, cwd and transcript path are not judged:
# "Roll back the failed deploy" in a description must not block a rollback). If
# no command string can be cut out, the whole input is judged. Cut it into
# segments at ; & | ( ) and an escaped newline, drop the segments that run a
# rollback script, cut the rest into words at whitespace, ; & | ( ) < > a
# backtick, a backslash and a double quote, drop the words that contain
# "rollback", look for "deploy" in what is left. (Here a `# comment` is not cut
# off, and a bare `rollback` counts only at the start of a segment or after / or
# a quote.)
if ! python3 -c 'import sys' >/dev/null 2>&1; then
    rb_script='(^|[[:space:]"\\/])[^[:space:]"\\/]*rollback[^[:space:]"\\/]*\.sh([[:space:]"\\]|$)|(^[[:space:]]*|[/"\\])rollback([[:space:]"\\]|$)'
    judged=$(printf '%s\n' "$input" | sed -nE 's/.*"command"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)".*/\1/p' | head -1)
    [ -n "$judged" ] || judged=$input
    if printf '%s' "$judged" | tr '[:upper:]' '[:lower:]' | tr "'" '"' | sed 's/\\n/;/g' | tr ';&|()' '\n' \
        | grep -Ev "$rb_script" | tr ' \t;&|()<>`\\"' '\n' | grep -v rollback | grep -q deploy; then
        echo "release-gate: python3 is required for the release gate (it is configured in $proj_dir/.claude/teamlead.json) but python3 is not available. Install python3, or disable the gate with \"enabled\": false, before running a deploy command." >&2
        exit 2
    fi
    exit 0
fi

TL_INPUT="$input" TL_PROJECT_ENV="${CLAUDE_PROJECT_DIR:-}" python3 - <<'PYEOF'
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone

def allow():
    sys.exit(0)

def block(msg):
    sys.stderr.write(msg.rstrip() + "\n")
    sys.exit(2)

try:
    data = json.loads(os.environ.get("TL_INPUT", ""))
    command = data["tool_input"]["command"]
    if not isinstance(command, str):
        allow()
except Exception:
    allow()

cwd = data.get("cwd") if isinstance(data.get("cwd"), str) else ""
proj = os.environ.get("TL_PROJECT_ENV") or cwd or os.getcwd()

def is_sep(ch):
    return ch.isspace() or ch in ";&|()<>`"

def runs_rollback_script(segment):
    words = segment.split()
    for n, w in enumerate(words):
        if w.startswith("#"):
            break  # a comment runs to the end of the line
        w = w.strip("\"'")
        base = w.rsplit("/", 1)[-1].lower()
        if "rollback" in base and base.endswith(".sh"):
            return True
        if base == "rollback" and (n == 0 or "/" in w):  # `rollback`, `./rollback`; not `# rollback`, `--note rollback`
            return True
    return False

def live_hits(pattern, command=command):
    """Start offsets of `pattern` in the command, except hits whose shell word
    (the hit widened to the next separators) contains "rollback", and hits in a
    segment that runs a rollback script."""
    out, start = [], 0
    while pattern:
        i = command.find(pattern, start)
        if i < 0:
            break
        a, b = i, i + len(pattern)
        while a > 0 and not is_sep(command[a - 1]):
            a -= 1
        while b < len(command) and not is_sep(command[b]):
            b += 1
        if "rollback" not in command[a:b].lower():
            c, d = i, i + len(pattern)
            while c > 0 and command[c - 1] not in ";&|()\n":
                c -= 1
            while d < len(command) and command[d] not in ";&|()\n":
                d += 1
            if not runs_rollback_script(command[c:d]):
                out.append(i)
        start = i + 1
    return out

cfg_path = os.path.join(proj, ".claude", "teamlead.json")
if not os.path.isfile(cfg_path):
    allow()

try:
    with open(cfg_path) as f:
        cfg = json.load(f)
    if not isinstance(cfg, dict):
        raise ValueError("top level is not an object")
except Exception as e:
    if live_hits("deploy", command.lower()):
        block("release-gate: %s is not valid JSON (%s). Fix the config before running a deploy command." % (cfg_path, e))
    allow()

gate = cfg.get("releaseGate")
if not isinstance(gate, dict) or gate.get("enabled") is False:
    allow()

cmds = gate.get("commands", [])
if isinstance(cmds, str):
    cmds = [cmds]  # a bare string is one pattern, not a list of its characters
if not isinstance(cmds, list):
    if live_hits("deploy", command.lower()):
        block("release-gate: releaseGate.commands in %s must be a list of strings. Fix the config before running a deploy command." % cfg_path)
    allow()
patterns = [p for p in cmds if isinstance(p, str) and p]
hits = [i for p in patterns for i in live_hits(p)]
if not hits:
    allow()
at = min(hits)

# From here a guarded command matched. An uncaught exception would exit 1, which
# Claude Code treats as a non-blocking error: the command would run unchecked.
def blocked_on_error(kind, value, tb):
    sys.stderr.write("release-gate: blocked a guarded release command: the gate failed with %s: %s. "
                     "Fix the gate or its config before running it.\n" % (kind.__name__, value))
    sys.stderr.flush()
    os._exit(2)
sys.excepthook = blocked_on_error

# The repository the guarded command runs in (see the header).
CD_RE = re.compile(r"(?:^|[;&|(\n])\s*(?:builtin\s+)?(?:cd|pushd)\s+(?:-[LPe@]+\s+)*"
                   r"(\"[^\"]*\"|'[^']*'|[^\s;&|)]+)")

def move(d, arg):
    if len(arg) >= 2 and arg[0] == arg[-1] and arg[0] in "\"'":
        arg = arg[1:-1]
    arg = os.path.expanduser(arg)
    if not arg or arg == "-":
        return d
    return os.path.normpath(os.path.join(d, arg))

def token_before(s):
    tok, q = "", None
    for ch in s:
        if q:
            if ch == q:
                q = None
            else:
                tok += ch
        elif ch in "\"'":
            q = ch
        elif ch.isspace() or ch in ";&|()<>":
            tok = ""
        else:
            tok += ch
    return tok

run_dir = cwd if cwd and os.path.isdir(cwd) else proj
for m in CD_RE.finditer(command[:at]):
    run_dir = move(run_dir, m.group(1))
prefix = os.path.dirname(token_before(command[:at]))
if prefix:
    run_dir = move(run_dir, prefix)

approval_rel = gate.get("approvalFile") or ".claude/release-approval.json"
if not isinstance(approval_rel, str):
    block("release-gate: releaseGate.approvalFile in %s must be a string. Fix the config before running a guarded command." % cfg_path)
approval_path = approval_rel if os.path.isabs(approval_rel) else os.path.join(proj, approval_rel)
def max_age_minutes(value, default=60.0):
    """A positive finite number of minutes (a number or a numeric string) that
    timedelta can hold; anything else (a bool, NaN, Infinity, 1e300, 0, a negative
    number, another type) falls back to the default."""
    if isinstance(value, bool):
        return default
    try:
        value = float(value)
        timedelta(minutes=value)
    except (TypeError, ValueError, OverflowError):
        return default
    return value if value > 0 else default

max_age = max_age_minutes(gate.get("maxAgeMinutes", 60))

how = ("Run the deploy-validator agent on the exact candidate SHA and the target environment. "
       "It writes %s only on GO. Do not create or edit that file yourself: a forged approval defeats the check." % approval_rel)

def refuse(reason):
    block("release-gate: blocked a guarded release command. %s\n%s" % (reason, how))

if not os.path.isfile(approval_path):
    refuse("No approval file at %s." % approval_rel)
try:
    with open(approval_path) as f:
        appr = json.load(f)
    if not isinstance(appr, dict):
        raise ValueError("not an object")
except Exception:
    refuse("The approval file %s is unreadable or not valid JSON." % approval_rel)

if appr.get("verdict") != "GO":
    refuse("The approval verdict is %r, not GO." % (appr.get("verdict"),))

def parse_ts(s):
    if not isinstance(s, str):
        return None
    s = s.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+0000"
    elif len(s) > 6 and s[-3] == ":" and s[-6] in "+-":
        s = s[:-3] + s[-2:]
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S.%f%z"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            pass
    return None

created = parse_ts(appr.get("created_at"))
if created is None:
    refuse("The approval has no valid created_at timestamp (ISO 8601, UTC).")
age = datetime.now(timezone.utc) - created
if age > timedelta(minutes=max_age) or age < timedelta(minutes=-5):
    refuse("The approval is stale or dated in the future (created_at %s, limit %g minutes)." % (appr.get("created_at"), max_age))

try:
    head = subprocess.check_output(["git", "-C", run_dir, "rev-parse", "HEAD"],
                                   stderr=subprocess.DEVNULL).decode().strip()
except Exception:
    refuse("Cannot read HEAD of %s (where the command runs) to compare with the approved SHA." % run_dir)
if appr.get("sha") != head:
    refuse("The approval is for a different commit (approved %s, HEAD of %s is %s)." % (appr.get("sha"), run_dir, head))

allow()
PYEOF
exit $?
