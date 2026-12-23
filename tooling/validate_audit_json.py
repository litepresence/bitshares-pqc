#!/usr/bin/env python3
"""Validate audit-round skill JSONs against the AUDIT_PLAN.md evidence schema.

Usage: python3 tooling/validate_audit_json.py [round_dir]
Defaults to build/audit-round-14.

Checks per file:
  - parses as JSON
  - skill, auditor_model (non-placeholder), round, timestamp present
  - baseline_commit == post_commit (auditors must never commit)
  - every finding has severity/checklist_item/finding/file:line/remediation
  - every checklist item has a status in PASS/FAIL/SKIP and evidence

Prints one TSV line per file and a summary; exits 1 if any file is invalid.
"""
import json
import sys
from pathlib import Path

SEVERITIES = {"Critical", "Important", "Minor"}
STATUSES = {"PASS", "FAIL", "SKIP"}
PLACEHOLDERS = {"", "<model>", "<exact model string>", "TODO", "unknown"}


def validate(path: Path) -> tuple[dict | None, list[str]]:
    problems: list[str] = []
    try:
        doc = json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        return None, [f"invalid JSON: {exc}"]
    for field in ("skill", "auditor_model", "round", "baseline_commit", "post_commit", "timestamp"):
        if field not in doc:
            problems.append(f"missing field {field}")
    if doc.get("auditor_model", "") in PLACEHOLDERS:
        problems.append("auditor_model missing or placeholder")
    if doc.get("baseline_commit") != doc.get("post_commit"):
        problems.append("baseline_commit != post_commit (auditor committed?)")
    for i, f in enumerate(doc.get("findings", [])):
        if f.get("severity") not in SEVERITIES:
            problems.append(f"findings[{i}] bad severity {f.get('severity')!r}")
        for field in ("checklist_item", "finding", "file:line", "remediation"):
            if not f.get(field):
                problems.append(f"findings[{i}] missing {field}")
    for i, c in enumerate(doc.get("checklist", [])):
        if c.get("status") not in STATUSES:
            problems.append(f"checklist[{i}] bad status {c.get('status')!r}")
        if not c.get("evidence"):
            problems.append(f"checklist[{i}] missing evidence")
    return doc, problems


def main() -> int:
    round_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "build/audit-round-14")
    files = sorted(round_dir.glob("*.json"))
    if not files:
        print(f"no JSON files in {round_dir}")
        return 1
    bad = 0
    for path in files:
        doc, problems = validate(path)
        if problems:
            bad += 1
            print(f"{path.name}\tINVALID\t" + "; ".join(problems))
        else:
            counts = {"Critical": 0, "Important": 0, "Minor": 0}
            for f in doc["findings"]:
                counts[f["severity"]] += 1
            print(
                f"{path.name}\tOK\t{doc['skill']}\t{doc['auditor_model']}\t"
                f"C={counts['Critical']} I={counts['Important']} M={counts['Minor']}"
            )
    print(f"\n{len(files) - bad}/{len(files)} files valid")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
