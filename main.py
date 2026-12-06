#!/usr/bin/env python3
"""Entry point for the 12-05 news image (v3).

This is the only file the grading machine executes. It copies the
pre-rendered entry.png that ships beside it into
$MAKEFUN_OUTPUT_DIR/entry.png. After the copy it verifies the byte
count and the SHA-256 of the output, and exits 1 on any mismatch, so
a bad image can never be shipped. Only the Python standard library
is used; there is no image work and no network access here.
"""

import hashlib
import os
import shutil
import sys

EXPECTED_BYTES = 507575
EXPECTED_SHA256 = "96d8f438d0c1d85bba6ed9ec7dcd1ae538433f39a5594e2eb99b55db7688caf3"
ENTRY = "entry.png"


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify(path, label):
    if not os.path.isfile(path):
        print(f"error: {label} missing: {path}", file=sys.stderr)
        return False
    size = os.path.getsize(path)
    if size != EXPECTED_BYTES:
        print(
            f"error: {label} has {size} bytes, expected {EXPECTED_BYTES}",
            file=sys.stderr,
        )
        return False
    digest = sha256_of(path)
    if digest != EXPECTED_SHA256:
        print(f"error: {label} sha256 mismatch: {digest}", file=sys.stderr)
        return False
    return True


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, ENTRY)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    dest = os.path.join(out_dir, ENTRY)

    if not verify(source, "source entry.png"):
        return 1

    os.makedirs(out_dir, exist_ok=True)
    shutil.copyfile(source, dest)

    if not verify(dest, "output entry.png"):
        return 1

    print(f"ok: wrote {dest} ({EXPECTED_BYTES} bytes, sha256 {EXPECTED_SHA256})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
