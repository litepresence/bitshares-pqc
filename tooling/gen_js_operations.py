#!/usr/bin/env python3
"""Regenerate bitshares-js lib/serializer/src/operations.js from core.

The C++ program `programs/js_operation_serializer` reflects
`graphene::protocol::operation` and emits a JavaScript serializer per
reflected type. Its raw output uses C++ names; this script normalizes them to
the public JS names the SDK exposes, applies the hand-written `extension([])`
overrides the reflector cannot express, and splices the result into
operations.js between the generated-code markers.

Usage:
    python3 tooling/gen_js_operations.py            # rewrite in place
    python3 tooling/gen_js_operations.py --check    # exit 1 if out of date
    python3 tooling/gen_js_operations.py --stdout   # print the block only

The reflector output is the source of truth. Never hand edit the generated
block in operations.js.
"""

import argparse
import difflib
import os
import re
import subprocess
import sys
import tempfile

WORKSPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_REFLECTOR = os.path.join(
    WORKSPACE,
    "repos/bitshares-core/build/programs/js_operation_serializer/js_operation_serializer",
)
DEFAULT_TARGET = os.path.join(
    WORKSPACE, "repos/bitshares-js/lib/serializer/src/operations.js"
)
PRETTIER = os.path.join(
    WORKSPACE, "repos/bitshares-js/node_modules/.bin/prettier"
)

BEGIN_MARKER = "// ## -------------------------------"
END_MARKER = "//# -------------------------------\n//#  Generated code end"

# `extension<T>` types whose extension fields are known to JS. Everything else
# falls back to `set(future_extensions)`, which is byte-identical while the
# extension set is empty. Add an entry here when JS learns a new extension.
EXTENSION_OVERRIDES = {
    "limit_order_create_operation::options_type": """extension([
        {
            name: "on_fill",
            type: array(limit_order_auto_action)
        }
    ])""",
    "call_order_update_operation::options_type": """extension([
        {
            name: "target_collateral_ratio",
            type: uint16
        }
    ])""",
    "additional_asset_options": """extension([
        {
            name: "reward_percent",
            type: uint16
        },
        {
            name: "whitelist_market_fee_sharing",
            type: set(protocol_id_type("account"))
        },
        {
            name: "taker_fee_percent",
            type: uint16
        }
    ])""",
    "bitasset_options::ext": """extension([
        {
            name: "initial_collateral_ratio",
            type: uint16
        },
        {
            name: "maintenance_collateral_ratio",
            type: uint16
        },
        {
            name: "maximum_short_squeeze_ratio",
            type: uint16
        },
        {
            name: "margin_call_fee_ratio",
            type: uint16
        },
        {
            name: "force_settle_fee_percent",
            type: uint16
        },
        {
            name: "black_swan_response_method",
            type: uint8
        }
    ])""",
    "asset_claim_fees_operation::additional_options_type": """extension([
        {
            name: "claim_from_asset_id",
            type: protocol_id_type("asset")
        }
    ])""",
    "chain_parameters::ext": """extension([
        {
            name: "updatable_htlc_options",
            type: optional(htlc_options)
        },
        {
            name: "custom_authority_options",
            type: optional(custom_authority_options_type)
        },
        {
            name: "market_fee_network_percent",
            type: optional(uint16)
        },
        {
            name: "maker_fee_discount_percent",
            type: optional(uint16)
        },
        {
            name: "pq_signature_data_fee",
            type: optional(uint32)
        },
        {
            name: "maximum_signature_data_size",
            type: optional(uint32)
        },
        {
            name: "pq_serialization_active",
            type: optional(bool)
        },
        {
            name: "disabled_pq_schemes",
            type: optional(uint32)
        },
        {
            name: "pq_emergency_sunset",
            type: optional(bool)
        },
        {
            name: "pq_authority_deadline",
            type: optional(uint32)
        },
        {
            name: "pq_witness_deadline",
            type: optional(uint32)
        },
        {
            name: "pq_protected_profile_active",
            type: optional(bool)
        },
        {
            name: "pq_migration_percent",
            type: optional(uint32)
        },
        {
            name: "pq_exit_window_seconds",
            type: optional(uint32)
        },
        {
            name: "pq_activation_block_num",
            type: optional(uint32)
        },
        {
            name: "pq_confidential_disabled_time",
            type: optional(uint32)
        },
        {
            name: "pq_canary_public_key",
            type: optional(string)
        },
        {
            name: "pq_canary_signature",
            type: optional(string)
        },
        {
            name: "stealth_active",
            type: optional(bool)
        }
    ])""",
    "asset_update_operation::ext": """extension([
        {
            name: "new_precision",
            type: optional(uint8)
        },
        {
            name: "skip_core_exchange_rate",
            type: optional(bool)
        }
    ])""",
    "asset_publish_feed_operation::ext": """extension([
        {
            name: "initial_collateral_ratio",
            type: optional(uint16)
        }
    ])""",
    "account_create_operation::ext": """extension([
        {
            name: "null_ext",
            type: optional(null)
        },
        {
            name: "owner_special_authority",
            type: optional(special_authority)
        },
        {
            name: "active_special_authority",
            type: optional(special_authority)
        },
        {
            name: "buyback_options",
            type: optional(buyback_account_options)
        }
    ])""",
    "account_update_operation::ext": """extension([
        {
            name: "null_ext",
            type: optional(null)
        },
        {
            name: "owner_special_authority",
            type: optional(special_authority)
        },
        {
            name: "active_special_authority",
            type: optional(special_authority)
        }
    ])""",
    "credit_offer_accept_operation::ext": """extension([
        {
            name: "auto_repay",
            type: bool
        }
    ])""",
}

EXTENSION_RE = re.compile(
    r"graphene_protocol::extension<graphene::protocol::([A-Za-z0-9_:]+)>"
)

# Structs referenced only by the extension overrides below are not registered
# transitively by the reflector. Emit serializers for them here with field
# order matching core's FC_REFLECT.
EXTRA_DEFINITIONS = """var htlc_options = new Serializer("htlc_options", {
    max_timeout_secs: uint32,
    max_preimage_size: uint32,
});

var oracle_producer_entry = new Serializer("oracle_producer_entry", {
    weight: uint16,
    extensions: set(future_extensions),
});

var custom_authority_options_type = new Serializer(
    "custom_authority_options_type",
    {
        max_custom_authority_lifetime_seconds: uint32,
        max_custom_authorities_per_account: uint32,
        max_custom_authorities_per_account_op: uint32,
        max_custom_authority_restrictions: uint32,
    }
);

var extendable_operation_result = types.lazy(function () {
    return extension([
        {
            name: "impacted_accounts",
            type: set(protocol_id_type("account"))
        },
        {
            name: "new_objects",
            type: set(object_id_type)
        },
        {
            name: "updated_objects",
            type: set(object_id_type)
        },
        {
            name: "removed_objects",
            type: set(object_id_type)
        },
        {
            name: "paid",
            type: array(asset)
        },
        {
            name: "received",
            type: array(asset)
        },
        {
            name: "fees",
            type: array(asset)
        }
    ]);
});

"""

# Backward-compatible aliases emitted after the generated block. The reflector
# strips a trailing "_operation" from struct names, so the canonical JS name is
# core's operation tag name. Clients that used the struct-style name keep
# working through an alias.
GENERATED_ALIASES = {
    "unblind_to_pq_account_operation": "unblind_to_pq_account",
}

# Ordered C++ to JS name rewrites. Longer, more specific patterns first.
NAME_RULES = [
    (
        r"graphene_protocol_([a-z0-9_]+)_operation::fee_params",
        r"\1_operation_fee_parameters",
    ),
    (
        r"graphene_protocol::([a-z0-9_]+)_operation::fee_params",
        r"\1_operation_fee_parameters",
    ),
    (r"graphene_custom_operations_([a-z0-9_]+)", r"\1"),
    (r"graphene_custom_operations::", ""),
    (r"graphene_protocol_([a-z0-9_]+)", r"\1"),
    (r"graphene_protocol::", ""),
    (r"graphene::protocol::", ""),
]


def run_reflector(binary):
    if not os.path.exists(binary):
        sys.exit(
            f"reflector not found: {binary}\n"
            "build it with: nice -n 19 cmake --build "
            "repos/bitshares-core/build --target js_operation_serializer -j3"
        )
    out = subprocess.run(
        [binary], capture_output=True, text=True, check=True
    ).stdout
    # Drop the leading "ChainTypes.operations=" listing.
    index = out.find("export const ")
    if index < 0:
        sys.exit("reflector produced no serializers")
    return out[index:]


def apply_extension_overrides(text):
    missing = []

    def replace(match):
        key = match.group(1)
        body = EXTENSION_OVERRIDES.get(key)
        if body is None:
            missing.append(key)
            return "set(future_extensions)"
        return body

    text = EXTENSION_RE.sub(replace, text)
    return text, sorted(set(missing))


def normalize(text):
    for pattern, replacement in NAME_RULES:
        text = re.sub(pattern, replacement, text)
    # The canonical PQ field is `_weight_threshold` in C++; JS exposes it as
    # `weight_threshold` like every other SDK surface.
    text = text.replace("_weight_threshold:", "weight_threshold:")
    # Convert C++ flat_set<T,Compare> template syntax to JS set(T) call.
    # The reflector emits flat_set<fee_parameters,fee_parameters::type_lt>
    # which prettier cannot parse; JS uses set(fee_parameters).
    text = re.sub(r"flat_set<([A-Za-z_][A-Za-z0-9_:]*)\s*,[^>]*>", r"set(\1)", text)
    return text


VARIANT_DECL_RE = re.compile(
    r"^var ([A-Za-z_][A-Za-z0-9_]*) = static_variant\(\[\n(.*?)\n\]\);\n",
    re.S | re.M,
)


def make_variants_lazy(text):
    """Wrap generated static_variant declarations in types.lazy.

    A generated variant can reference a serializer that is defined later in the
    file (restriction.argument includes vector<restriction>). Evaluating the
    element list at module load would hit those bindings before assignment, so
    defer construction to first use. The `operation` variant keeps the plain
    placeholder assignment because it is exported and reassigned.
    """

    def replace(match):
        name = match.group(1)
        body = match.group(2)
        if name == "operation":
            return match.group(0)
        indented = "\n".join("    " + line for line in body.splitlines())
        return (
            f"var {name} = types.lazy(function () {{\n"
            f"    return static_variant([\n{indented}\n    ]);\n"
            f"}});\n"
        )

    return VARIANT_DECL_RE.sub(replace, text)


LAZY_VARIANT_RE = re.compile(
    r"^var ([A-Za-z_][A-Za-z0-9_]*) = types\.lazy\(function \(\) \{\n"
    r".*?\n\}\);\n",
    re.S | re.M,
)


def hoist_variants(text):
    """Move every lazy variant declaration to the top of the generated block.

    Generated serializers reference variant variables that the reflector emits
    later in the file, and a few are mutually recursive with their owning
    serializer (restriction.argument). The lazy wrapper defers element
    evaluation until first use, so the proxies only need to exist before the
    serializers that mention them.
    """
    blocks = {}
    order = []

    def collect(match):
        blocks[match.group(1)] = match.group(0)
        order.append(match.group(1))
        return ""

    stripped = LAZY_VARIANT_RE.sub(collect, text)
    return "".join(blocks[name] for name in order) + stripped.lstrip("\n")


def assign_operation_list(text):
    """Turn the generated `var operation = static_variant([...])` into an
    assignment to the header placeholder, so serializers built earlier in the
    file (for example op_wrapper) see the populated variant."""
    pattern = re.compile(r"var operation = static_variant\(\[\n(.*?)\n\]\);", re.S)
    match = pattern.search(text)
    if not match:
        sys.exit("reflector output is missing the operation static_variant")
    entries = [line.strip().rstrip(",") for line in match.group(1).splitlines()]
    entries = [entry for entry in entries if entry]
    body = ",\n".join(f"    {entry}" for entry in entries)
    replacement = "operation.st_operations = [\n" + body + "\n];"
    return pattern.sub(lambda _m: replacement, text, count=1)


def append_aliases(text):
    lines = [
        f"export const {alias} = {target};"
        for alias, target in GENERATED_ALIASES.items()
    ]
    if not lines:
        return text
    return text.rstrip() + "\n\n" + "\n".join(lines) + "\n"


def format_js(text, target):
    """Format a JS fragment with the repo's pinned prettier."""
    if not os.path.exists(PRETTIER):
        return text
    with tempfile.NamedTemporaryFile(
        "w", suffix=".js", dir=os.path.dirname(target), delete=False
    ) as handle:
        handle.write(text)
        temp_path = handle.name
    try:
        subprocess.run(
            [PRETTIER, "--write", temp_path],
            cwd=os.path.dirname(target),
            capture_output=True,
            text=True,
            check=True,
        )
        with open(temp_path, "r", encoding="utf-8") as handle:
            return handle.read()
    finally:
        os.unlink(temp_path)


def build_block(reflector):
    raw = run_reflector(reflector)
    text, missing = apply_extension_overrides(raw)
    text = normalize(text)
    text = EXTRA_DEFINITIONS + text
    text = make_variants_lazy(text)
    text = hoist_variants(text)
    text = assign_operation_list(text)
    text = append_aliases(text)
    # A trailing blank line keeps the end marker separated.
    text = text.rstrip() + "\n\n"
    return text, missing


def splice(target, block):
    with open(target, "r", encoding="utf-8") as handle:
        contents = handle.read()
    begin = contents.find(BEGIN_MARKER)
    end = contents.find(END_MARKER)
    if begin < 0 or end < 0 or end < begin:
        sys.exit(f"generated-code markers not found in {target}")
    begin += len(BEGIN_MARKER)
    return contents[:begin] + "\n" + block + contents[end:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reflector", default=DEFAULT_REFLECTOR)
    parser.add_argument("--target", default=DEFAULT_TARGET)
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit 1 if the checked-in file differs from a fresh generation",
    )
    parser.add_argument(
        "--stdout",
        action="store_true",
        help="print the generated block instead of writing the target",
    )
    parser.add_argument(
        "--no-format",
        action="store_true",
        help="skip prettier (for debugging only)",
    )
    args = parser.parse_args()

    block, missing = build_block(args.reflector)
    if args.stdout:
        sys.stdout.write(block)
        return 0

    if not args.no_format:
        block = format_js(block, args.target)

    updated = splice(args.target, block)

    if args.check:
        with open(args.target, "r", encoding="utf-8") as handle:
            current = handle.read()
        if current == updated:
            print("operations.js is in sync with the core reflector")
            return 0
        diff = difflib.unified_diff(
            current.splitlines(),
            updated.splitlines(),
            fromfile=args.target,
            tofile=args.target + " (regenerated)",
            lineterm="",
        )
        sys.stdout.write("\n".join(diff) + "\n")
        return 1

    with open(args.target, "w", encoding="utf-8") as handle:
        handle.write(updated)
    for name in missing:
        print(f"note: no JS override for extension<{name}>, using empty set")
    print(f"regenerated {os.path.relpath(args.target, WORKSPACE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
