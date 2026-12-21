# Acceptance and evidence

Use this reference to build the acceptance record and evaluate local/deployed results. Use the current project's tools and documentation; no new framework, test stack, cloud service or model judge is required.

## Acceptance record

Record the agreed outcome before implementation. Reuse IDs on subsequent passes; add or revise rows when authoritative requirements change. Identify the brief section, agreed Asana decision (link/date when useful), or Figma file/node and state. The newest comment alone is not approval. Separate unresolved proposals from decisions and retain the source of an agreed deviation. Do not turn an assumption or an old reference implementation into an approved requirement.

This is an illustrative template, not evidence that anything was tested. Replace the examples and keep only applicable rows; a small edit may need one row.

| ID | Requirement / authoritative source | Viewport, state, page / owner | Blocks acceptance? | Method / evidence needed | Expected outcome | Local result | Deployed result | Evidence / tested revision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F-01 | Agreed dismissal behaviour — brief section/link | Applicable devices; feature open; implementation | Yes | Browser interaction and resulting state | Dismissal removes the feature and restores affected page controls | Not tested | Not tested | None yet |
| V-01 | Appearance — Figma file/node/state | Design viewport and responsive states; implementation | Yes if materially wrong | Reference render + implementation screenshot, measurements | Approved layout, fonts and imagery; documented adaptations | Not tested | Not tested | None yet |
| P-01 | Audience eligibility — agreed platform setup | Normal delivery context; platform | As specified by the requirement | Configuration/ordinary-delivery evidence | Agreed audience receives the intended variation | N/A — platform owned | Not tested | None yet |

The method field states both how to check and the evidence needed. Record findings and corrections against IDs rather than only keeping an undifferentiated checklist. Subrows can distinguish desktop/mobile, initial/revisit, or local/deployed states when outcomes differ. Keep the record proportional; do not copy the whole brief into it.

For each observation retain, as applicable: acceptance ID; source/Figma reference and agreed deviation; local or deployed environment; commit/version and observed deployment evidence; full preview URL with query parameters; viewport, state and relevant page/scroll context; observation time; command/output, screenshot or inspected measurement; result and limitation. Link the actual artifact instead of citing only a final chat claim. A newer commit does not retroactively identify an older screenshot's revision. A runtime label is diagnostic evidence, not proof that the CSS and other relevant deployed assets correspond to that commit; reconcile the available runtime/asset observations with the deployment checkpoint and state any unresolved scope.

## Four check groups

Select checks from the requirements and actual integration risks. An inapplicable check gets a reason; it is not silently omitted.

| Group | What to check | Suitable evidence |
| --- | --- | --- |
| Functional | Copy, assets and destinations; activation/dismissal; session/user persistence and revisit/navigation semantics; async updates; reinjection/idempotence; keyboard/focus and relevant accessibility; event names, payloads, conditions and deduplication | Deterministic assertions for explicit rules, plus browser actions and observed outcomes. Distinguish simulated event calls from actual platform delivery/reporting. |
| Visual | Geometry, placement, real loaded font/weight/line-height, spacing, wrapping, colours, images/crops/icons, controls, motion and responsive states | Figma reference/render and implementation screenshot at comparable width/state, inspected renders and measurements. Cover applicable desktop/mobile layouts and widths where behaviour changes. |
| Host-page integration | Surrounding content and scroll states; sticky headers/footers and shopping controls; drawers; third-party widgets; stacking, hit targets, inherited styles and shadow DOM | Close component view **and** wider page evidence, actual interactions/hit testing where relevant, DOM/computed styles. An isolated harness or close crop alone cannot prove integration. |
| Observable workflow | Sources actually inspected; necessary dependencies followed; relevant checks run; evidence belongs to the current requirements, design and deployed revision | Recorded tool actions, check outputs and artifacts. Equivalent valid tools/implementation approaches are acceptable; require ordering only for real dependencies. Never request private reasoning traces. |

Keep independent results. A visual pass cannot satisfy a functional requirement, and a passed local fixture cannot satisfy an on-site integration check. A plausible final narrative cannot prove an unobserved action.

## Visual comparison procedure

1. Select the relevant Figma node/render and interaction state. Align viewport width, content and state with the implementation; establish actual font readiness/weight before judging typography. Check both the component and enough surrounding page to understand its placement.
2. Control dynamic content, animation state and browser/environment differences enough to make comparisons meaningful. Capture motion's endpoints and test the transition separately where required. Do not hide the evaluated feature, suppress a real overlapping widget, or mask a defect merely to get a cleaner comparison. Label test-only stubs, resets and overlays.
3. Inspect wrapping, spacing, geometry, assets and controls. Measure material discrepancies. Investigate inherited CSS, selector specificity, global image/button rules, box sizing, loaded fonts, stacking contexts and shadow DOM when they explain the difference. Fix campaign defects with scoped selectors and targeted resets rather than broad host-page changes. An external cause does not exempt an interaction that blocks the feature's agreed operation: record the affected outcome as fail or blocked, with the cause/dependency explicit. Only unrelated defects that do not affect the feature stay outside its acceptance result.
4. Check responsive breakpoints and relevant scroll/UI states, not just the design's single static frame. Record deliberate reduced-motion, accessibility or responsive adaptations and their authority/rationale rather than forcing a pixel match that breaks behaviour. Routine accessibility adaptations do not need a separate approval pause. Do not infer an exact ordinary-motion specification from a static screenshot; clarify a material missing design decision when other sources cannot resolve it.
5. Save comparable reference/implementation evidence and specific findings against acceptance IDs. Pixel-diff/overlay tools may assist diagnosis; no universal similarity threshold proves quality. Establish screenshot regression baselines only after checking them against approved references, so an existing defect does not become the golden image.

If model-assisted review is useful, use a specific rubric: criterion/acceptance ID, expected reference, observed finding, supporting artifact/measurement, severity and result. Calibrate it against known-correct, alternate-valid and deliberately broken cases. An unexplained self-review or the same model's uncalibrated “looks good” is not the sole acceptance gate. Use deterministic checks for explicit rules where practical; their correctness still depends on valid inputs and rules.

## Results and completion

- **Pass:** the expected outcome is evidenced for this requirement, environment, state and revision.
- **Fail:** observed behaviour contradicts the requirement; retain the finding and evidence until the correction is rechecked.
- **Blocked / not tested:** evidence, source access, a decision, deployment or an executable check is missing. Say which and why; do not silently convert this to pass.
- **Not applicable:** state why the check does not apply. A required mobile check, inaccessible design or platform-owned requirement cannot become N/A simply because it is inconvenient to verify. Local platform setup can be N/A locally while its deployed check remains required.

Every acceptance-blocking requirement must pass in its required phase. Do not average a critical defect away among cosmetic passes. Optional diagnostic scores/counts may explain progress, but missing/empty evidence and missing required rows remain visible. Before completing a phase, compare the expected acceptance IDs/states with the recorded results. A missing row, empty result or required evidence artifact means not tested, not pass. A required check cannot disappear from the final report.

Use the existing phase states: finish applicable local requirements before the **Awaiting deployment/preview** handoff; use **Awaiting deployed validation** when deployment revision/access/evidence is unresolved. A missing source decision is a source/requirements gap, not a code defect; an observed mismatch is a defect; an undeployed source fix is a deployment dependency. Complete unaffected work without adding generic approval pauses.

After a source, design or deployment change, identify affected IDs and invalidate/recheck those results and related regressions. Retain unaffected evidence only when it still applies. The same preview URL is not a revision identifier: inspect current runtime/asset evidence and refresh/session state when sources disagree; preserve full query parameters and do not declare deployment failed from a single old log. If freshness remains unresolved, keep deployed results blocked. Force preview proves its forced rendering context, not normal audience delivery.

Completion means all applicable required outcomes for the claimed phase have evidence, with nonblocking exceptions and untested scope explicit. Local complete is not deployed complete. Follow the main skill's fix/commit/manual-redeploy/recheck loop. This record does not create launch approval or authorise external actions.

## Checking the review method itself

Before trusting a new assertion, visual rubric or reusable checker, try known-correct, alternate-valid and intentionally broken examples. Include a missing-evidence case and a critical failure among many passes. Check that a valid alternative passes and a missing required result cannot be lost through filtering or aggregation. Use saved/synthetic examples where possible; do not alter a live campaign to manufacture failures.

A documentation/scenario review validates wording and expected decisions only. If evaluating future skill performance, keep it a separate optional exercise: freeze a small representative set and rubric, compare versions from comparable starting conditions, run repeated trials, preserve action/artifact evidence and costs, and reserve untouched final cases. Do not claim measured accuracy or end-to-end improvement from text review alone.
