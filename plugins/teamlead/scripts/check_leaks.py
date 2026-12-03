#!/usr/bin/env python3
"""check_leaks: stop private data from entering a public repo or crossing a data boundary.

Scans a tree, the staged index, or a commit range (lines added by the range as a
whole and by each non-merge commit in it) for emails, IPv4 addresses,
credentials, private keys and a private denylist of project-specific words.
Python 3.8+, standard library only, Unicode-correct (no grep: BSD grep
mis-handles word boundaries on non-Latin text).

Binary files are scanned, not skipped (a database dump or a UTF-16 export is how
personal data usually leaves). In --tree mode the file's bytes are scanned. In
--staged and range modes, when git treats a changed file as binary (it prints
"Binary files differ" and no lines), the whole post-image blob of that file is
scanned instead: the index version for --staged, each commit's version for every
commit in a range. An added line of a text patch that holds a NUL (a UTF-16 part
after git's first 8000 bytes, or a `diff` attribute) is scanned the binary way too.
A file larger than the size cap is never read whole; it is reported as NOT SCANNED
and the run exits 1. That covers every file in --tree mode and the binary blobs of
--staged and range modes; the added lines of a text patch are scanned whatever the
file's size (git itself treats a file over core.bigFileThreshold, 512 MB by
default, as binary).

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

DEFAULT_MAX_FILE_BYTES = 50 * 1024 * 1024
MAX_BYTES_ENV = "LEAK_MAX_FILE_BYTES"
# Pseudo line numbers of findings that have no real line: a binary file (content is
# scanned, position is meaningless) and a file that could not be scanned at all.
LINENO_BINARY = 0
LINENO_UNSCANNED = -1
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


def binary_texts(data):
    """Return the text views of binary content to scan.

    UTF-8 with errors="replace" keeps every ASCII byte intact, so emails, IPs and
    keys inside a database or an archive still match. UTF-16 is added: decoding the
    little-endian way at both byte alignments turns every ASCII character stored as
    an (x, NUL) or (NUL, x) pair into plain ASCII (and byte pairs that are not such
    pairs never decode to ASCII, so it adds no noise); a BOM or a clear alternating
    NUL pattern also gets the proper big-endian decoding for non-ASCII words.
    """
    views = [data.decode("utf-8", "replace")]
    if b"\0" in data:
        views.append(data.decode("utf-16-le", "replace"))
        views.append(data[1:].decode("utf-16-le", "replace"))
        half = len(data) // 2
        be_pattern = half > 0 and data[0::2].count(0) > half // 4 and data[1::2].count(0) < half // 4
        if data[:2] == b"\xfe\xff" or be_pattern:
            views.append(data.decode("utf-16-be", "replace"))
    return views


def binary_lines(path, data):
    """Yield (path, LINENO_BINARY, line) for every line of every text view."""
    for view in binary_texts(data):
        for line in view.split("\n"):
            yield path, LINENO_BINARY, line


def unscanned(path, why):
    return path, LINENO_UNSCANNED, why


def tree_lines(root, cap):
    """Yield (path, lineno, line); stats in the returned dict-like holder."""
    stats = {"files": 0}

    def gen():
        for rel in list_tree_files(root):
            full = os.path.join(root, rel)
            if not os.path.isfile(full) or os.path.islink(full):
                continue
            try:
                if os.path.getsize(full) > cap:
                    yield unscanned(rel, "larger than %d bytes" % cap)
                    continue
                with open(full, "rb") as fh:
                    data = fh.read()
            except OSError:
                yield unscanned(rel, "unreadable")
                continue
            stats["files"] += 1
            if b"\0" in data:
                yield from binary_lines(rel, data)
            else:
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
        stats = {"files": 0}
    seen = stats.setdefault("paths", set())
    out = run_git(root, git_args)

    # An added line with a NUL: git took the file for text (no NUL in its first 8000
    # bytes, or a `diff` attribute) but part of it is binary or UTF-16. Such a line
    # gets the binary views too. Decoding with "replace" keeps every b"\n", so the
    # byte lines and the text lines stay aligned.
    raw_lines = out.split(b"\n") if b"\0" in out else None

    def gen():
        path = None
        in_hunk = False
        lineno = 0
        for n, raw in enumerate(out.decode("utf-8", "replace").split("\n")):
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
                if raw_lines is not None and "\0" in raw:
                    yield from binary_lines(path, raw_lines[n][1:])
                else:
                    yield path, lineno, raw[1:]
                lineno += 1
    return gen(), stats


def binary_blobs(root, diff_cmd):
    """Return [(path, blob_oid)] of the binary files a diff-like git command changes.

    git prints "Binary files differ" for these and no lines, so the text parser
    above never sees their content. Binary is decided by git itself (numstat shows
    "-\t-"), which also honours .gitattributes. Deleted files have no post-image.
    """
    raw = run_git(root, diff_cmd + ["--raw", "-z"]).split(b"\0")
    new = {}
    i = 0
    while i < len(raw):
        if raw[i].startswith(b":") and i + 1 < len(raw):
            meta = raw[i][1:].split(b" ")
            if len(meta) >= 5 and meta[4][:1] != b"D" and meta[1] != b"160000":
                new[raw[i + 1]] = meta[3].decode("ascii", "replace")
            i += 2
        else:
            i += 1
    out = []
    for rec in run_git(root, diff_cmd + ["--numstat", "-z"]).split(b"\0"):
        if rec.startswith(b"-\t-\t"):
            name = rec[4:]
            if name in new:
                out.append((name.decode("utf-8", "replace"), new[name]))
    return out


def blob_lines(root, blobs, cap, stats, done):
    """Yield scan lines for whole blobs; `done` holds (path, oid) already scanned."""
    seen = stats.setdefault("paths", set())
    for path, oid in blobs:
        if (path, oid) in done:
            continue
        done.add((path, oid))
        size = int(run_git(root, ["cat-file", "-s", oid]).strip() or 0)
        if size > cap:
            yield unscanned(path, "larger than %d bytes" % cap)
            continue
        data = run_git(root, ["cat-file", "blob", oid])
        if path not in seen:
            seen.add(path)
            stats["files"] += 1
        yield from binary_lines(path, data)


def chain(*parts):
    for part in parts:
        yield from part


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
    ap.add_argument("--max-file-bytes", type=int, metavar="N",
                    help="size cap per file (default %d, or env %s); a larger file is not read, "
                         "is reported as NOT SCANNED and makes the run exit 1. It applies to every "
                         "file in --tree mode and to binary files in --staged and range modes; the "
                         "added lines of a text patch are scanned whatever the file's size"
                         % (DEFAULT_MAX_FILE_BYTES, MAX_BYTES_ENV))
    ap.epilog = (
        "Binary files are scanned (see the module docs); their findings print as "
        "'path:(binary)' because a line number means nothing there, and are masked like all others. "
        "UTF-16 content is decoded and scanned too. "
        ".leakignore rule ids: email, ipv4, secret, private-key, any denylist rule id, and "
        "'unscanned' to accept one specific file that is over the size cap or unreadable "
        "(for example 'assets/big.db unscanned'). "
        "Known limit: non-ASCII denylist words stored in legacy 8-bit encodings "
        "(neither UTF-8 nor UTF-16) are not detected; ASCII patterns are found in any encoding.")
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
    cap = DEFAULT_MAX_FILE_BYTES
    cap_src = args.max_file_bytes if args.max_file_bytes is not None else os.environ.get(MAX_BYTES_ENV)
    if cap_src is not None:
        try:
            cap = int(cap_src)
        except ValueError:
            return fail("size cap must be an integer number of bytes")
        if cap < 0:
            return fail("size cap must not be negative")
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
        seen_binary = set()
        for path, lineno, line in lines:
            if lineno == LINENO_UNSCANNED:
                hits = [("unscanned", line)]
            else:
                hits = list(builtin_findings(line))
                for rule_id, rx in deny:
                    for m in rx.finditer(line):
                        hits.append((rule_id, m.group(0)))
            for rule_id, text in hits:
                if lineno == LINENO_BINARY:  # several text views of one blob: report once
                    if (path, rule_id, text) in seen_binary:
                        continue
                    seen_binary.add((path, rule_id, text))
                if is_ignored(ignores, path, rule_id):
                    suppressed.add((path, lineno, rule_id, text))
                else:
                    found.append((path, lineno, rule_id, text))
        return found

    try:
        ignores = load_leakignore(root)
        if args.staged:
            mode = "staged"
            cmd = ["diff"] + DIFF_OPTS + ["--cached"]
            lines, stats = diff_lines(root, cmd)
            findings = scan(chain(lines, blob_lines(root, binary_blobs(root, cmd), cap, stats, set())),
                            ignores)
        elif args.range is not None:
            mode = args.range
            # The end state of the range, then every commit in it: a line added in
            # one commit and removed by a later one still travels in the history.
            cmd = ["diff"] + DIFF_OPTS + [args.range]
            lines, stats = diff_lines(root, cmd)
            done = set()
            findings = scan(chain(lines, blob_lines(root, binary_blobs(root, cmd), cap, stats, done)),
                            ignores)
            history, _ = diff_lines(root, ["log", "--no-merges", "-p", "--format="] + DIFF_OPTS
                                    + [args.range], stats)
            commits = run_git(root, ["rev-list", "--no-merges", args.range]).decode("ascii", "replace").split()
            hist_blobs = []
            for c in commits:
                hist_blobs += binary_blobs(root, ["diff-tree", "-r", "--root", "--no-commit-id"]
                                           + DIFF_OPTS + [c])
            history = chain(history, blob_lines(root, hist_blobs, cap, stats, done))
            known = {(f[0], f[2], f[3]) for f in findings}
            for f in scan(history, ignores):
                if (f[0], f[2], f[3]) not in known:
                    known.add((f[0], f[2], f[3]))
                    findings.append(f)
        else:
            mode = "tree"
            lines, stats = tree_lines(root, cap)
            findings = scan(lines, ignores)
    except ConfigError as e:
        return fail(str(e))

    if not args.quiet:
        print(deny_note)
    for path, lineno, rule_id, text in sorted(findings, key=lambda f: (f[0], f[1])):
        if lineno == LINENO_UNSCANNED:  # text is a size note, not file content
            print("%s: [%s] NOT SCANNED (%s)" % (path, rule_id, text))
        elif lineno == LINENO_BINARY:
            print("%s:(binary): [%s] %s" % (path, rule_id, mask(text)))
        else:
            print("%s:%d: [%s] %s" % (path, lineno, rule_id, mask(text)))
    # A broad .leakignore must not silently disable the guard: say how much it hid.
    hidden = ", %d suppressed by .leakignore" % len(suppressed) if suppressed else ""
    if findings:
        nfiles = len({f[0] for f in findings})
        print("check_leaks: %d finding(s) in %d file(s) (%s%s)" % (len(findings), nfiles, mode, hidden))
        return 1
    print("check_leaks: clean (%s, %d files scanned%s)" % (mode, stats["files"], hidden))
    return 0


if __name__ == "__main__":
    sys.exit(main())
