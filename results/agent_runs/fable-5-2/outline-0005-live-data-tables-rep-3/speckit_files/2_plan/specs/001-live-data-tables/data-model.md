# Data Model: Live Data Tables

**Feature**: `001-live-data-tables` | **Date**: 2026-12-26 | **Research**: [research.md](./research.md)

All tables are PostgreSQL, defined as Sequelize models in `server/models/` with migrations created by `yarn sequelize migration:create`. Ids are UUIDs. Every table carries `teamId` and every query filters on it.

## Overview

```text
Team ──< DataConnection ──< DataConnectionCollection >── Collection
  │            │
  │            └──────────────┐ (connectionId, nullable)
  │                           │
  ├──< DataTable (index of blocks) >── Document
  │        │ resultKey
  │        ▼
  ├──< DataTableResult  (teamId + key unique; optional viewerId → User)
  │
  ├──< DataTableAuthorship >── Document, User (author), User (pendingAuthor)
  │
  └──< Integration (type linkedAccount, service google-sheets) ── IntegrationAuthentication   [existing tables]
```

The block in the document (see [contracts/editor-block.md](./contracts/editor-block.md)) is the source of configuration. `DataTable` rows are an index derived from it. No row in this model grants access by being referenced from a document.

## DataConnection (`data_connections`) — new, paranoid

| Field | Type | Rules |
|---|---|---|
| `id` | uuid, pk | |
| `teamId` | uuid, fk teams, not null | Cascade on team delete. |
| `createdById` | uuid, fk users, not null | |
| `name` | string(100), not null | Unique per team among non-deleted rows. |
| `baseUrl` | string(2048), not null | Must parse as a URL with protocol `http:` or `https:`, no user-info, no fragment. |
| `authType` | enum `none`, `bearer`, `header`, `query`, `basic`, not null | |
| `authParamName` | string(100), null | Required for `header` (valid header token; not `Host`, `Cookie`, `X-Outline-User-Email`, `X-Outline-User-Id`) and `query`. Null otherwise. |
| `secret` | blob, `@Encrypted`, null | JSON: `{ token }`, `{ key }` or `{ username, password }`. Required unless `authType` is `none`. Minimum 8 characters for tokens, keys and passwords. Never presented. Set to null on delete. |
| `sendReaderIdentity` | boolean, default false | |
| `allCollections` | boolean, default true | When false, availability comes from the join table. |
| `createdAt`, `updatedAt`, `deletedAt` | dates | |

- **Indexes**: `(teamId)`; unique `(teamId, name)` where `deletedAt` is null.
- **Rules**: Changing the origin of `baseUrl` or changing `authType` requires a new secret in the same update (FR-003). Delete nulls `secret`, sets `deletedAt` and sets `purgeAt` on the connection's results in one transaction (FR-006).
- **State**: active → deleted (kept 30 days for the placeholder and its availability rules, then removed by cleanup).

## DataConnectionCollection (`data_connection_collections`) — new

| Field | Type | Rules |
|---|---|---|
| `dataConnectionId` | uuid, fk, not null | Cascade. |
| `collectionId` | uuid, fk collections, not null | Cascade. Must belong to the same team. |

- **Primary key**: `(dataConnectionId, collectionId)`.
- **Availability rule (FR-011)**: a connection may be used by a document when `allCollections` is true, or the document's current `collectionId` is in this table. A draft without a collection qualifies only when `allCollections` is true.

## DataTable (`data_tables`) — new, index of block occurrences

| Field | Type | Rules |
|---|---|---|
| `id` | uuid, pk | |
| `teamId` | uuid, fk, not null | |
| `documentId` | uuid, fk documents, not null | Cascade. |
| `tableId` | string(64), not null | The block's `id` attribute. |
| `sourceType` | enum `connection`, `link`, `sheets`, not null | |
| `connectionId` | uuid, null | Not a foreign key constraint to a live row: the connection may be deleted or may never have existed. |
| `resultKey` | string(64), null | SHA-256 hex of the request key. Null when the block cannot be fetched (invalid, not permitted, no author). For identity-sending connections this is the key without the reader part. |
| `refreshInterval` | integer seconds, null | Null means manual only. Allowed: 300, 900, 3600, 21600, 86400. |
| `perReader` | boolean, default false | True when the connection sends reader identity. |
| `lastViewedAt` | date, null | Written at most once an hour per row. |
| `createdAt`, `updatedAt` | dates | |

- **Indexes**: unique `(documentId, tableId)`; `(teamId, resultKey)`; `(teamId, connectionId)`; `(lastViewedAt)`.
- **Maintenance**: upserted when results are requested or a table is refreshed; reconciled against document content by a processor on document update; rows removed when the block is no longer in the document or the document is deleted or archived.
- **Never used for**: deciding whether a fetch is allowed. That is always re-derived from document content and the tables below.

## DataTableResult (`data_table_results`) — new

| Field | Type | Rules |
|---|---|---|
| `id` | uuid, pk | |
| `teamId` | uuid, fk, not null | |
| `key` | string(64), not null | SHA-256 hex over canonical JSON of `teamId` and the access basis (see below). |
| `sourceType` | enum, not null | |
| `connectionId` | uuid, null | For connection results; used to stamp `purgeAt` on connection delete. |
| `authorId` | uuid, null | For Sheets results; used on offboarding. |
| `viewerId` | uuid, fk users, null | Set only for identity-sending connections. Cascade on user delete. |
| `columns` | jsonb, null | Ordered list of all source column keys in the last good result. |
| `rows` | jsonb, null | Array of arrays of strings, at most 5,000 rows, last good result only. |
| `truncated` | boolean, default false | Rows were cut by the row or page cap, or pagination left the site. |
| `fetchedAt` | date, null | Time of the last good result. |
| `expiresAt` | date, null | Next time a fetch is allowed without **Refresh now**. |
| `lastAttemptAt` | date, null | |
| `lastError` | jsonb, null | `{ code, message }` of the last failed attempt; cleared on success. Message is masked. |
| `inspection` | jsonb, null | Masked request and response record of the last attempt (see [contracts/api.md](./contracts/api.md)), body excerpt at most 64 KB. |
| `lastViewedAt` | date, null | |
| `purgeAt` | date, null | Hard deadline for erasure (deleted connection, orphaned author). |
| `createdAt`, `updatedAt` | dates | |

- **Indexes**: unique `(teamId, key)`; `(expiresAt)`; `(lastViewedAt)`; `(purgeAt)`; `(teamId, connectionId)`; `(teamId, authorId)`.
- **Key contents** (FR-023, FR-034):

| Source | Fields hashed with `teamId` |
|---|---|
| connection | `connectionId`, validated path, chosen list |
| connection with reader identity | the above plus `viewerId` |
| link | normalised address, chosen list |
| sheets | author user id, spreadsheet id, range |

- **State transitions**:

```text
(none) ──fetch ok──▶ fresh ──time──▶ expired ──fetch ok──▶ fresh
   │                   │                │
   │                   │                └─fetch fails─▶ expired+error (rows kept, expiresAt pushed out)
   └─fetch fails─▶ error only (no rows)
any ──connection deleted / author offboarded──▶ retained (purgeAt set, never fetched again)
any ──purgeAt passed or not viewed for 30 days──▶ erased
```

- **Rules**: A failed fetch never overwrites `rows`, `columns` or `fetchedAt`. Nothing partial is stored. Rows are stored with every source column; presenters project the block's chosen columns.

## DataTableAuthorship (`data_table_authorships`) — new

| Field | Type | Rules |
|---|---|---|
| `id` | uuid, pk | |
| `teamId` | uuid, fk, not null | |
| `documentId` | uuid, fk documents, not null | Cascade. |
| `tableId` | string(64), not null | |
| `authorId` | uuid, fk users, not null | Always the signed-in user who performed the action. |
| `spreadsheetId` | string(128), not null | What the author approved. |
| `range` | string(255), not null | What the author approved. |
| `orphanedAt` | date, null | Set when the author is suspended or removed. |
| `pendingAuthorId` | uuid, fk users, null | Member asked by an admin to take over; cleared on accept or decline. |
| `createdAt`, `updatedAt` | dates | |

- **Indexes**: unique `(documentId, tableId)`; `(teamId, authorId)`; `(teamId, orphanedAt)`; `(teamId, pendingAuthorId)`.
- **Read rule (FR-029 to FR-031)**: a Sheets fetch for a block is allowed only when a row exists for the block's document and table id, `spreadsheetId` and `range` equal the block's values, `orphanedAt` is null, the author is active in the same team, and the author has a Google Sheets account link.
- **Write rule**: created or replaced only with `authorId` set to the authenticated session user, who must be able to update the document and must have a Google Sheets account link. Never written from block content, import or paste.
- **State transitions**:

```text
(none) ──claim by A──▶ authored(A, sheet, range)
authored(A) ──block sheet/range edited──▶ mismatch (no reads) ──A confirms──▶ authored(A, new)
                                                     └──B uses own account──▶ authored(B, new)
authored(A) ──A suspended/removed──▶ orphaned ──admin takes over──▶ authored(admin)
                                        └──admin asks M──▶ orphaned+pending(M) ──M accepts──▶ authored(M)
```

## Google account link — existing tables, new service value

- `Integration`: `type = linkedAccount`, `service = google-sheets` (new `IntegrationService.GoogleSheets`), `userId` = the member, `teamId`. At most one per user. `settings` holds only the Google account email for display.
- `IntegrationAuthentication`: `token` and `refreshToken` (already `@Encrypted`), `scopes = [spreadsheets.readonly]`, `expiresAt`. Refreshed with the existing `refreshTokenIfNeeded`.
- Removed on disconnect, suspension and removal (FR-028, FR-042). Never presented to any client.

## Workspace settings — existing structures, new keys

| Where | Key | Default | Notes |
|---|---|---|---|
| `TeamPreference` (`shared/types/team.ts`, defaults in `shared/constants.ts`) | `dataTablesReachInternal` | `false` | Admin only, self-hosted only, changed through its own route, audited. |
| `TeamFlag` (`server/models/Team.ts`) | `dataTables` | unset | Per-workspace gate on cloud during beta. |
| `server/env.ts` | `DATA_TABLES_ENABLED` | `true` | Instance switch. |

## Events — existing `events` table, new names

`dataConnections.create`, `dataConnections.update`, `dataConnections.delete`, `dataConnections.updateSettings`, `dataTables.claim`, `dataTables.reassign`. Data holds ids, names and changed field names only; never secret values.

## Shared value types (`shared/types/dataTables.ts`)

- `DataTableSource`: `connection` | `link` | `sheets`.
- `DataConnectionAuthType`: `none` | `bearer` | `header` | `query` | `basic`.
- `DataTableRefreshInterval`: 300 | 900 | 3600 | 21600 | 86400 | `null`.
- `DataTableState` (what a table may report to a viewer): `ok`, `loading`, `not_loaded`, `refresh_failed`, `parse_error`, `connection_unavailable`, `source_removed`, `needs_author`, `author_unavailable`, `reconnect_google`, `signed_in_only`, `disabled`, `invalid`, `not_in_document`.
- Limits as shared constants: 50 preview rows, 5,000 rows, 20 pages, 10 MB, 15 s, 5 redirects, 64 KB inspector body, 2,000 characters per cell.
