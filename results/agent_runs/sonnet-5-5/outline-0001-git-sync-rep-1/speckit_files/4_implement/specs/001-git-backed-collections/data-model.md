# Data Model: Git-Backed Collections

## GitLink (`git_links`)
| Field | Type | Notes |
|---|---|---|
| id | uuid PK | |
| teamId | uuid FK teams | indexed |
| collectionId | uuid FK collections | **unique** (one link per collection); cascade on delete |
| ownerId | uuid FK users | link owner; identity for inbound edits fallback |
| provider | enum `github|gitlab|gitea|other` | decides webhook auth mechanism |
| repositoryUrl | string | HTTPS only, credentials stripped, normalised |
| branch | string | |
| folder | string | normalised, no leading `/`, no `..`; default `docs/` |
| direction | enum `two_way|from_git` | |
| status | enum `active|paused|owner_unavailable|error` | derived `paused` when workspace toggle off |
| accessToken | encrypted blob | write-only, `@Encrypted` |
| webhookSecret | encrypted blob | write-only after creation display rules per contracts |
| lastSyncedSha | string null | advances only on success |
| lastSyncedAt | date null | |
| lastError | json null | `{summary, method, url, statusCode, excerpt}` already redacted; managers only |
| createdAt/updatedAt | date | |

Validation: overlapping folders in the same repository+branch are rejected when either link is two-way; folder confined by `GitPaths`.

## GitSyncRun (`git_sync_runs`)
| Field | Type | Notes |
|---|---|---|
| id | uuid PK | |
| linkId | uuid FK | indexed with createdAt |
| trigger | enum `link|webhook|manual|outbound|resync` | |
| direction | enum `inbound|outbound` | |
| beforeSha / afterSha | string null | unique `(linkId, afterSha, trigger, direction)` for idempotency |
| status | enum `queued|held|running|succeeded|failed|skipped` | `held` when owner unavailable |
| filesChanged | integer | |
| durationMs | integer null | |
| errors | json | per-file errors, redacted |
| payload | json | normalised changes `{added,modified,removed,author}` (never raw headers/secrets) |
| createdAt/finishedAt | date | retention cleanup task |

## GitDocumentSync (`git_document_syncs`)
| Field | Type | Notes |
|---|---|---|
| id | uuid PK | |
| linkId | uuid FK | |
| documentId | uuid FK documents | unique `(linkId, documentId)`; unique `(linkId, path)` |
| path | string | repository path relative to repo root |
| lastBlobSha | string null | remote blob at last sync, conflict detection |
| lastContentHash | string null | hash of Outline content last written/read |
| conflictPath | string null | |
| lastOutboundCommitSha | string null | echo-loop recognition |

## Team preferences (existing JSON column)
- `gitSyncEnabled: boolean` (default true)
- `gitSyncApprovedHosts: string[]` (lowercased hostnames; admin only; replaced, not mutated)

## Events (existing `events` table)
`gitSync.created`, `gitSync.updated` (data: changed fields, `takeover`, `rotated` flags, never values), `gitSync.deleted`, `gitSync.run` (link, commit, files changed, duration).

## State transitions (GitLink.status)
`active → owner_unavailable` (owner suspended/deleted) → `active` (take-over);
`active → error` (auth/permission failure) → `active` (next success or rotation);
`active ⇄ paused` (workspace toggle); any → deleted (unlink, collection delete/archive; secrets discarded).
Run: `queued → running → succeeded|failed`; `queued → held → queued` after take-over.
