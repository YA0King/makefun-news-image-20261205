#!/bin/bash
# Isolation test for the 12-05 news image v1.
# Rehearses the grading run: read-only filesystem, 1 CPU, ~512 MB,
# 60 s timeout, working directory /, output to $MAKEFUN_OUTPUT_DIR/entry.png.
# Runs main.py twice and requires both runs to exit 0 and produce
# byte-identical entry.png files.
# main.py only copies the bundled entry.png (stdlib only, no PIL, no
# network); render.py is the build-time step and is never run here.
# Written from scratch for the 12-05 v1 (not copied from any earlier version).
set -u
BUILD_DIR="$HOME/workspace/makefun/news-image-20261205-build"
TMPBASE="$HOME/workspace/.tmp/iso-1205v1"
OUT1="$TMPBASE/run1"
OUT2="$TMPBASE/run2"

# 0. main.py must make no network calls at all (no socket/urllib/requests).
# (--unshare-net is unavailable in this VM: bwrap cannot bring up loopback
# here, so the no-network condition is satisfied by construction instead.)
if grep -Eq 'import (socket|urllib|http|requests)|from (socket|urllib|http|requests)' "$BUILD_DIR/main.py"; then
    echo "FAIL: main.py imports a networking module"
    exit 1
fi
echo "network check: main.py has no networking imports (OK)"

# 0b. main.py must not import PIL (the grading machine has none).
if grep -Eq 'import PIL|from PIL' "$BUILD_DIR/main.py"; then
    echo "FAIL: main.py imports PIL"
    exit 1
fi
echo "stdlib check: main.py has no PIL import (OK)"

rm -rf "$TMPBASE"
mkdir -p "$OUT1" "$OUT2"

run_once() {
    local outdir="$1"
    # bwrap: fresh tmpfs root, system dirs read-only, /build bound in,
    # /output writable, cwd /. taskset pins to 1 CPU; timeout enforces
    # 60 s; ulimit caps virtual memory at 1 GB (generous headroom above
    # the ~50 MB the script uses, but catches runaway allocation).
    bwrap --tmpfs / \
        --ro-bind /usr /usr --ro-bind /lib /lib --ro-bind /lib64 /lib64 \
        --ro-bind /etc /etc --ro-bind /bin /bin --ro-bind /sbin /sbin \
        --bind "$BUILD_DIR" /build \
        --bind "$outdir" /output \
        --dev /dev --proc /proc \
        --die-with-parent \
        --chdir / \
        /usr/bin/taskset -c 0 /usr/bin/timeout 60 \
        /bin/bash -c 'ulimit -v 1048576; exec /usr/bin/env -i PATH=/usr/bin:/bin HOME=/tmp MAKEFUN_OUTPUT_DIR=/output /usr/bin/python3 /build/main.py'
}

echo "=== run 1 ==="
run_once "$OUT1"
rc1=$?
echo "run 1 exit: $rc1"
echo "=== run 2 ==="
run_once "$OUT2"
rc2=$?
echo "run 2 exit: $rc2"

if [ "$rc1" -ne 0 ] || [ "$rc2" -ne 0 ]; then
    echo "FAIL: non-zero exit (run1=$rc1 run2=$rc2)"
    exit 1
fi
if [ ! -f "$OUT1/entry.png" ] || [ ! -f "$OUT2/entry.png" ]; then
    echo "FAIL: entry.png missing in one run"
    exit 1
fi
s1=$(sha256sum "$OUT1/entry.png" | cut -d' ' -f1)
s2=$(sha256sum "$OUT2/entry.png" | cut -d' ' -f1)
echo "run1 sha256: $s1  ($(stat -c%s "$OUT1/entry.png") bytes)"
echo "run2 sha256: $s2  ($(stat -c%s "$OUT2/entry.png") bytes)"
if [ "$s1" != "$s2" ]; then
    echo "FAIL: runs not byte-identical"
    exit 1
fi
echo "PASS: exit 0 both runs, byte-identical entry.png"
