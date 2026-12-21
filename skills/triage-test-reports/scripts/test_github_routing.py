#!/usr/bin/env python3
"""Exercise routing boundaries using synthetic tester reports in temporary projects."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import import_github_issues as intake

TEST_REPO = "example/qa-intake"


def report(number, build="A", cycle="Cycle A", cycle_id=""):
    return {"number": number, "title": "REG-02: Cart regression", "state": "open",
            "body": f"""https://testing.example.com/products/12345/issues/{1000000 + number}
---- REPORT PROPERTIES ----
Issue/Bug ID: {1000000 + number}
Product (Build): Shared product ({build})
Test Cycle: {cycle}
Test Cycle ID: {cycle_id}
---- ACTION DETAILS ----
Actual Result: A regression was observed.
"""}


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "delivery.json"
        self.raw = [report(1), report(2, "B", "Cycle B")]
        self.source.write_text(json.dumps(self.raw))

    def register(self, build="A", name="Cycle A", cycle_id="100"):
        workbook = self.root / f"issued-{build}.xlsx"
        workbook.write_bytes(b"Synthetic workbook for hash validation")
        manifest = self.root / f"issued-{build}.json"
        manifest.write_text(json.dumps({"schema_version": 1, "project": {"id": build},
            "workbook": {"path": workbook.name, "sha256": intake.file_hash(workbook), "version": 1}, "tests": []}))
        registry = self.root / "UAT Files/Test Cycles/cycles.json"
        registry.parent.mkdir(parents=True, exist_ok=True)
        data = json.loads(registry.read_text()) if registry.exists() else {"schema_version": 1, "cycles": []}
        data["cycles"].append({"project_id": build, "cycle": {"id": cycle_id, "name": name,
            "product_id": "12345", "build": build}, "uat_manifests": [{"path": manifest.name,
            "sha256": intake.file_hash(manifest), "workbook_path": workbook.name,
            "workbook_sha256": intake.file_hash(workbook)}]})
        registry.write_text(json.dumps(data))

    def run_cli(self, *args):
        output = io.StringIO()
        with patch.object(sys, "argv", ["import_github_issues.py", "--project-root", str(self.root),
                                       "--input-json", str(self.source), "--repo", TEST_REPO, *args]), contextlib.redirect_stdout(output):
            intake.main()
        return json.loads(output.getvalue())

    def tree(self):
        return {str(p.relative_to(self.root)): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def test_discovery_groups_without_writes(self):
        before = self.tree()
        result = self.run_cli("--discover")
        self.assertEqual([g["open"] for g in result["cycles"]], [[1], [2]])
        self.assertEqual(self.tree(), before)
        self.assertNotIn("body", json.dumps(result))

    def test_build_filter_is_exact(self):
        self.assertEqual(self.run_cli("--discover", "--build", "B")["cycles"][0]["open"], [2])
        self.assertEqual(self.run_cli("--discover", "--build", "b")["cycles"], [])

    def test_unregistered_normal_intake_writes_nothing(self):
        before = self.tree()
        result = self.run_cli()
        self.assertEqual(result["status"], "cycle_registration_required")
        self.assertEqual(self.tree(), before)

    def test_project_preview_excludes_other_build_despite_same_title(self):
        self.register()
        before = self.tree()
        result = self.run_cli("--dry-run")
        self.assertEqual([r["github_number"] for r in result["reports"]], [1])
        self.assertEqual(self.tree(), before)

    def test_import_snapshot_and_queue_only_selected_cycle(self):
        self.register()
        result = self.run_cli()
        queue = Path(result["triage_path"])
        data = json.loads(queue.read_text())
        self.assertEqual([i["id"] for i in data["issues"]], ["1000001"])
        snapshot = json.loads((queue.parent / data["source"]["source_file"]).read_text())
        self.assertEqual([i["number"] for i in snapshot["issues"]], [1])

    def test_same_build_different_cycle_requires_registration(self):
        self.register()
        self.raw.append(report(3, "A", "Unknown cycle"))
        self.source.write_text(json.dumps(self.raw))
        before = self.tree()
        self.assertEqual(self.run_cli("--dry-run")["status"], "cycle_registration_required")
        self.assertEqual(self.tree(), before)

    def test_two_registered_cycles_need_selection(self):
        self.register()
        self.register("B", "Cycle B", "200")
        self.assertEqual(self.run_cli("--dry-run")["status"], "cycle_selection_required")

    def test_id_does_not_override_conflicting_name(self):
        self.register()
        raw = report(1, cycle="Wrong name", cycle_id="100")
        parsed = intake.parse_report(raw, TEST_REPO)
        registry = json.loads((self.root / "UAT Files/Test Cycles/cycles.json").read_text())
        with self.assertRaises(ValueError):
            intake.match_uat(parsed, self.root, registry, None)

    def test_platform_name_can_prefix_headings_and_id(self):
        raw = report(1, cycle_id="100")
        raw["body"] = (raw["body"].replace("---- REPORT PROPERTIES", "---- ACME PROPERTIES")
                       .replace("Issue/Bug ID", "Acme Issue/Bug ID")
                       .replace("/products/12345/issues/", "/company/9/products/12345/community-issues/"))
        parsed = intake.parse_report(raw, TEST_REPO)
        self.assertEqual((parsed["id"], parsed["product_id"]), ("1000001", "12345"))

    def test_conflicting_cycle_links_are_blocked(self):
        raw = report(1, cycle_id="100")
        raw["body"] += "\nhttps://testing.example.com/testcycles/200\n"
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            intake.parse_report(raw, TEST_REPO)

    def test_changed_issued_evidence_blocks_preview(self):
        self.register()
        (self.root / "issued-A.xlsx").write_bytes(b"Changed")
        before = self.tree()
        self.assertEqual(self.run_cli("--dry-run")["status"], "cycle_registration_required")
        self.assertEqual(self.tree(), before)

    def test_duplicate_exports_block_preview(self):
        self.register()
        duplicate = dict(self.raw[0], number=3)
        self.source.write_text(json.dumps([*self.raw, duplicate]))
        with self.assertRaisesRegex(ValueError, "Multiple GitHub exports"):
            self.run_cli("--dry-run")


if __name__ == "__main__":
    unittest.main()
