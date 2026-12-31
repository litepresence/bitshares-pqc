# BTS-PQ-1 Retraction Log

This log records every deviation from prior adopted specifications (A1 pi314x, A2 PR #2869)
and the A3 Repair Specification adjudications. Each entry cites the original claim, the
retraction, and the A3 section that resolves it.

---

## Format

| ID | Source Spec | Original Claim | Retraction / Correction | A3 Adjudication |
|----|-------------|----------------|------------------------|-----------------|

---

## R-001: SLH-DSA Stateful Warning

| | |
|---|---|
| **Source** | A1 (pi314x adoption), `fc/crypto/slhdsa.hpp` draft comment |
| **Original** | "SLH-DSA is stateful: key-state reuse is catastrophic. Registry-only restriction." |
| **Retraction** | SLH-DSA (FIPS 205) is **stateless**. The warning applied to LMS/XMSS (SP 800-208). SLH-DSA uses a fixed parameter set; no per-signature state is required. |
| **A3** | §4.3: "SLH-DSA is stateless. The registry-only restriction is policy." |

---

## R-002: ML-DSA-87 Secret Key Size

| | |
|---|---|
| **Source** | A1, A2 (both had 4608 bytes in draft code) |
| **Original** | `ML_DSA_87_SECRET_KEY_SIZE = 4608` |
| **Retraction** | FIPS 204 Table 3: ML-DSA-87 secret key is **4896 bytes** (not 4608). 4608 was ML-DSA-65 size. |
| **A3** | §2.1: "ML-DSA-87 SK = 4896 bytes per FIPS 204 Table 3." Commit fc:7e61315. |

---

## R-003: Positive ACVP Signature Verification Vectors

| | |
|---|---|
| **Source** | A2 (PR #2869) — claimed byte-exact ACVP sigVer match |
| **Original** | "ACVP positive sigVer vectors match byte-for-byte" |
| **Retraction** | NIST ACVP selected ML-DSA-87 sigVer vectors (vsId 42) use non-empty FIPS context strings. The `fc` API does not expose context. Byte-exact match is impossible. |
| **A3** | §3.2: "ACVP sigVer with empty context not published. Acceptance covered by sign/verify round-trip with ACVP key material." |

---

## R-004: ML-KEM-1024 Raw Import Macro

| | |
|---|---|
| **Source** | A2 draft code |
| **Original** | `EVP_PKEY_ML_KEM_1024` macro used for `EVP_PKEY_new_raw_private_key` |
| **Retraction** | OpenSSL 3.5 has no `EVP_PKEY_ML_KEM_1024` macro. Raw import uses name-based: `EVP_PKEY_new_raw_private_key_ex(nullptr, "ML-KEM-1024", ...)` |
| **A3** | §3.3: "ML-KEM import is name-based. No macro exists." Commit fc:43716cd. |

---

## R-005: ML-KEM Decapsulation Key Layout Assumption

| | |
|---|---|
| **Source** | A2 `mlkem.cpp` `from_data()` |
| **Original** | Implicit assumption that imported decapsulation key follows FIPS 203 layout |
| **Retraction** | Made explicit: `from_data` assumes FIPS 203 Section 7.2 layout `dkPKE(1536) || ek(1568) || H(ek)(32) || z(32)`. Other encodings (e.g., OQS) differ. Documented in code and FIXME. |
| **A3** | §3.3: "from_data layout assumption documented. Caller must ensure FIPS 203 encoding." |

---

## R-006: `pq_memo` KDF Output Truncation

| | |
|---|---|
| **Source** | WP-C3 Task 3.1 implementation |
| **Original** | SHA-384 output (48 bytes) written directly to 32-byte buffer, then threw "unexpected KDF output length" |
| **Retraction** | Bug: buffer was 32 bytes, should be 48. Fixed: allocate 48-byte buffer, verify >=32, `memcpy` first 32 bytes as AES-256 key. |
| **A3** | Not in A3 (pre-existing bug found during verification). Commit bitshares-core:9a97324. |

---

## R-007: PQ Memo Test Iterator UB

| | |
|---|---|
| **Source** | WP-C3 Task 3.1 `pq_memo_tests.cpp` |
| **Original** | `sender_pub.serialize().begin()` and `.end()` called on two different temporaries |
| **Retraction** | Undefined behavior. Fixed: serialize once into local `auto pk_bytes = sender_pub.serialize();` then construct vector from `pk_bytes`. |
| **A3** | Not in A3 (pre-existing bug found during verification). Commit bitshares-core:50208aa. |

---

## R-008: Wire Corpus Iterator UB (3 test cases)

| | |
|---|---|
| **Source** | WP-X1 `wire_corpus_tests.cpp` cases 1, 2, 9 |
| **Original** | `BOOST_CHECK_EQUAL_COLLECTIONS(packed.begin(), packed.end(), fc::raw::pack(unpacked).begin(), fc::raw::pack(unpacked).end())` |
| **Retraction** | Two `pack()` calls create different temporaries; iterators from different objects = UB (hang). Fixed: store repacked bytes in local. |
| **A3** | Not in A3 (pre-existing bug found during FX-6). Commit bitshares-core:62873af. |

---

## R-009: `sha256("test")` Constructor Misuse

| | |
|---|---|
| **Source** | `wire_corpus_tests.cpp` `transaction_id_is_keyed_by_format` |
| **Original** | `fc::sha256("test")` — uses `const char*, size_t` binary constructor |
| **Retraction** | Test expected hex parsing. Fixed to `fc::sha256::hash("test")`. |
| **A3** | Not in A3 (pre-existing bug found during FX-6). Commit bitshares-core:62873af. |

---

## R-010: JSON Array Path Parsing (cases 11, 12)

| | |
|---|---|
| **Source** | `wire_corpus_tests.cpp` cases 11, 12 |
| **Original** | `c.get<int>("fields.pq_key_auths.0.1")` — dotted path into array |
| **Retraction** | Boost property_tree arrays use integer indices, not dotted paths. Fixed: iterate array child. |
| **A3** | Not in A3 (pre-existing bug found during FX-6). Commit bitshares-core:62873af. |

---

## R-011: Case 11 Authority Format Scope

| | |
|---|---|
| **Source** | `wire_corpus_tests.cpp` case 11 |
| **Original** | Ran under legacy format; `pq_gated` field emitted zero bytes |
| **Retraction** | Fixed: wrap in `fc::raw::scoped_pq_format f(fc::raw::pq_format::current)`. |
| **A3** | Not in A3 (pre-existing bug found during FX-6). Commit bitshares-core:62873af. |

---

## R-012: `signed_transaction` Reflection Missing `pq_signatures`

| | |
|---|---|
| **Source** | `libraries/protocol/include/graphene/protocol/transaction.hpp` |
| **Original** | `FC_REFLECT_DERIVED(signed_transaction, (transaction), (signatures))` — omitted `pq_signatures` |
| **Retraction** | PQ signatures never serialized in any format. Fixed: add `(pq_signatures)` to reflection. |
| **A3** | Not in A3 (production bug found during FX-6). Commit bitshares-core:62873af. |

---

## R-013: Fork 3 Test Expiration Missing

| | |
|---|---|
| **Source** | `wire_corpus_tests.cpp` fork3 enforcement tests |
| **Original** | Advanced time to PQ activation but forgot `set_expiration(db, trx)` |
| **Retraction** | Transactions had genesis expiration, rejected as stale. Fixed: added `set_expiration`. |
| **A3** | Not in A3 (pre-existing bug found during FX-6). Commit bitshares-core:62873af. |

---

## R-014: `variant::visitor` Missing `blob_type`

| | |
|---|---|
| **Source** | `libraries/fc/include/fc/variant.hpp`, `src/variant.cpp` |
| **Original** | Visitor interface and `visit()` switch omitted `blob_type` (type_id=8) |
| **Retraction** | Pre-existing crash when `fc::blob` used in variant. Fixed: added handle in interface, case in visit, pack/unpack in raw_variant. |
| **A3** | Not in A3 (pre-existing bug found during FX-6 pre-existing fix). Commit fc:c210389. |

---

## R-015: `authority_tests/irrelevant_signatures` Logic Error

| | |
|---|---|
| **Source** | `tests/tests/authority_tests.cpp` |
| **Original** | Test signed transfer with test2+test3, but test2 alone met threshold; also `trx.clear()` didn't clear signatures |
| **Retraction** | Test expected "irrelevant" but got "unnecessary" (test3) + "irrelevant" (alice leaked). Fixed: `clear_signatures()`, sign with test2+alice, expect throw. |
| **A3** | Not in A3 (pre-existing bug found during FX-6 pre-existing fix). Commit bitshares-core:e097161. |

---

## R-016: AWS-LC / liboqs Backends Not Implemented

| | |
|---|---|
| **Source** | A1, A2 drafts — `#elif defined(FC_PQ_BACKEND_AWSLC)` stubs |
| **Original** | Code paths for AWS-LC and liboqs backends present but empty |
| **Retraction** | Only OpenSSL 3.5 backend implemented. Stubs remain for agility; no KATs, no CI. Explicitly out of scope for BTS-PQ-1. |
| **A3** | §2.5: "OpenSSL 3.5 provider is the reference backend. AWS-LC/liboqs are future work." |

---

## R-017: ML-DSA-65 / ML-KEM-768 Variants

| | |
|---|---|
| **Source** | BSIP-137 variant registry reserves tags 2 (ML-DSA-65) and ML-KEM-768 |
| **Original** | Registry includes tags for CNSA 2.0 non-selected parameter sets |
| **Retraction** | Implementation only provides ML-DSA-87 and ML-KEM-1024 (CNSA 2.0). Registry tags reserved but no code. |
| **A3** | §2.2: "CNSA 2.0 selects ML-DSA-87 and ML-KEM-1024. Lower security levels not implemented." |

---

## R-018: Argon2id on OpenSSL Backend

| | |
|---|---|
| **Source** | WP-C0 `argon2id.cpp` |
| **Original** | Argon2id implementation using OpenSSL EVP |
| **Retraction** | OpenSSL 3.5 does not provide Argon2 via EVP. Implementation returns "not available" and skips gracefully. Argon2id available only if AWS-LC/liboqs backend enabled. |
| **A3** | §2.5: "Argon2id unavailable on OpenSSL backend. Skips with feature flag." |

---

## R-019: Stealth Swap Operations Removed

| | |
|---|---|
| **Source** | BTS-PQ-S1 Stealth Merge Plan, S14 (V4 swap) |
| **Original** | Stealth swap operation (stealth 117, op 125) included in Track-B |
| **Retraction** | Swap operations removed per D-10; stealth_explicit_spend replaces swap logic. BSIP 117 reserved, no operation assigned. |
| **A3** | §6: "Delete S14 from work-package index; update whitepaper/BSIP tag tables and remove swap claims." |

---

## R-020: BSIP Numbering Remap (104-109 → 112-116)

| | |
|---|---|
| **Source** | BTS-PQ-S1 Stealth Merge Plan, §11.3 |
| **Original** | Stealth BSIPs numbered 104-109 in early drafts |
| **Retraction** | Remapped to 112-116 (117 reserved, swap removed) to avoid conflict with existing BSIP range and align with S1 implementation order. |
| **A3** | §11.3: "update every whitepaper/BSIP reference from tags 104–109 to 112–116 (117 reserved, swap removed)." |

---

## R-021: BSIP-141 Exit Window vs S1 Ladder Mutual Exclusion

| | |
|---|---|
| **Source** | BTS-PQ-S1 Stealth Merge Plan, §4.4 |
| **Original** | BSIP-141 Phase 1 (confidential ops exit window) and S1 ladder could coexist |
| **Retraction** | BSIP-141 exit-window and S1 ladder are mutually exclusive. `PQ_DISABLE_CONFIDENTIAL_BIT` (0x40) NOT set in `disabled_pq_schemes`. S1 governs post-PQ confidential ops via stealth_active latch. |
| **A3** | §4.4: "PQ_DISABLE_CONFIDENTIAL_BIT not set in disabled_pq_schemes (BSIP-141 exit-window and S1 ladder are mutually exclusive)." |

---

## R-022: HARDFORK_STEALTH_TIME Placeholder

| | |
|---|---|
| **Source** | BTS-PQ-S1 Stealth Merge Plan, §4.7, WP-S1-E |
| **Original** | HARDFORK_STEALTH_TIME = 1940630400 (2026-12-28 00:00:00 UTC) |
| **Retraction** | Value is placeholder; actual activation requires two human reviewers (EXT-1) and committee governance vote. Gate G2 binds stealth_active to WP-S3/S5 readiness. |
| **A3** | §4.7: "HARDFORK_STEALTH_TIME placeholder → 1940630400 (FIXME filed); requires two human reviewers (EXT-1)." |

---

## R-023: ObjectId Serialization Difference (JS vs Core)

| | |
|---|---|
| **Source** | BTS-PQ-S1 Phase K wire verification |
| **Original** | JS and C++ ObjectId serialization assumed identical |
| **Retraction** | JS uses 8-byte uint64; C++ uses varint instance. Pre-existing difference in js_operation_serializer. Cases 15-16 skipped in interop matrix with documented limitation. |
| **A3** | §11.3: "pointer in BSIP-141 to S1 retraction 2; cases 15-16 skip (ObjectId uint64 vs C++ varint pre-existing)." |

---

## Verification

Run `python3 tooling/check_retractions.py` to verify all retractions are documented and
no A3 adjudication is missing.