#!/usr/bin/env python3
"""Generate expected_hex for wire corpus cases in cases.json.

Loads each case, builds the corresponding Python object, serializes it,
and outputs the expected hex. Results are printed as JSON to update
cases.json with expected_hex values.
"""

import json
import sys
import os

sys.path.insert(0, ".")

from bitsharesbase.operations import (
    Transfer,
    Account_create,
    Account_update,
    Witness_update,
    Proposal_create,
    Account_migrate_pq_operation,
    Unblind_to_pq_account_operation,
    Proposal_update,
    Limit_order_create,
    Limit_order_cancel,
    Call_order_update,
    Asset_create,
    Asset_update,
    Asset_publish_feed,
)
from bitsharesbase.objects import (
    Permission,
    PublicKey,
    ObjectId,
)
from bitsharesbase.pq.variants import (
    PublicKeyVariant,
    KemKeyVariant,
    KEY_TYPE_MLDSA_87,
    KEY_TYPE_MLDSA_65,
    KEY_TYPE_SLH_DSA,
    KEY_TYPE_SHA256_COMMITMENT,
    SIG_TYPE_MLDSA_87,
    SIG_TYPE_MLDSA_65,
    SIG_TYPE_SLH_DSA,
    SIG_TYPE_HYBRID,
)
from bitsharesbase.pq.pq_format import PQ_FORMAT_CURRENT, pq_format as pq_format_ctx

CASES_PATH = "tests/fixtures/wire/cases.json"


def build_object(case):
    """Build a Python object from a corpus case."""
    ctype = case["type"]
    fields = case.get("fields", {})

    if ctype == "transfer_operation":
        return Transfer({
            "fee": fields["fee"],
            "from": fields["from"],
            "to": fields["to"],
            "amount": fields["amount"],
            "memo": fields.get("memo"),
        })

    if ctype == "account_create_operation":
        owner = build_authority(fields.get("owner"))
        active = build_authority(fields.get("active"))
        options = build_account_options(fields.get("options"))
        return Account_create({
            "fee": fields["fee"],
            "registrar": ObjectId(fields["registrar"], "account"),
            "referrer": ObjectId(fields["referrer"], "account"),
            "referrer_percent": fields.get("referrer_percent", 0),
            "name": fields["name"],
            "owner": owner,
            "active": active,
            "options": options,
        })

    if ctype == "account_update_operation":
        owner = build_authority(fields.get("owner")) if fields.get("owner") else None
        active = build_authority(fields.get("active")) if fields.get("active") else None
        new_options = build_account_options(fields.get("new_options")) if fields.get("new_options") else None
        return Account_update({
            "fee": fields["fee"],
            "account": ObjectId(fields["account"], "account"),
            "owner": owner,
            "active": active,
            "new_options": new_options,
        })

    if ctype == "witness_create_operation":
        return Witness_update({
            "fee": fields["fee"],
            "witness_account": ObjectId(fields["witness_account"], "account"),
            "new_key": PublicKey(fields["new_key"]),
        })

    if ctype == "pq_public_key_type":
        tag = fields.get("tag", 0)
        data_hex = fields.get("data", "")
        data = bytes.fromhex(data_hex) if data_hex else bytes([0x42] * 2592)
        return PublicKeyVariant((tag, data))

    if ctype == "pq_signature_type":
        tag = fields.get("tag", 0)
        key_ref_hex = fields.get("key_ref", "")
        key_ref = bytes.fromhex(key_ref_hex) if key_ref_hex else bytes([0x42] * 32)
        sig_hex = fields.get("sig", "")
        sig = bytes.fromhex(sig_hex) if sig_hex else bytes([0x42] * 4627)
        return SignatureVariant(tag, key_ref, sig)

    if ctype == "account_migrate_pq_operation":
        owner = build_authority(fields.get("owner")) if fields.get("owner") else None
        active = build_authority(fields.get("active")) if fields.get("active") else None
        new_memo_key = build_kem_key(fields.get("new_memo_key")) if fields.get("new_memo_key") else None
        return Account_migrate_pq_operation({
            "fee": fields["fee"],
            "account": ObjectId(fields["account"], "account"),
            "owner": owner,
            "active": active,
            "new_memo_key": new_memo_key,
            "migrate_address_auths": fields.get("migrate_address_auths", False),
            "address_keys": fields.get("address_keys", []),
        })

    if ctype == "unblind_to_pq_account_operation":
        return Unblind_to_pq_account_operation({
            "fee": fields["fee"],
            "amount": fields["amount"],
            "inputs": fields.get("inputs", []),
            "to": ObjectId(fields["to"], "account"),
            "pq_memo_key": build_kem_key(fields.get("pq_memo_key")) if fields.get("pq_memo_key") else None,
            "blinding_factor": fields.get("blinding_factor", "00" * 32),
        })

    if ctype == "authority":
        return build_authority(fields)

    if ctype == "signed_transaction":
        return build_signed_transaction(fields)

    if ctype == "signed_block_header":
        return build_signed_block_header(fields)

    raise ValueError(f"Unknown case type: {ctype}")


def build_authority(auth_fields):
    """Build a Permission object from authority fields."""
    if auth_fields is None:
        return None
    weight_threshold = auth_fields.get("weight_threshold", 0)
    key_auths = []
    for entry in auth_fields.get("key_auths", []):
        if isinstance(entry, (list, tuple)):
            key_str = entry[0]
            weight = entry[1] if len(entry) > 1 else 1
        else:
            key_str = entry
            weight = 1
        if isinstance(key_str, str) and key_str.startswith("BTS"):
            # Legacy public key
            key_auths.append((PublicKey(key_str), weight))
        elif isinstance(key_str, list) and len(key_str) == 2:
            # [tag, data] pair for PQ key
            tag = key_str[0]
            data = bytes.fromhex(key_str[1]) if isinstance(key_str[1], str) else bytes(key_str[1])
            pk = PublicKeyVariant((tag, data))
            key_auths.append((pk, weight))
        else:
            raise ValueError(f"Unknown key_auths entry format: {key_str}")
    pq_key_auths = []
    for entry in auth_fields.get("pq_key_auths", []):
        if isinstance(entry, (list, tuple)):
            key = entry[0]
            weight = entry[1] if len(entry) > 1 else 1
        else:
            key = entry
            weight = 1
        if isinstance(key, PublicKeyVariant):
            pk = key
        elif isinstance(key, list) and len(key) == 2:
            tag = key[0]
            data = bytes.fromhex(key[1]) if isinstance(key[1], str) else bytes(key[1])
            pk = PublicKeyVariant((tag, data))
        else:
            raise ValueError(f"Unknown pq_key_auths entry format: {key}")
        pq_key_auths.append((pk, weight))
    return Permission(
        weight_threshold=weight_threshold,
        account_auths=[],
        key_auths=key_auths,
        address_auths=[],
        pq_key_auths=pq_key_auths,
    )


def build_kem_key(kem_fields):
    """Build a KemKeyVariant from fields."""
    if isinstance(kem_fields, list) and len(kem_fields) == 2:
        tag = kem_fields[0]
        data_hex = kem_fields[1]
        data = bytes.fromhex(data_hex) if isinstance(data_hex, str) else bytes(data_hex)
        return KemKeyVariant(data)
    return KemKeyVariant(bytes([0x42] * 1568))


def build_signed_transaction(fields):
    """Build a signed transaction."""
    from bitsharesbase.operations import Signed_transaction
    ops = []
    for op_fields in fields.get("operations", []):
        op_type = op_fields.get("type")
        if op_type == "transfer_operation":
            op = Transfer({
                "fee": op_fields["fee"],
                "from": op_fields["from"],
                "to": op_fields["to"],
                "amount": op_fields["amount"],
                "memo": op_fields.get("memo"),
            })
        else:
            raise ValueError(f"Unknown op type in signed_transaction: {op_type}")
        ops.append(op)

    signatures = []
    for sig_hex in fields.get("signatures", []):
        signatures.append(bytes.fromhex(sig_hex))

    return Signed_transaction({
        "ref_block_num": fields.get("ref_block_num", 1),
        "ref_block_prefix": fields.get("ref_block_prefix", 12345),
        "expiration": fields.get("expiration", "2026-01-01T00:00:00"),
        "operations": ops,
        "extensions": [],
        "signatures": signatures,
        "pq_signatures": fields.get("pq_signatures", []),
    })


def build_signed_block_header(fields):
    """Build a signed block header."""
    from bitsharesbase.operations import Signed_block_header
    return Signed_block_header({
        "previous": fields.get("previous", "00" * 32),
        "timestamp": fields.get("timestamp", "2026-01-01T00:00:00"),
        "witness": ObjectId(fields.get("witness", "1.2.1"), "account"),
        "transaction_merkle_root": fields.get("transaction_merkle_root", "00" * 32),
        "extensions": [],
    })


def main():
    with open(CASES_PATH, "r") as f:
        corpus = json.load(f)

    cases = corpus["cases"]

    for case in cases:
        case_id = case["id"]
        name = case["name"]
        ctype = case["type"]
        fmt = case["format"]

        try:
            obj = build_object(case)
            wire = bytes(obj)
            expected_hex = wire.hex()
            print(f"Case {case_id} ({name}): {expected_hex[:80]}... (len={len(wire)})")
            case["expected_hex"] = expected_hex
            case["wire_hex"] = expected_hex
        except Exception as e:
            print(f"Case {case_id} ({name}): ERROR: {e}")

    # Write back
    with open(CASES_PATH, "w") as f:
        json.dump(corpus, f, indent=2)
        f.write("\n")
    print(f"\nUpdated {CASES_PATH} with expected_hex for {len(cases)} cases")


if __name__ == "__main__":
    main()
