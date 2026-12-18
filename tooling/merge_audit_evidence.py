#!/usr/bin/env python3
"""Merge round-9 evidence reports and dispatcher-authored core findings.

Inputs:
  --core    JSON file authored by the audit director:
            {"findings": [ {severity, source_skill, checklist_item, finding,
                            file:line, remediation, id?, status?} ],
             "areas": [ {...} ]}
  --evidence-dir  directory of per-area JSON reports produced by audit
            subagents, each with:
            {agent_area, skills_applied, coverage, findings[], tests_run[],
             area_gate}
  --out     summary source consumed by tooling/compile_audit_summary.py

The merge keeps every finding, normalizes field names across the report
schemas, removes exact duplicates by (source skill, normalized text), and
builds one area rollup per evidence report plus the core area.
"""
import argparse
import glob
import json
import os
import re
import sys


def norm_text(value):
    s = str(value or "").lower()
    s = re.sub(r"[`*_#]", "", s)
    s = re.sub(r"\s+", " ", s).strip().rstrip(".")
    return s


def norm_finding(f):
    """Normalize one finding from any report schema."""
    location = f.get("file:line") or f.get("file") or ""
    if not location and f.get("evidence"):
        m = re.search(r"[\w./-]+\.(?:cpp|hpp|h|js|py|json|md|yml|txt|toml|ini)(?::\d+)?", str(f["evidence"]))
        location = m.group(0) if m else ""
    remediation = f.get("remediation") or f.get("fix") or f.get("recommendation") or ""
    return {
        "id": f.get("id"),
        "severity": str(f.get("severity", "Minor")).strip(),
        "source_skill": f.get("source_skill") or "unknown",
        "checklist_item": str(f.get("checklist_item") or f.get("checklistitem") or f.get("check") or ""),
        "finding": str(f.get("finding") or f.get("description") or ""),
        "file:line": str(location),
        "remediation": str(remediation) or "Address per the skill checklist; see the evidence report.",
        "status": str(f.get("status", "OPEN")).upper(),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--core", required=True)
    ap.add_argument("--evidence-dir", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    with open(args.core, encoding="utf-8") as fh:
        core = json.load(fh)

    findings = []
    seen = set()
    areas = list(core.get("areas") or [])

    def add(f):
        key = (f["source_skill"], norm_text(f["finding"]))
        if key in seen:
            return
        seen.add(key)
        findings.append(f)

    for f in core.get("findings") or []:
        add(norm_finding(f))

    for path in sorted(glob.glob(os.path.join(args.evidence_dir, "*.json"))):
        rel = os.path.relpath(path, os.path.dirname(os.path.abspath(args.evidence_dir)))
        try:
            with open(path, encoding="utf-8") as fh:
                report = json.load(fh)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            sys.exit("cannot parse evidence report %s: %s" % (path, exc))
        if not isinstance(report, dict):
            sys.exit("evidence report %s is not a JSON object" % path)
        for f in report.get("findings") or []:
            add(norm_finding(f))
        coverage = report.get("coverage") or {}
        tests = report.get("tests_run") or []
        areas.append(
            {
                "area": report.get("agent_area", os.path.basename(path)),
                "gate": report.get("area_gate", "UNKNOWN"),
                "depth": "delegated-first-pass",
                "skills": report.get("skills_applied") or [],
                "evidence": [rel],
                "notes": "%d findings; %d inspected items; %d not covered; %d test runs recorded"
                % (
                    len(report.get("findings") or []),
                    len(coverage.get("inspected") or []),
                    len(coverage.get("not_covered") or []),
                    len(tests),
                ),
            }
        )

    source = {
        "round": core.get("round", 9),
        "scope": core.get("scope"),
        "baseline_commit": core.get("baseline_commit"),
        "post_commit": core.get("post_commit"),
        "skills_run": core.get("skills_run", []),
        "gate_conditions": core.get("gate_conditions", []),
        "next_round_plan": core.get("next_round_plan", []),
        "not_covered": core.get("not_covered", []),
        "areas": areas,
        "findings": findings,
    }

    out = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(source, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print("wrote %s: %d findings, %d areas" % (out, len(findings), len(areas)))


if __name__ == "__main__":
    main()
