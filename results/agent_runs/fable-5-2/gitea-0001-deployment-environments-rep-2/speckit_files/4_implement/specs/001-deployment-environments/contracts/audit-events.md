# Contract: Audit events

Covers FR-038–FR-042. All actions are defined in `models/audit/action.go` and share the prefix
`actions:environment`, so the existing audit log filter (UI `action` select, `EventSearchOptions.ActionPrefix`)
returns them together (FR-040). Sub-families such as `actions:environment:deployment` are selectable too.

## Common fields

| Field | Value |
|---|---|
| Scope | The repository; the organisation for changes to a shared environment |
| Actor | The signed-in person; `gitea-actions` for the system; `external-gate` for a gate callback |
| Time, origin, IP, credential | As for every audit event |
| Metadata, always | `environment` |
| Metadata, deployment events | `deployment`, `run`, `job`, `commit`, `ref` |

No event contains a secret value, a variable value, the gate secret or a gate token (FR-039).

## Actions

| Action | When | Extra metadata |
|---|---|---|
| `actions:environment:create` | Environment created | |
| `actions:environment:update` | URL or protection rules changed | `changes`: per changed rule, old and new value (reviewers by name, approval count, timer, patterns, gate URL; the gate secret only as "changed") |
| `actions:environment:delete` | Environment deleted | |
| `actions:environment:secret:add` / `:update` / `:remove` | Secret added, replaced, removed | `secret` (name) |
| `actions:environment:variable:add` / `:update` / `:remove` | Variable added, changed, removed | `variable` (name) |
| `actions:environment:deployment:start` | Deployment created, held or not | `trigger_user` |
| `actions:environment:deployment:refuse` | Refused by ref policy | `patterns` |
| `actions:environment:deployment:approve` | A reviewer approved | `comment`, `approvals`, `required` |
| `actions:environment:deployment:reject` | A reviewer rejected, or the environment was deleted while held | `comment`, `reason` |
| `actions:environment:deployment:timer` | Wait timer elapsed | `wait_timer` |
| `actions:environment:deployment:gate:request` | Gate request sent or failed to send | `gate_host`, `result` |
| `actions:environment:deployment:gate:result` | Gate decision accepted, or gate timed out | `state`, `comment` |
| `actions:environment:deployment:gate:refuse` | Gate decision attempt refused | `reason` |
| `actions:environment:deployment:release` | Released by its rules or because there are none | `reason` (`no_rules` \| `approved`), `approvers` |
| `actions:environment:deployment:carryover` | Released by reusing an earlier approval | `reason` = `carried_over`, `original_deployment`, `approvers`, `rerun_by` |
| `actions:environment:deployment:breakglass` | Released by an instance administrator | `reason` = `break_glass`, `bypass_reason`, `bypassed` (pending gates) |
| `actions:environment:deployment:expire` | Pending limit reached | |
| `actions:environment:deployment:cancel` | Run or job cancelled while held or released | |
| `actions:environment:deployment:complete` | Job finished | `result` (`succeeded` \| `failed`) |

Every released deployment has exactly one of `…:release`, `…:carryover`, `…:breakglass` (FR-042).

## Guarantees and limits

- Events are written in the same database transaction as the change they describe.
- Storage, retention, export and access control are those of the audit log; no environment route or service updates or deletes audit rows (FR-041).
- Recording follows `[audit] RECORD_OUTPUT`. While it is `disabled`, nothing is recorded; deployment history remains available from the API and the environment page.
