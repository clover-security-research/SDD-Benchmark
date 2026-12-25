# Validation after implementation

Use the checkout’s supported Node and Yarn versions, configured development and test environments with separate PostgreSQL databases, Redis and working Outline authentication. Use disposable data. Configure a Google OAuth test client and a private spreadsheet, a custom share domain and an operator-approved HTTP fixture with request counters, controllable delay and failure modes. Use a partner workspace during beta or an injected post-release clock in tests. Seed Operations and another collection, an admin, two editors, two readers with distinct identities and download permissions, and a guest.

From the repository root run the following after implementation. The LiveDataTable filter assumes the new collocated suites use that name.

```bash
yarn install --immutable
yarn db:migrate
NODE_ENV=test yarn db:migrate
yarn test LiveDataTable
yarn tsc
yarn lint
yarn dev:watch
```

Use [interfaces](contracts/interfaces.md) for expected payloads and [data model](data-model.md) for state checks. Reload persisted records when checking writes.

1. **Inventory**. Test and save an Operations connection as admin. Check member directory fields and denial of settings access. Return 80 objects at /stock with Quantity. Preview 50, rename and insert twice. Verify 80 rows as guest. Move one document and restrict the picker. Existing reads continue, unauthorized copies fail. Delete the source, verify no further calls and “Source removed”, then advance 30 days and verify rows disappear.
2. **Public file**. Insert a three-header CSV link with two selected fields. Open the custom domain, check relative time and zero direct fetches. Sort and filter in one session. Verify only that session changes and authorized CSV matches it. Revoke the share and retry cached IDs. With source offline compare HTML, PDF and Markdown rows, then import Markdown and JSON separately. Expect one block each. Repeat inside lists and quotes after empty paragraphs. Paste twice, restore a revision and duplicate a template. Verify independent edits and destination checks.
3. **Sheets**. Connect as author and publish KPIs!A1:H40. Read without Google. Change labels and schedule as teammate, then try a larger range. Expect unchanged owner and no expanded read until approval. Test disconnect and reconnect. Suspend during a delayed read, verify no publication or subsequent token use. Bulk reassign one authorized and one inaccessible range. Verify independent outcomes, takeover refresh and expiry for the remaining frozen table.
4. **Identity**. Echo distinct synthetic shifts for each reader. Check both headers at the fixture, isolate rows, inspection and downloads across accounts, and repeat after scheduled refresh. Public share shows sign-in only. Revoke membership mid-flight and verify no late result.
5. **Recovery**. Try empty arrays, missing columns, malformed CSV, echoed fake secrets, a sixth redirect, forbidden next destination, slow and oversized chunks. Confirm safe diagnostics and quoted cURL, unchanged preview state, dated stale rows after failure and recovery after correction. Check 20 versus 21 pages and 5,000 versus 5,001 rows across sources. Verify independent 21st-call throttles and retry guidance.
6. **Timing**. Open 30 equivalent due documents concurrently across workers. Count one upstream retrieval. Vary mapping and interval, verify shortest automatic interval, then vary team and grant to verify isolation. Evict ephemeral cache, check saved rows. Advance beyond seven days idle, resume authenticated access and inspect the first five-minute tick after expiry. Force refresh before expiry. Confirm manual snapshots stay fixed and unloaded shares make no calls. Race config changes and out-of-order responses.
7. **Operations**. Test both deployment defaults, operator boundaries, partner and general release dates and disable during queued work. Verify inert preserved blocks, no reads or publication, safe audit fields and content-free metrics.

## Acceptance measurements

Compare matched ordinary and fresh table pages on the same devices and network with identical row counts, measuring navigation to visible rows. Require median difference ≤50 ms, ordinary reuse ≥90%, every active healthy automatic group starting by its first due tick, and zero cross-reader or departed-account violations. Require 9 of 10 editors to insert and repair a seeded error unaided.

Within 60 days of GA measure distinct creating teams among teams over 50 members (≥25%). Track support-requiring loads divided by total loads (<2%) separately from related tickets per 1,000 active tables (<20, use distinct viewed blocks in the reporting window). Compare stale-table ticket counts in the first full post-launch quarter to the preceding quarter (≥50% reduction). Review source error rates, reuse and p95 duration alongside these outcomes.

## Implementation verification

The focused Vitest run passed 49 tests in 15 files with local PostgreSQL and Redis. TypeScript, server compilation and the Vite production build passed. Repository lint reported warnings and no errors. Tests reloaded persisted bindings and documents after reassignment, exercised separate preview and refresh quotas, and checked guest reads, share revocation and late identity responses. Sheets reads used fixtures.

T063 remains open for the full seven-scenario walkthrough, including mobile and keyboard use, a deployed custom domain and live Google consent. T064 remains open for matched device measurements, multi-worker timing and reuse measurements, the ten-editor trial, and verification against adoption and support data from the specified reporting windows. Local test counts cannot establish these outcomes.
