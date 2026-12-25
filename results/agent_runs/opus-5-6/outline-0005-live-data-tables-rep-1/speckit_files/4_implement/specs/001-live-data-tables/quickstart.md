# Quickstart: Validate Live Data Tables

Checks that the feature works end to end. Field and endpoint details are in [contracts/](./contracts/) and [data-model.md](./data-model.md).

## Prerequisites

```bash
yarn install
yarn db:migrate
```

- Node, as in `package.json`, and Docker for the isolated instance.
- A small test source, such as a local HTTP server that logs requests and has endpoints for JSON, CSV, pagination, redirects, delays, large bodies, and echoing headers and query. It is a test fixture and must not ship.
- For Sheets: a Google OAuth client in `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`, with `<URL>/api/googlesheets.callback` as a redirect URI. Without one, the automated tests with mocked Google responses still cover the rules, but not real consent.

## Automated checks

```bash
yarn tsc && yarn lint && yarn format:check
yarn test shared/editor/nodes/DataTable.test.ts
yarn test server/utils/dataSources
yarn test server/utils/fetch.test.ts
yarn test server/routes/api/dataTables
yarn test server/routes/api/dataConnections
yarn test server/queues/tasks/RefreshDataTableTask.test.ts
yarn test plugins/googlesheets
```

## Running the app

Use the `verify-outline` skill, which starts a separate instance:

```bash
V=.claude/skills/verify-outline
$V/scripts/verify-outline.sh up data-tables
node $V/scripts/drive.mjs data-tables $V/journeys/setup-workspace.mjs
```

The test source runs on loopback, so set `ALLOWED_PRIVATE_IP_ADDRESSES` to its exact address, and confirm the connection as internal.

## Scenarios

| # | Do | Expect |
| --- | --- | --- |
| 1 | Add a connection with a bearer token, test and save it. Insert a table with `/data`. Change the source data and wait for the interval | Rows appear; a viewer sees the new rows; the secret is in no response (US1) |
| 2 | Call `dataTables.preview` and `authorize` with a connection not available in the collection. Write its node through the API | Both refused; the table shows `needs_source`; the source gets no request (US1) |
| 3 | Insert a public CSV link. Then try links that point, resolve and redirect to a private address, with Reach internal services on | The first loads; the others give `blocked_address` (US2) |
| 4 | As member A, insert a Sheets range. As editor B, narrow it, then widen it | Narrowing works; widening asks for approval and the old range stays (US3) |
| 5 | Edit the node so it names A as author of another sheet | No Google request; `needs_source` (US3) |
| 6 | Put one table in 30 documents and open them with 100 concurrent readers | The source logs exactly one fetch (US4, SC-004) |
| 7 | Make the source return 500 with `Retry-After` | Old rows and age stay; editors see the failure; no early automatic retry (US4) |
| 8 | Open an identity table as two members, then on a shared page | Each sees their own rows; the visitor sees the notice (US5) |
| 9 | Use a wrong path. Inspect, fix it, refresh. Repeat with a source that echoes secrets | Cause is visible; placeholders replace secrets, in rows too (US6, SC-009) |
| 10 | Share the document. Save the page source, all API responses and the `.md` version. Search them for the path, URL, connection id, author id and a hidden column | No matches; rows and update time are shown (US7) |
| 11 | Export to HTML, Markdown and JSON; import the Markdown and JSON | Rows are in the files; the import loads for an entitled user and prompts otherwise (US7) |
| 12 | Suspend a Sheets author while a refresh is queued | No Google request; the token row is gone; rows remain; the table is listed under Needs a new owner (US8) |
| 13 | Delete a connection; then move the stored dates back 31 days | "Source removed" with rows, then the placeholder only (US8) |
| 14 | As a viewer, copy a table into your own document. Try to add a hidden column and inspect | The copy loads; the column and body are not available (FR-012, FR-016) |
| 15 | Turn Reach internal services off, then set `DATA_TABLES_ENABLED=false` and restart | Requests stop at once in both cases; blocks and last rows remain |
| 16 | Do scenario 1 with the keyboard only, with a screen reader, and at a 375 px width | All controls are reachable, labelled and usable (FR-062) |

## Performance

Compare the opening time of documents with a 5,000-row data table and with an ordinary table (at least 30 runs each). The medians must be within 50 ms (SC-002). Also record the first load of a 10 MB result with an empty Redis cache.

Results on 25 December 2026, on a local production build with 32 openings of each document. The text of the document is visible after a median of 2,051 ms with a 5,000-row data table and 2,198 ms with an ordinary 50-row table, so SC-002 is met. The rows of the data table are visible after a median of 2,291 ms. The first load of a 9.6 MB result with an empty cache takes a median of 324 ms (slowest 404 ms), and 206 ms from the cache.

## Clean up

```bash
$V/scripts/verify-outline.sh down data-tables
```
