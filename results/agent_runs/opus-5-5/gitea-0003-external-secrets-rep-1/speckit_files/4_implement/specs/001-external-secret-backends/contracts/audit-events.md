# Contract: Audit events and settings

## Audit actions (added to `models/audit/action.go`)

The message templates follow the style already used in that file. No event ever contains a value, a token or a JWT (FR-022, SC-008).

| Action | Scope | Actor | Template placeholders / metadata |
|---|---|---|---|
| `organization:secret_backend:add` | org | doer | `{backend}`, type |
| `organization:secret_backend:update` | org | doer | `{backend}`, changed field names |
| `organization:secret_backend:remove` | org | doer | `{backend}` |
| `organization:secret_backend:grant_add` | org | doer | `{backend}`, grant ID, repos, patterns, flags |
| `organization:secret_backend:grant_update` | org | doer | same |
| `organization:secret_backend:grant_remove` | org | doer | `{backend}`, grant ID |
| `actions:external_secret:resolve` | repo | Actions user, origin `system` | `{secret}`, `{backend}`, run ID, job ID, path, key, lease ID |
| `actions:external_secret:deny` | repo | Actions user | same, plus reason (`policy`, `invalid_path`, `pull_request_target`, `passthrough_not_allowed`) |
| `actions:external_secret:fail` | repo | Actions user | same, plus reason (`backend_denied`, `not_found`, `unreachable`, `timeout`, `connection_not_found`, `disabled`, `config`) |
| `actions:external_secret:skip` | repo | Actions user | same, reason `fork_pull_request` |
| `actions:external_secret:lease_issue` | repo | Actions user | `{backend}`, lease ID, expiry |
| `actions:external_secret:lease_revoke` | repo | Actions user | `{backend}`, lease ID, result (`revoked` or `expired`) |
| `actions:external_secret:passthrough` | repo | Actions user | `{secret}`, `{backend}`, expiry |

## Settings (`modules/setting/actions.go`, `custom/conf/app.example.ini`)

```ini
[actions]
;; Allow organizations to connect external secret backends (HashiCorp Vault, AWS Secrets Manager)
;; and let workflows resolve secrets from them at job start.
EXTERNAL_SECRETS_ENABLED = false
```

These existing settings are reused:

- `[actions] ENDLESS_TASK_TIMEOUT` sets the job's maximum run time, which is the lease and token deadline.
- `[security] EGRESS_MODE` and `ALLOWED_HOST_LIST` set the network policy.

The feature adds two cron tasks, both configurable under `[cron.<name>]`:

| Task | Default schedule | Purpose |
|---|---|---|
| `actions_external_secret_leases` | `@every 30s` | Renews and revokes leases |
| `actions_secret_backend_health` | `@every 10m` | Checks connection health |

They are registered only when both Actions and external secrets are enabled.
