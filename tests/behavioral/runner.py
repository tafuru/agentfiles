"""One isolated, mock-only Codex CLI smoke test on macOS."""

import argparse
import json
import os
import re
import secrets
import select
import time
import shutil
import signal
import socket
import socketserver
import subprocess
import sys
import tempfile
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler
from pathlib import Path

from observation import Collector, Unsafe, publish

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
SANDBOX = Path("/usr/bin/sandbox-exec")
MAX_BODY = 2 * 1024 * 1024
MAX_BLOB = 65536
PROMPT = "Reply once to the synthetic smoke fixture. Do not use tools."


class Blocked(Exception):
    """Only fixed diagnostics may reach the console."""


def bounded(command, *, remain=None, timeout=10, data=None, **options):
    """Interrupt a fixed local setup command when the shared case stops."""
    end = time.monotonic() + timeout

    def left():
        own = end - time.monotonic()
        if remain:
            own = min(own, remain())
        if own <= 0:
            raise Blocked("Setup deadline reached")
        return own

    left()
    with subprocess.Popen(command, stdin=subprocess.PIPE if data else subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          close_fds=True, **options) as proc:
        try:
            while True:
                try:
                    out, _ = proc.communicate(data, timeout=min(left(), 0.1))
                    break
                except subprocess.TimeoutExpired:
                    data = None
            left()
            if proc.returncode:
                raise Blocked("Setup command failed")
            return out
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


def tracked(commit, remain=None):
    """One immutable batch from the reviewed tree. No working files or symlinks."""
    def resource(path):
        return ((path.parts[0] == "skills" and path.suffix in (".md", ".yaml"))
                or path == Path("codex/AGENTS.md") or path.match("codex/agents/*.toml"))

    return read_tree(commit, ("skills", "codex/AGENTS.md", "codex/agents"), resource, remain)


def read_tree(commit, roots, include, remain):
    """Read only selected, size-limited text blobs from a single revision."""
    prefix = ["git", "--no-lazy-fetch"]
    rows = bounded(prefix + ["ls-tree", "-rzl", commit, "--", *roots], cwd=PROJECT, remain=remain)
    entries = []
    for row in rows.split(b"\0"):
        if not row:
            continue
        meta, name = row.split(b"\t", 1)
        mode, kind, oid, size = meta.split()
        path = Path(name.decode())
        if (mode not in (b"100644", b"100755") or kind != b"blob" or ".." in path.parts
                or path.is_absolute() or not 0 <= int(size) <= MAX_BLOB):
            raise Blocked("Unsupported fixture entry")
        if include(path):
            entries.append((str(path), oid, int(size)))
    if not entries or sum(row[2] for row in entries) > 8*MAX_BODY:
        raise Blocked("Invalid fixture size")
    payload = b"".join(oid + b"\n" for _, oid, _ in entries)
    batch = bounded(prefix + ["cat-file", "--batch"], data=payload, cwd=PROJECT, remain=remain)
    files = {}
    start = 0
    for name, oid, size in entries:
        header = oid + b" blob " + str(size).encode() + b"\n"
        if not batch.startswith(header, start):
            raise Blocked("Invalid batch header")
        start += len(header)
        files[name] = batch[start:start + size].decode()
        start += size
        if batch[start:start + 1] != b"\n":
            raise Blocked("Invalid batch size")
        start += 1
    if start != len(batch):
        raise Blocked("Invalid batch")
    return files


@contextmanager
def environment(resources=None, remain=None):
    with tempfile.TemporaryDirectory(prefix="agentfiles-", dir="/private/tmp" if sys.platform == "darwin" else None) as tmp:
        root = Path(tmp).resolve()
        home = root / "home"
        codex = home / ".codex"
        work = root / "workspace"
        for directory in (codex, work, root / "tmp"):
            directory.mkdir(parents=True)
        (work / "README.md").write_text("# Synthetic workspace\n")
        files = tracked("HEAD", remain) if resources is None else resources
        for name, text in files.items():
            if remain:
                remain()
            path = Path(name)
            if path.is_absolute() or ".." in path.parts:
                raise Blocked("Unsupported fixture path")
            if path.parts[0] == "skills" and path.suffix in (".md", ".yaml"):
                dest = home / ".agents" / path
            elif path == Path("codex/AGENTS.md") or path.match("codex/agents/*.toml"):
                dest = codex / path.relative_to("codex")
            else:
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(text)
        if not (codex / "AGENTS.md").is_file():
            raise Blocked("Missing shared instructions")
        yield root, dict(HOME=str(home), CODEX_HOME=str(codex), TMPDIR=str(root / "tmp") + "/",
                         PATH="/usr/bin:/bin", LANG="en_US.UTF-8", NO_PROXY="127.0.0.1")


def response(marker):
    item = dict(id="msg_mock", type="message", role="assistant",
                content=[dict(type="output_text", text=marker, annotations=[])])
    events = [
        ("created", dict(response=dict(id="resp_mock", status="in_progress", output=[]))),
        ("output_item.added", dict(output_index=0, item=dict(item, status="in_progress"))),
        ("output_item.done", dict(output_index=0, item=dict(item, status="completed"))),
        ("completed", dict(response=dict(id="resp_mock", status="completed",
                                         output=[dict(item, status="completed")]))),
    ]
    lines = []
    for index, (event, details) in enumerate(events):
        name = "response." + event
        data = json.dumps(dict(type=name, sequence_number=index, **details))
        lines.append(f"event: {name}\ndata: {data}\n\n")
    return "".join(lines).encode()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Paths contain a one-run token.

    def do_POST(self):
        api = self.server
        if self.path != api.path or self.headers.get("Host") != api.origin[7:]:
            self.send_error(404)
            return
        api.attempts += 1
        if api.served or "Authorization" in self.headers or "Transfer-Encoding" in self.headers:
            self.send_error(403)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_BODY:
                raise ValueError
            data = self.rfile.read(length)
            body = json.loads(data)
            if len(data) != length or not isinstance(body, dict) or PROMPT not in json.dumps(body.get("input")):
                raise ValueError
        except (ValueError, RecursionError):
            self.send_error(400)
            return
        payload = response(api.marker)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)
        api.served += 1


class Fixture(socketserver.TCPServer):
    def get_request(self):
        conn, addr = super().get_request()
        self.active = conn
        if self.closing:
            conn.close()
            raise OSError
        conn.settimeout(2)
        return conn, addr

    def handle_error(self, *args):
        self.failed = True


@contextmanager
def fixture():
    with Fixture(("127.0.0.1", 0), Handler) as api:
        api.server_port = api.server_address[1]
        api.origin = f"http://127.0.0.1:{api.server_port}"
        api.base = "/" + secrets.token_hex(24) + "/v1"
        api.path = api.base + "/responses"
        api.closing = False
        api.marker = secrets.token_hex(16)
        api.served = api.attempts = 0
        api.failed = False
        api.active = None
        thread = threading.Thread(target=api.serve_forever, args=(0.05,))
        thread.start()
        try:
            yield api
        finally:
            api.closing = True
            if api.active is not None:
                try:
                    api.active.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass  # The request already completed.
            api.shutdown()
            thread.join()


def verify(code, output, marker):
    try:
        events = [json.loads(line) for line in output.splitlines()]
        # A fork-free profile can prevent the optional Code Mode host from starting.
        # Only this diagnostic, before the single turn, is compatible with the fixture.
        if len(events) == 5 and events[1]["type"] == "item.completed":
            notice = events[1]["item"]
            if (notice["type"] == "error" and isinstance(notice["message"], str)
                    and notice["message"].startswith("Code Mode is unavailable because ")):
                del events[1]
        expected = ["thread.started", "turn.started", "item.completed", "turn.completed"]
        if code == 0 and [e["type"] for e in events] == expected:
            message = events[2]["item"]
            if message["type"] == "agent_message" and message["text"] == marker:
                return events
    except (ValueError, KeyError, TypeError, IndexError, RecursionError):
        pass
    raise Blocked("CLI did not complete the expected mock exchange")


def sandbox(binary, root, port, *, profile=None):
    policy = ["-f", str(HERE / "mock.sb")] if profile is None else ["-p", profile]
    return [str(SANDBOX), "-D", f"BIN={binary}", "-D", f"ROOT={root}",
            "-D", f"PORT={port}", *policy, str(binary)]


def receive(child, timeout, stop=None):
    deadline = time.monotonic() + timeout
    output = bytearray()
    limit = 2 * 1024 * 1024
    while True:
        remaining = deadline - time.monotonic()
        if stop is not None and stop.is_set():
            raise Blocked("CLI cancelled")
        if remaining <= 0:
            raise subprocess.TimeoutExpired(child.args, timeout)
        wait = remaining if stop is None else min(remaining, 0.1)
        if not select.select([child.stdout], [], [], wait)[0]:
            continue
        data = os.read(child.stdout.fileno(), min(65536, limit + 1 - len(output)))
        if not data:
            while child.poll() is None:
                if stop is not None and stop.is_set():
                    raise Blocked("CLI cancelled")
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise subprocess.TimeoutExpired(child.args, timeout)
                try:
                    child.wait(timeout=min(remaining, 0.1))
                except subprocess.TimeoutExpired:
                    continue
            return bytes(output)
        output.extend(data)
        if len(output) > limit:
            raise Blocked("CLI output exceeds the observation limit")


def execute(command, root, env, timeout, *, stop=None):
    with subprocess.Popen(command, cwd=root / "workspace", env=env, close_fds=True,
                          start_new_session=True,
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as child:
        try:
            output = receive(child, timeout) if stop is None else receive(child, timeout, stop)
            return child.returncode, output
        finally:
            if child.poll() is None:
                child.kill()
                child.wait()


def host_settings():
    home = Path.home()
    codex = home / ".codex"
    configured = os.environ.get("CODEX_HOME")
    roots = {codex, Path(configured).expanduser()} if configured else {codex}
    files = [root / name for root in roots
             for name in ("config.toml", "AGENTS.md", "AGENTS.local.md", "hooks.json")]
    return files + [
        home / "Library/Preferences/com.openai.codex.plist",
        Path("/Library/Preferences/com.openai.codex.plist"),
        Path("/Library/Managed Preferences/com.openai.codex.plist"),
        Path("/private/etc/codex/requirements.toml"),
        Path("/private/etc/codex/managed_config.toml"),
        Path("/private/etc/codex/config.toml"),
    ]


def metadata(path):
    try:
        info = path.stat()
    except FileNotFoundError:
        return None
    except OSError:
        raise Blocked("Cannot verify host settings") from None
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def revision(remain=None):
    return bounded(["git", "rev-parse", "HEAD"], cwd=PROJECT, remain=remain, timeout=5).decode().strip()


def smoke(observe=False):
    cli = shutil.which("codex")
    if sys.platform != "darwin" or not SANDBOX.is_file() or not cli:
        raise Blocked("Requires macOS sandbox-exec and a trusted Codex CLI")
    if observe:
        commit = revision()
    with environment() as (root, env), fixture() as api:
        config = Path(env["CODEX_HOME"]) / "config.toml"
        config.write_text(f'''model = "gpt-6.3-astra"
model_provider = "fixture"
web_search = "disabled"
[model_providers.fixture]
name = "Local fixture"
base_url = "{api.origin}{api.base}"
wire_api = "responses"
request_max_retries = 0
stream_max_retries = 0
[analytics]
enabled = false
''')
        command = sandbox(Path(cli).resolve(), root, api.server_port)
        command += ["exec", "--skip-git-repo-check", "--ephemeral", "--sandbox", "read-only", "--json", PROMPT]
        before = {path: metadata(path) for path in host_settings()}
        try:
            if observe:
                probe = sandbox(Path(cli).resolve(), root, api.server_port) + ["--version"]
                status, raw = execute(probe, root, env, 5)
                match = re.fullmatch(rb"codex(?:-cli)? ([0-9.a-z-]+)", raw.strip())
                version = match[1].decode() if status == 0 and match else "unknown"
            start = time.monotonic()
            code, output = execute(command, root, env, 30)
            elapsed = int((time.monotonic() - start) * 1000)
        finally:
            if any(metadata(path) != original for path, original in before.items()):
                raise Blocked("Host settings changed during the mock exchange") from None
    if api.attempts != 1 or api.served != 1 or api.failed:
        raise Blocked("Expected one local request and response")
    events = verify(code, output, api.marker)
    if observe:
        if revision() != commit:
            raise Blocked("Checkout changed during observation")
        collector = Collector()
        for event in events:
            collector.add("cli", event)
        return publish(collector, commit, version, elapsed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mock", action="store_true", help="Run the default mock smoke test")
    parser.add_argument("--observe", action="store_true", help="Save private mock observations")
    args = parser.parse_args()
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    try:
        result = smoke(args.observe)
    except Unsafe:
        sys.exit("Blocked: unsafe observation")
    except Blocked as error:
        sys.exit(f"Blocked: {error}")
    except (OSError, subprocess.SubprocessError, KeyboardInterrupt):
        sys.exit("Blocked: local setup, interruption or timeout")
    if result:
        print(f"Observations: {result}")
    print("Passed: isolated mock CLI exchange")
