#!/usr/bin/env python3
"""check_api_arity.py — R3-API-08

Compare C++ core API surface against JS and Python SDK API signatures using
the checked-in baseline in docs/api-baseline.json.

For every method in the baseline:
  * verify the method is present in each language where the baseline says it
    is implemented, and absent where the baseline says MISSING;
  * extract the actual declaration/definition parameter list from each repo;
  * compare the actual arity to the baseline signature's arity.

Usage:
    python3 tooling/check_api_arity.py [--baseline PATH] [--cpp-header PATH]
                                       [--cpp-wallet-header PATH] [--js-dir PATH]
                                       [--py-dir PATH]

Exits 0 if baseline, core, JS, and Python agree; 1 otherwise.
"""

import argparse
import json
import re
import sys
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent


def parse_args():
    p = argparse.ArgumentParser(description="Check API arity across C++/JS/Python")
    p.add_argument(
        "--baseline",
        default=str(WORKSPACE_ROOT / "docs" / "api-baseline.json"),
        help="Path to docs/api-baseline.json",
    )
    p.add_argument(
        "--cpp-header",
        default=str(
            WORKSPACE_ROOT
            / "repos"
            / "bitshares-core"
            / "libraries"
            / "app"
            / "include"
            / "graphene"
            / "app"
            / "database_api.hpp"
        ),
        help="Path to C++ database_api.hpp",
    )
    p.add_argument(
        "--cpp-wallet-header",
        default=str(
            WORKSPACE_ROOT
            / "repos"
            / "bitshares-core"
            / "libraries"
            / "wallet"
            / "include"
            / "graphene"
            / "wallet"
            / "wallet.hpp"
        ),
        help="Path to C++ wallet.hpp (for wallet_api methods)",
    )
    p.add_argument(
        "--js-dir",
        default=str(WORKSPACE_ROOT / "repos" / "bitshares-js" / "lib"),
        help="Path to bitshares-js lib directory",
    )
    p.add_argument(
        "--py-dir",
        default=str(WORKSPACE_ROOT / "repos" / "python-bitshares" / "bitshares"),
        help="Path to python-bitshares bitshares directory",
    )
    p.add_argument(
        "--py-base-dir",
        default=str(
            WORKSPACE_ROOT / "repos" / "python-bitshares" / "bitsharesbase"
        ),
        help="Path to python-bitshares bitsharesbase directory",
    )
    return p.parse_args()


def split_top_level(text):
    """Split a parameter list on commas that are not nested in (), <>, [] or {}."""
    parts = []
    depth = 0
    current = []
    for ch in text:
        if ch in "([{<":
            depth += 1
        elif ch in ")]}>":
            depth = max(0, depth - 1)
        if ch == "," and depth == 0:
            parts.append("".join(current).strip())
            current = []
        else:
            current.append(ch)
    tail = "".join(current).strip()
    if tail:
        parts.append(tail)
    return parts


def scan_balanced_parens(text, open_idx):
    """Return the index just past the matching ')' for '(' at open_idx."""
    depth = 0
    for i in range(open_idx, len(text)):
        if text[i] == "(":
            depth += 1
        elif text[i] == ")":
            depth -= 1
            if depth == 0:
                return i + 1
    return None


def count_signature_params(sig):
    """Count parameters in a signature string like 'name(a, b)'. None if unknown."""
    if not isinstance(sig, str) or sig == "MISSING":
        return None
    start = sig.find("(")
    end = sig.rfind(")")
    if start == -1 or end == -1 or end < start:
        return None
    inner = sig[start + 1 : end].strip()
    if not inner:
        return 0
    parts = split_top_level(inner)
    if any("..." in p for p in parts):
        return None
    params = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        # Drop Python self/cls and variadic markers from arity count.
        if p in ("self", "cls") or p.startswith("*"):
            continue
        params.append(p)
    return len(params)


def extract_cpp_declarations(header_path, method_names):
    """Return {method: [arity, ...]} for declarations found in a C++ header."""
    text = Path(header_path).read_text(errors="replace")
    # Strip line comments so commented examples do not match.
    text = re.sub(r"//[^\n]*", "", text)
    found = {name: [] for name in method_names}
    for name in method_names:
        for m in re.finditer(r"\b" + re.escape(name) + r"\s*\(", text):
            line_start = text.rfind("\n", 0, m.start()) + 1
            line = text[line_start : m.start()]
            stripped = line.strip()
            # Skip reflection macro lists like "(get_required_signatures_pq)".
            if stripped.startswith("(") or stripped.startswith("FC_REFLECT"):
                continue
            open_idx = m.end() - 1
            close_idx = scan_balanced_parens(text, open_idx)
            if close_idx is None:
                continue
            inner = text[open_idx + 1 : close_idx - 1]
            # Declarations end with ';' or a qualifier such as const/noexcept.
            tail = text[close_idx : close_idx + 30].lstrip()
            if not re.match(r"(const|noexcept|override|final|\s*;)", tail):
                continue
            parts = [p for p in split_top_level(inner) if p]
            found[name].append(len(parts))
    return found


def extract_js_definitions(js_dir, method_names):
    """Return {method: [(arity, file), ...]} for JS method definitions."""
    found = {name: [] for name in method_names}
    root = Path(js_dir)
    for path in root.rglob("*.js"):
        try:
            text = path.read_text(errors="replace")
        except OSError:
            continue
        for name in method_names:
            for m in re.finditer(r"\b" + re.escape(name) + r"\s*\(", text):
                open_idx = m.end() - 1
                close_idx = scan_balanced_parens(text, open_idx)
                if close_idx is None:
                    continue
                tail = text[close_idx : close_idx + 80].lstrip()
                # Method definition: "name(args) {" or "async name(args) {".
                if not tail.startswith("{"):
                    continue
                inner = text[open_idx + 1 : close_idx - 1]
                parts = [p for p in split_top_level(inner) if p]
                # Skip default-valued trailing options? No: count declared params.
                found[name].append((len(parts), path))
    return found


def extract_py_definitions(py_dirs, method_names):
    """Return {method: [(arity, file), ...]} for Python def definitions."""
    found = {name: [] for name in method_names}
    for py_dir in py_dirs:
        root = Path(py_dir)
        if not root.exists():
            continue
        for path in root.rglob("*.py"):
            try:
                text = path.read_text(errors="replace")
            except OSError:
                continue
            for name in method_names:
                for m in re.finditer(
                    r"^[ \t]*def[ \t]+" + re.escape(name) + r"[ \t]*\(",
                    text,
                    re.MULTILINE,
                ):
                    open_idx = text.find("(", m.start())
                    close_idx = scan_balanced_parens(text, open_idx)
                    if close_idx is None:
                        continue
                    inner = text[open_idx + 1 : close_idx - 1]
                    parts = []
                    for p in split_top_level(inner):
                        p = p.strip()
                        if not p or p in ("self", "cls") or p.startswith("*"):
                            continue
                        # Strip annotation and default value for token count.
                        p = p.split("=", 1)[0].split(":", 1)[0].strip()
                        if p:
                            parts.append(p)
                    found[name].append((len(parts), path))
    return found


def baseline_expected_presence(entry, lang):
    """Interpret baseline entry for a language. Returns True/False."""
    loc = entry.get(lang)
    return bool(loc) and loc != "MISSING"


def main():
    args = parse_args()

    baseline_path = Path(args.baseline)
    if not baseline_path.exists():
        print(f"ERROR: API baseline not found: {baseline_path}", file=sys.stderr)
        return 1
    try:
        baseline = json.loads(baseline_path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: cannot parse API baseline {baseline_path}: {exc}", file=sys.stderr)
        return 1

    methods = baseline.get("pq_api_methods")
    if not isinstance(methods, dict) or not methods:
        print("ERROR: API baseline has no pq_api_methods", file=sys.stderr)
        return 1

    cpp_headers = [args.cpp_header, args.cpp_wallet_header]
    for h in cpp_headers:
        if not Path(h).exists():
            print(f"ERROR: C++ header not found: {h}", file=sys.stderr)
            return 1
    if not Path(args.js_dir).exists():
        print(f"ERROR: JS dir not found: {args.js_dir}", file=sys.stderr)
        return 1
    if not Path(args.py_dir).exists():
        print(f"ERROR: Python dir not found: {args.py_dir}", file=sys.stderr)
        return 1

    names = sorted(methods.keys())
    cpp_actual = {}
    for h in cpp_headers:
        for name, arities in extract_cpp_declarations(h, names).items():
            cpp_actual.setdefault(name, []).extend(arities)
    js_actual = extract_js_definitions(args.js_dir, names)
    py_actual = extract_py_definitions([args.py_dir, args.py_base_dir], names)

    errors = []
    print("API Arity Cross-Repo Check (R3-API-08)")
    print("=" * 96)
    print(f"{'Method':<32} {'C++':<20} {'JS':<20} {'Python':<20}")
    print("-" * 96)

    for name in names:
        entry = methods[name]
        row = {}
        for lang, actual, sig_key in (
            ("cpp", cpp_actual.get(name, []), "cpp_signature"),
            ("js", js_actual.get(name, []), "js_signature"),
            ("python", py_actual.get(name, []), "python_signature"),
        ):
            expected_present = baseline_expected_presence(entry, lang)
            is_present = len(actual) > 0
            expected_arity = count_signature_params(entry.get(sig_key))

            if expected_present != is_present:
                if expected_present:
                    errors.append(
                        f"{name}: baseline says present in {lang}, not found"
                    )
                else:
                    errors.append(
                        f"{name}: baseline says MISSING in {lang}, but found definition(s)"
                    )
                row[lang] = "MISSING" if not is_present else "PRESENT"
                continue

            if not is_present:
                row[lang] = "-"
                continue

            actual_arities = sorted(set(a if isinstance(a, tuple) else (a, None) for a in actual))
            arity_values = sorted(set(a[0] for a in actual_arities))
            if len(arity_values) > 1:
                errors.append(
                    f"{name}: {lang} has conflicting definitions with arities {arity_values}"
                )
            actual_arity = arity_values[0]
            if expected_arity is not None and actual_arity != expected_arity:
                errors.append(
                    f"{name}: {lang} arity {actual_arity} != baseline {expected_arity} "
                    f"({entry.get(sig_key)})"
                )
            row[lang] = f"OK({actual_arity})"

        print(f"{name:<32} {row['cpp']:<20} {row['js']:<20} {row['python']:<20}")

    print("-" * 96)
    if errors:
        print(f"RESULT: {len(errors)} API baseline mismatch(es) found. FAIL")
        for err in errors:
            print(f"  - {err}")
        return 1
    print(f"RESULT: All {len(names)} baseline methods match core/JS/Python. PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
