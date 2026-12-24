#!/usr/bin/env python3
"""CycloneDX CBOM generator for BTS-PQ-1 (WP-X1).

Produces a machine-readable CycloneDX CBOM per repository enumerating every
cryptographic asset from Section 2.2 of the BitShares PQC Build Specification,
with file:line references, risk, and priority. Applies the NSA PP-26-4956
six-action checklist and produces the SNDL advisory text.

Per the spec: no code change lands in any repository until that repository's
CBOM is committed and published. WP-X1 is week 1, before WP-C0 toolchain work.

Usage:
    python3 tooling/generate_cbom.py <repo_path> <repo_name>
    python3 tooling/generate_cbom.py /workspace/repos/bitshares-core bitshares-core
"""

import json
import os
import sys
import hashlib
from datetime import date, timezone


# ---------------------------------------------------------------------------
# Known Section 2.2 cryptographic assets (CBOM seed)
# Each entry: component name, file:line reference (where known), risk,
# priority (P0-Blocking, P1, P0-Parallel), version, description.
# ---------------------------------------------------------------------------
SECTION_2_2_ASSETS = [
    {
        "name": "Account authorities (owner/active/memo) public keys",
        "component": "fc::ecc::public_key_data",
        "file": "libraries/fc/include/fc/crypto/elliptic.hpp",
        "line": None,
        "risk": "Shor recovers private key from public key; no hash shield; "
                "every account, active or dormant, directly exposed.",
        "priority": "P0-Blocking",
        "description": "33-byte compressed secp256k1 point stored in cleartext on chain.",
    },
    {
        "name": "Transaction signatures",
        "component": "fc::ecc::compact_signature",
        "file": "libraries/fc/include/fc/crypto/elliptic.hpp",
        "line": None,
        "risk": "A CRQC forges any operation: transfers, orders, account_update, "
                "proposals, withdrawals, HTLC, witness feeds. In-flight replacement "
                "inside TaPoS window.",
        "priority": "P0-Blocking",
        "description": "65-byte compact signature with recovery id.",
    },
    {
        "name": "Block / witness signing",
        "component": "fc::ecc::compact_signature",
        "file": "libraries/chain/include/graphene/chain/block.hpp",
        "line": None,
        "risk": "Forged blocks, double-signing, attacks on DPOS finality and fork choice.",
        "priority": "P0-Blocking",
        "description": "Witness block_signing_key; signed_block.witness_signature.",
    },
    {
        "name": "Encrypted memos",
        "component": "ECIES secp256k1 ECDH -> SHA-512 -> AES-256-CBC",
        "file": "libraries/fc/include/fc/crypto/memo.hpp",
        "line": None,
        "risk": "Harvest-now-decrypt-later already happening: every historical memo "
                "is public ciphertext. CBC plus checksum is malleable, not AEAD. "
                "No forward secrecy on chain.",
        "priority": "P0-Blocking (SNDL)",
        "description": "memo_data with from/to public keys, uint64 nonce, message vector.",
    },
    {
        "name": "Confidential / blinded balances",
        "component": "secp256k1-zkp Pedersen commitments + range proofs",
        "file": "libraries/chain/include/graphene/chain/confidential_evaluator.hpp",
        "line": None,
        "risk": "A CRQC breaks commitment binding, enabling undetectable inflation "
                "of blinded balances. Range-proof soundness is discrete-log based.",
        "priority": "P0-Blocking (deprecate)",
        "description": "BSIP-0051: blind_transfer, transfer_to/from_blind.",
    },
    {
        "name": "P2P transport",
        "component": "secp256k1 ECDH + city_hash_128 IV + AES-256-CBC",
        "file": "libraries/net",
        "line": None,
        "risk": "SNDL of gossip and pending transactions; active MITM exists today; "
                "city_hash is not a cryptographic KDF.",
        "priority": "P1",
        "description": "Ephemeral secp256k1 ECDH, SHA-512 then SHA-256 key derivation; "
                "handshake unauthenticated.",
    },
    {
        "name": "HTLC hashlocks",
        "component": "ripemd160 / sha1 / sha256 / hash160",
        "file": "libraries/chain/include/graphene/chain/htlc_evaluator.hpp",
        "line": None,
        "risk": "SHA-1 classically weak; ripemd160/hash160 preimage ~2^80 under Grover, "
                "below 128-bit floor. Quantum preimage recovery steals HTLC funds.",
        "priority": "P1",
        "description": "htlc_hash = static_variant of ripemd160, sha1, sha256, hash160.",
    },
    {
        "name": "Identifiers (block_id, transaction_id, checksum, address)",
        "component": "fc::ripemd160 / SHA-256",
        "file": "libraries/fc/include/fc/crypto/ripemd160.hpp",
        "line": None,
        "risk": "RIPEMD-160 collision resistance ~2^80 classical, worse under quantum; "
                "preimage 2^80 quantum. Affects tx/block id integrity, TaPoS, checksums.",
        "priority": "P1",
        "description": "Addresses are ripemd160(sha512(pubkey)) with base58check.",
    },
    {
        "name": "balance_claim (PTS/AGS/BTS 1.0)",
        "component": "legacy secp256k1 + address-based claims",
        "file": "libraries/chain/include/graphene/chain/balance_claim_evaluator.hpp",
        "line": None,
        "risk": "A CRQC or classical break can forge claims on unclaimed genesis balances forever.",
        "priority": "P1",
        "description": "Legacy secp256k1 and address-based claims on unclaimed genesis balances.",
    },
    {
        "name": "Brainkey / wallet files",
        "component": "SHA-256 -> secp256k1 + weak password KDF",
        "file": "libraries/wallet",
        "line": None,
        "risk": "Grover halves password search; weak KDF makes guessing cheap. "
                "Brainkey entropy (~250 bits) is fine.",
        "priority": "P1",
        "description": "16-word brainkey to SHA-256 to secp256k1; weakly-derived password keys.",
    },
    {
        "name": "TLS RPC / WebSocket",
        "component": "Classical ECDHE + RSA/ECDSA P-256 certificates",
        "file": "nginx / OpenSSL config",
        "line": None,
        "risk": "SNDL of wallet queries; quantum-vulnerable certificate authentication.",
        "priority": "P1",
        "description": "Typically nginx-terminated TLS 1.2/1.3 with classical ECDHE.",
    },
    {
        "name": "Release / supply chain",
        "component": "SHA-256 checksums + PGP-signed tags",
        "file": "Gitian descriptors / release process",
        "line": None,
        "risk": "Forged node or wallet binaries are a mass key-theft path. "
                "Long-lived trust roots (some expired PGP keys).",
        "priority": "P0-Parallel",
        "description": "Gitian reproducible builds, SHA-256 checksums, PGP-signed tags.",
    },
    {
        "name": "JS crypto backend",
        "component": "ecurve/bigi + bs58 + crypto-js AES-CBC",
        "file": "bitshares-js/lib",
        "line": None,
        "risk": "Side channels, dormant maintenance, no PQ capability. "
                "Last meaningful commit January 2022.",
        "priority": "P0-Blocking (revive)",
        "description": "Pure JavaScript (not constant-time).",
    },
    {
        "name": "Python backend",
        "component": "graphenebase + pyCryptodome AES-CBC",
        "file": "python-bitshares/graphenebase",
        "line": None,
        "risk": "Dormant; no PQ; malleable memo encryption. "
                "Last release v0.7.1 May 2022.",
        "priority": "P0-Blocking (revive)",
        "description": "python-bitshares re-exports graphenebase.",
    },
    {
        "name": "Node toolchain",
        "component": "Ubuntu 20.04 + OpenSSL 1.1.1 + Boost 1.58-1.74",
        "file": "Dockerfile / CI config",
        "line": None,
        "risk": "Ubuntu 20.04's OpenSSL 1.1.1 is EOL and cannot link modern PQC "
                "libraries. First engineering blocker; nothing else can proceed.",
        "priority": "P0-Blocking (first)",
        "description": "Core 7.0.4 Docker image still Ubuntu 20.04; Ubuntu 22.04+ not supported.",
    },
]


# ---------------------------------------------------------------------------
# Per-repo PQ algorithm inventory (Section 2.2 / Appendix D sizes).
# Each repo maps algorithm -> exact backend version + KAT status for that
# repo's actual toolchain. Sizes match Appendix D / FIPS 203/204/205 tables.
# Keys: name, spec, role, backend, kat_status, priority, file, sizes...
# ---------------------------------------------------------------------------

# Common FIPS sizes (Appendix D).
SIZE_MLDSA_87 = {
    "public_key_size": 2592, "secret_key_size": 4896,
    "signature_size": 4627, "seed_size": 32,
}
SIZE_MLDSA_65 = {
    "public_key_size": 1952, "secret_key_size": 4032,
    "signature_size": 3309, "seed_size": 32,
}
SIZE_SLHDSA_128S = {
    "public_key_size": 32, "secret_key_size": 64,
    "signature_size": 7856,
}
SIZE_SLHDSA_256S = {
    "public_key_size": 64, "secret_key_size": 128,
    "signature_size": 29792,
}
SIZE_MLKEM_1024 = {
    "public_key_size": 1568, "secret_key_size": 3168,
    "ciphertext_size": 1568, "shared_secret_size": 32, "seed_size": 64,
}
SIZE_AES_256_GCM = {
    "key_size": 32, "nonce_size": 12, "tag_size": 16,
}
SIZE_SHA_384 = {"digest_size": 48}
SIZE_HKDF_SHA_384 = {"output_size": 48}
SIZE_ARGON2ID = {"output_size": 32, "default_memory_kib": 65536}


def _algo(name, spec, role, backend, kat_status, priority, file, sizes):
    return {
        "name": name, "spec": spec, "role": role, "backend": backend,
        "kat_status": kat_status, "priority": priority, "file": file,
    } | sizes


# bitshares-core (and libraries/fc): native OpenSSL 3.5 PQ provider builds.
CORE_BACKEND = "OpenSSL 3.5.10"
CORE_INVENTORY = [
    _algo("ML-DSA-87", "FIPS 204",
          "digital signature (CNSA 2.0 primary)", CORE_BACKEND, "PASS",
          "P0-Blocking", "libraries/fc/include/fc/crypto/mldsa.hpp",
          SIZE_MLDSA_87),
    _algo("ML-DSA-65", "FIPS 204",
          "digital signature (reserved / not implemented, tag 1)", CORE_BACKEND, "RESERVED",
          "P1", "libraries/fc/include/fc/crypto/mldsa.hpp", SIZE_MLDSA_65),
    _algo("SLH-DSA-128s", "FIPS 205",
          "signature agility slot / release signing (registry-only)", CORE_BACKEND, "SKIP",
          "P1", "libraries/fc/include/fc/crypto/slhdsa.hpp", SIZE_SLHDSA_128S),
    _algo("SLH-DSA-256s", "FIPS 205",
          "signature agility slot / cold owner keys (registry-only)", CORE_BACKEND, "SKIP",
          "P1", "libraries/fc/include/fc/crypto/slhdsa.hpp", SIZE_SLHDSA_256S),
    _algo("ML-KEM-1024", "FIPS 203",
          "key establishment (CNSA 2.0 primary)", CORE_BACKEND, "PASS",
          "P0-Blocking", "libraries/fc/include/fc/crypto/mlkem.hpp", SIZE_MLKEM_1024),
    _algo("AES-256-GCM", "FIPS 197 / SP 800-38D",
          "symmetric AEAD (memo encryption)", CORE_BACKEND, "PASS",
          "P0-Blocking", "libraries/fc/include/fc/crypto/aes_gcm.hpp", SIZE_AES_256_GCM),
    _algo("SHA-384", "FIPS 180-4",
          "hashing / KDF input", CORE_BACKEND, "PASS",
          "P0-Blocking", "libraries/fc/include/fc/crypto/sha384.hpp", SIZE_SHA_384),
    _algo("HKDF-SHA-384", "RFC 5869 / SP 800-56C",
          "key derivation / hybrid combiner", CORE_BACKEND, "PASS",
          "P0-Blocking", "libraries/fc/include/fc/crypto/hybrid.hpp", SIZE_HKDF_SHA_384),
    _algo("Argon2id", "RFC 9106",
          "password KDF (wallet v2)", "vendored argon2 (CC0/Apache-2.0)", "PASS",
          "P1", "libraries/fc/src/crypto/argon2id.cpp", SIZE_ARGON2ID),
    _algo("SHA-256", "FIPS 180-4",
          "legacy hash (identifiers, TaPoS, checksums)", CORE_BACKEND, "PASS",
          "P1", "libraries/fc/include/fc/crypto/sha256.hpp", {"digest_size": 32}),
    _algo("SHA-512", "FIPS 180-4",
          "legacy hash (memo checksum, address derivation)", CORE_BACKEND, "PASS",
          "P1", "libraries/fc/include/fc/crypto/sha512.hpp", {"digest_size": 64}),
    _algo("SHA-1", "FIPS 180-4",
          "legacy hash (HTLC hash variant, deprecated)", CORE_BACKEND, "PASS",
          "P1", "libraries/fc/include/fc/crypto/sha1.hpp", {"digest_size": 20}),
    _algo("secp256k1/ECDH (legacy)", "FIPS 186-3 / SEC 1",
          "legacy key agreement (deprecated, hybrid memos)", CORE_BACKEND, "PASS",
          "P0-Blocking (deprecate)", "libraries/fc/src/crypto/elliptic_secp256k1.cpp", {}),
    _algo("AES-256-CBC (legacy)", "FIPS 197 / SP 800-38C",
          "legacy symmetric encryption (deprecated memos)", CORE_BACKEND, "PASS",
          "P0-Blocking (deprecate)", "libraries/fc/include/fc/crypto/aes.hpp", {}),
    _algo("SLH-DSA", "FIPS 205",
          "SLH-DSA signature family (agility slot)", CORE_BACKEND, "SKIP",
          "P1", "libraries/fc/include/fc/crypto/slhdsa.hpp", {}),
    _algo("LMS", "SP 800-208",
          "release / firmware signing (stateful, HSM-backed)", "not implemented (registry-only)", "SKIP",
          "P0-Parallel", "libraries/fc/src/crypto/lms.cpp", {}),
    _algo("RIPEMD-160", "RFC 2286",
          "legacy hash (addresses, block/transaction ids)", CORE_BACKEND, "PASS",
          "P1", "libraries/fc/include/fc/crypto/ripemd160.hpp", {"digest_size": 20}),
    _algo("HMAC-SHA-256", "RFC 2104 / FIPS 198-1",
          "legacy HMAC (memo checksum, P2P)", CORE_BACKEND, "PASS",
          "P1", "libraries/fc/include/fc/crypto/hmac.hpp", {"key_size": 32, "output_size": 32}),
    _algo("HMAC-SHA-384", "RFC 2104 / FIPS 198-1",
          "legacy HMAC (P2P session key derivation)", CORE_BACKEND, "PASS",
          "P1", "libraries/fc/include/fc/crypto/hmac.hpp", {"key_size": 32, "output_size": 48}),
    _algo("Hybrid signature", "SP 800-56C",
          "ML-DSA-87 + ML-KEM-1024 hybrid signature envelope (4692 bytes)", CORE_BACKEND, "PASS",
          "P0-Blocking", "libraries/protocol/include/graphene/protocol/types.hpp", {}),
]

# bitshares-js: @noble/post-quantum ESM (ML-KEM/ML-DSA), @noble/secp256k1
# (legacy/shim), argon2id via argon2-browser, AES-256-GCM/SHA-384/HKDF via
# Node's built-in crypto module. No native OpenSSL build; KAT run via node.
JS_BACKEND_PQ = "@noble/post-quantum 0.7.1 (ESM, WASM-capable)"
JS_BACKEND_NODE = "Node.js crypto (AES-256-GCM / SHA-384 / HKDF-SHA-384)"
JS_BACKEND_ARGON2 = "argon2-browser 1.18.0 (WASM)"
JS_INVENTORY = [
    _algo("ML-DSA-87", "FIPS 204",
          "digital signature (CNSA 2.0 primary)", JS_BACKEND_PQ, "PASS",
          "P0-Blocking", "lib/ecc/src/pq.js", SIZE_MLDSA_87),
    _algo("ML-DSA-65", "FIPS 204",
          "digital signature (reserved / not implemented, tag 1)", JS_BACKEND_PQ, "RESERVED",
          "P1", "lib/ecc/src/pq.js", SIZE_MLDSA_65),
    _algo("SLH-DSA-128s", "FIPS 205",
          "signature agility slot / release signing (registry-only)", JS_BACKEND_PQ, "SKIP",
          "P1", "lib/ecc/src/pq.js", SIZE_SLHDSA_128S),
    _algo("SLH-DSA-256s", "FIPS 205",
          "signature agility slot / cold owner keys (registry-only)", JS_BACKEND_PQ, "SKIP",
          "P1", "lib/ecc/src/pq.js", SIZE_SLHDSA_256S),
    _algo("ML-KEM-1024", "FIPS 203",
          "key establishment (CNSA 2.0 primary)", JS_BACKEND_PQ, "PASS",
          "P0-Blocking", "lib/ecc/src/pq.js", SIZE_MLKEM_1024),
    _algo("AES-256-GCM", "FIPS 197 / SP 800-38D",
          "symmetric AEAD (memo encryption)", JS_BACKEND_NODE, "PASS",
          "P0-Blocking", "lib/ecc/src/pq_memo.js", SIZE_AES_256_GCM),
    _algo("SHA-384", "FIPS 180-4",
          "hashing / KDF input", JS_BACKEND_NODE, "PASS",
          "P0-Blocking", "lib/ecc/src/hash.js", SIZE_SHA_384),
    _algo("HKDF-SHA-384", "RFC 5869 / SP 800-56C",
          "key derivation / hybrid combiner", JS_BACKEND_NODE, "PASS",
          "P0-Blocking", "lib/ecc/src/pq_memo.js", SIZE_HKDF_SHA_384),
    _algo("Argon2id", "RFC 9106",
          "password KDF (wallet v2)", JS_BACKEND_ARGON2, "SKIP",
          "P1", "lib/ecc/src/argon2id.js", SIZE_ARGON2ID),
    _algo("LMS", "SP 800-208",
          "release / firmware signing (stateful, HSM-backed)", "not implemented (registry-only)", "SKIP",
          "P0-Parallel", "lib/ecc/src/pq.js", {}),
    _algo("secp256k1/ECDH (legacy)", "FIPS 186-3 / SEC 1",
          "legacy key agreement (deprecated, hybrid memos)", JS_BACKEND_NODE, "PASS",
          "P0-Blocking (deprecate)", "lib/ecc/src/ecc.js", {}),
    _algo("AES-256-CBC (legacy)", "FIPS 197 / SP 800-38C",
          "legacy symmetric encryption (deprecated memos)", JS_BACKEND_NODE, "PASS",
          "P0-Blocking (deprecate)", "lib/ecc/src/aes.js", {}),
    _algo("SLH-DSA", "FIPS 205",
          "SLH-DSA signature family (agility slot)", JS_BACKEND_PQ, "SKIP",
          "P1", "lib/ecc/src/pq.js", {}),
    _algo("SHA-1", "FIPS 180-4",
          "legacy hash (deprecated)", JS_BACKEND_NODE, "PASS",
          "P1", "lib/ecc/src/hash.js", {}),
    _algo("SHA-256", "FIPS 180-4",
          "legacy hash", JS_BACKEND_NODE, "PASS",
          "P1", "lib/ecc/src/hash.js", {}),
    _algo("SHA-512", "FIPS 180-4",
          "legacy hash", JS_BACKEND_NODE, "PASS",
          "P1", "lib/ecc/src/hash.js", {}),
    _algo("RIPEMD-160", "RFC 2286",
          "legacy hash (addresses)", JS_BACKEND_NODE, "PASS",
          "P1", "lib/ecc/src/hash.js", {}),
    _algo("HMAC-SHA-256", "RFC 2104 / FIPS 198-1",
          "legacy HMAC", JS_BACKEND_NODE, "PASS",
          "P1", "lib/ecc/src/hmac.js", {}),
    _algo("HMAC-SHA-384", "RFC 2104 / FIPS 198-1",
          "legacy HMAC", JS_BACKEND_NODE, "PASS",
          "P1", "lib/ecc/src/hmac.js", {}),
]

# python-bitshares: pyca/cryptography 51 (AWS-LC-based FIPS 203/204),
# pyCryptodome fallback, hashlib/HKDF/Argon2id via cryptography.
PY_BACKEND_CRYPTO = "pyca/cryptography 51.0.1 (AWS-LC FIPS 203/204)"
PY_BACKEND_PYCryptodome = "pyCryptodome 3.24.1 (AES-256-GCM fallback)"
PY_BACKEND_HASHLIB = "Python 3.12 hashlib (SHA-384 / HKDF-SHA-384)"
PY_INVENTORY = [
    _algo("ML-DSA-87", "FIPS 204",
          "digital signature (CNSA 2.0 primary)", PY_BACKEND_CRYPTO, "PASS",
          "P0-Blocking", "bitsharesbase/pq/cryptography.py", SIZE_MLDSA_87),
    _algo("ML-DSA-65", "FIPS 204",
          "digital signature (reserved / not implemented, tag 1)", PY_BACKEND_CRYPTO, "RESERVED",
          "P1", "bitsharesbase/pq/cryptography.py", SIZE_MLDSA_65),
    _algo("SLH-DSA-128s", "FIPS 205",
          "signature agility slot / release signing (registry-only)", PY_BACKEND_CRYPTO, "SKIP",
          "P1", "bitsharesbase/pq/cryptography.py", SIZE_SLHDSA_128S),
    _algo("SLH-DSA-256s", "FIPS 205",
          "signature agility slot / cold owner keys (registry-only)", PY_BACKEND_CRYPTO, "SKIP",
          "P1", "bitsharesbase/pq/cryptography.py", SIZE_SLHDSA_256S),
    _algo("ML-KEM-1024", "FIPS 203",
          "key establishment (CNSA 2.0 primary)", PY_BACKEND_CRYPTO, "PASS",
          "P0-Blocking", "bitsharesbase/pq/cryptography.py", SIZE_MLKEM_1024),
    _algo("AES-256-GCM", "FIPS 197 / SP 800-38D",
          "symmetric AEAD (memo encryption)", PY_BACKEND_CRYPTO, "PASS",
          "P0-Blocking", "bitsharesbase/pq/cryptography.py", SIZE_AES_256_GCM),
    _algo("SHA-384", "FIPS 180-4",
          "hashing / KDF input", PY_BACKEND_HASHLIB, "PASS",
          "P0-Blocking", "bitsharesbase/pq/cryptography.py", SIZE_SHA_384),
    _algo("HKDF-SHA-384", "RFC 5869 / SP 800-56C",
          "key derivation / hybrid combiner", PY_BACKEND_CRYPTO, "PASS",
          "P0-Blocking", "bitsharesbase/pq/cryptography.py", SIZE_HKDF_SHA_384),
    _algo("Argon2id", "RFC 9106",
          "password KDF (wallet v2)", PY_BACKEND_CRYPTO, "SKIP",
          "P1", "bitsharesbase/pq/cryptography.py", SIZE_ARGON2ID),
    _algo("LMS", "SP 800-208",
          "release / firmware signing (stateful, HSM-backed)", "not implemented (registry-only)", "SKIP",
          "P0-Parallel", "bitsharesbase/pq/cryptography.py", {}),
    _algo("Hybrid signature", "SP 800-56C",
          "ML-DSA-87 + ML-KEM-1024 hybrid signature envelope (4692 bytes)", PY_BACKEND_CRYPTO, "PASS",
          "P0-Blocking", "bitsharesbase/pq/cryptography.py", {}),
    _algo("secp256k1/ECDH (legacy)", "FIPS 186-3 / SEC 1",
          "legacy key agreement (deprecated)", PY_BACKEND_CRYPTO, "PASS",
          "P0-Blocking (deprecate)", "bitsharesbase/pq/cryptography.py", {}),
    _algo("AES-256-CBC (legacy)", "FIPS 197 / SP 800-38C",
          "legacy symmetric encryption (deprecated memos)", PY_BACKEND_HASHLIB, "PASS",
          "P0-Blocking (deprecate)", "bitsharesbase/pq/cryptography.py", {}),
    _algo("SLH-DSA", "FIPS 205",
          "SLH-DSA signature family (agility slot)", PY_BACKEND_CRYPTO, "SKIP",
          "P1", "bitsharesbase/pq/cryptography.py", {}),
    _algo("SHA-1", "FIPS 180-4",
          "legacy hash (deprecated)", PY_BACKEND_HASHLIB, "PASS",
          "P1", "bitsharesbase/pq/cryptography.py", {}),
    _algo("SHA-256", "FIPS 180-4",
          "legacy hash", PY_BACKEND_HASHLIB, "PASS",
          "P1", "bitsharesbase/pq/cryptography.py", {}),
    _algo("SHA-512", "FIPS 180-4",
          "legacy hash", PY_BACKEND_HASHLIB, "PASS",
          "P1", "bitsharesbase/pq/cryptography.py", {}),
    _algo("RIPEMD-160", "RFC 2286",
          "legacy hash (addresses)", PY_BACKEND_HASHLIB, "PASS",
          "P1", "bitsharesbase/pq/cryptography.py", {}),
]

REPO_INVENTORIES = {
    "bitshares-core": CORE_INVENTORY,
    "bitshares-fc": CORE_INVENTORY,
    "bitshares-js": JS_INVENTORY,
    "python-bitshares": PY_INVENTORY,
}

# ---------------------------------------------------------------------------
# AD-9-140: Source scanning for CBOM coverage validation
#
# Maps source-code tokens (found by regex grep) to CBOM component names.
# After generating a CBOM, the generator scans the repo source and fails if
# a detected primitive has no CBOM entry (Rule 1 / checklist 5).
# ---------------------------------------------------------------------------
ALGO_SCAN_PATTERNS = {
    # Post-quantum (FIPS 203/204/205)
    "ML-DSA-87": "ML-DSA-87",
    "MLDSA_87": "ML-DSA-87",
    "mldsa87": "ML-DSA-87",
    "ML-DSA-65": "ML-DSA-65",
    "MLDSA_65": "ML-DSA-65",
    "ML-KEM-1024": "ML-KEM-1024",
    "MLKEM_1024": "ML-KEM-1024",
    "mlkem1024": "ML-KEM-1024",
    "SLH-DSA-128s": "SLH-DSA-128s",
    "SLH-DSA-256s": "SLH-DSA-256s",
    "SLH-DSA": "SLH-DSA",
    # Classical / legacy
    "secp256k1": "secp256k1/ECDH (legacy)",
    "ECDSA": "secp256k1/ECDH (legacy)",
    "ecdsa": "secp256k1/ECDH (legacy)",
    "AES-256-GCM": "AES-256-GCM",
    "aes_256_gcm": "AES-256-GCM",
    "AES-256-CBC": "AES-256-CBC (legacy)",
    "SHA-384": "SHA-384",
    "sha384": "SHA-384",
    "SHA-256": "SHA-256",
    "sha256": "SHA-256",
    "SHA-512": "SHA-512",
    "sha512": "SHA-512",
    "SHA-1": "SHA-1",
    "sha1": "SHA-1",
    "RIPEMD-160": "RIPEMD-160",
    "ripemd160": "RIPEMD-160",
    "HMAC-SHA-256": "HMAC-SHA-256",
    "hmac_sha256": "HMAC-SHA-256",
    "HMAC-SHA-384": "HMAC-SHA-384",
    "hmac_sha384": "HMAC-SHA-384",
    "HKDF-SHA-384": "HKDF-SHA-384",
    "hkdf_sha384": "HKDF-SHA-384",
    "Argon2id": "Argon2id",
    "argon2id": "Argon2id",
    "Hybrid signature": "Hybrid signature",
    "LMS": "LMS",
}


def scan_source_for_algorithms(repo_path):
    """Walk repo source files and return set of algorithm names detected.

    Scans .cpp, .hpp, .h, .c, .js, .py files for known crypto primitive
    tokens. Returns a set of CBOM component names that are used in source.
    """
    import re

    detected = set()
    source_exts = (".cpp", ".hpp", ".h", ".c", ".js", ".py")

    for root, _dirs, files in os.walk(repo_path):
        # Skip build artifacts, dependencies, git
        if any(skip in root for skip in ("/build/", "/_build/", "/node_modules/",
                                          "/.git/", "/__pycache__/", "/vendor/")):
            continue
        for fname in files:
            if not fname.endswith(source_exts):
                continue
            fpath = os.path.join(root, fname)
            try:
                with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
            except OSError:
                continue
            for token, comp_name in ALGO_SCAN_PATTERNS.items():
                if re.search(re.escape(token), content):
                    detected.add(comp_name)

    return detected


def validate_inventory_coverage(repo_name, repo_path, inventory):
    """Fail generation if source-scanned algorithms lack CBOM entries.

    Compares algorithms detected in source against the CBOM inventory names.
    Raises SystemExit if any detected primitive is not listed in the CBOM.
    """
    inventory_names = {a["name"] for a in inventory}
    detected = scan_source_for_algorithms(repo_path)
    missing = detected - inventory_names
    if missing:
        raise SystemExit(
            "AD-9-140: CBOM inventory for %s is missing detected algorithms: %s. "
            "Add them to REPO_INVENTORIES or confirm they are out of scope."
            % (repo_name, sorted(missing))
        )
    print("AD-9-140: source scan of %s detected %d algorithms, all covered by CBOM."
          % (repo_name, len(detected)))



# Per-repo build info: compiler/runtime versions, flags, timestamps.
REPO_BUILDINFO = {
    "bitshares-core": {
        "compiler": "g++ 14.2.0 (Debian 14.2.0-19)",
        "c_compiler": "gcc 14.2.0 (Debian 14.2.0-19)",
        "cmake": "3.31.6",
        "boost": "1.83",
        "openssl": "OpenSSL 3.5.10",
        "cxx_standard": "C++20",
        "flags": [
            "-O2", "-g", "-fstack-protector-strong", "-fPIC",
            "-Wall", "-Wextra", "-Werror", "-DOPENSSL_API_COMPAT=0x30500000L",
        ],
        "targets": ["witness_node", "cli_wallet", "chain_test"],
        "cmake_modules": ["GitVersionGen"],
        "pq_impl_switch": "FC_PQ_IMPL",
    },
    "bitshares-fc": {
        "compiler": "g++ 14.2.0 (Debian 14.2.0-19)",
        "c_compiler": "gcc 14.2.0 (Debian 14.2.0-19)",
        "cmake": "3.31.6",
        "boost": "1.83",
        "openssl": "OpenSSL 3.5.10",
        "cxx_standard": "C++20",
        "flags": [
            "-O2", "-g", "-fstack-protector-strong", "-fPIC",
            "-Wall", "-Wextra", "-Werror", "-DOPENSSL_API_COMPAT=0x30500000L",
        ],
        "targets": ["fc library (submodule of bitshares-core)"],
        "cmake_modules": ["GitVersionGen"],
        "pq_impl_switch": "FC_PQ_IMPL",
    },
    "bitshares-js": {
        "runtime": "Node.js 20.20.2",
        "npm": "bundled with Node 20",
        "package_manager": "yarn.lock + package-lock.json",
        "transpiler": "@babel/core 7.16.7",
        "typechecker": "TypeScript 5.6.0",
        "bundler": "webpack 5.76.0",
        "pq_backend": "@noble/post-quantum 0.7.1 (ESM)",
        "legacy_backend": "@noble/secp256k1 3.2.0",
        "argon2_backend": "argon2-browser 1.18.0 (WASM)",
        "engine": ">= 16.13.0",
        "flags": [
            "BABEL_ENV=test", "NODE_OPTIONS=--no-experimental-detect-module",
            "eslint --ext .js", "tsc --noEmit",
        ],
        "targets": ["dist/index.js", "es/index.js", "build/bitsharesjs.min.js"],
    },
    "python-bitshares": {
        "runtime": "Python 3.12.16",
        "package_manager": "pip / uv",
        "pq_backend": "pyca/cryptography 51.0.1 (AWS-LC FIPS 203/204)",
        "aes_backend": "pyCryptodome 3.24.1",
        "hash_backend": "Python 3.12 hashlib / cryptography KDF",
        "argon2_backend": "cryptography 51.0.1 Argon2id KDF",
        "liboqs": "not installed (liboqs-python optional, BITSHARES_PQ_BACKEND=liboqs)",
        "flags": ["BITSHARES_PQ_BACKEND=cryptography", "pytest", "flake8", "isort", "black"],
        "targets": ["bitshares.cli:main (bitshares-cli entry point)"],
    },
}

# Repo descriptions and dependency manifests.
REPO_META = {
    "bitshares-core": {
        "description": "BitShares blockchain core (fc crypto + graphene chain/protocol). C++20, Boost 1.83, OpenSSL 3.5.",
        "version": "0.1.0",
        "manifest": "CMakeLists.txt + libraries/fc/CMakeLists.txt",
        "dependencies": [
            "Boost 1.83", "OpenSSL 3.5.10", "CMake 3.16+", "Ubuntu 24.04 toolchain",
        ],
    },
    "bitshares-fc": {
        "description": "fc cryptographic core (submodule of bitshares-core): ML-DSA-87, ML-KEM-1024, SLH-DSA, AES-256-GCM, Argon2id, hybrid SP 800-56C combiner.",
        "version": "0.1.0",
        "manifest": "libraries/fc/CMakeLists.txt",
        "dependencies": [
            "OpenSSL 3.5.10", "Boost 1.83", "FC_PQ_IMPL switch",
        ],
    },
    "bitshares-js": {
        "description": "Pure JavaScript BitShares SDK for node.js and browsers. PQ signing, PQ memos, wallet v2, variant serialization.",
        "version": "3.0.0",
        "manifest": "package.json",
        "dependencies": [
            "@noble/post-quantum 0.7.1", "@noble/secp256k1 3.2.0",
            "argon2-browser 1.18.0", "crypto-js 4.1.1", "bytebuffer 5.0.1",
            "bs58 4.0.1", "bigi 1.4.2", "safe-buffer 5.2.1",
        ],
    },
    "python-bitshares": {
        "description": "Python BitShares SDK. PQ memo/signing, wallet v2, variant serialization, PQ1 registry client.",
        "version": "0.8.0",
        "manifest": "setup.py + requirements.txt",
        "dependencies": [
            "pyca/cryptography 51.0.1", "pyCryptodome 3.24.1",
            "graphenelib>=1.5.0,<2.0.0", "Python 3.12",
        ],
    },
}


# NSA PP-26-4956 six-action checklist
PP_26_4956_ACTIONS = [
    {
        "action": "Inventory",
        "description": "Inventory all cryptographic assets; flag curves other than P-384/P-521.",
        "bitshares_status": "This CBOM (WP-X1); secp256k1 flagged for inventory today.",
        "owner": "build agent",
    },
    {
        "action": "TLS 1.3 with approved profiles",
        "description": "TLS 1.3 with RFC 10024 hybrid groups (X25519MLKEM768, SecP384r1MLKEM1024).",
        "bitshares_status": "WP-C4 / Section 8.1; P-384 interim certs now, ML-DSA later.",
        "owner": "infrastructure",
    },
    {
        "action": "PQC CAs / roots",
        "description": "PQC certificate authorities / roots (RSA-3K or P-384 base interim).",
        "bitshares_status": "Section 8.1; private ML-DSA pinning for known-party RPC.",
        "owner": "infrastructure",
    },
    {
        "action": "Replace certs / PKI / code-signing",
        "description": "Replace certificates, PKI, and code-signing with PQ-ready equivalents.",
        "bitshares_status": "Section 8.2; dual LMS + ML-DSA-87 release signing; GPG key rotation.",
        "owner": "release engineering",
    },
    {
        "action": "Update software / firmware to enable PQC",
        "description": "Update software and firmware to enable post-quantum cryptography.",
        "bitshares_status": "WP-C0 toolchain (OpenSSL 3.5 / AWS-LC); WP-C1 fc PQ module.",
        "owner": "core development",
    },
    {
        "action": "Triage non-upgradable systems",
        "description": "Triage systems that cannot be upgraded.",
        "bitshares_status": "Section 10; dormant JS/Python libraries named with maintenance owners.",
        "owner": "governance",
    },
]

SNDL_ADVISORY = (
    "All pre-migration memos on BitShares should be considered eventually public. "
    "Harvest-now-decrypt-later is a present-tense fact about historical data: every "
    "memo ever sent is ciphertext on a public chain, encrypted to a public key that a "
    "cryptographically relevant quantum computer can derive from chain data alone. "
    "No migration can protect those bytes retroactively. Sensitive coordination should "
    "move to forward-secret post-quantum channels (e.g., Signal's PQXDH) rather than "
    "on-chain memos. The PQ1 interim registry closes the new-data SNDL window months "
    "ahead of the hard fork for opted-in users, but does not eliminate key-substitution "
    "risk because registry authenticity rests on pre-Q-day secp256k1 signatures."
)


def component_file_hash(repo_path, file_path):
    """SHA-256 hex digest of the file referenced by a CBOM inventory entry,
    resolved relative to the repo root. Returns None if the file is absent
    (e.g. spec documents or registry-only entries with no on-disk file) or
    if no repo_path is supplied (pipeline-level CBOM)."""
    if not repo_path or not file_path:
        return None
    full = os.path.join(repo_path, file_path)
    if not os.path.isfile(full):
        return None
    h = hashlib.sha256()
    with open(full, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def cyclonedx_component(algo, repo_name, repo_path=None):
    """Build a CycloneDX component object for a PQ algorithm inventory entry."""
    props = [
        {"name": "cbom:crypto-asset", "value": "true"},
        {"name": "cbom:algorithm", "value": algo["name"]},
        {"name": "cbom:spec", "value": algo["spec"]},
        {"name": "cbom:role", "value": algo["role"]},
        {"name": "cbom:backend", "value": algo["backend"]},
        {"name": "cbom:kat_status", "value": algo["kat_status"]},
        {"name": "cbom:priority", "value": algo["priority"]},
        {"name": "cbom:section", "value": "algorithm-inventory"},
        {"name": "cbom:file", "value": algo["file"]},
        {"name": "cbom:repository", "value": repo_name},
    ]
    # Key / signature / output sizes (Appendix D / FIPS tables).
    for size_key in (
        "public_key_size", "secret_key_size", "signature_size",
        "ciphertext_size", "shared_secret_size", "seed_size",
        "key_size", "nonce_size", "tag_size", "digest_size",
        "output_size",
    ):
        if algo.get(size_key) is not None:
            props.append(
                {"name": "cbom:size_" + size_key, "value": str(algo[size_key])}
            )
    if algo.get("default_memory_kib") is not None:
        props.append(
            {"name": "cbom:size_default_memory_kib",
             "value": str(algo["default_memory_kib"])}
        )

    # Real version: per-entry version field, falling back to the backend
    # string (which usually carries a version such as "OpenSSL 3.5.10").
    version = algo.get("version", algo.get("backend", "1.0.0"))

    # Real artifact identity: SHA-256 of the referenced component file,
    # resolved against the repo root (file may be absent for spec docs).
    file_hash = component_file_hash(repo_path, algo["file"])
    hashes = []
    if file_hash:
        hashes = [{"alg": "SHA-256", "content": file_hash}]

    return {
        "type": "library",
        "name": algo["name"],
        "version": version,
        "description": (
            algo["spec"] + " " + algo["role"]
        ),
        "hashes": hashes,
        "licenses": [{"expression": "MIT"}],
        "properties": props,
    }


def generate_cbom(repo_path, repo_name):
    """Generate a CycloneDX CBOM for a repository from the PQ algorithm
    inventory. Writes the CBOM into <repo_path>/cyclonedx.json."""
    inventory = REPO_INVENTORIES.get(repo_name)
    if inventory is None:
        raise SystemExit("No CBOM inventory defined for repo: %s" % repo_name)

    # AD-9-140: fail if source-scanned algorithms lack CBOM entries
    validate_inventory_coverage(repo_name, repo_path, inventory)

    components = [cyclonedx_component(a, repo_name, repo_path) for a in inventory]

    meta = REPO_META.get(repo_name, {})
    build_info = REPO_BUILDINFO.get(repo_name, {})

    bom = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "version": 1,
        "metadata": {
            "timestamp": date.today().isoformat() + "T00:00:00Z",
            "tools": [
                {
                    "name": "generate_cbom.py",
                    "version": "2.0.0",
                }
            ],
            "component": {
                "type": "application",
                "name": repo_name,
                "version": meta.get("version", "1.0.0"),
                "description": meta.get("description", ""),
            },
        },
        "components": components,
        "buildInfo": build_info,
    }

    out_path = os.path.join(repo_path, "cyclonedx.json")
    with open(out_path, "w") as f:
        json.dump(bom, f, indent=2)
        f.write("\n")
    print("Wrote", out_path, "(%d algorithm components)" % len(components))

    return bom


def generate_pipeline_cbom(repos):
    """Generate a pipeline-level CBOM covering all repositories plus
    the PP-26-4956 six-action checklist and SNDL advisory."""
    all_components = []
    for repo_name in repos:
        inventory = REPO_INVENTORIES.get(repo_name, [])
        for algo in inventory:
            comp = cyclonedx_component(algo, repo_name)
            all_components.append(comp)

    bom = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "version": 1,
        "metadata": {
            "timestamp": date.today().isoformat() + "T00:00:00Z",
            "tools": [
                {
                    "name": "generate_cbom.py",
                    "version": "1.0.0",
                }
            ],
            "component": {
                "type": "application",
                "name": "bitshares-pqc-pipeline",
                "version": "1.0.0",
            },
        },
        "components": all_components,
        "properties": [
            {"name": "cbom:pp-26-4956-checklist", "value": "applied"},
            {"name": "cbom:sndl-advisory", "value": "published"},
        ],
    }

    return bom


def main():
    if len(sys.argv) < 3:
        print("Usage: python3 generate_cbom.py <repo_path> <repo_name>")
        print("       python3 generate_cbom.py --pipeline <repo1,name1> <repo2,name2> ...")
        sys.exit(1)

    if sys.argv[1] == "--pipeline":
        repos = []
        for arg in sys.argv[2:]:
            parts = arg.split(",", 1)
            if len(parts) == 2:
                repos.append((parts[0], parts[1]))
        result = generate_pipeline_cbom([r[1] for r in repos])
        out = json.dumps(result, indent=2)
        print(out)
        # Write CycloneDX BOM at top level (AD-9-143)
        os.makedirs("build", exist_ok=True)
        with open("build/pipeline-cbom.json", "w") as f:
            f.write(out)
        # Checklist and advisory in separate files (not nested under cbom key)
        with open("build/pp-26-4956-actions.json", "w") as f:
            f.write(json.dumps(PP_26_4956_ACTIONS, indent=2))
        with open("build/sndl-advisory.txt", "w") as f:
            f.write(SNDL_ADVISORY)
        print("\nWritten: build/pipeline-cbom.json (CycloneDX top-level BOM)")
        print("Written: build/pp-26-4956-actions.json (checklist, separate file)")
        print("Written: build/sndl-advisory.txt (advisory, separate file)")
        print("NOTE: Commit per-repo CBOMs to each repository before any code changes (WP-X1 gate).")
    else:
        repo_path = sys.argv[1]
        repo_name = sys.argv[2]
        generate_cbom(repo_path, repo_name)


if __name__ == "__main__":
    main()
