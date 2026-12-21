#!/usr/bin/env python3
"""Read exported tester reports from GitHub issues into a cycle-matched local triage queue."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from triage_model import (
    REPORT_FIELDS, TRIAGE_RECOMMENDATIONS, CONFIDENCE_LEVELS, DECISIONS, DEVICE_MATCHES,
    SECOND_PASS_DEPTHS, UAT_ALIGNMENTS, VALIDATION_RESULTS, VALUE_RECOMMENDATIONS,
    WORKFLOW_STATUSES, build_issue,
)
from update_triage_queue import atomic_write, read_queue, validate_queue, write_queue, write_views
from cycle_runs import historical_issue, identity, infer_legacy_cycle, load_index, prepare_run, publish_run

DEFAULT_REPO = os.environ.get("TEST_REPORT_REPO")


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def local_path(root: Path, value: str) -> Path:
    path = (root / value).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"Evidence path is outside the project: {value}")
    return path


def decode_pages(text: str) -> list[dict]:
    decoder = json.JSONDecoder()
    issues = []
    while text.strip():
        value, offset = decoder.raw_decode(text.lstrip())
        text = text.lstrip()[offset:]
        if isinstance(value, list):
            issues.extend(value)
        elif isinstance(value, dict) and isinstance(value.get("issues"), list):
            issues.extend(value["issues"])
        elif isinstance(value, dict) and isinstance(value.get("issue"), dict):
            issues.append(value["issue"])
        else:
            raise ValueError("Expected a GitHub issue array, paginated arrays, or an issue delivery.")
    if any(not isinstance(issue, dict) for issue in issues):
        raise ValueError("Every GitHub issue must be an object.")
    return issues


def fetch_issues(repo: str) -> list[dict]:
    result = subprocess.run(["gh", "api", "--paginate", f"repos/{repo}/issues?state=all&per_page=100"],
                            capture_output=True, text=True)
    if result.returncode:
        raise ValueError(f"GitHub read failed; queue left unchanged: {result.stderr.strip()}")
    return decode_pages(result.stdout)


def sections(body: str) -> dict[str, str]:
    result = {}
    pieces = re.split(r"(?m)^\s*----\s+(.+?)\s+----\s*$", body)
    result["PREAMBLE"] = pieces[0]
    for index in range(1, len(pieces), 2):
        heading = pieces[index].strip().upper()
        if heading in result:
            raise ValueError(f"Repeated export section: {heading}")
        result[heading] = pieces[index + 1].strip()
    return result


def vendor_section(part: dict[str, str], name: str) -> str:
    """Find a section by name, allowing one leading word such as REPORT or a platform's own name."""
    matches = [value for heading, value in part.items() if re.fullmatch(r"(?:\S+ )?" + re.escape(name), heading)]
    if len(matches) > 1:
        raise ValueError(f"Ambiguous export section: {name}")
    return matches[0] if matches else ""


def fields(text: str, names: list[str]) -> dict[str, str]:
    pattern = r"(?mi)^\s*(?:\w+ (?=Issue/Bug ID))?(" + "|".join(re.escape(name) for name in names) + r"):\s*"
    matches = list(re.finditer(pattern, text))
    values = {}
    for index, match in enumerate(matches):
        key = match[1].casefold()
        if key in values:
            raise ValueError(f"Repeated export field: {match[1]}")
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        values[key] = text[match.end():end].strip()
    return values


def test_id_key(value: str) -> str:
    """Compare harmless test-ID formatting variants without guessing a test section."""
    value = value.strip().casefold()
    match = re.fullmatch(r"([a-z]+)[\s_-]*(\d+)", value)
    return f"{match[1]}:{int(match[2])}" if match else value


def parse_report(raw: dict, repo: str) -> dict:
    number = raw.get("number")
    if isinstance(number, bool) or not isinstance(number, int) or number < 1:
        raise ValueError("Missing or invalid GitHub issue number.")
    url = raw.get("html_url") or raw.get("url") or f"https://github.com/{repo}/issues/{number}"
    if url.rstrip("/") != f"https://github.com/{repo}/issues/{number}":
        raise ValueError("GitHub issue URL does not match the requested repository/number.")
    body = raw.get("body") or ""
    if not isinstance(body, str) or not isinstance(raw.get("title"), str):
        raise ValueError("Issue title and body must be text.")
    part = sections(body)
    properties = fields(vendor_section(part, "PROPERTIES"), ["Issue/Bug ID", "Title", "Status", "Type",
                        "Frequency", "Severity", "Product (Build)", "Product", "Build", "Test Cycle", "Test Cycle ID", "Test Cycle URL", "Component"])
    issue_id = properties.get("issue/bug id", "")
    source_match = re.search(r"https://[^\s/]+/(?:[^\s/]+/)*products/(\d+)/(?:[a-z]+-)?issues/(\d+)(?:\b|/)", part["PREAMBLE"])
    if not source_match or not issue_id.isdigit():
        raise ValueError("Missing structured report ID or original issue link (connector tests are not intake reports).")
    if source_match[2] != issue_id:
        raise ValueError("exported body ID conflicts with its original issue link.")
    if re.search(r"\[(?:test|test bug)\b", raw["title"], re.I):
        raise ValueError("Connector test/placeholder issue.")
    action = fields(part.get("ACTION DETAILS", ""), ["Action Performed", "Expected Result", "Actual Result", "Additional Info", "Error Code/Message"])
    custom_section = next((value for key, value in part.items() if re.fullmatch(r"(?:\d+ )?CUSTOM FIELDS", key)), "")
    custom = fields(custom_section, ["Device/OS", "URL", "Country", "Test case Step ID", "Browser", "Browser Version", "Date and Time", "Reproducibility"])
    product_build = properties.get("product (build)", "")
    build_match = re.fullmatch(r"(.*?)\s*\(([^()]*)\)\s*", product_build)
    product = properties.get("product") or (build_match[1].strip() if build_match else product_build)
    build = properties.get("build") or (build_match[2].strip() if build_match else "")
    cycle_name = properties.get("test cycle", "")
    linked_cycle_ids = set(re.findall(r"/testcycles/(\d+)(?:/|\b)", body))
    explicit_cycle_id = properties.get("test cycle id", "")
    if explicit_cycle_id and not explicit_cycle_id.isdigit():
        raise ValueError("Invalid structured test-platform cycle ID.")
    if len(linked_cycle_ids) > 1 or (explicit_cycle_id and linked_cycle_ids and linked_cycle_ids != {explicit_cycle_id}):
        raise ValueError("Conflicting test cycle identifiers; cannot route this report safely.")
    cycle_id = explicit_cycle_id or (next(iter(linked_cycle_ids)) if linked_cycle_ids else "")
    if not cycle_name or not build:
        raise ValueError("Missing test cycle or build; cannot route this report safely.")
    reproductions = next((value for key, value in part.items() if re.fullmatch(r"\d+ COMMUNITY REPRODUCTIONS", key)), "")
    attachment_text = vendor_section(part, "ATTACHMENT(S)")
    environment_text = part.get("ENVIRONMENT", "")
    message_start = re.search(r"(?m)^\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}(?:\.\d+)?:", environment_text)
    environment = environment_text[:message_start.start()].strip() if message_start else environment_text
    messages = environment_text[message_start.start():].strip() if message_start else ""
    reported_id = custom.get("test case step id", "")
    if not reported_id:
        match = re.match(r"([A-Za-z][A-Za-z0-9_]*-\d+)\b", raw["title"])
        reported_id = match[1] if match else ""
    tester_report = {field: "" for field in REPORT_FIELDS}
    tester_report.update({"triage_status": properties.get("status", ""), "severity": properties.get("severity", ""),
                     "issue_type": properties.get("type", ""), "component": properties.get("component", ""),
                     "frequency": properties.get("frequency", ""), "product": product, "build": build,
                     "test_cycle": cycle_name, "test_cycle_id": cycle_id,
                     "action_performed": action.get("action performed", ""), "expected_result": action.get("expected result", ""),
                     "actual_result": action.get("actual result", ""), "error_message": action.get("error code/message", ""),
                     "environment": environment, "attachments": attachment_text,
                     "additional_environment_info": action.get("additional info", ""),
                     "reproducibility": custom.get("reproducibility", ""),
                     "observed_at": custom.get("date and time", ""),
                     "community_reproductions": reproductions, "device_os": custom.get("device/os", ""),
                     "browser": custom.get("browser", ""), "browser_version": custom.get("browser version", ""),
                     "country": custom.get("country", ""),
                     "test_case_step_id": reported_id, "url": custom.get("url", ""), "source": "GitHub issue export"})
    return {"id": issue_id, "title": raw["title"], "tester_report": tester_report, "product_id": source_match[1],
            "report_url": source_match[0], "github": {"repository": repo, "number": number, "url": url,
            "state": str(raw.get("state", "open")).lower(), "state_reason": raw.get("state_reason"),
            "updated_at": raw.get("updated_at") or raw.get("updatedAt") or "",
            "labels": [label.get("name", "") if isinstance(label, dict) else label for label in raw.get("labels", [])],
            "source_fingerprint": digest({"title": raw["title"], "body": body, "updated_at": raw.get("updated_at") or raw.get("updatedAt")})},
            "source_fields": {"github_body": body, "report_url": source_match[0], "custom_fields": custom,
                              "exported_messages": messages,
                              "team_lead_recommendation": vendor_section(part, "TEAM LEAD RECOMMENDATION")}}


def match_uat(report: dict, root: Path, registry: dict, cycle_filter: str | None) -> dict:
    matches = []
    for entry in registry.get("cycles", []):
        cycle = entry["cycle"]
        if cycle_filter and cycle["id"] != cycle_filter:
            continue
        if cycle["product_id"] != report["product_id"] or cycle["build"] != report["tester_report"]["build"]:
            continue
        reported_cycle_id = report["tester_report"].get("test_cycle_id")
        if reported_cycle_id:
            if cycle["id"] != reported_cycle_id:
                continue
        if cycle["name"] != report["tester_report"]["test_cycle"]:
            continue
        matches.append(entry)
    if len(matches) != 1:
        raise ValueError(f"Expected one registered cycle; found {len(matches)}. Register the issued UAT, not the latest version.")
    entry = matches[0]
    candidates = []
    drift = []
    manifests = []
    for reference in entry["uat_manifests"]:
        path = local_path(root, reference["path"])
        if not path.is_file() or file_hash(path) != reference["sha256"]:
            raise ValueError("Registered UAT manifest is missing or has changed.")
        manifest = json.loads(path.read_text(encoding="utf-8"))
        if manifest.get("schema_version") != 1 or manifest["project"]["id"] != entry["project_id"]:
            raise ValueError("Manifest schema/project conflicts with cycle registration.")
        workbook = local_path(root, manifest["workbook"]["path"])
        if (manifest["workbook"]["path"] != reference["workbook_path"] or
            manifest["workbook"]["sha256"] != reference["workbook_sha256"] or not workbook.is_file() or
            file_hash(workbook) != reference["workbook_sha256"]):
            raise ValueError("Issued workbook is missing or has changed.")
        manifests.append({**reference, "version": manifest["workbook"]["version"]})
        for source in manifest.get("code", {}).get("files", []):
            code_path = local_path(root, source["path"])
            if not code_path.is_file() or file_hash(code_path) != source["sha256"]:
                drift.append(source["path"])
        for test in manifest["tests"]:
            if test_id_key(test["id"]) == test_id_key(report["tester_report"]["test_case_step_id"]):
                candidates.append({"manifest_path": reference["path"], "manifest_sha256": reference["sha256"],
                                   "workbook_version": manifest["workbook"]["version"], "test": test,
                                   "test_id_match": "exact" if test["id"].casefold() == report["tester_report"]["test_case_step_id"].casefold() else "format_normalized"})
    status = "matched" if len(candidates) == 1 else "ambiguous_step" if candidates else "step_not_found"
    return {"status": status, "project_id": entry["project_id"], "cycle_id": entry["cycle"]["id"],
            "registry_path": "UAT Files/Test Cycles/cycles.json", "manifests": manifests, "candidates": candidates,
            "code_drift": sorted(set(drift))}


def allowed_values() -> dict:
    return {"decision": DECISIONS, "workflow_status": WORKFLOW_STATUSES,
            "triage_recommendation": TRIAGE_RECOMMENDATIONS, "value_recommendation": VALUE_RECOMMENDATIONS,
            "uat_alignment": UAT_ALIGNMENTS, "confidence": CONFIDENCE_LEVELS, "second_pass_depth": SECOND_PASS_DEPTHS,
            "validation_result": VALIDATION_RESULTS, "device_match": DEVICE_MATCHES}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=DEFAULT_REPO)
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--cycle-id", help="Select an actual registered test-platform cycle ID")
    parser.add_argument("--input-json", type=Path, help="Saved GitHub REST/gh issue list or webhook delivery")
    parser.add_argument("--new-run", action="store_true", help="Force the next local cycle folder, even for the same test cycle")
    parser.add_argument("--issue-id", action="append", help="Explicit issue membership for a retest round; repeat for every issue")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--discover", action="store_true", help="Read-only cycle inventory; no queues, UAT selection or report bodies")
    modes.add_argument("--dry-run", action="store_true", help="Check registered routing and UAT evidence without writing any files")
    parser.add_argument("--build", help="Exact build filter for --discover only; never authorizes an import")
    args = parser.parse_args()
    if args.build and not args.discover:
        parser.error("--build is only a discovery filter. Imports require a registered cycle.")
    if args.discover and (args.cycle_id or args.issue_id or args.new_run):
        parser.error("Discovery cannot select or create a triage run.")
    if not args.repo:
        parser.error("configure TEST_REPORT_REPO or supply --repo owner/repository")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", args.repo):
        raise ValueError("Use an owner/repository name.")
    root = args.project_root.expanduser().resolve()
    cycles_root = root / "UAT Files" / "Test Cycles"
    raw = decode_pages(args.input_json.expanduser().read_text(encoding="utf-8")) if args.input_json else fetch_issues(args.repo)
    raw = sorted(raw, key=lambda issue: issue.get("number", 0))
    if args.discover:
        groups = {}
        blocked = []
        for issue in raw:
            if "pull_request" in issue:
                continue
            try:
                report = parse_report(issue, args.repo)
            except ValueError as error:
                blocked.append({"github_number": issue.get("number"), "reason": str(error)})
                continue
            a = report["tester_report"]
            if args.build and a["build"] != args.build:
                continue
            key = (report["product_id"], a["build"], a["test_cycle"], a["test_cycle_id"])
            group = groups.setdefault(key, {"product_id": key[0], "build": key[1], "cycle_name": key[2],
                                           "cycle_id": key[3], "open": [], "closed": []})
            group["open" if report["github"]["state"] == "open" else "closed"].append(issue["number"])
        print(json.dumps({"status": "discovered", "repository": args.repo, "cycles": list(groups.values()),
                          "blocked": blocked, "writes": False}, indent=2))
        return 0
    registry_path = cycles_root / "cycles.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8")) if registry_path.exists() else {"schema_version": 1, "cycles": []}
    if registry.get("schema_version") != 1:
        raise ValueError("Unsupported cycle registry schema.")
    index = load_index(cycles_root)
    parsed = []
    excluded = []
    unresolved = []
    candidates = {}
    for issue in raw:
        if "pull_request" in issue:
            continue
        try:
            report = parse_report(issue, args.repo)
        except ValueError as error:
            excluded.append({"github_number": issue.get("number"), "reason": str(error)})
            continue
        parsed.append(report)
        try:
            link = match_uat(report, root, registry, None)
            entry = next(entry for entry in registry["cycles"] if str(entry["cycle"]["id"]) == str(link["cycle_id"]))
            candidates[identity(entry["cycle"])] = entry["cycle"]
            report["origin_link"] = link
        except (ValueError, KeyError, OSError) as error:
            unresolved.append({"github_number": issue.get("number"), "report_id": report["id"], "reason": str(error),
                               "cycle_id": report["tester_report"].get("test_cycle_id", ""), "cycle_name": report["tester_report"]["test_cycle"],
                               "product_id": report["product_id"], "build": report["tester_report"]["build"]})
    active = next((entry for entry in index["runs"] if entry["name"] == index.get("active_cycle")), None)
    if args.cycle_id:
        choices = [entry["cycle"] for entry in registry["cycles"] if str(entry["cycle"]["id"]) == args.cycle_id]
    else:
        seen = {identity(entry["cycle"]) for entry in index["runs"]}
        legacy = cycles_root / "triage.json"
        if not active and legacy.exists():
            seen.add(identity(infer_legacy_cycle(read_queue(legacy), registry)))
        unseen = [cycle for key, cycle in candidates.items() if key not in seen]
        choices = unseen if unseen else [active["cycle"]] if active else list(candidates.values())
    unregistered = [item for item in unresolved if any(entry["cycle"]["product_id"] == item["product_id"] and
                    entry["cycle"]["build"] == item["build"] for entry in registry["cycles"])]
    if len(choices) != 1 or (unregistered and not args.cycle_id):
        # Intake requiring a cycle decision cannot reset or alter the active dashboard.
        # An unbound development directory must not accumulate every project's reports.
        scoped_numbers = {report["github"]["number"] for report in parsed if any(
            entry["cycle"]["product_id"] == report["product_id"] and
            entry["cycle"]["build"] == report["tester_report"]["build"] for entry in registry["cycles"])}
        snapshot = {"repository": args.repo, "issues": [issue for issue in raw if issue.get("number") in scoped_numbers]}
        pending = cycles_root / "inbox" / f"github-cycle-selection-{digest(snapshot)[:16]}.json"
        if not args.dry_run and scoped_numbers and not pending.exists():
            atomic_write(pending, json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n")
        print(json.dumps({"status": "cycle_registration_required" if unregistered or not registry["cycles"] else "cycle_selection_required", "candidates": list(candidates.values()),
                          "needs_review": [item for item in unresolved if item["github_number"] in scoped_numbers],
                          "excluded": excluded, "snapshot": str(pending) if scoped_numbers and not args.dry_run else None,
                          "recovery_reference": "references/first-run-binding.md",
                          "next_step": "Recover missing local registration from corroborated project/handoff/results evidence, then retry intake. Ask only if the binding remains unresolved. Discovery and explicitly requested dry runs remain read-only."}, indent=2))
        return 0
    cycle = choices[0]
    members = args.issue_id
    if active and identity(active["cycle"]) == identity(cycle) and not args.new_run and members is None and active.get("kind") == "retest":
        members = active.get("member_issue_ids", [])
    if members is not None and not members:
        raise ValueError("A retest requires explicit issue membership.")
    selected = []
    needs_review = []
    for report in parsed:
        if members is not None:
            if report["id"] not in members:
                continue
            # Original GitHub reports can keep the original cycle during fix verification.
            targeted = {**report, "tester_report": {**report["tester_report"], "test_cycle": cycle["name"],
                        "test_cycle_id": cycle["id"], "build": cycle["build"]}}
            try:
                report["uat_link"] = match_uat(targeted, root, registry, str(cycle["id"]))
            except (ValueError, KeyError, OSError) as error:
                needs_review.append({"report_id": report["id"], "reason": str(error)})
                continue
        else:
            if report.get("origin_link", {}).get("cycle_id") != cycle["id"]:
                continue
            report["uat_link"] = report["origin_link"]
        selected.append(report)
    counts = Counter(report["id"] for report in selected)
    selected = [report for report in selected if counts[report["id"]] == 1]
    duplicates = [issue_id for issue_id, count in counts.items() if count > 1]
    if members is not None:
        missing = sorted(set(members) - {report["id"] for report in selected})
        if missing:
            raise ValueError("Retest membership is incomplete or ambiguous: " + ", ".join(missing) + ". Previous dashboard left intact.")
    elif duplicates:
        raise ValueError("Multiple GitHub exports have these report IDs: " + ", ".join(duplicates) + ". Previous dashboard left intact.")
    if not selected:
        raise ValueError("No identifiable reports for the selected cycle. Previous dashboard left intact.")
    if args.dry_run:
        print(json.dumps({"status": "routing_verified", "external_cycle": cycle, "writes": False,
                          "reports": [{"github_number": r["github"]["number"], "report_id": r["id"],
                                       "state": r["github"]["state"], "uat_status": r["uat_link"]["status"]} for r in selected],
                          "excluded": excluded, "needs_review": needs_review,
                          "note": "Routing/UAT preview only; run creation, archival and queue writes have not been attempted."}, indent=2))
        return 0
    plan = prepare_run(cycles_root, cycle, registry, args.new_run, members, members is not None)
    directory = plan["directory"]
    data = plan["data"]
    data.setdefault("allowed_values", allowed_values())
    existing = {str(issue["id"]): issue for issue in data["issues"]}
    selected_numbers = {report["github"]["number"] for report in selected}
    snapshot = {"repository": args.repo, "issues": [issue for issue in raw if issue.get("number") in selected_numbers]}
    snapshot_path = directory / "source" / f"github-{args.repo.replace('/', '-')}-{digest(snapshot)[:16]}.json"
    if not snapshot_path.exists():
        atomic_write(snapshot_path, json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n")
    admitted = []
    new_ids = []
    changed_ids = []
    for report in selected:
        issue_id = report["id"]
        prior = existing.get(issue_id)
        history = historical_issue(cycles_root, issue_id) if not prior else None
        if history and plan.get("legacy") and history["queue_path"] == "triage.json":
            history["local_cycle"] = plan["legacy_name"]
            history["queue_path"] = plan["legacy_name"] + "/triage.json"
        if report["github"]["state"] != "open" and prior is None and members is None:
            continue
        issue = build_issue(issue_id, report["title"], prior)
        github = {**report["github"], "source_file": str(snapshot_path.relative_to(directory)), "source_sha256": file_hash(snapshot_path)}
        issue.update({"tester_report": report["tester_report"], "source_fields": report["source_fields"], "github": github, "uat_link": report["uat_link"]})
        if history and history["local_cycle"] != plan["name"]:
            issue["previous_run"] = history
            if members is not None and history["issue"].get("decision") == "fix":
                issue["decision"] = "fix"
                issue["decision_rationale"] = history["issue"].get("decision_rationale", "")
                issue["workflow_status"] = "awaiting_approval"
        elif prior and prior.get("previous_run"):
            issue["previous_run"] = prior["previous_run"]
        changed = (prior is None or prior.get("github", {}).get("source_fingerprint") != github["source_fingerprint"] or
                   prior.get("uat_link") != report["uat_link"] or prior.get("tester_report") != report["tester_report"] or prior.get("title") != report["title"])
        issue["intake_review"] = {**(prior or {}).get("intake_review", {}), "required": changed or (prior or {}).get("intake_review", {}).get("required", False),
                                  "reason": "new_report" if prior is None else "source_or_uat_changed" if changed else (prior or {}).get("intake_review", {}).get("reason", ""),
                                  "source_fingerprint": github["source_fingerprint"]}
        (new_ids if prior is None else changed_ids if changed else []).append(issue_id)
        admitted.append(issue)
    if not admitted and not existing:
        raise ValueError("No open reports or explicit retest members to start a new cycle. Previous dashboard left intact.")
    merged = {issue["id"]: issue for issue in admitted}
    issues = [merged.pop(str(issue["id"]), issue) for issue in data["issues"]]
    issues.extend(merged.values())
    intake = {"repository": args.repo, "local_cycle": plan["name"], "external_cycle": cycle,
              "source_file": str(snapshot_path.relative_to(directory)), "new_ids": new_ids, "changed_ids": changed_ids,
              "excluded": excluded, "needs_review": needs_review, "captured_at": datetime.now(timezone.utc).isoformat()}
    atomic_write(directory / "github-intake.json", json.dumps(intake, indent=2, ensure_ascii=False) + "\n")
    source = {"type": "github", "repository": args.repo, "original_path": str(args.input_json) if args.input_json else "GitHub API",
              "source_file": str(snapshot_path.relative_to(directory)), "sha256": file_hash(snapshot_path), "imported_at": intake["captured_at"]}
    previous_source = data.get("source", {})
    if previous_source.get("sha256") != source["sha256"]:
        if previous_source:
            data.setdefault("source_history", []).append(previous_source)
        data["source"] = source
    data.update({"schema_version": max(6, data.get("schema_version", 0)), "issues": issues, "run": plan["metadata"]})
    path = directory / "triage.json"
    validate_queue(data, path)
    write_queue(path, data)
    write_views(path, data)
    final_path = publish_run(plan)
    print(json.dumps({"status": "imported", "local_cycle": plan["name"], "external_cycle": cycle,
                      "new_cycle": plan["publish"], "new_ids": new_ids, "changed_ids": changed_ids,
                      "total_issues": len(issues), "excluded": excluded, "needs_review": needs_review,
                      "triage_path": str(final_path), "dashboard_path": str(final_path.parent / "TRIAGE.html")}, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(2)
