# Quickstart: Live Data Tables

**Feature**: `001-live-data-tables` | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

This guide runs the feature end to end and checks the outcomes in the spec. It is a validation guide, not an implementation guide. For the API, see [contracts/data-tables-api.md](contracts/data-tables-api.md). For the data, see [data-model.md](data-model.md).

## Prerequisites

- A checkout of this repository on branch `001-live-data-tables`, with dependencies installed (`yarn install`).
- PostgreSQL and Redis running as described in the repository README, or the local development stack.
- Environment variables:
  - `DATA_TABLES_ENABLED=true` (operator switch, FR-051).
  - `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` for the Sheets scenarios only.
  - `SECRET_KEY` (already required for `@Encrypted` fields).
- A workspace with the data table feature flag on (`TeamFlag` set by an operator, FR-052), and at least one admin and one editor.
- A local test source. Serve a small JSON file and a CSV file from any static HTTP server, for example `python3 -m http.server` in a folder you control. Use a bearer-token endpoint if you want to exercise connection secrets.

## 1. Migrate the database

```bash
yarn db:migrate
```

Expected: migrations `add-data-tables` run without error. The tables `data_connections`, `data_connection_collections`, and `data_table_results` exist.

## 2. Create a connection (US1)

1. Sign in as an admin and open **Settings → Data**.
2. Create a connection: name `Test API`, base address `https://<your-host>`, sign-in **Bearer token**, then enter a token.
3. Choose **Test**. Expected: the status returned by the address is shown. Nothing is saved yet.
4. Save. Expected: the connection appears in the list.
5. Reopen the connection. Expected: the secret is not shown; the form says a secret is set and offers to replace it.
6. Try a base address of `ftp://example.com`. Expected: saving is refused and the message names `http` and `https`.
7. Sign in as a member who is not an admin and open **Settings → Data**. Expected: the list shows name, type, creator, and availability, with no edit or delete controls.

Automated check: `yarn test server/routes/api/dataConnections` (the tests named in `tasks.md`, once generated).

## 3. Insert a table from a connection (US2)

1. As an editor, open a document inside a collection that the connection is available in.
2. Type `/data`, choose **From a connection**, and pick `Test API`. Expected: the picker lists only connections available in that collection.
3. Enter the path, for example `/data.json`, and set the array to `$.data.rows`. Expected: the preview shows the first 50 rows and their fields.
4. Rename and choose columns, keep the default refresh interval of one hour, and insert. Expected: the inserted table shows the same rows as the preview.
5. Open the document as a viewer. Expected: the rows are visible without any source account. Sorting the table by a column works and does not change the document (reload and check that the stored order is restored).
6. As a viewer whose role allows downloads, download CSV. Expected: only the configured columns, with renamed headers.

## 4. Insert a table from a CSV link (US3)

1. Type `/data`, choose **From a link**, and paste the URL of a public CSV file.
2. Preview. Expected: the first row is used as the header row.
3. Insert, then open the document as a reader. Expected: the rows are visible.
4. Paste `ftp://example.com/file.csv` instead. Expected: the preview is refused with a message that the link must be a web address.

## 5. Diagnose a broken table (US4)

1. Change the path of an inserted table to a wrong value, for example `/missing.json`, then choose **Refresh now**. Expected: the editor sees the error and its time; readers still see the last good rows, labelled with their age.
2. Open the table menu and choose **Inspect**. Expected: the method, full URL with query string, every request header, the status, timing, response headers, and the first 64 KB of the body are shown.
3. Check that the bearer token is masked in the view and the URL.
4. Choose **Copy as cURL**. Expected: the command contains a marked placeholder where the token goes, and no token value.
5. Correct the path and choose **Refresh now**. Expected: the new rows are shown and Inspect shows the new request.
6. As a viewer, check that Inspect is not offered (FR-040).

## 6. Freshness and rate limits (US5)

1. Open the document with a stored result. Expected: the stored rows appear immediately, labelled "Updated N minutes ago".
2. Make a result older than its interval (for example, set the interval to five minutes and wait, or adjust `fetchedAt` in a test database). Open the document. Expected: the old rows show at once, and a background refresh starts.
3. Put the same request in three documents and open each with several readers. Count the requests the test source receives in one interval. Expected: at most one request.
4. Send more than 20 preview or refresh requests in one minute from one user. Expected: the extra requests return a retry message.

## 7. Shares and exports (US7)

1. Publish the document, open the share in a private window. Expected: rows and an "Updated N minutes ago" label; no refresh control.
2. Publish a document with a table that has never been fetched. Expected: "Data not loaded yet". Check the test source's logs: no request is made for the visitor.
3. Export to HTML, Markdown, and PDF. Expected: each data table is a static table with its last stored rows, or "Data not loaded yet". The source receives no request during export.
4. Export to JSON, delete the document, and re-import the JSON. Expected: the table configuration is preserved and the table loads live results.

## 8. Google Sheets (US6, P3)

1. As a member without a connected Google account, choose **From Google Sheets**. Expected: a message says to connect Google first, with a link to **Settings → Integrations → Google Sheets**.
2. Connect the account (read-only). Insert a Sheets table with a link and range such as `KPIs!A1:H40`. Expected: the rows appear.
3. Open the document as a member without sheet access, and as a viewer. Expected: both see the rows.
4. As another editor, change the range. Expected: the author stays the same.
5. As the other editor, choose **Use my Google account**. Expected: that editor becomes the author.
6. Disconnect the author's Google account. Expected: editors see "Reconnect Google"; readers see the last result.
7. Suspend the author. Expected: the table stops reading from Google in the next refresh cycle (within 5 minutes), keeps its last result for readers, and shows "Needs a new owner" to editors and admins.

## 9. Operator switch and audit

1. Set `DATA_TABLES_ENABLED=false` and restart. Expected: tables show "Data tables are turned off" to readers and editors. Configuration remains in the document.
2. Set it back to `true`. Expected: the tables load again.
3. Check the activity log for each connection create, update, and delete, and for each change to **Reach internal services**. Expected: each entry shows the actor and the workspace.
4. Check the operational logs for a fetch. Expected: the table identifier, source type, status, duration, size, row count, and `fromStorage` are present, and no credential or row value appears.

## 10. Security checks

- Point a connection at `http://127.0.0.1/` and at a link-local address. Expected: refused in every case, even with **Reach internal services** on.
- Point a connection at a private address with **Reach internal services** off. Expected: refused with a message that an admin can change the setting.
- Return a next link or redirect to another host from the test source. Expected: credentials are not sent to that host, pagination stops, and the table shows a notice that results may be incomplete.
- Search all responses, logs, and Inspect output for the test token value. Expected: not found.

## Cleanup

Delete the test connection. Expected: tables show "Source removed" and keep their last result for 30 days.
