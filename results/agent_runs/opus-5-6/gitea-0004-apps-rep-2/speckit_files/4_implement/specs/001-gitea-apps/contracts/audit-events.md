# Contract: Audit events

Names in FR-055 use dots; the audit registry (`models/audit/action.go`) uses colons. Recorded in the service functions, so web, API and cron produce the same entries.

| FR-055 | Identifier | Scope | Extra data |
|---|---|---|---|
| `app.create` | `app:create` | App owner | app, visibility |
| `app.update` | `app:update` | App owner | app, names of changed fields |
| `app.delete` | `app:delete` | App owner | app |
| `app.key.create` | `app:key:create` | App owner | app, fingerprint |
| `app.key.delete` | `app:key:delete` | App owner | app, fingerprint |
| `app_installation.create` | `app:installation:create` | Account | app, selection, permissions |
| `app_installation.delete` | `app:installation:delete` | Account | app |
| `app_installation.suspend` | `app:installation:suspend` | Account | app |
| `app_installation.unsuspend` | `app:installation:unsuspend` | Account | app |
| `app_installation.repositories.update` | `app:installation:repositories:update` | Account | app, selection, numbers added and removed |
| `app_installation.permissions.approve` | `app:installation:permissions:approve` | Account | app, changes |
| `app_installation.token.create` | `app:installation:token:create` | Account | app, installation, repository count or "all", permissions |
| `app.suspend` | `app:suspend` | System | app, owner |
| `app.unsuspend` | `app:unsuspend` | System | app, owner |

The actor is the signed-in user; for token creation it is the app's bot. Actions by an app token elsewhere record the credential as installation and token ID, or as app and grant ID for a user token.

Regenerating the client secret and changing the webhook secret are recorded as `app:update` with the field name. **No** entry, log line or error message contains a private key, client secret, webhook secret, token, assertion, code or manifest content, or the hash of a token or code.
