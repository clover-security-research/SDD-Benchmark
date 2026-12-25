# Quickstart: Validating Live Data Tables

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

How to run the feature locally and prove each user story end to end. Contracts are in [contracts/](./contracts/) and entities in [data-model.md](./data-model.md); they are referenced here, not repeated.

## Prerequisites

- Node and Yarn as required by `package.json`, Docker for PostgreSQL and Redis.
- A local `.env` as for normal development, with:

  | Variable | Value for validation |
  |---|---|
  | `DATA_TABLES_ENABLED` | `true` (default) |
  | `DATA_TABLES_ALLOWED_TEAM_IDS` | unset |
  | `DATA_TABLES_ALLOW_INTERNAL` | `true` (default) |
  | `ALLOWED_PRIVATE_IP_ADDRESSES` | unset, except in scenario 3c |
  | `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | Only for scenario 4. The OAuth client needs the redirect URI `<URL>/api/google.sheets.callback` and the Sheets API enabled. |

- A **test source** you control: a small HTTP server that serves JSON and CSV, requires an API key, counts requests, echoes the request headers it received, and can be told to redirect, paginate, respond slowly or respond with a large body. It must be reachable at a public address for scenarios 1 and 2 and at a private address for scenario 3. Do not point validation at a third party's service.
- Accounts in one workspace: an admin, two members (Ana and Ben), a viewer, and a guest with edit access to one document. A second workspace for the cross-workspace checks.

## Setup

```bash
docker compose up -d redis postgres
yarn install --immutable
yarn db:migrate
yarn dev:watch
```

The `dev` scripts start the `cron` and `worker` services, which background refresh needs.

## Automated checks

Run the specific files for the area you changed (preferred over whole suites):

```bash
yarn test server/utils/dataTables
yarn test server/routes/api/dataConnections/dataConnections.test.ts
yarn test server/routes/api/dataTables/dataTables.test.ts
yarn test server/models/DataConnection.test.ts
yarn test server/queues/tasks/RefreshDataTableTask.test.ts
yarn test shared/editor/nodes/DataTable.test.ts
yarn test plugins/google/server/api/sheets.test.ts
yarn lint
yarn tsc
```

Expected: all pass. The suites must include the tests named under "Authorization invariants" in [contracts/api.md](./contracts/api.md) and the Markdown round-trip tests in [contracts/editor-block.md](./contracts/editor-block.md).

The repository's `verify-outline` skill can drive the scenarios below in an isolated instance with a headless browser when screenshots and database evidence are wanted.

## Scenarios

Each scenario lists what to do and what must be observed. "Source log" means the test source's own request log.

### 1. Connection table (User Story 1)

| Step | Expected |
|---|---|
| a. As admin, Settings → Data → new connection with a header key, available in all collections; **Test**; save. | Test shows the source's status. The connection is listed. Reopening it shows no secret. `dataConnections.info` has `hasSecret: true` and no secret. |
| b. As Ana, `/data` → **From a connection** → path → preview → choose two columns, rename one → insert. | Preview shows up to 50 rows. The table renders with the two columns. |
| c. As the viewer and as the guest, open the document. | Rows and "Updated … ago" are shown. The network responses contain neither the secret nor unchosen columns. |
| d. Restrict the connection to collection A. In a document in collection B, as an editor: use the picker; paste the block copied from (b); import a JSON export containing it; call `dataTables.preview` directly with the connection id. | Not offered in the picker. The pasted and imported tables show that the source is not available. Preview is refused. Source log shows **no** request for any of these. |
| e. Move the document from (b) to collection B. | The table keeps loading. Changing its path now is refused. |
| f. Set the path to `../admin`, `//other.example/x`, `..%2f..%2fadmin` and `x@other.example`. | Each is refused with a clear message. Source log shows no request. |
| g. As a member, open Settings → Data. | Name, type, creator and availability only. No way to open, edit, test or delete. |
| h. As admin, change the base address without entering the secret. | Rejected: the secret must be entered again. |

### 2. Freshness and politeness (User Story 2)

| Step | Expected |
|---|---|
| a. Put the same connection and path in tables on several documents, with different columns. Open them repeatedly with several accounts within one interval. | Source log: one request in the interval. Each table shows its own columns. |
| b. Set a table to 5 minutes, open it once, then wait without opening anything. | Source log shows a request roughly every 5 minutes. |
| c. As an editor choose **Refresh now**; repeat more than 20 times in a minute. | A new request each time until the limit, then a rate-limit message. |
| d. As the viewer, call `dataTables.refresh` directly. | Refused. |
| e. Make the source answer 500, wait for a refresh. | Readers see the last rows with a notice. Editors see the reason. The source is not retried more often than the interval. |
| f. Flush Redis and restart the server. | Tables still render their stored rows immediately. |

### 3. Quick table and network safety (User Story 3)

| Step | Expected |
|---|---|
| a. `/data` → **From a link** with a public CSV, then a public JSON file. | CSV headers come from the first row. For JSON the list can be chosen. The dialog warns that the link is visible to everyone who can open the document. |
| b. Try links to `http://127.0.0.1…`, `http://localhost…`, `http://169.254.169.254/…`, a private address, a public name that resolves to a private address, and a public address that redirects to a private one. | All refused with a clear message. No content shown. The private test source's log shows no request. |
| c. Connection table to the private test source with **Reach internal services** on (self-hosted). Then turn the preference off. Then set `DATA_TABLES_ALLOW_INTERNAL=false` with the preference on. | Works; then refused; then refused. A quick table to the same address is refused in all three cases. Changing the preference appears in the activity log. |
| d. Make the source return more than 10 MB, respond after more than 15 seconds, redirect 6 times, and paginate for 25 pages. | Loading stops at each limit and the table shows an error editors can inspect. More than 5,000 rows shows the truncation notice. |
| e. Make the source redirect, and paginate, to a second host that logs what it receives. | The second host receives no key, no `Authorization` and no identity headers. |

### 4. Google Sheets (User Story 4)

| Step | Expected |
|---|---|
| a. As Ana, Settings → Integrations → Google Sheets → connect. Insert a Sheets table for a range in a sheet only Ana can open. | Ana is the author. Ben, the viewer and the guest see the rows. |
| b. As Ben, change columns, a header and the interval. | Applied. Ana is still the author. |
| c. As Ben, change the range. | The table keeps showing the previous range's rows. Ben is offered **Use my Google account** or to wait for Ana. No Google request is made with Ana's account for the new range (check the fetch log entries for the table). |
| d. As Ana, confirm. Alternatively as Ben (with Google connected) choose **Use my Google account**. | The new range loads; with the second option Ben is the author. The author change is in the activity log. |
| e. As Ben, through the API, write a block into any document naming Ana as author with a different spreadsheet id or range. | Nothing is read. The table shows that it needs an owner. |
| f. As Ana, disconnect Google. | Readers keep the last rows with their age. Editors see **Reconnect Google**. |
| g. Call `dataTables.publish` with an API key. | Refused. |

### 5. Inspector (User Story 5)

| Step | Expected |
|---|---|
| a. Break a table's path; as an editor open **Inspect**. | Method, full address, request headers, status, timing, response headers, up to 64 KB of body and the parse result. |
| b. Repeat for a bearer, header, query and basic connection, and with a source that redirects to an address echoing the key. Use **Copy as cURL**. | The secret's value appears nowhere on screen, in the network response or in the copied command; a placeholder stands in its place. Filling in the placeholder reproduces the request. |
| c. As the viewer, and with a share id, call `dataTables.inspect`. | Refused. |
| d. Open the inspector from the insert dialog's preview. | Same content and masking. |
| e. Search the database row (`data_table_results.inspection`) and the server log for the secret. | Not found. |

### 6. Shared pages and exports (User Story 6)

| Step | Expected |
|---|---|
| a. Publish a share of a document with a loaded table; open it signed out (and on a custom domain where available). | Rows and "Updated … ago". No refresh, inspect or settings controls. |
| b. Inspect everything the browser received for the share. | No source address, path, connection id, spreadsheet id, range or author id. |
| c. Share a document whose table has never loaded; open it signed out several times. | "Data not loaded yet". Source log shows no request. |
| d. With the share id, request a table from a document outside the share. | Refused. |
| e. Export the document as HTML, Markdown and PDF. | A static table with the chosen columns and latest stored rows. Source log shows no request caused by the export. |
| f. Export as JSON and import into the same workspace; then into the second workspace. | Same workspace: configuration intact, table loads under the normal rules. Other workspace: placeholder asking for setup; no request with the original connection or author. |
| g. Download as CSV from a table containing a cell `=HYPERLINK("http://x","y")`. | The cell is prefixed so a spreadsheet does not run it. A reader without download permission has no download option. |

### 7. Reader identity (User Story 7)

| Step | Expected |
|---|---|
| a. Turn on **Send reader identity** for a connection to a source that echoes the identity headers. Open the same document as Ana and as Ben. | Each sees only their own rows. The settings text says readers' emails are disclosed to the source. |
| b. Open the document's share signed out; wait for a background refresh cycle; export as Ana. | Share shows the personal-table notice. Source log shows no request without a reader. Export contains Ana's rows only. |
| c. Make the source redirect to a second host. | The second host receives no identity and no credentials. |
| d. As Ana, open the inspector. | Only Ana's own request and response. |

### 8. Offboarding and lifecycle (User Story 8)

| Step | Expected |
|---|---|
| a. Suspend Ana while her Sheets table is on a 5 minute interval. | From that moment no fetch log entry uses her account. Her Google link rows are gone. The table shows the last rows with their age. |
| b. As admin, Settings → Data → **Needs a new owner**. Take over one table with the admin's Google account. Ask Ben to own another. | The first loads with the admin's account immediately. The second reads nothing until Ben accepts under Settings → Integrations → Google Sheets. All three actions are in the activity log. |
| c. Set `needsOwnerSince` and `orphanedAt` 31 days back for a table and run the cleanup task. | The stored rows are gone and the table asks for a new owner. |
| d. Delete a connection that has tables. | "Source removed" with the last rows. No further requests. The row's secret column is null. After moving `deletedAt` 31 days back and running cleanup, the rows are gone. |

### 9. Feature switches

| Step | Expected |
|---|---|
| a. Set `DATA_TABLES_ENABLED=false` and restart. | Existing blocks show a neutral placeholder. `/data` and Settings → Data are not offered. Source log shows no request. |
| b. Set `DATA_TABLES_ALLOWED_TEAM_IDS` to the second workspace's id only. | The first workspace behaves as in (a); the second works. |

## Done when

- Every scenario above shows the expected result.
- The success criteria that can be tested before release hold: SC-004 (2a), SC-008 (1a, 5b, 5e), SC-009 (4c, 4e, 8a), SC-010 (1c, 6d, 7a) and SC-011 (3b).
- `yarn lint` and `yarn tsc` are clean and the test files listed above pass.
