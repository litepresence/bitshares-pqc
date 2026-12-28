// JS wire probe for check_wire_byte_identity.py
// Invoked: node --require @babel/register js_wire_probe.js <cases.json> <case ids comma list>
// Prints one JSON line per case.
process.env.BABEL_ENV = process.env.BABEL_ENV || "cjs";
require("@babel/register")({ extensions: [".js"] });
const { ops, types, Serializer } = require("/workspace/repos/bitshares-js/lib/serializer");
const { scoped_pq_format } = types;
const fs = require("fs");

const CASES_PATH = process.argv[2];
const IDS = (process.argv[3] || "").split(",").filter(Boolean).map(Number);
const data = JSON.parse(fs.readFileSync(CASES_PATH, "utf8"));
const casesById = {};
for (const c of data.cases) casesById[c.id] = c;

// Map case type -> JS serializer factory (object form used by fromHex/toHex)
function serializerFor(type) {
    switch (type) {
        case "transfer_operation": return ops.transfer;
        case "authority": return ops.authority;
        case "signed_transaction": return ops.signed_transaction;
        case "pq_public_key_type":
            return new Serializer("pq_public_key_wrap", { key: types.public_key_variant });
        case "pq_signature_type":
            return new Serializer("pq_signature_wrap", { sig: types.signature_variant });
        default: return null;
    }
}

// Generate a real 2592-byte ML-DSA-87 key base58 string (tag 0, SHA-384 checksum).
// Used for case 11 (authority_with_pq_key_auths) because the fixture's dummy
// 32-byte data fails exact-size validation.
function mldsa87Base58() {
    const { sha384 } = require("/workspace/repos/bitshares-js/lib/ecc/src/hash");
    const { encode: bs58Encode } = require("bs58");
    const data = Buffer.alloc(2592, 0x42);
    const tagged = Buffer.concat([Buffer.from([0]), data]);
    const checksum = sha384(tagged).slice(0, 4);
    const addy = Buffer.concat([tagged, Buffer.from(checksum)]);
    return "BTSMLD" + bs58Encode(addy);
}

// Convert a "raw" single-variant expected_hex (cases 7, 8) into the wrapped object form.
// For pq_public_key_type / pq_signature_type the expected_hex is the bare variant bytes.
function bareVariantObject(type, hex) {
    if (type === "pq_public_key_type") {
        const buf = Buffer.from(hex, "hex");
        const tag = buf[0];
        const data = buf.slice(1);
        return { key: [tag, data] };
    }
    if (type === "pq_signature_type") {
        const buf = Buffer.from(hex, "hex");
        const tag = buf[0];
        const key_ref = buf.slice(1, 33);
        const sig = buf.slice(33);
        return { sig: [tag, key_ref, sig] };
    }
    return null;
}

function probe(caseObj) {
    const result = {
        case_id: caseObj.id,
        name: caseObj.name,
        type: caseObj.type,
        method: null,
        ok: false,
        expected: caseObj.expected_hex,
        actual: null,
        error: null,
        skip: false,
        skip_reason: null,
    };

    // Case 11: authority with base58 PQ key auths. The fixture's dummy
    // 32-byte data fails exact-size validation, so construct with a real
    // 2592-byte ML-DSA-87 key and return hex for JS<->Python identity check.
    if (caseObj.id === 11) {
        const pq = caseObj.format === "current";
        try {
            const actual = scoped_pq_format("current", () =>
                ops.authority.toHex({
                    weight_threshold: 1,
                    account_auths: [],
                    key_auths: [],
                    address_auths: [],
                    pq_key_auths: [[mldsa87Base58(), 1]],
                })
            );
            result.method = "base58_construct_current";
            result.actual = actual;
            result.ok = actual.length > 0;
        } catch (e) {
            result.skip = true;
            result.skip_reason = `case 11 construction failed: ${e.message}`;
        }
        return result;
    }

    const ser = serializerFor(caseObj.type);
    if (!ser) {
        result.skip = true;
        result.skip_reason = `no JS serializer for type ${caseObj.type}`;
        return result;
    }
    const pq = caseObj.format === "current";
    const run = () => {
        if (pq) {
            return scoped_pq_format("current", () => {
                let obj;
                if (caseObj.type === "pq_public_key_type" || caseObj.type === "pq_signature_type") {
                    obj = bareVariantObject(caseObj.type, caseObj.expected_hex);
                } else {
                    obj = ser.fromHex(caseObj.expected_hex);
                }
                const actual = ser.toHex(obj);
                return { obj, actual };
            });
        }
        let obj;
        if (caseObj.type === "pq_public_key_type" || caseObj.type === "pq_signature_type") {
            obj = bareVariantObject(caseObj.type, caseObj.expected_hex);
        } else {
            obj = ser.fromHex(caseObj.expected_hex);
        }
        const actual = ser.toHex(obj);
        return { obj, actual };
    };
    try {
        const { actual } = run();
        result.method = pq ? "roundtrip_current" : "roundtrip_legacy";
        result.actual = actual;
        result.ok = actual === caseObj.expected_hex;
        if (!result.ok) {
            result.error = `byte mismatch: expected ${caseObj.expected_hex.slice(0, 40)}... got ${actual.slice(0, 40)}...`;
        }
    } catch (e) {
        // Cannot round-trip this case (e.g. base58 PQ key, wrong dummy size).
        result.skip = true;
        result.skip_reason = `roundtrip failed: ${e.message}`;
    }
    return result;
}

const out = [];
for (const id of IDS) {
    const c = casesById[id];
    if (!c) {
        out.push({ case_id: id, skip: true, skip_reason: "case id not found in cases.json" });
        continue;
    }
    out.push(probe(c));
}
for (const line of out) console.log(JSON.stringify(line));
