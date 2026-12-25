# Data Model: Git-Backed Collections

All tables use UUID primary keys and `createdAt`/`updatedAt`, following existing models. Secrets use the `@Encrypted` decorator.

## GitLink (`git_links`)

One per collection (unique index on `collectionId`).

| Field | Type | Notes |
|---|---|---|
| id | uuid | Also the webhook path id. |
| teamId | uuid FK teams | Indexed. |
| collectionId | uuid FK collections | Unique, `ON DELETE CASCADE` (FR-040). |
| ownerId | uuid FK users | The identity used for apply and for the stored credential. |
| provider | enum `github, gitlab, gitea, other` | Selects webhook verification (never taken from headers). |
| repositoryUrl | string | HTTPS only, credential-free, validated on write. |
| branch | string | |
| folder | string | Normalized, relative, no `..`, no leading slash, default `docs/`. |
| direction | enum `two_way, inbound` | |
| status | enum `active, paused, error` | |
| pausedReason | string, null | e.g. `owner_ineligible`, `sync_disabled`. |
| token | text, encrypted, null | Never serialized. |
| webhookSecret | text, encrypted | Generated for every provider. |
| placeholderEmail | boolean | Commit with a placeholder instead of the editor's email. |
| acknowledgedPublicationAt / acknowledgedById | timestamp, uuid | Disclosure acknowledgement for two-way (FR-009). |
| repositoryVisibility | enum `public, private, unknown` | Captured on test or save, drives the warning. |
| lastSyncedCommit | string, null | Updated only after a successful run (FR-018). |
| lastSyncedAt | timestamp, null | |
| lastError | json, null | Redacted detail (see GitSyncRun.error). |

Validation: unique collection, HTTPS URL, folder normalization, branch not empty, owner must be able to update the collection at write time. State transitions:

```text
active -> paused   (owner ineligible, team switch off)
paused -> active   (take over, or team switch on and owner eligible)
active -> error    (run failed after retries)
error  -> active   (next successful run)
any    -> deleted  (unlink, or collection deleted; credentials destroyed with the row)
```

## GitLinkFile (`git_link_files`)

The ledger that makes reconcile, conflict detection and loop prevention possible.

| Field | Type | Notes |
|---|---|---|
| id | uuid | |
| gitLinkId | uuid FK | Cascade, indexed. |
| path | string | Repo-relative path. Unique with gitLinkId. |
| documentId | uuid FK documents, null | Null for skipped or conflict files. |
| blobSha | string | Last synced blob id on the Git side. |
| contentHash | string | Hash of the Markdown last written or read, used to detect Outline-side changes. |
| kind | enum `document, index, conflict, skipped` | Conflict copies are tracked, never imported. |

Unique: (gitLinkId, documentId) when documentId is set, so a document maps to exactly one file.

## GitSyncRun (`git_sync_runs`)

| Field | Type | Notes |
|---|---|---|
| id | uuid | |
| gitLinkId | uuid FK | Cascade, indexed with `createdAt`. |
| direction | enum `inbound, outbound` | |
| trigger | enum `link, webhook, manual, cron, takeover, enable, outbound` | |
| commit | string, null | Triggering or resulting commit. |
| outcome | enum `running, success, failed, skipped` | |
| filesChanged, filesSkipped | int | |
| warnings | json array | `{ path, message }`, bounded. |
| durationMs | int | |
| error | json, null | `{ message, request: {method, url}, response: {status, excerpt} }`, redacted at write, manager-only on read. |

Retention: last 100 per link.

## ApprovedGitHost (`approved_git_hosts`)

| Field | Type | Notes |
|---|---|---|
| id, teamId | uuid | Unique (teamId, host, port). |
| host | string | Lower-case hostname. |
| port | int, null | |
| addresses | string[] | IPs or CIDRs permitted for this host (replaced whole on update). |
| createdById | uuid | |

## Changes to existing tables

- `documents`: `via_git_author` (text, null), `git_conflict` (boolean, default false).
- `revisions`: `via_git_author` (text, null).
- Team preferences: new `TeamPreference.GitSync` (boolean, default true).
- Events: new names `gitLinks.create|update|delete|takeover|sync`.

## Relationships

```text
Team 1─* GitLink 1─1 Collection
GitLink *─1 User (owner)
GitLink 1─* GitLinkFile *─0..1 Document
GitLink 1─* GitSyncRun
Team 1─* ApprovedGitHost
```

## Derived concept: Commit author identity

Not persisted. Computed per run from the provider response: `{ name, email, verified }`, resolved by `GitAttribution` into either `{ user }` or `{ owner, viaGitAuthor: name }`.
