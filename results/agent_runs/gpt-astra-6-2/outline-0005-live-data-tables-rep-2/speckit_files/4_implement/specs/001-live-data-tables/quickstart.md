# Validate Live Data Tables

Run these scenarios after implementation in a disposable development workspace. Use a Node version allowed by package.json, Corepack/Yarn, Docker, a configured development .env with local database/Redis URLs and app secrets, and a test login provider. Configure a Google test OAuth client and callback for the private-sheet exercise. Use a test clock at GA or enable the design-partner flag during its window.

From the repository root run:

```sh
corepack enable
yarn install --immutable
docker compose up -d postgres redis
yarn db:migrate
yarn dev:watch
```

Open the configured app URL. Prepare Warehouse and Finance collections, an admin, two editors with different emails, a read-only guest and a published document on a test custom domain. Use a controllable HTTP fixture with request counter, an 80-row CSV and paginated JSON under data.rows. Enable internal access if using a local fixture. Use [the RPC contract](contracts/rpc.md) for permission and response assertions and [the data model](data-model.md) for persistence checks.

| Exercise | Expected observation |
|---|---|
| Connect Inventory using each auth mode, restrict it to Warehouse and test the base. Inspect settings as admin and member. Move a configured document to Finance. | Status returned; secrets never read back. Finance cannot newly select or preview Inventory. The moved block continues to load. |
| Insert /data using the CSV. Preview, rename and reorder columns, publish, then sort/filter on mobile and download. Compare another reader and a reader without download rights. | Preview has 50 rows, saved result has 80. CSV matches visible order/labels, sort stays local and unauthorized download fails. |
| Open thirty documents referencing one feed concurrently across two app processes. Repeat while fresh, change the feed, advance time, and run cron. Set all intervals to manual and advance again. | Counter increases once on first load and once per due interval. Minimum scheduled interval wins. Manual-only and inactive (>7 days) scheduled use add zero requests. Force refresh as editor and verify new rows. Restart Redis in the disposable environment and verify saved rows persist. |
| Enable identity and open as two users. Open share and export anonymously and as each user. Revoke document permission and share. Substitute a missing block ID. | Separate results for each viewer. Anonymous personalized blocks request sign-in. Shares and exports never increment the fixture counter. Revocation is effective immediately. |
| Move JSON rows to a different key and inspect as editor. Compare timeout, malformed CSV/JSON, header-only CSV and empty array. Correct the selector and refresh. | Failure retains last success and age. Inspector distinguishes HTTP from parsing failure. Copy as cURL has placeholders. Empty data is a new success. Guest cannot inspect/refresh. The 21st preview or forced refresh inside its own one-minute window is limited. |
| Exercise 21 pages, six redirects, 5,001 rows, a slow feed and streamed responses above 10 MB. Switch off internal access and try a redirect/page to an internal fixture. | Caps are cumulative. Row/page caps show truncation. Other limit failures preserve prior success. Restricted destination receives no request. No credential or identity reaches another source. |
| Connect two Sheets users, insert a private range, change its range as a teammate, then change spreadsheet. Disconnect or suspend owner while a read is in flight. Bulk reassign with consent including an inaccessible range. | Same-sheet edit keeps owner, different private sheet requires approval or explicit takeover. No obsolete result publishes. Editor sees Reconnect Google. Per-table outcomes identify failed transfer. Advance 30 days to verify unclaimed rows stop serving. Repeat retention checks after deleting an HTTP connection. |
| Duplicate, paste twice, restore a revision and import a legacy missing-ID block. Export HTML, Markdown, JSON and print/PDF, including nested blocks. Import JSON and Outline Markdown in same and foreign teams. | Each occurrence resolves independently. Static exports show saved rows and timestamps or “Data not loaded yet”. Round trips recover settings with current authorization. Foreign references are unavailable. Validate licensed PDF RPC in an entitled build. |
| Toggle operator off during work, then restore. Exercise dates immediately before and at both rollout boundaries with flagged and unflagged teams. | Disabled state preserves document content and denies retrieval and access. Only flagged teams enter in March. All enabled teams enter at GA. |

Run focused Vitest files for the implementing changes with `yarn test path/to/file.test.ts`, then `yarn tsc` and `yarn lint`. In integration tests use concurrent clients, controlled clocks and upstream counters. Compare median document load timings for matched ordinary and fresh live-table documents under the same warm conditions (delta ≤50 ms). Check at least 90% ordinary loads reused and record source-level error rates and fetch p95. Have an editor complete the selector correction unaided.

After rollout, group adoption by workspace size (>50 members, target 25% by GA +60 days). Correlate support-requiring load errors to total loads (target <2%), track unresolved tickets per 1,000 tables and compare tables/stale tickets across the full quarters before and after GA (target ≥50% decline).

Run `node server/test/fixtures/liveDataSource.mjs` for the local Inventory source.
The default base is `http://127.0.0.1:39081/`. Use `inventory.csv` for the
80-row CSV, `inventory.json` for two JSON pages, and `requests` to read the
cumulative source request count. Restart the fixture to reset the count.

## Measurement and reporting

Run `NODE_ENV=test node specs/001-live-data-tables/measure.cjs` after building against a disposable migrated database and Redis. The harness starts two application processes, warms both document types, compares the middle of 30 timed samples and asserts the source counter. An optional `LIVE_TABLE_BROWSER_CHECK` module receives the published fixture URL. The ten sequential forced reads following the reuse exercise measure source errors and nearest-rank fetch p95 separately.

All reporting intervals use UTC and exclude their upper endpoint.

| Measure | Population and window |
|---|---|
| Adoption (SC-001) | At June 26, 2027, divide distinct eligible workspaces with at least one `dataTables.insert` event by all eligible workspaces with more than 50 active members. Include eligible workspaces with zero events. Count each workspace once, irrespective of block copies. |
| Support-requiring load failures (SC-003) | Correlate support cases to distinct failed user-initiated result requests in the reporting interval. Divide those requests by all ordinary result requests, including reused successes. Count a request once even if several tickets reference it. Exclude previews, exports, forced refreshes and scheduler operations from both counts. |
| Unresolved tickets | At each reporting cutoff, divide open live-table tickets by distinct current document/block occurrences in eligible workspaces, then multiply by 1,000. Report an empty denominator as unavailable. |
| Ticket reduction (SC-004) | Count distinct tickets created with both tables and stale tags. Compare July 1–October 1, 2027 to April 1–July 1 (the preceding quarter). Also retain January 1–April 1 as the last complete pre-GA baseline. Divide the difference by the baseline ticket count and report a zero baseline as unavailable. |
| Reuse (SC-005) | Divide ordinary result requests served from an existing successful version by all ordinary result requests. Track initial retrievals, failed loads and saved-only share/export reads separately. |

### Local validation results

The two-process run used 80-row ordinary and live tables. Thirty simultaneous opens issued one upstream GET. Across 65 ordinary result requests, 64 reused a success (98.46%). The ordinary and fresh-live medians were 23.99 ms and 66.83 ms, a 42.84 ms difference. Ten additional forced inventory reads had zero errors and an 81 ms nearest-rank fetch p95. An earlier run during compilation exceeded the median delta target (68.45 ms). After the fresh-read optimization, the other measured run had a 30.91 ms delta.

With the coordination client disconnected, PostgreSQL still served all 80 saved rows. The due scheduled table refreshed once, and manual and inactive tables made zero requests. Chromium rendered the anonymous share at 390 × 844 and generated a 194,582-byte browser PDF without contacting the source. The community checkout has no licensed PDF endpoint. Sheets verification used controlled Google responses. Human usability and production adoption and ticket outcomes require participants and reporting data.
