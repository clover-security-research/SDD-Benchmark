# Contract: Git link API

All routes are `POST /api/{name}` with a JSON body, validated with Zod schemas in `plugins/gitsync/server/api/schema.ts`, and answer `{ data, policies? }` like the rest of Outline's API. Errors use the classes in `server/errors.ts`.

"Manage" is `can(user, "update", collection)`. "Read" is `can(user, "read", collection)`. Every route loads the collection and checks the ability itself; the client hiding a control is never the only check (FR-002).

Routes marked **APP** accept only `AuthenticationType.APP`.

When Git sync is switched off for the installation or the workspace, every mutating route answers `400` with a message saying so, and `gitLinks.info` answers `data: null`.

## Response shapes

```ts
interface GitLinkPublic {
  collectionId: string;
  provider: "github" | "gitlab" | "gitea" | "other";
  repositoryUrl: string;          // never contains credentials
  branch: string;
  lastSyncedCommit: string | null;
  lastSyncedAt: string | null;
  openInGitUrl: string;
  state: "active" | "paused" | "failing" | "disabled";
}

interface GitLinkReader extends GitLinkPublic {
  id: string;
  folder: string;
  direction: "two_way" | "from_git";
  owner: { id: string; name: string; avatarUrl: string | null } | null;
  pausedReason: "owner_suspended" | "owner_removed" | "owner_lost_manage" | null;
  lastErrorSummary: string | null;
  conflicts: { documentId: string; conflictPath: string }[];
}

interface GitLinkManager extends GitLinkReader {
  webhookUrl: string;
  lastErrorDetail: {
    method: string;
    url: string;
    status: number | null;
    excerpt: string | null;
  } | null;
}

interface GitSyncRun {
  id: string;
  direction: "inbound" | "outbound";
  trigger: string;
  status: "pending" | "running" | "succeeded" | "succeeded_with_warnings" | "failed" | "skipped";
  commit: string | null;
  filesTotal: number;
  filesProcessed: number;
  filesChanged: number;
  warningCount: number;
  warnings: { path: string; code: string; message: string }[];
  errorSummary: string | null;
  startedAt: string | null;
  finishedAt: string | null;
  createdAt: string;
}
```

No shape has a field for the access token. `disabled` is reported when the workspace or installation switch is off.

## `gitLinks.info`

Authentication optional.

| Field | Notes |
|---|---|
| `collectionId` | UUID or slug. Requires a signed-in user with Read. |
| `shareId` | A published share of the collection itself. No sign-in needed. |

Exactly one of the two. Answers `GitLinkPublic` for a share, `GitLinkReader` for a reader, `GitLinkManager` for a manager, or `data: null` when the collection has no link. A share that is not for a collection, is revoked, or does not exist answers `404`. Rate limited.

## `gitLinks.create` — APP, Manage

| Field | Required | Notes |
|---|---|---|
| `collectionId` | yes | Not a personal collection; no existing link. |
| `provider` | yes | |
| `repositoryUrl` | yes | HTTPS. Embedded credentials are removed in the schema transform and used as `username` and `accessToken` when those were not sent. |
| `accessToken` | yes, unless embedded in the URL | |
| `username` | no | |
| `branch` | yes | |
| `folder` | no | Default `docs`. |
| `direction` | no | Default `two_way`. |

Answers `{ data: GitLinkManager & { webhookSecret: string } }`. This and `gitLinks.rotateWebhookSecret` and `gitLinks.webhookSecret` are the only responses that contain the secret. Creates the link with the caller as owner, generates the webhook secret, records `gitLinks.create`, and after the transaction commits queues the first run.

Validation errors never echo the submitted URL or token. Rate limit: `TenPerHour` per user.

## `gitLinks.test` — APP, Manage

Same fields as `gitLinks.create`, or `id` of an existing link with any fields to override. When `id` is given and `repositoryUrl` is unchanged, the stored token is used if none is sent. Saves nothing.

```ts
{ data: {
    ok: boolean;
    code?: string;                // SyncError code
    message?: string;             // plain language
    status?: number | null;
    excerpt?: string | null;      // ≤ 500 characters, plain text, secrets replaced
} }
```

An address that the installation does not permit answers `ok: false`, `code: "address_not_permitted"`, a message telling the manager to ask the operator to allow the address, and no `status` or `excerpt`. Rate limit: `TenPerMinute` per user.

## `gitLinks.update` — APP, Manage

`id`, and any of `provider`, `repositoryUrl`, `accessToken`, `username`, `branch`, `folder`, `direction`.

- If `repositoryUrl` changes to a different origin or repository path, `accessToken` is required; otherwise `400` (FR-012).
- Changing `provider`, `repositoryUrl`, `branch` or `folder` clears the last synced commit and queues a catch-up run.
- Changing `direction` updates `collections.gitSyncDirection` in the same transaction.

Answers `GitLinkManager`. Records `gitLinks.update` without secret values.

## `gitLinks.takeover` — APP, Manage

`id`, and one of `confirmAccessToken: true` or `accessToken`. The caller becomes owner; `state` becomes `active`; a catch-up run from the branch head is queued. Answers `GitLinkManager`. Records `gitLinks.takeover` and, when the link was paused, `gitLinks.resume`.

## `gitLinks.webhookSecret` — APP, Manage

`id`. Answers `{ data: { webhookSecret } }`. Rate limited.

## `gitLinks.rotateWebhookSecret` — APP, Manage

`id`. Replaces the secret immediately; the previous one stops working. Answers `{ data: { webhookSecret } }`. Records `gitLinks.update`.

## `gitLinks.delete` — APP, Manage

`id`. Deletes the link, its credentials, runs and manifest, and clears `collections.gitSyncDirection`. Documents are untouched. Answers `{ success: true }`. Records `gitLinks.delete`.

## `gitSyncRuns.list` — Read

`collectionId`, with the usual pagination. Most recent first, at most 50 exist. Answers `GitSyncRun[]`. Not available through a share.

## Changes to existing responses

| Response | Change |
|---|---|
| Revision presenter | `sourceMetadata.git: { commit, authorName }` when the revision came from Git. |
| Event presenter | `data.git: { commit, authorName, userId }` on document events from Git. |
| Team presenter and `teams.update` | `preferences.gitSync`. |
| Document `update` policy | `false` for documents in a collection linked *From Git only*. |

## Realtime

When a link or a run changes, the collection's channel receives `gitLinks.update` with `{ collectionId }` only. Clients fetch `gitLinks.info` again, so each viewer receives only what they are entitled to.
