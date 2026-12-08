---
name: reply-medium
description: Rewrite an overly verbose assistant reply into a balanced, action-focused answer with enough explanation to use it. Use for /reply-medium, $reply-medium, or requests to shorten a reply without making it skeletal; also support adjusting the detail of that rewrite. This calibrates reply length and usefulness, not director-level communication or a default for exhaustive analysis.
---

# Reply medium

Give the user a useful middle level of detail: clear actions or answers, with the short explanations needed to understand and use them. The main use is repairing an assistant response that was too verbose. When explicitly requested, use this level for a new answer too.

## Editing judgement

- Use the relevant previous answer or supplied text without asking the user to paste it again when the target is clear. Follow the latest requested scope and the last level of detail the user approved.
- Preserve the answer, concrete actions, exact commands, useful examples and qualifications that change what the user should do. Keep the distinction between completed work, proposals and untested claims.
- Lead with the useful answer. For instructions, prefer numbered actions with a direct prompt or command and a short explanation of its purpose, expected result or limitation. For a simple question, a short paragraph can be enough; do not force a list.
- Remove repeated framing, background the user already knows, exhaustive alternatives and explanations of the editing process. Return the revised answer directly, without an apology, preamble or an offer to expand.
- Keep enough reasoning to make the advice usable. Do not reduce an explanation to unexplained labels or remove a material dependency just to shorten it. Do not introduce a new recommendation, project rule or factual claim merely to fill space.
- Scale to the task rather than imposing a word count or fixed number of bullets. The example below calibrates density, not a required format. This skill does not turn every topic into business communication or require a senior audience.

## Adjusting the level

If the user says shorter, retain the essential actions and meaning while cutting supporting detail. If they then ask for more detail or roughly double the detail, expand the current concise version with useful explanation and examples; do not restore the original long answer or pad it to an exact multiplier. An explicit length, format or depth request takes precedence over this default.

## Calibration example

Context: a long explanation of how to evaluate two workflows was shortened too far. The user asked for about twice the detail, then approved this response:

1. **In the project, once setup finishes, ask:**
   > Run `npm run verify`. Summarise failures, missing coverage and what needs fixing.

   Check both the results and coverage. Green means the checks that ran passed—it doesn’t prove every possible scenario is covered.

2. **For your next A/B build, use `$build`, then ask:**
   > Show acceptance results against the brief and Figma. Include desktop/mobile screenshots, full-page integration and anything untested.

   Spot-check important requirements yourself, especially persistence, tracking, responsive layout and overlap with existing page controls.

3. **After deploying to DY, ask:**
   > Validate this preview against the acceptance criteria. Confirm which revision you tested and separate deployed results from local checks.

   Local success doesn’t establish that the deployed version works correctly.

4. **Whenever you catch a mistake, say:**
   > Save this as a regression case with the expected result. Fix the cause and rerun the relevant evaluations.

   Fix the code when it’s an implementation bug. Update the skill when its instructions caused the mistake. Correct the evaluator when it rejected valid work.

5. **Check that the evaluator catches known mistakes:**
   > Test this checker against a correct example, a valid alternative and a deliberately broken example using saved or synthetic inputs.

   It should accept valid work and reject the defect. Missing evidence should remain visibly untested.

6. **After three builds, ask:**
   > Review my corrections across these builds. Identify recurring failures, recommend focused skill improvements and compare the results after those changes.

   Track missed requirements, correction rounds and time to verified completion.

**Success = fewer corrections from you, fewer missed requirements, and evidence supporting “complete.”**

Use the balance of action and explanation from this example. Its project names, commands, six steps and closing line are context-specific; do not import them into unrelated answers.

Before responding, check that every explanation helps the user act or understand, the important meaning survived, and no point is repeated without adding value.
