# Contract: RPC API (`/api/gitLinks.*`)

All POST, JSON, `authenticate()` + `validate()` middleware, `AuthenticationType.APP` for credential-changing routes. Policy `gitLink`: manage actions require `update` on the collection plus *Manage*; no response ever includes `accessToken` or the webhook secret except where stated.

| Endpoint | Who | Request | Response |
|---|---|---|---|
| `gitLinks.info` | anyone who can read the collection | `{collectionId}` | public summary `{provider, repositoryUrl (no creds), branch, lastSyncedSha, lastSyncedAt, status: ok\|paused\|failed}`; managers additionally get `folder, direction, owner, webhookUrl, lastError (redacted), runs` |
| `gitLinks.create` | manager | `{collectionId, provider, repositoryUrl, accessToken?, branch, folder?, direction?}` | link; webhook secret returned **once** here for managers and via `gitLinks.webhookInfo` afterwards |
| `gitLinks.update` | manager | `{id, branch?, folder?, direction?}` | link; branch/folder change queues resync, never deletes docs |
| `gitLinks.rotate` | manager | `{id, accessToken?, rotateWebhookSecret?}` | link (+ new webhook secret once) |
| `gitLinks.webhookInfo` | manager | `{id}` | `{webhookUrl, webhookSecret}`; rate limited |
| `gitLinks.test` | manager | same fields as create (or `{id}`) | `{ok, statusCode, excerpt}`; excerpt sanitised, size-limited, omitted for unapproved hosts |
| `gitLinks.takeover` | manager | `{id, accessToken?, reuseToken?}` (one required) | link; emits `gitSync.updated` |
| `gitLinks.delete` | manager | `{id}` | `{success}`; stops syncing immediately, documents kept |
| `gitLinks.runs` | manager | `{id, pagination}` | runs with redacted errors |
| `gitSync.approveHost` / `gitSync.revokeHost` | workspace admin | `{host}` | updated approved list |

Errors: `ValidationError`, `AuthorizationError`, `NotFoundError`; credentials embedded in submitted URLs are stripped before any logging or error text. The feature is hidden (404-equivalent) when the beta flag is off; when the workspace toggle is off, create is refused and reads show `paused`.

Collection and share presenters add the public `gitSync` summary object (no managers-only fields).
