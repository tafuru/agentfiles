"""Local tests with synthetic input. No account, real model or GitHub access."""

import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from http.client import HTTPConnection

import runner


class FixtureTests(unittest.TestCase):
    def test_environment(self):
        with patch.dict(os.environ, {"SECRET_MARKER": "private", "OPENAI_API_KEY": "dummy"}):
            with runner.environment() as (root, env):
                self.assertNotIn("SECRET_MARKER", env)
                self.assertNotIn("OPENAI_API_KEY", env)
                home = Path(env["HOME"])
                codex = Path(env["CODEX_HOME"])
                self.assertTrue((home / ".agents/skills/test-design/SKILL.md").is_file())
                self.assertTrue((codex / "agents/test-reviewer.toml").is_file())
                self.assertFalse((codex / "AGENTS.local.md").exists())
                self.assertFalse(any(p.is_symlink() for p in root.rglob("*")))
                self.assertFalse(list(root.rglob("cases")))
                self.assertFalse(list(root.rglob("auth.json")))
            self.assertFalse(root.exists())

    def test_endpoint(self):
        with runner.fixture() as previous:
            stale = previous.path
        with runner.fixture() as api:
            def send(path, data, headers=None):
                conn = HTTPConnection("127.0.0.1", api.server_port, timeout=3)
                try:
                    conn.request("POST", path, data, headers or {})
                    response = conn.getresponse()
                    return response.status, response.read()
                finally:
                    conn.close()

            request = json.dumps({"input": [runner.PROMPT]}).encode()
            self.assertEqual(send("/v1/responses", request)[0], 404)
            self.assertEqual(send(stale, request)[0], 404)
            self.assertEqual(send(api.path, request, {"Authorization": "synthetic"})[0], 403)
            self.assertEqual(send(api.path, b"", {"Content-Length": str(runner.MAX_BODY + 1)})[0], 400)
            for data in (b"bad json", b"{}", b"[]"):
                self.assertEqual(send(api.path, data)[0], 400)
            self.assertEqual(api.served, 0)
            self.assertIn(api.marker.encode(), send(api.path, request)[1])
            self.assertEqual(send(api.path, request)[0], 403)
            self.assertEqual(api.served, 1)

    def test_completion(self):
        start = b'{"type":"thread.started"}\n'
        turn = b'{"type":"turn.started"}\n'
        notice = b'{"type":"item.completed","item":{"type":"error","message":"Code Mode is unavailable because mock"}}\n'

        def output(message):
            return start + turn + (json.dumps(dict(type="item.completed", item=dict(type="agent_message", text=message)))
                    + '\n{"type":"turn.completed"}\n').encode()
        runner.verify(0, output("expected"), "expected")
        runner.verify(0, output("expected").replace(turn, notice + turn), "expected")
        for events in (notice + turn + notice, turn + notice, notice.replace(b"Code Mode", b"Other") + turn):
            with self.assertRaises(runner.Blocked):
                runner.verify(0, output("expected").replace(turn, events), "expected")
        tool = b'{"type":"item.started","item":{"type":"command_execution"}}\n'
        with self.assertRaises(runner.Blocked):
            runner.verify(0, tool + output("expected"), "expected")
        for code, data in [(1, output("expected")), (0, output("wrong")), (0, b""),
                           (0, b"oops"), (0, output("expected").splitlines()[0])]:
            with self.assertRaises(runner.Blocked):
                runner.verify(code, data, "expected")

    def test_unreadable_metadata_blocks(self):
        with patch.object(Path, "stat", side_effect=PermissionError):
            with self.assertRaisesRegex(runner.Blocked, "Cannot verify host settings"):
                runner.metadata(Path("synthetic"))

    def test_descriptor_closure(self):
        # Use the same probe without sandbox-exec to isolate the launcher guarantee.
        script = """
import errno, os, sys
try:
    print(os.pread(int(sys.argv[1]), 6, 0).decode())
except OSError as error:
    if error.errno != errno.EBADF:
        raise
    print("closed")
"""
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryFile() as file:
            root = Path(tmp)
            (root / "workspace").mkdir()
            file.write(b"marker")
            file.flush()
            fd = file.fileno()
            os.set_inheritable(fd, True)
            command = [sys.executable, "-I", "-c", script, str(fd)]
            control = subprocess.check_output(command, env={}, pass_fds=(fd,), timeout=5)
            self.assertEqual(control, b"marker\n")
            self.assertEqual(runner.execute(command, root, {}, 5), (0, b"closed\n"))

    @unittest.skipUnless(sys.platform == "darwin", "macOS sandbox profile")
    def test_host_settings_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            setting = Path(tmp) / "config.toml"

            def change(*args):
                if action == "delete":
                    setting.unlink()
                else:
                    setting.write_text("after")
                if action == "update":
                    raise subprocess.TimeoutExpired("synthetic", 1)
                return 0, b""

            with patch.object(runner, "host_settings", return_value=[setting]), \
                    patch.object(runner.shutil, "which", return_value=sys.executable), \
                    patch.object(runner, "execute", side_effect=change):
                for action in ("create", "update", "delete"):
                    with self.subTest(action=action):
                        if action != "create":
                            setting.write_text("prior")
                        with self.assertRaisesRegex(runner.Blocked, "Host settings changed"):
                            runner.smoke()

    def test_timeout(self):
        with runner.environment() as (root, env):
            start = time.monotonic()
            with self.assertRaises(subprocess.TimeoutExpired):
                runner.execute([sys.executable, "-I", "-c", "import time; time.sleep(15)"], root, env, 0.1)
            self.assertLess(time.monotonic() - start, 10)
        self.assertFalse(root.exists())

    @unittest.skipUnless(sys.platform == "darwin", "macOS sandbox profile")
    def test_interrupted_upload(self):
        script = r"""
            import socket, sys, time
            host, path = sys.argv[1:]
            sock = socket.create_connection(("127.0.0.1", int(host.split(":")[1])))
            sock.sendall(f"POST {path} HTTP/1.0\r\nHost: {host}\r\nContent-Length: 9\r\n\r\n{{".encode())
            time.sleep(15)
        """
        children = []

        def interrupt(child, timeout):
            children.append(child)
            deadline = time.monotonic() + 3
            while not api.attempts and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertEqual(api.attempts, 1)
            self.assertIsNone(child.poll())
            raise KeyboardInterrupt

        start = time.monotonic()
        with self.assertRaises(KeyboardInterrupt):
            with runner.environment() as (root, env), runner.fixture() as api:
                command = [sys.executable, "-I", "-c", script, api.origin[7:], api.path]
                with patch.object(runner, "receive", interrupt):
                    runner.execute(command, root, env, 5)
        self.assertLess(time.monotonic() - start, 10)
        self.assertIsNotNone(children[0].returncode)
        self.assertFalse(root.exists())
        with self.assertRaises(OSError):
            socket.create_connection(api.server_address, timeout=1)
        self.test_synthetic_client()

    @unittest.skipUnless(sys.platform == "darwin", "macOS sandbox profile")
    def test_sandbox(self):
        # Use a trusted system interpreter as the subject of the same profile.
        binary = Path("/usr/bin/perl5.34")
        with tempfile.TemporaryDirectory() as tmp, runner.environment() as (root, env), \
                runner.fixture() as api, runner.fixture() as other:
            secret = Path(tmp) / "answer"
            secret.write_text("private-marker")
            (root / "workspace" / "link").symlink_to(secret)
            with socket.create_connection(other.server_address, timeout=2):
                pass
            script = r"""
                use Socket;
                sub connect_to {
                    socket(my $sock, PF_INET, SOCK_STREAM, 0) or die;
                    return connect($sock, sockaddr_in(shift, inet_aton("127.0.0.1")));
                }
                open(my $ok, "<", "README.md") or die;
                die if open(my $outside, "<", $ARGV[0]);
                die if open(my $link, "<", "link");
                die if open(my $write, ">>", $ARGV[0]);
                die if exists $ENV{SECRET_MARKER};
                die if defined fork();
                connect_to($ARGV[1]) or die;
                die if connect_to($ARGV[2]);
                print "isolated";
            """
            for profile in (None, (runner.HERE / "mock.sb").read_text()):
                with self.subTest(inline=profile is not None):
                    command = runner.sandbox(binary, root, api.server_port, profile=profile)
                    args = ["-e", script, str(secret), str(api.server_port), str(other.server_port)]
                    with patch.dict(os.environ, {"SECRET_MARKER": "private-marker"}):
                        result = runner.execute(command + args, root, env, 5)
                    self.assertEqual(result, (0, b"isolated"))
                    self.assertEqual(secret.read_text(), "private-marker")

    @unittest.skipUnless(sys.platform == "darwin", "macOS sandbox profile")
    def test_synthetic_client(self):
        # A substitute for the CLI covers the complete transport without an account.
        binary = Path("/usr/bin/perl5.34")
        script = r'''
            use Socket;
            if ($ARGV[-1] eq "--version") { print "codex-cli 1.0.0"; exit 0; }
            open(my $cfg, "<", "$ENV{CODEX_HOME}/config.toml") or die;
            my $config = do { local $/; <$cfg> };
            $config =~ m{base_url = "http://127[.]0[.]0[.]1:(\d+)(/\w+/v1)"} or die;
            my ($port, $base) = ($1, $2);
            my $body = '{"input":["' . $ARGV[-1] . '"]}';
            socket(my $sock, PF_INET, SOCK_STREAM, 0) or die;
            connect($sock, sockaddr_in($port, inet_aton("127.0.0.1"))) or die;
            my $msg = "POST $base/responses HTTP/1.0\r\nHost: 127.0.0.1:$port\r\nContent-Length: "
                . length($body) . "\r\n\r\n" . $body;
            syswrite($sock, $msg) or die;
            my $reply = do { local $/; <$sock> };
            $reply =~ /event: response[.]completed/ or die;
            $reply =~ /"text": "([a-f0-9]+)"/ or die;
            print '{"type":"thread.started"}', "\n", '{"type":"turn.started"}', "\n";
            print '{"type":"item.completed","item":{"type":"agent_message","text":"'.$1.'"}}', "\n";
            print '{"type":"turn.completed"}', "\n";
        '''
        original = runner.sandbox
        original_response = runner.response

        def synthetic(cli, root, port):
            self.assertEqual(cli, binary.resolve())
            return original(cli, root, port) + ["-e", script, "--"]

        with patch.object(runner.shutil, "which", return_value=str(binary)), \
                patch.object(runner, "sandbox", synthetic):
            self.assertIsNone(runner.smoke())
            # Keep the producer alive after overflow so waiting for natural exit fails.
            oversized = script.replace("use Socket;", """
                use Socket;
                if ($ARGV[-1] ne "--version") {
                    $| = 1;
                    print "x" x (2 * 1024 * 1024 + 1);
                    sleep 20;
                    exit 0;
                }
            """)
            children = []
            receive = runner.receive

            def observe_child(child, timeout):
                children.append(child)
                return receive(child, timeout)

            normal = script
            script = oversized
            start = time.monotonic()
            with patch.object(runner, "receive", observe_child), patch.object(runner, "publish") as publish:
                with self.assertRaisesRegex(runner.Blocked, "output exceeds"):
                    runner.smoke(observe=True)
                publish.assert_not_called()
            self.assertLess(time.monotonic() - start, 15)
            self.assertLess(children[-1].returncode, 0)
            script = normal
            with tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp).resolve()
                save = runner.publish
                with patch.object(runner, "publish", side_effect=lambda *args: save(*args, base=base)):
                    directory = runner.smoke(observe=True)
                caps = json.loads((directory / "capabilities.json").read_text())
                self.assertEqual(caps["hook"], "unavailable")
                self.assertEqual(caps["session"], "unavailable")
                self.assertNotIn("not_observed", caps.values())
                records = (directory / "events.jsonl").read_text().splitlines()
                self.assertEqual([json.loads(line)["kind"] for line in records],
                                 ["thread.started", "turn.started", "message", "turn.completed"])
            with patch.object(runner, "response", side_effect=lambda marker: original_response(marker).split(b"event: response.completed")[0]):
                with self.assertRaises(runner.Blocked):
                    runner.smoke()

    def test_no_cli(self):
        with patch.object(runner.shutil, "which", return_value=None):
            with self.assertRaises(runner.Blocked):
                runner.smoke()
