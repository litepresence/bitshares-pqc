# Group 5: P2P Transport - PARTIAL COMPLETION

## Status: ⚠️ PARTIAL

Fixed the session key derivation parameter ordering (CR-13), but the test still crashes and needs further investigation.

---

## Fixes Applied

### Fixed: Session Key Derivation Parameter Ordering (CR-13)
**File:** `tests/tests/p2p_pq_tests.cpp`
- **Issue:** Responder was passing EK parameters in wrong order to `derive_p2p_session_key`
- **Fix:** Both initiator and responder now pass `initiator_ek.data(), responder_ek.data()` consistently

### Test Status
- **pq_session_key_derivation_matches_both_peers:** ❌ CRASH (memory access violation at 0x0)
- Other P2P tests: Disabled

### Root Cause (Under Investigation)
The test crashes after classical ECDH verification, during ML-KEM operations or `derive_p2p_session_key`. Possible causes:
1. Null pointer dereference in ML-KEM operations with seed-generated keys
2. Vector size mismatch in `derive_p2p_session_key`
3. Null pointer in HKDF derivation

### Test Results
- ML-KEM ACVP tests: ✅ PASS (including keypair_from_seed)
- P2P session key test: ❌ CRASH (needs further debugging)

---

## Next Steps for Group 5
1. Debug the null pointer dereference in `derive_p2p_session_key` or ML-KEM operations
2. Verify seed-generated EK/DK pairs work correctly with encaps/decaps
3. Check vector sizes in `derive_p2p_session_key` parameters
4. Consider adding assertions for vector sizes

---

## Files Modified
| File | Changes |
|------|---------|
| `tests/tests/p2p_pq_tests.cpp` | Fixed parameter order in `derive_p2p_session_key` call |
