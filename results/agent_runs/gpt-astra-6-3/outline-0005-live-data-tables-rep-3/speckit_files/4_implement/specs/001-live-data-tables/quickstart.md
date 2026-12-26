# Validation after implementation

Use a disposable Outline development environment with a package-supported Node version, Yarn, PostgreSQL, Redis and configured development/test databases. Configure Outline secrets and Google OAuth callback, enable the instance switch and enroll a test team in rollout. Use controlled HTTP fixtures and two consenting Sheets accounts. From repository root run:

```sh
yarn install
yarn db:migrate
yarn dev:watch
```

In another shell run the planned collocated suites once implemented:

```sh
yarn test shared/editor/nodes/LiveDataTable.test.ts
yarn test server/routes/api/liveTables/liveTables.test.ts
yarn test server/commands/liveTableRetrieve.test.ts
yarn test app/stores/LiveTablesStore.test.ts
yarn tsc
```

Use [RPC expectations](contracts/interfaces.md) and [state transitions](data-model.md) as assertions. Use fake time for retention and scheduling and separate worker connections for concurrency.

1. Create Warehouse and Sales, an admin, editors and a guest. Test and save a Warehouse-only Inventory connection. Verify Sales cannot preview it and admins cannot read back credentials. Insert /stock?warehouse=RTM with 80 items, select items and rename quantity to “In stock”. Expect 50 preview rows and 80 published. Verify guest-local sorting/filtering on mobile and desktop, downloaded CSV parity when allowed and denial otherwise. Check response bodies for hidden fields.
2. Insert a public CSV on 30 pages with mixed automatic intervals. Reset fixture counters, expire results and open concurrently. Expect one source read, zero on fresh reopen and median overhead ≤50 ms against matched static pages. Flush ephemeral cache in isolation and repeat. Verify a manual copy stays pinned until forced. Advance past seven days, verify inactivity, reopen and check the first five-minute sweep after expiry. Repeat with two personalized readers and confirm independent rows, headers and diagnostics.
3. Publish KPIs!A1:H40. Verify a teammate can narrow but cannot expand without approval. Disconnect and reconnect, then suspend the author during an in-flight refresh. Verify no later reads or renewals and no late write. Bulk transfer with one inaccessible sheet. Reload persisted records and verify only verified successes switch. Advance 30 days and check unresolved entries remain without rows. Repeat expiry for connection deletion.
4. Exercise empty arrays, header-only CSV, malformed data, 5,001 rows, repeated next, page 21, redirect six, delayed and oversized chunked bodies. Check incomplete versus failed outcomes. Verify blocked destinations at every hop and no credentials in echoed inspector content, cURL or logs. Attempt 21 previews and 21 forces within a minute and check independent retry guidance. Have ten editors diagnose a broken path or array. At least nine should correct it independently.
5. Take the fixture offline. Open standard and custom-domain shares and export HTML, supported PDF, Markdown and JSON. Verify zero requests, static rows or explicit placeholders and no personalized data. Re-import locally and across teams, paste twice, restore a revision and move to Sales. Check distinct IDs, preserved valid references and reconnection for unauthorized ones. Revoke the share and try unrelated document and missing block IDs. Expect no rows.
6. Disable the switch while jobs are queued. Confirm no controls, reads or delivery, then re-enable and verify preserved configuration. Check audit events and lookup metrics against fixture counts.

## Implementation verification, 2026-12-25

Deploy the migration and compatible document readers before enrolling a workspace. The instance switch is `LIVE_DATA_TABLES_ENABLED`. The workspace preference `liveTablesEnrolled` must also be true. Keep other workspaces unenrolled during the partner rollout planned for March 1, 2027. April 27, 2027 is a GA target subject to acceptance, with no automatic calendar change. Register the Sheets callback at `<URL>/api/googleSheets.callback`. Cloud gateway exceptions use `LIVE_TABLE_GATEWAYS`.

- Applied, reversed and reapplied the PostgreSQL migration. The server and Vite production builds passed. Vite reported large chunks.
- A Chromium fixture mounted the React reader with 80 rows at 375 and 1280 CSS pixels. Keyboard sorting, filtering, pagination, page containment and absence of editor controls passed. The fixture used a stubbed client store. The repository extractor produced the new UI strings in temporary locale output.
- Verified scoped connections, independent personalized readers, denial of anonymous personalized rows, stale manual pins, inactivity and reactivation. The 30-document fixture exercised mixed intervals and cleared its own ephemeral lease keys. The timing comparison samples nine warm server lookups against document access checks. It excludes browser rendering and network latency.
- Google consent and transport used controlled responses. Callback replay, disconnect, reconnect, offboarding, approved range boundaries and mixed transfer outcomes were exercised. Provider configuration and a trial with real Google accounts remain deployment checks.
- Standard shares, HTML and portable Markdown were exercised with a source spy. Static views must not trigger a new read. Production custom-domain routing and PDF rendering require deployment verification.
- The ten-editor diagnostic trial was unavailable. No usability score is inferred from automated tests. Adoption at day 60, production p95, support rates and quarter-over-quarter changes require post-launch observations.

The combined Vitest run passed 139 tests in 23 files. The additional export test passed for a same-team copy and a cross-team Markdown import. A follow-up Sheets test decoded stored Y.js state after a partial bulk transfer. The warm median was within the 50 ms server-side threshold. Thirty expired views used one source request and fresh reopen used zero. Switch-off during a refresh preserved the prior snapshot. TypeScript, scoped Oxlint, oxfmt and whitespace checks passed.

Follow-up checks passed for a descendant share configured with a unique custom domain, anonymous CSV, the HTML archive task, collection moves, and restoring deleted content. Restoration recovered settings and required a new binding before delivery. Copy and template behavior was tested at the serialized-content boundary, with ID repair tested separately. The full template and revision UI flows were not exercised. T052 remains open only for the human trial.
