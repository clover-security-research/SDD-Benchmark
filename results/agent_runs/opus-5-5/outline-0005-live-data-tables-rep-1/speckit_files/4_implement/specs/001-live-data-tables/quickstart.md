# Quickstart: Validating Live Data Tables

**Feature**: `001-live-data-tables` | **Plan**: [plan.md](./plan.md)

This guide lists the checks that show the feature works end to end. It does not contain implementation code. Endpoint shapes are in [contracts/api.md](./contracts/api.md), outbound request rules in [contracts/outbound-requests.md](./contracts/outbound-requests.md), and the block format in [contracts/data-table-node.md](./contracts/data-table-node.md).

## Prerequisites

- Node and Yarn versions from `package.json`, Docker for PostgreSQL and Redis (`docker compose up -d redis postgres`).
- `yarn install`, then `yarn db:migrate` to create `data_connections`, `data_table_results`, `data_table_usages` and `data_table_sheet_grants`.
- `.env` with `DATA_TABLES_ENABLED=true` (the default). For Google Sheets checks, also set `GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET` with the Sheets API enabled in the Google project.
- A test source. Unit and API tests mock outbound requests with `msw` (already a dev dependency) or a local test HTTP server; note that `server/utils/__mocks__/MutexLock.ts` exists, so single-flight tests must use the real lock in an isolated file (`// @vitest-isolate true`). For manual runs, use any local HTTP server that serves JSON and CSV and logs each request, allowlisted with `ALLOWED_PRIVATE_IP_ADDRESSES=127.0.0.1`.
- Turn on the workspace beta preference **Live data tables** in Settings → Preferences.
- For the five-minute background refresh, run the `cron` service (`SERVICES=…,cron`) or call `POST /api/cron.fiveMinutes` with `UTILS_SECRET` every 5 minutes.

## Automated checks

Run single files, as `AGENTS.md` prefers:

```bash
yarn test server/utils/dataTables/DataTableUrl.test.ts        # path escape rules (FR-018)
yarn test server/utils/dataTables/DataTableFetcher.test.ts    # limits, redirects, pagination, network policy (FR-019–FR-024)
yarn test server/utils/dataTables/DataTableParser.test.ts     # JSON rowsPath, CSV headers, 5,000-row cut (FR-021)
yarn test server/utils/dataTables/DataTableRedactor.test.ts   # secrets never in snapshot/cURL/errors (FR-002, FR-034)
yarn test server/commands/dataTableRefresher.test.ts          # single-flight, keep last good rows (FR-031, FR-032)
yarn test server/routes/api/dataConnections/dataConnections.test.ts
yarn test server/routes/api/dataTables/dataTables.test.ts
yarn test server/queues/tasks/RefreshDataTablesTask.test.ts
yarn test server/queues/processors/DataTableGrantsProcessor.test.ts
yarn test shared/editor/nodes/DataTable.test.ts               # schema, ids repair, Markdown round-trip
yarn test server/models/helpers/DataTableHelper.test.ts       # public stripping, export inlining
```

Then `yarn lint`, `yarn tsc`.

## Validation scenarios

Each scenario lists what to do and what must be observed. Scenario numbers map to spec user stories.

### S1 — Connection and table (US1)

1. As an admin, create a connection with bearer sign-in and **Available in: all collections**; click **Test**. Expect the status code and timing. Reopen it: the secret field shows only that a secret is set. `dataConnections.info` response contains `hasSecret: true` and no secret value.
2. As a member (non-admin), open Settings → Data: the list shows name, sign-in type, creator, availability; no edit/delete/open controls; `dataConnections.info` returns 403.
3. As an editor in a collection, type `/data`, choose **From a connection**, enter `/stock?warehouse=RTM`. Expect up to 50 preview rows and detected columns; for a nested JSON response choose `data.rows`; for CSV the first row is headers.
4. Pick and rename columns, choose 15 minutes, insert. Expect the ordinary table look and "Updated just now".
5. Open as a viewer and as a guest: rows appear; sorting/filtering does not change the document (no new revision).
6. Restrict the connection to another collection, then: the picker no longer offers it; the existing table shows "This connection is not available in this collection" to editors with rows hidden; the source log shows no request.

### S2 — Freshness and sharing of results (US2, SC-004)

1. Put the same table on 30 documents (duplicate the document). Open all of them as several users within the interval. Source log: one request.
2. Set one copy to 15 minutes and another to 1 hour; after 15 minutes the next load triggers exactly one refresh.
3. Make the source fail: tables keep the previous rows and age; editors see the failure notice.
4. Serve 6,000 rows: the table shows 5,000 and the "rows were cut" notice.
5. Fire 20 concurrent `dataTables.load` calls on an expired table: one source request (FR-031).
6. Call `dataTables.refresh` 21 times within a minute as one editor: the 21st returns 429 and the UI shows "Try again in a moment".
7. A "manual only" table is never refreshed by `RefreshDataTablesTask`.

### S3 — Inspector and redaction (US3, SC-008)

1. Use a wrong path; open **Inspect**: method, full URL, headers, 404, timing, response headers, body excerpt, parse error.
2. For each sign-in type, confirm the secret value appears nowhere in the inspector, the copied cURL, `data_table_results.snapshot`, the server logs, or error messages (search for the literal value, URL-encoded value and base64 basic-auth value).
3. As a viewer, `dataTables.inspect` returns 403 and no **Inspect** menu item is shown.

### S4 — Quick links and network rules (US4, edge cases)

1. A public CSV link previews and inserts.
2. Links to `127.0.0.1`, `10.0.0.5`, `169.254.169.254`, a hostname resolving to a private address, and a public URL redirecting to a private address are refused with the public-addresses message, even with **Reach internal services** on.
3. Connection paths `https://evil.example/x`, `//evil.example`, `user@evil.example/x`, `..%2f..%2fadmin`, `\\evil` are rejected in the preview.
4. A connection redirect or next link to another origin is not followed and the notice is shown; the other origin receives no `Authorization` header.
5. A 15 s+ slow source and an over-10 MB body stop with an error, and memory stays bounded (the reader stops at the limit).

### S5 — Google Sheets (US5)

1. Connect Google in Settings → Integrations → Google Sheets. Insert a Sheets table with range `KPIs!A1:H40`; a viewer without sheet access sees the rows.
2. Another editor changes columns: author unchanged. Changes the range: they become author (or are prompted to connect Google; nothing is read with the previous author's token).
3. Paste a block with a crafted `authorId` naming another member into a different document: `dataTables.load` returns `needsAuthor` and the Google API receives no call.

### S6 — Reader identity (US6)

1. Enable **Send reader identity** on a connection to an echo endpoint. Two members load the same table within one interval: each sees only their own rows; `dataTables.inspect` shows each their own request.
2. On a public share and in HTML/Markdown exports the table shows "This table is only available to signed-in readers"; background refresh sends no requests for it.

### S7 — Shares and exports (US7)

1. Publish a share. As an anonymous visitor: rows and age label, no refresh control. Inspect the share's `documents.info` payload: `data_table` attributes contain only `id`.
2. A table never loaded shows "Data not loaded yet" on the share; the source receives no request.
3. `dataTables.load` with that `shareId` and a document outside the share returns 404.
4. Export HTML, Markdown (and PDF where available): static tables, no source requests. Export JSON, re-import into the same workspace: tables load again under normal rules; re-import into another workspace: "Source removed".

### S8 — Offboarding and deleted connections (US8)

1. Suspend a Sheets author: no further Google API calls; tables show the last result; they appear under Settings → Data → **Needs a new owner**. Reassign in bulk to a member with Google connected: the next refresh uses the new owner's token.
2. Reactivate the original author without reassigning: no reads until they sign in again and their Google token is valid.
3. Delete a connection: its tables show "Source removed" with the last result; after the 30-day cleanup only the placeholder remains.

### S9 — Feature off

Set `DATA_TABLES_ENABLED=false` (or turn off the workspace preference): tables show "Live data tables are disabled", no source requests, and the document JSON still contains every table's configuration.

## In-app verification

The `verify-outline` project skill can launch an isolated instance and drive S1, S3, S4 and S7 in a headless browser for screenshots and database checks.
