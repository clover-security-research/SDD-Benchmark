# Contract: Configuration, metrics and audit

## `app.ini`

```ini
[apps]
;; Enable Gitea Apps. When disabled, app credentials are refused and no app events are sent, but data is kept.
ENABLED = true
;; Allow users to register apps under their own account. Organization owners can always register apps.
ALLOW_USER_APPS = true
;; Lifetime of installation tokens, at most 1h
INSTALLATION_TOKEN_LIFETIME = 1h
;; Lifetime of tokens apps use on behalf of users, at most 24h
USER_TOKEN_LIFETIME = 8h
;; Maximum number of apps per user or organization, -1 for no limit
MAX_APPS_PER_OWNER = 100
;; Maximum size of a downloaded logo in bytes
MAX_LOGO_SIZE = 1048576
```

Values above the maximum are reduced to it with a startup warning; zero or negative lifetimes stop startup. The section `[cron.cleanup_apps]` accepts the usual cron keys.

Dependencies: `[oauth2] ENABLED` for acting on behalf of users, `[webhook]` and `DISABLE_WEBHOOKS` for events, `[security] ALLOWED_HOST_LIST` for logo and webhook destinations, `[audit]` for audit records.

A companion pull request in the documentation repository updates the configuration cheat sheet, as `docs/development.md` requires.

## Metrics

| Metric | Type | Labels |
|---|---|---|
| `gitea_apps` | gauge | |
| `gitea_app_installations_active` | gauge | |
| `gitea_app_installation_tokens_issued_total` | counter | |
| `gitea_app_deliveries_total` | counter | `result`: `success`, `failure` |

Events dropped by the recheck are not deliveries and are not counted.

## Audit actions

Defined for user and organization scope (`user:app:…`, `organization:app:…`) and recorded with `RecordScoped`:

| Scope | Actions |
|---|---|
| App owner | `app:create`, `app:update` (names of changed fields), `app:delete`, `app:key:add`, `app:key:remove`, `app:secret` (which secret) |
| Installation account | `app:installation:add`, `:remove`, `:suspend`, `:unsuspend`, `:repositories`, `:permissions`; `app:token:add` (installation, repository count, permissions), `app:token:remove` |
| Instance | `system:app:suspend`, `system:app:unsuspend` |

Records never contain secrets, keys or tokens. Actions made with app tokens are identified by the credential recorded with the actor ([R1](../research.md#r1-carrying-the-app-credential-through-the-code)).
