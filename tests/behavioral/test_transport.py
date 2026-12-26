"""Drive the same URLSession with a test-only scheme, no Keychain or network."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from budget import Budget, Policy, digest, encode, preview, replace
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

    def invoke(self, body=b"{}"):
        result = subprocess.run([self.sender, self.root], input=body, capture_output=True, timeout=5)
        self.assertEqual(result.stderr, b"")
        return result.returncode, result.stdout

    def test_closed_without_matching_reservation(self):
        self.assertEqual(self.invoke(), (1, b""))
        for change in ({"pid": 1}, {"expires": 1}, {"endpoint": "other"}, {"body": "bad"}):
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

    def test_single_receiver_no_redirect_timeout_echo_or_oversize(self):
        for mode in ("ok", "redirect", "timeout", "echo", "large"):
            with self.subTest(mode=mode), Budget(self.root, self.policy, {}, preview(self.policy, {})) as b:
                def submit(op, payload, path):
                    log = self.root / "received"
                    log.unlink(missing_ok=True)
                    result = subprocess.run([self.sender, self.root, mode], input=encode(payload),
                                            capture_output=True, timeout=8)
                    self.assertEqual(result.returncode, 0 if mode == "ok" else 3)
                    self.assertEqual(result.stdout, b"synthetic" if mode == "ok" else b"")
                    self.assertEqual(log.read_text(), "/v1/responses")
                    self.assertEqual(self.invoke(encode(payload)), (1, b""))
                b.transfer("generate", {"data": "x"*100000}, 1000, submit)

    def test_consent_expires_during_lookup(self):
        import time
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
        from budget import Blocked, balance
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
