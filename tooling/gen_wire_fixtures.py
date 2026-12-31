#!/usr/bin/env python3
"""Generate expected_hex for wire corpus cases in cases.json.

Loads each case, builds the corresponding Python object, serializes it,
and outputs the expected hex. Results are written back to cases.json.
"""

import json
import sys
import struct
from datetime import datetime, timezone
from collections import OrderedDict

sys.path.insert(0, "/workspace/repos/python-bitshares")

from graphenebase.base58 import gphBase58CheckEncode
from bitsharesbase.operations import (
    Transfer,
    Account_create,
    Account_update,
    Witness_update,
    Account_migrate_pq_operation,
    Unblind_to_pq_account_operation,
    Stealth_transfer_operation,
    Stealth_pool_exchange_operation,
    Attest_anchor_operation,
    Dispute_anchor_operation,
    Oracle_create_operation,
    Seasoning_verify_operation,
    Reference_asset_create_operation,
    Vault_register_operation,
    Oracle_foreign_publish_operation,
    Accs_declare_gateway_operation,
    Accs_deactivate_gateway_operation,
    Accs_create_offer_operation,
    Accs_cancel_offer_operation,
    Accs_match_offer_operation,
    Accs_fulfill_operation,
    Accs_claim_griefing_operation,
    AccountCreateExtensions,
)
from bitsharesbase.objects import (
    Permission,
    PublicKey,
    ObjectId,
    Asset,
    Bytes,
    String,
    Set,
    Array,
    Uint8,
    Uint16,
    Uint32,
    Uint64,
    Varint32,
    Bool,
    Hash as GrapheneHash,
    PointInTime,
    Id,
    Int16,
    Int64,
    Map,
    Optional,
    Static_variant,
    Fixed_array,
    Void,
    Uint16 as Uint16_alias,
    AccountOptions,
)
from bitsharesbase.pq.variants import (
    PublicKeyVariant,
    KemKeyVariant,
    SignatureVariant,
)
from bitsharesbase.pq.pq_format import PQ_FORMAT_CURRENT, pq_format as pq_format_ctx
from bitsharesbase.signedtransactions import Signed_Transaction

# Add stripped-name keys (without "_operation" suffix) to operations dict
# so Operation._loadGrapheneObject can find them by lowercased class name
from bitsharesbase.operationids import operations
for name in list(operations.keys()):
    if name.endswith("_operation"):
        stripped = name[:-len("_operation")]
        if stripped not in operations:
            operations[stripped] = operations[name]

CASES_PATH = "/workspace/repos/bitshares-core/tests/fixtures/wire/cases.json"

# ---------------------------------------------------------------------------
# Test key helpers — generate valid base58 keys from raw test bytes
# ---------------------------------------------------------------------------

RAW_KEY = bytes([0x42] * 33)  # 33 bytes of 0x42 — matches expected_hex in cases
TEST_PUBLIC_KEY = PublicKey("BTS" + gphBase58CheckEncode(RAW_KEY.hex()))


def make_valid_pubkey(raw_hex):
    """Create a PublicKey from raw 33-byte hex via valid base58."""
    return PublicKey("BTS" + gphBase58CheckEncode(raw_hex))


# ---------------------------------------------------------------------------
# Authority builder
# ---------------------------------------------------------------------------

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
            key_auths.append((make_valid_pubkey(key_str[3:]), weight))
        elif isinstance(key_str, list) and len(key_str) == 2:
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
        elif isinstance(key, str) and key.startswith("BTS"):
            pk = PublicKeyVariant((0, bytes([0x11] * 2592)))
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


def build_account_options(fields):
    """Build an AccountOptions object from case fields."""
    if fields is None:
        return None
    opts = {
        "memo_key": TEST_PUBLIC_KEY,
        "voting_account": fields.get("voting_account", "1.2.5"),
        "num_witness": fields.get("num_witness", 0),
        "num_committee": fields.get("num_committee", 0),
        "votes": fields.get("votes", []),
    }
    if "pq_memo_key" in fields and fields["pq_memo_key"]:
        opts["pq_memo_key"] = fields["pq_memo_key"]
    if "pq_protected_profile" in fields and fields["pq_protected_profile"]:
        opts["pq_protected_profile"] = fields["pq_protected_profile"]
    return AccountOptions(opts)


def build_kem_key(kem_fields):
    """Build a KemKeyVariant from fields."""
    if kem_fields is None:
        return KemKeyVariant(bytes([0x42] * 1568))
    if isinstance(kem_fields, list) and len(kem_fields) == 2:
        tag = kem_fields[0]
        data_hex = kem_fields[1]
        data = bytes.fromhex(data_hex) if isinstance(data_hex, str) else bytes(data_hex)
        return KemKeyVariant(data)
    if isinstance(kem_fields, dict):
        tag = kem_fields.get("tag", 0)
        data_hex = kem_fields.get("data", "")
        data = bytes.fromhex(data_hex) if data_hex else bytes([0x42] * 1568)
        return KemKeyVariant(data)
    return KemKeyVariant(bytes([0x42] * 1568))


# ---------------------------------------------------------------------------
# Object builder
# ---------------------------------------------------------------------------

def build_object(case, cases=None):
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
            "registrar": fields["registrar"],
            "referrer": fields["referrer"],
            "referrer_percent": fields.get("referrer_percent", 0),
            "name": fields["name"],
            "owner": owner,
            "active": active,
            "options": options,
            "extensions": fields.get("extensions", []),
        })

    if ctype == "account_update_operation":
        owner = build_authority(fields.get("owner")) if fields.get("owner") else None
        active = build_authority(fields.get("active")) if fields.get("active") else None
        new_options = build_account_options(fields.get("new_options")) if fields.get("new_options") else None
        kwargs = {
            "fee": fields["fee"],
            "account": fields["account"],
            "new_options": new_options,
            "extensions": fields.get("extensions", []),
        }
        if owner is not None:
            kwargs["owner"] = owner
        if active is not None:
            kwargs["active"] = active
        return Account_update(kwargs)

    if ctype == "witness_create_operation":
        return Witness_update({
            "fee": fields["fee"],
            "witness_account": fields["witness_account"],
            "witness": fields.get("witness", "1.6.1"),
            "new_url": fields.get("url", ""),
            "new_signing_key": TEST_PUBLIC_KEY,
            "new_pq_signing_key": None,
            "extensions": [],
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
            "account": fields["account"],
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
            "to": fields["to"],
            "pq_memo_key": build_kem_key(fields.get("pq_memo_key")) if fields.get("pq_memo_key") else None,
            "blinding_factor": fields.get("blinding_factor", "00" * 32),
        })

    # Stealth operations (tags 112-117)
    if ctype == "stealth_transfer_operation":
        inputs = []
        for i in fields.get("inputs", []):
            inputs.append({
                "commitment": i.get("commitment", "00" * 32),
                "pubkey": i.get("pubkey", "00" * 33),
                "range_proof": i.get("range_proof", "00" * 64),
            })
        outputs = []
        for o in fields.get("outputs", []):
            outputs.append({
                "commitment": o.get("commitment", "00" * 32),
                "pubkey": o.get("pubkey", "00" * 33),
                "range_proof": o.get("range_proof", "00" * 64),
            })
        return Stealth_transfer_operation({
            "fee": fields["fee"],
            "asset_id": fields["asset_id"],
            "proof_version": fields.get("proof_version", 1),
            "excess": fields.get("excess", "00" * 32),
            "inputs": inputs,
            "outputs": outputs,
            "extensions": fields.get("extensions", []),
            "per_output_openings": fields.get("per_output_openings", "00" * 32),
        })

    if ctype == "stealth_pool_exchange_operation":
        pool_id = fields.get("pool", "1.19.0")
        if pool_id == "1.10.0":
            pool_id = "1.19.0"
        return Stealth_pool_exchange_operation({
            "fee": fields["fee"],
            "pool": pool_id,
            "amount_to_sell": fields.get("amount_to_sell", {"amount": 0, "asset_id": "1.3.0"}),
            "min_to_receive": fields.get("min_to_receive", {"amount": 0, "asset_id": "1.3.0"}),
            "proof_version": fields.get("proof_version", 0),
            "excess": fields.get("excess", "00" * 32),
            "input": fields.get("input", "00"),
            "output": fields.get("output", "00"),
            "value_pin": fields.get("value_pin", ""),
            "extensions": fields.get("extensions", []),
        })

    if ctype == "attest_anchor_operation":
        return Attest_anchor_operation({
            "fee": fields["fee"],
            "extensions": fields.get("extensions", []),
            "anchor_id": fields["anchor_id"],
            "witness": fields["witness"],
            "signature": fields.get("signature", "00" * 65),
        })

    if ctype == "dispute_anchor_operation":
        return Dispute_anchor_operation({
            "fee": fields["fee"],
            "extensions": fields.get("extensions", []),
            "anchor_id": fields["anchor_id"],
            "object_id": fields["object_id"],
            "canonical_bytes": fields.get("canonical_bytes", "00" * 32),
            "claimed_digest_contribution": fields.get("claimed_digest_contribution", "00" * 32),
            "disputing_account": fields["disputing_account"],
        })

    # Track-B operations (tags 86-111, 118-125)
    if ctype == "oracle_create_operation":
        return Oracle_create_operation({
            "fee": fields["fee"],
            "extensions": fields.get("extensions", []),
            "owner": fields["owner"],
            "payload": fields.get("payload", "00" * 32),
        })

    if ctype == "seasoning_verify_operation":
        return Seasoning_verify_operation({
            "fee": fields["fee"],
            "verifier": fields.get("verifier", "1.2.1"),
            "pair": fields.get("pair", "1.3.0"),
            "extensions": fields.get("extensions", []),
        })

    if ctype == "reference_asset_create_operation":
        return Reference_asset_create_operation({
            "fee": fields["fee"],
            "extensions": fields.get("extensions", []),
            "owner": fields["owner"],
            "symbol": fields.get("symbol", "REF"),
            "precision": fields.get("precision", 4),
            "description": fields.get("description", ""),
        })

    if ctype == "vault_register_operation":
        return Vault_register_operation({
            "fee": fields["fee"],
            "extensions": fields.get("extensions", []),
            "owner": fields["owner"],
            "oracle": fields["oracle"],
            "initial_collateral": fields.get("initial_collateral", "1.3.0"),
        })

    if ctype == "oracle_foreign_publish_operation":
        return Oracle_foreign_publish_operation({
            "fee": fields["fee"],
            "extensions": fields.get("extensions", []),
            "oracle": fields["oracle"],
            "price": fields.get("price", {"base": {"amount": 1, "asset_id": "1.3.0"}, "quote": {"amount": 1, "asset_id": "1.3.1"}}),
            "timestamp": fields.get("timestamp", "2026-01-01T00:00:00"),
        })

    if ctype == "accs_declare_gateway_operation":
        return Accs_declare_gateway_operation({
            "fee": fields["fee"],
            "extensions": fields.get("extensions", []),
            "gateway": fields["gateway"],
            "currency": fields.get("currency", "BTC"),
            "url": fields.get("url", "https://example.com"),
        })

    if ctype == "accs_deactivate_gateway_operation":
        return Accs_deactivate_gateway_operation({
            "fee": fields["fee"],
            "extensions": fields.get("extensions", []),
            "gateway": fields["gateway"],
        })

    if ctype == "accs_create_offer_operation":
        return Accs_create_offer_operation({
            "fee": fields["fee"],
            "extensions": fields.get("extensions", []),
            "gateway": fields["gateway"],
            "currency": fields.get("currency", "BTC"),
            "rate": fields.get("rate", {"base": {"amount": 1, "asset_id": "1.3.0"}, "quote": {"amount": 1, "asset_id": "1.3.1"}}),
        })

    if ctype == "accs_cancel_offer_operation":
        return Accs_cancel_offer_operation({
            "fee": fields["fee"],
            "extensions": fields.get("extensions", []),
            "gateway": fields["gateway"],
            "offer_id": fields["offer_id"],
        })

    if ctype == "accs_match_offer_operation":
        return Accs_match_offer_operation({
            "fee": fields["fee"],
            "extensions": fields.get("extensions", []),
            "gateway": fields["gateway"],
            "offer_id": fields["offer_id"],
            "amount": fields.get("amount", {"amount": 1000, "asset_id": "1.3.0"}),
        })

    if ctype == "accs_fulfill_operation":
        return Accs_fulfill_operation({
            "fee": fields["fee"],
            "extensions": fields.get("extensions", []),
            "gateway": fields["gateway"],
            "match_id": fields["match_id"],
            "proof": fields.get("proof", "00" * 64),
        })

    if ctype == "accs_claim_griefing_operation":
        return Accs_claim_griefing_operation({
            "fee": fields["fee"],
            "extensions": fields.get("extensions", []),
            "gateway": fields["gateway"],
            "match_id": fields["match_id"],
        })

    # Other Track-B ops with minimal fields
    op_map = {
        "vault_bond_lock_operation": None,
        "oracle_bond_lock_operation": None,
        "oracle_bond_release_operation": None,
        "vault_challenge_operation": None,
        "oracle_dispute_operation": None,
        "oracle_dispute_escalate_operation": None,
        "challenge_vote_operation": None,
        "vault_rotate_operation": None,
        "vault_bond_release_operation": None,
        "vault_resolve_operation": None,
        "pair_freeze_operation": None,
        "winddown_claim_operation": None,
        "oracle_fallback_set_operation": None,
        "oracle_unfreeze_operation": None,
        "hybrid_mint_operation": None,
        "hybrid_redeem_operation": None,
        "offset_deposit_operation": None,
        "offset_claim_operation": None,
        "issuance_exit_request_operation": None,
    }
    if ctype in op_map:
        op_class = globals()[ctype.replace("_operation", "_operation")]
        # Use the imported class directly
        from bitsharesbase.operations import (
            Vault_bond_lock_operation, Oracle_bond_lock_operation,
            Oracle_bond_release_operation, Vault_challenge_operation,
            Oracle_dispute_operation, Oracle_dispute_escalate_operation,
            Challenge_vote_operation, Vault_rotate_operation,
            Vault_bond_release_operation, Vault_resolve_operation,
            Pair_freeze_operation, Winddown_claim_operation,
            Oracle_fallback_set_operation, Oracle_unfreeze_operation,
            Hybrid_mint_operation, Hybrid_redeem_operation,
            Offset_deposit_operation, Offset_claim_operation,
            Issuance_exit_request_operation,
        )
        cls_map = {
            "vault_bond_lock_operation": Vault_bond_lock_operation,
            "oracle_bond_lock_operation": Oracle_bond_lock_operation,
            "oracle_bond_release_operation": Oracle_bond_release_operation,
            "vault_challenge_operation": Vault_challenge_operation,
            "oracle_dispute_operation": Oracle_dispute_operation,
            "oracle_dispute_escalate_operation": Oracle_dispute_escalate_operation,
            "challenge_vote_operation": Challenge_vote_operation,
            "vault_rotate_operation": Vault_rotate_operation,
            "vault_bond_release_operation": Vault_bond_release_operation,
            "vault_resolve_operation": Vault_resolve_operation,
            "pair_freeze_operation": Pair_freeze_operation,
            "winddown_claim_operation": Winddown_claim_operation,
            "oracle_fallback_set_operation": Oracle_fallback_set_operation,
            "oracle_unfreeze_operation": Oracle_unfreeze_operation,
            "hybrid_mint_operation": Hybrid_mint_operation,
            "hybrid_redeem_operation": Hybrid_redeem_operation,
            "offset_deposit_operation": Offset_deposit_operation,
            "offset_claim_operation": Offset_claim_operation,
            "issuance_exit_request_operation": Issuance_exit_request_operation,
        }
        return cls_map[ctype]({
            "fee": fields["fee"],
            "extensions": fields.get("extensions", []),
        })

    if ctype == "authority":
        return build_authority(fields)

    if ctype == "signed_transaction":
        return build_signed_transaction(fields, cases)

    if ctype == "signed_block_header":
        return build_signed_block_header(fields)

    raise ValueError(f"Unknown case type: {ctype}")


def build_signed_transaction(fields, cases=None):
    """Build a signed transaction."""
    ops = []
    for op_fields in fields.get("operations", []):
        if isinstance(op_fields, int):
            # Integer reference to another case - build that case's operation object
            ref_case = next((c for c in (cases or []) if c["id"] == op_fields), None)
            if ref_case is not None:
                ops.append(build_object(ref_case, cases))
            else:
                # Fallback dummy transfer
                ops.append(build_object({
                    "type": "transfer_operation",
                    "fields": {
                        "fee": {"amount": 1000, "asset_id": "1.3.0"},
                        "from": "1.2.1",
                        "to": "1.2.2",
                        "amount": {"amount": 1000, "asset_id": "1.3.0"},
                        "memo": None,
                    },
                }, cases))
        elif isinstance(op_fields, dict):
            # Build actual operation object from dict fields
            if op_fields.get("type"):
                ops.append(build_object(op_fields, cases))
            else:
                ops.append(build_object({"type": "transfer_operation", "fields": op_fields}, cases))
        else:
            ops.append(op_fields)

    # Signatures must be hex strings for Signed_Transaction.detail()
    signatures = []
    for sig_hex in fields.get("signatures", []):
        if isinstance(sig_hex, str) and all(c in '0123456789abcdefABCDEF' for c in sig_hex):
            # Fix odd-length hex strings
            if len(sig_hex) % 2 == 1:
                sig_hex = "0" + sig_hex
        else:
            sig_hex = "42" * 65  # 65 bytes = 130 hex chars
        signatures.append(sig_hex)

    # PQ signatures are handled separately by bitsharesbase.signedtransactions
    pq_signatures = []
    for pq_sig in fields.get("pq_signatures", []):
        tag = pq_sig.get("tag", 0)
        key_ref_hex = pq_sig.get("key_ref", "")
        key_ref = bytes.fromhex(key_ref_hex) if key_ref_hex else bytes([0x42] * 32)
        sig_hex = pq_sig.get("sig", "")
        sig = bytes.fromhex(sig_hex) if sig_hex else bytes([0x42] * 4627)
        pq_signatures.append(SignatureVariant(tag, key_ref, sig))

    return Signed_Transaction({
        "ref_block_num": fields.get("ref_block_num", 1),
        "ref_block_prefix": fields.get("ref_block_prefix", 12345),
        "expiration": fields.get("expiration", "2026-01-01T00:00:00"),
        "operations": ops,
        "extensions": [],
        "signatures": signatures,
        "pq_signatures": pq_signatures,
    })


class SignedBlockHeader:
    """Minimal signed block header for wire fixture generation."""

    def __init__(self, fields):
        self.previous = fields.get("previous", "00" * 40)
        self.timestamp = fields.get("timestamp", "2026-01-01T00:00:00")
        self.witness = fields.get("witness", "1.6.1")
        self.transaction_merkle_root = fields.get("transaction_merkle_root", "00" * 64)
        self.extensions = fields.get("extensions", [])
        self.witness_signature = fields.get("witness_signature", "")
        self.witness_pq_signature = fields.get("witness_pq_signature", None)

    def __bytes__(self):
        result = b""

        prev_bytes = bytes.fromhex(self.previous)
        if len(prev_bytes) != 20:
            prev_bytes = bytes(20)
        result += prev_bytes

        dt = datetime.fromisoformat(self.timestamp.replace('Z', '+00:00'))
        ts = int(dt.replace(tzinfo=timezone.utc).timestamp())
        result += struct.pack("<I", ts)

        witness_oid = ObjectId(self.witness, "witness")
        result += bytes(witness_oid)

        merkle_bytes = bytes.fromhex(self.transaction_merkle_root)
        if len(merkle_bytes) != 32:
            merkle_bytes = bytes(32)
        result += merkle_bytes

        ext_bytes = b""
        for ext in self.extensions:
            ext_bytes += bytes(ext)
        def varint_encode(n):
            result_bytes = []
            while n >= 0x80:
                result_bytes.append((n & 0x7F) | 0x80)
                n >>= 7
            result_bytes.append(n)
            return bytes(result_bytes)
        result += varint_encode(len(ext_bytes))
        result += ext_bytes

        if self.witness_signature:
            if all(c in '0123456789abcdefABCDEF' for c in self.witness_signature):
                sig_bytes = bytes.fromhex(self.witness_signature)
            else:
                sig_bytes = bytes([0x42] * 65)
            if len(sig_bytes) != 65:
                sig_bytes = bytes(65)
        else:
            sig_bytes = bytes(65)
        result += sig_bytes

        if self.witness_pq_signature:
            tag = self.witness_pq_signature.get("tag", 0)
            key_ref_hex = self.witness_pq_signature.get("key_ref", "")
            key_ref = bytes.fromhex(key_ref_hex) if key_ref_hex else bytes([0x42] * 32)
            sig_hex = self.witness_pq_signature.get("sig", "")
            sig = bytes.fromhex(sig_hex) if sig_hex else bytes([0x42] * 4627)
            result += bytes([tag]) + key_ref + sig

        return result


def build_signed_block_header(fields):
    return SignedBlockHeader(fields)


def main():
    from bitsharesbase.pq.pq_format import PQ_FORMAT_LEGACY, PQ_FORMAT_CURRENT, pq_format as pq_format_ctx

    with open(CASES_PATH, "r") as f:
        corpus = json.load(f)

    cases = corpus["cases"]

    for case in cases:
        case_id = case["id"]
        name = case["name"]
        ctype = case["type"]
        fmt = case.get("format", "legacy")

        try:
            if fmt == "current":
                with pq_format_ctx(PQ_FORMAT_CURRENT):
                    obj = build_object(case, cases)
                    wire = bytes(obj)
            else:
                with pq_format_ctx(PQ_FORMAT_LEGACY):
                    obj = build_object(case, cases)
                    wire = bytes(obj)
            expected_hex = wire.hex()
            print(f"Case {case_id} ({name}): {expected_hex[:80]}... (len={len(wire)})")
            case["expected_hex"] = expected_hex
            case["wire_hex"] = expected_hex
        except Exception as e:
            print(f"Case {case_id} ({name}): ERROR: {e}")
            import traceback
            traceback.print_exc()

    with open(CASES_PATH, "w") as f:
        json.dump(corpus, f, indent=2)
        f.write("\n")
    print(f"\nUpdated {CASES_PATH}")


if __name__ == "__main__":
    main()