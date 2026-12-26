#!/usr/bin/env python3
"""Extract NIST ACVP ML-DSA-87 sigGen (deterministic + hedged) vectors.

Source directory layout:
  <acvp-dir>/ML-DSA-sigGen-FIPS204/prompt.json
  <acvp-dir>/ML-DSA-sigGen-FIPS204/expectedResults.json

The selected pure external groups exercise FIPS 204 ML-DSA.Sign with a
32-byte context string: one deterministic (rnd = 0^32) and one hedged
(caller-supplied rnd). Both have the same 4896-byte expanded private key
and 4627-byte signature formats that fc uses.

Usage:
  python3 tooling/extract_acvp_siggen_vectors.py \
      --acvp-dir /tmp/opencode/acvp \
      --output repos/bitshares-core/libraries/fc/tests/crypto/pq_acvp_siggen_vectors.hpp
"""

import argparse
import hashlib
import json
import os


RETRIEVAL_DATE = "2026-12-26"
DIRECTORY = "ML-DSA-sigGen-FIPS204"
PARAMETER_SET = "ML-DSA-87"

SELECTIONS = [
    # (prefix, deterministic, tcId)
    ("DET", True, 61),
    ("HEDGED", False, 241),
]

EXPECTED_HEX_LENGTHS = {
    "sk": 4896 * 2,
    "message": None,
    "context": None,
    "rnd": 32 * 2,
    "signature": 4627 * 2,
}


def load(path):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def sha384(path):
    digest = hashlib.sha384()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check_hex(value, label, expected_length=None):
    if not isinstance(value, str):
        raise SystemExit(f"{label}: missing hex string")
    if len(value) % 2 != 0:
        raise SystemExit(f"{label}: odd-length hex")
    try:
        raw = bytes.fromhex(value)
    except ValueError as exc:
        raise SystemExit(f"{label}: invalid hex: {exc}") from exc
    if expected_length is not None and len(raw) != expected_length:
        raise SystemExit(
            f"{label}: expected {expected_length} bytes, got {len(raw)}"
        )
    return raw


def cpp_literal(name, data):
    text = data.hex().upper()
    chunks = [text[i:i + 100] for i in range(0, len(text), 100)]
    lines = [f'inline constexpr char {name}[] =']
    if not chunks:
        return f'inline constexpr char {name}[] = "";'
    for index, chunk in enumerate(chunks):
        suffix = ";" if index == len(chunks) - 1 else ""
        lines.append(f'   "{chunk}"{suffix}')
    return "\n".join(lines)


def select_vector(prompt, expected, deterministic, tc_id):
    group = None
    for candidate in prompt.get("testGroups", []):
        if (
            candidate.get("parameterSet") == PARAMETER_SET
            and candidate.get("deterministic") is deterministic
            and candidate.get("signatureInterface") == "external"
            and candidate.get("preHash") == "pure"
        ):
            group = candidate
            break
    if group is None:
        raise SystemExit(
            f"no pure external {PARAMETER_SET} group with deterministic={deterministic}"
        )

    test = next(
        (item for item in group.get("tests", []) if item.get("tcId") == tc_id),
        None,
    )
    if test is None:
        raise SystemExit(
            f"tgId {group.get('tgId')} has no tcId {tc_id}"
        )

    expected_group = next(
        (
            item
            for item in expected.get("testGroups", [])
            if item.get("tgId") == group.get("tgId")
        ),
        None,
    )
    if expected_group is None:
        raise SystemExit(f"no expected group for tgId {group.get('tgId')}")
    expected_test = next(
        (
            item
            for item in expected_group.get("tests", [])
            if item.get("tcId") == tc_id
        ),
        None,
    )
    if expected_test is None:
        raise SystemExit(
            f"no expected result for tgId {group.get('tgId')} tcId {tc_id}"
        )
    return group, test, expected_test


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--acvp-dir", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    directory = os.path.join(args.acvp_dir, DIRECTORY)
    prompt_path = os.path.join(directory, "prompt.json")
    expected_path = os.path.join(directory, "expectedResults.json")
    prompt = load(prompt_path)
    expected = load(expected_path)

    values = {}
    metadata = []
    for prefix, deterministic, tc_id in SELECTIONS:
        group, test, expected_test = select_vector(
            prompt, expected, deterministic, tc_id
        )
        metadata.append(
            f"//   {prefix}: tgId={group.get('tgId')} tcId={test.get('tcId')} "
            f"deterministic={str(deterministic).lower()} "
            f"signatureInterface={group.get('signatureInterface')} "
            f"preHash={group.get('preHash')}"
        )
        for field in ("sk", "message", "context"):
            raw = check_hex(
                test.get(field), f"{prefix}:{field}", None
            )
            values[f"ML_DSA_87_SIGGEN_{prefix}_{field.upper()}"] = raw
        if deterministic:
            if test.get("rnd") is not None:
                raise SystemExit(f"{prefix}: deterministic vector has rnd")
        else:
            rnd = check_hex(test.get("rnd"), f"{prefix}:rnd", 32)
            values[f"ML_DSA_87_SIGGEN_{prefix}_RND"] = rnd
        sig = check_hex(
            expected_test.get("signature"),
            f"{prefix}:signature",
            4627,
        )
        values[f"ML_DSA_87_SIGGEN_{prefix}_SIG"] = sig
        if len(values[f"ML_DSA_87_SIGGEN_{prefix}_CONTEXT"]) > 255:
            raise SystemExit(f"{prefix}: context longer than FIPS 204 limit")
        if len(values[f"ML_DSA_87_SIGGEN_{prefix}_SK"]) != 4896:
            raise SystemExit(f"{prefix}: unexpected sk length")

    lines = [
        "#pragma once",
        "// Generated by tooling/extract_acvp_siggen_vectors.py. Do not edit by hand.",
        "// Source: NIST ACVP-Server, gen-val/json-files/ML-DSA-sigGen-FIPS204.",
        f"// Retrieved: {RETRIEVAL_DATE}.",
        f"//   vsId={prompt.get('vsId')} isSample={str(prompt.get('isSample')).lower()}",
        f"//   prompt.json {sha384(prompt_path)}",
        f"//   expectedResults.json {sha384(expected_path)}",
        *metadata,
        "",
        "namespace fc_acvp {",
        "",
    ]
    for name in sorted(values):
        lines.append(cpp_literal(name, values[name]))
        lines.append("")
    lines.append("} // namespace fc_acvp")
    lines.append("")

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines))
    print(f"wrote {args.output}")
    for name in sorted(values):
        print(f"{name}: {len(values[name])} bytes")


if __name__ == "__main__":
    main()
