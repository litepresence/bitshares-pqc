// G1-ACC-3a: JS side — base58 PQ key string decoding in
// Types.public_key_variant.fromObject + authority serialization byte-identity.
//
// Run: cd /workspace/repos/bitshares-js && node --require /workspace/tooling/g1_acc_3a_js_test.js
// (sets global.Buffer before bitsharesjs-ws loads ws which needs it)

global.Buffer = require("/workspace/repos/bitshares-js/node_modules/safe-buffer").Buffer;

require("/workspace/repos/bitshares-js/node_modules/@babel/register")({ extensions: [".js"] });

const { ops, types } = require("/workspace/repos/bitshares-js/lib/serializer");
const { sha384 } = require("/workspace/repos/bitshares-js/lib/ecc/src/hash");
const { encode: bs58Encode } = require("/workspace/repos/bitshares-js/node_modules/bs58");
const Buffer = require("/workspace/repos/bitshares-js/node_modules/safe-buffer").Buffer;

const PREFIX_MLDSA_87 = "BTSMLD";
const PREFIX_SHA256_COMMITMENT = "BTSCOM";

let passed = 0;
let failed = 0;

function assert(cond, msg) {
    if (!cond) {
        failed++;
        console.log("  FAIL: " + msg);
    } else {
        passed++;
        console.log("  pass: " + msg);
    }
}

function assertEqual(a, b, msg) {
    if (a !== b) {
        failed++;
        console.log("  FAIL: " + msg + " (expected " + b + ", got " + a + ")");
    } else {
        passed++;
        console.log("  pass: " + msg);
    }
}

function assertBufferEqual(a, b, msg) {
    if (!a.equals(b)) {
        failed++;
        console.log("  FAIL: " + msg + " (buffers differ)");
    } else {
        passed++;
        console.log("  pass: " + msg);
    }
}

function assertThrows(fn, msgPattern, msg) {
    try {
        fn();
        failed++;
        console.log("  FAIL: " + msg + " (expected throw)");
    } catch (e) {
        if (msgPattern.test(e.message)) {
            passed++;
            console.log("  pass: " + msg);
        } else {
            failed++;
            console.log("  FAIL: " + msg + " (wrong error: " + e.message + ")");
        }
    }
}

// ---------- Helper: build a base58 PQ key string ----------
function mldsa87Base58(data) {
    const tagged = Buffer.concat([Buffer.from([0]), data]);
    const checksum = sha384(tagged).slice(0, 4);
    const addy = Buffer.concat([tagged, Buffer.from(checksum)]);
    return PREFIX_MLDSA_87 + bs58Encode(addy);
}

function sha256CommitmentBase58(data) {
    const tagged = Buffer.concat([Buffer.from([3]), data]);
    const checksum = sha384(tagged).slice(0, 4);
    const addy = Buffer.concat([tagged, Buffer.from(checksum)]);
    return PREFIX_SHA256_COMMITMENT + bs58Encode(addy);
}

function mlDsa65Base58(data) {
    const tagged = Buffer.concat([Buffer.from([1]), data]);
    const checksum = sha384(tagged).slice(0, 4);
    const addy = Buffer.concat([tagged, Buffer.from(checksum)]);
    return "BTSMLD65" + bs58Encode(addy);
}

console.log("=== G1-ACC-3a JS: base58 PQ key fromObject decoding ===");

// Test 1: BTSMLD (tag 0, 2592 bytes)
{
    const data = Buffer.alloc(2592, 0x42);
    const b58 = mldsa87Base58(data);
    const result = types.public_key_variant.fromObject(b58);
    assertEqual(result[0], 0, "BTSMLD decodes to tag 0");
    assertBufferEqual(result[1], data, "BTSMLD decodes to correct 2592-byte data");
}

// Test 2: BTSCOM (tag 3, 32 bytes)
{
    const data = Buffer.alloc(32, 0x42);
    const b58 = sha256CommitmentBase58(data);
    const result = types.public_key_variant.fromObject(b58);
    assertEqual(result[0], 3, "BTSCOM decodes to tag 3");
    assertBufferEqual(result[1], data, "BTSCOM decodes to correct 32-byte data");
}

// Test 3: Reject reserved tag 1 (BTSMLD65)
{
    const data = Buffer.alloc(1952, 0x42);
    const b58 = mlDsa65Base58(data);
    assertThrows(
        () => types.public_key_variant.fromObject(b58),
        /reserved tag 1/,
        "BTSMLD65 (tag 1) is rejected"
    );
}

// Test 4: Reject unknown prefix
{
    assertThrows(
        () => types.public_key_variant.fromObject("BTSXXXX1234567890"),
        /unknown PQ key prefix/,
        "unknown prefix is rejected"
    );
}

// Test 5: Reject wrong size for tag 0 (32 bytes instead of 2592)
{
    const data = Buffer.alloc(32, 0x42);
    const tagged = Buffer.concat([Buffer.from([0]), data]);
    const checksum = sha384(tagged).slice(0, 4);
    const addy = Buffer.concat([tagged, Buffer.from(checksum)]);
    const b58 = PREFIX_MLDSA_87 + bs58Encode(addy);
    assertThrows(
        () => types.public_key_variant.fromObject(b58),
        /expects 2592 bytes/,
        "32-byte tag 0 key is rejected"
    );
}

// Test 6: Reject wrong size for tag 3 (16 bytes instead of 32)
{
    const data = Buffer.alloc(16, 0x42);
    const tagged = Buffer.concat([Buffer.from([3]), data]);
    const checksum = sha384(tagged).slice(0, 4);
    const addy = Buffer.concat([tagged, Buffer.from(checksum)]);
    const b58 = PREFIX_SHA256_COMMITMENT + bs58Encode(addy);
    assertThrows(
        () => types.public_key_variant.fromObject(b58),
        /expects 32 bytes/,
        "16-byte tag 3 key is rejected"
    );
}

console.log("\n=== G1-ACC-3a JS: authority serialization byte-identity ===");

const PQ_KEY_2592 = Buffer.alloc(2592, 0x42);
const b58Key = mldsa87Base58(PQ_KEY_2592);

// Construct authority from base58 string
const fromBase58 = {
    weight_threshold: 1,
    account_auths: [],
    key_auths: [],
    address_auths: [],
    pq_key_auths: [[b58Key, 1]],
};
const hexFromBase58 = types.scoped_pq_format("current", () =>
    ops.authority.toHex(fromBase58)
);

// Construct authority from [tag, data] form (existing supported path)
const fromTagData = {
    weight_threshold: 1,
    account_auths: [],
    key_auths: [],
    address_auths: [],
    pq_key_auths: [[[0, PQ_KEY_2592], 1]],
};
const hexFromTagData = types.scoped_pq_format("current", () =>
    ops.authority.toHex(fromTagData)
);

assertEqual(
    hexFromBase58,
    hexFromTagData,
    "base58 string and [tag, data] form produce identical authority bytes"
);

console.log("  hex: " + hexFromBase58);

console.log("\n=== Results: " + passed + " passed, " + failed + " failed ===");
process.exit(failed > 0 ? 1 : 0);
