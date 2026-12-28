#!/usr/bin/env python3
"""BTS-PQ-1 Task 0.4: Citation ledger checker.

Verifies that every [R-nnn] citation token in docs/ resolves to a ledger entry
in the references ledger. Entries with status 'unresolved' must not be cited
with the word 'final' (indicating the claim is treated as settled).

Usage:
    python3 tooling/check_citations.py [--check] [docs_dir] [ledger_path]

Defaults:
    docs_dir    <workspace>/docs
    ledger_path docs_dir/working/references.json, else docs_dir/references.json,
                else <workspace>/references.json

Exit codes:
    0 - all citations resolve
    1 - unresolved citations found or inputs missing
"""

import json
import os
import re
import sys

WORKSPACE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def default_ledger_candidates(docs_dir):
    return [
        os.path.join(docs_dir, "working", "references.json"),
        os.path.join(docs_dir, "references.json"),
        os.path.join(WORKSPACE_ROOT, "references.json"),
        os.path.join(os.path.dirname(os.path.abspath(docs_dir)), "references.json"),
    ]


def load_ledger(ledger_path):
    """Load the citation ledger from references.json."""
    with open(ledger_path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict) or not isinstance(data.get("references"), dict):
        raise ValueError("ledger must be a JSON object with a 'references' object")
    return data["references"]


def collect_markdown(docs_dir):
    docs = []
    for root, _, files in os.walk(docs_dir):
        for fname in files:
            if fname.endswith(".md"):
                fpath = os.path.join(root, fname)
                with open(fpath, encoding="utf-8", errors="replace") as f:
                    docs.append((fpath, f.read()))
    return docs


def find_citation_tokens(docs):
    """Find all [R-nnn] tokens in collected markdown files."""
    tokens = set()
    for _, content in docs:
        for match in re.finditer(r"\[R-(\d+)\]", content):
            tokens.add(int(match.group(1)))
    return sorted(tokens)


def check_citations(docs_dir, ledger_path):
    """Check all citation tokens in docs_dir against the ledger."""
    if not os.path.isdir(docs_dir):
        raise FileNotFoundError(f"docs directory not found: {docs_dir}")
    ledger = load_ledger(ledger_path)
    docs = collect_markdown(docs_dir)
    tokens = find_citation_tokens(docs)

    errors = []
    for token_num in tokens:
        token_id = f"R-{token_num:03d}"
        if token_id not in ledger:
            errors.append(f"Unresolved citation: {token_id} not found in {ledger_path}")
            continue

        entry = ledger[token_id]
        if entry.get("status") == "unresolved":
            for fpath, content in docs:
                for match in re.finditer(r"\[R-" + str(token_num) + r"\]", content):
                    start = max(0, match.start() - 100)
                    end = min(len(content), match.end() + 100)
                    context = content[start:end].lower()
                    if "final" in context:
                        errors.append(
                            f"Unresolved citation {token_id} cited as final in {fpath}"
                        )

    return errors, len(tokens), len(docs)


def main():
    args = [a for a in sys.argv[1:] if a != "--check"]
    docs_dir = args[0] if len(args) > 0 else os.path.join(WORKSPACE_ROOT, "docs")
    if len(args) > 1:
        ledger_path = args[1]
    else:
        ledger_path = None
        for candidate in default_ledger_candidates(docs_dir):
            if os.path.exists(candidate):
                ledger_path = candidate
                break
        if ledger_path is None:
            ledger_path = default_ledger_candidates(docs_dir)[0]

    if not os.path.exists(ledger_path):
        print(f"Error: ledger file not found: {ledger_path}", file=sys.stderr)
        return 1
    if not os.path.isdir(docs_dir):
        print(f"Error: docs directory not found: {docs_dir}", file=sys.stderr)
        return 1

    try:
        errors, token_count, doc_count = check_citations(docs_dir, ledger_path)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if errors:
        print("Citation check FAILED:")
        for error in errors:
            print(f"  {error}")
        return 1

    print(
        f"Citation check PASSED: {token_count} citation token(s) across "
        f"{doc_count} file(s) resolve against {ledger_path}."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
