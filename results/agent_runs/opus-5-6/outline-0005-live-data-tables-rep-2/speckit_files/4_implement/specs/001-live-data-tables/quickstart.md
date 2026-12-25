# Quickstart: Validating Live Data Tables

How to prove the feature works once it is built. Contracts: [API](./contracts/api.md), [block](./contracts/data-table-block.md), [source requests](./contracts/source-requests.md). Entities: [data model](./data-model.md).

## Prerequisites

- Node, Yarn, Docker, and Postgres and Redis as in the repository's development setup
- `yarn install`, then `yarn db:migrate`
- For Sheets: a Google OAuth client with the Sheets API enabled and the redirect address `<URL>/api/googlesheets.callback`, set as `GOOGLE_SHEETS_CLIENT_ID` and `GOOGLE_SHEETS_CLIENT_SECRET`

The `verify-outline` skill starts an isolated instance for the browser scenarios.

### A test source

Loopback and the server's own addresses are always blocked, so a source on `localhost` will not work. Run it in a container on a Docker network and use the container's own address (`docker inspect`). Outline must be able to reach that address: run Outline on Linux or in the same Docker network.

The source needs these paths, and must log each request:

| Path | Behaviour |
|---|---|
| `/v1/stock` | JSON rows; requires the secret |
| `/v1/nested` | Rows at `$.data.rows` |
| `/v1/echo` | Returns request headers and query as rows |
| `/v1/me` | One row with `X-Outline-User-Email` |
| `/v1/pages` | `Link: rel="next"`; also a looping and an other-site variant |
| `/v1/redirect` | Redirects to a second container |
| `/v1/slow`, `/v1/large` | Never ends; over 10 MB |
| `/v1/flaky` | Fails after the first success |

## Automated checks

```bash
yarn test server/utils/dataTables
yarn test server/commands/dataTableResolver.test.ts
yarn test server/commands/dataTableLoader.test.ts
yarn test server/routes/api/dataConnections
yarn test server/routes/api/dataTables
yarn test plugins/googlesheets
yarn test shared/editor/nodes/DataTable.test.ts
yarn tsc && yarn lint
```

All must pass, along with existing tests for `fetch`, `cron`, `documents`, `shares`, `teams` and exports.

## Scenarios

### 1. Connection table (US1)

1. As admin, add a connection in Settings → Data for one collection. **Test** shows the status. Reopen it: the secret is not shown.
2. As an editor in that collection, use `/data`, enter `/stock`, choose columns and insert.
3. Open the document as a viewer.

**Expect**: rows match the source, and the source log shows one request for the load however many readers open it. The preview is one further request.

4. In another collection, call `dataTables.preview` with the connection, and paste the block.

**Expect**: refused, and no new line in the source log. Same for the paths `../admin`, `//other.example` and `@other.example`.

5. Move the first document to another collection. **Expect**: it still refreshes; changing its path is refused.

### 2. Public link (US2)

Insert a public CSV in a workspace with no connections. **Expect**: headers from the first row. Then try a link to a private address, and a public link that redirects to one. **Expect**: both blocked, also with internal reach on and with the address in `ALLOWED_PRIVATE_IP_ADDRESSES`.

### 3. Google Sheets (US3)

1. As A, connect Google and insert `KPIs!A1:H40`. **Expect**: the visibility notice must be accepted first.
2. As B, change the columns: still works. Change the range: "approval required", and no request with A's token.
3. As B, add `"holder": "<A's id>"` to the content through the API. **Expect**: ignored.
4. Duplicate the document. **Expect**: the copy asks for **Use my Google account**.
5. As A, disconnect. **Expect**: B sees "Reconnect Google"; a viewer sees the last rows and their age.

### 4. Inspector (US4)

Insert `/echo` with each sign-in method. **Expect**: the secret appears nowhere in rows, inspector, cURL command, API responses, `data_table_results` or server logs at `silly` level. Paste the cURL command for a path containing `'; echo hacked; '` into a shell: only `curl` runs.

### 5. Shares and exports (US5)

1. Publish the page and open it signed out. **Expect**: rows and "Updated … ago".
2. Search the page source, `documents.info` with `shareId`, the `.md` version and the bot version (`User-Agent: Googlebot`) for the base URL host, path, connection ID and spreadsheet ID. **Expect**: none found. Searching for the host on the shared page finds nothing.
3. Delete the stored result and reload. **Expect**: "Data not loaded yet" with no immediate request; rows within about a minute.
4. Revoke the share. **Expect**: `dataTables.info` is refused.
5. Export to HTML, Markdown and JSON. **Expect**: rows in the first two, with no requests to the source. Re-import the Markdown and JSON: the table is live again.

PDF export is not in this edition; check it in the enterprise build.

### 6. Reader identity (US6)

Turn on **Send reader identity** and use `/me`. Open as A, then B, then refresh as A. **Expect**: each always sees only their own address. On a shared page and in an export: a notice, no rows. Turn the setting off: no earlier rows appear.

### 7. Offboarding (US7)

Suspend A. **Expect**: tokens and approvals are gone in the same moment, no later request uses them, and the last rows remain. Settings → Data lists the tables; take over several at once. Ask B: nothing loads until B accepts.

To check the 30-day limit, set `stateChangedAt` back 31 days and run the cleanup task.

### 8. Network rules (US8)

With a source on a private address, turn **Reach internal services** on and off, then set `DATA_TABLES_ALLOW_PRIVATE_NETWORK=false`. **Expect**: works, blocked, blocked. `127.0.0.1`, `[::ffff:127.0.0.1]`, `169.254.169.254` and Outline's own address are blocked every time. In tests with `isCloudHosted` true, private addresses are always blocked and the preference cannot be set.

### 9. Limits and failures

`/slow` and `/large` stop at their limits. `/flaky` keeps its first rows with a warning, and reloading the page 20 times sends no more than one request per interval. The 21st preview in a minute returns 429.

### 10. Turned off

Set `DATA_TABLES_ENABLED=false`. **Expect**: placeholders and no requests. Edit and save the document, then turn it back on: settings are intact.

### 11. Performance

- Median load of a document with data tables is within 50 ms of one with ordinary tables (SC-003).
- A 5,000-row table scrolls smoothly and sorts in under 200 ms.
- Thirty documents with the same table cause one scheduled request per interval (SC-006).
