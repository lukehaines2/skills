#!/usr/bin/env python3
"""Bind a test cycle to the exact UAT manifest(s) issued to its testers."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from export_uat_manifest import project_path, sha256, validate_manifest, write_json


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--manifest", type=Path, action="append", required=True)
    parser.add_argument("--cycle-id", required=True)
    parser.add_argument("--cycle-name", required=True)
    parser.add_argument("--product-id", required=True)
    parser.add_argument("--build", required=True)
    parser.add_argument("--cycle-url", default="")
    parser.add_argument("--replace", action="store_true", help="Explicitly correct an existing cycle binding")
    args = parser.parse_args()
    root = args.project_root.expanduser().resolve()
    if not args.cycle_id.isdigit() or not args.product_id.isdigit():
        raise ValueError("Use numeric test-platform cycle and product IDs from the actual cycle.")
    references = []
    project_id = None
    for value in args.manifest:
        path = project_path(root, value)
        manifest = validate_manifest(root, path)
        if project_id is not None and project_id != manifest["project"]["id"]:
            raise ValueError("All issued workbooks must belong to the same project.")
        project_id = manifest["project"]["id"]
        reference = {"path": str(path.relative_to(root)), "sha256": sha256(path),
                     "workbook_path": manifest["workbook"]["path"], "workbook_sha256": manifest["workbook"]["sha256"]}
        if reference not in references:
            references.append(reference)
    references.sort(key=lambda reference: reference["path"])
    entry = {"project_id": project_id, "cycle": {"id": args.cycle_id, "name": args.cycle_name,
             "product_id": args.product_id, "build": args.build, "url": args.cycle_url}, "uat_manifests": references}
    destination = root / "UAT Files" / "Test Cycles" / "cycles.json"
    data = json.loads(destination.read_text(encoding="utf-8")) if destination.exists() else {"schema_version": 1, "cycles": []}
    if data.get("schema_version") != 1:
        raise ValueError("Unsupported cycle registry schema.")
    matching = [e for e in data["cycles"] if e["cycle"]["id"] == args.cycle_id and e["cycle"]["product_id"] == args.product_id]
    if len(matching) > 1:
        raise ValueError("Duplicate cycle registrations; resolve before registering.")
    if matching:
        previous = {k: v for k, v in matching[0].items() if k != "registered_at"}
        if previous == entry:
            print(json.dumps({"status": "already_registered", "registry": str(destination)}))
            return 0
        if not args.replace:
            raise ValueError("Cycle is already bound to different evidence. Use --replace only for a user-confirmed correction.")
        data.setdefault("history", []).append(matching[0])
        data["cycles"].remove(matching[0])
    entry["registered_at"] = datetime.now(timezone.utc).isoformat()
    data["cycles"].append(entry)
    write_json(destination, data)
    print(json.dumps({"status": "registered", "registry": str(destination), "cycle_id": args.cycle_id}, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, KeyError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(2)
