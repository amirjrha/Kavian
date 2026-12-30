"""Packing and CI checks. Only inspect the checkout's tracked sources."""

import ast
import json
import re
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
files = {n for n in subprocess.check_output(["git", "ls-files", "-z"], cwd=root).decode().split("\0") if n}
for name in files:
    assert not re.search(
        r"(?i)(^|/)(\.env|panel\.env|state|\.ssh|backups|private|secret|node_modules|__pycache__)(/|$)|\.(?:pem|pfx|key|sql|db|pyc|kvb|kvx|tgz|zip|log|dump|sqlite3?)$",
        name,
    ), name
    p = root / name
    assert p.is_file() and not p.is_symlink() and p.stat().st_size < 5_000_000, name
    if name.endswith((".ttf", ".png")):
        continue
    body = p.read_text("utf8")
    assert not re.search(
        r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----|github_pat_[a-zA-Z0-9_]{40,}|gh[pousr]_[a-zA-Z0-9]{32,}|AKIA[A-Z0-9]{16}|[0-9]{9,12}:[a-zA-Z0-9_-]{33,}|[A-Z]:\\Users\\",
        body,
    ), name
    if name.endswith(".py"):
        ast.parse(body)
    if name.startswith("web/"):
        assert not re.search("pasarguard|bridge\\.js|native\\.css", body, re.I), name
    if name.endswith(".md"):
        for ref in re.findall(r'\]\(([^) #]+)(?:#[^)]*)?\)|src="([^"]+)"', body):
            target = next(x for x in ref if x)
            if target.startswith("https://"):
                continue
            assert (p.parent / target).resolve().relative_to(root).as_posix() in files, (name, target)
assert json.loads((root / "release.json").read_text())["version"] == "2.0.0"
assert (root / "Dockerfile").read_text().startswith("FROM python:")
print("Verified", len(files), "tracked files")
