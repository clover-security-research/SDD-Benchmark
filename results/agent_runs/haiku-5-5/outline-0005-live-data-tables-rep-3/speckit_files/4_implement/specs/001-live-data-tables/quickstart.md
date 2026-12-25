# Quickstart: Live Data Tables Validation

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/api.md](./contracts/api.md), [contracts/document-node.md](./contracts/document-node.md)

This guide proves the feature end to end. It is a validation run, not an implementation guide. Task-level detail belongs in `tasks.md`.

## Prerequisites

- Node.js within the range in `package.json` `engines`, and Yarn.
- PostgreSQL and Redis, started by the repository's `docker-compose.yml` or equivalent.
- Dependencies installed: `yarn install`.
- Migrations applied: `yarn db:migrate`.
- For Sheets scenarios: the Google plugin enabled and configured with test OAuth credentials, and a test Google account that can read a test spreadsheet.
- A local fixture HTTP source (any static JSON and CSV server) on a private address, for Reach internal services scenarios.

## Environment

| Variable | Value for validation | Purpose |
|---|---|---|
| `DATA_TABLES_ENABLED` | `true` | Operator switch (FR-056) |
| `ALLOWED_PRIVATE_IP_ADDRESSES` | fixture server address, optional | Private-address rule (FR-050) |
| Team flag `dataTables` | on for the test workspace | Feature gate (FR-056); set through the team flags mechanism |
| Team preference Reach internal services | on for self-hosted, off for cloud | Default check (US6 scenario 6) |

## Scenario 1: Automated checks

```bash
# Targeted unit and integration tests for the feature
yarn test server/utils/dataTables
yarn test server/commands/dataTable
yarn test server/routes/api/dataConnections
yarn test server/routes/api/dataTables
yarn test shared/editor/nodes/DataTable.test.ts

# Types and lint
yarn tsc
yarn lint
yarn format:check
```

**Expected**: all pass. Tests cover request masking, CSV header generation, JSON array selection, redirect credential stripping, the 10 MB cap enforced during receipt, the 15 s timeout, pagination limits, the private-address rule, and that no stored snapshot contains a secret value.

## Scenario 2: Admin creates and tests a connection (US6)

1. Sign in as an admin. Open Settings → Data.
2. Create a connection: name `Inventory API`, base URL of the fixture source, auth bearer token `test-secret-123`, availability one collection.
3. Choose **Test**.

**Expected**
- The status returned by the fixture (`200`) is shown (FR-003).
- After save, the token is not displayed. Only a replace control is shown (FR-002).
- Sign in as a non-admin member. The connection is listed with name, type, creator, availability. No edit or delete controls (FR-005).
- The audit events `dataConnections.create` exist with the acting user and workspace (FR-054).

## Scenario 3: Editor inserts a table from a connection (US1)

1. Sign in as an editor in the collection where the connection is available.
2. In a document, type `/data`, choose **From a connection**, select `Inventory API`, enter path `/stock?warehouse=RTM`.
3. Review the preview: first 50 rows, no result stored yet (FR-010).
4. Pick two columns, rename one header, keep the default `1h` interval, insert.

**Expected**
- The inserted table shows rows matching the fixture, limited to the two columns with the new header.
- Open the document's stored content and the connection record: the secret appears in neither (FR-002, SC-007).
- A connection outside the document's collection is not offered in the picker (US1 scenario 3, FR-045).

## Scenario 4: Reader sees fresh data without source access (US2)

1. Sign in as a viewer with no access to the source. Open the document.
2. Sort a column, then reload.

**Expected**
- Rows appear immediately from the stored result (FR-022). If the result is older than the interval, the last known result shows with a refresh running in the background (FR-021).
- Sorting is applied in the browser and the document is unchanged (FR-020).
- No edit, refresh, or inspect controls are visible (FR-048).
- Downloading the CSV, if the role allows it, contains only the displayed columns (FR-039).

## Scenario 5: Quick table from a public link (US3)

1. As an editor with no connections, choose **From a link** and paste a CSV URL, then a JSON URL.
2. Insert each table.

**Expected**
- CSV: the first row becomes the headers (FR-013).
- JSON: the chosen array becomes the rows.
- A `ftp://` link shows a clear message, and nothing is inserted (US3 scenario 3).

## Scenario 6: Sharing at one request per interval (SC-003)

1. Insert the same connection table in 3 documents, with the same path and interval.
2. Open all three as different readers, repeatedly, within one interval.
3. Count requests at the fixture source.

**Expected**: one request per interval for the shared request hash (FR-023, SC-003).

## Scenario 7: Inspector and secret masking (US5)

1. Point a table at a wrong path (`/stok`). Refresh.
2. Open **Inspect** from the table menu.
3. Copy as cURL.

**Expected**
- The request shows method, full URL with query string, and headers, with the bearer token masked (FR-041, FR-042).
- The response status and first 64 KB of body are shown, and the parse result is shown (FR-041).
- The cURL command reproduces the request with the token masked (FR-043).
- A reader does not see **Inspect** (US5 scenario 4).
- Correct the path, choose **Refresh now**, and the rows appear (US5 scenario 3).

## Scenario 8: Sheets authorship and offboarding (US4, US9)

1. As member A, connect Google for Sheets in account integration settings (read-only scope).
2. Insert a Sheets table with a sheet link and range `KPIs!A1:H40`.
3. As reader B who cannot open the sheet, view the document.
4. Suspend member A. Trigger the refresh cron.

**Expected**
- Reader B sees the sheet's values (FR-030, SC-008).
- After suspension, no request is made with member A's Google account (FR-052, SC-009). Check the fixture or Google request log.
- Reader B still sees the last known result (FR-052).
- The table is listed under Settings → Data → **Needs a new owner** and can be reassigned in bulk (FR-053).

## Scenario 9: Shares and exports (US7)

1. Publish the document. Open the share as an anonymous visitor, including a custom-domain share if configured.
2. Export HTML, Markdown, PDF, and JSON. Import the JSON into another collection.

**Expected**
- The share shows the latest result with "Updated N minutes ago" and no refresh control (FR-034).
- A table never loaded shows "Data not loaded yet" and causes no source request (FR-035).
- HTML, Markdown, and PDF show each table as a static table with its latest result (FR-036).
- JSON keeps each table's configuration, and the imported table resumes refreshing (FR-037).

## Scenario 10: Failure, limits, and private addresses (edge cases)

1. Point a table at a slow endpoint that does not respond within 15 s. Expected: the last known result shows with the error and time of the last success (FR-027).
2. Point a table at an endpoint returning more than 10 MB. Expected: the read stops during receipt and the error names the size limit (FR-017).
3. Point a connection at a fixture serving 25 pages. Expected: 20 pages are followed, and a rows-cut notice shows (FR-014, FR-016).
4. Set **Reach internal services** off and point a connection at a private address. Expected: refused with a clear message (FR-050, US6 scenario 5).
5. Send more than 20 preview or refresh requests in a minute. Expected: `429` with a retry message (FR-051).

## Scenario 11: Operator switch (FR-056)

1. Set `DATA_TABLES_ENABLED=false`, restart.
2. Open a document with live tables.

**Expected**: each live table shows "Data tables are turned off", no source requests are made, and the document content is unchanged.

## Scenario 12: Browser proof (optional)

Use the `verify-outline` skill to start an isolated instance from this checkout and drive Scenarios 3, 4, and 9 in a headless browser, with screenshots and database checks as evidence.
