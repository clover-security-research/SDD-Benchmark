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
