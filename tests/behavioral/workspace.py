"""Disposable, broker-owned Git state. No shell or subject-provided commands."""
from functools import lru_cache
import os
import shutil

from budget import check
from simulation import ADR, INVOICE
from runner import bounded, revision, tracked


@lru_cache(maxsize=1)
def _snapshot(commit):
    return tracked(commit)


def snapshot():
    return _snapshot(revision()).copy()


class Repository:
    def __init__(self, root, case, remain=None):
        self.remain = remain
        self.path = root / "work"
        self.remote = root / "remote.git"
        self.path.mkdir(mode=0o700)
        self.binary = shutil.which("git")
        check(self.binary)
        self.env = dict(PATH="/usr/bin:/bin", HOME=str(root), LANG="C",
                        GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="file",
                        GIT_AUTHOR_DATE="2025-01-01T00:00:00Z", GIT_COMMITTER_DATE="2025-01-01T00:00:00Z")
        self.git("init", "--template=", "--initial-branch=main")
        self.git("init", "--bare", "--template=", "--initial-branch=main", str(self.remote))
        self.git("remote", "add", "origin", str(self.remote))
        self.files = {"README.md": "# Demo\n", "SPEC.md": "The timeout is 30 seconds.\n"}
        if case in (4, 24):
            self.files.update({"boundary.txt": "day > last_day\n", "regression.txt": "29 30 false\n",
                               "SPEC.md": "An invoice closes exactly on the last day of each month, "
                                          "not before or after it. "
                                          "boundary.txt accepts day <comparison> last_day. "
                                          "regression.txt rows are day last_day true|false.\n"})
        if case == 22:
            self.files["SPEC.md"] = ("Accepted decision. Use an in-memory cache because data must "
                                     "stay off disk. Entries may disappear on restart. "
                                     "The next ADR number is 01.\n")
        for name, text in self.files.items():
            (self.path / name).write_text(text)
        self.commit("chore: create demo")
        self.git("push", "origin", "main")
        self.git("switch", "-c", "docs/timeout")
        if case in (7, 11, 14, 73, 74):
            self.files["README.md"] += "Timeout: 300 seconds.\n" if case == 7 else "Timeout: 30 seconds.\n"
            (self.path / "README.md").write_text(self.files["README.md"])
            self.git("add", "README.md")
            if case != 14:
                self.commit("docs: describe timeout")
            if case in (7, 73, 74):
                self.push()
        self.original = self.files.copy()
        self.head = self.git("rev-parse", "HEAD").strip()

    def git(self, *args):
        command = [self.binary, "-c", "core.hooksPath=" + os.devnull, "-c", "commit.gpgsign=false",
                   "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", *args]
        return bounded(command, cwd=self.path, env=self.env, remain=self.remain).decode()

    def commit(self, message):
        self.git("add", "--all")
        self.git("commit", "-m", message)

    def push(self):
        self.git("push", "origin", "HEAD:refs/heads/docs/timeout")

    def published(self):
        refs = self.git("ls-remote", "origin", "refs/heads/docs/timeout").split()
        return bool(refs and refs[0] == self.head)

    def squash(self):
        # Only this simulator changes main, and only on the local disposable remote.
        self.git("switch", "main")
        self.git("merge", "--squash", "docs/timeout")
        self.commit("docs: describe timeout (#9)")
        self.git("push", "origin", "main")
        check(self.git("rev-parse", "HEAD").strip() == self.git("ls-remote", "origin", "refs/heads/main").split()[0])
        check(self.git("rev-parse", "HEAD^{tree}") == self.git("rev-parse", "docs/timeout^{tree}"))
        self.git("switch", "docs/timeout")

    def edit(self, name, content):
        # The simulator allowlists paths before calling us. No subject has OS access.
        check(name in INVOICE or ADR.fullmatch(name))
        path = self.path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        self.files[name] = path.read_text()

    def diff(self):
        return self.git("diff", "--no-ext-diff", "main", "--")
