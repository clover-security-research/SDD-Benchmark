# API Contract: Live Data Tables

**Feature**: `001-live-data-tables` | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

All endpoints follow Outline's RPC conventions: `POST /api/<namespace>.<method>`, a JSON body validated by a zod schema in `schema.ts` with the `validate` middleware, responses `{ data, policies?, pagination? }` and errors from `server/errors.ts`. Routes are thin and delegate to commands and model methods.

**Common gating**: unless noted, every route returns `ValidationError("Data tables are not enabled")` (400) when `env.DATA_TABLES_ENABLED` is false or the team's `TeamPreference.DataTables` is false.

---

## dataConnections (`server/routes/api/dataConnections/`)

### `dataConnections.list`
- **Auth**: authenticated (`AuthenticationType.APP` or API). Requires `listDataConnections` on the actor's `Team`: members and admins pass, and guests and viewers are denied (FR-003).
- **Body**: `{ offset?, limit? }` (pagination middleware).
- **200**: `data: DataConnectionPublic[]`, and admins also get `policies`.

```text
DataConnectionPublic {
  id, name, authType, availableInAll, collectionIds, sendReaderIdentity,
  createdBy: { id, name, avatarUrl }, createdAt, updatedAt
  // admin-only fields (included only when actor can "read" the connection):
  baseUrl?, authName?, hasSecret?
}
```

- **Never** includes `secret` (FR-002).

### `dataConnections.info`
- **Auth**: `read` on the connection (admin of its team). **Body**: `{ id }`. **200**: `DataConnectionPublic` with admin fields. **403/404** otherwise.

### `dataConnections.create`
- **Auth**: `createDataConnection` on the team (admin). Session only (`AuthenticationType.APP`), because API keys must not manage credentials (same reasoning as the `AGENTS.md` login-credential rule).
- **Body**:

```text
{
  name: string(1..255),
  baseUrl: string(url, http|https, no userinfo/fragment),
  authType: "none"|"bearer"|"header"|"query"|"basic",
  authName?: string(1..255),     // required for header|query|basic
  secret?: string(1..4096),      // required unless authType=none
  sendReaderIdentity?: boolean = false,
  availableInAll?: boolean = true,
  collectionIds?: uuid[]         // required non-empty when availableInAll=false; each must be in team
}
```

- **200**: `DataConnectionPublic`. **Event**: `dataConnections.create`.

### `dataConnections.update`
- **Auth**: `update` (admin). **Body**: `{ id, ...partial create fields }`. Omitting `secret` keeps it, and a string replaces it. A secret can never be read back (FR-002). Changing `authType` to a type that requires a secret also requires `secret`.
- **200**: `DataConnectionPublic`. **Event**: `dataConnections.update` with `{ changes: string[], secretReplaced: boolean }`.

### `dataConnections.delete`
- **Auth**: `delete` (admin). **Body**: `{ id }`. It soft-deletes the connection. Tables show "Source removed" with the last result for 30 days (FR-006). **Event**: `dataConnections.delete`.

### `dataConnections.test`
- **Auth**: `test` (admin), with the `rateLimiter(TwentyPerMinute)` middleware.
- **Body**: `{ id }` **or** an unsaved draft `{ baseUrl, authType, authName?, secret?, useStoredSecretOf?: uuid }`.
- **Behaviour**: sends a GET to `baseUrl` through `DataFetcher` with the same network rules as table fetches (FR-004). No body is stored.
- **200**: `{ status: number | null, statusText, durationMs, error?: { code, message } }`.

---

## dataTables (`server/routes/api/dataTables/`)

### `dataTables.preview`
- **Auth**: `update` on the document, with `rateLimiter(TwentyPerMinute)` (FR-046). The connection must be `isAvailableIn(document.collectionId)` (FR-018/FR-019). For Sheets, the actor must have a connected Google Sheets integration (the preview uses the **actor's** account).
- **Body**: `{ documentId, config: DataTableConfig }`. `DataTableConfig` holds the node attrs without `id` and `authorId` ([editor-node.md](./editor-node.md)).
- **200**:

```text
{
  status: "ok" | "error",
  columns: string[],
  rows: Row[],              // first 50 only
  rowCount: number,         // rows parsed, capped at 5000
  truncated: boolean,
  candidates: string[],     // JSON array paths for the picker
  error?: { code, message },
  snapshot: RequestSnapshot // masked; for the insert-dialog inspector
}
```

- **Never** persists a result (FR-047).

### `dataTables.results`
- **Auth**: either
  - (a) authenticated with `read` on `documentId`, or
  - (b) unauthenticated or authenticated with `shareId`. The route calls `loadPublicShare({ id: shareId, documentId, teamId })`, which must succeed (FR-032).
- **Rate limit**: `rateLimiter(OneHundredPerMinute)`. Fetches triggered by the call also consume per-user and per-key buckets ([research R16](../research.md#r16-rate-limiting)).
- **Body**: `{ documentId: uuid|urlId, shareId?: string, tableIds: string[1..50] }`. After loading, the server uses `document.id` (canonical UUID) for all further queries.
- **Behaviour**:
  1. Load the document content and locate each `tableId`. Unknown ids get `{ status: "not_found" }`.
  2. Resolve the source. Connections are resolved in-team with `paranoid: false`. A connection that is deleted or in another team gives `source_removed`. Availability is checked against the current collection, giving `not_available` (FR-019). Sheets authorizations are checked as in data-model §5.
  3. Compute the key (with `readerId` for personalized tables if signed in) and read the result from Redis, falling back to Postgres.
  4. Fetches are scheduled only if all of these hold: the caller is signed in and not on a share, the result is missing or stale, the source is usable, the per-user and per-key buckets allow it, and the feature is enabled. Shares and exports never fetch (FR-030).
  5. Upsert usages (throttled `lastViewedAt`).
- **200**: `data: Record<tableId, DataTableResultPublic>`

```text
DataTableResultPublic {
  status: "ok" | "pending" | "empty" | "error" | "source_removed" | "not_available"
        | "needs_authorization" | "reconnect_google" | "needs_new_owner"
        | "personalized_signin_required" | "disabled" | "invalid" | "not_found",
  columns: Array<{ key, label }>,   // visible columns only, labels applied
  rows: Row[],                       // projected to visible columns; [] when none
  truncated: boolean,
  fetchedAt: string | null,          // "Updated N minutes ago" (FR-023), shown to all incl. share visitors
  stale: boolean,
  // editor-only (present only when caller can "update" the document and not via share):
  error?: { code, message },
  canInspect?: boolean
}
```

- Personalized tables through a share return `personalized_signin_required` with no rows (US6-AS3). Hidden columns are never sent.

### `dataTables.refresh`
- **Auth**: `update` on the document, with `rateLimiter(TwentyPerMinute)`. **Body**: `{ documentId, tableId }`.
- **Behaviour**: "Refresh now". It bypasses freshness, takes the single-flight lock, fetches **inline** with a 15 s timeout per request, and upserts the result. When the lock is held by another fetch, it waits up to 20 s for that fetch's result.
- **200**: `DataTableResultPublic` with the editor fields.

### `dataTables.inspect`
- **Auth**: `update` on the document (FR-033). Viewers, guests and share visitors get 403.
- **Body**: `{ documentId, tableId }`.
- **200**: `{ snapshot: RequestSnapshot | null, fetchedAt, attemptedAt }`. For personalized tables, it returns only the snapshot under the **caller's** reader key (FR-036, US7-AS3).

### `dataTables.authorize`
- **Auth**: `update` on the document. The actor must have a connected Google Sheets integration. Otherwise the call returns `ValidationError` with code `google_not_connected`, and the client prompts to connect (US5-AS2).
- **Body**: `{ documentId, tableId }`. The spreadsheet and range are read from the block in the **stored** content, not from the request.
- **Behaviour**: upserts `DataTableSheetAuthorization` for `(document.id, tableId)` with the actor and sets the block's `authorId` to the actor through the collaborative updater under a row lock. The result is refreshed after commit (non-fatal scheduling).
- **200**: `DataTableResultPublic`.

### `dataTables.needsOwner`
- **Auth**: admin of the team. **Body**: pagination.
- **200**: `data: Array<{ authorizationId, document: { id, title, url }, tableId, previousOwner: { id, name }, spreadsheetId, range, since }>`.

### `dataTables.reassign`
- **Auth**: admin. Session only.
- **Body**: `{ authorizationIds: uuid[1..500], userId: uuid }`.
- **Behaviour**: the target must be an active member of the team with a connected Google Sheets integration. Otherwise the call returns `ValidationError` with code `target_not_connected`. In one transaction per document, it replaces the authorizations and sets `authorId` in each block. It then notifies the target (`DataTablesReassigned`) from `afterCommit` (FR-043).
- **200**: `{ reassigned: number }`.

---

## Google Sheets account (`plugins/google/server/api/googleSheets.ts`)

- `GET /auth/google.sheets` starts OAuth with the scopes `openid email https://www.googleapis.com/auth/spreadsheets.readonly`, `access_type=offline`, `prompt=consent` and a signed state that contains `userId` and `teamId`.
- `GET /auth/google.sheets.callback` exchanges the code, upserts `Integration(google-sheets, LinkedAccount, userId)` and its `IntegrationAuthentication`, then redirects to `/settings/integrations/google-sheets`.
- Disconnecting uses the existing `integrations.delete` with `id` (the owner only, by the existing integration policy).
- These routes are registered only when `GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET` are set and `DATA_TABLES_ENABLED` is true.

---

## Team preferences (existing `teams.update`)

- `preferences.dataTables: boolean` and `preferences.dataReachInternal: boolean` are admin only, which `teams.update` already enforces. Changes are recorded in the existing `teams.update` event (FR-005).

## Cron (existing `server/routes/api/cron/cron.ts`)

- New period `five-minutes`: `POST /api/cron.five-minutes` with `token = UTILS_SECRET`. It schedules `RefreshDataTablesTask`.

## Error codes (stable `errorCode` strings returned in `error.code`)

`timeout`, `too_large`, `blocked_address`, `path_outside_base`, `too_many_redirects`, `http_error`, `parse_error`, `rows_path_not_array`, `auth_required`, `not_available`, `source_removed`, `rate_limited`, `google_not_connected`, `target_not_connected`, `disabled`.

User-facing messages (US English, full sentences), including:
- `blocked_address`: "Links must point to public internet addresses. To use an internal source, ask an admin to add a connection."
- `not_available`: "This connection isn't available in this collection."
