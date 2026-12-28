#!/usr/bin/env python3
"""Sync BTS-PQ-1 wire case 11 (authority_with_pq_key_auths) from the JS
fixture corpus into the Python fixture corpus, verbatim.

Copies the valid base58 PQ key and the 5206-char expected_hex from
repos/bitshares-js/test/fixtures/wire/cases.json case 11 into
repos/python-bitshares/tests/fixtures/wire/cases.json case 11.

This keeps the two vendored corpora identical (cases.json is vendored
verbatim between repos) so the Python base58 -> wire round-trip can be
asserted against the same expected_hex JS already passes.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
JS_CASES = REPO_ROOT / "repos" / "bitshares-js" / "test" / "fixtures" / "wire" / "cases.json"
PY_CASES = REPO_ROOT / "repos" / "python-bitshares" / "tests" / "fixtures" / "wire" / "cases.json"


def load(path: Path) -> dict:
    with path.open() as f:
        return json.load(f)


def save(path: Path, data: dict) -> None:
    with path.open("w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


def main() -> None:
    js = load(JS_CASES)
    py = load(PY_CASES)

    js_cases = {c["id"]: c for c in js["cases"]}
    py_cases = {c["id"]: c for c in py["cases"]}

    if 11 not in js_cases:
        raise SystemExit("JS cases.json has no case id 11")
    if 11 not in py_cases:
        raise SystemExit("Python cases.json has no case id 11")

    js_c11 = js_cases[11]
    py_c11 = py_cases[11]

    js_key = js_c11["fields"]["pq_key_auths"][0][0]
    js_hex = js_c11["expected_hex"]

    py_c11["fields"]["pq_key_auths"][0][0] = js_key
    py_c11["expected_hex"] = js_hex

    save(PY_CASES, py)

    # Verify
    py_check = load(PY_CASES)
    py_c11_check = [c for c in py_check["cases"] if c["id"] == 11][0]
    assert py_c11_check["fields"]["pq_key_auths"][0][0] == js_key, "key not synced"
    assert py_c11_check["expected_hex"] == js_hex, "expected_hex not synced"
    assert len(py_c11_check["expected_hex"]) == 5206, "unexpected hex length"
    print("synced case 11: key_len=%d expected_hex_len=%d MATCH_JS=True" % (len(js_key), len(js_hex)))


if __name__ == "__main__":
    main()
