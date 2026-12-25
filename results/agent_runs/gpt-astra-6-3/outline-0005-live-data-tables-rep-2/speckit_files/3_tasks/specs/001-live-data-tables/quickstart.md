# Validation guide

Run after implementation in a disposable checkout with Node 24.22.3, Corepack, Docker, a configured Outline .env and separate development and test databases. Point development at the Compose outline database. Configure local authentication, Google consent with the [callback](contracts/api.md), a test spreadsheet and a custom-domain test share.

```sh
corepack enable
yarn install --immutable
docker compose up -d postgres redis
yarn db:migrate
yarn dev:watch
```

Use a partner fixture and controlled clock after March 1, 2027. Create an admin, two editors, a guest without download rights and a second workspace. Run planned collocated tests in another terminal with the test database migrated.

```sh
yarn test server/routes/api/dataTables/dataTables.test.ts
yarn test server/queues/tasks/RefreshDataTablesTask.test.ts
yarn test shared/editor/nodes/LiveDataTable.test.ts
yarn tsc
yarn lint
```

1. Serve a counted fixture returning {"items":[{"sku":"A","qty":3}]} at /stock?warehouse=RTM. Test GET and save Inventory for Logistics with each auth mode. Verify member metadata only, replacement-only secrets and audit events. Preview items, rename qty, insert and force refresh after changing 3 to 4. Guest sees 4. Move outside Logistics and verify existing access but no new selection.
2. Insert CSV and nested JSON links. Open a custom-domain share on mobile. Verify relative time and zero upstream calls. Check independent sorting/filtering, denied guest CSV and exact permitted download order. Revoke share, remove block and revoke membership separately. Repeat saved reads and expect denial.
3. Open 30 equivalent documents simultaneously at expiry with mixed intervals. Count one retrieval. Advance five-minute ticks, simulate seven days idle, resume and evict transient cache. Verify shortest interval, manual inactivity and retained success. Compare two personalized users, another workspace and anonymous access. Require zero crossovers and inspect outbound identity headers.
4. Publish KPIs!A1:H40. Edit as colleague, renew token, explicitly take over, disconnect and reconnect. Suspend or remove owner during queued work. Verify zero new calls as inactive owner, consent and mixed bulk outcomes. Check frozen rows immediately before and hidden at day 30 for offboarding and connection deletion. Voluntary disconnect alone retains rows.
5. Exercise 50/51 preview rows, 5,000/5,001 rows including Sheets, 20/21 pages with each continuation format, five/six redirects, oversized chunked bodies and timeout. Check internal policy defaults and redirected destinations. Attempt 21 previews and refreshes separately within a minute. Verify retry guidance. Break a path then a mapping, inspect masked cURL and bounded body, confirm unchanged success time, repair and refresh. Check empty arrays.
6. Duplicate, paste, instantiate templates, restore revisions and import Markdown/JSON. Verify independent IDs, one live node, rejected forged bindings and cross-team reconnection. Compare HTML, Markdown and printed PDF with saved rows while source is offline. Verify personal export restrictions.
7. Test both rollout boundaries and operator disablement with queued work. Expect inert preserved blocks and no data access when disabled. Re-enable and verify settings survive.

Compare paired warm page-load medians against ordinary tables (≤50 ms difference). Require ≥90% routine reuse, healthy updates by first post-expiry tick plus retrieval time and <2% support-requiring loads. Track p95 by source, tickets per 1,000 tables and 50% quarterly stale-ticket reduction. Observe at least 9 of 10 editors independently repair a fixture. At GA +60 days divide distinct adopting teams by all teams over 50 members, restricting both counts to that cohort. Target ≥25%.
