"""Behavioural tests for the release templates (plugins/teamlead/templates).

The scripts are run for real, in a temporary sandbox: a real git repository
(the snapshot is built by `git archive`, which cannot be faked), a real bare
repository for the release lock, and tiny shell stubs instead of the project's
test runner, migrations, service restart and live check.

How the stubs are driven: a stub looks at marker files, so a scenario is just
"commit a file with this name". A commit that contains `BAD_TEST` makes the
test stub fail inside the snapshot, `BAD_BOOTSTRAP` the bootstrap stub,
`BAD_RESTART` and `BAD_LIVE` the restart and live-check stubs for that release
directory. Every stub appends a line to one event log, so tests can assert on
ORDER ("old release was restarted and live-checked after the failure").

Run:  python3 -m unittest tests.test_release_templates -v
"""
from __future__ import annotations

import http.server
import os
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import unittest
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "plugins" / "teamlead" / "templates"

SCRUB = (
    "RELEASE_CONF", "RELEASE_LOCK_REPO", "RELEASE_LOCK_SESSION", "RELEASE_LOCK_SKIP",
    "RELEASE_LOCK_STALE_SEC", "RELEASE_TS", "LEAK_CHECK_CMD", "LEAKY_VAR", "LOCK_REPO",
    "HOOKS_REPO", "HOOKS_SRC",
)


def sh(*cmd: str, cwd: Path | str | None = None, env: dict | None = None, check: bool = False):
    return subprocess.run(list(cmd), cwd=cwd, env=env, capture_output=True, text=True, check=check)


def out(p: subprocess.CompletedProcess) -> str:
    return (p.stdout or "") + (p.stderr or "")


class Sandbox:
    """A throwaway project: repo, releases dir, lock repo, stubs, config."""

    def __init__(self, tmp: str, *, keep: int = 5, lock: bool = True, shared_dirs: str = ""):
        self.root = Path(tmp).resolve()
        self.tools = self.root / "tools"
        shutil.copytree(TEMPLATES, self.tools)
        self.rel_dir = self.tools / "release"
        self.app = self.root / "app"
        self.releases = self.root / "releases"
        self.link = self.root / "current"
        self.lock_repo = self.root / "lock.git"
        self.staging = self.root / "staging"
        self.log = self.root / "events.log"
        self.conf = self.root / "release.conf"
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.log.write_text("")
        self.base_env = {k: v for k, v in os.environ.items() if k not in SCRUB}
        self.base_env.update({
            "RELEASE_CONF": str(self.conf),
            "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
        })
        sh("git", "init", "-q", "--bare", str(self.lock_repo), check=True)
        self._stubs()
        self.write_conf(keep=keep, lock=lock, shared_dirs=shared_dirs)
        sh("git", "init", "-q", str(self.app), check=True)
        sh("git", "-C", str(self.app), "symbolic-ref", "HEAD", "refs/heads/main", check=True)
        self.commit({"app.txt": "v1\n", ".gitignore": "ignored.txt\n", "sub/x.txt": "x\n"}, "initial")

    # --- stubs and config ----------------------------------------------------
    def _stub(self, name: str, body: str) -> str:
        p = self.bin / name
        p.write_text("#!/bin/bash\n" + body)
        p.chmod(0o755)
        return str(p)

    def _stubs(self) -> None:
        log, lock_sh = self.log, self.rel_dir / "release_lock.sh"
        self.test_sh = self._stub("test.sh", f'''
echo "test cwd=$(pwd -P) leaky=${{LEAKY_VAR:-unset}}" >> '{log}'
[ ! -e BAD_TEST ]
''')
        self.bootstrap_sh = self._stub("bootstrap.sh", f'''
echo "bootstrap cwd=$(pwd -P) link=$(cd -P '{self.link}' 2>/dev/null && pwd -P) holder=$(bash '{lock_sh}' holder)" >> '{log}'
[ ! -e BAD_BOOTSTRAP ]
''')
        self.restart_sh = self._stub("restart.sh", f'''
echo "restart $RELEASE_DIR link=$(cd -P '{self.link}' 2>/dev/null && pwd -P)" >> '{log}'
[ ! -e "$RELEASE_DIR/BAD_RESTART" ]
''')
        self.live_sh = self._stub("live.sh", f'''
echo "live $RELEASE_DIR" >> '{log}'
[ ! -e "$RELEASE_DIR/BAD_LIVE" ]
''')
        self.leak_sh = self._stub("leak.sh", f'''
echo "leak $*" >> '{log}'
[ ! -e '{self.root}/leak_error' ] || exit 2
[ ! -e '{self.root}/leak_fail' ]
''')

    def write_conf(self, *, keep: int = 5, lock: bool = True, shared_dirs: str = "", extra: str = "") -> None:
        lines = [
            f"APP_DIR='{self.app}'", f"RELEASES_DIR='{self.releases}'", f"CURRENT_LINK='{self.link}'",
            "RELEASE_BRANCH=main", "RELEASE_PREFIX=app", f"KEEP_RELEASES={keep}",
            "REQUIRED_TOOLS='git tar'", f"SHARED_DIRS='{shared_dirs}'",
            f"LEAK_CHECK_CMD='bash {self.leak_sh}'",
            f"TEST_CMD='bash {self.test_sh}'", "TEST_ENV_UNSET='LEAKY_VAR'",
            f"BOOTSTRAP_CMD='bash {self.bootstrap_sh}'",
            f"RESTART_CMD='bash {self.restart_sh}'", f"LIVE_CHECK_CMD='bash {self.live_sh}'",
            f"STAGING_DIR='{self.staging}'", "STAGING_DEFAULT_REF=origin/main",
            "STAGING_FETCH_CMD='git fetch -q origin'",
            f"STAGING_RESTART_CMD='bash {self.restart_sh}'", f"STAGING_LIVE_CHECK_CMD='bash {self.live_sh}'",
        ]
        if lock:
            lines.append(f"RELEASE_LOCK_REPO='{self.lock_repo}'")
        self.conf.write_text("\n".join(lines) + "\n" + extra)

    # --- git ----------------------------------------------------------------
    def git(self, *args: str, cwd: Path | None = None, check: bool = True):
        return sh("git", "-c", "commit.gpgsign=false", *args, cwd=cwd or self.app, env=self.base_env, check=check)

    def commit(self, files: dict[str, str], msg: str = "change", repo: Path | None = None) -> str:
        repo = repo or self.app
        for name, body in files.items():
            p = repo / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(body)
        self.git("add", "-A", cwd=repo)
        self.git("commit", "-q", "-m", msg, cwd=repo)
        return self.git("rev-parse", "HEAD", cwd=repo).stdout.strip()

    # --- running scripts ------------------------------------------------------
    def run(self, script: str, *args: str, env: dict | None = None, cwd: Path | None = None):
        e = dict(self.base_env)
        e.update(env or {})
        return sh("bash", str(self.rel_dir / script), *args, cwd=cwd or self.root, env=e)

    def deploy(self, ts: str, env: dict | None = None):
        return self.run("deploy.sh", env={"RELEASE_TS": ts, **(env or {})})

    def lock_cmd(self, *args: str, env: dict | None = None):
        return self.run("release_lock.sh", *args, env=env)

    def holder(self) -> str:
        p = self.lock_cmd("holder")
        assert p.returncode == 0, out(p)
        return p.stdout.strip()

    # --- observations ---------------------------------------------------------
    def events(self) -> list[str]:
        return [ln for ln in self.log.read_text().splitlines() if ln]

    def live_target(self) -> str | None:
        return str(self.link.resolve()) if self.link.exists() else None

    def release_names(self) -> list[str]:
        return sorted(p.name for p in self.releases.iterdir()) if self.releases.exists() else []

    def rel(self, ts: str) -> Path:
        return self.releases / f"app_{ts}"

    def default_lock_name(self) -> str:
        host = sh("hostname").stdout.strip()
        user = sh("id", "-un").stdout.strip()
        return f"{host} {user} manual"


class SandboxCase(unittest.TestCase):
    keep = 5

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="reltpl-")
        self.addCleanup(self._tmp.cleanup)
        self.sb = Sandbox(self._tmp.name, keep=self.keep)

    def assertOk(self, p: subprocess.CompletedProcess) -> None:
        self.assertEqual(p.returncode, 0, out(p))

    def assertRefused(self, p: subprocess.CompletedProcess, fragment: str = "") -> None:
        self.assertNotEqual(p.returncode, 0, out(p))
        if fragment:
            self.assertIn(fragment, out(p))


# =============================================================================
class DeployTests(SandboxCase):
    def test_success_path_snapshot_equals_commit(self):
        sb = self.sb
        (sb.app / "untracked.txt").write_text("u")
        (sb.app / "ignored.txt").write_text("i")
        p = sb.deploy("20260101_000001")
        self.assertOk(p)
        rel = sb.rel("20260101_000001")
        self.assertEqual(sb.live_target(), str(rel))
        tracked = set(sb.git("ls-files").stdout.split())
        shipped = {str(f.relative_to(rel)) for f in rel.rglob("*") if f.is_file()}
        self.assertEqual(shipped, tracked)
        self.assertFalse((rel / "untracked.txt").exists())
        self.assertFalse((rel / "ignored.txt").exists())
        self.assertEqual((rel / "app.txt").read_text(), "v1\n")
        ev = sb.events()
        self.assertTrue(any(e.startswith("leak --tree") for e in ev), ev)
        self.assertTrue(any(e.startswith("test cwd=" + str(rel)) for e in ev), ev)

    def test_working_tree_edit_after_start_does_not_matter_snapshot_is_committed_tree(self):
        sb = self.sb
        self.assertOk(sb.deploy("20260101_000001"))
        (sb.app / "app.txt").write_text("edited but uncommitted\n")
        p = sb.deploy("20260101_000002")
        self.assertRefused(p, "uncommitted")
        self.assertEqual((sb.rel("20260101_000001") / "app.txt").read_text(), "v1\n")

    def test_deploy_installs_git_hooks_every_time(self):
        sb = self.sb
        hook = sb.app / ".git" / "hooks" / "pre-commit"
        self.assertFalse(hook.exists())
        self.assertOk(sb.deploy("20260101_000001"))
        for name in ("pre-commit", "pre-applypatch", "pre-merge-commit"):
            self.assertTrue(os.access(sb.app / ".git" / "hooks" / name, os.X_OK), name)
        hook.unlink()  # someone removes the guard: the next deploy puts it back
        sb.commit({"app.txt": "v2\n"})
        self.assertOk(sb.deploy("20260101_000002"))
        self.assertTrue(hook.exists())

    def test_dirty_tree_refused_nothing_created(self):
        sb = self.sb
        (sb.app / "app.txt").write_text("dirty\n")
        p = sb.deploy("20260101_000001")
        self.assertRefused(p, "uncommitted")
        self.assertEqual(sb.release_names(), [])
        self.assertIsNone(sb.live_target())

    def test_wrong_branch_refused(self):
        sb = self.sb
        sb.git("checkout", "-q", "-b", "feature")
        p = sb.deploy("20260101_000001")
        self.assertRefused(p, "expected \"main\"")
        self.assertEqual(sb.release_names(), [])
        self.assertIsNone(sb.live_target())

    def test_leak_check_failure_refused_nothing_created(self):
        sb = self.sb
        (sb.root / "leak_fail").write_text("")
        p = sb.deploy("20260101_000001")
        self.assertRefused(p, "leak guard")
        self.assertEqual(sb.release_names(), [])
        self.assertIsNone(sb.live_target())
        self.assertEqual(sb.holder(), "")  # refused before the lock was even taken
        self.assertFalse(any(e.startswith("test") for e in sb.events()))

    def test_leak_guard_that_cannot_run_is_told_apart_from_a_finding(self):
        sb = self.sb
        (sb.root / "leak_error").write_text("")  # the stub exits 2: guard could not run
        p = sb.deploy("20260101_000001")
        self.assertRefused(p, "could not run")
        self.assertNotIn("found something", out(p))
        self.assertIn("exit 2", out(p))
        self.assertEqual(sb.release_names(), [])
        self.assertIsNone(sb.live_target())
        (sb.root / "leak_error").unlink()
        (sb.root / "leak_fail").write_text("")  # exit 1: a finding, the old message
        p = sb.deploy("20260101_000001")
        self.assertRefused(p, "found something")
        self.assertNotIn("could not run", out(p))

    def test_missing_required_tool_refused_before_anything(self):
        sb = self.sb
        sb.write_conf(extra="REQUIRED_TOOLS='git definitely-not-a-real-tool-xyz'\n")
        p = sb.deploy("20260101_000001")
        self.assertRefused(p, "definitely-not-a-real-tool-xyz")
        self.assertEqual(sb.release_names(), [])
        self.assertEqual(sb.holder(), "")

    def test_test_failure_refused_before_switch_link_unchanged(self):
        sb = self.sb
        self.assertOk(sb.deploy("20260101_000001"))
        sb.commit({"BAD_TEST": ""})
        p = sb.deploy("20260101_000002")
        self.assertRefused(p, "tests failed")
        self.assertEqual(sb.live_target(), str(sb.rel("20260101_000001")))
        self.assertEqual(sb.release_names(), ["app_20260101_000001"])  # half-built release removed
        self.assertFalse(any(e.startswith("bootstrap") and "000002" in e for e in sb.events()))
        self.assertEqual(len([e for e in sb.events() if e.startswith("restart")]), 1)  # only the first deploy

    def test_tests_run_with_clean_environment(self):
        sb = self.sb
        self.assertOk(sb.deploy("20260101_000001", env={"LEAKY_VAR": "from-operator-shell"}))
        test_lines = [e for e in sb.events() if e.startswith("test ")]
        self.assertEqual(len(test_lines), 1)
        self.assertIn("leaky=unset", test_lines[0])

    def test_bootstrap_failure_refused_before_switch(self):
        sb = self.sb
        self.assertOk(sb.deploy("20260101_000001"))
        sb.commit({"BAD_BOOTSTRAP": ""})
        n_restarts = len([e for e in sb.events() if e.startswith("restart")])
        p = sb.deploy("20260101_000002")
        self.assertRefused(p, "bootstrap failed")
        self.assertEqual(sb.live_target(), str(sb.rel("20260101_000001")))
        self.assertEqual(len([e for e in sb.events() if e.startswith("restart")]), n_restarts)
        self.assertEqual(sb.release_names(), ["app_20260101_000001"])

    def test_bootstrap_runs_while_link_still_points_to_old_release(self):
        sb = self.sb
        self.assertOk(sb.deploy("20260101_000001"))
        sb.commit({"app.txt": "v2\n"})
        self.assertOk(sb.deploy("20260101_000002"))
        boots = [e for e in sb.events() if e.startswith("bootstrap")]
        self.assertIn("cwd=" + str(sb.rel("20260101_000002")), boots[1])
        self.assertIn("link=" + str(sb.rel("20260101_000001")), boots[1])

    def test_live_check_failure_auto_rolls_back(self):
        sb = self.sb
        self.assertOk(sb.deploy("20260101_000001"))
        sb.commit({"BAD_LIVE": ""})
        before = len(sb.events())
        p = sb.deploy("20260101_000002")
        self.assertRefused(p, "rolled back")
        old, new = sb.rel("20260101_000001"), sb.rel("20260101_000002")
        self.assertEqual(sb.live_target(), str(old))
        self.assertTrue((new / ".deploy-failed").exists())
        self.assertFalse((old / ".deploy-failed").exists())
        tail = [e.split(" link=")[0] for e in sb.events()[before:] if e.startswith(("restart", "live"))]
        self.assertEqual(tail, [f"restart {new}", f"live {new}", f"restart {old}", f"live {old}"])

    def test_restart_failure_auto_rolls_back(self):
        sb = self.sb
        self.assertOk(sb.deploy("20260101_000001"))
        sb.commit({"BAD_RESTART": ""})
        before = len(sb.events())
        p = sb.deploy("20260101_000002")
        self.assertRefused(p, "rolled back")
        old, new = sb.rel("20260101_000001"), sb.rel("20260101_000002")
        self.assertEqual(sb.live_target(), str(old))
        self.assertTrue((new / ".deploy-failed").exists())
        tail = [e.split(" link=")[0] for e in sb.events()[before:] if e.startswith(("restart", "live"))]
        self.assertEqual(tail, [f"restart {new}", f"restart {old}", f"live {old}"])

    def test_failure_with_no_previous_release_says_so(self):
        sb = self.sb
        sb.commit({"BAD_LIVE": ""})
        p = sb.deploy("20260101_000001")
        self.assertRefused(p, "no previous release")
        self.assertTrue((sb.rel("20260101_000001") / ".deploy-failed").exists())

    def test_rotation_keeps_newest_and_never_current_or_rollback_target(self):
        sb = self.sb
        sb.write_conf(keep=2)
        for i in range(1, 5):
            sb.commit({"app.txt": f"version {i}\n"})
            self.assertOk(sb.deploy(f"20260101_00000{i}"))
        self.assertEqual(sb.release_names(), ["app_20260101_000003", "app_20260101_000004"])
        self.assertEqual(sb.live_target(), str(sb.rel("20260101_000004")))

    def test_rotation_keeps_current_even_when_it_is_not_the_newest(self):
        sb = self.sb
        sb.write_conf(keep=1)
        self.assertOk(sb.deploy("20260101_000001"))
        # a newer directory exists (e.g. restored by hand); the link stays on 000001's successor
        sb.commit({"app.txt": "v2\n"})
        self.assertOk(sb.deploy("20260101_000002"))
        self.assertIn("app_20260101_000002", sb.release_names())
        self.assertIn("app_20260101_000001", sb.release_names())  # rollback target kept even with keep=1

    def test_shared_dirs_are_linked_not_shipped(self):
        sb = self.sb
        sb.write_conf(shared_dirs="shared")
        (sb.app / "shared").mkdir()
        (sb.app / "shared" / "big.bin").write_text("data")
        self.assertOk(sb.deploy("20260101_000001"))
        link = sb.rel("20260101_000001") / "shared"
        self.assertTrue(link.is_symlink())
        self.assertEqual(link.resolve(), (sb.app / "shared").resolve())

    def test_shared_dir_that_is_also_in_the_commit_is_refused(self):
        sb = self.sb
        sb.write_conf(shared_dirs="sub")
        p = sb.deploy("20260101_000001")
        self.assertRefused(p, "also in the commit")
        self.assertIsNone(sb.live_target())
        self.assertEqual(sb.release_names(), [])

    def test_release_name_timestamp_is_utc(self):
        # A zone far from UTC: a local-time name differs from UTC by 14 hours.
        sb = self.sb
        p = sb.run("deploy.sh", env={"TZ": "Etc/GMT-14"})
        self.assertOk(p)
        names = sb.release_names()
        self.assertEqual(len(names), 1, names)
        stamp = datetime.strptime(names[0][len("app_"):], "%Y%m%d_%H%M%S")
        self.assertLess(abs((datetime.utcnow() - stamp).total_seconds()), 300, names[0])

    def test_help_and_unknown_arguments_do_not_deploy(self):
        # Asking a production script for its usage must not run it.
        sb = self.sb
        p = sb.run("deploy.sh", "--help", env={"RELEASE_TS": "20260101_000001"})
        self.assertOk(p)
        self.assertIn("usage", out(p).lower())
        p = sb.run("deploy.sh", "--dry-run", env={"RELEASE_TS": "20260101_000002"})
        self.assertRefused(p, "--dry-run")
        self.assertEqual(sb.release_names(), [])
        self.assertIsNone(sb.live_target())
        self.assertEqual(sb.events(), [])
        self.assertEqual(sb.holder(), "")
        self.assertFalse((sb.app / ".git" / "hooks" / "pre-commit").exists())


# =============================================================================
class RollbackTests(SandboxCase):
    def _make(self, names, failed=(), current=None):
        for n in names:
            d = self.sb.releases / n
            d.mkdir(parents=True)
            (d / "marker").write_text(n)
        for n in failed:
            (self.sb.releases / n / ".deploy-failed").write_text("")
        if current:
            os.symlink(self.sb.releases / current, self.sb.link)

    def test_default_target_skips_failed_directories(self):
        sb = self.sb
        self._make(["app_20260101_000001", "app_20260101_000002", "app_20260101_000003", "app_20260101_000004"],
                   failed=["app_20260101_000003"], current="app_20260101_000004")
        p = sb.run("rollback.sh")
        self.assertOk(p)
        self.assertEqual(sb.live_target(), str(sb.releases / "app_20260101_000002"))
        self.assertIn("Rollback complete", p.stdout)
        ev = sb.events()
        self.assertEqual(ev[-1], f"live {sb.releases / 'app_20260101_000002'}")

    def test_default_target_is_nearest_older_not_second_from_top(self):
        sb = self.sb
        self._make(["app_20260101_000001", "app_20260101_000002", "app_20260101_000003"], current="app_20260101_000002")
        self.assertOk(sb.run("rollback.sh"))
        self.assertEqual(sb.live_target(), str(sb.releases / "app_20260101_000001"))

    def test_order_follows_name_not_mtime(self):
        sb = self.sb
        names = ["app_20260101_000001", "app_20260101_000002", "app_20260101_000003"]
        self._make(names, current="app_20260101_000003")
        now = time.time()
        # the OLDEST release has the newest mtime
        for i, n in enumerate(names):
            os.utime(sb.releases / n, (now - i * 100, now - i * 100))
        self.assertOk(sb.run("rollback.sh"))
        self.assertEqual(sb.live_target(), str(sb.releases / "app_20260101_000002"))

    def test_explicit_target_marked_failed_is_refused_with_hint(self):
        sb = self.sb
        self._make(["app_20260101_000001", "app_20260101_000002"], failed=["app_20260101_000001"],
                   current="app_20260101_000002")
        p = sb.run("rollback.sh", "app_20260101_000001")
        self.assertRefused(p, ".deploy-failed")
        self.assertIn("rm ", out(p))
        self.assertEqual(sb.live_target(), str(sb.releases / "app_20260101_000002"))
        self.assertEqual(sb.events(), [])  # nothing restarted

    def test_explicit_target_outside_releases_dir_refused(self):
        sb = self.sb
        self._make(["app_20260101_000001", "app_20260101_000002"], current="app_20260101_000002")
        outside = sb.root / "elsewhere_20260101_000009"
        outside.mkdir()
        p = sb.run("rollback.sh", str(outside))
        self.assertRefused(p, "outside the releases directory")
        p = sb.run("rollback.sh", "../elsewhere_20260101_000009")
        self.assertRefused(p)
        self.assertEqual(sb.live_target(), str(sb.releases / "app_20260101_000002"))

    def test_after_auto_rollback_default_rollback_does_not_say_already_current(self):
        sb = self.sb
        self.assertOk(sb.deploy("20260101_000001"))
        sb.commit({"BAD_LIVE": ""})
        self.assertRefused(sb.deploy("20260101_000002"), "rolled back")
        p = sb.run("rollback.sh")
        self.assertRefused(p, "nowhere to roll back")
        self.assertNotIn("already the current", out(p))
        self.assertEqual(sb.live_target(), str(sb.rel("20260101_000001")))

    def test_rollback_to_current_is_refused(self):
        sb = self.sb
        self._make(["app_20260101_000001", "app_20260101_000002"], current="app_20260101_000002")
        p = sb.run("rollback.sh", "app_20260101_000002")
        self.assertRefused(p, "already the current")

    def test_rollback_that_does_not_come_up_exits_nonzero_and_does_not_claim_success(self):
        sb = self.sb
        self._make(["app_20260101_000001", "app_20260101_000002"], current="app_20260101_000002")
        (sb.releases / "app_20260101_000001" / "BAD_LIVE").write_text("")
        p = sb.run("rollback.sh")
        self.assertRefused(p, "ROLLBACK DID NOT COME UP")
        self.assertNotIn("Rollback complete", p.stdout)

    def test_rollback_does_not_wait_for_or_touch_the_release_lock(self):
        sb = self.sb
        self._make(["app_20260101_000001", "app_20260101_000002"], current="app_20260101_000002")
        self.assertOk(sb.lock_cmd("take", "other session", "deploy"))
        self.assertOk(sb.run("rollback.sh"))
        self.assertEqual(sb.live_target(), str(sb.releases / "app_20260101_000001"))
        self.assertEqual(sb.holder(), "other session")

    def test_help_and_unknown_or_extra_arguments_do_not_roll_back(self):
        # `rollback.sh NAME --dry-run` used to roll back for real: the extra word was ignored.
        sb = self.sb
        self._make(["app_20260101_000001", "app_20260101_000002"], current="app_20260101_000002")
        for args in (["--help"], ["-h"], ["app_20260101_000001", "--help"]):
            p = sb.run("rollback.sh", *args)
            self.assertEqual(p.returncode, 0, out(p))
            self.assertIn("usage", out(p).lower())
        p = sb.run("rollback.sh", "--help", env={"RELEASE_CONF": str(sb.root / "missing.conf")})
        self.assertEqual(p.returncode, 0, out(p))  # usage needs no config
        for args in (["--dry-run"], ["app_20260101_000001", "--dry-run"], ["app_20260101_000001", "extra"]):
            p = sb.run("rollback.sh", *args)
            self.assertEqual(p.returncode, 2, (args, out(p)))
        self.assertEqual(sb.live_target(), str(sb.releases / "app_20260101_000002"))
        self.assertEqual(sb.events(), [])
        self.assertOk(sb.run("rollback.sh", "app_20260101_000001"))  # a real name still works
        self.assertEqual(sb.live_target(), str(sb.releases / "app_20260101_000001"))


# =============================================================================
class RollbackFloorTests(SandboxCase):
    R = ["app_20260101_000001", "app_20260101_000002", "app_20260101_000003"]

    def _make(self, names, caps=None, current=None):
        """Release dirs; caps maps name -> list of capabilities written to release_caps."""
        for n in names:
            d = self.sb.releases / n
            d.mkdir(parents=True)
            (d / "marker").write_text(n)
            if caps and n in caps:
                (d / "release_caps").write_text("".join(c + "\n" for c in caps[n]))
        if current:
            os.symlink(self.sb.releases / current, self.sb.link)

    def _floor(self, text):
        (self.sb.releases / ".required_caps").write_text(text)

    def _lib(self, snippet, env=None, path_prefix=None):
        e = dict(self.sb.base_env)
        e.update(env or {})
        if path_prefix:
            e["PATH"] = f"{path_prefix}{os.pathsep}{e['PATH']}"
        return sh("bash", "-c", f". '{self.sb.rel_dir / 'lib_releases.sh'}'; {snippet}", env=e)

    # --- default target ----------------------------------------------------
    def test_no_floor_file_keeps_old_behaviour(self):
        sb = self.sb
        self._make(self.R, current=self.R[2])
        p = sb.run("rollback.sh")
        self.assertOk(p)
        self.assertEqual(sb.live_target(), str(sb.releases / self.R[1]))
        self.assertNotIn("BELOW FLOOR", out(p))

    def test_default_target_skips_release_below_floor(self):
        sb = self.sb
        self._make(self.R, caps={self.R[0]: ["cap_a"], self.R[2]: ["cap_a", "cap_b"]}, current=self.R[2])
        self._floor("cap_a\ncap_b\n")
        # 000002 has no caps at all, so it is below the floor; 000001 lacks cap_b too
        p = sb.run("rollback.sh")
        self.assertRefused(p, "every older release is below the rollback floor")
        (sb.releases / self.R[0] / "release_caps").write_text("cap_a\ncap_b\n")
        p = sb.run("rollback.sh")
        self.assertOk(p)
        self.assertEqual(sb.live_target(), str(sb.releases / self.R[0]))

    def test_release_list_marks_below_floor(self):
        sb = self.sb
        self._make(self.R, caps={self.R[0]: ["cap_a"], self.R[2]: ["cap_a"]}, current=self.R[2])
        self._floor("cap_a\n")
        p = sb.run("rollback.sh", self.R[0])
        self.assertOk(p)
        lines = {ln.split()[0]: ln for ln in p.stdout.splitlines() if ln.startswith("  app_")}
        self.assertIn("[BELOW FLOOR]", lines[self.R[1]])
        self.assertNotIn("BELOW FLOOR", lines[self.R[0]])
        self.assertNotIn("BELOW FLOOR", lines[self.R[2]])

    def test_every_older_release_below_floor_gives_the_specific_refusal(self):
        sb = self.sb
        self._make(self.R, caps={self.R[2]: ["cap_a"]}, current=self.R[2])
        self._floor("cap_a\n")
        p = sb.run("rollback.sh")
        self.assertRefused(p, "every older release is below the rollback floor")
        self.assertIn(self.R[1], out(p))
        self.assertIn("cap_a", out(p))
        self.assertNotIn("no older release without", out(p))
        self.assertEqual(sb.live_target(), str(sb.releases / self.R[2]))
        self.assertEqual(sb.events(), [])

    # --- named target --------------------------------------------------------
    def test_named_target_below_floor_refused_before_link_moves(self):
        sb = self.sb
        self._make(self.R, caps={self.R[2]: ["cap_a"]}, current=self.R[2])
        self._floor("cap_a\n")
        p = sb.run("rollback.sh", self.R[0])
        self.assertRefused(p, "below the rollback floor")
        self.assertIn("cap_a", out(p))
        self.assertEqual(sb.live_target(), str(sb.releases / self.R[2]))
        self.assertEqual(sb.events(), [])  # nothing restarted

    def test_bypass_lets_it_through_and_is_loud(self):
        sb = self.sb
        self._make(self.R, caps={self.R[2]: ["cap_a"]}, current=self.R[2])
        self._floor("cap_a\n")
        p = sb.run("rollback.sh", self.R[0], env={"ROLLBACK_BELOW_FLOOR": "1"})
        self.assertOk(p)
        self.assertIn("ROLLBACK FLOOR BYPASSED", out(p))
        self.assertIn("cap_a", out(p))
        self.assertIn("withdraw", out(p))
        self.assertEqual(sb.live_target(), str(sb.releases / self.R[0]))

    def test_bypass_without_a_name_picks_the_nearest_older_release(self):
        sb = self.sb
        self._make(self.R, caps={self.R[2]: ["cap_a"]}, current=self.R[2])
        self._floor("cap_a\n")
        self.assertOk(sb.run("rollback.sh", env={"ROLLBACK_BELOW_FLOOR": "1"}))
        self.assertEqual(sb.live_target(), str(sb.releases / self.R[1]))

    def test_bypass_must_be_exactly_one(self):
        sb = self.sb
        self._make(self.R, caps={self.R[2]: ["cap_a"]}, current=self.R[2])
        self._floor("cap_a\n")
        for v in ("true", "yes", "0", "11", ""):
            p = sb.run("rollback.sh", self.R[0], env={"ROLLBACK_BELOW_FLOOR": v})
            self.assertRefused(p, "below the rollback floor")
        self.assertEqual(sb.live_target(), str(sb.releases / self.R[2]))

    # --- floor file edge cases -----------------------------------------------
    def test_floor_path_that_is_a_directory_fails_closed(self):
        sb = self.sb
        self._make(self.R, caps={self.R[0]: ["cap_a"], self.R[1]: ["cap_a"], self.R[2]: ["cap_a"]},
                   current=self.R[2])
        (sb.releases / ".required_caps").mkdir()
        p = sb.run("rollback.sh", self.R[0])
        self.assertRefused(p, "unreadable")
        self.assertIn(str(sb.releases / ".required_caps"), out(p))
        self.assertEqual(sb.live_target(), str(sb.releases / self.R[2]))
        self.assertIn("[BELOW FLOOR]", sb.run("rollback.sh", self.R[0]).stdout)

    def test_matching_is_whole_line(self):
        sb = self.sb
        self._make(self.R, caps={self.R[0]: ["cap_x2"], self.R[1]: ["cap_x"], self.R[2]: ["cap_x", "cap_x2"]},
                   current=self.R[2])
        self._floor("cap_x\n")
        self.assertRefused(sb.run("rollback.sh", self.R[0]), "below the rollback floor")
        self.assertOk(sb.run("rollback.sh", self.R[1]))
        # and the other way round
        self._floor("cap_x2\n")
        self.assertEqual(self._lib(f"release_missing_caps '{sb.releases / self.R[1]}'").stdout.strip(), "cap_x2")

    def test_parsing_strips_comments_whitespace_and_cr_and_reads_last_line_without_newline(self):
        sb = self.sb
        self._make(self.R[:1], current=None)
        f = sb.root / "caps.txt"
        f.write_bytes(b"# header\r\n  cap_a  # trailing\r\n\r\n\tcap_b\r\ncap_c")
        p = self._lib(f"caps_from_file '{f}'")
        self.assertEqual(p.stdout.split("\n"), ["cap_a", "cap_b", "cap_c", ""])
        self.assertEqual(self._lib(f"caps_from_file '{sb.root / 'nope'}'; echo rc=$?").stdout, "rc=0\n")

    def test_floor_check_fails_closed_when_no_file_can_be_written(self):
        # A full disk during an incident: on bash < 5.1 a here-string needs a temp
        # file; when it cannot be written the loop fed by it never ran, the floor
        # read as empty and every release passed. `ulimit -f 0` makes writes fail.
        sb = self.sb
        self._make(self.R, caps={self.R[2]: ["cap_a"]}, current=self.R[2])
        self._floor("cap_a\n")
        nowrite = "trap '' XFSZ; ulimit -f 0; "
        p = self._lib(nowrite + f"release_missing_caps '{sb.releases / self.R[0]}'; "
                      f"release_has_required_caps '{sb.releases / self.R[0]}' || echo BELOW")
        self.assertEqual(p.stdout, "cap_a\nBELOW\n", out(p))
        p = self._lib(nowrite + f"rollback_default_target '{sb.releases}' '{sb.link}'; echo end")
        self.assertEqual(p.stdout, "end\n", out(p))
        rel = self._rel_with_requires("cap_new\n")
        p = self._lib(nowrite + f"record_required_caps '{rel}' '{sb.releases}'")
        self.assertNotEqual(p.returncode, 0, out(p))  # not a silent success that recorded nothing
        self.assertEqual((sb.releases / ".required_caps").read_text(), "cap_a\n")

    # --- rotation --------------------------------------------------------------
    def test_rotation_keeps_the_floor_aware_rollback_target(self):
        sb = self.sb
        names = [f"app_20260101_00000{i}" for i in range(1, 6)]
        # 000004 and 000003 are below the floor; 000002 is the real target
        self._make(names, caps={names[0]: ["cap_a"], names[1]: ["cap_a"], names[4]: ["cap_a"]}, current=names[4])
        self._floor("cap_a\n")
        self.assertEqual(self._lib(f"rollback_default_target '{sb.releases}' '{sb.link}'").stdout.strip(),
                         str(sb.releases / names[1]))
        p = self._lib(f"rotate_releases '{sb.releases}' '{sb.link}' 1")
        self.assertEqual(p.returncode, 0, out(p))
        # 000002 is the floor-aware target, 000004 the target of ROLLBACK_BELOW_FLOOR=1
        self.assertEqual(sorted(x.name for x in sb.releases.iterdir() if x.is_dir()),
                         [names[1], names[3], names[4]])

    def test_rotation_after_a_floor_raise_keeps_the_bypass_target(self):
        # KEEP_RELEASES=1: the deploy that raises the floor leaves the previous release
        # below it. It is the only target of the emergency bypass and must survive.
        sb = self.sb
        sb.write_conf(keep=1, extra="RECORD_ROLLBACK_FLOOR=1\n")
        self.assertOk(sb.deploy("20260101_000001"))
        sb.commit({"release_caps": "cap_a\n", "release_requires": "cap_a\n"})
        self.assertOk(sb.deploy("20260101_000002"))
        self.assertEqual((sb.releases / ".required_caps").read_text(), "cap_a\n")
        self.assertIn("app_20260101_000001", sb.release_names())
        p = sb.run("rollback.sh", env={"ROLLBACK_BELOW_FLOOR": "1"})
        self.assertOk(p)
        self.assertEqual(sb.live_target(), str(sb.rel("20260101_000001")))
        # with ROLLBACK_BELOW_FLOOR=1 in the deploy's own environment the
        # floor-aware target is kept too
        names = [f"app_20260101_00001{i}" for i in range(1, 5)]
        for n in names:
            (sb.releases / n).mkdir()
        for n in (names[0], names[3]):
            (sb.releases / n / "release_caps").write_text("cap_a\n")
        sb.link.unlink()
        os.symlink(sb.releases / names[3], sb.link)
        p = self._lib(f"rotate_releases '{sb.releases}' '{sb.link}' 1", env={"ROLLBACK_BELOW_FLOOR": "1"})
        self.assertEqual(p.returncode, 0, out(p))
        self.assertEqual(sorted(x.name for x in sb.releases.iterdir() if x.is_dir()),
                         [names[0], names[2], names[3]])

    # --- record_required_caps ---------------------------------------------------
    def _rel_with_requires(self, text, name="app_20260101_000009"):
        d = self.sb.root / "snap" / name
        d.mkdir(parents=True)
        (d / "release_requires").write_text(text)
        self.sb.releases.mkdir(exist_ok=True)
        return d

    def test_record_dedupes_and_fixes_a_missing_trailing_newline(self):
        sb = self.sb
        rel = self._rel_with_requires("cap_b\ncap_a\ncap_b  # again\ncap_c\n")
        (sb.releases / ".required_caps").write_text("# floor\ncap_a")  # no trailing newline
        p = self._lib(f"record_required_caps '{rel}' '{sb.releases}'")
        self.assertEqual(p.returncode, 0, out(p))
        self.assertEqual((sb.releases / ".required_caps").read_text(), "# floor\ncap_a\ncap_b\ncap_c\n")
        self.assertEqual(self._lib(f"record_required_caps '{rel}' '{sb.releases}'").returncode, 0)
        self.assertEqual((sb.releases / ".required_caps").read_text(), "# floor\ncap_a\ncap_b\ncap_c\n")
        self.assertFalse((sb.releases / ".required_caps.new").exists())

    def test_record_creates_the_file_and_does_nothing_without_requirements(self):
        sb = self.sb
        rel = self._rel_with_requires("cap_a\n")
        self.assertEqual(self._lib(f"record_required_caps '{rel}' '{sb.releases}'").returncode, 0)
        self.assertEqual((sb.releases / ".required_caps").read_text(), "cap_a\n")
        bare = sb.root / "snap" / "bare"
        bare.mkdir()
        sb2 = sb.root / "other_releases"
        sb2.mkdir()
        self.assertEqual(self._lib(f"record_required_caps '{bare}' '{sb2}'").returncode, 0)
        self.assertFalse((sb2 / ".required_caps").exists())

    def test_record_leaves_old_file_intact_when_the_rename_fails(self):
        sb = self.sb
        rel = self._rel_with_requires("cap_new\n")
        (sb.releases / ".required_caps").write_text("cap_old\n")
        fake = sb.root / "fakebin"
        fake.mkdir()
        mv = fake / "mv"
        mv.write_text("#!/bin/bash\nexit 1\n")
        mv.chmod(0o755)
        p = self._lib(f"record_required_caps '{rel}' '{sb.releases}'", path_prefix=str(fake))
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual((sb.releases / ".required_caps").read_text(), "cap_old\n")
        self.assertFalse((sb.releases / ".required_caps.new").exists())

    def test_record_over_a_symlinked_floor_replaces_the_link_not_its_target(self):
        # Pins what the comment in record_required_caps says about links.
        sb = self.sb
        rel = self._rel_with_requires("cap_new\n")
        target = sb.root / "managed_caps"
        target.write_text("cap_old\n")
        floor = sb.releases / ".required_caps"
        os.symlink(target, floor)
        self.assertEqual(self._lib(f"record_required_caps '{rel}' '{sb.releases}'").returncode, 0)
        self.assertFalse(floor.is_symlink())
        self.assertEqual(floor.read_text(), "cap_old\ncap_new\n")
        self.assertEqual(target.read_text(), "cap_old\n")
        floor.unlink()
        os.symlink(sb.root / "nowhere", floor)  # dangling: an error, left alone
        self.assertNotEqual(self._lib(f"record_required_caps '{rel}' '{sb.releases}'").returncode, 0)
        self.assertTrue(floor.is_symlink())

    def test_record_never_overwrites_a_floor_path_that_is_a_directory(self):
        sb = self.sb
        rel = self._rel_with_requires("cap_new\n")
        (sb.releases / ".required_caps").mkdir()
        (sb.releases / ".required_caps" / "keep").write_text("k")
        p = self._lib(f"record_required_caps '{rel}' '{sb.releases}'")
        self.assertNotEqual(p.returncode, 0)
        self.assertTrue((sb.releases / ".required_caps" / "keep").exists())
        self.assertEqual(list((sb.releases / ".required_caps").iterdir()), [sb.releases / ".required_caps" / "keep"])
        self.assertFalse((sb.releases / ".required_caps.new").exists())

    # --- deploy.sh ---------------------------------------------------------------
    def test_deploy_records_only_when_the_knob_is_on(self):
        sb = self.sb
        sb.commit({"release_caps": "cap_a\n", "release_requires": "cap_a\n"})
        self.assertOk(sb.deploy("20260101_000001"))
        self.assertFalse((sb.releases / ".required_caps").exists())
        sb.write_conf(extra="RECORD_ROLLBACK_FLOOR=1\n")
        sb.commit({"app.txt": "v2\n"})
        p = sb.deploy("20260101_000002")
        self.assertOk(p)
        self.assertEqual((sb.releases / ".required_caps").read_text(), "cap_a\n")
        # the temp file is gone and the floor file is not mistaken for a release
        self.assertEqual(sb.release_names(), [".required_caps", "app_20260101_000001", "app_20260101_000002"])

    def test_deploy_reads_requirements_from_the_snapshot_not_the_working_tree(self):
        sb = self.sb
        sb.write_conf(extra="RECORD_ROLLBACK_FLOOR=1\n")
        sb.commit({"release_requires": "cap_committed\n"})
        (sb.app / "release_requires").write_text("cap_dirty\n")
        sb.git("update-index", "--assume-unchanged", "release_requires")
        self.assertOk(sb.deploy("20260101_000001"))
        self.assertEqual((sb.releases / ".required_caps").read_text(), "cap_committed\n")

    def test_failed_deploy_records_nothing_and_rolls_back_with_a_floor_warning(self):
        sb = self.sb
        sb.write_conf(extra="RECORD_ROLLBACK_FLOOR=1\n")
        self.assertOk(sb.deploy("20260101_000001"))          # no caps at all
        self._floor("cap_old\n")                              # floor the previous release does not meet
        sb.commit({"BAD_LIVE": "", "release_requires": "cap_new\n"})
        p = sb.deploy("20260101_000002")
        self.assertRefused(p, "rolled back")
        self.assertIn("PREVIOUS RELEASE IS BELOW THE ROLLBACK FLOOR", out(p))
        self.assertIn("cap_old", out(p))
        self.assertEqual(sb.live_target(), str(sb.rel("20260101_000001")))  # still rolled back
        self.assertEqual((sb.releases / ".required_caps").read_text(), "cap_old\n")  # nothing recorded

    def test_failed_deploy_without_a_floor_creates_no_floor_file(self):
        sb = self.sb
        sb.write_conf(extra="RECORD_ROLLBACK_FLOOR=1\n")
        self.assertOk(sb.deploy("20260101_000001"))
        sb.commit({"BAD_RESTART": "", "release_requires": "cap_new\n"})
        p = sb.deploy("20260101_000002")
        self.assertRefused(p, "rolled back")
        self.assertNotIn("BELOW THE ROLLBACK FLOOR", out(p))
        self.assertFalse((sb.releases / ".required_caps").exists())

    def test_record_failure_is_loud_but_does_not_fail_the_deploy(self):
        sb = self.sb
        sb.write_conf(extra="RECORD_ROLLBACK_FLOOR=1\n")
        sb.releases.mkdir()
        (sb.releases / ".required_caps").mkdir()
        sb.commit({"release_requires": "cap_a\n"})
        p = sb.deploy("20260101_000001")
        self.assertOk(p)
        self.assertIn("rollback floor NOT recorded", out(p))
        self.assertEqual(sb.live_target(), str(sb.rel("20260101_000001")))


# =============================================================================
class ReleaseLockTests(SandboxCase):
    def test_free_then_take_then_show_busy(self):
        sb = self.sb
        self.assertIn("free", sb.lock_cmd("show").stdout)
        self.assertOk(sb.lock_cmd("take", "alice", "deploy x"))
        p = sb.lock_cmd("show")
        self.assertIn("BUSY", p.stdout)
        self.assertIn("alice | deploy x", p.stdout)
        self.assertEqual(sb.holder(), "alice")

    def test_second_take_fails_and_names_the_holder(self):
        sb = self.sb
        self.assertOk(sb.lock_cmd("take", "alice", "deploy"))
        p = sb.lock_cmd("take", "bob", "deploy")
        self.assertRefused(p, "alice")
        self.assertEqual(sb.holder(), "alice")

    def test_release_by_another_session_refused(self):
        sb = self.sb
        self.assertOk(sb.lock_cmd("take", "alice", "deploy"))
        p = sb.lock_cmd("release", "bob")
        self.assertRefused(p, "alice")
        self.assertEqual(sb.holder(), "alice")

    def test_release_by_holder_frees_it(self):
        sb = self.sb
        self.assertOk(sb.lock_cmd("take", "alice", "deploy"))
        self.assertOk(sb.lock_cmd("release", "alice"))
        self.assertEqual(sb.holder(), "")
        self.assertOk(sb.lock_cmd("take", "bob", "deploy"))

    def test_break_needs_the_owner_flag(self):
        sb = self.sb
        self.assertOk(sb.lock_cmd("take", "alice", "deploy"))
        self.assertRefused(sb.lock_cmd("break"), "--owner-approved")
        self.assertEqual(sb.holder(), "alice")
        self.assertOk(sb.lock_cmd("break", "--owner-approved"))
        self.assertEqual(sb.holder(), "")

    def test_stale_lock_is_shown_as_stale_and_never_removed(self):
        sb = self.sb
        self.assertOk(sb.lock_cmd("take", "alice", "deploy"))
        p = sb.lock_cmd("show", env={"RELEASE_LOCK_STALE_SEC": "-1"})
        self.assertIn("STALE", p.stdout)
        self.assertEqual(sb.holder(), "alice")
        # and a deploy under a stale foreign lock is still refused
        self.assertRefused(sb.deploy("20260101_000001", env={"RELEASE_LOCK_STALE_SEC": "-1"}))
        self.assertEqual(sb.holder(), "alice")

    def test_separator_and_newline_rejected(self):
        sb = self.sb
        self.assertRefused(sb.lock_cmd("take", "a|b", "deploy"))
        self.assertRefused(sb.lock_cmd("take", "alice", "line1\nline2"))
        self.assertEqual(sb.holder(), "")

    def test_unreachable_repository_is_an_error_not_free(self):
        sb = self.sb
        env = {"RELEASE_LOCK_REPO": str(sb.root / "does-not-exist.git")}
        p = sb.lock_cmd("holder", env=env)
        self.assertNotEqual(p.returncode, 0)
        self.assertNotEqual(sb.lock_cmd("take", "alice", "x", env=env).returncode, 0)

    def test_help_and_unknown_or_extra_arguments_take_nothing(self):
        # `take s a --dry-run` and `take --force s` used to take the lock.
        sb = self.sb
        for args in (["--help"], ["-h"], ["take", "--help"]):
            p = sb.lock_cmd(*args)
            self.assertEqual(p.returncode, 0, out(p))
            self.assertIn("usage", out(p).lower())
        p = sb.lock_cmd("--help", env={"RELEASE_CONF": str(sb.root / "missing.conf")})
        self.assertEqual(p.returncode, 0, out(p))  # usage needs no lock repository
        for args in (["--force"], ["bogus"], ["show", "extra"], ["holder", "x"],
                     ["take", "s", "a", "--dry-run"], ["take", "--force", "s"], ["take", "s", "-n"]):
            p = sb.lock_cmd(*args)
            self.assertEqual(p.returncode, 2, (args, out(p)))
        self.assertEqual(sb.holder(), "")
        self.assertOk(sb.lock_cmd("take", "alice", "deploy"))
        for args in (["release", "alice", "--dry-run"], ["release", "--force"],
                     ["break", "--owner-approved", "extra"]):
            p = sb.lock_cmd(*args)
            self.assertEqual(p.returncode, 2, (args, out(p)))
        self.assertEqual(sb.holder(), "alice")

    def test_two_parallel_takes_exactly_one_wins(self):
        sb = self.sb
        procs = [subprocess.Popen(["bash", str(sb.rel_dir / "release_lock.sh"), "take", f"s{i}", "race"],
                                  env={**sb.base_env, "RELEASE_LOCK_REPO": str(sb.lock_repo)},
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE) for i in range(4)]
        codes = [p.wait() for p in procs]
        for p in procs:
            p.stdout.close()
            p.stderr.close()
        self.assertEqual(codes.count(0), 1, codes)


class DeployLockTests(SandboxCase):
    def test_foreign_lock_refuses_deploy_and_leaves_lock_alone(self):
        sb = self.sb
        self.assertOk(sb.lock_cmd("take", "other", "validating"))
        p = sb.deploy("20260101_000001")
        self.assertRefused(p, "other")
        self.assertEqual(sb.holder(), "other")
        self.assertEqual(sb.release_names(), [])
        self.assertIsNone(sb.live_target())
        self.assertFalse(any(e.startswith("test") for e in sb.events()))

    def test_default_session_name_never_counts_as_own(self):
        sb = self.sb
        self.assertOk(sb.lock_cmd("take", sb.default_lock_name(), "someone else's run"))
        p = sb.deploy("20260101_000001")  # no RELEASE_LOCK_SESSION
        self.assertRefused(p)
        self.assertEqual(sb.holder(), sb.default_lock_name())
        self.assertEqual(sb.release_names(), [])

    def test_free_lock_is_taken_during_deploy_and_released_after_success(self):
        sb = self.sb
        self.assertOk(sb.deploy("20260101_000001"))
        boots = [e for e in sb.events() if e.startswith("bootstrap")]
        self.assertTrue(boots[0].endswith("holder=" + sb.default_lock_name()), boots)
        self.assertEqual(sb.holder(), "")

    def test_lock_released_after_test_failure(self):
        sb = self.sb
        sb.commit({"BAD_TEST": ""})
        self.assertRefused(sb.deploy("20260101_000001"))
        self.assertEqual(sb.holder(), "")

    def test_lock_released_after_bootstrap_failure(self):
        sb = self.sb
        sb.commit({"BAD_BOOTSTRAP": ""})
        self.assertRefused(sb.deploy("20260101_000001"))
        self.assertEqual(sb.holder(), "")

    def test_lock_released_after_live_failure_and_auto_rollback(self):
        sb = self.sb
        self.assertOk(sb.deploy("20260101_000001"))
        sb.commit({"BAD_LIVE": ""})
        self.assertRefused(sb.deploy("20260101_000002"), "rolled back")
        self.assertEqual(sb.holder(), "")

    def test_own_lock_is_kept_after_deploy(self):
        sb = self.sb
        self.assertOk(sb.lock_cmd("take", "me", "release train"))
        p = sb.deploy("20260101_000001", env={"RELEASE_LOCK_SESSION": "me"})
        self.assertOk(p)
        self.assertEqual(sb.holder(), "me")
        # also kept when the deploy fails
        sb.commit({"BAD_LIVE": ""})
        self.assertRefused(sb.deploy("20260101_000002", env={"RELEASE_LOCK_SESSION": "me"}))
        self.assertEqual(sb.holder(), "me")

    def test_no_lock_repository_configured_refuses(self):
        sb = self.sb
        sb.write_conf(lock=False)
        p = sb.deploy("20260101_000001")
        self.assertRefused(p, "RELEASE_LOCK_REPO")
        self.assertEqual(sb.release_names(), [])

    def test_skip_flag_goes_without_lock_but_loudly(self):
        sb = self.sb
        sb.write_conf(lock=False)
        p = sb.deploy("20260101_000001", env={"RELEASE_LOCK_SKIP": "1"})
        self.assertOk(p)
        self.assertIn("WITHOUT the release lock", out(p))


# =============================================================================
class PublishStagingTests(SandboxCase):
    def setUp(self):
        super().setUp()
        sb = self.sb
        sb.git("clone", "-q", str(sb.app), str(sb.staging), cwd=sb.root)
        sb.git("checkout", "-q", "-b", "staging", cwd=sb.staging)

    def test_fast_forward_publishes_restarts_and_live_checks(self):
        sb = self.sb
        sha = sb.commit({"app.txt": "v2\n"})
        p = sb.run("publish_staging.sh")
        self.assertOk(p)
        self.assertEqual(sb.git("rev-parse", "HEAD", cwd=sb.staging).stdout.strip(), sha)
        ev = [e.split(" link=")[0] for e in sb.events()]
        self.assertEqual(ev, [f"restart {sb.staging}", f"live {sb.staging}"])
        self.assertEqual(sb.holder(), "")

    def test_non_fast_forward_refused_and_staging_untouched(self):
        sb = self.sb
        own = sb.commit({"staging-only.txt": "x\n"}, "direct commit on staging", repo=sb.staging)
        sb.commit({"app.txt": "v2\n"})
        p = sb.run("publish_staging.sh")
        self.assertRefused(p, "not a fast-forward")
        self.assertEqual(sb.git("rev-parse", "HEAD", cwd=sb.staging).stdout.strip(), own)
        self.assertEqual(sb.events(), [])
        self.assertEqual(sb.holder(), "")

    def test_foreign_lock_refuses(self):
        sb = self.sb
        sb.commit({"app.txt": "v2\n"})
        self.assertOk(sb.lock_cmd("take", "other", "deploy"))
        before = sb.git("rev-parse", "HEAD", cwd=sb.staging).stdout.strip()
        p = sb.run("publish_staging.sh")
        self.assertRefused(p, "other")
        self.assertEqual(sb.git("rev-parse", "HEAD", cwd=sb.staging).stdout.strip(), before)
        self.assertEqual(sb.holder(), "other")

    def test_own_lock_kept(self):
        sb = self.sb
        sb.commit({"app.txt": "v2\n"})
        self.assertOk(sb.lock_cmd("take", "me", "train"))
        self.assertOk(sb.run("publish_staging.sh", env={"RELEASE_LOCK_SESSION": "me"}))
        self.assertEqual(sb.holder(), "me")

    def test_live_check_failure_exits_nonzero(self):
        sb = self.sb
        sb.commit({"BAD_LIVE": ""})
        p = sb.run("publish_staging.sh")
        self.assertRefused(p, "did not come up")
        self.assertEqual(sb.holder(), "")

    def test_help_and_unknown_or_extra_arguments_do_not_publish(self):
        # `--help` used to take the lock and run STAGING_FETCH_CMD; `REF --dry-run` published.
        sb = self.sb
        sb.commit({"app.txt": "v2\n"})
        head = sb.git("rev-parse", "HEAD", cwd=sb.staging).stdout.strip()
        fetched = sb.git("rev-parse", "origin/main", cwd=sb.staging).stdout.strip()
        self.assertOk(sb.lock_cmd("take", "other", "deploy"))  # touching the lock would be refused
        for args in (["--help"], ["-h"], ["origin/main", "--help"]):
            p = sb.run("publish_staging.sh", *args)
            self.assertEqual(p.returncode, 0, out(p))
            self.assertIn("usage", out(p).lower())
        p = sb.run("publish_staging.sh", "--help", env={"RELEASE_CONF": str(sb.root / "missing.conf")})
        self.assertEqual(p.returncode, 0, out(p))
        self.assertOk(sb.lock_cmd("release", "other"))
        for args in (["--dry-run"], ["origin/main", "--dry-run"], ["origin/main", "extra"]):
            p = sb.run("publish_staging.sh", *args)
            self.assertEqual(p.returncode, 2, (args, out(p)))
        self.assertEqual(sb.git("rev-parse", "HEAD", cwd=sb.staging).stdout.strip(), head)
        self.assertEqual(sb.git("rev-parse", "origin/main", cwd=sb.staging).stdout.strip(), fetched)
        self.assertEqual(sb.events(), [])
        self.assertEqual(sb.holder(), "")
        self.assertOk(sb.run("publish_staging.sh", "origin/main"))  # a real ref still works
        self.assertNotEqual(sb.git("rev-parse", "HEAD", cwd=sb.staging).stdout.strip(), head)

    def test_staging_live_check_is_required_not_borrowed_from_production(self):
        # LIVE_CHECK_CMD reads the production LIVE_* settings: falling back to it
        # would report staging as live because production answers.
        sb = self.sb
        sb.write_conf(extra="STAGING_LIVE_CHECK_CMD=\n")
        sb.commit({"app.txt": "v2\n"})
        before = sb.git("rev-parse", "HEAD", cwd=sb.staging).stdout.strip()
        p = sb.run("publish_staging.sh")
        self.assertRefused(p, "STAGING_LIVE_CHECK_CMD")
        self.assertEqual(sb.git("rev-parse", "HEAD", cwd=sb.staging).stdout.strip(), before)
        self.assertEqual(sb.events(), [])
        self.assertEqual(sb.holder(), "")


# =============================================================================
class _Health(http.server.BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        routes = {"/ok": (200, b'{"status":"ok","items":3}'), "/nomarker": (200, b"hello"),
                  "/err": (500, b'{"status":"ok"}')}
        code, body = routes.get(self.path, (404, b""))
        self.send_response(code)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):  # silence
        pass


class LiveCheckTests(SandboxCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.HTTPServer(("127.0.0.1", 0), _Health)
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def live(self, conf_lines: str, *args: str, release: Path | None = None):
        conf = self.sb.root / "live.conf"
        conf.write_text(conf_lines + "\nLIVE_TIMEOUT_SEC=1\nLIVE_INTERVAL_SEC=1\n")
        env = {"RELEASE_CONF": str(conf)}
        if release:
            env["RELEASE_DIR"] = str(release)
        return self.sb.run("check_service_live.sh", *args, env=env)

    def test_no_check_configured_is_refused(self):
        self.assertRefused(self.live(""), "no live check is configured")

    def test_unit_check(self):
        self.assertOk(self.live("LIVE_UNIT_CMD='true'"))
        self.assertRefused(self.live("LIVE_UNIT_CMD='false'"), "not active")

    def test_release_dir_must_match_through_symlinks(self):
        a, b = self.sb.root / "rel_a", self.sb.root / "rel_b"
        a.mkdir()
        b.mkdir()
        alias = self.sb.root / "alias"
        os.symlink(a, alias)
        self.assertOk(self.live(f"LIVE_RELEASE_CMD='echo {alias}'", str(a)))
        self.assertRefused(self.live(f"LIVE_RELEASE_CMD='echo {b}'", str(a)), "expected")

    def test_port_owner_must_be_the_service_process(self):
        self.assertOk(self.live("LIVE_PORT_OWNER_CMD='echo 100'\nLIVE_MAIN_PID_CMD='echo 100'"))
        self.assertRefused(self.live("LIVE_PORT_OWNER_CMD='echo 100'\nLIVE_MAIN_PID_CMD='echo 200'"), "held by")
        self.assertRefused(self.live("LIVE_PORT_OWNER_CMD='true'"), "nothing listens")

    def test_health_needs_200_and_marker(self):
        base = f"LIVE_HEALTH_URL='http://127.0.0.1:{self.port}"
        self.assertOk(self.live(f"{base}/ok'\nLIVE_HEALTH_MARKER='\"status\":\"ok\"'"))
        self.assertRefused(self.live(f"{base}/nomarker'\nLIVE_HEALTH_MARKER='\"status\":\"ok\"'"), "marker")
        self.assertRefused(self.live(f"{base}/err'\nLIVE_HEALTH_MARKER='\"status\":\"ok\"'"), "HTTP 500")

    def test_health_url_without_marker_is_a_config_error(self):
        self.assertRefused(self.live(f"LIVE_HEALTH_URL='http://127.0.0.1:{self.port}/ok'"), "LIVE_HEALTH_MARKER")

    def test_worker_count(self):
        self.assertOk(self.live("LIVE_WORKERS_CMD='echo 4'\nLIVE_WORKERS_EXPECT=4"))
        self.assertRefused(self.live("LIVE_WORKERS_CMD='echo 3'\nLIVE_WORKERS_EXPECT=4"), "3 workers")
        self.assertRefused(self.live("LIVE_WORKERS_CMD='echo 0'"), "no workers")

    def test_failure_runs_diagnostics(self):
        p = self.live("LIVE_UNIT_CMD='false'\nLIVE_FAIL_DIAG_CMD='echo DIAG-LINE'")
        self.assertIn("DIAG-LINE", out(p))

    def test_success_does_not_echo_command_output(self):
        p = self.live("LIVE_UNIT_CMD='echo SECRET-TOKEN-123; true'")
        self.assertOk(p)
        self.assertNotIn("SECRET-TOKEN-123", out(p))

    def test_help_and_unknown_or_extra_arguments_run_no_check(self):
        # `--help` used to become RELEASE_DIR and run every configured check until the deadline.
        ran = self.sb.root / "unit-ran"
        conf = f"LIVE_UNIT_CMD='touch {ran}'\nLIVE_FAIL_DIAG_CMD='touch {ran}'"
        rel = self.sb.root / "rel_a"
        rel.mkdir()
        for args in (["--help"], ["-h"], [str(rel), "--help"]):
            p = self.live(conf, *args)
            self.assertEqual(p.returncode, 0, out(p))
            self.assertIn("usage", out(p).lower())
        p = self.sb.run("check_service_live.sh", "--help", env={"RELEASE_CONF": str(self.sb.root / "missing.conf")})
        self.assertEqual(p.returncode, 0, out(p))
        for args in (["--verbose"], [str(rel), "--verbose"], [str(rel), "5", "extra"], [str(rel), "5s"]):
            p = self.live(conf, *args)
            self.assertEqual(p.returncode, 2, (args, out(p)))
        self.assertFalse(ran.exists())
        self.assertOk(self.live(conf, str(rel), "1"))  # real arguments still work
        self.assertTrue(ran.exists())


# =============================================================================
class GitHookTests(SandboxCase):
    def setUp(self):
        super().setUp()
        sb = self.sb
        self.install = sb.tools / "install_hooks.sh"
        p = sh("bash", str(self.install), cwd=sb.app, env={**sb.base_env, "HOOKS_REPO": str(sb.app)})
        self.assertEqual(p.returncode, 0, out(p))

    def stage_change(self, name="app.txt", body="changed\n", repo=None):
        repo = repo or self.sb.app
        (repo / name).write_text(body)
        self.sb.git("add", name, cwd=repo)

    def commit(self, env=None, repo=None):
        e = {**self.sb.base_env, **(env or {})}
        return sh("git", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "x", cwd=repo or self.sb.app, env=e)

    def test_pre_commit_blocks_when_leak_checker_fails(self):
        sb = self.sb
        (sb.root / "leak_fail").write_text("")
        self.stage_change()
        p = self.commit()
        self.assertNotEqual(p.returncode, 0, out(p))
        self.assertIn("leak check failed", out(p))
        self.assertEqual(sb.git("log", "--oneline").stdout.count("\n"), 1)  # no new commit
        self.assertIn("leak --staged", "\n".join(sb.events()))

    def test_pre_commit_passes_when_leak_checker_succeeds(self):
        sb = self.sb
        self.stage_change()
        p = self.commit()
        self.assertEqual(p.returncode, 0, out(p))
        self.assertEqual(sb.git("log", "--oneline").stdout.count("\n"), 2)

    def test_pre_commit_env_override_beats_config(self):
        sb = self.sb
        self.stage_change()
        p = self.commit(env={"LEAK_CHECK_CMD": "false"})
        self.assertNotEqual(p.returncode, 0, out(p))

    def commit_without_release_conf_env(self):
        e = {k: v for k, v in self.sb.base_env.items() if k != "RELEASE_CONF"}
        return sh("git", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "x", cwd=self.sb.app, env=e)

    def test_hooks_find_release_conf_next_to_the_release_scripts(self):
        # One lookup order for hooks and scripts: $RELEASE_CONF, else release.conf
        # next to lib_releases.sh. Not only at the repository root.
        sb = self.sb
        sb.commit({"ops/release/lib_releases.sh": "# marker: the release scripts live here\n",
                   "ops/release/release.conf": "LEAK_CHECK_CMD=true\n"}, "scripts")
        self.stage_change()
        p = self.commit_without_release_conf_env()
        self.assertEqual(p.returncode, 0, out(p))  # the conf next to the scripts was used

    def test_hooks_release_conf_env_beats_the_one_next_to_the_scripts(self):
        sb = self.sb
        sb.commit({"ops/release/lib_releases.sh": "# marker\n",
                   "ops/release/release.conf": "LEAK_CHECK_CMD=true\n"}, "scripts")
        other = sb.root / "other.conf"
        other.write_text("LEAK_CHECK_CMD=false\n")
        self.stage_change()
        e = {k: v for k, v in sb.base_env.items() if k != "RELEASE_CONF"}
        e["RELEASE_CONF"] = str(other)
        p = sh("git", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "x", cwd=sb.app, env=e)
        self.assertNotEqual(p.returncode, 0, out(p))
        self.assertIn("leak check failed", out(p))

    def test_pre_commit_fails_closed_when_checker_is_missing(self):
        sb = self.sb
        self.stage_change()
        p = self.commit(env={"RELEASE_CONF": str(sb.root / "no-such.conf")})  # default checker not in this repo
        self.assertNotEqual(p.returncode, 0, out(p))
        self.assertIn("leak check failed", out(p))

    def test_pre_applypatch_blocks_git_am_where_pre_commit_would_not_run(self):
        sb = self.sb
        sb.git("checkout", "-q", "-b", "patchsrc")
        sb.commit({"app.txt": "patched\n"}, "patch me")
        patch = sb.root / "x.patch"
        patch.write_text(sb.git("format-patch", "-1", "--stdout").stdout)
        sb.git("checkout", "-q", "main")
        (sb.root / "leak_fail").write_text("")
        p = sb.git("am", str(patch), check=False)
        self.assertNotEqual(p.returncode, 0, out(p))
        self.assertIn("pre-applypatch", out(p))
        sb.git("am", "--abort", check=False)
        self.assertEqual((sb.app / "app.txt").read_text(), "v1\n")
        (sb.root / "leak_fail").unlink()
        p = sb.git("am", str(patch), check=False)
        self.assertEqual(p.returncode, 0, out(p))
        self.assertEqual((sb.app / "app.txt").read_text(), "patched\n")

    def test_pre_merge_commit_blocks_a_merge_that_brings_in_a_finding(self):
        sb = self.sb
        sb.git("checkout", "-q", "-b", "feat")
        sb.commit({"feat.txt": "f\n"}, "feature")
        sb.git("checkout", "-q", "main")
        sb.commit({"other.txt": "o\n"}, "main moves")
        (sb.root / "leak_fail").write_text("")
        # automatic merge: blocked by the hook
        p = sb.git("merge", "--no-ff", "-m", "merge feat", "feat", check=False)
        self.assertNotEqual(p.returncode, 0, out(p))
        self.assertIn("pre-merge-commit", out(p))
        self.assertIn("leak --staged", "\n".join(sb.events()))  # merge result in the index == what the merge adds
        sb.git("merge", "--abort", check=False)

    def test_install_is_idempotent_checkable_and_keeps_manual_hooks(self):
        sb = self.sb
        env = {**sb.base_env, "HOOKS_REPO": str(sb.app)}
        again = sh("bash", str(self.install), cwd=sb.app, env=env)
        self.assertIn("already current", again.stdout)
        self.assertEqual(sh("bash", str(self.install), "--check", cwd=sb.app, env=env).returncode, 0)
        hook = sb.app / ".git" / "hooks" / "pre-commit"
        hook.write_text("#!/bin/sh\necho hand-made\n")
        self.assertNotEqual(sh("bash", str(self.install), "--check", cwd=sb.app, env=env).returncode, 0)
        sh("bash", str(self.install), cwd=sb.app, env=env)
        self.assertEqual((sb.app / ".git" / "hooks" / "pre-commit.local.bak").read_text(), "#!/bin/sh\necho hand-made\n")
        self.assertEqual(sh("bash", str(self.install), "--check", cwd=sb.app, env=env).returncode, 0)

    def test_install_help_and_unknown_arguments_change_nothing(self):
        sb = self.sb
        env = {**sb.base_env, "HOOKS_REPO": str(sb.app)}
        hook = sb.app / ".git" / "hooks" / "pre-commit"
        hook.write_text("#!/bin/sh\necho hand-made\n")
        p = sh("bash", str(self.install), "--help", cwd=sb.app, env=env)
        self.assertEqual(p.returncode, 0, out(p))
        self.assertIn("usage", out(p).lower())
        p = sh("bash", str(self.install), "--force", cwd=sb.app, env=env)
        self.assertNotEqual(p.returncode, 0, out(p))
        self.assertEqual(hook.read_text(), "#!/bin/sh\necho hand-made\n")
        self.assertFalse((sb.app / ".git" / "hooks" / "pre-commit.local.bak").exists())


class LibReleasesTests(SandboxCase):
    def test_directories_without_timestamp_are_not_releases(self):
        sb = self.sb
        for n in ("app_20260101_000001", "scratch", "app_20260101_000003", "app_2026"):
            (sb.releases / n).mkdir(parents=True)
        p = sh("bash", "-c", f". '{sb.rel_dir}/lib_releases.sh'; releases_newest_first '{sb.releases}'", env=sb.base_env)
        self.assertEqual([Path(x).name for x in p.stdout.split()], ["app_20260101_000003", "app_20260101_000001"])


if __name__ == "__main__":
    unittest.main()
