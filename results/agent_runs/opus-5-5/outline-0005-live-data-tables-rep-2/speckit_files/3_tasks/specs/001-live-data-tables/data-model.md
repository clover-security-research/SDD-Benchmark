# Data Model: Live Data Tables

**Feature**: `001-live-data-tables` | **Date**: 2026-12-12 | **Research**: [research.md](./research.md)

All new tables are created with Sequelize migrations (`yarn sequelize migration:create --name=…`) in `server/migrations/`, and models live in `server/models/`. Every server-side entity is scoped by `teamId`, and every query filters on it (FR-026).

---

## 1. `data_table` document node (ProseMirror, in document content)

Defined in `shared/editor/nodes/DataTable.tsx`. Block atom. Not stored in its own table: it is part of `documents.content` / `documents.state`, revisions and templates.

| Attr | Type | Default | Notes |
|------|------|---------|-------|
| `id` | `string` (uuid) | `null` → repaired | Stable id. Assigned on insert. Missing or duplicate ids are repaired via `RepairPlugin` (FR-019). |
| `source` | `"connection" \| "link" \| "sheets"` | — | Required. |
| `connectionId` | `string \| null` | `null` | `source = connection`. |
| `path` | `string \| null` | `null` | `source = connection`. Relative path and query, validated by `buildConnectionUrl` (FR-013). |
| `url` | `string \| null` | `null` | `source = link`. Absolute `http(s)` URL. |
| `spreadsheetId` | `string \| null` | `null` | `source = sheets`. |
| `range` | `string \| null` | `null` | `source = sheets`, A1 notation, e.g. `KPIs!A1:H40`. |
| `sheetAuthorId` | `string \| null` | `null` | Display only. **Never** used for authorization (FR-031). |
| `arrayPath` | `string \| null` | `null` | Dotted path to the JSON array (e.g. `data.rows`). `null` means the root array or CSV. |
| `columns` | `{ key: string; label: string }[]` | `[]` | Chosen columns in order, with display labels. Max 100. |
| `refreshInterval` | `number` (seconds) | `3600` | One of `0` (manual), `300`, `900`, `3600`, `21600`, `86400` (FR-017). |

**Validation** (shared, `shared/utils/DataTableUtils.ts`; used by the client dialog and by every server endpoint):

- Exactly the attrs required by the `source` are set.
- `refreshInterval` must be one of the values above.
- `url` must be `http:` or `https:`.
- `path` must start with `/` or `?`.
- Labels must be at most 255 characters.

**Public redaction** (shared pages, FR-037): keep only `id`, `columns`, `refreshInterval` and `source`. Drop `connectionId`, `path`, `url`, `spreadsheetId`, `range`, `sheetAuthorId` and `arrayPath`.

---

## 2. `DataConnection` (`data_connections`)

`server/models/DataConnection.ts`, extends `ParanoidModel` (soft delete).

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `teamId` | UUID FK → `teams.id`, NOT NULL | Indexed. |
| `createdById` | UUID FK → `users.id`, NOT NULL | Shown as "creator". |
| `name` | STRING(255), NOT NULL | Unique per team among non-deleted rows (partial unique index `(teamId, lower(name)) WHERE deletedAt IS NULL`). |
| `baseUrl` | STRING(2048), NOT NULL | `http`/`https` only (FR-001). |
| `authType` | ENUM `none`, `bearer`, `header`, `query`, `basic` | |
| `authName` | STRING(255), NULL | Header name (`header`) or query parameter name (`query`). Required for those types. Validated as a token (`^[A-Za-z0-9-_]+$`). |
| `username` | STRING(255), NULL | `basic` only. Not secret, but redacted in the inspector anyway (FR-041). |
| `secret` | BLOB, NULL, `@Encrypted`, `@SkipChangeset` | Token, key value or password. Never presented (FR-002). |
| `sendReaderIdentity` | BOOLEAN, NOT NULL, default `false` | FR-006. |
| `collectionIds` | ARRAY(UUID), NULL | `NULL` = all collections. Otherwise a list of collections in the same team, validated on save. Replace the array value. Do not mutate it in place (`AGENTS.md`). |
| `createdAt`, `updatedAt`, `deletedAt` | DATE | |

**Hooks / methods**

- `beforeSave`: if `changed("baseUrl")` and the origin changed and `secret` was not also changed → `secret = null` (FR-003).
- `isAvailableIn(collectionId: string | null): boolean`: `collectionIds === null || (collectionId !== null && collectionIds.includes(collectionId))` (FR-012, research R10).
- `get hasSecret(): boolean`.
- `buildAuth(): { headers; query }` is used only by the fetcher. It is never presented.

**Policies** (`server/policies/dataConnection.ts`):

- `listDataConnections` (team): any member, guest excluded.
- `read`, `update`, `delete`, `test`: admin of the same team.
- `use` (in a document): editor of the document and `isAvailableIn(document.collectionId)`.

**Events**: `dataConnections.create`, `dataConnections.update` and `dataConnections.delete`, with the actor. `changes` exclude `secret` (FR-008).

**State**: `active` → (`deletedAt` set) `deleted` → after 30 days hard-deleted by `CleanupDataTableResultsTask`. Tables that use a deleted connection report `sourceRemoved` (FR-007).

---

## 3. `DataTableAuthorization` (`data_table_authorizations`)

`server/models/DataTableAuthorization.ts`, extends `IdModel`.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `teamId` | UUID FK, NOT NULL | |
| `documentId` | UUID FK → `documents.id`, NOT NULL, `ON DELETE CASCADE` | |
| `tableId` | UUID, NOT NULL | Unique with `(teamId, documentId, tableId)`. |
| `userId` | UUID FK → `users.id`, NOT NULL | The author whose Google account reads the sheet. |
| `spreadsheetId` | STRING(255), NOT NULL | |
| `range` | STRING(255), NOT NULL | |
| `createdAt`, `updatedAt` | DATE | |

**Rules**

- This record is the **only** thing that permits reading a sheet with `userId`'s Google account. A read requires the node's `spreadsheetId` and `range` to equal the record's, the user to be active, and the user to have a Google Sheets integration (FR-031, Story 5 #6).
- It is written only by `dataTables.authorize`, by the caller for themselves, after a successful test read (FR-032, FR-033).
- Duplicates, templates and imports produce new `(documentId, tableId)` pairs and need re-authorization (research R15).
- Index `(userId)` supports the "Needs a new owner" query.

**State**: `authorized` → (author suspended, removed or disconnected) `orphaned` (derived, not stored) → (an editor clicks **Use my Google account**) `authorized` with the new `userId`.

---

## 4. `DataTableResult` (`data_table_results`)

`server/models/DataTableResult.ts`, extends `IdModel`.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `teamId` | UUID FK, NOT NULL | |
| `key` | STRING(64), NOT NULL | SHA-256 hex of the canonical request identity (research R11). Unique `(teamId, key)`. |
| `source` | ENUM `connection`, `link`, `sheets` | |
| `connectionId` | UUID, NULL | For cleanup and `sourceRemoved`. Indexed. |
| `authorId` | UUID, NULL | Sheets author included in the key. Indexed. |
| `readerId` | UUID, NULL | Set only for reader-identity results (FR-025). |
| `status` | ENUM `ok`, `error` | Status of the last attempt. |
| `error` | JSONB, NULL | `{ code, message }` from the last failed attempt. Shown to editors only. |
| `notice` | ENUM NULL `truncatedRows`, `crossOriginStopped`, `pageLimit` | Visible notices (FR-015, edge cases). |
| `columns` | JSONB | Detected columns `[{ key }]`. |
| `rows` | JSONB | Up to 5,000 rows of the last **successful** fetch (FR-029). |
| `rowCount` | INTEGER | |
| `inspection` | JSONB, NULL | Redacted snapshot of the last attempt (research R14). Body ≤ 64 KB. |
| `fetchedAt` | DATE, NULL | Last attempt. |
| `lastSuccessAt` | DATE, NULL | Drives the "Updated N minutes ago" label. |
| `expiresAt` | DATE, NULL | `lastSuccessAt + min(non-zero refreshInterval of usages)`. `NULL` = manual only, never expires. Indexed for the refresher. |
| `durationMs`, `bytes` | INTEGER | For logs and the inspector (FR-046). |
| `createdAt`, `updatedAt` | DATE | |

**Freshness rule**: `fresh ⇔ expiresAt === null || expiresAt > now`. A refresh runs under `MutexLock` keyed on `key` (single-flight).

**State transitions**

```text
(none) --first fetch ok--> ok(rows, lastSuccessAt)
(none) --first fetch fails--> error(rows = [], lastSuccessAt = null)
ok --refresh ok--> ok(new rows)
ok --refresh fails--> error(previous rows kept, lastSuccessAt unchanged)
error --refresh ok--> ok
any --unused 30 days / connection deleted 30 days / author inactive 30 days--> deleted
```

---

## 5. `DataTableUsage` (`data_table_usages`)

`server/models/DataTableUsage.ts`, extends `IdModel`. Links tables in documents to results. Used for freshness, background refresh, retention and "Needs a new owner".

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID PK | |
| `teamId` | UUID FK, NOT NULL | |
| `documentId` | UUID FK → `documents.id`, `ON DELETE CASCADE` | |
| `tableId` | UUID, NOT NULL | Unique `(teamId, documentId, tableId)`. |
| `resultKey` | STRING(64), NOT NULL | Current key. Indexed `(teamId, resultKey)`. Not set for reader-identity tables (they have per-reader keys). |
| `source` | ENUM | |
| `refreshInterval` | INTEGER | Copied from the node at last view. |
| `lastViewedAt` | DATE | Updated at most once per minute per usage. Indexed. Used by the 7-day background window (FR-027). |
| `lastViewedById` | UUID, NULL | The background refresher re-authorizes as this user's context for availability checks. |
| `createdAt`, `updatedAt` | DATE | |

Upserted by `dataTables.results` (signed-in viewers only; shares and exports do not create usages).

---

## 6. Google account connection (existing models)

No new table. Reuses:

- `Integration` with `type = IntegrationType.LinkedAccount` and `service = IntegrationService.GoogleSheets` (new enum value in `shared/types/integrations.ts`), `userId`, and `settings.googlesheets.account { email }`.
- `IntegrationAuthentication` with `service = GoogleSheets`, encrypted `token`/`refreshToken`, `scopes = ["https://www.googleapis.com/auth/spreadsheets.readonly"]`.

These are deleted on disconnect (`integrations.delete`), suspension (`UserSuspendedProcessor`) and removal (`UserDeletedProcessor`). The token is revoked with Google best effort (FR-030, FR-043).

---

## 7. Workspace settings

| Setting | Where | Default | Notes |
|---------|-------|---------|-------|
| `TeamPreference.ReachInternalServices` | `teams.preferences` JSONB (`shared/types/team.ts`) | `!env.isCloudHosted` | Admin-only via `teams.update`. Recorded in the `teams.update` event (FR-021, FR-022, FR-008). |
| `TeamFlag.DataTables` | `teams.flags` | `0` | Internal flag used only when `DATA_TABLES_REQUIRE_FLAG=true` (FR-044). |
| `DATA_TABLES_ENABLED` | env (`server/env.ts`) | `true` | Instance switch (FR-044). |
| `DATA_TABLES_REQUIRE_FLAG` | env | `false` | Design-partner rollout. |

---

## 8. Relationships

```text
Team 1─* DataConnection
Team 1─* DataTableResult
Team 1─* DataTableUsage ─* Document
Document 1─* DataTableAuthorization *─1 User (author)
DataTableUsage *─1 DataTableResult   (via teamId + resultKey, not an FK)
DataConnection 1─* DataTableResult   (connectionId, nullable)
User 1─0..1 Integration(GoogleSheets) 1─1 IntegrationAuthentication
Document.content ∋ data_table nodes (id ↔ tableId)
```
