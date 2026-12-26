# Quickstart: Validating Live Data Tables

**Feature**: `001-live-data-tables` | **Contracts**: [contracts/api.md](./contracts/api.md), [contracts/editor-block.md](./contracts/editor-block.md) | **Data model**: [data-model.md](./data-model.md)

This guide lists the scenarios that prove the feature works and is safe. It does not contain implementation code.

## Prerequisites

- Node and yarn as required by `package.json`; PostgreSQL and Redis running (see `docker-compose.yml`).
- `yarn install`, then `yarn db:migrate`.
- Environment: `DATA_TABLES_ENABLED` unset or `true`. For Sheets scenarios, `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` with the Sheets API enabled on the Google project.
- A **test source**: any small HTTP server you control that can serve JSON and CSV, require a bearer token, paginate with a `Link: <…>; rel="next"` header, redirect, echo request headers and count requests. Run one copy on a public address and one on a private address (for example `10.x`) for the address-rule scenarios.
- Accounts: one admin, two members (Ana, Ben), one viewer, one guest. Two collections (A and B).

## Automated checks

Run the specific test files, as the repository prefers:

```bash
yarn test server/utils/DataTableFetcher.test.ts
yarn test server/models/helpers/DataTableHelper.test.ts
yarn test server/routes/api/dataConnections/dataConnections.test.ts
yarn test server/routes/api/dataTables/dataTables.test.ts
yarn test server/queues/tasks/RefreshDataTablesTask.test.ts
yarn test server/queues/processors/DataTablesProcessor.test.ts
yarn test shared/editor/nodes/DataTable.test.ts
yarn test shared/utils/dataTables.test.ts
yarn test plugins/google/server/api/googleSheets.test.ts
yarn tsc && yarn lint
```

Expected: all pass. The suites must include the security cases marked **[test]** below.

## Manual scenarios

### 1. Connection table (US1)

1. As admin, Settings → Data → new connection: name, public test source address, bearer token, available in collection A. Click **Test**.
   - Expected: status and timing shown. Reload the page: the token is not shown anywhere; the network responses contain `hasSecret: true` and no secret.
2. As Ana in a document in collection A: `/data` → **From a connection** → path `/releases` → preview → pick two columns, rename one → insert.
   - Expected: 50 preview rows at most; the table renders; the viewer and the guest (if they can read the document) see only the two columns.
3. As Ana in a document in collection B: open the picker.
   - Expected: the connection is not listed. Paste the block copied from step 2: editors see "Connection not available in this collection", no rows, and the test source receives no request. **[test]**
4. As Ben (non-admin): Settings → Data.
   - Expected: list with name, sign-in type, creator, availability; no address; no edit, test or delete. As guest: refused. **[test]**
5. Point the path at a paginated endpoint with more than 5,000 rows.
   - Expected: 5,000 rows and a "rows were cut" notice; at most 20 requests.

### 2. Freshness and request counts (US2)

1. Insert the same connection and path in three documents; open them repeatedly from several accounts within the interval.
   - Expected: the test source's counter shows one request. **[test]** with concurrent calls.
2. Wait past the interval without opening anything, then let the five-minute task run.
   - Expected: one new request; the next reader sees the new "Updated" label without waiting.
3. **Refresh now** as an editor, then call `dataTables.refresh` as a viewer.
   - Expected: editor gets a new request and label; viewer has no control and gets `403`. **[test]**
4. Set a table to manual only and wait.
   - Expected: no requests until **Refresh now**.
5. Make the source return `500`.
   - Expected: readers keep the last rows and age; editors see the failure; the source is asked at most once per interval. **[test]**

### 3. Quick link and address rules (US3, US9)

1. Insert from a public CSV link and from a public JSON link (choose `$.items`).
   - Expected: both render, sort and refresh.
2. Preview each of: `http://127.0.0.1:…`, `http://169.254.169.254/…`, `http://[::1]/…`, a `10.x` address, a public name that resolves to a private address, a public address that redirects to a private one, a public address that redirects six times, `file:///etc/passwd`, `ftp://…`.
   - Expected: "address not allowed" (or the specific redirect or scheme error) each time; the private test source receives nothing. **[test]** for each.
3. Self-hosted, as admin: create a connection to the private test source.
   - Expected: fails with a clear message while **Reach internal services** is off.
4. Turn **Reach internal services** on; retry step 3; then preview a quick link to the same private address; then a connection to `127.0.0.1` and to `169.254.169.254`.
   - Expected: the connection works; the quick link is still refused; loopback and metadata are still refused; an audit event names the admin. **[test]**
5. With `URL` set to a cloud address (multi-tenant): open Settings → Data and call `dataConnections.updateSettings`.
   - Expected: the preference is not shown; the call is refused; a preference value forced into the database has no effect. **[test]**
6. Operators who send traffic through an HTTP proxy: confirm the proxy itself blocks private destinations, as `server/utils/fetch.ts` notes.

### 4. Credentials stay on the connection's site (FR-021)

Using a connection with a bearer token and **Send reader identity** on:

1. Paths `//evil.example/x`, `/\evil.example`, `@evil.example/x`, `/a?token=…` (for a query-key connection), `/../../outside-base`.
   - Expected: rejected before any request. **[test]**
2. Source redirects to another host; source returns `Link: <https://other.example/next>; rel="next"`.
   - Expected: redirect → fetch stops with an error; pagination → first page's rows and a notice; the other host receives nothing with the token or identity headers. **[test]**

### 5. Inspector (US5)

1. Break a table's path, open **Inspect**, read the status and body, fix, refresh.
2. For each sign-in method, open **Inspect** and **Copy as cURL**.
   - Expected: placeholders instead of secrets in headers, address and command. **[test]**
3. Point a connection at the test source's echo endpoint (it returns the request headers as JSON rows).
   - Expected: the token is replaced in the inspector body **and** in the table cells. **[test]**
4. As viewer and through a share: call `dataTables.inspect`.
   - Expected: refused. **[test]**

### 6. Google Sheets (US4, US8)

1. As Ana: connect Google in Settings → Integrations → Google Sheets, insert a range from a private sheet. As Ben (no access to the sheet): open the document.
   - Expected: Ben sees the rows.
2. As Ben: change columns and interval.
   - Expected: still loads.
3. As Ben: change the range, then the spreadsheet id to another private sheet of Ana's.
   - Expected: no Google request with Ana's account; editors see a prompt; Ana confirming or Ben choosing **Use my Google account** restores loading. **[test]**
4. Copy the block to another document; duplicate the document; export as JSON and import.
   - Expected: no rows and no Google request until an editor there chooses **Use my Google account**. **[test]**
5. Call `dataTables.claim` with an API key; send a block with an `authorId` attribute through the API.
   - Expected: refused; ignored. **[test]**
6. As admin: suspend Ana.
   - Expected: immediately no Google requests with her account (including a manual **Refresh now** by Ben and the background task); readers see the last rows with age; within 5 minutes the table is under **Needs a new owner**; her tokens are gone from the database. **[test]**
7. Admin reassigns to self, and to Ben (who accepts).
   - Expected: the new owner's account is used; tables they cannot read show an error to editors.
8. As a member: disconnect Google.
   - Expected: tokens removed; editors of their tables see "Reconnect Google"; readers keep the last rows.

### 7. Shared pages and exports (US6)

1. Publish a share of a document with a loaded table; open it signed out (and on a custom domain if configured).
   - Expected: rows and "Updated … ago"; the test source receives no request however often the page is loaded. **[test]**
2. Inspect every response the shared page receives.
   - Expected: for the table only its id, column labels, rows and time; no connection id, address, path, spreadsheet id, range, user id or unchosen column. **[test]** on `documents.info` and on the server-rendered share page.
3. Share a document whose table has never loaded.
   - Expected: "Data not loaded yet"; no request to the source.
4. Request results with a revoked share id, and with a share id that does not include the document.
   - Expected: refused. **[test]**
5. Export as HTML, Markdown and PDF; export as JSON and import into the same workspace.
   - Expected: static tables with chosen columns; cell text such as `<script>` or `[x](javascript:…)` appears literally; the JSON import is live again where the rules allow. **[test]** for Markdown round trip inside lists and blockquotes.
6. **Download as CSV** with a cell `=HYPERLINK(...)`.
   - Expected: the value is prefixed so a spreadsheet does not run it; a user without download permission is refused. **[test]**

### 8. Reader identity (US7)

1. Turn **Send reader identity** on for a connection whose source returns rows by `X-Outline-User-Email`. Ana and Ben open the same document.
   - Expected: each sees their own rows; the source saw two requests with the right headers. **[test]** that Ben never receives Ana's row set, including through `dataTables.inspect`, `dataTables.download` and export.
2. Open the table on a shared page; let the background task run.
   - Expected: "only available to signed-in readers"; no background request. **[test]**

### 9. Lifecycle and control (US8, FR-044)

1. Delete a connection.
   - Expected: tables show "Source removed" with the last rows; the database row has no secret; after the cleanup task with the clock moved 30 days the rows are gone. **[test]**
2. Remove a table from a document; archive a document; delete a document.
   - Expected: results can no longer be requested for it and it is not refreshed. **[test]**
3. Set `DATA_TABLES_ENABLED=false` and restart.
   - Expected: `/data` and Settings → Data are hidden; all feature routes refuse; existing blocks show "Data tables are not enabled." and documents are unchanged; no source requests.
4. Check logs and the audit trail after the scenarios above.
   - Expected: audit entries for connection create, update, delete, the preference change, claims and reassignments; one operational line per fetch; no token, password, key, reader email or response content in either. **[test]** for log and event payloads.

## Performance check (SC-002)

Open a document with five loaded data tables and a comparable document with five ordinary tables, several times each, results already stored.

- Expected: `dataTables.results` is one request per document and does not contact any source; median document open time differs by less than 50 ms.
