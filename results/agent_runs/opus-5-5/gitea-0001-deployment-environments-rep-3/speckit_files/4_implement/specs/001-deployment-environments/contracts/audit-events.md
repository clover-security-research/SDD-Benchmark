# Contract: Audit Events (`actions:environment` family)

These actions are defined in `models/audit/action.go`. Every one of them is matched by the existing `actions` and `actions:environment` prefix filters (FR-033).

**Scope**: the repository for environment configuration changes and for deployment events. The organisation for organisation environment configuration changes.

**Actor**: the signed-in user. Gate decisions and system events use the Gitea Actions system user (ID −2). `ActorCredential` is `deployment-gate:<environment_id>` or `system`.

**Common metadata for deployment events** (FR-034): `environment`, `environment_id`, `deployment_id`, `run_id`, `job_id`, `commit_sha`, `ref` and `workflow`. Events record names only, never secret or variable values.

| Action | Message template | Extra metadata |
|--------|------------------|----------------|
| `actions:environment:create` | Created deployment environment {environment} in {scope}. | `environment` |
| `actions:environment:update` | Updated deployment environment {environment} in {scope}. | `environment`, `changes` (field names) |
| `actions:environment:delete` | Deleted deployment environment {environment} from {scope}. | `environment` |
| `actions:environment:protection:update` | Changed protection rules of environment {environment} in {scope}. | `environment`, `required_approvals`, `reviewers`, `prevent_self_review`, `wait_timer`, `ref_policies`, `gate_url` (host only) |
| `actions:environment:secret:add` / `:update` / `:remove` | Added/Updated/Removed secret {secret} of environment {environment} in {scope}. | `environment`, `secret` |
| `actions:environment:variable:add` / `:update` / `:remove` | Added/Updated/Removed variable {variable} of environment {environment} in {scope}. | `environment`, `variable` |
| `actions:environment:deployment:hold` | Deployment {deployment_id} of {commit_sha} to {environment} in {scope} is awaiting approval. | common, `triggering_user` |
| `actions:environment:deployment:start` | Deployment {deployment_id} of {commit_sha} to {environment} in {scope} started. | common, `release_kind` |
| `actions:environment:deployment:complete` | Deployment {deployment_id} to {environment} in {scope} finished with {result}. | common, `result` |
| `actions:environment:deployment:approve` | Approved deployment {deployment_id} to {environment} in {scope}. | common, `comment` |
| `actions:environment:deployment:reject` | Rejected deployment {deployment_id} to {environment} in {scope}. | common, `comment`, `reason` |
| `actions:environment:deployment:refuse` | Refused deployment {deployment_id} of {ref} to {environment} in {scope} by branch policy. | common |
| `actions:environment:deployment:expire` | Deployment {deployment_id} to {environment} in {scope} expired without a decision. | common |
| `actions:environment:deployment:bypass` | Bypassed protection rules of deployment {deployment_id} to {environment} in {scope}: {reason}. | common, `reason`, `bypassed_rules` |
| `actions:environment:gate:request` | Sent deployment gate request for deployment {deployment_id} to {environment} in {scope}. | common, `gate_host`, `attempt`, `status_code` |
| `actions:environment:gate:decision` | Deployment gate {state} deployment {deployment_id} to {environment} in {scope}. | common, `state`, `comment` |
| `actions:environment:gate:decision:refused` | Refused deployment gate decision. | `token_last_eight`, `reason` (`invalid`/`used`/`expired`/`not_waiting`). Scope: the repository if the token resolved to one, otherwise system |
| `actions:environment:gate:timeout` | Deployment gate for deployment {deployment_id} to {environment} in {scope} timed out. | common |

Notes:

- `self_review` changes are part of `protection:update` (FR-017).
- A batch review records one `approve` or `reject` event per deployment (FR-021).
- No route or service allows an audit entry to be changed or deleted. Only `[audit] RETENTION_DAYS` removes entries (FR-035).
