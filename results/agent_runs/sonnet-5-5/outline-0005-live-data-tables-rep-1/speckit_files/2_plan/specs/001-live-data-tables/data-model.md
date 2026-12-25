# Data Model: Live Data Tables

## DataConnection (`data_connections`)
| Field | Type | Notes |
|---|---|---|
| id | uuid PK | |
| teamId | uuid FK teams | indexed; all queries scoped by team |
| createdById | uuid FK users | |
| name | string(≤100) | required, unique per team (case-insensitive) |
| baseUrl | string | http/https only; no credentials in URL; validated on save |
| authType | enum `none \| bearer \| header \| query \| basic` | |
| authName | string null | header or query parameter name (for `header`/`query`) |
| username | string null | for `basic` |
| secret | blob null, `@Encrypted` | token/key/password; write-only, never serialized |
| sendReaderIdentity | boolean | adds `X-Outline-User-Email`, `X-Outline-User-Id` |
| availability | enum `all \| collections` | |
| collectionIds | uuid[] | replaced (not mutated) on update; used when `collections` |
| deletedAt | timestamp null | soft delete; drives "Source removed" and 30-day retention |

Validation: baseUrl scheme and host checked against FR-025/026 at test/save time (non-fatal for save, fatal for test); `authName` required for header/query; `username` required for basic.

## DataTableBinding (`data_table_bindings`)
Server-side record that a block was validated (R2).
| Field | Type | Notes |
|---|---|---|
| id | uuid PK | |
| teamId, documentId | uuid | unique `(documentId, blockId)` |
| blockId | string | the node's stable id |
| sourceType | enum `connection \| link \| sheets` | |
| connectionId | uuid null | |
| cacheKey | string | key into results for this config |
| configHash | string | hash of source-defining attrs (source, connection, path/link, spreadsheet, range, array path) |
| authorId | uuid null | Google author for `sheets` |
| authorizedById | uuid | user who authorized |
| lastViewedAt | timestamp null | throttled updates; drives 7-day background refresh |

Lifecycle: created/updated by `dataTables.authorize`; copied on duplicate/template/import; deleted when the document is permanently deleted or the block no longer exists (swept by refresh task). Never mutated by moves or revision restore.

## DataTableResult (`data_table_results`)
| Field | Type | Notes |
|---|---|---|
| id | uuid PK | |
| teamId | uuid | unique `(teamId, cacheKey)` |
| cacheKey | string | see research R3 |
| authContext | string | `none \| connection \| google:<id> \| reader:<id>` |
| columns | jsonb | `[{key, label?}]` as parsed |
| rows | jsonb | ≤ 5,000 rows; replaced wholesale |
| truncated | boolean | row/page limit hit |
| status | enum `ok \| error` | last attempt outcome |
| errorCode | string null | e.g. `address_not_allowed`, `timeout`, `too_large`, `parse_error`, `auth_expired` |
| fetchedAt | timestamp | last success |
| attemptedAt | timestamp | last attempt |
| expiresAt | timestamp | indexed for the refresh task |
| refreshIntervalSeconds | integer null | shortest among bindings; null = manual only |
| snapshot | jsonb | redacted inspector snapshot (request, response meta, ≤64 KB body, parse result) |
| sourceRemovedAt | timestamp null | set when the connection is deleted; rows purged after 30 days |

Index: `(expiresAt)` partial where interval not null; `(teamId, cacheKey)` unique.

## Block (document node `data_table`, not a table)
See [contracts/editor-node.md](./contracts/editor-node.md). Attrs: `id`, `source`, `connectionId`, `path`, `link`, `spreadsheetId`, `range`, `arrayPath`, `authorId`, `columns[{key,label}]`, `refreshInterval`.

## Google authorization
Reuses `IntegrationAuthentication` (`service = google-sheets`, `userId`, encrypted `token`/`refreshToken`, `scopes`, `expiresAt`). Deleted on disconnect, suspension, or removal.

## Team preferences
- `TeamPreference.DataTables` (rollout flag, default false until GA).
- `TeamPreference.DataTablesInternalServices` (default true on self-hosted, ignored on cloud).

## State transitions
Result: `none → ok (fetch) → ok (refresh) | error (keeps last rows, attemptedAt advances) → ok`; connection deleted → `sourceRemovedAt` set, no fetches, rows purged at +30 days.
Binding: `authorized → (config changed) re-authorized`; pasted block: `no binding → needs setup → authorized`.
