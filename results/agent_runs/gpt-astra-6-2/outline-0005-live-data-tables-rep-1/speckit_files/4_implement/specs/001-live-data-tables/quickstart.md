# Validate Live Data Tables

Run these scenarios after implementation in a disposable development workspace. Use the Node version allowed by package.json, Yarn through Corepack, Docker Compose and the local TLS setup from the repository Makefile. Configure a development sign-in provider, two editors, an admin, a viewer and a guest. Enable the workspace dataTables cohort, DATA_TABLES_ENABLED and local fixture access. For Sheets, configure the integration's OAuth client, callback and Sheets API access; use two consenting test accounts and a private spreadsheet.

```sh
corepack enable
docker compose up -d redis postgres
yarn install --immutable
yarn install-local-ssl
NODE_ENV=development yarn db:migrate
NODE_ENV=test yarn sequelize db:create   # first run on an empty test installation
NODE_ENV=test yarn sequelize db:migrate
yarn dev:watch
```

From another terminal, start a request-counting CSV fixture (Python 3). In local development only, permit this fixture address in the installation filtering configuration and enable workspace internal reach.

```sh
fixture_dir=$(mktemp -d)
awk 'BEGIN {print "sku,quantity"; for(i=1;i<=51;i++) print "item-" i "," i}' > "$fixture_dir/stock.csv"
python3 -m http.server 8099 --bind 127.0.0.1 --directory "$fixture_dir"
```

| Exercise | Observable pass condition |
|---|---|
| Insert from link | In /data enter http://127.0.0.1:8099/stock.csv. Preview has 50 data rows. Insert shows 51. Rename quantity, sort/filter on a mobile viewport and download CSV. A second reader and a reopened page see the original order. CSV reflects only visible columns/rows and download policy. |
| Admin connection | Test and save the fixture origin for one collection. A member sees its summary; only admin can inspect/change settings. Insert stock.csv, select SKU and renamed quantity. Guest sees selected values. Append a row in the fixture and use Refresh now; observe the new quantity/row even inside the interval. A new selection outside the collection is refused; moving the authorized document preserves its table. |
| Cache and concurrency | Prepare 30 authorized documents with equivalent definitions, expire their shared result, clear the fixture request count and open concurrently. Count one GET. Evict feature Redis cache keys in the disposable instance; fresh saved rows still render without a GET. Run paired simultaneous forced refreshes under a delayed fixture; count one new GET, then another for a later force. Advance a test clock over the shortest interval, seven-day activity window and manual schedule boundaries. |
| Identity and lifecycle | Use a controlled HTTP fixture returning the authenticated reader ID; verify separate rows/diagnostics for two readers and a sign-in placeholder in shares. Remove the connection while a request is pending. Completion cannot replace retained rows; a copied block shows Source removed and loses retained rows at day 30, including before purge runs. |
| Sheets ownership | Insert a private range. As a second editor propose a different range, verify owner authorization is required, then approve as owner. Disconnect the owner; readers see the dated result and editors see Reconnect Google. Transfer with Use my Google account; verify only the new grant reads. Suspend an owner and bulk-reassign from Needs a new owner; include a range the recipient cannot read and verify its item-level failure. |
| Inspector and budgets | Use a fixture with nested JSON, a missing array, empty array, malformed body, delayed response, multi-page links, and echoed synthetic secret markers. Correct the missing array in the inspector without admin help. Inspect status, timing, redacted headers/body, parse outcome and placeholder cURL. Confirm failure retains success time. Exercise cumulative byte/time limits, 5 redirects, 20 pages, 5,000 rows and overflow lookahead. Check a header-only CSV, a disallowed next hop and the 21st preview/refresh in a minute. |
| Shares and export | Stop the fixture. Open an active custom-domain share and verify age and rows; a never-loaded table shows Data not loaded yet. Revoke the share and retry the same result request. Export HTML, Markdown, JSON and print to PDF. Inspect static rows in printable formats and verify a Markdown/JSON re-import restores one definition; cross-team import needs local source authorization. Verify the PDF export endpoint separately in a PDF-enabled distribution. Exercise single-document and archive paths. |
| Collaboration and operations | Duplicate, paste twice, restore a revision, insert from a template and edit using two clients. Verify stable per-block IDs, collision repair and no shared sort/filter state. Disable retrieval with queued jobs outstanding, confirm zero new upstream calls, and re-enable. Verify audit fields and retrieval/reuse counts without sensitive values. Compare median saved-page load to matched ordinary tables over repeated warm loads. |

Use collocated suites with controlled clocks, two database sessions, stream fixtures and a counting transport for the race and limit scenarios. Run the following from repository root; the first two suites are planned paths and should be created with the implementation.

```sh
yarn test server/routes/api/dataTables/dataTables.test.ts
yarn test shared/editor/nodes/LiveDataTable.test.ts
yarn test server/queues/tasks/ExportTask.test.ts
yarn tsc --noEmit
yarn lint
yarn format:check
```

Check result identities and retention against [the data model](data-model.md), and field visibility and permission outcomes against [the interface contracts](contracts/interfaces.md).

## Release evidence and decision procedure

| Measure | Collection and decision |
|---|---|
| SC-001 | At day 60 after general availability, divide distinct eligible workspaces that created a live block during the window by all workspaces with more than 50 members at the start of the window. Report numerator and denominator. Target at least 25%. |
| SC-002 | Pair documents by workspace, table dimensions, surrounding content and access mode. Alternate ordinary and saved live-table opens using the same warm browser, network and server. Record navigation-to-render times, sample counts and paired median difference. Require a difference of at most 50 ms. |
| SC-003 | Weekly, divide table loads linked to a support-required error by all table loads in the same period. Deduplicate by load. Require less than 2%. Separately report tagged tickets per 1,000 distinct tables. |
| SC-004 | Compare stale-table support tickets in the first full quarter after launch with the preceding full quarter under the same tagging criteria. Require at least a 50% decrease. |
| SC-005 | Divide reused lookups by total lookups per source and workspace cohort. Require at least 90%. Count HTTP requests at the fixture while opening 30 equivalent documents concurrently. Require exactly one retrieval. Repeat with two reader identities and confirm isolation. |
| SC-006 | Give an editor a nested-array fixture with an incorrect selection. Observe without coaching or admin intervention. Record whether the editor used inspection, selected the intended array and rendered its rows, with elapsed time and any support contacts. |

The March 1, 2027 design-partner gate requires passing permission, isolation, retention and retrieval-budget checks on an enrolled workspace. At the April 2 freeze, archive the focused suite results, two-client repair exercise, private Sheets ownership transfer and PDF-enabled export results. On April 27 review those records and warm-load and reuse measurements before changing cohort enrollment. Keep enrollment restricted if evidence is missing. Adoption and quarterly support measures require post-launch observation.

The disposable setup used Node 22.23.5, Yarn 4.18.0 and Docker Compose PostgreSQL and Redis. The 51-row fixture served 52 CSV lines including its header. The live-table schema migration was applied, rolled back and reapplied on the test database. The community edition reports PDF export as unavailable. Real Google consent, a PDF-enabled distribution, production support ticket counts and future release-gate decisions require external validation.

### Local validation record, December 24, 2026

The focused run passed 42 tests in 17 test projects/files. An expanded follow-up passed 26 tests across six project/file combinations. The counting fixture received one GET for 30 concurrently opened equivalent definitions. Five simultaneous forced refreshes shared one attempt. PostgreSQL retained the last successful rows after an upstream failure and rejected a completion racing with source removal. The authenticated action-limit check rejected the 21st preview and the 21st refresh independently and allowed another member to proceed.

The editor-state exercise replayed a local insertion and its ID repair on a second client as remote transactions. The clients converged without a repair from the receiving client. The stream exercises covered cross-origin header confinement, redirect limits, twenty-page truncation, the cumulative decoded-byte limit and a CSV source that kept its socket open after the preview lookahead. A queued task issued zero GETs while disabled and one after re-enablement. The mocked Google callback required its state cookie, rejected replay and stored a member grant that was cleared on disconnect. Single-document and archive export tests passed against saved rows. All three additive migrations ran in the disposable development database.

Actual Google consent, PDF-enabled export, an unaided human inspector exercise and matched browser warm-load measurements are outstanding release evidence. The editor-state test exercises the collaboration transaction boundary; a two-browser WebSocket session and a mobile viewport walkthrough still need release QA. No future cohort gate or post-launch outcome has been certified.

The final focused run passed all 48 tests across 17 project/file combinations, including exact range approval, consent-bound bulk reassignment with an item-level failure, retained copies, custom-domain and ancestry denial, and automatic/manual schedule boundaries. The two export regression tests passed separately. The production build and TypeScript check passed. All 97 changed source and test files passed the formatter. The repository-wide formatting command reported pre-existing differences in `server/models/Integration.ts` and `shared/editor/commands/table.test.ts`. Neither file was changed.

Current gate decision: retain operator-only enrollment. The March design-partner checklist has local evidence for isolation, permissions, retention and bounded reads. The freeze and general-availability gates remain open pending the external exercises above and the scheduled reviews.
