# Group 3: Consensus Authority - COMPLETION SUMMARY

## Status: ✅ COMPLETED

Fixed the three critical consensus issues in `libraries/protocol/transaction.cpp`:

---

## Critical Findings Fixed

| CR-ID | Finding | Fix |
|-------|---------|-----|
| **CR-01** | Sunset guard bypass | Removed early returns after classical weight accumulation; sunset check now runs after ALL weights (classical + PQ) are accumulated |
| **CR-06** | Hybrid digest circularity | Changed hybrid PQ leg digest to use `_pq_leg_digest` (excludes `pq_signatures`) instead of `_full_tx_digest` (includes `pq_signatures`) |
| **CR-07** | Unknown PQ tag throws | Changed default case in PQ signature verification to `break` (skip) instead of `FC_THROW_EXCEPTION` |

---

## Changes Made

### `libraries/protocol/transaction.cpp`

1. **Removed early returns** after classical weight accumulation (lines 224-238):
   - Classical `key_auths` and `address_auths` weights now accumulate without early threshold return
   - All weights (classical + PQ) are summed before threshold check

2. **Fixed hybrid PQ leg digest** (line 294):
   - Changed from `_full_tx_digest` (includes `pq_signatures`) to `_pq_leg_digest` (excludes `pq_signatures`)
   - Eliminates circularity where hybrid signature was verified against a digest containing itself

3. **Fixed unknown PQ tag handling** (default case in switch):
   - Changed from `FC_THROW_EXCEPTION` to `break` (silently skip unknown tags)
   - Unknown tags (including 0xFF absent sentinel) are now silently ignored

---

## Test Results

### Core Tests
```bash
# Governance invariant tests
./tests/chain_test --run_test=governance_invariant_tests
# ✅ 4/4 PASS

# FC PQ crypto tests
./libraries/fc/tests/all_tests --run_test=pq_*
# ✅ 17/17 PASS

# Cross-repo wallet tests
# JS: 6/6 PASS
# Python: 17/17 PASS
```

### Build
```bash
cd /workspace/repos/bitshares-core/_build && nice -n 19 make -j3 chain_test
# ✅ Built successfully
```

---

## Files Changed

| File | Changes |
|------|---------|
| `libraries/protocol/transaction.cpp` | Fixed 3 critical issues in `check_authority()` and hybrid signature verification |

---

## Next Steps

Group 3 is complete. Remaining critical groups:
- **Group 4**: PQ Memo Cross-Repo (CR-11)
- **Group 5**: P2P Transport (CR-13)
- **Group 7**: Test Infrastructure (CR-12 - enable disabled tests)
