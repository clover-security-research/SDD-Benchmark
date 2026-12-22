# API Contract: `dataTables.*`

RPC endpoints under `/api/` (POST, JSON) in `server/routes/api/dataTables/`. All business logic is in `server/commands/dataTableLoader.ts` and `server/utils/DataTables/*`. Routes stay thin. Except where noted, the table configuration is always read from the **persisted document content** by `tableId`. Clients never supply it (research R9).

## Shared shapes

```ts
type DataTableSource = "connection" | "link" | "sheets";

type DataTableStatus =
  | "ok"               // rows present, last attempt succeeded
  | "error"            // last attempt failed; rows = last good result (may be empty)
  | "notLoaded"        // nothing stored yet (shares) — "Data not loaded yet"
  | "unavailable"      // connection not available in this collection / other workspace
  | "sourceRemoved"    // connection deleted (< 30 days: rows kept; after: no rows)
  | "reconnectGoogle"  // Sheets author disconnected / inactive / binding mismatch
  | "signInRequired"   // reader-identity table on a public share
  | "disabled";        // feature off: rows = last stored result if any

type DataTableNotice = "truncatedRows" | "crossOriginStopped" | "pageLimit";

interface DataTableResultPayload {
  tableId: string;
  status: DataTableStatus;
  columns: { key: string }[];
  rows: Record<string, string | number | boolean | null>[]; // ≤ 5,000
  updatedAt: string | null;   // lastSuccessAt → "Updated N minutes ago"
  refreshing: boolean;        // a background refresh was scheduled
  notice: DataTableNotice | null;
  /** Present only for editors (never on shares). */
  error?: { code: string; message: string } | null;
  /** Present only for editors. */
  canRefresh?: boolean;
  canInspect?: boolean;
}

interface DataTableInspection {
  request: { method: "GET"; url: string; headers: [string, string][] };   // redacted
  response: {
    status: number | null;
    durationMs: number;
    headers: [string, string][];   // Set-Cookie values redacted
    body: string;                  // first 64 KB
    bodyTruncated: boolean;
  } | null;
  parse: { ok: boolean; arrays?: string[]; error?: string; rowCount?: number };
  curl: string;                    // built from the redacted request
}
```

Redaction marker: `[redacted]`. Values replaced: the bearer token, the API-key header value, the API-key query value, Basic credentials (`Authorization` header and any userinfo in the URL), `Cookie` and `Set-Cookie`. Names are kept (FR-041).

## Endpoints

| Endpoint | Who | Request | Response | Behavior |
|----------|-----|---------|----------|----------|
| `dataTables.results` | signed-in reader of the document | `{ documentId, tableIds: string[] }` (≤ 50) | `DataTableResultPayload[]` | Returns stored results immediately (FR-023). If a result is stale and not manual → `refreshing: true` and a background refresh is scheduled. If nothing is stored → fetches inline (≤ 15 s). Upserts `DataTableUsage.lastViewedAt`. For reader-identity connections, uses the caller's per-reader key (FR-025). |
| `dataTables.results` (share) | anyone with the share | `{ shareId, documentId, tableIds }` | `DataTableResultPayload[]` without `error`, `canRefresh` or `canInspect` | **Never fetches** (FR-035). `documentId` must be the shared document or a child when `includeChildDocuments` is set. Otherwise `403` (FR-036). Reader-identity tables return `signInRequired` (FR-038). Nothing stored returns `notLoaded`. Works for custom-domain shares (the share is resolved by `loadPublicShare` with `teamId` from the domain). |
| `dataTables.preview` | document editor | `{ documentId, config: DataTableNodeAttrs }` | `{ columns, arrays: string[], rows (≤ 50), rowCount, notice, inspection: DataTableInspection, error? }` | The only endpoint that takes a client configuration. It is validated by `DataTableUtils` and runs through the same authorization as a fetch (FR-009, FR-012). For `sheets`, requires the caller's own Google account (the preview reads as the caller). Stores the result under its key so the first view is warm. **Rate limit 20/min/user** (FR-045). |
| `dataTables.refresh` | document editor | `{ documentId, tableId }` | `DataTableResultPayload` | Forces a fetch under the single-flight lock, even for manual tables (FR-017). **Rate limit 20/min/user.** Readers get `403` (Story 2 #4). |
| `dataTables.inspect` | document editor | `{ documentId, tableId }` | `DataTableInspection \| null` | The stored inspection of the last attempt. For reader-identity connections, only the caller's per-reader result is returned (Story 6 #4). Readers and share visitors get `403` (FR-042). |
| `dataTables.authorize` | document editor | `{ documentId, tableId, spreadsheetId, range }` | `{ authorId: string }` | Requires the caller's Google Sheets integration and a successful test read. Then upserts `DataTableAuthorization` with the caller as author (FR-031–033). On failure the record is unchanged and the response is `400 google_not_connected` or `403 sheet_not_readable` (Story 5 #3). |
| `dataTables.orphaned` | admin | `{ offset?, limit? }` | `{ tableId, document: { id, title, url }, formerAuthor: { id, name }, since }[]` | "Needs a new owner" (FR-043). |
| `dataTables.notifyEditors` | admin | `{ items: { documentId, tableId }[] }` (≤ 100) | `{ success: true, notified: number }` | Schedules `DataTableNeedsOwnerNotificationsTask` from `afterCommit` with non-fatal scheduling. |

## Status selection (precedence)

1. Feature off → `disabled` (rows = last stored, no fetch).
2. Share request and reader-identity connection → `signInRequired`.
3. Connection missing, in another team, or not available in the collection → `unavailable` (no rows).
4. Connection soft-deleted → `sourceRemoved` (rows if deleted < 30 days).
5. Sheets binding missing, mismatched, author inactive or disconnected → `reconnectGoogle` for editors, last stored rows for readers (if any were stored under a valid binding key).
6. Otherwise `ok` / `error` / `notLoaded` from the stored result.

## Errors

| Case | HTTP | `error` |
|------|------|---------|
| No read access to the document | 403 / 404 | existing document errors |
| Preview/refresh/inspect/authorize without edit rights | 403 | `authorization_error` |
| Path escapes the base address | 400 | `invalid_path` |
| Link resolves to an internal address | 400 | `internal_address` — "Links must point to public addresses." |
| Rate limited | 429 | `rate_limit_exceeded` — client shows "Try again in a moment." |
| Table id not in persisted content | 404 | `table_not_found` (the client retries after the next save) |

## WebSocket event

`dataTables.refreshed` → document channel `{ documentId, tableId }`. No rows or source details are included. Clients with that table mounted call `dataTables.results` again.

## Rate limiter

`RateLimiterStrategy.TwentyPerMinute = { duration: 60, requests: 20 }`, keyed by user id. It applies to `dataTables.preview`, `dataTables.refresh` and `dataConnections.test`.
