#!/usr/bin/env python3
"""Export exact XLSX test rows and project context for later tester-report triage."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import posixpath
import re
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
TEST_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_]*-\d+$")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def project_path(root: Path, value: str | Path) -> Path:
    path = Path(value).expanduser()
    path = (path if path.is_absolute() else root / path).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"Path is outside the project: {value}")
    return path


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
        temporary = Path(handle.name)
    os.replace(temporary, path)


def read_tests(workbook: Path) -> tuple[list[dict], list[str]]:
    with zipfile.ZipFile(workbook) as archive:
        book = ET.fromstring(archive.read("xl/workbook.xml"))
        relationships = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        targets = {r.get("Id"): r.get("Target") for r in relationships}
        strings = []
        if "xl/sharedStrings.xml" in archive.namelist():
            for item in ET.fromstring(archive.read("xl/sharedStrings.xml")):
                strings.append("".join(t.text or "" for t in item.iter(f"{{{NS['s']}}}t")))
        tests, context, seen = [], [], set()
        required = {"ID", "Section", "Step / Check", "Expected Result"}
        for sheet in book.find("s:sheets", NS):
            sheet_name = sheet.get("name")
            target = targets[sheet.get(f"{{{REL}}}id")]
            sheet_path = target.lstrip("/") if target.startswith("/") else posixpath.normpath("xl/" + target)
            rows = []
            for row in ET.fromstring(archive.read(sheet_path)).findall("s:sheetData/s:row", NS):
                values = {}
                for cell in row.findall("s:c", NS):
                    column = re.sub(r"\d+", "", cell.get("r", ""))
                    if cell.find("s:f", NS) is not None:
                        values[column] = None
                    elif cell.get("t") == "inlineStr":
                        values[column] = "".join(t.text or "" for t in cell.iter(f"{{{NS['s']}}}t"))
                    else:
                        value = cell.findtext("s:v", default="", namespaces=NS)
                        values[column] = strings[int(value)] if cell.get("t") == "s" and value else value
                rows.append((int(row.get("r")), values))
            headers = [(i, {str(v).strip(): c for c, v in values.items() if v is not None})
                       for i, (_, values) in enumerate(rows)
                       if required.issubset({str(v).strip() for v in values.values() if v is not None})]
            if not headers:
                continue
            if len(headers) != 1:
                raise ValueError(f"Multiple test headers on {sheet_name}; expected one table per test tab.")
            index, labels = headers[0]
            columns = {label: labels[label] for label in required}
            for _, values in rows[:index]:
                context.extend(v for v in values.values() if isinstance(v, str) and v.strip())
            for row_number, values in rows[index + 1:]:
                test_id = values.get(columns["ID"], "")
                if test_id is None:
                    raise ValueError(f"Formula in ID on {sheet_name} at row {row_number}.")
                test_id = test_id.strip()
                if not test_id:
                    continue
                if not TEST_ID.fullmatch(test_id):
                    if any(values.get(columns[k], "") for k in ("Step / Check", "Expected Result")):
                        raise ValueError(f"Unrecognised test ID on {sheet_name} at row {row_number}: {test_id}")
                    continue
                if test_id in seen:
                    raise ValueError(f"Duplicate test ID: {test_id}")
                seen.add(test_id)
                text = {k: values.get(columns[k], "") for k in ("Section", "Step / Check", "Expected Result")}
                if any(v is None for v in text.values()) or not text["Step / Check"].strip() or not text["Expected Result"].strip():
                    raise ValueError(f"Missing or formula-derived test text for {test_id}.")
                tests.append({"id": test_id, "section": text["Section"], "step": text["Step / Check"],
                              "expected_result": text["Expected Result"], "sheet": sheet_name, "row": row_number})
        if not tests:
            raise ValueError("No test rows found. Each test tab must have ID, Section, Step / Check and Expected Result headers.")
        return tests, context


def validate_manifest(root: Path, path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1:
        raise ValueError("Unsupported UAT manifest schema.")
    workbook = project_path(root, data["workbook"]["path"])
    if not workbook.is_file() or sha256(workbook) != data["workbook"]["sha256"]:
        raise ValueError("Workbook is missing or differs from the recorded hash.")
    tests, context = read_tests(workbook)
    if tests != data.get("tests") or context != data.get("workbook_context"):
        raise ValueError("Manifest test rows or context differ from the workbook.")
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path, nargs="?")
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--context", type=Path, help="JSON containing project_id, project_title, setup, and code_paths")
    parser.add_argument("--check", type=Path, help="Validate an existing manifest against its workbook")
    args = parser.parse_args()
    root = args.project_root.expanduser().resolve()
    if args.check:
        path = project_path(root, args.check)
        data = validate_manifest(root, path)
        print(json.dumps({"status": "valid", "tests": len(data["tests"]), "manifest": str(path)}))
        return 0
    if not args.workbook or not args.context:
        parser.error("export requires workbook and --context")
    workbook = project_path(root, args.workbook)
    context = json.loads(args.context.expanduser().read_text(encoding="utf-8"))
    if not isinstance(context, dict):
        raise ValueError("Context JSON must be an object.")
    match = re.search(r"-v(\d+)\.xlsx$", workbook.name, re.I)
    if not match:
        raise ValueError("Use a versioned workbook filename ending in -v<number>.xlsx.")
    if not str(context.get("project_id") or "").strip():
        raise ValueError("Context requires the actual project_id; do not infer one from another project.")
    tests, workbook_context = read_tests(workbook)
    code_files = []
    for value in context.get("code_paths", []):
        path = project_path(root, value)
        if not path.is_file():
            raise ValueError(f"Code file not found: {value}")
        code_files.append({"path": str(path.relative_to(root)), "sha256": sha256(path)})
    def git(*arguments):
        try:
            result = subprocess.run(["git", "-C", str(root), *arguments], capture_output=True, text=True)
        except OSError:
            return None
        return result.stdout.strip() if result.returncode == 0 else None
    commit = git("rev-parse", "HEAD")
    status = git("status", "--porcelain") if commit else None
    data = {"schema_version": 1, "created_at": datetime.now(timezone.utc).isoformat(),
            "project": {"id": str(context["project_id"]).strip(), "title": context.get("project_title") or root.name,
                        "directory_name": root.name},
            "workbook": {"path": str(workbook.relative_to(root)), "sha256": sha256(workbook), "version": int(match[1])},
            "setup": context.get("setup", {}), "workbook_context": workbook_context,
            "code": {"git_commit": commit, "working_tree_dirty": bool(status) if status is not None else None,
                     "files": code_files}, "tests": tests}
    destination = root / "UAT Files" / "UAT Metadata" / f"{workbook.stem}-{data['workbook']['sha256'][:12]}.json"
    if destination.exists():
        existing = json.loads(destination.read_text(encoding="utf-8"))
        if {k: v for k, v in existing.items() if k != "created_at"} != {k: v for k, v in data.items() if k != "created_at"}:
            raise ValueError("This workbook already has different recorded context. Preserve the issued record; create a new workbook version for changed instructions or build context.")
    else:
        write_json(destination, data)
    validate_manifest(root, destination)
    print(json.dumps({"manifest": str(destination), "tests": len(tests), "version": int(match[1])}, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, KeyError, StopIteration, ET.ParseError, zipfile.BadZipFile) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(2)
