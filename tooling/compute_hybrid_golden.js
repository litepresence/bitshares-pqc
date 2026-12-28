// Compute the canonical hybrid-leg digest golden vector for SDK-1.
//
// SHA-384("BTS-PQ-HYBRID/v1" || chain_id(32) || tx_digest(32) ||
//         classical_sig(N) || key_ref(32))  -> 48 bytes
//
// Matches C++ `pq_signature_store::hybrid_leg_digest()` byte-for-byte:
//   raw domain string (no length prefix), raw 32-byte chain_id,
//   raw 32-byte tx_digest, raw classical signature bytes, raw 32-byte key_ref.
const crypto = require("crypto");

const domain = Buffer.from("BTS-PQ-HYBRID/v1", "utf8");
const chainId = Buffer.from("aa".repeat(32), "hex"); // 32 bytes
const txDigest = Buffer.from("bb".repeat(32), "hex"); // 32 bytes
const classicalSig = Buffer.alloc(65, 0xcc); // 65 bytes
const keyRef = Buffer.alloc(32, 0xdd); // 32 bytes

const preimage = Buffer.concat([domain, chainId, txDigest, classicalSig, keyRef]);
const digest = crypto.createHash("sha384").update(preimage).digest();

console.log("domain_len", domain.length);
console.log("preimage_len", preimage.length, "(expect 16+32+32+65+32 = 177)");
console.log("digest_len", digest.length, "(expect 48)");
console.log("golden_hex", digest.toString("hex"));
