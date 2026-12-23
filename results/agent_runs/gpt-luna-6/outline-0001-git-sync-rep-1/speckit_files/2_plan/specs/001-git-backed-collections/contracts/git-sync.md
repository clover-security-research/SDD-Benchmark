# Git Sync Interface Contract

This contract describes the proposed internal Outline RPC operations, provider webhook receiver, and client-safe status fields. RPC handlers follow Outline's existing `/api/<operation>` request/response envelope and Koa schema validation conventions. Exact route file naming is an implementation detail.

## Authenticated collection operations

All requests require a user session or supported API authentication. Collection authorization is checked by CanCan policy before protected reads or writes. `collectionId` is the canonical collection UUID.

### `POST /api/gitLinks.test`

Test a repository connection without persisting credentials or creating a link.

Request body:

```json
{
  "provider": "github",
  "repositoryUrl": "https://github.com/example/docs.git",
  "branch": "main",
  "folder": "docs",
  "accessToken": "optional-token"
}
```

Response `data`:

```json
{
  "success": true,
  "repository": "https://github.com/example/docs.git",
  "branch": "main",
  "headCommit": "<commit-sha>"
}
```

Failure returns a normal Outline error envelope with a safe status and bounded response excerpt. Credentials and URL user-info/query secrets are removed before response formatting and logging. The test validates repository reachability, branch, folder, auth, and read access; for Two-way mode, save-time validation also checks push permission where the server can do so safely.

### `POST /api/gitLinks.create`

Create the collection's link and enqueue its initial import after commit.

Request body:

```json
{
  "collectionId": "<collection-uuid>",
  "provider": "github",
  "repositoryUrl": "https://github.com/example/docs.git",
  "branch": "main",
  "folder": "docs",
  "direction": "twoWay",
  "accessToken": "optional-token",
  "webhookSecret": "optional-secret"
}
```

Response `data` contains the safe link projection described below and `webhookUrl` once, when generated. It never contains the raw access token or webhook secret. `folder` defaults to `docs`; `direction` defaults to `twoWay`. A successful create starts a full import from the selected branch's current head.

### `POST /api/gitLinks.info`

Request body: `{ "collectionId": "<collection-uuid>" }`.

Returns safe link metadata, current status, and bounded recent run summaries. A reader may read status for a collection they can read. The response includes the raw unique webhook URL only for a collection manager; the UI can also reveal/copy it on demand.

### `POST /api/gitLinks.update`

Request body contains `collectionId` plus one or more of `provider`, `repositoryUrl`, `branch`, `folder`, `direction`, `accessToken`, and `webhookSecret`. Only collection managers may change it. Validate the new connection before replacing persisted settings. Credential fields are write-only and omitted from response. If branch/folder/direction/token changes, schedule a full reconciliation after commit without overlapping an earlier run.

### `POST /api/gitLinks.takeover`

Request body: `{ "collectionId": "<collection-uuid>" }`.

Any user with collection management permission may set themselves as link owner, regardless of whether the prior owner is suspended or has left. Repository credentials and queued state remain attached to the link.

### `POST /api/gitLinks.retry`

Request body: `{ "collectionId": "<collection-uuid>", "runId": "<run-uuid>" }`.

Retry only a failed run. Preserve its sequence and idempotency identity; subsequent work for the link stays behind it. Reject retries for active, successful, ignored, or conflict runs unless a separate reconciliation is requested.

### `POST /api/gitLinks.delete`

Request body: `{ "collectionId": "<collection-uuid>" }`.

Soft-unlink the repository, revoke the webhook token, and prevent queued/new work from applying. Keep documents, revisions, and historical run records. Inspection and deletion are available when workspace Git sync is disabled.

## Safe link and run projections

Link projection:

```json
{
  "id": "<link-uuid>",
  "provider": "github",
  "repositoryUrl": "https://github.com/example/docs.git",
  "branch": "main",
  "folder": "docs",
  "direction": "twoWay",
  "ownerId": "<user-uuid>",
  "hasAccessToken": true,
  "lastSuccessfulCommit": "<commit-sha>",
  "lastSyncedAt": "<iso-8601>",
  "lastError": null,
  "webhookUrl": "<manager-only-url>"
}
```

Run projection includes `id`, `sequence`, `direction`, `trigger`, `state`, `beforeCommit`, `afterCommit`, a bounded list of changed paths/change kinds, `operation`, `createdAt`, `startedAt`, `completedAt`, and sanitized error status/detail. It excludes request headers, raw payloads, repository contents, access tokens, and webhook secrets. For unmatched commit authors, expose a Git author name/email separately from the Outline actor and redact email according to existing workspace privacy rules.

## Push webhook receiver

### `POST /webhooks/git/{webhookToken}`

Unauthenticated provider endpoint mounted before the application catch-all with its own raw-body parser. `webhookToken` is a random, high-entropy per-link path token, stored only as a hash and compared in constant time. It is a bearer secret and must be redacted from request tracing, access logs, and visible diagnostics. Enforce a small bounded request-body size. Verify the request before parsing JSON, then validate provider event, payload shape, repository identity when present, configured branch, commit range, and active link state. A duplicate delivery returns success without adding another run. Valid requests enqueue a durable run and return `202 Accepted`; requests for an unrelated branch or irrelevant event return `204 No Content`.

Provider-specific verification:

| Provider | Event selection | Authentication |
|---|---|---|
| GitHub | Require `X-GitHub-Event: push`; select ref and before/after commit from payload. | HMAC-SHA256 of raw body; verify `X-Hub-Signature-256` with the configured secret using a constant-time comparison. |
| GitLab | Require `X-Gitlab-Event: Push Hook`; select `ref`, `before`, and `after`. | Verify `webhook-signature` HMAC and timestamp when signing-token headers are configured; support configured `X-Gitlab-Token` for compatible older installations. |
| Gitea | Require `X-Gitea-Event: push` or documented GitHub-compatible push header; select `ref`, `before`, and `after`. | Verify HMAC-SHA256 raw body using `X-Gitea-Signature` or `X-Hub-Signature-256`. |
| Other | Provider event header may be absent. Require valid JSON containing selected branch ref and usable before/after commits when supplied. | Validate the per-link URL token; if a webhook secret is configured, require the configured generic signature scheme. |

Do not trust repository URL or branch values in payloads to change link settings. Use payload commits only as requested commit identifiers, verify reachability from the configured remote, and ignore notifications for a different branch. When a generic event supplies before/after commits, apply their diff. For branch creation with no prior commit, import the reachable selected-branch tree. Reject malformed or invalid-auth requests before enqueueing and record only a redacted safe diagnostic when a link can be identified.

## Client-visible collection status

The collection presenter may expose this status projection to collection readers, including anonymous public-share readers:

```json
{
  "gitSync": {
    "repositoryUrl": "https://github.com/example/docs",
    "branch": "main",
    "lastSuccessfulCommit": "<commit-sha>",
    "lastSyncedAt": "<iso-8601>",
    "openInGitUrl": "https://github.com/example/docs/tree/main/docs"
  }
}
```

Only the canonical credential-free repository URL, branch, successful commit/time, and a validated Open in Git URL are public. Recent runs, webhook URL, owner, token-configured status, and diagnostics are available in the sync panel under collection policy; secrets and raw provider response data are never public. Existing collection and document permission behavior remains authoritative for content access.

## Document behavior contract

- `From Git only` rejects Outline create/update/move/delete operations that would change synchronized documents and does not schedule outbound writes.
- `Two-way` schedules outbound changes, debounced per document for up to the specified 60-second quiet window.
- Inbound resource matches update/move the existing document and mapping. New files without valid resource references create documents. Ambiguous resource IDs fail safely.
- Inbound delete archives a mapped document only when its current revision matches the last synchronized base. Otherwise record a conflict and preserve the local edits.
- Remote content edits concurrent with an outbound write preserve the Git version and create an adjacent `<name>.outline-conflict.md` file carrying the Outline version, then set the document conflict notice.
- Relative images resolve from the exact target commit; absolute external images are downloaded through bounded/safe URL handling and stored as Outline attachments. Non-Markdown files other than referenced images are ignored.
