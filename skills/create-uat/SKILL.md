---
name: create-uat
description: Create or revise a complete, tester-ready UAT Excel workbook for a web experiment, feature, optimisation, or product change. Use when the user says /create-uat, $create-uat, asks for a UAT script, supplies implementation code plus test context, or wants a repeatable UAT workbook with context, setup, design, functionality, state, render/suppression, accessibility, regression, pass/fail, comments, and visual-reference coverage.
---

# Create UAT

Produce a code-informed UAT workbook that a non-technical tester can execute without inspecting source code or browser developer tools. Preserve its exact test contract in a companion JSON manifest so returned Applause reports can be matched to the issued UAT version.

## Required resources

- Read [references/uat-workbook-spec.md](references/uat-workbook-spec.md) before drafting tests.
- At delivery, read [references/applause-handoff.md](references/applause-handoff.md) to export the verified workbook and register a known issued cycle.
- If the user supplies a reference workbook or screenshot, use it as a layout exemplar. Otherwise follow the workbook specification.
- In Codex, invoke the available spreadsheet authoring skill and follow its complete instructions. Use its bundled artifact runtime for workbook creation and verification.
- Outside Codex, use the environment's supported XLSX tooling while preserving the structure and styling described in the specification.

## Project inputs

Do not require historical UAT workbooks on every run. Use the workbook specification for the established layout, tone and level of detail. Use current-project evidence to determine the actual test content.

- Look for `UAT-BRIEF.md` in the project root and read it when present. It is optional; use [references/uat-brief-template.md](references/uat-brief-template.md) only when the user wants to create or complete one.
- Establish the following from the current request, `UAT-BRIEF.md`, implementation, configuration, and current attachments: the change being tested; activation or preview setup; final test URL and page scope; device, account, country, and audience scope; key behaviours and persisted states; should-render and should-not-render conditions; known exclusions; and available visuals.
- Apply this evidence priority when sources differ: current user instructions, then the current project's `UAT-BRIEF.md`, then current implementation/configuration and attachments, then any supplied workbook as a layout and writing exemplar only.
- Do not ask the user to repeat facts already available in the project. Ask only when an unresolved fact would materially change targeting, setup, expected behaviour, or pass/fail judgement.
- Screenshots and recordings are optional. When none are supplied, still create the `Visuals` sheet with a short note that no project visuals were provided; never reuse another project's screenshots as evidence.
- Save a copy of every screenshot used in or generated for the workbook inside `UAT Files/UAT Script/Screenshots/`. Use clear, descriptive filenames.

## Workflow

1. Inspect the project before writing tests.
   - Read the project-root `UAT-BRIEF.md` first when it exists.
   - Read the implementation files, styles, configuration, targeting, preview/cookie scripts, and relevant project documentation.
   - Inspect supplied UAT workbooks to learn the user's conventions, then match their tester-facing vocabulary, sentence length, and level of detail.
   - Inspect every supplied screenshot. Sample supplied recordings at meaningful state changes rather than embedding arbitrary frames.
   - Treat user-provided requirements as authoritative when they differ from inferred code behavior.

2. Establish the test contract.
   - Identify the project ID and title, target URL, activation or cookie-setter URL, audience, page scope, device breakpoints, authentication states, variants, exclusions, prerequisites, and known unavailable states.
   - Confirm the actual product surface from the requirements and project evidence. Never invent an app, app-checkout, or other platform scenario; include one only when the user explicitly confirms that a reachable app journey exists and is in UAT scope.
   - When the supplied journey uses normal web URLs and no other surface is confirmed, describe it as the website and desktop/mobile browsers.
   - Ask only for a missing fact that materially changes the test. Otherwise make a conservative assumption and state it in the workbook context.

3. Derive the state matrix from code.
   - Trace initial render, interaction, rerender, refresh, back/forward navigation, persistence, and cleanup behavior.
   - Convert selectors, guard clauses, return conditions, stored state, observers, and breakpoints into visible should-render and should-not-render scenarios.
   - Cover duplicate prevention, stale state, missing elements, and native fallback behavior where relevant.
   - Do not expose implementation details as tester steps.
   - Before drafting, make an internal coverage map of each current-build requirement and meaningful state: its evidence source, device or prerequisite, visible expected result, and the test row or context statement that covers it. Several requirements may share one row. Verify checks inherited from older scripts against current evidence; keep unresolved or TBC details as verification targets rather than settled facts.

4. Draft tester-observable checks.
   - Give each row one coherent tester action or page state and a pass/fail outcome. Group related visual details that can be checked together in that state; split when setup, interaction, state, or an independent failure warrants it.
   - Treat the test table as one journey rather than a set of independent section checklists. Put shared setup in the context or setup area once, then avoid restating it in later rows.
   - Test the same action or journey only once. Place it in the most useful section, and add another row only when it introduces a distinct condition, risk, or visible outcome.
   - Do not repeat a functionality check under regression merely to populate the regression section. Omit the duplicate row when the earlier check already proves the requirement.
   - Use the coverage map to select the smallest test set that still covers the primary journey, required visual states, validation, meaningful state changes, and critical regression risks.
   - Remove duplicate, self-explanatory, and nice-to-have checks. If removing a row would not create a meaningful coverage gap, remove it.
   - Do not extend testing beyond the product area or journey defined by the user.
   - Do not target a fixed number of tests. Balance brevity against the risk and scope of the change.
   - Write deterministic expected results that can be marked Pass or Fail.
   - Prefer the house style used in supplied UAT scripts: a short direct action in `Step / Check`, followed by a plain visible outcome using natural wording such as `You should...` or `The ... should...`.
   - Use em dashes sparingly. Prefer commas, colons, parentheses, or separate sentences when they are clearer.
   - Avoid vague or technical instructions such as `where practical`, `if available to the audience`, `cause a content update`, `input absent`, `rendered form`, or `orphaned control`. Replace them with a reproducible tester action and visible outcome, or omit the row when it cannot be meaningfully tested.
   - For a legitimate conditional state that may not be available to every tester, explain how to recognise it and explicitly say to mark the row `N/A` when it cannot be produced.
   - Never require console, source-code, network-panel, or DOM inspection unless the user explicitly confirms testers have those tools.
   - Never document, test, or reference the site's native page-loading or skeleton state. It is controlled by the site/page and is outside the experiment or feature UAT scope in every scenario, including refresh journeys.
   - Translate technical verification into visible UI behavior, navigation outcome, persisted selection, or absence of visible errors.
   - Name any optional accessibility tool required by a check, and allow `N/A` when testers do not have access to it.
   - For regression journeys, state the actions to complete and the specific visible details to confirm, such as the selected option, delivery charge, totals, and order summary.
   - Do not invent exact live commercial copy, prices, timings, SKU eligibility, or accessibility semantics unless supported by code, requirements, or supplied references.

5. Build the workbook.
   - Create `UAT Script` and `Visuals` sheets using the specification. For a multi-touch build, use separate named test tabs when each page has a distinct execution flow. Keep shared journey checks in one place and retain unique, stable IDs across tabs.
   - Include the context blurb, yellow final-URL banner, test table, Pass/Fail columns, and Comments column.
   - Preserve the complete campaign/project name exactly as provided, including capitalization and punctuation, in each test-sheet title. Append only the relevant surface, such as ` - PLP` or ` - PDP`. Never put workbook version numbers in displayed titles; keep versions in filenames and metadata only. Use short surface names such as `PLP`, `PDP` and `Visuals` for split tabs, without adding `UAT`. Update cross-tab references to match.
   - Put exactly one link in the yellow banner immediately above the test table: the final page the tester should open. Keep the activation or cookie-setter URL in `Tester setup` only, and do not repeat setup instructions in the banner.
   - Apply the specification's indentation and vertical-alignment rule to numbered test rows only; do not apply it to context, setup banners, headers, or section dividers.
   - Include relevant sections from the standard section set; omit sections that genuinely do not apply.
   - Add visuals when they help testers judge layout, hierarchy, or a non-obvious state. Plan references from the visual checks rather than the number of supplied screenshots; follow the specification for focused views, labels, and legibility.
   - Write only for testers throughout the workbook. On Visuals, prefer descriptive image labels. Add a note only when a tester needs it to judge that specific image; omit capture metadata, authoring commentary and generic disclaimers. Keep setup white or neutral and reserve yellow for the single final-URL banner on each test tab.
   - Use highlighted screenshots when supplied. Prefer before/after and meaningful steady states; always exclude native page-loading and skeleton frames.

6. Verify and deliver.
   - Inspect key ranges and all embedded drawings.
   - Scan for spreadsheet formula errors.
   - Render every sheet and visually inspect layout, wrapping, labels, image spacing, and feature-level legibility at normal viewing size.
   - Confirm the workbook contains no stale project IDs, URLs, visual labels, console-only steps, or orphaned references.
   - Create `UAT Files/UAT Script/` and its `Screenshots/` subfolder in the project root when they do not already exist. Save the tester-facing `.xlsx` directly inside `UAT Files/UAT Script/`, alongside the `Screenshots/` folder and never inside it. Derive the filename from the complete project-root directory name and add a version suffix: `<PROJECT_DIRECTORY_NAME>_UAT_Script-v1.xlsx` (for example, `OPTI636-Checkout-delivery-type-section-redesign_UAT_Script-v1.xlsx`).
   - Start a newly created UAT workbook at `v1`. For each significant set of amendments, increment the whole-number suffix once and save a new workbook without overwriting the previous version, for example `v1` to `v2`.
   - Treat changes to tester steps, expected results, setup or URLs, test scope, visual references, or embedded visuals as significant. Treat one coordinated batch of related changes as one version increment, regardless of how many cells change.
   - Do not increment for a purely cosmetic correction that does not change tester instructions or coverage, unless the user requests a new version.
   - When revising a versioned workbook, find the highest existing version in `UAT Files/UAT Script/` and increment it. When the only existing workbook is a legacy unversioned file, treat it as `v1`; the first significant revised deliverable should be saved as `v2`.
   - Keep finished workbook versions directly inside `UAT Files/UAT Script/` and store their UAT screenshots only inside `UAT Files/UAT Script/Screenshots/`. Do not create UUID, task-ID, session, or other nested directories unless the user explicitly requests one.
   - Do not place the final workbook under `outputs/`. Store temporary render, inspection, debug, and verification artifacts outside `UAT Files/UAT Script/`; only finished tester-facing workbook versions and the `Screenshots/` deliverable folder belong there.
   - Run the automated Visuals check and complete the clause-by-clause review in [references/visuals-editorial-eval.md](references/visuals-editorial-eval.md). Fix any text that does not help a tester identify a reference, perform a check or judge the result. Keep the evaluation report outside the workbook.
   - Export and validate the companion manifest using `scripts/export_uat_manifest.py` and [references/applause-handoff.md](references/applause-handoff.md). Store it in `UAT Files/UAT Metadata/`, outside the tester-facing workbook directory. Preserve exact test text and IDs, workbook version/hash, current setup and scope, and implementation file hashes.
   - Register a known Applause cycle only when evidence establishes which workbook(s) were issued. Unknown cycle details do not block UAT creation. Preserve issued artifacts and their bindings; do not replace them with the latest workbook.
   - Return the workbook and manifest with a brief summary of coverage, explicit assumptions, and cycle registration status.

## Invocation behavior

When invoked with only `/create-uat` or `$create-uat`, inspect the current project, optional `UAT-BRIEF.md`, and available attachments first. If enough evidence exists, proceed without asking the user to restate it. Previous UAT examples are not required. If no implementation or requirements are available, ask for the project folder or core change description and the production/preview setup.
