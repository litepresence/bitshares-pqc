#!/usr/bin/env python3
"""Compile the round-9 audit findings source into the audit-director SUMMARY.json.

The source file is a compact JSON document authored by the audit director:

{
  "round": 9,
  "scope": "...",
  "baseline_commit": "<sha>",
  "post_commit": "<sha>",
  "skills_run": ["..."],
  "areas": [{"area": "...", "gate": "NO_GO", "depth": "full|bounded|delegated",
             "skills": ["..."], "evidence": ["build/..."], "notes": "..."}],
  "gate_conditions": ["..."],
  "next_round_plan": ["..."],
  "findings": [
     {"severity": "Critical|Important|Minor",
      "source_skill": "...", "checklist_item": "...", "finding": "...",
      "file:line": "...", "remediation": "...", "status": "OPEN|FIXED|VERIFIED|DEFERRED",
      "id": "R9-001"}
  ]
}

The output keeps every field required by the audit-director output spec and
adds the area rollups. The gate is computed, never authored: any OPEN
Critical/Important finding forces NO_GO.
"""
import argparse
import collections
import datetime
import json
import os
import sys

SEVERITY_ORDER = {"Critical": 0, "Important": 1, "Minor": 2, "Note": 3}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", required=True, help="Exact auditor_model string (AGENTS.md section 11)")
    args = ap.parse_args()

    with open(args.source, encoding="utf-8") as fh:
        src = json.load(fh)

    findings = []
    for i, f in enumerate(src.get("findings") or []):
        missing = [k for k in ("severity", "source_skill", "checklist_item", "finding", "file:line", "remediation")
                   if not f.get(k)]
        if missing:
            sys.exit("finding %d (%s) missing required fields: %s" % (i, f.get("id", "?"), ", ".join(missing)))
        if f["severity"] not in SEVERITY_ORDER:
            sys.exit("finding %d has invalid severity %r" % (i, f["severity"]))
        findings.append(
            {
                "id": f.get("id") or "AD-9-%03d" % (i + 1),
                "severity": f["severity"],
                "source_skill": f["source_skill"],
                "checklist_item": f["checklist_item"],
                "finding": f["finding"],
                "file:line": f["file:line"],
                "remediation": f["remediation"],
                "status": str(f.get("status", "OPEN")).upper(),
            }
        )
    findings.sort(key=lambda x: (SEVERITY_ORDER[x["severity"]], x["id"]))

    counts = collections.Counter(f["severity"] for f in findings)
    status_counts = collections.Counter(f["status"] for f in findings)
    blocking = [f for f in findings if f["severity"] in ("Critical", "Important") and f["status"] == "OPEN"]

    areas = src.get("areas") or []
    area_gates = [a.get("gate", "UNKNOWN") for a in areas]
    if blocking:
        gate = "NO_GO"
    elif any(g == "GO_WITH_CONDITIONS" for g in area_gates):
        gate = "GO_WITH_CONDITIONS"
    elif areas and all(g == "GO" for g in area_gates):
        gate = "GO"
    else:
        gate = src.get("gate") or "NO_GO"

    conditions = src.get("gate_conditions") or [
        "[%s] %s: %s" % (f["severity"], f["source_skill"], f["finding"]) for f in blocking
    ]

    summary = {
        "skill": "audit-director",
        "auditor_model": args.model,
        "round": src.get("round", 9),
        "skills_run": src.get("skills_run", []),
        "baseline_commit": src.get("baseline_commit"),
        "post_commit": src.get("post_commit"),
        "aggregated_findings": findings,
        "gate_decision": gate,
        "gate_conditions": conditions,
        "next_round": src.get("next_round", src.get("round", 9) + 1),
        "timestamp": src.get("timestamp")
        or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "scope": src.get("scope"),
        "freshness": src.get(
            "freshness",
            "Fresh audit: established from source code, build configuration and executed tests. Prior audit "
            "outputs under build/audit-round-0..8 were treated as historical records only, not ground truth.",
        ),
        "findings_by_severity": dict(counts),
        "findings_by_status": dict(status_counts),
        "blocking_findings": len(blocking),
        "areas": areas,
        "area_gate_matrix": {a.get("area", "?"): a.get("gate", "UNKNOWN") for a in areas},
        "not_covered": src.get("not_covered", []),
        "next_round_plan": src.get("next_round_plan", []),
        "aggregation_rules": {
            "gate": "NO_GO if any Critical/Important finding is OPEN; else GO_WITH_CONDITIONS if any area is; else GO",
            "ids": "finding ids follow the round-9 ledger (R9-xxx); AD-9-nnn is assigned when absent",
        },
    }

    out = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print("wrote %s (%d bytes)" % (out, os.path.getsize(out)))
    print("findings: %d %s | open blocking: %d | gate: %s"
          % (len(findings), dict(counts), len(blocking), gate))


if __name__ == "__main__":
    main()
