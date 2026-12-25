Created the [feature specification](./specs/001-jit-workload-access/spec.md) in `specs/001-jit-workload-access/`. All 16 items in the [requirements checklist](./specs/001-jit-workload-access/checklists/requirements.md) passed. No clarification markers remain.

The specification records four decisions where the PRD’s proposed behavior conflicts with its access guarantees:

- A sev1 request pending for ten minutes escalates to a human approver.
- Request edits take effect immediately within explicitly approved bounds. Broader access requires approval on the same request.
- Team leads can approve host debugging on operator-delegated dedicated nodes that run a team pod. Shared-node access requires cluster-authorized approval.
- Direct and delegated sessions share one enforced session limit. Credentials remain subject to the grant’s current scope, expiry and revocation.

Ready for `$speckit-plan`. Only the specification step was run.