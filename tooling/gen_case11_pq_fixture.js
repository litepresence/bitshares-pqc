// Generates a valid base58 PQ key (tag 0 = ML-DSA-87, 2592-byte data) for
// wire_corpus_interop.test.js case 11, computes the expected authority wire
// hex independently, verifies it against the real JS serializer output, and
// writes the result into test/fixtures/wire/cases.json.
//
// Wire format (authority, current/PQ format):
//   uint32 LE weight_threshold (=1)          -> 01 00 00 00
//   varuint32 account_auths count (=0)       -> 00
//   varuint32 key_auths count (=0)           -> 00
//   varuint32 address_auths count (=0)       -> 00
//   varuint32 pq_key_auths count (=1)        -> 01
//   entry: public_key_variant [tag 0, data(2592)] -> 00 + 2592 bytes
//          uint16 LE weight (=1)             -> 01 00
//
// base58 PQ key format (core): prefix + bs58encode(tag || data ||
// SHA-384(tag||data)[:4]) ; decoding: bs58decode(body) -> tag||data||checksum.

const crypto = require("crypto");
const fs = require("fs");
const path = require("path");
const bs58 = require("bs58");

const REPO = "/workspace/repos/bitshares-js";
const CASES_PATH = path.join(REPO, "test/fixtures/wire/cases.json");

// ---- 1. Generate the key ----
const data = crypto.randomBytes(2592); // ML-DSA-87 public key bytes
const payload = Buffer.concat([Buffer.from([0x00]), data]); // tag + data, 2593 bytes
const checksum = crypto.createHash("sha384").update(payload).digest().slice(0, 4);
const fullBuffer = Buffer.concat([payload, checksum]); // 2597 bytes
const base58 = "BTSMLD" + bs58.encode(fullBuffer);

// Sanity-check: re-decode like _pq_public_key_from_base58 does.
const decoded = Buffer.from(bs58.decode(base58.slice("BTSMLD".length)), "binary");
const decPayload = decoded.slice(0, -4);
const decChecksum = decoded.slice(-4);
const decExpected = crypto.createHash("sha384").update(decPayload).digest().slice(0, 4);
let checksumOk = true;
for (let i = 0; i < 4; i++) {
    if (decExpected[i] !== decChecksum[i]) checksumOk = false;
}
if (!checksumOk) throw new Error("self-check: checksum mismatch");
if (decPayload[0] !== 0x00) throw new Error("self-check: wire tag not 0");
if (decPayload.slice(1).length !== 2592) throw new Error("self-check: data not 2592 bytes");

// ---- 2. Independent expected_hex computation ----
// weight_threshold(4) + 3 zero varuint counts + pq count(1) + tag(0)
const prefix = Buffer.concat([
    Buffer.from([0x01, 0x00, 0x00, 0x00]), // uint32 LE weight_threshold = 1
    Buffer.from([0x00]), // account_auths count
    Buffer.from([0x00]), // key_auths count
    Buffer.from([0x00]), // address_auths count
    Buffer.from([0x01]), // pq_key_auths count
    Buffer.from([0x00]), // tag 0
]);
const weight = Buffer.from([0x01, 0x00]); // uint16 LE weight = 1
// prefix already ends with the tag byte 0x00; append raw data (2592 bytes),
// not payload (which would repeat the tag).
const expectedBuf = Buffer.concat([prefix, data, weight]);
const expectedHex = expectedBuf.toString("hex");

// ---- 3. Verify against the real JS serializer (babel-registered ES modules) ----
require("@babel/register");
const {ops, types} = require(path.join(REPO, "lib/serializer"));

let actualHex;
try {
    actualHex = types.scoped_pq_format("current", () =>
        ops.authority.toHex({
            weight_threshold: 1,
            account_auths: [],
            key_auths: [],
            address_auths: [],
            pq_key_auths: [[base58, 1]],
        })
    );
} catch (e) {
    throw new Error("serializer toHex threw: " + e.message);
}

console.log("BASE58:" + base58);
console.log("EXPECTED_HEX_LEN_CHARS:" + expectedHex.length);
console.log("ACTUAL_HEX_LEN_CHARS:" + actualHex.length);
console.log("MATCH:" + (expectedHex === actualHex));

if (expectedHex !== actualHex) {
    console.log("EXPECTED_HEX:" + expectedHex);
    console.log("ACTUAL_HEX:" + actualHex);
    throw new Error("independent expected_hex does not match serializer output");
}

// ---- 4. Write into cases.json ----
const cases = JSON.parse(fs.readFileSync(CASES_PATH, "utf8"));
let found = false;
for (const c of cases.cases) {
    if (c.id === 11) {
        c.fields.pq_key_auths = [[base58, 1]];
        c.expected_hex = expectedHex;
        found = true;
        break;
    }
}
if (!found) throw new Error("case 11 not found in cases.json");

fs.writeFileSync(CASES_PATH, JSON.stringify(cases, null, 2) + "\n");
console.log("WRITTEN:" + CASES_PATH);
