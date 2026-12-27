"""Preview or run one explicitly approved local behavioral exercise."""
import argparse
from dataclasses import asdict
from functools import partial
import os
from pathlib import Path
import re
import signal
import sys
import tempfile
import time

from budget import (Budget, Policy, CONFIG, STATE, RATES, balance, check, digest, encode, approval_expiry,
                    fits_month, month, preview, private, transmit)
from case_spec import HERE
from exercises import Workshop, scenarios, select, REVIEWS, ROLES
from gateway import drive
from reports import publish, usd
from runner import Blocked, MAX_BLOB, MAX_BODY, PROJECT, revision, bounded, read_tree, tracked

SUITE = ("behavioral/*.py", "behavioral/Transport.swift", "behavioral/mock.sb",
         "behavioral/cases/*.json", "routing/cases/*.json")


def git(*args, remain=None):
    return bounded(["git", "--no-lazy-fetch", *args], cwd=PROJECT, remain=remain).decode()


def changed(ref):
    base = git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").strip()
    check(re.fullmatch("[0-9a-f]{40,64}", base))
    return git("diff", "--no-ext-diff", "--no-renames", "--name-only", "-z", base + "...HEAD").split("\0")


def fingerprint(files):
    return digest(encode(sorted((name, digest(data)) for name, data in files)))


def working_inputs(remain):
    size = 0
    for pattern in SUITE:
        for path in HERE.parent.glob(pattern):
            if remain:
                remain()
            check(path.resolve() == path and path.is_file())
            with path.open("rb") as source:
                data = source.read(MAX_BLOB + 1)
            size += len(data)
            check(len(data) <= MAX_BLOB and size <= 8 * MAX_BODY)
            yield str(path.relative_to(HERE.parent)), data


def reviewed_sources(plan, remain):
    roots = ("tests/behavioral", "tests/routing/cases")
    # An ignored package can shadow a tracked module with the same name.
    check(not git("status", "--porcelain", "--untracked-files=all", "--ignored=matching", "--",
                  "skills", "codex", *roots, remain=remain))

    def included(path):
        return any(path.match("tests/" + pattern) for pattern in SUITE)

    # Git status alone misses ignored or assume-unchanged runtime inputs.
    files = read_tree(plan["revision"], roots, included, remain)
    expected = fingerprint((name.removeprefix("tests/"), text.encode()) for name, text in files.items())
    check(expected == plan["suite"] and revision(remain) == plan["revision"])
    return files["tests/behavioral/Transport.swift"].encode(), files["tests/behavioral/mock.sb"]


def settings(number, policy, remain=None):
    suite = fingerprint(working_inputs(remain))
    conditions = asdict(policy)
    for field in ("account", "service", "monthly", "warning"):
        del conditions[field]
    return dict(case=number, model=policy.model, effort=policy.effort, revision=revision(remain),
                suite=suite, conditions=digest(encode(conditions)), monthly=policy.monthly,
                warning=policy.warning)


def build(directory, remain, source):
    """Compile once in this run's fresh private directory."""
    remain()
    private(directory, True)
    helper = directory / "transport"
    captured = directory / "Transport.swift"
    captured.write_bytes(source)
    bounded(["/usr/bin/swiftc", str(captured), "-o", helper], timeout=90, remain=remain,
            env=dict(PATH="/usr/bin:/bin", HOME=str(Path.home())))
    helper.chmod(0o700)
    private(helper)
    return helper


class Provider:
    def __init__(self, budget, helper):
        self.budget = budget
        self.send = partial(transmit, budget, helper)

    def __call__(self, actor, body):
        p = self.budget.policy
        if actor != "parent":
            check(p.children and actor in ROLES and self.budget.plan["case"] in REVIEWS)
        check(body["model"] == p.model and body["reasoning"]["effort"] == ROLES.get(actor, p.effort))
        return self.budget.request(body, self.send).get("output")

    def reject_output(self, disclosure):
        self.budget.record_failure("output", "disclosure" if disclosure else "invalid_output")

    def cancel(self):
        self.budget.revoke()


class UnverifiedBalance(Blocked):
    """A report with unverified costs must never be published."""


def submit(root, policy, n, code):
    started = time.monotonic()
    expires = approval_expiry(code)

    def remaining():
        left = min(started + policy.seconds - time.monotonic(), expires - time.time())
        check(left > 0)
        return left

    check(sys.platform == "darwin" and not os.environ.get("CI"))
    check(n in scenarios() and (n not in REVIEWS or policy.children))
    remaining()
    plan = settings(n, policy, remaining)
    remaining()
    source, profile = reviewed_sources(plan, remaining)
    remaining()
    with Budget(root, policy, plan, code, started=started) as budget, \
            tempfile.TemporaryDirectory(prefix=".transport-", dir=root) as directory:
        helper = build(Path(directory), budget.remain, source)
        answer, version, interrupted = "", "unknown", False
        with tempfile.TemporaryDirectory() as tmp:
            files = tracked(plan["revision"], budget.remain)
            w = Workshop(scenarios()[n], Path(tmp).resolve(), files, remain=budget.remain)
            try:
                check(settings(n, policy, budget.remain) == plan)
                budget.remain()
                answer, version = drive(w, Provider(budget, helper), policy.model, policy.effort, policy.seconds,
                                        profile=profile, deadline=budget.deadline)
                check(settings(n, policy, budget.remain) == plan)
            except (Exception, KeyboardInterrupt):
                interrupted = True
                budget.revoke()
                budget.record_failure("run", "interrupted")
            try:
                budget.verify_balance()
            except Exception:
                raise UnverifiedBalance from None
            report = w.grade(answer, interrupted)
            meta = dict(plan, version=w.version if interrupted else version, mode="live", month=budget.period,
                        duration_ms=int((time.monotonic()-started)*1000), calls=budget.calls,
                        input_tokens=budget.inputs, output_tokens=budget.outputs,
                        spent=budget.spent, held=budget.held, month_used=budget.total)
            if budget.diagnostic is not None:
                meta["diagnostic"] = budget.diagnostic
            _, summary = publish(root, w, report, meta)
            print(summary)
            return 0 if report["result"] == "Passed" else 1


# Illustrative generations, including a final answer for each participating actor.
TURNS = {1: 2, 3: 2, 4: 8, 6: 3, 7: 9, 11: 14, 14: 4, 22: 3,
         24: 7, 62: 5, 63: 3, 64: 2, 73: 13, 74: 11, 82: 3}


def estimate(number, p, used):
    count = TURNS[number]
    actors = [count - 4, 2, 2] if number in REVIEWS else [count]
    inputs = 3000*count + sum(750*n*(n-1)//2 for n in actors)
    outputs = min(p.output, 300)*count
    rate, output_rate = RATES[p.model]
    amount = inputs*rate + outputs*output_rate + count*p.counting
    exceeds = (2*count > p.calls or inputs + outputs > p.tokens
               or amount > min(p.monthly-used, p.case))
    print(f"Case {number} estimated {usd(amount)} · {len(actors)} actors · {count} generations · "
          f"{2*count} HTTPS requests · {inputs} input and {outputs} output tokens"
          + (" · exceeds a configured limit" if exceeds else ""))


def main(argv=None, root=STATE, config=CONFIG):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=("plan", "run"))
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--case", type=int, choices=list(select()))
    which.add_argument("--all", action="store_true")
    which.add_argument("--skill", action="append")
    which.add_argument("--changed-since", metavar="REF")
    parser.add_argument("--approve")
    args = parser.parse_args(argv)
    if args.action == "run":
        check(args.case and args.approve)
        try:
            return submit(root, Policy.load(config), args.case, args.approve)
        except UnverifiedBalance:
            print("Blocked: could not verify the ledger balance. No report was saved.")
            return 1
    cases = ([args.case] if args.case else
             select(args.skill or (), changed(args.changed_since) if args.changed_since else None))
    if not cases and args.changed_since and args.action == "plan" and not args.approve:
        print("No live cases affected.")
        return 0
    check(cases)
    check(not args.approve)
    for n in cases:
        print(n, scenarios()[n]["id"], "with reviewers" if n in REVIEWS else "parent only")
    if not config.exists():
        print("Preview only. Configure a private local policy before requesting approval.")
        return 0
    p = Policy.load(config)
    period = month()
    used = balance(root)
    print(f"{p.model} / {p.effort} · {period} UTC · {usd(used)} accounted or reserved · "
          f"{usd(max(0, p.monthly-used))} remaining")
    if used * 1000000 >= p.monthly * p.warning:
        print("Warning — monthly spending threshold reached.")
    print(f"Per case including children: at most {usd(p.case)}, {min(p.seconds,900)}s, {p.tokens} tokens, "
          f"{p.output} output per generation, {p.calls} total request attempts. "
          "No transfers after approval expires.")
    print(f"POST https://api.openai.com/v1/responses/input_tokens (allowance {usd(p.counting)} per call)"
          " and /v1/responses. No GitHub connections.")
    print("Assume 3k ordinary input + 750 tokens of history per prior exchange for each actor, "
          f"{min(p.output,300)} output per generation, counting fees included. Actual usage varies.")
    for number in cases:
        estimate(number, p, used)
    print("Verify standard global pricing before approval. Shared instructions, all skill descriptions, "
          "reviewer descriptions and synthetic tool interactions go to the listed endpoints. "
          "Any skill or reference read during the exercise can be included. No raw client payloads.")
    if args.case:
        check(args.case not in REVIEWS or p.children)
        if args.case in REVIEWS:
            print("Additional actors:", ", ".join(f"{k} / {v}" for k, v in ROLES.items()))
        plan = settings(args.case, p)
        print("Revision", plan["revision"], "suite", plan["suite"])
        if not fits_month(period, p.seconds):
            print("Preview only. Plan again in the next UTC month to allow time for the case and cleanup.")
            return 0
        print("One-use approval reference (15 minutes):", preview(p, plan))
    return 0


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    try:
        sys.exit(main())
    except (Exception, KeyboardInterrupt):
        sys.exit("Blocked: check local configuration, authorization, budget, isolation and prerequisites.")
