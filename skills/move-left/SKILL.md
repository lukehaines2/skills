---
name: move-left
description: Fix a reported bug and prove an automated check would have caught it earlier. Use for /move-left, $move-left, or requests to shift left and show a regression check failing without the fix.
---

# Move left

> Fix this and shift left. What could have caught this before I did? Add that, and show me that it fails without your fix.

## Find the missed check

Reproduce the reported behaviour and establish the expected result. Trace why the existing checks let it through. Choose the earliest reliable point in the project's normal workflow where the difference is observable.

For example, if a discount disappears on reload, exercise the save and reload path. Testing the discount calculation alone would miss the bug.

## Prove the fix

1. Add or strengthen the smallest automated check that exercises the failure. Make sure the normal test, build or CI command runs it. If a suitable check already exists but never runs, fix that gap.
2. Run the check on the broken version. Capture the command and the failure that matches the report. If it passes or fails for an unrelated reason, resolve that before treating it as evidence.
3. Fix the cause. Run the same check with the same inputs and expectations, then run the relevant surrounding checks.

If the fix is already in place, use an isolated copy with only the fix removed. Keep the check and any unrelated work intact.

## Show the evidence

Explain the cause, where the check now runs and why it would have caught the bug earlier. Show the command, the key failure output without the fix and the passing result with it. If either run is blocked, say what prevented it and which result remains unverified.
