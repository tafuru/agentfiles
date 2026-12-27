"""Drive the same URLSession with a test-only scheme, no Keychain or network."""
import fcntl
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from budget import Blocked, Budget, Policy, balance, digest, encode, preview, replace, transmit
from test_budget import SAMPLE


@unittest.skipUnless(sys.platform == "darwin", "macOS transport")
class Transport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name).resolve()
        cls.sender = cls.root / "sender"
        subprocess.run(["/usr/bin/swiftc", "-D", "SYNTHETIC", str(Path(__file__).with_name("Transport.swift")),
                        "-o", cls.sender], check=True, timeout=90)
        config = cls.root / "config"
        config.write_bytes(SAMPLE)
        config.chmod(0o600)
        cls.policy = Policy.load(config)

    def invoke(self, body=b"{}", mode="ok"):
        result = subprocess.run([self.sender, self.root, mode], input=body, capture_output=True, timeout=5)
        self.assertEqual(result.stderr, b"")
        return result.returncode, result.stdout

    def test_closed_without_matching_reservation(self):
        self.assertEqual(self.invoke(), (1, b""))
        for change in ({"pid": 1}, {"pid": os.getpid() + 1}, {"expires": 1},
                       {"endpoint": "other"}, {"body": "bad"}):
            with self.subTest(change=change), Budget(self.root, self.policy, {}, preview(self.policy, {})) as b:
                def tamper(op, payload, path):
                    entry = dict(json.loads(path.read_bytes()), **change)
                    replace(path, encode(entry))
                    b.save(digest(encode(entry)))
                    return self.invoke()
                self.assertEqual(b.transfer("count", {}, 1000, tamper), (1, b""))

    def test_consumes_once_before_auth(self):
        with Budget(self.root, self.policy, {}, preview(self.policy, {})) as b:
            def submit(op, payload, path):
                self.assertEqual(self.invoke(b'{"changed":1}'), (1, b""))
                self.assertEqual(self.invoke(), (0, b"synthetic"))
                self.assertEqual(self.invoke(), (1, b""))
            b.transfer("count", {}, 1000, submit)

    def test_cancel_during_keychain_lookup(self):
        with Budget(self.root, self.policy, {}, preview(self.policy, {})) as b:
            def interrupted(op, payload, path):
                log = self.root / "received"
                log.unlink(missing_ok=True)
                with subprocess.Popen([self.sender, self.root, "pause"], stdin=subprocess.PIPE,
                                      stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
                    proc.stdin.write(encode(payload))
                    proc.stdin.close()
                    self.assertEqual(proc.stdout.read(6), b"lookup")
                    b.revoke()
                    self.assertEqual(proc.wait(timeout=5), 1)
                    self.assertEqual(proc.stdout.read(), b"")
                    self.assertFalse(log.exists())
            b.transfer("count", {}, 1000, interrupted)

    def test_credential_failures_stop_before_network(self):
        for mode, code in (("keychain", 2), ("format", 10)):
            with self.subTest(mode=mode), Budget(self.root, self.policy, {}, preview(self.policy, {})) as b:
                def submit(op, payload, path):
                    log = self.root / "received"
                    log.unlink(missing_ok=True)
                    self.assertEqual(self.invoke(b"{}", mode), (code, b""))
                    self.assertFalse(log.exists())
                b.transfer("count", {}, 1000, submit)
                self.assertEqual(b.calls, 1)

    def test_single_receiver_no_redirect_timeout_echo_or_oversize(self):
        for mode, code in (("ok", 0), ("redirect", 14), ("timeout", 3), ("echo", 3), ("large", 15),
                           ("401", 11), ("403", 12), ("429", 13), ("500", 14)):
            with self.subTest(mode=mode), Budget(self.root, self.policy, {}, preview(self.policy, {})) as b:
                def submit(op, payload, path):
                    log = self.root / "received"
                    log.unlink(missing_ok=True)
                    result = subprocess.run([self.sender, self.root, mode], input=encode(payload),
                                            capture_output=True, timeout=8)
                    self.assertEqual(result.returncode, code)
                    self.assertEqual(result.stdout, b"synthetic" if mode == "ok" else b"")
                    self.assertEqual(result.stderr, b"")
                    self.assertEqual(log.read_text(), "/v1/responses")
                    self.assertEqual(self.invoke(encode(payload)), (1, b""))
                b.transfer("generate", {"data": "x"*100000}, 1000, submit)

    def test_consent_expires_during_lookup(self):
        with Budget(self.root, self.policy, {}, preview(self.policy, {})) as b:
            log = self.root / "received"
            log.unlink(missing_ok=True)
            b.expiry = int(time.time()) + 2

            def delayed(op, payload, path):
                result = subprocess.run([self.sender, self.root, "expire"], input=encode(payload),
                                        capture_output=True, timeout=5)
                self.assertEqual((result.returncode, result.stdout), (1, b""))
                self.assertFalse(log.exists())
            b.transfer("count", {}, 1000, delayed)

    def test_crash_after_acceptance_holds_usage_and_forbids_replay(self):
        child = """
import os, subprocess, sys
from pathlib import Path
from budget import Budget, Policy, encode
root, approval, phase = sys.argv[1:]
root = Path(root)
policy = Policy.load(root / 'config')
with Budget(root, policy, {}, approval) as b:
    def accept(op, payload, path):
        if op != phase:
            return dict(object="response.input_tokens", input_tokens=1000)
        result = subprocess.run([root / 'sender', root], input=encode(payload), capture_output=True, timeout=5)
        if result.returncode or result.stdout != b'synthetic':
            os._exit(78)
        os._exit(77)
    b.request({}, accept)
"""
        for op, hold, endpoint in (("count", 1000, "/v1/responses/input_tokens"),
                                   ("generate", 101000, "/v1/responses")):
            log = self.root / "received"
            log.unlink(missing_ok=True)
            code = preview(self.policy, {})
            previous = balance(self.root)
            result = subprocess.run([sys.executable, "-B", "-c", child, self.root, code, op],
                                    cwd=Path(__file__).parent, capture_output=True, timeout=10,
                                    env={"PATH": "/usr/bin:/bin"})
            self.assertEqual(result.returncode, 77)
            self.assertEqual(balance(self.root) - previous, hold)
            self.assertEqual(self.invoke(), (1, b""))
            with self.assertRaises(Blocked), Budget(self.root, self.policy, {}, code):
                self.fail()
            with Budget(self.root, self.policy, {}, preview(self.policy, {})) as restarted:
                self.assertEqual(restarted.total, previous + hold)
                self.assertFalse(restarted.ticket.exists())
            self.assertEqual(log.read_text(), endpoint)

    def reset_gate(self):
        for name in ("before", "checked", "consume", "lookup", "proceed", "calling", "resumed", "received"):
            (self.root / name).unlink(missing_ok=True)

    def await_marker(self, name):
        deadline = time.monotonic() + 5
        while not (self.root / name).exists():
            if time.monotonic() >= deadline:
                self.fail("Helper did not reach " + name)
            time.sleep(0.01)

    def test_revocation_and_dispatch_are_serialized(self):
        for phase in ("before", "checked"):
            self.reset_gate()
            with self.subTest(phase=phase), Budget(self.root, self.policy, {}, preview(self.policy, {})) as b:
                def send(op, payload, ticket):
                    with subprocess.Popen([self.sender, self.root, phase], stdin=subprocess.PIPE,
                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as proc:
                        proc.stdin.write(encode(payload))
                        proc.stdin.close()
                        self.await_marker(phase)
                        self.assertFalse((self.root / "calling").exists())
                        if phase == "before":
                            b.revoke()
                            (self.root / "proceed").touch()
                            self.assertEqual(proc.wait(timeout=5), 1)
                            for name in ("calling", "resumed", "received"):
                                self.assertFalse((self.root / name).exists())
                            return

                        waiting = threading.Event()
                        acquired = []
                        lock = fcntl.flock

                        def observe(fd, flags):
                            try:
                                lock(fd, flags | fcntl.LOCK_NB)
                            except BlockingIOError:
                                waiting.set()
                                lock(fd, flags)
                            acquired.append((self.root / "resumed").exists())

                        with ThreadPoolExecutor(1) as pool, patch("fcntl.flock", side_effect=observe):
                            revoke = pool.submit(b.revoke)
                            try:
                                self.assertTrue(waiting.wait(2))
                                self.assertFalse(revoke.done())
                                self.assertTrue(b.active.exists())
                            finally:
                                (self.root / "proceed").touch()
                            revoke.result(timeout=5)
                        self.assertEqual(acquired, [True])
                        self.assertFalse(b.active.exists())
                        self.assertEqual(proc.wait(timeout=5), 0)
                        self.assertTrue((self.root / "calling").exists())
                        self.assertEqual((self.root / "received").read_text(), "/v1/responses")

                b.transfer("generate", {}, 1000, send)

    def test_restart_during_dispatch_preserves_approval_and_hold(self):
        # A broker crash releases the writer lock while the helper still
        # owns the dispatch lock. Represent the surviving helper with a
        # separate open file description, without leaving an orphan process.
        previous = balance(self.root)
        with Budget(self.root, self.policy, {}, preview(self.policy, {})) as b:
            b.transfer("generate", {}, 1000, lambda *args: None)
        code = preview(self.policy, {})
        snapshot = b.path.read_bytes()
        with (self.root / "usage" / "dispatch.lock").open("rb") as holder:
            fcntl.flock(holder, fcntl.LOCK_EX)
            with self.assertRaises(BlockingIOError), Budget(self.root, self.policy, {}, code):
                self.fail("A previous dispatch still owns the lease")
            self.assertEqual(b.path.read_bytes(), snapshot)
        with Budget(self.root, self.policy, {}, code) as fresh:
            self.assertEqual(fresh.total, previous + 1000)

    def test_supervisor_reaps_paused_helper_during_revocation_or_expiry(self):
        start = subprocess.Popen
        for cause in ("cancel", "expiry"):
            self.reset_gate()
            with self.subTest(cause=cause), Budget(self.root, self.policy, {}, preview(self.policy, {})) as b:
                def launch(cmd, **kwargs):
                    return start([*cmd, self.root, "checked"], **kwargs)

                def send(op, body, ticket):
                    return transmit(b, self.sender, op, body, ticket)

                with ThreadPoolExecutor(2) as pool, patch("subprocess.Popen", side_effect=launch):
                    pending = pool.submit(b.transfer, "generate", {}, 1000, send)
                    self.await_marker("checked")
                    if cause == "cancel":
                        pool.submit(b.revoke).result(timeout=3)
                    else:
                        b.deadline = time.monotonic() - 1
                    with self.assertRaises(Blocked):
                        pending.result(timeout=3)
                self.assertFalse((self.root / "calling").exists())
                self.assertFalse((self.root / "received").exists())
            with Budget(self.root, self.policy, {}, preview(self.policy, {})):
                pass

    def test_ticket_check_and_consumption_share_the_dispatch_lock(self):
        for holder in ("broker", "helper"):
            self.reset_gate()
            with self.subTest(holder=holder), Budget(self.root, self.policy, {}, preview(self.policy, {})) as b:
                def send(op, payload, ticket):
                    original = ticket.read_bytes()
                    with (ticket.parent / "dispatch.lock").open("rb") as lock:
                        if holder == "broker":
                            fcntl.flock(lock, fcntl.LOCK_EX)
                            self.assertEqual(self.invoke(), (1, b""))
                            self.assertEqual(ticket.read_bytes(), original)
                            for name in ("lookup", "calling", "received"):
                                self.assertFalse((self.root / name).exists())
                        else:
                            with subprocess.Popen([self.sender, self.root, "consume"], stdin=subprocess.PIPE,
                                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as proc:
                                proc.stdin.write(encode(payload))
                                proc.stdin.close()
                                self.await_marker("consume")
                                try:
                                    self.assertEqual(ticket.read_bytes(), original)
                                    self.assertFalse((self.root / "lookup").exists())
                                    with self.assertRaises(BlockingIOError):
                                        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                                finally:
                                    (self.root / "proceed").touch()
                                self.assertEqual(proc.wait(timeout=5), 0)
                            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    if holder == "broker":
                        self.assertEqual(self.invoke(), (0, b"synthetic"))
                    self.assertFalse(ticket.exists())
                    self.assertTrue((self.root / "lookup").exists())
                    self.assertEqual((self.root / "received").read_text(), "/v1/responses")

                b.transfer("generate", {}, 1000, send)

    def test_parent_exit_after_lookup_prevents_dispatch_with_a_valid_lease(self):
        # The helper inherits the broker's output pipe. EOF lets the test
        # wait for the helper even after its broker has exited abruptly.
        self.reset_gate()
        broker = """
import os, subprocess, sys, time
from pathlib import Path
from budget import Budget, Policy, encode
root = Path(sys.argv[1])
with Budget(root, Policy.load(root / 'config'), {}, sys.argv[2]) as b:
    def start(op, body, ticket):
        child = subprocess.Popen([root / 'sender', root, 'before'], stdin=subprocess.PIPE)
        child.stdin.write(encode(body))
        child.stdin.close()
        until = time.monotonic() + 4
        while time.monotonic() < until and child.poll() is None:
            if (root / 'before').exists():
                os._exit(77)
            time.sleep(0.01)
        os._exit(78)
    b.transfer("generate", {}, 1000, start)
"""
        before = balance(self.root)
        with subprocess.Popen([sys.executable, "-B", "-c", broker, self.root, preview(self.policy, {})],
                              cwd=Path(__file__).parent, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              env={"PATH": "/usr/bin:/bin"}) as proc:
            self.assertEqual(proc.wait(timeout=6), 77)
            self.assertTrue((self.root / "lookup").exists())
            self.assertTrue((self.root / "usage" / "active").exists())
            (self.root / "proceed").touch()
            self.assertEqual(proc.communicate(timeout=5)[0], b"")
        for name in ("calling", "resumed", "received"):
            self.assertFalse((self.root / name).exists())
        self.assertEqual(balance(self.root), before + 1000)
