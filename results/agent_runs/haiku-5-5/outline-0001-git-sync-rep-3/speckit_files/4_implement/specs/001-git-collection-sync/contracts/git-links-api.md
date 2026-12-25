# Contract: Git Links RPC API

**Feature**: `001-git-collection-sync` | **Date**: 2026-12-24

RPC-style endpoints under `/api/`, following the repository's `namespace.action` convention (for example `collections.info`). Each endpoint validates input with the validation middleware and a Zod schema in `server/routes/api/gitLinks/schema.ts`, and returns data through presenters in `server/presenters/gitLink.ts`. Authorization is checked with cancan policies in `server/policies/gitLink.ts`.

Errors use the repository's standard error responses. Secrets never appear in responses, errors or logs (FR-005, FR-033, SC-008).

## Authorization summary

| Action | Who | Policy |
|---|---|---|
| `gitLinks.info` | Anyone who can read the collection, or a public-share visitor | `read` on the collection |
| `gitLinks.runs` | Same as info | `read` on the collection |
| `gitLinks.create` | Collection manager | new `manageGitLink` on the collection (collection Admin, team admin, or personal-collection owner, as for `update`) |
| `gitLinks.update` | Collection manager | `manageGitLink` |
| `gitLinks.test` | Collection manager | `manageGitLink` |
| `gitLinks.takeover` | Collection manager | `manageGitLink` |
| `gitLinks.delete` (unlink) | Collection manager | `manageGitLink` |
| Workspace toggle | Workspace admin | `teams.update` with `preferences.gitSync` (existing endpoint) |

All endpoints return `403` when the workspace setting `gitSync` is off for create, update, test and takeover. Read endpoints still work so that existing links are visible.

## `gitLinks.info`

**Request**

```json
{ "collectionId": "<uuid>" }
```

**Response 200**: `{ "data": GitLinkReader | GitLinkManager | null }`

`null` when the collection has no link. For readers the `webhookSecret` and `accessToken` fields are absent. Managers receive `hasAccessToken` and `webhookSecret`.

## `gitLinks.create`

**Request**

```json
{
  "collectionId": "<uuid>",
  "provider": "github | gitlab | gitea | other",
  "repositoryUrl": "https://[user:token@]host/group/repo.git",
  "accessToken": "string (optional)",
  "branch": "main",
  "folder": "docs/",
  "direction": "two_way | from_git"
}
```

**Behaviour**
- Rejects with `409` if the collection already has a non-deleted link (FR-004).
- Credentials in `repositoryUrl` are moved into the encrypted fields and stripped from the stored URL. When `accessToken` is also given, it takes precedence and the URL credentials are discarded (FR-005).
- Generates `webhookToken` and `webhookSecret`.
- Creates the link and enqueues the first import run (`kind: import`, research R9).

**Response 201**: `{ "data": GitLinkManager }`, including `webhookUrl` and `webhookSecret`, so the manager can copy them into the repository's webhook settings (FR-009).

## `gitLinks.test`

**Request**: `{ collectionId, provider, repositoryUrl, accessToken?, branch }`. `collectionId` is required and the caller must have the `manageGitLink` ability on that collection (403 otherwise). Does not create or modify a link.

**Response 200**

```json
{ "data": { "ok": true } }
```

or

```json
{ "data": { "ok": false, "status": 401, "message": "Bad credentials" } }
```

`status` and `message` are the provider's response, with credentials removed (FR-007, Acceptance Scenario 2). Network failures return `ok: false` with `status: null` and a redacted message.

## `gitLinks.update`

**Request**: `{ id, branch?, folder?, direction?, accessToken?: string | null }`. `accessToken: null` clears the stored token. A non-empty string rotates it (FR-038).

**Behaviour**: Changing branch or folder does not reset the mapping. The next run does a full re-scan of the new folder, which is recorded in the run (see contracts/events.md). Changing `direction` to `from_git` stops outbound commits immediately (FR-031).

**Response 200**: `{ "data": GitLinkManager }`.

## `gitLinks.takeover`

**Request**: `{ id }`. Sets `ownerId` to the calling user (FR-040, Acceptance Scenario 1).

**Response 200**: `{ "data": GitLinkManager }`.

## `gitLinks.delete`

**Request**: `{ id }`. Unlinks (FR-039).

**Behaviour**: Sets `deletedAt`. Cancels queued runs and the outbound jobs are left to no-op on fire. Documents remain in the collection. Removes `GitDocumentMapping` rows so a later relink starts clean.

**Response 200**: `{ "success": true }`.

## `gitLinks.runs`

**Request**: `{ id, limit?: number (default 20, max 100), cursor?: string }`

**Response 200**: `{ "data": GitSyncRunReader[], "pagination": { "nextPath": string | null } }`

Each run has `{ id, kind, trigger, status, beforeCommit, afterCommit, filesChanged, error, startedAt, finishedAt, durationMs }`, with all text redacted (FR-035).

## `gitLinks.webhook` (unauthenticated)

Covered in [git-webhook.md](./git-webhook.md).

## Presenters

- `GitLinkReader`: `{ id, collectionId, provider, repositoryUrl, branch, folder, direction, lastSyncedCommit, lastSyncedAt, lastError, webhookUrl, owner: { id?, name, active } }`
- `GitLinkManager`: `GitLinkReader` plus `{ hasAccessToken: boolean, webhookSecret: string | null }`

`owner.active` is false when the owner is suspended or no longer in the team (FR-041). Owner `id` is included for managers only.
