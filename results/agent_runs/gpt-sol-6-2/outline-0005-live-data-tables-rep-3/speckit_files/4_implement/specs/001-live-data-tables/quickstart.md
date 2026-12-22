# Validation Quickstart

Run this after implementation in a development checkout. Use a Node version supported by package.json, Yarn via Corepack, Docker with PostgreSQL and Redis, and an Outline sign-in provider. Use a PDF-capable edition for the PDF scenario. Prepare two collections, an admin, an editor, two readers, a second workspace, and a test public share. Provision a controlled HTTPS source for CSV, JSON, personalized responses and error fixtures, and two test Google accounts with a restricted range. Count upstream requests in the fixture and use controlled clocks in automated cases.

```sh
corepack enable
yarn install
docker compose up -d postgres redis
yarn db:migrate
yarn dev:watch
```

Configure the local environment and database using the repository's development settings. Keep fixture secrets out of logs. For the focused suite once implemented, run `yarn test liveData dataConnections` using those names for the feature's collocated tests, followed by `yarn tsc`, `yarn lint` and `yarn format:check`.

| Scenario | Expected outcome |
| --- | --- |
| Create a scoped bearer connection and insert an identical mapping into two runbooks. Preview, then open both concurrently. | Preview caps at 50 without publishing. After preview, concurrent eligible reads share one saved fetch. Both display the same update time. Unscoped editors cannot bind it and API responses omit secrets. |
| Configure mixed automatic intervals, advance time, then view a manual-only block. Trigger explicit refresh twice concurrently. | Cron checks within five minutes and respects recent activity and shortest interval. Manual-only reads produce zero source requests. Concurrent explicit requests share in-flight work. Exceed each action quota and verify rate limiting independently. |
| Switch a managed fixture to invalid JSON, redirects, pagination cycles, slow responses and oversized bodies. | Retrieval honors cumulative budgets and rejects unsafe destinations, stale rows keep the original update time, and the inspector/cURL omit secrets and viewer identifiers. Readers cannot invoke edit actions. |
| Enable identity on a managed connection, then open as both readers and anonymously. | Each reader sees their own rows and only their own context can be used for exports. Anonymous visitors receive no personalized data. Verify internal destinations require operator approval and the feature preference on both deployments. |
| Insert public CSV with /data, publish on a custom domain, sort/filter and download. Export HTML, Markdown, PDF and JSON. | Public rendering and exports make zero origin requests. CSV uses configured column order and full eligible rows. Static formats render the table, JSON preserves safe configuration, and Markdown round-trips including nested blocks. Private source publication requires its grant. |
| Publish a restricted Sheets range, edit mapping as a different editor, attempt range change, then transfer or reassign. | Readers need no Google consent. Owner remains during mapping changes. Exact range authorization precedes retrieval. Disconnect, suspend or remove the owner and verify immediate fetch denial and proper recovery state. |
| Delete a connection, simulate 30 days, and copy/import into another workspace. | Authorized frozen rows disappear at expiry and copies require eligible setup. Source or publication changes immediately suppress mismatched rows. |
| Restart Redis and race refresh against revocation or a mapping edit. Disable the instance switch with a job queued. | Committed eligible rows survive cache loss. Superseded attempts cannot publish. Disabled routes and workers stop feature access and retrieval. |

Capture request count, reuse, duration and warm-page median versus a comparable ordinary table. Use the [interface contract](contracts/interfaces.yaml) and [data model](data-model.md) for exact coverage.

## Implementation verification

- Node 22.23.5 and Yarn 4.18.0 were used with local PostgreSQL and Redis. All five live data migrations applied to a fresh database.
- The HTTP fixture exercised two documents sharing a saved fetch, editor preview, slug resolution, separate personalized snapshots, public approval and redaction, CSV and Markdown snapshots, cross-workspace re-import, Redis cache loss, deployment disablement, concurrent removal, and retention expiry.
- The Google fixture exercised separate OAuth consent, encrypted refresh tokens, exact-range authorization, and disconnect with frozen rows. Nested Markdown fixtures exercised lists and blockquotes.
- Fifteen local warm API samples measured a 30.45 ms median for an ordinary table document and 66.96 ms for a live table document plus its snapshot request. The measured overhead was 36.52 ms. This comparison covers API latency rather than browser rendering or production traffic.
- Deployment enrollment uses workspace UUIDs for design-partner access and `*` for managed general availability. Portable configuration removes URL queries and requires setup when a query was removed.
- The focused feature and document regression suites passed 89 tests. The changed code passed formatting. The repository-wide formatter reported existing differences in `server/models/Integration.ts` and `shared/editor/commands/table.test.ts`.
- PDF output in a PDF-capable edition and the SC-006 exercise with participating editors remain unverified. Production adoption, support ticket trends, incident rates, and reuse targets require production observations.
