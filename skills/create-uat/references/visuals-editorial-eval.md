# Tester-only Visuals review

Use after editing Visuals and before exporting its manifest. Keep the report outside the tester-facing workbook.

Run `python3 <skill-directory>/scripts/eval_visuals.py '<workbook.xlsx>'`. It checks `Visuals` and surface tabs such as `PLP Visuals` and `PDP Visuals`, and lists every non-empty cell and flags common capture metadata, production commentary and blanket disclaimers. Fix findings, then rerun. `--self-test` exercises the supplied noisy paragraph and useful tester text.

The linter is a regression guard, not a semantic verdict. Review each listed cell and every clause against these questions:

1. **Tester purpose:** Does it identify the screenshot/page/state, tell the tester what to compare or do, or explain a specific difference that changes pass/fail judgement?
2. **Necessity:** Would removing it leave a tester unable to identify the reference or judge the result? If not, remove it. Prefer a descriptive image label over a caption repeating that label or the test table.
3. **Direct wording:** Is it a concrete label or instruction, without a preamble about the document, its production or its quality?
4. **Correct location:** Does it belong beside this screenshot? Put required activation, browser/device requirements and live-data substitution instructions in setup/test rows. Keep capture browser/date/viewport, verification status, evidence provenance and author notes in metadata or temporary QA output.

All four must pass. A clean automated result alone does not complete the review. Record any useful exception and its tester purpose in the temporary review report, never on Visuals.

Examples:

| Remove | Keep |
| --- | --- |
| Chrome live preview, 22 October 2026. | D1: Listing, Chalk Pink with the badge. |
| Focused views show badge hierarchy and colour state. | Check that the badge sits below reviews and above colour options. (Only when that guidance is not already clear from the label/test row.) |
| These are visual references, not recorded UAT passes. | No extra note. |
| Live names, prices, reviews and eligibility may vary. | In the relevant test/setup: If this product is unavailable, use another product with the same badge state. |
| Desktop captures: 1728px viewport. | D1: Desktop listing. |

When no visuals exist, keep a single practical instruction: “No screenshots are available. Use the expected results in the test tabs.” Label an actual design image as a design and state only differences necessary to avoid a wrong test result.
