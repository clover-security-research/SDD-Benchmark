# Data Model: Live Data Tables

**Feature**: `001-live-data-tables` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Persistent entities are Sequelize models in `server/models/`, created by migrations generated with `yarn sequelize migration:create`. Shared TypeScript types live in `shared/types/dataTables.ts` and are re-exported from `shared/types/index.ts`.

---

## 1. DataConnection (`data_connections`)

An admin-configured source in a workspace. The model is `server/models/DataConnection.ts` and extends `ParanoidModel`, so it is soft-deletable for "Source removed" (FR-006).

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID PK | |
| `teamId` | UUID FK → teams, NOT NULL | All lookups are scoped by `teamId`. A connection id from another team behaves as not found ("Source removed"). |
| `name` | STRING(255), NOT NULL | Trimmed, 1–255 characters. Unique per team among non-deleted rows (partial unique index on `(teamId, lower(name)) WHERE deletedAt IS NULL`). |
| `baseUrl` | STRING(2048), NOT NULL | Absolute `http:`/`https:` URL with a host. No userinfo and no fragment. The trailing slash is normalized away (except root). |
| `authType` | ENUM `DataConnectionAuthType`: `none` \| `bearer` \| `header` \| `query` \| `basic` | |
| `authName` | STRING(255), NULL | Header name for `header` (RFC 7230 token, not `Host`/`Content-Length`/`Cookie`), parameter name for `query`, username for `basic`. NULL for `none`/`bearer`. |
| `secret` | BLOB, NULL, `@Encrypted` | Token, key or password. Required unless `authType = none`. **Never** presented and never logged (FR-002). |
| `sendReaderIdentity` | BOOLEAN, NOT NULL, default `false` | |
| `availableInAll` | BOOLEAN, NOT NULL, default `true` | |
| `collectionIds` | ARRAY(UUID), NOT NULL, default `[]` | Used when `availableInAll = false`. Ids must belong to `teamId`, and unknown ids are rejected. When changed, the array is replaced, never mutated in place (`AGENTS.md`). |
| `createdById` | UUID FK → users, NOT NULL | |
| `lastModifiedById` | UUID FK → users, NOT NULL | |
| `createdAt`, `updatedAt`, `deletedAt` | DATE | |

**Indexes**: `(teamId) WHERE deletedAt IS NULL` and the unique name index above.

**Derived / methods**:
- `hasSecret` (getter) is used by the presenter.
- `isAvailableIn(collectionId: string | null): boolean` returns `availableInAll`, or `collectionId != null && collectionIds.includes(collectionId)` (FR-019; a draft without a collection requires `availableInAll`).
- `authOrigin` is `new URL(baseUrl).origin` and is used for same-origin credential checks (FR-014).

**Events** (`Event` model, `server/types.ts`): `dataConnections.create`, `dataConnections.update` (data includes `secretReplaced: boolean` and the changed field names, never values), `dataConnections.delete`. `teams.update` already records preference changes. The `dataReachInternal` change is recorded there with the acting admin (FR-005).

---

## 2. Data table block (ProseMirror node `data_table`)

Stored in document content (`documents.content` and the Y.js state). Defined in `shared/editor/nodes/DataTable.tsx` and registered in `shared/editor/nodes/index.ts` (full and basic editor schemas, not in comment or inline schemas). It is an atom, block-level, selectable and draggable node.

| Attr | Type | Default | Rules |
|------|------|---------|-------|
| `id` | string (UUID) | `null` | Unique within the document. Missing or duplicated ids are repaired by `RepairPlugin` (client) and `ProsemirrorHelper.assignMissingIds` (server) (FR-012). |
| `source` | `"connection" \| "link" \| "sheets"` | `"connection"` | |
| `connectionId` | UUID \| null | `null` | Required when `source = connection`. |
| `path` | string \| null | `null` | Required when `source = connection`. Must start with `/` or `?`, at most 2,048 characters, and must pass `DataConnectionHelper.buildUrl` (FR-013). |
| `url` | string \| null | `null` | Required when `source = link`. Absolute `https:` or `http:` URL, at most 2,048 characters. |
| `spreadsheetId` | string \| null | `null` | Required when `source = sheets`. Parsed from the sheet link (`/spreadsheets/d/<id>`), `[A-Za-z0-9-_]{20,100}`. |
| `range` | string \| null | `null` | Required when `source = sheets`. A1 notation, optionally prefixed with `'Sheet name'!`, at most 255 characters. |
| `authorId` | UUID \| null | `null` | Sheets only. Informational. The server trusts the authorization record, not this attribute (FR-038). |
| `format` | `"auto" \| "json" \| "csv"` | `"auto"` | |
| `rowsPath` | string | `"$"` | Restricted JSONPath (`shared/utils/dataTable/jsonPath.ts`). Ignored for CSV and Sheets. |
| `columns` | `Array<{ key: string; label: string; hidden?: boolean }>` | `[]` | At most 100 entries. `key` is at most 255 characters and `label` at most 255. An empty array means all columns in source order. |
| `refreshInterval` | number (seconds) | `3600` | One of `300, 900, 3600, 21600, 86400, 0` (0 = manual only) (FR-017). |

**Serialisation**:
- `toDOM`: `<div data-type="data-table" data-id=…>` with no configuration values in `href`/`src`. Cells are rendered by the React node view as text nodes only (FR-022).
- `toMarkdown`/`parseMarkdown`: fenced block ` ```datatable ` whose body is the JSON of all attrs except `authorId`. Export snapshot rules are in [research.md R3](./research.md#r3-markdown-and-export-representation).
- `toPlainText`: the column labels joined by tabs, so search indexes the headers, not rows.

**Validation**: `shared/editor/lib/dataTable.ts#validateDataTableAttrs` is used by the insert dialog, by the server when reading blocks for results, and by the Markdown parser. Invalid blocks render the "This table's settings are invalid" placeholder for editors and an empty state for readers.

---

## 3. DataTableResult (`data_table_results`)

The latest fetched rows for one effective request (FR-024 to FR-029). Model: `server/models/DataTableResult.ts` (`IdModel`).

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID PK | |
| `teamId` | UUID FK → teams, NOT NULL, ON DELETE CASCADE | |
| `key` | STRING(64), NOT NULL | sha256 hex of the canonical key ([research.md R8](./research.md#r8-result-caching-sharing-and-freshness)). Unique `(teamId, key)`. |
| `sourceType` | ENUM `connection \| link \| sheets` | |
| `connectionId` | UUID, NULL, FK → data_connections (no cascade; soft-delete) | |
| `sheetsUserId` | UUID, NULL, FK → users ON DELETE SET NULL | |
| `readerId` | UUID, NULL, FK → users ON DELETE CASCADE | Set only for personalized connections. |
| `columns` | JSONB `string[]` | Discovered column keys in source order. |
| `rows` | JSONB `Array<Record<string, string \| number \| boolean \| null>>` | At most 5,000 rows. Replaced, never mutated. |
| `truncated` | BOOLEAN, default false | Set when the 5,000-row cap was hit (FR-016). |
| `status` | ENUM `ok \| error` | |
| `errorCode` | STRING NULL | Fixed codes such as `timeout`, `too_large`, `blocked_address`, `http_error`, `parse_error`, `auth_required`, `not_available`, `source_removed` and `rate_limited`. |
| `errorMessage` | STRING(1024) NULL | User-facing, with secrets masked. |
| `fetchedAt` | DATE NULL | Time of the last **successful** fetch. Rows always belong to this time (FR-029). |
| `attemptedAt` | DATE NOT NULL | Last attempt, successful or not. |
| `expiresAt` | DATE NULL | `attemptedAt + effectiveInterval`. NULL means manual only. |
| `snapshot` | JSONB `RequestSnapshot` NULL | Secret-free (see §7). Editors only (FR-034, FR-036). |
| `createdAt`, `updatedAt` | DATE | |

**Indexes**: unique `(teamId, key)`, plus `(expiresAt) WHERE readerId IS NULL` for the background scan, plus `(connectionId)`.

**State transitions**:

```text
(none) --first fetch ok--> ok
(none) --first fetch fails--> error (rows=[], fetchedAt=NULL)
ok --refresh ok--> ok (rows replaced, fetchedAt=attemptedAt=now)
ok --refresh fails--> error (rows and fetchedAt kept; errorCode set)  # last good result stays visible
error --refresh ok--> ok
any --connection deleted--> served with notice "source_removed"; deleted 30 days after connection.deletedAt
```

**Fast cache**: Redis `data-table:result:<teamId>:<key>` on `Redis.ephemeralClient` holds the same fields except `snapshot`. The TTL is the effective interval plus 10 min (60 min for manual). The cache is written after the Postgres upsert commits.

---

## 4. DataTableUsage (`data_table_usages`)

Links a block to its result. It drives the effective interval, the background refresh and the per-document lookups. Model: `server/models/DataTableUsage.ts` (`IdModel`).

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID PK | |
| `teamId` | UUID FK → teams, NOT NULL, CASCADE | |
| `documentId` | UUID FK → documents, NOT NULL, CASCADE | |
| `tableId` | STRING(64), NOT NULL | Block `id`. Unique `(documentId, tableId)`. |
| `resultKey` | STRING(64), NOT NULL | Recomputed whenever the block's effective request changes. For personalized connections the reader-less base key is stored, and the reader part is added per request. |
| `sourceType` | ENUM | |
| `connectionId` | UUID NULL | |
| `personalized` | BOOLEAN, NOT NULL | Excluded from background refresh (FR-028). |
| `refreshInterval` | INTEGER, NOT NULL | Seconds, 0 = manual. |
| `lastViewedAt` | DATE, NOT NULL | Throttled update (once per 10 min per usage). |
| `createdAt`, `updatedAt` | DATE | |

**Indexes**: unique `(documentId, tableId)`, `(teamId, resultKey)` and `(lastViewedAt)`.

**Effective interval for a key** = `MIN(refreshInterval)` over usages with that `resultKey`, `refreshInterval > 0` and `lastViewedAt > now() - 7 days`. NULL means manual only (FR-026, US2-AS6).

Usages are upserted by `dataTables.results`, refresh, authorize and reassign. Rows for blocks no longer present in a document are pruned lazily in the same call (blocks present in content are the source of truth).

---

## 5. DataTableSheetAuthorization (`data_table_sheet_authorizations`)

The server-side record that a member authorized their Google account for one table in one document (FR-038 to FR-043). Model: `server/models/DataTableSheetAuthorization.ts` (`IdModel`).

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID PK | |
| `teamId` | UUID FK → teams, NOT NULL, CASCADE | |
| `documentId` | UUID FK → documents, NOT NULL, CASCADE | |
| `tableId` | STRING(64), NOT NULL | Unique `(documentId, tableId)`. Re-authorization replaces the row. |
| `userId` | UUID FK → users, NOT NULL | The author. |
| `integrationId` | UUID FK → integrations, NULL, ON DELETE SET NULL | The user's Google Sheets integration. NULL after disconnect, which shows "Reconnect Google". |
| `spreadsheetId` | STRING(128), NOT NULL | |
| `range` | STRING(255), NOT NULL | |
| `suspendedAt` | DATE NULL | Set by user suspension or deletion. The row then appears in "Needs a new owner". |
| `createdAt`, `updatedAt` | DATE | |

**Usable** if and only if: the row exists for `(documentId, tableId)`, `block.authorId === userId`, `block.spreadsheetId === spreadsheetId`, `block.range === range`, `suspendedAt IS NULL`, the user is active (not suspended and not deleted), and `integrationId` refers to an existing `GoogleSheets` integration owned by `userId` in `teamId`.

**Status shown to editors** (computed, not stored):
- Not usable because the record is missing or mismatched: `needs_authorization` ("Use my Google account").
- Integration missing and the viewer is the author: `reconnect_google`.
- Integration missing and the viewer is someone else: `needs_authorization`.
- `suspendedAt` set: `needs_new_owner`.

---

## 6. Google Sheets integration (existing `integrations` + `integration_authentications`)

- `Integration`: `service = IntegrationService.GoogleSheets ("google-sheets")`, `type = IntegrationType.LinkedAccount`, `userId` set to the member, `teamId`, and `settings = { googleEmail: string }`. There is at most one per `(teamId, userId, service)`.
- `IntegrationAuthentication`: `service = "google-sheets"`, `scopes` includes `https://www.googleapis.com/auth/spreadsheets.readonly`, `token`/`refreshToken` `@Encrypted`, and `expiresAt`.
- Disconnecting (`integrations.delete` by the owner) or offboarding destroys both rows. Authorizations keep their rows, and `integrationId` becomes NULL.

---

## 7. RequestSnapshot (JSONB value, not a table)

Defined in `shared/types/dataTables.ts`. It is stored on `DataTableResult.snapshot` and returned inline by `dataTables.preview`. Every field is masked at capture time.

```text
RequestSnapshot {
  requests: Array<{              // one entry per page/redirect hop, max 25
    method: "GET"
    url: string                  // full URL incl. query; secret param values → "<connection secret>"
    headers: Array<[name, value]>// Authorization/sign-in header values → "<connection secret>"; reader identity values shown only to that reader
    crossOrigin: boolean         // true when credentials were withheld
    status: number | null
    statusText: string | null
    durationMs: number
    responseHeaders: Array<[name, value]>  // secret occurrences masked
    bodyExcerpt: string          // first 64 KB (UTF-8), secret occurrences masked
    bodyTruncated: boolean
    error: string | null         // masked
  }>
  parse: { format: "json" | "csv" | "sheets"; rowsPath?: string; candidates?: string[]; rowCount: number; truncated: boolean; error?: string }
  totalBytes: number
  totalDurationMs: number
}
```

---

## 8. Workspace preferences (`teams.preferences`)

Added to `TeamPreference` and `TeamPreferences` in `shared/types/team.ts`:

| Key | Type | Default | Who changes it |
|-----|------|---------|----------------|
| `TeamPreference.DataTables` (`"dataTables"`) | boolean | `false` (beta) | Admin through `teams.update`. |
| `TeamPreference.DataReachInternal` (`"dataReachInternal"`) | boolean | `false` | Admin through `teams.update`, recorded as a `teams.update` event (FR-005, FR-008, FR-009). |

## 9. Operator settings (`server/env.ts`)

| Variable | Type | Default | Purpose |
|----------|------|---------|---------|
| `DATA_TABLES_ENABLED` | boolean | `true` | Kill switch (FR-044). Exposed in `env.public`. |
| `DATA_CONNECTIONS_ALLOWED_IP_ADDRESSES` | comma list of IP/CIDR | empty | Internal ranges reachable by **connection** tables when `dataReachInternal` is on (FR-008). Loopback, link-local and metadata are always denied regardless. Separate from `ALLOWED_PRIVATE_IP_ADDRESSES` (FR-010). |

## 10. Notifications

`NotificationEventType.DataTablesReassigned` (`shared/types/notifications.ts`) is sent to the new owner after a bulk reassign (FR-043). The payload references `actorId` and a count. An email template `server/emails/templates/DataTablesReassignedEmail.tsx` reloads the recipient and checks the subscription in `beforeSend` (`AGENTS.md` subscription rule).

## Relationships

```text
Team 1─* DataConnection 1─* DataTableResult (connectionId)
Team 1─* DataTableResult
Document 1─* DataTableUsage *─1 DataTableResult (by teamId+resultKey, logical)
Document 1─* DataTableSheetAuthorization *─1 User, *─1 Integration(google-sheets)
User 1─0..1 Integration(google-sheets, LinkedAccount) 1─1 IntegrationAuthentication
Document.content ⟶ data_table blocks (id ⇄ DataTableUsage.tableId / DataTableSheetAuthorization.tableId)
```
