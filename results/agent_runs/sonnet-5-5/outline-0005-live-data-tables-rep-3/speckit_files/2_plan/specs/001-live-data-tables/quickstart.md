# Quickstart: Validating Live Data Tables

A guide for proving the feature end to end. Implementation detail belongs in tasks.md.

## Prerequisites

- Dependencies installed (`yarn install`), Postgres and Redis available as for normal development, migrations applied (`yarn db:migrate`).
- A local test source: either the msw handlers used in server tests, or a small throwaway HTTP server serving JSON and CSV. A throwaway server on loopback exercises the "refused" path unless operator allowances are set up, so for happy-path manual checks use a public test endpoint or a server on a private address with the Reach internal services preference on.
- For Sheets: `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` configured, or a stubbed Sheets API in tests.

## Automated validation

```bash
yarn test server/utils/dataTables
yarn test server/routes/api/dataConnections
yarn test server/routes/api/dataTables
yarn test server/queues/tasks/RefreshDataTablesTask.test.ts
yarn test shared/editor/nodes/DataTable.test.ts
yarn tsc && yarn lint
```

Expected: all pass. The suites cover each story below. Key assertions per area are in the contracts.

## Scenarios

1. **Connection and table (US1)**: As an admin, create a connection under Settings → Data, press Test, save. As an editor, type `/data`, choose "From a connection", enter a path, check the 50-row preview, rename a column, insert. Expected: rows show for a reader with no source access, and the member connection list never shows a secret.
2. **Shared loading (US2)**: Put the same table on several documents and open them as several readers. Expected: the source test server logs one request within the interval. Change the source data and press Refresh: the new data appears. Exceed 20 refreshes in a minute: further attempts are rejected.
3. **Limits (US2)**: Point at a slow (over 15 s), over 10 MB, paginated and redirecting source. Expected: stale last result for failures, notice for rows over 5,000, redirects past 5 refused.
4. **Inspector (US3)**: Break the path, open Inspect, copy the cURL command. Expected: the failing request is visible, credentials are `[REDACTED]`, and a read-only user gets an access refusal.
5. **Quick link and network safety (US4)**: Insert from a public CSV link. Then try links to `127.0.0.1`, `169.254.169.254` and a host redirecting to a private address. Expected: each is refused with an explanatory message.
6. **Sheets (US5)**: Connect Google, insert a Sheets table, view as a user without sheet access. Change columns as another editor (author unchanged), then change the range as that editor (they become author, prompted to connect). Disconnect Google: editors see "Reconnect Google", readers keep the last result.
7. **Shares and exports (US6)**: Share the document, open it anonymously (updated label, no refresh). Open a share with no cached result: "Data not loaded yet" and no source request. Export HTML, Markdown, PDF and JSON, then re-import the JSON. Expected: static tables in the first three, configuration preserved in JSON. For a connection with Send reader identity, two members see their own rows, and an anonymous share visitor sees the placeholder.
8. **Governance (US7)**: As a non-admin open the connection list (names only). Toggle Reach internal services and check the audit event. Set `DATA_TABLES_ENABLED=false` and check the disabled placeholder. Suspend a Sheets author and confirm no read happens, the table appears under "Needs a new owner", and an admin can reassign it.
9. **Security checks (SC-007)**: Confirm that a pasted block naming another user as author, or a connection id from another workspace, does not gain access. See the contracts for the expected responses.

For app-level evidence (screenshots, traces), use the `verify-outline` skill against a production build.
