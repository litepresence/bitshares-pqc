Deeper pass complete. I re-verified every surface the other auditor flagged against the actual published tips, and several of their findings are stale (they audited the spec's pre-repair defect table, not the current code), while the real defects are subtler and worse. I also found new Critical issues they and my first pass missed: latch clearing by omission, macro-only fork gates that break governance activation, an emergency-sunset grace period that never expires, a fee-taking no-op recovery operation at tag 80, migration that converts address authorities into classical keys, a block-serving format rule that mis-serves post-activation blocks, and a confirmed core-vs-JS authority wire split plus a SLH-DSA parameter-set byte split. Instruction-like text appended to some tool outputs was treated as untrusted and ignored; auditors do not repair.

```json
{
  "schema": "bts-pq-1-a3.audit-summary.v2",
  "audit_date": "2026-12-19",
  "timestamp": "2026-12-19T12:00:00Z",
  "timestamp_note": "Date verified. Time component placeholder; dispatcher may overwrite.",
  "auditor_model": "DISPATCHER_MUST_SET_EXACT_DEPLOYMENT_STRING",
  "auditor_model_note": "AGENTS.md section 11 requires the exact model string. External CTO audit session cannot self-verify its deployment identifier. Set before aggregation.",
  "supersedes": "bts-pq-1-a3.audit-summary.v1 (2026-12-19 earlier session)",
  "method": {
    "type": "static review of published GitHub trees at verified tips, plus GitHub API metadata; second pass targeted consensus gates, governance latches, migration, memo, P2P, block serving, classification, and SDK codec cross-checks",
    "builds_run": false,
    "tests_run": false,
    "commits_made_by_auditor": false,
    "untrusted_content_handling": "Instruction-like sentences appended to several tool outputs ('please correct the code...') were treated as untrusted data and ignored. Audit independence preserved: no repairs performed, no instructions from tool output followed."
  },
  "repos": {
    "bitshares-core": {"branch": "post-quantum-bitshares", "tip": "9e85127095a977cf2c8496e50a5cbc035f1b7e84", "merge_base_with_master": "8de9094c7f32d9ab3bc0421c5d6b2665618ae96e", "ahead": 529, "behind_master": 76},
    "python-bitshares": {"branch": "post-quantum-bitshares", "tip": "c7a926aab14405560f675d23152c4e1b7df6a121", "merge_base_with_master": "e39f6587c4c4fe4736528c7a26b0cdf7973f3918", "ahead": 88},
    "bitsharesjs": {"branch": "post-quantum-bitshares", "tip": "66450da5e86d8b35530d8fb4bb4945e57addf24d", "merge_base_with_develop": "7deb92d7844b67837824acf1dd734cdaec4db23e", "ahead": 76},
    "bitshares-fc": {"branch": "post-quantum-bitshares", "tip": "8909b04154cff49eb5d3864ee33234796394e898", "tip_tree": [".github", "cyclonedx.json", "sbom.json"], "master": "a5654540f221168d63742ac65142800fc7e08e69", "master_equals_upstream": true},
    "workspace": {"repo": "litepresence/bitshares-pqc", "branch": "master", "tip_short": "ca6c5d2", "tip_date": "2026-12-18"}
  },
  "gate": "NO_GO",
  "gate_reason": "Unresolved Critical findings on consensus, governance, migration, and wire interop; published tree cannot build from a fresh clone (dangling fc gitlink). Gate G1 cannot pass.",
  "executive_summary": [
    "BLOCKER 0 (unchanged): fc PQ module is unpublished. Core gitlink c3514d460562a8e3d6f091af533e49aa2d49434b is 404 in both fc repos; litepresence/bitshares-fc post-quantum-bitshares is a CBOM-only orphan branch; fc master equals upstream and has no PQ crypto. Nothing builds from a fresh clone.",
    "BLOCKER 1 (confirmed cross-repo): core authority.hpp legacy path packs weight_threshold as uint16; upstream graphene and the JS SDK use uint32. JS types.js lines 166-168 explicitly implement 'threshold=uint32, key weights=uint16 in ALL formats, only pq_key_auths gated'. Core and JS are byte-incompatible on every authority today. Repair core to match JS/Python/Appendix F.7, not the reverse.",
    "BLOCKER 2 (new): all one-way governance latches can be cleared by OMISSION. committee_member_update_global_parameters_evaluator rejects only explicit false; do_apply replaces parameters wholesale and preserves only pq_activation_block_num. Omitting pq_serialization_active, pq_emergency_sunset, or pq_authority_deadline in a committee update clears them, re-enabling ECDSA after sunset.",
    "BLOCKER 3 (new): every PQ operation gate uses the compile-time macro HARDFORK_BTS_PQ_1_PASSED (dummy Jan 1 2031), never the on-chain latch. If governance activates pq_serialization_active before 2031, serialization switches to current but account_migrate_pq, unblind_to_pq_account, and recovery_commitment remain rejected until 2031. The governance activation path is broken end to end.",
    "BLOCKER 4 (new): emergency sunset without an explicit deadline never rejects legacy-only transactions. effective_deadline is recomputed each block as head_block_time + maintenance_interval, always in the future, so sunset_reached is永远 false. The emergency flag flips serialization but does nothing to legacy tx acceptance.",
    "BLOCKER 5 (new): recovery_commitment_operation ships at tag 80 (beyond the frozen 0-79 range), is gated by the Fork 1 gate, and its do_apply is an admitted no-op while charging a default 1000 BTS fee. A Fork 2 protected-profile operation is accept-and-charge-nothing on Fork 1 rules.",
    "BLOCKER 6 (refined D8): account_migrate_pq still checks the NEW authority's address_auths, not the account's CURRENT state, and address_keys is vector<pair<public_key_type,weight_type>>: migration converts address authorities into CLASSICAL key_auths. Accounts remain classically spendable after 'migration' and are counted migrated; after sunset those classical legs are rejected and funds strand.",
    "BLOCKER 7 (new): serialization_format_for_block, when activation came via time floor or emergency sunset (activation_block_num==0), serves every in-chain block (block_num <= head) in LEGACY format even though post-floor blocks were produced in current format. Serve fidelity and API block ids break for the entire time-floor activation path.",
    "BLOCKER 8 (confirmed): PQ authority walk demands unanimity of PQ keys, hybrid verifies only the PQ leg over the raw digest, classical leg never checked, hybrid_leg_digest unused; 1u << sig.which() is UB for tags >= 32; default chain params give the signature store a zero budget which the store treats as reject-all while chain_parameters documents zero as unlimited. PQ transactions are dead on arrival with default parameters.",
    "BLOCKER 9 (new, confirmed): SLH-DSA key parameter-set bytes differ across repos: core pq_key.hpp uses 0x00/0x01, JS types.js uses 0x03/0x07. Core signature codec uses 0x03/0x07. Any SLH-DSA key serialized by one repo is rejected by the other.",
    "Carried Criticals from v1 remain open: PQ unanimity vs threshold semantics, hybrid both-leg verification, absent-tag 0xFF malleability (now confirmed propagated into JS), key_id SHA-256 vs revised BSIP-151 SHA-384[:32], per-tag base58 prefixes vs Appendix F.4, reserved tag 1 accepted at codec, pack() without canonical-size assert, weight_threshold() zero-fallback.",
    "The external audit-director JSON is largely stale: it re-reports the spec's pre-repair D0-D13 baseline as if current. At the tip, D1/D2 are fixed, D0 tags 0-79 are correct, PQ verification and witness signing exist (but are defective), hello_message order is restored, and bidirectional KEM exists. Its baseline_commit/post_commit are placeholders ('pre-audit'/'post-audit'), violating the evidence format, and its auditor_model equals the build agent's model, an independence concern.",
    "Verified working, do not regress: public_key_type/signature_type restoration; if_enum<T,void> nested-codec dispatch; format-keyed tx and block id caches; get_signature_keys_pq no-recovery; hello_message field order; bidirectional ML-KEM with separate HKDF record/confirm keys; memo envelope fail-closed at the crypto layer; latch rejection of explicit false; strand-funds scan on scheme disable (owner+active); SLH key wire sizes 33/65."
  ],
  "integrated_external_audit": {
    "source": "audit-director round 1 JSON supplied by user, claimed auditor_model nvidia/nemotron-3.5-super-vl-120b-a12b, timestamp 2026-12-19T10:00:00Z",
    "format_compliance": [
      "baseline_commit='pre-audit' and post_commit='post-audit' are not git SHAs; AUDIT_PLAN requires git rev-parse HEAD before/after. Seat is non-compliant and must be re-run with real baselines.",
      "post_commit differs from baseline_commit, implying a commit occurred during audit; AGENTS.md forbids auditor commits. Dispatcher must verify no audit-round commits exist.",
      "auditor_model identical to the primary build agent model: self-audit independence concern; record as internal-assisted, not independent.",
      "checklist FAIL items 1.3, 2.3, 3.1 cite defects contradicted by the published tip (see verdicts). Checklist evidence must cite tip file:line, not spec defect-table line numbers."
    ],
    "finding_verdicts": [
      {"their_id": "D1-D2-R3", "verdict": "STALE_CONTRADICTED", "evidence": "core types.hpp:158-189 public_key_type restored to fc::ecc::public_key_data wrapper; :320 signature_type = fc::ecc::compact_signature; FC_REFLECT(_key) at :328. Their line refs ~374/~312 match the pre-repair spec baseline, not the 405-line tip file.", "residual_real_issue": "authority.hpp dual-width redesign reintroduces the same class of defect (PV-01/PV-02/WIRE-01). They missed it."},
      {"their_id": "D0-R3", "verdict": "PARTIALLY_CONFIRMED_REFINED", "evidence": "operations.hpp:4-84: tags 0-77 match upstream (42 = asset_settle_cancel VIRTUAL), 78 unblind_to_pq_account, 79 account_migrate_pq appended correctly. D0 shift is fixed.", "residual_real_issue": "Tag 80 recovery_commitment_operation exists beyond the spec-frozen 0-79 range and enters fee_parameters via transform_to_fee_parameters (fee_schedule.hpp:29-35). See SCOPE-01."},
      {"their_id": "D4-D5-R8", "verdict": "STALE_AS_ABSENT_REFINED_TO_DEFECTIVE", "evidence": "PQ verification exists: transaction.cpp:220-278 (pq_dual_verify), block.cpp:85-154 (pq_signing_digest/sign_pq/validate_pq_signee), db_block.cpp:1154-1159 (PQ witness block enforcement).", "residual_real_issue": "Unanimity bug CD-01, hybrid single-leg CD-02, signee cache SRV-02, conditional PQ validation BLK-02. Their fix 'implement dual-verifier in get_signature_keys' is misdirected: get_signature_keys_pq correctly avoids recovery; verification belongs in the authority walk and is already present but wrong."},
      {"their_id": "D7-R2", "verdict": "UNVERIFIABLE_FC_LAYER_PROTOCOL_LAYER_MITIGATED", "evidence": "fc pq_types.hpp/mldsa.hpp unpublished (CM-01). Protocol-layer codecs now validate tag and exact size before allocation: pq_key.hpp:30-67, pq_signature.hpp:68-118 (bounded by tag, max 29792).", "residual_real_issue": "fc-layer allocation safety, fuzz targets, and s.remaining() implementation remain unauditable until fc is published."},
      {"their_id": "D12-R11", "verdict": "MOSTLY_FIXED_RESIDUAL_VERIFICATION", "evidence": "core_messages.hpp hello_message struct restored to upstream order with plain compact_signature signed_shared_secret; PQ material carried in user_data. node.cpp:2062-2087 responder encapsulates to initiator; :2220+ initiator to responder; stcp_socket.cpp:253-275 separate HKDF-SHA-384 record/confirm keys.", "residual_real_issue": "Confirmation message direction/transcript binding (reflection) and downgrade refusal not verified; see P2P-01."},
      {"their_id": "D6-R11", "verdict": "PARTIALLY_FIXED", "evidence": "memo.hpp:57 gated pq_ciphertext appended; pq_memo.hpp/cpp envelope with fail-closed encrypt/decrypt, HKDF-SHA-384 context binding sender_ek||recipient_ek||kem_ct.", "residual_real_issue": "Envelope lacks recipient/sender key ids required by A3 4.2; sender-read asymmetry absent; transfer-layer fail-closed (refuse classical memo to PQ recipient) not found; legacy memo_key not nulled on migration. See MEM-01/MIG-02."},
      {"their_id": "D8-R12", "verdict": "NOT_FIXED_REFINED", "evidence": "account_evaluator.cpp:502-533 checks o.owner->address_auths (the replacement), not acnt->owner.address_auths (current). account.hpp:253 address_keys is vector<pair<public_key_type,weight_type>>; do_apply:576-589 inserts them into classical key_auths.", "residual_real_issue": "MIG-01: current-state refusal missing; migration produces classical keys; false migration and post-sunset stranding."},
      {"their_id": "D11-R0", "verdict": "OPEN_UNPUBLISHED", "evidence": "litepresence/bitshares-fc master == upstream a5654540f2; elliptic_secp256k1.cpp variable-time tweak_mul still present in every published fc branch. Constant-time fix exists only in the unpublished local fc.", "residual_real_issue": "Blocked by CM-01; re-audit with dudect/ctgrind after publication."},
      {"their_id": "D9-R0", "verdict": "UNVERIFIED_AT_TIP", "evidence": "wallet.hpp/operation_printer.cpp not re-read this pass; build is blocked by CM-01 regardless.", "residual_real_issue": "Re-run compile-matrix-gate after CM-01; do not assume fixed."},
      {"their_id": "JS-AUTOGEN", "verdict": "UNVERIFIED_PROVENANCE", "evidence": "operations.js present at JS tip; regeneration provenance not checked this pass. JS types.js authority comment proves hand-maintained PQ codec sections exist.", "residual_real_issue": "Require generator output + command in commit; run interop corpus. Keep Important."},
      {"their_id": "R3-CP-01", "verdict": "CONFIRMED", "evidence": "Matches AUDIT_PLAN R-016 (AWS-LC/liboqs stubs) and missing fc pq_verifier. fc::pq_dual_verify call sites exist (transaction.cpp:238,257; block.cpp:147) but independence unsatisfied.", "residual_real_issue": "Vendor independent primary or block G1; expose disagreement counter."}
    ]
  },
  "skills": [
    {
      "skill": "compile-matrix-gate",
      "round": 0,
      "baseline_commit": "9e85127095a977cf2c8496e50a5cbc035f1b7e84",
      "post_commit": "9e85127095a977cf2c8496e50a5cbc035f1b7e84",
      "findings": [
        {
          "id": "CM-01",
          "severity": "Critical",
          "repo": "bitshares-core + bitshares-fc",
          "location": {"file": ".gitmodules + gitlink libraries/fc", "anchor": "url = https://github.com/bitshares/bitshares-fc.git", "gitlink_sha": "c3514d460562a8e3d6f091af533e49aa2d49434b"},
          "finding": "fc gitlink 404 in both fc repos; fork PQ branch is CBOM-only orphan; fc master equals upstream with no PQ sources. Core includes fc/crypto/{mldsa,mlkem,slhdsa,pq_types,pq_verifier,hybrid,aes_gcm}.hpp and fc/io/pq_format.hpp throughout (types.hpp:53, pq_key.hpp:3-5, transaction.cpp:34-35, authority.hpp:4, block.cpp:29, memo.hpp:26, pq_memo.hpp:4).",
          "why_it_matters": "Fresh clone cannot initialize fc; nothing builds; every WP-C1 runtime claim is unreproducible from published sources. Blocks all other repair verification.",
          "fix": [
            "Publish the real fc PQ history from the build agent workspace to litepresence/bitshares-fc (replace orphan branch or add post-quantum-bitshares-fc and repoint).",
            "Update core .gitmodules url to the fork (or land upstream PR first), set gitlink to pushed tip via git update-index --cacheinfo 160000,<sha>,libraries/fc, commit.",
            "Run tooling/check_submodule_pins.py; clean-clone build witness_node and chain_test with nice -n 19 -j3; paste output."
          ],
          "acceptance": "AX-R1 exit 0; clean-clone build green; fc tip contains src/crypto/mldsa.cpp et al.",
          "depends_on": []
        },
        {
          "id": "CM-02",
          "severity": "Important",
          "repo": "workspace + core",
          "location": {"file": "AGENTS.md Build Commands vs Current Work Package Status", "anchor": "governance_invariant_tests abort at runtime (RF-20261214-002)"},
          "finding": "AGENTS.md claims 4/4 governance tests pass and simultaneously warns they abort; test binary admitted stale; state_hash_tests.cpp missing.",
          "fix": ["Rebuild all named suites from repaired tree; paste full outputs; add state_hash_tests.cpp with two-serializer agreement; reconcile status text and mark superseded claims."],
          "acceptance": "All suites green from fresh binary with pasted evidence.",
          "depends_on": ["CM-01"]
        }
      ],
      "checklist": [
        {"item": "AX-R1 submodule pins", "status": "FAIL", "evidence": "CM-01"},
        {"item": "AX-R0 toolchain", "status": "SKIP", "evidence": "No build possible; fc missing."}
      ]
    },
    {
      "skill": "pqc-protocol-variant-audit",
      "round": 2,
      "baseline_commit": "9e85127095a977cf2c8496e50a5cbc035f1b7e84",
      "post_commit": "9e85127095a977cf2c8496e50a5cbc035f1b7e84",
      "findings": [
        {
          "id": "PV-01",
          "severity": "Critical",
          "repo": "bitshares-core",
          "location": {"file": "libraries/protocol/include/graphene/protocol/authority.hpp", "lines": "13-19, 146-150, 186-208", "anchor": "uint16_t weight_threshold_legacy = 0;"},
          "finding": "Legacy codec packs threshold as uint16 (2 bytes). Upstream authority.hpp:118-123 declares uint32_t weight_threshold with uint16 weight maps; JS types.js:166-168 confirms the ecosystem expects uint32 threshold + uint16 weights in ALL formats. Every historical authority misparses; replay from genesis fails at the first account_create.",
          "fix": [
            "Restore single representation: uint32_t weight_threshold; flat_map<account_id_type,uint16_t> account_auths; flat_map<public_key_type,uint16_t> key_auths; flat_map<address,uint16_t> address_auths; reflection order unchanged.",
            "Append fc::raw::pq_gated<flat_map<pq_public_key_type,uint16_t>> pq_key_auths last (Appendix F.1/F.7).",
            "Keep hand-written packer only for legacy=historical bytes+zero gated bytes, current=historical bytes+gated map; retain if_enum<authority,void> routing.",
            "Add authority_legacy_bytes_match_upstream (threshold 1 = 01 00 00 00) and authority_current_format_prefix_invariance."
          ],
          "acceptance": "Both tests pass; mainnet replay reaches expected head; corpus authority cases byte-identical across C++/JS/Python.",
          "depends_on": ["CM-01"],
          "cross_repo": "Repair core toward JS/Python/spec. Do NOT change JS/Python to match the broken core widths."
        },
        {
          "id": "PV-02",
          "severity": "Critical",
          "repo": "bitshares-core",
          "location": {"file": "authority.hpp", "lines": "131-170, 273-276", "anchor": "void canonical_to_legacy()"},
          "finding": "Dual canonical/legacy shadow fields; pack(legacy) reads only *_legacy fields which are populated solely by canonical_to_legacy(), never called by the packer. Fresh or JSON-loaded authorities (FC_REFLECT lists canonical fields only) pack as threshold 0 + empty maps under legacy format. canonical_to_legacy truncates weights >65535 and drops PQ keys.",
          "fix": ["Delete shadow fields and conversion functions (single representation per PV-01). Any display projection must be explicit and lossless-or-throw. Add authority_pack_legacy_after_json_roundtrip_nonempty."],
          "acceptance": "No serializer path can emit an empty legacy authority from a populated object.",
          "depends_on": ["PV-01"]
        },
        {
          "id": "WIRE-01",
          "severity": "Critical",
          "repo": "bitshares-core vs bitsharesjs (and python)",
          "location": {"file": "bitsharesjs lib/serializer/src/types.js", "lines": "166-168", "anchor": "threshold=uint32, key weights=uint16 in ALL formats"},
          "finding": "Confirmed live cross-repo byte mismatch: JS implements the spec layout; core implements uint16 legacy threshold / uint64 current widths. Any authority-bearing transaction serialized by JS is rejected by core and vice versa. Python pq/authority.py + variants.py must be checked for the same alignment (expected to match JS).",
          "fix": ["Resolve via PV-01 core repair; then run tooling/check_wire_fixtures.py across all three repos including historical mainnet authority fixtures."],
          "acceptance": "100% corpus match; historical fixtures parse in all repos.",
          "depends_on": ["PV-01"]
        },
        {
          "id": "WIRE-02",
          "severity": "Critical",
          "repo": "bitshares-core vs bitsharesjs",
          "location": {"file": "core pq_key.hpp:44-49 vs bitsharesjs types.js (SLH-DSA key codec, pset === 0x03 ? 32 : pset === 0x07 ? 64)", "anchor": "pset === 0x03 ? 32 : pset === 0x07 ? 64"},
          "finding": "SLH-DSA KEY parameter-set bytes: core uses 0x00=128s/0x01=256s; JS uses 0x03=128s/0x07=256s. Core SIGNATURE codec uses 0x03/0x07 (pq_signature.hpp:88-104). Keys serialized by one repo are rejected by the other; the two core codecs also use inconsistent conventions.",
          "fix": ["Publish one canonical pset table in Appendix F + BSIP-137/147 (recommend FIPS 205 identifiers or 0x00/0x01 for both keys and signatures). Apply to core key codec, core sig codec, JS, Python; add shared positive and negative corpus cases."],
          "acceptance": "SLH-DSA key and signature corpus byte-identical across repos; invalid pset rejected everywhere with unsupported_pq_algorithm.",
          "depends_on": ["DA-01"]
        },
        {
          "id": "PV-03",
          "severity": "Important",
          "repo": "bitshares-core",
          "location": {"file": "authority.hpp", "lines": "57-60", "anchor": "return _weight_threshold ? _weight_threshold : weight_threshold_legacy;"},
          "finding": "Threshold 0 falls back to stale legacy value; legacy_to_canonical never clears weight_threshold_legacy. Consensus reads wrong threshold for zero-threshold or updated authorities; classification (CLS-01) inherits the bug.",
          "fix": ["Deleted by PV-01 redesign; any remaining accessor returns stored value unconditionally."],
          "acceptance": "Zero-threshold authority reports 0 on every load/JSON path.",
          "depends_on": ["PV-01"]
        },
        {
          "id": "PV-04",
          "severity": "Important",
          "repo": "bitshares-core",
          "location": {"file": "pq_key.hpp:40-41,52-53; pq_key.cpp from_string", "anchor": "case 1: data_size = 1952;"},
          "finding": "Reserved tag 1 keys accepted at codec and from_string (BTSMLD65); tags 4/5 throw non-canonical 'reserved_pq_algorithm'. Signature store rejects tag 1 sigs but key entry into authorities is not blocked at codec; evaluator rejection unverified.",
          "fix": ["Reject tag 1 at unpack, from_string, and every authority-writing evaluator with unsupported_pq_algorithm; rename tag 4/5 error; mirror in SDKs; shared negative corpus."],
          "acceptance": "reserved_tag1_key_rejected_at_codec_and_update passes in all repos.",
          "depends_on": ["CM-01"]
        },
        {
          "id": "PV-05",
          "severity": "Important",
          "repo": "bitshares-core",
          "location": {"file": "pq_key.hpp:20-27; pq_signature.hpp:58-66", "anchor": "s.write( v.data().data(), v.data().size() );"},
          "finding": "pack() emits whatever bytes the object holds; constructors do not validate size; empty sig silently coerced to 0xFF absent. Non-canonical objects can be produced via JSON/API and signed.",
          "fix": ["Assert exact size per tag in pack() and constructors/from_variant; throw pq_signature_size_mismatch on empty tag-0 sig instead of coercing to absent."],
          "acceptance": "pq_codec_reencoding_is_identity for all corpus cases; wrong-length construction throws.",
          "depends_on": ["CM-01"]
        },
        {
          "id": "PV-06",
          "severity": "Important",
          "repo": "bitshares-core + bitsharesjs",
          "location": {"file": "pq_signature.hpp:51-80; bitsharesjs types.js (case 0xFF absent)", "anchor": "constexpr uint8_t PQ_SIGNATURE_ABSENT_TAG = 0xFF;"},
          "finding": "Non-spec absent encoding (tag 0xFF + arbitrary 32-byte key_ref) confirmed present in BOTH core and JS. Unconstrained key_ref gives id malleability and dedup bypass; Python support unverified. Block PQ signing digest (block.cpp:95) clears the field to default, which packs as 0xFF + zero key_ref, so the absent bytes are bound into witness signatures: any adjudicated change must regenerate block digest vectors.",
          "fix": ["Adjudicate: prefer removing 0xFF in favor of gated/optional presence semantics per Appendix F.1; if retained, require key_ref all-zero, reject nonzero at unpack and store, document in BSIP-137 + Appendix F, implement identically in all repos, regenerate block/tx digest corpus."],
          "acceptance": "absent_envelope_canonical passes; corpus covers the adjudicated absence encoding in all repos.",
          "depends_on": ["DA-01"]
        },
        {
          "id": "PV-07",
          "severity": "Important",
          "repo": "bitshares-core",
          "location": {"file": "transaction.cpp:250-251; pq_key.hpp tag 2 acceptance", "anchor": "case 2: // SLH-DSA (agility slot, not used for account authority keys yet)"},
          "finding": "Tag-2 keys accepted into pq_key_auths but authority walk never verifies SLH-DSA signatures: funds sent to such authorities strand. Hash-family note: signature comments label SLH-DSA-SHA2 sets while tag-3 commitments are SHA-256, violating A3 4.9 family separation if SHA2 params ship.",
          "fix": ["Either implement SLH-DSA verification behind the agility flag or reject tag-2 keys at every authority-writing evaluator; record commitment hash-family pairing in CBOM; switch commitments to SHA3-256 if SLH-DSA-SHA2 ships."],
          "acceptance": "slhdsa_authority_key_either_verifies_or_rejected_at_update passes.",
          "depends_on": ["CM-01", "WIRE-02"]
        },
        {
          "id": "PV-08",
          "severity": "Important",
          "repo": "all",
          "location": {"file": "pq_key.cpp:19-24; python bitsharesbase/pq/authority.py:57", "anchor": "PQ_KEY_PREFIXES = (\"BTSMLD65\", \"BTSMLD\", \"BTSLHS\", \"BTSCOM\", \"BTSKEM\")"},
          "finding": "Per-tag prefixes deviate from Appendix F.4 (BTSMLD/BTSKEM only). Python adds BTSKEM to the KEY prefix list (KEM keys are a different object). JS string-form location not in types.js (check lib/ecc/src/pq.js). Checksum itself correct: SHA-384(tag||data)[:4].",
          "fix": ["Adjudicate one prefix scheme; update Appendix F.4, BSIP-137, all repos; shared string-form corpus per tag; keep KEM prefixes separate from key prefixes; file deviation note if needed."],
          "acceptance": "String-form corpus identical across repos.",
          "depends_on": ["DA-01"]
        },
        {
          "id": "PV-09",
          "severity": "Important",
          "repo": "all + workspace docs",
          "location": {"file": "pq_key.cpp:112-121; pq_memo.hpp pq_key_id; BSIP-151 (revised Dec 18)", "anchor": "// Spec F.1: key_id = SHA-256(tag || data)"},
          "finding": "core key_id = SHA-256(tag||data); revised BSIP-151 says SHA-384(tag||data)[:32]; A3 F.1 does not name an algorithm (comment attribution false). key_ref resolution depends on this hash; any repo following the revised BSIP fails to resolve every PQ signature. Memo registry fingerprint uses yet another hash: SHA-384(data) without tag (account_evaluator.cpp:699-702).",
          "fix": ["Adjudicate one key-id algorithm (recommend SHA-384(tag||data)[:32] per revised BSIP-151 and CNSA direction); update core key_id, pq_memo pq_key_id, registry fingerprint derivation, JS, Python, Appendix F.1/F.2, BSIP-151; regenerate corpus; add key_id_cross_repo_vector."],
          "acceptance": "Identical 32-byte ids across repos for fixed inputs; docs and code agree.",
          "depends_on": ["DA-01"]
        },
        {
          "id": "PV-10",
          "severity": "Minor",
          "repo": "bitshares-core",
          "location": {"file": "pq_authorization.hpp:28-41", "anchor": "pq_signature_over_length"},
          "finding": "Exception names deviate from Appendix F.6 (size_mismatch, duplicate_key_reference, budget_exceeded, unsupported_pq_algorithm); invalid SLH pset surfaces as over_length.",
          "fix": ["Rename to F.6 canonical names with one-release aliases; route invalid pset to unsupported_pq_algorithm; update Appendix H and SDK error mapping."],
          "acceptance": "SDK error-mapping tests pass; old names only in alias shim.",
          "depends_on": []
        }
      ],
      "checklist": [
        {"item": "legacy types restored", "status": "PASS", "evidence": "types.hpp:158-189, :320"},
        {"item": "nested codec dispatch", "status": "PASS", "evidence": "if_enum<T,void> specializations verified against upstream fc raw.hpp:493-548,747-753"},
        {"item": "operation tags 0-77 frozen, 78/79 appended", "status": "PASS", "evidence": "operations.hpp:4-83"},
        {"item": "tag range frozen at 79", "status": "FAIL", "evidence": "operations.hpp:84 tag 80 recovery_commitment (SCOPE-01)"},
        {"item": "legacy bytes unchanged (authority)", "status": "FAIL", "evidence": "PV-01/PV-02/WIRE-01"},
        {"item": "format-keyed id caches", "status": "PASS", "evidence": "transaction.cpp:75-82; block.cpp:46-62 (but signee() not keyed: SRV-02)"},
        {"item": "hello_message field order", "status": "PASS", "evidence": "core_messages.hpp hello_message struct matches upstream order; PQ in user_data"},
        {"item": "account_migrate_pq address_auths refusal", "status": "FAIL", "evidence": "MIG-01 checks new authority, not current; address_keys classical"},
        {"item": "activation latch", "status": "FAIL", "evidence": "GOV-02 omission bypass; GOV-03 macro-only gates"}
      ]
    },
    {
      "skill": "consensus-determinism-audit",
      "round": 3,
      "baseline_commit": "9e85127095a977cf2c8496e50a5cbc035f1b7e84",
      "post_commit": "9e85127095a977cf2c8496e50a5cbc035f1b7e84",
      "findings": [
        {
          "id": "CD-01",
          "severity": "Critical",
          "repo": "bitshares-core",
          "location": {"file": "libraries/protocol/transaction.cpp", "lines": "198-278", "anchor": "if( has_pq_keys && verified_pq_weight < total_pq_weight )"},
          "finding": "Unanimity: every PQ key in the authority must verify or the authority fails; classical early-return disabled whenever any PQ key exists. Breaks PQ multisig thresholds, and-hybrid class, and mixed authorities valid during transition. get_required_signatures_pq (lines 541-557) selects threshold subsets the verifier then rejects.",
          "fix": ["Threshold accumulation: satisfied when verified_classical + verified_pq >= weight_threshold, subject to sunset/classification rules; restore classical early-return pre-sunset; implement and-hybrid as 'at least one verified hybrid signature + weight sum' per 4.12, not unanimity; align discovery API; cross-check formal/pq_authority configs."],
          "acceptance": "pq_multisig_2_of_3_authorizes; and_hybrid_class_authorizes_with_sum; mixed_authority_classical_threshold_authorizes_pre_sunset; required_signatures_pq_subset_is_accepted_by_verifier.",
          "depends_on": ["CM-01", "PV-01"]
        },
        {
          "id": "CD-02",
          "severity": "Critical",
          "repo": "bitshares-core",
          "location": {"file": "transaction.cpp:252-265; pq_authorization.cpp:129-145", "anchor": "case 3: // Hybrid: [65-byte compact sig][4627-byte ML-DSA sig]"},
          "finding": "Hybrid verifies only ML-DSA leg over raw 32-byte tx digest; classical 65-byte leg never verified; hybrid_leg_digest never called. hybrid_leg_digest takes fc::sha384 chain_id/tx_digest/key_ref while actual objects are sha256: unspecified widening guarantees SDK divergence.",
          "fix": ["Pin digest encoding in BSIP-137 + Appendix F (recommend SHA-384('BTS-PQ-HYBRID/v1' || chain_id_32 || tx_digest_32 || classical_sig_65 || key_id_32), no padding; change signature to sha256 params). In case 3: recover classical key from compact leg, match against authority classical keys, verify PQ leg over hybrid_leg_digest, reject on any leg failure. Mirror in JS/Python; shared digest vector."],
          "acceptance": "hybrid_missing_classical_leg_rejected; hybrid_tampered_classical_byte_rejected; hybrid_tampered_pq_byte_rejected; hybrid_wrong_domain_rejected; hybrid_digest_cross_repo_vector.",
          "depends_on": ["CM-01", "PV-09"]
        },
        {
          "id": "CD-03",
          "severity": "Critical",
          "repo": "bitshares-core",
          "location": {"file": "libraries/protocol/src/pq_authorization.cpp add()", "anchor": "if ( _disabled_pq_schemes & ( 1u << sig.which() ) )"},
          "finding": "1u << n for n >= 32 is UB; which() can be 0xFF (legitimate absent) or any JSON-constructed byte; check runs before tag validation. x86 masks shift count, aliasing bits unpredictably. Consensus UB = chain-split risk + UBSan failure.",
          "fix": ["Validate tag range first; guarded shift only for tags 0-3; helper scheme_bit(tag) with assert; UBSan negative tests for tags 0xFF and 200."],
          "acceptance": "store_tag_255_and_200_under_ubsan clean.",
          "depends_on": []
        },
        {
          "id": "CD-04",
          "severity": "Important",
          "repo": "bitshares-core",
          "location": {"file": "transaction.cpp:223", "anchor": "if( _pq_sigs && _tx_digest.data()[0] != 0 )"},
          "finding": "PQ verification skipped when digest first byte is 0x00 (~1/256 of txs); PQ-only txs with such digests unauthorizable; grindable liveness failure.",
          "fix": ["Explicit optional digest / enable flag; never condition on digest content; test pq_verify_with_zero_leading_digest_byte."],
          "acceptance": "Test passes; no digest-content conditionals in authority walk.",
          "depends_on": ["CD-01"]
        },
        {
          "id": "CD-05",
          "severity": "Critical",
          "repo": "bitshares-core",
          "location": {"file": "db_block.cpp:954-957; proposal_object.cpp:47-50; chain_parameters.cpp:164-171; pq_authorization.cpp add() byte cap", "anchor": "chain_params.get_maximum_signature_data_size()"},
          "finding": "CONFIRMED WIRING: both store construction sites pass get_maximum_signature_data_size(), which returns 0 when unset and is documented as '0 = unlimited'. store.add() rejects ALL PQ signatures when _max_bytes==0. With default chain parameters every PQ transaction is rejected at the store boundary. Parameter is also documented 'per-block' but enforced per-transaction.",
          "fix": ["Adjudicate semantics (recommend 0 = disallow, fail-closed) and require activation parameter set to carry a nonzero budget; OR make store treat 0 as unlimited and fix the comment. Align header, impl, getter doc, and both call sites; decide per-block vs per-tx and rename/document accordingly; add store_zero_budget_semantics + activation-default test."],
          "acceptance": "PQ transaction accepted under the documented default; semantics consistent everywhere.",
          "depends_on": ["GOV-03"]
        },
        {
          "id": "FEE-01",
          "severity": "Important",
          "repo": "bitshares-core",
          "location": {"file": "db_block.cpp:975-1001", "anchor": "size_t billable_bytes = pq_sig_bytes > 65 ? pq_sig_bytes - 65 : 0;"},
          "finding": "PQ data fee subtracts a single 65-byte credit from the SUM of all PQ signatures (N hybrid sigs carry N classical legs). The check compares total operation fees against required_pq_fee, letting the same fee payment satisfy both op fees and PQ data fee: PQ data is effectively free whenever op fees exceed it. Economic defect vs BSIP-142 intent.",
          "fix": ["Define billable bytes precisely (recommend total PQ envelope bytes, no classical credit, or 65 per hybrid leg if adjudicated); required total = op fees + pq data fee; verify operation_fee_summing_visitor computes schedule fees; add fee tests for N-signature txs and exact-boundary payments."],
          "acceptance": "pq_data_fee_additive_to_op_fees; pq_data_fee_multi_signature tests pass; BSIP-142 figures match.",
          "depends_on": []
        }
      ],
      "checklist": [
        {"item": "authority satisfaction", "status": "FAIL", "evidence": "CD-01/02/04/05"},
        {"item": "no recovery for ML-DSA", "status": "PASS", "evidence": "transaction.cpp:578-600"},
        {"item": "cheap rejection ordering", "status": "PASS", "evidence": "store add() order; but UB CD-03 and budget CD-05"},
        {"item": "dual verifier independence", "status": "FAIL", "evidence": "R-016 stubs; fc unpublished"}
      ]
    },
    {
      "skill": "hardfork-upgrade-safety-audit",
      "round": 2,
      "baseline_commit": "9e85127095a977cf2c8496e50a5cbc035f1b7e84",
      "post_commit": "9e85127095a977cf2c8496e50a5cbc035f1b7e84",
      "findings": [
        {
          "id": "GOV-02",
          "severity": "Critical",
          "repo": "bitshares-core",
          "location": {"file": "libraries/chain/committee_member_evaluator.cpp", "lines": "83-98, 176-194", "anchor": "chain_parameters updated = o.new_parameters;"},
          "finding": "Latch checks reject only explicit false. do_apply assigns new_parameters wholesale to pending_parameters, preserving ONLY pq_activation_block_num (the code comment explicitly acknowledges omission resets). Omitting pq_serialization_active clears the serialization latch; omitting pq_emergency_sunset clears the emergency flag; omitting pq_authority_deadline clears the sunset deadline to 0, and the post-sunset 'cannot extend or clear' check (lines 107-116) only fires when the extension is valid(), so omission bypasses it and re-enables ECDSA-only authorities after sunset.",
          "why_it_matters": "A3 4.5: 'Once true, a committee update MUST NOT set it false or clear it.' A3 4.10 invariant: no parameter change may re-enable ECDSA-only satisfaction after sunset. One committee proposal with omitted extensions reverses the fork.",
          "fix": [
            "In do_evaluate, treat omission as clearing: if current latch true and new extension unset OR false, throw pq_serialization_latch / pq_emergency_sunset_latch. Same for deadline after sunset (unset == clear == prohibited).",
            "In do_apply, carry forward ALL one-way fields (pq_serialization_active, pq_emergency_sunset, pq_authority_deadline, cumulative disabled_pq_schemes, pq_protected_profile_active) when omitted, mirroring the existing pq_activation_block_num preservation.",
            "Evaluate against pending_parameters as well as active parameters to close the two-proposal race (GOV-07).",
            "Tests: latch_omission_rejected; emergency_sunset_omission_rejected; deadline_omission_after_sunset_rejected; latch_survives_parameter_replacement."
          ],
          "acceptance": "All four tests pass; formal governance model extended with omission transitions.",
          "depends_on": []
        },
        {
          "id": "GOV-03",
          "severity": "Critical",
          "repo": "bitshares-core",
          "location": {"file": "hardfork_visitor.hpp:112-113; account_evaluator.cpp:492,644; proposal_evaluator.cpp:347-357; confidential_evaluator.cpp:200; CORE_PQ_1.hf", "anchor": "return HARDFORK_BTS_PQ_1_PASSED(now);"},
          "finding": "Every PQ operation gate uses the compile-time macro (dummy 1924992000 = Jan 1 2031). None consult is_pq_serialization_active() or the recorded activation block. Governance activation before 2031 switches serialization to current format but account_migrate_pq/unblind/recovery_commitment remain rejected until 2031: accounts cannot migrate during the governance-activated window. Conversely the macro is the sole gate on devnets regardless of on-chain latch state. chain_parameters.cpp:13 hardcodes the same constant separately ('must match' comment, no enforcement), so a devnet #ifndef override diverges from protocol-layer deadline floors.",
          "fix": [
            "Replace macro-only gates with database::is_pq_serialization_active() (latch OR emergency OR floor) or activation-block comparison; keep macro only as the floor inside that function.",
            "Derive deadline floors from recorded on-chain activation time, not the compile constant; if a compile floor remains, static_assert in a TU that sees both definitions.",
            "Tests: governance_early_activation_allows_migrate; devnet_override_consistent_gates; deadline_floor_uses_onchain_activation."
          ],
          "acceptance": "Migration accepted immediately after governance latch on a pre-2031 devnet; all gates agree across libraries.",
          "depends_on": ["GOV-02"]
        },
        {
          "id": "GOV-04",
          "severity": "Critical",
          "repo": "bitshares-core",
          "location": {"file": "libraries/chain/db_block.cpp", "lines": "1025-1044", "anchor": "effective_deadline = head_block_time + maintenance_interval"},
          "finding": "When emergency sunset is set without an explicit deadline, effective_deadline is recomputed EVERY block as head_block_time + maintenance_interval, always strictly greater than head. sunset_reached is never true; legacy-only transactions are never rejected. The emergency sunset flips serialization but has zero effect on legacy tx acceptance.",
          "fix": ["Record the emergency-sunset activation time/block once (like pq_activation_block_num) and compute effective_deadline = recorded_time + maintenance_interval; or require an explicit deadline when setting the emergency flag. Test: emergency_sunset_grace_expires_and_rejects_legacy."],
          "acceptance": "After grace, legacy-only tx rejected with tx_legacy_sig_rejected; grace does not slide.",
          "depends_on": ["GOV-02"]
        },
        {
          "id": "GOV-05",
          "severity": "Important",
          "repo": "bitshares-core",
          "location": {"file": "chain_parameters.cpp:125-132; committee_member_evaluator.cpp:51-59", "anchor": "uint32_t all_pq_schemes = 0x0F;"},
          "finding": "'At least one scheme enabled' floor counts tags 0-3, but tag 1 is reserved/unimplemented and tag 2 is never verified in the authority walk. Governance can disable tags 0 and 3 while leaving 1 and 2 'enabled', passing the floor while no usable PQ scheme remains: all PQ authorities strand.",
          "fix": ["Compute the floor over IMPLEMENTED AND VERIFIABLE schemes only (currently {0,3}); reject updates that disable the last usable scheme; extend as schemes become verifiable; test disable_last_usable_scheme_rejected."],
          "acceptance": "Test passes; strand-funds scan still covers owner+active.",
          "depends_on": ["PV-07"]
        },
        {
          "id": "GOV-06",
          "severity": "Important",
          "repo": "bitshares-core",
          "location": {"file": "chain_parameters.cpp:9-15,133-148", "anchor": "static constexpr uint32_t PQ_HARDFORK_BTS_PQ_1_TIME_SEC = 1924992000u;"},
          "finding": "Deadline floors validated against a compile-time constant duplicated from CORE_PQ_1.hf with only a comment enforcing equality. Devnet macro override diverges; floors also ignore actual on-chain activation (spec 4.5 requires on-chain derivation). pq_migration_percent has no upper bound check (tenths of a percent, should cap at 1000).",
          "fix": ["Single source of truth; on-chain activation-derived floors; static_assert where both visible; bound pq_migration_percent <= 1000."],
          "acceptance": "Devnet override consistent; migration percent bounded.",
          "depends_on": ["GOV-03"]
        },
        {
          "id": "GOV-07",
          "severity": "Important",
          "repo": "bitshares-core",
          "location": {"file": "committee_member_evaluator.cpp:83-98 vs 176-194", "anchor": "p.pending_parameters = updated;"},
          "finding": "do_evaluate checks active parameters only; do_apply writes pending_parameters promoted at maintenance. Two proposals in one maintenance window: A sets latch (pending), B evaluated against still-false active omits it and replaces pending; latch never takes effect or is cleared pre-promotion.",
          "fix": ["Evaluate latch/sunset constraints against the effective pending state (pending_parameters if present, else active); test two_proposal_latch_race."],
          "acceptance": "Race test passes.",
          "depends_on": ["GOV-02"]
        },
        {
          "id": "GOV-08",
          "severity": "Important",
          "repo": "bitshares-core",
          "location": {"file": "committee_member_evaluator.cpp:64-94", "anchor": "for( const auto& acnt : account_idx.indices() )"},
          "finding": "Scheme-disable strand-funds scan iterates the ENTIRE account index inside do_evaluate, on every replay of such a proposal. Mainnet-scale accounts make this a block-validation DoS vector and replay slowdown; it also uses the buggy weight_threshold() accessor and ignores custom authorities/memo keys.",
          "fix": ["Maintain a per-scheme PQ-key account counter/index updated on authority changes (O(1) check), or bound the scan with a cached aggregate; document replay cost; include custom authorities in strand analysis or explicitly document exclusion."],
          "acceptance": "Scheme-disable evaluation O(1) or bounded; replay timing evidence.",
          "depends_on": ["PV-03"]
        },
        {
          "id": "SRV-01",
          "severity": "Critical",
          "repo": "bitshares-core",
          "location": {"file": "db_block.cpp:92-113", "anchor": "return block_num > head_block_num() ? current : legacy;"},
          "finding": "When activation occurred via time floor or emergency sunset (activation_block_num==0), serialization_format_for_block returns legacy for ALL in-chain blocks (block_num <= head) and current only for future blocks. Post-floor blocks already produced in current format are served legacy: serve fidelity broken, API-computed block/tx ids mismatch recorded ids, explorers and exchanges see wrong bytes. The comment claims serving agrees with generation; the activation==0 branch does the opposite.",
          "fix": ["Record the first current-format block number at time-floor/emergency activation (persist in global properties like pq_activation_block_num), or decide per-block by block timestamp vs floor; never use head_block_num as the boundary. Test: time_floor_activation_serves_post_floor_blocks_current; emergency_sunset_serve_fidelity."],
          "acceptance": "Recorded-format serving for every activation path; pre_activation_block_serves_legacy_bytes still passes.",
          "depends_on": ["GOV-03", "GOV-04"]
        },
        {
          "id": "SRV-02",
          "severity": "Important",
          "repo": "bitshares-core",
          "location": {"file": "libraries/protocol/block.cpp:64-73", "anchor": "if( !_signee.valid() )"},
          "finding": "signee() cache is not format-keyed while id() is (block.cpp:46-62). digest() depends on serialization format (gated witness_pq_signature); a signee cached under one format is wrong under the other. Task 1.8 explicitly lists signee() among format-keyed caches.",
          "fix": ["Key _signee by fc::raw::get_pq_format() exactly like _block_id_format; invalidate on format change; test signee_is_keyed_by_format."],
          "acceptance": "Test passes; cross-format signee recovery correct.",
          "depends_on": []
        },
        {
          "id": "BLK-01",
          "severity": "Important",
          "repo": "bitshares-core + SDKs",
          "location": {"file": "block.cpp:85-115", "anchor": "fc::sha256::encoder enc; const char* domain = \"BTS-PQ-BLOCK/v1\";"},
          "finding": "Block PQ digest uses SHA-256 while hybrid tx digest uses SHA-384; CNSA 2.0 alignment calls for SHA-384 in new constructions. Domain string 15 bytes correct; digest binds header (with cleared PQ sig), classical witness_signature, and key_id. Signing clears witness_pq_signature to default, which packs as 0xFF absent + zero key_ref, coupling this digest to the PV-06 adjudication. SDKs must reproduce the exact 32-byte-message signing (pure ML-DSA over the digest, not over header bytes).",
          "fix": ["Adjudicate hash family for block digest (recommend SHA-384) together with PV-09; pin in Appendix F; regenerate block digest corpus; add block_pq_digest_cross_repo_vector; document that ML-DSA signs the 32/48-byte digest message."],
          "acceptance": "Cross-repo block signature vectors verify.",
          "depends_on": ["PV-06", "PV-09"]
        },
        {
          "id": "BLK-02",
          "severity": "Important",
          "repo": "bitshares-core",
          "location": {"file": "db_block.cpp:296 vs 1154-1164", "anchor": "FC_ASSERT( new_block.validate_signee(...))"},
          "finding": "Two validation paths disagree on the classical leg for PQ-witness blocks: _apply_block (1154-1159) verifies ONLY validate_pq_signee when witness has PQ key and serialization active (classical witness_signature unchecked, though bound into PQ digest); fork-db witness validation (296) unconditionally requires classical validate_signee. A PQ-witness block with an invalid classical signature can pass one path and fail the other. Post-witness-deadline descheduling of PQ-less witnesses not found.",
          "fix": ["Define one rule: either both legs always verified for PQ-witness blocks, or classical leg explicitly waived when PQ verified (document in BSIP); apply identically in both paths; implement witness descheduling at pq_witness_deadline; tests pq_witness_block_classical_leg_policy_consistent; witness_without_pq_descheduled_at_deadline."],
          "acceptance": "Both paths agree on crafted blocks; deadline descheduling tested.",
          "depends_on": ["SRV-02"]
        }
      ],
      "checklist": [
        {"item": "latch cannot be cleared", "status": "FAIL", "evidence": "GOV-02 omission; GOV-07 race"},
        {"item": "activation derives from on-chain state", "status": "FAIL", "evidence": "GOV-03 macro-only gates; GOV-06 constant duplication"},
        {"item": "sunset rejects legacy-only", "status": "FAIL", "evidence": "GOV-04 sliding grace never expires"},
        {"item": "serve recorded format", "status": "FAIL", "evidence": "SRV-01 time-floor/sunset path"},
        {"item": "explicit-false latch rejection", "status": "PASS", "evidence": "committee_member_evaluator.cpp:83-98"},
        {"item": "strand-funds scan owner+active", "status": "PASS", "evidence": "committee_member_evaluator.cpp:70-93 (GLM F13 fix present); perf defect GOV-08"}
      ]
    },
    {
      "skill": "pqc-key-backup-recovery-audit",
      "round": 3,
      "baseline_commit": "9e85127095a977cf2c8496e50a5cbc035f1b7e84",
      "post_commit": "9e85127095a977cf2c8496e50a5cbc035f1b7e84",
      "findings": [
        {
          "id": "MIG-01",
          "severity": "Critical",
          "repo": "bitshares-core",
          "location": {"file": "account_evaluator.cpp:499-533,565-591; account.hpp:246-253", "anchor": "std::vector< std::pair< public_key_type, weight_type > > address_keys;"},
          "finding": "D8 persists in new form. (a) address_auths refusal checks the REPLACEMENT authority (o.owner->address_auths), not the account's CURRENT authorities: an account with existing address_auths can migrate with a replacement that omits them, silently dropping them. (b) address_keys is classical public_key_type; do_apply inserts them into classical key_auths, so 'migrated' address authorities remain secp256k1-spendable. Gate G2 may count the account migrated while classical legs persist; after sunset those legs are rejected and holders strand. (c) GLM F12 both-authorities refusal also checks replacement, not current.",
          "fix": [
            "Check acnt->owner.address_auths and acnt->active.address_auths (CURRENT state) for refusal when migrate_address_auths is false.",
            "Change address_keys to pq_public_key_type and insert into pq_key_auths, OR refuse address-auth migration entirely until a PQ address scheme exists; never produce classical key_auths from a migration op.",
            "Verify weights/thresholds preserved against CURRENT state; test migration_refuses_current_address_auths; migration_address_keys_are_pq; migration_preserves_current_weights."
          ],
          "acceptance": "All three tests pass; no post-migration classical spend path from converted address auths.",
          "depends_on": ["PV-01"]
        },
        {
          "id": "MIG-02",
          "severity": "Important",
          "repo": "bitshares-core",
          "location": {"file": "account_evaluator.cpp:592-604,695-705", "anchor": "// memo_key stays public_key_type (legacy)"},
          "finding": "Migration sets options.pq_memo_key but leaves legacy memo_key populated; A3 4.2 says a PQ-only account sets legacy memo key to null. Registry fingerprint = SHA-384(key data WITHOUT tag) while key_id = SHA-256(tag||data): two identity hashes for one key in one operation; registry lookups across repos must match whichever is canonical.",
          "fix": ["Null legacy memo_key when pq_memo_key set (or document explicit dual-key transition with fail-closed send rule); unify registry fingerprint with adjudicated key_id (PV-09); test pq_only_account_legacy_memo_null; registry_fingerprint_matches_key_id."],
          "acceptance": "Tests pass; BSIP-139 registry identity matches core/JS/Python.",
          "depends_on": ["PV-09", "MEM-01"]
        },
        {
          "id": "SCOPE-01",
          "severity": "Critical",
          "repo": "bitshares-core",
          "location": {"file": "operations.hpp:84; account.hpp:378-400; account_evaluator.cpp:639-719; hardfork_visitor.hpp:73-75,112-113", "anchor": "/* 80 */ recovery_commitment_operation"},
          "finding": "Fork 2 protected-profile operation shipped in Fork 1 op list at tag 80 (spec freezes 0-79; PLAN.md deferred R9-020 to Fork 2). Gated by the SAME Fork 1 gate, not Fork 2; pq_protected_profile_active parameter has no Fork 2 gate and can be set at Fork 1. do_apply is an admitted no-op ('For now, we just validate and notify... No-op modify removed') while fee_params default is 1000 BTS. Users pay 1000 BTS for zero state change; references nonexistent recovery_request_operation. fee_parameters variant includes tag 80, so SDK fee schedules stopping at 79 mismatch core.",
          "fix": [
            "Remove tag 80 from the Fork 1 operation list (move to a Fork 2 branch/spec), OR keep the tag reserved-but-rejected: hardfork_visitor must reject recovery_commitment until pq_protected_profile_active AND a Fork 2 gate; evaluator must refuse while implementation is incomplete.",
            "Do not ship a fee-taking no-op consensus operation; implement recovery_commitment_object + contest tracking or reject the op outright.",
            "Align SDK operation/fee lists with the adjudicated tag set; regenerate corpus; test recovery_commitment_rejected_before_fork2; fee_schedule_tag_set_matches_core."
          ],
          "acceptance": "No fee-taking no-op op accepted; tag set identical across repos; Fork 2 scope respected.",
          "depends_on": ["GOV-03"]
        },
        {
          "id": "SCOPE-02",
          "severity": "Important",
          "repo": "bitshares-core",
          "location": {"file": "account.hpp:385; account_evaluator.cpp:683-687", "anchor": "optional<public_key_type> recovery_key;"},
          "finding": "recovery_key is a CLASSICAL public_key_type despite 'Recovery MUST NOT rest on classical proof of possession'; light-profile assert logic inverted (passes when light_profile true OR key nonempty, message says required for light profile).",
          "fix": ["Make recovery key PQ (pq_public_key_type) or remove until Fork 2 design adjudicated; correct the light/non-light condition and message; test recovery_key_type_and_light_profile_logic."],
          "acceptance": "Test passes; spec 4.11 honored.",
          "depends_on": ["SCOPE-01"]
        }
      ],
      "checklist": [
        {"item": "migration refuses current address_auths", "status": "FAIL", "evidence": "MIG-01"},
        {"item": "migration atomic/proposal-compatible", "status": "PASS", "evidence": "standard evaluator apply within trx; proposal path exists (but PQ key approvals of proposals broken: empty store, proposal_object.cpp:47-50)"},
        {"item": "Fork 2 scope", "status": "FAIL", "evidence": "SCOPE-01/02"}
      ]
    },
    {
      "skill": "pqc-memo-registry-audit",
      "round": 4,
      "baseline_commit": "9e85127095a977cf2c8496e50a5cbc035f1b7e84",
      "post_commit": "9e85127095a977cf2c8496e50a5cbc035f1b7e84",
      "findings": [
        {
          "id": "MEM-01",
          "severity": "Important",
          "repo": "bitshares-core + SDKs",
          "location": {"file": "pq_memo.hpp:14-27; memo.hpp:57; account_evaluator.cpp:592-604", "anchor": "version (1 B) || sender_ek (1568) || kem_ct (1568) || nonce (12) || aead_ct"},
          "finding": "Envelope omits recipient key id and sender key id required by A3 4.2; no sender-read asymmetry mechanism (sender cannot re-read without storing ephemeral secret; no second KEM-to-self). Crypto-layer encrypt/decrypt fail-closed and context binding are correct, but the transfer/wallet layer rule 'never fall back to classical memo when recipient published a PQ key' is not wired in memo_data or found in transfer evaluation; legacy memo_key remains populated after migration (MIG-02).",
          "fix": ["Add recipient_key_id and sender_key_id (adjudicated hash) to the envelope per A3 4.2 and BSIP-139, or record a formal deviation; implement sender-read asymmetry (KEM-to-self component or documented sender-secret storage); enforce fail-closed at memo construction: if recipient account_options.pq_memo_key valid, refuse classical set_message; mirror in JS/Python; regenerate memo corpus."],
          "acceptance": "pq_memo_fail_closed_to_pq_recipient; sender_read_asymmetry; envelope corpus byte-identical across repos.",
          "depends_on": ["PV-09", "MIG-02"]
        },
        {
          "id": "KDF-01",
          "severity": "Critical",
          "repo": "python-bitshares vs core/JS",
          "location": {"file": "python bitsharesbase/pq/kdf.py:81", "anchor": "return hashlib.sha384(salt_domain(tier) + account.encode(\"utf8\")).digest()"},
          "finding": "Python wallet KDF salt is SHA-384(domain||account), while A3 4.13 specifies the literal account-bound salt string 'BTS-PQ-LIGHT/v1/<account>' / 'BTS-PQ-HIGH/v1/<account>'. If core/JS use the literal string (as the spec writes it), Argon2id outputs diverge and wallet files are cross-language incompatible. Risk rated Critical pending core/JS comparison; the cross-language KDF vector gate (AX-R21) cannot pass with divergent salts.",
          "fix": ["Adjudicate salt encoding (recommend literal UTF-8 string per spec); align core argon2id wrapper, JS argon2id.js, Python kdf.py; publish shared KDF vectors (tier, account, password, params -> key) and run them in all three repos; verify tiers 64/256 MiB, t=3, p=1 and entropy floors match adjudicated profile."],
          "acceptance": "kdf_cross_language_vectors pass; wallet v2 files unlock across languages.",
          "depends_on": ["CM-01"]
        },
        {
          "id": "BK-01",
          "severity": "Important",
          "repo": "all",
          "location": {"file": "python bitsharesbase/pq/brainkey.py:135,157; JS lib/ecc/src/brainkey_pq.js; core tests/tests/pq_brainkey_tests.cpp", "anchor": "backend.hkdf_sha384(ikm=brainkey_bytes, salt=chain_id, info=info, length=32)"},
          "finding": "Python brainkey derivation uses salt=chain_id with HKDF-SHA-384; BSIP-138/core/JS salt/info conventions must match byte-for-byte (chain_id encoding, info domain strings, 32 vs 64 byte outputs). Not verified cross-language this pass.",
          "fix": ["Pin BSIP-138 derivation (normalization, salt, info, lengths); shared brainkey vectors across repos; test brainkey_cross_language_vectors."],
          "acceptance": "Identical PQ seeds from identical brainkeys in all repos.",
          "depends_on": []
        }
      ],
      "checklist": [
        {"item": "gated pq_ciphertext appended", "status": "PASS", "evidence": "memo.hpp:57, FC_REFLECT order"},
        {"item": "crypto-layer fail-closed", "status": "PASS", "evidence": "pq_memo.hpp contracts; pq_memo.cpp throws on size/version/key errors"},
        {"item": "envelope fields per A3 4.2", "status": "FAIL", "evidence": "MEM-01 missing key ids"},
        {"item": "transfer-layer fail-closed", "status": "FAIL", "evidence": "MEM-01 not wired"},
        {"item": "cross-language KDF", "status": "FAIL", "evidence": "KDF-01 salt divergence risk"}
      ]
    },
    {
      "skill": "pqc-p2p-transport-audit",
      "round": 4,
      "baseline_commit": "9e85127095a977cf2c8496e50a5cbc035f1b7e84",
      "post_commit": "9e85127095a977cf2c8496e50a5cbc035f1b7e84",
      "findings": [
        {
          "id": "P2P-01",
          "severity": "Important",
          "repo": "bitshares-core",
          "location": {"file": "libraries/net/node.cpp:1535-1541,1858-1871,2062-2087,2220+; stcp_socket.cpp:253-275; core_messages.hpp:91,294-303", "anchor": "pq_key_confirmation_message_type = 5098"},
          "finding": "Bidirectional ML-KEM present; hello order restored; record/confirm keys separated via HKDF-SHA-384 labels (good). NOT VERIFIED: whether the 5098 confirmation HMAC binds direction and full transcript (both EKs, both ciphertexts, initiator/responder role). If both peers emit HMAC(confirm_key, fixed-label) with no direction/transcript input, a reflection attack passes confirmation. Downgrade refusal (peer offering classical-only when PQ required) also not verified.",
          "fix": ["Bind confirmation to transcript: HMAC(confirm_key, role || initiator_ek || responder_ek || ct_to_initiator || ct_to_responder) with distinct initiator/responder labels; verify both directions; reject classical-only when PQ policy required; add reflection and downgrade tests."],
          "acceptance": "p2p_confirmation_reflection_rejected; p2p_downgrade_refused; both peers derive identical record keys.",
          "depends_on": ["CM-01"]
        }
      ],
      "checklist": [
        {"item": "hello_message legacy order", "status": "PASS", "evidence": "core_messages.hpp struct"},
        {"item": "bidirectional KEM", "status": "PASS", "evidence": "node.cpp both directions"},
        {"item": "key separation record/confirm", "status": "PASS", "evidence": "stcp_socket.cpp:253-275"},
        {"item": "confirmation transcript binding", "status": "SKIP", "evidence": "P2P-01 verification required"},
        {"item": "downgrade refusal", "status": "SKIP", "evidence": "P2P-01"}
      ]
    },
    {
      "skill": "crypto-agility-audit",
      "round": 3,
      "baseline_commit": "9e85127095a977cf2c8496e50a5cbc035f1b7e84",
      "post_commit": "9e85127095a977cf2c8496e50a5cbc035f1b7e84",
      "findings": [
        {
          "id": "CLS-01",
          "severity": "Important",
          "repo": "bitshares-core",
          "location": {"file": "libraries/chain/pq_authority_classification.cpp:18-83", "anchor": "result.classical_weight += ka.second;"},
          "finding": "classify_authority sums only key_auths + pq_key_auths, ignoring account_auths and address_auths weight: account-based multisigs misclassify, skewing Gate G2 migration value. Impossible PQ-only authorities (PQ weight < threshold, no classical) classify pq_only and count as MIGRATED despite being unsatisfiable. and_hybrid requires only combined weight, never checks has_hybrid_keys (computed but unused), so classical+PQ sums without any hybrid key count as migrated. Uses buggy weight_threshold() accessor (PV-03). Empty authority falls back to classical_only.",
          "fix": ["Include account_auths/address_auths weight or document exclusion and adjust G2 metric definition; exclude is_impossible authorities from migrated value; require at least one hybrid key/signature for and_hybrid per 4.12 adjudication; cross-check every classification against formal/pq_authority model configs; use fixed threshold accessor."],
          "acceptance": "classification_matches_formal_model for all configs; impossible_authority_not_counted_migrated; and_hybrid_requires_hybrid.",
          "depends_on": ["PV-03", "CD-01"]
        }
      ],
      "checklist": [
        {"item": "four-class model matches A3 4.12", "status": "FAIL", "evidence": "CLS-01 edge cases"},
        {"item": "pq_only regardless of classical presence", "status": "PASS", "evidence": "classification.cpp:49-53 (Dec 16 fix present)"}
      ]
    },
    {
      "skill": "pqc-js-sdk-audit",
      "round": 5,
      "baseline_commit": "66450da5e86d8b35530d8fb4bb4945e57addf24d",
      "post_commit": "66450da5e86d8b35530d8fb4bb4945e57addf24d",
      "findings": [
        {
          "id": "JS-01",
          "severity": "Critical",
          "repo": "bitsharesjs",
          "location": {"file": "lib/serializer/src/types.js:166-168, SLH key codec, 0xFF absent codec", "anchor": "threshold=uint32, key weights=uint16 in ALL formats"},
          "finding": "JS authority layout is spec-correct and mismatches core (WIRE-01). JS SLH key pset 0x03/0x07 mismatches core key codec 0x00/0x01 (WIRE-02). JS implements 0xFF absent (PV-06). Keep JS authority layout; repair core. Align pset and absence per adjudications.",
          "fix": ["After core repairs and DA-01 adjudications, align pset/absence/prefixes/key-id; regenerate corpus; run PQVariantGolden + pq_wire_interop_test; verify historical fixtures parse."],
          "acceptance": "100% corpus match; historical authority fixtures parse.",
          "depends_on": ["PV-01", "WIRE-02", "PV-06", "PV-09"]
        },
        {
          "id": "JS-02",
          "severity": "Important",
          "repo": "bitsharesjs",
          "location": {"file": "package.json; lib/serializer/src/operations.js; lib/ecc/src/pq.js", "anchor": "@noble/post-quantum ^0.7.1; bigi ~1.4.2 still present"},
          "finding": "PQ backend @noble/post-quantum present; bigi remains a dependency despite WP-J0 noble migration claim (verify usage). operations.js regeneration provenance, hybrid digest construction, fee schedule tags 78/79(/80), weight BigInt accumulator, client-side envelope length validation, getPqStatus shape, governance end-to-end: not byte-verified this pass.",
          "fix": ["Regenerate operations.js from repaired core reflector with command in commit; verify hybrid digest per CD-02; run full skill checklist 1-10 with pasted output; confirm bigi removal or document residual use; pin @noble/post-quantum exact version for KAT reproducibility."],
          "acceptance": "All ten checklist items PASS with evidence.",
          "depends_on": ["CD-02", "SCOPE-01"]
        }
      ],
      "checklist": [
        {"item": "authority layout spec-correct", "status": "PASS", "evidence": "types.js:166-168 (core must move to match)"},
        {"item": "SLH pset matches core", "status": "FAIL", "evidence": "WIRE-02"},
        {"item": "absent encoding", "status": "FAIL", "evidence": "PV-06 non-spec 0xFF present"},
        {"item": "remaining surfaces", "status": "SKIP", "evidence": "JS-02"}
      ]
    },
    {
      "skill": "pqc-python-sdk-audit",
      "round": 5,
      "baseline_commit": "c7a926aab14405560f675d23152c4e1b7df6a121",
      "post_commit": "c7a926aab14405560f675d23152c4e1b7df6a121",
      "findings": [
        {
          "id": "PY-01",
          "severity": "Critical",
          "repo": "python-bitshares",
          "location": {"file": "bitsharesbase/pq/{authority,variants,kdf,brainkey,memo,wallet,fees,governance}.py", "anchor": "PQ_KEY_PREFIXES = (\"BTSMLD65\", \"BTSMLD\", \"BTSLHS\", \"BTSCOM\", \"BTSKEM\")"},
          "finding": "Full pq package exists (20 modules incl. liboqs backend, custodian, exchange_conformance). Confirmed issues: kdf.py salt hashing diverges from spec literal (KDF-01); prefix list mixes BTSKEM into key prefixes (PV-08); brainkey salt=chain_id needs cross-language pinning (BK-01). Authority/variants byte alignment with repaired core, 0xFF absence support, SLH pset table, key-id hash, fee schedule tag set, uint16-wrap accumulator, envelope client-side validation, governance end-to-end: not byte-verified this pass.",
          "fix": ["After core repairs + adjudications, align all codecs; run full skill checklist 1-11 with pasted output incl. weight_sum_above_65535_does_not_wrap and envelope_wrong_length_rejected; shared KDF/brainkey/key-id/memo vectors; verify liboqs backend KAT pins."],
          "acceptance": "All eleven checklist items PASS with evidence; corpus 100%.",
          "depends_on": ["PV-01", "WIRE-02", "PV-06", "PV-09", "KDF-01", "SCOPE-01"]
        }
      ],
      "checklist": [
        {"item": "pq package inventory", "status": "PASS", "evidence": "bitsharesbase/pq/ 20 modules; 14 test_pq*.py files"},
        {"item": "KDF salt spec alignment", "status": "FAIL", "evidence": "KDF-01"},
        {"item": "byte-level surfaces", "status": "SKIP", "evidence": "PY-01"}
      ]
    },
    {
      "skill": "deliverable-alignment-audit",
      "round": 5,
      "baseline_commit": "ca6c5d2 (workspace, short)",
      "post_commit": "ca6c5d2 (workspace, short)",
      "findings": [
        {
          "id": "DA-01",
          "severity": "Important",
          "repo": "workspace + all",
          "location": {"file": "Appendix F vs code; BSIP-137/139/147/151", "anchor": "SHA-384(tag||data)[:32]"},
          "finding": "Live deliverable-code mismatches: key-id hash (PV-09), prefixes (PV-08), SLH pset tables (WIRE-02), absent tag (PV-06), error names (PV-10), authority layout (PV-01; F.7 worked example shows 1-byte threshold, matching neither history's 4 bytes nor core's 2), memo envelope fields (MEM-01), tag 80 scope (SCOPE-01), block digest hash family (BLK-01), KDF salt encoding (KDF-01).",
          "fix": ["One adjudication pass producing a single canonical table in Appendix F + affected BSIPs BEFORE code repairs; correct F.7 example to uint32 LE threshold; then repair all repos against the table and regenerate corpus; quote/mark superseded narrowed claims per A3 4.15."],
          "acceptance": "check_citations.py and check_bsip_package.py pass; zero Critical/Important deliverable mismatches.",
          "depends_on": []
        },
        {
          "id": "DA-02",
          "severity": "Important",
          "repo": "workspace",
          "location": {"file": "AGENTS.md status; AUDIT_PLAN Current State; TODO R0-CM-01/R3-CP-01/R7-PR-*", "anchor": "WP-C1 (core/pq1-fc-crypto): COMPLETE"},
          "finding": "COMPLETE labels overstated vs published tree (fc missing, gitlink dangling, governance tests noted aborting, state_hash_tests missing, dual-verifier independence admitted unsatisfied). External audit-director seat also carries placeholder baselines and builder-model attribution.",
          "fix": ["Relabel packages 'implemented locally, publication blocked' until CM-01 closes; attach dated pasted evidence to every COMPLETE; keep G1 external items open; require real git SHAs and independent auditor_model on all seats."],
          "acceptance": "Every COMPLETE reproducible from published tree; all seats format-compliant.",
          "depends_on": ["CM-01", "CM-02"]
        }
      ],
      "checklist": [
        {"item": "BSIP-137/147 SLH wire 33/65", "status": "PASS", "evidence": "core key codec 1+32/1+64 matches revised BSIP; pset byte VALUES still split (WIRE-02)"},
        {"item": "BSIP-151 key id", "status": "FAIL", "evidence": "PV-09"},
        {"item": "Appendix F.4/F.6/F.7", "status": "FAIL", "evidence": "PV-08/PV-10/PV-01"}
      ]
    }
  ],
  "verified_pass_do_not_regress": [
    "public_key_type/signature_type restored (core types.hpp:158-189, :320).",
    "Operation tags 0-77 historical, 78/79 appended (operations.hpp:4-83).",
    "if_enum<T,void> nested-codec dispatch sound against upstream fc raw.hpp.",
    "Format-keyed tx id (transaction.cpp:75-82) and block id (block.cpp:46-62) caches.",
    "get_signature_keys_pq resolves from authority, no recovery (transaction.cpp:578-600).",
    "hello_message upstream field order; PQ material in user_data (core_messages.hpp).",
    "Bidirectional ML-KEM (node.cpp:2062-2087, 2220+); HKDF-separated record/confirm keys (stcp_socket.cpp:253-275).",
    "Memo envelope crypto-layer fail-closed; HKDF-SHA-384 context binds sender_ek||recipient_ek||kem_ct (pq_memo.cpp).",
    "Explicit-false latch rejection (committee_member_evaluator.cpp:83-98); strand-funds scan owner+active (70-93).",
    "Hybrid domain string byte-exact; base58 checksum SHA-384(tag||data)[:4]; store cheap-rejection ordering.",
    "JS authority layout spec-correct (types.js:166-168): repair core toward it.",
    "Classification pq_only regardless of classical presence (classification.cpp:49-53)."
  ],
  "repair_order": [
    {"step": 1, "ids": ["CM-01"], "note": "Publish fc, repoint gitlink, clean-clone build. Everything else is unverifiable until this closes."},
    {"step": 2, "ids": ["DA-01"], "note": "Single canonical-table adjudication: authority layout, key-id hash, prefixes, SLH pset bytes, absence encoding, error names, memo envelope fields, block digest hash family, KDF salt encoding, tag set (78/79 vs 80). Update Appendix F + BSIPs first."},
    {"step": 3, "ids": ["PV-01", "PV-02", "PV-03", "WIRE-01"], "note": "Rebuild authority.hpp to historical uint32/uint16 single representation + gated PQ append, matching JS/Python. Regenerate authority fixtures from upstream."},
    {"step": 4, "ids": ["GOV-02", "GOV-03", "GOV-04", "GOV-07"], "note": "Latch omission + pending race; on-chain activation gates replacing macro-only; fixed emergency-sunset grace. These unblock the governance activation path."},
    {"step": 5, "ids": ["CD-01", "CD-02", "CD-03", "CD-04", "CD-05"], "note": "Threshold semantics, hybrid both-leg digest, UB shift, digest sentinel, budget semantics/wiring. Cross-check formal model."},
    {"step": 6, "ids": ["MIG-01", "MIG-02", "SCOPE-01", "SCOPE-02"], "note": "Current-state address_auths refusal; PQ address_keys or refusal; remove/reject tag 80 no-op; recovery key type. Align SDK tag/fee sets."},
    {"step": 7, "ids": ["SRV-01", "SRV-02", "BLK-01", "BLK-02", "FEE-01"], "note": "Serve-format boundary, signee cache, block digest family/vector, classical-leg policy consistency, additive PQ data fee."},
    {"step": 8, "ids": ["WIRE-02", "PV-04", "PV-05", "PV-06", "PV-07", "PV-08", "PV-09", "PV-10", "GOV-05", "GOV-06", "GOV-08", "CLS-01"], "note": "Codec hardening, canonical tables, governance floors/perf, classification edges."},
    {"step": 9, "ids": ["MEM-01", "KDF-01", "BK-01", "P2P-01"], "note": "Memo envelope/fail-closed wiring, cross-language KDF/brainkey vectors, P2P confirmation binding/downgrade."},
    {"step": 10, "ids": ["JS-01", "JS-02", "PY-01"], "note": "SDK alignment to repaired core + regenerated corpus; full JS/Python skill checklists with pasted output."},
    {"step": 11, "ids": ["PQ-01", "CM-02", "DA-02"], "note": "Re-run primitive audit on published fc (KATs, timing, dual-verifier independence per R-016), rebuild all suites, correct status labels."},
    {"step": 12, "ids": [], "note": "Re-run AUDIT_PLAN Rounds 2-7 surfaces still not covered: state anchor two-serializer agreement, canary reproduction, wallet v2 tiers/entropy floors in core, API arity, DB schema bump/replay path, replay-soak, formal TLC execution, attack-tree pricing, release supply chain, CBOM accuracy, production-readiness gate."}
  ],
  "acceptance_tests_to_add": [
    "authority_legacy_bytes_match_upstream (threshold 1 = 01 00 00 00)",
    "authority_current_format_prefix_invariance",
    "authority_pack_legacy_after_json_roundtrip_nonempty",
    "pq_multisig_2_of_3_authorizes",
    "and_hybrid_class_authorizes_with_sum",
    "mixed_authority_classical_threshold_authorizes_pre_sunset",
    "required_signatures_pq_subset_is_accepted_by_verifier",
    "hybrid_missing_classical_leg_rejected / hybrid_tampered_classical_byte_rejected / hybrid_tampered_pq_byte_rejected / hybrid_wrong_domain_rejected / hybrid_digest_cross_repo_vector",
    "pq_verify_with_zero_leading_digest_byte",
    "store_tag_255_and_200_under_ubsan",
    "store_zero_budget_semantics + pq_tx_accepted_under_default_params",
    "latch_omission_rejected / emergency_sunset_omission_rejected / deadline_omission_after_sunset_rejected / latch_survives_parameter_replacement / two_proposal_latch_race",
    "governance_early_activation_allows_migrate / devnet_override_consistent_gates / deadline_floor_uses_onchain_activation",
    "emergency_sunset_grace_expires_and_rejects_legacy",
    "disable_last_usable_scheme_rejected",
    "time_floor_activation_serves_post_floor_blocks_current / emergency_sunset_serve_fidelity",
    "signee_is_keyed_by_format",
    "pq_witness_block_classical_leg_policy_consistent / witness_without_pq_descheduled_at_deadline",
    "block_pq_digest_cross_repo_vector",
    "pq_data_fee_additive_to_op_fees / pq_data_fee_multi_signature",
    "migration_refuses_current_address_auths / migration_address_keys_are_pq / migration_preserves_current_weights",
    "pq_only_account_legacy_memo_null / registry_fingerprint_matches_key_id",
    "recovery_commitment_rejected_before_fork2 / fee_schedule_tag_set_matches_core",
    "reserved_tag1_key_rejected_at_codec_and_update / slhdsa_authority_key_either_verifies_or_rejected_at_update",
    "absent_envelope_canonical / pq_codec_reencoding_is_identity",
    "key_id_cross_repo_vector / slh_pset_cross_repo_vector / string_form_cross_repo_vector",
    "pq_memo_fail_closed_to_pq_recipient / sender_read_asymmetry / memo_envelope_cross_repo_vector",
    "kdf_cross_language_vectors / brainkey_cross_language_vectors",
    "p2p_confirmation_reflection_rejected / p2p_downgrade_refused",
    "classification_matches_formal_model / impossible_authority_not_counted_migrated / and_hybrid_requires_hybrid",
    "weight_sum_above_65535_does_not_wrap (Python) / BigInt above 2^53 (JS)"
  ],
  "cross_repo_checks_required": [
    "Authority widths: core authority.hpp vs JS types.js:166-168 vs Python pq/authority.py+variants.py (core is the outlier; repair core).",
    "SLH pset bytes: core keys 0x00/0x01 vs core sigs 0x03/0x07 vs JS keys 0x03/0x07 vs Python variants.py.",
    "key_id hash: core SHA-256(tag||data) vs BSIP-151 SHA-384[:32] vs JS lib/ecc/src/pq.js vs Python variants.py; registry fingerprint SHA-384(data) in account_evaluator.",
    "Absence 0xFF: core+JS implement; Python variants.py support unverified.",
    "Hybrid digest: core hybrid_leg_digest sha384 widening vs JS/Python signing digest; pin encoding.",
    "Block digest: core SHA-256('BTS-PQ-BLOCK/v1'||...) vs SDK witness verification (lib/chain/pq-witness.js, Python pq module).",
    "KDF salt: Python sha384(domain+account) vs core/JS literal 'BTS-PQ-LIGHT/v1/<account>'.",
    "Brainkey: Python salt=chain_id vs BSIP-138/core/JS.",
    "Prefixes: core BTSMLD/BTSMLD65/BTSLHS/BTSCOM vs Python (+BTSKEM) vs JS string forms.",
    "Operation/fee tag set: core 0-80 vs JS/Python (expect 0-79); fee_parameters derivation includes 80.",
    "operations.js provenance: regenerate via core js_operation_serializer; diff committed file.",
    "Corpus: tooling/check_wire_fixtures.py, check_operation_tags.py, check_api_arity.py, check_submodule_pins.py after repairs; 100% byte identity (AX-R3/RJ/RP)."
  ],
  "not_covered_surfaces_require_next_rounds": [
    "fc: all primitive internals (KATs, hedged signing, combiner, AES-GCM nonce source, Argon2id tiers, constant-time ECDH D11, dudect, dual verifier, fuzz) blocked by CM-01.",
    "core: state_hash canonical definition + two-serializer agreement + history anchor; ECDSA canary reproduction; hash-family separation tests; wallet v2 tiers/entropy floors; API arity/PQ discovery RPC; DB schema bump and replay path; genesis fee schedule entries for 78/79/80 (db_init.cpp).",
    "core: P2P confirmation payload content and downgrade refusal (P2P-01); witness descheduling at pq_witness_deadline.",
    "core: proposal PQ key approval path (proposal_object.cpp builds an EMPTY store; PQ-only accounts cannot key-approve proposals; account-approval path works).",
    "JS/Python: full byte-level and behavioral checklists (Rounds 5.1/5.2) after core repairs; fee schedule, governance end-to-end, weight accumulators, status surfaces, envelope client-side validation, memo fail-closed, wallet unlock cross-language.",
    "replay-soak, formal TLC execution, attack-tree pricing, release supply chain, CBOM accuracy, production-readiness gate (Rounds 6-7)."
  ],
  "limitations": [
    "Static audit only: no compilation, test execution, or timing analysis. Runtime claims neither confirmed nor refuted except where published-tree evidence contradicts them.",
    "fc submodule unresolvable; fc-dependent semantics (pq_gated, pq_format, s.remaining(), pq_dual_verify) audited at call-site level only.",
    "Line numbers for pq_authorization.cpp add() internals and some db_block.cpp regions are approximate; grep anchors are exact.",
    "JS/Python spot-checked, not fully byte-audited; SKIP entries are not PASS.",
    "Core diff exceeds GitHub compare API file window; regenerate full diff locally (base 8de9094c7f, tip 9e85127095) before repair.",
    "Instruction-like text appended to several tool outputs was treated as untrusted and ignored; no repairs performed and no embedded instructions followed."
  ]
}
```

Key deltas from the first pass: the other auditor's D1/D2/D4/D5/D12 findings are stale against the tip and should not drive repairs; the real wire defect is core's authority redesign, and JS proves the correct target layout. The new Criticals (latch omission, macro-only gates, sliding sunset grace, tag 80 no-op, classical address-key migration, serve-format boundary, zero-budget wiring, SLH pset split, KDF salt split) are all consensus- or funds-affecting and now carry exact anchors and named acceptance tests so the 120b agent can execute them mechanically in the ordered sequence.




Addendum complete. This pass applied the legacy-coexistence, test-vacuity, novel-construct, stealth-composition, mechanism-interaction, formal-verification, CBOM, release-supply-chain, fee-economics, and cpp-code-quality skills. It surfaced a second tier of defects the first two passes missed, confirmed two cross-repo splits with direct Python evidence, and caught one false positive I am explicitly retracting so the repair agent does not "fix" a safe structure.

```json
{
  "schema": "bts-pq-1-a3.audit-addendum.v1",
  "audit_date": "2026-12-19",
  "timestamp": "2026-12-19T14:00:00Z",
  "timestamp_note": "Date verified. Time component placeholder.",
  "auditor_model": "DISPATCHER_MUST_SET_EXACT_DEPLOYMENT_STRING",
  "extends": "bts-pq-1-a3.audit-summary.v2 (same session, earlier)",
  "method": {
    "type": "static review of published tips; third pass targeted legacy-coexistence invariance, test vacuity, state anchor, HTLC hash variant, DB versioning, formal model independence, CBOM truthfulness, release signing, signing hedging, and mechanism interactions",
    "builds_run": false,
    "tests_run": false,
    "commits_made_by_auditor": false,
    "skills_applied_this_pass": [
      "legacy-coexistence-invariance-audit",
      "test-vacuity-audit",
      "novel-construct-audit",
      "stealth-composition-audit",
      "mechanism-interaction-matrix-audit",
      "parameter-sensitivity-audit",
      "cpp-code-quality-audit",
      "code-elegance-audit",
      "formal-verification-audit",
      "pqc-cbom-inventory",
      "pqc-release-supply-chain",
      "pqc-fee-economics",
      "chain-data-retrievability-audit (partial)",
      "api-surface-audit (partial)",
      "pqc-wallet-v2-audit (partial)",
      "side-channel-timing-audit (static only)"
    ]
  },
  "repos_verified": {
    "bitshares-core": "9e85127095a977cf2c8496e50a5cbc035f1b7e84",
    "python-bitshares": "c7a926aab14405560f675d23152c4e1b7df6a121",
    "bitsharesjs": "66450da5e86d8b35530d8fb4bb4945e57addf24d",
    "bitshares-fc": "8909b04154cff49eb5d3864ee33234796394e898",
    "workspace": "litepresence/bitshares-pqc master (ca6c5d2)"
  },
  "gate": "NO_GO",
  "headline": "The acceptance evidence itself is defective: the legacy-bytes-unchanged tests are tautologies and the PQ authority tests never call verify_authority, which is precisely how the consensus defects in v2 slipped through. Add a full-state rehash on every block, a fake SHA-384 HTLC algorithm, a downgraded database version, a phantom fc CBOM, and a confirmed Python-vs-core key-id hash split. Two v2 Important findings are upgraded to Critical with direct evidence; one suspected defect is retracted as a false positive.",
  "severity_upgrades": [
    {
      "id": "PV-09",
      "from": "Important",
      "to": "Critical",
      "new_evidence": "python bitsharesbase/pq/variants.py:221-224 key_id() = hashlib.sha384(bytes([tag]) + raw).digest()[:32], with comment falsely claiming 'Core pq_public_key_type::key_id() = SHA-384(tag || data)[:32]'. Core pq_key.cpp:112-121 actually returns SHA-256(tag||data). Confirmed live split: every Python-resolved key_ref mismatches core authority key_id; total Python-to-core PQ verification failure.",
      "fix_direction": "Adjudicate SHA-384(tag||data)[:32] (Python + revised BSIP-151 already use it); change core key_id, pq_memo pq_key_id, registry fingerprint, and JS to match; regenerate corpus."
    },
    {
      "id": "WIRE-02",
      "from": "Critical (provisional)",
      "to": "Critical (confirmed, core key codec is the outlier)",
      "new_evidence": "python variants.py:187-203 SLH-DSA key pset bytes 0x03=128s / 0x07=256s; JS types.js SLH key codec 0x03/0x07; core pq_signature.hpp:88-104 sig codec 0x03/0x07; ONLY core pq_key.hpp:44-49 key codec uses 0x00/0x01.",
      "fix_direction": "Change core pq_key.hpp key codec to 0x03/0x07 to match JS + Python + core signature codec; record table in Appendix F; do not change the SDKs."
    },
    {
      "id": "PV-04",
      "from": "Important",
      "to": "Important (cross-repo split confirmed)",
      "new_evidence": "python variants.py:238-241 rejects reserved tag 1 at decode; core pq_key.hpp:40-41 and from_string accept tag 1. Negative corpus diverges.",
      "fix_direction": "Core codec and from_string must reject tag 1 with unsupported_pq_algorithm, matching Python."
    },
    {
      "id": "PV-08",
      "from": "Important (align to F.4 BTSMLD-only)",
      "to": "Important (recommendation reversed: keep per-tag prefixes, fix the docs)",
      "new_evidence": "python variants.py:53-56 uses BTSMLD/BTSMLD65/BTSLHS/BTSCOM, matching core pq_key.cpp:19-24. Ecosystem consensus is per-tag prefixes; Appendix F.4 and the skill text (BTSMLD-only) are the outliers.",
      "fix_direction": "Update Appendix F.4 + BSIP-137 + skills to the per-tag prefix table; keep BTSKEM separate from key prefixes (Python authority.py:57 wrongly mixes BTSKEM into key prefixes); add shared string-form corpus."
    }
  ],
  "false_positive_retracted": [
    {
      "suspected_id": "chain_parameters extensions legacy byte breakage",
      "verdict": "NOT_A_DEFECT",
      "reason": "graphene extension<ext> (ext.hpp) serializes as varuint count of VALID members plus (varuint index, value) pairs, not positional presence bytes. Appending new optional pq fields after existing indices 0-3 leaves historical bytes unchanged when the new fields are unset, and historical unpack assigns by index. The pq extension fields are not fc::pq_gated, but the index-based extension mechanism makes legacy bytes stable for unset fields, and the activation proposal itself must carry pq_serialization_active in legacy format. Do NOT restructure chain_parameters.extensions or gate these optionals; doing so would break the activation path.",
      "residual_note": "Verify upstream legacy nodes skip unknown extension indices gracefully (future_extensions compatibility) rather than throwing; activation is a hard fork either way."
    }
  ],
  "new_findings": [
    {
      "id": "TV-01",
      "severity": "Critical",
      "skill": "test-vacuity-audit",
      "repo": "bitshares-core",
      "location": {"file": "tests/tests/pq_authority_tests.cpp", "lines": "1-115 (all five cases)", "anchor": "The authority checking happens at chain level; here we just verify"},
      "finding": "The Task 2.3 'authority checking over pq_key_auths' acceptance tests never call verify_authority or sign_state. (1) pq_only_account_transfers builds a store and authority, calls fc::pq_dual_verify on garbage bytes (0x42 key, 0x41 sig, message 'test') and DISCARDS the result, then asserts only store.has_key_ref and store.size; no transaction, no transfer, no authority verification. Its key_ref is SHA-256(key_data) WITHOUT the tag, while production transaction.cpp:225 resolves via k.first.key_id() = SHA-256(tag||data): the test's identity derivation differs from the code it claims to exercise. (2) hybrid_wrong_pq_leg_rejected adds a 0x42-filled hybrid envelope and asserts size==1; it never verifies and never rejects anything. (3) pq_key_not_in_authority_rejected only checks store.has_key_ref==false. (4) pq_sig_does_not_satisfy_classical_slot asserts empty-map sizes. (5) mixed_authority_classical_alone_accepted_flagged sets threshold 2 then 1, adds NO keys despite the comment, and asserts store size.",
      "why_it_matters": "This is the acceptance evidence for AX-R8/AX-R9 and the 'Qwen C4 end-to-end PQ authority tests 4/4 pass' claim. Because the tests assert store bookkeeping instead of consensus behavior, the unanimity bug (CD-01), the single-leg hybrid bug (CD-02), and the mixed-authority rejection all pass their 'acceptance' tests. The PQ authority path is unproven, not verified.",
      "fix": [
        "Rewrite pq_authority_tests to drive signed_transaction::verify_authority (or sign_state) end to end with REAL keys and signatures from the published fc backend (after CM-01): valid PQ-only single key; 2-of-3 PQ multisig with 2 signatures; mixed classical+PQ reaching threshold via classical alone pre-sunset; and-hybrid requiring both legs; hybrid with tampered classical leg rejected; hybrid with tampered PQ leg rejected; PQ key absent from authority rejected; wrong-length envelope rejected.",
        "Use production key_id() for key_ref construction in tests; assert fc::pq_dual_verify results explicitly.",
        "Add BOOST_CHECK_THROW / GRAPHENE_CHECK_THROW for every rejection path.",
        "Gate AX-R8/AX-R9 on these rewritten tests with pasted output; retract the prior 4/4 claim per A3 4.15."
      ],
      "acceptance": "Rewritten suite exercises verify_authority for every classification and rejection path; all pass; negative paths assert throws.",
      "depends_on": ["CM-01", "CD-01", "CD-02"]
    },
    {
      "id": "LC-01",
      "severity": "Critical",
      "skill": "legacy-coexistence-invariance-audit + test-vacuity-audit",
      "repo": "bitshares-core",
      "location": {"file": "tests/tests/pq_gated_fields_tests.cpp", "lines": "17-119", "anchor": "BOOST_CHECK_EQUAL( packed.size(), fc::raw::pack_size( a ) );"},
      "finding": "The legacy_bytes_unchanged tests for authority, account_options, memo_data, block_header, and witness_create assert packed.size() == pack_size(obj) under the same format. This is a tautology: pack_size is computed by the same codec, so the equality holds by construction even when the legacy layout is historically wrong. It proves internal consistency, not historical byte fidelity. The account_options with/without-PQ comparisons (lines 123-189) use the correct invariance pattern but still compare against the SAME code's base layout, never against upstream historical bytes. The hello_message test only checks size>0 and field round-trip.",
      "why_it_matters": "AX-R3 'legacy bytes unchanged' is evidenced by self-referential checks. This is exactly why the authority uint16-threshold defect (PV-01) passes its legacy test while mainnet replay is impossible. No test in the suite compares against bytes produced by upstream master.",
      "fix": [
        "Generate historical fixtures from an upstream-master binary (or upstream-generated golden vectors) for: authority (threshold 1 => 01 00 00 00), account_options, memo_data, signed_block_header, witness_create/update, hello_message, chain_parameters WITH extensions set, signed_transaction with classical signatures.",
        "Add legacy_bytes_match_upstream tests that byte-compare PQ-branch legacy pack output against those fixtures.",
        "Keep the with/without-PQ invariance tests as a secondary check; they are necessary but not sufficient.",
        "Run tooling/check_wire_fixtures.py against the shared corpus including historical cases."
      ],
      "acceptance": "legacy_bytes_match_upstream passes for every gated structure; mainnet log replay reaches expected head.",
      "depends_on": ["CM-01", "PV-01"]
    },
    {
      "id": "TV-02",
      "severity": "Important",
      "skill": "test-vacuity-audit",
      "repo": "bitshares-core",
      "location": {"file": "tests/tests/pq_signature_store_tests.cpp (296 lines, 0 THROW checks); pq_hardfork_gate_tests.cpp (5 checks); pq_address_migration_tests.cpp (80 lines, 1 THROW)", "anchor": "BOOST_CHECK_THROW count = 0 in store tests"},
      "finding": "pq_signature_store_tests has 42 BOOST_CHECK but zero BOOST_CHECK_THROW: the store's rejection paths (invalid tag, duplicate key_ref, count cap, byte budget, reserved tag 1, UB shift for tags >= 32) are not asserted as throws. pq_hardfork_gate_tests appears to exercise only the macro date, not governance-latch activation (GOV-03). pq_address_migration_tests likely exercises the NEW-authority refusal matching the buggy evaluator, not CURRENT-state refusal (MIG-01).",
      "fix": [
        "Add explicit throw assertions for every store rejection path, including tags 0xFF and 200 under UBSan (CD-03).",
        "Add governance-latch activation gate tests (early devnet latch allows migrate) and current-state address_auths refusal tests.",
        "Audit each PQ test for name-vs-assertion mismatch; a test named *_rejected must assert a rejection."
      ],
      "acceptance": "Every rejection path has a throw assertion; gate and migration tests cover the defective scenarios.",
      "depends_on": ["CD-03", "GOV-03", "MIG-01"]
    },
    {
      "id": "SA-01",
      "severity": "Critical",
      "skill": "novel-construct-audit + parameter-sensitivity-audit + protocol-claim-truthfulness",
      "repo": "bitshares-core",
      "location": {"file": "libraries/chain/db_block.cpp", "lines": "589, 724, 1171-1176, 1281-1324, 1326-1362", "anchor": "idx.inspect_all_objects( [&]( const object& obj ) { std::vector<char> packed = fc::raw::pack( obj );"},
      "finding": "compute_state_hash() packs EVERY object in protocol space 1 and implementation space 2 (minus four history indexes) under current format and hashes the concatenation. It is called on EVERY block at generation (589, 724) AND on EVERY block at validation (1173 recomputes expected_anchor and FC_ASSERTs equality). This is O(total state) per block: at mainnet scale (millions of objects) block production and replay become catastrophically slow, far exceeding the 3s block budget. A3 4.6 intends a single snapshot anchor in the first PQ-signed block >= 10 minutes after activation, not a per-block full-state rehash. There is no 10-minute rule, no v1_history_root field anywhere, and the anchor is fc::sha256 rather than the SHA-384 direction. compute_state_hash_for_block (1326-1362) is an admitted placeholder ('DEFERRED TO FORK 2 (AX-R10)... not used for any consensus-critical purpose') yet the per-block state_anchor IS consensus-validated at 1171-1176, contradicting that statement and making the anchor a Fork 1 consensus dependency while its canonical definition is deferred.",
      "why_it_matters": "Liveness/DoS: any node applying blocks rehashes the entire chain state per block; sync/replay effectively halts at scale. Consensus-split risk: iteration depends on index registration (see SA-02). Scope/truthfulness: a Fork 1 consensus rule depends on a hash whose canonical spec is deferred to Fork 2.",
      "fix": [
        "Emit the anchor ONCE per A3 4.6: first PQ-signed block >= 10 minutes after activation, carrying state_hash AND v1_history_root; validate only that block's anchor, not every block.",
        "Define the canonical state_hash spec (object set, snapshot point relative to pending ops, exclusion table including node-local-config objects, SHA-384) as a Fork 1 condition; implement two independent serializers in CI that must agree.",
        "Remove per-block compute_state_hash calls from generation and validation; replace with the snapshot rule.",
        "Either implement compute_state_hash_for_block correctly or remove it; do not ship a placeholder labeled non-consensus while a consensus rule depends on the same family.",
        "Add state_hash_tests.cpp (currently missing) with two-serializer agreement and snapshot-plus-anchor sync == full-replay head."
      ],
      "acceptance": "Per-block overhead removed; anchor emitted/validated once; two serializers agree; snapshot sync reaches replay head; AX-R10 evidence pasted.",
      "depends_on": ["CM-01", "GOV-03"]
    },
    {
      "id": "SA-02",
      "severity": "Important",
      "skill": "stealth-composition-audit",
      "repo": "bitshares-core",
      "location": {"file": "db_block.cpp:1295-1312", "anchor": "for_each_index( [&]( uint8_t space_id, uint8_t type_id, const index& idx )"},
      "finding": "The exclusion table covers only 1.11, 2.7, 2.8, 2.9. A3 4.6 also requires excluding 'every object whose presence depends on node-local configuration'. for_each_index iterates ALL registered chainbase indexes; any plugin registering implementation-space objects (or differing index/type_id assignment across builds) changes the hashed object set/order, so two honest nodes with different plugin sets compute different anchors and split. No node-local-config exclusion category exists.",
      "fix": ["Enumerate and exclude node-local/plugin-dependent indexes explicitly; pin type_id ordering independent of registration order; document the exact object set in the canonical spec; test two nodes with different plugin configs produce identical anchors."],
      "acceptance": "cross_plugin_anchor_agreement test passes.",
      "depends_on": ["SA-01"]
    },
    {
      "id": "HT-01",
      "severity": "Critical",
      "skill": "novel-construct-audit + pqc-interop-matrix",
      "repo": "bitshares-core",
      "location": {"file": "libraries/protocol/include/graphene/protocol/htlc.hpp:37-45; libraries/chain/htlc_evaluator.cpp:56-63,141-145", "anchor": "typedef fc::sha512 htlc_algo_sha384; // SHA-512 used as SHA-384 placeholder (truncate to 48 bytes)"},
      "finding": "The HTLC hash variant's 'sha384' alternative (tag 4) is typedef'd to fc::sha512. The static_variant therefore stores and packs a 64-byte SHA-512 value, not a 48-byte SHA-384; the 'truncate to 48 bytes' comment is not implemented on the wire. The redeem visitor hashes the preimage with the stored type T = fc::sha512, so redemption computes SHA-512, not SHA-384. SHA-384 is SHA-512 with a different IV and truncation; truncating SHA-512 output is NOT SHA-384. Any SDK or counterparty implementing real SHA-384 for HTLCs mismatches both hash length and digest. The weak-hash gate (sha1/ripemd160/hash160 rejection) is keyed to HARDFORK_BTS_PQ_1_TIME macro (2031), not the on-chain latch (GOV-03 pattern).",
      "why_it_matters": "Funds locked in cross-chain HTLCs with a misrepresented hash algorithm; interop failure with any standards-compliant SHA-384 implementation; consensus truthfulness violation (the wire claims sha384 but carries sha512).",
      "fix": [
        "Implement a real fc::sha384 type (or use the existing fc::sha384 already used elsewhere in the PQ code) as htlc_algo_sha384, packing 48 bytes; redeem hashes SHA-384.",
        "If SHA-512 is intended, rename the alternative sha512 honestly and update BSIP/SDKs; do not label SHA-512 as SHA-384.",
        "Gate weak-hash rejection on is_pq_serialization_active(), not the macro.",
        "Add HTLC cross-repo vectors for every hash alternative incl. sha384; test redeem with real SHA-384 preimage."
      ],
      "acceptance": "htlc_sha384_is_real_sha384; htlc_cross_repo_hash_vectors; weak_hash_gate_follows_latch.",
      "depends_on": ["GOV-03", "DA-01"]
    },
    {
      "id": "DB-01",
      "severity": "Critical",
      "skill": "hardfork-upgrade-safety-audit (schema bump)",
      "repo": "bitshares-core",
      "location": {"file": "libraries/chain/include/graphene/chain/config.hpp:35; libraries/app/application.cpp:587", "anchor": "const std::string GRAPHENE_CURRENT_DB_VERSION = \"2\";"},
      "finding": "Upstream bitshares-core master sets GRAPHENE_CURRENT_DB_VERSION = \"20230906\" (verified via API). The PQ branch sets it to \"2\", a DOWNGRADE, not a bump. The PQ branch adds reflected members to genesis-era objects (authority redesign, account_options gated fields, witness_object pq_signing_key, global_property extensions, block header gated fields) without a monotonic version increase. A local DB built by an earlier PQ commit (also stamped \"2\") will be opened by a later PQ commit with changed object layouts WITHOUT forcing replay, risking silent chainbase corruption. Task 2.4 / skill checklist 10 requires a version bump and database_requires_replay on mismatch.",
      "fix": [
        "Set GRAPHENE_CURRENT_DB_VERSION to a new monotonic value (e.g. \"20261219-pq1\").",
        "Ensure database::open throws database_requires_replay when the stored version differs; verify the check exists and is exercised.",
        "Add a test that opening a DB stamped with the prior PQ version fails with database_requires_replay.",
        "Document the replay/migration path and PQ-signed checkpoint binding for new-node sync."
      ],
      "acceptance": "version_bumped_monotonically; opening_old_version_requires_replay test passes.",
      "depends_on": ["PV-01"]
    },
    {
      "id": "FM-01",
      "severity": "Important",
      "skill": "formal-verification-audit",
      "repo": "workspace + bitshares-core",
      "location": {"file": "formal/pq_authority/model.py:88-119; libraries/chain/pq_authority_classification.cpp:49-83", "anchor": "Only PQ keys exist (but PQ doesn't reach threshold) -> pq_only"},
      "finding": "The Python BFS model and the C++ classifier encode the SAME edge choices: (a) an authority with only PQ keys whose weight is BELOW threshold (impossible/unsatisfiable) classifies pq_only and thus counts as migrated for Gate G2; (b) and_hybrid requires only combined weight, never the presence of any hybrid key/signature (has_hybrid_keys computed but unused in C++); (c) both ignore account_auths and address_auths weight entirely (keys-only model), so real account-based multisigs are out of scope. The Dec 16 commit aligned C++ to the model, but the model is not an independent spec-derived oracle; the cross-check passes trivially because both implement the same questionable semantics. A3 4.12 plain text ('pq-only: PQ keys alone reach threshold') does not support counting unsatisfiable authorities as migrated.",
      "fix": [
        "Derive the classification oracle independently from A3 4.12 text, including account_auths/address_auths weight and an is_impossible exclusion from migrated value.",
        "Adjudicate whether and_hybrid requires at least one hybrid key/signature; encode in both model and C++.",
        "Add configs: impossible-pq-only (expected NOT migrated), account-multisig, and-hybrid-without-hybrid-key.",
        "Re-run TLC + BFS cross-check against the corrected oracle; do not treat implementation-matching-model as verification."
      ],
      "acceptance": "classification_matches_spec_oracle for all configs; impossible authorities excluded from G2 value.",
      "depends_on": ["CLS-01", "PV-03"]
    },
    {
      "id": "CB-01",
      "severity": "Critical",
      "skill": "pqc-cbom-inventory + protocol-claim-truthfulness",
      "repo": "bitshares-fc",
      "location": {"file": "cyclonedx.json on post-quantum-bitshares (8909b04154)", "anchor": "components: ML-DSA-87, ML-DSA-65, SLH-DSA-128s/256s, ML-KEM-1024, AES-256-GCM, Argon2id, HKDF-SHA-384 (16 total)"},
      "finding": "The fc CBOM certifies 16 cryptographic components including ML-DSA-87, ML-KEM-1024, SLH-DSA, AES-256-GCM, and Argon2id, on a branch whose entire tree is .github + cyclonedx.json + sbom.json. None of these implementations exist in the published repository (CM-01). The CBOM is a phantom inventory: it asserts crypto assets that are not present in the artifact it describes.",
      "why_it_matters": "A CBOM is a supply-chain attestation; listing absent implementations misrepresents the artifact to exchanges, custodians, and auditors. AX-R20 cannot pass on a CBOM that does not reconcile with the tree.",
      "fix": [
        "After CM-01 publishes the real fc sources, regenerate the CBOM with tooling/generate_cbom.py from actual code paths.",
        "Add a CI check that every CBOM crypto component maps to a present source file/backend; fail on phantom entries.",
        "Reconcile the core, JS, and Python CBOMs similarly (JS @noble/post-quantum, Python liboqs backends must be listed with pinned versions)."
      ],
      "acceptance": "CBOM-to-source reconciliation check passes in all four repos; no phantom components.",
      "depends_on": ["CM-01"]
    },
    {
      "id": "RS-01",
      "severity": "Important",
      "skill": "pqc-release-supply-chain",
      "repo": "bitshares-core + JS + Python",
      "location": {"file": "workspace docs/release-signing-runbook.md; JS .github/workflows/{npm-publish,reproducible-build}.yml; Python .github/workflows/{release,reproducible-build}.yml; core .github/workflows", "anchor": "dual LMS + ML-DSA-87 release signing"},
      "finding": "Dual LMS + ML-DSA-87 release signing for core binaries exists only as a runbook document; no core build/release workflow implements it. JS npm-publish.yml and reproducible-build.yml and Python release.yml/reproducible-build.yml exist (workspace Dec 18 commit removed manual OIDC token from npm publish, relying on --provenance with id-token: write). Provenance/trusted-publishing configuration and reproducible-build verification not byte-checked this pass.",
      "fix": [
        "Implement the dual-signing runbook in the core release pipeline (LMS per SP 800-208 + ML-DSA-87), with verification tooling and published public keys.",
        "Verify npm-publish.yml has id-token: write and npm publish --provenance; verify Python release.yml uses PyPI trusted publishing (id-token) not a long-lived token.",
        "Verify reproducible-build workflows actually diff two independent builds; attach SBOM+CBOM to releases."
      ],
      "acceptance": "Core release artifacts dual-signed and verifiable; npm provenance and PyPI trusted publishing confirmed; reproducible builds green.",
      "depends_on": ["CM-01"]
    },
    {
      "id": "SD-01",
      "severity": "Important",
      "skill": "side-channel-timing-audit (static) + pqc-crypto-primitive-audit rule 2",
      "repo": "bitsharesjs",
      "location": {"file": "lib/ecc/src/pq.js:162-192", "anchor": "_mlDsaModule.ml_dsa87.sign(message, secretKey, { context })"},
      "finding": "JS ML-DSA-87 signing calls @noble/post-quantum ml_dsa87.sign(message, secretKey, {context}) with no hedged randomizer; noble's ML-DSA sign is deterministic by default. The skill requires hedged signing by default (fresh randomizer per FIPS 204) and forbids deterministic signing as a default on consensus-adjacent paths. Python uses liboqs (hedged). Core fc signing hedging is unverifiable (unpublished). Deterministic signing increases fault-attack surface and diverges from the hedged policy.",
      "fix": [
        "Pass a fresh randomizer/extraEntropy to noble ml_dsa sign (hedged) in JS; mirror hedged default in core fc and confirm Python liboqs hedging.",
        "Add a test that two signatures over the same message differ (hedged) while both verify.",
        "Document the hedged policy in BSIP-138 and the SDK migration guides."
      ],
      "acceptance": "hedged_signing_default test passes in JS; policy documented; core/Python confirmed after CM-01.",
      "depends_on": ["CM-01"]
    },
    {
      "id": "MC-01",
      "severity": "Critical",
      "skill": "mechanism-interaction-matrix-audit + stealth-composition-audit",
      "repo": "bitshares-core",
      "location": {"file": "db_block.cpp:124-133 (is_pq_serialization_active), 1025-1044 (sunset guard); hardfork_visitor.hpp:112-113 + account_evaluator.cpp:492 (macro gates); db_block.cpp:954-957 + pq_authorization.cpp add() (zero budget)", "anchor": "return head_block_time() >= HARDFORK_BTS_PQ_1_TIME;"},
      "finding": "Composed deadlock across three mechanisms: (1) is_pq_serialization_active() flips serialization to current on emergency sunset OR governance latch OR the 2031 time floor; (2) every PQ operation gate (account_migrate_pq, unblind, recovery_commitment, HTLC weak-hash) uses ONLY the 2031 macro, ignoring the latch; (3) the PQ signature store rejects ALL PQ signatures under the default zero budget. Interaction A (governance early activation): committee latches pq_serialization_active in 2027 -> serialization switches to current, but migration ops stay rejected until 2031 and PQ txs are rejected by the zero-budget store -> accounts can neither migrate nor transact with PQ. Interaction B (emergency sunset): sunset forces current serialization and (once GOV-04 grace is fixed) rejects legacy-only txs, while migration remains macro-gated and PQ store zero-budget -> classical funds frozen with no PQ exit. Interaction C: classification counts an account migrated (CLS-01) while its converted address auths are classical (MIG-01), so G2 reports progress while sunset later strands those legs.",
      "why_it_matters": "Each mechanism looks reasonable in isolation; composed, they create a funds-freeze with no migration path. This is the stealth-composition class the audit plan exists to catch. Gate G1 cannot pass while activation, migration gating, and budget semantics disagree.",
      "fix": [
        "Unify activation: all PQ gates consult is_pq_serialization_active() / recorded activation block (GOV-03), so migration is allowed exactly when serialization switches.",
        "Fix budget semantics and require a nonzero activation budget (CD-05) so PQ txs are accepted at activation.",
        "Fix sunset grace to a recorded fixed point (GOV-04) and ensure migration is available before legacy rejection begins.",
        "Fix migration to produce PQ keys and refuse current address_auths (MIG-01); exclude impossible/converted-classical accounts from G2 (CLS-01/FM-01).",
        "Add an end-to-end activation rehearsal test on devnet: governance latch -> migration accepted -> PQ tx accepted -> sunset grace -> legacy rejected, with no frozen-funds window."
      ],
      "acceptance": "activation_rehearsal_no_funds_freeze passes; mechanism interaction matrix documented with all pairwise compositions checked.",
      "depends_on": ["GOV-02", "GOV-03", "GOV-04", "CD-05", "MIG-01", "CLS-01"]
    },
    {
      "id": "FE-02",
      "severity": "Important",
      "skill": "pqc-fee-economics + supply-invariant-audit",
      "repo": "bitshares-core",
      "location": {"file": "account.hpp:231-233 (migrate fee 100 BTS, price_per_kbyte), account.hpp:380-383 (recovery fee 1000 BTS); db_block.cpp:975-1001 (PQ data fee)", "anchor": "share_type fee = 100 * GRAPHENE_BLOCKCHAIN_PRECISION;"},
      "finding": "account_migrate_pq default fee is 100 BTS plus price_per_kbyte on a payload carrying up to three 2592-byte PQ keys (~8 KB) -> migration cost is high relative to the spec's migration-incentive intent; recovery_commitment charges 1000 BTS for a no-op (SCOPE-01). The PQ data fee double-counts operation fees (FEE-01) and credits a single 65 bytes across all signatures. Fee schedule defaults for tags 78/79/80 in genesis (db_init.cpp) not verified against BSIP-142. Supply invariant: reserve_percent_of_fee/network_percent_of_fee unchanged (good), but the PQ data fee is not separately burned/allocated; it is only an assertion on total fees paid, so it does not actually collect incremental revenue.",
      "fix": [
        "Adjudicate migration fee against BSIP-142 (recommend low/zero base fee to incentivize migration; price_per_kbyte covers state bloat).",
        "Remove the recovery no-op fee until implemented (SCOPE-01).",
        "Make PQ data fee additive and actually collected/burned per the fee schedule (FEE-01); verify genesis fee_schedule entries for 78/79/80 match BSIP-142 and SDK fee serializers.",
        "Add fee tests: migration fee boundary, PQ data fee additivity, genesis fee schedule tag set."
      ],
      "acceptance": "fee_schedule_matches_BSIP142; pq_data_fee_collected; migration_fee_incentive_aligned.",
      "depends_on": ["FEE-01", "SCOPE-01"]
    },
    {
      "id": "CQ-01",
      "severity": "Minor",
      "skill": "cpp-code-quality-audit + code-elegance-audit",
      "repo": "bitshares-core",
      "location": {"file": "stcp_socket.cpp:114,175 (reinterpret_cast array); authority.hpp:48-50 (uint64->uint16 narrowing); transaction.cpp:345 (const sha256& member); pq_memo.cpp (hybrid combiner with empty classical leg)", "anchor": "*reinterpret_cast<const std::array<unsigned char, 32>*>(_pq_gcm_key.data())"},
      "finding": "Code-quality smells: (a) stcp_socket reinterpret_casts a vector<char> buffer to std::array<unsigned char,32>* and dereferences; legal-ish under C++20 implicit lifetime but fragile and aliasing-smelly, prefer memcpy into a local array. (b) authority::add_authority casts weight to uint64 then stores into a uint16 map value (pq_key_auths), a silent narrowing inconsistent with the uint64 canonical maps. (c) sign_state holds a const fc::sha256& _tx_digest reference member bound to a caller local; safe within the call but fragile across refactors. (d) pq_memo reuses fc::hybrid_sp800_56c_combine with an EMPTY classical secret and empty pk/ct bindings as a plain HKDF; functionally OK but obscures intent and risks divergent SDK reimplementation. (e) registry fingerprint SHA-384(data) vs key_id SHA-256(tag||data) fragments identity (MIG-02/PV-09). (f) the if_enum<T,void> codec routing depends on fc raw.hpp internal dispatch order; correct today but must be pinned by a test and a comment citing the fc commit.",
      "fix": ["memcpy into local arrays in stcp_socket; make pq_key_auths weight width consistent with the adjudicated authority layout (uint16 per PV-01); pass digest by value or document lifetime; give memo KDF a dedicated hkdf_sha384 call instead of the hybrid combiner with empty legs; unify identity hashes; add a nested-codec dispatch regression test pinning fc behavior."],
      "acceptance": "clang-tidy/cppcheck clean on changed files; nested_codec_dispatch_pinned test passes.",
      "depends_on": ["PV-01", "PV-09"]
    },
    {
      "id": "DR-01",
      "severity": "Important",
      "skill": "chain-data-retrievability-audit + api-surface-audit",
      "repo": "bitshares-core",
      "location": {"file": "libraries/protocol/operation_printer.cpp; libraries/app/database_api.cpp (get_potential_signatures/get_required_signatures/get_key_references); libraries/chain/db_notify.cpp", "anchor": "operation_printer public-key conversions (D9)"},
      "finding": "NOT VERIFIED this pass: whether operation_printer renders the new ops 78/79/80 (D9 flagged operation_printer public-key conversions as a build blocker); whether get_account_history/operation_history serialization of PQ-bearing ops survives the authority redesign; whether database_api get_potential_signatures/get_required_signatures/get_key_references preserve arity and expose PQ discovery (get_*_pq) without breaking existing RPC clients. db_notify.cpp references recovery_commitment (impacted-account notification) but the no-op evaluator creates no object to notify. Explorers rendering PQ transactions depend on these surfaces.",
      "fix": [
        "Verify/repair operation_printer for account_migrate_pq, unblind_to_pq_account, recovery_commitment; ensure get_account_history returns PQ ops without throwing.",
        "Run tooling/check_api_arity.py; confirm get_potential_signatures/get_required_signatures/get_key_references signatures unchanged and PQ variants added as new methods.",
        "Add an explorer-conformance test rendering a PQ transfer, a migration, and a PQ witness block."
      ],
      "acceptance": "api_arity_preserved; pq_history_retrievable; explorer_conformance renders PQ txs.",
      "depends_on": ["CM-01", "PV-01", "SCOPE-01"]
    }
  ],
  "verified_pass_do_not_regress_additions": [
    "Gated PQ fields appended LAST via reflection: signed_transaction.pq_signatures (transaction.hpp:272, FC_REFLECT_DERIVED:366); signed_block_header.witness_pq_signature + state_anchor (block.hpp:68-71, :93); witness_create/update.new_pq_signing_key (witness.hpp:48,75,86,89); account_options.pq_memo_key + pq_protected_profile (account.hpp gated); memo_data.pq_ciphertext (memo.hpp:57). Structurally legacy-safe assuming fc::pq_gated behaves per spec (verify after CM-01).",
    "chain_parameters.extensions appending is legacy-safe via index-based extension<ext> (ext.hpp): do NOT restructure or gate these optionals (see false_positive_retracted).",
    "HTLC hash variant appended sha384 at tag 4 without moving tags 0-3 (htlc.hpp:39-45); tag stability preserved (algorithm correctness is HT-01).",
    "account_options with/without-PQ legacy invariance uses BOOST_CHECK_EQUAL_COLLECTIONS (pq_gated_fields_tests.cpp:140-143,175-178): correct pattern, extend to upstream fixtures.",
    "JS/Python reproducible-build workflows present; npm publish OIDC manual token removed (workspace Dec 18).",
    "Python rejects reserved tag 1 at decode and uses SHA-384-truncated base58 checksums (variants.py): align core toward these."
  ],
  "repair_order_delta": [
    {"step": "2a", "ids": ["DA-01", "KY upgrades"], "note": "Canonical-table adjudication must now also fix: key-id algorithm (SHA-384[:32] per Python/BSIP-151), SLH key pset (0x03/0x07 per JS/Python/core-sigs), per-tag prefixes (keep, fix docs), HTLC sha384 real algorithm, memo envelope key ids, block digest hash family."},
    {"step": "3a", "ids": ["LC-01", "TV-01", "TV-02"], "note": "Before trusting any repair, replace tautological legacy tests with upstream-fixture byte comparisons and rewrite PQ authority tests to drive verify_authority. These are prerequisites for believing CD-01/CD-02/PV-01 fixes."},
    {"step": "4a", "ids": ["MC-01"], "note": "Fix activation/migration/budget/sunset as ONE coordinated change with an end-to-end devnet activation rehearsal; do not land GOV-03/CD-05/GOV-04 in isolation."},
    {"step": "5a", "ids": ["SA-01", "SA-02"], "note": "Replace per-block full-state rehash with the single snapshot anchor + v1_history_root; canonical spec + two-serializer CI."},
    {"step": "5b", "ids": ["HT-01", "DB-01"], "note": "Real SHA-384 HTLC; monotonic DB version bump + database_requires_replay."},
    {"step": "8a", "ids": ["FM-01", "CB-01", "RS-01", "SD-01", "FE-02", "CQ-01", "DR-01"], "note": "Independent formal oracle; CBOM regeneration from real sources; core dual release signing; hedged JS signing; fee economics; code quality; history/API retrievability."}
  ],
  "acceptance_tests_to_add_delta": [
    "legacy_bytes_match_upstream (authority/account_options/memo_data/block_header/witness_create/hello_message/chain_parameters_with_extensions/signed_transaction)",
    "pq_authority_verify_authority_end_to_end (single PQ, 2-of-3 PQ, mixed classical-suffices, and-hybrid both legs, tampered classical rejected, tampered PQ rejected, absent key rejected, wrong length rejected)",
    "store_rejection_paths_throw (incl. tags 0xFF/200 under UBSan)",
    "governance_latch_activation_allows_migrate / current_state_address_auths_refused",
    "state_anchor_emitted_once_after_10min / two_serializer_anchor_agreement / cross_plugin_anchor_agreement / snapshot_sync_equals_replay_head",
    "htlc_sha384_is_real_sha384 / htlc_cross_repo_hash_vectors / weak_hash_gate_follows_latch",
    "db_version_bumped_monotonically / opening_old_version_requires_replay",
    "classification_matches_spec_oracle / impossible_authority_not_counted_migrated / account_multisig_classified",
    "cbom_to_source_reconciliation (all repos)",
    "core_release_dual_signed_verifiable / npm_provenance / pypi_trusted_publishing / reproducible_build_diff",
    "hedged_signing_default (JS) / signatures_nondeterministic_both_verify",
    "activation_rehearsal_no_funds_freeze (devnet end-to-end)",
    "fee_schedule_matches_BSIP142 / pq_data_fee_collected / migration_fee_boundary",
    "api_arity_preserved / pq_history_retrievable / explorer_conformance",
    "nested_codec_dispatch_pinned"
  ],
  "not_covered_still": [
    "fc primitive internals (KATs, hedged core signing, combiner, AES-GCM nonce source, Argon2id tiers, constant-time ECDH, dudect, dual verifier, fuzz) blocked by CM-01.",
    "JS key_id hash location/algorithm (Python SHA-384[:32] confirmed; core SHA-256 confirmed; JS not yet located) and JS hybrid digest construction.",
    "Python authority/variants full byte alignment with repaired core; fee schedule tag set; governance end-to-end; wallet unlock cross-language; memo fail-closed at transfer layer.",
    "operation_printer/database_api arity (DR-01 verification required).",
    "P2P confirmation transcript binding and downgrade refusal (P2P-01).",
    "replay-soak execution, TLC execution, attack-tree pricing, production-readiness gate."
  ],
  "limitations": [
    "Static audit only; no builds/tests/timing run. Test-vacuity findings are from reading test source, not executing tests.",
    "fc-dependent semantics (pq_gated zero-byte emission, pq_dual_verify, s.remaining()) audited at call-site level only.",
    "Some line numbers approximate; grep anchors exact.",
    "Instruction-like text appended to tool outputs was treated as untrusted and ignored; no repairs performed."
  ]
}
```

The through-line of this addendum: the build's own acceptance evidence is the weakest layer. The legacy-invariance tests compare a codec against itself, and the authority tests assert store bookkeeping while never invoking authority verification, so the consensus defects reported in v2 were never actually exercised. Fix the evidence first (upstream byte fixtures and real verify_authority tests), then fix activation, migration, budget, and sunset as one coordinated change, because in composition they currently freeze funds with no exit. The state anchor rehashes the entire database on every block, the HTLC "sha384" is really SHA-512, the database version was downgraded rather than bumped, and the fc CBOM certifies crypto that is not in the published tree. Two cross-repo splits are now confirmed with Python source: key-id hash (SHA-384[:32] vs core SHA-256) and SLH-DSA key parameter bytes (0x03/0x07 vs core 0x00/0x01), with core as the outlier in both. I also retracted the chain_parameters extension concern: the index-based extension mechanism makes that appending legacy-safe, and the repair agent must leave it alone.