#!/usr/bin/env python3
"""Aggregate an audit round into the audit-director SUMMARY JSON.

Usage:
  python3 tooling/aggregate_audit_round.py [round_dir] [--overlay overlay.json] [--out out.json]

Reads every per-skill JSON in the round directory (schema: see AUDIT_PLAN.md
"Audit Evidence Format"), and emits one audit-director document containing:
  - per-skill severity counts and checklist tallies
  - every finding, grouped by skill, with a stable aggregate id
  - baseline/post commit equality check per skill (auditors must never commit)
  - an optional overlay (hand-written director fields: gate_conditions, etc.)
    merged on top of the mechanical aggregation.

Defaults: round_dir=build/audit-round-14, out=<round_dir>/SUMMARY.json
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

DIRECTOR_MODEL = "opencode/subq-savant-1.4-free"


def load_round(round_dir: Path) -> tuple[list[dict], list[str]]:
    docs, problems = [], []
    for path in sorted(round_dir.glob("*.json")):
        if path.name.startswith(("SUMMARY", "AGGREGATE")):
            continue
        try:
            doc = json.loads(path.read_text())
        except json.JSONDecodeError as exc:
            problems.append(f"{path.name}: invalid JSON ({exc})")
            continue
        if "skill" not in doc or "findings" not in doc:
            continue  # non-audit JSON (overlay, notes): not a skill output
        docs.append(doc)
    return docs, problems


def aggregate(docs: list[dict]) -> dict:
    per_skill, findings, baselines = {}, [], {}
    sev_counter = {"Critical": 0, "Important": 0, "Minor": 0}
    for doc in docs:
        skill = doc["skill"]
        counts = {"Critical": 0, "Important": 0, "Minor": 0}
        checklist = {"PASS": 0, "FAIL": 0, "SKIP": 0}
        for item in doc.get("checklist", []):
            checklist[item.get("status", "SKIP")] = checklist.get(item.get("status", "SKIP"), 0) + 1
        for f in doc.get("findings", []):
            sev = f.get("severity", "Minor")
            counts[sev] = counts.get(sev, 0) + 1
            sev_counter[sev] = sev_counter.get(sev, 0) + 1
            findings.append(
                {
                    "id": f"R14-{len(findings) + 1:03d}",
                    "source_skill": skill,
                    "severity": sev,
                    "checklist_item": f.get("checklist_item", ""),
                    "finding": f.get("finding", ""),
                    "file:line": f.get("file:line", ""),
                    "remediation": f.get("remediation", ""),
                    "status": "OPEN",
                }
            )
        per_skill[skill] = {
            "critical": counts["Critical"],
            "important": counts["Important"],
            "minor": counts["Minor"],
            "checklist_pass": checklist["PASS"],
            "checklist_fail": checklist["FAIL"],
            "checklist_skip": checklist["SKIP"],
            "auditor_model": doc.get("auditor_model"),
            "baseline_commit": doc.get("baseline_commit"),
            "post_commit": doc.get("post_commit"),
        }
        baselines[skill] = doc.get("baseline_commit") == doc.get("post_commit")
    return {
        "skill": "audit-director",
        "auditor_model": DIRECTOR_MODEL,
        "round": 14,
        "skills_run": sorted(per_skill),
        "skills_count": len(per_skill),
        "totals": {"skills": len(per_skill), **sev_counter},
        "per_skill_counts": per_skill,
        "baseline_equals_post_for_all_skills": all(baselines.values()),
        "aggregated_findings": findings,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("round_dir", nargs="?", default="build/audit-round-14")
    ap.add_argument("--overlay")
    ap.add_argument("--out")
    ap.add_argument("--print-findings", choices=["Critical", "Important", "Minor"],
                    help="print aggregated findings of this severity to stdout")
    args = ap.parse_args()

    round_dir = Path(args.round_dir)
    docs, problems = load_round(round_dir)
    if problems:
        print("PROBLEMS:\n  " + "\n  ".join(problems), file=sys.stderr)
    if not docs:
        print("no skill outputs found", file=sys.stderr)
        return 1

    summary = aggregate(docs)
    if args.overlay:
        overlay = json.loads(Path(args.overlay).read_text())
        for key, value in overlay.items():
            if isinstance(value, dict) and isinstance(summary.get(key), dict):
                summary[key] = {**summary[key], **value}
            else:
                summary[key] = value

    out = Path(args.out or round_dir / "SUMMARY.json")
    out.write_text(json.dumps(summary, indent=2) + "\n")
    totals = summary["totals"]
    print(
        f"wrote {out}: {totals['skills']} skills, "
        f"C={totals['Critical']} I={totals['Important']} M={totals['Minor']}, "
        f"baseline==post for all: {summary['baseline_equals_post_for_all_skills']}"
    )
    if args.print_findings:
        print()
        for f in summary["aggregated_findings"]:
            if f["severity"] == args.print_findings:
                print(
                    f'{f["id"]} | {f["source_skill"]} | {f["checklist_item"]} | '
                    f'{f["finding"]} | {f["file:line"]} | FIX: {f["remediation"]}'
                )
    return 0 if not problems else 2


if __name__ == "__main__":
    sys.exit(main())
