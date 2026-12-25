Created the [feature specification](./specs/001-workload-identity/spec.md) in `specs/001-workload-identity`. All 16 items in the [requirements checklist](./specs/001-workload-identity/checklists/requirements.md) passed. No clarification markers remain.

The specification records four preview decisions: the GitHub Action supports github.com, the policy list omits “last used,” Kubernetes namespace matching uses `glob`, and static-token history stays separate. It also makes the lifecycle assumption explicit: disabling a policy stops new exchanges immediately, while previously issued tokens remain valid until expiry.

The specification is ready for `$speckit-plan`.