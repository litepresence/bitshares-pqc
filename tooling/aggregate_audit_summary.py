#!/usr/bin/env python3
"""Aggregate every audit-round JSON into one master SUMMARY.json.

Implements the audit-director aggregation process (skills/audit-director/SKILL.md):

  1. Collect JSONs from build/audit-round-*.
  2. Verify auditor_model on every parsed document.
  3. Verify baseline_commit / post_commit discipline.
  4. Aggregate findings, grouped and tracked OPEN -> FIXED -> VERIFIED.
  5. Compute the gate decision.
  6. Publish the summary.

The emitted document keeps every field required by the audit-director output
spec -- skill, auditor_model, round, skills_run, baseline_commit, post_commit,
aggregated_findings, gate_decision, gate_conditions, next_round, timestamp --
and adds the evidence sections for steps 1-5.

Usage:
  python3 tooling/aggregate_audit_summary.py \
      --model subq/subq-savant-1.4 \
      --out build/SUMMARY.json
"""

import argparse
import collections
import datetime
import glob
import json
import os
import re
import subprocess
import sys

ROUND_DIR_RE = re.compile(r"audit-round-(.+)$")

CLOSED_STATUSES = {"FIXED", "VERIFIED", "COMPLETE", "RESOLVED", "CLOSED"}

GATE_RANK = {"GO": 0, "GO_WITH_CONDITIONS": 1, "UNKNOWN": 2, "NO_GO": 3}


def round_label(path):
    m = ROUND_DIR_RE.search(os.path.basename(path.rstrip("/")))
    return m.group(1) if m else os.path.basename(path)


def round_sort_key(label):
    if label.isdigit():
        return (0, int(label), "")
    return (1, 0, label)


def norm_gate(value):
    if value is None:
        return "UNKNOWN"
    s = str(value).strip().lower().replace("-", "_").replace(" ", "_")
    if s in ("go", "pass", "passed", "green"):
        return "GO"
    if s in ("go_with_conditions", "go_with_condition", "conditional_go", "pass_with_conditions"):
        return "GO_WITH_CONDITIONS"
    if s in ("no_go", "nogo", "fail", "failed", "red"):
        return "NO_GO"
    return "UNKNOWN"


def norm_severity_class(value):
    s = str(value or "").strip().lower()
    if s == "critical":
        return "Critical"
    if s == "important":
        return "Important"
    if s in ("minor", "note", "info", "informational"):
        return "Minor"
    return "Unspecified"


def norm_status(value):
    """Map a raw status to the gate-relevant class OPEN / DEFERRED / CLOSED.

    Missing or unrecognised statuses default to OPEN: an unverified finding is
    not closed (audit-director rule 5 requires an explicit status).
    """
    s = str(value or "").strip().upper()
    if s in CLOSED_STATUSES:
        return "CLOSED"
    if s == "DEFERRED":
        return "DEFERRED"
    return "OPEN"


def norm_text(value):
    s = str(value or "").lower()
    s = re.sub(r"[`*_#]", "", s)
    s = re.sub(r"\s+", " ", s).strip().rstrip(".")
    return s


def truncate(value, limit=400):
    s = str(value if value is not None else "")
    return s if len(s) <= limit else s[: limit - 1] + "\u2026"


def load_docs(build_dir):
    docs, parse_errors = [], []
    for path in sorted(glob.glob(os.path.join(build_dir, "audit-round-*", "*.json"))):
        rel = os.path.relpath(path, build_dir)
        label = round_label(os.path.dirname(path))
        doc = {
            "file": rel,
            "round": label,
            "mtime": os.path.getmtime(path),
            "size": os.path.getsize(path),
        }
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            doc["parse"] = "error"
            doc["error"] = str(exc)
            parse_errors.append(doc)
            docs.append(doc)
            continue
        doc["parse"] = "ok"
        doc["data"] = data
        docs.append(doc)
    return docs, parse_errors


def classify(doc):
    data = doc.get("data")
    if not isinstance(data, dict):
        return "non_object"
    if os.path.basename(doc["file"]) == "SUMMARY.json":
        return "round_summary"
    if "group_id" in data:
        return "group_output"
    if "acceptance_criteria" in data and "findings" not in data:
        return "release_signing"
    return "skill_output"


def doc_skill(doc):
    data = doc.get("data") or {}
    if data.get("skill"):
        return data["skill"]
    if data.get("group_id"):
        return "group-" + str(data["group_id"])
    return None


def doc_gate(doc):
    data = doc.get("data") or {}
    for key in ("gate_decision", "gate", "decision", "verdict"):
        if key in data and data[key] is not None:
            return data[key]
    return None


def doc_conditions(doc):
    data = doc.get("data") or {}
    out = []
    for key in ("gate_conditions", "conditions"):
        value = data.get(key)
        if isinstance(value, list):
            out.extend(str(v) for v in value)
    return out


def extract_findings(doc):
    """Normalize the findings of one document into records."""
    data = doc.get("data") or {}
    skill = doc_skill(doc) or "unknown"
    raw = []
    if isinstance(data.get("findings"), list):
        raw.extend(data["findings"])
    if isinstance(data.get("aggregated_findings"), list):
        raw.extend(data["aggregated_findings"])
    out = []
    for idx, item in enumerate(raw):
        if not isinstance(item, dict):
            item = {"finding": str(item)}
        finding = (
            item.get("finding")
            or item.get("description")
            or item.get("issue")
            or item.get("summary")
            or item.get("title")
            or ""
        )
        checklist_item = item.get("checklist_item") or item.get("check") or item.get("item") or ""
        location = item.get("file:line") or item.get("file") or ""
        if location and item.get("line_numbers"):
            location = "%s:%s" % (location, ",".join(str(n) for n in item["line_numbers"]))
        remediation = (
            item.get("remediation")
            or item.get("fix")
            or item.get("recommendation")
            or item.get("recommended_first")
            or ""
        )
        out.append(
            {
                "doc": doc,
                "id": str(item.get("id") or "%s-%d" % (skill, idx + 1)),
                "severity": item.get("severity"),
                "checklist_item": str(checklist_item),
                "finding": str(finding),
                "file:line": str(location),
                "remediation": str(remediation),
                "status": item.get("status"),
            }
        )
    return out


def extract_checklist(doc):
    """Normalize checklist-style evidence: checklist arrays and acceptance_criteria."""
    data = doc.get("data") or {}
    out = []
    checklist = data.get("checklist")
    if isinstance(checklist, list):
        for item in checklist:
            if isinstance(item, dict):
                out.append(
                    {
                        "doc": doc,
                        "item": str(item.get("item", "")),
                        "status": str(item.get("status", "")),
                        "evidence": str(item.get("evidence", "")),
                    }
                )
    criteria = data.get("acceptance_criteria")
    if isinstance(criteria, list):
        for item in criteria:
            if isinstance(item, dict):
                out.append(
                    {
                        "doc": doc,
                        "item": "AC:%s %s" % (item.get("id", ""), item.get("test", "")).strip(),
                        "status": str(item.get("status", "")),
                        "evidence": str(item.get("evidence", "")),
                    }
                )
    return out


def git_head(workspace):
    try:
        return subprocess.check_output(
            ["git", "-C", workspace, "rev-parse", "HEAD"], text=True
        ).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--build-dir", default="build")
    parser.add_argument("--out", default="build/SUMMARY.json")
    parser.add_argument("--model", required=True, help="Exact auditor_model string (AGENTS.md section 11)")
    parser.add_argument("--workspace", default=".")
    args = parser.parse_args()

    build_dir = os.path.abspath(args.build_dir)
    workspace = os.path.abspath(args.workspace)
    docs, parse_errors = load_docs(build_dir)

    for doc in docs:
        doc["kind"] = classify(doc) if doc.get("parse") == "ok" else "unparseable"
        doc["skill"] = doc_skill(doc) if doc.get("parse") == "ok" else None

    docs.sort(key=lambda d: (round_sort_key(d["round"]), d["file"]))

    # ------------------------------------------------------------------ step 1
    inputs = []
    for doc in docs:
        data = doc.get("data") or {}
        inputs.append(
            {
                "file": doc["file"],
                "round": doc["round"],
                "kind": doc["kind"],
                "skill": doc.get("skill"),
                "gate": doc_gate(doc) if doc.get("parse") == "ok" else None,
                "findings": len(extract_findings(doc)) if doc.get("parse") == "ok" else None,
                "auditor_model": data.get("auditor_model") if doc.get("parse") == "ok" else None,
                "parse": doc.get("parse"),
                "error": doc.get("error"),
            }
        )

    # ------------------------------------------------------------------ step 2
    model_usage = collections.OrderedDict()
    missing_model = []
    placeholder_model = []
    for doc in docs:
        if doc.get("parse") != "ok":
            continue
        model = (doc.get("data") or {}).get("auditor_model")
        if not model:
            missing_model.append(doc["file"])
            continue
        if "<" in str(model) or "placeholder" in str(model).lower():
            placeholder_model.append(doc["file"])
        bucket = model_usage.setdefault(str(model), {"count": 0, "files": []})
        bucket["count"] += 1
        bucket["files"].append(doc["file"])
    model_verification = {
        "required_by": "AGENTS.md section 11 / audit-director rule 2",
        "parsed_documents": sum(1 for d in docs if d.get("parse") == "ok"),
        "unparseable_documents": [d["file"] for d in parse_errors],
        "documents_missing_auditor_model": missing_model,
        "documents_with_placeholder_model": placeholder_model,
        "distinct_models": model_usage,
        "status": "PASS"
        if not missing_model and not placeholder_model
        else "FAIL",
    }

    # ------------------------------------------------------------------ step 3
    baseline_records, baseline_issues = [], []
    for doc in docs:
        if doc.get("parse") != "ok":
            continue
        data = doc.get("data") or {}
        baseline = data.get("baseline_commit")
        post = data.get("post_commit")
        if not baseline and not post:
            continue
        record = {
            "file": doc["file"],
            "role": "dispatcher" if doc["kind"] == "round_summary" else "auditor",
            "baseline_commit": baseline,
            "post_commit": post,
            "equal": bool(baseline and post and baseline == post),
        }
        baseline_records.append(record)
        if not post:
            baseline_issues.append(
                {
                    "file": doc["file"],
                    "issue": "post_commit missing: cannot verify the auditor made no commit",
                    "baseline_commit": baseline,
                    "severity": "Minor",
                }
            )
        elif baseline and post and baseline != post and record["role"] == "auditor":
            baseline_issues.append(
                {
                    "file": doc["file"],
                    "issue": "auditor baseline != post_commit: possible auditor commit or stale baseline",
                    "baseline_commit": baseline,
                    "post_commit": post,
                    "severity": "Important",
                }
            )
    baseline_verification = {
        "pairs_checked": len(baseline_records),
        "equal_pairs": sum(1 for r in baseline_records if r["equal"]),
        "issues": baseline_issues,
        "auditor_commits_detected": "REQUIRES_VERIFICATION" if any(
            i["severity"] == "Important" for i in baseline_issues
        ) else "NONE",
        "status": "PASS" if not baseline_issues else "REQUIRES_VERIFICATION",
        "records": baseline_records,
    }

    # ------------------------------------------------------------------ step 4
    all_findings = []
    for doc in docs:
        if doc.get("parse") != "ok":
            continue
        all_findings.extend(extract_findings(doc))

    # Group by (source skill, severity class, normalized text).
    clusters = collections.OrderedDict()
    for finding in all_findings:
        doc = finding["doc"]
        origin = "round_summary" if doc["kind"] == "round_summary" else (
            "group_output" if doc["kind"] == "group_output" else "skill_output"
        )
        sev_class = norm_severity_class(finding["severity"])
        text_key = norm_text(finding["finding"]) or norm_text(finding["checklist_item"]) or finding["file:line"]
        key = (finding["doc"].get("skill") or "unknown", sev_class, text_key)
        cluster = clusters.get(key)
        if cluster is None:
            cluster = {
                "id": None,
                "source_skill": finding["doc"].get("skill") or "unknown",
                "severity_class": sev_class,
                "checklist_item": finding["checklist_item"],
                "finding": finding["finding"],
                "file:line": finding["file:line"],
                "remediation": finding["remediation"],
                "occurrences": [],
            }
            clusters[key] = cluster
        cluster["occurrences"].append(
            {
                "round": doc["round"],
                "file": doc["file"],
                "id": finding["id"],
                "origin": origin,
                "severity": finding["severity"],
                "status": finding["status"],
            }
        )

    aggregated_findings = []
    for idx, cluster in enumerate(clusters.values()):
        occurrences = cluster["occurrences"]
        # Latest occurrence wins for the current status (OPEN -> FIXED -> VERIFIED).
        latest = occurrences[-1]
        current_status = norm_status(latest["status"])
        raw_statuses = [str(o["status"]).upper() for o in occurrences if o["status"] is not None]
        aggregated_findings.append(
            {
                "id": "ADM-%04d" % (idx + 1),
                "severity": cluster["severity_class"],
                "source_skill": cluster["source_skill"],
                "checklist_item": cluster["checklist_item"],
                "finding": cluster["finding"],
                "file:line": cluster["file:line"],
                "remediation": cluster["remediation"],
                "status": current_status,
                "status_current_raw": latest["status"],
                "latest_round": latest["round"],
                "latest_file": latest["file"],
                "first_round": occurrences[0]["round"],
                "occurrence_count": len(occurrences),
                "ever_open": any(norm_status(o["status"]) == "OPEN" for o in occurrences),
                "raw_statuses_seen": sorted(set(raw_statuses)),
                "occurrences": occurrences,
            }
        )

    severity_raw = collections.Counter()
    severity_class = collections.Counter()
    for finding in all_findings:
        severity_raw[str(finding["severity"])] += 1
        severity_class[norm_severity_class(finding["severity"])] += 1

    current_state = collections.Counter()
    for entry in aggregated_findings:
        current_state[(entry["severity"], entry["status"])] += 1

    open_critical = [e for e in aggregated_findings if e["severity"] == "Critical" and e["status"] == "OPEN"]
    open_important = [e for e in aggregated_findings if e["severity"] == "Important" and e["status"] == "OPEN"]

    # ------------------------------------------------------------------ step 5
    round_rollups = []
    for label in sorted({d["round"] for d in docs}, key=round_sort_key):
        rdocs = [d for d in docs if d["round"] == label]
        parsed = [d for d in rdocs if d.get("parse") == "ok"]
        summaries = [d for d in parsed if d["kind"] == "round_summary"]
        primaries = [d for d in parsed if d["kind"] != "round_summary"]
        summary = summaries[-1] if summaries else None

        skills = []
        for d in primaries:
            s = d.get("skill")
            if s and s not in skills:
                skills.append(s)
        if summary:
            data = summary["data"]
            for s in data.get("skills_run") or data.get("audits_performed") or []:
                if s not in skills:
                    skills.append(s)

        member_gates = [norm_gate(doc_gate(d)) for d in primaries if doc_gate(d) is not None]
        member_worst = max(member_gates, key=lambda g: GATE_RANK[g]) if member_gates else None
        summary_gate = norm_gate(doc_gate(summary)) if summary else None

        primary_findings = sum(len(extract_findings(d)) for d in primaries)
        summary_findings = len(extract_findings(summary)) if summary else 0
        rollup_sev = collections.Counter()
        for d in primaries:
            for f in extract_findings(d):
                rollup_sev[norm_severity_class(f["severity"])] += 1

        rollup = {
            "round": label,
            "files": len(rdocs),
            "parsed": len(parsed),
            "unparseable": [d["file"] for d in rdocs if d.get("parse") != "ok"],
            "skills": skills,
            "skill_runs": len(primaries),
            "summary_file": summary["file"] if summary else None,
            "summary_gate": summary_gate,
            "member_gate_worst": member_worst,
            "effective_gate": summary_gate or member_worst or "UNKNOWN",
            "gate_conflict": bool(
                summary_gate and member_worst and GATE_RANK[member_worst] > GATE_RANK[summary_gate]
            ),
            "primary_findings": primary_findings,
            "primary_findings_by_severity": dict(rollup_sev),
            "summary_aggregated_findings": summary_findings,
            "summary_coverage_ratio": round(summary_findings / primary_findings, 3) if primary_findings else None,
            "baseline_commit": (summary["data"].get("baseline_commit") if summary else None),
            "post_commit": (summary["data"].get("post_commit") if summary else None),
            "gate_conditions": len(doc_conditions(summary)) if summary else 0,
            "next_round": (summary["data"].get("next_round") if summary else None),
            "timestamp": (summary["data"].get("timestamp") if summary else None),
        }
        round_rollups.append(rollup)

    effective_gates = [r["effective_gate"] for r in round_rollups]
    overall_gate = max(effective_gates, key=lambda g: GATE_RANK[g]) if effective_gates else "UNKNOWN"

    # Current blocking conditions: the latest round SUMMARY plus the latest
    # production-readiness and verification outputs.
    latest_summary = None
    for rollup in round_rollups:
        if rollup["summary_file"]:
            doc = next(d for d in docs if d["file"] == rollup["summary_file"])
            if latest_summary is None or doc["mtime"] > latest_summary["mtime"]:
                latest_summary = doc
    condition_sources = []
    if latest_summary:
        condition_sources.append(latest_summary)
    for skill in ("production-readiness-gate", "verification-before-completion"):
        candidates = [d for d in docs if d.get("parse") == "ok" and d.get("skill") == skill]
        if candidates:
            condition_sources.append(max(candidates, key=lambda d: d["mtime"]))
    gate_conditions, seen_conditions = [], set()
    for doc in condition_sources:
        for condition in doc_conditions(doc):
            if condition not in seen_conditions:
                seen_conditions.add(condition)
                gate_conditions.append(condition)

    # Not-covered items across all documents.
    not_covered = collections.Counter()
    for doc in docs:
        if doc.get("parse") != "ok":
            continue
        for item in (doc.get("data") or {}).get("not_covered") or []:
            not_covered[str(item)] += 1
    not_covered_items = [
        {"item": item, "reported_by": count} for item, count in not_covered.most_common()
    ]

    # Checklist aggregation.
    checklist_entries = []
    for doc in docs:
        if doc.get("parse") == "ok":
            checklist_entries.extend(extract_checklist(doc))
    checklist_totals = collections.Counter(str(e["status"]).upper() for e in checklist_entries)
    checklist_failures = [
        {
            "file": e["doc"]["file"],
            "item": e["item"],
            "status": e["status"],
            "evidence": truncate(e["evidence"], 300),
        }
        for e in checklist_entries
        if str(e["status"]).upper() in ("FAIL", "FAILED")
    ]

    # Schema deviations.
    required = ["skill", "auditor_model", "findings", "baseline_commit", "post_commit", "timestamp"]
    deviations = collections.OrderedDict()
    for field in required:
        deviations[field] = []
    for doc in docs:
        if doc.get("parse") != "ok":
            continue
        data = doc["data"]
        for field in required:
            present = field in data and data[field] is not None
            if field == "findings" and not present:
                present = "aggregated_findings" in data or "acceptance_criteria" in data
            if not present:
                deviations[field].append(doc["file"])
    schema_deviations = {
        "required_fields": required,
        "note": "findings is satisfied by aggregated_findings or acceptance_criteria where used instead",
        "missing_by_field": {k: {"count": len(v), "files": v} for k, v in deviations.items()},
    }

    # Director-level process findings discovered while aggregating.
    process_findings = []
    for doc in parse_errors:
        process_findings.append(
            {
                "severity": "Important",
                "source_skill": "audit-director",
                "checklist_item": "aggregation-input-integrity",
                "finding": "Malformed JSON cannot be aggregated: %s (%s)" % (doc["file"], doc["error"]),
                "file:line": doc["file"],
                "remediation": "Repair the JSON syntax, revalidate, and re-aggregate the round.",
                "status": "OPEN",
            }
        )
    for issue in baseline_issues:
        process_findings.append(
            {
                "severity": issue["severity"],
                "source_skill": "audit-director",
                "checklist_item": "baseline-discipline",
                "finding": "%s: %s" % (issue["file"], issue["issue"]),
                "file:line": issue["file"],
                "remediation": "Confirm no auditor commit occurred; re-record the baseline for the next round.",
                "status": "OPEN",
            }
        )
    if len(model_usage) > 1:
        process_findings.append(
            {
                "severity": "Minor",
                "source_skill": "audit-director",
                "checklist_item": "auditor-model-exactness",
                "finding": "%d distinct auditor_model strings appear across outputs; AGENTS.md section 11 requires the exact model string" % len(model_usage),
                "file:line": "build/audit-round-*/*.json",
                "remediation": "Confirm each string names a real model; standardize the canonical provider/model form.",
                "status": "OPEN",
            }
        )
    missing_status = sum(1 for f in all_findings if f["status"] is None)
    if missing_status:
        process_findings.append(
            {
                "severity": "Important",
                "source_skill": "audit-director",
                "checklist_item": "findings-tracked-to-resolution",
                "finding": "%d of %d raw findings carry no status field, so OPEN/FIXED/VERIFIED tracking is incomplete" % (missing_status, len(all_findings)),
                "file:line": "build/audit-round-*/*.json",
                "remediation": "Add an explicit status to every finding and carry prior statuses forward on re-runs.",
                "status": "OPEN",
            }
        )
    out_of_vocab = {k: v for k, v in severity_raw.items() if k not in ("Critical", "Important", "Minor")}
    if out_of_vocab:
        process_findings.append(
            {
                "severity": "Minor",
                "source_skill": "audit-director",
                "checklist_item": "severity-vocabulary",
                "finding": "Severity values outside Critical|Important|Minor: %s" % json.dumps(out_of_vocab, sort_keys=True),
                "file:line": "build/audit-round-*/*.json",
                "remediation": "Normalize severities to the spec vocabulary; keep notes in a note field.",
                "status": "OPEN",
            }
        )
    for rollup in round_rollups:
        if rollup["summary_file"] and rollup["summary_coverage_ratio"] is not None and rollup["summary_coverage_ratio"] < 0.5:
            process_findings.append(
                {
                    "severity": "Important",
                    "source_skill": "audit-director",
                    "checklist_item": "round-summary-coverage",
                    "finding": "Round %s SUMMARY aggregates %d findings but member outputs contain %d (ratio %.2f)"
                    % (rollup["round"], rollup["summary_aggregated_findings"], rollup["primary_findings"], rollup["summary_coverage_ratio"]),
                    "file:line": rollup["summary_file"],
                    "remediation": "Re-run the round aggregation so every member finding is carried into SUMMARY.json.",
                    "status": "OPEN",
                }
            )
    for pf in process_findings:
        pf["origin"] = "audit_director"

    # Merge director process findings into the aggregated list.
    start = len(aggregated_findings)
    for i, pf in enumerate(process_findings):
        entry = {
            "id": "ADM-%04d" % (start + i + 1),
            "severity": pf["severity"],
            "source_skill": pf["source_skill"],
            "checklist_item": pf["checklist_item"],
            "finding": pf["finding"],
            "file:line": pf["file:line"],
            "remediation": pf["remediation"],
            "status": pf["status"],
            "status_current_raw": pf["status"],
            "latest_round": None,
            "latest_file": None,
            "first_round": None,
            "occurrence_count": 1,
            "ever_open": True,
            "raw_statuses_seen": [pf["status"]],
            "occurrences": [],
            "origin": "audit_director",
        }
        aggregated_findings.append(entry)
        open_critical_count = 0  # recount below
    open_critical = [e for e in aggregated_findings if e["severity"] == "Critical" and e["status"] == "OPEN"]
    open_important = [e for e in aggregated_findings if e["severity"] == "Important" and e["status"] == "OPEN"]

    skills_run = []
    for doc in docs:
        s = doc.get("skill")
        if s and s not in skills_run:
            skills_run.append(s)

    head = git_head(workspace)
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    next_round = max([int(r["round"]) for r in round_rollups if str(r["round"]).isdigit()] or [0]) + 1
    top_open_skills = collections.Counter(e["source_skill"] for e in open_critical).most_common(10)

    summary = {
        # ---- audit-director required fields ----------------------------------
        "skill": "audit-director",
        "auditor_model": args.model,
        "round": next_round - 1,
        "skills_run": skills_run,
        "baseline_commit": head,
        "post_commit": head,
        "aggregated_findings": aggregated_findings,
        "gate_decision": overall_gate,
        "gate_conditions": gate_conditions,
        "next_round": next_round,
        "timestamp": now,
        # ---- aggregation context --------------------------------------------
        "scope": "master summary over all audit rounds in %s" % os.path.relpath(build_dir, workspace),
        "rounds_covered": [r["round"] for r in round_rollups],
        "aggregation_steps": [
            {
                "step": 1,
                "name": "Collect JSONs",
                "status": "DONE_WITH_GAPS" if parse_errors else "DONE",
                "detail": "%d files collected; %d parsed; %d unparseable (%s)"
                % (len(docs), len(docs) - len(parse_errors), len(parse_errors), ", ".join(d["file"] for d in parse_errors) or "none"),
            },
            {
                "step": 2,
                "name": "Verify auditor_model",
                "status": model_verification["status"],
                "detail": "%d parsed documents; %d missing; %d placeholder; %d distinct model strings"
                % (
                    model_verification["parsed_documents"],
                    len(missing_model),
                    len(placeholder_model),
                    len(model_usage),
                ),
            },
            {
                "step": 3,
                "name": "Verify baselines",
                "status": baseline_verification["status"],
                "detail": "%d baseline pairs; %d equal; %d issues; auditor commits: %s"
                % (
                    baseline_verification["pairs_checked"],
                    baseline_verification["equal_pairs"],
                    len(baseline_issues),
                    baseline_verification["auditor_commits_detected"],
                ),
            },
            {
                "step": 4,
                "name": "Aggregate findings",
                "status": "DONE",
                "detail": "%d raw findings grouped into %d entries; %d Critical / %d Important / %d Minor / %d Unspecified raw"
                % (
                    len(all_findings),
                    len(aggregated_findings),
                    severity_class["Critical"],
                    severity_class["Important"],
                    severity_class["Minor"],
                    severity_class["Unspecified"],
                ),
            },
            {
                "step": 5,
                "name": "Gate decision",
                "status": "DONE",
                "detail": "overall %s from %d round gates; %d OPEN Critical, %d OPEN Important entries"
                % (overall_gate, len(round_rollups), len(open_critical), len(open_important)),
            },
            {"step": 6, "name": "Publish summary", "status": "DONE", "detail": "this document"},
        ],
        "input_inventory": inputs,
        "auditor_model_verification": model_verification,
        "baseline_verification": baseline_verification,
        # ---- aggregated evidence --------------------------------------------
        "severity_totals": {
            "raw": dict(severity_raw),
            "class": dict(severity_class),
            "note": "class maps Note/Info to Minor and anything outside the spec vocabulary to Unspecified",
        },
        "current_state_totals": [
            {"severity": sev, "status": status, "entries": count}
            for (sev, status), count in sorted(current_state.items())
        ],
        "open_findings_by_skill": {
            "Critical": dict(collections.Counter(e["source_skill"] for e in open_critical).most_common()),
            "Important": dict(collections.Counter(e["source_skill"] for e in open_important).most_common()),
        },
        "round_rollups": round_rollups,
        "gate_matrix": {
            "per_round": {r["round"]: r["effective_gate"] for r in round_rollups},
            "overall": overall_gate,
            "rule": "worst gate wins; NO_GO > UNKNOWN > GO_WITH_CONDITIONS > GO",
        },
        "checklist_totals": dict(checklist_totals),
        "checklist_failures": checklist_failures,
        "not_covered_items": not_covered_items,
        "schema_deviations": schema_deviations,
        "next_round_plan": [
            "Repair the %d OPEN Critical and %d OPEN Important aggregated findings; start with %s."
            % (
                len(open_critical),
                len(open_important),
                ", ".join("%s (%d)" % (s, n) for s, n in top_open_skills[:5]) or "no Critical entries",
            ),
            "Run one skill per audit round (audit-director rule 1) for every skill whose findings changed; re-aggregate after each.",
            "Keep Gate G1 NO_GO until every Critical/Important finding is FIXED or VERIFIED, no auditor commits are detected, and the Gate G1 evidence exists.",
        ],
        "aggregation_rules": {
            "grouping": "(source skill, severity class, normalized finding text); the first text wins as the cluster label",
            "status_semantics": "the latest occurrence decides the current status; a missing or unknown status counts as OPEN",
            "severity_semantics": "an entry keeps the maximum severity class ever reported; per-occurrence severities are in occurrences",
            "ordering": "rounds sort numerically, then named rounds alphabetically; files sort naturally inside a round",
            "round_currentness": "round_rollups.effective_gate uses the round SUMMARY gate when present, else the worst member gate",
        },
    }

    out_path = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    print("wrote %s (%d bytes)" % (out_path, os.path.getsize(out_path)))
    print("documents: %d | parsed: %d | parse errors: %d" % (len(docs), len(docs) - len(parse_errors), len(parse_errors)))
    print("raw findings: %d | grouped entries: %d" % (len(all_findings), len(aggregated_findings)))
    print("severity class: %s" % dict(severity_class))
    print("overall gate: %s" % overall_gate)
    print("open Critical entries: %d | open Important entries: %d" % (len(open_critical), len(open_important)))


if __name__ == "__main__":
    sys.exit(main())
