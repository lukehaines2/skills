#!/usr/bin/env python3
"""Record a dashboard review (decisions, rationale, work queue) into triage.json.

The review file is produced by TRIAGE.html ("Download review file" or the JSON inside
"Copy agent brief"). Only user-owned fields are written: decision, decision_rationale,
workflow_status (queued/untriaged, or verified when the user marks an approved issue
resolved) and queue_position. Every write goes through the same validation and atomic
path as update_triage_queue.py.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from update_triage_queue import read_queue, apply_issue_patch, validate_queue, write_queue, write_views
from cycle_runs import resolve_queue
from triage_model import DECISIONS


REVIEW_SCHEMA = "applause-review/1"
QUEUEABLE_STATES = {"untriaged", "queued"}


def load_review(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    try:
        review = json.loads(text)
    except json.JSONDecodeError:
        # The agent brief wraps the JSON in prose; recover the object that starts the JSON block.
        start = text.find('{\n  "schema"')
        if start == -1:
            raise
        review = json.loads(text[start:])
    if not isinstance(review, dict) or review.get("schema") != REVIEW_SCHEMA:
        raise ValueError(f"Review file must be a {REVIEW_SCHEMA} object exported from TRIAGE.html.")
    if not isinstance(review.get("changes"), list):
        raise ValueError("Review file has no 'changes' list.")
    return review


def check_source(review: dict[str, Any], data: dict[str, Any], allow_mismatch: bool) -> str | None:
    run_id = data.get("run", {}).get("name", "")
    if run_id and review.get("run_id") != run_id:
        raise ValueError("This review belongs to another local cycle. Open the active dashboard; cycle mismatches cannot be overridden.")
    expected = str(data.get("source", {}).get("sha256") or "")
    actual = str(review.get("source_sha256") or "")
    if not expected or not actual or expected == actual:
        return None
    message = (
        "The review was exported from a dashboard built on a different source snapshot "
        f"(review {actual[:12]}…, queue {expected[:12]}…)."
    )
    if not allow_mismatch:
        raise ValueError(message + " Re-open the regenerated TRIAGE.html, or pass --allow-source-mismatch.")
    return message


def build_patch(issue: dict[str, Any], change: dict[str, Any], allowed_decisions: list[str]) -> tuple[dict[str, Any], str | None]:
    """Return the local-field patch for one review change plus a note when part of it was skipped."""
    patch: dict[str, Any] = {}
    if "decision" in change:
        if change["decision"] not in allowed_decisions or change["decision"] not in DECISIONS:
            raise ValueError(f"Invalid decision for {issue['id']}: {change['decision']!r}")
        patch["decision"] = change["decision"]
    if "decision_rationale" in change:
        patch["decision_rationale"] = str(change.get("decision_rationale") or "")
    if "user_notes" in change:
        patch["user_notes"] = str(change.get("user_notes") or "")

    queued = change.get("queued")
    current_status = issue.get("workflow_status", "untriaged")
    note = None
    if queued is True:
        if current_status not in QUEUEABLE_STATES:
            # The review predates the agent starting this issue; keep the workflow state the agent set.
            note = f"Issue {issue['id']} is already {current_status}; its queue tick was ignored."
        else:
            position = change.get("queue_position")
            if not isinstance(position, int) or isinstance(position, bool) or position < 1:
                raise ValueError(f"Queued issue {issue['id']} needs a positive integer queue_position.")
            patch["workflow_status"] = "queued"
            patch["queue_position"] = position
    elif queued is False and current_status == "queued":
        patch["workflow_status"] = "untriaged"
        patch["queue_position"] = None

    resulting_decision = patch.get("decision", issue.get("decision"))
    resolved = change.get("resolved")
    status_after = patch.get("workflow_status", current_status)
    if resolved is True:
        if resulting_decision != "fix":
            skipped = f"Issue {issue['id']} was not marked resolved because its decision is {resulting_decision}."
            note = skipped if note is None else note + " " + skipped
        elif status_after != "closed":
            patch["workflow_status"] = "verified"
            patch["queue_position"] = None
    elif resulting_decision != "fix" and status_after == "verified":
        patch["workflow_status"] = "untriaged"
        patch["queue_position"] = None
    return patch, note


def work_order(data: dict[str, Any]) -> list[dict[str, Any]]:
    queued = [issue for issue in data.get("issues", []) if issue.get("workflow_status") == "queued"]
    queued.sort(key=lambda issue: (issue.get("queue_position") is None, issue.get("queue_position") or 0))
    return [
        {
            "id": issue["id"],
            "queue_position": issue.get("queue_position"),
            "decision": issue.get("decision"),
            "uat_id": issue.get("preliminary_triage", {}).get("matched_uat_id", ""),
            "title": issue.get("title", ""),
        }
        for issue in queued
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("triage_path", type=Path)
    parser.add_argument("--review", type=Path, required=True, help="Review JSON (or pasted agent brief) exported from TRIAGE.html")
    parser.add_argument("--allow-source-mismatch", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    triage_path = resolve_queue(args.triage_path)
    data = read_queue(triage_path)
    review = load_review(args.review.expanduser().resolve())
    warning = check_source(review, data, args.allow_source_mismatch)

    allowed_decisions = data.get("allowed_values", {}).get("decision", [])
    issues_by_id = {str(issue.get("id")): issue for issue in data.get("issues", [])}
    applied: list[dict[str, Any]] = []
    notes: list[str] = [warning] if warning else []
    for change in review["changes"]:
        issue_id = str(change.get("id") or "")
        issue = issues_by_id.get(issue_id)
        if issue is None:
            raise ValueError(f"Review refers to issue {issue_id!r}, which is not in the queue.")
        patch, note = build_patch(issue, change, allowed_decisions)
        if note:
            notes.append(note)
        if not patch:
            continue
        apply_issue_patch(data, issue_id, patch)
        applied.append({"id": issue_id, **patch})

    validate_queue(data, triage_path)
    if not args.dry_run and applied:
        write_queue(triage_path, data)
        write_views(triage_path, data, [entry["id"] for entry in applied])

    print(
        json.dumps(
            {
                "status": "valid",
                "dry_run": args.dry_run,
                "applied": applied,
                "work_order": work_order(data),
                "notes": notes,
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, json.JSONDecodeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(2)
