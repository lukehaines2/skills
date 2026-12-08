#!/usr/bin/env python3
"""Render the self-contained Applause review dashboard from a triage queue.

The dashboard is a generated view of ``triage.json``. On the localhost recorder,
acceptance and resolution clicks save through the validated updater; file tabs hold
browser-local drafts. Neither mode updates GitHub or Applause.
"""

from __future__ import annotations

import argparse
import html
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


RECOMMENDATION_LABELS = {
    "unreviewed": "Review needed",
    "approve": "Approve & fix",
    "approve_wont_fix": "Approve, won't fix",
    "reject": "Reject",
}

RECOMMENDATION_SHORT_LABELS = {
    "unreviewed": "Review needed",
    "approve": "Approve & fix",
    "approve_wont_fix": "Won't Fix",
    "reject": "Reject",
}

RECOMMENDATION_TO_DECISION = {
    "approve": "fix",
    "approve_wont_fix": "wont_fix",
    "reject": "reject",
}

DECISION_LABELS = {
    "untriaged": "Undecided",
    "fix": "Approve & fix",
    "wont_fix": "Approve, won't fix",
    "reject": "Reject",
}

WORKFLOW_LABELS = {
    "untriaged": "Not started",
    "queued": "Queued",
    "investigating": "Investigating",
    "awaiting_approval": "Awaiting approval",
    "implementing": "Implementing",
    "ready_for_review": "Ready for review",
    "verified": "Verified",
    "closed": "Closed",
}

VALIDATION_LABELS = {
    "not_attempted": "Not tested yet",
    "reproduced": "Reproduced",
    "partially_reproduced": "Partly reproduced",
    "not_reproduced": "Not reproduced",
    "environment_blocked": "Environment blocked",
    "insufficient_information": "Not enough information",
    "skipped": "Skipped",
}

ALIGNMENT_LABELS = {
    "unreviewed": "Not reviewed",
    "aligned": "Aligned with UAT",
    "partially_aligned": "Partially aligned",
    "misaligned": "Misaligned",
    "unclear": "Alignment unclear",
}

VALUE_LABELS = {
    "not_applicable": "",
    "somewhat_valuable": "Somewhat valuable",
    "very_valuable": "Very valuable",
    "exceptionally_valuable": "Exceptionally valuable",
}

# User-confirmed closure. ready_for_review still needs an explicit Mark as resolved click.
USER_RESOLVED_WORKFLOW = {"verified", "closed"}
IN_PROGRESS_WORKFLOW = {"investigating", "awaiting_approval", "implementing"}

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
VIDEO_SUFFIXES = {".mp4", ".m4v", ".webm", ".mov"}


def escaped(value: Any) -> str:
    return html.escape(str(value or "").strip())


def paragraph(value: Any, fallback: str = "Not recorded.") -> str:
    text = escaped(value) or escaped(fallback)
    return text.replace("\n", "<br>")


def class_name(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(value or "").lower()).strip("-") or "unreviewed"


def label_for(mapping: dict[str, str], value: Any) -> str:
    key = str(value or "")
    return mapping.get(key) or key.replace("_", " ")


# The export carries no link back to the issue; set this once the Applause issue URL pattern is known.
APPLAUSE_ISSUE_URL_TEMPLATE = ""


def applause_issue_url(issue_id: str) -> str:
    if APPLAUSE_ISSUE_URL_TEMPLATE:
        return APPLAUSE_ISSUE_URL_TEMPLATE.replace("{id}", issue_id)
    return "https://platform.applause.com/"


def issue_filename(issue_id: Any) -> str:
    safe = re.sub(r"[^A-Za-z0-9._-]+", "-", str(issue_id or "")).strip("-.")
    return safe or "unknown-issue"


def parse_attachments(text: Any) -> list[tuple[str, str]]:
    attachments = []
    for line in str(text or "").splitlines():
        match = re.match(r"^(.*?):\s*(https?://\S+)$", line.strip())
        if match:
            attachments.append((match.group(1).strip(), match.group(2)))
    return attachments


def parse_reproductions(text: Any) -> list[dict[str, Any]]:
    reproductions: list[dict[str, Any]] = []
    for line in str(text or "").splitlines():
        stripped = line.strip()
        header = re.match(r"^Tester (\d+) on (.+)$", stripped)
        if header:
            reproductions.append({"tester": header.group(1), "date": header.group(2), "environments": [], "attachments": [], "comment": ""})
            continue
        if not reproductions or not stripped:
            continue
        current = reproductions[-1]
        if stripped == "Attachments:":
            current["in_attachments"] = True
        elif stripped.startswith("Comment:"):
            current["comment"] = stripped[len("Comment:"):].strip()
        elif current.get("in_attachments"):
            attachment = re.match(r"^(.*?):\s*(https?://\S+)$", stripped)
            if attachment:
                current["attachments"].append((attachment.group(1).strip(), attachment.group(2)))
        elif not current.get("in_attachments"):
            current["environments"].append(stripped)
    for reproduction in reproductions:
        reproduction.pop("in_attachments", None)
    return reproductions


def clean_title(title: Any) -> str:
    # Testers prefix the UAT reference and suffix the device, e.g. "FUN-02: Checkout: ... (Win10)";
    # both are shown as pills, so the heading keeps only the description.
    cleaned = re.sub(r"^\s*[A-Z]{2,5}-\d+\s*:\s*", "", str(title or ""))
    cleaned = re.sub(r"\s*\([^()]*\)\s*$", "", cleaned)
    cleaned = re.sub(r"^(Checkout):\s*", r"\1: ", cleaned)
    return cleaned.strip() or str(title or "")


TABLET_MARKERS = ("ipad", "tablet", "galaxy tab", "tab a", "tab s", "mediapad", "surface")
MOBILE_MARKERS = ("iphone", "android", "pixel", "galaxy", "moto", "sm-", "ios", "oneplus", "xiaomi", "redmi", "huawei", "oppo", "nokia", "phone")
DESKTOP_MARKERS = ("desktop", "windows", "macos", "mac os", "macbook", "imac", "linux", "chromebook", "chrome os", "pc")


def device_class(applause: dict[str, Any]) -> str:
    device_os = str(applause.get("device_os") or "").strip()
    environment_lines = str(applause.get("environment") or "").splitlines()
    source = (device_os or (environment_lines[0] if environment_lines else "")).lower()
    if any(marker in source for marker in TABLET_MARKERS):
        return "Tablet"
    if any(marker in source for marker in DESKTOP_MARKERS):
        return "Desktop"
    if any(marker in source for marker in MOBILE_MARKERS):
        return "Mobile"
    return "Device unknown"


def short_environment(applause: dict[str, Any]) -> str:
    browser = str(applause.get("browser") or "").strip()
    version = str(applause.get("browser_version") or "").strip()
    major_version = re.match(r"^\d+", version)
    browser_label = " ".join(part for part in [browser, major_version.group(0) if major_version else ""] if part)
    parts = [part for part in [str(applause.get("device_os") or "").strip(), browser_label] if part]
    if parts:
        return " · ".join(parts)
    environment_lines = str(applause.get("environment") or "").splitlines()
    return environment_lines[0].strip() if environment_lines else "Environment not supplied"


def is_implemented(issue: dict[str, Any]) -> bool:
    implementation = issue.get("implementation") or {}
    return bool(str(implementation.get("result_summary") or "").strip() or implementation.get("files_changed"))


def is_user_resolved(issue: dict[str, Any]) -> bool:
    return issue.get("decision") == "fix" and issue.get("workflow_status") in USER_RESOLVED_WORKFLOW


def resolution_kind(issue: dict[str, Any]) -> str:
    # Acceptance (decision: fix) is separate from resolution. The user marks an approved
    # issue resolved from the dashboard; that records workflow_status verified.
    if issue.get("decision") != "fix":
        return ""
    if is_user_resolved(issue):
        return "resolved"
    if issue.get("workflow_status", "untriaged") in IN_PROGRESS_WORKFLOW:
        return "in_progress"
    return ""


def current_recommendation(issue: dict[str, Any]) -> dict[str, str]:
    preliminary = issue.get("preliminary_triage", {})
    post_validation = issue.get("validation", {}).get("post_validation_recommendation", {})
    if post_validation.get("applause_action") not in (None, "", "unreviewed"):
        if post_validation["applause_action"] not in RECOMMENDATION_TO_DECISION:
            return {"action": "unreviewed", "value": "not_applicable", "confidence": "unreviewed",
                    "rationale": post_validation.get("rationale") or preliminary.get("rationale") or "",
                    "basis": "Review needed"}
        return {
            "action": post_validation.get("applause_action", "unreviewed"),
            "value": post_validation.get("value", "not_applicable"),
            "confidence": post_validation.get("confidence", "unreviewed"),
            "rationale": post_validation.get("rationale") or preliminary.get("rationale") or "",
            "basis": "Validation · " + label_for(VALIDATION_LABELS, issue.get("validation", {}).get("result", "not_attempted")),
        }
    return {
        "action": preliminary.get("recommended_applause_action") if preliminary.get("recommended_applause_action") in RECOMMENDATION_LABELS else "unreviewed",
        "value": preliminary.get("recommended_value", "not_applicable"),
        "confidence": preliminary.get("confidence", "unreviewed"),
        "rationale": preliminary.get("rationale") or "",
        "basis": "Pass 1 · not yet validated",
    }


def render_list(items: list[Any], fallback: str) -> str:
    entries = [escaped(item) for item in items if str(item or "").strip()]
    if not entries:
        return f"<p class=\"muted\">{escaped(fallback)}</p>"
    return "<ul>" + "".join(f"<li>{entry}</li>" for entry in entries) + "</ul>"


def strip_step_number(line: str) -> str:
    # Testers usually number their own steps; the ordered list renumbers them.
    return re.sub(r"^\d+[.)]\s*", "", line)


def render_steps(text: Any) -> str:
    lines = [line.strip() for line in str(text or "").splitlines() if line.strip()]
    if not lines:
        return "<p class=\"muted\">No reproduction steps were exported.</p>"
    return "<ol class=\"steps\">" + "".join(f"<li>{escaped(strip_step_number(line))}</li>" for line in lines) + "</ol>"


def render_media(name: str, url: str) -> str:
    # Applause share links redirect to a freshly signed S3 object on every request, so they can be
    # embedded directly; videos stay preload="none" so a long queue does not pull every recording.
    safe_url = escaped(url)
    safe_name = escaped(name)
    suffix = Path(name).suffix.lower()
    if suffix in VIDEO_SUFFIXES:
        return (
            f"<figure class=\"media media--video\"><video src=\"{safe_url}\" controls preload=\"none\" playsinline></video>"
            f"<figcaption><a href=\"{safe_url}\" target=\"_blank\" rel=\"noreferrer\">{safe_name}</a></figcaption></figure>"
        )
    if suffix in IMAGE_SUFFIXES:
        return (
            f"<figure class=\"media\"><a href=\"{safe_url}\" target=\"_blank\" rel=\"noreferrer\">"
            f"<img src=\"{safe_url}\" loading=\"lazy\" alt=\"{safe_name}\"></a>"
            f"<figcaption><a href=\"{safe_url}\" target=\"_blank\" rel=\"noreferrer\">{safe_name}</a></figcaption></figure>"
        )
    return (
        f"<figure class=\"media media--file\"><a class=\"file-link\" href=\"{safe_url}\" target=\"_blank\" rel=\"noreferrer\">Open file</a>"
        f"<figcaption><a href=\"{safe_url}\" target=\"_blank\" rel=\"noreferrer\">{safe_name}</a></figcaption></figure>"
    )


def render_attachment_gallery(attachments: list[tuple[str, str]]) -> str:
    if not attachments:
        return "<p class=\"muted\">No attachments were exported.</p>"
    return "<div class=\"media-grid\">" + "".join(render_media(name, url) for name, url in attachments) + "</div>"


def render_reproductions(reproductions: list[dict[str, Any]]) -> str:
    if not reproductions:
        return "<p class=\"muted\">No community reproductions were exported.</p>"
    rows = []
    for reproduction in reproductions:
        environments = "; ".join(reproduction["environments"]) or "Environment not stated"
        comment = f"<br><em>{escaped(reproduction['comment'])}</em>" if reproduction["comment"] else ""
        gallery = (
            "<div class=\"media-grid media-grid--compact\">" + "".join(render_media(name, url) for name, url in reproduction["attachments"]) + "</div>"
            if reproduction["attachments"]
            else ""
        )
        rows.append(f"<li><strong>{escaped(environments)}</strong>{comment}{gallery}</li>")
    return "<ul class=\"reproductions\">" + "".join(rows) + "</ul>"


def render_evidence(issue: dict[str, Any]) -> str:
    evidence_files = issue.get("validation", {}).get("evidence_files", [])
    if not evidence_files:
        return ""
    links = []
    for index, relative_path in enumerate(evidence_files, start=1):
        safe_path = escaped(relative_path)
        suffix = Path(str(relative_path)).suffix.lower()
        if suffix in IMAGE_SUFFIXES:
            preview = f"<img src=\"{safe_path}\" alt=\"Validation evidence {index} for issue {escaped(issue.get('id'))}\">"
        else:
            preview = "<span class=\"file-link\">Open file</span>"
        links.append(
            f"<a class=\"evidence\" href=\"{safe_path}\" target=\"_blank\" rel=\"noreferrer\">{preview}"
            f"<span>{escaped(Path(str(relative_path)).name)}</span></a>"
        )
    return "<div class=\"evidence-list\">" + "".join(links) + "</div>"


def render_validation(issue: dict[str, Any]) -> str:
    validation = issue.get("validation", {})
    result = validation.get("result", "not_attempted")
    if result == "not_attempted":
        focus = issue.get("preliminary_triage", {}).get("second_pass_focus")
        return f"""
          <section class="block block--validation-pending">
            <h4>Preview validation <span class="chip chip--not-attempted">Not tested yet</span></h4>
            <p><span class="label">What the agent will check</span>{paragraph(focus, 'No second-pass focus has been recorded.')}</p>
          </section>
        """
    steps = validation.get("steps_attempted", [])
    steps_block = ""
    if steps:
        steps_block = f"""
            <details class="inline-detail">
              <summary>Steps attempted ({len(steps)})</summary>
              {render_list(steps, 'No steps recorded.')}
            </details>
        """
    return f"""
          <section class="block block--validation">
            <h4>Preview validation <span class="chip chip--{class_name(result)}">{escaped(label_for(VALIDATION_LABELS, result))}</span>
              <span class="muted">device match: {escaped(label_for({}, validation.get('device_match', 'not_assessed')))}</span></h4>
            <p>{paragraph(validation.get('findings'), 'No findings recorded.')}</p>
            {render_evidence(issue)}
            <div class="two-column two-column--tight">
              <div>
                <span class="label">Tested environment</span>
                <p>{paragraph(validation.get('tested_environment'), 'Not recorded.')}</p>
              </div>
              <div>
                <span class="label">Limitations</span>
                {render_list(validation.get('limitations', []), 'None recorded.')}
              </div>
            </div>
            {steps_block}
          </section>
    """


def render_decision_control(issue: dict[str, Any], recommendation: dict[str, str]) -> str:
    issue_id = str(issue.get("id", ""))
    recommended_decision = RECOMMENDATION_TO_DECISION.get(recommendation["action"], "")
    user_resolved = is_user_resolved(issue)
    can_resolve = issue.get("decision") == "fix" and not user_resolved
    options = "".join(
        f"""<label class="segment segment--{class_name(value)}">
              <input type="radio" name="decision-{escaped(issue_id)}" value="{value}" data-role="decision" data-id="{escaped(issue_id)}">
              <span>{escaped(label)}</span>
            </label>"""
        for value, label in DECISION_LABELS.items()
        if value != "untriaged"
    )
    accept_button = ""
    if recommended_decision:
        accept_hidden = " hidden" if issue.get("decision") == "fix" else ""
        accept_button = (
            f"<button type=\"button\" class=\"button button--ghost\" data-action=\"accept-recommendation\" data-id=\"{escaped(issue_id)}\"{accept_hidden}>"
            f"Use recommendation ({escaped(DECISION_LABELS[recommended_decision])})</button>"
        )
    resolve_hidden = "" if can_resolve else " hidden"
    confirm_hidden = "" if user_resolved else " hidden"
    panel_hidden = "" if issue.get("decision") == "fix" else " hidden"
    resolution_block = f"""
              <div class="resolution" data-role="resolution-panel"{panel_hidden}>
                <span class="label">Resolution</span>
                <button type="button" class="resolve-button" data-action="mark-resolved" data-id="{escaped(issue_id)}"{resolve_hidden}>Mark as resolved</button>
                <p class="resolved-confirm" data-role="resolved-confirm"{confirm_hidden}>✅ Resolved</p>
                <p class="muted" data-role="resolution-note"></p>
              </div>
        """
    return f"""
            <section class="card card--decision">
              <span class="label">Applause acceptance <span class="pending-flag" data-role="pending-flag" hidden>Pending</span></span>
              <fieldset class="segmented">
                <legend class="sr-only">Applause acceptance for issue {escaped(issue_id)}</legend>
                {options}
              </fieldset>
              {resolution_block}
              <div class="decision-actions">
                <p class="recorded" data-role="recorded"></p>
                {accept_button}
                <button type="button" class="button button--ghost" data-action="copy-issue-brief" data-id="{escaped(issue_id)}">Copy this issue as a task</button>
                <button type="button" class="button button--ghost" data-action="record-issue" data-id="{escaped(issue_id)}" hidden>Retry save</button>
                <p class="save-status" data-role="save-status" hidden></p>
                <textarea class="issue-brief" data-role="issue-brief" hidden readonly aria-label="Single-issue task brief"></textarea>
              </div>
            </section>
    """


def display_issue(issue: dict[str, Any]) -> dict[str, Any]:
    # Retain historical records unchanged; an obsolete choice needs a fresh human decision.
    return {**issue, "decision": "untriaged"} if issue.get("decision") == "needs_info" else issue


def render_issue(issue: dict[str, Any], expanded: bool, retest: bool = False) -> str:
    issue = display_issue(issue)
    applause = issue.get("applause", {})
    preliminary = issue.get("preliminary_triage", {})
    validation = issue.get("validation", {})
    analysis = issue.get("agent_analysis", {})
    recommendation = current_recommendation(issue)
    issue_id = str(issue.get("id", ""))
    action = recommendation["action"]
    validation_result = validation.get("result", "not_attempted")
    attachments = parse_attachments(applause.get("attachments"))
    reproductions = parse_reproductions(applause.get("community_reproductions"))
    link = issue.get("uat_link", {})
    candidate = link.get("candidates", [{}])[0] if link.get("status") == "matched" else {}
    linked_test = candidate.get("test", {})
    matched_uat = preliminary.get("matched_uat_id") or linked_test.get("id") or ""
    github = issue.get("github", {})
    review_required = issue.get("intake_review", {}).get("required", False)
    reported_uat = preliminary.get("reported_uat_id") or applause.get("test_case_step_id") or ""
    severity = applause.get("severity") or "Unrated"
    value_label = VALUE_LABELS.get(recommendation["value"], "")

    uat_pill = (
        f"<span class=\"pill pill--uat\">{escaped(matched_uat)}</span>"
        if matched_uat
        else f"<span class=\"pill pill--uat-unmatched\">UAT unmatched{' (' + escaped(reported_uat) + ')' if reported_uat else ''}</span>"
    )
    # Other testers reproducing the issue is the main signal that we will be able to replicate it too.
    reproduction_note = (
        f"<span class=\"chip chip--reproduced\">Reproduced by {len(reproductions)} other tester{'s' if len(reproductions) != 1 else ''}</span>"
        if reproductions
        else "<span class=\"chip chip--unreproduced\">No other tester reproduced this</span>"
    )
    device_label = device_class(applause)
    device_pill = f"<span class=\"pill pill--device pill--device-{class_name(device_label)}\">{escaped(device_label)}</span>"
    validation_chip = (
        f"<span class=\"chip chip--{class_name(validation_result)}\">{escaped(label_for(VALIDATION_LABELS, validation_result))}</span>"
    )
    missing_note = "" if issue.get("present_in_latest_import", True) else "<span class=\"pill pill--missing\">Not in latest import</span>"
    source_note = f'<span class="pill">GitHub: {escaped(github.get("state"))}</span>' if github else ""
    review_note = '<span class="pill pill--missing" data-role="source-review"' + ("" if review_required else " hidden") + ">Source review needed</span>"
    previous = issue.get("previous_run", {})
    previous_note = (f'<p class="meta">Previous review: <a href="../{escaped(previous.get("queue_path", "").replace("triage.json", "TRIAGE.html"))}#issue-{escaped(issue_id)}">{escaped(previous.get("local_cycle"))}</a>. Verification in this cycle is separate.</p>' if previous else "")
    uat_version = f'<p class="meta">Issued UAT v{escaped(candidate.get("workbook_version"))}, cycle {escaped(link.get("cycle_id"))}.</p>' if candidate else ""
    kind = resolution_kind(issue)
    user_resolved = is_user_resolved(issue)
    can_resolve = issue.get("decision") == "fix" and not user_resolved
    resolve_button = (
        f"<button type=\"button\" class=\"resolve-button\" data-action=\"mark-resolved\" data-id=\"{escaped(issue_id)}\""
        f"{'' if can_resolve else ' hidden'}>Mark as resolved</button>"
    )
    progress_label = "Retest pending" if retest and issue.get("workflow_status") == "awaiting_approval" else "Implementing"
    progress_chip = (
        f"<span class=\"chip chip--in-progress\" data-role=\"in-progress-chip\""
        f"{'' if kind == 'in_progress' else ' hidden'}>{progress_label}</span>"
    )
    implementation = issue.get("implementation") or {}
    shipped = str(implementation.get("result_summary") or "").strip()
    verdict_chips = "".join(
        f"<span class=\"tile-chip\">{escaped(chip)}</span>"
        for chip in [f"{str(recommendation['confidence']).capitalize()} confidence", value_label, recommendation["basis"]]
        if chip
    )
    # Quick-view heading, so a click copies the same title the card already shows.
    copy_label = issue_id + ": " + clean_title(issue.get("title"))

    return f"""
      <article class="issue" id="issue-{escaped(issue_id)}" data-id="{escaped(issue_id)}" data-recommendation="{escaped(action)}" data-resolved="{'true' if user_resolved else 'false'}" data-review-required="{'true' if review_required else 'false'}" data-validated="{'true' if validation_result != 'not_attempted' else 'false'}">
        <details class="issue-body"{' open' if expanded else ''}>
          <summary class="issue-summary">
            <div class="summary-main">
              <div class="summary-meta">
                <span class="resolved-tick" data-role="resolved-tick"{'' if user_resolved else ' hidden'}>✅</span>
                <button type="button" class="issue-id" data-action="copy-issue-ref" data-copy="{escaped(copy_label)}" title="Copy {escaped(copy_label)}">#{escaped(issue_id)}</button>
                {uat_pill}
                {missing_note}
                {source_note}
                {review_note}
                {reproduction_note}
                {device_pill}
                {validation_chip}
              </div>
              <h2 class="issue-title" title="{escaped(issue.get('title'))}">{escaped(clean_title(issue.get('title')))}</h2>
              <p class="issue-gist"><span class="gist-label">Actual finding</span> {escaped(applause.get('actual_result') or 'No actual result supplied.')}</p>
            </div>
            <div class="summary-status">
              <span class="label" data-role="decision-label">Recommendation</span>
              <span class="decision-value" data-role="decision-value" hidden></span>
              <span class="badge badge--{class_name(action)}" data-role="recommendation-badge" title="Recommended Applause action · {escaped(recommendation['confidence'])} confidence">{escaped(label_for(RECOMMENDATION_SHORT_LABELS, action))}</span>
              {resolve_button}
              {progress_chip}
              <span class="decision-state" data-role="decision-state" hidden></span>
            </div>
            <span class="decision-rail decision-rail--untriaged" data-role="decision-rail">
              <span class="decision-rail-text" data-role="decision-rail-text">Pending</span>
              <span class="disclosure" aria-hidden="true"></span>
            </span>
          </summary>

          <div class="issue-detail">
            <div class="verdict">
              <section class="tile tile--{class_name(action)}">
                <span class="label">Recommended Applause action</span>
                <h3>{escaped(label_for(RECOMMENDATION_LABELS, action))}</h3>
                <div class="tile-chips">{verdict_chips}</div>
                <p class="tile-text">{paragraph(recommendation['rationale'], 'No recommendation has been recorded.')}</p>
              </section>
              {render_decision_control(issue, recommendation)}
            </div>

            <div class="two-column">
              <section class="block">
                <h4>What the tester reported</h4>
                <p class="facts">
                  <span class="pill pill--severity-{class_name(severity)}">{escaped(severity)}</span>
                  <span class="meta-text">{escaped(applause.get('issue_type') or 'Type not supplied')}</span>
                  <span class="meta-text">{escaped(short_environment(applause))}</span>
                </p>
                <p><span class="label">Expected</span>{paragraph(applause.get('expected_result'))}</p>
                <p><span class="label">Actual</span>{paragraph(applause.get('actual_result'))}</p>
                {f'<p><span class="label">Frequency</span>{paragraph(applause.get("frequency"))}</p>' if applause.get("frequency") else ''}
                {f'<p><span class="label">Reproducibility</span>{paragraph(applause.get("reproducibility"))}</p>' if applause.get("reproducibility") else ''}
                {f'<p><span class="label">Additional notes</span>{paragraph(applause.get("additional_environment_info"))}</p>' if applause.get("additional_environment_info") else ''}
                <details class="inline-detail">
                  <summary>Reproduction steps</summary>
                  {render_steps(applause.get('action_performed'))}
                </details>
                <details class="inline-detail">
                  <summary>Community reproductions ({len(reproductions)})</summary>
                  {render_reproductions(reproductions)}
                </details>
              </section>
              <section class="block">
                <h4>Against the UAT <span class="chip chip--{class_name(preliminary.get('alignment', 'unreviewed'))}">{escaped(label_for(ALIGNMENT_LABELS, preliminary.get('alignment', 'unreviewed')))}</span></h4>
                {f'<p class="meta">Tester reported {escaped(reported_uat)}; matched to {escaped(matched_uat) if matched_uat else "no UAT step"}.</p>' if reported_uat and reported_uat != matched_uat else ''}
                {uat_version}
                {previous_note}
                <p><span class="label">UAT step</span>{paragraph(preliminary.get('uat_step') or linked_test.get('step'), 'No matching UAT step recorded.')}</p>
                <p><span class="label">UAT expected result</span>{paragraph(preliminary.get('uat_expected_result') or linked_test.get('expected_result'), 'Not recorded.')}</p>
                <span class="label">Evidence gaps</span>
                {render_list(preliminary.get('evidence_gaps', []), 'None recorded.')}
              </section>
            </div>

            <section class="block block--attachments">
              <h4>Tester attachments ({len(attachments)})</h4>
              {render_attachment_gallery(attachments)}
            </section>

            {render_validation(issue)}

            <details class="more-detail block">
              <summary>Likely cause, proposed fix and tests</summary>
              <div class="two-column">
                <section>
                  <span class="label">Likely cause</span>
                  <p>{paragraph(validation.get('likely_cause') or analysis.get('cause_hypothesis'), 'Not analysed yet.')}</p>
                  <span class="label">Affected files</span>
                  {render_list(analysis.get('affected_files', []), 'None identified.')}
                </section>
                <section>
                  <span class="label">Proposed fix</span>
                  <p>{paragraph(analysis.get('proposed_fix'), 'No fix proposed.')}</p>
                  {f'<span class="label">Shipped fix</span><p>{paragraph(shipped)}</p>' if shipped else ''}
                  <span class="label">Risks</span>
                  {render_list(analysis.get('risks', []), 'None recorded.')}
                  <span class="label">Suggested tests</span>
                  {render_list(analysis.get('suggested_tests', []), 'None recorded.')}
                </section>
              </div>
            </details>

            <p class="links">
              <a href="{escaped(issue.get("source_fields", {}).get("applause_url") or applause_issue_url(issue_id))}" target="_blank" rel="noreferrer">Open in Applause</a>
              {' · <a href="' + escaped(applause.get('url')) + '" target="_blank" rel="noreferrer">Reported URL</a>' if applause.get('url') else ''}
              {' · <a href="' + escaped(github.get('url')) + '" target="_blank" rel="noreferrer">Open in GitHub</a>' if github.get('url') else ''}
              · <a href="issues/{escaped(issue_filename(issue_id))}.html">Full issue record</a>
            </p>
          </div>
        </details>
      </article>
    """


def issue_payload(issue: dict[str, Any]) -> dict[str, Any]:
    issue = display_issue(issue)
    recommendation = current_recommendation(issue)
    return {
        "id": str(issue.get("id", "")),
        "title": clean_title(issue.get("title", "")),
        "uat_id": issue.get("preliminary_triage", {}).get("matched_uat_id") or "",
        "recommendation": recommendation["action"],
        "recommended_decision": RECOMMENDATION_TO_DECISION.get(recommendation["action"], ""),
        "review_required": issue.get("intake_review", {}).get("required", False),
        "recorded": {
            "decision": issue.get("decision", "untriaged"),
            "workflow_status": issue.get("workflow_status", "untriaged"),
            "queue_position": issue.get("queue_position"),
            "implemented": is_implemented(issue),
        },
    }


def render_filters(issues: list[dict[str, Any]]) -> str:
    recommendation_counts = {key: 0 for key in RECOMMENDATION_LABELS}
    for issue in issues:
        action = current_recommendation(issue)["action"]
        recommendation_counts[action] = recommendation_counts.get(action, 0) + 1

    def chip(filter_key: str, label: str, count: int, pressed: bool = False) -> str:
        return (
            f"<button type=\"button\" class=\"filter\" data-filter=\"{filter_key}\" aria-pressed=\"{'true' if pressed else 'false'}\">"
            f"{escaped(label)} <span class=\"count\" data-count=\"{filter_key}\">{count}</span></button>"
        )

    recommendation_chips = "".join(
        chip(key, RECOMMENDATION_SHORT_LABELS[key], count)
        for key, count in recommendation_counts.items()
        if count or key != "unreviewed"
    )
    return f"""
    <nav class="filters" aria-label="Filter issues">
      {chip('active', 'Active', sum(not is_user_resolved(issue) or issue.get('intake_review', {}).get('required', False) for issue in issues), pressed=True)}
      {chip('resolved', 'Resolved', sum(is_user_resolved(issue) for issue in issues))}
      {chip('all', 'All issues', len(issues))}
      <span class="filter-sep" aria-hidden="true"></span>
      {recommendation_chips}
      <span class="filter-sep" aria-hidden="true"></span>
      {chip('undecided', 'Undecided', sum(issue.get('decision', 'untriaged') == 'untriaged' for issue in issues))}
      {chip('pending', 'Pending changes', 0)}
    </nav>
    """


DASHBOARD_STYLES = """
    :root {
      color-scheme: light;
      --ink: #17181c;
      --muted: #7b7e88;
      --line: #e6e3ec;
      --paper: #fff;
      --paper-glass: rgba(255, 255, 255, .72);
      --wash: #f6f4f9;
      --green: #3f7a60;
      --green-soft: #e6f0ea;
      --amber: #8a5a10;
      --amber-strong: #e9a83a;
      --amber-soft: #fbe6bd;
      --red: #a8352f;
      --red-strong: #c94a44;
      --red-soft: #f8d9d6;
      --blue: #3a4da6;
      --blue-soft: #dde3fb;
      --violet: #6a55b8;
      --violet-soft: #e6dff8;
      --teal: #1f5b5d;
      --teal-soft: #cfe7e4;
      --resolved: #1f8a4c;
      --resolved-soft: #d7f3e3;
      --focus: #b7a8dc;
      --shadow: 0 10px 30px rgba(52, 41, 82, .07);
      --display: "Outfit", ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
      --radius: 20px;
    }
    * { box-sizing: border-box; }
    body { margin: 0; min-height: 100vh; color: var(--ink); font: 14.5px/1.5 ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: #f2eff6; }
    /* Soft lavender-to-peach wash behind glassy white cards, fixed so it stays put on long queues. */
    body::before { content: ""; position: fixed; inset: 0; z-index: -1; background: linear-gradient(135deg, #ecebf7 0%, #f5f2f8 40%, #f8ebeb 75%, #f6dfdb 100%); }
    a { color: var(--ink); font-weight: 600; text-decoration-color: #c9c3d6; }
    button { font: inherit; }
    :focus-visible { outline: 3px solid var(--focus); outline-offset: 2px; }
    ul, ol { margin: 0 0 10px; padding-left: 20px; }
    li { margin: 0 0 4px; }
    p { margin: 0 0 10px; }
    .sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
    .muted { color: var(--muted); }
    .page { width: min(1120px, calc(100% - 32px)); margin: 28px auto 48px; }
    .page-header { display: flex; flex-wrap: wrap; gap: 12px 24px; align-items: flex-end; justify-content: space-between; margin-bottom: 14px; }
    .eyebrow, .label { display: block; color: var(--muted); font-size: 10.5px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; }
    .label { margin-bottom: 3px; }
    h1 { margin: 2px 0; font: 600 28px/1.2 var(--display); letter-spacing: -.02em; }
    .subtitle, .meta { color: var(--muted); font-size: 13px; }
    .generated { color: var(--muted); font-size: 12px; text-align: right; line-height: 1.4; }
    .origin-banner { margin: 0 0 14px; padding: 10px 14px; border: 1px solid #ead7a6; border-radius: 12px; background: #fff8e8; color: #5c4a16; font-size: 13.5px; }
    .origin-banner[hidden] { display: none; }
    .filters { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin: 0 0 14px; }
    .filter { display: inline-flex; gap: 6px; align-items: center; border: 1px solid var(--line); border-radius: 999px; background: var(--paper-glass); padding: 5px 12px; color: var(--ink); font-size: 12.5px; font-weight: 600; cursor: pointer; }
    .filter:hover { background: var(--paper); }
    .filter[aria-pressed="true"] { border-color: var(--ink); background: var(--ink); color: #fff; }
    .filter .count { opacity: .65; font-variant-numeric: tabular-nums; }
    .filter-sep { width: 1px; height: 18px; background: var(--line); margin: 0 4px; }
    .issue-list { display: grid; gap: 12px; }
    .issue { overflow: hidden; border: 1px solid rgba(255, 255, 255, .9); border-radius: 18px; background: var(--paper-glass); box-shadow: var(--shadow); backdrop-filter: blur(10px); }
    /* A decided card takes a soft outline in its decision hue so it matches the solid end rail. */
    .issue[data-decision="fix"] { border-color: #b3d1cc; }
    .issue[data-resolved="true"] { border-color: #9dceb0; }
    .issue[data-decision="wont_fix"] { border-color: #cbc0ea; }
    .issue[data-decision="reject"] { border-color: #ecbcb8; }
    .issue.is-pending { box-shadow: var(--shadow), inset 3px 0 0 var(--amber-strong); }
    .issue[hidden] { display: none; }
    .pill[hidden] { display: none; }
    .issue-body { min-width: 0; }
    .issue-summary { display: grid; grid-template-columns: minmax(0, 1fr) 180px 44px; align-items: stretch; cursor: pointer; list-style: none; }
    .issue-summary::-webkit-details-marker { display: none; }
    .disclosure { width: 9px; height: 9px; border: solid currentColor; border-width: 0 2px 2px 0; transform: rotate(45deg); }
    .issue-body[open] .disclosure { transform: rotate(-135deg); }
    .summary-main { min-width: 0; padding: 18px 18px 18px 28px; }
    .summary-meta { display: flex; flex-wrap: wrap; gap: 6px 10px; align-items: center; color: var(--muted); font-size: 12px; }
    .issue-id { appearance: none; margin: 0; border: 0; padding: 0; background: none; color: var(--ink); font: inherit; font-weight: 700; cursor: pointer; text-decoration: underline; text-decoration-color: transparent; text-underline-offset: 3px; }
    .issue-id:hover, .issue-id:focus-visible { text-decoration-color: currentColor; }
    .issue-id:focus-visible { outline: 2px solid var(--teal); outline-offset: 2px; border-radius: 3px; }
    .issue-id.is-copied::after { content: "Copied"; margin-left: 6px; color: var(--green); font-size: 11px; font-weight: 600; letter-spacing: 0; text-decoration: none; }
    .meta-text--strong { color: var(--ink); font-weight: 600; }
    .issue-title { margin: 9px 0 8px; font: 600 16px/1.4 var(--display); }
    .issue-gist { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; margin: 0; border-left: 3px solid var(--line); padding: 1px 0 1px 12px; color: var(--muted); font-size: 13px; line-height: 1.6; }
    .gist-label { color: var(--muted); font-size: 11px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; }
    /* Decision column is divided from the issue and reads label → recommendation → status notes. */
    .summary-status { display: grid; gap: 8px; justify-items: start; align-content: center; min-width: 0; border-left: 1px solid var(--line); padding: 18px 20px 18px 16px; background: rgba(255, 255, 255, .5); }
    .summary-status .label { margin: 0; white-space: nowrap; }
    /* Chips never run into the rail: they truncate inside the column's padding instead. */
    .summary-status > * { max-width: 100%; overflow: hidden; text-overflow: ellipsis; }
    /* End rail: neutral "Pending" until a decision exists, then solid in that decision's hue. */
    .decision-rail { display: grid; grid-template-rows: 1fr auto; gap: 10px; justify-items: center; align-items: center; padding: 14px 0; background: var(--wash); color: var(--muted); transition: background .15s, color .15s; }
    .decision-rail-text { writing-mode: vertical-rl; transform: rotate(180deg); font: 700 10.5px var(--display); letter-spacing: .14em; text-transform: uppercase; white-space: nowrap; }
    /* Undecided rows carry the rail on the left so the missing decision leads the row; deciding moves it to the end.
       The card stops short by the rail's width, leaving a transparent slot so the decision divider lines up across every card. */
    .issue[data-decision="untriaged"] { margin-right: 44px; }
    .issue[data-decision="untriaged"] .issue-summary { grid-template-columns: 44px minmax(0, 1fr) 180px; }
    .issue[data-decision="untriaged"] .decision-rail { grid-column: 1; grid-row: 1; }
    .issue[data-decision="untriaged"] .summary-main { grid-column: 2; }
    .issue[data-decision="untriaged"] .summary-status { grid-column: 3; }
    /* Only the left-hand pending rail carries the expand chevron; decided rails are pure colour. */
    .issue:not([data-decision="untriaged"]) .decision-rail { grid-template-rows: 1fr; }
    .issue:not([data-decision="untriaged"]) .decision-rail .disclosure { display: none; }
    .decision-rail--fix { background: var(--teal); color: #fff; }
    .decision-rail--resolved { background: var(--resolved); color: #fff; }
    .decision-rail--wont-fix { background: var(--violet); color: #fff; }
    .decision-rail--reject { background: var(--red-strong); color: #fff; }
    .pill, .badge, .chip { display: inline-block; border: 1px solid transparent; border-radius: 999px; padding: 2px 9px; font-size: 11.5px; font-weight: 600; line-height: 1.5; white-space: nowrap; }
    .pill { border-color: var(--line); background: var(--paper); color: var(--ink); }
    .pill--uat { background: var(--blue-soft); color: var(--blue); }
    .pill--uat-unmatched, .pill--missing { background: var(--red-soft); color: var(--red); }
    .pill--device { border-color: var(--line); background: var(--paper); color: var(--ink); }
    .pill--device-device-unknown { color: var(--muted); }
    .pill--severity-critical, .pill--severity-high, .pill--severity-blocker { background: var(--red-strong); color: #fff; }
    .pill--severity-medium { background: var(--amber-soft); color: var(--amber); }
    /* Recommendation badges are dashed outlines in the outcome's hue: advisory, not yet a decision. */
    .badge { padding: 4px 12px; font-size: 14px; font-weight: 700; background: transparent; border: 2px dashed var(--muted); color: var(--muted); }
    .badge[hidden] { display: none; }
    .decision-value { font: 600 15px/1.3 var(--display); }
    .decision-value[hidden] { display: none; }
    .decision-value--fix { color: var(--teal); }
    .issue[data-resolved="true"] .decision-value--fix { color: var(--resolved); }
    .issue[data-resolved="true"] .summary-status { background: rgba(215, 243, 227, .72); }
    .decision-value--wont-fix { color: var(--violet); }
    .decision-value--reject { color: var(--red); }
    .badge--approve { border-color: var(--teal); color: var(--teal); }
    .badge--approve-wont-fix { border-color: var(--violet); color: var(--violet); }
    .badge--reject { border-color: var(--red-strong); color: var(--red); }
    .chip { background: var(--paper); border-color: var(--line); color: var(--muted); }
    .chip--reproduced, .chip--aligned { background: var(--teal-soft); border-color: transparent; color: var(--teal); }
    .chip--partially-reproduced, .chip--environment-blocked, .chip--insufficient-information, .chip--skipped, .chip--partially-aligned, .chip--unclear { background: var(--amber-soft); border-color: transparent; color: var(--amber); }
    .chip--not-reproduced, .chip--misaligned { background: var(--red-soft); border-color: transparent; color: var(--red); }
    .chip--unreproduced { background: var(--amber-soft); border-color: transparent; color: var(--amber); }
    .facts { display: flex; flex-wrap: wrap; gap: 6px 10px; align-items: center; margin: 0 0 12px; color: var(--muted); font-size: 12.5px; }
    .chip--workflow, .chip--in-progress { background: var(--blue-soft); border-color: transparent; color: var(--blue); }
    .chip[hidden] { display: none; }
    .chip--resolved { background: var(--resolved-soft); border-color: transparent; color: var(--resolved); }
    .resolved-tick { font-size: 15px; line-height: 1; }
    .resolved-tick[hidden] { display: none; }
    .resolve-button { border: 0; border-radius: 999px; background: var(--resolved); color: #fff; padding: 4px 10px; font-size: 12px; font-weight: 700; line-height: 1.4; cursor: pointer; }
    .resolve-button:hover { filter: brightness(1.05); }
    .resolve-button[hidden] { display: none; }
    .resolved-confirm { margin: 0; color: var(--resolved); font-weight: 700; }
    .resolved-confirm[hidden] { display: none; }
    /* The rail carries the decision itself; this chip only flags a pending draft or the work-order slot. */
    .decision-state { display: inline-block; border-radius: 999px; padding: 2px 9px; font-size: 11.5px; font-weight: 700; line-height: 1.5; white-space: nowrap; }
    .decision-state[hidden] { display: none; }
    .decision-state--pending { border: 1px dashed #cfcad9; background: var(--paper); color: var(--muted); }
    .decision-state--queued { background: var(--teal-soft); color: var(--teal); }
    /* Expanded body sits on a faint lavender wash so the white section cards lift off it. */
    .issue-detail { display: grid; gap: 14px; border-top: 1px solid rgba(255, 255, 255, .9); padding: 18px 18px 20px; background: linear-gradient(180deg, rgba(236, 233, 245, .55), rgba(248, 236, 236, .45)); }
    .verdict { display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr); gap: 14px; }
    .card, .block { border: 1px solid rgba(255, 255, 255, .95); border-radius: var(--radius); padding: 18px 20px; background: var(--paper); box-shadow: 0 6px 18px rgba(52, 41, 82, .05); }
    .block > :last-child { margin-bottom: 0; }
    /* Verdict tile: a solid colour block in the same spirit as the teal event cards, one hue per outcome. */
    .tile { display: grid; align-content: start; gap: 10px; border-radius: var(--radius); padding: 20px 22px 22px; color: #fff; box-shadow: 0 14px 34px rgba(31, 91, 93, .18); }
    .tile .label { color: inherit; opacity: .72; }
    .tile h3 { margin: 0; font: 600 26px/1.15 var(--display); letter-spacing: -.02em; }
    .tile-chips { display: flex; flex-wrap: wrap; gap: 6px; }
    .tile-chip { display: inline-block; border-radius: 999px; padding: 3px 10px; background: rgba(255, 255, 255, .2); font-size: 11.5px; font-weight: 600; line-height: 1.5; box-shadow: inset 0 0 0 1px rgba(255, 255, 255, .25); }
    .tile-text { margin: 4px 0 0; font-size: 14px; line-height: 1.55; opacity: .94; }
    .tile--approve { background: linear-gradient(150deg, #1c5557, #2a6f6f 65%, #327a76); }
    .tile--approve-wont-fix { background: linear-gradient(150deg, #5a48a3, #6a55b8 65%, #7a66c8); box-shadow: 0 14px 34px rgba(106, 85, 184, .22); }
    .tile--reject { background: linear-gradient(150deg, #ad3d38, #c94a44 65%, #d5584f); box-shadow: 0 14px 34px rgba(201, 74, 68, .22); }
    .tile--unreviewed { background: linear-gradient(150deg, #4a4b55, #5b5c66); }
    .card--decision { display: grid; align-content: start; gap: 12px; }
    .card--decision > .label { display: flex; align-items: center; gap: 8px; margin: 0; }
    .resolution { display: grid; gap: 6px; }
    .resolution .muted { margin: 0; font-size: 12.5px; }
    .pending-flag { display: inline-block; border-radius: 999px; background: var(--amber-strong); color: #2b1d05; padding: 0 8px; font-size: 10.5px; letter-spacing: .02em; text-transform: none; }
    .pending-flag[hidden] { display: none; }
    /* Segmented control: a soft track with pill segments, the chosen one filled in that decision's hue. */
    .segmented { display: flex; flex-wrap: wrap; gap: 3px; margin: 0; border: 0; padding: 4px; border-radius: 999px; background: var(--wash); }
    .segment { flex: 1 1 auto; }
    .segment input { position: absolute; opacity: 0; width: 1px; height: 1px; }
    .segment span { display: block; border-radius: 999px; padding: 6px 12px; font-size: 13px; font-weight: 600; text-align: center; color: var(--muted); cursor: pointer; transition: background .15s, color .15s; }
    .segment span:hover { color: var(--ink); }
    .segment input:checked + span { background: var(--ink); color: #fff; box-shadow: 0 4px 12px rgba(23, 24, 28, .18); }
    .segment--fix input:checked + span { background: var(--teal); }
    .segment--wont-fix input:checked + span { background: var(--violet); }
    .segment--reject input:checked + span { background: var(--red-strong); }
    .segment input:focus-visible + span { outline: 3px solid var(--focus); outline-offset: 2px; }
    .decision-actions { display: flex; flex-wrap: wrap; gap: 10px 16px; align-items: center; justify-content: space-between; }
    .decision-actions .button { margin-top: 0; }
    .button { border: 1px solid var(--ink); border-radius: 999px; background: var(--ink); color: #fff; padding: 8px 16px; font-size: 13px; font-weight: 600; cursor: pointer; transition: transform .15s, box-shadow .15s; }
    .button:not(:disabled):hover { transform: translateY(-1px); box-shadow: 0 6px 16px rgba(23, 24, 28, .16); }
    .button--ghost { background: transparent; color: var(--ink); }
    .button--quiet { border-color: var(--line); background: var(--paper); color: var(--ink); }
    .button:disabled { opacity: .45; cursor: default; }
    .button[hidden] { display: none; }
    .button--small { margin-top: 8px; padding: 5px 12px; font-size: 12px; }
    .recorded { flex: 1 1 200px; margin: 0; color: var(--muted); font-size: 12.5px; }
    .two-column { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
    .two-column--tight { gap: 10px 24px; margin-top: 8px; }
    .block h4 { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin: 0 0 12px; font: 600 16px/1.3 var(--display); }
    .block h4 .muted { font: 500 12.5px/1.4 ui-sans-serif, system-ui, sans-serif; }
    .block--validation-pending { background: linear-gradient(160deg, #f7f5fb, #fbf3f1); }
    .steps li, .reproductions li { margin-bottom: 6px; }
    .media-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 12px; margin: 4px 0 0; }
    .media-grid--compact { grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); margin: 8px 0 4px; }
    .media { overflow: hidden; margin: 0; border: 1px solid var(--line); border-radius: 12px; background: var(--wash); }
    .media img, .media video { display: block; width: 100%; height: 170px; background: #1b1a20; object-fit: contain; }
    .media-grid--compact .media img, .media-grid--compact .media video { height: 120px; }
    .media figcaption { overflow: hidden; padding: 7px 10px; font-size: 11px; text-overflow: ellipsis; white-space: nowrap; }
    .media figcaption a { font-weight: 600; text-decoration: none; }
    .media--file .file-link { height: 170px; }
    .inline-detail { margin: 6px 0; }
    .inline-detail > summary { cursor: pointer; color: var(--ink); font-weight: 600; font-size: 13px; }
    .inline-detail[open] > summary { margin-bottom: 6px; }
    .evidence-list { display: flex; flex-wrap: wrap; gap: 10px; margin: 6px 0 10px; }
    .evidence { overflow: hidden; width: 150px; border: 1px solid var(--line); border-radius: 12px; background: var(--wash); color: var(--ink); text-decoration: none; }
    .evidence img { display: block; width: 100%; height: 115px; object-fit: cover; object-position: top; }
    .evidence span { display: block; overflow: hidden; padding: 7px 8px; font-size: 10px; text-overflow: ellipsis; white-space: nowrap; }
    .file-link { display: grid !important; height: 70px; place-items: center; color: var(--teal); font-size: 12px !important; text-decoration: none; }
    .more-detail > summary { cursor: pointer; color: var(--ink); font: 600 16px/1.3 var(--display); list-style: none; display: flex; align-items: center; justify-content: space-between; }
    .more-detail > summary::-webkit-details-marker { display: none; }
    .more-detail > summary::after { content: ""; width: 9px; height: 9px; margin-right: 6px; border: solid var(--muted); border-width: 0 2px 2px 0; transform: rotate(45deg); }
    .more-detail[open] > summary { margin-bottom: 14px; }
    .more-detail[open] > summary::after { transform: rotate(-135deg); }
    .links { margin: 0; padding: 0 6px; color: var(--muted); font-size: 13px; }
    .save-status { margin: 8px 0 0; color: var(--red); font-size: 12.5px; font-weight: 600; }
    .save-status[hidden] { display: none; }
    .issue-brief { width: 100%; height: 140px; margin-top: 8px; border: 1px solid var(--line); border-radius: 8px; padding: 8px; font: 12px/1.4 ui-monospace, SFMono-Regular, Menlo, monospace; }
    .issue-brief[hidden] { display: none; }
    @media (max-width: 760px) {
      .page { width: min(100% - 20px, 1120px); margin-top: 18px; margin-bottom: 48px; }
      .generated { text-align: left; }
      .issue-summary { grid-template-columns: minmax(0, 1fr) 44px; }
      .summary-status { grid-column: 1; border-left: 0; border-top: 1px solid var(--line); grid-auto-flow: column; align-items: center; }
      .decision-rail { grid-column: 2; grid-row: 1 / span 2; }
      .issue[data-decision="untriaged"] .issue-summary { grid-template-columns: 44px minmax(0, 1fr); }
      .issue[data-decision="untriaged"] .decision-rail { grid-column: 1; grid-row: 1 / span 2; }
      .issue[data-decision="untriaged"] .summary-main, .issue[data-decision="untriaged"] .summary-status { grid-column: 2; }
      .verdict, .two-column { grid-template-columns: 1fr; }
    }
"""


DASHBOARD_SCRIPT = r"""
(() => {
  const dataNode = document.getElementById('triage-data');
  if (!dataNode) return;
  const payload = JSON.parse(dataNode.textContent);
  const storageKey = 'applause-review:' + (payload.run_id || 'legacy') + ':' + (payload.source_sha256 || payload.build || 'queue');
  const DECISION_LABELS = { untriaged: 'Undecided', fix: 'Approve & fix', wont_fix: "Approve, won't fix", reject: 'Reject' };
  const displayDecision = (value) => Object.prototype.hasOwnProperty.call(DECISION_LABELS, value) ? value : 'untriaged';
  const USER_RESOLVED_WORKFLOW = ['verified', 'closed'];
  const IN_PROGRESS_WORKFLOW = ['investigating', 'awaiting_approval', 'implementing'];
  const issuesById = {};
  payload.issues.forEach((issue) => { issuesById[issue.id] = issue; });
  const isUserResolved = (workflow) => USER_RESOLVED_WORKFLOW.indexOf(workflow) !== -1

  const emptyState = () => ({ drafts: {} });

  // Drop drafts that now match triage.json so the page only shows genuinely pending decisions.
  const reconcile = (stored) => {
    if (!stored || typeof stored !== 'object' || !stored.drafts) return emptyState();
    const drafts = {};
    Object.keys(stored.drafts).forEach((id) => {
      if (!issuesById[id]) return;
      const candidate = stored.drafts[id] || {};
      const draft = {};
      if (candidate.decision !== undefined && displayDecision(candidate.decision) === candidate.decision && candidate.decision !== issuesById[id].recorded.decision) draft.decision = candidate.decision;
      if (candidate.resolved !== undefined && !!candidate.resolved !== isUserResolved(issuesById[id].recorded.workflow_status)) draft.resolved = !!candidate.resolved;
      if (draft.decision !== undefined || draft.resolved !== undefined) drafts[id] = draft;
    });
    return { drafts };
  };

  const loadState = () => {
    try {
      return reconcile(JSON.parse(localStorage.getItem(storageKey) || 'null'));
    } catch (error) {
      return emptyState();
    }
  };
  let state = loadState();
  let activeFilter = 'active';
  const saveNotes = {};

  const saveState = () => {
    try { localStorage.setItem(storageKey, JSON.stringify(state)); } catch (error) { /* storage unavailable; drafts stay in memory */ }
  };

  const recordedView = (id) => {
    const recorded = issuesById[id].recorded;
    const queued = recorded.workflow_status === 'queued';
    return {
      decision: recorded.decision,
      queued: queued,
      queue_position: queued ? recorded.queue_position : null,
    };
  };

  const effectiveDecision = (id) => {
    const draft = state.drafts[id] || {};
    return draft.decision !== undefined ? draft.decision : issuesById[id].recorded.decision;
  };

  // Approve records the tester report. It does not add the issue to a batch work order.
  const effectiveView = (id) => ({
    decision: effectiveDecision(id),
    queued: false,
    queue_position: null,
  });

  const decisionDiffers = (id) => {
    const current = effectiveView(id);
    const recorded = recordedView(id);
    if (current.decision !== recorded.decision) return true;
    const recordedResolved = recorded.decision === 'fix' && isUserResolved(issuesById[id].recorded.workflow_status);
    return effectiveResolved(id) !== recordedResolved;
  };

  // A leftover queue slot is cleared quietly. It is not a decision the user still has to confirm.
  const needsUnqueue = (id) => recordedView(id).queued;

  const isPending = (id) => decisionDiffers(id) || needsUnqueue(id);

  const effectiveResolved = (id) => {
    if (effectiveDecision(id) !== 'fix') return false;
    const draft = state.drafts[id] || {};
    if (draft.resolved !== undefined) return !!draft.resolved;
    return isUserResolved(issuesById[id].recorded.workflow_status);
  };

  const resolutionOf = (id, decision) => {
    if (decision !== 'fix') return '';
    if (effectiveResolved(id)) return 'resolved';
    if (IN_PROGRESS_WORKFLOW.indexOf(issuesById[id].recorded.workflow_status) !== -1) return 'in_progress';
    return '';
  };

  const describe = (view) => DECISION_LABELS[view.decision];
  const isFinal = (decision) => decision === 'wont_fix' || decision === 'reject';

  const storeDraft = (id, draft) => {
    if (draft.decision === undefined && draft.resolved === undefined) delete state.drafts[id];
    else state.drafts[id] = draft;
  };

  const setDecision = (id, value) => {
    const draft = Object.assign({}, state.drafts[id] || {});
    if (value === issuesById[id].recorded.decision) delete draft.decision;
    else draft.decision = value;
    if (value !== 'fix') delete draft.resolved;
    storeDraft(id, draft);
  };

  const setResolved = (id, value) => {
    if (effectiveDecision(id) !== 'fix') return;
    const draft = Object.assign({}, state.drafts[id] || {});
    if (value === isUserResolved(issuesById[id].recorded.workflow_status)) delete draft.resolved;
    else draft.resolved = value;
    storeDraft(id, draft);
  };

  const matchesFilter = (article) => {
    switch (activeFilter) {
      case 'all': return true;
      case 'active': return article.dataset.resolved !== 'true' || article.dataset.reviewRequired === 'true';
      case 'resolved': return article.dataset.resolved === 'true';
      case 'undecided': return article.dataset.decision === 'untriaged';
      case 'queued': return article.dataset.queued === 'true';
      case 'pending': return article.dataset.pending === 'true';
      case 'validated': return article.dataset.validated === 'true';
      default: return article.dataset.recommendation === activeFilter;
    }
  };

  const renderIssue = (issue) => {
    const article = document.getElementById('issue-' + issue.id);
    if (!article) return false;
    const current = effectiveView(issue.id);
    const pending = decisionDiffers(issue.id);
    // Won't fix and Reject are the resolution in themselves, so they read as settled straight away.
    const showPending = pending && !isFinal(current.decision);
    article.classList.toggle('is-pending', showPending);
    article.classList.toggle('is-queued', current.queued);
    article.dataset.decision = current.decision;
    article.dataset.queued = current.queued ? 'true' : 'false';
    article.dataset.pending = pending ? 'true' : 'false';
    article.querySelectorAll('input[data-role="decision"]').forEach((radio) => { radio.checked = radio.value === current.decision; });
    const resolution = resolutionOf(issue.id, current.decision);
    const resolved = resolution === 'resolved';
    article.dataset.resolved = resolved ? 'true' : 'false';
    article.dataset.reviewRequired = issue.review_required ? 'true' : 'false';
    const sourceReview = article.querySelector('[data-role="source-review"]');
    if (sourceReview) sourceReview.hidden = !issue.review_required;
    const decided = current.decision !== 'untriaged';
    const decisionLabel = article.querySelector('[data-role="decision-label"]');
    if (decisionLabel) decisionLabel.textContent = decided ? 'Applause decision' : 'Recommendation';
    const decisionValue = article.querySelector('[data-role="decision-value"]');
    if (decisionValue) {
      decisionValue.hidden = !decided;
      decisionValue.textContent = decided ? DECISION_LABELS[current.decision] : '';
      decisionValue.className = 'decision-value decision-value--' + current.decision.replace(/_/g, '-');
    }
    const recommendationBadge = article.querySelector('[data-role="recommendation-badge"]');
    if (recommendationBadge) recommendationBadge.hidden = decided;
    const decisionRail = article.querySelector('[data-role="decision-rail"]');
    if (decisionRail) {
      const railLabel = resolved ? 'Resolved' : (current.decision === 'untriaged' ? 'Pending' : DECISION_LABELS[current.decision]);
      decisionRail.className = 'decision-rail decision-rail--' + (resolved ? 'resolved' : current.decision.replace(/_/g, '-'));
      decisionRail.querySelector('[data-role="decision-rail-text"]').textContent = railLabel;
    }
    const decisionState = article.querySelector('[data-role="decision-state"]');
    if (decisionState) {
      const note = showPending ? 'Pending changes' : '';
      decisionState.hidden = !note;
      decisionState.textContent = note;
      decisionState.className = 'decision-state decision-state--' + (showPending ? 'pending' : 'queued');
    }
    const pendingFlag = article.querySelector('[data-role="pending-flag"]');
    if (pendingFlag) pendingFlag.hidden = !showPending;
    const recordIssue = article.querySelector('[data-action="record-issue"]');
    if (recordIssue) recordIssue.hidden = !canRecordLocally || !isPending(issue.id);
    const saveStatus = article.querySelector('[data-role="save-status"]');
    if (saveStatus) {
      const note = saveNotes[issue.id] || '';
      saveStatus.hidden = !note;
      saveStatus.textContent = note;
    }
    const recordedNode = article.querySelector('[data-role="recorded"]');
    if (recordedNode) {
      recordedNode.hidden = !showPending;
      recordedNode.textContent = showPending ? 'Not in triage.json yet. Still recorded as ' + describe(recordedView(issue.id)) + '.' : '';
    }
    const approved = current.decision === 'fix';
    article.querySelectorAll('[data-action="mark-resolved"]').forEach((button) => { button.hidden = !(approved && !resolved); });
    const acceptRecommendation = article.querySelector('[data-action="accept-recommendation"]');
    if (acceptRecommendation) acceptRecommendation.hidden = current.decision === 'fix';
    const tick = article.querySelector('[data-role="resolved-tick"]');
    if (tick) tick.hidden = !resolved;
    const inProgressChip = article.querySelector('[data-role="in-progress-chip"]');
    if (inProgressChip) inProgressChip.textContent = payload.kind === "retest" && issuesById[issue.id].recorded.workflow_status === "awaiting_approval" ? "Retest pending" : "Implementing";
    if (inProgressChip) inProgressChip.hidden = resolution !== 'in_progress';
    const resolutionPanel = article.querySelector('[data-role="resolution-panel"]');
    if (resolutionPanel) resolutionPanel.hidden = !approved;
    const resolvedConfirm = article.querySelector('[data-role="resolved-confirm"]');
    if (resolvedConfirm) resolvedConfirm.hidden = !resolved;
    const resolutionNote = article.querySelector('[data-role="resolution-note"]');
    if (resolutionNote) {
      resolutionNote.textContent = resolved
        ? 'Saved as resolved in this queue. Applause updates only when you mark the ticket there.'
        : 'Marks this approved issue resolved in the queue.';
    }
    article.hidden = !matchesFilter(article);
    return pending;
  };

  const renderFilterCounts = () => {
    const counts = { all: 0, active: 0, resolved: 0, validated: 0, undecided: 0, queued: 0, pending: 0 };
    payload.issues.forEach((issue) => {
      const article = document.getElementById('issue-' + issue.id);
      if (!article) return;
      counts.all += 1;
      if (article.dataset.resolved === 'true') counts.resolved += 1;
      if (article.dataset.resolved !== 'true' || article.dataset.reviewRequired === 'true') counts.active += 1;
      counts[article.dataset.recommendation] = (counts[article.dataset.recommendation] || 0) + 1;
      if (article.dataset.validated === 'true') counts.validated += 1;
      if (article.dataset.decision === 'untriaged') counts.undecided += 1;
      if (article.dataset.queued === 'true') counts.queued += 1;
      if (article.dataset.pending === 'true') counts.pending += 1;
    });
    document.querySelectorAll('[data-count]').forEach((node) => { node.textContent = String(counts[node.dataset.count] || 0); });
    document.querySelectorAll('.filter').forEach((button) => { button.setAttribute('aria-pressed', button.dataset.filter === activeFilter ? 'true' : 'false'); });
  };

  let canRecordLocally = false;
  let saveChain = Promise.resolve();
  let savesInFlight = 0;
  let knownRevision = '';
  let pullTimer = 0;

  const changeFromIssue = (issue) => ({
    id: issue.id,
    uat_id: issue.uat_id,
    title: issue.title,
    decision: effectiveDecision(issue.id),
    queued: false,
    queue_position: null,
    resolved: effectiveResolved(issue.id),
  });

  const buildReview = (issueId) => {
    const scoped = issueId ? payload.issues.filter((issue) => issue.id === issueId) : payload.issues.filter((issue) => isPending(issue.id));
    return {
      schema: 'applause-review/1',
      build: payload.build,
      cycle: payload.cycle,
      run_id: payload.run_id || "",
      source_file: payload.source_file,
      source_sha256: payload.source_sha256,
      dashboard_generated_at: payload.generated_at,
      exported_at: new Date().toISOString(),
      scope: 'issue',
      scope_id: issueId || (scoped[0] ? scoped[0].id : null),
      queue: [],
      changes: scoped.map(changeFromIssue),
    };
  };

  const buildBrief = (review) => {
    const lines = [];
    const change = (review.changes && review.changes[0]) || {};
    const scopedId = review.scope_id || change.id || '';
    lines.push('Single issue task · ' + (review.build || 'queue') + (scopedId ? ' · #' + scopedId : ''));
    if (review.cycle) lines.push('Cycle: ' + review.cycle);
    lines.push('Source: ' + (review.source_file || 'unknown') + ' (sha256 ' + String(review.source_sha256 || '').slice(0, 12) + ')');
    lines.push('Exported: ' + review.exported_at);
    lines.push('');
    lines.push('Work only issue #' + scopedId + (change.uat_id ? ' (' + change.uat_id + ')' : '') + '.');
    lines.push('Decision: ' + (DECISION_LABELS[change.decision] || change.decision || 'unchanged') + (change.resolved ? ' · resolved' : ''));
    lines.push('Validate this tester report, then implement only this issue.');
    lines.push('Stop when this issue is done. Do not start, validate, or fix any other issue.');
    lines.push('');
    lines.push(JSON.stringify(review, null, 2));
    return lines.join('\n');
  };

  const setStatus = (message, issueId) => {
    if (!issueId) return;
    if (message) saveNotes[issueId] = message;
    else delete saveNotes[issueId];
  };

  const render = () => {
    payload.issues.forEach((issue) => { renderIssue(issue); });
    renderFilterCounts();
  };

  const commit = (options) => {
    saveState();
    render();
    if (options && options.save) persistDecisions(options.issueId);
  };

  const legacyCopy = (text) => {
    const scratch = document.createElement('textarea');
    scratch.value = text;
    scratch.setAttribute('readonly', '');
    scratch.style.position = 'fixed';
    scratch.style.opacity = '0';
    document.body.append(scratch);
    scratch.select();
    let copied = false;
    try { copied = document.execCommand('copy'); } catch (error) { copied = false; }
    scratch.remove();
    return copied;
  };

  const copyText = (text) => {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text).then(() => true, () => legacyCopy(text));
    }
    return Promise.resolve(legacyCopy(text));
  };

  const copyIssueRef = (button) => {
    const text = button.dataset.copy || '';
    copyText(text).then((copied) => {
      if (!copied) {
        const issue = button.closest('.issue');
        setStatus('Clipboard blocked. Copy ' + text + ' manually.', issue && issue.dataset.id);
        render();
        return;
      }
      button.classList.add('is-copied');
      window.clearTimeout(button.copyTimer);
      button.copyTimer = window.setTimeout(() => { button.classList.remove('is-copied'); }, 1400);
    });
  };

  const showIssueBrief = (issueId, brief) => {
    const article = document.getElementById('issue-' + issueId);
    const field = article && article.querySelector('[data-role="issue-brief"]');
    if (!field) return;
    field.hidden = false;
    field.value = brief;
    field.focus();
    field.select();
  };

  const copyBrief = (review, button) => {
    const brief = buildBrief(review);
    copyText(brief).then((copied) => {
      if (!copied) {
        setStatus('Clipboard blocked. The brief is selected on this card.', review.scope_id);
        render();
        showIssueBrief(review.scope_id, brief);
        return;
      }
      if (!button) return;
      const original = button.dataset.label || button.textContent;
      button.dataset.label = original;
      button.textContent = 'Copied — this issue only';
      window.clearTimeout(button.copyTimer);
      button.copyTimer = window.setTimeout(() => { button.textContent = button.dataset.label; }, 1600);
    });
  };

  const recordReview = (review) => {
    return fetch('/__applause__/apply-review', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(review),
    }).then((response) => response.text().then((text) => {
      let parsed = null;
      try { parsed = text ? JSON.parse(text) : null; } catch (error) { parsed = null; }
      if (!response.ok) {
        throw new Error((parsed && parsed.error) || text || ('Recorder returned ' + response.status));
      }
      return parsed;
    }));
  };

  const applyServerIssues = (entries) => {
    if (!entries) return;
    entries.forEach((entry) => {
      const id = String(entry.id);
      const issue = issuesById[id];
      if (!issue) return;
      if (entry.decision !== undefined) issue.recorded.decision = displayDecision(entry.decision);
      if (entry.workflow_status !== undefined) issue.recorded.workflow_status = entry.workflow_status;
      if (Object.prototype.hasOwnProperty.call(entry, 'queue_position')) issue.recorded.queue_position = entry.queue_position;
      if (entry.implemented !== undefined) issue.recorded.implemented = !!entry.implemented;
      if (entry.review_required !== undefined) issue.review_required = !!entry.review_required;
      const draft = state.drafts[id];
      if (draft) {
        if (draft.decision === issue.recorded.decision) delete draft.decision;
        if (draft.resolved !== undefined && !!draft.resolved === isUserResolved(issue.recorded.workflow_status)) delete draft.resolved;
        if (draft.decision === undefined && draft.resolved === undefined) delete state.drafts[id];
      }
    });
    saveState();
  };

  const applySaveResult = (result) => {
    if (result && result.snapshot) {
      knownRevision = String(result.snapshot.revision || knownRevision);
      applyServerIssues(result.snapshot.issues);
      return;
    }
    applyServerIssues((result && result.applied) || []);
  };

  // Each acceptance click is its own review, sent in order so a later click cannot be overwritten by an earlier response.
  const persistDecisions = (issueId) => {
    if (!canRecordLocally) return saveChain;
    if (issueId) {
      if (!isPending(issueId)) return saveChain;
    } else if (!payload.issues.some((issue) => isPending(issue.id))) {
      return saveChain;
    }
    const review = buildReview(issueId || undefined);
    const ids = issueId ? [issueId] : review.changes.map((change) => change.id);
    savesInFlight += 1;
    ids.forEach((id) => setStatus('', id));
    render();
    saveChain = saveChain.then(() => recordReview(review).then((result) => {
      applySaveResult(result);
      savesInFlight = Math.max(0, savesInFlight - 1);
      ids.forEach((id) => setStatus('', id));
      render();
    }).catch((error) => {
      savesInFlight = Math.max(0, savesInFlight - 1);
      ids.forEach((id) => setStatus('Not saved (' + error.message + '). Use Retry save on this issue.', id));
      render();
    }));
    return saveChain;
  };

  const pullState = () => {
    if (!canRecordLocally || savesInFlight > 0) return;
    fetch('/__applause__/state', { cache: 'no-store' }).then((response) => {
      if (!response.ok) throw new Error('missing');
      return response.json();
    }).then((snapshot) => {
      if (!snapshot || savesInFlight > 0) return;
      if ((snapshot.run_id || "") !== (payload.run_id || "")) {
        setOriginMode(false, "This cycle is archived. Open the current cycle dashboard to save decisions.");
        disableArchivedControls();
        return;
      }
      const revision = String(snapshot.revision || '');
      if (revision && revision === knownRevision) return;
      knownRevision = revision || knownRevision;
      applyServerIssues(snapshot.issues);
      render();
    }).catch(() => {});
  };

  document.addEventListener('change', (event) => {
    const target = event.target;
    if (!(target instanceof HTMLInputElement)) return;
    if (target.dataset.role === 'decision') { setDecision(target.dataset.id, target.value); commit({ save: true, issueId: target.dataset.id }); }
  });

  document.addEventListener('click', (event) => {
    // There is no Undecided segment; clicking the chosen segment again clears the draft instead.
    if (event.target instanceof HTMLInputElement && event.target.dataset.role === 'decision' && effectiveDecision(event.target.dataset.id) === event.target.value) {
      setDecision(event.target.dataset.id, issuesById[event.target.dataset.id].recorded.decision);
      commit();
      return;
    }
    const button = event.target.closest('[data-action], [data-filter]');
    if (!button) return;
    if (button.dataset.filter) {
      activeFilter = button.dataset.filter;
      render();
      return;
    }
    const id = button.dataset.id;
    switch (button.dataset.action) {
      case 'mark-resolved':
        event.preventDefault();
        event.stopPropagation();
        setResolved(id, true);
        commit({ save: true, issueId: id });
        break;
      case 'accept-recommendation':
        setDecision(id, issuesById[id].recommended_decision);
        commit({ save: true, issueId: id });
        break;
      case 'copy-issue-brief':
        copyBrief(buildReview(id), button);
        break;
      case 'copy-issue-ref':
        event.preventDefault();
        event.stopPropagation();
        copyIssueRef(button);
        break;
      case 'record-issue':
        persistDecisions(id);
        break;
      default:
        break;
    }
  });

  const setOriginMode = (ready, message) => {
    canRecordLocally = ready;
    const banner = document.querySelector('[data-role="origin-banner"]');
    if (banner) {
      banner.hidden = !message;
      banner.textContent = message || '';
    }
    render();
    if (ready && !pullTimer) {
      pullTimer = window.setInterval(pullState, 1200);
      if (payload.issues.some((issue) => isPending(issue.id))) persistDecisions();
      else pullState();
    }
  };

  const disableArchivedControls = () => {
    document.querySelectorAll('input[data-role="decision"], [data-action="mark-resolved"], [data-action="accept-recommendation"], [data-action="record-issue"]').forEach((element) => { element.disabled = true; });
  };

  const probeRecorder = () => {
    if (payload.read_only) {
      setOriginMode(false, 'Archived cycle: decisions and evidence are preserved here as read-only history.');
      disableArchivedControls();
      return;
    }
    const fileMessage = 'This file cannot save decisions. In the project terminal run ./serve-triage — it opens the recording tab.';
    const wrongServer = 'This localhost tab cannot save. Stop the other server and run ./serve-triage.';
    if (location.protocol === 'file:') {
      setOriginMode(false, fileMessage);
      return;
    }
    const isLocal = (location.protocol === 'http:' || location.protocol === 'https:') && (location.hostname === '127.0.0.1' || location.hostname === 'localhost');
    if (!isLocal) {
      setOriginMode(false, fileMessage);
      return;
    }
    fetch('/__applause__/status', { cache: 'no-store' }).then((response) => {
      if (!response.ok) throw new Error('missing');
      return response.json();
    }).then((data) => {
      const currentCycle = (data.run_id || '') === (payload.run_id || '');
      setOriginMode(!!data.recorder && currentCycle, currentCycle ? (data.recorder ? '' : wrongServer) : 'Archived cycle: open the current cycle dashboard to save decisions.');
      if (!currentCycle) disableArchivedControls();
    }).catch(() => {
      setOriginMode(false, wrongServer);
    });
  };

  render();
  probeRecorder();
})();
"""


def render_dashboard(data: dict[str, Any]) -> str:
    issues = [display_issue(issue) for issue in data.get("issues", [])]
    source = data.get("source", {})
    default_issue = next(
        (
            issue for issue in issues
            if issue.get("validation", {}).get("result") != "not_attempted" and issue.get("decision", "untriaged") == "untriaged"
        ),
        None,
    )
    default_id = str(default_issue.get("id", "")) if default_issue else ""
    cycle_name = data.get("run", {}).get("cycle", {}).get("name") or next((issue.get("applause", {}).get("test_cycle") for issue in issues if issue.get("applause", {}).get("test_cycle")), "")
    build_name = next((issue.get("applause", {}).get("build") for issue in issues if issue.get("applause", {}).get("build")), "")
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    imported_at = str(source.get("imported_at") or "")[:16].replace("T", " ")

    payload = {
        "run_id": data.get("run", {}).get("name", ""),
        "read_only": data.get("run", {}).get("status") == "archived",
        "kind": data.get("run", {}).get("kind", "full"),
        "build": build_name,
        "cycle": cycle_name,
        "source_file": source.get("source_file", ""),
        "source_sha256": source.get("sha256", ""),
        "generated_at": generated_at,
        "issues": [issue_payload(issue) for issue in issues],
    }
    # Escaping "<" keeps the JSON safe inside a script element regardless of tester-supplied text.
    embedded_payload = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
    issue_list = "".join(render_issue(issue, str(issue.get("id")) == default_id, data.get("run", {}).get("kind") == "retest") for issue in issues)
    history_links = " · ".join(
        (f'<strong>{escaped(entry["name"])} ({"current" if entry["status"] == "active" else "archived"})</strong>' if entry["name"] == data.get("run", {}).get("name") else
         f'<a href="../{escaped(entry["name"])}/TRIAGE.html">{escaped(entry["name"])}{" (current)" if entry["status"] == "active" else ""}</a>')
        for entry in data.get("cycle_history", [])
    )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escaped(data.get("run", {}).get("name") or "Applause review")} · {escaped(build_name or 'Issues')}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Outfit:wght@500;600;700&display=swap">
  <style>{DASHBOARD_STYLES}</style>
</head>
<body>
  <main class="page">
    <header class="page-header">
      <div>
        <span class="eyebrow">{escaped(build_name or 'Applause')}</span>
        <h1>Applause issue review{(" · " + escaped(data["run"]["name"])) if data.get("run") else ""}</h1>
        <div class="subtitle">{escaped(cycle_name or 'Imported Applause issues')}{(' · Applause cycle #' + escaped(data['run']['cycle']['id'])) if data.get('run', {}).get('cycle', {}).get('id') else ''}</div>
      </div>
      <div class="generated">Export imported {escaped(imported_at or 'unknown')} · <a href="triage.json">triage.json</a></div>
    </header>
    <p class="origin-banner" data-role="origin-banner" hidden></p>
    {f'<nav class="links" aria-label="Cycle history">Cycle history: {history_links}</nav>' if history_links else ''}

    {render_filters(issues)}

    <section class="issue-list" aria-label="Applause issues">
      {issue_list}
    </section>

  </main>

  <script type="application/json" id="triage-data">{embedded_payload}</script>
  <script>{DASHBOARD_SCRIPT}</script>
</body>
</html>
"""


ISSUE_PAGE_STYLES = """
    :root { color-scheme: light; --ink: #17181c; --muted: #7b7e88; --line: #e6e3ec; --paper: #fff; --wash: #f6f4f9; --teal: #1f5b5d; --shadow: 0 10px 30px rgba(52, 41, 82, .07); --display: "Outfit", ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; }
    * { box-sizing: border-box; }
    body { margin: 0; min-height: 100vh; color: var(--ink); font: 14.5px/1.6 ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: #f2eff6; }
    body::before { content: ""; position: fixed; inset: 0; z-index: -1; background: linear-gradient(135deg, #ecebf7 0%, #f5f2f8 40%, #f8ebeb 75%, #f6dfdb 100%); }
    a { color: var(--teal); font-weight: 600; overflow-wrap: anywhere; }
    .page { width: min(880px, calc(100% - 32px)); margin: 28px auto 60px; }
    .page-nav { display: flex; flex-wrap: wrap; gap: 8px 20px; justify-content: space-between; margin-bottom: 14px; font-size: 13px; }
    .page-nav a { color: var(--ink); text-decoration-color: #c9c3d6; }
    .record { border: 1px solid rgba(255, 255, 255, .95); border-radius: 20px; padding: 26px 30px 30px; background: var(--paper); box-shadow: var(--shadow); }
    h1 { margin: 0 0 6px; font: 600 26px/1.25 var(--display); letter-spacing: -.02em; }
    h2 { margin: 28px 0 8px; padding-top: 18px; border-top: 1px solid var(--line); font: 600 17px/1.3 var(--display); }
    h1 + blockquote { margin-top: 12px; }
    blockquote { margin: 0 0 10px; border-left: 3px solid var(--line); padding: 2px 0 2px 12px; color: var(--muted); font-size: 13px; }
    p, ul { margin: 0 0 10px; }
    ul { padding-left: 20px; }
    li { margin-bottom: 4px; white-space: pre-wrap; overflow-wrap: anywhere; }
    code { border-radius: 6px; padding: 1px 6px; background: var(--wash); font: 500 12.5px ui-monospace, SFMono-Regular, Menlo, monospace; }
    em { color: var(--muted); }
    p { white-space: pre-wrap; overflow-wrap: anywhere; }
"""


def inline_markdown(text: str) -> str:
    """Render the small inline subset our generated Markdown uses, on already-escaped text."""
    placeholders: list[str] = []

    def stash(markup: str) -> str:
        placeholders.append(markup)
        return f"\x00{len(placeholders) - 1}\x00"

    text = re.sub(r"`([^`]+)`", lambda match: stash(f"<code>{match.group(1)}</code>"), text)
    text = re.sub(
        r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
        lambda match: stash(f'<a href="{match.group(2)}" target="_blank" rel="noreferrer">{match.group(1)}</a>'),
        text,
    )
    text = re.sub(
        r"https?://[^\s<]+",
        lambda match: stash(f'<a href="{match.group(0)}" target="_blank" rel="noreferrer">{match.group(0)}</a>'),
        text,
    )
    text = re.sub(r"(?<!\w)_([^_\n]+)_(?!\w)", r"<em>\1</em>", text)
    return re.sub(r"\x00(\d+)\x00", lambda match: placeholders[int(match.group(1))], text)


def markdown_to_html(markdown_text: str) -> str:
    """Convert the generated issue-record Markdown (headings, quotes, bullets, paragraphs) to HTML."""
    blocks: list[str] = []
    paragraph_lines: list[str] = []
    list_items: list[str] = []

    def flush() -> None:
        if paragraph_lines:
            paragraph_text = "\n".join(paragraph_lines)
            blocks.append(f"<p>{inline_markdown(html.escape(paragraph_text))}</p>")
            paragraph_lines.clear()
        if list_items:
            blocks.append("<ul>" + "".join(f"<li>{inline_markdown(html.escape(item))}</li>" for item in list_items) + "</ul>")
            list_items.clear()

    for line in markdown_text.splitlines():
        stripped = line.strip()
        if not stripped:
            flush()
        elif stripped.startswith("# "):
            flush()
            blocks.append(f"<h1>{inline_markdown(html.escape(stripped[2:]))}</h1>")
        elif stripped.startswith("## "):
            flush()
            blocks.append(f"<h2>{inline_markdown(html.escape(stripped[3:]))}</h2>")
        elif stripped.startswith("> "):
            flush()
            blocks.append(f"<blockquote>{inline_markdown(html.escape(stripped[2:]))}</blockquote>")
        elif stripped.startswith("- "):
            if paragraph_lines:
                flush()
            list_items.append(stripped[2:])
        elif list_items:
            # A multi-line field value continues the bullet it belongs to rather than starting a paragraph.
            list_items[-1] += "\n" + stripped
        else:
            paragraph_lines.append(line.rstrip())
    flush()
    return "\n".join(blocks)


def render_issue_page(issue_id: Any, markdown_text: str) -> str:
    """Browser-friendly twin of issues/<id>.md so the record opens from the dashboard in any browser."""
    filename = issue_filename(issue_id)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Issue {escaped(issue_id)} · Applause record</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Outfit:wght@500;600;700&display=swap">
  <style>{ISSUE_PAGE_STYLES}</style>
</head>
<body>
  <main class="page">
    <nav class="page-nav" aria-label="Issue record navigation">
      <a href="../TRIAGE.html#issue-{escaped(issue_id)}">&larr; Back to the dashboard</a>
      <a href="{escaped(filename)}.md">Markdown source</a>
    </nav>
    <article class="record">
{markdown_to_html(markdown_text)}
    </article>
  </main>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("triage_path", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    triage_path = args.triage_path.expanduser().resolve()
    output_path = args.output.expanduser().resolve() if args.output else triage_path.parent / "TRIAGE.html"
    data = json.loads(triage_path.read_text(encoding="utf-8"))
    output_path.write_text(render_dashboard(data), encoding="utf-8")
    print(output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
