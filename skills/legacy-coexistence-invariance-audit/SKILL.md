---
name: legacy-coexistence-invariance-audit
description: >
  Use when auditing legacy wire format preservation (Plan Tasks 1.2-1.6):
  zero-byte legacy emission from pq_gated fields, legacy bytes unchanged
  with PQ data present, operation tag stability, format-keyed caches,
  and historical block serving fidelity. Triggers: reviewing
  fc/io/pq_format.hpp, protocol/authority.hpp, protocol/memo.hpp,
  protocol/block.hpp, and the wire compatibility tests.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# Legacy Coexistence Invariance Audit (BTS-PQ-1-A3 Aligned)

## Overview

The central invariant: legacy bytes never change. Every genesis-era
structure with added PQ fields must emit identically in legacy format
whether PQ data is present or not. This is enforced by `fc::pq_gated<T>`
(appends last, emits zero in legacy) and `pq_format` thread-local gate.

This skill aligns with **Spec Sections 4.1, 4.2** and **Plan Tasks 1.2-1.6**.
It covers acceptance gates **AX-R3, AX-R4, AX-R5**.

## When to Use

- Verifying `pq_gated<T>` emits zero bytes in legacy format
- Checking legacy bytes unchanged with PQ data present
- Auditing operation tag stability (0-77 frozen)
- Validating format-keyed identifier caches
- Checking historical blocks serve in recorded format

Do NOT use for: PQ crypto primitives (pqc-crypto-primitive-audit),
protocol variant types (pqc-protocol-variant-audit), hardfork safety
(hardfork-upgrade-safety-audit).

## Rules (no exceptions)

1. **Zero-byte legacy emission.** `fc::pq_gated<T>` in legacy format:
   `pack_size == 0`, `pack` writes nothing, `unpack` leaves default.
   Test: `legacy_emits_zero_bytes` passes.

2. **Legacy bytes unchanged.** For every gated structure:
   `pack_legacy(obj_with_pq_data) == pack_legacy(obj_without_pq_data)`
   byte for byte. Test: `*legacy_bytes_unchanged*` passes.

3. **PQ fields append last.** In struct definition and FC_REFLECT,
   gated field is last. Never inserted mid-struct.

4. **Operation tags 0-77 frozen.** tooling/check_operation_tags.py
   passes. New ops at 78 (unblind_to_pq_account), 79-116 (stealth/Track-B),
   117 reserved (no evaluator).

5. **Format-keyed caches.** transaction::id(), block::id(), signee()
   cache keyed by serialization format. Different formats = different
   cached ids. Test: `transaction_id_is_keyed_by_format` passes.

6. **Historical blocks serve in recorded format.** Pre-activation blocks
   served in legacy format even when node is in current format.
   `database::serialization_format_for_block()` reads activation block
   from chain state. Test: `pre_activation_block_serves_legacy_bytes`
   passes.

7. **hello_message field order restored.** Upstream order: user_agent,
   core_protocol_version, inbound_address, inbound_port, outbound_port,
   node_public_key, signed_shared_secret, chain_id, user_data. PQ data
   in user_data only.

## Checklist (every item, in order)

### Format Gate

1. **pq_format thread-local.** `fc::raw::pq_format` enum {legacy, current}.
   `scoped_pq_format` RAII guard. `get_pq_format()`/`set_pq_format()`.
   Test: `scope_restores_the_prior_format` passes.
   **Plan Task 1.2**

2. **Zero-byte legacy.** `pq_gated<uint32_t>` in legacy: pack_size=0.
   In current: pack_size=4. Test: `legacy_emits_zero_bytes`,
   `current_emits_the_value` pass.
   **Plan Task 1.2**

3. **Overlong varint rejected in current.** `unpack_canonical_unsigned_int`
   rejects 0x80 0x00 in current; accepts in legacy for replay.
   Test: `overlong_varint_rejected_in_current_format` passes.
   **Plan Task 1.2**

### Wire Compatibility

4. **Authority legacy bytes unchanged.** `authority` with PQ keys in
   `pq_key_auths` packs identically to without in legacy format.
   Test: `authority_legacy_bytes_unchanged_with_pq_keys_present` passes.
   **Plan Task 1.6**

5. **Memo legacy bytes unchanged.** `memo_data` with `pq_ciphertext`
   packs identically to without in legacy format.
   Test: `memo_data_legacy_bytes_unchanged` passes.
   **Plan Task 1.6**

6. **Block header legacy bytes unchanged.** `signed_block_header` with
   `witness_pq_signature` packs identically to without in legacy.
   Test: `signed_block_header_legacy_bytes_unchanged` passes.
   **Plan Task 1.6**

7. **Witness ops legacy bytes unchanged.** `witness_create_operation`
   and `witness_update_operation` with `new_pq_signing_key` pack
   identically in legacy.
   Test: `witness_operations_legacy_bytes_unchanged` passes.
   **Plan Task 1.6**

8. **hello_message legacy prefix stable.** First N bytes (up to
   user_data) identical to upstream. PQ data only in user_data.
   Test: `hello_message_legacy_prefix_is_stable` passes.
   **Plan Task 1.6**

### Tag and Cache Stability

9. **Operation tags 0-77 frozen.** tooling/check_operation_tags.py
   passes against upstream baseline (commit 28b4bd51).
   **Plan Task 1.5**

10. **Format-keyed id caches.** `transaction_id_is_keyed_by_format`
    and block id cache tests pass.
    **Plan Task 1.8**

11. **Historical blocks serve legacy.** `pre_activation_block_serves_legacy_bytes`
    passes. Block recorded pre-activation served in legacy format
    even when serving node is current.
    **Plan Task 1.9**

12. **Activation latch cannot be cleared.** `committee_cannot_clear_the_latch`
    and `unset_parameter_before_the_floor_stays_legacy` pass.
    **Plan Task 1.10**

## Output

```json
{"skill":"legacy-coexistence-invariance-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"LC-01","severity":"Critical|Important|Minor|Note","check":"pq-format|zero-byte|legacy-bytes|tags-frozen|format-caches|serve-fidelity|hello-order|latch","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["structures not checked"]}
```

Severity: `Critical` = legacy bytes change with PQ data, tag moved,
format cache not keyed, historical block serves wrong format, latch
clearable, hello_message breaks legacy peers. `Important` = overlong
varint not rejected in current, hello prefix not stable. `Minor`/`Note`
= doc deltas.

## Red Flags — STOP and verify

- pq_gated field not last in struct/FC_REFLECT.
- Legacy test fails by exactly 1 byte (PQ tag leaked).
- tooling/check_operation_tags.py fails.
- transaction_id_is_keyed_by_format fails.
- pre_activation_block_serves_legacy_bytes fails.
- hello_message has PQ fields in reflected struct (not user_data).
- committee_cannot_clear_the_latch fails.