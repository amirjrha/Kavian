"""Create the release asset only from tracked files. Do not pack the working directory."""

import hashlib
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

root = Path(__file__).resolve().parents[1]
path = root.parent / "Kavian-Panel-2.0.0.zip"
files = sorted(
    s for s in subprocess.check_output(["git", "ls-files", "-z"], cwd=root).decode().split("\0") if s
)
assert "README.md" in files and "ops/host.py" in files and ".github/workflows/release.yml" in files
with ZipFile(path, "w") as archive:
    for name in files:
        p = root / name
        assert p.is_file() and not p.is_symlink()
        info = ZipInfo("Kavian/" + name, (2026, 12, 30, 0, 0, 0))
        info.create_system = 3
        info.external_attr = (0o100755 if name == "ops/host.py" else 0o100644) << 16
        archive.writestr(info, p.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
with ZipFile(path) as a:
    assert a.testzip() is None
    for name in files:
        assert a.read("Kavian/" + name) == (root / name).read_bytes()
result = hashlib.sha256(path.read_bytes()).hexdigest() + "  " + path.name + "\n"
(path.parent / "SHA256SUMS").write_text(result, encoding="utf-8", newline="\n")
print(result)
