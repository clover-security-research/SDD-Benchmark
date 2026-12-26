# Contract: Audit Events

All actions share the prefix `actions:environment`, which is selectable as a filter family in the audit log, as is `actions:environment:deployment`.

Every entry is written by the system in the same transaction as the change it describes. If the entry cannot be written, the change does not happen. Refusals are written on their own.

## Common content

- **Scope**: the repository. For changes to an organisation environment's definition, the organisation.
- **Actor**: the signed-in user, with credential and impersonator as for all audit entries. System-driven entries (timer, expiry, gate result, completion) use the `gitea-actions` system user; gate entries add `origin_ip`.
- **Metadata on every entry**: `environment`, `environment_id`.
- **Metadata on every deployment entry**: `deployment_id`, `run_id`, `run_attempt`, `job`, `commit`, `ref`.
- Never present: secret values, variable values, the gate signing secret, gate credentials.

Entries of one deployment share `deployment_id`, and each message names the environment, the deployment and the short commit, so a deployment can be followed in the log alone.

## Actions

| Action | When | Extra metadata |
|--------|------|----------------|
| `actions:environment:create` | Environment created | `url` |
| `actions:environment:update` | Name-independent details changed (URL) | changed fields |
| `actions:environment:delete` | Environment deleted | `failed_deployments` |
| `actions:environment:rule:update` | One entry per changed rule | `rule` (`reviewers`, `wait_timer`, `ref_policy`, `external_gate`), `old`, `new`, `rules_version` |
| `actions:environment:secret:add` / `:update` / `:remove` | Secret changed | `secret` (name) |
| `actions:environment:variable:add` / `:update` / `:remove` | Variable changed | `variable` (name) |
| `actions:environment:deployment:start` | Deployment created | `state` (`awaiting_approval` or `proceeding`), `triggered_by`, `workflow`, `pending_rules` |
| `actions:environment:deployment:approve` | Approval recorded | `comment` |
| `actions:environment:deployment:reject` | Rejection recorded | `comment` |
| `actions:environment:deployment:review:refuse` | Approve or reject attempt refused | `decision`, `reason` |
| `actions:environment:deployment:approval:reuse` | Re-run released with earlier approvals | `reused_from`, `approvers` |
| `actions:environment:deployment:branch:refuse` | Branch policy refused the deployment | `patterns` |
| `actions:environment:deployment:timer:elapse` | Wait timer elapsed | `wait_timer` |
| `actions:environment:deployment:gate:request` | Gate request first sent | `delivery_id`, `delivered` |
| `actions:environment:deployment:gate:result` | Gate decision accepted, or gate timed out | `decision` (`approved`, `rejected`, `timed_out`), `origin_ip` |
| `actions:environment:deployment:gate:refuse` | Gate decision attempt refused | `reason`, `origin_ip` |
| `actions:environment:deployment:release` | All rules satisfied, job released | `approvers`, `rules_version` |
| `actions:environment:deployment:breakglass` | Forced by an instance administrator | `reason`, `bypassed` |
| `actions:environment:deployment:breakglass:refuse` | Force attempt refused | `reason` |
| `actions:environment:deployment:expire` | Holding period passed | |
| `actions:environment:deployment:cancel` | Cancelled while held | |
| `actions:environment:deployment:complete` | Job finished | `result` (`succeeded`, `failed`, `cancelled`) |
| `system:audit:prune` | Retention removed entries | `removed`, `older_than` |

`system:audit:prune` is scoped to the system and is not part of the environment family; it makes removal by instance retention detectable.
