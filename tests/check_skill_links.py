"""Check installed skills using this repository's inline Markdown links."""

import os
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit


def check_skill(skill):
    entry = skill / "SKILL.md"
    pending = [entry]
    reached = set()
    while pending:
        page = pending.pop()
        if page in reached:
            continue
        reached.add(page)
        if page.suffix != ".md":
            continue
        if not page.is_file():
            sys.exit(f"Missing skill page: {page}")
        body = page.read_text(encoding="utf-8")
        if not body.strip():
            sys.exit(f"Empty skill page: {page}")
        for href in re.findall(r"\]\(([^)\n]+)\)", body):
            url = urlsplit(href)
            if url.scheme or url.netloc or not url.path:
                continue
            # Normalize .. before following installation symlinks to sibling skills.
            target = Path(os.path.normpath(page.parent / unquote(url.path)))
            if skill.parent not in target.parents:
                sys.exit(f"{page}: link outside installed skills: {href}")
            if target.name == "SKILL.md" and target != entry:
                sys.exit(f"{page}: select a sibling skill by name: {href}")
            if not target.is_file() or not target.stat().st_size:
                sys.exit(f"{page}: missing or empty link target: {href}")
            # A sibling's links cannot make a skill's own resources discoverable.
            if skill in target.parents:
                pending.append(target)

    for folder in ("references", "assets"):
        for resource in (skill / folder).rglob("*.md"):
            if resource not in reached:
                sys.exit(f"{resource} is unreachable from {entry}")


if __name__ == "__main__":
    for installed in sorted(Path(sys.argv[1]).iterdir()):
        check_skill(installed)
