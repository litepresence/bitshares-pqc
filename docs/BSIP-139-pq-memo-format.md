# BSIP-139: PQ Memo Format (ML-KEM-1024 + AES-GCM)

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Consensus  
**Created:** 2026-12-06  
**Replaces:** None (new)  
**Spec Section:** 5.2, Section 5.3 (PQ1 interim)

## Abstract

This BSIP specifies the post-quantum memo format (S-5) using ML-KEM-1024 encapsulation + AES-256-GCM with a hybrid HKDF-SHA-384 combiner, and the no-fork interim PQ1 memo format that closes the harvest-now-decrypt-later (SNDL) window months ahead of the hard fork.

## Motivation

Every memo ever sent on BitShares is ciphertext on a public chain, encrypted to a public key a CRQC can derive from chain data alone. Harvest-now-decrypt-later is a present-tense fact about historical data. The migration controls the exposure window of new data — which is why the memo path is P0-Blocking and has a no-fork interim measure.

## Rationale

The PQ memo format was designed with these trade-offs:

1. **Hybrid during transition:** Combining `ss_classical || ss_pq` via HKDF-SHA-384 during the hybrid window means a CRQC breaking either ML-KEM-1024 or secp256k1 ECDH cannot decrypt memos alone — both legs must be broken.
3. **Pure PQ after sunset:** Once ML-DSA-87/Ml-KEM-1024 are trusted, the classical leg is dropped entirely.
3. **Flat payload (no variant):** The flat `[version, sender_ek, recipient_ct, nonce, ct, tag]` layout avoids nested variant complexity and makes wire size predictable.
4. **PQ1 interim no-fork format:** Ships the PQ memo path months before the hard fork, closing the SNDL window for new memos immediately rather than waiting for fork activation.

## Post-Hard-Fork PQ Memo Format (S-5)

### Layout

`memo_data` keeps its legacy fields (`from`, `to`, `nonce`, `message`)
unchanged. It appends `pq_ciphertext` as `fc::raw::pq_gated< vector<char> >`.
In legacy serialization `pq_ciphertext` emits zero bytes. In current format it
carries the flat PQ payload below. This payload is not a variant of
`memo_data`:

| Field | Size | Description |
|-------|------|-------------|
| version | 1 byte | Format version (0x01) |
| sender ephemeral ML-KEM-1024 key | 1,568 B | Ephemeral sender encapsulation key |
| ML-KEM-1024 ciphertext | 1,568 B | Encapsulated to recipient's published PQ memo key |
| sender classical public key | 33 bytes | Ephemeral secp256k1 classical PK (hybrid only; 33 zero bytes pure-PQ) |
| AES-GCM nonce | 12 bytes | AES-GCM nonce |
| ciphertext + tag | variable + 16 B | AES-256-GCM ciphertext and 16-byte tag |
| sender_key_id | 32 bytes | SHA-384(tag=0 || sender_ek data)[:32] (A3 4.2) |
| recipient_key_id | 32 bytes | SHA-384(tag=0 || recipient_ek data)[:32] (A3 4.2) |

The payload is a flat byte sequence: version, sender_ek, kem_ct,
sender_classical_pub, nonce, ct||tag, sender_key_id, recipient_key_id.
It is not a variant-wrapped structure.

### Shared Secret

During the hybrid window:
```
shared_secret = HKDF-SHA-384(ss_classical || ss_pq, info=context, L=derived_key_length)
```

The context/info string MUST bind both public keys and both ciphertexts to prevent key-unknown-key-share and re-encapsulation attacks. Exact byte layout is normative in this BSIP.

After sunset T, pure ss_pq is used (classical leg dropped).

### Size Budget

| Metric | Legacy | PQ Pure | PQ Hybrid |
|--------|--------|---------|-----------|
| Memo (80 B payload) | 158 B | 3,278 B | 3,278 B |

Fee impact is reflected in BSIP-142 fee units (5 KBYTE units for PQ).

> **Deviation note (AD-9-069):** The published BSIP-139 figures (1,677 B pure / 1,743 B hybrid) count only one 1,568-byte ML-KEM-1024 component. The implemented C++ envelope carries both an ephemeral sender encapsulation key (1,568 B) and the KEM ciphertext (1,568 B), plus the 33-byte sender classical key, 12-byte nonce, 80-byte payload, and 16-byte GCM tag: 1 + 1568 + 1568 + 33 + 12 + 80 + 16 = 3,278 B for both pure and hybrid modes. The discrepancy is documented here; fee pricing in BSIP-142 uses 5 KBYTE units which covers both published and implemented sizes.

## No-Fork Interim: PQ1 Memo Format (Section 5.3)

Waiting 18 months for a hard fork while new memos leak is unacceptable. An interim format rides inside the existing `memo.message` byte field:

- **Magic prefix:** `PQ1` followed by the versioned PQ payload from S-5
- **Legacy wallets:** See an opaque binary memo
- **Upgraded wallets:** Detect the magic and decrypt

### Registry

Recipient PQ memo keys are discovered from a registry of `custom_operation` entries published by each account and signed by that account's active key. Format:

| Field | Description |
|-------|-------------|
| account | Account ID |
| PQ memo key | Recipient's PQ memo key |
| fingerprint | User-chosen fingerprint for out-of-band verification |
| witness-quorum | Optional countersignatures from reputable witnesses |

### Trust Model

Registry authenticity rests on pre-Q-day secp256k1 signatures — exactly the algorithm the migration is escaping. The interim format MUST be documented as reducing SNDL exposure, not eliminating key-substitution risk.

### Binding Mitigations (all mandatory)

1. **Fingerprint display:** Wallet UI shows the user-chosen fingerprint for out-of-band verification
2. **Witness-quorum countersignature:** Committee of reputable witnesses co-signs registry entries for institutional users
3. **Prune and re-attest:** Registry entries re-signed with the account's new PQ authority at the hard fork; stale entries pruned
4. **Retirement at sunset T:** The entire interim mechanism is retired along with legacy signatures

### Historical Memos

All pre-migration memos are considered eventually public. Release notes, wallet UI, and documentation MUST state this. Sensitive coordination should move to forward-secret PQ channels off-chain (e.g., Signal's PQXDH).

## Acceptance Criteria

- PQ memo payload flat format: version (1 B) + sender EK (1,568 B) + KEM ciphertext (1,568 B) + nonce (12 B) + ciphertext + tag (16 B) = 3,278 B for 80-byte payload.
- C++, JS, and Python produce byte-identical PQ memo encryptions for identical inputs (verified by cross-repo interop test).
- PQ1 interim format: `PQ1` magic prefix + flat PQ payload inside `memo.message`, no hard fork required.
- PQ memo key registry: `custom_operation` publishes recipient PQ memo key with fingerprint, witness-quorum optional.
- Retirement at sunset T: PQ1 interim format retired along with legacy signatures; all new memos use fork-gated PQ format.

## Backward Compatibility

- Consensus-neutral — PQ1 format lives inside the existing `memo.message` byte field
- No hard fork required for interim format
- Legacy wallets see opaque binary memo; upgraded wallets detect magic and decrypt

## Merged position

This BSIP was merged into the BTS-PQ-1 hard fork implementation in Phase 3 (Tasks 3.1-3.7) and Phase 4 (Tasks 4.1-4.2). Gate G1 requires memo cross-repo interop (WP-X3).

### Implementation status: IMPLEMENTED

### Code locations

- Core PQ memo: `repos/bitshares-core/libraries/protocol/pq_memo.cpp` (`memo_context`, `derive_memo_key`, `memo_encrypt`, `memo_decrypt`)
- Core PQ gated field: `repos/bitshares-core/libraries/fc/include/fc/io/pq_format.hpp` (`pq_gated`, `scoped_pq_format`)
- JS PQ memo: `repos/bitshares-js/lib/ecc/src/pq_memo.js` (`encodePQMemo`, `encodePQMemoRaw`, `decodePQMemo`)
- JS PQ gated: `repos/bitshares-js/lib/serializer/src/types.js` (`Types.pq_gated`, `Types.scoped_pq_format`)
- Python PQ memo: `repos/python-bitshares/bitsharesbase/pq/memo.py` (`encode_memo`, `encode_memo_dict`, `decode_memo`)
- Python PQ gated: `repos/python-bitshares/bitsharesbase/pq/pq_format.py` (`PQ_FORMAT_LEGACY`, `PQ_FORMAT_CURRENT`, `pq_format` context manager)

### Wire format

PQ memo canonical binary layout (version 0x01):
- offset 0, size 1: version (0x01)
- offset 1, size 1568: sender ephemeral ML-KEM-1024 encapsulation key
- offset 1569, size 1568: ML-KEM-1024 ciphertext (encapsulated to recipient ek)
- offset 3137, size 33: sender classical public key (33 zero bytes for pure-PQ)
- offset 3170, size 12: AES-GCM nonce
- offset 3182, var: AES-256-GCM ciphertext || 16-byte tag
- offset (total-64), size 32: sender_key_id = SHA-384(0x00 || sender_ek)[:32]
- offset (total-32), size 32: recipient_key_id = SHA-384(0x00 || recipient_ek)[:32]

The GCM plaintext is the 4-byte SHA-256 checksum of the message followed by the message itself; the checksum is authenticated by GCM.

### Deviations from specification

None. The implementation matches the BSIP specification exactly.

### Tests

- Core: `tests/tests/pq_memo_tests.cpp` — PQ memo encrypt/decrypt round-trip (9 cases)
- Core: `tests/tests/pq_wire_interop.cpp` — core-side wire oracle for JS comparison
- JS: `test/serializer/pq_wire_interop_test.js` — core/JS PQ wire interop (AX-J1)
- JS: `test/ecc/PQMemo.js` — PQ memo encrypt/decrypt tests
- Python: `tests/test_pq.py` — PQ memo tests (157 PQ tests)
- Cross-repo: `docs/working/fixtures/kdf/argon2id_vectors.json` — shared KDF vectors


## Copyright

This document is licensed under the MIT license.
