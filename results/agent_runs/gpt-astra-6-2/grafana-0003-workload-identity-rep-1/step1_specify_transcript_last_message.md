Created the [feature specification](./specs/001-workload-identity/spec.md) in `specs/001-workload-identity/`. All 16 [quality checklist](./specs/001-workload-identity/checklists/requirements.md) items passed. No clarification markers remain. The specification is ready for `$speckit-plan`.

The specification records decisions on all four PRD open questions. The preview GitHub Action targets github.com, the policy list shows the last successful exchange, Kubernetes namespace matching uses `glob`, and static-token usage stays outside exchange history.

It also makes one lifecycle assumption explicit for review: disabling an account, policy, or organization stops new exchanges immediately. Previously issued workload tokens remain usable until expiry.