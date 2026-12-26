"""Exercise cancellation around setup, without live processes or keys."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import gateway
import live
import runner
from runner import Blocked
from test_pilots import prepare
from workspace import Repository


class Deadlines(unittest.TestCase):
    def test_timed_out_setup_never_starts_a_subprocess(self):
        def stale():
            raise Blocked("time limit")

        with tempfile.TemporaryDirectory() as tmp, patch("subprocess.Popen") as proc:
            root = Path(tmp).resolve()
            with self.assertRaises(Blocked):
                live.build(root, stale, b"// fixture")
            with self.assertRaises(Blocked):
                Repository(root, 6, remain=stale)
            with self.assertRaises(Blocked):
                runner.tracked("HEAD", stale)
            proc.assert_not_called()

    @unittest.skipUnless(sys.platform == "darwin", "native client preparation on macOS")
    def test_deadline_during_client_preparation_prevents_launch(self):
        from contextlib import contextmanager
        import time
        w = prepare(self, 6)
        moment = [time.monotonic()]
        deadline = moment[0] + 1
        original = runner.environment

        @contextmanager
        def delayed(*args, **kwargs):
            with original(*args, **kwargs) as env:
                moment[0] += 5
                yield env

        with patch("runner.environment", delayed), patch("gateway.time.monotonic", side_effect=lambda: moment[0]), \
                patch("runner.execute", return_value=(1, b"")) as invoke, patch("gateway.endpoint") as endpoint:
            endpoint.return_value.__enter__.return_value.server_port = 8123
            with self.assertRaises(Blocked):
                gateway.drive(w, gateway.Script({}), "gpt-6.3-astra", "medium", 1,
                              profile=(runner.HERE / "mock.sb").read_text(), deadline=deadline)
            self.assertGreater(moment[0], deadline)
            invoke.assert_not_called()

    def test_one_git_batch_is_reused_across_fresh_homes(self):
        import subprocess
        with patch("subprocess.Popen", wraps=subprocess.Popen) as start:
            resources = runner.tracked("HEAD")
            for _ in range(3):
                with runner.environment(resources) as (_, env):
                    self.assertTrue(Path(env["CODEX_HOME"], "AGENTS.md").is_file())
            self.assertEqual(len([c for c in start.call_args_list if "cat-file" in c.args[0]]), 1)

    def test_ci_rejects_live_work_before_preparation(self):
        from budget import Policy, preview
        from test_budget import SAMPLE
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            config = root / "settings"
            config.write_bytes(SAMPLE)
            config.chmod(0o600)
            policy = Policy.load(config)
            approval = preview(policy, live.settings(6, policy))
            # Exercise each guard independently on every host.
            for platform, ci in (("linux", ""), ("darwin", "true")):
                with self.subTest(platform=platform, ci=ci), patch("live.sys", platform=platform), \
                        patch.dict(os.environ, {"CI": ci}), patch("live.settings") as plan, \
                        patch("live.build") as build, patch("live.transmit") as send:
                    with self.assertRaises(Blocked):
                        live.submit(root, policy, 6, approval)
                    plan.assert_not_called()
                    build.assert_not_called()
                    send.assert_not_called()

    @unittest.skipUnless(sys.platform == "darwin" and not os.environ.get("CI"), "local macOS preflight")
    def test_slow_initial_git_check_cannot_restart_the_case_clock(self):
        import time
        from budget import Policy, preview
        from test_budget import SAMPLE
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            config = root / "settings"
            config.write_bytes(SAMPLE.replace(b"max_seconds = 180", b"max_seconds = 5"))
            config.chmod(0o600)
            policy = Policy.load(config)
            approval = preview(policy, live.settings(6, policy))
            clock = [time.monotonic()]

            def slow(*args, **kwargs):
                clock[0] += 6
                return ""

            with patch("live.git", side_effect=slow) as inspect, patch("live.build") as build, \
                    patch("live.transmit") as send, patch("time.monotonic", side_effect=lambda: clock[0]), \
                    patch("live.drive", side_effect=Blocked("no client")):
                with self.assertRaises(Blocked):
                    live.main(["run", "--case", "6", "--approve", approval], root, config)
                inspect.assert_called_once()
                build.assert_not_called()
                send.assert_not_called()

    @unittest.skipUnless(sys.platform == "darwin" and not os.environ.get("CI"), "local macOS preflight")
    def test_expiry_precedes_second_git_call(self):
        from budget import Policy, preview
        from test_budget import SAMPLE
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            config = root / "settings"
            config.write_bytes(SAMPLE)
            config.chmod(0o600)
            policy = Policy.load(config)
            issued = 1801440000 + 600
            plan = live.settings(6, policy)
            with patch("time.time", return_value=issued) as clock:
                code = preview(policy, plan)
                clock.return_value += 899

                def slow_revision(*args):
                    clock.return_value += 2
                    return plan["revision"]

                with patch("live.revision", side_effect=slow_revision) as revision, \
                        patch("live.git", return_value="") as status, patch("live.build") as build, \
                        self.assertRaises(Blocked):
                    live.main(["run", "--case", "6", "--approve", code], root, config)
                revision.assert_called_once()
                status.assert_not_called()
                build.assert_not_called()
