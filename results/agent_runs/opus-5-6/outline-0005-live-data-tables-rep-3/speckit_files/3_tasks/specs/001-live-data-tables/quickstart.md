# Quickstart: Validating Live Data Tables

Shows the feature works end to end. Contracts: [api](./contracts/api.md), [editor](./contracts/editor-node.md), [requests](./contracts/outbound-requests.md). Entities: [data-model.md](./data-model.md).

## Prerequisites

- Node version from `package.json`, Docker, and dependencies: `yarn install`
- PostgreSQL and Redis: `docker compose up -d redis postgres`
- Migrations: `yarn db:migrate`
- Two accounts in one workspace: an admin and an editor. A third, a viewer, for permission checks.
- Before general availability: `TeamFlag.DataTables` set on the workspace
- For Sheets: a Google OAuth client with the callback `/api/googleSheets.callback`, and one private sheet

## Automated checks

```bash
yarn tsc
yarn lint

yarn test server/utils/dataTables
yarn test server/models/helpers/DataTableAccess.test.ts
yarn test server/routes/api/dataConnections server/routes/api/dataTables
yarn test server/utils/fetch.test.ts
yarn test server/models/helpers/DocumentHelper.test.ts
yarn test shared/editor/nodes/DataTable.test.ts
yarn test plugins/googlesheets
```

All must pass. Suites that decide release:

| Suite | Proves |
|---|---|
| Secret masking: every sign-in method × every output | SC-009 |
| Access matrix: reader, editor, visitor, other workspace, former author × every route, with a stored result present | SC-010 |
| Offboarding during a fetch | SC-011 |
| Address policy: literal, DNS name, redirect, next page, mapped IPv6, with and without a proxy | SC-012 |
| 100 concurrent readers, 30 documents, one request | SC-004 |

## Test source

A small local HTTP server, kept outside the repository, that can: return JSON and CSV, require each sign-in method, page through results, redirect to another origin, echo request headers in its body, return different rows per `X-Outline-User-Id`, sleep, and count requests. Because it runs on loopback, add `127.0.0.1` to `ALLOWED_PRIVATE_IP_ADDRESSES`.

Use the `verify-outline` skill to run an isolated instance and drive the browser.

## Scenarios

### 1. Connected source (story 1)

1. As admin, add a connection in Settings → Data, choose **Test**, save. **Expect** the status code, and no secret when reopened.
2. As editor, type `/data`, pick the connection, enter a path, choose columns, insert. **Expect** a preview, then the table.
3. Change the source rows and wait for the interval. **Expect** the viewer sees new rows and a new age.
4. Check the source's request count. **Expect** one per interval, apart from previews.
5. Limit the connection to another collection. **Expect** the table still loads, a new path is refused, and a copy in this collection is refused.

### 2. Google Sheet (story 2)

1. Member A inserts `KPIs!A1:H40` from a private sheet. **Expect** viewer B sees rows.
2. Editor C narrows the range. **Expect** it works and A stays the author.
3. C changes the range to `Payroll!A1:C9`. **Expect** a choice between C's account and asking A, and the old table still works.
4. Edit the document so a new block names A and `Payroll!A1:C9`. **Expect** `needs_account`, no rows, and no request to Google.

### 3. Offboarding (story 8)

1. Suspend A. **Expect** no `authentications` row for A's Google account straight away.
2. Refresh the table. **Expect** a refusal; readers keep the last rows with their date.
3. As admin, open **Needs a new owner** and assign to C. **Expect** nothing changes until C accepts, then rows load with C's account.

### 4. Repair (story 3)

1. Insert a table with a wrong path, then open **Inspect**. **Expect** URL, status and body, with the secret as `{{API key}}` even though the source echoes it.
2. Fix the path, refresh. **Expect** rows.
3. Paste **Copy as cURL** into a shell with a real key. **Expect** the same response.

### 5. Shares and exports (story 4)

1. Open the share signed out and save all network responses and page HTML. **Expect** rows, and no path, connection id, link, spreadsheet id, author or unselected column in any response.
2. Revoke the share and call `dataTables.info`. **Expect** a refusal.
3. Export to HTML, Markdown and JSON. **Expect** static rows in the first two; configuration without rows in JSON.
4. Import the JSON to the same workspace. **Expect** connection and link tables load.

### 6. Personalized rows (story 6)

Two readers open the same table within one interval. **Expect** each sees only their own rows, in the table, inspector and CSV. A share and an export show the notice.

### 7. Internal network (story 7)

Turn **Reach internal services** off. **Expect** the table stops refreshing and keeps its rows. Turn it on and try a link to the same address. **Expect** a refusal. With cloud hosting on, set the preference through `teams.update`. **Expect** a refusal.

### 8. Markdown edits

Change another paragraph through `documents.update` in replace mode and patch mode, with the table at top level and inside a toggle. **Expect** the block's attributes are unchanged.

### 9. Feature off

Set `DATA_TABLES_ENABLED=false` and restart. **Expect** documents open, tables show the unavailable notice, and the source receives nothing.

## Performance checks

| Check | Target |
|---|---|
| Median document open, ten data tables against ten ordinary tables | Within 50 ms (SC-002) |
| Render and scroll 5,000 rows × 20 columns | No long freeze; only visible rows in the DOM |
| HTML export of 5,000 × 20 | Under 5 seconds, and another export is not held up |
