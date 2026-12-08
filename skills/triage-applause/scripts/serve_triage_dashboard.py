#!/usr/bin/env python3
"""Serve TRIAGE.html on localhost and record dashboard reviews into triage.json.

Opening the dashboard as a file still cannot write the queue. This companion server
binds to 127.0.0.1 only. Each acceptance click POSTs immediately, is saved to inbox/,
and is recorded with apply_review.py. GET /__applause__/state is the live queue snapshot.

Run from the project root with no arguments; it finds UAT Files/Applause/triage.json,
opens the browser, and reuses an already-running recorder on the same port.
"""

from __future__ import annotations

import argparse
import json
import socket
import sys
import webbrowser
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import urlopen

from apply_review import build_patch, check_source, load_review, work_order
from update_triage_queue import read_queue, apply_issue_patch, validate_queue, write_queue, write_views
from cycle_runs import RUN_NAME, resolve_queue


RECORDER_PATH = "/__applause__/apply-review"
STATUS_PATH = "/__applause__/status"
STATE_PATH = "/__applause__/state"


def applause_dir_from_triage(triage_path: Path) -> Path:
    return triage_path.parent


def find_triage_json(explicit: Path | None) -> Path:
    if explicit:
        path = resolve_queue(explicit)
        if not path.is_file():
            raise SystemExit("triage.json not found: " + str(path))
        return path

    seen: set[Path] = set()
    cwd = Path.cwd().resolve()
    search_roots = [cwd, *cwd.parents]
    candidates: list[Path] = []
    for root in search_roots:
        candidates.append(root / "triage.json")
        candidates.append(root / "UAT Files" / "Applause" / "triage.json")
    for candidate in candidates:
        resolved = resolve_queue(candidate)
        if resolved in seen:
            continue
        seen.add(resolved)
        if resolved.is_file():
            return resolved
    raise SystemExit("Could not find triage.json. Pass its path, or run from the project root.")


def port_in_use(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.3)
        return sock.connect_ex((host, port)) == 0


def recorder_url(host: str, port: int) -> str:
    return "http://" + host + ":" + str(port)


def port_has_recorder(host: str, port: int, root: Path | None = None) -> bool:
    try:
        with urlopen(recorder_url(host, port) + STATUS_PATH, timeout=0.4) as response:
            data = json.loads(response.read().decode("utf-8"))
        return bool(data.get("recorder")) and bool(data.get("live")) and (root is None or data.get("root") == str(root))
    except (URLError, TimeoutError, json.JSONDecodeError, OSError, ValueError):
        return False


def choose_port(host: str, preferred: int, root: Path | None = None) -> tuple[int, bool]:
    if not port_in_use(host, preferred):
        return preferred, False
    if port_has_recorder(host, preferred, root):
        return preferred, True
    for port in range(preferred + 1, preferred + 11):
        if not port_in_use(host, port):
            return port, False
    raise SystemExit("Ports " + str(preferred) + "-" + str(preferred + 10) + " are in use.")


def open_dashboard(url: str) -> None:
    opened = webbrowser.open(url, new=1, autoraise=True)
    if not opened:
        print("Open " + url)


def issue_implemented(issue: dict[str, Any]) -> bool:
    implementation = issue.get("implementation") or {}
    return bool(str(implementation.get("result_summary") or "").strip() or implementation.get("files_changed"))


def decision_snapshot(triage_path: Path, data: dict[str, Any]) -> dict[str, Any]:
    """Current acceptance state. The dashboard polls this so a click and triage.json stay the same view."""
    issues = []
    for issue in data.get("issues", []):
        issues.append({
            "id": str(issue.get("id") or ""),
            "decision": issue.get("decision", "untriaged"),
            "workflow_status": issue.get("workflow_status", "untriaged"),
            "queue_position": issue.get("queue_position"),
            "implemented": issue_implemented(issue),
            "review_required": issue.get("intake_review", {}).get("required", False),
        })
    try:
        revision = str(triage_path.stat().st_mtime_ns)
    except OSError:
        revision = "0"
    return {
        "revision": revision,
        "run_id": data.get("run", {}).get("name", ""),
        "issues": issues,
        "work_order": work_order(data),
    }


def record_review(triage_path: Path, raw_body: bytes) -> dict[str, Any]:
    triage_path = resolve_queue(triage_path)
    inbox = triage_path.parent / "inbox"
    inbox.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")
    review_path = inbox / ("applause-review-" + stamp + ".json")
    review_path.write_bytes(raw_body)

    data = read_queue(triage_path)
    review = load_review(review_path)
    warning = check_source(review, data, allow_mismatch=False)
    allowed_decisions = data.get("allowed_values", {}).get("decision", [])
    issues_by_id = {str(issue.get("id")): issue for issue in data.get("issues", [])}
    applied: list[dict[str, Any]] = []
    notes: list[str] = [warning] if warning else []
    for change in review["changes"]:
        issue_id = str(change.get("id") or "")
        issue = issues_by_id.get(issue_id)
        if issue is None:
            raise ValueError("Review refers to issue " + repr(issue_id) + ", which is not in the queue.")
        patch, note = build_patch(issue, change, allowed_decisions)
        if note:
            notes.append(note)
        if not patch:
            continue
        apply_issue_patch(data, issue_id, patch)
        applied.append({"id": issue_id, **patch})

    validate_queue(data, triage_path)
    if applied:
        write_queue(triage_path, data)
        write_views(triage_path, data, [entry["id"] for entry in applied])

    return {
        "status": "valid",
        "applied": applied,
        "work_order": work_order(data),
        "notes": notes,
        "review_path": str(review_path.relative_to(triage_path.parent)),
        "snapshot": decision_snapshot(triage_path, data),
    }


class DashboardHandler(SimpleHTTPRequestHandler):
    triage_path: Path

    def log_message(self, format: str, *args: object) -> None:
        sys.stderr.write("%s - %s\n" % (self.address_string(), format % args))

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == STATUS_PATH:
            queue = resolve_queue(self.triage_path)
            data = read_queue(queue)
            self._send_json(200, {"ok": True, "recorder": True, "live": True,
                                 "root": str(self.directory), "run_id": data.get("run", {}).get("name", "")})
            return
        if path == STATE_PATH:
            try:
                data = read_queue(self.triage_path)
            except (OSError, json.JSONDecodeError) as error:
                self._send_json(500, {"status": "error", "error": str(error)})
                return
            self._send_json(200, decision_snapshot(resolve_queue(self.triage_path), data))
            return
        if path == "/TRIAGE.html":
            self._send_fresh_html(self.directory and Path(self.directory) / "TRIAGE.html")
            return
        super().do_GET()

    def _send_fresh_html(self, file_path: Path | None) -> None:
        if file_path is None or not file_path.is_file():
            self.send_error(404, "Not found")
            return
        body = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        if urlparse(self.path).path != RECORDER_PATH:
            self.send_error(404, "Not found")
            return
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > 2_000_000:
            self._send_json(400, {"status": "error", "error": "Review body is missing or too large."})
            return
        raw_body = self.rfile.read(length)
        try:
            result = record_review(self.triage_path, raw_body)
        except (ValueError, OSError, json.JSONDecodeError) as error:
            self._send_json(400, {"status": "error", "error": str(error)})
            return
        self._send_json(200, result)

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("triage_path", nargs="?", type=Path, help="Path to triage.json; omitted, it is found from the current directory")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-open", action="store_true", help="Do not open a browser tab")
    args = parser.parse_args()

    if args.host not in {"127.0.0.1", "localhost"}:
        raise SystemExit("Refusing to bind away from localhost.")

    triage_path = find_triage_json(args.triage_path)
    root = applause_dir_from_triage(triage_path)
    if RUN_NAME.fullmatch(root.name) and (root.parent / "current.json").exists():
        root = root.parent
    port, already_running = choose_port(args.host, args.port, root)
    url = recorder_url(args.host, port) + "/" + str(triage_path.parent.relative_to(root) / "TRIAGE.html")

    if already_running:
        print("Already serving " + str(root), flush=True)
        print(url, flush=True)
        if not args.no_open:
            open_dashboard(url)
        return 0

    class BoundHandler(DashboardHandler):
        def __init__(self, request, client_address, server):
            # handle() runs inside HTTPServer handler init, so the queue path must exist first.
            self.triage_path = root / "triage.json" if (root / "current.json").exists() else triage_path
            super().__init__(request, client_address, server, directory=str(root))

    server = ThreadingHTTPServer((args.host, port), BoundHandler)
    server.allow_reuse_address = True
    print("Serving " + str(root), flush=True)
    print(url, flush=True)
    print("Live save is enabled on this tab. Ctrl+C to stop.", flush=True)
    if not args.no_open:
        open_dashboard(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
