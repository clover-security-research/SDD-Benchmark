# Live Data Tables Quickstart Validation

## Prerequisites

- Run the Outline development stack with PostgreSQL and Redis configured.
- Configure Google OAuth client credentials and the read-only Google Sheets scope to exercise the Sheets flow.
- Ensure the instance feature switch is enabled. Enable the workspace preference and allow a test private address only when validating the self-hosted internal-source path.
- Apply database migrations with `yarn db:migrate`.

## Validation scenarios

### HTTP connection and document insertion

1. Sign in as a workspace admin and create an HTTP connection with a test CSV/JSON endpoint, authentication method, and a collection allowlist.
2. Verify that another member sees its safe name and availability but cannot retrieve or modify its private settings.
3. Sign in as an editor in an allowed collection, preview rows, select a JSON array when needed, choose/rename columns, and insert a data-table block.
4. Open the document as a reader and verify it displays cached rows without source credentials. Move the document into a disallowed collection and confirm that the existing block still renders while the connection is hidden from new insert options.

### Public file and Google Sheets

1. Preview a public CSV and JSON URL and insert each as a table without creating a connection.
2. Connect a member's Google account with read-only Sheets scope; preview a sheet range and insert it.
3. Change that table's range as another editor and verify the original author remains. Explicitly choose “Use my Google account” and verify ownership and results change to the current editor.
4. Disconnect the author account and verify editors receive a reconnect state while readers continue to see the last successful result.

### Refresh, permissions, cache isolation and exports

1. Configure two uses of the same request and identity with different refresh intervals; verify one source request supplies both and the shorter interval drives refresh.
2. Configure reader identity and request as two members; verify the cache keys/results differ. Open a public share and verify it sees no member-personalized rows and cannot trigger source access.
3. Verify stale reads return cached rows promptly, manual refresh updates the timestamp, refresh failures preserve old rows, and empty shares report that data has not loaded yet.
4. Sort/filter locally and download CSV as a role allowed to export; verify CSV has the displayed columns. Repeat as a role without download permission.
5. Export HTML, Markdown and PDF and verify they contain static current table rows. Round-trip Outline JSON and Markdown and verify source configuration remains live.

### Security, limits and recovery

1. Exercise disallowed private IP, DNS resolution to mixed public/private answers, unsafe redirects, five-hop redirect boundary, timeout, malformed source data and oversized response behavior. Confirm no denied request reaches the source.
2. Verify pagination stops at 20 pages or 5,000 rows and the UI marks truncation.
3. Inspect successful and failed requests and copied cURL output; verify secrets are masked, the response excerpt is at most 64 KiB and no credential appears in server logs.
4. Make more than 20 preview/manual-refresh requests in one minute for a user and confirm a recoverable rate-limit response.
5. Delete a connection and remove/suspend a Sheets author; verify last results remain through the 30-day transition, admins can reassign Sheets uses, and expired source results are cleaned up.

## Focused repository checks

Use focused Vitest files as implementation adds them, then run formatting and static checks for touched files:

```bash
yarn test shared/editor/nodes/DataTable.test.ts
yarn test server/routes/api/dataTables/dataTables.test.ts
yarn test server/models/DataTableResult.test.ts
yarn format:check
yarn lint
```

Expected outcome: all listed scenarios pass; current-result document reads remain independent of external source latency; no unauthorized reader, share visitor, or inspector response exposes credentials or another reader's rows. These commands are validation guidance for the implementation phase; no tests are run as part of this planning step.
