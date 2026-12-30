#!/usr/bin/env python3
"""Generate RK-3 receive-code golden vectors.

Produces ``build/fixtures/ka_receive_code_vectors.json`` consumed verbatim by
the JS and Python SDK test suites (AX-K1 shared-vector discipline).

Canonical BTS-KA-RECEIVE/v1 binary layout (spec §8.2):
  offset  size   field
  0       1      version (0x01)
  1       1      flags   (0x00)
  2       1      identity tag (0x00)
  3       2592   ML-DSA-87 public key
  2595    1      memo tag (0x00)
  2596    1568   ML-KEM-1024 encapsulation key
  4164    4627   ML-DSA-87 binding signature
  total   8791

Binding message signed by the ML-DSA-87 key (empty FIPS 204 context):
  "BTS-KA-RECEIVE/v1" || 0x01 || 0x00 || 0x00 || mldsa_pk || 0x00 || mlkem_ek

Deposit address derived from the identity key (spec §6.2):
  address = bech32m("bts", SHA-384(0x00 || mldsa_pk)[0:20])

The corpus also carries a ``memo_kat`` section: one deterministic BSIP-139
memo envelope per valid receive code, encrypted to the code's memo key with
the recipient's 64-byte seed-form decapsulation key recorded. Both SDK test
suites decode the same envelope and must recover the same plaintext (AX-K10
cross-language interop). Envelope layout matches bitsharesbase/pq/memo.py
and lib/ecc/src/pq_memo.js::

    version(1) || sender_ek(1568) || kem_ct(1568) || nonce(12) || ct || tag

with key = HKDF-SHA-384(ss, salt=b"", info=context, L=32) and
context = SHA-384("BTS-PQ-memo-v1-pq" || sender_ek || recipient_ek ||
0x00* 33 || kem_ct); GCM plaintext = SHA-256(message)[:4] || message.

Run::

    python3 tooling/gen_receive_code_vectors.py
"""

from __future__ import annotations

import hashlib
import json
import os
import sys

from cryptography.hazmat.primitives.asymmetric import mldsa, mlkem
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
WORKSPACE_ROOT = os.path.dirname(SCRIPT_DIR)
# Shared fixture corpus consumed by both SDK test suites. Written to each repo's
# build/fixtures so tests stay self-contained within their own repo.
FIXTURE_DIRS = [
    os.path.join(WORKSPACE_ROOT, "repos", "python-bitshares", "build", "fixtures"),
    os.path.join(WORKSPACE_ROOT, "repos", "bitshares-js", "build", "fixtures"),
]

VERSION = 0x01
FLAGS = 0x00
ID_TAG = 0x00   # ML-DSA-87 signing key
MEMO_TAG = 0x00 # ML-KEM-1024 encapsulation key

ML_DSA_87_PUBLIC_KEY_SIZE = 2592
ML_KEM_1024_ENCAP_KEY_SIZE = 1568
ML_DSA_87_SIGNATURE_SIZE = 4627
RECEIVE_CODE_SIZE = (
    1 + 1 + 1 + ML_DSA_87_PUBLIC_KEY_SIZE
    + 1 + ML_KEM_1024_ENCAP_KEY_SIZE
    + ML_DSA_87_SIGNATURE_SIZE
)
BINDING_DOMAIN = b"BTS-KA-RECEIVE/v1"

# Fixed AES-GCM nonce for the deterministic memo KAT envelopes.
MEMO_KAT_NONCE = bytes(range(12))

# BIP-350 bech32m (HRP "bts").
_CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
_GEN = [0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3]
_BECH32M_CONST = 0x2BC830A3


def _polymod(values: list[int]) -> int:
    chk = 1
    for v in values:
        top = chk >> 25
        chk = (chk & 0x1FFFFFF) << 5 ^ v
        for i in range(5):
            if (top >> i) & 1:
                chk ^= _GEN[i]
    return chk


def _hrp_expand(hrp: str) -> list[int]:
    return [ord(c) >> 5 for c in hrp] + [0] + [ord(c) & 31 for c in hrp]


def _convertbits(data: bytes, frombits: int, tobits: int) -> list[int]:
    acc = 0
    bits = 0
    out: list[int] = []
    for value in data:
        acc = (acc << frombits) | value
        bits += frombits
        while bits >= tobits:
            bits -= tobits
            out.append((acc >> bits) & ((1 << tobits) - 1))
    if bits > 0:
        # Pad the final group with zero bits so the checksum covers the same
        # 5-bit stream as every conformant bech32m encoder.
        out.append((acc << (tobits - bits)) & ((1 << tobits) -1))
    return out


def bech32m_encode(hrp: str, data: bytes) -> str:
    five_bit = _convertbits(data, 8, 5)
    combined = _hrp_expand(hrp) + five_bit + [0] * 6
    checksum = [
        ((_polymod(combined) ^ _BECH32M_CONST) >> (5 * (5 - i))) & 31
        for i in range(6)
    ]
    return hrp + "1" + "".join(_CHARSET[d] for d in five_bit + checksum)


def derive_address(mldsa_pk: bytes) -> str:
    """bech32m("bts", SHA-384(0x00 || mldsa_pk)[0:20]) per spec §6.2."""
    digest = hashlib.sha384(b"\x00" + mldsa_pk).digest()[:20]
    return bech32m_encode("bts", digest)


def _binding_message(mldsa_pk: bytes, mlkem_ek: bytes) -> bytes:
    return (
        BINDING_DOMAIN
        + bytes([VERSION, FLAGS, ID_TAG])
        + mldsa_pk
        + bytes([MEMO_TAG])
        + mlkem_ek
    )


def _build_code(mldsa_pk: bytes, mlkem_ek: bytes, signature: bytes) -> bytes:
    return (
        bytes([VERSION, FLAGS, ID_TAG])
        + mldsa_pk
        + bytes([MEMO_TAG])
        + mlkem_ek
        + signature
    )


def _flip(data: bytes, index: int) -> bytes:
    b = bytearray(data)
    b[index] ^= 0xFF
    return bytes(b)


def _mlkem_seed(tag: bytes) -> bytes:
    """Deterministic 64-byte ML-KEM seed derived from a tag (FIPS 203)."""
    return hashlib.sha512(tag).digest()


def generate_valid() -> list[dict]:
    """Generate two valid receive codes with deterministic seeds."""
    vectors: list[dict] = []
    # Fixed ML-DSA and ML-KEM seeds make every key reproducible across runs
    # (FIPS 204 / FIPS 203 seeded keygen).
    mldsa_seeds = [
        bytes.fromhex("aa" * 32),
        bytes.fromhex("bb" * 32),
    ]
    for i, seed in enumerate(mldsa_seeds):
        sk = mldsa.MLDSA87PrivateKey.from_seed_bytes(seed)
        mldsa_pk = sk.public_key().public_bytes_raw()
        kem_dk = mlkem.MLKEM1024PrivateKey.from_seed_bytes(
            _mlkem_seed(b"bts-ka-memo-ek-%d" % i)
        )
        mlkem_ek = kem_dk.public_key().public_bytes_raw()
        # Seed-form decapsulation key (64 bytes), consumed by the SDK test
        # suites to decode the memo KAT envelopes below.
        memo_dk_seed = kem_dk.private_bytes_raw()
        msg = _binding_message(mldsa_pk, mlkem_ek)
        sig = sk.sign(msg, context=b"")
        code = _build_code(mldsa_pk, mlkem_ek, sig)
        address = derive_address(mldsa_pk)
        vectors.append({
            "case_id": f"valid-{i + 1}",
            "version": VERSION,
            "flags": FLAGS,
            "identity_pk": mldsa_pk.hex(),
            "memo_ek": mlkem_ek.hex(),
            "memo_dk_seed": memo_dk_seed.hex(),
            "binding_sig": sig.hex(),
            "binding_message": msg.hex(),
            "address": address,
            "full_binary": code.hex(),
        })
    return vectors


def _memo_context(sender_ek: bytes, recipient_ek: bytes, kem_ct: bytes) -> bytes:
    """BSIP-139 KDF context, pure-PQ mode (memo.py::_context)."""
    h = hashlib.sha384()
    h.update(b"BTS-PQ-memo-v1-pq")
    h.update(sender_ek)
    h.update(recipient_ek)
    h.update(b"\x00" * 33)  # sender classical pub, zero in pure PQ
    h.update(kem_ct)
    return h.digest()


def generate_memo_kat(valid: list[dict]) -> list[dict]:
    """One deterministic BSIP-139 memo envelope per valid receive code.

    The envelope encrypts to the receive code's memo key; the recipient's
    seed-form decapsulation key is recorded so JS and Python test suites can
    independently decode the same bytes and assert the same plaintext.
    """
    messages = [
        "hello key-addressed transfer",
        "memo to bts1 key address",
    ]
    kats: list[dict] = []
    for i, entry in enumerate(valid):
        recipient_ek = bytes.fromhex(entry["memo_ek"])
        recipient_dk = mlkem.MLKEM1024PrivateKey.from_seed_bytes(
            bytes.fromhex(entry["memo_dk_seed"])
        )
        # Deterministic ephemeral sender key; its ek is what goes on the wire.
        sender_dk = mlkem.MLKEM1024PrivateKey.from_seed_bytes(
            _mlkem_seed(b"bts-ka-memo-sender-%d" % i)
        )
        sender_ek = sender_dk.public_key().public_bytes_raw()
        ss, kem_ct = recipient_dk.public_key().encapsulate()
        context = _memo_context(sender_ek, recipient_ek, kem_ct)
        key = HKDF(
            algorithm=hashes.SHA384(), length=32, salt=b"", info=context
        ).derive(ss)
        message = messages[i].encode("utf8")
        plaintext = hashlib.sha256(message).digest()[:4] + message
        ct_and_tag = AESGCM(key).encrypt(MEMO_KAT_NONCE, plaintext, None)
        envelope = (
            bytes([0x01]) +  sender_ek +  kem_ct +  MEMO_KAT_NONCE + ct_and_tag
        )
        kats.append({
            "case_id": f"memo-kat-{i + 1}",
            "memo_ek": entry["memo_ek"],
            "memo_dk_seed": entry["memo_dk_seed"],
            "sender_ek": sender_ek.hex(),
            "kem_ct": kem_ct.hex(),
            "nonce": MEMO_KAT_NONCE.hex(),
            "message": messages[i],
            "plaintext_hex": plaintext.hex(),
            "envelope_hex": envelope.hex(),
        })
    return kats


def generate_negative(valid: list[dict]) -> list[dict]:
    """Derive negative vectors by tampering a valid code."""
    base = valid[0]
    pk = bytes.fromhex(base["identity_pk"])
    ek = bytes.fromhex(base["memo_ek"])
    sig = bytes.fromhex(base["binding_sig"])
    code = bytes.fromhex(base["full_binary"])

    negative: list[dict] = []

    def entry(case_id: str, kind: str, binary: bytes, reason: str) -> dict:
        return {
            "case_id": case_id,
            "kind": kind,
            "full_binary": binary.hex(),
            "reason": reason,
        }

    negative.append(entry(
        "negative-tampered-pk", "tampered_pk",
        _flip(code, 3),  # first byte of identity pk
        "identity key byte tampered -> address/signature mismatch",
    ))
    negative.append(entry(
        "negative-tampered-ek", "tampered_ek",
        _flip(code, 2596),  # first byte of memo ek
        "memo key byte tampered -> binding signature fails",
    ))
    negative.append(entry(
        "negative-tampered-sig", "tampered_sig",
        _flip(code, 4164),  # first byte of binding signature
        "binding signature byte tampered -> signature verification fails",
    ))
    negative.append(entry(
        "negative-truncated", "truncated",
        code[:-1],
        "code missing trailing byte -> length check fails",
    ))
    negative.append(entry(
        "negative-wrong-tag", "wrong_tag",
        bytes([VERSION, FLAGS, 0x01]) + pk + bytes([MEMO_TAG]) + ek + sig,
        "identity tag is 0x01 instead of 0x00",
    ))
    negative.append(entry(
        "negative-wrong-version", "wrong_version",
        bytes([0x02, FLAGS, ID_TAG]) + pk + bytes([MEMO_TAG]) + ek + sig,
        "version is 0x02 instead of 0x01",
    ))
    negative.append(entry(
        "negative-nonzero-flags", "nonzero_flags",
        bytes([VERSION, 0x01, ID_TAG]) + pk + bytes([MEMO_TAG]) + ek + sig,
        "flags byte is nonzero",
    ))

    # address_mismatch: valid code but the targeted address belongs to a
    # different key.
    other_pk = mldsa.MLDSA87PrivateKey.from_seed_bytes(bytes.fromhex("cc" * 32))
    other_address = derive_address(other_pk.public_key().public_bytes_raw())
    negative.append({
        "case_id": "negative-address-mismatch",
        "kind": "address_mismatch",
        "full_binary": code.hex(),
        "address": other_address,
        "reason": "code's key hashes to a different address than targeted",
    })

    return negative


def main() -> None:
    valid = generate_valid()
    negative = generate_negative(valid)
    memo_kat = generate_memo_kat(valid)
    corpus = {
        "format": "BTS-KA-RECEIVE/v1",
        "code_size": RECEIVE_CODE_SIZE,
        "valid": valid,
        "negative": negative,
        "memo_kat": memo_kat,
    }
    for fixture_dir in FIXTURE_DIRS:
        os.makedirs(fixture_dir, exist_ok=True)
        path = os.path.join(fixture_dir, "ka_receive_code_vectors.json")
        with open(path, "w") as f:
            json.dump(corpus, f, indent=2, sort_keys=True)
            f.write("\n")
        print(
            f"wrote {path}: {len(valid)} valid, {len(negative)} negative, "
            f"{len(memo_kat)} memo KAT vectors"
        )


if __name__ == "__main__":
    main()
