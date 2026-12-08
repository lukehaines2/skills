# Numbered triage cycles

Use simple project-local names: `cycle01`, `cycle02`, `cycle03`, and so on. These are local triage versions, not Applause IDs and not workbook versions. A workbook such as Bag v4 can support several different cycles.

```text
UAT Files/Applause/
  cycles.json                 issued UAT bindings to actual Applause cycles
  current.json                active local cycle and earlier run index
  TRIAGE.html                 opens the active dashboard
  cycle01/
    triage.json
    TRIAGE.html
    TRIAGE.md
    github-intake.json
    source/
    evidence/
    issues/
    inbox/
  cycle02/
    ...
```

Each cycle's `triage.json` owns its decisions, analysis, validation, and implementation. The importer manages `current.json`, schema `1`, with `active_cycle` and `runs` entries (`name`, actual `cycle` identity, `kind`, `member_issue_ids`, timestamps, and active/archived status). Queue schema `6` adds `run` metadata. Archives preserve their original queue, source, and evidence; their generated views show read-only history. Do not edit the pointer or rename cycle folders by hand.

## Decide new cycle or refresh

For user-invoked bulk intake, look for a new round first, then try to establish its actual Applause cycle from GitHub. Prefer an explicit Test Cycle ID or a test-cycle link in the body. Otherwise match the exact cycle name, product, and build against `cycles.json`. If registration is missing, follow [first-run-binding.md](first-run-binding.md) to recover it from corroborated handoff/results emails, issued artifacts and available user evidence, then continue. An authenticated Applause browser is one possible source, not a prerequisite when other evidence establishes the binding. `2nd Run` in a title and `v4` in a build are not numeric Applause IDs.

- One identified, unprocessed cycle: prepare the next local folder and switch to it after validating the new queue.
- The reports identify the current cycle, with no new cycle available: refresh its folder, keeping decisions and progress. Do not archive just because the user invoked the skill again.
- Several new cycles or incomplete identity/binding: inspect the user's request and source evidence, then ask only for the unresolved choice. Preserve the active dashboard while this is unresolved.
- The user explicitly requests a fresh local round despite the same reported Applause identity: pass `--new-run`. Record the actual identity as observed rather than inventing an external cycle number.
- A named issue validation/fix task: keep working in its selected current cycle; it does not initiate a cycle switch.

The GitHub importer automatically selects a single unseen registered cycle and returns its local folder and external identity. `--cycle-id` explicitly selects an actual registered Applause cycle. Its `--new-run` override is for an explicitly requested fresh round. Saved GitHub JSON uses the same identity checks as a live fetch. If the cycle identity or issued UAT is unresolved, keep the current dashboard intact and resolve the binding.

Never choose the latest GitHub issue number or export timestamp as proof of the latest testing cycle. A bulk re-export can create new GitHub timestamps for older reports. Missing registered UAT or changed evidence must be resolved before a new dashboard replaces the current one.

## Retests of existing bugs

A fix-verification cycle may reuse the original Applause issue IDs and original GitHub reports. Those reports may keep the original cycle name, or already be closed on GitHub. Establish the target verification cycle and exact issue membership from the user's request or actual retest evidence; an issue export alone may not establish either.

```bash
python3 <skill-directory>/scripts/import_github_issues.py \
  --project-root '<project-root>' --cycle-id '<verification-cycle-id>' \
  --issue-id '<first-Applause-issue-id>' --issue-id '<second-Applause-issue-id>'
```

Repeat `--issue-id` for every selected bug. This records a retest round, admits the selected closed reports, matches the issued UAT for the target cycle, and retains links to the original reports and prior local queue. If membership is incomplete or duplicated in GitHub, keep the current dashboard intact and resolve it first. Repeating a bare invocation of the active retest resumes its saved membership.

Prior decisions, diagnosis, fixes, and verification evidence remain under `previous_run`, with the archived queue path. A previously accepted bug can keep its acceptance decision during a retest; its current validation starts at `not_attempted`, and prior `verified`/`closed` status is not carried forward. Implementation of a further change still requires the user's approval of that concrete change. Do not interpret a GitHub closure or prior resolution as the retest passing. Record current retest findings and limitations through the usual issue-ID updater.

## Archive and switch safely

New source and UAT references are checked before publishing the switch. `cycle_runs.py` refuses to overwrite an existing folder and checks that neither the current pointer nor current decisions changed during preparation. If they did, re-read and retry; do not force the switch.

An existing unversioned queue is copied into `cycle01` with its source, issue views, inbox, and evidence, and the copy is validated before the original working copies are cleared. If that queue confidently matches the incoming cycle, it becomes the active `cycle01`; otherwise it remains an earlier archive and the new round gets `cycle02`. A mixed or unidentified legacy queue is labelled as such rather than assigned a guessed external cycle.

Once a run is archived, the shared writer refuses decision changes to it. Dashboard reviews include `run_id`, so a stale tab cannot write into a new run even when source hashes and issue IDs match. The recorder serves the project-level Applause directory, resolves the active pointer for writes, and uses the printed URL containing the active `cycleNN`. It can reuse a recorder for this project, but must not reuse another project's recorder.

Use the `triage_path` and `dashboard_path` returned by intake, or resolve the current pointer. Existing CLI calls using `UAT Files/Applause/triage.json` resolve to the active queue; do not expect a physical root queue after migration. Evidence belongs in the active cycle's `evidence/<issue-id>/`, with paths relative to that cycle's queue. The dashboard’s Cycle history links open earlier runs and provide a return link to the current one. Old history can be opened in the served browser without enabling writes.

After switching, open the printed active dashboard URL and identify both its local folder and actual Applause cycle to the user. Source imports adding or changing cards need a page reload; ordinary decisions still update through polling. Folder creation happens only during user-invoked intake. Do not create a listener or external status synchronization as part of cycle numbering.
