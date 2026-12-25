# Quickstart: Live Data Tables

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [api.md](./contracts/api.md), [document-block.md](./contracts/document-block.md)

This guide proves the feature works end to end on a local instance. It lists setup, run and test commands, and the expected outcome of each validation scenario. Implementation details are in plan.md and tasks.md, not here.

## Prerequisites

- Node.js and Yarn as pinned by the repository.
- PostgreSQL and Redis reachable from the app (the repo's `.env.development` or `.env.sample` shows the variables).
- A local HTTP test source. Any static server that serves JSON and CSV files works, for example a small local server on a port other than Outline's.
- For Google Sheets scenarios only: a Google OAuth client configured for the local URL, and a spreadsheet readable by the test account.

## Environment

Add these to `.env.development` for local validation (names come from plan.md, D-08 and D-10):

| Variable | Value for validation | Purpose |
|----------|----------------------|---------|
| `DATA_TABLES_ENABLED` | `true` | Instance-wide switch (FR-049). |
| `DATA_TABLES_TEAM_IDS` | empty, or your workspace ID | Design-partner allowlist (FR-051). Empty allows all workspaces when enabled. |
| `DATA_TABLES_REACH_INTERNAL_DEFAULT` | `true` | Only needed if the deployment check does not exist (research.md D-10). |

Restart the app after changing the environment.

## Setup

```bash
yarn install
yarn db:migrate
yarn dev:watch
```

`yarn db:migrate` applies the migration that creates `data_connections`, `data_table_results` and `user_google_accounts` (plan.md, Source Code).

Start the local test source, for example serving `inventory.json` (an array of objects) and `items.csv` (a header row followed by data rows) on a separate port.

## Validation scenarios

Each scenario maps to a user story and its success criteria. The "Expected" line is the pass condition.

### S1: Admin creates a connection (US6, FR-001, FR-002, FR-003)

1. Sign in as an admin. Open Settings → Data.
2. Create "Inventory API" with base URL of the local test source, sign-in "Bearer token", and a test token.
3. Click "Test".

**Expected**: The test shows the response status and timing. The saved secret is not displayed anywhere. The list shows the name, type, creator and availability.

### S2: Non-admin sees the list but cannot edit (US6, FR-005)

1. Sign in as a non-admin member. Open Settings → Data.

**Expected**: "Inventory API" is listed with name, type, creator and availability. There is no edit or delete control.

### S3: Editor inserts a connection table with column choice and rename (US1, FR-007, FR-012)

1. Sign in as a non-admin editor. Open a document in a collection that the connection is available in.
2. Type `/data`, choose "From a connection", pick "Inventory API".
3. Enter a path that returns an array. Confirm the preview shows up to 50 rows.
4. Choose two columns, rename one header, and insert.

**Expected**: The document shows the chosen columns in chosen order with the renamed header. The inspector (from the block menu) shows the request with the credential replaced by a placeholder.

### S4: Collection availability limits the picker (US1-4, FR-044)

1. Restrict the connection to collection "Engineering" as admin.
2. As an editor of a "Sales" document, open the `/data` picker.

**Expected**: "Inventory API" is not offered.

### S5: Readers see cached data without a source account (US2, FR-019, FR-032)

1. Open the document as a guest with no account in the test source.

**Expected**: Rows and an "Updated" time are shown. The local test source receives no request for a result fetched within its interval (watch the test source's access log).

### S6: Manual refresh (US2-3, FR-016, research.md D-06)

1. As an editor, select "Refresh now" in the table menu.

**Expected**: The rows and "Updated" time change. The test source receives one request. Clicking "Refresh now" again within 60 seconds does not send a second request.

### S7: Reader cannot refresh or inspect (US2-4, US5-5, FR-016)

1. As a viewer, open the table menu.

**Expected**: "Refresh now" and "Inspect" are not present.

### S8: Failed refresh keeps last result (US2-6, FR-018, FR-053)

1. Make the test source return HTTP 404 for the path.
2. As an editor, trigger a refresh.

**Expected**: The last successful rows remain. The table shows that the latest refresh failed, and the message names the status returned. The inspector shows the response status and the first 64 KB of the body.

### S9: Copy as cURL hides the credential (US5-3, FR-040, FR-041, SC-008)

1. As an editor, open Inspect and select "Copy as cURL".

**Expected**: The command reproduces the request. The credential is a placeholder such as `<YOUR_CREDENTIAL>`. The secret value does not appear anywhere on the page or in the copied text.

### S10: Quick table from a public link (US3, FR-030, FR-031)

1. As an editor, type `/data`, choose "From a link", paste a public CSV link.
2. Insert with the first row as headers.

**Expected**: Up to 50 rows are previewed and the table shows headers from the first row. A `file://` or `ftp://` link is refused with a message that says only web links are supported.

### S11: Private address is refused unless allowed (US edge case, FR-048)

1. With "Reach internal services" off, point a connection or link at a private address.

**Expected**: The fetch is refused with a message that explains the workspace setting and that only admins can change it. With the setting on, the same fetch is allowed.

### S12: Sheets author stays fixed (US4, FR-026 to FR-028)

1. Member A connects Google (read-only) and inserts a Sheets table.
2. Member C, an editor, changes the range.

**Expected**: The table keeps member A as its author. Member C sees "Use my Google account" and, when chosen, becomes the author.

### S13: Offboarding stops Google access (US4-5, FR-045, SC-009)

1. Suspend or remove member A.

**Expected**: No Google request is sent for A's Sheets tables after removal. Readers still see the last result. Admins see the table under "Needs a new owner."

### S14: Shared page uses cache only (US7, FR-033, FR-034)

1. Share the document publicly, including through a custom domain if configured.
2. Open the share as an anonymous visitor.

**Expected**: The table shows the latest result and "Updated N minutes ago". There is no refresh control. The test source receives no request. A table with no cached result shows "Data not loaded yet".

### S15: Exports include static tables (US7-3, FR-035, FR-036)

1. Export the document as HTML, Markdown and PDF, then as JSON.
2. Import the JSON export into another document.

**Expected**: HTML, Markdown and PDF show each table as a static table with its latest result. The Markdown file also has an `outline-data-table` fence. The JSON export keeps configuration only. The imported table loads from its source.

### S16: Instance switch off (FR-049)

1. Set `DATA_TABLES_ENABLED=false` and restart.

**Expected**: Existing tables show their last result as static content and cannot be refreshed. Insertion and new connections are refused.

## Automated checks

Run these from the repository root. Each command is the repo's own script.

```bash
yarn tsc
yarn lint
yarn format:check
yarn test server/commands/dataTableRefresher.test.ts
yarn test server/utils/dataTables
yarn test shared/editor/nodes/DataTable.test.ts
```

Expected: all commands pass. The data table tests cover the 5,000-row cap, the 10 MB limit, the redirect limit, pagination loops and the 20-page cap, redaction of credentials, and the Markdown round trip inside lists and blockquotes.

## Troubleshooting

- **No rows in preview**: Use the inspector. It shows the request sent, the status and the body preview. Check the path and the array selection.
- **"Reconnect Google"**: The author disconnected Google or was suspended. Choose "Use my Google account" as a member with a connected account.
- **"Source removed"**: The connection was deleted. Tables keep their last result for 30 days.
