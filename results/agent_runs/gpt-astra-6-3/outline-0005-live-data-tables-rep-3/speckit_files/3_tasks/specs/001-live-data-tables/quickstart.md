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
