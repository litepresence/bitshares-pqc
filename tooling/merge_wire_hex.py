#!/usr/bin/env python3
"""Merge generated wire hex values into cases.json, preserving original fields."""

import json
import sys

CORE_CASES = "/workspace/repos/bitshares-core/tests/fixtures/wire/cases.json"
HEX_VALUES = "/tmp/wire_hex_values.json"


def main():
    with open(HEX_VALUES) as f:
        hex_values = json.load(f)

    with open(CORE_CASES) as f:
        cases = json.load(f)

    updated = 0
    for case in cases["cases"]:
        name = case["name"]
        if name in hex_values:
            hex_val = hex_values[name]
            if hex_val is not None:
                case["expected_hex"] = hex_val
                updated += 1
            else:
                print(f"SKIP: {name} (null hex)", file=sys.stderr)
        else:
            print(f"WARN: {name} not found in hex values", file=sys.stderr)

    with open(CORE_CASES, "w") as f:
        json.dump(cases, f, indent=2)
        f.write("\n")

    print(f"Updated {updated} cases in {CORE_CASES}")


if __name__ == "__main__":
    main()
