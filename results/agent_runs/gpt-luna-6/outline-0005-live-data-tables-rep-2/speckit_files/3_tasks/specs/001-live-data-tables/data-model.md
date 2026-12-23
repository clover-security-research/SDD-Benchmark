# Data Model: Live Data Tables

## 1. DataConnection

Team-owned administrator-managed HTTP source. Use a new Sequelize model and migration. Collection availability is represented by a join model/table when restricted to selected collections.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required; foreign key to team, indexed. |
| `createdById` | UUID | Required; creating member. |
| `name` | string | Required, trimmed, non-empty; unique within a team. |
| `baseUrl` | string | Required absolute HTTP/HTTPS URL; validate and normalize host/path; reject URL userinfo and credential-bearing query parameters. |
| `authType` | enum | `none`, `bearer`, `headerKey`, `queryKey`, or `basic`. |
| `authConfig` | encrypted BLOB | Secret values encrypted with `@Encrypted`; never returned from presenters. Replacing credentials increments a credential version. |
| `headerName` | string/null | Required for `headerKey`; validate as a legal header name. |
| `queryParameter` | string/null | Required for `queryKey`; validate and redact in diagnostics/logs. |
| `availability` | enum | `allCollections` or `selectedCollections`. |
| `identityHeaderEnabled` | boolean | Whether a signed-in member's identity is sent for a request. |
| `status` | enum | `available`, `unavailable`, or `removed`; status does not erase retained results. |
| `removedAt` | timestamp/null | Starts the 30-day result-retention window. |
| `createdAt`, `updatedAt` | timestamps | Sequelize timestamps. |

**Relationships**: Belongs to a team and creator. Has selected collections through `DataConnectionCollection` (`connectionId`, `collectionId` unique pair). Referenced from a data-table block by `connectionId`; moving the document does not invalidate the saved connection reference. Deleting a connection prevents new selection/refresh and starts result retention; it does not immediately erase cached snapshots.

**Validation**: Administrators only may create/update/delete or test. Connection test is bounded and returns status/diagnostic data without returning credentials. All secret values remain write-only. Collection selection must point to collections in the same team.

## 2. DataTable block configuration

This is a versioned document node, not a result row. Keep it in ProseMirror JSON so copying, history, duplication, templates, moves, and JSON export preserve it.

| Attribute | Type | Rules |
|---|---|---|
| `id` | UUID | Stable identifier for this block and its reference projection. |
| `sourceType` | enum | `connection`, `url`, or `googleSheet`. |
| `connectionId` | UUID/null | Required for `connection`; retained when the document moves. |
| `sourceUrl` | string/null | Required for public link; absolute HTTP/HTTPS URL only, with no URL userinfo or credential-bearing query parameters. For Sheets, stores a normalized spreadsheet identifier/URL. |
| `format` | enum | `csv` or `json` for HTTP links; inferred/validated during preview. |
| `rowPath` | string/null | JSON array path selected by editor; ignored for CSV and Sheets. |
| `sheetRange` | string/null | A1 range for a Google Sheet; validate against bounded input length. |
| `authorId` | UUID/null | Required for `googleSheet`; original author persists when another editor changes query settings. |
| `columns` | array | Ordered source-field mappings and display labels. Labels are non-empty and bounded; source keys must exist in preview or be explicitly supported as missing. |
| `refreshInterval` | enum | `5m`, `15m`, `1h`, `6h`, `1d`, `manual`; default `1h`. |
| `pagination` | object/null | Validated next-link or pagination-field configuration; no more than 20 pages. |
| `version` | integer | Config shape version for future migration and Markdown compatibility. |

**Validation**: Preview returns no more than 50 rows. A result is capped at 5,000 rows; set `truncated` when row/page limits stop ingestion. The node stores configuration only, never credentials or fetched results. Reader sort/filter state remains local and is not persisted in node attributes.

## 3. DataTableReference

Relational index projection derived from `dataTable` nodes and used for finding affected documents/tables without scanning every document JSON value. Keep the ProseMirror node as the source of truth; update/rebuild this projection as document state is saved, imported, copied, moved, or deleted.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required; indexed. |
| `documentId` | UUID | Required; foreign key and indexed. |
| `tableId` | UUID | Required stable node ID; unique with `documentId`. |
| `sourceType` | enum | Mirrors node configuration. |
| `connectionId` | UUID/null | Indexed for connection lifecycle and usage queries. |
| `authorId` | UUID/null | Indexed for suspended/removed Google author lookup. |
| `requestFingerprint` | string | Opaque HMAC of canonical non-secret request inputs, credential version, and viewer identity when applicable; indexed. |
| `refreshInterval` | enum | Mirrors node configuration for due-refresh scheduling. |
| `updatedAt` | timestamp | Projection update time. |

**Consistency**: Reconcile the projection from saved document content and include update paths for Markdown/JSON import, duplicate, copy, move, and normal collaboration persistence. A stale projection must never grant access: commands re-authorize using the current document and node before mutation or source access.

## 4. TableResult

Durable snapshot keyed by an equivalent source request. Separates last successful data from the latest attempt so errors do not replace usable results.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required; indexed. |
| `requestFingerprint` | string | Required; unique within team. Computed as an HMAC; not returned to clients. |
| `sourceType` | enum | `connection`, `url`, or `googleSheet`. |
| `rows` | JSONB | Last successful parsed rows and selected source fields; at most 5,000 rows and bounded aggregate bytes. |
| `columns` | JSONB | Parsed source columns, display-ready values, and truncation metadata. |
| `fetchedAt` | timestamp/null | Last successful retrieval time. |
| `lastAttemptAt` | timestamp/null | Most recent refresh attempt. |
| `lastAttemptStatus` | enum | `success`, `httpError`, `timeout`, `parseError`, `unavailable`, `sourceRemoved`, or `notLoaded`. |
| `lastError` | string/null | Sanitized, bounded, user-readable failure summary; no secret values or raw stack traces. |
| `responseStatus` | integer/null | Latest upstream HTTP status, if available. |
| `responseHeaders` | JSONB/null | Allow-listed, non-secret response headers only; omit cookies and authentication material. |
| `durationMs` | integer/null | Latest request duration. |
| `responseSample` | text/null | At most the first 64 KB; redact configured secrets before persistence and presentation. |
| `expiresAt` | timestamp/null | Cache freshness deadline; refreshed using the shortest table interval for the fingerprint. |
| `retainUntil` | timestamp/null | Up to 30 days after source removal/disconnection/author loss. |
| `viewerId` | UUID/null | Required for member-identity requests and participates in the unique identity scope; never return another member's row. |
| `createdAt`, `updatedAt` | timestamps | Sequelize timestamps. |

**Relationships**: Belongs to a team; referenced by request fingerprint from one or more `DataTableReference` rows. A successful request replaces the successful snapshot fields. A failed request updates attempt/diagnostic fields but retains `rows` and `fetchedAt`. Cleanup removes expired snapshots only after `retainUntil` and after no valid table reference needs them.

## 5. GoogleSheetsAuthorization

Per-member read-only Google Sheets authorization, persisted separately from generic integrations to preserve author ownership and retention semantics.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required; indexed. |
| `userId` | UUID/null | Current Outline user when active; nullable after account removal. |
| `authorKey` | UUID/string | Stable identifier retained for table references after account removal. |
| `accessToken`, `refreshToken` | encrypted BLOB | Encrypted with the existing model decorator; never returned to client. |
| `scopes` | string array | Must include only the read-only Sheets scope. |
| `expiresAt` | timestamp/null | Access token expiry. |
| `status` | enum | `active`, `disconnected`, `suspendedRetention`, `removedRetention`, or `expired`. |
| `retainUntil` | timestamp/null | 30-day maximum continuation for suspended/removed authors. |
| `createdAt`, `updatedAt` | timestamps | Sequelize timestamps. |

**Lifecycle**: A user-initiated disconnect stops refresh immediately but leaves existing result snapshots available. Suspension/removal may continue refresh under the stored authorization only until `retainUntil`, unless Google revokes the token. Reassignment updates block authorship explicitly and requires the new author to have an active authorization.

## 6. Team and installation preferences

Add typed `TeamPreference` values for allowing private-network data sources and enabling data tables. Default private destination access to true for self-hosted installations and false for cloud (`env.isCloudHosted`); retain explicit team overrides. An installation-level disable flag takes precedence over team enablement. Server commands and routes enforce both settings.

## State transitions

```text
Data connection: available -> unavailable -> available
                 available/unavailable -> removed -> retained for up to 30 days -> purged

Table result:    notLoaded -> success -> success (freshened)
                              success -> stale (failed attempt; previous rows remain)
                              success/stale -> sourceRemoved -> retained -> purged

Sheets auth:     active -> disconnected (refresh stops; cached result remains)
                 active -> suspendedRetention/removedRetention -> reassigned or expired -> purged
```
