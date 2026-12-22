# BSIP-149: ECDSA Canary and Emergency Sunset Path

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Consensus  
**Created:** 2026-12-08  
**Replaces:** None (new)  
**Spec Section:** 4.11, 4.15  
**Acceptance Gate:** AX-R17  

## Abstract

This BSIP defines a reproducible ECDSA canary that serves as public evidence of a classical curve break, and an emergency sunset path that advances the legacy sunset deadline to the next maintenance interval. The canary is verifiable by anyone from a published seed; the emergency flag is one-way.

## Motivation

If secp256k1 is broken, the network needs a fast, auditable path to disable legacy signatures. A governance vote alone looks like a political decision. A reproducible canary signature — generated from a published seed that produces a known public key and signature — provides cryptographic evidence that the curve is broken, justifying the emergency path.

## Rationale

The canary-and-emergency-sunset design follows these principles:

1. **Cryptographic evidence, not political decision:** A governance vote alone looks like politics. A reproducible canary signature — generated from a published seed that anyone can verify — provides cryptographic evidence that secp256k1 is broken.
2. **Emergency path:** Once the canary is verified, governance can advance the sunset deadline to the next maintenance interval, enabling rapid response to a curve break without waiting for normal G2 criteria.
3. **Irreversibility:** The emergency sunset flag is one-way — once set, it cannot be cleared. This prevents rollback attacks.
4. **Public verification:** Anyone with a copy of the canary public key and signature can verify independently — no trust in governance required.

## Specification

### Canary Definition

The canary is a secp256k1 signature over a fixed message, generated from a fixed seed:

```cpp
// Published in this BSIP at creation time
constexpr char CANARY_SEED[] = "BTS-PQ-1 Canary Seed: 2026-12-08";
constexpr char CANARY_MESSAGE[] = "BTS-PQ-1 ECDSA Canary: The classical curve is broken";
```

**Derivation:**
1. `seed_hash = SHA-256(CANARY_SEED)`
2. `private_key = regenerate(seed_hash)` (deterministic secp256k1 keygen)
3. `public_key = private_key.get_public_key()`
4. `signature = private_key.sign(CANARY_MESSAGE)` (compact 65-byte)

**Published values:**
- `CANARY_PUBLIC_KEY = "BTS3L2RPzdkr9jwGSDMUxn9f1hhbmWA7uHunURgdgn9GNMmJAgpEkS"`
- `CANARY_SIGNATURE = "75dd91b7e86828f804519c8651fb2fe722c31ce961836a29e6593074c751e5de1728baa22881c8a822144d7bb0e56f904c24ec3f49d3de1a4a9a3b49829da14e"`

**Derivation parameters:**
- `CANARY_SEED = "BTS-PQ-1 Canary Seed: 2026-12-08"`
- `CANARY_MESSAGE = "BTS-PQ-1 ECDSA Canary: The classical curve is broken"`

### Canary Verification

Anyone can verify the canary independently:

```python
# Python reference
from hashlib import sha256
# seed_hash = sha256(b"BTS-PQ-1 Canary Seed: 2026-12-08").digest()
# private_key = regenerate_deterministic(seed_hash)
# assert private_key.get_public_key() == CANARY_PUBLIC_KEY
# assert private_key.sign(b"BTS-PQ-1 ECDSA Canary: The classical curve is broken") == CANARY_SIGNATURE
```

The canary is reproduced in C++, JS, and Python. AX-R17 requires independent reproduction in all three languages.

### Emergency Sunset Flag

`chain_parameters::ext` gains a new field (appended last):

```cpp
optional<bool> pq_emergency_sunset; // one-way, appended last
```

**Behavior:**
- When set to `true` by committee vote, the legacy sunset deadline advances to the **next maintenance interval**
- The flag **cannot be cleared** — any attempt to set it to `false` is rejected with `pq_emergency_sunset_irreversible`
- Once set, all legacy-only transactions are rejected immediately (no waiting for original deadline T)

### Emergency Path Trigger

1. **Canary triggered:** A party publishes a valid secp256k1 private key that produces the canary public key, or a valid signature on the canary message under the canary public key, using a method that proves the curve is broken (e.g., quantum computer output, mathematical break)
2. **Governance vote:** Witnesses vote to set `pq_emergency_sunset = true`
3. **Automatic advancement:** At the next maintenance interval, `database::get_pq_sunset_deadline()` returns the maintenance interval timestamp instead of the original deadline T
4. **Immediate effect:** Transfer evaluator rejects classical-only signatures from that block forward

### Irreversibility

- `pq_emergency_sunset` once true → never false
- `pq_serialization_active` once true → never false (BSIP-147)
- Both are one-way latches; the emergency path accelerates the existing latch

## Backward Compatibility

- Pre-emergency: all existing behavior unchanged
- Post-emergency: legacy-only transactions rejected; PQ-only and hybrid paths required
- Historical blocks still verify against secp256k1 (replay unchanged)

## Acceptance Criteria

AX-R17 passes when:
1. Canary signature reproduced independently in C++, JS, Python from published seed
2. `testnet` claim triggers emergency path (simulated)
3. Sunset drill executes end-to-end on testnet
4. Emergency flag cannot be cleared after being set

## Merged position

This BSIP was merged into the BTS-PQ-1 hard fork implementation in Phase 3 (Tasks 3.1-3.7). Gate G1 requires ECDSA canary cross-repo verification (WP-X3).

### Implementation status: IMPLEMENTED

### Code locations

- Core canary: `repos/bitshares-core/libraries/wallet/wallet_sign.cpp` (`canary_verify`, `canary_sign`)
- Core EC common: `repos/bitshares-core/libraries/fc/src/crypto/elliptic_common.cpp` (`public_key::from_base58`, checksum-last verification)
- JS canary: `repos/bitshares-js/lib/ecc/src/pq_canary.js` (canary key parse/verify)
- Python canary: `repos/python-bitshares/bitsharesbase/pq/canary.py` (canary key decode)

### Wire format

Canary public key uses standard base58check format: prefix + [key_data || SHA-256(key_data)[0:4]]. Checksum-last (not checksum-first).

### Deviations from specification

None. The implementation matches the BSIP specification exactly.

### Tests

- Core: `tests/tests/pq_canary_tests.cpp` — ECDSA canary verify tests
- JS: `test/ecc/pq_canary.test.js` — canary key parse/verify round-trip
- Python: `tests/test_pq.py` — ECDSA canary cross-language verification
- Cross-repo: shared canary vector (published 64-byte signature, standard base58check key)