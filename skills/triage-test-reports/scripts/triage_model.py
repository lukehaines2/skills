#!/usr/bin/env python3
"""Shared triage state and generated text views for GitHub-sourced tester reports."""
from __future__ import annotations

import re
from typing import Any

DECISIONS = ["untriaged", "fix", "wont_fix", "reject"]

TRIAGE_RECOMMENDATIONS = ["unreviewed", "approve", "approve_wont_fix", "reject"]

VALUE_RECOMMENDATIONS = [
    "not_applicable",
    "somewhat_valuable",
    "very_valuable",
    "exceptionally_valuable",
]

UAT_ALIGNMENTS = ["unreviewed", "aligned", "partially_aligned", "misaligned", "unclear"]

CONFIDENCE_LEVELS = ["unreviewed", "low", "medium", "high"]

SECOND_PASS_DEPTHS = ["unreviewed", "full", "focused", "skip_candidate"]

VALIDATION_RESULTS = [
    "not_attempted",
    "reproduced",
    "partially_reproduced",
    "not_reproduced",
    "environment_blocked",
    "insufficient_information",
    "skipped",
]

DEVICE_MATCHES = ["not_assessed", "exact", "closest_available", "mismatch", "unknown"]

WORKFLOW_STATUSES = [
    "untriaged",
    "queued",
    "investigating",
    "awaiting_approval",
    "implementing",
    "ready_for_review",
    "verified",
    "closed",
]

LOCAL_FIELDS = {
    "decision",
    "decision_rationale",
    "workflow_status",
    "queue_position",
    "preliminary_triage",
    "validation",
    "agent_analysis",
    "implementation",
    "user_notes",
    "intake_review",
}

REPORT_FIELDS = (
    'triage_status',
    'resolution',
    'severity',
    'value',
    'issue_type',
    'component',
    'action_performed',
    'expected_result',
    'actual_result',
    'environment',
    'frequency',
    'tester',
    'submitted',
    'test_cycle',
    'test_cycle_id',
    'product',
    'build',
    'source',
    'attachments',
    'url',
    'error_message',
    'error_code',
    'additional_environment_info',
    'device_os',
    'browser',
    'browser_version',
    'country',
    'test_case_step_id',
    'community_reproductions',
    'execution_type',
    'reproducibility',
    'observed_at',
)


def safe_issue_filename(issue_id: str) -> str:
    safe = re.sub(r"[^A-Za-z0-9._-]+", "-", issue_id).strip("-.")
    return safe or "unknown-issue"

def empty_local_state() -> dict[str, Any]:
    return {
        "decision": "untriaged",
        "decision_rationale": "",
        "workflow_status": "untriaged",
        "queue_position": None,
        "preliminary_triage": {
            "reported_uat_id": "",
            "matched_uat_id": "",
            "uat_step": "",
            "uat_expected_result": "",
            "alignment": "unreviewed",
            "recommended_action": "unreviewed",
            "recommended_value": "not_applicable",
            "confidence": "unreviewed",
            "rationale": "",
            "evidence_gaps": [],
            "second_pass_depth": "unreviewed",
            "second_pass_focus": "",
            "skip_reason": "",
        },
        "validation": {
            "result": "not_attempted",
            "attempted_at": "",
            "preview_url": "",
            "preview_activation": "",
            "reported_environment": "",
            "tested_environment": "",
            "device_match": "not_assessed",
            "steps_attempted": [],
            "full_second_pass_performed": False,
            "skip_reason": "",
            "findings": "",
            "evidence_files": [],
            "limitations": [],
            "likely_cause": "",
            "post_validation_recommendation": {
                "action": "unreviewed",
                "value": "not_applicable",
                "confidence": "unreviewed",
                "rationale": "",
            },
        },
        "agent_analysis": {
            "cause_hypothesis": "",
            "affected_files": [],
            "proposed_fix": "",
            "risks": [],
            "suggested_tests": [],
        },
        "implementation": {
            "files_changed": [],
            "tests_run": [],
            "result_summary": "",
            "limitations": [],
        },
        "user_notes": "",
    }

def build_issue(issue_id: str, title: str, existing: dict[str, Any] | None = None) -> dict[str, Any]:
    issue_id = str(issue_id).strip()
    if not issue_id:
        raise ValueError("An issue has a blank report ID.")
    issue = {
        "id": issue_id,
        "title": title.strip(),
        "present_in_latest_import": True,
        "tester_report": {field: "" for field in REPORT_FIELDS},
        "source_fields": {},
        **empty_local_state(),
    }
    if existing:
        for field in ("github", "uat_link", "previous_run"):
            if field in existing:
                issue[field] = existing[field]
        for field in LOCAL_FIELDS:
            if field in existing:
                issue[field] = existing[field]
    return issue


def markdown_cell(value: Any) -> str:
    return str(value or "").replace("|", "\\|").replace("\n", " ").strip()

def render_queue(data: dict[str, Any]) -> str:
    lines = [
        "# tester-report triage queue",
        "",
        "> Generated from `triage.json`. Edit the JSON source of truth, not this file.",
        "",
        "| Order | Issue | Present | Severity | UAT alignment | Recommendation | Validation | Decision | Workflow | Queue | Title |",
        "|---:|---|---|---|---|---|---|---|---|---:|---|",
    ]
    for index, issue in enumerate(data["issues"], start=1):
        tester_report = issue["tester_report"]
        preliminary = issue["preliminary_triage"]
        validation = issue["validation"]
        queue_position = issue.get("queue_position")
        lines.append(
            f"| {index} | [{markdown_cell(issue['id'])}](issues/{safe_issue_filename(issue['id'])}.md) "
            f"| {'yes' if issue.get('present_in_latest_import', True) else 'no'} "
            f"| {markdown_cell(tester_report.get('severity'))} | {markdown_cell(preliminary.get('alignment'))} "
            f"| {markdown_cell(preliminary.get('recommended_action'))} "
            f"| {markdown_cell(validation.get('result'))} "
            f"| {markdown_cell(issue['decision'])} | {markdown_cell(issue['workflow_status'])} "
            f"| {queue_position if queue_position is not None else ''} "
            f"| {markdown_cell(issue['title'])} |"
        )
    work_order = [
        issue for issue in data["issues"]
        if issue.get("workflow_status") == "queued"
    ]
    work_order.sort(key=lambda issue: (issue.get("queue_position") is None, issue.get("queue_position") or 0))
    lines.extend(["", f"Issues: **{len(data['issues'])}**", ""])
    if work_order:
        lines.append("Approved and not started. Work one issue, then stop: " + ", ".join(f"`{issue['id']}`" for issue in work_order))
        lines.append("")
    return "\n".join(lines)

def render_issue(issue: dict[str, Any]) -> str:
    tester_report = issue["tester_report"]
    preliminary = issue["preliminary_triage"]
    validation = issue["validation"]
    post_validation = validation.get("post_validation_recommendation", {})
    analysis = issue["agent_analysis"]
    implementation = issue["implementation"]

    def section(label: str, value: Any) -> list[str]:
        text = str(value or "").strip() or "_Not supplied in export._"
        return [f"## {label}", "", text, ""]

    lines = [
        f"# {issue['id']}: {issue['title']}",
        "",
        "> Generated from `triage.json`. Edit the JSON source of truth, not this file.",
        "",
        "## Local state",
        "",
        f"- Decision: `{issue['decision']}`",
        f"- Workflow: `{issue['workflow_status']}`",
        f"- Queue position: {issue.get('queue_position') if issue.get('queue_position') is not None else '_Not queued._'}",
        f"- Present in latest import: {'yes' if issue.get('present_in_latest_import', True) else 'no'}",
        f"- Rationale: {issue['decision_rationale'] or '_Not decided._'}",
        "",
        "## Report metadata",
        "",
        f"- Severity: {tester_report.get('severity') or '_Not supplied._'}",
        f"- Triage: {tester_report.get('triage_status') or '_Not supplied._'}",
        f"- Resolution: {tester_report.get('resolution') or '_Not supplied._'}",
        f"- Type: {tester_report.get('issue_type') or '_Not supplied._'}",
        f"- Component: {tester_report.get('component') or '_Not supplied._'}",
        f"- Environment: {tester_report.get('environment') or '_Not supplied._'}",
        f"- Additional environment info: {tester_report.get('additional_environment_info') or '_Not supplied._'}",
        f"- Device/OS: {tester_report.get('device_os') or '_Not supplied._'}",
        f"- Browser: {tester_report.get('browser') or '_Not supplied._'}",
        f"- Browser version: {tester_report.get('browser_version') or '_Not supplied._'}",
        f"- Country: {tester_report.get('country') or '_Not supplied._'}",
        f"- Frequency: {tester_report.get('frequency') or '_Not supplied._'}",
        f"- Reproducibility: {tester_report.get('reproducibility') or '_Not supplied._'}",
        f"- Observed at: {tester_report.get('observed_at') or '_Not supplied._'}",
        f"- Tester: {tester_report.get('tester') or '_Not supplied._'}",
        f"- Submitted: {tester_report.get('submitted') or '_Not supplied._'}",
        f"- Cycle: {tester_report.get('test_cycle') or tester_report.get('test_cycle_id') or '_Not supplied._'}",
        f"- Build: {tester_report.get('build') or '_Not supplied._'}",
        f"- Test case step: {tester_report.get('test_case_step_id') or '_Not supplied._'}",
        f"- Execution type: {tester_report.get('execution_type') or '_Not supplied._'}",
        f"- URL: {tester_report.get('url') or '_Not supplied._'}",
        "",
    ]
    lines += section("Reproduction journey", tester_report.get("action_performed"))
    lines += section("Expected result", tester_report.get("expected_result"))
    lines += section("Actual result", tester_report.get("actual_result"))
    lines += section("Error message", tester_report.get("error_message"))
    lines += section("Error code", tester_report.get("error_code"))
    lines += section("Attachments", tester_report.get("attachments"))
    lines += section("Community reproductions", tester_report.get("community_reproductions"))
    lines += [
        "## Pass 1: preliminary recommended triage",
        "",
        f"- Reported UAT ID: {preliminary.get('reported_uat_id') or '_Not reviewed._'}",
        f"- Matched UAT ID: {preliminary.get('matched_uat_id') or '_Not reviewed._'}",
        f"- UAT step: {preliminary.get('uat_step') or '_Not reviewed._'}",
        f"- UAT expected result: {preliminary.get('uat_expected_result') or '_Not reviewed._'}",
        f"- Alignment: `{preliminary.get('alignment', 'unreviewed')}`",
        f"- Recommended action: `{preliminary.get('recommended_action', 'unreviewed')}`",
        f"- Recommended value: `{preliminary.get('recommended_value', 'not_applicable')}`",
        f"- Confidence: `{preliminary.get('confidence', 'unreviewed')}`",
        f"- Rationale: {preliminary.get('rationale') or '_Not reviewed._'}",
        f"- Evidence gaps: {', '.join(preliminary.get('evidence_gaps', [])) or '_None recorded._'}",
        f"- Second-pass depth: `{preliminary.get('second_pass_depth', 'unreviewed')}`",
        f"- Second-pass focus: {preliminary.get('second_pass_focus') or '_Not planned._'}",
        f"- Candidate skip reason: {preliminary.get('skip_reason') or '_None._'}",
        "",
        "## Pass 2: preview validation",
        "",
        f"- Result: `{validation.get('result', 'not_attempted')}`",
        f"- Attempted at: {validation.get('attempted_at') or '_Not attempted._'}",
        f"- Preview URL: {validation.get('preview_url') or '_Not recorded._'}",
        f"- Preview activation: {validation.get('preview_activation') or '_Not attempted._'}",
        f"- Reported environment: {validation.get('reported_environment') or '_Not recorded._'}",
        f"- Tested environment: {validation.get('tested_environment') or '_Not recorded._'}",
        f"- Device match: `{validation.get('device_match', 'not_assessed')}`",
        f"- Steps attempted: {', '.join(validation.get('steps_attempted', [])) or '_None._'}",
        f"- Full second pass performed: {'yes' if validation.get('full_second_pass_performed') else 'no'}",
        f"- Skip reason: {validation.get('skip_reason') or '_None._'}",
        f"- Findings: {validation.get('findings') or '_Not attempted._'}",
        f"- Evidence files: {', '.join(validation.get('evidence_files', [])) or '_None._'}",
        f"- Limitations: {', '.join(validation.get('limitations', [])) or '_None recorded._'}",
        f"- Likely cause: {validation.get('likely_cause') or '_Not analysed._'}",
        f"- Post-validation action: `{post_validation.get('action', 'unreviewed')}`",
        f"- Post-validation value: `{post_validation.get('value', 'not_applicable')}`",
        f"- Post-validation confidence: `{post_validation.get('confidence', 'unreviewed')}`",
        f"- Post-validation rationale: {post_validation.get('rationale') or '_Not assessed._'}",
        "",
        "## Agent analysis",
        "",
        f"- Cause hypothesis: {analysis.get('cause_hypothesis') or '_Not analysed._'}",
        f"- Affected files: {', '.join(analysis.get('affected_files', [])) or '_Not analysed._'}",
        f"- Proposed fix: {analysis.get('proposed_fix') or '_Not analysed._'}",
        f"- Risks: {', '.join(analysis.get('risks', [])) or '_Not analysed._'}",
        f"- Suggested tests: {', '.join(analysis.get('suggested_tests', [])) or '_Not analysed._'}",
        "",
        "## Implementation",
        "",
        f"- Files changed: {', '.join(implementation.get('files_changed', [])) or '_None._'}",
        f"- Tests run: {', '.join(implementation.get('tests_run', [])) or '_None._'}",
        f"- Result: {implementation.get('result_summary') or '_Not implemented._'}",
        f"- Limitations: {', '.join(implementation.get('limitations', [])) or '_None recorded._'}",
        "",
        "## User notes",
        "",
        issue.get("user_notes") or "_None._",
        "",
    ]
    return "\n".join(lines)
