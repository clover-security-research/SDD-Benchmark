# Validation guide for the implementation

Run after implementation on a disposable local Outline workspace. Use a supported Node version, Yarn, PostgreSQL and Redis. Configure local environment values from `.env.sample`, including database and Redis URLs and development authentication. Enable the workspace rollout flag. For Sheets, configure an OAuth client with the implemented callback and a restricted test worksheet. For PDF, use an edition with the PDF renderer enabled.

```bash
yarn install
yarn db:create
yarn db:migrate
yarn dev:watch
```

Use a request-counting fixture for HTTP, a publicly reachable CSV/JSON fixture for editor links and a separately operator-approved private fixture for connection tests. Create an admin, two editors and a guest reader. Use isolated fixture credentials. Run the feature's collocated suites with `yarn test LiveData`, and run `yarn tsc --noEmit` and `yarn lint`.

| Scenario | Procedure and expected outcome |
| --- | --- |
| Connection publishing and refresh | Create and test an authenticated collection-scoped connection, publish 30 copies with mixed intervals, then open as authorized readers. Assert one ordinary fetch per shortest applicable interval, including concurrent misses. Move a document and check its table still loads and destination picker eligibility applies. Advance beyond seven days and confirm no scheduled refresh. |
| Bounds and failure | Exercise Link and JSON pagination, exact and exceeded limits, empty data, timeout, malformed content and a repeated continuation. Assert truncation when more rows are indicated and prior success retained after failure. Check each independent preview/refresh rate limit and verify previews do not publish. |
| Private destinations and diagnostics | Check approved private connection access and public link denial. Assert redirect and continuation enforcement and that credentials and identity stay on the configured origin. Inspect failed attempts and verify fixture secrets never reach diagnostics, cURL copies or logs. |
| Personalized results | Fetch as two users and compare independent cache, diagnostics and exports. Verify anonymous share placeholder and zero outbound requests. Deny download for a reader without document download permission. |
| Sheets lifecycle | Connect as the original author, publish a private range and edit it as another editor. Verify fetches retain the grant owner. Disconnect, suspend and remove in separate runs. Check immediate fetch cutoff, reassignment eligibility and expiry of preserved rows at 30 days. Apply consented reassignment and verify new owner fetch. |
| Share and export round trip | Publish CSV on a custom-domain share. Verify projected rows, local sort/filter and update time without source requests. Check saved-only HTML, Markdown and edition-supported PDF, plus JSON configuration. Import Markdown and JSON into another workspace and verify unresolved bindings. Repeat with copy, duplicate, template, revision, list and quote contexts. |
| Operations | Verify admin auditing, instance disable behavior, and metrics without user identity or secrets. Compare page-load medians with an ordinary table, and calculate reuse ratio from result traffic. |

See the [contracts](contracts/interfaces.md) and [data model](data-model.md) for state and authorization expectations.

## Implementation validation

The test database and Redis ran in an isolated Compose project. The feature suites used request-counting HTTP sources and a mocked Google OAuth provider. A 30-document fixture with mixed intervals made one ordinary upstream request. The other 29 documents reused the saved result (96.7%). A warm lookup for an established binding had a median of 22.8–28.5 ms across local fixture runs. Concurrent lookups for new bindings had a higher median of 195.6–258.7 ms. That measurement covers the results RPC. The signed-in page-load comparison remains a rollout measurement.

Chromium at an emulated iPhone 13 viewport verified keyboard activation of column sorting, local filtering, and horizontal scrolling confined to the table. The custom-host share test loaded saved rows through the Markdown route. Static HTML and Markdown were verified against saved projections. PDF rendering still needs a run in a PDF-capable edition.

For rollout, divide the count of eligible workspaces with an active table by the count of eligible workspaces. Count reuse against terminal signed-in result lookups. Report source errors against completed fetch attempts and use fetch duration samples for p95. Tag support cases as `live-data` and measure cases requiring escalation per table load. Track support volume as tagged cases per 1,000 active tables in the same workspace cohort and observation window.

The December 18 design review, January 29 and February 19 checkpoints, March 1 beta, April 2 freeze, and April 27 general availability remain future checkpoints. Record real Google account, PDF-edition, page-load, adoption, and support outcomes at those checkpoints.

Set `LIVE_DATA_TABLES_WORKSPACES` to the design-partner workspace UUIDs and `LIVE_DATA_PRIVATE_ADDRESSES` to the specific approved IP addresses or CIDRs. The self-hosted cron service dispatches refreshes each minute. Cloud installations call `/api/cron.minutely` on the same cadence with their cron credentials.
