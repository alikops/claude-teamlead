"""Tests for check_leaks.py. Every planted fake value is built at runtime so a
--tree scan of this repository stays clean."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "plugins", "teamlead", "scripts", "check_leaks.py")

# Fake values, assembled at runtime.
EMAIL = "zorb" + "lax" + "@" + "corp" + "." + "io"
SAFE_EMAIL = "someone" + "@" + "example" + ".com"
BAD_IP = ".".join(["10", "20", "30", "40"])
LOOPBACK = ".".join(["127", "0", "0", "1"])
DOC_IP = ".".join(["192", "0", "2", "10"])
WORD = "zorb" + "lax"
CYR = "".join(chr(c) for c in (0x43f, 0x440, 0x438, 0x432, 0x435, 0x442))  # a Cyrillic word


def git_env(home):
    env = dict(os.environ)
    env.update(HOME=home, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull,
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")
    env.pop("LEAK_DENYLIST", None)
    return env


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.home = os.path.join(self.tmp, "home")
        os.mkdir(self.home)
        self.repo = os.path.join(self.tmp, "repo")
        os.mkdir(self.repo)
        self.env = git_env(self.home)

    def write(self, rel, text, mode="w"):
        p = os.path.join(self.repo, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, mode) as fh:
            fh.write(text)

    def git(self, *a):
        subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"] + list(a),
                       cwd=self.repo, env=self.env, check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def init_git(self):
        self.git("init", "-q")

    def commit_all(self, msg="c"):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", msg)

    def denylist(self, text):
        p = os.path.join(self.tmp, "deny.txt")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(text)
        return p

    def run_guard(self, *args):
        r = subprocess.run([sys.executable, SCRIPT, "--root", self.repo] + list(args),
                           env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           universal_newlines=True)
        return r.returncode, r.stdout + r.stderr


class TestGeneric(Base):
    def test_clean_tree(self):
        self.write("a.txt", "hello world\n")
        rc, out = self.run_guard("--no-denylist")
        self.assertEqual(rc, 0, out)
        self.assertIn("check_leaks: clean (tree, 1 files scanned)", out)

    def test_email_flagged_and_masked(self):
        self.write("a.txt", "x\ncontact " + EMAIL + " now\n")
        rc, out = self.run_guard("--no-denylist")
        self.assertEqual(rc, 1, out)
        self.assertIn("a.txt:2: [email]", out)
        self.assertNotIn(EMAIL, out)
        self.assertIn("zo…(len %d)" % len(EMAIL), out)
        self.assertIn("1 finding(s) in 1 file(s) (tree)", out)

    def test_safe_email_allowed(self):
        self.write("a.txt", SAFE_EMAIL + " a@b.test c@d.example noreply@anthropic.com\n")
        rc, out = self.run_guard("--no-denylist")
        self.assertEqual(rc, 0, out)

    def test_ipv4(self):
        self.write("a.txt", "%s\n%s\n%s\n" % (BAD_IP, LOOPBACK, DOC_IP))
        rc, out = self.run_guard("--no-denylist")
        self.assertEqual(rc, 1, out)
        self.assertIn("a.txt:1: [ipv4]", out)
        self.assertNotIn("a.txt:2", out)
        self.assertNotIn("a.txt:3", out)
        self.assertNotIn(BAD_IP, out)

    def test_secrets(self):
        self.write("a.txt", "t1 " + "ghp" + "_" + "a" * 36 + "\n"
                   "t2 " + "AKI" + "A" + "ABCDEFGHIJKLMNOP" + "\n"
                   "t3 " + "-----BEGIN " + "RSA PRIVATE" + " KEY-----" + "\n")
        rc, out = self.run_guard("--no-denylist")
        self.assertEqual(rc, 1, out)
        self.assertEqual(out.count("[secret]"), 2, out)
        self.assertIn("a.txt:3: [private-key]", out)
        self.assertNotIn("a" * 36, out)

    def test_openai_project_and_service_keys(self):
        # The current OpenAI key formats carry "-" and "_" after a typed prefix.
        body = ("Ab3_" + "x-Y9") * 12
        self.write("a.txt", "K1=" + "sk" + "-proj-" + body + "\n"
                   "K2=" + "sk" + "-svcacct-" + body + "\n")
        rc, out = self.run_guard("--no-denylist")
        self.assertEqual(rc, 1, out)
        self.assertIn("a.txt:1: [secret]", out)
        self.assertIn("a.txt:2: [secret]", out)
        self.assertNotIn(body, out)

    def test_more_secret_shapes(self):
        # Built at runtime so this file stays clean under a tree scan.
        self.write("a.txt", "u " + "gh" + "u_" + "b" * 36 + "\n"
                   "r " + "gh" + "r_" + "c" * 36 + "\n"
                   "t " + "AS" + "IA" + "ABCDEFGHIJKLMNOP" + "\n"
                   "p " + "-----BEGIN " + "PGP PRIVATE" + " KEY BLOCK-----" + "\n"
                   "ok " + "-----BEGIN " + "PGP PUBLIC" + " KEY BLOCK-----" + "\n")
        rc, out = self.run_guard("--no-denylist")
        self.assertEqual(rc, 1, out)
        self.assertIn("a.txt:1: [secret]", out)
        self.assertIn("a.txt:2: [secret]", out)
        self.assertIn("a.txt:3: [secret]", out)
        self.assertIn("a.txt:4: [private-key]", out)
        self.assertNotIn("a.txt:5", out)

    def test_binary_is_scanned_not_skipped(self):
        self.write("b.bin", b"\0\0" + EMAIL.encode(), mode="wb")
        rc, out = self.run_guard("--no-denylist")
        self.assertEqual(rc, 1, out)
        self.assertIn("b.bin:(binary): [email]", out)

    def test_long_single_line_is_scanned_in_linear_time(self):
        # A minified bundle or source map is one long line. The email rule used to
        # backtrack quadratically on it (200 KB took ~30 s, 2 MB ~45 min).
        import random
        import string
        rnd = random.Random(1)
        blob = "".join(rnd.choice(string.ascii_letters + string.digits + "._") for _ in range(300000))
        self.write("bundle.min.js", blob + " " + EMAIL + "\n")
        r = subprocess.run([sys.executable, SCRIPT, "--root", self.repo, "--no-denylist"],
                           env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           universal_newlines=True, timeout=20)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("bundle.min.js:1: [email]", r.stdout)


class TestDenylist(Base):
    def test_literal_case_insensitive(self):
        self.write("a.txt", "the " + WORD.upper() + " project\n")
        rc, out = self.run_guard("--denylist", self.denylist("# c\n\n" + WORD + "\n"))
        self.assertEqual(rc, 1, out)
        self.assertIn("a.txt:1: [deny]", out)
        self.assertNotIn(WORD.upper(), out)

    def test_regex(self):
        self.write("a.txt", "id " + WORD + "-42\n")
        rc, out = self.run_guard("--denylist", self.denylist("re:" + WORD + r"-\d+" + "\n"))
        self.assertEqual(rc, 1, out)

    def test_rule_id_shown(self):
        self.write("a.txt", WORD + "\n")
        rc, out = self.run_guard("--denylist", self.denylist("@client " + WORD + "\n"))
        self.assertEqual(rc, 1, out)
        self.assertIn("[client]", out)

    def test_missing_denylist_fails_closed(self):
        self.write("a.txt", "ok\n")
        rc, out = self.run_guard()
        self.assertEqual(rc, 2, out)
        self.assertIn("denylist not found; pass --no-denylist", out)
        rc, out = self.run_guard("--denylist", os.path.join(self.tmp, "nope.txt"))
        self.assertEqual(rc, 2, out)

    def test_no_denylist_generic_only(self):
        self.write("a.txt", WORD + "\n")
        rc, out = self.run_guard("--no-denylist")
        self.assertEqual(rc, 0, out)

    def test_invalid_regex_exit_2_not_echoed(self):
        bad = "re:" + WORD + "(["
        rc, out = self.run_guard("--denylist", self.denylist("# x\n" + bad + "\n"))
        self.assertEqual(rc, 2, out)
        self.assertIn("line 2", out)
        self.assertNotIn(WORD, out)

    def test_short_match_is_never_printed_in_full(self):
        short = "q" + "x"
        self.write("a.txt", "a " + short + " b\n")
        rc, out = self.run_guard("--denylist", self.denylist(short + "\n"))
        self.assertEqual(rc, 1, out)
        self.assertIn("a.txt:1: [deny]", out)
        self.assertNotIn(short, out)

    def test_env_var_lookup(self):
        self.write("a.txt", WORD + "\n")
        self.env["LEAK_DENYLIST"] = self.denylist(WORD + "\n")
        rc, out = self.run_guard()
        self.assertEqual(rc, 1, out)


class TestLeakignore(Base):
    def test_suppresses_only_listed_rule_in_listed_file(self):
        line = EMAIL + " " + WORD + "\n"
        self.write("a.txt", line)
        self.write("b.txt", line)
        self.write(".leakignore", "# c\nb.txt deny\n")
        rc, out = self.run_guard("--denylist", self.denylist(WORD + "\n"))
        self.assertEqual(rc, 1, out)
        self.assertIn("a.txt:1: [email]", out)
        self.assertIn("a.txt:1: [deny]", out)
        self.assertIn("b.txt:1: [email]", out)
        self.assertNotIn("b.txt:1: [deny]", out)

    def test_cyrillic_rule_with_readme_ru_ignore(self):
        self.write("README_ru.md", CYR + "\n")
        self.write("README.md", CYR + "\n")
        self.write(".leakignore", "README_ru.md cyrillic\n")
        deny = self.denylist("@cyrillic re:[" + chr(0x430) + "-" + chr(0x44f) + "]+\n")
        rc, out = self.run_guard("--denylist", deny)
        self.assertEqual(rc, 1, out)
        self.assertIn("README.md:1: [cyrillic]", out)
        self.assertNotIn("README_ru.md", out)

    def test_star_suppresses_all(self):
        self.write("a.txt", EMAIL + "\n")
        self.write(".leakignore", "a.txt *\n")
        rc, out = self.run_guard("--no-denylist")
        self.assertEqual(rc, 0, out)


class TestSuppressedCount(Base):
    def test_summary_counts_findings_hidden_by_leakignore(self):
        self.write("a.txt", EMAIL + "\n" + BAD_IP + "\n")
        self.write(".leakignore", "a.txt *\n")
        for extra in ((), ("--quiet",)):
            rc, out = self.run_guard("--no-denylist", *extra)
            self.assertEqual(rc, 0, out)
            self.assertIn("2 suppressed by .leakignore", out)
            self.assertIn("check_leaks: clean (", out)

    def test_summary_with_findings_also_counts_suppressed(self):
        self.write("a.txt", EMAIL + "\n")
        self.write("b.txt", EMAIL + "\n")
        self.write(".leakignore", "a.txt *\n")
        for extra in ((), ("--quiet",)):
            rc, out = self.run_guard("--no-denylist", *extra)
            self.assertEqual(rc, 1, out)
            self.assertIn("1 finding(s) in 1 file(s) (tree, 1 suppressed by .leakignore)", out)

    def test_no_suppression_no_mention(self):
        self.write("a.txt", "hello\n")
        rc, out = self.run_guard("--no-denylist")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("suppressed", out)


class TestGitModes(Base):
    def test_staged_sees_only_added_staged_lines(self):
        self.init_git()
        self.write("old.txt", "keep\n" + EMAIL + "\n")
        self.write("other.txt", "fine\n")
        self.commit_all()
        # staged: remove the leaking line (a removal must not be flagged) and add a new one
        self.write("old.txt", "keep\n")
        self.write("new.txt", "a\nb\n" + BAD_IP + "\n")
        self.git("add", "old.txt", "new.txt")
        # unstaged: leak that must be ignored
        self.write("other.txt", "fine\n" + EMAIL + "\n")
        rc, out = self.run_guard("--staged", "--no-denylist")
        self.assertEqual(rc, 1, out)
        self.assertIn("new.txt:3: [ipv4]", out)
        self.assertNotIn("old.txt", out)
        self.assertNotIn("other.txt", out)
        self.assertIn("(staged)", out)

    def test_staged_removal_only_is_clean(self):
        self.init_git()
        self.write("old.txt", "keep\n" + EMAIL + "\n")
        self.commit_all()
        self.write("old.txt", "keep\n")
        self.git("add", "old.txt")
        rc, out = self.run_guard("--staged", "--no-denylist")
        self.assertEqual(rc, 0, out)

    def test_range_sees_only_added_lines_in_range(self):
        self.init_git()
        self.write("a.txt", EMAIL + "\nbase\n")  # pre-existing leak, before the range
        self.commit_all("base")
        self.write("a.txt", EMAIL + "\nbase\nnew line " + BAD_IP + "\n")
        self.commit_all("add")
        rc, out = self.run_guard("HEAD~1..HEAD", "--no-denylist")
        self.assertEqual(rc, 1, out)
        self.assertIn("a.txt:3: [ipv4]", out)
        self.assertNotIn("[email]", out)
        self.assertIn("(HEAD~1..HEAD)", out)

    def test_range_clean(self):
        self.init_git()
        self.write("a.txt", EMAIL + "\n")
        self.commit_all("base")
        self.write("b.txt", "harmless\n")
        self.commit_all("add")
        rc, out = self.run_guard("HEAD~1..HEAD", "--no-denylist")
        self.assertEqual(rc, 0, out)

    def test_diff_prefix_config_does_not_blind_staged_or_range(self):
        # diff.noprefix / diff.mnemonicPrefix change the "+++ b/<path>" header the
        # parser reads; the guard used to report "clean, 0 files scanned".
        self.init_git()
        self.write("base.txt", "base\n")
        self.commit_all("base")
        self.write("a.txt", "x\n" + EMAIL + "\n")
        self.git("add", "a.txt")
        for key in ("diff.noprefix", "diff.mnemonicPrefix"):
            self.git("config", key, "true")
            rc, out = self.run_guard("--staged", "--no-denylist")
            self.assertEqual(rc, 1, key + ": " + out)
            self.assertIn("a.txt:2: [email]", out)
            self.git("config", "--unset", key)
        self.git("commit", "-q", "-m", "add")
        self.git("config", "diff.noprefix", "true")
        rc, out = self.run_guard("HEAD~1..HEAD", "--no-denylist")
        self.assertEqual(rc, 1, out)
        self.assertIn("a.txt:2: [email]", out)

    def test_staged_scans_files_whose_names_git_quotes(self):
        self.init_git()
        self.write("base.txt", "base\n")
        self.commit_all("base")
        for name in ('notes "draft".txt', "back\\slash.txt"):
            self.write(name, EMAIL + "\n")
        self.git("add", "-A")
        rc, out = self.run_guard("--staged", "--no-denylist")
        self.assertEqual(rc, 1, out)
        self.assertIn('notes "draft".txt:1: [email]', out)
        self.assertIn("back\\slash.txt:1: [email]", out)

    def test_range_sees_a_line_added_and_removed_inside_the_range(self):
        # Before sending a range anywhere, every commit in it travels, not only the
        # end state: a leak added in one commit and removed in the next still ships.
        self.init_git()
        self.write("a.txt", "base\n")
        self.commit_all("base")
        self.write("a.txt", "base\n" + EMAIL + "\n")
        self.commit_all("leak")
        self.write("a.txt", "base\n")
        self.commit_all("remove")
        rc, out = self.run_guard("HEAD~2..HEAD", "--no-denylist")
        self.assertEqual(rc, 1, out)
        self.assertIn("a.txt:2: [email]", out)
        self.assertNotIn(EMAIL, out)
        rc, out = self.run_guard("HEAD~1..HEAD", "--no-denylist")  # the removal alone is clean
        self.assertEqual(rc, 0, out)

    def test_tree_in_git_includes_untracked_and_skips_ignored(self):
        self.init_git()
        self.write(".gitignore", "secret.txt\n")
        self.write("secret.txt", EMAIL + "\n")
        self.write("untracked.txt", EMAIL + "\n")
        rc, out = self.run_guard("--no-denylist")
        self.assertEqual(rc, 1, out)
        self.assertIn("untracked.txt:1", out)
        self.assertNotIn("secret.txt", out)


class TestBinary(Base):
    BLOB = b"\x00\x01SQLite\x00\x00" + EMAIL.encode() + b"\x00\xff\xfe"

    def test_tree_binary_email_found_and_masked(self):
        self.write("dump.db", self.BLOB, mode="wb")
        rc, out = self.run_guard("--no-denylist")
        self.assertEqual(rc, 1, out)
        self.assertIn("dump.db:(binary): [email]", out)
        self.assertNotIn(EMAIL, out)
        self.assertNotIn("zorblax@c", out)

    def test_clean_binary_exits_0(self):
        self.write("img.bin", bytes(range(256)) * 4 + SAFE_EMAIL.encode(), mode="wb")
        rc, out = self.run_guard("--no-denylist")
        self.assertEqual(rc, 0, out)
        self.assertIn("1 files scanned", out)

    def test_utf16_with_bom_found(self):
        self.write("export.txt", (u"\ufeff" + u"mail: " + EMAIL + u"\n").encode("utf-16"), mode="wb")
        rc, out = self.run_guard("--no-denylist")
        self.assertEqual(rc, 1, out)
        self.assertIn("export.txt:(binary): [email]", out)
        self.assertNotIn(EMAIL, out)

    def test_utf16_without_bom_both_endians_and_offsets(self):
        self.write("le.dat", b"\x01" + EMAIL.encode("utf-16-le"), mode="wb")
        self.write("be.dat", EMAIL.encode("utf-16-be"), mode="wb")
        rc, out = self.run_guard("--no-denylist")
        self.assertEqual(rc, 1, out)
        self.assertIn("le.dat:(binary): [email]", out)
        self.assertIn("be.dat:(binary): [email]", out)

    def test_utf16_denylist_word_non_ascii(self):
        deny = self.denylist(CYR + "\n")
        self.write("w.txt", (u"\ufeff" + CYR + u"\n").encode("utf-16"), mode="wb")
        rc, out = self.run_guard("--denylist", deny)
        self.assertEqual(rc, 1, out)
        self.assertIn("w.txt:(binary): [deny]", out)
        self.assertNotIn(CYR, out)

    def test_staged_binary_found(self):
        self.init_git()
        self.write("a.txt", "base\n")
        self.commit_all("base")
        self.write("dump.db", self.BLOB, mode="wb")
        self.git("add", "dump.db")
        rc, out = self.run_guard("--staged", "--no-denylist")
        self.assertEqual(rc, 1, out)
        self.assertIn("dump.db:(binary): [email]", out)
        self.assertNotIn(EMAIL, out)

    def test_staged_scans_the_index_version_not_the_worktree(self):
        self.init_git()
        self.write("dump.db", self.BLOB, mode="wb")
        self.git("add", "dump.db")
        self.write("dump.db", b"\x00clean\x00", mode="wb")  # worktree is clean, index is not
        rc, out = self.run_guard("--staged", "--no-denylist")
        self.assertEqual(rc, 1, out)

    def test_range_binary_added_then_removed_still_found(self):
        self.init_git()
        self.write("a.txt", "base\n")
        self.commit_all("base")
        self.write("dump.db", self.BLOB, mode="wb")
        self.commit_all("leak")
        self.write("notes.txt", "more\n")
        self.commit_all("middle")
        os.remove(os.path.join(self.repo, "dump.db"))
        self.commit_all("remove")
        rc, out = self.run_guard("HEAD~3..HEAD", "--no-denylist")
        self.assertEqual(rc, 1, out)
        self.assertIn("dump.db:(binary): [email]", out)
        self.assertNotIn(EMAIL, out)
        rc, out = self.run_guard("HEAD~1..HEAD", "--no-denylist")  # only the removal
        self.assertEqual(rc, 0, out)

    def test_range_binary_replaced_by_clean_version_still_found(self):
        self.init_git()
        self.write("a.txt", "base\n")
        self.commit_all("base")
        self.write("dump.db", self.BLOB, mode="wb")
        self.commit_all("leak")
        self.write("dump.db", b"\x00clean\x00", mode="wb")
        self.commit_all("overwrite")
        rc, out = self.run_guard("HEAD~2..HEAD", "--no-denylist")
        self.assertEqual(rc, 1, out)

    def test_utf16_inside_a_file_git_diffs_as_text_found_staged_and_range(self):
        # git calls a file binary only by a NUL in its first 8000 bytes or a `-diff`
        # attribute. A UTF-16 part later in the file, or a `diff` attribute, gives a
        # text patch whose added lines carry NULs: they were scanned only as UTF-8.
        u16 = ("mail: " + EMAIL + "\n").encode("utf-16-le")
        self.init_git()
        self.write("a.txt", "base\n")
        self.commit_all("base")
        self.write("log.txt", b"x" * 9000 + b"\n" + u16, mode="wb")
        self.write(".gitattributes", "*.csv diff\n")
        self.write("export.csv", b"\xff\xfe" + u16, mode="wb")
        self.git("add", "-A")
        rc, out = self.run_guard("--staged", "--no-denylist")
        self.assertEqual(rc, 1, out)
        self.assertIn("log.txt:(binary): [email]", out)
        self.assertIn("export.csv:(binary): [email]", out)
        self.assertNotIn(EMAIL, out)
        self.git("commit", "-q", "-m", "u16")
        self.write("log.txt", "x\n")
        self.write("export.csv", "y\n")
        self.commit_all("clean again")
        rc, out = self.run_guard("HEAD~2..HEAD", "--no-denylist")
        self.assertEqual(rc, 1, out)
        self.assertIn("log.txt:(binary): [email]", out)
        self.assertIn("export.csv:(binary): [email]", out)

    def test_range_clean_binary_exits_0(self):
        self.init_git()
        self.write("a.txt", "base\n")
        self.commit_all("base")
        self.write("img.bin", bytes(range(256)), mode="wb")
        self.commit_all("img")
        rc, out = self.run_guard("HEAD~1..HEAD", "--no-denylist")
        self.assertEqual(rc, 0, out)

    def test_oversize_not_scanned_tree(self):
        self.write("big.db", self.BLOB + b"x" * 100, mode="wb")
        rc, out = self.run_guard("--no-denylist", "--max-file-bytes", "50")
        self.assertEqual(rc, 1, out)
        self.assertIn("big.db: [unscanned] NOT SCANNED", out)

    def test_oversize_cap_from_env(self):
        self.write("big.db", b"x" * 100, mode="wb")
        self.env["LEAK_MAX_FILE_BYTES"] = "50"
        rc, out = self.run_guard("--no-denylist")
        self.assertEqual(rc, 1, out)
        self.assertIn("NOT SCANNED", out)

    def test_oversize_accepted_by_leakignore(self):
        self.write("big.db", b"x" * 100, mode="wb")
        self.write(".leakignore", "big.db unscanned\n")
        rc, out = self.run_guard("--no-denylist", "--max-file-bytes", "50")
        self.assertEqual(rc, 0, out)
        self.assertIn("1 suppressed by .leakignore", out)

    def test_oversize_not_scanned_staged_and_range(self):
        self.init_git()
        self.write("a.txt", "base\n")
        self.commit_all("base")
        self.write("big.db", b"\x00" + b"x" * 100, mode="wb")
        self.git("add", "big.db")
        rc, out = self.run_guard("--staged", "--no-denylist", "--max-file-bytes", "50")
        self.assertEqual(rc, 1, out)
        self.assertIn("big.db: [unscanned] NOT SCANNED", out)
        self.git("commit", "-q", "-m", "big")
        rc, out = self.run_guard("HEAD~1..HEAD", "--no-denylist", "--max-file-bytes", "50")
        self.assertEqual(rc, 1, out)
        self.write(".leakignore", "big.db unscanned\n")
        rc, out = self.run_guard("HEAD~1..HEAD", "--no-denylist", "--max-file-bytes", "50")
        self.assertEqual(rc, 0, out)

    def test_bad_cap_is_a_usage_error(self):
        self.write("a.txt", "x\n")
        rc, out = self.run_guard("--no-denylist", "--max-file-bytes", "-5")
        self.assertEqual(rc, 2, out)
        self.env["LEAK_MAX_FILE_BYTES"] = "lots"
        rc, out = self.run_guard("--no-denylist")
        self.assertEqual(rc, 2, out)

    def test_help_documents_unscanned_and_limit(self):
        rc, out = self.run_guard("--help")
        self.assertEqual(rc, 0, out)
        self.assertIn("unscanned", out)
        self.assertIn("legacy 8-bit", out)

    def test_cap_in_staged_mode_spares_text_patches_and_help_says_so(self):
        # The help used to promise NOT SCANNED and exit 1 for ANY file over the cap;
        # in --staged and range modes a text file's added lines are scanned instead.
        self.init_git()
        self.write("a.txt", "base\n")
        self.commit_all("base")
        self.write("big.txt", "x\n" * 100 + EMAIL + "\n")
        self.git("add", "big.txt")
        rc, out = self.run_guard("--staged", "--no-denylist", "--max-file-bytes", "50")
        self.assertEqual(rc, 1, out)
        self.assertIn("big.txt:101: [email]", out)
        self.assertNotIn("NOT SCANNED", out)
        rc, out = self.run_guard("--help")
        self.assertIn("binary files in --staged and range modes", " ".join(out.split()))


if __name__ == "__main__":
    unittest.main()
