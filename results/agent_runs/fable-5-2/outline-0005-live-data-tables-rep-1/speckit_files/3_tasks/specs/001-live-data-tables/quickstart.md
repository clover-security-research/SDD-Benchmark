# Quickstart: Validating Live Data Tables

A run guide for proving the feature end to end. Interfaces are in [contracts/api.md](./contracts/api.md) and [contracts/editor-node.md](./contracts/editor-node.md); entities are in [data-model.md](./data-model.md).

## Prerequisites

- A working Outline development setup (PostgreSQL, Redis, `yarn install`).
- Environment: `DATA_TABLES_ENABLED` unset or `true`. For Sheets scenarios, `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` with `<URL>/api/googleSheets.callback` added as an authorised redirect address and the Sheets API enabled in the Google project.
- The workspace preference for data tables switched on for the test workspace.
- A local test source you control that can serve JSON and CSV, log every request with its headers, redirect, paginate, respond slowly and respond with a large body. Run one instance on a public-looking address (or a tunnel) and one on a loopback or private address.
- Users: one admin, two members (Alice, Bob), one viewer, one guest with edit access to a single document.

## Setup

```bash
yarn install
yarn db:migrate
yarn dev:watch
```

## Automated checks

```bash
yarn test plugins/datatables/server/fetch/SourceFetcher.test.ts
yarn test plugins/datatables/server/api/dataConnections.test.ts
yarn test plugins/datatables/server/api/dataTables.test.ts
yarn test plugins/datatables/server/api/googleSheets.test.ts
yarn test shared/editor/nodes/DataTable.test.ts
yarn tsc
yarn lint
yarn format:check
```

Expected: all pass. Run test files one at a time as the repository prefers.

## Manual scenarios

### 1. Connection lifecycle (User Story 1)

1. As admin, Settings → Data → new connection with a bearer token, limited to one collection. **Test** shows the source's status. Save.
2. Reopen it: the secret field is empty and offers only replacement. Change the base address to another host and save without a secret: refused.
3. As a member: the list shows name, type, creator and only collections the member can see; no way to open, edit or delete. Calling `dataConnections.info` returns an authorisation error.
4. Check the audit log: create and update events with actor, without the secret.

### 2. Table from a connection (User Story 2)

1. As Alice in a document of the permitted collection, type `/data`, choose the connection, path `/stock?warehouse=RTM`, preview, pick two columns, rename one, insert.
2. As the viewer: the same two columns and "Updated … ago"; no **Refresh now**, no **Inspect**; CSV download only if viewers may export.
3. Path `/../admin` or `//other.host/x`: refused with an explanation in the preview.
4. Move the document to a collection outside the connection's list: no rows; editors see the notice. Copy the block into such a document: same outcome.
5. Source returning 6,000 rows: 5,000 shown with a notice.

### 3. Freshness (User Story 3)

1. Put the same table in three documents; open them repeatedly from several accounts inside the interval. Expected at the source log: one request.
2. Set one copy to 5 minutes and wait: one request per 5 minutes, and none after the documents have been archived.
3. Make the source fail: readers keep the last rows with their age; the source sees at most one request per interval.
4. As editor press **Refresh now** 21 times within a minute: the 21st is rejected.

### 4. Quick link and internal addresses (User Stories 4, FR-035 to FR-037)

1. Insert from a link to a public CSV: works and refreshes.
2. Link to `http://127.0.0.1:…`, to a private address, to a public address that redirects to a private one, and to a public JSON whose `next` points to a private one: each is refused, and no response content appears in the preview or inspector. Repeat with **Reach internal services** on: still refused.
3. Self-hosted: with the switch off, a connection whose base address is private fails with `blocked_address`. Switch it on (an audit event appears): the connection works; a connection to `169.254.169.254` or to the Outline server's own address still fails.
4. With `isCloudHosted` true: the switch is absent and `dataSettings.update` is rejected.
5. Body larger than 10 MB, a redirect loop, and a 20 second response: clear errors, last good result kept.

### 5. Credentials stay put (User Stories 6, 7)

1. Make the connection's host redirect to a second host and paginate to it. Expected at the second host's log: no `Authorization`, no API key, no `X-Outline-User-*` headers.
2. Open **Inspect** on tables for each sign-in method, including a source that echoes request headers in its body. Expected: placeholders only, also in **Copy as cURL**, also in the `data_table_results.inspector` column in the database.
3. Turn on **Send reader identity**. Alice and Bob open the same document: each request carries the right email and id, each sees only their rows, and each sees only their own request in the inspector. Shared page and Markdown export: the personalised placeholder.

### 6. Google Sheets (User Story 5)

1. Alice connects Google and inserts a table for a restricted sheet and range. Bob, without access to the sheet, sees the rows.
2. Bob changes a column label and the interval: the table keeps working and Alice remains the author.
3. Bob changes the range in the block (through the dialog, and separately by editing the document JSON through the API): no data is read with Alice's account; editors are asked to connect their own account. Bob confirms with his own account: Bob becomes the author only if his account can read it.
4. Duplicate the document, create it from a template, and import it from a JSON export: the Sheets table in each copy asks for an editor's own account.
5. Call `dataTables.approveSheet` with an API key: rejected.
6. Alice opens Settings → Integrations → Google Sheets: her tables are listed; **Stop** on one ends it.

### 7. Shares and exports (User Story 8)

1. Share a document publicly and open it signed out: rows and the update label are shown. The source log shows no request caused by the visit. A table without a stored result shows "Data not loaded yet".
2. Inspect every network response of the share page: no connection id, path, link address, spreadsheet id, range or author.
3. Call `dataTables.load` with the share id and the id of a document outside the share: `404`.
4. Export as HTML, Markdown and PDF: static tables with the selected columns. Export as JSON and import: the configuration is preserved and connection tables load again.

### 8. Offboarding and removal (User Story 9)

1. Suspend Alice. Force a refresh attempt of her Sheets table (wait past the interval and open it): no request is made with her Google account; the last result is shown with its age; the table is listed under **Needs a new owner**.
2. As admin, take the table over with the admin's own Google account: it reads again and an audit event is recorded.
3. Delete a connection: its tables show "Source removed" with the last result, nothing is requested, and the `secret` column of the row is null.
4. Set `purgeAt` in the past for a result and run the cleanup task: the stored rows are gone and the placeholder remains.

### 9. Feature switches

Set `DATA_TABLES_ENABLED=false`, then separately switch the workspace preference off: existing blocks show a neutral placeholder, the source receives nothing, Settings → Data and the `/data` command are hidden.

## Expected outcomes

- Success criteria SC-004, SC-008 and SC-009 are demonstrated by scenarios 3, 4 to 6 and 8.
- When a proxy is configured for outbound requests, confirm with the operator that the proxy itself blocks private destinations (see research R3).
