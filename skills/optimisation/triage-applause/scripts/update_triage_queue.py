#!/usr/bin/env python3
"""Safely update or validate locally managed Applause triage state."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable

from triage_model import APPLAUSE_RECOMMENDATIONS, DECISIONS, LOCAL_FIELDS, render_issue, render_queue, safe_issue_filename
from render_triage_dashboard import render_dashboard, render_issue_page
from cycle_runs import RUN_NAME, assert_writable, load_index, resolve_queue


IMPLEMENTATION_STATES = {"investigating", "implementing", "ready_for_review", "verified"}


def merge_dict(target: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    merged = dict(target)
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = merge_dict(merged[key], value)
        else:
            merged[key] = value
    return merged


def require_allowed(value: str, allowed: list[str], label: str) -> None:
    if value not in allowed:
        raise ValueError(f"Invalid {label}: {value!r}. Allowed: {', '.join(allowed)}")


def detected_media_type(path: Path) -> str | None:
    prefix = path.read_bytes()[:16]
    if prefix.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if prefix.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if len(prefix) >= 12 and prefix[4:8] == b"ftyp":
        return "mp4"
    return None


def validate_evidence(triage_path: Path, issue: dict[str, Any]) -> None:
    expected_suffixes = {
        "jpeg": {".jpg", ".jpeg"},
        "png": {".png"},
        "mp4": {".mp4", ".m4v"},
    }
    for relative_value in issue.get("validation", {}).get("evidence_files", []):
        evidence_path = triage_path.parent / relative_value
        if not evidence_path.is_file():
            raise ValueError(f"Evidence file does not exist for issue {issue['id']}: {relative_value}")
        media_type = detected_media_type(evidence_path)
        if media_type and evidence_path.suffix.lower() not in expected_suffixes[media_type]:
            expected = ", ".join(sorted(expected_suffixes[media_type]))
            raise ValueError(
                f"Evidence extension does not match {media_type} bytes for {relative_value}; expected {expected}"
            )


def validate_issue(data: dict[str, Any], triage_path: Path, issue: dict[str, Any]) -> None:
    allowed = data.get("allowed_values", {})
    require_allowed(issue.get("decision", ""), allowed["decision"], f"decision for {issue['id']}")
    require_allowed(
        issue.get("workflow_status", ""),
        allowed["workflow_status"],
        f"workflow status for {issue['id']}",
    )
    preliminary = issue.get("preliminary_triage", {})
    require_allowed(preliminary.get("alignment", ""), allowed["uat_alignment"], f"alignment for {issue['id']}")
    require_allowed(
        preliminary.get("recommended_applause_action", ""),
        allowed["applause_recommendation"],
        f"preliminary recommendation for {issue['id']}",
    )
    require_allowed(preliminary.get("recommended_value", ""), allowed["value_recommendation"], f"value for {issue['id']}")
    require_allowed(preliminary.get("confidence", ""), allowed["confidence"], f"confidence for {issue['id']}")
    require_allowed(preliminary.get("second_pass_depth", ""), allowed["second_pass_depth"], f"second-pass depth for {issue['id']}")

    validation = issue.get("validation", {})
    require_allowed(validation.get("result", ""), allowed["validation_result"], f"validation result for {issue['id']}")
    require_allowed(validation.get("device_match", ""), allowed["device_match"], f"device match for {issue['id']}")
    post = validation.get("post_validation_recommendation", {})
    require_allowed(post.get("applause_action", ""), allowed["applause_recommendation"], f"post-validation recommendation for {issue['id']}")
    require_allowed(post.get("value", ""), allowed["value_recommendation"], f"post-validation value for {issue['id']}")
    require_allowed(post.get("confidence", ""), allowed["confidence"], f"post-validation confidence for {issue['id']}")

    if issue.get("workflow_status") in IMPLEMENTATION_STATES and issue.get("decision") != "fix":
        raise ValueError(f"Issue {issue['id']} cannot enter implementation workflow without decision 'fix'.")
    queue_position = issue.get("queue_position")
    if queue_position is not None and (isinstance(queue_position, bool) or not isinstance(queue_position, int) or queue_position < 1):
        raise ValueError(f"Queue position for {issue['id']} must be null or a positive integer.")
    validate_evidence(triage_path, issue)
    review = issue.get("intake_review", {})
    if review and not isinstance(review.get("required"), bool):
        raise ValueError(f"Intake review required must be a boolean for {issue['id']}.")
    github = issue.get("github", {})
    if github.get("state") and github["state"] not in {"open", "closed"}:
        raise ValueError(f"Invalid GitHub state for {issue['id']}.")
    if github.get("source_file"):
        source_path = (triage_path.parent / github["source_file"]).resolve()
        if not source_path.is_relative_to(triage_path.parent.resolve()) or not source_path.is_file():
            raise ValueError(f"Missing GitHub source snapshot for {issue['id']}.")
        if hashlib.sha256(source_path.read_bytes()).hexdigest() != github.get("source_sha256"):
            raise ValueError(f"GitHub source hash mismatch for {issue['id']}.")


def validate_queue(data: dict[str, Any], triage_path: Path) -> None:
    issues = data.get("issues", [])
    issue_ids = [str(issue.get("id", "")) for issue in issues]
    if not all(issue_ids) or len(issue_ids) != len(set(issue_ids)):
        raise ValueError("Every issue must have a unique non-empty ID.")

    source = data.get("source", {})
    source_file = source.get("source_file", "")
    if source_file:
        source_path = triage_path.parent / source_file
        if not source_path.is_file():
            raise ValueError(f"Preserved source file does not exist: {source_file}")
        expected_hash = source.get("sha256")
        if expected_hash:
            actual_hash = hashlib.sha256(source_path.read_bytes()).hexdigest()
            if actual_hash != expected_hash:
                raise ValueError(f"Preserved source hash mismatch: {source_file}")

    for issue in issues:
        validate_issue(data, triage_path, issue)


def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        handle.write(content)
        temporary_path = Path(handle.name)
    os.replace(temporary_path, path)


def read_queue(path: Path) -> dict[str, Any]:
    path = resolve_queue(path)
    raw = path.read_bytes()
    data = json.loads(raw)
    data["_queue_revision"] = hashlib.sha256(raw).hexdigest()
    return data


@contextmanager
def queue_write_lock(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_name(".triage-write.lock").open("a+b") as handle:
        if os.name == "nt":
            import msvcrt
            handle.seek(0)
            if not handle.read(1):
                handle.write(b"0")
                handle.flush()
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            try:
                yield
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                yield
            finally:
                fcntl.flock(handle, fcntl.LOCK_UN)


def apply_issue_patch(data: dict[str, Any], issue_id: str, patch: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(patch, dict):
        raise ValueError("Patch JSON must be an object.")
    disallowed = sorted(set(patch) - LOCAL_FIELDS)
    if disallowed:
        raise ValueError(f"Patch contains imported or unknown fields: {', '.join(disallowed)}")
    # Old queues retain their original values for audit, but cannot create retired choices.
    if "decision" in patch:
        require_allowed(patch["decision"], DECISIONS, "decision")
    preliminary = patch.get("preliminary_triage", {})
    if isinstance(preliminary, dict) and "recommended_applause_action" in preliminary:
        require_allowed(preliminary["recommended_applause_action"], APPLAUSE_RECOMMENDATIONS, "preliminary recommendation")
    validation = patch.get("validation", {})
    post = validation.get("post_validation_recommendation", {}) if isinstance(validation, dict) else {}
    if isinstance(post, dict) and "applause_action" in post:
        require_allowed(post["applause_action"], APPLAUSE_RECOMMENDATIONS, "post-validation recommendation")
    matches = [issue for issue in data.get("issues", []) if str(issue.get("id")) == issue_id]
    if len(matches) != 1:
        raise ValueError(f"Expected one issue with ID {issue_id}; found {len(matches)}.")
    issue_index = data["issues"].index(matches[0])
    updated_issue = merge_dict(matches[0], patch)
    data["issues"][issue_index] = updated_issue
    return updated_issue


def write_queue(triage_path: Path, data: dict[str, Any]) -> None:
    triage_path = resolve_queue(triage_path)
    assert_writable(triage_path)
    if "_queue_revision" not in data:
        raise ValueError("Load state through read_queue before writing, so concurrent decisions are protected.")
    saved = {key: value for key, value in data.items() if key != "_queue_revision"}
    content = json.dumps(saved, indent=2, ensure_ascii=False) + "\n"
    with queue_write_lock(triage_path):
        assert_writable(triage_path)
        current = triage_path.read_bytes() if triage_path.exists() else None
        revision = hashlib.sha256(current).hexdigest() if current is not None else None
        if revision != data["_queue_revision"]:
            raise ValueError("Queue changed during this operation. Re-read and retry; no decisions were overwritten.")
        if current != content.encode("utf-8"):
            atomic_write(triage_path, content)
        data["_queue_revision"] = hashlib.sha256(content.encode("utf-8")).hexdigest()


def write_views(triage_path: Path, data: dict[str, Any], issue_ids: Iterable[str] | None = None) -> None:
    """Regenerate the dashboard and queue summary, plus the issue records for the given IDs (all when None)."""
    triage_path = resolve_queue(triage_path)
    if RUN_NAME.fullmatch(triage_path.parent.name) and (triage_path.parent.parent / "current.json").exists():
        entry = next((entry for entry in load_index(triage_path.parent.parent)["runs"] if entry["name"] == triage_path.parent.name), None)
        if entry:
            data = {**data, "run": entry, "cycle_history": load_index(triage_path.parent.parent)["runs"]}
    wanted = None if issue_ids is None else {str(issue_id) for issue_id in issue_ids}
    atomic_write(triage_path.parent / "TRIAGE.md", render_queue(data))
    atomic_write(triage_path.parent / "TRIAGE.html", render_dashboard(data))
    for issue in data.get("issues", []):
        issue_id = str(issue.get("id", ""))
        if wanted is None or issue_id in wanted:
            issue_markdown = render_issue(issue)
            issue_stem = safe_issue_filename(issue_id)
            atomic_write(triage_path.parent / "issues" / f"{issue_stem}.md", issue_markdown)
            atomic_write(triage_path.parent / "issues" / f"{issue_stem}.html", render_issue_page(issue_id, issue_markdown))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("triage_path", type=Path)
    parser.add_argument("--issue-id")
    parser.add_argument("--patch", type=Path)
    parser.add_argument("--check", action="store_true", help="Validate the queue without writing anything")
    parser.add_argument("--render", action="store_true", help="Validate, then regenerate every generated view from the current queue")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    triage_path = resolve_queue(args.triage_path)
    data = read_queue(triage_path)

    if args.check or args.render:
        if args.issue_id or args.patch:
            parser.error("--check and --render cannot be combined with --issue-id or --patch")
        validate_queue(data, triage_path)
        if args.render and not args.dry_run:
            write_views(triage_path, data)
        print(json.dumps({"status": "valid", "issues": len(data.get("issues", [])), "rendered": bool(args.render and not args.dry_run)}, indent=2))
        return 0

    if not args.issue_id or not args.patch:
        parser.error("updates require both --issue-id and --patch")

    patch = json.loads(args.patch.expanduser().read_text(encoding="utf-8"))
    apply_issue_patch(data, args.issue_id, patch)
    validate_queue(data, triage_path)

    if not args.dry_run:
        write_queue(triage_path, data)
        write_views(triage_path, data, [args.issue_id])

    print(json.dumps({"status": "valid", "issue_id": args.issue_id, "dry_run": args.dry_run}, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, json.JSONDecodeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(2)
