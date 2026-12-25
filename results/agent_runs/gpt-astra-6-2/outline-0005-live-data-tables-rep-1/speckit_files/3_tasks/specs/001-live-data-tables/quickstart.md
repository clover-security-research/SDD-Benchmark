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
