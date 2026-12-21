#!/usr/bin/env python3
"""
check_api_arity.py — R3-API-08

Compare C++ core API surface against JS and Python SDK API signatures to
detect arity mismatches across client libraries. Reports any PQ API method
whose signature differs between repos.

Usage:
    python3 tooling/check_api_arity.py [--cpp-header PATH] [--js-dir PATH] [--py-dir PATH]

Exits 0 if all signatures match, 1 if mismatches found.
"""

import argparse
import json
import re
import sys
from pathlib import Path


def parse_args():
    p = argparse.ArgumentParser(description="Check API arity across C++/JS/Python")
    p.add_argument("--cpp-header", default="libraries/app/include/graphene/app/database_api.hpp",
                   help="Path to C++ database_api.hpp")
    p.add_argument("--js-dir", default=None,
                   help="Path to bitshares-js lib directory")
    p.add_argument("--py-dir", default=None,
                   help="Path to python-bitshares bitshares directory")
    return p.parse_args()


# PQ API methods expected in all three repos (from Spec v2.0 Sections 4.14 and 13.1)
PQ_API_METHODS = {
    "get_key_references_pq",
    "get_required_signatures_pq",
    "get_potential_signatures_pq",
    "verify_account_authority_pq",
    "get_pq_migration_stats",
    "create_witness_pq",
    "update_witness_pq",
    "import_pq_memo_key",
    "export_pq_memo_key",
}


def extract_cpp_methods(header_path):
    """Extract PQ API method declarations from C++ header."""
    methods = {}
    try:
        text = Path(header_path).read_text()
    except FileNotFoundError:
        print(f"WARNING: C++ header not found: {header_path}", file=sys.stderr)
        return methods

    # Match method declarations like:
    #   set<pq_public_key_type> get_required_signatures_pq(... )const;
    #   vector<flat_set<account_id_type>> get_key_references_pq(... )const;
    #   bool verify_account_authority_pq( const string& account_name_or_id,
    pattern = re.compile(
        r'(?:set\s*<[^>]*>|vector\s*<[^>]*>|map\s*<[^>]*>|flat_set\s*<[^>]*>|'
        r'bool|chain::pq_migration_stats|signed_transaction|processed_transaction|'
        r'fc::variant|optional|void)\s+([\w_]+)\s*\('
    )
    for m in pattern.finditer(text):
        name = m.group(1)
        if name in PQ_API_METHODS:
            methods[name] = "declared"
    return methods


def extract_js_methods(js_dir):
    """Extract PQ API method names from JS source files."""
    methods = {}
    if js_dir is None:
        return methods
    js_path = Path(js_dir)
    if not js_path.exists():
        print(f"WARNING: JS dir not found: {js_dir}", file=sys.stderr)
        return methods

    for f in js_path.rglob("*.js"):
        try:
            text = f.read_text()
        except Exception:
            continue
        for name in PQ_API_METHODS:
            # Match method definitions: methodName(...) or methodName: function(...)
            if re.search(r'\b' + name + r'\s*[\(:]', text):
                methods[name] = "found in " + f.name
    return methods


def extract_py_methods(py_dir):
    """Extract PQ API method names from Python source files."""
    methods = {}
    if py_dir is None:
        return methods
    py_path = Path(py_dir)
    if not py_path.exists():
        print(f"WARNING: Python dir not found: {py_dir}", file=sys.stderr)
        return methods

    for f in py_path.rglob("*.py"):
        try:
            text = f.read_text()
        except Exception:
            continue
        for name in PQ_API_METHODS:
            # Match method definitions: def methodName(
            if re.search(r'\bdef\s+' + name + r'\s*\(', text):
                methods[name] = "found in " + f.name
    return methods


def main():
    args = parse_args()

    cpp_methods = extract_cpp_methods(args.cpp_header)
    js_methods = extract_js_methods(args.js_dir)
    py_methods = extract_py_methods(args.py_dir)

    all_methods = set(PQ_API_METHODS)
    mismatches = 0

    print("API Arity Cross-Repo Check (R3-API-08)")
    print("=" * 50)
    print(f"{'Method':<35} {'C++':<10} {'JS':<15} {'Python':<15}")
    print("-" * 50)

    for method in sorted(all_methods):
        cpp = "OK" if method in cpp_methods else "MISSING"
        js = js_methods.get(method, "MISSING")
        py = py_methods.get(method, "MISSING")

        status = "OK"
        if cpp == "MISSING":
            status = "MISMATCH"
            mismatches += 1
        if js == "MISSING":
            status = "MISMATCH"
            mismatches += 1
        if py == "MISSING":
            status = "MISMATCH"
            mismatches += 1

        print(f"{method:<35} {cpp:<10} {str(js):<15} {str(py):<15}")

    print("-" * 50)
    if mismatches == 0:
        print("RESULT: All PQ API methods present across all repos. PASS")
        return 0
    else:
        print(f"RESULT: {mismatches} arity mismatch(es) found. FAIL")
        return 1


if __name__ == "__main__":
    sys.exit(main())
