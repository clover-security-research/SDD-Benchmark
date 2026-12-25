# Data Model: Directory Sync

All tables use UUID primary keys and `createdAt`/`updatedAt`, and are scoped by `teamId`. Every query filters on `teamId`.

## DirectoryConnection (`directory_connections`) — one per team
| Field | Type | Notes |
|---|---|---|
| teamId | UUID, unique, FK teams | cascade delete |
| provider | enum `okta`, `entra`, `jumpcloud`, `onelogin`, `other` | help text and "Managed by" label only (A2) |
| enabled | boolean | off revokes tokens (FR-035) |
| defaultRole | enum admin, member, viewer, guest | default `member` (A12) |
| roleMapping | JSONB array of `{ groupId, role }` | replaced as a whole value on update |
| createdById | UUID FK users | |
| lastRequestAt | timestamp, null | Overview |

**Rules**: a mapping or `defaultRole` of `admin` can be set only by an admin (A7). Existing admin entries are preserved when a manager edits other entries.

## DirectoryToken (`directory_tokens`)
connectionId (FK), teamId, `tokenHash` (SHA-256, unique index), `prefix` (display only, first 8 characters), `expiresAt` (null for the current token; `now+1h` for a rotated one), `createdById`, `lastUsedAt`.
**State**: current → previous (`expiresAt` set) → expired (deleted by cleanup). At most one current token per connection.

## User (changes to `users`)
| Field | Type | Notes |
|---|---|---|
| directoryExternalId | string(255), null | unique per team where not null (partial index) |
| isDirectoryManaged | boolean, default false | set when the directory references the account (A15) |
| title | string(255), null | shown on the profile (FR-010) |
| directoryManager | boolean, default false | grants Directory sync settings only |
| suspendedBy (existing `suspendedById`) | | null when suspended by the directory; attribution comes from `suspendedByDirectory` boolean plus `suspendedAt` |

**Validation**: `userName` must equal the primary email. Email stays unique per team (case-insensitive). When `isDirectoryManaged`, `name`, `email` and `role` cannot be changed through `users.*` endpoints (FR-017).

## Group links (`directory_groups`)
groupId (FK groups, unique), teamId, `externalId` (string(255), unique per team), `displayName` as sent. Group `name` is truncated to 255 (A10). Linked groups are read-only in Outline (FR-018).

## DirectoryLogEntry (`directory_log_entries`)
teamId, connectionId, `method`, `path`, `query`, `resource` (users, groups, discovery, other), `status` int, `durationMs`, `requestHeaders` JSONB (redacted), `requestBody` JSONB (redacted), `responseBody` JSONB, `searchText` text (emails and externalIds extracted for filtering). Indexes: `(teamId, createdAt desc)`, `(teamId, status)`, `(teamId, method)`, `(teamId, resource)`, and a trigram index on `searchText`. Retention: 30 days.

## DirectoryHandoverItem (`directory_handover_items`)
teamId, userId (suspended owner), `kind` (`apiKey` or `oauthAuthentication`), `subjectId`, `snapshot` JSONB (name, scopes, last four characters), `expiresAt` (suspension + 14 days), `reassignedToId`, `lastNotifiedAt`. State: open → reassigned or expired.

## Welcome link
No table. A JWT signed with the user's `jwtSecret` (see research R7).

## Relationships
Team 1—1 DirectoryConnection 1—N DirectoryToken. Team 1—N DirectoryLogEntry. Group 1—0..1 DirectoryGroup. User 1—N DirectoryHandoverItem.

## Cache (Redis, not persisted)
`directory:{teamId}:{resource}:v{version}:{queryHash}` with a 10-minute TTL, plus `directory:{teamId}:{resource}:version`.
