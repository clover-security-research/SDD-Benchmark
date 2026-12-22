# Quickstart: Validating Live Data Tables

**Feature**: `001-live-data-tables` | **Plan**: [plan.md](./plan.md)

This guide proves that the feature works end-to-end. It lists the commands to run and the expected outcomes. Endpoint shapes are in [contracts/](./contracts/), and entities are in [data-model.md](./data-model.md).

## Prerequisites

- Node and Yarn as pinned in `package.json` (`engines.node`), PostgreSQL and Redis (the same setup as normal Outline development, see `docs/ARCHITECTURE.md`).
- `.env` with `SECRET_KEY`, `UTILS_SECRET` and `DATA_TABLES_ENABLED=true` (the default).
- For the Sheets scenarios: `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` for an OAuth client with the Sheets API enabled, and a test spreadsheet.
- A local test source (any static server is fine), for example a directory served on `127.0.0.1:4010` with:
  - `stock.json` → `{ "data": { "rows": [ { "sku": "A1", "qty": 3 }, … ] } }`
  - `prices.csv` → header row + rows
  - an endpoint that logs every request (to count hits for Story 2)

## Setup

```bash
yarn install
yarn db:migrate          # applies the data_connections, data_table_* migrations
yarn dev:watch           # api + collaboration + worker + cron (built-in five-minute cron)
```

## Automated checks

Run only the feature's collocated test files (preferred over full suites):

```bash
yarn test server/utils/DataTables/url.test.ts
yarn test server/utils/DataTables/DataTableFetcher.test.ts
yarn test server/models/DataConnection.test.ts
yarn test server/routes/api/dataConnections/dataConnections.test.ts
yarn test server/routes/api/dataTables/dataTables.test.ts
yarn test server/queues/tasks/RefreshDataTablesTask.test.ts
yarn test server/models/helpers/DataTableHelper.test.ts
yarn test shared/editor/nodes/DataTable.test.ts
yarn tsc && yarn lint
```

Expected: all pass. Together the API tests cover every row of the Errors and Status tables in [api-data-tables.md](./contracts/api-data-tables.md).

## Manual validation scenarios

| # | Scenario (spec ref) | Steps | Expected |
|---|---------------------|-------|----------|
| 1 | Create a connection (US1 #1–2) | As an admin, Settings → Data → New connection `Inventory API`, base `http://127.0.0.1:4010`, Bearer `s3cr3t`, all collections → **Test** → Save → reopen | Test shows `200`. The list has no secret. The reopened form shows "Saved, enter a new value to replace it". `dataConnections.info` JSON has `hasSecret: true` and no secret field. |
| 2 | Origin change clears the secret (FR-003) | Change the base to `http://localhost:4011` and save without a secret | `hasSecret: false`. |
| 3 | Insert a table (US1 #4–5) | In a doc in an allowed collection: `/data` → From a connection → path `/stock.json` → choose `data.rows` → rename `qty`→`Quantity` → Insert. Open as a viewer | The viewer sees the columns and an "Updated less than a minute ago" label. Sorting works and is lost on reload. |
| 4 | Availability (US1 #3, edge case) | Restrict the connection to "Ops". Open `/data` in "Marketing". Move the doc from scenario 3 to "Marketing" | The connection is not listed. The moved table shows "This connection isn't available in this collection" to editors and a neutral placeholder to readers. `dataTables.results` returns `unavailable` with no rows. |
| 5 | Members' view (US1 #6) | As a non-admin, open Settings → Data | List only. Calling `dataConnections.info` directly returns 403. |
| 6 | One request per interval (US2 #2, SC-004) | Duplicate the doc 30× (same table config, 1 h interval). Open each several times as different users | The source log shows exactly 1 request. `data_table_results` has 1 row for that key. |
| 7 | Shortest interval wins (US2 #3) | Set one copy to 15 minutes and reload | `expiresAt` = `lastSuccessAt + 15m`. |
| 8 | Background refresh (US2 #6, FR-027) | Set a 5-minute interval, view it, wait about 10 minutes without viewing | The source receives a request roughly every 5 minutes. A manual-only table receives none. |
| 9 | Refresh now and rate limit (US2 #4, FR-045) | As an editor, click Refresh now 21× within a minute. As a viewer, look for the action | The 21st click shows "Try again in a moment." Viewers have no action, and the API returns 403. |
| 10 | Inspector and redaction (US3) | Change the path to `/missing` → Inspect → Copy as cURL | Shows 404, timing and headers. `Authorization: Bearer [redacted]` in the headers and in cURL. A query-key connection shows `?key=[redacted]`. |
| 11 | Path escape (edge case) | Preview paths `/../admin`, `//evil.test/x`, `/%2e%2e/admin`, `@evil.test` | Each is rejected with `invalid_path`, and the source log shows no request. |
| 12 | Link tables to internal addresses (US4 #2–3) | From a link: `http://127.0.0.1:4010/prices.csv`, and a public URL that 302s to `http://169.254.169.254/` | Both are refused ("Links must point to public addresses."), even with Reach internal services on. |
| 13 | Reach internal services off (FR-021) | Turn the toggle off (admin), then Refresh now on the scenario 3 table | The refresh fails with an internal-address error, and readers still see the last good rows (FR-029). A `teams.update` event records the change. |
| 14 | Cross-origin pagination (FR-014) | Make the source return `Link: <http://localhost:4012/page2>; rel="next"` | Page 1 rows are shown with the notice. The second host's log shows no request and no `Authorization` header. |
| 15 | Shares (US7) | Share the doc publicly, open it signed out, and call `documents.info` with `shareId` | The rows and the Updated label are shown with no actions. The payload `data` has no `connectionId`/`path`/`url`/`spreadsheetId`/`range`. A doc with an unloaded table shows "Data not loaded yet" and the source log shows no request. `dataTables.results` with the share and a doc outside it returns 403. |
| 16 | Exports (US7 #4) | Download as Markdown and HTML, and run a workspace JSON export and import | MD/HTML contain a static table and no request reaches the source. After the JSON re-import, the table is live again. |
| 17 | Reader identity (US6) | Turn on Send reader identity. Users A and B view the same table. Open the public share | The source sees each user's `X-Outline-User-Email`. A and B each see only their own rows (separate result rows with `readerId`). The share shows "Sign in to see this table". |
| 18 | Sheets authorship (US5) | A connects Google and inserts `KPIs!A1:H40`. B, without sheet access, edits columns. Then B changes the range. Then B uses the API to change `sheetAuthorId`/`spreadsheetId` in the content | Viewers see rows. After B's column edit, A remains the author. B's range change is refused and A's table is unchanged. The content-only change leads to `reconnectGoogle`, and no Google request is made. |
| 19 | Offboarding (US8 #1–2, SC-009) | Suspend A | Within a minute, no Sheets request uses A's token (check the logs). Readers still see the last rows. Settings → Data → Needs a new owner lists the table, and **Notify editors** sends notifications. |
| 20 | Connection delete (US8 #3) | Delete the connection | The table shows "Source removed" with the last rows. After moving the clock 30 days forward and running `CleanupDataTableResultsTask`, only the placeholder remains. |
| 21 | Feature off (FR-044) | Restart with `DATA_TABLES_ENABLED=false` | `/data` is hidden. Tables show a static placeholder with the last stored rows. All `dataTables.*` fetch endpoints refuse. |

## Database spot checks

```sql
-- No plaintext secrets (column is bytea ciphertext)
SELECT id, name, octet_length(secret) FROM data_connections;
-- Results are workspace-scoped and keyed
SELECT "teamId", key, source, "readerId", "rowCount", "expiresAt" FROM data_table_results;
-- Sheets bindings
SELECT "documentId", "tableId", "userId", "spreadsheetId", range FROM data_table_authorizations;
```
