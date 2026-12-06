#!/usr/bin/env python3
"""Ship the pre-rendered 5 December 2026 news poster (v3) to the
grading output directory.

This is the only file the grading run executes. It uses nothing but the
Python standard library (the grading machine has no PIL and no
network): it copies the bundled entry.png into $MAKEFUN_OUTPUT_DIR
/entry.png and refuses to finish unless the copy is exactly the
expected size and SHA-256. If anything is off it exits 1 so a bad
artifact never ships.
"""

import hashlib
import os
import shutil
import sys

# The poster pre-rendered at build time by render.py (PIL). Fill these
# two values in from the rendered file before submitting.
EXPECTED_BYTES = 507575
EXPECTED_SHA256 = "96d8f438d0c1d85bba6ed9ec7dcd1ae538433f39a5594e2eb99b55db7688caf3"

BUNDLED_NAME = "entry.png"


def digest_of(path):
    """SHA-256 of a file, streamed in 1 MB chunks."""
    hasher = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(1024 * 1024)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    bundled = os.path.join(here, BUNDLED_NAME)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.getcwd()
    dest = os.path.join(out_dir, BUNDLED_NAME)

    if not os.path.isfile(bundled):
        print("error: bundled %s not found next to main.py" % BUNDLED_NAME,
              file=sys.stderr)
        return 1

    os.makedirs(out_dir, exist_ok=True)
    shutil.copyfile(bundled, dest)

    actual_bytes = os.path.getsize(dest)
    actual_sha = digest_of(dest)
    if actual_bytes != EXPECTED_BYTES or actual_sha != EXPECTED_SHA256:
        print("error: entry.png mismatch: got %d bytes sha256 %s, "
              "expected %d bytes sha256 %s"
              % (actual_bytes, actual_sha,
                 EXPECTED_BYTES, EXPECTED_SHA256), file=sys.stderr)
        return 1

    print("wrote %s (%d bytes, sha256 %s)"
          % (dest, actual_bytes, actual_sha))
    return 0


if __name__ == "__main__":
    sys.exit(main())
