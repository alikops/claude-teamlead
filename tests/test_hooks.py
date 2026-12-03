"""Tests for the plugin hooks. Each hook is run as a subprocess in a temp project."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

HOOKS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugins", "teamlead", "hooks")
SESSION = os.path.join(HOOKS, "session-context.sh")
REINJECT = os.path.join(HOOKS, "task-reinject.sh")
GATE = os.path.join(HOOKS, "release-gate.sh")

# Built at runtime so no address literal sits in the repository.
GIT_IDENT = ["-c", "user.name=tester", "-c", "user.email=" + "tester" + "@" + "example.com"]


def run(script, stdin="", project=None, env_extra=None, cwd=None):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("TEAMLEAD_") and k != "CLAUDE_PROJECT_DIR"}
    if project is not None:
        env["CLAUDE_PROJECT_DIR"] = project
    if env_extra:
        env.update(env_extra)
    p = subprocess.run(["bash", script], input=stdin, capture_output=True, text=True,
                       env=env, cwd=cwd or project or tempfile.gettempdir())
    return p.returncode, p.stdout, p.stderr


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def nopython_path(tmp):
    """A PATH holding symlinks to the tools the hooks need, but no python3."""
    d = os.path.join(tmp, "nopy-bin")
    os.makedirs(d, exist_ok=True)
    for tool in ("bash", "cat", "head", "tail", "wc", "tr", "git", "dirname", "env", "sed", "grep"):
        src = shutil.which(tool)
        if src and not os.path.exists(os.path.join(d, tool)):
            os.symlink(src, os.path.join(d, tool))
    return d


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


class TempProject(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.home = tempfile.mkdtemp()  # isolated HOME: no personal primer leaks in
        self.proj = os.path.join(self.tmp, "proj")
        os.makedirs(self.proj)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)
        shutil.rmtree(self.home, ignore_errors=True)

    def p(self, *parts):
        return os.path.join(self.proj, *parts)

    def git_init(self):
        subprocess.run(["git", "init", "-q", self.proj], check=True)
        write(self.p("a.txt"), "x\n")
        subprocess.run(["git", "-C", self.proj, "add", "a.txt"], check=True)
        subprocess.run(["git", "-C", self.proj] + GIT_IDENT + ["commit", "-q", "-m", "init"], check=True)
        return subprocess.check_output(["git", "-C", self.proj, "rev-parse", "HEAD"]).decode().strip()


class SessionContextTests(TempProject):
    def run_hook(self, **kw):
        env = {"HOME": self.home}
        env.update(kw.pop("env_extra", {}))
        return run(SESSION, project=self.proj, env_extra=env, **kw)

    def test_prints_all_sections_and_exits_zero(self):
        self.git_init()
        write(self.p(".claude", "primer.md"), "PRIMER-LINE\n")
        write(self.p(".claude", "lessons.md"), "[2000-01-01] | a | b\n")
        write(self.p(".claude", "task.md"), "# Task: TASK-LINE\n")
        write(self.p("dirty.txt"), "u\n")
        code, out, _ = self.run_hook()
        self.assertEqual(code, 0)
        for s in ("## Primer", "PRIMER-LINE", "## Lessons", "[2000-01-01]", "## git", "branch:",
                  "?? dirty.txt", "## Current task", "TASK-LINE"):
            self.assertIn(s, out)

    def test_exits_zero_outside_git_and_silent_sections(self):
        code, out, _ = self.run_hook()
        self.assertEqual(code, 0)
        self.assertNotIn("## git", out)
        self.assertNotIn("## Primer", out)
        self.assertNotIn("## Current task", out)

    def test_truncates_long_primer_with_warning(self):
        write(self.p(".claude", "primer.md"), "".join("line %d\n" % i for i in range(400)))
        code, out, _ = self.run_hook()
        self.assertEqual(code, 0)
        self.assertIn("line 99\n", out)
        self.assertNotIn("line 100\n", out)
        self.assertIn("WARNING: the primer has 400 lines against the rule of 100", out)

    def test_primer_cap_is_configurable_and_short_primer_has_no_warning(self):
        write(self.p(".claude", "primer.md"), "".join("line %d\n" % i for i in range(30)))
        _, out, _ = self.run_hook(env_extra={"TEAMLEAD_PRIMER_MAX_LINES": "10"})
        self.assertIn("WARNING: the primer has 30 lines", out)
        _, out, _ = self.run_hook()
        self.assertNotIn("WARNING", out)

    def test_lessons_tail_default_and_override(self):
        write(self.p(".claude", "lessons.md"), "".join("lesson %d\n" % i for i in range(30)))
        _, out, _ = self.run_hook()
        self.assertIn("lesson 29", out)
        self.assertIn("lesson 18", out)
        self.assertNotIn("lesson 17\n", out)
        _, out, _ = self.run_hook(env_extra={"TEAMLEAD_LESSONS_TAIL": "3"})
        self.assertIn("lesson 27", out)
        self.assertNotIn("lesson 26\n", out)

    def test_personal_primer_is_the_fallback(self):
        write(os.path.join(self.home, ".claude", "primer.md"), "PERSONAL-PRIMER\n")
        _, out, _ = self.run_hook()
        self.assertIn("PERSONAL-PRIMER", out)

    def test_project_dir_from_stdin_cwd(self):
        write(self.p(".claude", "primer.md"), "FROM-CWD\n")
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        env["HOME"] = self.home
        p = subprocess.run(["bash", SESSION], input=json.dumps({"cwd": self.proj}),
                           capture_output=True, text=True, env=env, cwd=tempfile.gettempdir())
        self.assertEqual(p.returncode, 0)
        self.assertIn("FROM-CWD", p.stdout)


    # --- character caps ----------------------------------------------------
    def section(self, out, header):
        """Text of one '## ' section, up to the next '## ' header."""
        start = out.index(header)
        nxt = out.find("\n## ", start + 1)
        return out[start:] if nxt == -1 else out[start:nxt]

    def test_primer_char_cap_with_note_and_valid_utf8(self):
        write(self.p(".claude", "primer.md"), ("\u00e9" * 20000 + "\n") * 5)  # 5 long lines
        code, out, _ = self.run_hook()
        self.assertEqual(code, 0)
        sec = self.section(out, "## Primer")
        self.assertLessEqual(len(sec), 6000 + 1)
        self.assertIn("cut by the hook", sec)
        self.assertIn("primer.md", sec.splitlines()[-1])

    def test_caps_count_characters_not_bytes(self):
        # Cyrillic is 2 bytes per character: a byte cap would show half as much.
        write(self.p(".claude", "task.md"), "\u044f" * 5000 + "\n")
        _, out, _ = self.run_hook()
        cyr = self.section(out, "## Current task")
        write(self.p(".claude", "task.md"), "y" * 5000 + "\n")
        _, out, _ = self.run_hook()
        asc = self.section(out, "## Current task")
        self.assertLessEqual(len(cyr), 1000 + 1)
        self.assertLessEqual(len(asc), 1000 + 1)
        self.assertEqual(len(cyr), len(asc))
        self.assertGreater(cyr.count("\u044f"), 800)

    def test_lessons_char_cap_keeps_newest_whole_lines(self):
        write(self.p(".claude", "lessons.md"),
              "".join("L%02d " % i + "x" * 300 + "\n" for i in range(12)))
        code, out, _ = self.run_hook()
        self.assertEqual(code, 0)
        sec = self.section(out, "## Lessons")
        self.assertLessEqual(len(sec), 1500 + 1)
        self.assertIn("cut by the hook", sec)
        self.assertIn("L11 ", sec)
        self.assertNotIn("L00 ", sec)
        self.assertLess(sec.index("cut by the hook"), sec.index("L11 "))
        body = sec.split("\n", 2)[2]  # after heading and note
        for line in body.splitlines():
            self.assertTrue(line.startswith("L"), line[:20])  # starts at a whole line

    def test_task_char_cap_env_override(self):
        write(self.p(".claude", "task.md"), "y" * 5000 + "\n")
        _, out, _ = self.run_hook(env_extra={"TEAMLEAD_TASK_MAX_CHARS": "500"})
        sec = out[out.index("## Current task"):]
        self.assertLessEqual(len(sec), 500 + 1)
        self.assertIn("cut by the hook", sec)

    def test_old_bytes_var_is_a_char_cap_when_chars_unset(self):
        write(self.p(".claude", "task.md"), "\u044f" * 5000 + "\n")
        _, out, _ = self.run_hook(env_extra={"TEAMLEAD_TASK_MAX_BYTES": "400"})
        sec = out[out.index("## Current task"):]
        self.assertLessEqual(len(sec), 400 + 1)
        self.assertGreater(len(sec), 300)  # 400 characters, not 200 from bytes
        # the new name wins when both are set
        _, out, _ = self.run_hook(env_extra={"TEAMLEAD_TASK_MAX_BYTES": "400",
                                             "TEAMLEAD_TASK_MAX_CHARS": "700"})
        sec = out[out.index("## Current task"):]
        self.assertGreater(len(sec), 600)
        self.assertLessEqual(len(sec), 700 + 1)

    def test_old_bytes_vars_work_for_primer_and_lessons(self):
        write(self.p(".claude", "primer.md"), "p" * 5000 + "\n")
        write(self.p(".claude", "lessons.md"), "l" * 5000 + "\n")
        _, out, _ = self.run_hook(env_extra={"TEAMLEAD_PRIMER_MAX_BYTES": "800",
                                             "TEAMLEAD_LESSONS_MAX_BYTES": "600"})
        self.assertLessEqual(len(self.section(out, "## Primer")), 801)
        self.assertLessEqual(len(self.section(out, "## Lessons")), 601)

    def test_bad_cap_values_fall_back_to_default(self):
        write(self.p(".claude", "task.md"), "y" * 20000 + "\n")
        for var in ("TEAMLEAD_TASK_MAX_CHARS", "TEAMLEAD_TASK_MAX_BYTES"):
            for bad in ("-5", "abc", "1.5", "", "0"):
                code, out, _ = self.run_hook(env_extra={var: bad})
                self.assertEqual(code, 0)
                sec = out[out.index("## Current task"):]
                self.assertLessEqual(len(sec), 1000 + 1, (var, bad))
                self.assertGreater(len(sec), 900, (var, bad))
                self.assertIn("cut by the hook", sec, (var, bad))

    def test_primer_150_lines_prints_100_and_warns(self):
        write(self.p(".claude", "primer.md"), "".join("row %d\n" % i for i in range(150)))
        _, out, _ = self.run_hook()
        self.assertIn("row 99\n", out)
        self.assertNotIn("row 100\n", out)
        self.assertIn("the primer has 150 lines against the rule of 100", out)
        self.assertIn("archive file", out)

    def test_git_status_limited_to_15_lines(self):
        self.git_init()
        for i in range(40):
            write(self.p("f%02d.txt" % i), "u\n")
        _, out, _ = self.run_hook()
        sec = self.section(out, "## git")
        self.assertEqual(sec.count("?? f"), 15)
        self.assertIn("+25 more", sec)

    def test_worst_case_total_under_9000_characters(self):
        self.git_init()
        write(self.p(".claude", "primer.md"), "".join("%03d " % i + "\u044f" * 200 + "\n" for i in range(120)))
        write(self.p(".claude", "lessons.md"), "".join("L%02d " % i + "x" * 400 + "\n" for i in range(12)))
        write(self.p(".claude", "task.md"), "t" * 5000 + "\n")
        for i in range(40):
            write(self.p("a_rather_long_untracked_file_name_%02d_" % i + "n" * 60 + ".txt"), "u\n")
        code, out, _ = self.run_hook()
        self.assertEqual(code, 0)
        for s in ("## Primer", "## Lessons", "## git", "## Current task", "WARNING"):
            self.assertIn(s, out)
        print("worst-case output: %d characters" % len(out))
        self.assertLess(len(out), 9000)

    def test_no_python_still_bounded_and_exit_zero(self):
        write(self.p(".claude", "primer.md"), "p" * 100000 + "\n")
        write(self.p(".claude", "task.md"), "y" * 100000 + "\n")
        code, out, _ = self.run_hook(env_extra={"PATH": nopython_path(self.tmp)})
        self.assertEqual(code, 0)
        self.assertLess(len(out), 9000)

    def test_no_context_files_exits_zero(self):
        code, out, _ = self.run_hook()
        self.assertEqual(code, 0)
        self.assertEqual(out, "# Session context (teamlead session-context hook)\n")

    def test_small_files_unchanged_exact(self):
        write(self.p(".claude", "primer.md"), "PRIMER-LINE\n")
        write(self.p(".claude", "lessons.md"), "[2000-01-01] | a | b\n")
        write(self.p(".claude", "task.md"), "# Task: T\n")
        _, out, _ = self.run_hook()
        self.assertEqual(
            out,
            "# Session context (teamlead session-context hook)\n\n"
            "## Primer (%s)\nPRIMER-LINE\n\n"
            "## Lessons, last 12 (%s)\n[2000-01-01] | a | b\n\n"
            "## Current task (.claude/task.md)\n# Task: T\n"
            % (self.p(".claude", "primer.md"), self.p(".claude", "lessons.md")))


class TaskReinjectTests(TempProject):
    def test_prints_task_head_only_20_lines(self):
        write(self.p(".claude", "task.md"), "".join("t%d\n" % i for i in range(40)))
        code, out, _ = run(REINJECT, project=self.proj)
        self.assertEqual(code, 0)
        self.assertIn("[task file]", out)
        self.assertIn("t19", out)
        self.assertNotIn("t20\n", out)

    def test_reminder_without_task_file(self):
        code, out, _ = run(REINJECT, project=self.proj)
        self.assertEqual(code, 0)
        self.assertIn("[loop]", out)
        self.assertIn("acceptance contract", out)
        self.assertEqual(len(out.strip().splitlines()), 1)

    def test_reminder_can_be_disabled(self):
        write(self.p(".claude", "teamlead.json"), json.dumps({"taskReinject": {"reminder": False}}))
        code, out, _ = run(REINJECT, project=self.proj)
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "")

    def test_task_file_still_shown_when_reminder_disabled(self):
        write(self.p(".claude", "teamlead.json"), json.dumps({"taskReinject": {"reminder": False}}))
        write(self.p(".claude", "task.md"), "# Task: X\n")
        _, out, _ = run(REINJECT, project=self.proj)
        self.assertIn("[task file]", out)

    def test_malformed_config_keeps_reminder_and_exits_zero(self):
        write(self.p(".claude", "teamlead.json"), "{not json")
        code, out, _ = run(REINJECT, project=self.proj)
        self.assertEqual(code, 0)
        self.assertIn("[loop]", out)


    # --- byte caps -------------------------------------------------------
    def test_huge_first_line_is_byte_capped_valid_utf8(self):
        write(self.p(".claude", "task.md"), "\u044f" * 100000 + "\nsecond\n")  # ~200 KB
        p = subprocess.run(["bash", REINJECT], capture_output=True, stdin=subprocess.DEVNULL,
                           env=dict(os.environ, CLAUDE_PROJECT_DIR=self.proj), cwd=self.proj)
        self.assertEqual(p.returncode, 0)
        out = p.stdout.decode("utf-8")  # raises if a character was cut
        self.assertLess(len(p.stdout), 3000 + 600)
        self.assertIn("truncated by the hook", out)
        self.assertIn(self.p(".claude", "task.md"), out)

    def test_cap_env_override(self):
        write(self.p(".claude", "task.md"), "z" * 5000 + "\n")
        _, out, _ = run(REINJECT, project=self.proj, env_extra={"TEAMLEAD_TASK_REINJECT_MAX_BYTES": "500"})
        self.assertLess(len(out.encode("utf-8")), 500 + 600)
        self.assertIn("truncated by the hook", out)

    def test_bad_cap_values_fall_back_to_default(self):
        write(self.p(".claude", "task.md"), "z" * 20000 + "\n")
        for bad in ("-5", "abc", "1.5", ""):
            code, out, _ = run(REINJECT, project=self.proj,
                               env_extra={"TEAMLEAD_TASK_REINJECT_MAX_BYTES": bad})
            self.assertEqual(code, 0)
            self.assertLess(len(out.encode("utf-8")), 3000 + 600, bad)
            self.assertIn("truncated by the hook", out, bad)

    def test_no_python_still_bounded_and_exit_zero(self):
        write(self.p(".claude", "task.md"), "z" * 100000 + "\n")
        code, out, _ = run(REINJECT, project=self.proj, env_extra={"PATH": nopython_path(self.tmp)})
        self.assertEqual(code, 0)
        self.assertLessEqual(len(out.encode("utf-8")), 3000 + len("[task file]\n"))

    def test_small_task_output_unchanged_exact(self):
        write(self.p(".claude", "task.md"), "# Task: X\nline2\n")
        _, out, _ = run(REINJECT, project=self.proj)
        self.assertEqual(out, "[task file]\n# Task: X\nline2\n")


class ReleaseGateTests(TempProject):
    CMD = "bash scripts/deploy.sh"

    def stdin(self, command):
        return json.dumps({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": self.proj})

    def config(self, **gate):
        g = {"commands": ["scripts/deploy.sh"], "approvalFile": ".claude/release-approval.json",
             "maxAgeMinutes": 60}
        g.update(gate)
        write(self.p(".claude", "teamlead.json"), json.dumps({"releaseGate": g}))

    def approval(self, sha, verdict="GO", age_minutes=1):
        created = datetime.now(timezone.utc) - timedelta(minutes=age_minutes)
        write(self.p(".claude", "release-approval.json"),
              json.dumps({"sha": sha, "verdict": verdict, "created_at": iso(created),
                          "target": "staging", "checks": {}}))

    def gate(self, command):
        return run(GATE, stdin=self.stdin(command), project=self.proj)

    def test_no_config_allows(self):
        self.git_init()
        self.assertEqual(self.gate(self.CMD)[0], 0)

    def test_config_without_release_gate_allows(self):
        write(self.p(".claude", "teamlead.json"), json.dumps({"taskReinject": {"reminder": True}}))
        self.assertEqual(self.gate(self.CMD)[0], 0)

    def test_disabled_gate_allows(self):
        self.git_init()
        self.config(enabled=False)
        self.assertEqual(self.gate(self.CMD)[0], 0)

    def test_guarded_command_without_approval_blocks_with_reason(self):
        self.git_init()
        self.config()
        code, _, err = self.gate(self.CMD)
        self.assertEqual(code, 2)
        self.assertIn("deploy-validator", err)
        self.assertIn("No approval file", err)

    def test_fresh_go_for_head_allows(self):
        sha = self.git_init()
        self.config()
        self.approval(sha)
        self.assertEqual(self.gate(self.CMD)[0], 0)

    def test_stale_approval_blocks(self):
        sha = self.git_init()
        self.config()
        self.approval(sha, age_minutes=61)
        code, _, err = self.gate(self.CMD)
        self.assertEqual(code, 2)
        self.assertIn("stale", err)

    def test_max_age_is_configurable(self):
        sha = self.git_init()
        self.config(maxAgeMinutes=120)
        self.approval(sha, age_minutes=90)
        self.assertEqual(self.gate(self.CMD)[0], 0)

    def test_bad_max_age_falls_back_to_60_and_never_crashes(self):
        # 1e300 and Infinity used to overflow timedelta, NaN to raise: exit 1, which
        # Claude Code treats as a non-blocking error, so a GO for ANOTHER commit passed.
        sha = self.git_init()
        other = ("0" if sha[0] != "0" else "1") + sha[1:]
        for bad in ("1e300", "Infinity", "-Infinity", "NaN", "-5", "0", '"abc"', "true", "false",
                    "null", "[]", "1e400"):
            write(self.p(".claude", "teamlead.json"),
                  '{"releaseGate": {"commands": ["scripts/deploy.sh"], "maxAgeMinutes": %s}}' % bad)
            self.approval(other)
            code, _, err = self.gate(self.CMD)
            self.assertEqual(code, 2, (bad, err))
            self.assertIn("different commit", err, bad)
            self.approval(sha, age_minutes=30)  # fresh by the default 60
            code, _, err = self.gate(self.CMD)
            self.assertEqual(code, 0, (bad, err))
            self.approval(sha, age_minutes=61)  # stale by the default 60
            code, _, err = self.gate(self.CMD)
            self.assertEqual(code, 2, (bad, err))
            self.assertIn("stale", err, bad)

    def test_unexpected_error_after_a_match_blocks(self):
        # Any crash after a guarded command matched must block (exit 2), not exit 1.
        sha = self.git_init()
        self.config()
        self.approval(sha)
        with open(GATE) as f:
            src = f.read()
        anchor = 'approval_rel = gate.get("approvalFile") or ".claude/release-approval.json"\n'
        self.assertEqual(src.count(anchor), 1)
        broken = os.path.join(self.tmp, "release-gate-broken.sh")
        write(broken, src.replace(anchor, 'raise RuntimeError("injected")\n' + anchor))
        code, _, err = run(broken, stdin=self.stdin(self.CMD), project=self.proj)
        self.assertEqual(code, 2, err)
        self.assertIn("RuntimeError", err)
        self.assertEqual(run(broken, stdin=self.stdin("ls -la"), project=self.proj)[0], 0)

    def test_wrong_sha_blocks(self):
        sha = self.git_init()
        self.config()
        other = ("0" if sha[0] != "0" else "1") + sha[1:]
        self.approval(other)
        code, _, err = self.gate(self.CMD)
        self.assertEqual(code, 2)
        self.assertIn("different commit", err)

    def test_no_go_verdict_blocks(self):
        sha = self.git_init()
        self.config()
        self.approval(sha, verdict="NO-GO")
        code, _, err = self.gate(self.CMD)
        self.assertEqual(code, 2)
        self.assertIn("not GO", err)

    def test_unguarded_command_allows(self):
        self.git_init()
        self.config()
        self.assertEqual(self.gate("ls -la")[0], 0)

    def test_rollback_is_never_gated(self):
        self.git_init()
        self.config()
        self.assertEqual(self.gate("bash scripts/rollback.sh")[0], 0)
        # even when a rollback command would match a guarded pattern
        self.config(commands=["scripts/"])
        self.assertEqual(self.gate("bash scripts/rollback.sh")[0], 0)

    GATED_MENTIONS = (
        "bash scripts/deploy.sh 2>&1 | tee after-rollback.log",
        "bash scripts/deploy.sh --note rollback-tested",
        "echo rollback; bash scripts/deploy.sh",
        "bash scripts/deploy.sh # rollback",
        "cd rollback-notes && bash ../scripts/deploy.sh",
    )
    ROLLBACK_COMMANDS = (
        "bash scripts/rollback.sh",
        "bash scripts/rollback.sh 20260101-120000",
        "ROLLBACK_BELOW_FLOOR=1 bash scripts/rollback.sh",
    )

    def test_the_word_rollback_elsewhere_does_not_open_the_gate(self):
        sha = self.git_init()
        os.makedirs(self.p("rollback-notes"))
        self.config()
        for cmd in self.GATED_MENTIONS:
            code, _, err = self.gate(cmd)  # no approval file
            self.assertEqual(code, 2, cmd)
            self.assertIn("No approval file", err, cmd)
        self.approval(sha)  # with a valid approval the same commands pass the normal check
        for cmd in self.GATED_MENTIONS:
            self.assertEqual(self.gate(cmd)[0], 0, cmd)
        self.approval(sha, verdict="NO-GO")
        for cmd in self.GATED_MENTIONS:
            self.assertEqual(self.gate(cmd)[0], 2, cmd)

    SEGMENT_ROLLBACKS = (
        "bash scripts/rollback.sh --deploy-previous",
        "ROLLBACK_BELOW_FLOOR=1 bash scripts/rollback.sh deploy-2026",
        "sudo bash /srv/app/scripts/rollback.sh",
    )
    GATED_SEGMENTS = (
        "bash scripts/rollback.sh && bash scripts/deploy.sh",
        "bash scripts/deploy.sh; bash scripts/rollback.sh",
        "bash scripts/deploy.sh --note rollback.txt",
    )

    def test_segment_rule_exempts_a_rollback_script_with_deploy_arguments(self):
        self.git_init()
        for patterns in (["deploy"], ["scripts/deploy.sh"]):
            self.config(commands=patterns)
            for cmd in self.SEGMENT_ROLLBACKS:
                self.assertEqual(self.gate(cmd)[0], 0, (patterns, cmd))
        write(self.p(".claude", "teamlead.json"), "{broken")
        for cmd in self.SEGMENT_ROLLBACKS:
            self.assertEqual(self.gate(cmd)[0], 0, cmd)

    def test_segment_rule_does_not_cover_other_segments(self):
        self.git_init()
        for patterns in (["deploy"], ["scripts/deploy.sh"]):
            self.config(commands=patterns)
            for cmd in self.GATED_SEGMENTS + self.GATED_MENTIONS:
                self.assertEqual(self.gate(cmd)[0], 2, (patterns, cmd))
        write(self.p(".claude", "teamlead.json"), "{broken")
        for cmd in self.GATED_SEGMENTS + self.GATED_MENTIONS:
            self.assertEqual(self.gate(cmd)[0], 2, cmd)

    def test_rollback_commands_pass_without_approval(self):
        self.git_init()
        for patterns in (["scripts/deploy.sh"], ["scripts/"], ["deploy", "scripts/"]):
            self.config(commands=patterns)
            for cmd in self.ROLLBACK_COMMANDS:
                self.assertEqual(self.gate(cmd)[0], 0, (patterns, cmd))

    def test_rollback_named_script_matching_a_pattern_stays_exempt(self):
        self.git_init()
        self.config(commands=["deploy"])
        self.assertEqual(self.gate("bash scripts/deploy-rollback.sh")[0], 0)
        self.assertEqual(self.gate('bash "scripts/Deploy-Rollback.sh"')[0], 0)
        self.assertEqual(self.gate("bash scripts/deploy.sh")[0], 2)
        # one exempt word does not cover a second, guarded one
        self.assertEqual(self.gate("bash scripts/deploy-rollback.sh && bash scripts/deploy.sh")[0], 2)

    def test_malformed_config_rollback_word_rule(self):
        self.git_init()
        write(self.p(".claude", "teamlead.json"), "{broken")
        for cmd in self.GATED_MENTIONS:
            self.assertEqual(self.gate(cmd)[0], 2, cmd)
        for cmd in self.ROLLBACK_COMMANDS + ("bash scripts/deploy-rollback.sh",):
            self.assertEqual(self.gate(cmd)[0], 0, cmd)

    def test_malformed_stdin_allows(self):
        self.git_init()
        self.config()
        for bad in ("", "not json", "[1,2]", json.dumps({"tool_input": {}}), json.dumps({"tool_input": {"command": 5}})):
            code, _, _ = run(GATE, stdin=bad, project=self.proj)
            self.assertEqual(code, 0, bad)

    def test_malformed_config_blocks_deploy_commands_only(self):
        self.git_init()
        write(self.p(".claude", "teamlead.json"), "{broken")
        code, _, err = self.gate(self.CMD)
        self.assertEqual(code, 2)
        self.assertIn("not valid JSON", err)
        self.assertEqual(self.gate("ls -la")[0], 0)

    def test_project_dir_from_stdin_cwd_without_env(self):
        sha = self.git_init()
        self.config()
        self.approval(sha)
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        p = subprocess.run(["bash", GATE], input=self.stdin(self.CMD), capture_output=True,
                           text=True, env=env, cwd=tempfile.gettempdir())
        self.assertEqual(p.returncode, 0)

    def other_repo(self):
        other = os.path.join(self.tmp, "prod checkout")  # a space on purpose
        subprocess.run(["git", "init", "-q", other], check=True)
        subprocess.run(["git", "-C", other] + GIT_IDENT + ["commit", "-q", "--allow-empty", "-m", "prod"],
                       check=True)
        return other, subprocess.check_output(["git", "-C", other, "rev-parse", "HEAD"]).decode().strip()

    def test_approval_is_compared_with_the_repo_the_command_runs_in(self):
        sha = self.git_init()
        other, other_sha = self.other_repo()
        self.assertNotEqual(sha, other_sha)
        self.config()
        self.approval(sha)  # approval for the project HEAD ...
        for cmd in ('cd "%s" && bash scripts/deploy.sh' % other,      # ... must not cover another checkout
                    'bash "%s/scripts/deploy.sh"' % other):
            code, _, err = self.gate(cmd)
            self.assertEqual(code, 2, cmd)
            self.assertIn("different commit", err)
        stdin = json.dumps({"tool_name": "Bash", "tool_input": {"command": self.CMD}, "cwd": other})
        code, _, err = run(GATE, stdin=stdin, project=self.proj)  # session cwd is the other checkout
        self.assertEqual(code, 2)
        self.approval(other_sha)  # an approval for the checkout that is actually deployed passes
        self.assertEqual(self.gate('cd "%s" && bash scripts/deploy.sh' % other)[0], 0)
        self.assertEqual(self.gate(self.CMD)[0], 2)  # and no longer covers the project HEAD

    def test_commands_as_a_string_guards_that_command_only(self):
        self.git_init()
        self.config(commands="scripts/deploy.sh")
        self.assertEqual(self.gate("ls -la")[0], 0)
        self.assertEqual(self.gate("git status")[0], 0)
        self.assertEqual(self.gate(self.CMD)[0], 2)

    def test_commands_of_a_wrong_type_is_a_config_error_not_a_crash(self):
        self.git_init()
        self.config(commands=None)
        code, _, err = self.gate(self.CMD)
        self.assertEqual(code, 2, err)
        self.assertIn("commands", err)
        self.assertEqual(self.gate("ls -la")[0], 0)

    def no_python_env(self):
        """PATH with the basic tools but no python3."""
        bindir = os.path.join(self.tmp, "nopy-bin")
        os.makedirs(bindir, exist_ok=True)
        for tool in ("cat", "grep", "sed", "tr", "dirname", "head", "printf"):
            src = shutil.which(tool)
            if src and not os.path.exists(os.path.join(bindir, tool)):
                os.symlink(src, os.path.join(bindir, tool))
        return {"PATH": bindir}

    def gate_without_python(self, command, stdin=None):
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        env["CLAUDE_PROJECT_DIR"] = self.proj
        env.update(self.no_python_env())
        p = subprocess.run(["/bin/bash", GATE], input=stdin or self.stdin(command),
                           capture_output=True, text=True, env=env, cwd=self.tmp)
        return p.returncode, p.stdout, p.stderr

    def test_no_config_exits_before_python_is_needed(self):
        self.git_init()  # no .claude/teamlead.json at all
        for cmd in (self.CMD, "ls -la"):
            code, _, err = self.gate_without_python(cmd)
            self.assertEqual(code, 0, err)

    def test_config_but_no_python_blocks_only_deploy_commands(self):
        self.git_init()
        self.config()
        code, _, err = self.gate_without_python(self.CMD)
        self.assertEqual(code, 2)
        self.assertIn("python3", err)
        self.assertEqual(self.gate_without_python("ls -la")[0], 0)
        for cmd in self.ROLLBACK_COMMANDS + ("bash scripts/deploy-rollback.sh",):
            self.assertEqual(self.gate_without_python(cmd)[0], 0, cmd)
        for cmd in self.GATED_MENTIONS:
            code, _, err = self.gate_without_python(cmd)
            self.assertEqual(code, 2, cmd)
            self.assertIn("python3", err)
        for cmd in self.SEGMENT_ROLLBACKS:
            self.assertEqual(self.gate_without_python(cmd)[0], 0, cmd)
        for cmd in self.GATED_SEGMENTS:
            self.assertEqual(self.gate_without_python(cmd)[0], 2, cmd)

    def test_no_python_judges_the_command_not_the_rest_of_the_hook_input(self):
        # Real hook input also carries a description, the session cwd and the transcript
        # path. A rollback whose description says "deploy" was blocked without python3.
        self.git_init()
        self.config(commands=["deploy"])
        cases = (  # (command, description, cwd, expected)
            ("bash scripts/rollback.sh 2>&1 | tail -20", "Roll back the failed deploy", self.proj, 0),
            ("cd /srv/app && bash scripts/rollback.sh", "Roll back", "/srv/deploy-tools", 0),
            ("ls -la", "List files", "/srv/deploy-tools", 0),
            ("bash scripts/deploy.sh", "Deploy, rollback.sh is the fallback", self.proj, 2),
            ("bash scripts/deploy.sh", "Run it", self.proj, 2),
        )
        for command, desc, cwd, want in cases:
            stdin = json.dumps({"session_id": "s1", "transcript_path": cwd + "/t.jsonl", "cwd": cwd,
                                "hook_event_name": "PreToolUse", "tool_name": "Bash",
                                "tool_input": {"command": command, "description": desc}})
            self.assertEqual(self.gate_without_python(None, stdin=stdin)[0], want, (command, desc, cwd))
            self.assertEqual(run(GATE, stdin=stdin, project=self.proj)[0], want, ("python", command, desc))

    def test_hooks_json_is_valid_and_wired(self):
        with open(os.path.join(HOOKS, "hooks.json")) as f:
            cfg = json.load(f)["hooks"]
        self.assertEqual(cfg["PreToolUse"][0]["matcher"], "Bash")
        for event, script in (("SessionStart", "session-context.sh"),
                              ("UserPromptSubmit", "task-reinject.sh"),
                              ("PreToolUse", "release-gate.sh")):
            cmd = cfg[event][0]["hooks"][0]["command"]
            self.assertIn("${CLAUDE_PLUGIN_ROOT}/hooks/" + script, cmd)
            self.assertTrue(os.access(os.path.join(HOOKS, script), os.X_OK))


if __name__ == "__main__":
    unittest.main()
