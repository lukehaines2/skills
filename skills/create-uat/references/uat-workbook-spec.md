# UAT workbook specification

## Contents

1. Workbook contract
2. Context block
3. Test table
4. Coverage model
5. Test-writing rules
6. Visuals sheet
7. Code-to-test translation
8. Quality gate

## 1. Workbook contract

Create two sheets in this order:

1. `UAT Script`
2. `Visuals`

For a multi-touch build, separate test tabs such as `PLP` and `PDP` may replace `UAT Script` when this makes execution clearer. Put cross-page journeys on one named tab and point to them from the other. Keep test IDs unique across all tabs. When the visual references are split by surface, use matching names such as `PLP Visuals` and `PDP Visuals`. Keep the reference IDs stable and name the appropriate visual tab in context and test citations. Keep each screenshot on its matching surface tab. The manifest exporter discovers test tabs by their required table headers.

Save the workbook directly inside `UAT Files/UAT Script/` in the project root, creating the directory when needed. Create `UAT Files/UAT Script/Screenshots/` for every screenshot used in or generated for the workbook. The workbook and `Screenshots/` folder are siblings: keep finished workbook versions directly in `UAT Script/` and never place a workbook inside `Screenshots/`. The `Screenshots/` folder is the only standard nested directory. Do not create UUID, task-ID, session, or other nested folders unless the user explicitly requests one. Use the complete project-root directory name and a whole-number version suffix: `<PROJECT_DIRECTORY_NAME>_UAT_Script-v1.xlsx`. For example, a project directory named `OPTI636-Checkout-delivery-type-section-redesign` produces `UAT Files/UAT Script/OPTI636-Checkout-delivery-type-section-redesign_UAT_Script-v1.xlsx` for the initial workbook.

Increment the suffix once for each significant amendment set and preserve the previous version. Changes to tester steps, expected results, setup or URLs, scope, visual references, or embedded visuals are significant. Group related amendments completed together into one increment. Purely cosmetic corrections do not require a new version unless the user asks for one. When revising a versioned workbook, increment the highest existing version in `UAT Files/UAT Script/`. Treat a legacy unversioned workbook as `v1`, so its first significant revised deliverable is `v2`.

Do not use `outputs/`. Store render previews, inspection data, debug files, and other verification artifacts in a temporary working directory outside `UAT Files/UAT Script/`. Only finished tester-facing workbook versions and the `Screenshots/` deliverable folder belong in `UAT Script/`.

Use a professional, high-contrast style consistent with the following rules:

- Black title band with white text. Preserve the complete campaign/project name exactly as supplied, including capitalization and punctuation. Append the relevant surface, such as ` - PLP` or ` - PDP`; do not abbreviate or remove parts of the name. Displayed titles must never include version numbers. Versions belong in filenames and metadata only.
- Use short surface names for split tabs, such as `PLP` and `PDP`, without a `UAT` suffix. Keep `Visuals` for the reference tab and update any cross-tab instructions to match the actual tab names.
- Dark charcoal table headers and section dividers.
- Bright yellow setup/starting banner.
- Green `Pass` and red `Fail` headers.
- White or subtly alternating body rows with thin structural borders.
- Arial or a close neutral sans-serif font.
- Hidden gridlines, wrapped text, sensible row heights, and frozen table headers when useful.

The workbook is for desktop Excel/Google Sheets-compatible review. Keep all tester-facing content editable.

## 2. Context block

Start with `CONTEXT:` and write a short, tester-facing introduction in natural language. Make it easy to scan before testing:

- Open with a one- or two-sentence overview explaining what is changing and why the tester is validating it.
- Group the remaining information under short, useful labels such as `Key behaviours:`, `Scope:`, `Important exclusions:`, and `Tester setup:` when those groups are relevant.
- Insert a blank line between distinct topics or groups. Preserve these line breaks in the Excel cell and size the row so the structure remains visible.
- Use bullet points whenever there are two or more related behaviours, states, conditions, exclusions, or scope items.
- Keep one complete idea per bullet and use straightforward wording a non-technical tester would naturally understand.
- Do not compress the introduction into one dense wrapped paragraph or a block of unformatted sentences.

Include only supported facts:

- What changes for the user.
- The normal starting state.
- What an interaction reveals, hides, adds, removes, or updates.
- Persistence behavior after refresh or navigation.
- Explicit should-not-modify states.
- Page, country, device, audience, account, and product-surface scope. Never infer an app or other platform; mention one only when the user explicitly confirms that a reachable app journey exists and is in UAT scope.
- For ordinary web URLs, use clear terms such as `website`, `desktop browser`, and `mobile browser`.
- Whether the change is presentational or changes business logic.
- Where visual references live.
- Any live-copy caveat.
- Tester activation and final test URL.

Keep this compact enough to scan before execution. Do not include source filenames, version log messages, internal selectors, or console instructions unless the user explicitly wants technical QA.

If activation requires a cookie setter or preview campaign, write both:

- `TESTER ACTIVATION – RUN ONCE:` followed by the plain-text activation URL.
- `FINAL TEST URL:` followed by the production URL to use after activation.

Keep the context and Tester setup blocks white or neutral, without a second yellow fill. Immediately above each test table, add a yellow banner containing only the final test URL. It must contain exactly one link: the page the tester should open after activation. Do not repeat the activation or cookie-setter URL, setup instructions, labels, or explanatory text in the yellow banner.

## 3. Test table

Use these columns:

| Column | Purpose |
| --- | --- |
| ID | Stable identifier such as `PRE-01` or `FUN-03`. |
| Section | Human-readable grouping. |
| Step / Check | Tester action, setup, or observation. |
| Expected Result | Specific visible outcome. |
| Pass | Blank tester marking column. |
| Fail | Blank tester marking column. |
| Comments | Blank evidence and notes column. |

Use merged full-width divider rows between sections. Keep IDs stable when revising a workbook; renumber visual references when images are removed.

Format numbered test rows separately from the surrounding workbook structure. A numbered test row is any body row whose `ID` cell contains a test identifier such as `PRE-01`, `FUN-03`, or `REG-09`:

- Vertically centre every cell across `ID` through `Comments` for each numbered test row.
- Apply Excel indent level `1` to the left-aligned tester-text cells: `Section`, `Step / Check`, `Expected Result`, and `Comments`. This provides a small inset so text does not sit directly against the left cell border.
- Keep `ID`, `Pass`, and `Fail` horizontally centred rather than indenting them.
- Apply this only to numbered test rows below the yellow setup area. Do not apply the indent or body-row alignment rule to the context block, yellow activation/setup banner, table header, blank spacer rows, or merged section-divider rows.

## 4. Coverage model

Use the relevant parts of this standard order:

1. `PRECONDITIONS & SETUP`
2. `DESIGN & LAYOUT`
3. `FUNCTIONALITY`
4. `STATE & PERSISTENCE`
5. `SHOULD / SHOULD NOT RENDER`
6. `ACCESSIBILITY`
7. `REGRESSION & SIGN-OFF`

### Preconditions & setup

Cover activation, final URL, qualifying data/items, device widths, guest/signed-in state, variant selection, and initial native state.

### Design & layout

Cover hierarchy, placement, styling, breakpoint behavior, overflow, wrapping, animation/flicker, selected/inactive styling, and supplied visual references.

### Functionality

Cover primary interaction, click/keyboard behavior, downstream native flow, duplicate prevention, rerender behavior, and switching between states.

### State & persistence

Cover refresh for every persisted selection, session behavior, back/forward or return navigation, stale-state cleanup, and repeated refreshes when relevant.

### Should / should not render

Create explicit positive and negative scenarios from eligibility and guard logic. Typical negative cases include the wrong page, category, country or device; a missing target element; an unavailable state; conflicting basket contents; a suppression cookie; or non-selectable native content. Add app or other platform coverage only when the user explicitly confirms that a reachable journey exists and is in UAT scope.

### Accessibility

Cover keyboard reachability, Enter/Space activation, visible focus, accessible name, decorative icon treatment, and preservation of native controls. State only semantics supported by implementation or requirements.

### Regression & sign-off

Cover the complete affected journey, totals/pricing/order data, unrelated components, visible error states, performance/layout stability, and evidence requirements for failures.

## 5. Test-writing rules

- Write for a tester who can see and interact with the site but cannot inspect the console.
- Use direct verbs: `Open`, `Select`, `Refresh`, `Resize`, `Confirm`, `Complete`.
- Match the wording, tone, and level of detail in the user's supplied UAT references. Prefer short, natural instructions over formal or implementation-led language.
- Keep `Step / Check` focused on the action. Keep `Expected Result` focused on what the tester should see or what should happen.
- Treat the test table as a single journey. State shared setup once, reuse the state established by earlier rows, and do not restate the same action in multiple sections.
- Place each action or journey in the section where it is most useful. Do not duplicate a functionality check under regression unless the later row adds a distinct condition, risk, or observable outcome.
- Use plain outcome wording such as `You should...`, `The option should...`, or `The journey should...` when it matches the user's house style.
- Expected results must describe what is visible or what journey outcome occurs.
- Separate setup from assertion when combining them would make failure diagnosis ambiguous.
- Do not use vague phrases such as `where practical`, `if available to the audience`, or `cause normal content updates`. Give a concrete action, explain how to recognise a conditional state, and state `mark N/A` when that state or an optional accessibility tool is unavailable.
- Do not expose code terms such as `input absent`, `rendered form`, `mutation observer`, or `orphaned control`. Translate them into visible website behaviour.
- Never invent an app, app-checkout, or other platform test. Include app coverage only when the user explicitly confirms that a reachable app journey exists and is in UAT scope.
- Say `SHOULD render` and `SHOULD NOT render` in the explicit render section.
- Preserve native terminology and capitalization shown in the product UI.
- Prefer live-native-copy caveats over brittle hard-coded price/threshold wording.
- Avoid arbitrary timing claims. Include timing only when specified or measurable from implementation.
- Never create a step, expected result, regression check, or visual reference for the site's native loading or skeleton state. Treat it as page-controlled behavior outside the UAT scope, including during refresh or navigation scenarios.
- Include mobile and desktop when in scope; use actual breakpoints found in code.
- Include guest and signed-in coverage when targeting or state differs.
- Never retain a test solely because it existed in a previous project.

## 6. Visuals sheet

Title the sheet `OPTIxxx – VISUAL REFERENCES` when an ID exists, otherwise use the project title.

Write only text that helps testers identify a screenshot or judge its expected state. Descriptive image labels are usually sufficient. Add a caption only for a necessary comparison, action or specific design/live difference that is not already clear from the label or test row.

Do not add a general introduction, capture browser/date/viewport metadata, production commentary, quality claims, blanket live-data disclaimers or notes about whether screenshots count as executed tests. Keep required device/browser settings and product-substitution instructions in setup or the relevant test row. Store provenance and QA notes in metadata or temporary verification output.

Before delivery, run `scripts/eval_visuals.py` and perform the semantic review in [visuals-editorial-eval.md](visuals-editorial-eval.md).

Label images with compact IDs:

- `D1`, `D2`, ... for desktop states.
- `M1`, `M2`, ... for mobile states.
- `U1`, ... for unavailable/suppression examples.
- `R1`, `R2`, ... for refresh/persistence states.

Place paired desktop/mobile states side-by-side when their heights permit. Stack full-width references when pairing would make them unreadable.

Choose visuals for tester usefulness, not a target count. A full-page image can orient the tester, but if a tested feature is too small to judge at normal workbook viewing size, add a clearly labelled close-up cropped from the same source. Reuse one visual across related checks; omit an image when text alone is clear. Label design references as designs and note known differences from the live build; do not present a design image as proof of live behavior.

For every embedded image:

- Save a copy in `UAT Files/UAT Script/Screenshots/` using a clear, descriptive filename.
- Preserve its aspect ratio.
- Keep the label visible above it.
- Leave enough vertical space before the next label.
- Use the user's highlighted/annotated version when one is supplied.
- Do not embed developer-tools, console, source-code, or implementation-reference images for ordinary UAT testers.
- Never embed or document a native page-loading or skeleton frame. It is controlled by the site/page and is unrelated to the experiment or feature under test in every scenario. Use stable before/after states for refresh and navigation evidence.
- Do not embed an entire recording. Extract only stable frames that demonstrate distinct requirements.
- Remove and renumber all labels and test references when a visual is dropped.

## 7. Code-to-test translation

Translate implementation evidence as follows:

| Code evidence | UAT coverage |
| --- | --- |
| URL/path/category guard | Positive target page plus negative out-of-scope page. |
| Missing-element early return | If the option or component is not offered, no experiment-only control appears and the rest of the journey works as normal. |
| Availability/content guard | Unavailable or information-message state is not hidden or replaced. |
| Selected radio/input state | Initial selected-state render and switching behavior. |
| Session/local storage or server-restored state | Refresh, return navigation, and stale-state tests. |
| Mutation observer/rerender hook | Repeat the visible interaction or state change; confirm content is not duplicated and the current selection remains correct. |
| Responsive CSS/media query | Boundary widths, stacking, wrapping, and overflow checks. |
| Inserted button/link | Copy, placement, pointer and keyboard behavior, focus, and accessible name. |
| Animation/transitions | No flicker, overlap, jump, or duplicate content during reveal. |
| Cleanup/removal logic | Switch states and confirm there are no duplicate controls, incorrect selected styling, or unrelated hidden content. |

The implementation explains what to test; it is not tester-facing evidence.

## 8. Quality gate

Before delivery, confirm:

- All user requirements appear in at least one test or context statement. Retain older-script checks only when current requirements or build evidence support them; mark unresolved or TBC details for verification.
- Every meaningful code guard has a positive or negative scenario.
- Every referenced image exists. When a visual materially aids a check and source evidence is available, the check points to an image readable at normal workbook viewing size; every embedded image supports a check or is labelled as a full-design overview.
- Every Visuals cell has passed the automated check and the tester-purpose review; no authoring commentary or unnecessary caption remains.
- Every tester step can be understood without project or developer clarification; no vague or implementation-led wording remains.
- No app, app-checkout, or other product surface has been invented. Conditional and optional-tool checks include clear `N/A` guidance where needed.
- The script is concise and consistent with supplied UAT references; additional detail is included only where it helps the tester perform the action or judge the result.
- Every test row has a distinct pass/fail purpose. Shared setup and test actions appear once; no functionality journey is repeated under regression without adding a distinct condition, risk, or visible outcome.
- The yellow banner contains exactly one link, which is the final test URL. Activation and cookie-setter links remain in the context setup only.
- No loading/skeleton test, expected result, wording, or visual remains; no developer-tools or obsolete image remains.
- No stale project-specific content remains from the reference workbook.
- No tester instruction requires developer tools without explicit approval.
- URLs are complete plain text and visible.
- Pass, Fail, and Comments columns are blank and usable.
- Every numbered test row is vertically centred; its left-aligned tester-text cells use indent level `1`, while `ID`, `Pass`, and `Fail` remain horizontally centred. Context, banners, headers, and section dividers are unchanged.
- Text is not clipped and images do not overlap labels or each other.
- Formula/error scan is clean.
- Both sheets have been rendered and visually checked.
- The final workbook is saved directly under `UAT Files/UAT Script/`, and its UAT screenshots are saved under `UAT Files/UAT Script/Screenshots/`. The workbook filename contains the complete project-root directory name and correct version suffix, earlier finished versions are preserved, and no other nested or inspection-output files remain there.
