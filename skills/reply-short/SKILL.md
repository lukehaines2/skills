---
name: reply-short
description: Give a brief, usable reply covering the key points and actions with only essential context. Use for /reply-short, $reply-short, or a request for a short actionable summary that needs more than a one-line answer. Can shorten a previous reply or answer a new question at this level.
---

# Reply short

Keep the key answer and actions, adding only the context needed to use them. Aim for more substance than a minimal answer and less explanation than the medium level.

- Lead with the answer or next action. Use a compact paragraph or short list that suits the request; numbered steps help when order matters.
- Keep concrete instructions, exact commands, names and important dependencies. Add a short reason or expected result only when it changes how the user should act.
- Remove repeated framing, extensive background, exhaustive alternatives and examples that duplicate the point. Avoid nested lists and extra sections when a few direct points work.
- Preserve material conditions, uncertainty and blockers. Do not turn proposals, incomplete work or untested claims into confirmed results, or omit a required part of the request to save space.
- When editing, use the relevant previous answer or supplied text without asking for it again when the target is clear. Rewrite the answer rather than repeating the underlying work.
- Return usable copy directly, without an apology, explanation of the edits, repeated conclusion or offer to expand.
- Scale to the task. Do not impose a fixed word count or bullet count. The user's explicit length, format and detail requests take precedence.

## Calibration

Question: How should I test a reporting-code change?

Preferred density:

1. Run the project's existing checks.
2. Compare a saved report with its source data, including totals and missing values.
3. Turn each defect into a regression case, fix it and rerun the affected checks.

This calibrates the balance of action and context, not universal testing instructions. Use current facts and project-specific commands only when known. If the user asks for more detail, add useful reasoning or an example instead of repeating these points in longer words.
