# Audit events

Defined in `models/audit/action.go` with `define(...)`. All are repository-scoped (organisation-scoped for org environments) and carry actor, environment name, commit SHA where applicable, and outcome. Metadata is copied at write time. No entry contains a secret value or a gate credential.

| Action | When |
|---|---|
| `environment:create` / `environment:update` / `environment:delete` | definition changes |
| `environment:rule:update` | timer, ref policy, count or gate URL changes |
| `environment:reviewer:add` / `environment:reviewer:remove` | reviewer changes |
| `environment:secret:add` / `:update` / `:remove` | secret names only |
| `environment:variable:add` / `:update` / `:remove` | variable names only |
| `environment:deployment:start` | the run reached the environment |
| `environment:deployment:refused` | branch/tag policy or untrusted-trigger refusal |
| `environment:deployment:approve` / `:reject` | reviewer decision |
| `environment:deployment:approval:ineligible` | an approval stopped counting |
| `environment:deployment:approval:reuse` | re-run reused earlier approvals, with the approvers named |
| `environment:gate:request` | notification sent |
| `environment:gate:result` | decision received, or a failed or refused attempt |
| `environment:deployment:override` | break-glass, with reason and bypassed gates |
| `environment:deployment:expire` / `:cancel` | pending closed |
| `environment:deployment:complete` | final outcome |

`audit.ActionFilters()` already exposes the `environment` prefix as a family filter.
