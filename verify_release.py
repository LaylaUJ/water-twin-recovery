"""Verify the distributed files and the original pretest lock, offline."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent

def verify(base, name, expected):
    path = (base / name).resolve()
    if not path.is_relative_to(base) or not path.is_file():
        raise SystemExit(f"Missing or invalid file {name}")
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise SystemExit(f"Checksum mismatch for {name}")

entries = (root / "SHA256SUMS").read_text(encoding="utf8").splitlines()
for line in entries:
    digest, name = line.split("  ", 1)
    verify(root, name, digest)
study = root / "phase13"
lock = json.loads((study / "lock.json").read_bytes())
for name, digest in lock.items():
    verify(study, name, digest)
print(f"Verified {len(entries)} files and {len(lock)} pretest inputs.")
