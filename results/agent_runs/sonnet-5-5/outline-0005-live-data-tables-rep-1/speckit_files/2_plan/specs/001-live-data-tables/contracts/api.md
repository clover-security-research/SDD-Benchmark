# API Contract: Live Data Tables

RPC style, `POST /api/<resource>.<method>`, JSON bodies validated by Zod schemas, presenters for responses. Secrets never appear in any response.

## dataConnections
| Endpoint | Auth | Request | Response |
|---|---|---|---|
| `dataConnections.list` | any member | pagination | `data: DataConnection[]` (name, authType, createdBy, availability, collectionIds; no secret/baseUrl for non-admins) + `policies` |
| `dataConnections.info` | admin | `id` | `DataConnection` (adds baseUrl, authName, username, `hasSecret: boolean`) |
| `dataConnections.create` | admin | `name, baseUrl, authType, authName?, username?, secret?, sendReaderIdentity, availability, collectionIds?` | `DataConnection` |
| `dataConnections.update` | admin | `id` + any field; `secret` replaces only when present | `DataConnection` |
| `dataConnections.delete` | admin | `id` | `{success}`; tables become "Source removed" |
| `dataConnections.test` | admin | `id` or unsaved config | `{status, ok, errorCode?}` (GET base URL, same SSRF rules) |
| `dataConnections.available` | editor | `documentId` | connections offered in that document's collection |

## dataTables
| Endpoint | Auth | Request | Response |
|---|---|---|---|
| `dataTables.preview` | document `update` | source config (unsaved), `columns?` | first 50 rows, columns, `truncated`, snapshot (redacted), or error + snapshot |
| `dataTables.authorize` | document `update` | `documentId, blockId`, source config | `{binding}`; checks connection availability for the document's collection, resolves `authorId` per FR-032 |
| `dataTables.result` | document `read`, or `shareId` for public shares | `documentId, blockId, shareId?` | `{rows (selected columns only), columns, fetchedAt, truncated, state: ok\|stale\|error\|notLoaded\|sourceRemoved\|needsSetup\|needsReconnect\|reader-specific\|unavailable}`; never fetches for shares |
| `dataTables.refresh` | document `update`; 20/min/user + per-source cooldown | `documentId, blockId` | same as result + `cooldown?` |
| `dataTables.inspect` | document `update` | `documentId, blockId` or preview id | redacted snapshot + `curl` string |
| `dataTables.needsOwner` | admin | pagination | affected bindings (document, title, author) |
| `dataTables.reassign` | admin | `bindingIds[], userId` | `{updated}`; target must have Google connected |
| `dataTables.download` | document `download` | `documentId, blockId` | CSV of displayed columns |

## googleSheets (plugin)
| Endpoint | Auth | Notes |
|---|---|---|
| `GET /auth/googlesheets` → callback | member | OAuth consent, read-only scope; stores encrypted tokens |
| `googleSheets.status` | member | `{connected}` |
| `googleSheets.disconnect` | member | deletes own authorization |
| `googleSheets.ranges` | editor | validates spreadsheet link and returns sheet titles for the picker |

## Errors
Use `server/errors.ts` classes (`ValidationError`, `AuthorizationError`, `NotFoundError`). Refused addresses return a `ValidationError` with a user-facing explanation (FR-029). Reader-facing errors never include source error text.

## Events (audit)
`dataConnections.create|update|delete`, and a team-preference-change event for the internal-services setting; payloads contain ids and actor only.
