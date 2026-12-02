#!/usr/bin/env python3
"""check_leaks: stop private data from entering a public repo or crossing a data boundary.

Scans a tree, the staged index, or a commit range (lines added by the range as a
whole and by each non-merge commit in it) for emails, IPv4 addresses,
credentials, private keys and a private denylist of project-specific words.
Python 3.8+, standard library only, Unicode-correct (no grep: BSD grep
mis-handles word boundaries on non-Latin text).

Output never contains a full match: only the first two characters (at most half
of the match), an ellipsis and the match length, so the guard's own output does
not spread what it found.

Exit codes: 0 clean, 1 findings, 2 configuration or usage error.
"""
import argparse
import codecs
import fnmatch
import ipaddress
import os
import re
import subprocess
import sys

MAX_FILE_BYTES = 2 * 1024 * 1024
BINARY_SNIFF_BYTES = 8192
SKIP_DIRS = {".git", "node_modules", "dist", "__pycache__"}
DEFAULT_DENYLIST = "~/.config/claude-teamlead/denylist.txt"

# ---------------------------------------------------------------- built-in rules

# The local part is bounded (64 is the protocol limit): an unbounded `+` made the
# scan quadratic on long lines such as minified bundles and source maps.
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]{1,64}@(?:[A-Za-z0-9\-]+\.)+[A-Za-z]{2,}")
IPV4_RE = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?!\w|\.\d)")

_B = r"(?<![A-Za-z0-9])"
SECRET_RES = [
    re.compile(_B + r"sk-ant-[A-Za-z0-9_\-]{8,}"),
    re.compile(_B + r"sk-[A-Za-z0-9]{20,}"),
    re.compile(_B + r"sk-(?:proj|svcacct|admin)-[A-Za-z0-9_\-]{20,}"),
    re.compile(_B + r"gh[pousr]_[A-Za-z0-9]{30,}"),
    re.compile(_B + r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(_B + r"(?:AKIA|ASIA)[0-9A-Z]{16}"),
    re.compile(_B + r"xox[baprs]-[A-Za-z0-9\-]{10,}"),
    re.compile(_B + r"AIza[0-9A-Za-z_\-]{35}"),
    re.compile(_B + r"[sr]k_live_[A-Za-z0-9]{8,}"),
    re.compile(_B + r"(?:appl|goog)_[A-Za-z0-9]{20,}"),
    re.compile(_B + r"eyJ[A-Za-z0-9_\-]{5,}\.[A-Za-z0-9_\-]{5,}\.[A-Za-z0-9_\-]*"),
]
PRIVATE_KEY_RE = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----")

ALLOWED_EMAIL_DOMAINS = {"example.com", "example.org", "example.net",
                         "users.noreply.github.com"}
ALLOWED_EMAIL_SUFFIXES = (".example", ".test", ".invalid", ".localhost")
ALLOWED_EMAIL_EXACT = {"noreply@anthropic.com"}

ALLOWED_IP_NETS = [ipaddress.ip_network(n) for n in (
    "127.0.0.0/8", "0.0.0.0/32", "255.255.255.255/32",
    "192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24")]


def email_is_allowed(addr):
    addr = addr.lower()
    if addr in ALLOWED_EMAIL_EXACT:
        return True
    domain = addr.rsplit("@", 1)[1]
    if domain in ALLOWED_EMAIL_DOMAINS or domain.endswith(ALLOWED_EMAIL_SUFFIXES):
        return True
    return any(domain.endswith("." + d) for d in ("example.com", "example.org", "example.net"))


def ip_is_flagged(text):
    parts = text.split(".")
    if any(int(p) > 255 for p in parts):
        return False  # not a valid dotted quad
    ip = ipaddress.ip_address(".".join(str(int(p)) for p in parts))
    return not any(ip in net for net in ALLOWED_IP_NETS)


def builtin_findings(line):
    """Yield (rule_id, matched_text) for every built-in rule hit on one line."""
    for m in EMAIL_RE.finditer(line):
        if not email_is_allowed(m.group(0)):
            yield "email", m.group(0)
    for m in IPV4_RE.finditer(line):
        if ip_is_flagged(m.group(0)):
            yield "ipv4", m.group(0)
    for rx in SECRET_RES:
        for m in rx.finditer(line):
            yield "secret", m.group(0)
    for m in PRIVATE_KEY_RE.finditer(line):
        yield "private-key", m.group(0)


def mask(text):
    # At most half of the match: a 2-character denylist hit must not print in full.
    return "%s…(len %d)" % (text[:min(2, len(text) // 2)], len(text))


# ---------------------------------------------------------------- configuration

class ConfigError(Exception):
    pass


def load_denylist(path):
    """Return a list of (rule_id, compiled_regex). Never echoes a pattern."""
    try:
        with open(path, "rb") as fh:
            raw = fh.read().decode("utf-8", errors="replace")
    except OSError:
        raise ConfigError("denylist not readable")
    rules = []
    for num, line in enumerate(raw.split("\n"), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        rule_id = "deny"
        if line.startswith("@"):
            head, _, rest = line.partition(" ")
            if len(head) > 1 and rest.strip():
                rule_id = head[1:]
                line = rest.strip()
        try:
            if line.startswith("re:"):
                rx = re.compile(line[3:], re.IGNORECASE)
            else:
                rx = re.compile(re.escape(line), re.IGNORECASE)
        except re.error:
            raise ConfigError("denylist line %d: invalid regex" % num)
        if rx.search(""):
            raise ConfigError("denylist line %d: pattern matches the empty string" % num)
        rules.append((rule_id, rx))
    return rules


def load_leakignore(root):
    """Return a list of (glob, set_of_rule_ids or None for all)."""
    path = os.path.join(root, ".leakignore")
    if not os.path.isfile(path):
        return []
    out = []
    with open(path, "rb") as fh:
        raw = fh.read().decode("utf-8", errors="replace")
    for num, line in enumerate(raw.split("\n"), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) != 2:
            raise ConfigError(".leakignore line %d: expected '<glob> <rule-id>[,<rule-id>...]' or '<glob> *'" % num)
        glob, ids = parts
        out.append((glob, None if ids == "*" else {i for i in ids.split(",") if i}))
    return out


def is_ignored(ignores, path, rule_id):
    for glob, ids in ignores:
        if fnmatch.fnmatchcase(path, glob) and (ids is None or rule_id in ids):
            return True
    return False


# ---------------------------------------------------------------- sources

def run_git(root, args):
    try:
        res = subprocess.run(["git", "-c", "core.quotepath=off"] + args, cwd=root,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except OSError:
        raise ConfigError("git not available")
    if res.returncode != 0:
        raise ConfigError("git failed: %s" % res.stderr.decode("utf-8", "replace").strip().split("\n")[0])
    return res.stdout


def is_git_repo(root):
    try:
        res = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=root,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except OSError:
        return False
    return res.returncode == 0 and res.stdout.strip() == b"true"


def list_tree_files(root):
    if is_git_repo(root):
        out = run_git(root, ["ls-files", "-co", "--exclude-standard", "-z"])
        return sorted({p.decode("utf-8", "replace") for p in out.split(b"\0") if p})
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            rel = os.path.relpath(os.path.join(dirpath, fn), root)
            files.append(rel.replace(os.sep, "/"))
    return sorted(files)


def tree_lines(root):
    """Yield (path, lineno, line); stats in the returned dict-like holder."""
    stats = {"files": 0, "skipped": 0}

    def gen():
        for rel in list_tree_files(root):
            full = os.path.join(root, rel)
            if not os.path.isfile(full) or os.path.islink(full):
                continue
            try:
                if os.path.getsize(full) > MAX_FILE_BYTES:
                    stats["skipped"] += 1
                    continue
                with open(full, "rb") as fh:
                    data = fh.read()
            except OSError:
                stats["skipped"] += 1
                continue
            if b"\0" in data[:BINARY_SNIFF_BYTES]:
                stats["skipped"] += 1
                continue
            stats["files"] += 1
            for i, line in enumerate(data.decode("utf-8", "replace").split("\n"), 1):
                yield rel, i, line
    return gen(), stats


HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
# Pin every option that user or repository config could change in the output the
# parser reads: diff.noprefix / diff.mnemonicPrefix alter the "+++ b/" header (the
# scan used to see nothing at all), and a textconv driver would replace the text.
DIFF_OPTS = ["-U0", "--no-color", "--no-ext-diff", "--no-textconv", "--no-renames",
             "--relative", "--src-prefix=a/", "--dst-prefix=b/"]


def unquote_path(name):
    """git writes a path with a quote, backslash or control character as a C string."""
    if len(name) >= 2 and name[0] == '"' and name[-1] == '"':
        return codecs.escape_decode(name[1:-1].encode("utf-8"))[0].decode("utf-8", "replace")
    return name


def diff_lines(root, git_args, stats=None):
    """Yield (path, lineno, line) for ADDED lines of the -U0 patch(es) git prints."""
    if stats is None:
        stats = {"files": 0, "skipped": 0}
    seen = stats.setdefault("paths", set())
    out = run_git(root, git_args)

    def gen():
        path = None
        in_hunk = False
        lineno = 0
        for raw in out.decode("utf-8", "replace").split("\n"):
            if raw.startswith("diff --git "):
                in_hunk = False
                path = None
                continue
            if not in_hunk:
                if raw.startswith("+++ "):
                    name = unquote_path(raw[4:].split("\t")[0])
                    path = name[2:] if name.startswith("b/") else None
                elif raw.startswith("@@") and path is not None:
                    m = HUNK_RE.match(raw)
                    if m:
                        lineno = int(m.group(1))
                        in_hunk = True
                        if path not in seen:
                            seen.add(path)
                            stats["files"] += 1
                continue
            if raw.startswith("@@"):
                m = HUNK_RE.match(raw)
                if m:
                    lineno = int(m.group(1))
                continue
            if raw.startswith("+"):
                yield path, lineno, raw[1:]
                lineno += 1
    return gen(), stats


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(prog="check_leaks.py",
                                 description="Detect private data before it leaks into a public repo.")
    ap.add_argument("range", nargs="?", help="<base>..<head>: scan only lines added in this range")
    ap.add_argument("--tree", action="store_true", help="scan the whole tree (default)")
    ap.add_argument("--staged", action="store_true", help="scan added lines of the staged index")
    ap.add_argument("--denylist", metavar="FILE")
    ap.add_argument("--no-denylist", action="store_true", help="run generic checks only")
    ap.add_argument("--root", default=".", metavar="DIR")
    ap.add_argument("--quiet", action="store_true", help="print only findings and the summary")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0

    def fail(msg):
        print("check_leaks: " + msg, file=sys.stderr)
        return 2

    modes = [bool(args.tree), bool(args.staged), args.range is not None]
    if sum(modes) > 1:
        return fail("use only one of --tree, --staged, <base>..<head>")
    if args.range is not None and ".." not in args.range:
        return fail("range must look like <base>..<head>")
    if args.denylist and args.no_denylist:
        return fail("--denylist and --no-denylist are mutually exclusive")
    root = os.path.abspath(args.root)
    if not os.path.isdir(root):
        return fail("root is not a directory")

    deny = []
    deny_note = "denylist: none (generic checks only)"
    if not args.no_denylist:
        path = args.denylist or os.environ.get("LEAK_DENYLIST") or os.path.expanduser(DEFAULT_DENYLIST)
        if not os.path.isfile(path):
            return fail("denylist not found; pass --no-denylist to run generic checks only")
        try:
            deny = load_denylist(path)
        except ConfigError as e:
            return fail(str(e))
        deny_note = "denylist: %d pattern(s) loaded" % len(deny)

    suppressed = set()  # (path, rule, text) hidden by .leakignore, counted once each

    def scan(lines, ignores):
        found = []
        for path, lineno, line in lines:
            hits = list(builtin_findings(line))
            for rule_id, rx in deny:
                for m in rx.finditer(line):
                    hits.append((rule_id, m.group(0)))
            for rule_id, text in hits:
                if is_ignored(ignores, path, rule_id):
                    suppressed.add((path, lineno, rule_id, text))
                else:
                    found.append((path, lineno, rule_id, text))
        return found

    try:
        ignores = load_leakignore(root)
        if args.staged:
            mode = "staged"
            lines, stats = diff_lines(root, ["diff"] + DIFF_OPTS + ["--cached"])
            findings = scan(lines, ignores)
        elif args.range is not None:
            mode = args.range
            # The end state of the range, then every commit in it: a line added in
            # one commit and removed by a later one still travels in the history.
            lines, stats = diff_lines(root, ["diff"] + DIFF_OPTS + [args.range])
            findings = scan(lines, ignores)
            history, _ = diff_lines(root, ["log", "--no-merges", "-p", "--format="] + DIFF_OPTS
                                    + [args.range], stats)
            known = {(f[0], f[2], f[3]) for f in findings}
            for f in scan(history, ignores):
                if (f[0], f[2], f[3]) not in known:
                    known.add((f[0], f[2], f[3]))
                    findings.append(f)
        else:
            mode = "tree"
            lines, stats = tree_lines(root)
            findings = scan(lines, ignores)
    except ConfigError as e:
        return fail(str(e))

    if not args.quiet:
        print(deny_note)
    for path, lineno, rule_id, text in sorted(findings, key=lambda f: (f[0], f[1])):
        print("%s:%d: [%s] %s" % (path, lineno, rule_id, mask(text)))
    extra = ", %d skipped" % stats["skipped"] if stats["skipped"] else ""
    # A broad .leakignore must not silently disable the guard: say how much it hid.
    hidden = ", %d suppressed by .leakignore" % len(suppressed) if suppressed else ""
    if findings:
        nfiles = len({f[0] for f in findings})
        print("check_leaks: %d finding(s) in %d file(s) (%s%s)" % (len(findings), nfiles, mode, hidden))
        return 1
    print("check_leaks: clean (%s, %d files scanned%s%s)" % (mode, stats["files"], extra, hidden))
    return 0


if __name__ == "__main__":
    sys.exit(main())
