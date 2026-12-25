# Implementation Plan: Live Data Tables

**Branch**: `001-live-data-tables` (name only; no git branch was created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-live-data-tables/spec.md`

**Note**: Filled in by the `/speckit-plan` command. Phase 0 output is in [research.md](research.md). Phase 1 outputs are in [data-model.md](data-model.md), [contracts/data-tables-api.md](contracts/data-tables-api.md), and [quickstart.md](quickstart.md).

## Summary

Live Data Tables adds a `dataTable` block to the Outline editor. The block fills itself from a saved workspace connection (JSON or CSV over HTTP), a public CSV or JSON link, or a Google Sheets range read with the author's Google account. The configuration lives in the document content. The fetched rows live in a separate result store, keyed by a hash of the normalized request, so that many documents and readers share one source request per refresh interval.

Technical approach:

- **Editor**: a new ReactNode atom block (`shared/editor/nodes/DataTable.tsx`), a slash-menu entry, an insert dialog with a live preview and Inspect, and a view with client-side sort and CSV download.
- **Server**: three new models (`DataConnection`, `DataConnectionCollection`, `DataTableResult`), an encrypted connection secret, a single fetch service that wraps the existing SSRF-filtered `server/utils/fetch.ts`, and a pure parser for CSV and restricted JSON paths.
- **Freshness**: reads return stored rows immediately and never call a source. A five-minute scheduled task refreshes due results. A Redis-backed lock per cache key makes concurrent refreshes share one source request.
- **Sharing and exports**: a pure resolver replaces each data table with its stored rows before HTML, Markdown, PDF, and share rendering. No source is contacted during those paths.

## Technical Context

**Language/Version**: TypeScript in strict mode, on the Node.js and React versions already pinned by the repository.

**Primary Dependencies**: Koa and the RPC route layer (`server/routes/api/`), Sequelize (`server/models/`), Y.js and ProseMirror (`shared/editor/`), MobX (`app/stores/`), styled-components, the existing fetch wrapper (`server/utils/fetch.ts`), the existing Google plugin (`plugins/google/`), the cron runner and `BaseTask`/`CronTask` (`server/services/cron.ts`, `server/queues/tasks/base/`), `MutexLock` and `Redis.ephemeralClient` (`server/utils/MutexLock.ts`, `server/storage/redis.ts`), and the rate limiter (`server/middlewares/rateLimiter.ts`).

**Storage**: PostgreSQL. New tables `data_connections`, `data_connection_collections`, and `data_table_results`. Redis (ephemeral client) for rate limits and per-cache-key locks. No new storage service.

**Testing**: Vitest (`yarn test <file>`). Server tests that use `vi.mock` start with `// @vitest-isolate true`. External sources are mocked in the repository's mocks folder. Shared editor behaviour is covered by collocated `.test.ts` files. User-facing behaviour is checked end to end with the `verify-outline` skill, following `quickstart.md`.

**Target Platform**: Self-hosted and cloud Outline web application (Linux servers; modern desktop and mobile browsers). The editor, sort, and inspect views must be responsive (AGENTS.md).

**Project Type**: Web application in the monorepo (`app/`, `server/`, `shared/`, `plugins/`).

**Performance Goals**: Opening a document with stored results adds no more than 50 ms median load time compared with an equivalent document with ordinary tables (SC-002). Readers never wait for a source when a result is stored (SC-004). Source requests are at most one per cache key per refresh interval (SC-003).

**Constraints**: Timeout 15 seconds. Response size 10 MB, enforced while reading. Rows 5,000 per table. Pages 20 per fetch. Redirects 5 hops. Rate limit 20 preview or refresh requests per minute per user. Credentials never sent to a host other than the connection's base host. Loopback and link-local addresses always refused. Secrets never returned in any response, log, cURL, or Inspect view.

**Scale/Scope**: Design-partner beta behind a workspace flag, then general availability. Target: tables in documents across many workspaces; the success metrics are in spec SC-010 and SC-011. Out of scope (spec): writes to sources, direct database connections, charts, formulas, and joins.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The file `.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]`). It defines no principles, so no constitution gate applies. The gates below come from the repository's binding rules in `AGENTS.md`, which the design follows.

| Gate | Source | Status | How the design meets it |
|------|--------|--------|-------------------------|
| Models in `server/models/`, migrations via Sequelize CLI | AGENTS.md Database | Pass | New models and one `add-data-tables` migration. |
| Transactions for multi-table work; handle DB errors | AGENTS.md Database | Pass | Connection create and collection changes run in a transaction; result writes handle conflicts on `cacheKey`. |
| Secrets encrypted with `@Encrypted`; never exposed | AGENTS.md Security, spec FR-002 | Pass | `DataConnection.secret` uses `@Encrypted`; no presenter returns it. |
| Outbound requests via a filtered path | AGENTS.md Security, spec FR-044 | Pass | All source calls use `server/utils/fetch.ts`; loopback and link-local refused by a new agent option (research 6). |
| Enforce limits while reading untrusted bodies | AGENTS.md Security | Pass | Streamed byte counter with a 10 MB abort; row cap enforced during parse. |
| Limit sensitive endpoints with rateLimiter | AGENTS.md Security | Pass | `TwentyPerMinute` strategy on preview and refresh (research 12). |
| Redis `ephemeralClient` for request-path locks and caches | AGENTS.md Performance | Pass | Cache-key lock uses `MutexLock` on the ephemeral client. |
| Policies in `server/policies/`; cancan-style checks | AGENTS.md Authentication | Pass | New policies for connections (admin), tables (editor), and results (reader). |
| Never store or log credentials; sanitize log extras | AGENTS.md Security | Pass | Masking at write time (research 14); fetch logs exclude credentials and row values. |
| Use `RepairPlugin` for missing ids; guard other repairs with `isLocalDocChange` | AGENTS.md Real-time | Pass | Block id repaired by `RepairPlugin` (research 2). |
| Replace document content on the server via `applyToState` | AGENTS.md Real-time | Pass | The feature does not write document content from the server; results stay outside content (research 3). |
| `shares` and exports must not expose expiring or reader-private data | AGENTS.md Real-time, spec FR-033 | Pass | Resolver filters reader-specific results (research 15). |
| Markdown serializers write leading blank line separately; parse-serialize-parse tests in lists and blockquotes | AGENTS.md Real-time | Pass | `DataTable.toMarkdown` follows the rule; tests required (research 16). |
| Markdown token transforms stay linear | AGENTS.md Performance | Pass | The resolver is a single pass over the document nodes. |
| Never use `any`; avoid `as` and `!` | AGENTS.md TypeScript | Pass | Parser and presenter types are explicit; Zod-style validation for route input. |
| Document public functions with JSDoc | AGENTS.md Documentation | Pass | Required for all exported functions in new files. |
| UI strings US English, no manual translation strings | AGENTS.md General | Pass | Strings written in code; extracted automatically. |
| Do not create new Markdown files | AGENTS.md General | Pass with exception | The Spec Kit documents in `specs/` are the exception the user requested; no other Markdown files are created. |
| React: `handle` prefix, stable props, `useLocationSelector` in layout | AGENTS.md React | Pass | Applied in the editor view and Settings page. |
| Observable reads: `useComputed` for per-row checks | AGENTS.md MobX | Pass | Table list and rows use narrow computed values. |
| Client fetch deduplication via `CoalescedFetch` | AGENTS.md MobX | Pass | Refresh requests from the view use `KeyedCoalescedFetch` keyed by block. |

**Gate result**: PASS. No unjustified violation. The complexity exceptions are listed below.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-data-tables/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output (/speckit-plan)
├── data-model.md            # Phase 1 output (/speckit-plan)
├── quickstart.md            # Phase 1 output (/speckit-plan)
├── contracts/
│   └── data-tables-api.md   # Phase 1 output (/speckit-plan)
├── checklists/
│   └── requirements.md      # From /speckit-specify
└── tasks.md                 # Phase 2 output (/speckit-tasks, NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
shared/
├── editor/
│   ├── nodes/
│   │   ├── DataTable.tsx                 # New: atom block node, ReactNode view, toMarkdown placeholder
│   │   └── index.ts                      # Register the node in the block extension list
│   ├── plugins/
│   │   └── RepairPlugin.ts               # Existing: assigns the missing block id (used, not changed)
│   └── lib/markdown/                     # Existing serializer/parser rules (used, not changed)
├── types/
│   ├── dataTables.ts                     # New: shared types for source type, refresh interval, column, result view
│   └── integrations.ts                   # Add Google Sheets integration service value
└── utils/
    └── urls.ts                           # Existing: isExternalUrl is NOT an SSRF guard (not used for that)

server/
├── models/
│   ├── DataConnection.ts                 # New (secret with @Encrypted; soft delete)
│   ├── DataConnectionCollection.ts       # New join model
│   ├── DataTableResult.ts                # New result store
│   └── Team.ts                           # Add TeamFlag value for the beta gate
├── migrations/
│   └── <timestamp>-add-data-tables.js    # New: three tables and indexes (Sequelize CLI)
├── policies/
│   ├── dataConnection.ts                 # New: admin read/edit; member list
│   ├── dataTable.ts                      # New: editor insert/refresh/inspect; reader result
│   └── index.ts                          # Register policies
├── routes/api/
│   ├── dataConnections/                  # New routes (thin): list, info, create, update, delete, test
│   └── dataTables/                       # New routes (thin): preview, result, refresh, inspect, curl, download, takeOwnership, reassignOwner
├── commands/
│   ├── dataConnectionCreator.ts          # New command: validation, secret handling, audit event
│   ├── dataConnectionUpdater.ts          # New command
│   ├── dataConnectionDeleter.ts          # New command
│   ├── dataTableRefresher.ts             # New command: cache-key lock, fetch, store outcome
│   └── shareLoader.ts                    # Extend: attach the result view map to shares.info
├── services/
│   ├── dataTables/
│   │   ├── fetchSource.ts                # New: request build, redirects, pagination, size and time limits
│   │   ├── resolveRequest.ts             # New: normalize request and build cache key
│   │   ├── maskInspect.ts                # New: credential masking for inspect and cURL output
│   │   └── resolveStoredResults.ts       # New: pure resolver for shares and exports
├── utils/
│   ├── csv.ts                            # New: RFC 4180 parser with row cap
│   ├── jsonPath.ts                       # New: restricted JSONPath (dotted keys, indexes)
│   ├── fetch.ts                          # Existing: used; redirect handling set per request
│   ├── RateLimiter.ts                    # Add TwentyPerMinute strategy
│   └── requestFilteringAgent/            # Extend: allow private ranges but never loopback or link-local
├── queues/tasks/
│   ├── DataTableScheduleTask.ts          # New: fan-out every five minutes
│   ├── DataTableRefreshTask.ts           # New: one refresh per cache key
│   ├── DataTableResultCleanupTask.ts     # New: daily retention cleanup
│   └── base/CronTask.ts                  # Add TaskInterval.FiveMinutes
├── services/cron.ts                      # Schedule the five-minute interval
├── editor/index.ts                       # Include the dataTable node in the server schema
├── env.ts                                # DATA_TABLES_ENABLED
├── types.ts                              # Add dataConnections.* and team.dataTablesReachInternal event names
└── presenters/
    ├── dataConnection.ts                 # New: summary and admin info (no secret)
    └── dataTableResult.ts                # New: result view (state, age, rows, notice)

app/
├── editor/
│   ├── menus/block.tsx                   # Add "Data table" slash-menu entry
│   ├── components/DataTable/             # New: node view, insert dialog, source picker, column editor, inspect panel
│   └── index.tsx                         # Existing: node view registration (used)
├── scenes/Settings/
│   ├── Data.tsx                          # New: connection list and admin form, Reach internal services toggle
│   └── Integrations.tsx                  # Add Google Sheets integration card
├── hooks/useSettingsConfig.ts            # Add Data entry (admin and member visibility)
├── models/
│   ├── DataConnection.ts                 # New MobX model
│   └── DataTableResult.ts                # New MobX model for the view state
└── stores/
    ├── DataConnectionsStore.ts           # New: list and CRUD
    └── DataTablesStore.ts                # New: result view and refresh (CoalescedFetch / KeyedCoalescedFetch)

plugins/google/
└── server/                               # Add incremental spreadsheets.readonly OAuth flow and token storage

server/test/ and mocks/                   # Source mocks and fixtures for JSON, CSV, Link pagination, Sheets
```

**Structure Decision**: Follow the existing monorepo layout. Data-table logic sits in `server/services/dataTables/` and `server/utils/`, with commands for mutations and thin routes. The editor block lives in `shared/editor/nodes/` with its React view in `app/editor/components/DataTable/`. Google-specific code extends `plugins/google/`, not the core server. No new top-level directories, and no new test directories (AGENTS.md).

## Design Notes

### Request flow

1. Reader opens a document. The client calls `dataTables.result` for each block. The server returns the stored view immediately and enqueues one refresh if the result is past its interval (research 4).
2. A refresh (scheduled or on demand) calls `dataTableRefresher`. It takes the cache-key lock, builds the request from the block's normalized spec, applies connection and author checks (research 17), fetches through `fetchSource`, parses with `csv`/`jsonPath`, stores the outcome, and releases the lock.
3. Failures keep the last good `rows` and set `status: "error"` with `errorMessage` and `lastAttemptAt` (FR-023).

### Security decisions

- The redirect loop in `fetchSource` runs with `redirect: "manual"`. Each hop is checked for host and scheme; credentials are attached only when the host equals the connection's base host (FR-011).
- The filtering agent option separates "private allowed" (from **Reach internal services**) from "loopback and link-local always refused" (FR-044). Trusted IdP options are not reused (research 6).
- Masking happens when the inspect record is written (research 14). The cURL output is built from the masked record.

### Shares and exports

The resolver is called from `shareLoader` (for `shares.info`) and from the export and render paths in `DocumentHelper`. Its output is a copy of the document JSON with each `dataTable` node replaced by a static `table` node or a paragraph. The stored document is never changed.

### Google Sheets

Incremental OAuth with `spreadsheets.readonly`, separate from sign-in (research 9). A Sheets result is keyed by author (FR-025). Offboarding is evaluated on each refresh, so a suspended author's table stops reading within one cycle (research 17, SC-009).

## Risks and open items

| Risk | Impact | Mitigation |
|------|--------|-----------|
| `allowPrivateIPAddress: true` may already permit loopback. | Could allow reads of local services. | First task verifies current behaviour and adds the new agent option before any source call (research verification item 1). |
| `spreadsheets.readonly` may need Google's sensitive-scope verification. | Sheets cannot ship to general availability until approval. | Start the verification early; keep the Sheets source behind a separate flag if approval is late. |
| `IntegrationAuthentication` may not support per-user rows. | Sheets token storage design changes. | Confirm before writing the migration (research verification item 2). |
| Five-minute fan-out adds load on large installations. | Background queue pressure. | Batch selection, per-team cap, and cache-key dedupe. |
| Rows up to 5,000 with wide columns in the document view. | Slow first paint. | Virtualised rows and a 50-row preview; measured against SC-002. |
| Markdown round trip is lossy by design. | Users may expect Markdown import to restore tables. | Document the behaviour in the insert dialog help text; JSON keeps configuration (FR-035). |

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

The constitution defines no principles, so there are no constitution violations. The table lists design choices that add surface area, with the reason each one is needed.

| Addition | Why Needed | Simpler Alternative Rejected Because |
|----------|------------|-------------------------------------|
| Separate `data_table_results` store | Shares one source request across documents and readers; keeps volatile rows out of collaborative state. | Rows inside block attributes would force server-side document writes through `applyToState` and create a revision for every refresh. |
| Five-minute cron interval | Refresh intervals start at five minutes (FR-016) and background refresh runs every five minutes (FR-022). | Existing day and hour intervals cannot meet the spec. |
| Restricted JSONPath and CSV parser in-house | Avoids a new dependency; enforces the 5,000-row cap during parse. | A general JSONPath or CSV library adds supply-chain surface and does not enforce the cap during parse. |
| Incremental Google OAuth flow | Sheets access is opt-in per member and separate from sign-in. | Adding Sheets to sign-in would request sensitive access from every user. |
