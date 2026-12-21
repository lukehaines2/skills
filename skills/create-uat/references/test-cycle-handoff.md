# UAT evidence for test cycles and GitHub intake

Every finished workbook gets a companion JSON manifest in `UAT Files/UAT Metadata/`. Keep metadata outside `UAT Script/`, whose layout remains workbook versions plus `Screenshots/`. This manifest is local evidence for `/triage-test-reports`; it does not publish, upload, create a cycle, or configure an automation.

## Export the finished workbook

After workbook QA, write a temporary context JSON from current project evidence:

```json
{
  "project_id": "EXP123",
  "project_title": "Delivery Estimate Labels",
  "setup": {
    "activation_url": null,
    "final_url": "https://example.com/checkout",
    "instructions": [],
    "scope": [],
    "exclusions": []
  },
  "code_paths": []
}
```

The values above are illustrative. Use the actual project ID, URLs, setup, scope, and the relative paths of implementation files inspected for this workbook. Record unknown setup fields as `null` or empty lists, and disclose material assumptions in the workbook. Do not copy another project's facts or include credentials, authentication cookies, or access tokens. A non-secret tester preview URL already in the workbook can be recorded.

```bash
python3 <skill-directory>/scripts/export_uat_manifest.py \
  '<project-root>/UAT Files/UAT Script/<project-name>_UAT_Script-v1.xlsx' \
  --project-root '<project-root>' --context '<temporary-context.json>'
```

The helper uses Python's standard library. It reads exact `ID`, `Section`, `Step / Check`, and `Expected Result` cells from every test tab containing those headers (including `UAT Script`, `PLP` and `PDP`), rejects duplicate IDs across tabs or missing test text, and saves workbook version/hash, sheet/row locations, context, setup, and code file hashes plus Git revision/dirty state when available. It does not invent expected results or rewrite XLSX files. Its output path includes the workbook stem and content hash. Repeating the same export reuses the same record; conflicting context is refused.

Keep existing test IDs when revising. Allocate new IDs for new checks; do not recycle removed IDs for unrelated tests. Interpret each ID within its recorded workbook version. Changed expectations require a new workbook version, and old manifests remain available.

Validate the result:

```bash
python3 <skill-directory>/scripts/export_uat_manifest.py \
  --project-root '<project-root>' --check '<manifest-path>'
```

## Register the issued cycle when it is known

Workbook creation can finish before a test cycle exists. Do not block creation or guess a cycle from an experiment ID, date, cycle name, or `v4` text. Report that cycle registration remains pending.

When project evidence or the user identifies the actual cycle and the exact workbook(s) issued to testers, bind them:

```bash
python3 <skill-directory>/scripts/register_test_cycle.py \
  --project-root '<project-root>' --manifest '<manifest-path>' \
  --cycle-id '<actual-cycle-id>' --cycle-name '<exact-cycle-name>' \
  --product-id '<actual-product-id>' --build '<exact-build-name>' \
  --cycle-url '<actual-cycle-url>'
```

Repeat `--manifest` when one cycle uses multiple issued workbooks, for example separate desktop/mobile scripts. The local registry is `UAT Files/Test Cycles/cycles.json`, schema version `1`, with `cycles` entries containing `project_id`, `cycle` (`id`, `name`, `product_id`, `build`, `url`), `uat_manifests` (project-relative path/hash and workbook path/hash), and `registered_at`. The manifest schema version is `1`, with `project`, `workbook`, `setup`, `workbook_context`, `code`, and `tests`.

Registration is evidence that these workbooks were issued, not a guess based on whichever version is newest. It rejects a conflicting binding; `--replace` is only for a correction explicitly confirmed by the user and retains the previous entry in `history`. Preserve registered workbooks unchanged. After registration, even cosmetic amendments go into a new workbook version so the issued artifact and its hash remain verifiable. New versions do not change existing cycle bindings automatically.

When delivering, link the workbook and manifest and mention whether the cycle is registered or pending. Do not require test-platform credentials to create UAT, create listeners or schedules, or update test-platform/GitHub statuses as part of this handoff.

## Local triage cycle folders

`/triage-test-reports` numbers local runs as `cycle01`, `cycle02`, etc., under `UAT Files/Test Cycles/`. These local names are independent of the workbook version and actual test-platform cycle ID. Keep `cycles.json` at the project-level `Test Cycles` directory so every run can use its issued UAT binding. Several testing or fix-verification cycles may legitimately reference the same workbook; never increment or rename the workbook merely because another triage run starts.
