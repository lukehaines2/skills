---
name: add-gitignore
description: >-
  Add the Dynamic Yield scaffold .gitignore to the current project. Use when
  the user says /add-gitignore or $add-gitignore, asks to add the scaffold
  gitignore, or a build was not created with dy-scaffold and is missing that
  ignore file.
disable-model-invocation: true
---

# Add gitignore

Invoke this skill with `/add-gitignore` in Cursor and in Codex. `$add-gitignore` is the same Codex skill.

Copy the canonical Dynamic Yield scaffold `.gitignore` and ensure `tests/` is ignored. Do not add other entries unless the user asks.

## Source

Resolve the canonical template from the user’s scaffold checkout or workspace configuration.

That is the same file `dy-scaffold` copies into a new build.

## Write

1. If the workspace root has no `.gitignore`, copy the template contents.
2. If `.gitignore` already exists, keep every existing line. Append any template lines that are not already present. Leave project-specific entries in place, such as `tests/`.
3. Ensure the resulting `.gitignore` includes `tests/` on its own line, appending it if missing. This is required even when the scaffold template does not contain it. Do not add `.tests`: it names a different folder and does not ignore `tests/`. Preserve existing entries under step 2 unless the user requests their removal.
4. Verify with `git check-ignore -v -- tests/index.html` and `git status --short`. If existing rules override these patterns, resolve the conflict within the requested test-folder scope and verify again. Git ignore rules do not untrack already tracked files; report those without removing them from the index unless the user authorizes it. Ignored folders may still appear in the editor file explorer.
5. Do not commit unless the user asks.

## If the template is missing

Stop and say the scaffold template could not be read. Do not write a substitute `.gitignore`.
