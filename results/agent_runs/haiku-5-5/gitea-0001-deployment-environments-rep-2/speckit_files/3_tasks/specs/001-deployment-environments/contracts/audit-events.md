# Contract: Audit Events

**Feature**: [spec.md](../spec.md) | **Data model**: [data-model.md](../data-model.md)

Registered with `define(id, message)` in `models/audit/action.go` under the `actions:environment`
family (FR-038). Every entry records actor, environment, repository, commit SHA and time
(FR-037). Secret and variable entries record the name only.

| Action ID | Message template | Extra metadata |
| --- | --- | --- |
| `actions:environment:create` | Created environment {scope}. | |
| `actions:environment:update` | Updated environment {scope}. | changed fields |
| `actions:environment:delete` | Deleted environment {scope}. | runs cancelled |
| `actions:environment:secret:add` | Added secret {secret} to environment {scope}. | name |
| `actions:environment:secret:remove` | Removed secret {secret} from environment {scope}. | name |
| `actions:environment:variable:add` | Added variable {variable} to environment {scope}. | name |
| `actions:environment:variable:remove` | Removed variable {variable} from environment {scope}. | name |
| `actions:environment:deployment:start` | Started deployment of run {run} to environment {scope}. | commit |
| `actions:environment:approval:approve` | Approved deployment {run} for environment {scope}. | reviewer, commit |
| `actions:environment:approval:revoke` | Revoked approval of deployment {run} for environment {scope}. | reason |
| `actions:environment:approval:reject` | Rejected deployment {run} for environment {scope}. | commit |
| `actions:environment:gate:request` | Sent gate request for deployment {run} to environment {scope}. | gate host (no URL path, no credential) |
| `actions:environment:gate:result` | Recorded gate result for deployment {run} for environment {scope}. | outcome |
| `actions:environment:breakglass` | Broke glass on deployment {run} for environment {scope}. | reason |
| `actions:environment:deployment:complete` | Completed deployment {run} for environment {scope}. | result |
| `actions:environment:cancel` | Cancelled deployment {run} while awaiting approval. | |

Notes:
- The gate request audit records the host only, so an audit reader cannot see a path or
  credential.
- Gate host refusals (FR-032) use `actions:environment:gate:result` with outcome `host_refused`.
- Approval for a deployment uses the reviewer as actor and the run as the scope target, so
  the event filter by repository and by family returns it.
- Retention: `DeleteOldEvents` (the existing cron) may remove entries past the configured age.
  This is an operator setting and not a product path; see D11.
