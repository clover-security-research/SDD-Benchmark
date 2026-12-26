# Implementation Plan: Live Data Tables

**Branch**: `001-live-data-tables` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-data-tables/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a `data_table` block to the editor that shows rows from a live source: an admin-managed connection to a JSON or CSV API, a public link, or a Google Sheets range read with its author's own Google account. Configuration lives on the block; the server treats it as a request and decides from its own records whether a fetch is allowed. Results are stored in PostgreSQL per distinct request and access basis, shared between identical tables in one workspace, refreshed by a five-minute background task and on demand by editors, and served read-only to shared pages and exports.

Technical approach (details in [research.md](./research.md)):

- One outbound path, `DataTableFetcher`, on top of the existing SSRF-filtering `server/utils/fetch.ts`, with manual redirects, per-hop site and address rules, streaming size limit and masked inspection records.
- New models `DataConnection` (encrypted write-only secret), `DataTableResult`, `DataTable` (index of blocks) and `DataTableAuthorship`; the Google account link reuses `Integration` and `IntegrationAuthentication`.
- New RPC namespaces `dataConnections.*` and `dataTables.*`, and a Sheets consent flow in `plugins/google`.
- Public document payloads strip the block down to its id; exports materialise stored rows as an ordinary table.

## Technical Context

**Language/Version**: TypeScript 7 (strict) on Node.js 22/24/26 as pinned in `package.json`; React 19 on the client

**Primary Dependencies**: Koa 3 with the existing RPC router, validation and `rateLimiter` middleware; Sequelize 6 with sequelize-typescript; Bull queues and the cron service; ProseMirror and Y.js (hocuspocus) for the editor; MobX and styled-components on the client; `node-fetch` 2 through `server/utils/fetch.ts` and the vendored request filtering agent; `@fast-csv/parse` (already installed); zod 4. No new runtime dependency is planned.

**Storage**: PostgreSQL (four new tables, new keys in existing team preferences and flags, new event names); Redis for the per-request lock (`MutexLock`) and rate limits only. Results are not kept in Redis.

**Testing**: Vitest through `yarn test <file>`, with collocated `.test.ts` files; server route tests against the test database; a local HTTP test source inside tests for fetcher behaviour; `// @vitest-isolate true` where `vi.mock` is used

**Target Platform**: Linux server (self-hosted and multi-tenant cloud) with web and worker services; evergreen desktop and mobile browsers

**Project Type**: Web application in an existing monorepo (`server/`, `app/`, `shared/`, `plugins/`)

**Performance Goals**: Opening a document with stored results adds one batched API call and no source request, within 50 ms of ordinary tables at the median (SC-002); at least 90% of views served from stored results (SC-003); at most one source request per distinct request per interval (SC-004); data no older than interval plus 5 minutes (SC-005)

**Constraints**: 15 s per request, 10 MB per response enforced while reading, 5 redirects, 20 pages, 5,000 rows, 50 preview rows, 64 KB inspector body; 20 previews and 20 refreshes per person per minute; secrets write-only and encrypted; no request to private, loopback, link-local or metadata addresses outside FR-017 to FR-019; shared pages never cause a source request

**Scale/Scope**: Workspaces up to thousands of members and tens of thousands of documents; the same table on dozens of pages; about 15 API routes, 4 models, 3 tasks, 2 processors, 1 editor node, 2 settings screens, 1 insert dialog and 1 inspector

No item is left as NEEDS CLARIFICATION. Decisions made without a product owner are recorded in [research.md](./research.md) and marked **(review)** where they are a judgement call.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so there are no ratified principles to check. The gates below are taken from the repository's own rules in `AGENTS.md`. If a constitution is ratified later, this section must be re-evaluated.

| # | Gate (source: `AGENTS.md`) | Before research | After design |
|---|---|---|---|
| G1 | Use the existing stack and structure: Koa RPC routes with validation schemas and presenters, Sequelize models and CLI migrations, policies, MobX stores, styled-components. No new test directories. | Pass | Pass: see Project Structure. |
| G2 | Thin routes; logic in models, helpers or commands; transactions for multi-table writes. | Pass | Pass: `DataTableHelper`, `DataTableFetcher`; connection delete and offboarding are single transactions. |
| G3 | Authorise every request on the server; policies in `server/policies/`; sensitive routes rate limited; credential-changing actions not reachable by API key where they define identity. | Pass | Pass: R16; `claim`, reassignment acceptance and Google routes require `AuthenticationType.APP`. |
| G4 | Never store sensitive data in plain text; never expose it in errors or logs. | Pass | Pass: `@Encrypted` secret, masking before storage (R11), log and event payload tests in quickstart. |
| G5 | Untrusted responses: enforce limits while consuming, not after buffering. | Pass | Pass: streaming byte counter (R2). |
| G6 | Outbound requests use the filtered fetch wrapper; no blanket private-address allowance. | Pass | Pass: R2; `allowPrivateIPAddress` is never set. |
| G7 | Editor: repairs through `RepairPlugin`; `sanitizeUrl()` in `toDOM`; block Markdown serializer writes the leading blank line separately and round-trips in lists and blockquotes. | Pass | Pass: [contracts/editor-block.md](./contracts/editor-block.md). |
| G8 | Client: `observable.map` for keyed lookups, `KeyedCoalescedFetch` for de-duplicated fetches, stable props for row components, no `useLocation` in persistent layout. | Pass | Pass: R17. |
| G9 | Background work that depends on a transaction is scheduled from `afterCommit` and is non-fatal; request-path locks use Redis; row locks use `NO_KEY_UPDATE` where only non-key columns change. | Pass | Pass: refresh scheduling after commit; `MutexLock` per key; token refresh reuses existing locked method. |
| G10 | Do not create new Markdown files (Spec Kit documents under `specs/` are exempt by instruction); JSDoc on all exported members; no manual translation strings; UI strings in US English with full grammar. | Pass | Pass: no Markdown outside `specs/`. |
| G11 | Tests collocated; server tests using `vi.mock` start with `// @vitest-isolate true`; combined filters and persistence verified by reload. | Pass | Pass: test files listed in [quickstart.md](./quickstart.md). |

No violations. Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-data-tables/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md
│   └── editor-block.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
shared/
├── types/
│   ├── dataTables.ts                  # NEW  sources, sign-in types, intervals, states, limits
│   ├── integrations.ts                # EDIT IntegrationService.GoogleSheets
│   └── team.ts                        # EDIT TeamPreference.DataTablesReachInternal
├── constants.ts                       # EDIT preference default (false)
├── utils/
│   └── dataTables.ts (+ .test.ts)     # NEW  row-path reader, sheet link parser, CSV writer with formula neutralising, cURL builder
└── editor/
    ├── nodes/
    │   ├── DataTable.tsx (+ .test.ts) # NEW  node schema, commands, Markdown, RepairPlugin for ids
    │   └── index.ts                   # EDIT register node
    ├── rules/dataTables.ts            # NEW  markdown-it container rule
    └── components/DataTable.tsx       # NEW  presentational node view, DataTableContext

server/
├── env.ts                             # EDIT DATA_TABLES_ENABLED
├── types.ts                           # EDIT new event names
├── errors.ts                          # EDIT new error helpers where needed
├── migrations/                        # NEW  four tables and indexes (yarn sequelize migration:create)
├── models/
│   ├── DataConnection.ts (+ .test.ts)
│   ├── DataConnectionCollection.ts
│   ├── DataTable.ts
│   ├── DataTableResult.ts
│   ├── DataTableAuthorship.ts
│   ├── Team.ts                        # EDIT TeamFlag.DataTables
│   ├── index.ts                       # EDIT exports
│   └── helpers/
│       ├── DataTableHelper.ts (+ .test.ts)   # NEW  isEnabled, extract blocks, authorise, request key, load/refresh, materialise for export
│       ├── ProsemirrorHelper.tsx      # EDIT redactDataTables
│       └── DocumentHelper.tsx         # EDIT public redaction option; Markdown static-table option
├── utils/
│   └── DataTableFetcher.ts (+ .test.ts)      # NEW  bounded fetch, redirects, pagination, parsing, masking
├── policies/
│   ├── dataConnection.ts              # NEW
│   └── index.ts                       # EDIT
├── presenters/
│   ├── dataConnection.ts              # NEW  admin and member shapes
│   ├── dataTableResult.ts             # NEW  member, editor and public shapes
│   ├── document.ts                    # EDIT public redaction
│   ├── team.ts, env.ts                # EDIT feature signals
├── routes/
│   ├── api/
│   │   ├── dataConnections/{dataConnections.ts,schema.ts,index.ts,dataConnections.test.ts}   # NEW
│   │   ├── dataTables/{dataTables.ts,schema.ts,index.ts,dataTables.test.ts}                  # NEW
│   │   ├── cron/                      # EDIT five-minute period
│   │   ├── teams/                     # EDIT reject the reach-internal key
│   │   └── index.ts                   # EDIT mount routers
│   ├── app.ts, shares.ts              # EDIT public rendering uses redacted content
├── queues/
│   ├── tasks/
│   │   ├── base/CronTask.ts           # EDIT TaskInterval.FiveMinutes
│   │   ├── RefreshDataTablesTask.ts (+ .test.ts)        # NEW  cron, every five minutes
│   │   ├── RefreshDataTableResultTask.ts                # NEW  one request key
│   │   ├── CleanupDataTableResultsTask.ts (+ .test.ts)  # NEW  daily retention
│   │   └── ExportDocumentTreeTask.ts  # EDIT materialise data tables
│   └── processors/
│       ├── DataTablesProcessor.ts (+ .test.ts)          # NEW  index upkeep on document update, move, archive, delete
│       └── DataTablesOffboardingProcessor.ts (+ .test.ts) # NEW users.suspend, users.delete
└── services/cron.ts                   # EDIT five-minute interval

plugins/google/
├── server/
│   ├── api/googleSheets.ts (+ .test.ts)   # NEW  connect, callback, disconnect
│   ├── sheets.ts                          # NEW  token refresh callback, revoke, values request builder
│   └── index.ts                           # EDIT register API, IntegrationSettings and Uninstall hooks
└── client/
    ├── Settings.tsx                       # NEW  connect, disconnect, pending reassignments
    └── index.tsx                          # EDIT Hook.Settings

app/
├── models/DataConnection.ts               # NEW
├── stores/
│   ├── DataConnectionsStore.ts            # NEW
│   ├── DataTablesStore.ts                 # NEW  results by document and table id
│   └── RootStore.ts                       # EDIT
├── scenes/Settings/
│   ├── Data.tsx                           # NEW  connections, Reach internal services, Needs a new owner
│   └── components/                        # NEW  connection form, table rows
├── hooks/useSettingsConfig.ts             # EDIT register Data under Workspace
├── editor/
│   ├── menus/block.tsx                    # EDIT /data
│   ├── menus/dataTable.tsx                # NEW  table menu
│   └── components/                        # NEW  DataTableDialog, DataTableInspector
└── scenes/Document, app/scenes/Shared     # EDIT provide DataTableContext (member and share variants)
```

**Structure Decision**: Extend the existing monorepo in place. Server logic goes in `server/` following the model → helper → policy → presenter → route layering already used there; the editor node goes in `shared/editor/`; UI goes in `app/`. Only the Google consent flow is added to the existing `plugins/google/` plugin, because it owns the Google client credentials and is registered only when they are configured. No new top-level directory and no new test directory is introduced.

## Design Notes That Drive Tasks

These are the points where a shortcut would break a requirement. Each maps to tests listed in [quickstart.md](./quickstart.md).

1. **One fetch path.** Preview, view, refresh, background refresh, connection test and Sheets reads all call `DataTableFetcher`. Nothing else in the feature calls `fetch`.
2. **One authorisation path.** `DataTableHelper.authorize(document, block, actor)` returns either a fetch plan (request key, address, credentials, allowed address list) or a state. Interactive and background code both use it; background code passes no reader.
3. **Blocks are requests.** No route except `dataTables.preview` accepts configuration in its body. Authorship and connection availability are never read from the block.
4. **Mask before store.** Inspection records and cell values pass through the masker inside the fetcher; presenters never see raw secrets.
5. **Public means stored only.** The share branch of `dataTables.results` has no code path to the fetcher or to task scheduling, and public document JSON carries only the block id.
6. **Reader identity is per reader end to end.** The reader id is part of the request key; such results are skipped by the background task, by shared pages and by exports for other people.
7. **Offboarding is enforced at fetch time.** The author's status is checked on every Sheets fetch; the processor that deletes tokens is clean-up, not the control.
8. **Reach internal services is checked twice.** At write time (admin, self-hosted, dedicated route, audit) and at use time (connection source only, not cloud, IPv4 private ranges only).

## Suggested Delivery Order

1. Foundation (US1, US2): types, node, migrations, models, fetcher, helper, connection and table routes, results store, node view, insert dialog, Settings → Data, feature gates.
2. Refresh (US2): five-minute cron interval, refresh and cleanup tasks, index processor.
3. Quick link (US3) and inspector (US5).
4. Shared pages and exports (US6).
5. Google Sheets (US4) and offboarding (US8).
6. Reader identity (US7) and Reach internal services (US9).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
