# Quickstart: validating Live Data Tables

## Prerequisites
- Dependencies installed (`yarn install`), Postgres and Redis running, migrations applied (`yarn db:migrate`).
- `DATA_TABLES_ENABLED` unset or `true`.
- A local test source: a tiny HTTP server returning JSON (`{"data":[{"name":"a","n":1}]}`) and a CSV file, with a bearer token check. For internal addresses, enable "Reach internal services" (default on when self-hosted).
- For Sheets: a Google OAuth client configured for the Google plugin and a test spreadsheet.

## Automated checks
```bash
yarn test server/utils/dataTables
yarn test server/routes/api/dataConnections
yarn test server/routes/api/dataTables
yarn test server/queues/tasks/RefreshDataTablesTask.test.ts
yarn test shared/editor/nodes/DataTable.test.ts
yarn tsc && yarn lint
```
Expected: all pass. Key cases covered: SSRF (loopback, link-local, metadata, redirect hops, DNS), credential stripping on cross-host redirect, path escape rejection, 10 MB / 15 s / 5,000 rows / 20 pages limits, cache isolation per team and per viewer, share-scope enforcement, cross-team connection reference, secrets absent from responses/snapshots/cURL.

## Manual scenarios (map to spec stories)
1. **US1**: As admin, Settings → Data sources → create connection, Test, save. As editor, `/data`, pick connection, path with query string, preview 50 rows, rename columns, insert. Change source data; "Refresh now" shows new rows and time.
2. **US2**: Open as viewer, guest and via public share (including custom domain): table renders, share shows "Updated … ago" without refresh; export HTML/Markdown/PDF show static tables; JSON export → import → live again.
3. **US3**: As non-admin editor open Inspect/Copy as cURL: credentials masked everywhere.
4. **US4**: Insert from a public CSV link; try `http://169.254.169.254/` and, with the preference off, `http://localhost`: refused.
5. **US5**: Connect Google, add Sheets table, view as reader without sheet access; second editor changes range (author unchanged) and is refused for a sheet they cannot open.
6. **US6**: Connection with reader identity: two members see different rows; share visitor sees none personalized.
7. **US7**: Delete a connection → "Source removed"; suspend a Sheets author → "Needs a new owner", bulk reassign.

## Expected outcomes
No secret appears in any network response, log line, audit event or snapshot; thirty documents on one source cause a single request per interval (check fetch logs for cache hit/miss).
