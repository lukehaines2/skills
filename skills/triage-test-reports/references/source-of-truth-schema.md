# Source-of-truth schema

The active `UAT Files/Test Cycles/cycleNN/triage.json` is the editable source of truth for that run; `current.json` identifies it. Earlier numbered folders preserve read-only history. Compatibility CLI paths ending in the project-level `Test Cycles/triage.json` resolve the active pointer. Generated HTML and Markdown views may be replaced on every import or local state update.

GitHub JSON snapshots and preserved historical source files are immutable references under each cycle’s `source/`. The project-level inbox holds unassigned deliveries and each cycle’s inbox holds its dashboard reviews; it is not the long-term archive.

Supplementary email captures also live under the selected cycle's `source/`, separately from GitHub provenance. Follow [email-context.md](email-context.md) for attribution and cycle binding. Their relevant findings, links and capture paths are recorded in existing `preliminary_triage.rationale` and `evidence_gaps` fields through the issue-ID updater; no new queue fields are required. Email captures do not replace `source`, `source_history`, `github` or `source_fields`, and do not establish a user decision or verification state.

## Queue structure

- `schema_version`: Integer format version.
- `run`: Local folder name, actual test-platform cycle identity, full/retest kind, selected retest issue IDs, and creation time.
- `source`: Import metadata, the original received path, the preserved source-relative snapshot path in `source_file`, and its SHA-256 hash in `sha256`.
- `allowed_values`: Valid human-decision and workflow values.
- `issues`: Imported issues in stable order, retaining earlier and resolved records. Cycle-aware intake uses schema version 6 and records `run` metadata; existing queues remain readable without re-importing their historical sources.

Each issue also has `present_in_latest_import`. Missing rows are retained with this set to `false`, preventing a filtered or incomplete refresh from silently deleting prior decisions.

## Issue ownership

Fields under `tester_report` and `source_fields` come from the latest source snapshot and are refreshed on import. They are observations, not proof of live external status.

GitHub reports also contain `github` (repository, issue number/URL, observed state/reason, timestamp, labels, source fingerprint, snapshot path/hash) and `uat_link` (registered cycle, manifest/workbook references, exact row candidates, match status, and code drift). These imported fields are not editable through local merge patches. Missing known reports remain in the queue; absence is not closure. `source_history` retains earlier import provenance. Per-report snapshots preserve GitHub source provenance when a historical queue is refreshed from GitHub. `previous_run` links a repeated report to its earlier queue and preserves the prior decisions, diagnosis, implementation, and evidence as historical context. It does not establish current-cycle verification.

The following fields are locally managed and preserved by issue ID:

- `decision`: `untriaged`, `fix`, `wont_fix`, or `reject`. This is report **acceptance**, not resolution. `fix` means Approve: the report is valid and a local fix is planned.
- `decision_rationale`: The user's reasoning or an agent draft explicitly approved by the user.
- `workflow_status`: `untriaged`, `queued`, `investigating`, `awaiting_approval`, `implementing`, `ready_for_review`, `verified`, or `closed`.
- `queue_position`: `null`, or a positive integer kept only for an older queued record. The dashboard no longer builds a work order. Approving a tester report does not set this. The agent works one named issue, then stops.
- `preliminary_triage`: Exact UAT linkage, scope alignment, advisory action/value recommendation, confidence, evidence gaps, and the planned depth of Pass 2.
- `validation`: Preview activation, reported/tested environment, device-match quality, steps attempted, result, evidence paths, findings, limitations, and whether the full second pass was performed or skipped.
- `agent_analysis`: Cause hypothesis, affected files, proposed fix, risks, and suggested tests. Analysis is not source evidence.
- `implementation`: Files changed, tests run, result summary, and limitations.
- `user_notes`: User-owned notes; never discard them.
- `intake_review`: Review bookkeeping: `required` (boolean), reason, observed source fingerprint, and optional `reviewed_fingerprint`. Set `required` false only after preliminary review of that source; this does not change a user decision or resolved workflow.

The updater uses an in-memory `_queue_revision` to refuse stale writes under a shared write lock. This field is never persisted in `triage.json`. Imports, review files, and dashboard saves use the same writer.

## State rules

- Imported content does not choose `decision`.
- Preliminary recommendations do not choose `decision` and must remain distinguishable from the user's final decision.
- `TRIAGE.html` opened as a file never writes to the queue. On the localhost recorder, each acceptance click is written immediately through `scripts/apply_review.py`, and the page polls `GET /__triage__/state` so the open tab and `triage.json` stay the same. A browser-local draft exists only when that write fails, or when the page was opened as `file://`.
- `queued` is the workflow state a dashboard acceptance review sets or clears. It does not by itself move an issue out of `investigating` or later states, and it does not bypass the `decision: fix` requirement for implementation states.
- Mark as resolved on an approved issue (`decision: fix`) sets `workflow_status` to `verified` and clears `queue_position`, including when the issue was queued, in progress, or `ready_for_review`. `closed` stays closed. Changing the decision away from `fix` clears a dashboard `verified` status. This records the local resolution only; it does not update the test platform.
- `not_reproduced` means the required preview and a sufficiently matching environment were actually tested. Use `environment_blocked` or `insufficient_information` when they were not.
- Evidence files belong under the active `cycleNN/evidence/<issue-id>/`; store relative paths in `validation.evidence_files`.
- Only issues with `decision: fix` may move to implementation states.
- `ready_for_review` means code exists locally but the user has not necessarily accepted or verified it. The dashboard offers **Mark as resolved** on every approved issue; choosing it records `verified`.
- `verified` requires user confirmation or objective test evidence the user has accepted.
- Local state never implies that the corresponding platform status was updated. Acceptance (`decision: fix` → Approve) and resolution (Mark as resolved) are recorded separately in the test platform.
- Refresh source only for intake, not to regenerate views. Use `scripts/update_triage_queue.py` for local state so updates target one issue ID, remain atomic, preserve import provenance, and regenerate the affected Markdown views.
- Run `scripts/update_triage_queue.py <triage.json> --check` before handoff. It validates controlled values, decision/workflow invariants, evidence paths and file encodings, source hash when available, and unique issue IDs.

## Preliminary triage values

- `alignment`: `unreviewed`, `aligned`, `partially_aligned`, `misaligned`, or `unclear`.
- `recommended_action`: `unreviewed`, `approve`, `approve_wont_fix`, or `reject`.
- `recommended_value`: `not_applicable`, `somewhat_valuable`, `very_valuable`, or `exceptionally_valuable`.
- `confidence`: `unreviewed`, `low`, `medium`, or `high`.
- `second_pass_depth`: `unreviewed`, `full`, `focused`, or `skip_candidate`. A skip candidate still requires the closest safe validation attempt and a written reason.

## Validation values

- `result`: `not_attempted`, `reproduced`, `partially_reproduced`, `not_reproduced`, `environment_blocked`, `insufficient_information`, or `skipped`.
- `device_match`: `not_assessed`, `exact`, `closest_available`, `mismatch`, or `unknown`.
- `full_second_pass_performed`: Boolean. When false after an attempt, record `skip_reason` or the limiting condition.
- `post_validation_recommendation`: Updated action, value, confidence, and rationale after the attempt.

## Resolved history and external updates

Active hides locally verified/closed approved issues unless they require changed-source review. Resolved and All issues retain them. GitHub closing does not set local `verified`, and local resolution does not close GitHub or update the test platform. The user has not chosen external update timing or a listener; intake must not create either automatically.

## Local cycle index

See [cycle-runs.md](cycle-runs.md). `current.json` stores schema `1`, `active_cycle`, and run entries with local folder, external cycle identity, kind, membership, and archive status. Only the importer publishes a new run after validating it and checking current decision revisions. An old unversioned queue is archived before its working copies are cleared. Updates to archived queues and reviews carrying a different `run_id` are refused; source-mismatch overrides cannot bypass cycle identity.

## Retired outcome compatibility

New decisions are Approve & fix, Approve (won't fix), or Reject. Missing evidence is recorded in rationale, confidence, and evidence gaps; it is not a fourth decision. Historical `needs_info` decisions and `request_more_info` recommendations remain readable for audit. The dashboard presents a retired decision as undecided and a retired recommendation as Review needed, without rewriting the original record or converting it into an approval/rejection. Review saves and issue patches reject these retired choices even if an older queue lists them in its stored allowed values. Reassess retired recommendations using the available evidence before choosing an allowed recommendation.
