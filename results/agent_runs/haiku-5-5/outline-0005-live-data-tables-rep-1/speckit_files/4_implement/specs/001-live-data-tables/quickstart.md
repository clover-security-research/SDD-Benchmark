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

## End-to-end results (T102)

**Run**: verify-outline instance `t102` from checkout commit `a172a1775` plus the uncommitted working tree. The instance ran with `DATA_TABLES_ENABLED=true`, and the `dataTablesBeta` team flag was set directly in the verify database. Both settings are verify-only and nothing was committed. The workspace is `Verify Co`, with one admin and no other users.

**Harness changes (outside the repo)**: the verify-outline launcher needed `rsync` and `openssl`, which this host lacks. A patched copy in `~/t102-verify-scratch` replaced them with `tar` and Python, and forwarded `DATA_TABLES_ENABLED`. Playwright ran on the host with a Chromium build from `@sparticuz/chromium` and its bundled libraries and fonts, since the stock Chromium lacked system libraries.

**Test source**: a plain `http.server` on the host's private address `172.23.185.2:8765`, serving `data.json` and `data.csv` from `~/t102-data`. Loopback (`127.0.0.1`) is refused even with **Reach internal services** on, as the setting's own text says and as section 10 expects, so the private address was used. The connection used `http`, not `https`, because the source is plain HTTP. The test token is the fake value `tok_FAKE_T102_not_a_real_secret`.

**Screenshots**: `specs/001-live-data-tables/e2e/` (PNG, prefixed by story; names beginning `fail`, or `cleanup-01`, mark failing states). **Traces** (`trace.zip`) and `console.log` / `network.log` for every journey are in `~/.cache/outline-verify/evidence/t102/<journey>-<timestamp>/`, outside the repo.

### 1. Migrate the database

- PASS. The three tables exist, and `db:migrate:status` shows no pending migrations.

### 2. Create a connection (US1)

- PASS, step 1-2: admin opens Settings → Data and creates `Test API` with Bearer token (`us1-01-form-bearer.png`).
- PASS, step 3: Test returns "The address responded with HTTP 200." Nothing is saved before Save (`us1-02-test-result.png`).
- PASS, step 4: Save lists the connection (`us1-03-connection-listed.png`).
- PASS, step 5: reopened, "A secret is set" is shown; the secret value and input are not shown (`us1-04-reopened-secret-hidden.png`).
- PASS, step 6: `ftp://example.com` is refused with "The address must use http or https."; nothing saved (`us1-05-ftp-refused.png`).
- NOT RUN, step 7: a non-admin member. The instance has one user and no mail sender to invite one.
- Deviation: a first attempt with `http://127.0.0.1:8765` returned "The source address is not allowed." (`us1-fail-02-loopback-test-first-attempt.png`). This is expected behaviour per section 10, not a failure.

### 3. Insert a table from a connection (US2)

- PASS, picker and path: the slash menu opens the dialog, and the Connection picker offers `Test API`. Path `/data.json` with `$.data.rows` previews four rows (`us2-01-preview.png`). Not checked: that the picker filters to connections available in the collection; only one connection existed.
- **FAIL, step 4: insert does not show the preview rows.** After insert the table shows "Data not loaded yet". It was still in that state after 8 seconds and after a reload (`us2-02-inserted-not-loaded.png`, `us2-03-still-not-loaded-after-8s.png`, `us2-fail-04-reload-still-not-loaded.png`). No `data_table_results` row is created on insert. The first `dataTables.result` call returned 404, and nothing refreshes the table. Only a manual **Refresh now** loads the rows (`us2-05-before-refresh-now.png`, `us2-06-after-refresh-now-rows.png`).
- NOT RUN, step 4 rename and column choice: not exercised.
- PASS, step 5 (editor part): sorting by revenue is local, ascending, and leaves the stored document unchanged (`us2-07-sorted-locally.png`). After reload the order is restored (`us2-08-reload-order-restored.png`).
- NOT RUN, step 5 (viewer part): no viewer account.
- PASS, step 6 (admin only): CSV download gives header `id,name,region,revenue` and 5 lines (`us2-09-csv-downloaded.png`). Renamed headers and a viewer download were not checked.

### 4. Insert a table from a CSV link (US3)

- PASS, steps 1-2: From a link with `http://172.23.185.2:8765/data.csv` previews `Customer, Region, Score` with the first row as headings (`us3-02-csv-preview.png`).
- PASS, step 3, insert: table inserted (`us3-03-csv-inserted.png`).
- **FAIL, step 3, reader view**: the table never loads, so readers see "Data not loaded yet". This is the same defect as section 3, step 4. The public reader view is in `us7-02-public-page-never-fetched.png`. The signed-in reader view was not run.
- PASS, step 4: `ftp://example.com/file.csv` shows "The link must be a web address starting with http or https" inline. Preview and Insert are disabled (`us3-01-ftp-refused.png`).

### 5. Diagnose a broken table (US4)

- PARTIAL, step 1: a missing source file produces the error "The source returned HTTP 404." Readers keep the last good rows (`us4-03-refresh-error-rows-kept.png`). The path could not be changed: this checkout has no editor for an inserted table's path. The failure was simulated by moving the scratch `data.json` away and restoring it.
- PASS, step 2: Inspect shows method, full URL, headers, status, timing, response headers and body (`us4-01-inspect.png`). For the failed request it shows the URL (`us4-04-inspect-failed-request.png`). The failed request's status line was not machine-checked.
- PASS, step 3: `Authorization: Bearer [redacted]` in the view. The token value does not appear in Inspect output.
- PASS, step 4: Copy as cURL returns `Authorization: Bearer <DATA_CONNECTION_SECRET>`, with no token value. Toast "Copied as cURL" (`us4-02-copy-as-curl-toast.png`, `us4-05-copy-as-curl-placeholder.png`).
- PASS, step 5: after restoring the file and running Refresh now, the rows return (`us4-06-restored-source-rows.png`).
- NOT RUN, step 6: Inspect hidden for viewers. No viewer account.

### 6. Freshness and rate limits (US5)

- PASS, step 1: stored rows appear at once with "Updated N minutes ago" (`us5-01-stale-rows-shown-at-once.png`).
- PASS, step 2: with the result two hours old and a one-hour interval, the old rows show at once and one background request to the source follows. Note: the due check uses the table's block interval, not the stored row's `refreshInterval`.
- NOT RUN, step 3 (three documents, several readers, at most one request per interval). Not run for time. Identical requests share one cache row across documents, which the cache key supports.
- NOT RUN, step 4 (more than 20 requests per minute). Not run for time.

### 7. Shares and exports (US7)

- PASS, step 1: the published share shows rows and "Updated 1 minute ago" with no refresh control (`us7-01-public-page-with-rows.png`). The source received no request from the visitor (request count unchanged).
- PASS, step 2: a never-fetched table shows "Data not loaded yet" on the public page (`us7-02-public-page-never-fetched.png`). The source received no request. This used the CSV table because the JSON request had already been cached by another document.
- PASS, step 3, HTML: the never-fetched table exports as "Data not loaded yet" with no source request (`us7-03-html-export-never-fetched.png`). PASS, Markdown: the exported `.md` contains the stored rows (Acme, Globex and so on).
- **FAIL / not available, step 3, PDF**: the Export menu offers Markdown, HTML, TextBundle and Print. There is no PDF download.
- NOT RUN, step 4 (JSON export, delete, re-import): not run for time.
- Note: a test that assumed the JSON table was never fetched failed for that reason (`us7-fail-01-premise-shared-cache.png`). The result cache is keyed by request, so one fetch serves every document with the same request.

### 8. Google Sheets (US6)

- PASS, step 1: without a Google account, the Sheets tab says "Connect your account in Settings → Integrations → Google Sheets." The link was not clicked (`us6-01-sheets-without-google.png`).
- NOT RUN, steps 2-7: these need a real Google account and OAuth client. None are configured in the verify instance, so they were not faked.

### 9. Operator switch and audit

- NOT RUN, steps 1-2 (`DATA_TABLES_ENABLED=false`): would need a server restart. Not in the requested story set.
- PASS, step 3 (audit): events recorded for two `dataConnections.create`, three `team.dataTablesReachInternal` changes and one `dataConnections.delete`. Actor and workspace columns were not inspected in detail.
- PASS, step 4 (operational log): "Data table refresh" lines carry `blockId`, `cacheKey`, `sourceType`, `status`, `durationMs`, `sizeBytes`, `rowCount`, `fromStorage`. The token appears in no log.

### 10. Security checks

- PASS: `http://127.0.0.1:8765` with Reach internal on: "The source address is not allowed." (`sec-01-loopback-refused.png`).
- PASS: `http://169.254.169.254/` (link-local) with Reach internal on: refused (`sec-02-link-local-refused.png`).
- PASS: `http://172.23.185.2:8765` with Reach internal off: "The address is not reachable from this workspace. An admin can change Reach internal services in Settings." (`sec-03-private-refused-reach-off.png`). The setting was restored to on.
- NOT RUN: redirect or next-link to another host. The test source does not redirect.
- PASS: token search. The value appears in zero server-log lines, zero HTTP source-log lines, no evidence log or JSON file, no event rows, no result rows and no document content.

### Cleanup

- PASS: deleting `Test API` succeeds and the table shows "Source removed. The last result is shown." (`cleanup-01-source-removed-rows-missing.png`).
- **FAIL: the last result is not shown.** The notice promises it, but no rows render, although the `ok` result with four rows is still in `data_table_results`. The server returns `result: null` on the removed-source branch.

### Suspected bugs

1. **Inserted table never loads without a manual refresh.** The read path enqueues a refresh only when a stored result exists (`server/routes/api/dataTables/dataTables.ts`, `dataTables.result` handler around lines 130-150). `DataTableScheduleTask` selects only existing `DataTableResult` rows (`server/queues/tasks/DataTableScheduleTask.ts` around lines 44-56). Insert creates no result, and the first `dataTables.result` returns 404 (block not yet saved), which the view does not retry (`app/editor/components/DataTable/DataTableView.tsx`, load effect; line not pinned).
2. **Removed source drops the stored rows.** `server/routes/api/dataTables/dataTables.ts` lines 118-127 and 429-435 return `result: null` for `sourceState`. `server/routes/api/dataTables/result.test.ts` lines 402-403 assert `rows` is `[]`, which locks in the behaviour contrary to the quickstart cleanup section and the UI copy.
3. **"Pagination information not available in response" toast** on Settings → Data and in the table source picker. `app/stores/base/Store.ts` lines 547-555 (`fetchAll` invariant) is reached from `app/scenes/Settings/Data.tsx:49` and `app/editor/components/DataTable/SourcePicker.tsx:53`. `server/routes/api/dataConnections/dataConnections.ts` lines 58-62 returns no pagination.
4. **Post-insert editing gap.** No UI in this checkout changes an inserted table's path or columns, so quickstart sections 3.4 (renames) and 5.1 (correct the path) cannot be run as written.
5. **PDF export** is not offered. The Export menu has Print only (quickstart 7.3 expects PDF).

### Not run

Viewer and member checks (sections 2.7, 3.5, 4.3, 5.6), freshness load checks (6.3, 6.4), JSON re-import (7.4), Google Sheets steps 2-7 (section 8), operator switch (9.1-9.2), and the redirect check (10). The verify instance and containers were stopped after the run.

## Fix results (after T102)

These fixes address the defects in the end-to-end results above. The browser re-check is still needed: the verify-outline run that produced the evidence has not been repeated.

- **D1, inserted table never loads (US2, critical).** The read route `dataTables.result` now enqueues one `DataTableRefreshTask` for a block that has no stored result. The task carries the request as a seed, so the first fetch can run before a result row exists, and the Redis gate and job id keep concurrent readers to one enqueue. The read path still never waits for the source. In the editor, `DataTablesStore.pollResult` reads the result at once and then every 3 seconds, at most 20 times, while the table is `not_loaded` or has no rows. Polling stops when the state changes, after the bound, or when the table unmounts. Files: `server/routes/api/dataTables/dataTables.ts`, `server/routes/api/dataTables/helpers.ts`, `server/queues/tasks/DataTableRefreshTask.ts`, `app/stores/DataTablesStore.ts`, `app/editor/components/DataTable/DataTableView.tsx`. Tests: `server/routes/api/dataTables/result.test.ts` (enqueues exactly one refresh for a block with no result), `server/queues/tasks/DataTableRefreshTask.test.ts` (fetches the seed request and stores the first result), `app/stores/DataTablesStore.test.ts` (the poll stops after the bound, on rows, and on abort). The scheduler `DataTableScheduleTask` is unchanged, because the first refresh now comes from the read path.
- **D2, removed connection drops rows (FR-006, US5 scenario 6).** A soft-deleted connection now returns `source_removed` with the last stored rows and columns, and the presenter keeps them. The lookup also reads `sendReaderIdentity` from the removed connection, so a reader-identity result keeps its key. Sources that are unavailable, such as connections from another workspace, still show no rows. The cleanup task (30 days) is unchanged. Files: `server/routes/api/dataTables/dataTables.ts`, `server/routes/api/dataTables/helpers.ts`, `server/presenters/dataTableResult.ts`. Tests: `server/routes/api/dataTables/result.test.ts` (asserts the kept rows, and reader identity), `server/presenters/dataTableResult.test.ts`. Shared pages and exports still show no rows for a removed source; that is unchanged.
- **D3, "Pagination information not available in response" (medium).** `dataConnections.list` now uses the `pagination()` middleware and `paginateQuery`, and returns `pagination` like the other list routes. `Store.ts` is unchanged. File: `server/routes/api/dataConnections/dataConnections.ts`. Test: `server/routes/api/dataConnections/dataConnections.test.ts` (returns pagination with the list).
- **D4, editors cannot change a table (US4, FR-028, FR-029).** The table menu has an **Edit** action for editors. It reopens the insert dialog in edit mode, prefilled from the node attributes, and saves through a new `updateDataTable` command in one transaction. The command keeps the block's `id` and `authorId`, so an edit never changes the author. An edit that does not change the source needs no new preview. Files: `shared/editor/nodes/DataTable.tsx`, `app/editor/components/DataTable/InsertDialog.tsx`, `app/editor/components/DataTable/DataTableMenu.tsx`, `app/editor/components/DataTable/DataTableView.tsx`. Tests: `shared/editor/nodes/DataTable.test.ts` (updates the attributes and keeps `id` and `authorId`; an unknown block is refused without a dispatch).

## Browser re-check (after fixes)

**Run**: verify-outline instance `recheck` from the working tree, with `DATA_TABLES_ENABLED=true` and the `dataTablesBeta` flag set in the verify database only. The source was a plain HTTP server at `172.23.185.2:8765`, serving `data.json` and `data-alt.json` from a scratch directory outside the repo. Screenshots are `specs/001-live-data-tables/e2e/recheck-*.png`.

- **D1, §3.4 inserted table loads without Refresh now**: PASS. The table showed `Acme` and the other rows 6.4 seconds after insert, without pressing Refresh now (`recheck-d1-03-rows-loaded-without-refresh.png`). Viewer check: NOT RUN, the instance has one user and no mail sender to invite a second user.
- **D4, edit an inserted table's path**: FAIL. The edit dialog previews the new path (`recheck-d4-00-edit-dialog-preview.png`), and Save closes it. The table still shows `/data.json` and the old rows, and the stored node keeps `path` `/data.json` (`recheck-d4-01-after-save-unchanged.png`). The block id is unchanged. Suspected cause: `shared/editor/lib/ExtensionManager.ts` lines 289-290 forward only the first argument to commands, so `editor.commands.updateDataTable(editTarget.blockId, attrs)` (`app/editor/components/DataTable/InsertDialog.tsx` line 484) drops `attrs`, and the command in `shared/editor/nodes/DataTable.tsx` line 279 then re-applies the unchanged attributes. The command unit test calls it with two arguments, so it does not catch this.
- **D2, deleted connection shows last rows (US5 scenario 6)**: PASS. The table shows "Source removed. The last result is shown." and the four stored rows (`recheck-d2-01-source-removed-rows-kept.png`).
- **D3, no pagination toast**: PASS. No "Pagination information not available" toast on Settings → Data, after saving a connection, or in the connection picker. Both `dataConnections.list` responses were 200 with `pagination` (`recheck-d3-01-settings-data-no-toast.png`, `recheck-d3-02-connection-picker-no-toast.png`).
- **US5 scenario 4, Refresh now confirmation**: PASS. The confirmation names the action and its effect, and Refresh returns 200 with the rows updated (`recheck-s5-01-refresh-confirmation.png`, `recheck-s5-02-after-refresh.png`). Observation: clicking Refresh now before the body save reached the server returned 404, and the confirmation stayed open with no visible error. This is a timing case, not part of this re-check.


## Browser re-check D4 (after command signature fix)

**Run**: verify-outline instance `d4-recheck` from the working tree (commit a172a1775 plus uncommitted paths), with `DATA_TABLES_ENABLED=true` and the `dataTablesBeta` team flag set in the verify database only. The team preference `dataTablesReachInternal` was already `true` (self-hosted default). The source was a plain HTTP server at `172.23.185.2:8799`, serving `data.json` (rows Acme, Globex, Initech) and `data-alt.json` (rows Zeta, Omega) from a scratch directory outside the repo. Screenshots are `specs/001-live-data-tables/e2e/d4-recheck-*.png`.

- **Step 1, data source served with Reach internal services on**: PASS, with a deviation. Serving on `127.0.0.1` failed at preview with "The source is not reachable from this workspace; an admin can change Reach internal services." even with the preference on, so the files were served on the host's non-loopback address instead.
- **Step 2, connection table inserted and rows load**: PASS. The table showed `Acme`, `Globex` and `Initech` 6.4 seconds after insert, without Refresh now (checked in the insert run's evidence in `~/.cache/outline-verify/evidence/d4-recheck/`, no screenshot copied).
- **Step 3, Edit opens and Save closes the dialog with the new path**: PASS. The path was pre-filled with `/data.json`, changed to `/data-alt.json`, previewed with `Zeta`, and Save closed the dialog (`d4-recheck-02-edit-dialog-new-path-preview.png`).
- **Step 4a, stored node updated and block id kept**: PASS. The `dataTable` node in `documents.content` changed `attrs.path` from `/data.json` to `/data-alt.json`, and `attrs.id` stayed `e352badd-fea4-41de-af6b-e9ff081e4005`. The command signature fix works: the attributes now reach the command.
- **Step 4b, table shows the new rows right after Save**: FAIL. The label reads `/data-alt.json`, but the rows are still `Acme`, `Globex`, `Initech` and the footer reads "Updated 3 minutes ago". No `dataTables.result` request was sent after Save, and the cached result row still has `request.path` `data.json`. Observed in `d4-recheck-03-after-save-old-rows.png`. The rows only change after a reload.
- **Step 5, change persists after reload**: PASS. After a page reload the table shows `Zeta` and `Omega` with the `/data-alt.json` label, and `Acme` is gone (`d4-recheck-04-after-reload.png`). The stored path is still `/data-alt.json` after reload.

Before-edit state: `d4-recheck-01-before-edit-old-rows.png`.

Open issue for the next fix: after a path change in the edit dialog, the editor does not request new rows for the table. The previous D4 FAIL (the stored node unchanged) is fixed; the remaining gap is the client refetch after the attribute change.

## Browser re-check D4 (after view refresh fix)

**Run**: verify-outline instance `d4-recheck2` from the working tree (commit a172a1775 plus uncommitted paths), with `DATA_TABLES_ENABLED=true` and the `dataTablesBeta` team flag set in the verify database only. The team preference `dataTablesReachInternal` was already `true`. The source was a plain HTTP server at `172.23.185.2:8821`, serving `data.json` (rows Acme, Globex, Initech) and `data-alt.json` (rows Zeta, Omega) from a scratch directory outside the repo. Screenshots are `specs/001-live-data-tables/e2e/d4-recheck2-*.png`.

- **Step 1, data served from two JSON files**: PASS. Both files were served on the host's non-loopback address; loopback was not used.
- **Step 2, connection table inserted and rows show**: PASS. The table showed `Acme`, `Globex` and `Initech` after insert (`d4-recheck2-01-before-edit-old-rows.png`).
- **Step 3, Edit changes the path and Save closes the dialog**: PASS. The path changed from `/data.json` to `/data-alt.json`, the preview showed `Zeta`, and Save closed the dialog. The stored node has `path` `/data-alt.json`, and the block id is `2861e563-ad7b-4356-abc2-301381060e08`. The id before the edit was not captured (a query in the journey returned no usable value), so id preservation is only partly shown here.
- **Step 4, new rows appear without reload within about 20 seconds**: FAIL. Twenty seconds after Save the table still shows `Acme`, `Globex` and `Initech` under the `/data-alt.json` label (`d4-recheck2-03-after-save-no-reload.png`). The server did create the new cached result for the new cache key (`data_table_results` row with `request.path` `data-alt.json`, status `ok`, rows Zeta and Omega, `fetchedAt` 20:30:22 UTC), so the server side works. The client did not show it. The journey did not record which `dataTables.result` requests the page sent after Save, so the cause on the client side is not yet known.
- **Step 5, new rows persist after reload**: PASS. After a page reload the table shows `Zeta` and `Omega` with the `/data-alt.json` label, and `Acme` is gone (`d4-recheck2-04-after-reload.png`).

The view refresh fix does not yet make the rows update without a reload. The next check is why the view does not re-read the result after the attribute change, or does not poll while the new result is pending.

## Browser re-check D4 (third, after alwaysRead poll)

**Run**: verify-outline instance `d4-recheck3` from the working tree (commit a172a1775 plus uncommitted paths), with `DATA_TABLES_ENABLED=true` and the `dataTablesBeta` team flag set in the verify database only. The source was a plain HTTP server at `172.23.185.2:8833` (host non-loopback address, Reach internal services preference left at its default `true`), serving `data.json` (rows Acme, Globex) and `data-alt.json` (rows Zeta, Omega) from a scratch directory outside the repo. Screenshots are `specs/001-live-data-tables/e2e/d4-recheck3-*.png`. The browser was the bundled Chromium 158 from `@sparticuz/chromium`, with `LD_LIBRARY_PATH` pointed at the bundled NSS libraries, because the Playwright Chromium build was missing system libraries (`libsmime3.so` and others).

- **Step 1, data served from two JSON files**: PASS. Both files were served on the host's non-loopback address; loopback was not used.
- **Step 2, connection table inserted and rows show**: PASS. The table showed `Acme` and `Globex` after insert (`d4-recheck3-01-before-edit-old-rows.png`). The block id was `6ec8c505-14a6-4b2d-a285-af2b8d19c608` with path `/data.json`.
- **Step 3, Edit changes the path and Save closes the dialog**: PASS. The path changed to `/data-alt.json`, the preview showed `Zeta`, and Save table closed the dialog.
- **Step 4, new rows appear without reload within about 30 seconds**: PASS. `Zeta` and `Omega` appeared 6.4 seconds after Save, `Acme` was gone, and the block id stayed `6ec8c505-14a6-4b2d-a285-af2b8d19c608` with path `/data-alt.json` (`d4-recheck3-03-after-save-no-reload.png`). The view made `dataTables.result` requests after the attribute change.
- **Step 5, new rows persist after reload**: PASS. After a page reload the table shows `Zeta` and `Omega`, `Acme` is gone, and the stored block id and path are unchanged (`d4-recheck3-04-after-reload.png`).

Observed, not a step failure: during the insert, the first `dataTables.result` request returned 404 (`Data table not found`), the console logged "Could not load the data table result", and the next requests returned 200 and showed the rows. The 404 happened before the block existed, so it does not affect the edit path.

Earlier attempt in the same instance: the first journey run used a block query that read `a->>'id'` instead of `a->'attrs'->>'id'`, so its before and after ids were empty. The reported results above come from a rerun on a fresh document with the corrected query.
