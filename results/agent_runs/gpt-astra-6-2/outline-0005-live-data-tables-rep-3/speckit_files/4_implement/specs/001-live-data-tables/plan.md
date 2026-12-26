# Implementation plan — Live Data Tables

**Feature** `001-live-data-tables` · **Checkout** detached HEAD · **Date** 2026-12-25 · **Input** [Feature specification](spec.md)

## Summary

Publish bounded, read-only results from workspace HTTP connections, public CSV/JSON links and member-authorized Google Sheets inside Outline documents. The document versions the editor’s configuration. PostgreSQL holds the authority to execute that configuration and the latest eligible rows. A signed-in read may initiate a refresh. A share or export reads a saved snapshot. This separation lets refreshes update many documents without creating document revisions or granting readers access to source credentials.

## Technical context

| Area | Design baseline |
|---|---|
| Runtime | Existing TypeScript 7 and repository-supported Node.js versions from package.json, Yarn 4.18.0. One monorepo deployable on cloud and self-hosted infrastructure. |
| Client | React 19, MobX 6, styled-components, ProseMirror and Yjs. Responsive editor and read-only node views with semantic table headers, keyboard-operable controls, horizontal overflow and relative update times. |
| Server | Koa 3 RPC, existing schema validation, cancan-style policies, Sequelize 6, PostgreSQL, ioredis and Bull 4. Reuse filtered node-fetch, fast-csv parser and Google integration conventions. |
| Verification | Collocated Vitest tests, independent DB transactions for concurrency, controlled HTTP fixtures, two Google accounts for consent, browser checks for editor/share/export parity. |
| Scale and latency | Up to 5,000 rows per result. Target median fresh-page overhead ≤50 ms and reuse ≥90%. Thirty concurrent equivalent page opens within one interval should produce at most one source read sequence. |
| Operating limits | Preview 50 rows. A read spans at most 20 pages, five redirects, 15 seconds and 10 MB incoming data. Inspection sample ≤64 KB. Limit preview and force independently to 20/minute/user. |
| Delivery boundary | One source per block. Existing document editing, publication, template, import and export flows all participate. Protect credentials on the server and personalized results across clients, caches and workers. |

## Constitution check

**Before research:** Pass. The repository constitution contains unratified template placeholders. The applicable engineering rules are the supplied AGENTS.md instructions, including authenticated routes, policy checks, canonical IDs, bounded streaming, collaborative repair and collocated tests.

**After design:** Pass. The design keeps authority in server commands, resolves document/share policy before result access, uses the existing monorepo and schedules optional jobs after commit. Content normalization uses the shared editor schema. Schema changes are additive. Each release milestone has a validation path. No constitutional exception is required.

## Project structure

| Repository path | Proposed responsibility |
|---|---|
| shared/editor/nodes/, shared/editor/plugins/, shared/editor/lib/ | Register dataTable across schemas, repair IDs, serialize and parse portable configuration and fallback rows. |
| app/editor/, app/components/, app/stores/ | Add /data menu, three-source configuration dialogue, preview/inspector and table views. Use keyed coalesced fetch for document/audience loads. Clear view state on navigation or audience changes. |
| app/scenes/Settings/, app/routes/settings.tsx, plugins/google/ | Workspace Data settings, collection availability and handover, personal Sheets OAuth settings and callback. |
| shared/types/, server/env.ts, server/models/, server/migrations/ | Typed configuration, feature-specific preference, operator switch, models, encrypted fields, indexes and lifecycle migrations. |
| server/routes/api/, server/policies/, server/commands/, server/presenters/ | Validated RPCs, grant and transfer commands, audience projections, batched result resolution, CSV download and audit events. |
| server/utils/fetch.ts, server/utils/requestFilteringAgent.ts, server/logging/ | Workspace-scoped egress enforcement, bounded HTTP read and diagnostics, structured logs and aggregated metrics. |
| server/collaboration/, server/editor/, server/queues/tasks/, server/services/cron.ts | Persisted document reconciliation, schema handling, snapshot expansion, scheduled refresh and retention cleanup. |

Design artifacts live with the specification in `specs/001-live-data-tables/`. [Research](research.md) records decisions and alternatives. The [data model](data-model.md) defines authority, lookup identity and lifecycle. The [RPC](contracts/rpc.md) and [document](contracts/document.md) contracts define the interfaces. The [quickstart](quickstart.md) covers acceptance and integration checks.

## Implementation sequence and release gates

1. **Internal connection tables, 29 January 2027 (FR-001–010, FR-017–020).** Deploy schema and compatible editor readers before enabling writers. Add an operator-controlled workspace rollout value named dataTables, distinct from admin network preferences. Require it and DATA_TABLES_ENABLED (default true) in endpoints, queue producers, workers and every source adapter. Add admin setup, member catalog, collection selection and the connection-to-runbook vertical slice. Prove that a moved document retains its validated binding, and a pasted node cannot acquire one by presenting the same UUID. Make ID repair, protected credentials, destination checks, durable caching and scheduled refresh part of the first release.
2. **Links, Sheets and inspection, 19 February (FR-005–006, FR-011–013, FR-016).** Reuse the bounded reader for CSV/JSON and add fixed-provider read-only Sheets requests. Verify ownership, scoped approval and transfer before activating new bindings. Handle rotation, offboarding and retention as server state transitions. Keep preview attempts separate from saved table fetches, including on failure. Test the editor’s path and array repair workflow.
3. **Design partners, 1 March (FR-009–010, FR-014–015).** Enable selected workspaces after verifying public domain and custom domain rendering, read-only/guest controls, CSV permission and projection, revision restore, copy, template, imports and all static export paths. Render only current projected fields. Keep sorting and filtering local to each viewer. Check mobile layout and keyboard access against ordinary tables.
4. **Freeze, 2 April.** Exercise two workers, cold Redis, simultaneous forced and scheduled reads, revoked permissions, disabled flags, failed fetches and the 30-day boundary. Compare fresh table and ordinary table pages on the same representative dataset. Batch snapshot requests and use bounded/paged row rendering on screen if needed for the latency goal. Static exports include all eligible rows.
5. **GA, 27 April, target 1.15.** Enable by cohort after validating gates. Roll back by disabling the workspace or operator switch, retaining the schema and versioned content. UI can show saved eligible rows with their age while refresh is disabled. Recheck both gates on dispatch and completion so queued work cannot restart reads or publish stale completions.

## Operational acceptance

Emit audit events transactionally for source and network-setting changes. Write structured lookup records with table ID, source kind, status, elapsed time, bytes, rows and reuse outcome. Extend server/logging/Metrics.ts with a timing/distribution method for p95 and low-cardinality counters for load failures and reuse. Measure adoption as the fraction of workspaces above 50 members with a committed table creation within 60 days of GA (target ≥25%). Track support-requiring loads (<2%), tagged tickets per 1,000 tables and stale-table tickets in the first full quarter after GA versus the preceding quarter (≥50% reduction). Correlate tickets to lookup IDs without recording source URLs or payloads. Acceptance also requires an editor to recover from both wrong-path and wrong-array failures using the inspector.

## Complexity tracking

No gate violations. The durable binding, account grants and audience-scoped snapshots track document history, revocable consent and published results on independent lifetimes.

## Local acceptance measurements

The production web bundle ran against migrated PostgreSQL and Redis. Two published documents contained the same 75 two-column inventory rows. Headless Chromium loaded each share eight times on localhost, alternating the ordinary and live versions. The first pair warmed the browser. Across the remaining seven pairs, median navigation-to-last-visible-row was 535.0 ms for the ordinary table and 553.3 ms for the warm live table, a difference of 18.3 ms (SC-002 target 50 ms). At a 375 px viewport the document width was 375 px. Focusing Stock and pressing Enter set the header’s accessible sort state to ascending.

Thirty independently bound documents with one eligible request produced one upstream sequence and thirty durable result references. Both feature switches prevented a later forced read. The shared fixture used a stored result with an unreachable source. Google OAuth, scoped grid reads, disconnect, and handover used controlled provider responses.

| Criterion | Release reporting |
| --- | --- |
| SC-001 | Count workspaces over 50 members with a live placement 60 days after GA. Target 25%. |
| SC-002 | Repeat matched warm-page timing at each rollout gate and on representative production devices. |
| SC-003 | Track support-requiring failures per load and tagged tickets per 1,000 tables during rollout. Target fewer than 2% of loads. |
| SC-004 | Compare tagged stale-table tickets in the first full quarter after GA against the preceding quarter. Target a 50% reduction. |
| SC-005 | Track warm lookup hits over total lookups by cohort, with a 90% target. The local concurrency measurement covers coalescing. |
| SC-006 | The editor regressions exercise a bad path, missing array, dated success and recovery. Repeat with unaided editors at the design-partner gate. |

Production adoption, support volume and cohort lookup rates require release traffic. The local timing measures this fixture and device only.

A separate 75-row adapter fixture ran one warm-up and 20 measured reads per source. The p95 was 5.9 ms for links, 3.9 ms for credentialed connections, and 26.1 ms for Sheets. Each fixture had zero failures. The HTTP fixtures used loopback TCP. The Sheets fixture used database-backed account checks and a simulated Google response. These measurements exclude public network latency.

All 30 subsequent signed-in snapshot lookups reused the published rows with no additional source read (30/30 in this fixture). Chromium printed the shared HTML snapshot as a 23,510-byte PDF. Its input contained 75 data rows and one header row, and omitted the source URL. Native edition PDF integration was unavailable in this community checkout.

Final verification passed 632 tests across 21 files, including the document RPC, HTTP fetch, collaboration authorization, converter, export and live-table suites. The production build, TypeScript check, and formatting and lint checks on the changed source files passed. The migration was rolled back and reapplied on the dedicated test database.
