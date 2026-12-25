# Research: Live Data Tables

**Feature**: `001-live-data-tables` | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

This file resolves every open technical question for the plan. Each entry gives the decision, the rationale, and the alternatives considered. Paths are repository-relative.

## 1. Editor block for the table

- **Decision**: A new atom block node `dataTable` in `shared/editor/nodes/DataTable.tsx`, extending `ReactNode` (`shared/editor/nodes/ReactNode.ts`) so it renders a React node view through the existing `createNodeViews` path (`app/editor/index.tsx`). Registered in the block extension list in `shared/editor/nodes/index.ts`, and in the server schema list in `server/editor/index.ts`.
- **Rationale**: Existing blocks with interactive UI (`Notice.tsx`, `Video.tsx`, `Embed.tsx`) use this pattern. The spec needs the table to be a block in the document (FR-007). The plain `table` node already owns sort and filter commands, but it has no source, so a separate node is cleaner than overloading it.
- **Alternatives considered**: Extending the `table` node with source attributes. Rejected: it would mix static cell content with a live source, and it would change behaviour of every existing table and the Markdown table serializer.

## 2. Block identifier

- **Decision**: Attribute `id` (UUID v4) assigned on insert and repaired with `RepairPlugin` (`shared/editor/plugins/RepairPlugin.ts`) using `needsRepair: !node.attrs.id`, the same as `CheckboxList.ts` and `ToggleBlock.ts`.
- **Rationale**: Satisfies the edge case "identifier missing after paste" and the AGENTS.md rule that repair plugins must use `RepairPlugin`. The repair only runs on local changes, so remote clients do not write it.
- **Alternatives considered**: Deriving the identifier from the document and position. Rejected: positions move when content is reordered.

## 3. Where results are stored

- **Decision**: Results live in a separate table `data_table_results`, keyed by a `cacheKey` hash of the normalized request and its scope. Block attributes hold configuration only. Nothing fetched is written into `Document.content` or `Document.state`.
- **Rationale**: `DocumentHelper.applyToState` (`server/models/helpers/DocumentHelper.tsx:784-805`) is the only server-side write path that keeps `content` and Y `state` consistent. Writing volatile rows into blocks would add frequent document revisions and collaboration updates and would fight with editors. FR-036 requires results to be loaded separately from content. Sharing one result among many tables (FR-021) is also impossible if results sit inside the block.
- **Alternatives considered**: Storing rows in block attrs. Rejected for the reasons above. Storing results in Redis only. Rejected: results must survive restarts and back the 30-day retention rule (FR-006) and Inspect history.

## 4. Deduplication, freshness, and background refresh

- **Decision**: Reads never contact a source. `dataTables.result` returns the stored row and, if it is older than the interval, enqueues one refresh guarded by a lock. A single lock per `cacheKey` uses `MutexLock` on `Redis.ephemeralClient` (`server/utils/MutexLock.ts`). Concurrent callers await the in-flight result (AGENTS.md `CoalescedFetch`/`KeyedCoalescedFetch` rule applies on the client; the server uses the lock plus the stored row).
- **Rationale**: Satisfies FR-020, FR-021, FR-022, and SC-003 with a per-cache-key lock. The result row carries `lastViewedAt`, which lets the background job find tables viewed in the last 7 days (FR-022) without a separate view table.
- **Alternatives considered**: A per-document refresh job. Rejected: it multiplies source requests by the number of documents, which the spec forbids (SC-003).

## 5. Scheduling cadence

- **Decision**: Add a five-minute interval to the cron runner: `TaskInterval.FiveMinutes` in `server/queues/tasks/base/CronTask.ts`, scheduled in `server/services/cron.ts` next to the existing `Day` and `Hour` intervals. A fan-out task (`DataTableScheduleTask`) selects due rows and enqueues one `DataTableRefreshTask` per row.
- **Rationale**: The runner has only `Day` and `Hour` (`server/services/cron.ts:42-49`). The spec needs a five-minute background refresh (FR-022, the assumption on freshness, and SC-009). A minute-level interval is the smallest change, and it reuses the existing `CronTask` machinery.
- **Alternatives considered**: One repeatable BullMQ job per result. Rejected: it adds per-row state to the queue and makes cancellation harder. Running the refresh on every request. Rejected: it violates FR-021.

## 6. Outbound HTTP and SSRF

- **Decision**: All source requests go through `server/utils/fetch.ts` and its filtering agent (`server/utils/requestFilteringAgent/index.ts`). Redirects use `redirect: "manual"` and a loop of at most 5 hops, re-checking host and credentials at each hop. The request uses `allowPrivateIPAddress` only when the workspace setting **Reach internal services** is on. Loopback and link-local addresses are refused in every case. This requires a small extension of the vendored agent: a new option that allows private ranges but still blocks loopback and link-local (including `169.254.0.0/16` and cloud metadata). The existing `allowPrivateIPAddress: true` path must be checked to confirm it does not allow loopback today; this is an open verification item for the first implementation task.
- **Rationale**: `fetch.ts` validates each DNS result at connect time (`makeLookup`), which is the strongest guard in the repository. The spec requires a stricter split than the current boolean. Trusted IdP calls (`server/utils/passport.ts:254`, `server/utils/oauth.ts:138,179`) pass `allowPrivateIPAddress: true`; those must not be reused for data tables.
- **Alternatives considered**: `validateUrlNotPrivate` (`server/utils/url.ts:119`). Rejected: a pre-flight lookup does not pin the connection, so it is open to DNS rebinding. `isExternalUrl` (`shared/utils/urls.ts:270`). Rejected: string check only; FR-044 needs real address checks.

## 7. Response size, timeout, and pagination

- **Decision**: Stream the body and count bytes as they arrive. Stop and record an error when the count passes 10 MB. Use a 15 second timeout. Follow pagination through a `Link` header `rel="next"` or a configured body path; stop at 20 pages or 5,000 rows, whichever comes first; never follow a next link to a different host than the connection's base address (FR-011).
- **Rationale**: AGENTS.md requires limits enforced while consuming data, not after buffering. `fetch.ts` has no size cap (research report), and `BaseStorage.ts:236-285` only checks upload size after download.
- **Alternatives considered**: Reading the whole body and truncating. Rejected by AGENTS.md. Using `Content-Length` alone. Rejected: it can be absent or false.

## 8. Parsing JSON, CSV, and JSON paths

- **Decision**: No new dependency. Write a small RFC 4180 CSV parser (`server/utils/csv.ts`) and a restricted JSONPath resolver (`server/utils/jsonPath.ts`) that supports dotted keys and numeric indexes, for example `$.data.rows` or `$.items[0].list`. Both are pure functions with unit tests. The row cap is applied during parsing.
- **Rationale**: The repository has no CSV or JSONPath library (checked `package.json`). The required grammar is small. Avoiding a dependency keeps the supply-chain surface small and lets the parser enforce the 5,000-row cap while it reads.
- **Alternatives considered**: `papaparse` or a full JSONPath library. Rejected: more surface than needed. Parsing in the browser. Rejected: the source must be fetched server-side so credentials and SSRF rules apply.

## 9. Google Sheets access

- **Decision**: Extend the existing Google plugin (`plugins/google/`) with a separate, incremental OAuth flow that requests `https://www.googleapis.com/auth/spreadsheets.readonly`. Sign-in scopes stay unchanged (`plugins/google/server/auth/google.ts:30-33`). Tokens are stored through `IntegrationAuthentication` (`server/models/IntegrationAuthentication.ts:45-56`, which uses `@Encrypted`), with a new integration service value for Google Sheets in `shared/types/integrations.ts`. The fetch calls `sheets.googleapis.com/v4/spreadsheets/{id}/values/{range}`.
- **Rationale**: Reuses encrypted token storage and the existing Google client configuration. Keeps Sheets access separate from sign-in, so members who never use tables are not asked for it.
- **Alternatives considered**: Adding the scope to sign-in. Rejected: it would ask every user for Sheets access. A service account per workspace. Rejected: the spec requires each table to read with the author's own access.
- **Open verification items**: (a) Whether `spreadsheets.readonly` needs Google's sensitive-scope verification for the production OAuth client. This is an operational dependency and is listed as a risk in `plan.md`. (b) Whether `IntegrationAuthentication` is keyed by user or only by team; the plan assumes per-user rows are possible and must be confirmed before the data model is finalized.

## 10. Feature flags and operator switch

- **Decision**: Two gates. (a) The operator switch is the environment variable `DATA_TABLES_ENABLED` in `server/env.ts`, default `false`. When off, the feature returns "Data tables are turned off" (FR-051). (b) Beta availability is a new value in the internal `TeamFlag` bitmask in `server/models/Team.ts:66`, set by operators for design partners (FR-052). The flag is removed or enabled for all workspaces at general availability.
- **Rationale**: `TeamFlag` is the closest existing operator-only per-team mechanism (no generic FeatureFlag model exists). An environment variable covers the whole-feature kill switch.
- **Alternatives considered**: A plan entitlement via `PlanFeature`. Rejected: the spec gates beta by feature flag, not by plan. A new generic FeatureFlag model. Rejected: unnecessary for one flag.

## 11. Reach internal services setting

- **Decision**: Store **Reach internal services** as a team preference (`TeamPreference` in `shared/types/team.ts:39`, persisted in `Team.preferences`). Its default is computed when the team is created or read: on for self-hosted, off for cloud (`isCloudHosted` in `server/env.ts:956`). Changes are admin-only and produce an activity event (FR-049).
- **Rationale**: Team preferences are admin-editable through the existing settings API and are shown in the workspace settings UI.
- **Alternatives considered**: An environment variable. Rejected: the spec requires per-workspace admin control.

## 12. Rate limits

- **Decision**: Add `TwentyPerMinute` to `RateLimiterStrategy` in `server/utils/RateLimiter.ts` (the existing set has `FivePerMinute` and `TwentyFivePerMinute` only). Apply it to the preview and refresh routes, keyed by user through the existing `rateLimiter` middleware (`server/middlewares/rateLimiter.ts`).
- **Rationale**: FR-017 requires exactly 20 per minute per user. Reusing 25 would not meet the requirement.
- **Alternatives considered**: Reusing `TwentyFivePerMinute`. Rejected: the limit would be wrong.

## 13. Activity log and operational logging

- **Decision**: Add event names (`dataConnections.create`, `dataConnections.update`, `dataConnections.delete`, `team.dataTablesReachInternal`) to the `Event` union in `server/types.ts` and record them through `Event.createFromContext` (`server/models/Event.ts:163`). Fetch logging uses the existing logger with table identifier, source type, status, duration, size, row count, and a `fromStorage` flag. Credentials and row values are excluded.
- **Rationale**: Matches FR-049 and FR-050 and reuses the existing event model.
- **Alternatives considered**: A separate audit table. Rejected: `Event` already holds actor, team, IP, and authentication type.

## 14. Credential masking and inspector data

- **Decision**: The request record stored with each result has credential values replaced by a fixed mask at write time, not only at display time. Secrets are never written to `data_table_results`. Inspect and cURL output use the stored masked record. The cURL placeholder is a fixed token, for example `<DATA_CONNECTION_SECRET>`.
- **Rationale**: SC-008 requires that no credential appears in any inspector view, cURL, log, or response. Masking at write time means a bug in a view cannot leak the value.
- **Alternatives considered**: Storing the raw request and masking on read. Rejected: a single missed view would expose secrets.

## 15. Editor and share rendering

- **Decision**: Two paths. (a) The editor renders a node view that calls the authenticated result API. (b) Shares, HTML, Markdown, and PDF exports run a pure resolver (`server/editor/dataTables/resolveStoredResults.ts`) that replaces each `dataTable` node with a static `table` node built from the stored result, or with a "Data not loaded yet" paragraph. Shared pages get results inlined in the `shares.info` response, so visitors make no API call that could contact a source. Reader-specific results are shown as "Not available on shared pages" and, for exports, as "Not available in exports" (decision recorded in the spec assumptions).
- **Rationale**: Keeps the export and share paths free of source calls (FR-032, FR-034) and reuses the existing static rendering path (`DocumentHelper.toStaticHTML`, `toMarkdown`, `toHTML`).
- **Alternatives considered**: Calling the source during export. Rejected by FR-034.

## 16. Markdown serialization

- **Decision**: `DataTable.toMarkdown` writes a short, parseable paragraph (the table label or source name). The static table is produced only by the export resolver in decision 15. Parsing a paragraph back does not recreate a data table, so the Markdown round trip is lossy by design. JSON export keeps the configuration (FR-035).
- **Rationale**: Markdown has no way to carry source configuration, and the spec requires configuration to survive only through JSON, copy-paste, and document content.
- **Alternatives considered**: A custom Markdown fence containing JSON. Rejected: it exposes configuration in text exports and complicates the parser. This choice must follow the AGENTS.md rule to write the leading blank line separately from the block opener, with parse-serialize-parse tests inside lists and blockquotes.

## 17. Google account offboarding

- **Decision**: No stored flags. Each fetch checks the author's state first: active member and a live Google integration. If either fails, the fetch stops before any Google call, and the table's "Needs a new owner" or "Reconnect Google" state is derived when the result is loaded. The check runs on every refresh, so the table stops reading within one cycle (SC-009).
- **Rationale**: Avoids a race between suspension and a flag update, and matches the five-minute refresh cycle.
- **Alternatives considered**: Revoking tokens in the suspend command. Rejected as the only mechanism: it does not cover every removal path.

## 18. Retention of results after a connection is deleted

- **Decision**: Soft-delete the connection (`deletedAt`, paranoid). A daily `CronTask` removes results for deleted connections older than 30 days (FR-006). Tables referencing a deleted connection show "Source removed".
- **Rationale**: Fits the existing `CronTask` pattern (`CleanupOldEventsTask.ts`, `CleanupDocumentInsightsTask.ts`).

## Verification items to close in the first tasks

1. Confirm whether `allowPrivateIPAddress: true` currently permits loopback. If it does, the new option in decision 6 is required before any table is loaded.
2. Confirm `IntegrationAuthentication` can hold per-user rows (decision 9).
3. Confirm the document download permission name in `server/policies/document.ts` for the CSV download route (decision in `contracts/data-tables-api.md`).
4. Confirm the `shares.info` response shape before adding the inlined results.

## Verification results

Checked on 2026-12-24 against the current working tree.

1. **IntegrationAuthentication per user (T002, verification item 2).** The model (`server/models/IntegrationAuthentication.ts`) has both `userId` and `teamId` foreign keys. The baseline schema (`server/migrations/baseline/schema.sql`, table `authentications`) has no unique constraint on `(userId, teamId, service)`. The only index is the non-unique `authentications_team_id_service`. So one row per user for Google Sheets is possible without a schema change. Uniqueness is not enforced by the database, so the Sheets authorization code (T082) must look up and update the existing row by `(userId, teamId, service)` rather than insert a second one, or add a unique index in a later migration.
2. **Download permission name (T003, verification item 3).** The permission is `download` on `Document`, defined in `server/policies/document.ts`. It requires `read` and either a non-guest, non-viewer user or the team preference `ViewersCanExport`. T051 should check `can(actor, "download", document)`.
3. **shares.info response shape (T004, verification item 4).** The public-link branch of `server/routes/api/shares/shares.ts` (when `id` is in the body) sets `ctx.body = { data: { shares, sharedTree, team, collection, document }, policies }`. The `document` value comes from `presentDocument`. A `dataTableResults` key belongs in that `data` object. The snapshot in `server/routes/api/shares/__snapshots__` will change when the key is added. The authenticated branch (no `id`) has a different shape and does not need the key.
4. **Rate limiter.** `RateLimiterStrategy` had `FivePerMinute`, `TenPerMinute`, and `TwentyFivePerMinute` for the 60-second window. This feature adds `TwentyPerMinute` (20 requests per 60 seconds).
5. **allowPrivateIPAddress and loopback (T001, verification item 1).** Yes, it does. In `validateIPAddress` (`server/utils/requestFilteringAgent/index.ts`), the private-range check is skipped entirely when `allowPrivateIPAddress` is true, so loopback (`127.0.0.0/8`, `::1`), link-local (`169.254.0.0/16`, including the metadata address `169.254.169.254`, and `fe80::/10`) and IPv4-mapped forms are all accepted. The same rule applies to the proxy path, which calls `validateIPAddress` too. The trusted IdP call sites (`passport.ts`, `oauth.ts`) rely on this. Data tables therefore use the new option `allowPrivateIPAddressExceptLocal` (T022), which refuses loopback and link-local before the allow list is consulted. `server/utils/requestFilteringAgent/index.test.ts` asserts the current behaviour and the new refusal.

## Performance results (T100)

**Scheduler EXPLAIN (data-model.md §3).** Measured in a transaction on `outline-test` with a temporary copy of `data_table_results` (`LIKE ... INCLUDING ALL`), 200,000 rows across 50 teams, `lastViewedAt` spread over 90 days (15,480 rows within 7 days), then rolled back. Query: the `lastViewedAt >= now() - 7 days` filter, the per-interval due clauses, `ORDER BY lastAttemptAt, id LIMIT 500`.

- **Existing indexes only**: `Seq Scan` over all 200,000 rows (`Rows Removed by Filter: 186,958`), then top-N heapsort. Execution 39 to 44 ms (single run each, local temp table).
- **Partial index `WHERE "lastViewedAt" > '2026-10-01'`**: not used by the planner, and 42 ms. A literal cutoff cannot express the rolling 7-day window, and index predicates cannot use `now()`.
- **Plain btree on `lastViewedAt`**: `Bitmap Index Scan` on the index, then `Bitmap Heap Scan`. Execution 21 ms, about 2x faster on this scan.

**Decision: no partial index and no migration.** The scan runs in a background cron every five minutes, so 40 ms per run is not on any request path. The index saves about 20 ms per run and adds write cost on every throttled `lastViewedAt` update. A partial index is not possible with a rolling window. Revisit if the table grows past roughly 2 million rows or the scheduler is moved onto the request path.

**SC-002 in-process (`server/services/dataTables/resolveStoredResults.perf.test.ts`).** Median of 15 runs after warm-up, 5,000-row table:

- Stored path (`buildStoredShareResult` plus `resolveStoredResults` over a `dataTable` block): 1.90 ms.
- Ordinary table (`resolveStoredResults` over a plain `table` node): 2.71 ms.
- Delta: -0.81 ms, within noise. The test asserts only that the delta is under 50 ms.

This excludes the database read in `loadStoredResultViews` (by cache key, one query per document), which was not measured.

**Not measured (remain for T102 end-to-end run):**

- The 50 ms median browser page-load delta (SC-002). It needs a real browser, document load, and rendering.
- Rendering FPS and interaction latency for the 5,000-row virtualised table in the editor. jsdom does not measure layout or paint.
