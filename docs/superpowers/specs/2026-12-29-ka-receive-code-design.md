# BTS-KA-1 receive code design

Date: 2026-12-29
Status: approach approved in conversation. Option A, signed receive payload. This document awaits final approval.
Resolves: RK-3, the BSIP-139 memo-to-arbitrary-PQ-key frontier item. BTS-KA-1 spec sections 6.3, D9, acceptance test AX-K10.
Lanes: JS-SDK via WP-K5.3, PY-CODECS and PY-WALLET via WP-K6.3. UX text feeds WP-K7 and WP-K8. No consensus changes.

## 1. Intent

A sender must be able to attach a BSIP-139 PQ memo to a key-addressed transfer
before the recipient key has ever touched the chain. The BTS-KA-1 spec requires
this in D9 and AX-K10 but never says where the sender gets the recipient's
ML-KEM-1024 encapsulation key, or how that key is bound to the 20-byte address.
This document defines the missing piece: a signed receive code that the
recipient shares alongside the address.

## 2. The gap

A key-addressed recipient is a 20-byte hash of an ML-DSA-87 signing key. The
claim operation reveals only the signing half. The private half never rides
the wire. A BSIP-139 memo needs the recipient's ML-KEM-1024 encapsulation key,
and the chain does not hold it pre-claim. Receive-first means no account and no
registry entry exist yet, so nothing on-chain can serve the sender. The memo is
encrypted at transfer time, before any claim can happen, so claim-time
publication can never help the transfer being made right now.

The encryption primitive is not the blocker. `pq_memo_encrypt` in core
(pq_memo.hpp line 72) takes a raw `mlkem_encapsulation_key`. The JS and Python
memo modules are the same shape. The account binding lives entirely in the
wallet lookup layer. What is missing is a definition of the out-of-band
artifact and its binding rule.

## 3. Goals

- Sender can attach a PQ memo to `key_transfer_operation` pre-claim.
- The memo key is cryptographically bound to the target address. A middleman
  who swaps the encapsulation key breaks a signature the sender verifies.
- Byte-identical receive-code parsing and serialization across JS and Python on
  shared golden vectors, following the AX-K1 discipline.
- One recipient action creates the key-address, and one export produces the
  code. Brainkey recovery restores both key halves.
- After the key is claimed, wallets prefer the chain-served memo key and warn
  when it differs from the code, which covers key rotation.
- Verification of a code works fully offline. No RPC required.

## 4. Non-goals

- No consensus changes. No new op fields, no wire-format changes, no changes to
  the 20-byte hash rule. The RK-2 authority path stays untouched.
- No claim-time `memo_kem_key` op field in this design. That option stays open
  only while ops 81 to 83 are gated off, and expires when Fork 3 activates.
- No cli_wallet wiring. WP-K4 owns `transfer_to_key` in the core wallet and will
  consume this design there.
- No new WP. The work slots into WP-K5.3 and WP-K6.3 as planned.

## 5. Anti-goals

- Deriving the ML-KEM key from the ML-DSA key. That is a new KEM construction
  and is forbidden by the BTS-KA-1 crypto frontier rule, section 0.3.7. The two
  keypairs stay independent, exactly like the account path where `pq_memo_key`
  is separate from authority keys.
- Changing the bare address. Address-only sends must always work, memo-less.
- Any mechanism that requires a chain lookup before a first memo can be sent.

## 6. Constraints

- CNSA 2.0 suite is fixed: ML-DSA-87, ML-KEM-1024, SHA-384, AES-256-GCM.
  FIPS 204 and 203 sizes are exact: public key 2592 bytes, encapsulation key
1568 bytes, signature 4627 bytes.
- Address codec is bech32m per BIP-350, HRP `bts`, 20-byte payload, 42-char
  addresses. The fc codec is committed under WP-K1. Golden vectors are pending
  there. The vectors produced by this design must stay consistent with the
  WP-K1 vectors when they land.
- The memo envelope is BSIP-139 verbatim. Cross-language KAT vectors already
  exist for `pq_memo_encrypt` and `pq_memo_decrypt` and are reused, per the
  spec rule that the generalization derives its vectors from the BSIP-139
  vectors.
- One branch per repo. JS work in bitshares-js, Python work in
  python-bitshares, shared fixtures generated from tooling.
- A single QR frame holds at most 2953 bytes, so any memo-capable code needs
  multiple frames, a file, or a link. This is accepted, not worked around.

## 7. Approaches considered

1. Signed receive payload. Chosen. The recipient shares a code containing both
   public halves plus an ML-DSA-87 signature binding the encapsulation key to
   the signing key. The sender verifies hash and signature, then encrypts.
   Pure SDK work, no consensus change.
2. Defer memos until the key is claimed. Rejected. It makes memo support
   conditional on recipient chain history, breaks D9 and AX-K10 as written,
   needs a deviation note, and leaves the receive-first story without its
   marquee capability during the only phase where key addressing matters.
3. Composite hash covering both key halves. Rejected. It reworks WP-K2, the
   RK-2 tests, and every golden vector across three stacks, yet still requires
   sharing about 4 KB pre-transfer. The signed payload achieves the same
   binding with none of that cost.
4. Deriving the KEM key from the signing key. Rejected before reaching the
   builder. New KEM construction, frontier stop.

## 8. The design

###8.1 Key-address identity

The recipient's wallet generates two independent keypairs in one action:

- ML-DSA-87 signing pair. The identity. The address is derived from it.
- ML-KEM-1024 memo pair. Carries memo capability. Never used for authority.

The address is `bech32m("bts", SHA-384(0x00 || mldsa_pk)[0..19])`, which is the
WP-K1 rule. The ML-KEM half does not affect the address. The two private halves
live in wallet v2 storage under Argon2id and AES-256-GCM.

Brainkey derivation follows BSIP-138. The derivation chain emits a seed for each
half: an ML-DSA-87 seed and a 64-byte ML-KEM-1024 seed per FIPS 203. One
recovery phrase restores both. Both SDKs already expose seed-based ML-KEM
keygen, for example `mlkem1024KeygenFromSeed` in JS.

### 8.2 Receive code format, BTS-KA-RECEIVE/v1

| Offset | Field | Bytes |
|--------|-------|-------|
| 0 | version | 1, must be 0x01 |
| 1 | flags | 1, must be 0x00 |
| 2 | identity, tag 0x00 then ML-DSA-87 public key |2593 |
| 2595 | memo key, tag 0x00 then ML-KEM-1024 encapsulation key | 1569 |
| 4164 | binding signature, ML-DSA-87 | 4627 |
| | total | 8791 |

The binding message is the exact byte string:

```
"BTS-KA-RECEIVE/v1" || 0x01 || 0x00 || 0x00 || mldsa_pk || 0x00 || mlkem_ek
```

The signature is ML-DSA-87 over that string with an empty FIPS 204 context.
Domain separation lives inside the message, matching the per-key message
discipline already used in `transaction.cpp`. The domain separator has no NUL
terminator. Version and flags are inside the signed message so a code cannot be
reinterpreted under a different framing.

###8.3 Sender verification, fail closed

The wallet performs these checks in order and rejects on any failure:

1. Parse exact-size fields. Wrong total length rejects. No length prefixes.
2. Version must be 0x01. Flags must be 0x00. Unknown flags reject.
3. Identity tag must be 0x00. Extract the 2592-byte public key.
4. Derive the address from the identity and compare it to the address the
   sender targeted. Mismatch rejects.
5. Memo tag must be 0x00. Extract the 1568-byte encapsulation key.
6. Verify the ML-DSA-87 signature over the binding message. Failure rejects.
7. Only now is the recipient memo-capable. The memo box unlocks.

A middleman who swaps the encapsulation key breaks step 6. A middleman who
swaps the whole code hands the sender their own address, which step4 surfaces
as an address mismatch unless the victim was deceived about the address itself.
That residual risk is the same as pasting any wrong address and no protocol
removes it.

###8.4 Memo encryption

The sender encrypts with the existing BSIP-139 primitive:
`pq_memo_encrypt(ek, plaintext)`. The envelope goes into
`memo_data::pq_ciphertext`. Classical `from` and `to` fields stay zero, per
the key transfer validation rule in the BTS-KA-1 spec, section 5 line 228. No
new cryptographic construction exists in this step, which is what keeps RK-3
out of frontier territory.

### 8.5 Recipient flow

1. One action, `create key-address`. The wallet generates both pairs, derives
   the address, stores both private halves.
2. `Share receive code` exports the 8791-byte code. The address is derivable
   from it, so the code alone is a complete introduction.
3. `Copy address` stays available for memo-less sends. The 42-char string never
   grows.

### 8.6 Post-claim preference

After the recipient claims or purchases a name, an account exists and the
holder can register the same encapsulation key as the account's
`options.pq_memo_key` through existing BSIP-139 and BSIP-140 machinery.

Wallet rule, newest authenticated key wins:

- If the key is claimed and a chain-served memo key exists, prefer it.
- If the chain key differs from the code key, warn that the recipient rotated
  their memo key and use the chain key.
- If unclaimed, use the code key.
- If the sender holds no code and the key is unclaimed, no memo is possible.
  Offer to send without memo or request the code.

The chain join is key-hash to account via the existing
`account_to_pq_key_hash_memberships` index, then account to memo key via the
registry. The API surface for that join is WP-K4 scope. Until WP-K4 ships,
SDKs run payload-only and skip the chain-preference branch.

### 8.7 Transport encodings

The8791-byte binary is the canonical form. All tests pin it. Transports are not
consensus:

- Raw binary for files and QR frames. Eight frames at about1.2 KB each, any
  QR fountain scheme. Hardware wallets already normalize animated QR for PSBTs.
- base64url without padding for text and URI use. 11722 characters.
- Hosted link: a URL per address that serves the binary. The wallet fetches and
  verifies offline rules still apply, since the signature is checked locally.

###8.8 Known limitation, the stale code

An out-of-band code cannot be revoked. If the recipient rotates the ML-KEM key,
old codes still verify, because the old signature is genuinely valid, but new
memos encrypt to the retired key and become undecryptable. Mitigations:

- The post-claim chain preference covers this once an account exists.
- BSIP-157 UX text tells users to request a fresh code when memos fail.
- Wallets may show code age and suggest a refresh.

This limitation is accepted. It does not affect funds, which are bound to the
signing key hash at all times.

## 9. Test and acceptance plan

Golden vectors, generated by a tooling script and consumed by both SDKs:

- At least 4 valid codes. Round-trip byte-identity between JS and Python.
- Negative vectors, each must reject: tampered public key, tampered
  encapsulation key, tampered signature, truncated payload, wrong tag,
  wrong version, nonzero flags, address mismatch.

AX-K10 end-to-end test in each SDK:

- Generate the dual key, build the code, verify it, encrypt a memo, decrypt
  with the ML-KEM private half. Assert only the target private half decrypts.
  Assert classical memo fields are zero.
- Decrypt a core-produced BSIP-139 envelope in JS and Python to prove the
  envelope path is unchanged. Reuse the existing cross-language KAT vectors.

Consistency, not blocking: address derivation must match WP-K1 fc vectors when
those land.

## 10. Left to the builder

- bitshares-js, branch in the WP-K5 lane: `lib/ecc/src/receiveCode.js` with
  parse, verify, export. TransactionBuilder `transfer_to_key` memo wiring that
  accepts a parsed code or an explicit encapsulation key. Tests under
  `test/ecc` and `test/serializer`.
- python-bitshares, branch in the WP-K6 lane: `bitsharesbase/pq/receive_code.py`
  with the same surface. TransactionBuilder and `BitShares.transfer` routing.
  Tests under `tests`.
- `tooling/gen_receive_code_vectors.py`, shared fixture generator, JSON plus
  binary output. Both SDK test suites consume the same files.
- UX text for BSIP-157, WP-K7 and WP-K8 scope: two share buttons, the stale
  code caveat, the request-a-fresh-code guidance, exchange hosting note.
- TODO.md and PLAN.md updates: RK-3 moves from frontier to resolved with this
  document as the design of record.

## 11. Spec provenance

- BTS-KA-1 section 6.3 anticipated exactly this generalization and its rule is
  satisfied: the BSIP-139 construction is reused verbatim, the generalization
  requires no new KEM construction, and the vectors derive from the BSIP-139
  vectors.
- D9 and AX-K10 are implemented as written. No deviation note is required
  against the BTS-KA-1 spec.
- The gap this document fills is the unspecified binding mechanism for the
  out-of-band memo key. Implementing branch READMEs cite this document as the
  design of record for that mechanism.
- No conflict with external standards. FIPS 203 and 204 constructions are used
  as specified.
