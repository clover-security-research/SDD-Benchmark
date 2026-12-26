Created the [feature specification](./specs/001-jit-workload-access/spec.md) in `specs/001-jit-workload-access/`. All 16 [quality checklist items](./specs/001-jit-workload-access/checklists/requirements.md) passed. No clarification markers remain. The specification is ready for `$speckit-plan`.

Three assumptions affect the access model:

- A sev1 request pending for ten minutes triggers escalation and still requires a named human approver.
- Namespace leads may approve host access only on operator-delegated nodes that currently host a pod from their namespace. Other nodes require cluster-wide approval.
- Terminal credentials follow the live request’s scope, session limit and end time, including after edits or revocation.