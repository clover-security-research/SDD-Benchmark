# Git Sync API Contract

This contract describes Outline's action-style API for link management and the inbound provider webhook. Exact TypeScript types and Zod validation live beside the corresponding route implementations.

## Authentication and authorization

- Manager actions require an authenticated Outline user and collection-management permission for the target collection. Workspace-level Git sync settings require workspace administrator permission.
- Read-only link status and run history require the caller to have collection read access. Responses never contain repository access tokens, webhook secrets, raw authorization headers, or credential-bearing URLs.
- Webhook calls do not use Outline session authentication. They must validate the provider-specific signature/token against the encrypted per-link secret before accepting a run.
- All API action endpoints use the repository's standard `/api/<action>` request envelope, Zod validation, authentication middleware, and presenter response format.

## Manager API actions

### `gitLinks.test`

Tests access without saving a link. Requires collection manager permission and an enabled workspace Git sync preference.

Request body:

```json
{
  "collectionId": "<uuid>",
  "provider": "github",
  "repositoryUrl": "https://github.com/acme/handbook.git",
  "accessToken": "<optional token>",
  "branch": "main",
  "folder": "docs/"
}
```

Response data:

```json
{
  "success": true,
  "repository": "https://github.com/acme/handbook",
  "branch": "main",
  "folder": "docs/",
  "defaultBranch": "main"
}
```

On failure return a standard sanitized Outline error plus a provider status/category suitable for troubleshooting. The submitted token, URL userinfo, response authorization details, and secret response fields must be redacted. The action must not persist the supplied credentials or configuration.

### `gitLinks.create`

Creates the unique link for a collection and queues initial import. Request fields are the same as `gitLinks.test` plus `direction`, defaulting to `two_way`. Returns a reader-safe `link`, a `webhookUrl`, a one-time `webhookSecret` for providers that require setup, and the initial `runId`. Only the manager who creates the link receives the one-time secret; it is not included in subsequent info or run responses.

### `gitLinks.info`

Request: `{ "collectionId": "<uuid>" }`.

Returns provider, credential-free repository URL, branch, folder, direction, owner display name, status, last successful commit/time, manager-safe webhook URL, latest sanitized error, and recent run summaries. The endpoint is available to collection readers so the collection badge and sync panel can show status; it does not return secrets or token values.

### `gitLinks.runs`

Request: `{ "collectionId": "<uuid>", "offset": 0, "limit": 20 }`.

Returns a paginated list of runs ordered newest first. Run data includes direction, trigger, state, commit IDs, changed-file count, duration, sanitized diagnostic details, and timestamps. Bound `limit` using existing pagination conventions.

### `gitLinks.update`

Manager-only request fields: `collectionId`, and any of `branch`, `folder`, `direction`, `accessToken`. An omitted token leaves the stored token unchanged; an explicit empty/null token clears it. Validate new repository access before saving changed repository settings. A branch/folder change queues a full reconciliation; direction changes take effect before subsequent document/webhook jobs.

### `gitLinks.rotateWebhookSecret`

Manager-only request: `{ "collectionId": "<uuid>" }`.

Generates and stores a new secret, invalidates the old one immediately, and returns the new secret once. Existing webhook URL remains stable. Do not include the secret in activity or logs.

### `gitLinks.takeOver`

Manager-only request: `{ "collectionId": "<uuid>" }`.

Sets the caller as link owner/attribution owner. Repository configuration and credentials remain attached to the link and are not returned.

### `gitLinks.delete`

Manager-only request: `{ "collectionId": "<uuid>" }`.

Immediately marks the link unlinked, invalidates webhook authentication, cancels/skips outstanding jobs, and removes link state according to model retention rules. Outline documents, revisions, comments, references, and attachments remain unchanged.

## Webhook endpoint

`POST /webhooks/git/:gitLinkId`

The endpoint accepts a bounded JSON body, verifies authentication against the raw request bytes/headers, validates the provider payload, records an inbound run, and queues reconciliation. It does not fetch repository data or mutate documents inline.

Common normalized input after provider parsing:

```json
{
  "ref": "refs/heads/main",
  "before": "<prior-commit-sha>",
  "after": "<resulting-commit-sha>",
  "providerEventId": "<optional provider delivery id>"
}
```

Provider-specific verification:

| Provider | Required verification | Push fields |
|---|---|---|
| GitHub | Constant-time HMAC-SHA256 comparison of raw body with `X-Hub-Signature-256`; accept push events only. | `ref`, `before`, `after`; deduplicate with `X-GitHub-Delivery`. |
| GitLab | Constant-time comparison of `X-Gitlab-Token` with the link secret; accept push events only. | `ref`, `before`, `after`; use `X-Gitlab-Event-UUID` when present. |
| Gitea/Forgejo | Constant-time HMAC-SHA256 comparison of raw body with `X-Gitea-Signature`; accept push events only. | `ref`, `before`, `after`; deduplicate using a delivery identifier if supplied. |
| Compatible | Require `X-Outline-Webhook-Secret` and constant-time comparison; body supplies `ref`, `before`, and `after`. | Treat as a request to inspect the linked branch; use supplied revisions only when valid for that repository. |

The service must independently check that the link is active, workspace Git sync is enabled, and the notification targets the configured branch. For a generic notification without revisions, fetch the configured branch head during the queued task. For any provider, the worker reconciles the latest branch state under the per-link lock so delayed/duplicate events cannot roll back a newer result.

Responses:

- `202 Accepted`: signature valid and run queued (including valid notifications for an unrelated branch, which are recorded as skipped).
- `400 Bad Request`: malformed/oversized schema within the server's standard response format.
- `401 Unauthorized`: invalid or missing signature/secret; response must not identify the expected value.
- `404 Not Found`: unknown, unlinked, or unavailable link; do not reveal cross-workspace link existence.
- `413 Payload Too Large`: request body exceeds the configured bounded limit.
- `429 Too Many Requests`: rate limit exceeded.

Accepted response:

```json
{
  "data": {
    "runId": "<uuid>",
    "state": "queued"
  }
}
```

## OKF repository file contract

- Synchronized documents are Markdown files with YAML front matter. `title`, `resource`, and supported document metadata are parsed with a typed, bounded YAML parser; the Markdown body is converted through Outline's document converter.
- `resource` is the canonical Outline document URL and is the only stable identity match. A missing, malformed, duplicate, external, or out-of-scope resource is handled as a new file; it must not update another document.
- Repository-relative folders determine nesting. A directory `index.md` is the parent document for that directory.
- Outbound files contain a canonical `resource` URL. A conflict copy is a sibling Markdown file with `_outline_conflict: true` metadata and does not reuse the primary document's `resource` identity.
- Images resolved from relative paths use the document's commit revision. External absolute image URLs are downloaded with bounded reads and converted to Outline attachment references.

## Security and error requirements

- Store provider tokens and webhook secrets only in encrypted model columns. When a credential is included in the repository URL, extract it before normalization and storage.
- Do not log raw webhook bodies, headers, remote error bodies, credential-bearing URLs, or tokens. Persist only bounded, sanitized request/response details.
- Outbound URL resolution and redirects must enforce the deployment host allowlist and block unsafe local/metadata targets. Never forward a token to a different hostname.
- Apply provider rate limiting, request size limits, repository file/aggregate size limits, and attachment download limits while consuming the response.
- A failed connection test or incomplete provider response must not create a link or partially apply documents.

