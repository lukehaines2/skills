---
name: serve-triage
description: >-
  Serve the live tester-report triage dashboard on localhost and open it in one
  browser. Use when the user invokes /serve-triage in Cursor or Codex.
  $serve-triage is the same skill in Codex.
disable-model-invocation: true
---

# Serve triage

Invoke this skill with `/serve-triage` in Cursor and in Codex. `$serve-triage` is the same Codex skill.

Start the live recorder and open `TRIAGE.html` in the browser of the app this chat is in. Decisions on that tab write to `triage.json` immediately. A `file://` tab does not.

Open one browser. If that open succeeds, stop. Do not also open the other app's browser.

## Start the recorder

From the project root, start the bundled recorder in the background with `--no-open`. Do not use the project `serve-triage` wrapper; it must not launch a system browser.

```bash
python3 "<installed-triage-test-reports-directory>/scripts/serve_triage_dashboard.py" --no-open
```

If binding to localhost is sandbox-blocked, retry with permission to bind local ports. The script resolves `UAT Files/Test Cycles/current.json` to the active `cycleNN/triage.json`, with legacy root queues supported, binds only to `127.0.0.1`, and reuses a recorder already on port 8765. Use the exact URL it prints, normally `http://127.0.0.1:<port>/cycleNN/TRIAGE.html`. It serves cycle history read-only and reuses a recorder only for the same project. Leave the process running. Confirm `GET /__triage__/status` returns `{"recorder": true, "live": true}` before opening a browser.

## Open one browser

Decide from the app this chat is running in, not from which tools might also exist on the machine.

### Cursor

Use this when `CURSOR_AGENT` is set or the `cursor-ide-browser` tools are available.

1. Read the `browser_navigate` schema, then navigate to the printed URL in a new tab with `position` set to `active` so the dashboard is visible.
2. Confirm that tab is the triage URL.
3. Stop. Do not open the Codex in-app browser. Do not open Chrome.

If that navigation fails, use Chrome below.

### Codex

Use this only when this chat is in Codex, not Cursor.

Open the page in the in-app Browser (`@Browser`). Show the window, then open the URL:

```javascript
await (await browser.capabilities.get("visibility")).set(true);
const triageTab = await browser.tabs.new();
await triageTab.goto(url);
```

Do not use macOS `open`, `@Chrome`, or the system browser for this step. If a tab is already on that URL, show it instead of calling `goto` again. If the in-app browser opens the triage URL, stop. Do not open Chrome.

If the in-app browser is unavailable or navigation fails, use Chrome below.

### Chrome

Use Google Chrome only after the browser for this app has failed. On macOS:

```bash
open -a "Google Chrome" "<url>"
```

If Chrome cannot be opened, give the user the HTTP URL and say which browser failed. Do not hand over a `file://` page.
