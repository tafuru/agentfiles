"""Explicit one-case consent and a shared, crash-conservative monthly ledger."""
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from decimal import Decimal
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import tempfile
import threading
import time
import tomllib

from case_spec import unique
from diagnostics import MAX_INPUT_TOKENS, diagnostic
from runner import Blocked, PROJECT

CONFIG = Path.home() / ".config/agentfiles/behavioral.toml"
STATE = Path.home() / ".local/state/agentfiles/behavioral"
# Standard, short text. USD per million input and output tokens.
RATES = {"gpt-6.3-astra": (8, 40), "gpt-6.2-sol": (2, 10)}
LIMIT = 2**20


class Rejected(Blocked):
    """A failed broker check with a fixed local reason."""

    def __init__(self, reason):
        super().__init__("Exercise prerequisite unavailable")
        self.reason = reason


def check(ok, reason=None):
    if not ok:
        if reason:
            raise Rejected(reason)
        raise Blocked("Exercise prerequisite unavailable")


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def integer(n, low=0, high=10**12, *, reason=None):
    check(type(n) is int and low <= n <= high, reason)
    return n


def money(value):
    check(type(value) in (int, Decimal))
    check(0 <= value <= 10000 and value * 1000000 == int(value * 1000000))
    return int(value * 1000000)


def private(path, directory=False):
    check(path.resolve() == path and PROJECT not in (path, *path.parents))
    info = path.lstat()
    check(info.st_uid == os.getuid() and not info.st_mode & 0o077)
    check(stat.S_ISDIR(info.st_mode) if directory else
          stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= LIMIT)


def ensure(path):
    check(path.resolve() == path and PROJECT not in (path, *path.parents))
    if not path.exists():
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
    private(path, True)


@dataclass(frozen=True)
class Policy:
    model: str
    effort: str
    children: bool
    seconds: int
    calls: int
    tokens: int
    output: int
    monthly: int
    case: int
    warning: int
    counting: int
    service: str
    account: str

    @classmethod
    def load(cls, path=CONFIG):
        private(path)
        try:
            data = tomllib.loads(path.read_text(), parse_float=Decimal)
            model, run, limits, key = (data.pop(k) for k in ("model", "execution", "budget", "credentials"))
            name, effort = model.pop("name"), model.pop("reasoning_effort")
            check(name in RATES and effort in ("low", "medium", "high", "xhigh"))
            children = run.pop("live_subagents")
            check(type(children) is bool and run.pop("require_confirmation") is True)
            integer(run.pop("parallelism"), 1, 1)
            integer(run.pop("retries"), 0, 0)
            monthly = money(limits.pop("monthly_usd"))
            case = money(limits.pop("case_usd"))
            warning = money(limits.pop("warning_threshold"))
            fee = money(limits.pop("count_ceiling_usd"))
            check(0 < case <= monthly and 0 < warning <= 1000000 and fee < case)
            check(key.pop("provider") == "keychain")
            service, account = key.pop("service"), key.pop("account")
            check(all(re.fullmatch(r"[a-zA-Z0-9._-]{1,100}", s) for s in (service, account)))
            policy = cls(name, effort, children, integer(run.pop("max_seconds"), 1, 1800),
                         integer(run.pop("max_calls"), 2, 200), integer(run.pop("max_tokens"), 1, 2000000),
                         integer(run.pop("max_output_tokens"), 128, 8192),
                         monthly, case, warning, fee, service, account)
            check(not any([data, model, run, limits, key]))
            return policy
        except (AttributeError, KeyError, ValueError, ArithmeticError, TypeError, RecursionError):
            raise Blocked("Invalid local settings") from None


def month(offset=0):
    return datetime.fromtimestamp(time.time() + offset, timezone.utc).strftime("%Y-%m")


def fits_month(period, seconds):
    """Keep the whole case and its cleanup margin inside one UTC ledger."""
    return period == month(seconds + 60)


def preview(policy, plan, nonce=None):
    nonce = nonce or f"{int(time.time())}.{secrets.token_hex(12)}"
    return nonce + "." + digest(encode([nonce, asdict(policy), plan, RATES[policy.model]]))


def approval_expiry(code):
    check(re.fullmatch(r"[0-9]{10}\.[0-9a-f]{24}\.[0-9a-f]{64}", code))
    issued = int(code[:10])
    check(issued <= time.time() < issued + 900)
    return issued + 900


def ledger(root, period):
    path = root / "usage" / (period + ".json")
    for parent in (root, path.parent):
        if parent.exists() or parent.is_symlink():
            private(parent, True)
    if not path.exists() and not path.is_symlink():
        return {"month": period, "spent": 0, "held": 0, "used": [], "pending": None}
    private(path)
    try:
        data = json.loads(path.read_bytes(), object_pairs_hook=unique)
        check(set(data) == {"month", "spent", "held", "used", "pending"} and data["month"] == period)
        integer(data["spent"])
        integer(data["held"])
        check(type(data["used"]) is list and len(data["used"]) <= 10000)
        check(all(re.fullmatch("[0-9a-f]{64}", item) for item in data["used"]))
        if data["pending"] is not None:
            check(re.fullmatch("[0-9a-f]{64}", data["pending"]))
        return data
    except (ValueError, TypeError, RecursionError):
        raise Blocked("Unreadable ledger") from None


def balance(root):
    data = ledger(root, month())
    return data["spent"] + data["held"]


def replace(path, data):
    check(len(data) <= LIMIT)
    fd, temp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        Path(temp).unlink(missing_ok=True)


class Budget:
    """One case, including all its reviewers. No second writer during a run."""

    def __init__(self, root, policy, plan, code, *, started=None):
        self.started = started
        self.root, self.policy, self.plan, self.code = root, policy, plan, code
        self.usage = root / "usage"
        self.calls = self.tokens = 0
        self.stop = False
        self.cancel = threading.Event()
        self.inputs = self.outputs = 0
        self.diagnostic = None
        self._diagnostic_lock = threading.Lock()

    def record_failure(self, phase, reason, *, input_counts=None):
        # A reviewer can fail before the parent sees a generic CLI interruption.
        with self._diagnostic_lock:
            if self.diagnostic is None:
                self.diagnostic = diagnostic(phase, reason, input_counts=input_counts)

    def __enter__(self):
        p = self.policy
        expires = approval_expiry(self.code)
        check(self.code == preview(p, self.plan, self.code.rsplit(".", 1)[0]))
        issued = int(self.code[:10])
        start = time.time()
        self.deadline = (time.monotonic() if self.started is None else self.started) + p.seconds
        remaining = self.deadline - time.monotonic()
        check(remaining > 0)
        self.expiry = min(expires, int(start + remaining))
        check(issued <= start < self.expiry)
        self.period = month()
        check(datetime.fromtimestamp(int(self.code[:10]), timezone.utc).strftime("%Y-%m") == self.period)
        check(fits_month(self.period, p.seconds))
        ensure(self.root)
        ensure(self.usage)
        self.lock = os.open(self.usage / "lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            private(self.usage / "lock")
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            # A helper may still own the last dispatch after its parent exited.
            with self.dispatch_guard(wait=False):
                self.path = self.usage / (self.period + ".json")
                self.data = ledger(self.root, self.period)
                self.start_spent, self.start_held = self.data["spent"], self.data["held"]
                self.auth = self.code.split(".")[-1]
                check(self.auth not in self.data["used"] and len(self.data["used"]) < 10000)
                self.data["used"].append(self.auth)
                self.deadline = min(self.deadline, time.monotonic() + self.expiry - time.time())
                self.remain()
                self.active = self.usage / "active"
                self.ticket = self.usage / "ticket"
                self.ticket.unlink(missing_ok=True)
                self.save(None)
                replace(self.active, self.auth.encode())
            return self
        except BaseException:
            os.close(self.lock)
            raise

    @contextmanager
    def dispatch_guard(self, *, wait):
        # Never replace or unlink this file. The Swift helper locks the same inode.
        path = self.usage / "dispatch.lock"
        fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
        try:
            private(path)
            fcntl.flock(fd, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
            yield
        finally:
            os.close(fd)

    def revoke(self):
        # Wake the transport supervisor before waiting for a dispatch in progress.
        self.cancel.set()
        with self.dispatch_guard(wait=True):
            self.active.unlink(missing_ok=True)

    def __exit__(self, *args):
        self.stop = True
        try:
            self.revoke()
            self.ticket.unlink(missing_ok=True)
        finally:
            os.close(self.lock)

    def save(self, pending, *, spent=0, held=0, phase="run"):
        updated = dict(self.data, pending=pending, spent=self.data["spent"] + spent,
                       held=self.data["held"] + held)
        try:
            replace(self.path, encode(updated))
        except BaseException:
            self.stop = True
            self.record_failure(phase, "ledger")
            # Directory synchronization can fail after the replacement succeeded.
            if ledger(self.root, self.period) == updated:
                self.data = updated
            raise
        self.data = updated

    def verify_balance(self):
        check(ledger(self.root, self.period) == self.data)

    @property
    def spent(self):
        return self.data["spent"] - self.start_spent

    @property
    def held(self):
        return self.data["held"] - self.start_held

    @property
    def total(self):
        return self.data["held"] + self.data["spent"]

    @property
    def warning(self):
        return self.total * 1000000 >= self.policy.monthly * self.policy.warning

    def remain(self):
        left = min(self.deadline - time.monotonic(), self.expiry - time.time())
        check(not self.stop)
        check(not self.cancel.is_set(), "cancelled")
        check(left > 0 and self.period == month(left + 30), "deadline")
        return left

    def transfer(self, op, payload, ceiling, sender):
        p = self.policy
        check(self.calls < p.calls, "request_limit")
        check(self.total + ceiling <= p.monthly and self.spent + self.held + ceiling <= p.case,
              "budget_limit")
        self.remain()
        ticket = dict(pid=os.getpid(), auth=self.auth, expires=self.expiry,
                      month=self.period, endpoint=op, service=p.service, account=p.account,
                      serial=secrets.token_hex(16), amount=ceiling, body=digest(encode(payload)))
        raw = encode(ticket)
        self.save(digest(raw), held=ceiling, phase=op)
        replace(self.ticket, raw)
        self.calls += 1
        try:
            self.remain()
            return sender(op, payload, self.ticket)
        except Rejected as exc:
            # Ticket cleanup may itself fail and replace the exception in flight.
            self.record_failure(op, exc.reason)
            raise
        finally:
            self.ticket.unlink(missing_ok=True)

    def settle(self, phase, upper, actual, *, inputs=0, outputs=0):
        integer(actual, 0, upper)
        check(0 <= upper <= self.held)
        # Verified usage is observable even if the ledger cannot be synchronized.
        self.inputs += inputs
        self.outputs += outputs
        self.tokens += inputs + outputs
        self.save(None, held=-upper, spent=actual, phase=phase)

    def request(self, payload, sender):
        p = self.policy
        rate, out_rate = RATES[p.model]
        check(not self.stop)
        phase = "count"
        try:
            check(self.calls + 2 <= p.calls, "request_limit")
            check(self.tokens + p.output < p.tokens, "token_limit")
            shared = dict(payload, parallel_tool_calls=False)
            check(len(encode(shared)) <= LIMIT - 512, "size_limit")
            minimum = p.counting + p.output * out_rate + rate
            check(self.total + minimum <= p.monthly and self.spent + self.held + minimum <= p.case,
                  "budget_limit")
            count = self.transfer("count", shared, p.counting, sender)
            check(isinstance(count, dict) and count.get("object") == "response.input_tokens", "invalid_count")
            inputs = integer(count.get("input_tokens"), 1, MAX_INPUT_TOKENS, reason="invalid_count")
            self.settle(phase, p.counting, p.counting)
            phase = "generate"
            check(self.tokens + inputs + p.output <= p.tokens, "token_limit")
            upper = (inputs * rate * 5 + 1) // 2 + p.output * out_rate
            body = dict(shared, max_output_tokens=p.output, store=False, service_tier="default")
            result = self.transfer("generate", body, upper, sender)
            self.settle_generation(result, inputs, upper)
            return result
        except BaseException as exc:
            self.stop = True
            self.record_failure(phase, exc.reason if isinstance(exc, Rejected) else "interrupted")
            raise

    def settle_generation(self, result, inputs, upper):
        # A rejected response must leave both the hold and usage counters intact.
        p = self.policy
        rate, out_rate = RATES[p.model]
        check(isinstance(result, dict), "invalid_reply")
        check(result.get("status") != "incomplete", "incomplete")
        check(result.get("status") == "completed", "invalid_status")
        check(result.get("model") == p.model, "model_mismatch")
        check(result.get("service_tier") == "default", "service_tier")
        usage = result.get("usage")
        check(isinstance(usage, dict), "missing_usage")
        n = integer(usage.get("input_tokens"), 1, MAX_INPUT_TOKENS, reason="input_tokens")
        if n != inputs:
            self.record_failure("generate", "input_tokens", input_counts=(inputs, n))
            raise Rejected("input_tokens")
        m = integer(usage.get("output_tokens"), 0, p.output, reason="output_tokens")
        if "total_tokens" in usage:
            integer(usage["total_tokens"], n + m, n + m, reason="total_tokens")
        details = usage.get("input_tokens_details")
        check(isinstance(details, dict), "cache_reads")
        cached = integer(details.get("cached_tokens"), 0, n, reason="cache_reads")
        written = integer(details.get("cache_write_tokens"), 0, n - cached, reason="cache_writes")
        # Charge the longer write TTL when a breakdown is unavailable.
        tiers = details.get("cache_write_tokens_details")
        brief = 0
        if tiers is not None:
            check(isinstance(tiers, dict), "cache_breakdown")
            brief = integer(tiers.get("ttl_30m_tokens"), 0, written, reason="cache_breakdown")
            integer(tiers.get("ttl_12h_tokens"), written - brief, written - brief, reason="cache_breakdown")
        cost = (rate * (20*(n-cached-written) + cached + 25*brief + 50*(written-brief)) + 19)//20
        self.settle("generate", upper, cost + m*out_rate, inputs=n, outputs=m)


# Transport.swift emits fixed exits and no response body on failure.
HELPER_FAILURES = {2: "keychain", 10: "credential_format", 11: "http_401", 12: "http_403",
                   13: "http_429", 14: "http_error", 15: "oversized"}


def reject_constant(_):
    # Python's JSON decoder otherwise accepts NaN and infinities.
    raise Rejected("invalid_reply")


def transmit(budget, sender, op, payload, ticket):
    """The fixed trusted helper independently checks the request's ticket."""
    check(ticket == budget.ticket)
    raw = encode(payload)
    check(len(raw) <= LIMIT)
    with subprocess.Popen([str(sender)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, env={"PATH": "/usr/bin:/bin"},
                          close_fds=True, cwd="/") as child:
        try:
            while True:
                try:
                    data = child.communicate(raw, timeout=min(0.25, budget.remain()))[0]
                    break
                except subprocess.TimeoutExpired:
                    raw = None
        finally:
            if child.poll() is None:
                child.kill()
                child.wait()
    check(child.returncode == 0, HELPER_FAILURES.get(child.returncode, "transport"))
    check(not ticket.exists(), "transport")
    check(len(data) <= LIMIT, "oversized")
    try:
        result = json.loads(data, object_pairs_hook=unique, parse_constant=reject_constant)
    except (ValueError, RecursionError):
        raise Rejected("invalid_reply") from None
    check(isinstance(result, dict), "invalid_reply")
    return result
