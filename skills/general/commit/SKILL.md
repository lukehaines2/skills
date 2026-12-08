---
name: commit
description: Commit the files this task chain edited, with a one-line outcome message. Use when the user invokes /commit or $commit to commit this chain's work and leave every unrelated dirty file unstaged.
disable-model-invocation: true
---

# Commit

Commit the files this task chain changed. Leave every other dirty or untracked path unstaged so a parallel task can keep editing it.

This applies only when the user invokes `/commit` or `$commit`.

## Files to stage

The chain is this task from start to finish. A context summary, a continued chat, or a git-status snapshot at the start of a later turn is not a new task and does not reset the list.

Include a file when this chain wrote it with an edit tool or a shell write, including turns from before a summary. In Cursor those edit tools are `Write`, `StrReplace`, `EditNotebook`, and `Delete`. In Codex, use the equivalent file edit. A file already modified at the start of a continued turn still counts when this chain edited it.

Do not include a file this chain never edited. Reads, searches, and dirty or untracked paths from another task are not candidates. Do not decide that from the opening git status alone.

Stage only with explicit paths:

```bash
git add -- path/one path/two
```

Never use `git add .`, `git add -A`, `git add -p`, or `git commit -a`.

`git add` those paths. Everything you add must be in the commit. Do not finish with anything still staged.

Before committing, `git diff --cached --name-only` must match the files you added. If nothing safe remains, do not create an empty commit.

## Message

One line only.

- Imperative, sentence case, ending with a period.
- Name the outcome of this task.
- No subject prefix, no body, and no file list.

## Safety

Run `git status`, `git diff`, and `git log` in parallel before staging. Pass the message with a HEREDOC. Do not change git config, skip hooks, amend by default, commit secrets, or push. Commit every path you added. After the commit, `git status` should show a clean index. Unrelated dirty files stay unstaged, and `git diff` still shows them as modified.

```bash
git commit -m "$(cat <<'EOF'
Keep saved-item tiles at their slider width while the track rebuilds after a save.

EOF
)"
```

## Examples

Stage the paths this chain wrote, including files edited before a context summary. Leave every path the chain did not touch.

Good, when this chain edited `desktop.css`, `desktop.js`, `mobile.css`, and `mobile.js`, and UAT files are also dirty from another task. Add only the build files and commit them. The UAT files stay unstaged, and `git diff` afterward still shows them as modified.

```bash
git add -- desktop.css desktop.js mobile.css mobile.js
```

Bad:

```bash
git add .
git add -A
git add -p
```

Good message:

```
Keep saved-item tiles at their slider width while the track rebuilds after a save.
```

Bad message:

```
fix: update slider width

- mobile.css
- mobile.js
```
