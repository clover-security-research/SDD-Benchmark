# Quickstart & Validation Guide: Live Data Tables

**Feature**: `001-live-data-tables` | **Plan**: [plan.md](./plan.md)

This guide proves the feature works end to end. Endpoint shapes are in [contracts/api.md](./contracts/api.md), content formats are in [contracts/editor-node.md](./contracts/editor-node.md), and entities are in [data-model.md](./data-model.md).

## Prerequisites

- Node and Yarn as in `package.json`, plus Postgres and Redis (the repository's usual development setup, `.env` from `.env.sample`).
- `yarn install` and `yarn db:migrate` (applies the new `data_connections`, `data_table_results`, `data_table_usages` and `data_table_sheet_authorizations` migrations).
- Optional for Sheets: `GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET` with the Sheets API enabled on the Google project.
- `.env` contains `DATA_TABLES_ENABLED=true` (the default). For internal-reach checks, also set `DATA_CONNECTIONS_ALLOWED_IP_ADDRESSES=10.0.0.0/8,0.0.0.0/0` (the second entry checks that loopback and metadata stay blocked anyway).
- A local test source. Any small HTTP server that serves the following works:
  - `/stock` returns `{"items":[{"sku":"A-1","qty":12}], "next": "/stock?page=2"}`, with page 2 and no `next`.
  - `/regions.csv` returns CSV.
  - `/echo` echoes request headers in its JSON body.
  - `/redirect?to=` returns a 302.
  - It counts requests per path.

## Automated checks

Run the targeted tests (do not run the whole suite):

```bash
yarn test shared/utils/dataTable/jsonPath.test.ts
yarn test shared/utils/dataTable/curl.test.ts
yarn test shared/utils/csv.test.ts
yarn test shared/editor/nodes/DataTable.test.ts
yarn test server/utils/DataConnectionHelper.test.ts
yarn test server/utils/DataFetcher.test.ts
yarn test server/utils/dataTable/parse.test.ts
yarn test server/routes/api/dataConnections/dataConnections.test.ts
yarn test server/routes/api/dataTables/dataTables.test.ts
yarn test server/queues/tasks/RefreshDataTablesTask.test.ts
yarn test server/queues/processors/UserSuspendedProcessor.test.ts
yarn test server/models/helpers/DocumentHelper.test.ts
yarn tsc && yarn lint
```

Expected outcome: all pass. The security-critical cases these files must cover:

| Area | Must prove |
|------|-----------|
| Secrets (SC-007) | `dataConnections.list/info` responses, `dataTables.inspect` snapshots, stored `snapshot` JSON, `Logger` calls and event data contain no secret substring. This holds for all of `bearer`, `header`, `query` and `basic`. |
| Network (FR-007/8/10) | Link tables are refused for `127.0.0.1`, `10.x`, `169.254.169.254`, `[::1]`, DNS names resolving to them, and redirects into them. Connection tables reach `10.x` only with `dataReachInternal` on and the env list set. Loopback and metadata stay refused even with `0.0.0.0/0` listed. `ALLOWED_PRIVATE_IP_ADDRESSES` does not affect link tables. |
| Path join (FR-013) | `//evil`, `https://evil`, `@evil`, `/../x`, `/%2e%2e/x` and `\\evil` are rejected. `/stock?warehouse=RTM` is accepted. |
| Cross-origin (FR-014) | A redirect or `next` to another origin carries no `Authorization`, key or identity, and pagination stops at the cross-origin `next`. |
| Limits (FR-015/16) | A 12 MB body stops at 10 MB with `too_large`. 6,000 rows give 5,000 rows and `truncated`. A 16 s delay gives `timeout`. There are at most 5 redirects and 20 pages. |
| Sharing (FR-024/25/26) | 30 documents and 300 `results` calls produce one source request. Another workspace with the same URL produces its own request. Personalized readers A and B get separate results. |
| Availability (FR-019) | A block pasted into a collection where the connection is unavailable gives `not_available`, no source request, and the last cached rows. A connection id from another team gives `source_removed`. |
| Shares (FR-030/32) | `results` with `shareId` for a document outside the share is refused. No fetch is scheduled from a share. A personalized table gives `personalized_signin_required`. |
| Sheets binding (FR-038–41) | Changing the range in content without authorize gives `needs_authorization` and no Google call. Duplicating the document gives `needs_authorization`. A suspended author gives no Google call (SC-008). |
| CSV (FR-021) | Cells starting with `=`, `+`, `-`, `@`, `\t` or `\r` are prefixed with `'`. Hidden columns are absent. |
| Markdown (FR-011) | The `datatable` fence round-trips inside lists and blockquotes, and an export followed by an import restores the node. |

## Manual end-to-end scenarios

Use the `verify-outline` skill (isolated instance, headless browser, screenshots and DB checks), or a local `yarn dev`.

1. **US1, connection table**: As admin, open **Settings → Data**. Create "Inventory API" with a bearer token, available in "Finance". Then:
   - Click **Test**. You should see the status code.
   - Reopen the connection. You should see "Secret set" with **Replace**, and no value.
   - As a Finance editor, use **Insert → Data table → From a connection** with path `/stock` and pick `$.items`. Expect a preview of ≤ 50 rows, then rename a column, set 5 minutes and insert.
   - As a viewer, the rows and "Updated just now" show, and sorting is not saved after a reload.
2. **US2, one request per interval**: Duplicate the document 30 times and open each one. The test source counter for `/stock` increases by 1. Then flush Redis (`redis-cli FLUSHDB`) and reload. Rows still show from Postgres.
3. **US3, inspector**: Set a wrong `rowsPath` and open **Inspect**. You should see the request URL, headers with `Authorization: Bearer <connection secret>`, the status, and the body excerpt. **Copy as cURL** contains the placeholder. As a viewer, calling `dataTables.inspect` returns 403.
4. **US4, link table**: Insert from `http://127.0.0.1:<port>/regions.csv`. You should get the public-address error. A public CSV URL works.
5. **US5, Sheets**: Connect Google under **Settings → Integrations → Google Sheets** and insert `KPIs!A1:H40`. Then:
   - A second member without sheet access sees the rows.
   - The second member changes the range. They see "Needs authorization", and readers still see the old rows.
   - **Use my Google account** makes them the author.
6. **US6, share and export**: Publish a share and open it signed out. You should see the rows and the "Updated …" label, with no menu. In a new table without a result, the share shows "Data not loaded yet" and the source counter does not change. Export the document as HTML, Markdown and PDF. Each has a static table. JSON export followed by import restores a working table.
7. **US7, personalized**: Enable **Send reader identity** and open the table as A and as B. `/echo` shows each user's own email, and the inspector shows only your own request.
8. **US8, offboarding**: Suspend the Sheets author. No further Google API calls are made, and the table appears under **Needs a new owner**. Reassign it to a connected member. That member is notified and the table refreshes. Delete the connection, and documents show "Source removed" with the last rows.
9. **Disabled**: Set `DATA_TABLES_ENABLED=false` and restart. Tables render their last result statically, or "Data tables are turned off". The insert entry is hidden, and the source counter does not change.

## Observability check

Fetch log lines (`Logger.info("dataTables", …)`) include `tableId`, `sourceType`, `status`, `durationMs`, `bytes`, `rows` and `cache` (`hit` or `miss`). Search the logs of the scenarios above for the test token, `user@example.com` and body strings. There should be no matches (FR-045).
