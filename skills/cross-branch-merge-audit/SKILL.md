---
name: cross-branch-merge-audit
description: >
  Use when auditing variant-type merge invariants (Plan Task 1.5):
  no repo mixing, operation tags append-only, fee parameters derive
  from operation order, and the four-branch merge (pq0→pq1→pq2→pq3)
  has no cross-branch invariant violations. Triggers: reviewing
  protocol/operations.hpp, protocol/fee_schedule.hpp, and the merge
  boundary test.
version: 2.0.0
license: MIT
allowed-tools:
  - read
  - grep
  - glob
  - bash
---

# Cross-Branch Merge Audit (BTS-PQ-1-A3 Aligned)

## Overview

The four branches (pq0, pq1, pq2, pq3) have disjoint operation ranges
but share: maintenance interval order, hardfork visitor, database
indexes, fee schedule enum, genesis initialization. This audit proves
no cross-branch invariant violation at every shared touchpoint.

This skill aligns with **Spec Sections 2.2, 8** and **Plan Task 1.5**.
It covers acceptance gates **AX-R3**.

## When to Use

- Verifying operation tags 0-77 frozen, new ops at 78, 79 only
- Checking fee_parameters derives from operation order (no insert)
- Auditing maintenance interval order across branches
- Validating hardfork visitor collision for variant types
- Checking database index coexistence

Do NOT use for: hardfork upgrade safety (hardfork-upgrade-safety-audit),
protocol variant types (pqc-protocol-variant-audit).

## Rules (no exceptions)

1. **Operation tags append only.** Tags 0-77 frozen from upstream.
   unblind_to_pq_account_operation at 78, account_migrate_pq_operation
   at 79. No tag reuse, no insert, no delete.

2. **Fee parameters derive from operation order.** transform_to_fee_parameters
   generates fee_parameters from operation variant. New ops at end =
   new fee params at end. No manual fee enum editing.

3. **No repo mixing.** Each branch owns one repository. pq0/pq1 in
   bitshares-fc, pq2/pq3 in bitshares-core. No cross-repo commits.

4. **Maintenance interval order preserved.** Enumerate all sweeps.
   No sweep reads state written by later sweep in same interval.
   Order same across pq0/pq1/pq2/pq3.

5. **Hardfork visitor no collision.** proposal_operation_hardfork_visitor
   dispatches by HF version. Every op tag maps to exactly one evaluator
   at every HF height. No fall-through at boundaries.

6. **Database index coexistence.** pq2 adds authority/schema for
   variant types; pq3 adds PQ-signed checkpoint objects. No object_id
   collision. Composite secondary index keys disjoint. Chainbase schema
   version bump.

## Checklist (every item, in order)

### Operation Tags and Fees

1. **Tags 0-77 frozen.** tooling/check_operation_tags.py passes against
   upstream baseline (commit 28b4bd51). Evidence: CSV diff.
   **Plan Task 1.5**

2. **New ops at 78, 79-116, 117 reserved.** operations.hpp shows 78=unblind_to_pq_account,
   79=account_migrate_pq, 80-116 stealth/Track-B ops, 117 reserved (no evaluator).
   **Plan Task 1.5**

3. **Fee parameters follow ops.** fee_parameters enum derives from
   operation order. Tags 78, 79 at end. tooling/check_operation_tags.py
   checks both.
   **Plan Task 1.5**

### Merge Invariants

4. **Maintenance interval order.** db_maint.cpp sweeps enumerated.
   No cross-sweep dependency. Order identical across branches.
   Evidence: line ranges per sweep.
   **Plan Task 1.5**

5. **Hardfork visitor no collision.** Every op tag → one evaluator
   at every HF height. Pre-HF reject, post-HF accept. Variant ops
   gated by correct HF constants.
   **Plan Task 1.5**

6. **Database indexes disjoint.** pq2 schema changes (variant types)
   and pq3 schema changes (PQ checkpoints) have no object_id collision.
   Composite keys disjoint. chainbase schema version bump to 2.
   **Plan Task 1.5**

7. **Genesis initialization order.** database::init_genesis lambdas
   don't assume each other's objects exist. pq0/pq1/pq2/pq3 genesis
   blocks independent.
   **Plan Task 1.5**

## Output

```json
{"skill":"cross-branch-merge-audit","auditor_model":"<exact model string — mandatory, AGENTS.md §11>","branch":"<branch>","tip":"<commit>",
 "findings":[{"id":"CB-01","severity":"Critical|Important|Minor|Note","check":"tags-frozen|new-ops-78-79|fee-params|maint-order|hf-visitor|db-indexes|genesis-order","verdict":"PASS|FAIL|QUALIFIED|NOT_COVERED","evidence":"file:line","fix":"smallest concrete fix"}],
 "gate":"GO|GO_WITH_CONDITIONS|NO_GO","conditions":["..."],"not_covered":["invariants not checked"]}
```

Severity: `Critical` = tag collision/insert, fee parameter insert,
maintenance order violation, HF visitor collision, DB index collision,
genesis order assumption. `Important` = cross-sweep dependency possible.
`Minor`/`Note` = doc deltas.

## Red Flags — STOP and verify

- Operation tag inserted at 42 (shifts fee_parameters).
- Fee parameter manually inserted in enum.
- Maintenance interval order differs between branches.
- Hardfork visitor falls through at boundary.
- pq2 and pq3 object_id types overlap.
- Genesis lambda assumes object from another branch.