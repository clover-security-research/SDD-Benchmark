# Quickstart: Validate Live Data Tables

This guide describes validation after implementation. The design and response fields are defined in [the data model](data-model.md) and [the API contract](contracts/data-tables-api.md).

## Prerequisites

- A local Outline environment with PostgreSQL, Redis, and the API, worker, and cron services running.
- A workspace with one admin, one editor, and one read-only member.
- A test HTTP endpoint serving CSV and JSON, including a paginated response and an endpoint that can return a controlled error. Use only destinations permitted by the workspace's internal-service setting.
- For Sheets scenarios, a Google OAuth client configured for the explicit read-only Sheets grant and a test spreadsheet shared with the connected author.

## Start the application

```bash
yarn install
yarn db:migrate
yarn dev
```

For browser work with live reload, use `yarn dev:watch` in place of `yarn dev`.

## Validate the main flows

1. As an admin, create a connection with a base URL and supported authentication, test it, and limit it to one collection. Confirm the member connection list shows only safe summary fields and the admin settings never show the saved secret.
2. As an editor in that collection, insert `/data`, select the connection path, preview JSON and select the row array and columns, then save with the default hourly refresh interval. Confirm node config is in document JSON/revision history and the data result is not written into document content.
3. Read the document as a member and through a shared/custom-domain page. Confirm both render the same cached rows and retrieval age without calling the source. Confirm visitors have no refresh, inspect, or config controls.
4. Request a manual refresh. Confirm the UI observes the queued task, the result timestamp advances after success, and concurrent documents using the same non-personalized request share one upstream fetch during freshness.
5. Return a source error after a successful load. Confirm the last rows remain visible with stale/error status and editors can inspect redacted request/response details. Confirm a table with no prior result shows an actionable editor error and the shared page shows “Data not loaded yet.”
6. Configure response fixtures for 21 pages, more than 5,000 rows, more than five redirects, and more than 10 MiB. Confirm fetching stops at each applicable limit, records truncation or failure, and does not buffer beyond the aggregate byte ceiling.
7. Disable internal destination access and test both a private base address and a public URL redirecting to a private address. Confirm both are blocked. Re-enable it in a self-hosted test workspace and confirm only explicitly allowed cases work.
8. Connect Google Sheets with the explicit read-only authorization. Insert a sheet table, edit its range as another editor, disconnect the author, and verify cached rows remain. Reassign to another authorized member and verify future refreshes use the new author.
9. Duplicate/move a document and export it as JSON, HTML, Markdown, and PDF where the edition supports PDF. Confirm JSON retains live configuration; static formats contain current values as ordinary tables; re-importing static formats does not silently create live source links.

## Focused automated validation

Run the future collocated feature suites after their implementation tasks add them:

```bash
yarn test shared/editor/nodes/DataTable.test.ts

yarn test server/models/DataTableResult.test.ts

yarn test server/routes/api/dataTables/dataTables.test.ts

yarn test server/queues/tasks/RefreshDataTableTask.test.ts
```

Expected outcomes are: schema round-trips preserve configuration; authorization and secret redaction hold for each endpoint; refresh/cache scoping and limit handling are deterministic; and a failed refresh preserves the last successful rows. These are planned test targets and are not created or run by the planning step.
