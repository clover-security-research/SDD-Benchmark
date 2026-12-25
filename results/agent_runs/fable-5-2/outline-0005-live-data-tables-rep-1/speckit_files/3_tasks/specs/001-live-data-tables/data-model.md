# Data Model: Live Data Tables

**Feature**: `001-live-data-tables` | **Date**: 2026-12-24

All new tables use UUID primary keys, `createdAt`/`updatedAt`, and a `teamId` foreign key with `ON DELETE CASCADE`. Sequelize models live in `server/models/`; migrations are generated with `yarn sequelize migration:create`. See [research.md](./research.md) for the reasoning behind each entity.

## 1. DataConnection (`data_connections`)

An admin-managed source in a workspace (spec: Connection).

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | |
| `teamId` | UUID FK teams | Connections are only usable in this workspace (FR-006). |
| `name` | string, 1 to 100 | |
| `baseUrl` | string, max 2,000 | `http` or `https` only; no user-info, no fragment. |
| `authType` | enum `none`, `bearer`, `header`, `query`, `basic` | |
| `authParamName` | string, nullable | Header name (`header`) or query parameter name (`query`). Header name must be a valid token and not one of `Host`, `Content-Length`, `Cookie`, `X-Outline-User-Email`, `X-Outline-User-Id`. |
| `username` | string, nullable | `basic` only. |
| `secret` | BLOB, `@Encrypted`, nullable | Write-only. Never presented, never in event data. Null after deletion. |
| `sendReaderIdentity` | boolean, default false | |
| `allCollections` | boolean, default true | |
| `requestVersion` | integer, default 1 | Incremented when `baseUrl`, `authType`, `authParamName`, `username`, `secret` or `sendReaderIdentity` changes; part of the access key so old results are not reused. |
| `createdById` | UUID FK users | |
| `deletedAt` | date, nullable | Paranoid. Deleted rows are kept (without secret) so that tables can show "Source removed" within the recorded availability. |

**Validation**: a secret is required on create unless `authType` is `none`; an update that changes the host of `baseUrl` must include a new secret (FR-003); `authParamName` required for `header` and `query`; `username` required for `basic`.

**Indexes**: (`teamId`, `deletedAt`).

**Events**: `dataConnections.create`, `dataConnections.update`, `dataConnections.delete` with `{ name }` only.

## 2. DataConnectionCollection (`data_connection_collections`)

Availability of a connection in selected collections.

| Field | Type | Notes |
|---|---|---|
| `connectionId` | UUID FK data_connections, cascade | |
| `collectionId` | UUID FK collections, cascade | Must belong to the same workspace. |

**Indexes**: unique (`connectionId`, `collectionId`); (`collectionId`).

**Rule (FR-007)**: a connection is available to a document when the connection and document share `teamId` and either `allCollections` is true or the document's `collectionId` has a row here. A document without a collection matches only `allCollections`.

## 3. Data table block (ProseMirror node `data_table`, stored in document content)

Not a database table. Part of the document, versioned with it (FR-010). **Every attribute is untrusted input.**

| Attribute | Type | Notes |
|---|---|---|
| `id` | UUID string | Repaired when missing or duplicated. |
| `source` | `connection`, `link`, `sheets` | |
| `connectionId` | UUID string, nullable | `connection` only. |
| `path` | string, max 2,000, nullable | `connection` only; resolved beneath the base address. |
| `url` | string, max 2,000, nullable | `link` only; `http` or `https`. |
| `spreadsheetId` | string, nullable | `sheets` only; `^[A-Za-z0-9_-]{20,100}$`. |
| `range` | string, max 200, nullable | `sheets` only; A1 notation. |
| `authorId` | UUID string, nullable | Display only. Authority comes from DataSheetApproval. |
| `rowsPath` | string, max 200, nullable | Dot path to the list in a JSON response. |
| `columns` | array of `{ key, label }`, max 200 | Selected columns in order; labels max 200 characters. |
| `interval` | integer seconds | Clamped on the server to 300, 900, 3600, 21600, 86400 or 0 (manual); default 3600. |

## 4. DataTable (`data_tables`)

Derived index of blocks that exist in documents. Never used to authorise.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | |
| `teamId` | UUID FK teams | |
| `documentId` | UUID FK documents, cascade | |
| `tableId` | UUID | The block's `id`. |
| `sourceType` | enum | |
| `connectionId` | UUID, nullable | No FK constraint; the block may name anything. |
| `accessKey` | string(64), nullable | Null when no shared result can exist (unavailable, unapproved, reader identity). |
| `intervalSeconds` | integer | Clamped value. |
| `lastViewedAt` | date, nullable | Updated at most once per hour per row. |

**Indexes**: unique (`documentId`, `tableId`); (`accessKey`); (`teamId`, `sourceType`).

**Lifecycle**: upserted on load; reconciled by `DataTablesProcessor` on document update, publish, move, archive, delete, restore; rows of archived or deleted documents are ignored by refresh and removed on permanent delete.

## 5. DataSheetApproval (`data_sheet_approvals`)

Record that a member personally approved reading one spreadsheet and range for one table in one document (spec: Sheets approval).

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | |
| `teamId` | UUID FK teams | |
| `userId` | UUID FK users, cascade | The approving author. |
| `documentId` | UUID FK documents, cascade | |
| `tableId` | UUID | |
| `spreadsheetId` | string | |
| `range` | string | Normalised (trimmed, sheet name case preserved, cell references upper-cased). |
| `revokedAt` | date, nullable | |
| `revokedReason` | enum `disconnect`, `takeover`, `stopped`, `suspended`, `removed`, nullable | |

**Indexes**: unique (`documentId`, `tableId`) where `revokedAt` is null; (`userId`, `revokedAt`); (`teamId`, `revokedReason`).

**State transitions**:

```text
(none) --approveSheet by U, own read ok--> active(U)
active(U) --approveSheet by V--> revoked(takeover) + active(V)
active(U) --U stops table--> revoked(stopped)
active(U) --U disconnects Google--> revoked(disconnect)
active(U) --U suspended / removed--> revoked(suspended | removed)   -> listed under "Needs a new owner"
revoked(*) --approveSheet by V--> active(V) (new row)
```

**Use rule (FR-021)**: a Sheets read happens only when an active row matches the block's `documentId`, `tableId`, `spreadsheetId` and normalised `range`, and `userId` is an active, non-suspended member of the workspace with a Google account link.

**Events**: `dataTables.author_change` with `{ documentId, tableId, previousUserId }`.

## 6. DataTableResult (`data_table_results`)

Latest stored outcome of a request (spec: Table result).

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | |
| `teamId` | UUID FK teams | |
| `accessKey` | string(64) | SHA-256 described in research R6. |
| `sourceType` | enum | |
| `connectionId` | UUID FK data_connections, nullable | |
| `approvalUserId` | UUID FK users, nullable, cascade | Sheets: approving author. |
| `readerId` | UUID FK users, nullable, cascade | Set only for reader-identity connections. |
| `status` | enum `ok`, `error` | Status of the latest attempt. |
| `errorCode` | string, nullable | From a fixed set (`timeout`, `too_large`, `blocked_address`, `too_many_redirects`, `http_status`, `not_tabular`, `rows_not_found`, `google_reconnect`, `google_denied`, …). |
| `attemptedAt` | date | Freshness is measured from here, so failures count (FR-028). |
| `fetchedAt` | date, nullable | Time of the last good result; drives "Updated … ago". |
| `columns` | JSONB string array | All source columns, max 200. |
| `rows` | JSONB array of string arrays | Last good rows, max 5,000. |
| `truncated` | boolean | Rows, pages or bytes were cut. |
| `inspector` | JSONB | Masked request and response record, body sample max 64 KB; contains no credentials. |
| `durationMs`, `byteSize`, `rowCount` | integer | For logging and the inspector. |
| `purgeAt` | date, nullable | Set to 30 days ahead on connection deletion or author offboarding. |

**Indexes**: unique (`teamId`, `accessKey`); (`purgeAt`); (`connectionId`); (`approvalUserId`); (`readerId`).

**Serving rules**: only through a `data_table` block in a document the requester can read (or a share that includes it), after the availability or approval check for that block has passed; non-editors receive only the block's selected columns; `inspector`, `errorCode` detail and the full column list go only to users with `update` on the document; reader-identity rows are looked up by the requester's own `readerId` only.

**Removal**: by the hourly cleanup when `purgeAt` has passed, when no `data_tables` row has viewed the key for 7 days, or with the workspace.

## 7. Google account link (existing models)

- `IntegrationAuthentication` (`authentications`): `service = google-sheets`, `userId`, `teamId`, encrypted `token` and `refreshToken`, `scopes`, `expiresAt`. No schema change.
- `Integration`: `type = linkedAccount`, `service = google-sheets`, `userId`, `authenticationId`, settings `{ google: { email } }` (new optional key on `LinkedAccountIntegrationSettings`).
- New enum value `IntegrationService.GoogleSheets = "google-sheets"` in `shared/types/integrations.ts`.

One link per user per workspace. Removing it revokes the token at Google and ends the user's approvals.

## 8. Workspace data settings (existing `teams.preferences`)

| Preference | Default | Notes |
|---|---|---|
| `TeamPreference.DataTables` | false (beta) | Workspace feature flag (FR-049). |
| `TeamPreference.DataTablesInternalServices` | false | **Reach internal services**; ignored and unsettable when `env.isCloudHosted` (FR-036). |

Instance switch: `DATA_TABLES_ENABLED` environment variable, default true.

## 9. Short-lived state (Redis ephemeral client)

| Key | Purpose | Lifetime |
|---|---|---|
| fetch lock per access key (`MutexLock`) | One request per expired result | Up to 90 seconds |
| preview inspector per user and table draft | Inspector in the insert dialog; never visible to other users | 10 minutes |
| preview and refresh limiter per user | 20 per minute (FR-032) | 1 minute window |
| Sheets OAuth state nonce (cookie plus state) | CSRF protection for the consent flow | Flow duration |

## Relationships

```text
Team 1─* DataConnection 1─* DataConnectionCollection *─1 Collection
Document 1─* DataTable (index of data_table blocks)
Document 1─* DataSheetApproval *─1 User
DataTable *─0..1 DataTableResult (by teamId + accessKey)
DataTableResult *─0..1 DataConnection | User (approval author) | User (reader)
User 1─0..1 Integration(linkedAccount, google-sheets) 1─1 IntegrationAuthentication
```
