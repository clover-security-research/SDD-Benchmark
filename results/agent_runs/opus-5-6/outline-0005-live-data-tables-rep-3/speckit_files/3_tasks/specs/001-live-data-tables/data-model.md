# Data Model: Live Data Tables

Phase 1 output for [plan.md](./plan.md). Reasons are in [research.md](./research.md).

All tables have a UUID `id`, `createdAt`, `updatedAt`, and `teamId` (foreign key, cascade). Every query filters by `teamId`.

```text
Team ──< DataConnection ──< DataTableGrant >── Document ──< DataTable >── DataTableResult
User ──< DataTableGrant      DataTableRequest >── Document
User ──< Integration (Google Sheets) ── IntegrationAuthentication
```

## 1. Data table block (document content)

Node `data_table`. Full definition in [contracts/editor-node.md](./contracts/editor-node.md). Untrusted input: the server parses it with a Zod schema on every use, and a block that does not parse makes no request.

| Attribute | Type | Rules |
|---|---|---|
| `id` | UUID | Unique in the document |
| `source` | object or null | One of the three below |
| `selector` | `{ format: "json" \| "csv", rowPath }` or null | `rowPath` is a JSON Pointer; null for Sheets |
| `columns` | `{ key, label }[]` | 1–100 entries, unique keys, label ≤ 255 characters |
| `refreshInterval` | seconds | 300, 900, 3600, 21600, 86400, or 0 for manual; anything else is read as 3600 |

| Source type | Fields |
|---|---|
| `connection` | `connectionId`, `path` (≤ 2,048 characters) |
| `link` | `url` (http or https, no user info, ≤ 2,048 characters) |
| `sheets` | `spreadsheetId`, `range` (A1 with sheet title), `authorId` (descriptive only) |

## 2. DataConnection (`data_connections`)

Paranoid.

| Field | Type | Notes |
|---|---|---|
| `name` | string(255) | Required |
| `url` | text | http or https; no user info, query or fragment. Admin-only |
| `authType` | enum | `none`, `bearer`, `header`, `query`, `basic` |
| `authName` | string, null | Header or parameter name for `header` and `query` |
| `username` | string, null | For `basic`. Not secret |
| `secret` | BLOB, null | `@Encrypted`, `@SkipChangeset`; never presented |
| `sendReaderIdentity` | boolean | Default false |
| `allCollections` | boolean | Default true |
| `collectionIds` | UUID[] | Used when `allCollections` is false; must belong to the team |
| `settingsVersion` | integer | Starts at 1 |
| `createdById` | FK users | |

**Rules**
- `header` cannot name a hop-by-hop header, `Host`, `Cookie`, `Content-Length` or an `X-Outline-*` header.
- A change of scheme, host or port requires a new secret unless `authType` is `none`.
- A change to `url`, `authType`, `authName`, `username`, `secret` or `sendReaderIdentity` increases `settingsVersion`.
- Deleting sets `secret` to null in the same transaction, then keeps the row for "Source removed".

**Index**: `(teamId, deletedAt)`.

## 3. DataTableGrant (`data_table_grants`)

The spec's *source approval*. Written only by the server.

| Field | Type | Notes |
|---|---|---|
| `documentId` | FK documents, cascade | |
| `tableId` | UUID | The block's id |
| `sourceType` | enum | `connection` or `sheets`; links need no grant |
| `connectionId` | FK, null | |
| `path` | text, null | Normalized |
| `spreadsheetId`, `sheetTitle` | string, null | |
| `startColumn`, `endColumn`, `startRow`, `endRow` | integer, null | Null end means unbounded |
| `userId` | FK users, null | Sheets: the account's owner. Null for connections |
| `googleAccountId` | string, null | Google's stable account id |
| `sourceKey` | string(64) | SHA-256 of the canonical source |
| `revokedAt` | date, null | |
| `revokedReason` | enum, null | `withdrawn`, `disconnected`, `suspended`, `removed`, `demoted`, `replaced` |

**Rules**
- A Sheets grant can be created only by `userId` in their own browser session.
- `userId` must be an active, non-guest member of the team whenever the grant is used.
- Rows are not reactivated. Approving again creates a new row.

**Indexes**: unique `(documentId, tableId, sourceKey)` where `revokedAt` is null (one active owner per source); `(userId)` where `revokedAt` is null; `(connectionId)`.

```text
active ──> revoked: withdrawn, replaced                          → rows hidden at once
active ──> revoked: disconnected, suspended, removed, demoted    → rows frozen for 30 days
```

After `replaced`, the new grant serves the table.

## 4. DataTable (`data_tables`)

An index of blocks in saved documents. It grants nothing and can be rebuilt.

| Field | Type | Notes |
|---|---|---|
| `documentId` | FK documents, cascade | |
| `tableId` | UUID | |
| `sourceType` | enum | |
| `connectionId` | FK, null | |
| `resultId` | FK results, null, set null on delete | Null for personalized tables |
| `selector` | JSONB, null | Row locations a fetch must parse |
| `refreshInterval` | integer | |
| `isPersonalized` | boolean | Excluded from the schedule |
| `lastViewedAt` | date, null | Written at most once an hour; includes shared views |

**Indexes**: unique `(documentId, tableId)`; `(resultId)`; `(lastViewedAt)` where `refreshInterval > 0` and not personalized.

`DataTable.syncFromDocument(document)` is the only writer of rows. It is called by `dataTables.info` and by `DataTablesProcessor` for created, published, moved, restored, archived, deleted and settled (`documents.update.debounced`) documents.

## 5. DataTableResult (`data_table_results`)

| Field | Type | Notes |
|---|---|---|
| `scopeKey` | string(64) | Unique with `teamId`; see research R5 |
| `sourceType` | enum | |
| `connectionId` | FK, null | |
| `authorId` | FK users, null | Sheets account owner |
| `readerId` | FK users, null | Set for personalized results only |
| `payload` | BLOB, null | Gzipped datasets, one per selector |
| `rowCount`, `byteSize` | integer, null | |
| `fetchedAt` | date, null | Last success |
| `lastError` | JSONB, null | `{ code, status, at }`; no source text |
| `failureCount` | integer | Reset on success |
| `nextAttemptAt` | date, null | Backoff |
| `inspection` | JSONB, null | Masked; latest attempt, good or bad |
| `leaseId`, `leaseExpiresAt` | UUID / date, null | Lease lasts 6 minutes |
| `lastUsedAt` | date | Drives the 30-day retention |

Dataset: `{ selector, columns: string[], rows: string[][], isTruncated, notices[] }`. Values are already masked.

**Rules**
- A failure writes `lastError`, `failureCount`, `nextAttemptAt` and `inspection`, never `payload` or `fetchedAt`.
- A result with a `readerId` is returned only to that person.
- If the reader leaves or is suspended, their personalized results are deleted.

**Indexes**: unique `(teamId, scopeKey)`; `(lastUsedAt)`; `(connectionId)`; `(authorId)`; `(readerId)`.

```text
empty ──fetch ok──> fresh ──interval passes──> due ──fetch ok──> fresh
  └──fetch fails──> error (no rows)             └──fetch fails──> stale (old rows + notice)
any ──unused 30 days, or workspace deleted──> deleted
```

## 6. DataTableRequest (`data_table_requests`)

| Field | Type | Notes |
|---|---|---|
| `type` | enum | `approval` (FR-043) or `transfer` (FR-047) |
| `documentId`, `tableId` | FK / UUID | |
| `requestedById`, `assigneeId` | FK users | |
| `spreadsheetId`, `range` | string | What is being asked for |
| `currentSourceKey` | string(64) | Refuse if the table has changed since |
| `status` | enum | `pending`, `accepted`, `declined`, `canceled`, `expired` |
| `respondedAt` | date, null | |

Only the assignee can accept. Requests expire after 30 days. At most one pending request per document, table and assignee.

## 7. Changes to existing models

| Model | Change |
|---|---|
| `Integration` | `IntegrationService.GoogleSheets`; `AfterDestroy` deletes its authentication and revokes grants |
| `User` | Hooks on suspension, deletion and demotion to guest: delete Google Sheets credentials, revoke grants, delete personalized results, cancel requests, all in the same transaction |
| `Team` | `TeamFlag.DataTables`; `TeamPreference.DataTablesInternalAccess`, default true |
| `Collection` | Deleting a collection removes its id from `collectionIds` |
| `teamPermanentDeleter` | Deletes the five new tables |
| `Notification` | `NotificationEventType.CreateDataTableRequest` |

## 8. Access decision

`DataTableAccess.resolve({ document, attrs, viewer })`. The caller has already checked document or share access. Checks run in this order; the first match wins.

| Condition | Outcome |
|---|---|
| Feature off for the instance or workspace, or workspace suspended | denied: `unavailable` |
| Attributes do not parse, or no source | denied: `not_configured` |
| Connection unknown or in another workspace | denied: `source_unknown` |
| Personalized, and viewer is a share visitor or an export | denied: `personalized` |
| Connection deleted less than 30 days ago, and this table has a grant for it | frozen: `source_removed` |
| Connection deleted, otherwise | denied: `source_removed` |
| Connection not available here and no matching grant | denied: `not_available_here` |
| Sheets with a matching active grant and usable account | allowed |
| Sheets with a matching active grant, account needs reconnecting | frozen: `reconnect_required` |
| Sheets with a grant revoked in the last 30 days (not withdrawn or replaced) | frozen: `reconnect_required` or `needs_owner` |
| Sheets, otherwise | denied: `needs_account` |
| Any other valid source | allowed |

- **allowed**: read the stored result and, subject to trigger rules, fetch.
- **frozen**: read the stored result only. Never fetch, and never update `lastUsedAt`.
- **denied**: no rows, no request, no inspection.
