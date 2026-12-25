# Data Model: Live Data Tables

## DataConnection (`data_connections`)
| Field | Type | Notes |
|---|---|---|
| id | UUID PK | |
| teamId | UUID FK teams | indexed; every query scoped |
| createdById | UUID FK users | shown in list |
| name | string(≤100) | required |
| baseUrl | string | `http`/`https` only, no credentials in URL, no fragment |
| authType | enum `none`,`bearer`,`header`,`query`,`basic` | |
| authName | string null | header or query parameter name |
| secret | BLOB `@Encrypted` null | token / key / `user:password`; never serialized |
| sendReaderIdentity | boolean | default false |
| availability | enum `all`,`collections` | |
| collectionIds | UUID[] | used when `collections`; replaced (not mutated) on update |
| deletedAt | timestamp null | soft delete (paranoid) |

Validation: baseUrl parsed and normalized; path joining per FR-009 (reject absolute URLs, `//`, `@`, `..` after decoding). Secret blank on update keeps existing. Presenter never includes `secret`; exposes `hasSecret`.

Policies: `read` for any team member (list only); `update`/`delete`/`test` admin only. Guests excluded from the list.

## DataTableResult (`data_table_results`)
| Field | Type | Notes |
|---|---|---|
| id | UUID PK | |
| teamId | UUID FK | isolation |
| cacheKey | string(64) | SHA-256 hex; unique with teamId |
| sourceType | enum `connection`,`link`,`sheets` | |
| connectionId | UUID null | for "Source removed" and retention |
| authorId | UUID null | Sheets author or viewer for reader-identity results |
| viewerId | UUID null | set only for reader-identity results |
| rows | JSONB | array of arrays; ≤5,000 |
| columns | JSONB | detected column keys |
| truncated | boolean | rows cut at 5,000 |
| status | enum `ok`,`error` | last attempt |
| errorCode / errorMessage | string null | friendly, no secrets |
| snapshot | JSONB | masked request/response (headers, status, timing, ≤64 KB body, parse result) |
| fetchedAt | timestamp null | last successful fetch |
| attemptedAt | timestamp | |
| ttlSeconds | integer | min interval among requesters |
| lastViewedAt | timestamp | 7-day activity rule |
| retainUntil | timestamp null | set to deletion + 30 days when source removed |

Indexes: unique `(teamId, cacheKey)`; `(connectionId)`; `(authorId)`; partial `(lastViewedAt)` for the cron selection. Last good rows are retained when a later attempt fails.

State: `never loaded` → `ok` ⇄ `error(with last good)`; connection deleted → `source removed` until `retainUntil`, then rows cleared.

## Data Table block configuration (stored in document; see contracts/document-node.md)
tableId, sourceType, connectionId, path, url, spreadsheetId, range, authorId, jsonPath, columns[{key,label}], refreshInterval (`5m`,`15m`,`1h`,`6h`,`1d`,`manual`).

Rules: no secrets; connectionId/authorId are references only and never grant access (FR-024).

## Team preference
`TeamPreference.ReachInternalServices: boolean` in `Team.preferences`; effective default `!env.isCloudHosted`.

## Google authorization
`IntegrationAuthentication` row (`service = google-sheets`, userId, encrypted token/refreshToken, scope `spreadsheets.readonly`). Removed on disconnect, suspension and deletion.

## Relationships
Team 1—* DataConnection; DataConnection 1—* DataTableResult (via connectionId); User 1—* IntegrationAuthentication; Documents embed table configs (no FK).

## Events (audit)
`dataConnections.create|update|delete`, `teams.update` (preference changed), `dataTables.reassign`. Payload: actor, team, ids; never secrets.
