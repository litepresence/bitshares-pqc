#!/usr/bin/env python3
"""Validate CycloneDX CBOM files against the required structure.

Qwen M6 / R6-CBOM-04: validate CBOMs against CycloneDX 1.5+ schema structure,
confirm Section 2.2 asset enumeration, and apply PP-26-4956 checklist.

Usage:
    python3 tooling/validate_cbom.py <cbom.json> [cbom.json ...]

Exit 0 when all CBOMs pass; exit 1 on any failure.
"""
import json
import sys
from pathlib import Path

REQUIRED_TOP = ("bomFormat", "specVersion", "components")
REQUIRED_COMPONENT = ("type", "name", "version", "properties")
REQUIRED_PROPS = (
    "cbom:crypto-asset",
    "cbom:algorithm",
    "cbom:spec",
    "cbom:role",
    "cbom:backend",
    "cbom:kat_status",
    "cbom:priority",
    "cbom:section",
    "cbom:file",
    "cbom:repository",
)

# PP-26-4956: NSA flags all non-P-384/P-521 curves; PQ suite must use
# CNSA 2.0 aligned algorithms (ML-DSA-87, ML-KEM-1024, SHA-384, AES-256-GCM).
# Classical secp256k1/ECDSA must not be listed as an active PQ asset, but a
# component explicitly tagged cbom:legacy=true is permitted as legacy inventory
# (e.g. secp256k1 ECDH for the pre-sunset legacy path).
PP264956_REQUIRED_ALGOS = {
    "ML-DSA-87",
    "ML-KEM-1024",
    "SHA-384",
    "AES-256-GCM",
}
PP264956_FORBIDDEN = {"secp256k1", "ECDSA"}


def validate(path):
    errors = []
    p = Path(path)
    if not p.exists():
        return [f"{path}: file not found"]

    try:
        cbom = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"{path}: invalid JSON: {exc}"]

    # 1. Spec version must be CycloneDX 1.5+ (skill requires 1.6)
    spec_version = cbom.get("specVersion")
    if spec_version != "1.6":
        errors.append(f"{path}: specVersion={spec_version!r}, expected '1.6'")

    # 2. Required top-level fields
    for field in REQUIRED_TOP:
        if field not in cbom:
            errors.append(f"{path}: missing top-level field '{field}'")

    # 3. buildInfo required (R6-CBOM-04)
    if "buildInfo" not in cbom:
        errors.append(f"{path}: missing buildInfo section")

    # 4. Component-level validation
    algos_seen = set()
    for i, comp in enumerate(cbom.get("components", [])):
        for field in REQUIRED_COMPONENT:
            if field not in comp:
                errors.append(
                    f"{path}: component[{i}] ({comp.get('name')}) missing '{field}'"
                )
        props = {prop.get("name"): prop.get("value") for prop in comp.get("properties", [])}
        missing_props = [name for name in REQUIRED_PROPS if name not in props]
        if missing_props:
            errors.append(
                f"{path}: component[{i}] ({comp.get('name')}) missing props: {missing_props}"
            )
        algo = props.get("cbom:algorithm")
        if algo:
            algos_seen.add(algo)

    # 5. PP-26-4956 checklist
    missing_required = PP264956_REQUIRED_ALGOS - algos_seen
    if missing_required:
        errors.append(f"{path}: PP-26-4956 missing required CNSA 2.0 algorithms: {sorted(missing_required)}")
    # secp256k1/ECDSA are forbidden as active PQ assets, but a component
    # explicitly tagged cbom:legacy=true is permitted as legacy inventory.
    # Also allow "secp256k1" and "ECDSA" as algorithm names for legacy entries.
    forbidden_found = set()
    for i, comp in enumerate(cbom.get("components", [])):
        props = {prop.get("name"): prop.get("value") for prop in comp.get("properties", [])}
        algo = props.get("cbom:algorithm")
        is_legacy = props.get("cbom:legacy") == "true"
        if algo in PP264956_FORBIDDEN and not is_legacy:
            forbidden_found.add(algo)
    if forbidden_found:
        errors.append(f"{path}: PP-26-4956 forbidden classical algorithms present (untagged as legacy): {sorted(forbidden_found)}")

    # 6. Section 2.2 asset enumeration: every component should declare section
    for i, comp in enumerate(cbom.get("components", [])):
        props = {prop.get("name"): prop.get("value") for prop in comp.get("properties", [])}
        if props.get("cbom:crypto-asset") == "true" and not props.get("cbom:section"):
            errors.append(f"{path}: component[{i}] ({comp.get('name')}) is crypto-asset but missing cbom:section")

    return errors


def main():
    if len(sys.argv) < 2:
        print("Usage: validate_cbom.py <cbom.json> [cbom.json ...]")
        sys.exit(2)

    all_ok = True
    for path in sys.argv[1:]:
        errors = validate(path)
        if errors:
            all_ok = False
            print(f"FAIL: {path}")
            for e in errors:
                print(f"  - {e}")
        else:
            print(f"PASS: {path}")

    print()
    if all_ok:
        print("=== ALL CBOMs VALID ===")
        sys.exit(0)
    else:
        print("=== SOME CBOMs FAILED ===")
        sys.exit(1)


if __name__ == "__main__":
    main()
