# Contract: RPC API

Follows the repository's RPC style: `POST /api/<resource>.<action>`, JSON body, validated by `schema.ts`, presented by `server/presenters`, authorized by `server/policies`. Auth type `APP` and `API` unless stated. A disabled team preference returns `403` for every endpoint except `gitLinks.info` and `gitLinks.runs`.

## Presentations

- **Badge** (everyone who can read the collection, including public shares via the share-scoped collection payload): `{ id, provider, repositoryUrl, branch, folder, direction, status, lastSyncedCommit, lastSyncedAt, openInGitUrl }`.
- **Reader** (signed-in readers): badge + `statusText`, `lastRunFailed`.
- **Manager**: reader + `owner`, `webhookUrl`, `pausedReason`, `lastError` (redacted request/response), `placeholderEmail`, `repositoryVisibility`.
- The token and webhook secret are never returned except `webhookSecret` once, in the `create` and `rotateSecret` responses to a manager.

## Endpoints

| Endpoint | Who | Body | Result |
|---|---|---|---|
| `gitLinks.info` | reader | `collectionId` | Badge or Reader or Manager view by policy. 404 if none. |
| `gitLinks.create` | Manage | `collectionId, provider, repositoryUrl, token?, branch, folder?, direction, placeholderEmail?, acknowledged?` | Manager view + one-time `webhookSecret`. Moves embedded URL credentials to the token. Refuses non-HTTPS, unapproved private hosts, bad folder. Requires `acknowledged: true` for `two_way`. Queues first import. |
| `gitLinks.update` | Manage | `id, branch?, folder?, direction?, placeholderEmail?, acknowledged?` | Manager view. Never deletes documents. Queues reconcile. |
| `gitLinks.rotateToken` | Manage | `id, token` | `204`-style success, token never echoed. |
| `gitLinks.rotateSecret` | Manage | `id` | One-time new `webhookSecret`. |
| `gitLinks.test` | Manage | Either `{ id }` or unsaved `{ provider, repositoryUrl, token?, branch, folder }` | `{ ok, status, message, excerpt?, visibility }`. Rate limited. `excerpt` bounded and redacted. |
| `gitLinks.takeover` | Manage | `id, token?` | Manager view. Keeps the token when omitted. Resumes and reconciles. |
| `gitLinks.sync` | Manage | `id` | `{ runId }`, queues a run. |
| `gitLinks.runs` | reader | `id` + pagination | Runs. `error` only populated for managers. |
| `gitLinks.delete` | Manage | `id` | Stops syncing, discards queued jobs, deletes the row and credentials. Documents stay. |
| `gitHosts.list` / `gitHosts.create` / `gitHosts.delete` | admin | `host, port?, addresses?` | `create` resolves the host when `addresses` is omitted and returns them. |
| `team.update` | admin | `preferences.gitSync` | Existing endpoint. Turn on queues a reconcile of every link. |

## Errors

Use `server/errors.ts` classes: `ValidationError` (non-HTTPS, bad folder, missing acknowledgement), `AuthorizationError`, `NotFoundError`, `RateLimitExceededError`, and a `InvalidRequestError` with the message "An administrator must approve this host" for unapproved private addresses.

## Events

`gitLinks.create`, `gitLinks.update`, `gitLinks.delete`, `gitLinks.takeover`, `gitLinks.sync` carry link id, collection id, actor, and for sync: commit, files changed, duration, outcome. No secrets.
