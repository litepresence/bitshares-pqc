{
  "audit_metadata": {
    "program": "BTS-PQ-1",
    "audit_plan": "tooling/AUDIT_PLAN.md (49 skills)",
    "audit_scope": [
      "litepresence/bitshares-core#post-quantum-bitshares",
      "litepresence/bitsharesjs#post-quantum-bitshares",
      "litepresence/python-bitshares#post-quantum-bitshares"
    ],
    "auditor_model": "claude-sonnet-4-5-20250929",
    "baseline_commit_core": "a81bd5896904a28e0d529130a81de6b36a24121b",
    "baseline_commit_js": "66450da5e86d8b35530d8fb4bb4945e57addf24d",
    "baseline_commit_python": "c7a926aab14405560f675d23152c4e1b7df6a121",
    "execution_note": "This round performed a targeted critical-path audit focused on cross-repo wire-format determinism, PQ signature/key serialization, and serialization-state safety. The full 49-skill matrix in tooling/AUDIT_PLAN.md was not exhaustively executed. Findings below are high-confidence defects suitable for immediate repair; remaining skills should be run in subsequent rounds after these fixes land.",
    "evidence_policy": "All code references are to the branches and commits above. No auditor commits were made. Baseline git rev-parse values are recorded for diff verification."
  },
  "summary": {
    "critical_findings": 2,
    "high_findings": 0,
    "medium_findings": 1,
    "low_findings": 1,
    "total_findings": 4,
    "ship_gate_impact": "Finding PQC-AUD-001 alone blocks cross-implementation interop and replay at Gate G1. Finding PQC-AUD-002 blocks post-fork block parsing in bitshares-js. Both must be repaired and verified with golden vectors before any branch merge."
  },
  "findings": [
    {
      "id": "PQC-AUD-001",
      "title": "bitshares-js uses wrong SLH-DSA parameter-set bytes (0x00/0x01 instead of 0x03/0x07), breaking wire compatibility with core and Python",
      "severity": "critical",
      "confidence": "high",
      "repo": "litepresence/bitsharesjs",
      "branch": "post-quantum-bitshares",
      "files": [
        {
          "path": "lib/ecc/src/SignatureVariant.js",
          "lines": [
            44,
            49
          ],
          "function": "SignatureVariant.fromByteBuffer"
        },
        {
          "path": "lib/ecc/src/PublicKeyVariant.js",
          "lines": [
            79,
            81
          ],
          "function": "PublicKeyVariant.appendByteBuffer"
        },
        {
          "path": "lib/ecc/src/PublicKeyVariant.js",
          "lines": [
            86,
            87
          ],
          "function": "PublicKeyVariant.toBuffer"
        },
        {
          "path": "lib/ecc/src/PublicKeyVariant.js",
          "lines": [
            97,
            101
          ],
          "function": "PublicKeyVariant.fromBuffer"
        },
        {
          "path": "lib/ecc/src/PublicKeyVariant.js",
          "lines": [
            111,
            114
          ],
          "function": "PublicKeyVariant.fromByteBuffer"
        }
      ],
      "evidence": {
        "js_signature": "if (pset === 0x00) size = 7856; else if (pset === 0x01) size = 29792;",
        "js_key": "const pset = this.data.length === 32 ? 0x00 : 0x01;",
        "core": "case 0x03: sig_size = 7856; break; // SLH-DSA 128s; case 0x07: sig_size = 29792; break; // SLH-DSA 256s",
        "python": "if pset == 0x03: expected = 7856; elif pset == 0x07: expected = 29792"
      },
      "why_bad": "SLH-DSA parameter-set identifiers are consensus wire bytes. bitshares-core and python-bitshares correctly use FIPS 205 parameter-set values 0x03 (SHA-256-128s) and 0x07 (SHA-256-256s). bitshares-js emits and expects 0x00/0x01. Any SLH-DSA key or signature produced by core or Python cannot be decoded by JS, and JS-produced artifacts cannot be validated by core/Python. This causes cross-implementation interop failure, replay divergence, and a Gate G1 blocker.",
      "fix": {
        "instructions": "In bitshares-js, replace every SLH-DSA parameter-set value in PublicKeyVariant.js and SignatureVariant.js. 128s MUST be 0x03. 256s MUST be 0x07. Do not use 0x00/0x01 anywhere. Preserve the existing length mapping (32-byte key -> 128s -> pset 0x03; 64-byte key -> 256s -> pset 0x07). For signatures, the pset byte is the first signature byte and selects total size: pset 0x03 -> total 7856 bytes; pset 0x07 -> total 29792 bytes.",
        "concrete_changes": [
          {
            "file": "lib/ecc/src/SignatureVariant.js",
            "replace": "if (pset === 0x00) size = 7856;\nelse if (pset === 0x01) size = 29792;",
            "with": "if (pset === 0x03) size = 7856;\nelse if (pset === 0x07) size = 29792;"
          },
          {
            "file": "lib/ecc/src/PublicKeyVariant.js",
            "replace": "const pset = this.data.length === 32 ? 0x00 : 0x01;",
            "with": "const pset = this.data.length === 32 ? 0x03 : 0x07;",
            "occurrences": 2
          },
          {
            "file": "lib/ecc/src/PublicKeyVariant.js",
            "replace": "len = pset === 0x00 ? 32 : pset === 0x01 ? 64 : 0;",
            "with": "len = pset === 0x03 ? 32 : pset === 0x07 ? 64 : 0;",
            "occurrences": 2
          }
        ],
        "acceptance": [
          "Add a golden-vector test that decodes a core-produced SLH-DSA 128s public key and signature, and a 256s key and signature, using bitshares-js.",
          "Add the inverse test: serialize SLH-DSA keys/signatures in JS and verify byte-identical output to core fixtures.",
          "Run the WP-X3 interop matrix for all SLH-DSA cases."
        ]
      },
      "verification": "After repair, run the JS test suite plus the cross-repo interop matrix (WP-X3). A JS decode of core SLH-DSA fixture must succeed. A core decode of JS SLH-DSA fixture must succeed. No 0x00 or 0x01 parameter-set bytes may appear in any SLH-DSA wire path.",
      "skill": "pqc-js-sdk-audit + pqc-crypto-primitive-audit + cross-leg-integration-audit",
      "blocks_gate": "G1"
    },
    {
      "id": "PQC-AUD-002",
      "title": "bitshares-js cannot decode PQ_SIGNATURE_ABSENT_TAG (0xFF), so it will fail to parse blocks and transactions with empty PQ signatures",
      "severity": "critical",
      "confidence": "high",
      "repo": "litepresence/bitsharesjs",
      "branch": "post-quantum-bitshares",
      "files": [
        {
          "path": "lib/ecc/src/SignatureVariant.js",
          "lines": [
            36,
            51
          ],
          "function": "SignatureVariant.fromBuffer / fromByteBuffer"
        }
      ],
      "evidence": {
        "core": "constexpr uint8_t PQ_SIGNATURE_ABSENT_TAG = 0xFF; ... if ( tag == PQ_SIGNATURE_ABSENT_TAG ) { v = pq_signature_type( PQ_SIGNATURE_ABSENT_TAG, key_ref, {} ); return; }",
        "js_fromBuffer": "const type = buffer[0]; ... return new SignatureVariant(type, key_ref, sig);",
        "js_fromByteBuffer": "const type = b.readUint8(); ... else { throw new Error(`unknown PQ signature tag ${type}`); }",
        "js_constructor": "if (type === SIG_TYPE_MLDSA_65) { throw ... } this.type = type; this.key_ref = key_ref; this.sig = sig;"
      },
      "why_bad": "bitshares-core emits a well-defined absent-signature encoding when the PQ signature field is gated off or empty: tag 0xFF, 32-byte key_ref, and zero signature bytes. This is used in block headers and any gated structure under the current format. bitshares-js has no 0xFF constant and its decoders throw on unknown tags. A JS node or wallet will throw while parsing a valid post-fork block or transaction that contains an absent PQ signature. This breaks block parsing, transaction validation, and any JS-based explorer or wallet.",
      "fix": {
        "instructions": "Add SIG_TYPE_ABSENT = 0xFF to bitshares-js. The constructor must accept type 0xFF only when sig is empty. fromBuffer and fromByteBuffer must recognize 0xFF, read the 32-byte key_ref, read zero signature bytes, and return a SignatureVariant with type 0xFF and empty sig. Serialization paths must round-trip 0xFF. Do not emit 0xFF for non-empty signatures. Do not apply the tag-1 reserved rejection to 0xFF.",
        "concrete_changes": [
          {
            "file": "lib/ecc/src/SignatureVariant.js",
            "add_constants": [
              "const SIG_TYPE_ABSENT = 0xFF;"
            ],
            "constructor": "if (type === SIG_TYPE_MLDSA_65) { throw ... } if (type === SIG_TYPE_ABSENT && sig.length !== 0) { throw new Error('absent signature must have empty sig bytes'); } this.type = type; this.key_ref = key_ref; this.sig = sig;",
            "fromBuffer": "After slicing key_ref and sig, if (type === SIG_TYPE_ABSENT) { if (sig.length !== 0) throw ...; return new SignatureVariant(type, key_ref, Buffer.alloc(0)); }",
            "fromByteBuffer": "const type = b.readUint8(); ... if (type === SIG_TYPE_ABSENT) { const key_copy = b.copy(b.offset, b.offset + KEY_REF_SIZE); b.skip(KEY_REF_SIZE); const key_ref = Buffer.from(key_copy.toBinary(), 'binary'); return new SignatureVariant(type, key_ref, Buffer.alloc(0)); } before the unknown-tag throw."
          }
        ],
        "acceptance": [
          "Add a fixture from core for an absent PQ signature (tag 0xFF, key_ref, no sig). JS fromBuffer must decode it without throwing.",
          "Add a round-trip test: construct SignatureVariant(SIG_TYPE_ABSENT, keyRef, empty), serialize, decode, assert equality.",
          "Run a JS block-header deserialization test using a core-produced block with an absent PQ signature."
        ]
      },
      "verification": "After repair, JS must parse a core block header containing PQ_SIGNATURE_ABSENT_TAG. JS must also produce the same 0xFF encoding when serializing an absent signature. No unknown-tag exception for tag 255.",
      "skill": "pqc-js-sdk-audit + legacy-coexistence-invariance-audit",
      "blocks_gate": "G1"
    },
    {
      "id": "PQC-AUD-003",
      "title": "python-bitshares PQ wire-format selector uses module-global mutable state, causing nondeterministic serialization under concurrency",
      "severity": "medium",
      "confidence": "high",
      "repo": "litepresence/python-bitshares",
      "branch": "post-quantum-bitshares",
      "files": [
        {
          "path": "bitsharesbase/pq/pq_format.py",
          "lines": [
            13,
            22
          ],
          "function": "get_pq_format / set_pq_format / pq_format"
        }
      ],
      "evidence": {
        "global_state": "_current = PQ_FORMAT_LEGACY",
        "context_manager": "previous = set_pq_format(fmt); try: yield finally: set_pq_format(previous)",
        "public_setter": "def set_pq_format(fmt: int) -> int: global _current ..."
      },
      "why_bad": "The active PQ serialization format is stored in a module-level global. Python libraries are commonly used from multiple threads (RPC handlers, exchange adapters, test runners). Two concurrent serialization passes can interleave set_pq_format and restore operations, causing a thread to emit legacy bytes when it intended current bytes, or vice versa. This is a nondeterministic consensus hazard: the same transaction object can serialize differently depending on thread scheduling. It also violates the principle that serialization format should be an explicit, lexically scoped parameter.",
      "fix": {
        "instructions": "Replace the module global with a context-local or thread-local variable. Preserve the public get_pq_format, set_pq_format, and pq_format API. Do not change the default format (legacy). The context manager must restore only the value for the current context, not a global. Add a concurrency test that runs two threads with different pq_format scopes and asserts each thread observes its own format.",
        "recommended_implementation": "from contextvars import ContextVar; _current = ContextVar('pq_format', default=PQ_FORMAT_LEGACY); def get_pq_format(): return _current.get(); def set_pq_format(fmt): if fmt not in (...): raise ValueError; token = _current.set(fmt); return token; @contextmanager def pq_format(fmt): token = _current.set(fmt); try: yield finally: _current.reset(token). Keep a compatibility shim for callers that expect the old return value of set_pq_format if necessary, but prefer token-based reset.",
        "acceptance": [
          "Thread A enters pq_format(CURRENT); thread B enters pq_format(LEGACY). Each thread serializes the same object and asserts its own format is observed. No cross-thread leakage.",
          "Existing serialization tests pass unchanged.",
          "No module-global mutation remains in pq_format.py."
        ]
      },
      "verification": "Run the new concurrency test with high iteration count. Confirm get_pq_format returns the expected value in each thread and after context exit returns to the thread's previous value. Confirm default remains legacy.",
      "skill": "consensus-determinism-audit + composability-interaction-audit",
      "blocks_gate": "G2 (determinism)"
    },
    {
      "id": "PQC-AUD-004",
      "title": "bitshares-js PublicKeyVariant advertises ML-DSA-65 prefix and size but rejects tag 1, producing inconsistent and misleading behavior",
      "severity": "low",
      "confidence": "high",
      "repo": "litepresence/bitsharesjs",
      "branch": "post-quantum-bitshares",
      "files": [
        {
          "path": "lib/ecc/src/PublicKeyVariant.js",
          "lines": [
            11,
            18
          ],
          "function": "constants KEY_TYPE_SIZES / PREFIX_BY_TYPE / TYPE_BY_PREFIX"
        },
        {
          "path": "lib/ecc/src/PublicKeyVariant.js",
          "lines": [
            70,
            75
          ],
          "function": "constructor"
        },
        {
          "path": "lib/ecc/src/PublicKeyVariant.js",
          "lines": [
            93,
            95
          ],
          "function": "fromBuffer"
        }
      ],
      "evidence": {
        "advertised": "KEY_TYPE_SIZES[KEY_TYPE_MLDSA_65] = 1952; TYPE_BY_PREFIX[PREFIX_MLDSA_65] = KEY_TYPE_MLDSA_65;",
        "rejected": "if (type === KEY_TYPE_MLDSA_65) { throw new Error('PublicKeyVariant: reserved tag 1 (ML-DSA-65) must not be used'); }"
      },
      "why_bad": "The prefix map and size table tell callers that BTSMLD65 is a known key type. fromPublicKeyString will route BTSMLD65 to tag 1 and then construct a PublicKeyVariant, which throws. The error message is correct but the data model is internally inconsistent: typeForPrefix does not know tag 1 is reserved. This can cause confusing failures in wallet key import, authority parsing, or interop fixtures, and it makes the code harder to audit against BSIP-137. It is not a consensus bug because the constructor ultimately rejects tag 1, but it is a latent trap.",
      "fix": {
        "instructions": "Choose one of two consistent designs. Preferred: keep ML-DSA-65 as a reserved-but-recognized tag and reject it with a dedicated 'reserved' error as early as typeForPrefix/fromPublicKeyString, before constructing a key object. Ensure KEY_TYPE_SIZES does not imply support. Alternatively, remove BTSMLD65 from TYPE_BY_PREFIX and PREFIX_BY_TYPE entirely if the spec no longer permits the prefix; then unknown-prefix errors will fire. Whichever choice is made, document it and add a test that BTSMLD65 decoding fails with a clear 'reserved, not implemented' error rather than a generic unknown-tag error.",
        "acceptance": [
          "A test asserts that decoding a BTSMLD65 string throws a reserved/not-implemented error, not an unknown-prefix error and not a successful key.",
          "No code path returns a PublicKeyVariant with type 1.",
          "The prefix table and the constructor rejection are consistent and commented."
        ]
      },
      "verification": "Add a unit test for BTSMLD65 decoding. Assert the error class/message. Run the existing PQ key variant tests.",
      "skill": "pqc-protocol-variant-audit + code-elegance-audit",
      "blocks_gate": "none (hardening)"
    }
  ],
  "cross_repo_interop_matrix_required_after_repair": [
    {
      "case": "SLH-DSA-128s public key round-trip (core -> JS -> core)",
      "expected": "byte-identical, pset 0x03"
    },
    {
      "case": "SLH-DSA-256s public key round-trip (core -> JS -> core)",
      "expected": "byte-identical, pset 0x07"
    },
    {
      "case": "SLH-DSA-128s signature round-trip (core -> JS -> core)",
      "expected": "byte-identical, total 7856 bytes, pset 0x03"
    },
    {
      "case": "SLH-DSA-256s signature round-trip (core -> JS -> core)",
      "expected": "byte-identical, total 29792 bytes, pset 0x07"
    },
    {
      "case": "Absent PQ signature (tag 0xFF) block header (core -> JS)",
      "expected": "JS decodes without exception, preserves key_ref and empty sig"
    }
  ],
  "recommended_next_audit_rounds": [
    "Re-run pqc-js-sdk-audit and pqc-python-sdk-audit after PQC-AUD-001/002 to confirm wire-format parity.",
    "Run pqc-crypto-primitive-audit across all three repos for ML-DSA-87 and ML-KEM-1024 parameter correctness.",
    "Run consensus-determinism-audit on core and both SDKs after PQC-AUD-003.",
    "Run replay-soak-audit with the repaired JS/Python decoders against recorded mainnet blocks.",
    "Run test-vacuity-audit on the new golden-vector tests to ensure they assert byte equality, not merely absence of exceptions.",
    "Run cross-leg-integration-audit for hybrid classical+PQ signature paths."
  ],
  "repair_sequence": [
    "1. Fix PQC-AUD-001 in bitshares-js (SLH-DSA pset values).",
    "2. Fix PQC-AUD-002 in bitshares-js (absent tag 0xFF).",
    "3. Fix PQC-AUD-003 in python-bitshares (context-local pq_format).",
    "4. Fix PQC-AUD-004 in bitshares-js (ML-DSA-65 consistency).",
    "5. Rebuild JS and Python, run unit tests, then run WP-X3 interop matrix.",
    "6. Record diffs against the baseline commits above and attach evidence to the audit round JSON."
  ],
  "evidence_manifest": {
    "core_absent_tag_reference": "libraries/protocol/include/graphene/protocol/pq_signature.hpp lines 33-44",
    "core_slhdsa_pset_reference": "libraries/protocol/include/graphene/protocol/pq_signature.hpp lines 46-53",
    "python_slhdsa_pset_reference": "bitsharesbase/pq/variants.py lines 228-232 and 254-263",
    "js_slhdsa_pset_reference": "lib/ecc/src/SignatureVariant.js lines 46-49; lib/ecc/src/PublicKeyVariant.js lines 79-101",
    "js_absent_tag_gap": "lib/ecc/src/SignatureVariant.js lines 39-51 (no 0xFF branch)",
    "python_pq_format_global": "bitsharesbase/pq/pq_format.py lines 13-22"
  },
  "limitations": "This SUMMARY.json is a targeted critical-path audit, not a completed execution of all 49 skills in AUDIT_PLAN.md. It is sufficient to unblock the two G1 interop defects and the determinism hazard. The agentic system should treat the recommended_next_audit_rounds as remaining work and must not mark the full audit plan complete until those skills are run and their JSON evidence is committed."
}



{
  "addendum_to": "SUMMARY.json (BTS-PQ-1 initial critical-path audit)",
  "audit_metadata": {
    "program": "BTS-PQ-1",
    "audit_plan": "tooling/AUDIT_PLAN.md (49 skills)",
    "additional_skills_executed": [
      "test-vacuity-audit",
      "api-surface-audit",
      "pqc-protocol-variant-audit (re-run on test/validation paths)"
    ],
    "auditor_model": "claude-sonnet-4-5-20250929",
    "baseline_commit_core": "a81bd5896904a28e0d529130a81de6b36a24121b",
    "baseline_commit_js": "66450da5e86d8b35530d8fb4bb4945e57addf24d",
    "baseline_commit_python": "c7a926aab14405560f675d23152c4e1b7df6a121",
    "scope": "Targeted follow-up after the initial SUMMARY.json. Only new, high-confidence findings are listed. Findings already reported in SUMMARY.json (PQC-AUD-001..004) are not repeated."
  },
  "summary": {
    "new_findings": 2,
    "severity_breakdown": {
      "critical": 0,
      "high": 0,
      "medium": 1,
      "low": 1
    },
    "note": "These findings do not change the G1 blockers. PQC-AUD-001 and PQC-AUD-002 remain the ship-gate defects. The findings below harden the test suite and the JS envelope-construction API so that the repaired implementation cannot regress silently."
  },
  "findings": [
    {
      "id": "PQC-ADD-001",
      "title": "bitshares-js PQVariant test asserts the wrong SLH-DSA parameter-set byte (0x01) and therefore passes while the implementation violates FIPS 205 wire encoding",
      "severity": "medium",
      "confidence": "high",
      "repo": "litepresence/bitsharesjs",
      "branch": "post-quantum-bitshares",
      "files": [
        {
          "path": "test/ecc/PQVariant.js",
          "lines": [32, 43],
          "function": "round-trips two PQ keys together (authority pq_key_auths)"
        },
        {
          "path": "test/ecc/PQVariant.js",
          "lines": [11, 16],
          "function": "round-trips every canonical key tag through fromBuffer"
        }
      ],
      "evidence": {
        "wrong_pset_in_test": "Buffer.from([0x01]), k2.data, // pset 0x01 = SLH-DSA-256s (64-byte key)",
        "self_consistent_roundtrip": "The test constructs PublicKeyVariant with 64 bytes, the implementation prepends pset 0x01, and fromBuffer reads pset 0x01. The assertion passes because both sides share the same wrong byte.",
        "no_core_fixture": "The test does not decode a core-produced SLH-DSA fixture; it only exercises JS-to-JS round-tripping."
      },
      "why_bad": "This is a test-vacuity defect with respect to the specification. FIPS 205 and bitshares-core define SLH-DSA-256s parameter-set byte as 0x07, not 0x01. The test comment actively documents the wrong value, which will mislead repair agents and future auditors. Because the test only checks internal consistency, it passes on the broken implementation and provides no protection against cross-implementation interop failure. A green test suite therefore overstates conformance.",
      "fix": {
        "instructions": "Replace the hand-rolled SLH-DSA pset literals in the test with values derived from the specification, and add a core-fixture decode assertion. The test must fail when the implementation emits 0x00/0x01 for SLH-DSA.",
        "concrete_changes": [
          {
            "file": "test/ecc/PQVariant.js",
            "replace": "Buffer.from([0x01]), k2.data, // pset 0x01 = SLH-DSA-256s",
            "with": "Buffer.from([0x07]), k2.data, // pset 0x07 = SLH-DSA-256s (FIPS 205)"
          },
          {
            "file": "test/ecc/PQVariant.js",
            "add_test": "it('decodes a core-produced SLH-DSA-256s public key fixture', function () { const coreWire = Buffer.from(CORE_SLH256_KEY_HEX, 'hex'); const pk = PublicKeyVariant.fromBuffer(coreWire); assert.equal(pk.type, 2); assert.equal(pk.data[0], 0x07); }); // CORE_SLH256_KEY_HEX is a 65-byte hex fixture (tag 2 || pset 0x07 || 64-byte key) taken from bitshares-core test data."
          },
          {
            "file": "test/ecc/PQVariant.js",
            "replace_comment": "The round-trip loop must assert that the serialized buffer begins with the spec pset byte, not merely that decode(encode(x)) == x."
          }
        ],
        "acceptance": [
          "The test contains no SLH-DSA pset literal other than 0x03 or 0x07.",
          "A core-produced SLH-DSA fixture is decoded and its pset byte is asserted explicitly.",
          "The test suite goes red if the implementation reverts to 0x00/0x01."
        ]
      },
      "verification": "Run the JS test suite after repair. Temporarily revert the implementation to 0x00/0x01 and confirm the new test fails. Restore the correct implementation and confirm it passes.",
      "skill": "test-vacuity-audit",
      "blocks_gate": "none directly, but must pass before G1 interop sign-off"
    },
    {
      "id": "PQC-ADD-002",
      "title": "bitshares-js SignatureVariant constructor accepts arbitrary-length signature buffers, allowing malformed PQ envelopes to be constructed and serialized",
      "severity": "low",
      "confidence": "high",
      "repo": "litepresence/bitsharesjs",
      "branch": "post-quantum-bitshares",
      "files": [
        {
          "path": "lib/ecc/src/SignatureVariant.js",
          "lines": [21, 27],
          "function": "constructor"
        }
      ],
      "evidence": {
        "constructor": "assert(Buffer.isBuffer(sig), 'SignatureVariant: sig must be a Buffer'); // no length assertion",
        "fromByteBuffer": "size is derived from type and, for SLH-DSA, from the pset byte. A caller can bypass this by constructing directly."
      },
      "why_bad": "The decoder paths enforce exact-size decoding, but the public constructor does not. A wallet or exchange integration can build a SignatureVariant with a 10-byte signature under tag 0 (ML-DSA-87), serialize it, and broadcast an invalid envelope. The receiving side will attempt to read 4627 bytes and either throw or misparse. This is an API-surface inconsistency: the constructor is less strict than the wire decoder. It also makes it harder to reason about invariants because a SignatureVariant object is not guaranteed to represent a valid wire envelope.",
      "fix": {
        "instructions": "Validate the signature length in the constructor against the same tag/pset table used by fromByteBuffer. Reject empty signatures unless the absent-tag path is explicitly implemented (see PQC-AUD-002). Do not silently accept a length that the decoder would reject.",
        "concrete_changes": [
          {
            "file": "lib/ecc/src/SignatureVariant.js",
            "add_in_constructor": "// after type/key_ref/sig type checks and tag-1 rejection: const expected = expectedSignatureLength(type, sig); if (expected !== null && sig.length !== expected) { throw new Error(`SignatureVariant: signature length ${sig.length} does not match tag ${type} (expected ${expected})`); }",
            "helper": "function expectedSignatureLength(type, sig) { if (type === SIG_TYPE_MLDSA_87) return 4627; if (type === SIG_TYPE_HYBRID) return 4692; if (type === SIG_TYPE_SLH_DSA) { if (sig.length < 1) return null; const pset = sig[0]; if (pset === 0x03) return 7856; if (pset === 0x07) return 29792; return null; } return null; } // Apply PQC-AUD-001 pset values here as well."
          },
          {
            "file": "lib/ecc/src/SignatureVariant.js",
            "note": "Keep the helper in the same module so constructor and fromByteBuffer share one source of truth."
          }
        ],
        "acceptance": [
          "new SignatureVariant(0, keyRef, Buffer.alloc(10)) throws.",
          "new SignatureVariant(2, keyRef, Buffer.from([0x07, ...valid64Bytes])) is accepted only when total length matches 29792.",
          "The constructor and fromByteBuffer cannot disagree on accepted lengths."
        ]
      },
      "verification": "Add unit tests for valid and invalid constructor lengths. Run the existing PQVariant tests to ensure no regression.",
      "skill": "api-surface-audit + pqc-protocol-variant-audit",
      "blocks_gate": "none (hardening)"
    }
  ],
  "audit_evidence_format": {
    "skill": "test-vacuity-audit",
    "auditor_model": "claude-sonnet-4-5-20250929",
    "round": 8,
    "baseline_commit_js": "66450da5e86d8b35530d8fb4bb4945e57addf24d",
    "post_commit_js": "66450da5e86d8b35530d8fb4bb4945e57addf24d",
    "timestamp": "2026-12-18T00:00:00Z",
    "checklist": [
      {
        "item": "PQ tests assert cross-implementation golden vectors for SLH-DSA",
        "status": "FAIL",
        "evidence": "test/ecc/PQVariant.js uses JS-generated data and a hand-rolled pset literal 0x01; no core fixture is decoded."
      },
      {
        "item": "PQ envelope constructors validate lengths against the wire table",
        "status": "FAIL",
        "evidence": "SignatureVariant constructor accepts any Buffer length under tag 0."
      }
    ]
  },
  "recommended_repair_order": [
    "1. Apply PQC-AUD-001 (pset values) and PQC-AUD-002 (absent tag) from the initial SUMMARY.json first.",
    "2. Apply PQC-ADD-001 so the JS test suite actually enforces the repaired pset values.",
    "3. Apply PQC-ADD-002 so the JS constructor cannot produce wire bytes that the decoder rejects.",
    "4. Re-run pqc-js-sdk-audit and test-vacuity-audit; attach the updated JSON to the audit round evidence."
  ],
  "limitations": "This addendum covers only two additional skills. The remaining skills in tooling/AUDIT_PLAN.md (side-channel-timing-audit, pqc-wallet-v2-audit, pqc-p2p-transport-audit, pqc-memo-registry-audit, pqc-cbom-inventory, replay-soak-audit, formal-verification-audit, etc.) were not exhaustively executed in this round. Do not mark the full 49-skill plan complete until those skills are run and their JSON evidence is committed."
}