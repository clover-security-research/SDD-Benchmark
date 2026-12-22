# Data Model: Live Data Tables

**Feature**: `001-live-data-tables` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All new tables are PostgreSQL tables managed by Sequelize models in `server/models/` and created with migrations in `server/migrations/` (`yarn sequelize migration:create`). All ids are UUIDs. Every table carries `teamId` so data never crosses workspaces (FR-026, spec Assumption "Workspace boundary").

---

## 1. DataConnection (`data_connections`)

Model: `server/models/DataConnection.ts` (extends `ParanoidModel`, so deletion is soft and sets `deletedAt`).

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | PK |
| `teamId` | UUID FK → teams | required, indexed |
| `createdById` | UUID FK → users | creator (shown in list, FR-004) |
| `name` | STRING(100) | required, trimmed, unique per team among non-deleted rows |
| `baseUrl` | STRING(2048) | required; `http:` or `https:` only; no credentials, no fragment |
| `authType` | ENUM `none`, `bearer`, `header`, `query`, `basic` | FR-001 |
| `authName` | STRING(255), nullable | header name (`header`) or query parameter name (`query`) |
| `username` | BLOB `@Encrypted`, nullable | `basic` only |
| `secret` | BLOB `@Encrypted`, nullable | token / key / password; `@SkipChangeset`; never presented (FR-002) |
| `sendReaderIdentity` | BOOLEAN default `false` | FR-001, US6 |
| `collectionIds` | ARRAY(UUID), nullable | `null` = all collections; otherwise availability list |
| `createdAt`, `updatedAt`, `deletedAt` | DATE | |

**Indexes**: `(teamId, deletedAt)`; partial unique `(teamId, lower(name)) WHERE deletedAt IS NULL`.

**Validation rules**

- `baseUrl` parses with `new URL()`, protocol in `http:`/`https:`, empty `username`/`password`, no `hash`. Length ≤ 2048.
- `authName` required when `authType` is `header` or `query`; header names must match RFC 7230 token characters; `Authorization`, `Cookie`, `Host` and `X-Outline-*` are rejected for `header`.
- `secret` required on create for every `authType` except `none`; on update, omitting `secret` keeps it, sending a new value replaces it (FR-002 "can only be replaced").
- `collectionIds` entries must be collections of the same team (validated in the route); replaced as a new array, never mutated in place (`AGENTS.md`).

**Methods**

- `isAvailableFor(document: Document): boolean` — same team, not deleted, `collectionIds === null || collectionIds.includes(document.collectionId)`; drafts without a collection only match `null` (FR-006, FR-007).
- `static findAvailable(teamId, collectionId)` — for the picker.
- `buildCredentials(): DataTableCredentials` — returns the sent and redacted forms used by the fetcher (see research R15).

**Relationships**: belongs to `Team`, `User` (createdBy); referenced by `data_table` blocks (by id, in document content) and by `DataTableUsage.connectionId`.

**Lifecycle**: create → update (any number of times) → soft delete. After soft delete, tables referencing it show **Source removed** with the last result for 30 days (FR-008); `CleanupDataTableResultsTask` then deletes results whose usages reference a connection deleted more than 30 days ago.

---

## 2. Data table block (`data_table` ProseMirror node)

Defined in `shared/editor/nodes/DataTable.ts`; stored inside `Document.content` / `Revision.content` and the Y.js state. Full attribute contract in [contracts/data-table-node.md](./contracts/data-table-node.md).

| Attribute | Type | Notes |
|---|---|---|
| `id` | string (UUID) | unique per document; repaired by `RepairPlugin` (FR-011) |
| `sourceType` | `"connection"` \| `"link"` \| `"sheets"` | |
| `connectionId` | string \| null | `connection` only |
| `path` | string \| null | `connection` only, resolved under the base address (FR-018) |
| `url` | string \| null | `link` only, `http`/`https` |
| `spreadsheetId` | string \| null | `sheets` only |
| `range` | string \| null | `sheets` only, A1 notation |
| `rowsPath` | string \| null | JSON array path; `null` = root |
| `columns` | `{ key: string; label: string }[]` | chosen and renamed columns, display order |
| `refreshInterval` | `"5m"` \| `"15m"` \| `"1h"` \| `"6h"` \| `"1d"` \| `"manual"` | default `"1h"` (FR-014) |
| `authorId` | string \| null | `sheets` only; meaningful only with a matching grant (FR-037) |

**Validation (shared, `shared/validations.ts` → `DataTableValidation`)**: max 50 columns; label ≤ 100 characters; path ≤ 2048; url ≤ 2048; range ≤ 100 and A1-notation pattern; `rowsPath` ≤ 200 and `^[A-Za-z0-9_$-]+(\.[A-Za-z0-9_$-]+)*$`.

**Public form**: share payloads replace attributes with `{ id }` only (FR-043).

---

## 3. DataTableSheetGrant (`data_table_sheet_grants`)

Model: `server/models/DataTableSheetGrant.ts` (extends `IdModel`). Represents the spec's **Sheets authorship grant**.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | PK |
| `teamId` | UUID FK → teams | |
| `documentId` | UUID FK → documents | |
| `tableId` | STRING | block `id` |
| `userId` | UUID FK → users | author whose Google access is used |
| `grantedById` | UUID FK → users | same as `userId`, or the admin who reassigned (FR-047) |
| `spreadsheetId` | STRING | must equal block attr to be valid |
| `range` | STRING | must equal block attr to be valid |
| `pausedAt` | DATE, nullable | set on suspension |
| `revokedAt` | DATE, nullable | set on removal or Google disconnect |
| `createdAt`, `updatedAt` | DATE | |

**Indexes**: unique `(documentId, tableId)`; `(userId)` for revocation; `(teamId)`.

**Validity rule** (`DataTableSheetGrant.isValidFor(block, user)`): `block.authorId === grant.userId && block.spreadsheetId === grant.spreadsheetId && block.range === grant.range && !grant.revokedAt && user.isActive && (!grant.pausedAt || user.lastActiveAt > grant.pausedAt)` and the user has a Google Sheets `IntegrationAuthentication` whose token refreshes.

**State transitions**

```text
(none) --authorize/reassign--> active
active --sheet or range changed in block without authorize--> mismatched (invalid; editors see "Use my Google account")
active --users.suspend--> paused --user active again after pausedAt + valid token--> active
active|paused --users.delete or Google disconnect--> revoked
any --authorize/reassign--> active (row upserted: new userId/spreadsheetId/range, cleared pausedAt/revokedAt)
```

---

## 4. DataTableResult (`data_table_results`)

Model: `server/models/DataTableResult.ts` (extends `IdModel`). The spec's **Table result**.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | PK |
| `teamId` | UUID FK → teams | |
| `key` | STRING(64) | sha256 result key (research R7), unique |
| `readerId` | UUID FK → users, nullable | set only for reader-identity results (FR-027) |
| `sourceType` | ENUM `connection`, `link`, `sheets` | |
| `connectionId` | UUID, nullable | for "Source removed" cleanup |
| `columns` | JSONB | detected column keys of the last good result |
| `rows` | JSONB | last **good** rows, ≤ 5,000 (FR-021, FR-032) |
| `truncated` | BOOLEAN | rows cut to 5,000 |
| `notices` | JSONB | e.g. `crossOriginNextLink`, `crossOriginRedirect`, `pageLimit` |
| `status` | ENUM `ok`, `error` | outcome of the **latest** attempt |
| `error` | STRING(1000), nullable | redacted error message of the latest failed attempt |
| `fetchedAt` | DATE, nullable | when `rows` were fetched (drives "Updated N minutes ago") |
| `attemptedAt` | DATE | latest attempt time |
| `expiresAt` | DATE, nullable | `null` = never expires automatically (manual-only) |
| `snapshot` | JSONB | redacted request/response of the latest attempt (see below) |
| `bytes`, `durationMs` | INTEGER | for logs and inspector |
| `createdAt`, `updatedAt` | DATE | |

**Snapshot shape** (all values already redacted): `{ request: { method, url, headers }, pages: [{ url, status, durationMs, headers, bodyExcerpt (≤ 64 KB), bytes }], parse: { ok, error?, rowCount?, arrayCandidates? }, curl }`.

**Indexes**: unique `(key)`; `(teamId)`; `(expiresAt)`; `(connectionId)`.

**Rules**

- Written only by `DataTableRefresher` under the result-key lock (research R9).
- Failed attempt: update `status`, `error`, `attemptedAt`, `snapshot`; keep `rows`, `columns`, `fetchedAt` (FR-032).
- Successful attempt: replace `rows`, `columns`, `truncated`, `notices`, `fetchedAt`, set `status: ok`, `expiresAt` per research R8.
- Reader-identity results (`readerId` set) are only readable by that reader (FR-027, FR-035) and are never used for shares, exports or background refresh.
- Never rendered directly: the server projects `rows` through the block's `rowsPath`-derived columns and `columns` choice before returning (research R17).

---

## 5. DataTableUsage (`data_table_usages`)

Model: `server/models/DataTableUsage.ts` (extends `IdModel`). Tracks which tables use which result; required for FR-028, FR-030, FR-047 and cleanup.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | PK |
| `teamId` | UUID FK → teams | |
| `documentId` | UUID FK → documents (ON DELETE CASCADE) | |
| `tableId` | STRING | |
| `resultKey` | STRING(64) | non-reader key (reader-identity usages store the base key without reader) |
| `sourceType` | ENUM | |
| `connectionId` | UUID, nullable | |
| `authorId` | UUID, nullable | Sheets author, for **Needs a new owner** |
| `readerIdentity` | BOOLEAN | excluded from background refresh (FR-030) |
| `refreshInterval` | ENUM as block | |
| `lastViewedAt` | DATE | throttled update on load |
| `createdAt`, `updatedAt` | DATE | |

**Indexes**: unique `(documentId, tableId)`; `(resultKey)`; `(teamId, sourceType, authorId)`; `(lastViewedAt)`.

**Rules**: upserted from the persisted block on every successful signed-in load and on refresh; usages whose document is deleted or archived are ignored by queries joining `documents` with `deletedAt IS NULL AND archivedAt IS NULL` (edge case "Document deleted or archived").

---

## 6. Google connection (existing models)

No new table. `Integration` (`type: LinkedAccount`, `service: IntegrationService.GoogleSheets`, `userId`, `settings: { googleSubject, email }`) plus `IntegrationAuthentication` (`scopes: ["…/spreadsheets.readonly"]`, encrypted `token`/`refreshToken`). New enum value `IntegrationService.GoogleSheets = "google-sheets"` in `shared/types/integrations.ts`. Disconnect = destroy the integration and authentication; triggers grant revocation (research R6).

---

## 7. Workspace preferences and instance setting (existing models)

- `TeamPreference.DataTables` (boolean, default `false` in `TeamPreferenceDefaults`) — beta gate (FR-048).
- `TeamPreference.DataTablesReachInternal` (boolean; unset → `!env.isCloudHosted`) — **Reach internal services** (FR-023). Changed only by admins through `teams.update`; recorded by the existing `teams.update` event.
- `env.DATA_TABLES_ENABLED` (boolean, default `true`) in `server/env.ts`, exposed in the client env — operator kill switch (FR-048, edge case "Feature disabled").

---

## 8. Events (existing `events` table)

| Name | Actor | `modelId` | `data` |
|---|---|---|---|
| `data_connections.create` | admin | connection id | `{ name, authType, sendReaderIdentity, collectionIds }` |
| `data_connections.update` | admin | connection id | `{ name, changes: string[] }` (field names only, never values for `secret`/`username`) |
| `data_connections.delete` | admin | connection id | `{ name }` |
| `teams.update` (existing) | admin | team id | includes `preferences.dataTablesReachInternal` boolean |

## Entity relationships

```text
Team 1─* DataConnection ─(id referenced by)─* data_table block (in Document.content)
Team 1─* DataTableResult *─(key)─* DataTableUsage *─1 Document
Document 1─* DataTableSheetGrant *─1 User ─1 Integration(GoogleSheets) ─1 IntegrationAuthentication
User 0..1─* DataTableResult (readerId, reader-identity only)
```
