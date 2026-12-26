# BitShares PQC Build Specification Version 2.0

## Page 1

B U I L D S P E C I F I C AT I O N & R O L L O U T P L A N · BT S - P Q
BitShares
Post-Quantum
Migration
A hard-fork build program carrying bitshares-core, fc,
graphene, bitshares-js and python-bitshares from secp256k1
to CNSA 2.0-aligned ML-DSA-87 and ML-KEM-1024 —
specified as a reviewable series of feature branches and
commits for an agentic build system, on the NSA / NIST 2026–
2035 schedule.
Target suite  ML-DSA-87 · ML-KEM-1024 · AES-256-GCM · SHA-384 · LMS
Repositories  bitshares-core / fc / graphene / bitshares-js / python-bitshares
Status  Revision 2.0 · December 2026
H A R D F O R K B T S - P Q - 1 · L E G A C Y S U N S E T 2 0 3 0 · D I S A L L O W E D 2 0 3 5


## Page 2

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Contents
21. Executive Mandate and Scope
32. Guidance Baseline and Cryptographic Inventory
73. Target Cryptographic Architecture
94. Economics, Fees and State
115. Data Confidentiality: Memos and SNDL
136. Consensus-Integrity Deprecations
147. Transport, Wallets and Side Channels
158. Transport Security and Supply Chain
169. Work Packages, Branches and Commit Series
2110. Rollout Plan and Governance
2311. Risk Register and Crypto-Agility
2412. Prohibitions (Do Not Do)
2513. Library Contracts for the UI Rebuild
26Appendix A. Acceptance Test Index
26Appendix B. Branch and Merge Order
27Appendix C. BSIP Cross-Reference
27Appendix D. Verified Economics Computations
28Appendix E. References
28Appendix F. Canonical Names, Sizes, Tags and Strings
29Appendix G. Decision Table and Stop Rules
30Appendix H. One-Page Cheat Sheet

--- A3 Repair Specification Integration ---
28Appendix I. Reading Rules and Precedence (A3 Section 0)
28Appendix J. Purpose and Verdict (A3 Section 1)
28Appendix K. Adjudications Between A1 and A2 (A3 Section 2)
28Appendix L. Current Build Baseline and Defects (A3 Section 3)
28Appendix M. Target Architecture Detail (A3 Section 4)
28Appendix N. Unified Work Package Index (A3 Section 5)
28Appendix O. Acceptance Index with Test Bodies (A3 Section 6)
28Appendix P. Delta Against Base Specification (A3 Section 7)
28Appendix Q. Merge Order (A3 Section 8)
28Appendix R. Fork 1 Gate Conditions (A3 Section 9)
28Appendix S. Explicit Rejects (A3 Section 10)
28Appendix T. BSIP Package (A3 Section 11)
28Appendix U. Risk Register Additions (A3 Section 12)
28Appendix V. Review Protocol (A3 Section 13)
28Appendix W. Provenance and Open Questions (A3 Section 14)
28Appendix X. Definition of Done (A3 Section 15)


## Page 3

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
1. Executive Mandate and Scope
This document is a build specification, not a discussion paper. It is written to be executed by an autonomous
engineering agent (Nemotron 3.5 120B class, operating in an opencode environment with repository write access)
across the BitShares GitHub organization. The mission: migrate the BitShares blockchain ecosystem from
secp256k1 elliptic-curve cryptography to a CNSA 2.0-aligned post-quantum suite, delivered as a reviewable series
of feature branches and commits rather than one monolithic rewrite.
The plan is deliberately conservative in algorithm selection and deliberately aggressive in engineering hygiene.
BitShares is a live value-bearing network with dormant client repositories and an end-of-life toolchain; the binding
constraints are coordination capital, state growth, and ecosystem readiness, not raw cryptography. Every section
therefore pairs a cryptographic decision with the exact code paths, branch, and commit sequence that implements
it, and every number quoted in this document is machine-computed in the companion economics script and
reproduced in Appendix D.
Reading rules for the build agent
MUST / MUST NOT / SHOULD are used in the RFC 2119 sense and are binding. Each numbered work package (WP-x)
maps to one feature branch; each bullet inside a work package maps to one or more commits. Never mix repos in one
branch. Never merge a branch whose acceptance tests (AX-x) do not pass. When this document and an external standard
conflict, the standard wins; file a deviation note in the branch README and continue.

### 1.1 What changed since Revision 1.0
Revision 1.0 proposed P-384 as an interim destination. That position is formally rejected. NIST IR 8547 deprecates all
quantum-vulnerable public-key algorithms after 2030 and disallows them after 2035. NSA advisory PP-26-4956 flags
every elliptic curve outside P-384/P-521, placing secp256k1 on the watch list today. The correct posture is hybrid
transition plus crypto-agility, not algorithm shopping.
This Revision 2.0 merges the BTS-PQ-1-A3 Consolidated Repair Specification (Revision 1.2) into the base specification.
It records every adjudication between the two prior amendments (A1 from pi314x repository adoption, A2 from
bitshares-core PR #2869 adoption), adopts the A2 wire-gating and activation doctrine as the later guidance, retains A1
mechanisms where A2 is silent (constant-time ECDH, canonical state anchor, ECDSA canary, formal models, governance
invariants, KDF tiers, hash-family separation), and fixes every defect found in the current build baseline (Section 3 of
A3). The work-package topology is replaced by the unified index in Section 9 (pqr-prefixed branches). The acceptance
index is strengthened with explicit test bodies (Appendix A).

### 1.2 Deliverables in scope
Four repositories from github.com/bitshares are in scope for direct modification: bitshares-core (which vendors fc
and graphene as submodules/dependencies), bitshares-js (with bitsharesjs-ws), and python-bitshares (with
python-graphenelib). bitshares-ui is explicitly out of scope: it will be rebuilt from scratch against the JS and
Python deliverables defined here, so this spec defines the library-level contracts (Section 13) that any future UI
must consume. The secp256k1-zkp library is touched only to freeze and isolate it behind the
confidential-operations deprecation. Ecosystem parties (exchanges, custodians, Beet, DEXBot, hardware wallets)
are handled through published SDK contracts and a conformance test suite, not direct edits.

### 1.3 Reviewer-directed revisions incorporated (from Revision 1.0)
All eight reviewer adjustments from Revision 1.0 are adopted and woven through this document:
(1) the hybrid transition's dual-maintenance cost is budgeted and a hard legacy sunset date is set, with the legacy
path frozen as a security-patched-only dependency (Sections 4.3, 10); (2) the no-fork interim memo registry's
key-substitution risk is documented with explicit mitigations including witness-quorum countersigning and
out-of-band fingerprint verification (Section 5.3); (3) the confidential-transactions deprecation carries a stakeholder
and governance plan, not just an engineering ticket (Section 6.2); (4) the hard fork is gated on client-library and
exchange readiness, not a calendar date (Section 10.2); (5) priorities are split into P0-Blocking and P0-Parallel so
the critical path is unambiguous (Section 2.3); (6) SLH-DSA is demoted from a recommended owner-tier default to
an opt-in escape hatch with a fee premium and an explicit non-CNSA warning (Section 3.2, 4.3); (7) state-bloat
economics are computed and mitigated with engineering options rather than asserted as negligible (Section 4.3 and
Appendix D); (8) execution realism drives the branch topology and readiness gates (Sections 3, 10).


## Page 4

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
2. Guidance Baseline and Cryptographic Inventory

### 2.1 The guidance stack this spec obeys
BitShares is not a National Security System, and CNSA 2.0 is not a legal obligation for a public blockchain. It is
nevertheless the correct engineering benchmark, because it is the most conservative published target suite and
because institutional counterparties (exchanges, custodians, any .gov-adjacent integrator) will increasingly score
the chain against it. The table below is the authoritative baseline; where dates differ between sources, this spec
anchors to the earliest binding one.

| Source | Mandate / recommendation | BitShares implication |
|---|---|---|
| CNSA 2.0 (CNSSP-15, FAQ v2.2 Oct 2026) | AES-256; SHA-384/512; ML-KEM-1024 for key establishment; ML-DSA-87 for signatures; LMS/XMSS (SP 800-208) for software/firmware signing only. No SLH-DSA, no HSS/XMSSMT, no HashML-DSA, no FN-DSA planned. New NSS acquisitions by Jan 1, 2027; phase-out by Dec 31, 2030; full QR by Dec 31, 2031. | Target end-state suite. ML-DSA-87 and ML-KEM-1024 everywhere; LMS reserved for release signing. |
| NIST IR 8547 final (Oct 27, 2026) | All quantum-vulnerable public-key algorithms deprecated after 2030, disallowed after 2035. Hybrid KEM validateable if at least one approved component (SP 800-56C composite); hybrid signatures accommodated but complex. TLS 1.3 with PQ KEX by Jan 2, 2030. | Sunset schedule for legacy secp256k1 in new transactions: deprecate 2030, disallow 2035. Hybrid transition is validation-friendly. |
| NSA PP-26-4956 (Dec 2026) | Six immediate actions: inventory; TLS 1.3 with approved profiles (RFC 10024 hybrids); PQC CAs/roots (RSA-3K or P-384 base interim); replace certs/PKI/code-signing; update software/firmware to enable PQC; triage non-upgradable systems. | Operational checklist for Phase 0. Flags secp256k1-class curves for inventory today. |
| FIPS 203 / 204 / 205 (Aug 2024); SP 800-227 final (Sep 2025); SP 800-208 | ML-KEM, ML-DSA, SLH-DSA parameter sets; KEM combiner rules; stateful hash-based signatures. | Algorithm specifications and the combiner construction used for hybrid KEM. |
| HQC selected (Mar 2025), FIPS 207 expected ~2027 | Backup KEM on different mathematics. | Crypto-agility slot only; no dependency before FIPS 207 final. |
| RFC 10024 (Aug 2026) | PQ/T hybrid TLS 1.3 groups: X25519MLKEM768, SecP256r1MLKEM768, SecP384r1MLKEM1024. | RPC / WebSocket / seed-node transport. |
| FIPS 140-3 CMVP (Dec 2026 status) | AWS-LC FIPS 3.1 validated with ML-KEM; AWS-LC FIPS 4.0 adds ML-DSA (in process / recently validated); OpenSSL 3.5 has native PQC with FIPS provider validation pending. | Backend selection for node builds; AWS-LC for FIPS-aligned builds, OpenSSL 3.5 as default, liboqs for agility and testing only. |

Two December-2026 events shaped the risk posture. First, the NSA advisory: its inventory action explicitly names
curves other than P-384/P-521, which includes secp256k1; the community reading argues against panic, and the joint
NSA/CISA/ONCD statement confirms no immediate widespread threat. This spec adopts the middle path:
prepare as if secp256k1's classical margin may be reduced by undisclosed advances, without treating a break as
established fact. Second, the Anthropic lattice papers of November 30, 2026: a quasi-polynomial quantum
algorithm for module-lattice problems whose resource requirements are far beyond any realistic machine; deployed
ML-KEM/ML-DSA remain at their target security levels. Cloudflare nonetheless pulled its full-PQ target from 2029
to 2027, which this spec reads as the market signal it is: hybrid now, agility forever.

### 2.2 Cryptographic inventory (CBOM seed)
Every row below is a real code path in the four repositories, verified against source. The build agent MUST
regenerate this as a machine-readable CycloneDX CBOM per repo in WP-X1 before any code changes, because
the inventory is the input to every later decision and because CISA's minimum elements for CBOM are expected
around March 2027.

| Layer / asset | Current crypto (verified in source) | Risk | Priority |
|---|---|---|---|
| Account authorities (owner/active/memo) | public_key_type wraps fc::ecc::public_key_data, a 33-byte compressed secp256k1 point, stored in cleartext on chain. | Shor recovers the private key from the public key. Every account, active or dormant, is directly exposed. | P0-Blocking |
| Transaction signatures | signature_type = fc::ecc::compact_signature, 65 bytes with recovery id. | A CRQC forges any operation: transfers, orders, account_update, proposals, withdrawals, HTLC, witness feeds. In-flight replacement inside the TaPoS window. | P0-Blocking |
| Block / witness signing | Witness block_signing_key; signed_block.witness_signature (compact secp256k1). | Forged blocks, double-signing, attacks on DPOS finality and fork choice. | P0-Blocking |
| Encrypted memos | memo_data with from/to public keys, uint64 nonce, message vector; ECIES secp256k1 ECDH to SHA-512 to AES-256-CBC with a 4-byte SHA-256 checksum (graphenebase memo.py, fc memo.hpp). | Harvest-now-decrypt-later is already happening: every historical memo is public ciphertext. CBC plus checksum is malleable, not AEAD. No forward secrecy is possible on chain. | P0-Blocking (SNDL) |
| Confidential / blinded balances | secp256k1-zkp Pedersen commitments and range proofs (BSIP-0051: blind_transfer, transfer_to/from_blind). | A CRQC breaks commitment binding, enabling undetectable inflation of blinded balances. Range-proof soundness is likewise discrete-log based. | P0-Blocking (deprecate) |
| P2P transport | Ephemeral secp256k1 ECDH, SHA-512 then SHA-256 key derivation, city_hash_128 IV, AES-256-CBC; handshake unauthenticated. | SNDL of gossip and pending transactions; active MITM exists today; city_hash is not a cryptographic KDF. | P1 |
| HTLC hashlocks (BSIP-44/64) | htlc_hash = static_variant of ripemd160, sha1, sha256, hash160. | SHA-1 is classically weak; ripemd160/hash160 preimage is 160 bits, about 2^80 under Grover, below the 128-bit floor. Quantum preimage recovery steals HTLC funds. | P1 |
| Identifiers | block_id_type, transaction_id_type, checksum_type are fc::ripemd160; digest_type is SHA-256; addresses are ripemd160(sha512(pubkey)) with base58check. | RIPEMD-160 collision resistance is roughly 2^80 classical and worse under quantum collision search; preimage 2^80 quantum. Affects transaction/block id integrity, TaPoS, address checksums. | P1 |
| balance_claim (PTS/AGS/BTS 1.0) | Legacy secp256k1 and address-based claims on unclaimed genesis balances. | A CRQC (or classical break) can forge claims on unclaimed genesis balances forever unless disabled. | P1 |
| Brainkey / wallet files | 16-word brainkey to SHA-256 to secp256k1; cli_wallet and UI wallets encrypted with weakly-derived password keys (bitsharesjs enforces only a 12-character minimum); single or few SHA passes. | Grover halves password search; weak KDF makes guessing cheap. Brainkey entropy itself (~250 bits) is fine. | P1 |
| TLS RPC / WebSocket | Typically nginx-terminated TLS 1.2/1.3 with classical ECDHE and RSA/ECDSA P-256 certificates. | SNDL of wallet queries; quantum-vulnerable certificate authentication. | P1 |
| Release / supply chain | Gitian reproducible builds, SHA-256 checksums, PGP-signed tags with some expired keys. | Forged node or wallet binaries are a mass key-theft path. Long-lived trust roots. | P0-Parallel |
| JS crypto backend | bitsharesjs uses ecurve/bigi pure JavaScript (not constant-time), bs58, crypto-js AES-CBC; last meaningful commit January 2022. | Side channels, dormant maintenance, no PQ capability. | P0-Blocking (revive) |
| Python backend | python-bitshares re-exports graphenebase; last release v0.7.1 May 2022; pyCryptodome AES-CBC. | Dormant; no PQ; malleable memo encryption. | P0-Blocking (revive) |
| Node toolchain | Core 7.0.4 (Oct 2026) Docker image still Ubuntu 20.04; supports Boost 1.58-1.74; release notes state Ubuntu 22.04+ not supported for older lines. Ubuntu 20.04's OpenSSL 1.1.1 is EOL and cannot link modern PQC libraries. | This is the first engineering blocker; nothing else can proceed. | P0-Blocking (first) |

### 2.3 Priority semantics
P0 means blocks all other work, not merely most severe. Under that discipline only three items are P0-Blocking:
the toolchain upgrade (nothing links without it), the SNDL memo path (data is being harvested today), and the
consensus signature path (the hard fork itself). Confidential-transaction deprecation is P0-Blocking for consensus
integrity but is sequenced with its own governance track. Release signing, the no-fork registry, CBOM production,
and client-library revival are P0-Parallel: urgent, but they can and must run concurrently on separate branches
without gating each other. Every work package in Sections 3 through 9 carries exactly one of these labels, and the
branch graph in Figure 2 has no edge from a P0-Parallel branch into the critical path.


## Page 5

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
3. Target Cryptographic Architecture

### 3.1 Algorithm selection
The end-state suite is CNSA 2.0-aligned with explicit agility slots. The transition state is hybrid in both directions:
classical plus post-quantum, verified where both legs exist, so that a break of either family does not strand the
chain. The agility slots are designated landing zones for future algorithms (HQC after FIPS 207, FN-DSA after
FIPS 206) that MUST NOT be depended upon before their standards are final.

| Purpose | Primary (end state) | Transition (hybrid) | Agility slot (do not depend yet) |
|---|---|---|---|
| Account / transaction / block signatures | ML-DSA-87 (FIPS 204) | secp256k1 ECDSA plus ML-DSA-87; verify BOTH legs during transition | SLH-DSA-128s/256s (opt-in escape hatch, non-CNSA, fee premium); FN-DSA after FIPS 206 final |
| Memo, P2P and RPC key establishment | ML-KEM-1024 (FIPS 203) | secp256k1 ECDH (or X25519) plus ML-KEM-1024 with an HKDF-SHA-384 combiner per SP 800-56C / SP 800-227 | HQC after FIPS 207 final (~2027) |
| Symmetric encryption | AES-256-GCM (AEAD) | Replaces AES-CBC plus checksum everywhere | ChaCha20-Poly1305 optional for constrained JS paths (non-CNSA, document if used) |
| Hashing / KDF | SHA-384 / SHA-512; HKDF-SHA-384; Argon2id for password KDF | SHA-256 retained only for legacy consensus identifiers | SHA3-384/512 where CNSA permits; not general purpose |
| Release / firmware signing | LMS SHA-256/192 (SP 800-208) plus ML-DSA-87, dual-signed | GPG retained during transition, expired keys rotated out | HSS/XMSSMT NOT allowed (CNSA); avoid |
| TLS 1.3 key exchange | RFC 10024 groups: X25519MLKEM768 (compat) and SecP384r1MLKEM1024 (.gov-aligned) | Classical P-384 ECDSA certificates as interim, hybrid KEX now | ML-DSA / composite certificates when CA/Browser Forum and Merkle Tree Certificate ecosystems mature |

HashML-DSA is disallowed by CNSA 2.0 and MUST NOT be used: sign the canonical serialized transaction bytes
directly with ML-DSA-87 under a domain-separation context string (for example the ASCII bytes of BTS-TX-v1
concatenated with chain_id). Stateful LMS/XMSS MUST NOT ever be used for account keys; state reuse in a
signing context with unlimited signing operations is catastrophic, and the SP 800-208 restriction to
software/firmware signing exists for exactly that reason. LMS is used only for release signing where key state lives
in an HSM-backed, one-time-use counter regime.

### 3.2 Key and signature representation (the real fc work)
The central data-structure change is replacing the fixed-size secp256k1 types with versioned variable-type
wrappers. This is where most implementation bugs will live, so the representation is specified precisely.

**S-1 Variant key type — GATED FIELDS, NOT IN-PLACE CONVERSION**
`public_key_type` remains the 33-byte secp256k1 wrapper, unchanged since genesis. It never becomes a variant and
never holds a PQ key. A new type `pq_public_key_type` carries PQ keys with stable tags:
| Tag | Type | Length | Status |
|---|---|---|---|
| 0 | ML-DSA-87 public key | 2592 B | Implemented |
| 1 | ML-DSA-65 public key | 1952 B | Reserved, not implemented, reject with `unsupported_pq_algorithm` |
| 2 | SLH-DSA public key | 32 B for 128s, 64 B for 256s | Implemented as agility escape hatch |
| 3 | SHA-256 key commitment | 32 B | Implemented for commitment mode |

`pq_public_key_type` provides total order by tag then raw bytes, base58 with `BTSMLD` prefix and SHA-384-truncated
checksum, JSON string form, exact-length validation before allocation, and a `key_id()` function returning a
32-byte hash of the canonical encoding. PQ keys are stored in `authority.pq_key_auths`, a gated field appended
after `address_auths`. The legacy `key_auths` map is never touched by PQ keys. New address prefixes (BTSMLD for
ML-DSA, BTSKEM for ML-KEM encapsulation keys) with a SHA-384-truncated checksum replace RIPEMD-160
checksums for all new key encodings.

**S-2 Variant signature type — GATED FIELDS WITH KEY-REFERENCE ENVELOPE**
`signature_type` remains the 65-byte compact secp256k1 signature. A new type `pq_signature_type` carries PQ
signatures in an envelope:
| Tag | Algorithm | Exact signature size | Status |
|---|---|---|---|
| 0 | ML-DSA-87 | 4627 B | Implemented |
| 1 | ML-DSA-65 | 3309 B | Reserved, not implemented, reject |
| 2 | SLH-DSA | 7856 B (128s) / 29792 B (256s) | Implemented as agility escape hatch |
| 3 | Hybrid | 4692 B (layout `[65-byte compact][4627-byte ML-DSA-87]`) | Implemented for transition window |

The envelope carries `{ algorithm_tag, key_ref, signature_bytes }`. `key_ref` is a 32-byte key id (the `key_id()` of
the authority key) or a varuint index into the authority's `pq_key_auths` list ordered by key id. The envelope
MUST NOT re-embed a key that the authority already holds. Full-key embedding is permitted only in commitment
mode. ML-DSA has no public-key recovery: every verification path MUST resolve the public key from the account
authority rather than recovering it from the signature. Affected API surface: `get_potential_signatures`,
`get_required_signatures`, `get_key_references`, signature ordering and deduplication rules, and `verify_authority`.

**S-3 Transactions and blocks — FORMAT GATING, NOT VERSION FIELD**
`signed_transaction` and `signed_block` carry gated fields appended last. The wire/JSON format uses `pq_format`
(`legacy` or `current`) as a thread-local setting, NOT a version field on the structure. `fc::pq_gated<T>` emits
zero bytes in `legacy` and packs `T` normally in `current`. Peers negotiate capability in the hello handshake using
the reserved graphene message-id range 5000-5099 (unknown message types in this range are already ignored by
old nodes, giving graceful upgrade). Chainbase object schema changes force a database version bump and a full
replay; BitShares core hard forks already require replay, and PQ-signed checkpoints/snapshots MUST be published
to bound new-node sync time.

**S-4 Identifiers**
RIPEMD-160 transaction and block ids are retained for legacy compatibility, but the PQ path additionally signs
and references a SHA-384 (or SHA-384-truncated-to-256) digest. A hard-fork option moves new-era ids to
SHA-256/SHA-384 with a documented migration (Appendix C). Every remaining `fc::sha1`, `sha224` and
`ripemd160` use is audited; SHA-1 leaves all consensus-facing paths. New identifiers created by this program
(key ids, memo envelope ids, anchor roots, recovery commitments, scheme tags) are at least 256 bits. Legacy
consensus identifiers keep their historical width because changing them breaks replay and every stored reference.
The residual 80-bit collision bound on the legacy identifiers is recorded in the security target and in BSIP-151.
RIPEMD-160 MUST NOT be the sole reference for a new identifier.

### 3.3 Authorities and migration mechanics
Migration is an ordinary account operation, not a special regime: an `account_update` replaces owner/active/memo
keys with PQ variants. To reduce cost and coordination, a new atomic operation `account_migrate_pq` updates all
three authorities plus the memo key in one transaction, is submittable as a proposal for multisig accounts, and is
the single operation the migration wizard and CLI expose. Weights and thresholds are unchanged; mixed
classical/PQ authorities are valid during the transition so a 3-of-5 multisig can rotate members one `account_update`
at a time.
Every authority is classified as one of four classes:
| Class | Definition | Changes the security property |
|---|---|---|
| `classical-only` | No PQ keys, classical keys alone reach threshold | No |
| `mixed` | PQ keys exist, classical keys alone reach threshold | No |
| `pq-only` | PQ keys alone reach threshold | Yes |
| `and-hybrid` | Neither family alone reaches threshold, and the sum does, so at least one hybrid signature is required | Yes |

A mixed authority where classical keys alone reach threshold is not protection. It is classified as `mixed` and counts
as unmigrated for Gate G2. Gate G2(a) counts only `pq-only` and `and-hybrid`. Value in `mixed` authorities counts
as unmigrated. The migration dashboard reports all four classes separately.

Brainkey-compatible derivation is the single most important UX decision. FIPS 204 key generation is deterministic
from a 32-byte seed and FIPS 203 from a 64-byte seed, so PQ keys can be derived from the existing 16-word
brainkey via HKDF-SHA-384. Users keep the same backup phrase they already have; wallets derive, not re-back-up.
This kills the lost-key failure mode that dooms most migration campaigns.
PQ seed derivation (normative pseudocode, all repos implement identically):
```
role_info = 'BTS-PQ-v1' || varuint(account_index) || role  # role: 'owner'|'active'|'memo'
mldsa_seed = HKDF-SHA384(ikm=brainkey_bytes, salt=chain_id, info=role_info, L=32)
mldsa_sk, mldsa_pk = ML-DSA-87.KeyGen(seed=mldsa_seed)  # deterministic (FIPS 204)
mlkem_seed = HKDF-SHA384(ikm=brainkey_bytes, salt=chain_id, info=role_info, L=64)
(ek, dk) = ML-KEM-1024.KeyGen(seed=mlkem_seed)  # dk only for memo keys
```
The exact bytewise construction, test vectors, and cross-repo golden fixtures are specified in BSIP-138 (Appendix C);
the four implementations MUST produce identical derived keys from identical brainkeys, verified by the
x/interop-matrix CI job.

The program also supports an independent-entropy path. The documentation states the residual risk: one seed
compromise loses both families, and the two legs of a hybrid signature are not independent against seed compromise.
Expanded PQ key material is wiped after use. A test asserts the wipe is not optimized away.

### 3.4 Signature semantics during transition
During the hybrid window a transaction from a migrated account carries a hybrid signature and both legs are
verified; a transaction from an unmigrated account carries a legacy signature and is accepted until sunset T. After
T, legacy-only signatures on new transactions are rejected (historical blocks still verify against libsecp256k1
forever, or against PQ-signed checkpoints). The legacy verification stack is frozen: libsecp256k1 and the fc
secp256k1 backend receive security patches only, no feature work, and are expected to be removable from
new-node binaries entirely once PQ-signed checkpoints cover the pre-T chain. This freeze is the reviewer's
dual-maintenance point made binding: the hybrid window has a cost proportional to its length, so its length is
capped by governance (Section 10), not by inertia.

Hybrid verification:
- The classical leg is a 65-byte compact secp256k1 signature over the transaction digest.
- The PQ leg is an ML-DSA-87 signature over a domain-separated digest that binds the chain id, the transaction
  digest, the classical signature bytes and the key id.
- Both legs are verified. A missing, malformed or mismatched leg rejects the signature.
- The PQ public key is resolved from the authority, never recovered from the signature.


## Page 6

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
4. Economics, Fees and State

### 4.1 Computed size and growth figures
All figures in this section are computed from FIPS 203/204 parameter sizes by the companion script (Appendix
D) and are reproduced exactly; the build agent MUST NOT re-derive them by hand. ML-DSA-87 public keys are
about 78x larger than secp256k1 keys and signatures about 71x; that is a storage and bandwidth problem, not a
CPU problem (native ML-DSA verification is comparable to or faster than ECDSA verification).

| Metric | Legacy | PQ (ML-DSA-87 / ML-KEM-1024) | Hybrid |
|---|---|---|---|
| Public key per authority key | 33 B | 2,592 B (x78.5) | 2,592 B |
| Signature per signer | 65 B | 4,627 B (x71.2) | 4,692 B (+1.4%) |
| Per-account key state (owner+active+memo) | 99 B | 7,776 B (x79) | same |
| State for 1M / 2M accounts | 99 / 198 MB | 7.78 / 15.55 GB | same |
| State, hash-committed option | 99 B/acct | 96 B/acct commitment | n/a |
| Single-sig transfer tx | 265 B | 4,827 B (x18.2) | 4,892 B (x18.5) |
| 2-of-3 multisig tx | 330 B | 9,454 B (x28.6) | 9,519 B |
| Throughput, 2 MB / 3 s blocks (ceiling) | 2,638 tx/s | 145 tx/s | 143 tx/s |
| Chain growth at 10 tx/s | 0.08 TB/yr | 1.52 TB/yr | 1.54 TB/yr |
| Memo (80 B payload) | 158 B | 1,677 B (x10.6) | 1,743 B |
| Fee units (price_per_kbyte) | 1 KB-unit | 5 KB-units | 5 KB-units |
| Block signature | 65 B | 4,627 B | 4,692 B (+131 MB/day at 28,800 blocks) |

### 4.2 Fee and limit policy
The fee schedule already charges per serialized KBYTE, so a PQ transfer pays roughly 5x the data fee of a legacy
transfer with unchanged base operation fees. Two opposing incentives must be balanced: PQ transactions should
not be priced as luxury goods (that stalls migration), but underpricing 4.8 KB transactions invites block-space
exhaustion. The BSIP-142 fee package therefore: (a) introduces a PQ signature data fee distinct from operation
data fees, calibrated so a single-sig PQ transfer costs at most 2x a legacy transfer during the migration incentive
window and converges to cost-based pricing after sunset; (b) raises `maximum_transaction_size` to accommodate
multisig PQ transactions (a 10-of-15 PQ authority needs ~50 KB before other fields); (c) raises
`maximum_block_size` conservatively with a bandwidth DoS analysis; (d) adds a per-block signature-bytes budget
so a block full of PQ transactions cannot displace operation throughput entirely; and (e) publishes witness
RAM/shared_memory sizing guidance. A migration-period fee rebate (refund of the PQ data fee for
`account_migrate_pq` and the first N PQ transfers) is offered as a governance option.

### 4.3 State bloat mitigations (engineer's menu)
Full PQ keys in authorities cost 7.78 GB per million accounts versus 99 MB today. That is survivable for witness
nodes but hostile to explorers, mirrors and light clients. Three mitigations are specified; the default
recommendation is (a) with (b) opt-in, and (c) is an escape hatch with a fee premium.
1. **Default - full keys in authority**: simplest verification (no reveal race), highest state cost. Recommended
   default for active authorities; 7.78 GB per 1M accounts is within witness hardware norms (the chainbase
   object is stored once per account, not per transaction).
2. **Opt-in - hash-committed authorities**: the authority stores a 32-byte SHA-256 commitment to the PQ public
   key; the full key is revealed in the spending transaction. State drops to 96 MB per 1M accounts, at the cost of
   +2.6 KB per spend and a reveal-window design (the revealed key must be checked against the commitment,
   and key rotation invalidates outstanding reveals). Offered as an account option, not the default, precisely
   because reveal races are a new class of bug.
3. **Escape hatch - SLH-DSA-256s for cold owner keys**: 64-byte keys slash state, but 29,792-byte signatures
   mean any owner-authority action, including the very `account_migrate_pq` that installs it, carries ~30 KB of
   signature (6.4x the ML-DSA-87 signature). Non-CNSA. Demoted per review to opt-in with a UI fee warning;
   not a recommended default for any tier.
A fourth lever is ML-DSA-65 for cost-sensitive active keys (1952-byte keys, 3309-byte signatures, NIST category
3, non-CNSA). It is a valid personal trade-off and remains in the variant registry, but the chain default and all
documentation examples use ML-DSA-87 so that the ecosystem converges on one primary algorithm.


## Page 7

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
5. Data Confidentiality: Memos and SNDL

### 5.1 The threat, stated precisely
Every memo ever sent on BitShares is ciphertext on a public chain, encrypted to a public key that a CRQC can
derive from chain data alone. Harvest-now-decrypt-later is not a future risk; it is a present-tense fact about
historical data. No migration can protect those bytes retroactively. What the migration controls is the exposure
window of new data, and that is why the memo path is P0-Blocking and has a no-fork interim measure that ships
before any hard fork.

### 5.2 Target memo format (post hard fork)
**S-5 PQ memo_data variant — GATED FIELD**
A new gated field `pq_ciphertext` is appended to `memo_data`. It carries: version byte (0x01); sender's ephemeral
ML-KEM-1024 encapsulation key (1568 B, only when the sender key is not already published); ML-KEM-1024
ciphertext (1568 B) encapsulated to the recipient's published PQ memo key; 12-byte AES-GCM nonce; ciphertext
plus 16-byte tag over the memo payload. Shared secret = HKDF-SHA-384(ss_classical || ss_pq, info = context
binding both public keys and both ciphertexts) during the hybrid window; pure ss_pq after sunset. Total ~1,677 B
for an 80-byte payload versus 158 B today.
The hybrid combiner is required during transition per SP 800-56C and SP 800-227: the classical leg (a fresh
ephemeral ECDH) means a memo sent during the hybrid window remains confidential even if lattices fall, and the
PQ leg means it remains confidential even if ECC falls. The context/info string MUST bind both public keys and
both ciphertexts to prevent key-unknown-key-share and re-encapsulation attacks; the exact byte layout is
normative in BSIP-139.

### 5.3 No-fork interim: the PQ1 memo format and key registry
Waiting 18 months for a hard fork while new memos leak is unacceptable, so an interim format rides inside the
existing `memo.message` byte field: a magic prefix `PQ1` followed by the versioned PQ payload from S-5. Recipient
PQ memo keys are discovered from a registry of `custom_operation` entries published by each account and signed
by that account's active key. Legacy wallets see an opaque binary memo; upgraded wallets detect the magic and
decrypt. This ships in the JS and Python libraries months before the fork and immediately closes the new-data
SNDL window for opted-in users.

**Trust model of the interim registry (reviewer point 2, made explicit)**
Registry authenticity rests on pre-Q-day secp256k1 signatures. That is exactly the algorithm the migration is
escaping: an adversary who can forge secp256k1 signatures can inject a malicious PQ key into the registry and
redirect new memos. The interim format therefore MUST be documented as reducing SNDL exposure, not as
eliminating key-substitution risk. Binding mitigations, all specified in WP-C8 / R11: (1) the registry entry binds
the PQ key to the account id and a user-chosen fingerprint, displayed by wallets for out-of-band verification by
high-value counterparties; (2) a witness-quorum countersignature option, where a committee of reputable
witnesses co-signs registry entries, is provided for institutional users; (3) the registry is pruned and re-attested at
the hard fork, when entries are re-signed with the account's new PQ authority; (4) the whole interim mechanism
is retired at sunset T along with legacy signatures.
Historical memos get an honest advisory, not a fake fix: the release notes, wallet UI and documentation MUST
state that all pre-migration memos should be considered eventually public, and sensitive coordination should move
to forward-secret PQ channels (for example Signal's PQXDH) rather than on-chain memos. The advisory text is a
deliverable of WP-X1.

**Memo correctness rules (from A3 Section 4.7):**
- **Fail closed.** If PQ memo encryption throws, the operation fails. It MUST NOT fall back to a classical memo when the recipient published a PQ memo key.
- **Sender-read asymmetry.** ML-KEM is not commutative. A sent PQ memo cannot be re-read from chain by the sender. The wallet either encapsulates to the sender as well or keeps a local plaintext copy. Plaintext MUST NOT be written on chain.
- **Activation-aware path selection.** A hybrid memo written while the ciphertext field is still stripped on the wire is unreadable forever. The wallet checks activation before choosing the hybrid path.
- **Secret before broadcast.** PQ memo key generation persists the secret to the wallet file before broadcasting the account update, with a backup command.
- **Legacy byte identity.** Legacy memo derivation stays byte-identical for classical recipients.
- **P2P bidirectional KEM.** The handshake combines ECDH with both directions' ML-KEM shared secrets, ordered canonically by public key. A single-direction construction gives the two peers different keys.
- **Mixed mesh.** A PQ-enabled node still peers with a legacy node. The 5000-5099 negotiation range is tested against the failure mode where PQ is enabled with no negotiation.


## Page 8

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
6. Consensus-Integrity Deprecations

### 6.1 Confidential transactions: engineering verdict
Pedersen commitments and range proofs are discrete-log constructs. A CRQC breaks commitment binding, which
means an attacker could open a blinded balance to an arbitrary value: undetectable inflation. There is no
production-grade standardized lattice-based replacement (NIST's PQC scope excludes zero-knowledge range
proofs), and no credible p384-zkp fork exists or is coming. The only sound engineering choice is deprecation:
hard-fork disable of new blind/CA operations, a mandatory unblinding exit window to transparent PQ accounts,
then code-path removal. secp256k1-zkp itself is frozen for historical replay only.

### 6.2 The governance fight, planned for (reviewer point 3)
Blind transfers are a privacy feature with a committed user base, and treating their removal as a routine BSIP
invites an organized blocking campaign that stalls the whole PQ package. The plan therefore separates the
deprecation into its own BSIP (BSIP-141) with its own vote, and pairs it with a stakeholder program: (1) a
published political risk assessment naming the stakeholder groups (privacy-focused users, mixing-service
operators, exchanges that list blinded assets) and their minimum acceptable exit window; (2) an exit window of no
less than 12 months from vote to disable, with clear on-chain notice and wallet messaging, so no user is surprised;
(3) an honest privacy trade-off statement: transparent accounts with PQ keys are weaker for linkability analysis,
and the compensating privacy measures available on the transparent side (one-time recipient addresses derived
per-transfer, Chaumian-style mixing services built on ordinary transfers) are documented as ecosystem follow-ups
rather than core deliverables; (4) a research watcher clause: if a standardized lattice commitment / range-proof
scheme reaches maturity, a future BSIP may reintroduce confidential operations on PQ foundations. What is NOT
offered is a rushed timeline or a pretense that the privacy loss is trivial.

### 6.3 HTLC and balance_claim
The HTLC hashlock static_variant keeps `sha256` and adds `sha384`; `sha1`, `ripemd160` and `hash160` are rejected for
new HTLCs at the hard fork (SHA-256 preimage resistance under Grover is 2^128, which meets the floor; RIPEMD-160's
2^80 does not). Existing weak-hash HTLCs are migrated or expired by their own timeouts, with a published
advisory to claimants. `balance_claim` is sunset on a governance-chosen date: unclaimed genesis balances are
otherwise a permanently quantum-forgeable fund pool. The sunset is announced years ahead, at minimum 24
months, consistent with how the PTS/AGS claims were historically communicated.


## Page 9

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
7. Transport, Wallets and Side Channels

### 7.1 P2P network protocol
The current graphene P2P handshake is ephemeral secp256k1 ECDH deriving an AES-256-CBC key with a
city_hash_128 IV, and it is unauthenticated: a network-level adversary can MITM gossip today. The replacement
is a Noise-pattern handshake with a hybrid KEM: each node generates an ML-DSA-87 identity key (node_id) plus
an ephemeral X25519 share; key material is ML-KEM-1024 encapsulation to the peer's static PQ key combined
with the X25519 exchange through HKDF-SHA-384; the record layer is AES-256-GCM with sequence-number
nonces; both sides authenticate via ML-DSA signatures over the transcript, giving downgrade protection; the
connection rekeys on volume/timeout limits. Negotiation uses the 5000-5099 message-id range so pre-PQ nodes
ignore the extensions and keep gossiping until the fork. This closes both SNDL of pending transactions and the
existing active MITM.

**Bidirectional KEM (A2 wins over A1):**
The handshake combines ECDH with both directions' ML-KEM shared secrets, ordered canonically by public key.
A single-direction construction gives the two peers different keys. This is a defect in the base specification
corrected by A3.

### 7.2 Wallet files, RNG and key derivation
Wallet file format v2 across cli_wallet, bitsharesjs (IndexedDB) and python-bitshares: AES-256-GCM with
Argon2id password KDF (memory-hard parameters: at least 64 MiB, t=3, p=1, tuned for ~0.5 s on target
hardware), versioned header, legacy-format import path. The current weak KDF (single/few SHA passes,
12-character minimum in the JS wallet) is a Grover-discounted brute-force hole and is removed. RNG: SP
800-90A DRBG via OpenSSL/AWS-LC in native code, crypto.getRandomValues in browsers, secrets in Python;
ML-DSA signing uses hedged randomness by default (FIPS 204 permits randomized signing with a fresh
randomizer per signature, which avoids the deterministic-nonce correlation risks that broke some
ML-DSA-embedded implementations); seeds and nonces are never reused across roles or algorithms.

**Argon2id tiers (from A3 Section 4.8):**
| Tier | Argon2id memory | Time cost | Parallelism | Password entropy floor |
|---|---|---|---|---|
| Browser and low value | 64 MiB | 3 | 1 | 12 characters minimum, unchanged |
| High value and protected profile | 256 MiB | 3 | 1 | 80 bits, enforced at wallet creation |

The salt is domain-separated and includes the account identifier, for example `BTS-PQ-LIGHT/v1/` || account for
the light tier and `BTS-PQ-HIGH/v1/` || account for the high tier, so the same password never yields the same
seed across accounts. Cross-repo golden vectors cover every tier.

### 7.3 Side channels and the JavaScript backend question
All native signing paths use constant-time implementations: OpenSSL 3.5 or AWS-LC (AVX2) for the node,
cli_wallet and high-value Python paths. The JavaScript situation is harder. @noble/post-quantum is the only
maintained pure-JS PQ library, and it is self-audited (April 2026), not independently audited, and explicitly not
constant-time. The policy set by this spec: pure-JS @noble/post-quantum is acceptable for signature
VERIFICATION and for low-value hot wallets with the caveat displayed; high-value browser signing MUST use a
WASM build of liboqs (or AWS-LC via WASM) or delegate signing to a native companion. An independent audit
(Cure53, NCC Group or Trail of Bits class) of the JS PQ path is a release gate for bitshares-js 3.x stable, budgeted
in the worker proposal. The Python path avoids the question by using pyca/cryptography, whose
AWS-LC/BoringSSL backend ships constant-time ML-KEM and ML-DSA with no pure-Python fallback on any
signing path.

**Constant-time legacy ECDH (A1, adopted in A3):**
Shipped before any fork. The variable-time `secp256k1_ec_pubkey_tweak_mul` is replaced with a constant-time
scalar multiplication using the secp256k1 ecmult API with a fixed window. The output bytes must match the
legacy behavior exactly (pinned by 8 fixed vectors in `ecdh_ct_vectors.hpp`).


## Page 10

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
8. Transport Security and Supply Chain

### 8.1 TLS / RPC / WebSocket (NSA PP-26-4956 steps 2-3)
All node RPC, WebSocket, seed-node, faucet and explorer endpoints move to TLS 1.3 only, terminated by
OpenSSL 3.5 / AWS-LC s2n-tls / nginx builds that negotiate RFC 10024 hybrid groups: X25519MLKEM768
(already negotiated by major browsers) as the default and SecP384r1MLKEM1024 for .gov-aligned clients. TLS
1.0/1.1 and non-PQ groups are disabled. Public Web-PKI ML-DSA certificates are not yet generally available (the
pure ML-DSA TLS draft is on hold at the IESG as of late November 2026, and Let's Encrypt is targeting Merkle
Tree Certificates with ML-DSA for early February 2027), so the interim certificate posture is: classical P-384
ECDSA certificates from the existing Web PKI (the CNSA 1.0 interim base NSA step 3 endorses) with hybrid
KEX for confidentiality now; ML-DSA or composite ML-DSA certificates pinned for private/known-party RPC
endpoints immediately; migration to MTC profiles when Let's Encrypt makes them generally available, which is a
configuration change, not a code change, by design.

### 8.2 Release signing and supply chain (NSA step 4)
Node and wallet binaries, Docker images and source tags are dual-signed with LMS SHA-256/192 (SP 800-208,
HSM-backed one-time key state) plus ML-DSA-87. Expired GPG keys are rotated out of the release process and
the key-transition document is published. Gitian reproducible builds are retained and extended to produce the PQ
signatures reproducibly. Every release publishes an SBOM plus the repo CBOM (CycloneDX with the
cryptographic components enumerated). npm packages ship provenance attestations; Python packages ship PyPI
attestations via trusted publishing. Vendor PQC readiness is assessed against the published ASD/CISA/NSA
vendor questions and recorded in the CBOM notes.

### 8.3 FIPS posture
For FIPS-aligned builds the backend is AWS-LC (its FIPS 3.1 module is CMVP-validated with ML-KEM; the 4.x
line adds ML-DSA and carries recent validations / completions in the CMVP queue as of December 2026),
exercised against ACVP vectors in CI. OpenSSL 3.5 is the default backend for general builds (native
ML-KEM/ML-DSA/SLH-DSA with hybrid PQ key exchange as the TLS default) with its FIPS provider status
tracked. liboqs is wired behind a CMake flag for agility and interop testing only, never shipped as a production
validation claim.

**Consensus verification requires two independent implementations (A3 Section 4.13):**
The primary is a vendored pinned C implementation. The second is OpenSSL 3.5 or AWS-LC, statically linked and
pinned. Two builds of the same codebase do not satisfy the requirement. `fc::pq::verifier_disagreement_count()`
is exported. A non-zero value logs at error level, appears in the database API and node health output, and is
documented as an incident. Fault injection proves a disagreement is detected, not silently accepted. `sigGen`
reproduces NIST outputs byte for byte in deterministic and hedged modes. The conformance suite includes
tampered verification vectors: modified message, modified `z`, modified commitment, modified hint. FIPS 203
section 7.3 implicit rejection is covered: a malformed ciphertext yields a pseudorandom secret, not an error. Every
shipped parameter set is covered. A set that is built but uncovered is not shipped.


## Page 11

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
9. Work Packages, Branches and Commit Series

### 9.1 Branch topology and integration rules
The program is decomposed so that every unit of work is a feature branch with a single purpose, an owner repo,
and acceptance tests; branches stack so each merge is individually reviewable and revertible. The trunk for the
C++ stack is bitshares-core main; the JS work proceeds on a bitshares/pqc fork until revival is proven, then lands
upstream; the Python work likewise on bitshares/pqc-py. The critical path is the pqr series in order; everything
else merges around it. Two rules are absolute: no branch mixes repos, and no branch merges with a failing
acceptance test.

Branch names use the `pqr` prefix to avoid collision with the already-merged `pq*` branches. Each package maps to
one repository and one feature branch.

### 9.2 Unified work package index (replaces Sections 9.2-9.5 of Revision 1.0)

| WP | Branch | Repo | Priority | Depends on | Source |
|---|---|---|---|---|---|
| R0 | `core/pqr0-ct-ecdh` | fc | P0 pre-fork | none | A0 |
| R1 | `fc/pqr1-upstream-first` | fc | P0 first | none | B0 |
| R2 | `fc/pqr2-canonical-parse` | fc | P0 | R1 | A1, B5, B12 |
| R3 | `core/pqr3-gated-wire` | core | P0 | R1, R2 | B1, D0-D2 |
| R4 | `core/pqr4-format-invariants` | core | P0 | R3 | B2 |
| R5 | `core/pqr5-serve-fidelity` | core | P0 | R3, R4 | B3 |
| R6 | `core/pqr6-activation` | core | P0 | R3, R4 | B4, A10 |
| R7 | `fc/pqr7-dual-verifier` | fc | P0 | R2 | A2, B12 |
| R8 | `core/pqr8-pq-verification` | core | P0 | R3, R7 | B5, B6, B7, A13, D3-D5 |
| R9 | `core/pqr9-authority-classes` | core | P0 | R8 | B7 |
| R10 | `core/pqr10-state-anchor` | core | P0 | R3, R4 | A4 |
| R11 | `core/pqr11-memo-p2p` | core, net | P0 | R3, R7 | B11, A0, D6, D12 |
| R12 | `core/pqr12-address-auths` | core | P0 | R8 | B9, D8 |
| R13 | `core/pqr13-api-compat` | core | P0 | R8 | B10 |
| R14 | `core/pqr14-governance-invariants` | core | P0 | R6 | A7 |
| R15 | `core/pqr15-migration-ladder` | core | P1 | R8, R9 | B8 |
| R16 | `core/pqr16-protected-profile` | core | P1 | R15, R18 | A8 |
| R17 | `core/pqr17-canary` | core | P0 parallel | R3 | A5 |
| R18 | `x/pqr18-formal-models` | core | P0 parallel | none | A9 |
| R19 | `x/pqr19-assurance` | all | P0 parallel | none | A3, B14, B15 |
| R20 | `x/pqr20-citation-security-target` | all | P0 parallel | none | A12, A14 |
| R21 | `fc/pqr21-kdf-floors` | fc, js, py | P0 parallel | none | A11 |
| R22 | `core/pqr22-hash-families` | fc, core | P0 | R2 | A6 |
| R23 | `x/pqr23-replay-doctrine` | core | P0 ship gate | R3, R4, R5 | B13 |
| RJ | `js/pqr-client-fidelity` | bitshares-js | P0 | R3, R8 | A1 J6, A2 J7 |
| RP | `py/pqr-client-fidelity` | python-bitshares | P0 | R3, R8 | A1 P5, A2 P6 |
| RD | `x/pqr-bsip-package` | workspace | P0 parallel | none | A1, A2, base Appendix C |

Client packages do not wait on a foreign merge. They consume shared fixtures through `x/interop-matrix`.

### 9.3 Detailed work package specifications

#### Pre-fork and independent (run in parallel from week 1)
- **R0**: Ship constant-time legacy ECDH as a point release on the legacy line. Replaces `secp256k1_ec_pubkey_tweak_mul` with constant-time ecmult API. Output bytes pinned by 8 fixed vectors.
- **R19**: Nightly sanitizer, KAT, timing and citation jobs. Fail-closed workflow.
- **R20**: Citation ledger with unresolved-status guard. Every `[R-nnn]` token resolves to a ledger entry with id, title, url, date, status, retrieved.
- **R18**: Formal model skeleton. Python BFS plus TLA+/TLC cross-check on authority satisfaction.

#### Foundation (in order, Phase 1 of the implementation plan)
- **R1**: Upstream-first fc. Submodule pin reachable from upstream. No personal-fork pins.
- **R2**: Canonical parsing. Exact-size PQ codecs, fuzz clean, re-serialization identity. Reject overlong varints in current format.
- **R3**: Gated wire. `fc::pq_gated<T>` emits zero bytes in legacy format. Legacy bytes unchanged with PQ data present.
- **R4**: Format invariants. Format-tagged caches, explicit thread boundaries, block id matches producer.
- **R5**: Serve fidelity. Historical blocks serve in their recorded format. Recorded-id replay.
- **R6**: Activation. Two-phase activation with compile-time floor `HARDFORK_BTS_PQ_1_TIME` and latched committee parameter `pq_serialization_active`. Latch cannot be cleared. Format fingerprint in peer handshake.

#### Consensus verification (in order, Phase 2)
- **R7**: Dual verifier. Two independent implementations for every consensus PQ algorithm. Disagreement telemetry exported and logged.
- **R8**: PQ verification. Key-referenced signature store with cheap rejection (count cap, byte budget, exact length before expensive verify). PQ-only transfers work; hybrid with wrong PQ leg rejected.
- **R9**: Authority classes. Four-class classification (`classical-only`, `mixed`, `pq-only`, `and-hybrid`). Migration metric counts only `pq-only` and `and-hybrid`.
- **R12**: Address authorities. Migration refuses or preserves `address_auths` explicitly. Inventory, current-state refusal, separate migration command, co-signer warning.
- **R13**: API compatibility. No published RPC or wallet method changes arity. New capability uses new names (`create_witness_pq`, `update_witness_pq`). PQ-aware discovery methods exist (`get_required_signatures_pq`, `get_potential_signatures_pq`, `verify_account_authority` accepting PQ keys).
- **R11**: Memos and P2P. PQ memo envelope, fail closed. Bidirectional P2P KEM with downgrade refusal. Legacy peer stays connected when `pq_required=false`.
- **R10**: State anchor. Canonical state hash over exact object set at defined snapshot point with exclusion table. Two independent serializers agree byte for byte. `v1_history_root` over pre-fork blocks.
- **R14**: Governance invariants. Consensus-enforced floors on agility. Last approved PQ family cannot be disabled. ECDSA-only authority cannot be re-enabled after sunset. Invariant test suite attempts each forbidden change.
- **R17**: Canary. Reproducible ECDSA canary from published seed. Emergency sunset flag.
- **R22**: Hash families. Two hash families for PQ commitments. Recovery commitments use both families concatenated and domain-separated.
- **R23**: Replay doctrine. Recorded mainnet replay green. Full suite green, not only targeted tests.

#### Fork 2 (optional protection, gated on R18 and own vote)
- **R15**: Migration ladder steps. Wallet publishes PQ memo key on first unlock. Classical-only authority can no longer be recipient at activation + 6 months. Classical-only authorities stop authorizing at deadline D (no earlier than activation + 2 years). Witnesses deschedule earlier (activation + 6 months without PQ key).
- **R16**: Protected profile. Owner-change delay, recovery commitments, vault accounts, light profile. Opt-in Fork 2 profile.

#### Fork 3 (governance-gated enforcement, each on its own vote)
- Sunset enforcement, `balance_claim` disable, weak-hash HTLC rejection, confidential-operation disable.

#### Client branches (stack on existing JS and Python branches, consume shared fixtures)
- **RJ**: JS client fidelity. Fee schedule, governance path, envelope, weight accumulator, memo import, canonical parse, no-downgrade, KDF tiers, canary, three new surfaces. Byte-identical to corpus.
- **RP**: Python client fidelity. Same five surfaces as RJ. Fee schedule serialization, proposal correctness, governance path, envelope, pinning, weight accumulator, memo import.
- **RD**: BSIP package complete. All BSIPs 137-153 match merged positions.


## Page 12

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
10. Rollout Plan and Governance

### 10.1 Phases and fork ladder (replaces Revision 1.0 Section 10)
The fork ladder is the release plan, not the activation mechanism. Activation uses a two-phase mechanism with a
compile-time floor and a latched committee parameter (R6).

**Fork 1, minimal consensus transition (R0 through R14, R17, R18, R19, R20, R21, R22, R23, RJ, RP):**
Variant authority and signature verification, PQ block and witness signing, PQ memos, fee and size limits, state
anchor, wire gating, activation latch, dual verifier, canary, governance invariants, hash families. Nothing else.

**Fork 2, optional protection (R15, R16):**
Protected profile, owner-change delay, recovery commitments, vault accounts, light profile. Gated on formal models
(R18) and its own vote.

**Fork 3, governance-gated enforcement (each on its own vote):**
Sunset enforcement, `balance_claim` disable, weak-hash HTLC rejection, confidential-operation disable.

The migration ladder:
- At activation, wallets publish a PQ memo key on first unlock and prefer PQ memos wherever the recipient has one.
- At activation plus six months, the first transaction an account sends carries a PQ authority added in the same
  transaction, bundled by the wallet. Nothing is blocked and nothing is lost.
- At activation plus six months, a classical-only authority can no longer be the recipient of a transfer. Senders see
  it before signing, when a human is present.
- At deadline D, no earlier than activation plus two years, classical-only authorities stop authorizing. Balances are
  untouched; the account is frozen, not forfeited.
- Witnesses deschedule earlier. A witness without a PQ signing key stops being scheduled at activation plus six
  months.
- Recovery MUST NOT rest on classical proof of possession. The deadline binds whether or not the owner acted.
  Post-deadline recovery evidence must be unrelated to the broken scheme.

### 10.2 Gates
**Gate G1 (Fork 1 activation):** All of the following must be true:
- R0 is shipped on the legacy line.
- The fc track is upstream-first and the pin is published.
- Legacy wire bytes are byte-identical for every gated structure, including when the in-memory object holds PQ data.
- The activation-window test passes (block at hardfork_time but parameter unset -> legacy bytes).
- A PQ-only account transfers with zero classical signatures.
- A classically signed block from a PQ-registered witness is rejected.
- The state anchor is computed by two independent serializers and agrees.
- The canary is reproduced in three languages.
- The governance invariants reject every forbidden change.
- Recorded-id replay is green on a real block log.
- The full suite is green, not only the targeted tests.
- The two-human review gate is enforced (no cryptographic or consensus commit authored by an agent may merge
  without review by two named humans; reviewers recorded in the commit trailer).
- Every citation is reconciled.
- Every client can execute a committee parameter change end to end.
- Every existing Gate G1 condition from the base specification still holds (core RC replay-validated, JS 3.x + Python
  0.8 released with 30 days testnet use, 80% of witnesses committed, two explorers rendering PQ txs, exchange
  conformance passing, rollback rehearsed).

If any condition fails, Fork 1 slips. Hardening work never delays the exit from secp256k1, but the exit never ships
on an unverified wire format.

**Gate G2 (Legacy sunset):** Counts only `pq-only` and `and-hybrid` authorities by value. `mixed` counts as
unmigrated. Requires 90% of active-account value migrated. Legacy-only transactions rejected at sunset T. PQ-signed
checkpoints bound new-node sync. libsecp256k1 removable from new-node binaries by 2032-2035.

### 10.3 Governance invariants (consensus-enforced, from A3 Section 4.10)
The following are consensus-enforced invariants that chain parameters and BSIP votes cannot lower:
1. `disabled_pq_schemes` MUST NOT disable the last remaining approved PQ family for value-bearing authorities. A
   parameter change that would do so is rejected at evaluation.
2. After sunset T, no parameter change or vote may re-enable an authority satisfiable by ECDSA alone.
3. For accounts under a protected profile, no parameter change may bypass the owner-change delay or the recovery
   contest window.
4. Disabling a scheme MUST NOT strand funds. A disabled scheme remains verifiable for a governance-published
   migration window, and accounts holding it get a forced-migration path rather than a freeze.
5. An invariant test suite attempts each forbidden change and asserts rejection under a unanimous witness vote.


## Page 13

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
11. Risk Register and Crypto-Agility

### 11.1 Risk register additions (from A3 Section 12, extending base Section 11)

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Format-dependent value captured under the wrong format | High if unguarded | Severe, chain split | Format-tagged caches, explicit thread boundaries, recorded-id replay, activation-window test. |
| Historical block or transaction cannot be read | High with in-place type conversion | Severe, unjoinable chain | Gated fields appended last, legacy byte-identity tests, real block-log replay. |
| PQ verification bypassed because only the classical leg is checked | High in the current build | Severe, false security | PQ-only authority test, hybrid both-leg test, negative tests. |
| Algorithm downgrade by length match | Medium | High | Per-surface pinned algorithm table, exact lengths, reject wrong family. |
| API arity break | High if defaults are used | High, exchange outage | New method names, arity diff test, governance path end to end. |
| Build-date divergence | Medium | High, chain split | On-chain activation state, format fingerprint, explicit diagnostic. |
| Governance tooling cannot pass a parameter change | Medium | High, activation blocked | Fee-schedule serialization and proposal correctness in both clients. |
| Address authority left spendable | Medium | High, false migration | Inventory, current-state refusal, separate migration command, co-signer warning. |
| Unbounded allocation on PQ decode | Medium | High, remote DoS | Exact size before allocation, canonical varints, fuzz corpus. |
| Single-seed compromise loses both families | Medium | High | Independent-entropy path, documented residual risk, hardware-backed option. |
| JS side channel | Medium | Medium | Verification-only policy for pure JS, WASM or native signing for high value, independent audit. |
| HSM and hardware-wallet PQ gap | Certain near term | Medium | Custodian guidance, honest documentation, vendor tracking. |

### 11.2 Agility rules (from A3 Section 4.10, extending base Section 11)
Agility is bounded by consensus-enforced invariants (R14):
- Algorithm choices externalized to chain config via `disabled_pq_schemes` bitmask.
- Variant registry reserves tags for HQC (KEM) and FN-DSA (signatures).
- Every protocol negotiation has downgrade protection (transcript-signed handshake).
- `pq_emergency_sunset` is a one-way latch; once set, no parameter change may clear it.
- New schemes require a BSIP, a formal model cross-check, and a Gate G1 equivalent for that scheme.
- No hard-coded key/signature sizes; all sizes derived from the variant tag tables in Appendix F.3.

### 11.3 Original risk register items (from base specification, retained)
[All items from Revision 1.0 Section 11 are retained and extended by the table above]


## Page 14

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
12. Prohibitions (Do Not Do)
The following positions are explicitly rejected. Do not implement them. Do not argue for them in a branch. If a task
or a habit disagrees with this list, this list wins.

| Position | Source | Rejected because |
|---|---|---|
| ML-DSA-65 and ML-KEM-768 as the target | PR #2869 as built | Non-CNSA. The PR's cost figures are a lower bound, not this program's budget. |
| Mandatory dual-family ML-DSA and SLH-DSA for every value-bearing authority | pi314x | 7.8 kB to 29.8 kB hash-based signatures per authority destroys block-space economics at 2 MB blocks. Retained as an opt-in tier. |
| SLH-DSA in the default consensus path | pi314x | Non-CNSA. Opt-in escape hatch only. |
| Embedded public keys in every signature | PR #2869 as built | Pays for the key twice and costs about 35% of throughput. Full-key mode uses a key reference. Full embedding only in commitment mode. |
| A version field on `signed_transaction`, `signed_block`, or any genesis-era structure | Base spec S-3 | It changes the encoding of structures that have existed since genesis. The PR already paid for this with an unjoinable chain. Gated zero-byte fields replace it. |
| Single-direction ML-KEM in the P2P handshake | Base spec 7.1 | ML-KEM is not commutative. The two peers derive different keys. |
| Recovery by classical proof of possession | Base spec BSIP-144 | After the break, possession of the classical key identifies everyone. The PR's own migration document refutes it. |
| P2P off by default with no negotiation | PR #2869 as built | It isolates the node. The 5000-5099 negotiation range and transcript-signed downgrade protection are retained. |
| "Hashing needs no action" for RIPEMD-160 HTLC hashes | PR #2869 surface table | It ignores RIPEMD-160 and hash160 HTLC preimages at about 2^80 under Grover. The base spec's HTLC analysis stands. |
| 33-byte commitments as the default authority representation | pi314x | Reveal races are a new bug class. Full keys remain the default; commitments are opt-in with model-checked invariants. |
| HKDF-SHA-512 as the primary combiner KDF | pi314x | CNSA alignment favors SHA-384. One primary KDF. |
| SP 800-208 excluded outright | pi314x | The state-reuse objection applies to account keys and backup-restorable signers, not HSM-counter release signing. LMS is retained for releases. |
| Recovery commitments mandatory for all new accounts | pi314x | UX and adoption cost. SHOULD for ordinary accounts, MUST for protected, witness and institutional accounts. |
| Personal-fork submodule pins | PR #2869 as built | A core branch may not claim green tests against an unpublished submodule. |
| Tuning test expectations to reach green | PR #2869 review record | Recomputing budgets and pay is domain work. Adjusting numbers until the suite passes masks regressions. |
| Adding a C++ default argument and calling it an API-compatible change | PR #2869 review record | The wallet API applies no default arguments over RPC. Existing callers fail with "too few arguments passed to method". |
| Non-English comments in changed files | PR #2869 review record | The repository is English-only. |
| `public_key_type` becomes a variant | A3 D1 | Adds tag byte to every historical authority, memo, account update. Chain cannot replay from genesis. |
| `signature_type` becomes a variant | A3 D2 | Adds tag byte to every historical signature. Chain cannot replay from genesis. |
| PQ fields serialize in legacy format | A3 0.1 invariant 4 | `pq_gated<T>` emits zero bytes in legacy. Never make a PQ field emit in legacy. |
| Insert a PQ field mid-structure | A3 0.1 invariant 2 | Gated fields append last. Never insert between existing reflected fields. |
| Reuse or reorder an operation tag | A3 0.1 invariant 3 | New ops at tags 78, 79 only. Never move tags 0-77. |
| Implement ML-DSA-65 or ML-KEM-768 | Global constraints | Tags reserved, reject with `unsupported_pq_algorithm`. Do not add backend, do not use in test fixture. |
| Claim green against unpublished submodule | Evidence invariant | Evidence invariant. No green claim against an unpublished submodule pin. |
| Skip a failing test | Stop rules | A skipped test is a failed test. Never skip, comment out, or `#if 0` a failing test. |


## Page 15

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
13. Library Contracts for the UI Rebuild
The future bitshares-ui will be rebuilt from scratch against these contracts. Any UI that consumes the JS or Python
SDKs must implement the following surfaces exactly.

### 13.1 Required SDK surfaces (from A3 Section 4.14, extending base Section 13)
- **No published RPC or wallet method changes arity.** A trailing C++ default does nothing over RPC.
- **New capability uses new names**, following `create_witness_pq` and `update_witness_pq`.
- **PQ-aware discovery methods exist:** `get_required_signatures_pq`, `get_potential_signatures_pq`, and
  `verify_account_authority` accepting PQ keys.
- **`get_required_fees` and every size-priced operation compute fees under the chain's format** on the API thread.
- **`broadcast_transaction_with_callback` registers under the id the chain will compute.**
- **The client libraries expose:**
  - `getAnchorStatus()` — returns anchor state, history root, and sync source.
  - `getProtectionStatus()` — returns authority class (`classical-only`|`mixed`|`pq-only`|`and-hybrid`), deadline, and
    whether the account is protected.
  - `getSchemeStatus()` — returns enabled PQ schemes, disabled schemes, and the emergency sunset flag.
- **The client libraries serialize fee schedules and `proposal_create` correctly**, and can build, sign, submit,
  approve and execute a committee parameter change end to end.
- **The wallet weight accumulator uses a 64-bit sum.** A sum above 65535 must not wrap.
- **Importing an account's own PQ memo key reports it as the account's own**, matching classical `import_key`
  behavior.
- **Brainkey PQ derivation** per Section 3.3 normative pseudocode, with cross-repo golden vectors.
- **Wallet file format v2:** AES-256-GCM, Argon2id KDF with tiered parameters, versioned header, legacy import.
- **PQ1 interim memo format:** magic prefix `PQ1`, versioned payload, registry discovery, fail-closed decoding.
- **Hybrid memo encode/decode** per S-5, with HKDF-SHA-384 combiner and context binding both keys and both
  ciphertexts.
- **Signing-path policy:** pure-JS `@noble/post-quantum` limited to verification and low-value hot wallets; high-value
  browser signing uses WASM liboqs or native companion.
- **Dual-verifier status surfaced:** disagreement count exposed to UI for health display.

### 13.2 BSIP package (from A3 Section 11)

| BSIP | Title | Change from base |
|---|---|---|
| 137 | Variant public key and signature types | Rewrite for gated fields: legacy `public_key_type` unchanged; `pq_public_key_type`, `pq_signature_type`, `authority.pq_key_auths`, `signed_transaction.pq_signatures`. |
| 138 | PQ key derivation from brainkeys | Add tiered Argon2id, 80-bit entropy, account-bound salt, independent-entropy path, and the single-seed risk statement. |
| 139 | PQ memo format | Add fail-closed rule, sender-read asymmetry, activation-aware path, bidirectional P2P combiner, and the HKDF-SHA-384 decision record. |
| 140 | No-fork PQ key registry | Unchanged from the base specification. |
| 141 | Confidential operations deprecation | Unchanged from the base specification. |
| 142 | Fee schedule, size limits, signature-byte budget | Add exact-length checks, count caps, dedicated PQ signature budget, and measured performance table. |
| 143 | HTLC hash set and `balance_claim` sunset | Unchanged. The RIPEMD-160 analysis stands. |
| 144 | Legacy sunset, freeze and recovery | Redefine the Gate G2 metric; add the migration ladder; remove classical proof of possession from recovery; add the witness deadline. |
| 145 | Canonical state hash and post-quantum history anchor | New. |
| 146 | Dual-implementation consensus verification and disagreement telemetry | New. |
| 147 | Canonical PQ encoding rules and hybrid no-downgrade rule | New. |
| 148 | Governance-bounded crypto-agility and consensus invariants | New. |
| 149 | ECDSA canary and emergency sunset path | New. |
| 150 | Protected account profile: delays, recovery, contest, guardians, vaults, light profile | New. |
| 151 | Hash-family separation and new-era identifier floor | New. |
| 152 | Commitment-mode reveal window | New. |
| 153 | API compatibility and PQ-aware discovery | New. |

Numbers are placeholders. The content mapping carries if the real numbers differ at submission.


## Page 16

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix A. Acceptance Test Index
Each gate is evidence-based. A gate is not satisfied by a code review alone. Every gate below has an explicit test
body you can copy into the named test file and run. The test name, file, and expected output are binding.

| ID | Gate | Test to run (copy exactly) |
|---|---|---|
| AX-R0 | ECDH constant-time with identical output | **File:** `libraries/fc/tests/crypto/ecdh_ct_test.cpp`<br>`BOOST_AUTO_TEST_CASE( ecdh_ct_matches_legacy ) { fc::ecc::private_key a, b; a.generate(); b.generate(); auto secret1 = a.get_shared_secret(b.get_public_key()); fc::ecc::private_key c, d; c.generate(); d.generate(); auto secret2 = c.get_shared_secret(d.get_public_key()); for (int i=0;i<8;i++) { auto sk = fc::ecc::private_key::regenerate(fc::sha512::hash(ecdh_ct_vectors[i][0])); auto pk = fc::ecc::public_key(ecdh_ct_vectors[i][1]); auto got = sk.get_shared_secret(pk); BOOST_CHECK_EQUAL(got.str(), ecdh_ct_vectors[i][2]); } }`<br>`BOOST_AUTO_TEST_CASE( ecdh_timing_constant ) { /* run dudect/ctgrind, assert no timing leak */ }` |
| AX-R1 | Submodule pin reachable from upstream | **File:** `tooling/check_submodule_pins.py`<br>`python3 tooling/check_submodule_pins.py --check`<br>Expected: exit 0, prints "All submodule pins reachable from upstream". |
| AX-R2 | Canonical parsing, fuzz clean, re-serialization identity | **File:** `libraries/fc/tests/crypto/pq_codec_test.cpp`<br>`BOOST_AUTO_TEST_CASE( pq_codec_round_trips_every_type ) { /* one case per type: pack, unpack, compare bytes and length */ }`<br>`BOOST_AUTO_TEST_CASE( pq_codec_reencoding_is_identity ) { /* for every accepted encoding in the corpus: unpack, repack, compare bytes */ }`<br>`BOOST_AUTO_TEST_CASE( pq_codec_fuzz_clean ) { /* libFuzzer: 1M iterations, ASan+UBSan, no crash, no alloc > 1 MiB */ }` |
| AX-R3 | Legacy bytes unchanged with PQ data present | **File:** `tests/tests/wire_compat_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( authority_legacy_bytes_unchanged_with_pq_keys_present ) { graphene::protocol::authority a, b; a.weight_threshold = b.weight_threshold = 1; a.key_auths[legacy_key()] = 1; b.key_auths[legacy_key()] = 1; b.pq_key_auths.value[ml_dsa_key()] = 1; fc::raw::scoped_pq_format f( fc::raw::pq_format::legacy ); BOOST_CHECK_EQUAL( fc::raw::pack( a ), fc::raw::pack( b ) ); }`<br>Run: `./tests/chain_test --run_test=*legacy_bytes_unchanged* --run_test=operation_tags_are_append_only` |
| AX-R4 | Block id matches producer; format capture audit | **File:** `tests/tests/format_serving_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( pre_activation_block_serves_legacy_bytes ) { /* build 20-block chain before activation; record block 10 hex from producer; force serving thread to current; fetch block 10; compare bytes */ }`<br>Run: `./tests/chain_test --run_test=pre_activation_block_serves_legacy_bytes` |
| AX-R5 | Activation window serves legacy before latch | **File:** `tests/tests/activation_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( activation_window_block_serves_legacy_before_latch ) { /* block at hardfork_time but parameter unset -> legacy bytes */ }` |
| AX-R6 | Latch cannot be cleared; format fingerprint | **File:** `tests/tests/activation_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( committee_cannot_clear_the_latch ) { /* set pq_serialization_active=true; propose false; assert pq_serialization_latch error */ }`<br>`BOOST_AUTO_TEST_CASE( mismatched_fingerprint_is_explicit ) { /* two nodes, different format_fingerprint, pq_required=true -> pq_format_mismatch */ }` |
| AX-R7 | Dual verifier agreement and fault detection | **File:** `libraries/fc/tests/crypto/pq_dual_verifier_test.cpp`<br>`BOOST_AUTO_TEST_CASE( both_backends_agree_on_kat ) { /* run ACVP vectors through both */ }`<br>`BOOST_AUTO_TEST_CASE( injected_fault_is_detected ) { /* flip one bit in secondary path via detail::inject_fault(fault_kind::secondary_mldsa); assert agree()==false; counter increments */ }`<br>`BOOST_AUTO_TEST_CASE( consensus_build_requires_two_backends ) { /* assert dual_verification_available() under FC_PQ_REQUIRE_DUAL_VERIFIER */ }` |
| AX-R8 | PQ-only transfers; hybrid rejection; cheap rejection | **File:** `tests/tests/pq_authority_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( pq_only_account_transfers_with_zero_classical_signatures ) { /* PQ-only active authority; sign with PQ key only; assert accepted */ }`<br>`BOOST_AUTO_TEST_CASE( hybrid_with_wrong_pq_leg_is_rejected ) { /* flip PQ leg byte; assert rejected */ }`<br>`BOOST_AUTO_TEST_CASE( over_length_rejected_before_verify ) { /* counting backend; 10000 sigs; assert zero verification calls */ }` |
| AX-R9 | PQ witness signing; migration metric | **File:** `tests/tests/pq_witness_tests.cpp` and `tests/tests/pq_migration_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( classically_signed_block_from_pq_witness_is_rejected ) { /* witness has PQ key; sign classically; assert rejected */ }`<br>`BOOST_AUTO_TEST_CASE( all_mixed_chain_reports_zero_migrated ) { /* every account is mixed; get_pq_migration_stats(); assert pq_only_value + and_hybrid_value == 0 */ }` |
| AX-R10 | State hash and anchor | **File:** `tests/tests/state_hash_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( two_serializers_agree_on_mainnet_snapshot ) { /* C++ hash == tooling/state_hash_reference.py hash over exported snapshot */ }`<br>`BOOST_AUTO_TEST_CASE( snapshot_plus_anchor_reaches_full_replay_head ) { /* sync from snapshot+anchor; compare head to full replay */ }` |
| AX-R11 | PQ memo fail-closed; P2P bidirectional; legacy peer | **File:** `tests/tests/pq_memo_tests.cpp` and `tests/tests/p2p_pq_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( encryption_failure_never_falls_back_to_classical ) { /* encrypt to recipient with no PQ key; assert error, not classical */ }`<br>`BOOST_AUTO_TEST_CASE( both_peers_derive_the_same_key ) { /* initiator and responder assert identical key bytes */ }`<br>`BOOST_AUTO_TEST_CASE( legacy_peer_stays_connected_when_pq_not_required ) { /* pq_required=false; legacy hello; assert connected */ }` |
| AX-R12 | Address authority refusal and migration | **File:** `tests/tests/pq_address_auth_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( account_with_address_authority_is_refused ) { /* migrate with migrate_address_auths=false; assert pq_migration_address_auths_present */ }`<br>`BOOST_AUTO_TEST_CASE( address_migration_preserves_weight_and_threshold ) { /* migrate with true; assert weights and threshold identical; old address key still required */ }` |
| AX-R13 | API arity preserved; fee quoted = fee charged | **File:** `tests/tests/api_arity_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( quoted_fee_matches_the_fee_the_chain_charges ) { /* quote fee for PQ op; broadcast; assert chain accepts same amount */ }`<br>`BOOST_AUTO_TEST_CASE( weight_sum_above_65535_does_not_wrap ) { /* authority with weight sum > 65535; assert correct */ }` |
| AX-R14 | Governance invariants enforced | **File:** `tests/tests/governance_invariant_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( last_approved_pq_family_cannot_be_disabled ) { /* unanimous vote to disable last PQ family; assert rejected */ }`<br>`BOOST_AUTO_TEST_CASE( ecdsa_only_authority_cannot_be_reenabled_after_sunset ) { /* after sunset, vote to allow ECDSA-only; assert rejected */ }` |
| AX-R15 | Migration ladder steps | **File:** `tests/tests/pq_migration_tests.cpp` (expanded in Phase 5) |
| AX-R16 | Protected profile properties | **File:** `tests/tests/protected_profile_tests.cpp` (expanded in Phase 5) |
| AX-R17 | Canary reproduced from seed | **File:** `tooling/tests/test_pq_canary.py`<br>`test_pq_canary.py::test_canary_reproduced_from_seed { /* python3 -c "from tooling.pq_canary import verify_canary; assert verify_canary()" */ }` |
| AX-R18 | Formal model cross-check | **File:** `formal/pq_authority/run.sh`<br>`./formal/pq_authority/run.sh`<br>Expected: exit 0, prints "Python and TLC state counts match for all configs". |
| AX-R19 | Nightly assurance green for 7 days | **File:** `.github/workflows/nightly-pq.yml` — check workflow history. |
| AX-R20 | Citation ledger complete; IR 8547 resolved | **File:** `tooling/check_citations.py`<br>`python3 tooling/check_citations.py --check docs/`<br>Expected: exit 0. |
| AX-R21 | Argon2id tiers and entropy floor cross-language | **File:** `libraries/fc/tests/crypto/argon2id_tier_test.cpp` and `tooling/gen_kdf_vectors.py`<br>`BOOST_AUTO_TEST_CASE( light_and_high_tiers_produce_different_seeds ) { /* same password, different account -> different seeds */ }`<br>`BOOST_AUTO_TEST_CASE( weak_password_is_rejected_for_high_tier ) { /* entropy < 80 bits; assert rejection */ }` |
| AX-R22 | Hash family separation | **File:** `tests/tests/hash_family_tests.cpp` and `tooling/audit_consensus_hashes.py`<br>`BOOST_AUTO_TEST_CASE( recovery_commitment_uses_two_families ) { /* change SHA-2; change SHA-3; both change commitment */ }` |
| AX-R23 | Recorded mainnet replay | **File:** `tooling/replay_mainnet_log.py`<br>`python3 tooling/replay_mainnet_log.py --log <path> --expect-head <id>`<br>Expected: exit 0, prints head id match. |
| AX-RJ | JS client fidelity | **File:** `repos/bitshares-js/test/pq/*.js`<br>`npm test -- --grep pq`<br>Expected: all PQ tests pass; fee schedule, governance, envelope, weight, status all byte-identical to corpus. |
| AX-RP | Python client fidelity | **File:** `repos/python-bitshares/tests/test_pq_fidelity.py`<br>`python3 -m pytest tests/test_pq_fidelity.py -q`<br>Expected: all pass; same five surfaces as AX-RJ. |
| AX-RD | BSIP package complete | **File:** `tooling/check_bsip_package.py`<br>`python3 tooling/check_bsip_package.py --check`<br>Expected: exit 0 for BSIPs 137-153. |


## Page 17

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix B. Branch and Merge Order

### B.1 Pre-fork and independent (run in parallel from week 1)
1. R0 ships alone on the legacy line as a point release.
2. R19, R20 and R18 start in week one in parallel.

### B.2 Foundation (in order)
1. R1, upstream-first fc.
2. R2, canonical parse.
3. R3, gated wire.
4. R4, format invariants.
5. R5, serve fidelity.
6. R6, activation.

### B.3 Consensus verification (in order)
1. R7, dual verifier.
2. R8, PQ verification.
3. R9, authority classes.
4. R12, address authorities.
5. R13, API compatibility.
6. R11, memos and P2P.
7. R10, state anchor.
8. R14, governance invariants.
9. R17, canary.
10. R22, hash families.
11. R23, replay doctrine.

### B.4 Fork 1 gate
R0, R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R17, R18, R19, R20, R21, R22, R23, RJ, RP,
plus every existing Gate G1 condition from the base specification.

### B.5 Fork 2
R15 and R16, gated on R18 and their own votes.

### B.6 Fork 3
Sunset enforcement, `balance_claim` disable, weak-hash HTLC rejection, confidential-operation disable, each on its
own vote.

### B.7 Client branches
Stack on the existing JS and Python branches and consume shared fixtures through `x/interop-matrix`. No client
branch waits on a foreign merge.


## Page 18

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix C. BSIP Cross-Reference

| BSIP | Section in this spec | Gate |
|---|---|---|
| 137 | 3.2 (S-1, S-2), 9.2 (R3, R8) | AX-R3, AX-R8 |
| 138 | 3.3, 7.2, 13.1 | AX-R21 |
| 139 | 5.2 (S-5), 5.3, 7.1, 13.1 | AX-R11 |
| 140 | 5.3, 9.2 (R11) | AX-R11 |
| 141 | 6.1, 6.2, 9.2 (Fork 3) | Fork 3 vote |
| 142 | 4.2, 9.2 (R8, R13) | AX-R8, AX-R13 |
| 143 | 6.3, 9.2 (Fork 3) | Fork 3 vote |
| 144 | 10.1, 10.2 (Gate G2), 9.2 (R15) | AX-R15 |
| 145 | 4.6, 9.2 (R10) | AX-R10 |
| 146 | 8.3, 9.2 (R7) | AX-R7 |
| 147 | 3.2, 3.4, 4.7, 9.2 (R3) | AX-R3 |
| 148 | 10.3, 11.2, 9.2 (R14) | AX-R14 |
| 149 | 4.12, 9.2 (R17) | AX-R17 |
| 150 | 9.2 (R16), 13.1 | AX-R16 |
| 151 | 3.2 (S-4), 4.9, 9.2 (R22) | AX-R22 |
| 152 | 4.3 (commitment mode), 9.2 (R16) | AX-R16 |
| 153 | 4.14, 9.2 (R13), 13.1 | AX-R13, AX-RJ, AX-RP |


## Page 19

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix D. Verified Economics Computations
All figures in Section 4.1 are computed by the companion script `scripts/pqc_economics.py` using the exact
parameter sizes from FIPS 203 and FIPS 204. The script reads no external input and produces the table in
Section 4.1 as its only output. The build agent MUST run this script to verify the numbers before claiming
Section 4.1 is correct. Any deviation between the script output and the table is a defect.

Appendix E. References
[1] CNSA 2.0, CNSSP-15, FAQ v2.2, October 2026.
[2] NIST IR 8547, "Transition to Post-Quantum Cryptography Standards", October 27, 2026.
[3] NSA Advisory PP-26-4956, "Commercial National Security Algorithm Suite 2.0 and Quantum-Resistant Cryptography", December 2026.
[4] FIPS 203, "Module-Lattice-Based Key-Encapsulation Mechanism Standard", August 2024.
[5] FIPS 204, "Module-Lattice-Based Digital Signature Standard", August 2024.
[6] FIPS 205, "Stateless Hash-Based Digital Signature Standard", August 2024.
[7] SP 800-208, "Recommendation for Stateful Hash-Based Signature Schemes", 2025.
[8] SP 800-227, "Recommendation for Key-Encapsulation Mechanism Schemes", September 2025.
[9] SP 800-56C, "Recommendation for Key-Derivation Methods in Key-Establishment Schemes", Revision 2, 2025.
[10] RFC 10024, "Hybrid Key Exchange in TLS 1.3", August 2026.
[11] FIPS 140-3 CMVP, "AWS-LC FIPS 3.1 Validation with ML-KEM", December 2026 status.
[12] BitShares-PQC-Build-Specification.md, Revision 1.0, December 2026 (base specification).
[13] BTS-PQ-1-A3-Repair-Specification.md, Revision 1.2, December 2026 (consolidated repair specification).
[14] Comparison Spec vs Pi314.md (A1, pi314x repository adoption).
[15] Comparison Spec vs Core Pull 2869.md (A2, bitshares-core PR #2869 adoption).
[16] docs/superpowers/plans/2026-12-08-pqc-repair-adoption-plan.md (implementation plan).
[17] tooling/AUDIT_PLAN.md (master audit coordination).


## Page 20

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix F. Canonical Names, Sizes, Tags and Strings
This appendix is normative. It is the single place a name or value is defined. Copy values from here into code,
tests and documents. Do not retype them from memory.

### F.1 Type names

| Name | Meaning | Wire size | Never |
|---|---|---|---|
| `graphene::protocol::public_key_type` | Legacy secp256k1 key | 33 bytes | Holds a PQ key, or becomes a variant |
| `graphene::protocol::pq_public_key_type` | New PQ key, tag plus exact bytes | 1 + key size | Appears in `key_auths` |
| `graphene::protocol::signature_type` | Legacy compact secp256k1 signature | 65 bytes | Becomes a variant |
| `graphene::protocol::pq_signature_type` | Envelope: tag, key reference, signature | 1 + 32 + signature size | Embeds a public key |
| `fc::raw::pq_gated<T>` | Format-gated field | 0 in legacy, normal in current | Gates a field that already exists in a genesis-era struct |
| `fc::raw::pq_format` | `legacy` or `current` | Not serialized | Stored in an object or a block |
| `authority::key_auths` | Legacy keys and weights | Unchanged | Receives a PQ key |
| `authority::pq_key_auths` | PQ keys and weights | 0 in legacy, map in current | Read by the legacy verifier |
| `signed_transaction::signatures` | Legacy signatures | Unchanged | Receives a PQ signature |
| `signed_transaction::pq_signatures` | PQ envelopes | 0 in legacy, vector in current | Merged into `signatures` |
| `signed_block_header::witness_signature` | Legacy block signature | 65 bytes | Replaced by the PQ signature |
| `signed_block_header::witness_pq_signature` | PQ block signature | 0 in legacy, envelope in current | Written when the witness has no PQ key |

### F.2 Sizes

| Object | Bytes |
|---|---|
| secp256k1 public key | 33 |
| secp256k1 compact signature | 65 |
| ML-DSA-87 public key | 2592 |
| ML-DSA-87 signature | 4627 |
| ML-KEM-1024 encapsulation key | 1568 |
| ML-KEM-1024 ciphertext | 1568 |
| ML-KEM-1024 shared secret | 32 |
| SLH-DSA public key | 32 for 128s, 64 for 256s |
| SLH-DSA signature | 7856 for 128s, 29792 for 256s |
| Hybrid signature | 4692, layout `[65][4627]` |
| PQ key id | 32 |
| PQ signature envelope overhead | 33 |

### F.3 Tags

`pq_public_key_type`:

| Tag | Algorithm | Exact data size | Status |
|---|---|---|---|
| 0 | ML-DSA-87 | 2592 | Implemented |
| 1 | ML-DSA-65 | 1952 | Reserved, not implemented, reject with `unsupported_pq_algorithm` |
| 2 | SLH-DSA | 32 or 64 | Implemented as an agility escape hatch |
| 3 | SHA-256 key commitment | 32 | Implemented for commitment mode |

`pq_signature_type`:

| Tag | Algorithm | Exact signature size | Status |
|---|---|---|---|
| 0 | ML-DSA-87 | 4627 | Implemented |
| 1 | ML-DSA-65 | 3309 | Reserved, not implemented, reject |
| 2 | SLH-DSA | Per parameter set | Implemented as an agility escape hatch |
| 3 | Hybrid | 4692 | Implemented for the transition window |

Operation tags:

| Tag | Operation | Status |
|---|---|---|
| 0 to 77 | Historical table | Frozen. Source of truth is `docs/operation-tags.csv` |
| 78 | `unblind_to_pq_account_operation` | New |
| 79 | `account_migrate_pq_operation` | New |

Do not implement ML-DSA-65 or ML-KEM-768 in this program. The tags are reserved so a later hardfork can add
them without moving anything. The target suite is ML-DSA-87 and ML-KEM-1024.

### F.4 Domain separation strings
Copy these byte for byte. They are ASCII, no trailing null, no whitespace.

| Purpose | Exact string |
|---|---|
| Hybrid signature digest | `BTS-PQ-HYBRID/v1` |
| Block PQ signature digest | `BTS-PQ-BLOCK/v1` |
| P2P key schedule | `BTS-PQ-P2P/v1` |
| Light Argon2id salt prefix | `BTS-PQ-LIGHT/v1/` |
| High Argon2id salt prefix | `BTS-PQ-HIGH/v1/` |
| Memo envelope version byte | `0x01` |
| PQ key base58 prefix | `BTSMLD` |
| KEM key base58 prefix | `BTSKEM` |
| PQ memo v1 pure | `BTS-PQ-memo-v1-pq` |
| PQ memo v1 hybrid | `BTS-PQ-memo-v1-hybrid` |
| SHA-256 commitment prefix | `BTS-PQ-COMMIT/v1/sha2:` |
| SHA-384 commitment prefix | `BTS-PQ-COMMIT/v1/sha3:` |

### F.5 File ownership

| Type or behavior | Header | Implementation |
|---|---|---|
| Format enum, thread-local, `pq_gated` | `libraries/fc/include/fc/io/pq_format.hpp` | `libraries/fc/src/io/pq_format.cpp` |
| Exact-size PQ codecs | `libraries/fc/include/fc/io/pq_codec.hpp` | Header-only |
| `pq_public_key_type` | `libraries/protocol/include/graphene/protocol/pq_key.hpp` | `libraries/protocol/pq_key.cpp` |
| `pq_signature_type` | `libraries/protocol/include/graphene/protocol/pq_signature.hpp` | `libraries/protocol/pq_signature.cpp` |
| Signature store and digest binding | `libraries/protocol/include/graphene/protocol/pq_authorization.hpp` | `libraries/protocol/pq_authorization.cpp` |
| Authority classification | `libraries/chain/include/graphene/chain/pq_migration.hpp` | `libraries/chain/pq_migration.cpp` |
| Dual verifier | `libraries/fc/include/fc/crypto/pq_verifier.hpp` | `libraries/fc/src/crypto/pq_verifier.cpp` |

### F.6 Error codes

| Code | Raised when |
|---|---|
| `unsupported_pq_algorithm` | A reserved tag, or a tag with no compiled backend |
| `pq_signature_size_mismatch` | Declared tag and byte length disagree |
| `pq_signature_count_exceeded` | More envelopes than the authority membership cap |
| `pq_signature_budget_exceeded` | Envelope bytes exceed the chain parameter |
| `pq_duplicate_key_reference` | Two envelopes name the same key id |
| `pq_migration_address_auths_present` | Migration would drop a live address authority |
| `pq_serialization_latch` | A committee update tries to clear a latched format |
| `pq_format_mismatch` | Peer format fingerprint differs while `pq_required` is set |
| `pq_required_but_peer_is_legacy` | `pq_required` is set and the peer cannot negotiate v2 |
| `database_requires_replay` | Database schema is older than version 2 |

### F.7 Worked byte layout
An authority is the clearest case. Field order is threshold, `key_auths`, `address_auths`, then the gated
`pq_key_auths`.

Legacy authority, one secp256k1 key at weight 1, encoded in legacy format:
```
01 00 00 00              weight_threshold = 1 (uint32 LE)
01                      key_auths count = 1
<33 bytes>              the secp256k1 key
01                      its weight
00                      address_auths count = 0
                        (pq_key_auths emits nothing)
```

The same authority encoded in current format, with no PQ keys:
```
01 00 00 00 01 <33 bytes> 01 00   the legacy bytes above
00                       pq_key_auths count = 0
```

The same authority in current format, with one ML-DSA-87 key at weight 1:
```
01 00 00 00 01 <33 bytes> 01 00   the legacy bytes above
01                       pq_key_auths count = 1
00                       pq algorithm tag 0, ML-DSA-87
<2592 bytes>             the ML-DSA-87 public key
01                       its weight
```

Three consequences follow, and every test checks one of them:
1. Under legacy, the PQ bytes are absent, not zero-length. `pack_size` is the legacy size.
2. Under current, the PQ bytes are appended after `address_auths`. No earlier byte moves.
3. A legacy reader given a current-format authority reads only the legacy prefix and leaves the PQ bytes in the
   stream. That is why a format mismatch must be refused at the peer level, not guessed from the bytes.

A `static_variant` would instead write `tag` plus a varint length before the key. That is the defect D1 and D2
describe, and the reason `pq_public_key_type` is a hand-written type, not a variant.


## Page 21

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix G. Decision Table and Stop Rules
Use this table when the documents leave a choice. When two rows apply, the earlier row wins.

| Situation | Do | Do not |
|---|---|---|
| A legacy byte equality test fails | Check that the new field is last and wrapped in `pq_gated`. Re-run the fixture generator. | Edit the fixture or the expected hex |
| A known-answer vector fails | Stop. Record the vector id, key, message and signature in a FIXME. | Regenerate the vector or relax the assertion |
| The build cannot find `pq_public_key_type` | Finish Task 1.3 and include `pq_key.hpp` from `types.hpp` | Forward-declare it in a random header |
| The build cannot find `fc::raw::pack` for `pq_gated` | Move the `pq_format.hpp` include to the end of `raw.hpp`, after the `fc::raw` braces | Add a `vector<char>` fallback |
| A PQ field must be added to an old struct | Append it last, wrap it in `pq_gated`, add it last in `FC_REFLECT` | Insert it next to a related field |
| A new operation is needed | Append after tag 79 | Insert it near a similar operation |
| A PQ key must go into an authority | Put it in `pq_key_auths` | Put it in `key_auths` |
| A test is failing and time is short | Reduce scope and report the failure | Skip it, comment it out, or add `#if 0` |
| A live testnet is required | Mark the task blocked and record it in `FIXME.md` | Simulate the result and claim a pass |
| The spec and the plan disagree | Follow the spec and file a FIXME against the plan | Follow whichever is easier |
| A cryptographic primitive needs a change | Stop and tag the item `frontier` | Hand-roll the primitive |
| Two tasks define the same name differently | Follow Appendix F and report the conflict | Rename one of them |
| A sanitizer reports a warning | Fix the code | Disable the sanitizer |
| A timing test is noisy on CI | Run it nightly with the `manual` label | Delete the test |

**Stop rules, restated for emphasis:** never invent a cryptographic value, never weaken a check to pass a test,
never move an existing tag, never serialize a PQ field in legacy format, and never claim a pass without pasted
output.

### FIXME template
```
# FIXME: <task id> - <one line>
Command: <command that failed>
Error: <full error text>
Tried: <what you changed>
Spec section: <e.g., 4.2, F.3>
Blocker: <why you cannot proceed without guessing>
```

### Commit message template (use exactly)
```
<type>(<scope>): <one-line summary>

Task: <task id>
Command: <exact command run>
Exit: 0
Cases: <number from test output>
Output (last 3 lines):
<last 3 lines pasted verbatim>
```


## Page 22

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix H. One-Page Cheat Sheet
**Print this page. Keep it visible while coding.**

### The 5 invariants that prevent chain splits

| # | Rule | Test that proves it |
|---|------|---------------------|
| 1 | `public_key_type` = 33 bytes exactly | `legacy_public_key_is_33_bytes` |
| 2 | `signature_type` = 65 bytes exactly | `legacy_signature_is_65_bytes` |
| 3 | New ops at tags 78, 79 only | `operation_tags_are_append_only` |
| 4 | PQ fields = `pq_gated<T>` appended last | `*legacy_bytes_unchanged*` |
| 5 | Two verifiers, disagreement = error | `injected_fault_is_detected` |

### Copy-paste patterns

**Add a gated field to a genesis-era struct:**
```cpp
// In the struct definition, LAST field:
fc::pq_gated<pq_public_key_type> new_pq_signing_key;
// In FC_REFLECT, LAST entry:
FC_REFLECT( witness_create_operation, ..., (new_pq_signing_key) )
```

**Thread-local format scope (use in EVERY test):**
```cpp
fc::raw::scoped_pq_format guard( fc::raw::pq_format::legacy ); // or current
// test code here
// guard destructor restores previous format automatically
```

**Exact-size PQ codec (never FC_REFLECT):**
```cpp
// Header:
struct pq_public_key_type {
    uint8_t tag;
    std::vector<char> data;  // exact size per tag
    // Hand-written pack/unpack/pack_size only
};
```

**Dual verifier call (every PQ verify):**
```cpp
auto result = fc::pq::verify_mldsa87(pubkey, msg, sig);
if (!result.agree()) {
    fc::pq::verifier_disagreement_count(); // increments
    elog("PQ verifier disagreement!");
    return false;
}
```

### File:line map for the 3 most common fixes

| Symptom | File:line | Fix |
|---------|-----------|-----|
| Legacy key grew by 1 byte | `types.hpp:374` | Remove `FC_REFLECT(public_key_type, (_variant))`; restore upstream |
| `pack` not found for `pq_gated` | `raw.hpp:end` | Move `#include <fc/io/pq_format.hpp>` AFTER `} } // fc::raw` |
| Operation tag shifted | `operations.hpp:98-128` | Delete inserted tag 42; append new ops at 78, 79 |

### Error message → fix

| Error | What it means | Fix |
|-------|---------------|-----|
| `reference to 'optional' is ambiguous` | `std::optional` vs `fc::optional` | Qualify as `fc::optional<...>` in wallet.hpp |
| `cannot convert const public_key_type` | Variant type in printer | Finish Task 1.3; do not patch printer |
| `unsupported_pq_algorithm` | Reserved tag (1, ML-DSA-65) hit | Reject; do not implement |
| `pq_signature_size_mismatch` | Tag 0 but not 4627 bytes | Check exact length before verify |
| `pq_format_mismatch` | Peer fingerprint differs | Do not downgrade; close connection |
| `pq_serialization_latch` | Vote tried to clear latch | Reject; latch is one-way |

---
*End of Part I: Base Specification with A3 Content Integrated*


## Page 23

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix I. Reading Rules and Precedence (A3 Section 0)

This document has two audiences. Humans decide policy. An implementation agent writes the code. If you are the implementation agent, read the Quick-Start Card above, then the five binding invariants (Section 0.1), then only the sections the plan names for your current task.

### I.1 Reading rules and precedence

This document merges two amendments into one normative repair specification. It does not replace the base specification. It amends the base specification at the sections listed in Section 8 (Appendix P).

The precedence order is:

| Rank | Source | Role |
|---|---|---|
| 1 | External standards (FIPS 203/204/205, SP 800-208, SP 800-227, SP 800-56C, CNSA 2.0, IR 8547) | Binding. A conflict produces a deviation note in the branch README. |
| 2 | Base specification BTS-PQ-1 Revision 1.0 | Program policy, algorithm selection, economics, governance model. |
| 3 | Amendment A2, derived from bitshares-core PR #2869 and its review record | Later guidance. Qwen 4 wrote it with knowledge of the pi314x repository. It wins over A1 where the two differ. |
| 4 | Amendment A1, derived from pi314x/bitshares-core and pi314x/bitshares-fc | Mechanism source. Adopted where A2 is silent. |
| 5 | This merged document, BTS-PQ-1-A3 | Wins over A1 and A2 only where it records an explicit adjudication in Section 2 or Section 8. |

Three consequences follow from the user's note that Qwen 4 wrote the 2869 analysis while aware of the pi314x document:

1. The 2869 doctrine on wire gating, activation, migration metrics, API compatibility, memo correctness, conformance and replay is the later position. Where A1 and A2 conflict, A2 wins.
2. A1 remains the source for mechanisms A2 does not cover: constant-time legacy ECDH, the canonical state anchor, the ECDSA canary, formal models, governance invariants, KDF tiers, hash-family separation, the protected profile, citation discipline and the security-target statement.
3. Neither amendment saw the current build. Section 3 records defects found in this repository. Where a defect contradicts an amendment assumption, Section 3 wins for the repair plan.

### I.2 Binding invariants (A3 Section 0.1)

These five invariants are quoted in every branch README touched by this program.

1. **Format invariant.** A value that depends on the serialization format MUST be computed under the format that corresponds to the item being handled, at the moment it is handled, and MUST NOT be captured or cached under any other format.
2. **Protection invariant.** A post-quantum key added alongside a still-sufficient classical path is not protection. Only a configuration in which classical material alone cannot satisfy the authority changes the security property.
3. **Exit invariant.** Hardening work MUST NOT delay the exit from secp256k1. If a hardening branch and the consensus signature path compete for the same reviewer or the same fork window, the signature path wins and the hardening branch slips to a later fork.
4. **Evidence invariant.** No branch may claim a green suite against an unpublished submodule, an unmerged fork, or a build that does not reproduce from a clean clone.
5. **Review invariant.** No cryptographic or consensus commit authored by an agent may merge without review by two named humans. The reviewers are recorded in the commit trailer.

### I.3 RFC 2119 (A3 Section 0.2)

The keywords MUST, MUST NOT, REQUIRED, SHOULD, SHOULD NOT, MAY and OPTIONAL are binding as defined in RFC 2119.


## Page 24

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix J. Purpose and Verdict (A3 Section 1)

### J.1 Purpose and verdict

The program keeps the base specification's algorithm selection and governance model. It adopts engineering mechanisms from both reviewed artifacts and rejects their policy errors.

### J.2 Kept from the base specification (A3 Section 1.1)

- ML-DSA-87 for consensus signatures and value-bearing authorities.
- ML-KEM-1024 for memo key establishment and P2P key establishment.
- ML-DSA-65 only as an opt-in non-CNSA cost tier.
- SLH-DSA only as an opt-in agility escape hatch, never as a default authority.
- AES-256-GCM, SHA-384, HKDF-SHA-384, Argon2id.
- Brainkey-compatible PQ key derivation with an independent-entropy option.
- Confidential-operation deprecation with a governed 12-month exit window.
- Gate G1 readiness, not a calendar date.
- LMS plus ML-DSA-87 release signing.
- Client-library revival with named maintenance owners.

### J.3 Adopted from A1 (pi314x repository) (A3 Section 1.2)

- Constant-time legacy ECDH shipped before any fork.
- Canonical encoding uniqueness and rejection of overlong varints.
- Two independent verifiers with disagreement telemetry.
- Canonical state hash and post-quantum history anchor.
- ECDSA canary with an emergency sunset path.
- Hash-family separation and a 256-bit identifier floor for new-era references.
- Consensus-enforced governance invariants that a parameter vote cannot lower.
- Formal models cross-checked by two implementations.
- Tiered Argon2id floors, an 80-bit entropy floor and account-bound salts.
- A published security-target statement and a retraction log.
- Human review gate and append-only adversarial review log.
- Minimal-first fork ladder and the rule that hardening never delays the exit.

### J.4 Adopted from A2 (PR #2869 doctrine) (A3 Section 1.3)

- Format gating with zero-byte legacy emission, not a version field.
- Gated fields appended last on genesis-era structures, with hand-written packers only where reflection cannot express the layout.
- Append-only operation, object and reflected-field discipline.
- Format-tagged caches and explicit format at every thread boundary.
- Historical block and transaction serving fidelity.
- Two-phase activation with a compile-time floor and a latched committee parameter.
- No double payment of public keys in signature envelopes.
- Exact-length checks and cheap checks before expensive verification.
- Per-surface algorithm pinning.
- Four authority classes and a corrected Gate G2 metric.
- Address-authority inventory and migration.
- API arity preservation and PQ-aware discovery methods.
- Fail-closed PQ memos and bidirectional P2P KEM.
- Signature-generation reproduction, tampered vectors and implicit-rejection tests.
- Recorded-id replay, the activation-window test and full-suite merge gates.
- Status ledger, correction log and diff-scope discipline.

### J.5 Rejected (A3 Section 1.4)

The full reject list is in Appendix S. The headline rejects are:

- ML-DSA-65 and ML-KEM-768 as the target suite.
- Mandatory dual-family ML-DSA plus SLH-DSA for every authority.
- SLH-DSA in the default consensus path.
- Embedded public keys in every signature.
- A version field on genesis-era structures.
- Single-direction ML-KEM in the P2P handshake.
- Recovery by classical proof of possession after the break.
- P2P off by default with no negotiation.
- "Hashing needs no action" for RIPEMD-160 HTLC hashes.
- Personal-fork submodule pins and green claims against unpublished dependencies.


## Page 25

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix K. Adjudications Between A1 and A2 (A3 Section 2)

A2 is the later guidance. This section records every point where the two amendments overlap and the merged position.

| Topic | A1 position | A2 position | Merged position |
|---|---|---|---|
| Wire format | Canonical parsing and uniqueness; does not change S-3's version field | Replaces the version field with `pq_format` and `pq_gated`, zero legacy bytes, and a hand-written packer only where reflection cannot express the layout | A2 wins. No version field. Gated fields first. |
| Activation | Three-fork ladder with a single compile-time gate | Two-phase activation with a compile-time floor and a latched committee parameter | A2 wins for the mechanism. A1's fork split is retained as the release ladder, not as the activation mechanism. |
| Signature envelope | Commitment mode carries a revealed key | Envelope carries `key_ref`; no embedded key in full-key mode; full key only in commitment mode | A2 wins. A1's reveal rules become the commitment-mode appendix. |
| Migration metric | Does not redefine Gate G2 | Counts only `pq-only` and `and-hybrid`; `mixed` counts as unmigrated | A2 wins. |
| P2P | Hybrid KEM but does not specify directionality | Bidirectional KEM, canonically ordered by public key | A2 wins. A1's canary and downgrade language is retained. |
| KDF | 64 MiB light, 256 MiB high value, 80-bit entropy, account-bound salt | Silent on KDF tiers; adds independent-entropy path and single-seed risk statement | A1 wins on tiers. A2 wins on the independent-entropy requirement. Both apply. |
| Hash family | Family separation, dual-family recovery commitments, 256-bit identifier floor | Silent | A1 applies. |
| State anchor | Normative `state_hash`, exclusions, snapshot point, history root | Silent, but requires recorded-id replay | Both apply. The anchor is a Fork 1 condition. Replay is the evidence gate. |
| Canary | Published-seed ECDSA canary and emergency sunset | Silent | A1 applies. |
| Formal models | Python BFS plus TLA+/TLC cross-check | Silent | A1 applies. A2's migration and reveal races are added to the model scope. |
| Governance invariants | Consensus-enforced floors on agility | Silent | A1 applies. |
| Protected profile | Opt-in Fork 2 profile | Different migration ladder and witness deadline | Both apply. A1's profile is optional. A2's ladder is the default path. |
| Client work | J6/P5: canonical parse, no-downgrade, KDF tiers, canary, three new surfaces | J7/P6: fee-schedule serialization, proposal correctness, governance path, envelope, pinning, weight accumulator, memo import | Merge into one client package per repo. All items are required. A2's governance path is the higher priority because it blocks activation by vote. |
| Recovery | Protected-profile recovery key is a commitment; contest freezes | Recovery must not rest on classical proof; deadline binds regardless of adoption | Both apply. A1 supplies the mechanism; A2 supplies the post-break rule. |
| Assurance | Two-human gate, review log, nightly CI, zeroization | Status ledger, correction log, diff-scope audit | Merge. All apply. |

One conflict is not decidable from the documents alone: the IR 8547 citation status. A1 says final, October 27, 2026. The pi314x repository says initial public draft, November 2024. The merged specification does not assert either. Task R20 resolves the citation against a dated primary source and files a deviation note if the claim cannot be substantiated.


## Page 26

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix L. Current Build Baseline and Defects (A3 Section 3)

This section records what the repository actually contains at the start of the repair. The evidence column names the file that establishes the defect. These findings are the reason the repair plan starts with wire integrity, not with new features.

| ID | Defect | Evidence | Severity | Owning package |
|---|---|---|---|---|
| D0 | `unblind_to_pq_account_operation` was inserted at operation tag 42, shifting every later operation tag by one. The fee-parameter variant derives its tags from the operation order, so the shift also corrupts the encoding of historical `fee_schedule` objects in chain state, not only transactions | `libraries/protocol/include/graphene/protocol/operations.hpp` lines 98-99 show tag 42 twice; `libraries/protocol/include/graphene/protocol/fee_schedule.hpp` lines 29-35 derive `fee_parameters` from `operation` | P0 | R3 |
| D1 | `public_key_type` was converted to a reflected `static_variant`, so a legacy key now packs a tag and a varint length instead of 33 bytes | `libraries/protocol/include/graphene/protocol/types.hpp` line 374; `libraries/fc/include/fc/io/raw.hpp` line 882 | P0 | R3 |
| D2 | `signature_type` was converted to `static_variant<compact_signature, hybrid_signature>`, so a legacy 65-byte signature now packs a tag and a length | `libraries/protocol/include/graphene/protocol/types.hpp` line 312 | P0 | R3 |
| D3 | PQ keys cannot be ordered, hashed into an address, or JSON-serialized; `operator<` calls `address()`, which casts to secp256k1. Separately, the tag comment above `public_key_type` claims tag 2 is ML-DSA-65 and tag 4 is the key commitment, but the variant holds four alternatives, so the real indices are 2 = SLH-DSA and 3 = commitment | `libraries/protocol/types.cpp` lines 67-91; `libraries/protocol/address.cpp` line 71; `libraries/protocol/include/graphene/protocol/types.hpp` lines 326-344 | P0 | R8 |
| D4 | PQ signature verification is absent. `get_signature_keys` recovers only secp256k1 keys; the ML-DSA leg of a hybrid signature is never verified; a PQ-only authority cannot authorize a transaction | `libraries/protocol/transaction.cpp` lines 363-400 | P0 | R8 |
| D5 | Witness PQ signing is absent. `signed_block_header::sign` produces only a compact signature; no block validation rule requires the PQ leg | `libraries/protocol/block.cpp` lines 73-87; `libraries/chain/db_block.cpp` lines 426-510 | P0 | R8 |
| D6 | The core has no PQ memo path. `memo_data` carries only legacy `from`, `to`, `nonce`, `message` | `libraries/protocol/include/graphene/protocol/memo.hpp` | P0 | R11 |
| D7 | PQ types are reflected as `vector<char>`, so unpack reads an attacker-controlled length and allocates before any exact-size check | `libraries/fc/include/fc/crypto/pq_types.hpp` line 50; `libraries/fc/include/fc/crypto/mldsa.hpp` line 92 | P0 | R2 |
| D8 | `account_migrate_pq` replaces the authority without refusing or preserving the account's current `address_auths`; the assertion checks the new authority, which is not the account's current state | `libraries/chain/account_evaluator.cpp` lines 442-485 | P0 | R12 |
| D9 | The full test suite does not build. `chain_test` fails on `operation_printer.cpp` public-key conversions and ambiguous `optional` in `wallet.hpp` | Build output, 2026-12-08 | P0 | R0 |
| D10 | Argon2id exists only at 64 MiB and the OpenSSL backend throws at runtime | `libraries/fc/include/fc/crypto/argon2id.hpp`; `libraries/fc/src/crypto/argon2id.cpp` | P1 | R21 |
| D11 | Legacy ECDH uses variable-time `secp256k1_ec_pubkey_tweak_mul` | `libraries/fc/src/crypto/elliptic_secp256k1.cpp` lines 83-91 | P0 pre-fork | R0 |
| D12 | Two P2P defects. The handshake is classical ECDH only, with no ML-KEM encapsulation and no transcript signature. Separately, `hello_message` replaced the upstream `signed_shared_secret` field with a `static_variant` named `signed_signature` and inserted `pq_memo_key` in the middle of the reflected field order, so a legacy node reads the PQ tag byte as its signature or chain id and drops the connection | `libraries/net/stcp_socket.cpp` lines 63-68; `libraries/net/core_messages.cpp` lines 75-84 | P0 | R11 |
| D13 | Missing state anchor, canary, formal model, dual verifier, governance floor, fork ladder, and security-target statement | Repository search, 2026-12-08 | P0/P1 | R7, R10, R14, R17-R20, R22 |

### L.1 Why D1, D2 and D4 are the critical path (A3 Section 3.1)

D1 and D2 make the current binary unable to read a historical block that contains a public key, a signature, a memo, or a witness operation. The first affected byte is the extra static-variant tag. A legacy authority packs a key as 33 bytes. The current code packs a tag byte, a varint length, and then the key. A legacy transaction signature packs 65 bytes. The current code packs a tag byte and a length before the signature. A node built from this tree cannot replay mainnet from genesis.

D4 makes the new path unusable in the other direction. A PQ-only account stores its key in `authority.key_auths`, which is a `flat_map<public_key_type, weight_type>`. Inserting a PQ key calls `operator<`, which calls `address()`, which calls `operator fc::ecc::public_key_data()`, which throws for any non-secp256k1 tag. Even if the key were inserted, `get_signature_keys` never returns a PQ key, so `check_authority` cannot match it.

The repair therefore has two directions. It must restore the legacy wire format exactly, and it must complete the PQ path end to end. Neither direction is optional. A build that only restores legacy bytes is not post-quantum. A build that only completes PQ verification still cannot replay history.


## Page 27

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix M. Target Architecture Detail (A3 Section 4)

### M.1 Wire format gating (A3 Section 4.1)

`fc::raw::pq_format` has two values: `legacy` and `current`. It is a thread-local defaulting to `legacy`. `fc::raw::scoped_pq_format` sets it for a scope and restores the prior value.

`fc::pq_gated<T>`:

- In `legacy`, packs zero bytes and unpacks zero bytes. It leaves the field empty even when the in-memory object holds PQ data.
- In `current`, packs and unpacks `T` normally.
- Exposes `valid()` and an explicit `operator bool`.
- Is always the last field of a reflected structure, unless the structure has a hand-written packer.
- Is never used to gate a field that already exists in a genesis-era structure.

The format is set explicitly at every thread boundary:

- block application,
- P2P receive,
- P2P broadcast,
- witness plugin before `generate_block()` advances head,
- database API thread,
- network broadcast API thread.

Decode never consults chain state. It decides by byte-exact buffer consumption and the recorded id. A block whose bytes consume exactly under one format and not the other is unambiguous. If both formats consume exactly, the recorded id decides. A format mismatch MUST NOT be treated as a corrupt index and MUST NOT truncate the database.

### M.2 New gated fields, not mutated genesis types (A3 Section 4.2)

The following table is normative. It replaces the current in-place conversion of genesis-era types.

| Structure | Existing field, unchanged | New gated field | Notes |
|---|---|---|---|
| `authority` | `key_auths` (`flat_map<public_key_type, weight_type>`) | `pq_key_auths` (`flat_map<pq_public_key_type, weight_type>`) | `address_auths` and `account_auths` unchanged. |
| `account_options` | `memo_key` (`public_key_type`) | `pq_memo_key` (`pq_public_key_type`) | A PQ-only account sets the legacy memo key to null. |
| `memo_data` | `from`, `to`, `nonce`, `message` | `pq_ciphertext` (`vector<char>`) | The PQ payload carries a version, a recipient key id, a sender key id, an ephemeral KEM key and the AEAD output. |
| `signed_transaction` | `signatures` (`vector<fc::ecc::compact_signature>`) | `pq_signatures` (`vector<pq_signature_type>`) | The legacy vector stays exactly 65 bytes per signature. |
| `signed_block_header` | `witness_signature` (`fc::ecc::compact_signature`) | `witness_pq_signature` (`pq_signature_type`) | The legacy block header stays byte-identical. |
| `witness_create_operation` | `block_signing_key` | `new_pq_signing_key` | Gated field, appended last. |
| `witness_update_operation` | `new_signing_key` | `new_pq_signing_key` | Gated field, appended last. |
| `chain_parameters.extensions` | existing extensions | `pq_*` fields | Each field gated and appended. |
| `account_migrate_pq_operation` | new operation at the next free tag | carries `pq_public_key_type` directly | New operation, not genesis-era. Accepted only after activation. |
| `unblind_to_pq_account_operation` | new operation at the next free tag | carries `pq_public_key_type` directly | Move from tag 42 to the end of the operation list before any release. |

The old `public_key_type` remains the 33-byte secp256k1 wrapper. `pq_public_key_type` is a new type with stable tags:

| Tag | Type | Length |
|---|---|---|
| 0 | ML-DSA-87 public key | 2592 |
| 1 | ML-DSA-65 public key | 1952 |
| 2 | SLH-DSA public key | 32 for 128s, 64 for 256s |
| 3 | SHA-256 key commitment | 32 |

The tag values are stable forever. They are not the same namespace as the operation tags or the old `public_key_type` tags. The old tag 0 remains secp256k1 in `public_key_type` and never appears in `pq_public_key_type`.

`pq_public_key_type` provides:

- total order by tag, then by raw bytes,
- base58 with the `BTSMLD` prefix and a SHA-384-truncated checksum,
- JSON string form,
- exact-length validation before allocation,
- a `key_id()` function returning a 32-byte hash of the canonical encoding.

`pq_signature_type` provides:

- tag 0 ML-DSA-87 signature, exact 4627 bytes,
- tag 1 ML-DSA-65 signature, exact 3309 bytes,
- tag 2 SLH-DSA signature, 7856 bytes for 128s and 29792 bytes for 256s, selected by the embedded parameter-set byte,
- tag 3 hybrid signature, exact 4692 bytes, layout `[65-byte compact][4627-byte ML-DSA-87]`,
- no public key embedded,
- exact-length validation at the verifier entrance.

### M.3 Signature envelope (A3 Section 4.3)

A PQ signature envelope carries:

```
{ algorithm_tag, key_ref, signature_bytes }
```

`key_ref` is a varuint index into the authority's `pq_key_auths` list, ordered by key id, or a 32-byte key id. The authority list is canonical and committed to state. The envelope MUST NOT re-embed a key that the authority already holds. Full-key embedding is permitted only in commitment mode.

Validation order at the evaluator boundary:

1. Check the signature count against the authority membership limit.
2. Check the total PQ signature byte budget.
3. Resolve the key reference against the authority.
4. Check the exact length for the declared algorithm.
5. Run the structural checks.
6. Run the expensive cryptographic verification.

An over-length, under-length, wrong-algorithm or duplicate signature is rejected before verification. A transaction with a small body and ten thousand declared signatures is rejected cheaply.

Deduplication is defined on the canonical key identity, not on a struct with unused fields. Any field that participates in identity, ordering or the wire format MUST participate in verification and the canonical text encoding, or it is deleted.

### M.4 Hybrid verification (A3 Section 4.4)

A hybrid signature requires both legs:

- The classical leg is a 65-byte compact secp256k1 signature over the transaction digest.
- The PQ leg is an ML-DSA-87 signature over a domain-separated digest that binds the chain id, the transaction digest, the classical signature bytes and the key id.
- Both legs are verified. A missing, malformed or mismatched leg rejects the signature.
- The PQ public key is resolved from the authority, never recovered from the signature.

A mixed authority where classical keys alone reach threshold is not protection. It is classified as `mixed` and counts as unmigrated for Gate G2.

### M.5 Activation (A3 Section 4.5)

Activation has two phases:

1. A compile-time floor `HARDFORK_BTS_PQ_1_TIME`, guarded by `#ifndef` so a devnet can override it without editing the file.
2. A committee parameter `pq_serialization_active` of type `optional<bool>`, defaulting to unset, settable in genesis `initial_parameters.extensions`.

The parameter latches. Once true, a committee update MUST NOT set it false or clear it. Reverting the format is its own hardfork, not a toggle.

The serialization format decision MUST derive from on-chain state. The hardfork time is recorded in chain state at genesis or activation. A compile-time constant may remain as the floor, but it MUST NOT be the only source of the format decision. Where a compile-time constant remains, the database version and the peer handshake carry a format fingerprint so mismatched binaries fail with an explicit diagnostic instead of `unlinkable_block_exception`.

Devnet documentation records the date a chain was built with alongside its genesis file.

### M.6 State anchor (A3 Section 4.6)

A PQ-signed snapshot without a canonical state definition is a network-split generator. The repair adds a normative companion specification for `state_hash`.

`state_hash` is computed over:

- the exact object set in protocol space `1.x.x` and implementation space `2.x.x`,
- at a defined snapshot point relative to block boundaries and pending operations,
- with an explicit exclusion table.

Minimum exclusions, each with a reason:

- `1.11.x operation_history`,
- `2.7.x transaction_history`,
- `2.9.x account_history`,
- every object whose presence depends on node-local configuration.

`v1_history_root` is computed over pre-fork blocks. Both values are emitted in the first post-quantum-signed block at least ten minutes after fork activation, signed by the witness PQ keys. Hard-coded checkpoints ship in the release and are updated by governance.

Two independent serializers compute `state_hash` in CI and MUST agree byte for byte. A node that syncs from a snapshot plus an anchor MUST reach the same head as a full-replay node.

### M.7 Memo correctness (A3 Section 4.7)

- **Fail closed.** If PQ memo encryption throws, the operation fails. It MUST NOT fall back to a classical memo when the recipient published a PQ memo key.
- **Sender-read asymmetry.** ML-KEM is not commutative. A sent PQ memo cannot be re-read from chain by the sender. The wallet either encapsulates to the sender as well or keeps a local plaintext copy. Plaintext MUST NOT be written on chain.
- **Activation-aware path selection.** A hybrid memo written while the ciphertext field is still stripped on the wire is unreadable forever. The wallet checks activation before choosing the hybrid path.
- **Secret before broadcast.** PQ memo key generation persists the secret to the wallet file before broadcasting the account update, with a backup command.
- **Legacy byte identity.** Legacy memo derivation stays byte-identical for classical recipients.
- **P2P bidirectional KEM.** The handshake combines ECDH with both directions' ML-KEM shared secrets, ordered canonically by public key. A single-direction construction gives the two peers different keys.
- **Mixed mesh.** A PQ-enabled node still peers with a legacy node. The 5000-5099 negotiation range is tested against the failure mode where PQ is enabled with no negotiation.

### M.8 Wallet and KDF (A3 Section 4.8)

| Tier | Argon2id memory | Time cost | Parallelism | Password entropy floor |
|---|---|---|---|---|
| Browser and low value | 64 MiB | 3 | 1 | 12 characters minimum, unchanged |
| High value and protected profile | 256 MiB | 3 | 1 | 80 bits, enforced at wallet creation |

The salt is domain-separated and includes the account identifier, for example `"BTS-PQ-LIGHT/v1/" || account`, so the same password never yields the same seed across accounts. Cross-repo golden vectors cover every tier.

Brainkey derivation remains the default. The program also supports an independent-entropy path. The documentation states the residual risk: one seed compromise loses both families, and the two legs of a hybrid signature are not independent against seed compromise.

Expanded PQ key material is wiped after use. A test asserts the wipe is not optimized away.

### M.9 Hash families and identifiers (A3 Section 4.9)

- HKDF-SHA-384 remains the primary KDF for CNSA alignment. Where the pi314x repository uses HKDF-SHA-512, the deviation is recorded once in BSIP-139.
- Key commitments and the hash-based signature family MUST NOT rest on the same hash family. If SLH-DSA-SHA2 parameters are enabled, key commitments use the SHA-3 family, and vice versa. The pairing is recorded in the CBOM.
- Recovery commitments hash with both families, concatenated and domain-separated, so one hash break does not forge a recovery.
- Identifiers introduced by this program, meaning key ids, memo envelope ids, anchor roots, recovery commitments and scheme tags, are at least 256 bits. Legacy consensus identifiers, meaning block id, transaction id, account id and object id, keep their historical width because changing them breaks replay and every stored reference. The residual 80-bit collision bound on the legacy identifiers is recorded in the security target and in BSIP-151. RIPEMD-160 MUST NOT be the sole reference for a new identifier.
- `fc::sha1`, `sha224` and `ripemd160` are audited and removed from every consensus-facing path. The RIPEMD-160 HTLC preimage analysis stands.

### M.10 Governance invariants (A3 Section 4.10)

The following are consensus-enforced invariants that chain parameters and BSIP votes cannot lower:

1. `disabled_pq_schemes` MUST NOT disable the last remaining approved PQ family for value-bearing authorities. A parameter change that would do so is rejected at evaluation.
2. After sunset T, no parameter change or vote may re-enable an authority satisfiable by ECDSA alone.
3. For accounts under a protected profile, no parameter change may bypass the owner-change delay or the recovery contest window.
4. Disabling a scheme MUST NOT strand funds. A disabled scheme remains verifiable for a governance-published migration window, and accounts holding it get a forced-migration path rather than a freeze.
5. An invariant test suite attempts each forbidden change and asserts rejection under a unanimous witness vote.

### M.11 Fork and migration ladders (A3 Section 4.11)

**Fork 1, minimal consensus transition.** Variant authority and signature verification, PQ block and witness signing, PQ memos, fee and size limits, state anchor, wire gating, activation latch. Nothing else.

**Fork 2, optional protection.** Protected profile, owner-change delay, recovery commitments, vault accounts, light profile. Gated on the formal models and its own vote.

**Fork 3, governance-gated enforcement.** Sunset enforcement, `balance_claim` disable, weak-hash HTLC rejection, confidential-operation disable. Each on its own vote.

The migration ladder:

- At activation, wallets publish a PQ memo key on first unlock and prefer PQ memos wherever the recipient has one.
- At activation plus six months, the first transaction an account sends carries a PQ authority added in the same transaction, bundled by the wallet. Nothing is blocked and nothing is lost.
- At activation plus six months, a classical-only authority can no longer be the recipient of a transfer. Senders see it before signing, when a human is present.
- At deadline D, no earlier than activation plus two years, classical-only authorities stop authorizing. Balances are untouched; the account is frozen, not forfeited.
- Witnesses deschedule earlier. A witness without a PQ signing key stops being scheduled at activation plus six months.
- Recovery MUST NOT rest on classical proof of possession. The deadline binds whether or not the owner acted. Post-deadline recovery evidence must be unrelated to the broken scheme.

### M.12 Authority classes and Gate G2 (A3 Section 4.12)

Every authority is classified as one of:

| Class | Definition | Changes the security property |
|---|---|---|
| `classical-only` | No PQ keys, classical keys alone reach threshold | No |
| `mixed` | PQ keys exist, classical keys alone reach threshold | No |
| `pq-only` | PQ keys alone reach threshold | Yes |
| `and-hybrid` | Neither family alone reaches threshold, and the sum does, so at least one hybrid signature is required | Yes |

The earlier draft listed a fifth class, `pq-capable`, defined as "PQ keys exist but do not reach threshold alone". That definition is identical to `mixed` whenever classical keys reach threshold, and identical to `and-hybrid` when they do not. It carried no distinct state, so it is removed rather than left to make the dashboard double-count.

Gate G2(a) counts only `pq-only` and `and-hybrid`. Value in `mixed` authorities counts as unmigrated. The migration dashboard reports all four classes separately.

### M.13 Assurance and conformance (A3 Section 4.13)

- Two independent verifiers for every consensus PQ algorithm. The primary is a vendored pinned C implementation. The second is OpenSSL 3.5 or AWS-LC, statically linked and pinned. Two builds of the same codebase do not satisfy the requirement.
- `fc::pq::verifier_disagreement_count()` is exported. A non-zero value logs at error level, appears in the database API and node health output, and is documented as an incident.
- Fault injection proves a disagreement is detected, not silently accepted.
- `sigGen` reproduces NIST outputs byte for byte in deterministic and hedged modes.
- The conformance suite includes tampered verification vectors: modified message, modified `z`, modified commitment, modified hint.
- FIPS 203 section 7.3 implicit rejection is covered: a malformed ciphertext yields a pseudorandom secret, not an error.
- Every shipped parameter set is covered. A set that is built but uncovered is not shipped.
- Benchmarks use an optimized build and an optimized classical baseline. The published table states core count and slot fraction.
- The performance text states measured per-operation ratios and the aggregate block-validation figure. It does not claim PQ verification is faster than ECDSA.
- Sustained-load measurement on a real network remains open and is labeled open.

### M.14 API and client contracts (A3 Section 4.14)

- No published RPC or wallet method changes arity. A trailing C++ default does nothing over RPC.
- New capability uses new names, following `create_witness_pq` and `update_witness_pq`.
- PQ-aware discovery methods exist: `get_required_signatures_pq`, `get_potential_signatures_pq`, and `verify_account_authority` accepting PQ keys.
- `get_required_fees` and every size-priced operation compute fees under the chain's format on the API thread.
- `broadcast_transaction_with_callback` registers under the id the chain will compute.
- The client libraries expose `getAnchorStatus()`, `getProtectionStatus()` and `getSchemeStatus()`.
- The client libraries serialize fee schedules and `proposal_create` correctly, and can build, sign, submit, approve and execute a committee parameter change end to end.
- The wallet weight accumulator uses a 64-bit sum. A sum above 65535 must not wrap.
- Importing an account's own PQ memo key reports it as the account's own, matching classical `import_key` behavior.

### M.15 Security target (A3 Section 4.15)

The published security-target section states what the design does not protect:

- Historical memos are eventually public. SNDL cannot be undone.
- A stolen active key can spend liquid funds unless they are held under a protected profile or vault.
- A single broken hash family is survivable only where family separation was actually applied.
- Governance can still change fees and limits within the invariant floor.
- Pure-JS PQ signing is not constant-time and is limited to verification and low-value hot wallets.
- Hardware security modules and hardware wallets have a PQ firmware gap.
- A hybrid signature is only as independent as its key derivation. The independent-entropy option exists for that reason.

When a security claim is narrowed, the prior claim is quoted and marked superseded. Silent edits are prohibited.


## Page 28

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix N. Unified Work Package Index (A3 Section 5)

Branch names use the `pqr` prefix to avoid collision with the already-merged `pq*` branches. Each package maps to one repository and one feature branch.

| WP | Branch | Repo | Priority | Depends on | Source |
|---|---|---|---|---|---|
| R0 | `core/pqr0-ct-ecdh` | fc | P0 pre-fork | none | A0 |
| R1 | `fc/pqr1-upstream-first` | fc | P0 first | none | B0 |
| R2 | `fc/pqr2-canonical-parse` | fc | P0 | R1 | A1, B5, B12 |
| R3 | `core/pqr3-gated-wire` | core | P0 | R1, R2 | B1, D0-D2 |
| R4 | `core/pqr4-format-invariants` | core | P0 | R3 | B2 |
| R5 | `core/pqr5-serve-fidelity` | core | P0 | R3, R4 | B3 |
| R6 | `core/pqr6-activation` | core | P0 | R3, R4 | B4, A10 |
| R7 | `fc/pqr7-dual-verifier` | fc | P0 | R2 | A2, B12 |
| R8 | `core/pqr8-pq-verification` | core | P0 | R3, R7 | B5, B6, B7, A13, D3-D5 |
| R9 | `core/pqr9-authority-classes` | core | P0 | R8 | B7 |
| R10 | `core/pqr10-state-anchor` | core | P0 | R3, R4 | A4 |
| R11 | `core/pqr11-memo-p2p` | core, net | P0 | R3, R7 | B11, A0, D6, D12 |
| R12 | `core/pqr12-address-auths` | core | P0 | R8 | B9, D8 |
| R13 | `core/pqr13-api-compat` | core | P0 | R8 | B10 |
| R14 | `core/pqr14-governance-invariants` | core | P0 | R6 | A7 |
| R15 | `core/pqr15-migration-ladder` | core | P1 | R8, R9 | B8 |
| R16 | `core/pqr16-protected-profile` | core | P1 | R15, R18 | A8 |
| R17 | `core/pqr17-canary` | core | P0 parallel | R3 | A5 |
| R18 | `x/pqr18-formal-models` | core | P0 parallel | none | A9 |
| R19 | `x/pqr19-assurance` | all | P0 parallel | none | A3, B14, B15 |
| R20 | `x/pqr20-citation-security-target` | all | P0 parallel | none | A12, A14 |
| R21 | `fc/pqr21-kdf-floors` | fc, js, py | P0 parallel | none | A11 |
| R22 | `core/pqr22-hash-families` | fc, core | P0 | R2 | A6 |
| R23 | `x/pqr23-replay-doctrine` | core | P0 ship gate | R3, R4, R5 | B13 |
| RJ | `js/pqr-client-fidelity` | bitshares-js | P0 | R3, R8 | A1 J6, A2 J7 |
| RP | `py/pqr-client-fidelity` | python-bitshares | P0 | R3, R8 | A1 P5, A2 P6 |
| RD | `x/pqr-bsip-package` | workspace | P0 parallel | none | A1, A2, base Appendix C |

Client packages do not wait on a foreign merge. They consume shared fixtures through `x/interop-matrix`.


## Page 29

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix O. Acceptance Index (A3 Section 6)

Each gate is evidence-based. A gate is not satisfied by a code review alone. Every gate below has an explicit test body you can copy into the named test file and run. The test name, file, and expected output are binding.

| ID | Gate | Test to run (copy exactly) |
|---|---|---|
| AX-R0 | ECDH constant-time with identical output | **File:** `libraries/fc/tests/crypto/ecdh_ct_test.cpp`<br>`BOOST_AUTO_TEST_CASE( ecdh_ct_matches_legacy ) { fc::ecc::private_key a, b; a.generate(); b.generate(); auto secret1 = a.get_shared_secret(b.get_public_key()); fc::ecc::private_key c, d; c.generate(); d.generate(); auto secret2 = c.get_shared_secret(d.get_public_key()); // Compare against 8 fixed vectors in ecdh_ct_vectors.hpp for (int i=0;i<8;i++) { auto sk = fc::ecc::private_key::regenerate(fc::sha512::hash(ecdh_ct_vectors[i][0])); auto pk = fc::ecc::public_key(ecdh_ct_vectors[i][1]); auto got = sk.get_shared_secret(pk); BOOST_CHECK_EQUAL(got.str(), ecdh_ct_vectors[i][2]); } }`<br>`BOOST_AUTO_TEST_CASE( ecdh_timing_constant ) { /* run dudect/ctgrind, assert no timing leak */ }` |
| AX-R1 | Submodule pin reachable from upstream | **File:** `tooling/check_submodule_pins.py`<br>`python3 tooling/check_submodule_pins.py --check`<br>Expected: exit 0, prints "All submodule pins reachable from upstream". |
| AX-R2 | Canonical parsing, fuzz clean, re-serialization identity | **File:** `libraries/fc/tests/crypto/pq_codec_test.cpp`<br>`BOOST_AUTO_TEST_CASE( pq_codec_round_trips_every_type ) { /* one case per type: pack, unpack, compare bytes and length */ }`<br>`BOOST_AUTO_TEST_CASE( pq_codec_reencoding_is_identity ) { /* for every accepted encoding in the corpus: unpack, repack, compare bytes */ }`<br>`BOOST_AUTO_TEST_CASE( pq_codec_fuzz_clean ) { /* libFuzzer: 1M iterations, ASan+UBSan, no crash, no alloc > 1 MiB */ }` |
| AX-R3 | Legacy bytes unchanged with PQ data present | **File:** `tests/tests/wire_compat_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( authority_legacy_bytes_unchanged_with_pq_keys_present ) { graphene::protocol::authority a, b; a.weight_threshold = b.weight_threshold = 1; a.key_auths[legacy_key()] = 1; b.key_auths[legacy_key()] = 1; b.pq_key_auths.value[ml_dsa_key()] = 1; fc::raw::scoped_pq_format f( fc::raw::pq_format::legacy ); BOOST_CHECK_EQUAL( fc::raw::pack( a ), fc::raw::pack( b ) ); }`<br>Run: `./tests/chain_test --run_test=*legacy_bytes_unchanged* --run_test=operation_tags_are_append_only` |
| AX-R4 | Block id matches producer; format capture audit | **File:** `tests/tests/format_serving_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( pre_activation_block_serves_legacy_bytes ) { /* build 20-block chain before activation; record block 10 hex from producer; force serving thread to current; fetch block 10; compare bytes */ }`<br>Run: `./tests/chain_test --run_test=pre_activation_block_serves_legacy_bytes` |
| AX-R5 | Activation window serves legacy before latch | **File:** `tests/tests/activation_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( activation_window_block_serves_legacy_before_latch ) { /* block at hardfork_time but parameter unset -> legacy bytes */ }` |
| AX-R6 | Latch cannot be cleared; format fingerprint | **File:** `tests/tests/activation_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( committee_cannot_clear_the_latch ) { /* set pq_serialization_active=true; propose false; assert pq_serialization_latch error */ }`<br>`BOOST_AUTO_TEST_CASE( mismatched_fingerprint_is_explicit ) { /* two nodes, different format_fingerprint, pq_required=true -> pq_format_mismatch */ }` |
| AX-R7 | Dual verifier agreement and fault detection | **File:** `libraries/fc/tests/crypto/pq_dual_verifier_test.cpp`<br>`BOOST_AUTO_TEST_CASE( both_backends_agree_on_kat ) { /* run ACVP vectors through both */ }`<br>`BOOST_AUTO_TEST_CASE( injected_fault_is_detected ) { /* flip one bit in secondary path via detail::inject_fault(fault_kind::secondary_mldsa); assert agree()==false; counter increments */ }`<br>`BOOST_AUTO_TEST_CASE( consensus_build_requires_two_backends ) { /* assert dual_verification_available() under FC_PQ_REQUIRE_DUAL_VERIFIER */ }` |
| AX-R8 | PQ-only transfers; hybrid rejection; cheap rejection | **File:** `tests/tests/pq_authority_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( pq_only_account_transfers_with_zero_classical_signatures ) { /* PQ-only active authority; sign with PQ key only; assert accepted */ }`<br>`BOOST_AUTO_TEST_CASE( hybrid_with_wrong_pq_leg_is_rejected ) { /* flip PQ leg byte; assert rejected */ }`<br>`BOOST_AUTO_TEST_CASE( over_length_rejected_before_verify ) { /* counting backend; 10000 sigs; assert zero verification calls */ }` |
| AX-R9 | PQ witness signing; migration metric | **File:** `tests/tests/pq_witness_tests.cpp` and `tests/tests/pq_migration_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( classically_signed_block_from_pq_witness_is_rejected ) { /* witness has PQ key; sign classically; assert rejected */ }`<br>`BOOST_AUTO_TEST_CASE( all_mixed_chain_reports_zero_migrated ) { /* every account is mixed; get_pq_migration_stats(); assert pq_only_value + and_hybrid_value == 0 */ }` |
| AX-R10 | State hash and anchor | **File:** `tests/tests/state_hash_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( two_serializers_agree_on_mainnet_snapshot ) { /* C++ hash == tooling/state_hash_reference.py hash over exported snapshot */ }`<br>`BOOST_AUTO_TEST_CASE( snapshot_plus_anchor_reaches_full_replay_head ) { /* sync from snapshot+anchor; compare head to full replay */ }` |
| AX-R11 | PQ memo fail-closed; P2P bidirectional; legacy peer | **File:** `tests/tests/pq_memo_tests.cpp` and `tests/tests/p2p_pq_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( encryption_failure_never_falls_back_to_classical ) { /* encrypt to recipient with no PQ key; assert error, not classical */ }`<br>`BOOST_AUTO_TEST_CASE( both_peers_derive_the_same_key ) { /* initiator and responder assert identical key bytes */ }`<br>`BOOST_AUTO_TEST_CASE( legacy_peer_stays_connected_when_pq_not_required ) { /* pq_required=false; legacy hello; assert connected */ }` |
| AX-R12 | Address authority refusal and migration | **File:** `tests/tests/pq_address_auth_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( account_with_address_authority_is_refused ) { /* migrate with migrate_address_auths=false; assert pq_migration_address_auths_present */ }`<br>`BOOST_AUTO_TEST_CASE( address_migration_preserves_weight_and_threshold ) { /* migrate with true; assert weights and threshold identical; old address key still required */ }` |
| AX-R13 | API arity preserved; fee quoted = fee charged | **File:** `tests/tests/api_arity_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( quoted_fee_matches_the_fee_the_chain_charges ) { /* quote fee for PQ op; broadcast; assert chain accepts same amount */ }`<br>`BOOST_AUTO_TEST_CASE( weight_sum_above_65535_does_not_wrap ) { /* authority with weight sum > 65535; assert correct */ }` |
| AX-R14 | Governance invariants enforced | **File:** `tests/tests/governance_invariant_tests.cpp`<br>`BOOST_AUTO_TEST_CASE( last_approved_pq_family_cannot_be_disabled ) { /* unanimous vote to disable last PQ family; assert rejected */ }`<br>`BOOST_AUTO_TEST_CASE( ecdsa_only_authority_cannot_be_reenabled_after_sunset ) { /* after sunset, vote to allow ECDSA-only; assert rejected */ }` |
| AX-R15 | Migration ladder steps | **File:** `tests/tests/pq_migration_tests.cpp` (expanded in Phase 5) |
| AX-R16 | Protected profile properties | **File:** `tests/tests/protected_profile_tests.cpp` (expanded in Phase 5) |
| AX-R17 | Canary reproduced from seed | **File:** `tooling/tests/test_pq_canary.py`<br>`test_pq_canary.py::test_canary_reproduced_from_seed { /* python3 -c "from tooling.pq_canary import verify_canary; assert verify_canary()" */ }` |
| AX-R18 | Formal model cross-check | **File:** `formal/pq_authority/run.sh`<br>`./formal/pq_authority/run.sh`<br>Expected: exit 0, prints "Python and TLC state counts match for all configs". |
| AX-R19 | Nightly assurance green for 7 days | **File:** `.github/workflows/nightly-pq.yml` — check workflow history. |
| AX-R20 | Citation ledger complete; IR 8547 resolved | **File:** `tooling/check_citations.py`<br>`python3 tooling/check_citations.py --check docs/`<br>Expected: exit 0. |
| AX-R21 | Argon2id tiers and entropy floor cross-language | **File:** `libraries/fc/tests/crypto/argon2id_tier_test.cpp` and `tooling/gen_kdf_vectors.py`<br>`BOOST_AUTO_TEST_CASE( light_and_high_tiers_produce_different_seeds ) { /* same password, different account -> different seeds */ }`<br>`BOOST_AUTO_TEST_CASE( weak_password_is_rejected_for_high_tier ) { /* entropy < 80 bits; assert rejection */ }` |
| AX-R22 | Hash family separation | **File:** `tests/tests/hash_family_tests.cpp` and `tooling/audit_consensus_hashes.py`<br>`BOOST_AUTO_TEST_CASE( recovery_commitment_uses_two_families ) { /* change SHA-2; change SHA-3; both change commitment */ }` |
| AX-R23 | Recorded mainnet replay | **File:** `tooling/replay_mainnet_log.py`<br>`python3 tooling/replay_mainnet_log.py --log <path> --expect-head <id>`<br>Expected: exit 0, prints head id match. |
| AX-RJ | JS client fidelity | **File:** `repos/bitshares-js/test/pq/*.js`<br>`npm test -- --grep pq`<br>Expected: all PQ tests pass; fee schedule, governance, envelope, weight, status all byte-identical to corpus. |
| AX-RP | Python client fidelity | **File:** `repos/python-bitshares/tests/test_pq_fidelity.py`<br>`python3 -m pytest tests/test_pq_fidelity.py -q`<br>Expected: all pass; same five surfaces as AX-RJ. |
| AX-RD | BSIP package complete | **File:** `tooling/check_bsip_package.py`<br>`python3 tooling/check_bsip_package.py --check`<br>Expected: exit 0 for BSIPs 137-153. |


## Page 30

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix P. Delta Against the Base Specification (A3 Section 7)

| Base section | Amendment |
|---|---|
| 1 Executive mandate | Add the security-target and retraction discipline (R20). Add the rule that hardening never delays the ECDSA exit (R6). Add the format and protection invariants. |
| 2.1 Guidance baseline | Reconcile every citation against a dated primary source (R20). Do not assert IR 8547 final status until verified. |
| 2.2 Inventory | Add the legacy ECDH timing leak (R0). Add `address_auths` (R12). Add API-thread format capture, fee misquotation, broadcast-callback id divergence, and the current build's wire defects (R4, R13). |
| 3.1 Algorithm selection | One primary KDF, HKDF-SHA-384. Add hash-family separation (R22). |
| 3.2 S-1 | `public_key_type` stays the 33-byte legacy type. PQ keys use `pq_public_key_type` and `authority.pq_key_auths` (R3, R8). |
| 3.2 S-2 | `signature_type` stays the 65-byte compact signature. PQ signatures use `signed_transaction.pq_signatures` and a key-referenced envelope (R3, R8). |
| 3.2 S-3 | The version field is removed. Format selection uses `pq_format` and `pq_gated`, with zero-byte legacy emission. Hand-written packers are used only where reflection cannot express the layout (R3). |
| 3.2 S-4 | New-era identifier floor is 256 bits. RIPEMD-160 is legacy-only (R22). |
| 3.2 S-5 | `memo_data` keeps its legacy fields. PQ ciphertext is a gated field. Fail closed. Sender-read asymmetry is documented (R11). |
| 3.3 Authorities | Mixed authorities are valid during transition but classified as `mixed` and count as unmigrated. Add the four classes (R9). |
| 3.4 Signature semantics | A hybrid signature requires both legs. A mixed authority is not protection. Add the alongside-is-not-protection theorem (R8, R9). |
| 4.1 Performance | Replace "comparable to or faster than ECDSA" with measured per-operation ratios plus the aggregate block-validation figure. Add client-side signing cost (R7). |
| 4.2 Size limits | `maximum_block_size` is the throughput knob. Add exact-length checks, count caps, a dedicated signature budget, and cheap-checks-first ordering (R8, R13). |
| 7.1 P2P | Bidirectional KEM, canonically ordered. Single-direction text is a defect (R11). |
| 7.2 Wallets | Add tiered Argon2id, 80-bit entropy, account-bound salt, zeroization, independent entropy, and the single-seed risk statement (R21). |
| 8.3 FIPS posture | Consensus verification requires two independent implementations, pinned and statically linked, with disagreement telemetry (R7). |
| 9.1 Branch topology | Add the two-human review gate and the adversarial review log (R19). |
| 9.2 Repository staging | fc is a first-class upstream-first track. No personal-fork pins. No green claims against unpublished submodules (R1). |
| 10.1 Phases | Two-phase activation with a latched committee parameter. The fork ladder is the release plan, not the activation mechanism (R6). |
| 10.2 Gates | Gate G1 adds R0, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R17, R18, R19, R20, R21, R22, R23. Gate G2 counts only `pq-only` and `and-hybrid` (R9). |
| 10.2 Recovery | Recovery must not rest on classical proof of possession. The deadline binds regardless of adoption (R15). |
| 11 Risk register | Add format capture, history incompatibility, API arity break, build-date divergence, governance-tooling incapacity, algorithm downgrade by length match, PQ verification bypass, address authorities, unbounded allocation, and single-seed compromise. |
| 11.1 Agility rules | Agility is bounded by consensus-enforced invariants (R14). |
| 13 Library contracts | Add required-PQ-key discovery, authority class, activation and latch status, deadline, governance-path capability, anchor status, protection status and scheme status (RJ, RP). |
| Appendix A | AX-3 is strengthened to recorded-id reproduction plus the activation-window test plus a full-suite requirement (R23). |
| Appendix B | Merge order is replaced by Appendix Q. |
| Appendix C | BSIP package is extended by Appendix T. |
| Appendix E | Citations are reconciled in R20. |


## Page 31

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix Q. Merge Order (A3 Section 8)

### Q.1 Pre-fork and independent (run in parallel from week 1)

1. R0 ships alone on the legacy line as a point release.
2. R19, R20 and R18 start in week one in parallel.

### Q.2 Foundation (in order)

1. R1, upstream-first fc.
2. R2, canonical parse.
3. R3, gated wire.
4. R4, format invariants.
5. R5, serve fidelity.
6. R6, activation.

### Q.3 Consensus verification (in order)

1. R7, dual verifier.
2. R8, PQ verification.
3. R9, authority classes.
4. R12, address authorities.
5. R13, API compatibility.
6. R11, memos and P2P.
7. R10, state anchor.
8. R14, governance invariants.
9. R17, canary.
10. R22, hash families.
11. R23, replay doctrine.

### Q.4 Fork 1 gate

R0, R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R17, R18, R19, R20, R21, R22, R23, RJ, RP,
plus every existing Gate G1 condition from the base specification.

### Q.5 Fork 2

R15 and R16, gated on R18 and their own votes.

### Q.6 Fork 3

Sunset enforcement, `balance_claim` disable, weak-hash HTLC rejection, confidential-operation disable, each on its
own vote.

### Q.7 Client branches

Stack on the existing JS and Python branches and consume shared fixtures through `x/interop-matrix`. No client
branch waits on a foreign merge.


## Page 32

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix R. Fork 1 Gate Conditions (A3 Section 9)

Fork 1 activates only when all of these are true:

- R0 is shipped on the legacy line.
- The fc track is upstream-first and the pin is published.
- Legacy wire bytes are byte-identical for every gated structure, including when the in-memory object holds PQ data.
- The activation-window test passes.
- A PQ-only account transfers with zero classical signatures.
- A classically signed block from a PQ-registered witness is rejected.
- The state anchor is computed by two independent serializers and agrees.
- The canary is reproduced in three languages.
- The governance invariants reject every forbidden change.
- Recorded-id replay is green on a real block log.
- The full suite is green, not only the targeted tests.
- The two-human review gate is enforced.
- Every citation is reconciled.
- Every client can execute a committee parameter change end to end.
- Every existing Gate G1 condition from the base specification still holds.

If any condition fails, Fork 1 slips. Hardening work never delays the exit from secp256k1, but the exit never ships
on an unverified wire format.


## Page 33

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix S. Explicit Rejects (A3 Section 10)

| Position | Source | Rejected because |
|---|---|---|
| ML-DSA-65 and ML-KEM-768 as the target | PR #2869 as built | Non-CNSA. The PR's cost figures are a lower bound, not this program's budget. |
| Mandatory dual-family ML-DSA and SLH-DSA for every value-bearing authority | pi314x | 7.8 kB to 29.8 kB hash-based signatures per authority destroys block-space economics at 2 MB blocks. Retained as an opt-in tier. |
| SLH-DSA in the default consensus path | pi314x | Non-CNSA. Opt-in escape hatch only. |
| Embedded public keys in every signature | PR #2869 as built | Pays for the key twice and costs about 35% of throughput. Full-key mode uses a key reference. Full embedding only in commitment mode. |
| A version field on `signed_transaction`, `signed_block`, or any genesis-era structure | Base spec S-3 | It changes the encoding of structures that have existed since genesis. The PR already paid for this with an unjoinable chain. Gated zero-byte fields replace it. |
| Single-direction ML-KEM in the P2P handshake | Base spec 7.1 | ML-KEM is not commutative. The two peers derive different keys. |
| Recovery by classical proof of possession | Base spec BSIP-144 | After the break, possession of the classical key identifies everyone. The PR's own migration document refutes it. |
| P2P off by default with no negotiation | PR #2869 as built | It isolates the node. The 5000-5099 negotiation range and transcript-signed downgrade protection are retained. |
| "Hashing needs no action" | PR #2869 surface table | It ignores RIPEMD-160 and hash160 HTLC preimages at about 2^80 under Grover. The base spec's HTLC analysis stands. |
| 33-byte commitments as the default authority representation | pi314x | Reveal races are a new bug class. Full keys remain the default; commitments are opt-in with model-checked invariants. |
| HKDF-SHA-512 as the primary combiner KDF | pi314x | CNSA alignment favors SHA-384. One primary KDF. |
| SP 800-208 excluded outright | pi314x | The state-reuse objection applies to account keys and backup-restorable signers, not HSM-counter release signing. LMS is retained for releases. |
| Recovery commitments mandatory for all new accounts | pi314x | UX and adoption cost. SHOULD for ordinary accounts, MUST for protected, witness and institutional accounts. |
| Personal-fork submodule pins | PR #2869 as built | A core branch may not claim green tests against an unpublished submodule. |
| Tuning test expectations to reach green | PR #2869 review record | Recomputing budgets and pay is domain work. Adjusting numbers until the suite passes masks regressions. |
| Adding a C++ default argument and calling it an API-compatible change | PR #2869 review record | The wallet API applies no default arguments over RPC. Existing callers fail with "too few arguments passed to method". |
| Non-English comments in changed files | PR #2869 review record | The repository is English-only. |


## Page 34

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix T. BSIP Package (A3 Section 11)

Existing BSIPs are amended. New BSIPs are added.

| BSIP | Title | Change |
|---|---|---|
| 137 | Variant public key and signature types | Rewrite for gated fields: legacy `public_key_type` unchanged; `pq_public_key_type`, `pq_signature_type`, `authority.pq_key_auths`, `signed_transaction.pq_signatures`. |
| 138 | PQ key derivation from brainkeys | Add tiered Argon2id, 80-bit entropy, account-bound salt, independent-entropy path, and the single-seed risk statement. |
| 139 | PQ memo format | Add fail-closed rule, sender-read asymmetry, activation-aware path, bidirectional P2P combiner, and the HKDF-SHA-384 decision record. |
| 140 | No-fork PQ key registry | Unchanged from the base specification. |
| 141 | Confidential operations deprecation | Unchanged from the base specification. |
| 142 | Fee schedule, size limits, signature-byte budget | Add exact-length checks, count caps, dedicated PQ signature budget, and measured performance table. |
| 143 | HTLC hash set and `balance_claim` sunset | Unchanged. The RIPEMD-160 analysis stands. |
| 144 | Legacy sunset, freeze and recovery | Redefine the Gate G2 metric; add the migration ladder; remove classical proof of possession from recovery; add the witness deadline. |
| 145 | Canonical state hash and post-quantum history anchor | New. |
| 146 | Dual-implementation consensus verification and disagreement telemetry | New. |
| 147 | Canonical PQ encoding rules and hybrid no-downgrade rule | New. |
| 148 | Governance-bounded crypto-agility and consensus invariants | New. |
| 149 | ECDSA canary and emergency sunset path | New. |
| 150 | Protected account profile: delays, recovery, contest, guardians, vaults, light profile | New. |
| 151 | Hash-family separation and new-era identifier floor | New. |
| 152 | Commitment-mode reveal window | New. |
| 153 | API compatibility and PQ-aware discovery | New. |

Numbers are placeholders. The content mapping carries if the real numbers differ at submission.


## Page 35

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix U. Risk Register Additions (A3 Section 12)

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Format-dependent value captured under the wrong format | High if unguarded | Severe, chain split | Format-tagged caches, explicit thread boundaries, recorded-id replay, activation-window test. |
| Historical block or transaction cannot be read | High with in-place type conversion | Severe, unjoinable chain | Gated fields appended last, legacy byte-identity tests, real block-log replay. |
| PQ verification bypassed because only the classical leg is checked | High in the current build | Severe, false security | PQ-only authority test, hybrid both-leg test, negative tests. |
| Algorithm downgrade by length match | Medium | High | Per-surface pinned algorithm table, exact lengths, reject wrong family. |
| API arity break | High if defaults are used | High, exchange outage | New method names, arity diff test, governance path end to end. |
| Build-date divergence | Medium | High, chain split | On-chain activation state, format fingerprint, explicit diagnostic. |
| Governance tooling cannot pass a parameter change | Medium | High, activation blocked | Fee-schedule serialization and proposal correctness in both clients. |
| Address authority left spendable | Medium | High, false migration | Inventory, current-state refusal, separate migration command, co-signer warning. |
| Unbounded allocation on PQ decode | Medium | High, remote DoS | Exact size before allocation, canonical varints, fuzz corpus. |
| Single-seed compromise loses both families | Medium | High | Independent-entropy path, documented residual risk, hardware-backed option. |
| JS side channel | Medium | Medium | Verification-only policy for pure JS, WASM or native signing for high value, independent audit. |
| HSM and hardware-wallet PQ gap | Certain near term | Medium | Custodian guidance, honest documentation, vendor tracking. |


## Page 36

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix V. Review Protocol (A3 Section 13)

The build is presented to Qwen 4 and GLM 5.4 in this order:

1. This specification.
2. The implementation plan.
3. The evidence bundle: wire-compat vectors, replay report, conformance report, formal-model output, dual-verifier disagreement log, benchmark table, citation file.
4. A diff against the base specification and against the two originals.

Every review finding is recorded in `POST_QUANTUM_REVIEWS.md` with:

- the claim challenged,
- the finding,
- the resulting change or explicit rejection,
- the reviewer model string,
- the commit that resolves it.

An over-promise is retracted in writing. The prior text is quoted and marked superseded. Silent edits are prohibited.

The two named human reviewers sign the final Fork 1 gate. Agent review does not substitute for that signature.


## Page 37

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix W. Provenance and Open Questions (A3 Section 14)

### W.1 Provenance

- `Comparison Spec vs Pi314.md` and `Comparison Spec vs Core Pull 2869.md` are retained unaltered.
- A1 mechanisms are attributed to pi314x/bitshares-core and pi314x/bitshares-fc, branch `post-quantum-migration-plan`.
- A2 mechanisms are attributed to bitshares-core PR #2869, head `91817582955ed6aa414742b549ee55180fe77cd9`, and the xiao93 review of 18 November 2026.
- The current-build defects in Section 3 are attributed to this repository at the stated commit.

### W.2 Open questions for the review

1. Is IR 8547 final or still an initial public draft? R20 resolves it against a dated primary source.
2. Which second verifier is available for ML-KEM-1024 under the pinned OpenSSL 3.5 build? If OpenSSL lacks it, AWS-LC or liboqs is the second verifier, and the independence matrix records the pairing.
3. Resolved during planning. Reflection plus an appended `pq_gated` field covers every genesis-era structure that needs one, including the witness operations, because `GRAPHENE_EXTERNAL_SERIALIZATION` only instantiates the reflected packer and does not enumerate fields by hand. A hand-written packer is needed only for a structure whose field order must differ between formats, and no such structure has been found in the current tree. R3 records the audit result in the branch README.
4. What is the exact fee and size impact of the key-reference envelope at 2 MB blocks? R7 and R13 produce the measured table.
5. Can the existing `chain_test` suite be restored without changing test expectations? R0 answers this before any consensus change.
6. Does the current Python and JS serializer already break legacy public-key bytes, or only the new PQ paths? RJ and RP answer this with the shared negative corpus.


## Page 38

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix X. Definition of Done for This Specification (A3 Section 15)

This specification is done when:

- every A1 and A2 adoption has a home in the unified package index,
- every conflict between A1 and A2 has an adjudication,
- every current-build defect has an owning package,
- every package has an acceptance gate,
- every rejected position has a reason,
- the fork gate is stated as a checklist,
- the review protocol names the evidence bundle.

The implementation plan in `docs/superpowers/plans/2026-12-08-pqc-repair-adoption-plan.md` carries the ordered tasks. The plan is subordinate to this specification. If a task and this specification disagree, this specification wins.


## Page 39

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix Y. Canonical Names, Sizes, Tags and Strings (A3 Appendix F)

This appendix is normative. It is the single place a name or value is defined. Copy values from here into code,
tests and documents. Do not retype them from memory.

### Y.1 Type names (A3 Appendix F.1)

| Name | Meaning | Wire size | Never |
|---|---|---|---|
| `graphene::protocol::public_key_type` | Legacy secp256k1 key | 33 bytes | Holds a PQ key, or becomes a variant |
| `graphene::protocol::pq_public_key_type` | New PQ key, tag plus exact bytes | 1 + key size | Appears in `key_auths` |
| `graphene::protocol::signature_type` | Legacy compact secp256k1 signature | 65 bytes | Becomes a variant |
| `graphene::protocol::pq_signature_type` | Envelope: tag, key reference, signature | 1 + 32 + signature size | Embeds a public key |
| `fc::raw::pq_gated<T>` | Format-gated field | 0 in legacy, normal in current | Gates a field that already exists in a genesis-era struct |
| `fc::raw::pq_format` | `legacy` or `current` | Not serialized | Stored in an object or a block |
| `authority::key_auths` | Legacy keys and weights | Unchanged | Receives a PQ key |
| `authority::pq_key_auths` | PQ keys and weights | 0 in legacy, map in current | Read by the legacy verifier |
| `signed_transaction::signatures` | Legacy signatures | Unchanged | Receives a PQ signature |
| `signed_transaction::pq_signatures` | PQ envelopes | 0 in legacy, vector in current | Merged into `signatures` |
| `signed_block_header::witness_signature` | Legacy block signature | 65 bytes | Replaced by the PQ signature |
| `signed_block_header::witness_pq_signature` | PQ block signature | 0 in legacy, envelope in current | Written when the witness has no PQ key |

### Y.2 Sizes (A3 Appendix F.2)

| Object | Bytes |
|---|---|
| secp256k1 public key | 33 |
| secp256k1 compact signature | 65 |
| ML-DSA-87 public key | 2592 |
| ML-DSA-87 signature | 4627 |
| ML-KEM-1024 encapsulation key | 1568 |
| ML-KEM-1024 ciphertext | 1568 |
| ML-KEM-1024 shared secret | 32 |
| SLH-DSA public key | 32 for 128s, 64 for 256s |
| SLH-DSA signature | 7856 for 128s, 29792 for 256s |
| Hybrid signature | 4692, layout `[65][4627]` |
| PQ key id | 32 |
| PQ signature envelope overhead | 33 |

### Y.3 Tags (A3 Appendix F.3)

`pq_public_key_type`:

| Tag | Algorithm | Exact data size | Status |
|---|---|---|---|
| 0 | ML-DSA-87 | 2592 | Implemented |
| 1 | ML-DSA-65 | 1952 | Reserved, not implemented, reject with `unsupported_pq_algorithm` |
| 2 | SLH-DSA | 32 or 64 | Implemented as an agility escape hatch |
| 3 | SHA-256 key commitment | 32 | Implemented for commitment mode |

`pq_signature_type`:

| Tag | Algorithm | Exact signature size | Status |
|---|---|---|---|
| 0 | ML-DSA-87 | 4627 | Implemented |
| 1 | ML-DSA-65 | 3309 | Reserved, not implemented, reject |
| 2 | SLH-DSA | Per parameter set | Implemented as an agility escape hatch |
| 3 | Hybrid | 4692 | Implemented for the transition window |

Operation tags:

| Tag | Operation | Status |
|---|---|---|
| 0 to 77 | Historical table | Frozen. Source of truth is `docs/operation-tags.csv` |
| 78 | `unblind_to_pq_account_operation` | New |
| 79 | `account_migrate_pq_operation` | New |

Do not implement ML-DSA-65 or ML-KEM-768 in this program. The tags are reserved so a later hardfork can add
them without moving anything. The target suite is ML-DSA-87 and ML-KEM-1024.

### Y.4 Domain separation strings (A3 Appendix F.4)

Copy these byte for byte. They are ASCII, no trailing null, no whitespace.

| Purpose | Exact string |
|---|---|
| Hybrid signature digest | `BTS-PQ-HYBRID/v1` |
| Block PQ signature digest | `BTS-PQ-BLOCK/v1` |
| P2P key schedule | `BTS-PQ-P2P/v1` |
| Light Argon2id salt prefix | `BTS-PQ-LIGHT/v1/` |
| High Argon2id salt prefix | `BTS-PQ-HIGH/v1/` |
| Memo envelope version byte | `0x01` |
| PQ key base58 prefix | `BTSMLD` |
| KEM key base58 prefix | `BTSKEM` |
| PQ memo v1 pure | `BTS-PQ-memo-v1-pq` |
| PQ memo v1 hybrid | `BTS-PQ-memo-v1-hybrid` |
| SHA-256 commitment prefix | `BTS-PQ-COMMIT/v1/sha2:` |
| SHA-384 commitment prefix | `BTS-PQ-COMMIT/v1/sha3:` |

### Y.5 File ownership (A3 Appendix F.5)

| Type or behavior | Header | Implementation |
|---|---|---|
| Format enum, thread-local, `pq_gated` | `libraries/fc/include/fc/io/pq_format.hpp` | `libraries/fc/src/io/pq_format.cpp` |
| Exact-size PQ codecs | `libraries/fc/include/fc/io/pq_codec.hpp` | Header-only |
| `pq_public_key_type` | `libraries/protocol/include/graphene/protocol/pq_key.hpp` | `libraries/protocol/pq_key.cpp` |
| `pq_signature_type` | `libraries/protocol/include/graphene/protocol/pq_signature.hpp` | `libraries/protocol/pq_signature.cpp` |
| Signature store and digest binding | `libraries/protocol/include/graphene/protocol/pq_authorization.hpp` | `libraries/protocol/pq_authorization.cpp` |
| Authority classification | `libraries/chain/include/graphene/chain/pq_migration.hpp` | `libraries/chain/pq_migration.cpp` |
| Dual verifier | `libraries/fc/include/fc/crypto/pq_verifier.hpp` | `libraries/fc/src/crypto/pq_verifier.cpp` |

### Y.6 Error codes (A3 Appendix F.6)

| Code | Raised when |
|---|---|
| `unsupported_pq_algorithm` | A reserved tag, or a tag with no compiled backend |
| `pq_signature_size_mismatch` | Declared tag and byte length disagree |
| `pq_signature_count_exceeded` | More envelopes than the authority membership cap |
| `pq_signature_budget_exceeded` | Envelope bytes exceed the chain parameter |
| `pq_duplicate_key_reference` | Two envelopes name the same key id |
| `pq_migration_address_auths_present` | Migration would drop a live address authority |
| `pq_serialization_latch` | A committee update tries to clear a latched format |
| `pq_format_mismatch` | Peer format fingerprint differs while `pq_required` is set |
| `pq_required_but_peer_is_legacy` | `pq_required` is set and the peer cannot negotiate v2 |
| `database_requires_replay` | Database schema is older than version 2 |

### Y.7 Worked byte layout (A3 Appendix F.7)

An authority is the clearest case. Field order is threshold, `key_auths`, `address_auths`, then the gated
`pq_key_auths`.

Legacy authority, one secp256k1 key at weight 1, encoded in legacy format:
```
01                      weight_threshold = 1
01                      key_auths count = 1
<33 bytes>              the secp256k1 key
01                      its weight
00                      address_auths count = 0
                        (pq_key_auths emits nothing)
```

The same authority encoded in current format, with no PQ keys:
```
01 00 00 00 01 <33 bytes> 01 00   the legacy bytes above
00                       pq_key_auths count = 0
```

The same authority in current format, with one ML-DSA-87 key at weight 1:
```
01 00 00 00 01 <33 bytes> 01 00   the legacy bytes above
01                       pq_key_auths count = 1
00                       pq algorithm tag 0, ML-DSA-87
<2592 bytes>             the ML-DSA-87 public key
01                       its weight
```

Three consequences follow, and every test checks one of them:

1. Under legacy, the PQ bytes are absent, not zero-length. `pack_size` is the legacy size.
2. Under current, the PQ bytes are appended after `address_auths`. No earlier byte moves.
3. A legacy reader given a current-format authority reads only the legacy prefix and leaves the PQ bytes in the
   stream. That is why a format mismatch must be refused at the peer level, not guessed from the bytes.

A `static_variant` would instead write `tag` plus a varint length before the key. That is the defect D1 and D2
describe, and the reason `pq_public_key_type` is a hand-written type, not a variant.


## Page 40

BitShares Post-Quantum Migration - Build Specification BTS-PQ-1
Revision 2.0 - December 2026
Appendix Z. Decision Table and Stop Rules (A3 Appendix G)

Use this table when the documents leave a choice. When two rows apply, the earlier row wins.

| Situation | Do | Do not |
|---|---|---|
| A legacy byte equality test fails | Check that the new field is last and wrapped in `pq_gated`. Re-run the fixture generator. | Edit the fixture or the expected hex |
| A known-answer vector fails | Stop. Record the vector id, key, message and signature in a FIXME. | Regenerate the vector or relax the assertion |
| The build cannot find `pq_public_key_type` | Finish Task 1.3 and include `pq_key.hpp` from `types.hpp` | Forward-declare it in a random header |
| The build cannot find `fc::raw::pack` for `pq_gated` | Move the `pq_format.hpp` include to the end of `raw.hpp`, after the `fc::raw` braces | Add a `vector<char>` fallback |
| A PQ field must be added to an old struct | Append it last, wrap it in `pq_gated`, add it last in `FC_REFLECT` | Insert it next to a related field |
| A new operation is needed | Append after tag 79 | Insert it near a similar operation |
| A PQ key must go into an authority | Put it in `pq_key_auths` | Put it in `key_auths` |
| A test is failing and time is short | Reduce scope and report the failure | Skip it, comment it out, or add `#if 0` |
| A live testnet is required | Mark the task blocked and record it in `FIXME.md` | Simulate the result and claim a pass |
| The spec and the plan disagree | Follow the spec and file a FIXME against the plan | Follow whichever is easier |
| A cryptographic primitive needs a change | Stop and tag the item `frontier` | Hand-roll the primitive |
| Two tasks define the same name differently | Follow Appendix F and report the conflict | Rename one of them |
| A sanitizer reports a warning | Fix the code | Disable the sanitizer |
| A timing test is noisy on CI | Run it nightly with the `manual` label | Delete the test |

**Stop rules, restated for emphasis:** never invent a cryptographic value, never weaken a check to pass a test,
never move an existing tag, never serialize a PQ field in legacy format, and never claim a pass without pasted
output.

### FIXME template
```
# FIXME: <task id> - <one line>
Command: <command that failed>
Error: <full error text>
Tried: <what you changed>
Spec section: <e.g., 4.2, F.3>
Blocker: <why you cannot proceed without guessing>
```

### Commit message template (use exactly)
```
<type>(<scope>): <one-line summary>

Task: <task id>
Command: <exact command run>
Exit: 0
Cases: <number from test output>
Output (last 3 lines):
<last 3 lines pasted verbatim>
```

---
*End of BitShares PQC Build Specification Version 2.0 — Complete Merge of Base Spec and A3 Repair Spec*