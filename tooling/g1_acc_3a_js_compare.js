// G1-ACC-3a: JS side — authority serialization with base58 PQ key auths.
// Prints "JS hex:<hex>" on stdout for comparison with Python.

global.Buffer = require("/workspace/repos/bitshares-js/node_modules/safe-buffer").Buffer;

require("/workspace/repos/bitshares-js/node_modules/@babel/register")({
    extensions: [".js"],
});

const { ops, types } = require("/workspace/repos/bitshares-js/lib/serializer");
const { sha384 } = require("/workspace/repos/bitshares-js/lib/ecc/src/hash");
const { encode: bs58Encode } = require("/workspace/repos/bitshares-js/node_modules/bs58");
const Buffer = require("/workspace/repos/bitshares-js/node_modules/safe-buffer").Buffer;

// Build a real 2592-byte ML-DSA-87 key base58 string.
const data = Buffer.alloc(2592, 0x42);
const tagged = Buffer.concat([Buffer.from([0]), data]);
const checksum = sha384(tagged).slice(0, 4);
const addy = Buffer.concat([tagged, Buffer.from(checksum)]);
const b58Key = "BTSMLD" + bs58Encode(addy);

const authority = {
    weight_threshold: 1,
    account_auths: [],
    key_auths: [],
    address_auths: [],
    pq_key_auths: [[b58Key, 1]],
};

const hex = types.scoped_pq_format("current", () =>
    ops.authority.toHex(authority)
);

console.log("JS hex:" + hex);

// Also verify base58 and [tag,data] forms match.
const fromTagData = {
    weight_threshold: 1,
    account_auths: [],
    key_auths: [],
    address_auths: [],
    pq_key_auths: [[[0, data], 1]],
};
const hexTagData = types.scoped_pq_format("current", () =>
    ops.authority.toHex(fromTagData)
);

if (hex !== hexTagData) {
    console.error("MISMATCH: base58 form != [tag,data] form");
    process.exit(1);
}
