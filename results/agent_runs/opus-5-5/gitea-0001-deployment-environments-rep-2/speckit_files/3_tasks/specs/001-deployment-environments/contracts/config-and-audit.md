# Contract: Configuration and audit events

## `app.example.ini` (`[actions]`)

```ini
;; Enable deployment environments: environment-scoped secrets and variables and
;; protection rules (required reviewers, wait timer, branch policy) for jobs using `environment:`.
;ENVIRONMENTS = false
;;
;; Held deployments that are not decided within this duration are rejected as expired.
;PENDING_DEPLOYMENT_TIMEOUT = 720h
```

- The `[audit]` settings are unchanged.
- The UI warns when `RECORD_OUTPUT` is `disabled`, or when `RETENTION_DAYS` is between 1 and 89.
- A companion PR to the docs repository's config cheat sheet is required (see `docs/development.md`).

## Cron

| Task name | Schedule | Purpose |
|---|---|---|
| `actions_environment_deployments` | `@every 1m` | Release deployments whose wait timer passed (emit the run) and expire held deployments past `PENDING_DEPLOYMENT_TIMEOUT` |

This task is registered only when actions and environments are enabled.

## Audit actions (`models/audit/action.go`, family `actions:environment`)

Scope is the repository, or the organisation for org environments. Every deployment event carries these metadata keys: `environment`, `deployment`, `run`, `attempt`, `sha`, `workflow`.

| Action | Actor | Extra metadata |
|---|---|---|
| `actions:environment:create` / `update` / `delete` | user | `changes` (field names) |
| `actions:environment:rule:update` | user | `rule` (reviewers, wait_timer, branch_policy, external_gate), old and new summary without secrets |
| `actions:environment:secret:add` / `update` / `remove` | user | `secret` (name) |
| `actions:environment:variable:add` / `update` / `remove` | user | `variable` (name) |
| `actions:environment:deployment:request` | trigger user | `ref` |
| `actions:environment:deployment:hold` | system (Actions user) | `gates` |
| `actions:environment:deployment:approve` | reviewer | `comment`, `batch` (bool) |
| `actions:environment:deployment:reject` | reviewer or system | `comment` / `reason` |
| `actions:environment:deployment:cancel` | user | |
| `actions:environment:deployment:expire` | system | |
| `actions:environment:deployment:start` | system | `released_by` (approvers, or bypass) |
| `actions:environment:deployment:complete` | system | `result` |
| `actions:environment:deployment:bypass` (1.29) | instance admin | `justification`, `bypassed_gates` |
| `actions:environment:gate:request` / `decide` / `reject_callback` (1.29) | system / gate | `outcome`, `reason` |

These metadata keys are never written: secret values, gate signing secret, callback token.
