#!/usr/bin/env python3
"""G1-ACC-3a: JS <-> Python byte-identity for authority_with_pq_key_auths (case 11).

Constructs an authority with pq_key_auths from a base58 PQ key string in both
JS and Python, serializes both, and verifies identical bytes.

Uses a real 2592-byte ML-DSA-87 key (valid base58 checksum) because the
wire fixture case 11 uses dummy 32-byte data that exact-size validation
correctly rejects.

Run:
  cd /workspace/repos/python-bitshares && python3 /workspace/tooling/g1_acc_3a_compare.py
  (JS portion prints its hex; this script compares to it.)
"""

import hashlib
import subprocess
import sys

sys.path.insert(0, "/workspace/repos/python-bitshares")

from bitsharesbase.pq.variants import PublicKeyVariant, KEY_TYPE_MLDSA_87

# Build a real 2592-byte ML-DSA-87 key and its base58 string.
data = bytes([0x42]) * 2592
pk = PublicKeyVariant((KEY_TYPE_MLDSA_87, data))
b58_key = pk.to_public_key_string()

from bitsharesbase.pq.pq_format import PQ_FORMAT_CURRENT, pq_format
from bitsharesbase.objects import Permission

# Serialize inside the current PQ format context (required for gated fields).
with pq_format(PQ_FORMAT_CURRENT):
    perm = Permission(
        weight_threshold=1,
        account_auths=[],
        key_auths=[],
        address_auths=[],
        pq_key_auths=[[b58_key, 1]],
    )
    py_hex = bytes(perm).hex()

# Also build the equivalent from raw (type, data) tuple for sanity.
with pq_format(PQ_FORMAT_CURRENT):
    perm_raw = Permission(
        weight_threshold=1,
        account_auths=[],
        key_auths=[],
        address_auths=[],
        pq_key_auths=[[(KEY_TYPE_MLDSA_87, data), 1]],
    )
    py_hex_raw = bytes(perm_raw).hex()

print(f"Python base58 hex:   {py_hex}")
print(f"Python raw tuple hex: {py_hex_raw}")
assert py_hex == py_hex_raw, "Python base58 and raw tuple forms must match"

# Run the JS comparison test and capture its hex output.
js_proc = subprocess.run(
    ["node", "/workspace/tooling/g1_acc_3a_js_compare.js"],
    capture_output=True,
    text=True,
    cwd="/workspace/repos/bitshares-js",
)
if js_proc.returncode != 0:
    print("JS test FAILED:")
    print(js_proc.stdout)
    print(js_proc.stderr)
    sys.exit(1)

# Extract the hex line from JS output.
js_hex = None
for line in js_proc.stdout.splitlines():
    if line.startswith("JS hex:"):
        js_hex = line.split("JS hex:", 1)[1].strip()
        break

if js_hex is None:
    print("Could not find JS hex output")
    print(js_proc.stdout)
    sys.exit(1)

print(f"JS hex:              {js_hex}")

if py_hex == js_hex:
    print("\nRESULT: JS and Python produce IDENTICAL bytes")
    sys.exit(0)
else:
    print("\nRESULT: JS and Python MISMATCH")
    sys.exit(1)
