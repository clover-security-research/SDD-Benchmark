# Data Model: Live Data Tables

## 1. ProseMirror `dataTable` node (authoritative configuration)

A block node in `shared/editor/nodes/` stores the settings necessary to reproduce a live table. Attributes are versioned for future migration and do not contain secrets, cache keys or row results.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Required; unique within document content and regenerated for copied/duplicated blocks that would collide. Used with `documentId` for result authorization/lookups. |
| `version` | integer | Required; current value `1`. |
| `sourceType` | `connection \| url \| googleSheets` | Required. |
| `connectionId` | UUID or null | Required only for `connection`; workspace connection must be available to the document's current collection when inserted. Existing references remain readable after moves. |
| `url` | absolute HTTP(S) URL or null | Required only for public URL source; must not include embedded credentials. |
| `path` | string | Optional connection-relative path/query; append to base URL without allowing host/protocol replacement. |
| `sheetId` | string or null | Required only for Sheets; parsed from an accepted Google Sheets URL. |
| `range` | A1 range string or null | Required for Sheets; validated and bounded by the Sheets API. |
| `jsonPath` | string or null | Selects the JSON array to parse; null means response itself is an array. |
| `columns` | ordered array of `{ key, label }` | Nonempty; keys refer to source properties or CSV header names; labels are document display names. Duplicate keys/labels are allowed only if UI and CSV export preserve column order and meaning. |
| `refreshInterval` | `5m \| 15m \| 1h \| 6h \| 1d \| manual` | Required; default `1h`. |
| `authorUserId` | UUID or null | Required for Sheets; identifies the member linked-account integration whose token authorizes reads. Null for HTTP sources. |

**Relationships**: The node belongs to document content and is captured in document revisions. `DataTableUse` rows are derived from current document content and keyed by `(documentId, nodeId)`.

**Validation**: Parse node content with the shared ProseMirror schema. Validate source-specific required fields, allowed refresh values, URL syntax, table row/column limits and that any referenced connection/author belongs to the same workspace. Reject private or disallowed addresses before issuing requests.

## 2. `DataConnection` (PostgreSQL)

A workspace-managed HTTP connection. Follow the existing Sequelize model and migration conventions.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required; cascade with workspace deletion. |
| `name` | string | Required, workspace-unique, non-secret display name. |
| `baseUrl` | string | Required absolute HTTP(S) URL, validated against current workspace network policy on save and on each request. |
| `authType` | enum | `none`, `bearer`, `headerKey`, `queryKey`, `basic`. |
| `authConfig` | encrypted JSON/blob | Secret-bearing values encrypted at rest; no presenter returns this field. Replace-only API behavior; never read back. |
| `creatorId` | UUID | Required member reference; preserve attribution if creator is removed according to existing soft-delete conventions. |
| `collectionIds` | UUID array or relation table | Empty means all collections; otherwise offered only to listed collections. Prefer a join table with FK/indexes to preserve integrity. |
| `includeReaderIdentity` | boolean | Defaults false; when true attach authenticated reader email and Outline user ID to request and cache key. Anonymous readers never receive a personalized result. |
| `deletedAt` | timestamp nullable | Soft-delete connection; mark referenced uses/results as removed and retain cached result for 30 days. |
| timestamps | dates | Standard model timestamps. |

**Relationships**: Belongs to `Team` and creator `User`; has collection availability rows; referenced by data-table node configuration and `DataTableUse`.

**Validation and authorization**: Admin-only create/test/edit/delete and secret replacement. All members can list safe metadata. A saved connection remains usable by an existing table following a collection move, but is hidden from new insert options if unavailable in the destination.

## 3. `DataTableUse` (derived PostgreSQL index)

An index of active table blocks used for refresh scheduling, result refcounting, and administrator ownership/source-reassignment views.

| Field | Type | Rules |
|---|---|---|
| `teamId` | UUID | Required workspace boundary. |
| `documentId` | UUID | Required; indexed; delete with document. |
| `nodeId` | string | Stable ProseMirror node identifier; unique with `documentId`. |
| `sourceType` | enum | Same source types as the node. |
| `sourceId` | UUID/string | Connection ID, canonical public URL identity, or Sheets spreadsheet identity. |
| `authorUserId` | UUID nullable | Set for Sheets; indexed for owner reassignment. |
| `resultKey` | string | Required cache identity, including reader context class; indexed. |
| `refreshIntervalSeconds` | integer nullable | Null for manual-only; otherwise one of the approved periods. |
| `collectionId` | UUID nullable | Current containing collection for availability and policy checks. |
| `active` | boolean | False when node is removed or source no longer valid; maintain transactionally with saved document updates. |
| timestamps | dates | Standard timestamps. |

**Consistency**: Rebuild or upsert uses from the saved ProseMirror content inside the document transaction/save workflow. Reconcile on copy, duplicate, template creation, move, restore, and deletion. The document node remains authoritative if index reconciliation is retried.

## 4. `DataTableResult` (PostgreSQL cache/result)

The latest result for one canonical source request and reader context. Store parsed source rows and sanitized diagnostic metadata. Apply each block’s selected columns and labels when presenting its result, so tables with different display mappings can share one source fetch.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required workspace boundary. |
| `resultKey` | string | Unique with `teamId`; SHA-256 or equivalent digest, never raw secrets or access tokens. |
| `sourceType` | enum | Used for diagnostics and lifecycle handling. |
| `sourceId` | UUID/string nullable | Null for public URLs where raw source need not be duplicated. |
| `readerContextHash` | string nullable | Hash of the member identity for personalized sources; no cross-member reads. Null for non-personalized results. |
| `rows` | JSONB | Parsed source rows, capped at 5,000 and response/body size limits. |
| `sourceColumns` | JSONB | Source header/property metadata needed to validate and project block-specific columns. |
| `fetchedAt` | timestamp nullable | Last successful retrieval. |
| `nextRefreshAt` | timestamp nullable | Scheduled using shortest active interval among uses of the result key; null if manual only. |
| `status` | enum | `empty`, `ready`, `stale`, `error`, `sourceRemoved`, `ownerReconnectRequired`, `ownerTransition`. |
| `errorCode` | string nullable | Stable actionable category; no secrets or unfiltered upstream error text. |
| `inspector` | JSONB | Sanitized method/URL/header names and safe values, response status/headers/timing, first 64 KiB excerpt, and parse outcome. Mask authorization, API key and cookie values before persistence. |
| `truncated` | boolean | Indicates row/page cap. |
| `expiresAt` | timestamp nullable | 30 days after source removal or owner transition expiry, subject to applicable status. |
| timestamps | dates | Standard timestamps. |

**Relationships**: Referenced by many `DataTableUse` records through `resultKey`; belongs to workspace. Do not attach results to document content or expose personalized rows to share context.

**State transitions**: `empty → ready` on successful first load; `ready → ready` with replacement rows on successful refresh; `ready → stale` on a failed refresh while retaining rows and recording error; missing rows remain `empty` after failed first load; source deletion produces `sourceRemoved` and starts 30-day retention; Google unlink produces `ownerReconnectRequired`; suspension/removal creates `ownerTransition` until reassignment or 30-day expiry.

## 5. Google Sheets linked account

Reuse `Integration` / `IntegrationAuthentication` and the linked-account policy with a dedicated Google Sheets service/scopes. OAuth access and refresh tokens remain encrypted in existing authentication fields and are never returned in API responses. The table stores the author reference, sheet ID and range only. A refresh uses the author's credentials after token refresh; missing/revoked auth makes the result reconnect-required but leaves the last result available. Admin reassignment updates the author reference and derived use rows explicitly.

## 6. Workspace and instance settings

Add workspace preferences for feature availability and private-network source access, validated in team update schemas and presented only to authorized workspace admins as applicable. Derive private-network default from hosting mode: enabled on self-hosted, disabled on cloud. Add an instance-wide `ENABLE_DATA_TABLES` setting; effective feature access is disabled if either instance or workspace switch is off. The existing private IP allowlist remains an additional outbound boundary.
