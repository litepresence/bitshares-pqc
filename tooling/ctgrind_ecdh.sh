#!/usr/bin/env bash
# Build and run the ctgrind ECDH harness plus negative control under the
# locally provisioned valgrind (no root required).
set -euo pipefail
ROOT=/workspace
CORE=$ROOT/repos/bitshares-core
FC=$CORE/libraries/fc
VENDOR=$FC/vendor/secp256k1-zkp
VG_ROOT=$ROOT/tooling/valgrind_local
VG_DEBUG=$ROOT/tooling/valgrind_local_debug/usr/lib/debug
PROOT_ROOT=$ROOT/tooling/proot_local
PROOT=$PROOT_ROOT/usr/bin/proot
PROOT_LIB=$PROOT_ROOT/usr/lib/x86_64-linux-gnu
VG=$VG_ROOT/usr/bin/valgrind
VG_LIB=$VG_ROOT/usr/libexec/valgrind
INC=$VG_ROOT/usr/include
OUT=$ROOT/build/G08_F2_ctgrind_ecdh.log

mkdir -p "$ROOT/build"

gcc -O2 -g \
  -I "$VENDOR" -I "$VENDOR/src" -I "$INC" \
  -DUSE_FIELD_10X26 -DUSE_FIELD_INV_BUILTIN \
  -DUSE_NUM_NONE -DUSE_SCALAR_8X32 -DUSE_SCALAR_INV_BUILTIN \
  "$ROOT/tooling/ctgrind_ecdh.c" -o "$ROOT/tooling/ctgrind_ecdh"
gcc -O2 -g -I "$INC" \
  "$ROOT/tooling/ctgrind_negative.c" -o "$ROOT/tooling/ctgrind_negative"

run_vg() {
  LD_LIBRARY_PATH="$PROOT_LIB" "$PROOT" -b "$VG_DEBUG:/usr/lib/debug" \
    env VALGRIND_LIB="$VG_LIB" "$VG" \
    --error-exitcode=42 --track-origins=yes "$@"
}

{
  echo "=== ctgrind ECDH scalar multiply (expect 0 errors) ==="
  set +e
  run_vg "$ROOT/tooling/ctgrind_ecdh" 2>&1
  ecdh_rc=$?
  echo "ecdh_rc=$ecdh_rc"
  echo "=== ctgrind negative control (expect errors, rc=42) ==="
  run_vg "$ROOT/tooling/ctgrind_negative" 2>&1
  neg_rc=$?
  echo "negative_rc=$neg_rc"
  set -e
  if [ "$ecdh_rc" -ne 0 ]; then
    echo "FAIL: ctgrind harness reported errors" >&2
    exit 1
  fi
  if [ "$neg_rc" -ne 42 ]; then
    echo "FAIL: negative control was not detected" >&2
    exit 1
  fi
  echo "CTGRIND_PASS"
} | tee "$OUT"

# Save the negative control separately for audit evidence.
run_vg "$ROOT/tooling/ctgrind_negative" > "$ROOT/build/G08_F4_ctgrind_negative.log" 2>&1 || true
