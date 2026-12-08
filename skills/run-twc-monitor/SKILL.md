---
name: run-twc-monitor
description: Run the established competitor monitor from its own project using the current controller and runbook. Use for scheduled or manual runs in a configured monitor checkout.
---

# Run the competitor monitor

Open the intended monitor project and read its current daily runbook, workflow configuration and publication policy. Resolve the current run and use its controller, product definitions, stage order, and authorised destinations. Project data and code are required inputs.

Use the controller’s worker lock and stage tickets. Reconcile in-progress or uncertain writes against the actual destination before retrying. Preserve exact product and variant identity, fresh evidence, attempt counts and unresolved states. Reprocess retained evidence when it can close a gap. Keep independent stages moving if a dependency fails.

Before any guest basket mutation, apply the runbook’s preflight and cleanup rules. Publish only to the project’s authorised destinations after its verification gates pass. Verify each published artifact or release against its accepted run and use the project's final verifier before reporting completion. Return verified results and concrete blockers. Release the lock through the controller at the proper checkpoint.
