# Contract: Audit Events

All events are in the family `actions:environment`, selectable as one filter in every audit log view and in the export (FR-035).

## Common fields

| Field | Value |
|-------|-------|
| scope | the repository; for changes to an organisation environment, the organisation |
| actor | the acting user; `gitea-actions` for system and external-gate events |
| time, origin, IP address | as for every audit event |
| metadata `environment` | environment name |
| metadata `environment_level` | `repository` or `organization` |

Deployment events also carry `deployment_id`, `run_id`, `run_attempt`, `commit` and `ref`.
No event contains a secret value, a gate secret or a gate credential (FR-035).

## Events

| Action | When | Extra metadata | Required¹ |
|--------|------|----------------|-----------|
| `actions:environment:create` | environment created | `url` | |
| `actions:environment:update` | name or URL changed | `old_name` | |
| `actions:environment:delete` | environment deleted | `cancelled_deployments` | |
| `actions:environment:rules:update` | reviewers, count, timer, branch policy or gate changed | `changed` (rule names), `rules_version` | |
| `actions:environment:secret:add` | secret added | `secret` | |
| `actions:environment:secret:update` | secret replaced | `secret` | |
| `actions:environment:secret:remove` | secret removed | `secret` | |
| `actions:environment:variable:add` | variable added | `variable` | |
| `actions:environment:variable:update` | variable changed | `variable` | |
| `actions:environment:variable:remove` | variable removed | `variable` | |
| `actions:environment:deployment:start` | job reached the environment | `trigger_user`, `workflow`, `rules` (outstanding) | |
| `actions:environment:deployment:refuse` | branch policy refused the ref | `trigger_user` | yes |
| `actions:environment:deployment:approve` | a reviewer approved | `comment`, `approvals`, `required_approvals` | yes |
| `actions:environment:deployment:reject` | a reviewer rejected | `comment` | yes |
| `actions:environment:deployment:timer` | wait timer elapsed | `wait_timer` | |
| `actions:environment:deployment:gate:request` | gate request sent or failed | `delivery`, `response_status` | |
| `actions:environment:deployment:gate:result` | gate decided | `state`, `comment`, `via` | yes |
| `actions:environment:deployment:gate:refuse` | gate decision refused | `reason` | |
| `actions:environment:deployment:release` | deployment released | `reason` (`no_rules`, `approved`), `approvers` | yes |
| `actions:environment:deployment:carryover` | re-run reused an earlier release | `approvers`, `rerun_by`, `from_deployment_id` | yes |
| `actions:environment:deployment:breakglass` | administrator forced release | `reason`, `bypassed` | yes |
| `actions:environment:deployment:expire` | 30 days without release | | yes |
| `actions:environment:deployment:cancel` | run cancelled or environment deleted while waiting | `cause` | yes |
| `actions:environment:deployment:complete` | all jobs of the deployment finished | `result` (`succeeded`, `failed`) | |

¹ Required events are written in the same database transaction as the state change. If the entry cannot be written the change is rolled back and the caller gets an error (FR-036).

## Reading a deployment from the log (SC-003)

Filtering by `actions:environment` and the repository, the entries sharing one `deployment_id` give: who triggered it and which commit (`deployment:start`), every decision, why it was allowed to proceed (`release`, `carryover` or `breakglass`) and how it ended (`complete`, `reject`, `refuse`, `expire`, `cancel`).
