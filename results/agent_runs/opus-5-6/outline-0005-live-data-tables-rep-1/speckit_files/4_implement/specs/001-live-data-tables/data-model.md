# Data Model: Live Data Tables

Reasons for these choices are in [research.md](./research.md). All tables have `id` (UUID), `createdAt` and `updatedAt`. Foreign keys to `teams` and `documents` cascade on delete. `teamPermanentDeleter` must also delete rows from the new tables.

Templates are rows in the `documents` table, so `documentId` covers both documents and templates.

```text
Team ─┬─ DataConnection ─┐
      │                  ├─ DataTableGrant ── Document ── DataTable (index)
      │  User (author) ──┘                                     │ sourceKey
      │                                                        ▼
      └──────────────────────────────────────────────── DataTableResult (+ userId for identity)
Document ── DataTableRequest ── User (requester, recipient)
User ── Integration (linkedAccount, googlesheets) ── IntegrationAuthentication
```

## DataConnection (`data_connections`)

Paranoid model. Spec entity: Data connection.

| Field | Type | Rules |
| --- | --- | --- |
| `teamId`, `createdById` | UUID | The creator can leave without affecting the connection (FR-048) |
| `name` | string | 1–100 characters |
| `baseUrl` | string | `http` or `https`; no user info, query or fragment; stored without a trailing slash |
| `authType` | enum | `none`, `bearer`, `header`, `query`, `basic` |
| `authName` | string, null | Header or parameter name; required for `header` and `query`. Rejects `Host`, `Cookie`, `Content-Length`, connection headers, and `X-Outline-User-*` |
| `username` | string, null | Required for `basic` |
| `secret` | BLOB, `@Encrypted`, `@SkipChangeset` | Never presented; only `hasSecret` is |
| `sendIdentity` | boolean | Default `false` |
| `internalConfirmedAt`, `internalConfirmedById` | date, UUID, null | Cleared when the origin changes |
| `collectionIds` | UUID[], null | `null` means all collections. Drafts outside a collection and workspace templates can use only `null` |
| `settingsVersion` | integer | Increases when `baseUrl`, any sign-in field, `secret` or `sendIdentity` changes |
| `deletedAt` | date, null | `secret` is erased in the same update |

Index: (`teamId`, `deletedAt`).

A change of scheme, host or port requires a new secret in the same request, for both update and test. The check and the update run under a `NO_KEY_UPDATE` row lock.

## DataTableGrant (`data_table_grants`)

Spec entity: Source authorization. The only record that permits a fetch from a connection or Google account.

| Field | Type | Rules |
| --- | --- | --- |
| `teamId`, `documentId` | UUID | |
| `type` | enum | `connection`, `googleSheets` |
| `connectionId`, `path` | UUID, text | For `connection`. The path is normalized |
| `authorId` | UUID | For `googleSheets`; always the person who approved |
| `googleAccountId` | string | Google's stable subject id |
| `spreadsheetId`, `sheetId`, `range` | string, integer, JSONB | `range` is `{startRow, endRow, startColumn, endColumn}`; an end can be `null` for an open range |
| `restriction` | JSONB, null | `{rowPath, columnKeys}` for copies made by someone who could not edit the original |
| `grantedById` | UUID | |
| `copiedFromId` | UUID, null | Set null on delete |
| `revokedAt`, `revokedById` | date, UUID, null | Set when the author withdraws |

Indexes: (`documentId`), (`connectionId`), (`authorId`, `revokedAt`).

A grant covers a table when the document, type and source match, and:

- **connection**: the path is equal;
- **Sheets**: author, spreadsheet and sheet are equal, and the table's range is inside the grant's range;
- **restricted**: the row list matches and every column is in `columnKeys`.

One grant must cover the whole table; grants are not combined. If a restricted and an unrestricted grant both match, the unrestricted one applies.

| Need | Grant state |
| --- | --- |
| Fetch from a connection | Not revoked, connection not deleted |
| Fetch from Sheets | Not revoked, author active and still a member or admin, same Google account linked |
| Show a stored result | A covering grant, including one revoked or cut off less than 30 days ago |

Copies made from a grant are listed for the author separately. Withdrawing one does not withdraw the others, and the settings page offers "withdraw all for this sheet".

## DataTable (`data_tables`)

An index of the tables in saved documents. Built from content, and **never used to grant access**.

| Field | Type | Rules |
| --- | --- | --- |
| `teamId`, `documentId` | UUID | |
| `tableId`, `occurrence` | string, integer | Unique with `documentId` |
| `sourceType`, `sourceKey` | enum, string | See [Result identity](#result-identity) |
| `connectionId`, `authorId` | UUID, null | For usage counts and Needs a new owner |
| `config` | JSONB | Copy of the node's settings, to prepare projections after a fetch |
| `interval` | integer, null | Minutes; `null` for manual only |
| `lastViewedAt` | date, null | Written at most once an hour, for signed-in and share views, not revisions |

Indexes: (`sourceKey`), (`authorId`), (`connectionId`), (`lastViewedAt`).

Written by `DataTablesProcessor` on document and template changes, and by `load` when an entry is missing or out of date. Each sync replaces the document's rows in one transaction.

## DataTableResult (`data_table_results`)

Spec entities: Table result and Request record.

| Field | Type | Rules |
| --- | --- | --- |
| `teamId` | UUID | |
| `sourceKey`, `accessVersion` | string, integer | |
| `userId` | UUID, null | Set only for identity connections; cascades on delete |
| `request` | JSONB | Source selection needed to fetch. No secrets, email or base URL |
| `payload` | BYTEA, null | Gzip of the redacted, merged pages. Left out of default queries |
| `truncatedReason` | enum, null | `rows`, `pages`, `nextLink` |
| `fetchedAt`, `expiresAt` | date, null | Of the last **good** result |
| `lastAttemptAt`, `retryAfter` | date, null | |
| `errorCode`, `errorAt` | enum, date, null | Cleared on success |
| `lastRequest` | JSONB, null | Redacted request record, at most 64 KB of body |
| `unavailableAt` | date, null | When the source was deleted, withdrawn or disconnected, or the author lost access to the sheet |
| `unusedAt` | date, null | When no table referred to it |

Unique: (`sourceKey`, `accessVersion`) where `userId` is null, and (`sourceKey`, `accessVersion`, `userId`) where it is not. Index: (`expiresAt`).

### Result identity

`sourceKey` is a SHA-256 of a JSON array, always starting with the team id and type:

- connection: connection id, normalized path
- link: normalized URL
- Sheets: Google account id, spreadsheet id, sheet id, range

### States

```text
(none) ──demand──► pending ──success──► fresh ──expiresAt──► stale
                      │                   ▲                    │
                      └──failure──► failed (no rows)           │
                                          │◄─────success───────┤
                                          └─► stale + error ◄──┘ failure: rows and fetchedAt kept
any with rows ──source unavailable──► frozen ──30 days──► deleted
any ──no table uses it──► unused ──30 days──► deleted
```

- A failure writes only the error, attempt and request fields (FR-037).
- `expiresAt` is `fetchedAt` plus the shortest scheduled interval among the tables using the result, and is recalculated when the index changes. With only manual tables it is `null` and the result does not expire.
- `load` enforces the 30 days itself; it does not rely on the cleanup task having run.
- Before saving, the task checks that the connection version or grant is still valid, and discards the result otherwise.

## DataTableRequest (`data_table_requests`)

A request for someone to approve a new range or become the author. Modelled on `AccessRequest`.

| Field | Type | Rules |
| --- | --- | --- |
| `teamId`, `documentId` | UUID | |
| `tableId`, `occurrence` | string, integer | |
| `type` | enum | `approve`, `takeOver` |
| `requestedById`, `recipientId` | UUID | |
| `currentSource`, `proposedSource` | JSONB | |
| `status` | enum | `pending`, `accepted`, `declined`, `cancelled` |
| `respondedAt` | date, null | |

Only the recipient can accept. Accepting, in one transaction with a row lock:

1. Checks that the table's source still equals `currentSource`; otherwise the request is cancelled.
2. Checks that the requester, or the recipient for `takeOver`, can still update the document.
3. Creates the recipient's grant.
4. Writes `proposedSource` to the node with `dataTableSourceUpdater`.

Until then the document is unchanged and the existing table keeps working (FR-042).

`Notification` gains a nullable `dataTableRequestId`, and `NotificationEventType` gains `RequestDataTableSource`.

## Google account link (existing models)

`Integration` with `type: linkedAccount`, `service: googlesheets` and `settings.googlesheets.account {id, email}`, plus `IntegrationAuthentication` for tokens. One per user: reconnecting replaces it.

## Changes to existing models

| Model | Change |
| --- | --- |
| `Team` | `ReachInternalServices` preference with a hosting-dependent default; `TeamFlag.DataTables` |
| `User` | Hooks that delete the Sheets link on suspension, deletion or demotion below member |
| `Notification` | `dataTableRequestId` |

## Audit events

Written with `createWithCtx`, `updateWithCtx` or `destroyWithCtx`, and added to `EventHelper.AUDIT_EVENTS`:

`dataConnections.create`, `dataConnections.update`, `dataConnections.delete`, `dataTableGrants.create`, `dataTableGrants.revoke`, `dataTables.author_changed`. Reach internal services is covered by `teams.update`.

Event data holds ids, field names and type. It must not include secrets, usernames, paths or query strings.
