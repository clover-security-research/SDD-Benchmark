# Live Data Tables Validation Guide

This guide describes the focused checks to run after implementing the feature. It exercises the API, cached reader path, editor configuration, OAuth ownership, sharing, and static exports. The implementation step should add these collocated Vitest files; this planning step does not execute tests.

## Prerequisites

- Node.js in the supported range declared in `package.json`, Yarn, PostgreSQL, and Redis.
- A working Outline development `.env`, including `SECRET_KEY`, database, Redis, and queue configuration.
- For Sheets OAuth checks, a Google OAuth client with the Sheets read-only scope and an authorized callback to the development instance. Use `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` as shown in `.env.sample`.
- A controlled HTTP CSV/JSON fixture endpoint for integration validation. For private-address destination tests, configure the workspace private-network preference intentionally; never rely on a public share to make a source request.

## Prepare the application

1. Apply the migration:

   ```bash
   yarn db:migrate
   ```

2. Start the local app and worker services using the repository's normal development environment:

   ```bash
   yarn dev
   ```

3. Confirm the server reports the data table routes, queue worker, and migration as available. Confirm no secret values are printed while initializing a test connection.

## Focused automated validation

Run each focused suite independently during implementation. Test file names below identify the intended collocated coverage areas.

```bash
yarn test shared/editor/nodes/DataTable.test.ts
yarn test shared/editor/lib/markdown/dataTable.test.ts
yarn test server/commands/dataTableFetcher.test.ts
yarn test server/commands/dataTableRefresh.test.ts
yarn test server/routes/api/dataTables/dataTables.test.ts
yarn test server/routes/api/dataConnections/dataConnections.test.ts
yarn test server/converters/DataTableExport.test.ts
yarn test server/models/DataTableResult.test.ts
```

Expected coverage includes:

- CSV headings, JSON row-path selection, malformed inputs, 50-row previews, 5,000-row/20-page truncation, redirect/timeout/body bounds, and private destination filtering.
- Equivalent request deduplication, shortest refresh interval, manual-only behavior, on-demand permission, last-good-result retention after failure, identity-specific cache isolation, and 30-day cleanup.
- Encrypted credentials/token persistence, write-only presenter output, redaction from inspectors/logs/copied commands, connection collection scoping, and document move behavior.
- OAuth author preservation when another editor changes table settings, deliberate self-reassignment, disconnect/suspension/removal lifecycle, and bulk admin reassignment.
- Cache-only read, share, and export rendering; no fetch when a result is absent; export static rendering and Outline Markdown/JSON configuration round-trip.

## End-to-end scenarios

1. **Connection workflow**: Sign in as workspace admin; create a named HTTP connection with a test credential and selected collections; test it and verify status is visible before save. Reload settings and confirm the secret is not revealed. Sign in as an editor and verify the connection appears only in an allowed collection.
2. **Insert and read**: In an allowed document, use `/data`, preview the source, choose/rename columns, and insert with a one-hour interval. Read as a member, guest, and share visitor after a successful refresh. All see the cached table and its update time without source credentials.
3. **Scheduling and refresh**: Create two blocks with the same normalized request but different intervals. Verify one shared result follows the shorter interval. Choose manual refresh on a third block and confirm no scheduled refresh occurs. Refresh as an editor and confirm a reader/share cannot trigger refresh.
4. **Failure recovery and limits**: Make the fixture return malformed CSV/JSON, an error, a slow response, excessive pages, and excessive rows. Verify editors see sanitized diagnostics and readers retain the previous successful rows with stale/unavailable status and truncation metadata.
5. **Viewer isolation**: Enable identity forwarding and request results as two members. Verify the request/cache scopes differ and each reader only receives their own result. Open a public share and confirm it never receives another member's personalized rows or triggers an upstream request.
6. **Google Sheets ownership**: Connect two members separately. Insert a sheet table as the first member, then change range/columns as the second and confirm author remains the first. Use “my account” as the second member and confirm ownership changes. Disconnect/suspend the author and verify cached results remain visible and reassignment is available.
7. **Moves and deletion**: Move a document to another collection and confirm its existing connection still resolves while new insert choices reflect the destination collection. Delete the connection and confirm existing tables show source-removed status with the retained result until the configured deadline.
8. **Share and export**: Open the share and confirm cached result/update time appears without a refresh. Export to HTML, Markdown, and PDF and confirm each includes a static table; export/import JSON and Outline Markdown and confirm the live configuration round-trips. Check CSV download permission and configured-column order.

## Expected result

All focused suites pass; the API enforces admin/editor/reader policies, readers and shares resolve cached data within the page-load budget, export and import preserve the required representations, and no response, log, copied command, or document content exposes stored secrets.
