# Contract: RPC API

**Feature**: `001-live-data-tables` | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

All endpoints follow the existing Outline RPC conventions: `POST /api/<namespace>.<method>`, JSON body validated by Zod schemas in the route folder's `schema.ts` with the `validate` middleware, `auth()` middleware, responses `{ data, policies? }` built by presenters, and errors from `server/errors.ts`. Routes are registered in `server/routes/api/index.ts`.

Shared error mapping:

| Condition | Error | HTTP |
|---|---|---|
| Not signed in | `AuthenticationError` | 401 |
| Policy denies | `AuthorizationError` | 403 |
| Validation failure, rejected path or URL | `ValidationError` / `InvalidRequestError` | 400 |
| Unknown or other-workspace id | `NotFoundError` | 404 |
| Feature disabled (instance or workspace) | `InvalidRequestError("Live data tables are disabled")` | 400 |
| Over 20 previews/refreshes/tests per minute per user | `RateLimitExceededError` | 429 |

Source failures (timeouts, 4xx/5xx from the source, parse errors) are **not** API errors: they are returned as `status: "error"` in the result payload so editors can inspect them.

---

## Connections — `server/routes/api/dataConnections/`

### `dataConnections.list`

- **Auth**: any member (not guests) — policy `read` on team connections.
- **Request**: `{ collectionId?: uuid, documentId?: uuid, limit?, offset? }`. With `documentId` the list is filtered to connections available for that document (picker, FR-006) and requires `update` on the document.
- **Response** `data: DataConnectionListItem[]`:

```ts
interface DataConnectionListItem {
  id: string;
  name: string;
  authType: "none" | "bearer" | "header" | "query" | "basic";
  sendReaderIdentity: boolean;
  createdBy: { id: string; name: string };
  availability:
    | { all: true }
    | { all: false; collections: { id: string; name: string }[]; otherCollectionsCount: number };
  createdAt: string;
}
```

Only collections readable by the requester are named; others are counted (FR-004). `policies` include `update`/`delete` per item (admins only).

### `dataConnections.info`

- **Auth**: admin of the team (FR-005).
- **Request**: `{ id: uuid }`
- **Response**: `DataConnectionListItem & { baseUrl: string; authName: string | null; hasSecret: boolean; hasUsername: boolean; collectionIds: string[] | null }`. Never includes `secret` or `username` values (FR-002).

### `dataConnections.create`

- **Auth**: admin. **Request**:

```ts
{
  name: string;            // 1–100
  baseUrl: string;         // http(s) URL, no credentials or fragment
  authType: "none" | "bearer" | "header" | "query" | "basic";
  authName?: string;       // required for header/query
  username?: string;       // required for basic
  secret?: string;         // required unless authType = none
  sendReaderIdentity?: boolean; // default false
  collectionIds?: string[] | null; // null/omitted = all collections
}
```

- **Response**: as `info`. Writes `data_connections.create` event without secrets (FR-009).

### `dataConnections.update`

- **Auth**: admin. **Request**: `{ id }` plus any create fields. Omitted `secret`/`username` keep stored values; provided values replace them. Changing `authType` to one requiring a secret without providing one is a validation error. Writes `data_connections.update` with changed field names only.

### `dataConnections.delete`

- **Auth**: admin. **Request**: `{ id }`. Soft deletes; tables show **Source removed** (FR-008). Writes `data_connections.delete`.

### `dataConnections.test`

- **Auth**: admin; rate-limited (shared data-tables budget).
- **Request**: `{ id }` to test a saved connection, or the create payload (unsaved form; with `id` to reuse the stored secret when the form leaves it blank).
- **Behavior**: `GET` the base address with sign-in and network policy applied (FR-003). Reader identity headers are sent with the admin's own identity when enabled.
- **Response**: `{ status: number | null; ok: boolean; durationMs: number; error?: string; snapshot: DataTableSnapshot }` (redacted).

---

## Tables — `server/routes/api/dataTables/`

Common types:

```ts
type RefreshInterval = "5m" | "15m" | "1h" | "6h" | "1d" | "manual";

type DataTableStatus =
  | "ok"                 // rows available
  | "notLoaded"          // no stored result yet ("Data not loaded yet")
  | "pending"            // block not yet in persisted content; retry
  | "sourceRemoved"      // connection deleted or from another workspace
  | "notAvailable"       // connection not available in this collection (rows hidden)
  | "needsAuthor"        // sheets grant missing/invalid ("Use my Google account")
  | "reconnectGoogle"    // author's Google link invalid (shown to the author)
  | "signedInOnly"       // reader-identity table viewed on a share/export
  | "disabled";          // feature disabled

interface DataTableView {
  tableId: string;
  status: DataTableStatus;
  columns: { key: string; label: string; missing?: boolean }[]; // projected (FR-015, edge case "Columns removed")
  rows: (string | number | boolean | null)[][];                  // projected to columns, ≤ 5,000
  fetchedAt: string | null;   // "Updated N minutes ago"
  truncated: boolean;         // 5,000-row notice
  refreshing: boolean;        // a background refresh is running/scheduled
  lastError?: { message: string; attemptedAt: string }; // editors only (FR-017, FR-032)
  notices?: string[];         // editors only
}
```

### `dataTables.load`

- **Auth**: one of
  - signed-in with `read` on the document: `{ documentId: uuid; tableIds: string[] (1–50); revisionId?: uuid }`
  - public share visitor (no auth required): `{ shareId: string; documentId: uuid; tableIds: string[] }` — validated with `loadPublicShare`; the document must be in the share (FR-042).
- **Behavior**: reads each block from `Document.content` (or `Revision.content` when `revisionId` is given, which never refreshes). Enforces workspace, availability (FR-007), Sheets grant (FR-037) and feature flags. Signed-in loads of expired results schedule a background refresh and return immediately (FR-029); share, revision loads never trigger requests (FR-041). Upserts `DataTableUsage.lastViewedAt` (throttled). Reader-identity tables return the requester's own result, or `notLoaded` + scheduled refresh for that reader; on shares they return `signedInOnly`.
- **Response**: `data: DataTableView[]`. `lastError`/`notices` only when the requester can `update` the document.

### `dataTables.preview`

- **Auth**: `update` on `documentId`; rate-limited (FR-046).
- **Request**:

```ts
{
  documentId: string;
  sourceType: "connection" | "link" | "sheets";
  connectionId?: string; path?: string;   // connection
  url?: string;                            // link
  spreadsheetId?: string; range?: string;  // sheets (uses the requester's own Google access)
  rowsPath?: string | null;
}
```

- **Behavior**: validates path/URL rules (FR-018, FR-022), availability for the document's collection, fetches live (not stored), returns at most 50 rows.
- **Response**: `{ status: "ok" | "error"; columns: string[]; rows: unknown[][]; arrayCandidates: string[]; totalRows: number; truncated: boolean; error?: string; snapshot: DataTableSnapshot }`.
- Errors specific to this endpoint: rejected path → 400 "This path leaves the connection's address"; non-public quick link → 400 "Quick links can only reach public addresses. Ask an admin to add a connection for internal services."; Google not linked → 400 with `code: "google_not_connected"`.

### `dataTables.refresh`

- **Auth**: `update` on `documentId`; rate-limited.
- **Request**: `{ documentId: uuid; tableId: string }`
- **Behavior**: **Refresh now** — forces a fetch for the table's result key under the lock (FR-031); concurrent callers share the one in-flight fetch. Returns once done or after 20 s with `refreshing: true`.
- **Response**: `DataTableView`.

### `dataTables.inspect`

- **Auth**: `update` on `documentId` (FR-012, US3-4).
- **Request**: `{ documentId: uuid; tableId: string }`
- **Response**: `{ snapshot: DataTableSnapshot | null; status: "ok" | "error"; attemptedAt: string | null }`. Reader-identity tables return only the requester's own snapshot (FR-035).

```ts
interface DataTableSnapshot {
  request: { method: "GET"; url: string; headers: Record<string, string> }; // redacted
  pages: {
    url: string;
    status: number | null;
    durationMs: number;
    headers: Record<string, string>;   // set-cookie redacted
    bodyExcerpt: string;               // ≤ 64 KB, redacted
    bytes: number;
  }[];
  parse: { ok: boolean; error?: string; rowCount?: number; arrayCandidates?: string[] };
  curl: string;                        // e.g. -H 'Authorization: Bearer <redacted: connection secret>'
}
```

### `dataTables.authorize`

- **Auth**: `update` on `documentId`; requester must have a valid Google Sheets link.
- **Request**: `{ documentId: uuid; tableId: string; spreadsheetId: string; range: string }`
- **Behavior**: upserts the grant to the requester (insert, sheet/range change, **Use my Google account**; FR-037–FR-039). The client then sets the block's `authorId`, `spreadsheetId` and `range` in the same editor transaction.
- **Response**: `{ authorId: string }`. Without a Google link: 400 `code: "google_not_connected"` and no grant change (US5-4).

### `dataTables.needsOwner`

- **Auth**: admin.
- **Request**: `{ limit?, offset? }`
- **Response**: `{ tableId, document: { id, title, url }, author: { id, name, state: "suspended" | "removed" | "disconnected" } }[]` built from `DataTableUsage` (FR-047). Documents the admin cannot read show as title "Restricted document" without URL.

### `dataTables.reassign`

- **Auth**: admin.
- **Request**: `{ items: { documentId: uuid; tableId: string }[] (1–100); userId: uuid }`
- **Behavior**: `userId` must be an active member of the team with a valid Google Sheets link. In one transaction, upserts grants to `userId` (`grantedById` = admin) using each block's current spreadsheet and range, and updates each block's `authorId` through `DocumentHelper.applyToState` + `withTrailingNode`, with the document row locked (`AGENTS.md` Real-time Collaboration rules). Schedules refreshes from `afterCommit`.
- **Response**: `{ reassigned: number }`.

---

## Google Sheets plugin — `plugins/google-sheets/server/api/`

- `GET /api/googlesheets.connect` → redirect to Google consent with `spreadsheets.readonly`, offline access and signed `state`.
- `GET /api/googlesheets.callback` → stores `Integration` (`LinkedAccount`, `google-sheets`) + `IntegrationAuthentication`, redirects to Settings → Integrations → Google Sheets.
- Disconnect uses the existing `integrations.delete`; a processor revokes grants (FR-040).

## Workspace preference

`teams.update` (existing) accepts `preferences.dataTables` and `preferences.dataTablesReachInternal` (admins only, FR-023). The team presenter returns the effective `dataTablesReachInternal` value (applying the cloud/self-hosted default).

## Cron

`POST /api/cron.fiveMinutes` (existing cron route with new `TaskInterval.FiveMinutes` period, `UTILS_SECRET` required) runs `RefreshDataTablesTask`. Daily cron runs `CleanupDataTableResultsTask`.
