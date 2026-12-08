---
name: restate
description: >-
  Restate, in the agent's own words, what it thinks the user's goals are and
  what problem they are trying to solve. Use when the user invokes /restate
  in Cursor or Codex. $restate is the same skill in Codex.
disable-model-invocation: true
---

# Restate

Invoke this skill with `/restate` in Cursor and in Codex. `$restate` is the same Codex skill.

restate in your own words what you think my goals are and what the problem i'm trying to solve is

Use the conversation so far. Paraphrase; do not quote the request back. Cover both parts: the goals, and the problem being solved.

Stop after the restatement. Do not propose a solution, a plan, or next steps.

If the conversation does not support a restatement, say what is missing. Do not invent goals or a problem.
