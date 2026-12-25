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

## Implementation validation, 2026-12-25

The implementation run used Node 22.23.5 (a supported project pin), Corepack Yarn 4.18.0, a temporary PostgreSQL instance and Redis 7.4.2. Yarn installed the locked dependencies immutably. A second empty validation database migrated through all four feature migrations. The local environment had no Docker service or live Google account. The provider tests use controlled responses with real grant and transaction persistence.

Set DATA_TABLES_PARTNERS to a comma-separated list of workspace UUIDs. The gate opens for these teams at 2027-03-01 00:00 UTC and for all teams at 2027-04-27 00:00 UTC. DATA_TABLES_ENABLED=false overrides both dates. External schedulers should POST to /api/cron.fiveMinutes every five minutes with their existing cron credentials.

| Check | Local observation |
| --- | --- |
| Editor rendering | In jsdom, after five warmup pairs, 21 paired mounts of 30 rows and two columns had median times of 6.24 ms for static content and 17.23 ms for a warm live block. The 10.99 ms difference excludes network and browser page loading. |
| Concurrent retrieval | Thirty separate documents with equivalent requests and 5-minute, hourly and manual intervals made one initial upstream request. The hourly consumer observed expiry at the shortest active interval. The test exercised dated fallback, retry suppression, next-tick recovery, dormant resumption and stale job rejection. |
| Access | The tests observed zero row crossovers for different users, changed email and anonymous visitors. Cross-team imports received no active binding. Shared reads and offline exports made no upstream requests. Mock provider tests covered disconnection, in-flight suspension, handover and the day-30 boundary. |
| Editing and print | Ten simulated ProseMirror peers made zero repairs on the initial remote edit. One local edit repaired the missing identifier and nine peers accepted that ID without additional repairs. A 5,000-row print simulation rendered every row, returning to fewer than 50 mounted rows afterward. |
| Inspect | API tests reproduced a missing mapping, retained the last compatible rows, identified the missing key in Inspect and verified recovery. This is separate from the SC-05 human usability study. |

No representative human editors were available. For SC-05, assign five editors a broken path and five a renamed field, randomize fixture order, and record unaided successful correction followed by Refresh now and confirmation of the new timestamp. Report successes out of ten, time to correction and assistance requests. The target is nine unaided successes. A real mobile custom-domain session, a live provider consent round trip and a printed PDF still require deployment validation.

## Post-release reporting

- SC-01. At 2027-06-26 00:00 UTC, snapshot non-test workspaces with over 50 active members. Count distinct teams in that cohort with at least one approved table activation during the previous 60 days. Include historical activations even if the table was later removed. Divide by all teams in the same cohort and compare with 25%.
- SC-02. Pair warm live and static document navigations by viewport, region, document size and row count. Compare median navigation-to-render times weekly with the 50 ms budget. Report p95 retrieval_ms by source from the data_tables distribution. Compute the routine reuse percentage from reuse outcomes divided by all routine reads, excluding previews, explicit refreshes and export traffic. Target 90% or higher.
- SC-03. Weekly, count distinct failed loads linked to a support case divided by total loads, targeting less than 2%. Separately report table tickets per 1,000 active tables. Compare stale-table case counts for consecutive complete UTC calendar quarters and target a 50% reduction. Deduplicate reopened cases. Report missing denominators as unavailable and exclude all source URLs, credentials, bodies and personal identifiers.

The final combined run passed 145 tests across 20 Vitest suites, including existing collaboration, duplication, import, cron and team presenter regression tests. Both Vite and server compilation passed, as did TypeScript and the changed-file type-aware lint check. Full lint reported 234 warnings outside the changed files and zero errors. The host-context test accepts the share’s workspace and rejects a different host workspace. The independent rate-limit test accepted 20 requests for each action and rejected each 21st attempt with HTTP 429 and Retry-After.
