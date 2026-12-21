#!/usr/bin/env python3
"""Plan and publish numbered local triage cycles without losing earlier runs."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path

RUN_NAME = re.compile(r"cycle\d{2,}$")
RUN_FILES = ("triage.json", "TRIAGE.html", "TRIAGE.md", "github-intake.json", "source", "evidence", "issues", "inbox")


def signature(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def load_index(root: Path) -> dict:
    path = root / "current.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"schema_version": 1, "active_cycle": None, "runs": []}
    if data.get("schema_version") != 1:
        raise ValueError("Unsupported local cycle index.")
    names = [entry.get("name", "") for entry in data["runs"]]
    if any(not RUN_NAME.fullmatch(name) for name in names) or len(names) != len(set(names)):
        raise ValueError("Invalid or duplicate local cycle folders.")
    if data.get("active_cycle") and data["active_cycle"] not in names:
        raise ValueError("Active cycle is missing from the local index.")
    return data


def identity(cycle: dict) -> tuple:
    if cycle.get("id"):
        return (str(cycle.get("product_id", "")), str(cycle["id"]))
    return (str(cycle.get("product_id", "")), str(cycle.get("build", "")), str(cycle.get("name", "")))


def resolve_queue(path: Path) -> Path:
    path = path.expanduser().resolve()
    if path.name == "triage.json" and (path.parent / "current.json").exists():
        index = load_index(path.parent)
        if index.get("active_cycle"):
            return path.parent / index["active_cycle"] / "triage.json"
    return path


def assert_writable(path: Path) -> None:
    path = resolve_queue(path)
    if RUN_NAME.fullmatch(path.parent.name) and (path.parent.parent / "current.json").exists():
        index = load_index(path.parent.parent)
        if index["active_cycle"] != path.parent.name:
            raise ValueError("This cycle is archived and read-only. Use the active cycle dashboard.")


def infer_legacy_cycle(data: dict, registry: dict) -> dict:
    cycles = {}
    for issue in data.get("issues", []):
        tester_report = issue.get("tester_report", {})
        cycle_id = issue.get("uat_link", {}).get("cycle_id") or tester_report.get("test_cycle_id")
        matches = [entry["cycle"] for entry in registry.get("cycles", []) if
                   (str(entry["cycle"]["id"]) == str(cycle_id) if cycle_id else
                    entry["cycle"]["name"] == tester_report.get("test_cycle") and entry["cycle"]["build"] == tester_report.get("build"))]
        if len(matches) != 1:
            return {"id": "", "name": "Earlier unversioned triage", "product_id": "", "build": ""}
        cycles[identity(matches[0])] = matches[0]
    return next(iter(cycles.values())) if len(cycles) == 1 else {"id": "", "name": "Earlier unversioned triage", "product_id": "", "build": ""}


def prepare_run(root: Path, cycle: dict, registry: dict, force_new: bool = False,
                member_ids: list[str] | None = None, retest: bool = False) -> dict:
    from update_triage_queue import read_queue
    root.mkdir(parents=True, exist_ok=True)
    index = load_index(root)
    previous_path = resolve_queue(root / "triage.json")
    previous = read_queue(previous_path) if previous_path.exists() else None
    active = next((entry for entry in index["runs"] if entry["name"] == index.get("active_cycle")), None)
    if active and previous is None:
        raise ValueError("The active cycle queue is missing. Restore it before starting another run.")
    legacy = previous is not None and active is None
    legacy_cycle = infer_legacy_cycle(previous, registry) if legacy else None
    if active and identity(active["cycle"]) == identity(cycle) and not force_new:
        if member_ids is not None and sorted(member_ids) != sorted(active.get("member_issue_ids") or []):
            raise ValueError("The selected issue membership changed. Use --new-run for a separate retest round.")
        return {"root": root, "directory": previous_path.parent, "name": active["name"], "metadata": active,
                "data": previous, "publish": False, "index": index}
    if not force_new and any(identity(entry["cycle"]) == identity(cycle) for entry in index["runs"]):
        raise ValueError("This test cycle already has an archived run. Read its history or use --new-run explicitly.")
    numbers = [int(path.name[5:]) for path in root.iterdir() if path.is_dir() and RUN_NAME.fullmatch(path.name)]
    number = max(numbers, default=0) + 1
    legacy_name = f"cycle{number:02d}" if legacy else None
    same_legacy = legacy and identity(legacy_cycle) == identity(cycle) and not force_new
    name = legacy_name if same_legacy else f"cycle{number + int(legacy):02d}"
    directory = Path(tempfile.mkdtemp(prefix=f".pending-{name}-", dir=root))
    if same_legacy:
        copy_run(previous_path.parent, directory)
        data = read_queue(directory / "triage.json")
    else:
        data = {"schema_version": 6, "issues": [], "_queue_revision": None}
    metadata = {"name": name, "cycle": cycle, "kind": "retest" if retest else "full",
                "member_issue_ids": sorted(set(member_ids or [])), "status": "active",
                "created_at": datetime.now(timezone.utc).isoformat()}
    return {"root": root, "directory": directory, "name": name, "metadata": metadata, "data": data,
            "publish": True, "index": index, "index_revision": signature(root / "current.json"),
            "previous_path": previous_path, "previous_revision": signature(previous_path),
            "legacy": legacy, "same_legacy": same_legacy, "legacy_name": legacy_name, "legacy_cycle": legacy_cycle}


def copy_run(source: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    for name in RUN_FILES:
        path = source / name
        if path.is_dir():
            shutil.copytree(path, destination / name)
        elif path.is_file():
            shutil.copy2(path, destination / name)


def historical_issue(root: Path, issue_id: str) -> dict | None:
    from update_triage_queue import read_queue
    paths = []
    if (root / "triage.json").exists() and not (root / "current.json").exists():
        paths = [root / "triage.json"]
    else:
        paths = [root / entry["name"] / "triage.json" for entry in reversed(load_index(root)["runs"])]
    for path in paths:
        if path.is_file():
            data = read_queue(path)
            for issue in data.get("issues", []):
                if str(issue["id"]) == issue_id:
                    return {"local_cycle": data.get("run", {}).get("name") or path.parent.name,
                            "queue_path": str(path.relative_to(root)), "issue": issue}
    return None


def publish_run(plan: dict) -> Path:
    from update_triage_queue import atomic_write, queue_write_lock, read_queue, validate_queue, write_views
    root = plan["root"]
    if not plan["publish"]:
        return plan["directory"] / "triage.json"
    prepared = plan["directory"] / "triage.json"
    validate_queue(read_queue(prepared), prepared)
    with ExitStack() as stack:
        stack.enter_context(queue_write_lock(root / "triage.json"))
        previous_path = plan["previous_path"]
        if previous_path.parent != root and previous_path.exists():
            stack.enter_context(queue_write_lock(previous_path))
        if signature(root / "current.json") != plan["index_revision"] or signature(previous_path) != plan["previous_revision"]:
            raise ValueError("The current cycle changed while preparing intake. Re-read and retry; the previous dashboard is intact.")
        index = plan["index"]
        if plan["legacy"] and not plan["same_legacy"]:
            archive = root / plan["legacy_name"]
            if archive.exists():
                raise ValueError("Archive folder already exists; refusing to overwrite it.")
            temporary = Path(tempfile.mkdtemp(prefix=".pending-archive-", dir=root))
            copy_run(root, temporary)
            validate_queue(read_queue(temporary / "triage.json"), temporary / "triage.json")
            os.replace(temporary, archive)
            legacy_metadata = {"name": plan["legacy_name"], "cycle": plan["legacy_cycle"], "kind": "legacy",
                               "status": "archived", "created_at": datetime.now(timezone.utc).isoformat()}
            index["runs"].append(legacy_metadata)
            archive_view = read_queue(archive / "triage.json")
            archive_view["run"] = legacy_metadata
            write_views(archive / "triage.json", archive_view)
        destination = root / plan["name"]
        if destination.exists():
            raise ValueError("Cycle folder already exists; refusing to overwrite it.")
        os.replace(plan["directory"], destination)
        for entry in index["runs"]:
            if entry["status"] == "active":
                entry["status"] = "archived"
                entry["archived_at"] = datetime.now(timezone.utc).isoformat()
        index["runs"].append(plan["metadata"])
        index["active_cycle"] = plan["name"]
        atomic_write(root / "current.json", json.dumps(index, indent=2, ensure_ascii=False) + "\n")
        for entry in index["runs"]:
            if entry["status"] == "archived":
                old_queue = root / entry["name"] / "triage.json"
                write_views(old_queue, read_queue(old_queue))
        current_queue = destination / "triage.json"
        write_views(current_queue, read_queue(current_queue))
        # The archive is complete and validated before removing the legacy working copies.
        if plan["legacy"]:
            for name in RUN_FILES:
                old = root / name
                if old.is_dir():
                    shutil.rmtree(old)
                elif old.exists():
                    old.unlink()
        redirect = f'<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url={plan["name"]}/TRIAGE.html"><a href="{plan["name"]}/TRIAGE.html">Open {plan["name"]}</a>'
        atomic_write(root / "TRIAGE.html", redirect)
        return destination / "triage.json"
