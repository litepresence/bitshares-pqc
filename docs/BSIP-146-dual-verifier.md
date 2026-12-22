# BSIP-146: Dual-Implementation Consensus Verification and Disagreement Telemetry

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Consensus  
**Created:** 2026-12-08  
**Replaces:** None (new)  
**Spec Section:** 4.3, 8.3  
**Acceptance Gate:** AX-R7  

## Abstract

This BSIP documents the dual-implementation consensus verification for post-quantum cryptographic primitives. The current implementation provides dual verification for ML-DSA-87 signature verification only (ML-KEM-1024 decapsulation dual verification is deferred to Fork 2 per the A3 Repair Specification). A disagreement between backends increments a telemetry counter, logs at error level, and causes the transaction/block to be rejected. The `witness_node` refuses to produce blocks when dual verification is unavailable.

## Motivation

A single implementation of a cryptographic primitive is a single point of silent failure. A bug in one backend that accepts an invalid signature or rejects a valid one would either allow theft or halt the chain. Two independently written backends that agree on all NIST ACVP known-answer tests provide strong evidence of correctness; a disagreement is a bug that must be observed before a block is produced.

## Rationale

The dual-verifier design follows these principles:

1. **Single implementation is a single point of failure:** A bug in one backend that accepts invalid signatures or rejects valid ones would enable theft or halt the chain. Two independent backends agreeing on all NIST ACVP known-answer tests provide strong evidence of correctness.
2. **Disagreement = reject:** If the two backends disagree, the block/transaction is rejected. This prevents a buggy backend from silently accepting invalid signatures.
3. **Telemetry + fault injection:** Disagreement counter and fault injection tests ensure the dual-verifier infrastructure is actually tested, not just present in code.
4. **ML-DSA-87 first:** ML-KEM-1024 dual verification is deferred to Fork 2 because standardization and implementation maturity lag behind ML-DSA-87.

## Specification

### Dual Verifier Architecture

The following PQ primitives are covered by dual verification on the consensus path:

| Primitive | Primary Backend | Secondary Backend |
|-----------|-----------------|-------------------|
| ML-DSA-87 sign/verify | Vendored pinned C implementation (FIPS 204) | OpenSSL 3.5 `EVP_DigestSign/Verify` or AWS-LC |

ML-KEM-1024 dual verification is deferred to Fork 2 per the A3 Repair Specification.

The backends are selected at build time via `FC_PQ_IMPL` (default: openssl). Both must be present when `FC_PQ_REQUIRE_DUAL_VERIFIER` is defined.

### Verification Flow

```cpp
struct verify_result {
    bool primary;
    bool secondary;
    bool agree() const { return primary == secondary; }
};

verify_result verify_mldsa87(const mldsa87_public_key& pk,
                             const std::vector<char>& msg,
                             const std::vector<char>& sig);
// ML-KEM-1024 dual verification deferred to Fork 2
```

1. Both backends execute the verification
2. If `agree() == true` and result is `true` → accept
3. If `agree() == true` and result is `false` → reject (both agree invalid)
4. If `agree() == false` → **reject**, increment `verifier_disagreement_count()`, log at error level with context (algorithm, key_id, message hash)

### Telemetry

- `uint64_t verifier_disagreement_count()` — cumulative counter since process start
- `void reset_verifier_disagreement_count()` — for testing
- `bool dual_verification_available()` — true iff both backends compiled and initialized
- Exported via `database_api::get_node_health` for monitoring

### Consensus Build Requirement

When `FC_PQ_REQUIRE_DUAL_VERIFIER` is defined (mandatory for `witness_node`):
- Missing second backend = compile error
- `witness_node` refuses to produce blocks if `dual_verification_available() == false`

### Fault Injection Testing

The secondary backend path includes a fault injection hook (`detail::inject_fault`) for testing. The test `injected_fault_is_detected` flips one bit in the secondary path and asserts:
- `agree() == false`
- Disagreement counter increments
- Error log emitted

## Acceptance Criteria

- ML-DSA-87 signature verification uses dual backends (primary + secondary).
- Disagreement between backends rejects the block/transaction and increments `verifier_disagreement_count()`.
- `verifier_disagreement_count()` accessible via `database_api::get_node_health()`.
- Fault injection test `injected_fault_is_detected` flips one bit in secondary path and asserts `agree() == false` and counter increments.
- `FC_PQ_REQUIRE_DUAL_VERIFIER` defined: missing second backend = compile error; `witness_node` refuses to produce blocks if `dual_verification_available() == false`.
- All NIST ACVP known-answer tests pass on both backends for ML-DSA-87.

## Backward Compatibility

- Legacy secp256k1 verification unchanged (single backend, well-audited)
- Dual verification applies to ML-DSA-87 signature verification; ML-KEM-1024 deferred to Fork 2
- Historical block verification uses legacy path only

## Test Vectors

AX-R7 passes when:
1. All ACVP known-answer tests pass on both backends
2. Fault injection test detects every injected fault
3. Disagreement counter is reachable and alerting
4. `witness_node` built with `FC_PQ_REQUIRE_DUAL_VERIFIER` refuses to start without dual verification

## Merged position

This BSIP was merged into the BTS-PQ-1 hard fork implementation in Phase 3 (Tasks 3.1-3.7) and Phase 4 (Tasks 4.1-4.2).

### Implementation status: IMPLEMENTED

### Code locations

- `fc/crypto/pq_verifier.hpp/.cpp` — dual verifier with primary/secondary backends and disagreement telemetry
- `verify_mldsa87()` — ML-DSA-87 verification with two-backend agreement check
- `pq_dual_verify()` — entry point for consensus-critical PQ signature verification

## Copyright

This document is licensed under the MIT license.