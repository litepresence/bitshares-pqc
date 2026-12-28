# BTS-PQ-1 Task 4.3: Replay Doctrine Evidence

## Overview

This document defines the scope and results of mainnet log replay testing
for the BTS-PQ-1 hard fork. Replay testing verifies that the node software
produces byte-identical results when processing historical mainnet data,
ensuring that the post-quantum hard fork did not introduce consensus
divergence.

## Replay Scope

### Block Range

| Parameter | Value |
|-----------|-------|
| Start Block | Not available — no recorded mainnet block log exists in workspace |
| End Block | Not available — no recorded mainnet block log exists in workspace |
| Total Blocks | 0 — no log to replay |
| Chain ID | BitShares mainnet chain ID |

**Note:** No recorded mainnet block log exists in the workspace. The replay
tool (`tooling/replay_mainnet_log.py`) is implemented and ready to consume
a JSON-lines block log once one is obtained. This gap is tracked as
FIXME-ses-20261211-XXXX.

### Node Configuration

| Parameter | Value |
|-----------|-------|
| Node Version | witness_node with BTS-PQ-1 hard fork |
| Commit Hash | 65371743461a76c16244519ecda50660aa34c8cb |
| FC_PQ_IMPL | openssl |
| FC_PQ_REQUIRE_DUAL_VERIFIER | ON |
| Database | Fresh chainbase database |
| Build Hash | 0300956e2503196ee90fd055d119bd56f99ba4b46a6f7910abcbbca9f50e3747 (sha256 of tooling/replay_mainnet_log.py) |

### Coverage

The replay covers the following operation types:

| Operation Type | Covered | Notes |
|----------------|---------|-------|
| transfer | No | No log available to replay |
| limit_order_create | No | No log available to replay |
| account_create | No | No log available to replay |
| account_update | No | No log available to replay |
| committee_member_update_global_parameters | No | No log available to replay |
| account_migrate_pq | No | No log available to replay |
| unblind_to_pq_account_operation | No | No log available to replay |
| confidential operations | No | Deprecated, not in replay range |

**Operations NOT covered:** All operations. No recorded mainnet block log
exists in the workspace, so no operation coverage can be demonstrated.
Once a log is obtained, this document must be updated with the actual
block range and the list of operations not present in the log.

### Consensus Checks

The following consensus checks are performed during replay:

1. **Block Header Validation**: Each block header is validated against
   the previous block, including block ID, timestamp, and witness
   signature.

2. **Chain Linkage**: Each block's `previous` field must match the
   previous block's `block_id`. Genesis blocks have no previous.

3. **Block Number Sequence**: Block numbers must be sequential with no
   gaps.

4. **Transaction Validation**: Each transaction is validated against
   chain rules, including operation structure.

5. **PQ Signature Verification**: All PQ signatures (ML-DSA-87, SLH-DSA,
   hybrid) are verified using dual verifier (OpenSSL + secondary backend).

6. **State Hash Verification**: State hashes computed during replay are
   compared against the state hashes recorded in the mainnet log.

7. **Authority Classification**: Each authority is classified as
   classical_only, mixed, pq_only, or and_hybrid, and the Gate G2
   migration metric is computed.

### Failure Reporting

All replay failures are reported with block number and offset. No block
that fails to replay is filtered out or silently skipped. This is a
hard requirement of the replay doctrine.

## Gate G2 Metric

Gate G2 requires 90% of active-account value to be migrated to PQ
authorities before the hard fork sunset. The replay computes the
following metric:

```
G2 Metric = (pq_only_value + and_hybrid_value) / total_value
```

Where:
- `pq_only_value`: Value in accounts with only PQ key authorities
- `and_hybrid_value`: Value in accounts with both classical and PQ keys
- `total_value`: Total value across all accounts

## Replay Procedure

1. Obtain a recorded mainnet log from a witness node
2. Run `tooling/replay_mainnet_log.py --log <path>`
3. Verify that all events replay without errors
4. Verify that PQ transactions are valid
5. Verify that state hashes are consistent
6. Compute Gate G2 migration metric

## Acceptance Criteria

| Criterion | Status |
|-----------|--------|
| All events replay without errors | Pending — no log available |
| PQ transactions are valid | Pending — no log available |
| State hashes are consistent | Pending — no log available |
| Gate G2 metric >= 90% | Pending — no log available |
| Failures reported, not filtered | Implemented |

## Evidence

Replay results are stored in `build/audit-round-<N>/replay-results.json`.

## Related Documents

- [BTS-PQ-1-A3 Repair Specification](../BTS-PQ-1-A3-Repair-Specification.md)
- [BTS-PQ-1-A3 Repair Implementation Plan](../superpowers/plans/2026-12-08-pqc-repair-adoption-plan.md)
- [BSIP-141: Confidential Operations Deprecation](BSIP-141-confidential-ops-deprecation.md)
- [BSIP-144: Legacy Sunset](BSIP-144-legacy-sunset.md)
