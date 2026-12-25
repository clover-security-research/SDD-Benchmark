# Contract: RPC API

`POST /api/<method>`, JSON, existing error format. All methods need a signed-in user unless noted. Request schemas reject unknown values with 400. "Manager" means `manageGitLink` on the collection.

A person who cannot read the collection gets the same response as for a collection that does not exist.

## `gitLinks.*`

| Method | Who | Input | Result |
|---|---|---|---|
| `gitLinks.info` | Reader | `collectionId` | Link, or `data: null` |
| `gitLinks.preview` | Manager | `collectionId` | `publishedDocumentCount`, for the disclosure |
| `gitLinks.test` | Manager | `collectionId`, `provider`, `repositoryUrl`, `branch`, `folder`, `direction`, `accessToken?` | Test result. Saves nothing |
| `gitLinks.create` | `createGitLink` | As `test`, plus `acknowledged: true` | Link. Starts the import |
| `gitLinks.update` | Manager | `id`, any of the settings, `accessToken?` | Link |
| `gitLinks.takeover` | Manager | `id`, `accessToken`, `rotateSecret?` | Link |
| `gitLinks.delete` | Manager | `id` | `success` |
| `gitLinks.sync` | Manager | `id` | `success`. Requests a sync now |
| `gitLinks.webhookInfo` | Manager | `id` | `url`, `secret` |
| `gitLinks.rotateSecret` | Manager | `id` | `url`, `secret`. The old secret stops working at once |
| `gitLinks.runs` | Reader | `id`, pagination | Recent runs |
| `gitLinks.conflicts` | Reader | `id`, pagination | Conflicts in documents the caller can read |
| `gitLinks.dismissConflict` | Anyone who can update the document, or a manager | `documentId` | `success` |
| `gitLinks.webhooks` | Git server | See [webhook.md](./webhook.md) | |

### Rules

- **Credentials in the URL** are removed before validation, storage and logging. If `accessToken` is empty, the URL's password is used, or its user name when there is no password. An explicit `accessToken` wins. The field is not called `token`, because the authentication middleware uses a body field with that name as the credential of the caller. Validation errors never repeat the input URL.
- **Stored token**: `test` and `update` may leave out `accessToken` only if `provider` and the normalized `repositoryUrl` equal the saved link's. Otherwise 400, before any request is sent.
- **`acknowledged`** must be `true`: the client has shown the disclosures in FR-010.
- **`update`** of repository, branch, folder or direction starts a full comparison. If the caller is not the owner, the owner is notified.
- **`takeover`** replaces the token and owner in one transaction. It works on any link, not only paused ones.
- **`create`** returns 409 if the collection has a link, and 403 if the feature is off.
- **Rate limits**: `test`, `create`, `update`, `takeover` 10 per minute; `sync` 5 per minute.

### Test result

```json
{
  "data": {
    "ok": false,
    "checks": [
      { "name": "repository", "status": "passed" },
      { "name": "branch", "status": "failed", "error": { "code": "branch_not_found", "status": 404, "excerpt": "…" } },
      { "name": "folder", "status": "skipped" },
      { "name": "write", "status": "skipped" }
    ],
    "warnings": []
  }
}
```

A failed check is a 200 response with `ok: false`. `write` is `unknown` if the provider does not report it. A private server without approval fails `repository` with `approval_required`, and no connection is opened.

### Link presentation

| Field | Public share | Reader | Manager |
|---|---|---|---|
| `provider`, `branch`, `lastSyncedCommit`, `lastSyncedAt` | ✓ | ✓ | ✓ |
| `repositoryUrl`, `openUrl` | Unless private or unknown network | ✓ | ✓ |
| `id`, `collectionId`, `folder`, `direction`, `status`, `pausedReason`, `failingSince`, `owner` | – | ✓ | ✓ |
| Run counts and times | – | ✓ | ✓ |
| `lastError`, run errors, skipped paths | – | – | ✓ |
| Webhook URL and secret | – | – | Only from `webhookInfo` and `rotateSecret` |
| Token | – | – | Never. Only `hasToken` |

Public visitors get this as `gitLink` in the existing `shares.info` response, when the share is of a collection. `gitLinks.*` methods are not available to them.

## `gitServers.*`

Workspace admins only, through the `manageGitSync` ability of the workspace (an admin while the beta is on), on self-hosted installations. On cloud the methods return 403. Changes need an interactive session, not an API key.

| Method | Input | Result |
|---|---|---|
| `gitServers.list` | | Approved servers, and how many links use each |
| `gitServers.create` | `host`, `port?` | Resolves and stores addresses. Calling it again refreshes them |
| `gitServers.delete` | `id` | Affected links stop at once |

`create` returns 400 naming the reason if an address cannot be approved, or if the server is already public.

## Changes to existing responses

- `documents.*`: `gitAttribution: { authorName, commit, userId }` and `gitReadOnly`, not on public shares.
- `documents.info` for signed-in readers of a synced document: `git: { url, conflict: { path, url, at } | null }`.
- `revisions.*`: `sourceMetadata.git` with commit and author name.
- `teams.update`: preference `gitSync`.

## Events

`gitLinks.create`, `.update`, `.takeover`, `.pause`, `.delete`, `.sync`, and `gitServers.create`, `.update`, `.delete`. They are added to `server/types.ts` and to the exhaustive switch in `DeliverWebhookTask`, where they are not delivered to subscribers in this version. None contains a token, secret or error excerpt.

Websocket message `gitLinks.update` with `{ id, collectionId }` goes to the collection's channel. Clients fetch the link again, so the message needs no per-role content.

## Notifications

| Event | Recipients |
|---|---|
| `gitLinks.pause` | Members with manage permission on the collection, directly or by group. If none, workspace admins |
| `gitLinks.update` | The owner, when somebody else changed the branch, folder, direction or repository |

In-app and email, on by default, with the usual notification settings.
