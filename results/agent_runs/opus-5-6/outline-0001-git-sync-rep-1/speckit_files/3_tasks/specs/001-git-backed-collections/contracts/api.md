# API Contract: `gitSync.*`

`POST` RPC endpoints under `/api/`, with JSON bodies and the usual `{ data, policies }` envelope. `collectionId` and `documentId` accept a slug; the loaded model's `id` is used from then on.

## Abilities

| Ability | On | Condition |
|---|---|---|
| `readGitSync` | Collection | Flag and preference on, not personal, `read` |
| `manageGitSync` | Collection | Flag and preference on, not personal, `update` |
| `manageGitSync` | Team | Flag on and workspace admin; shows the Settings → Features switch |

Every endpoint below checks its ability on each request. When the feature is off for the workspace, all of them are refused.

## Endpoints

| Endpoint | Ability | Body | Result |
|---|---|---|---|
| `gitSync.info` | `readGitSync` | `collectionId` or `documentId` | Link for the caller's audience; with `documentId`, also `file` |
| `gitSync.runs` | `readGitSync` | `collectionId`, pagination | Runs for the caller's audience |
| `gitSync.create` | `manageGitSync` † | `collectionId, provider, repositoryUrl, accessToken?, branch, folder?, direction?, showOnShare?` | Link; starts a full import |
| `gitSync.update` | `manageGitSync` † | `collectionId`, any field above | Link; a location change starts a full import |
| `gitSync.test` | `manageGitSync` † | As `create`; with an existing link, `accessToken` may be omitted if provider and URL are unchanged | `ConnectionResult` |
| `gitSync.takeover` | `manageGitSync` † | `collectionId, accessToken` | Link with the caller as owner |
| `gitSync.sync` | `manageGitSync` | `collectionId` | Schedules a run |
| `gitSync.webhook_secret` | `manageGitSync` † | `collectionId, rotate?` | `{ secret }` |
| `gitSync.dismiss_conflict` | `update` on the document | `documentId` | `file` |
| `gitSync.delete` | `manageGitSync` | `collectionId` | `{ success: true }` |
| `gitSync.webhook` | Webhook secret | See [webhook.md](./webhook.md) | |

† `AuthenticationType.APP` only: these accept or return a credential. They also use `rateLimiter`; `test` allows 10 per minute.

Rules:

- `two_way` in `create`, `update`, `test` and `takeover` also requires `export` on the collection.
- The caller must be able to create and update documents in the collection. A workspace admin who manages a private collection without being a member is asked to add themselves first.
- Credentials in `repositoryUrl` are removed by the schema. The password part becomes `accessToken`, or the user name if there is no password. An explicit `accessToken` wins.
- Changing `provider` or `repositoryUrl` without a token is a validation error.
- `create` and `takeover` make the same check as `test` before saving. A second `create` for a collection returns a validation error, enforced by the unique index.
- `delete` removes the link row and with it credentials, files and runs, and clears `gitReadOnly`, in one transaction.

## Link by audience

| Field | Share visitor | Reader | Manager |
|---|---|---|---|
| `repositoryUrl`, `branch`, `lastSyncedCommit`, `lastSyncedAt`, `openUrl` | ✓ | ✓ | ✓ |
| `provider`, `folder`, `direction`, `state`, `pauseReason`, `owner`, `webhookUrl` | | ✓ | ✓ |
| `lastError: { kind, at }` | | ✓ | ✓ |
| `lastError.detail`, `showOnShare`, `hasToken` | | | ✓ |

Three separate presenters build these from an allow list. The access token and webhook secret are in none of them.

Visitors receive the first row as `data.gitSync` in `shares.info`, for collection shares only, and only if `showOnShare` is on and the feature is enabled.

`file`: `{ path, openUrl, readOnly, conflict: { path, openUrl, at } | null }`.

## ConnectionResult

```json
{ "ok": false, "status": 404, "kind": "not_found", "canWrite": null, "message": "Project Not Found" }
```

`message` is present only for a recognized provider error: JSON of the expected shape, shortened to 300 characters, plain text, with the token redacted.

| `kind` | Meaning |
|---|---|
| `credentials` | 401, or 403 without a rate limit |
| `not_found` | Provider answered 404. The text explains that the token may lack access |
| `branch_not_found` | Repository readable, branch missing |
| `unreachable` | DNS, connection, TLS or time limit; `status` is null |
| `address_not_allowed` | Private address, request not made |
| `not_git_provider` | HTML, unexpected JSON, or a redirect to another host |
| `rate_limited` | Provider limit |
| `write_refused` | Token cannot push, or branch protection |

Runs also use `folder_not_found`, `incomplete_listing`, `limit_exceeded`, `permission`, `unsupported_repository` and `internal`.

## Events

| Name | When | `data` |
|---|---|---|
| `gitSync.created`, `gitSync.updated`, `gitSync.deleted` | Configuration changes | Provider, URL without credentials, branch, folder, direction |
| `gitSync.owner_changed` | Takeover | Previous and new owner id |
| `gitSync.paused` | Pause | Reason |
| `gitSync.run` | A stored run finishes | Link, commit, files changed, duration, outcome |

All are in `EventHelper.AUDIT_EVENTS` and none in `ACTIVITY_EVENTS`. Outgoing webhook subscriptions ignore them. Over WebSockets, `gitSync.update` is sent to the collection's room with only its id, and clients refetch, so nobody receives another audience's fields.
