# Contract: Audit events for environments

**Date**: 2026-12-24 | **Spec**: [../spec.md](../spec.md) (FR-003, FR-025, SC-002, SC-010)

Registered in `models/audit/action.go` with `define(...)`, under the `actions:environment` family, so `ActionFilters()` exposes `actions:environment` as a filter. Each event is recorded through `services/audit` with: actor (the user, or zero for external gate and expiry), scope `repository` (repo ID and name), and metadata.

Every deployment event carries metadata `environment`, `commit_sha`, `run_id`, `deployment_id`, and `ref`. Every event is timestamped by the audit log itself.

## Configuration events (FR-003)

| Action | Message template | Metadata |
| :--- | :--- | :--- |
| `actions:environment:create` | Created environment {environment} in repository {scope}. | `environment` |
| `actions:environment:update` | Updated environment {environment} in repository {scope}. | `environment`, `changes` (names of changed fields, no values) |
| `actions:environment:delete` | Deleted environment {environment} in repository {scope}. | `environment` |
| `actions:environment:secret:add` | Added secret {name} to environment {environment}. | `environment`, `name` |
| `actions:environment:secret:remove` | Removed secret {name} from environment {environment}. | `environment`, `name` |
| `actions:environment:variable:add` / `:remove` / `:update` | As above for variables. | `environment`, `name` |

Secret values are never written to metadata.

## Deployment events (FR-025)

| Action | When | Extra metadata |
| :--- | :--- | :--- |
| `actions:environment:deployment:start` | A job reaches its environment and is waiting. | `required_approvals` |
| `actions:environment:deployment:approve` | A reviewer approves (once per reviewer). | |
| `actions:environment:deployment:reject` | A reviewer rejects. | `reason` |
| `actions:environment:deployment:refuse` | Branch or fork rule refuses the job; reviewers are not notified. | `reason` (for example `ref feature/x not allowed`) |
| `actions:environment:deployment:gate:request` | External gate notified (1.29). | `gate_url` host only |
| `actions:environment:deployment:gate:result` | External gate decision accepted, or a failed or timed-out notification. | `result` (`approved`, `rejected`, `expired`, `error`) |
| `actions:environment:deployment:gate:refused` | Decision with invalid token or wrong state (1.29). | `reason` |
| `actions:environment:deployment:complete` | Job finished. | `result` |
| `actions:environment:deployment:cancel` | Run cancelled while waiting (spec User Story 4). | |
| `actions:environment:deployment:breakglass` | Instance admin forces a waiting deployment (1.29). | `reason`, `impersonator` if applicable |

Requirement check against SC-010: every deployment to an environment with protection rules must have a matching `approve`, `reject`, `gate:result`, or `breakglass` record. The integration test asserts this for each terminal state.

## Notes

- The `actions:environment:deployment:approve` action is recorded from the approval service, not the router, so batch approvals (FR-016) and single approvals write the same record.
- A recorded event is not tamper-evident (spec Assumptions); this is a known gap for the security review.
