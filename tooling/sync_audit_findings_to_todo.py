#!/usr/bin/env python3
"""Check or reconcile audit findings into TODO.md.

Every finding in the configured audit-round summaries must have an explicit
Markdown checklist item in TODO.md. The check counts an item as covered only
when its finding ID appears in the checklist item head (before the em dash), so
an incidental cross-reference in another item does not hide a missing item.

Usage:
  python3 tooling/sync_audit_findings_to_todo.py --check
  python3 tooling/sync_audit_findings_to_todo.py --write
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TODO = ROOT / "TODO.md"

ROUND_SOURCES = {
    9: (
        ROOT / "build/audit-round-9/SUMMARY.json",
        "aggregated_findings",
        "build/audit-round-9/SUMMARY.json",
    ),
    10: (
        ROOT / "build/audit-round-10/SUMMARY_10.json",
        "aggregated_findings",
        "build/audit-round-10/SUMMARY_10.json",
    ),
    11: (
        ROOT / "build/audit-round-11/SUMMARY_11.json",
        "aggregated_findings",
        "build/audit-round-11/SUMMARY_11.json",
    ),
}

ITEM_RE = re.compile(r"^\s*-\s*\[(?P<mark>[ xo])\]\s*(?P<body>.*)$")
ID_RE = re.compile(r"\b(?:R9-\d{3}|AD-9-\d{3}|AD-10-\d{3}|P2P-11-\d{3}|CMP-11-\d{3}|PROTO-11-\d{3})\b")


def clean(text: object) -> str:
    """Normalize one field into a single Markdown-safe line."""
    value = "" if text is None else str(text)
    value = re.sub(r"\s+", " ", value).strip()
    return value.replace("|", "\\|")


def load_findings() -> list[dict]:
    findings: list[dict] = []
    seen: set[str] = set()
    for round_no, (path, key, source) in ROUND_SOURCES.items():
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
        raw = data.get(key, [])
        for item in raw:
            fid = clean(item.get("id"))
            if not fid:
                continue
            if fid in seen:
                continue
            seen.add(fid)
            findings.append(
                {
                    "round": round_no,
                    "id": fid,
                    "severity": clean(item.get("severity") or "Unspecified"),
                    "source_skill": clean(item.get("source_skill") or "unknown"),
                    "checklist_item": clean(item.get("checklist_item")),
                    "finding": clean(item.get("finding")),
                    "file_line": clean(item.get("file:line") or item.get("evidence_location")),
                    "remediation": clean(item.get("remediation")),
                    "source": source,
                }
            )
    return findings


def parse_todo_items(text: str) -> dict[str, list[str]]:
    """Return finding ID -> checklist lines with ID in item head."""
    covered: dict[str, list[str]] = {}
    for line in text.splitlines():
        match = ITEM_RE.match(line)
        if not match:
            continue
        body = match.group("body")
        head = re.split(r"\s+[—–-]\s+", body, maxsplit=1)[0]
        for fid in ID_RE.findall(head):
            covered.setdefault(fid, []).append(line)
    return covered


def render_item(f: dict) -> str:
    parts = [f"- [ ] {f['id']} ({f['severity']})"]
    meta = []
    if f["source_skill"]:
        meta.append(f"skill `{f['source_skill']}`")
    if f["checklist_item"]:
        meta.append(f"checklist: {f['checklist_item']}")
    if meta:
        parts.append(" — " + f["finding"] + " (" + "; ".join(meta) + ").")
    else:
        parts.append(" — " + f["finding"] + ".")
    if f["file_line"]:
        parts.append(f" Evidence: {f['file_line']}.")
    if f["remediation"]:
        parts.append(f" Fix: {f['remediation']}.")
    parts.append(f" Source: {f['source']}")
    return "".join(parts)


def render_round_section(findings: list[dict]) -> list[str]:
    lines = [
        "",
        "## Open Audit Findings — Round 9 Full Reconciliation (2026-12-18, opencode/deepseek-v4.1-flash-free)",
        "",
        "Every aggregated finding from `build/audit-round-9/SUMMARY.json` has one explicit open item below.",
        "Evidence paths refer to the baseline tree recorded in that summary. Deduplicate against later rounds",
        "when closing related items, but preserve every finding ID until its acceptance evidence passes.",
        "",
    ]
    severity_order = {"Critical": 0, "Important": 1, "Minor": 2}
    grouped: dict[str, list[dict]] = {}
    for finding in findings:
        grouped.setdefault(finding["severity"], []).append(finding)
    for severity in sorted(grouped, key=lambda s: (severity_order.get(s, 9), s)):
        lines.append(f"### Round 9 — {severity}")
        lines.append("")
        for finding in grouped[severity]:
            lines.append(render_item(finding))
        lines.append("")
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="report coverage without writing")
    action.add_argument("--write", action="store_true", help="append missing findings to TODO.md")
    action.add_argument("--files", action="store_true", help="report file paths referenced by findings")
    args = parser.parse_args()

    findings = load_findings()
    if args.files:
        path_re = re.compile(
            r"(?:/workspace/)?(?:repos/[A-Za-z0-9_.-]+/)?"
            r"[A-Za-z0-9_.@/-]+\.(?:cpp|hpp|h|c|py|js|json|jsonl|md|yml|yaml|sh|txt|cmake|tla|in|lock|hf)"
        )
        counts: Counter[str] = Counter()
        for finding in findings:
            for path in path_re.findall(finding["file_line"]):
                path = path.removeprefix("/workspace/")
                counts[path] += 1
        for path, count in sorted(counts.items()):
            print(f"{count:3d}  {path}")
        return 0

    todo_text = TODO.read_text(encoding="utf-8")
    covered = parse_todo_items(todo_text)
    missing = [f for f in findings if f["id"] not in covered]
    missing_by_round = Counter(f["round"] for f in missing)
    found_by_round = Counter(f["round"] for f in findings)

    print(f"Findings loaded: {len(findings)}")
    for round_no in sorted(found_by_round):
        print(
            f"  round {round_no}: {found_by_round[round_no]} total, "
            f"{missing_by_round.get(round_no, 0)} missing"
        )
    duplicate_ids = {fid: lines for fid, lines in covered.items() if len(lines) > 1}
    if duplicate_ids:
        print(f"Covered IDs with duplicate item heads: {len(duplicate_ids)}")

    if not missing:
        print("Coverage: COMPLETE")
        return 0

    print("Missing findings:")
    for finding in missing:
        print(f"  {finding['id']} ({finding['severity']}) — {finding['source']}")

    if args.check:
        return 1

    round9_missing = [f for f in missing if f["round"] == 9]
    non_round9_missing = [f for f in missing if f["round"] != 9]
    if non_round9_missing:
        print(
            "Refusing to append mixed-round findings automatically; resolve these first: "
            + ", ".join(f["id"] for f in non_round9_missing),
            file=sys.stderr,
        )
        return 2
    if round9_missing:
        new_text = todo_text.rstrip() + "\n" + "\n".join(render_round_section(round9_missing)) + "\n"
        TODO.write_text(new_text, encoding="utf-8")
        print(f"Appended {len(round9_missing)} round 9 findings to {TODO}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
