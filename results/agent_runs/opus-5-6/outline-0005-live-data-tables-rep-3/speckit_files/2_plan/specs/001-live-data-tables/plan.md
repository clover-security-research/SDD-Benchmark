# Implementation Plan: Live Data Tables

**Branch**: `001-live-data-tables` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-data-tables/spec.md`

## Summary

Editors insert a table that fills itself from an admin-made connection, a public link or a Google Sheet, and stays current for every reader.

The document holds only a **description** of the table, and that description is never trusted. Permission is held in separate server-written grants, and one class, `DataTableAccess`, decides every use. Rows are stored in PostgreSQL per access scope and shown at once; background tasks refresh them. All requests to sources go through one client that enforces address, credential and size limits. See [research.md](./research.md) for the choices and their alternatives.

## Technical Context

**Language/Version**: TypeScript 7, Node.js 22, 24 or 26 (existing)

**Primary Dependencies**: Existing only. Koa, Sequelize, Bull, React 19, MobX, ProseMirror, Yjs, `node-fetch`, `@fast-csv/parse`, `@tanstack/react-virtual`, Zod. No new packages.

**Storage**: PostgreSQL (five new tables). Redis for queues and per-user limits.

**Testing**: Vitest with colocated `.test.ts` files; `verify-outline` skill for browser checks

**Target Platform**: Outline cloud and self-hosted Linux servers; web, mobile web and desktop clients

**Project Type**: Web application in the existing monorepo (`app/`, `server/`, `shared/`, `plugins/`)

**Performance Goals**: Document open within 50 ms of ordinary tables (SC-002); 90% of loads from stored results (SC-003); 95% of results no older than interval + 5 minutes (SC-008)

**Constraints**: 15 seconds per request, 10 MB per load, 5,000 rows, 20 pages; no secret in any output; page loads never wait on a source; no access to internal addresses except as FR-026 allows

**Scale/Scope**: 59 functional requirements, 8 user stories; 5 tables, 3 API namespaces plus one plugin, 1 editor block, 1 settings page

No items need clarification.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The rules in `AGENTS.md` are used instead.

| Gate from `AGENTS.md` | Before research | After design |
|---|---|---|
| Strict types, no `any`, Zod validation at the edge | Pass | Pass: block attributes are parsed with a schema on each use |
| Thin routes; logic in models and commands | Pass | Pass: access, fetch and transfer logic are outside routes |
| Policies checked before data access; canonical ids stored | Pass | Pass: document or share access, then `DataTableAccess` |
| Transactions, row locks, non-fatal background work | Pass | Pass: the store step locks and rechecks; tasks use `scheduleOptional` after commit |
| Limits enforced while reading untrusted bodies | Pass | Pass: counted on the decompressed stream |
| `sanitizeUrl` in `toDOM`; `RepairPlugin` for ids | Pass | Pass |
| Sessions required to change credentials | Pass | Pass: account and approval routes are session only |
| Secrets encrypted and kept out of logs | Pass | Pass: masked before storage; URL logging off |
| No new Markdown files outside Spec Kit documents | Pass | Pass |
| No new dependencies without need | Pass | Pass: none |

**Result**: No violations. Two choices add complexity and are explained under [Complexity Tracking](#complexity-tracking).

## Project Structure

### Documentation (this feature)

```text
specs/001-live-data-tables/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md
│   ├── editor-node.md
│   └── outbound-requests.md
├── checklists/requirements.md   # From /speckit-specify
└── tasks.md                     # Created by /speckit-tasks
```

### Source Code (repository root)

New files are marked `+`; the rest are changed.

```text
shared/
├── editor/
│   ├── nodes/DataTable.tsx                 + block, commands, id repair, Markdown token
│   ├── nodes/index.ts                        add to richExtensions
│   ├── components/DataTable.tsx            + rows, age, sort, filter, states
│   ├── rules/dataTables.ts                 + Markdown token rule
│   └── version.ts                            18.0.0
├── types/dataTables.ts                     + sources, statuses, intervals
├── types/{team,integrations,notifications}.ts
├── utils/dataTables.ts                     + range parsing and cover check, source key, cURL
├── constants.ts                              preference default
└── validations.ts                            limits

server/
├── migrations/                             + five tables
├── models/
│   ├── DataConnection.ts                   +
│   ├── DataTableGrant.ts                   +
│   ├── DataTable.ts                        +
│   ├── DataTableResult.ts                  +
│   ├── DataTableRequest.ts                 +
│   ├── User.ts, Integration.ts, Collection.ts, Team.ts   hooks, flag
│   └── helpers/
│       ├── DataTableAccess.ts              + the only access decision
│       ├── DataTableHelper.ts              + find, strip, restore, export rendering
│       ├── DocumentHelper.tsx                strip on public and HTML paths; restore after Markdown
│       └── ProsemirrorHelper.tsx             unique ids
├── commands/
│   ├── dataTableFetcher.ts                 + lease, fetch, recheck, store
│   ├── dataTableAuthorUpdater.ts           + approve, take over, accept request
│   ├── documentDuplicator.ts                 copy the actor's own grants
│   ├── teamPermanentDeleter.ts               delete the new tables
│   └── teamUpdater.ts                        refuse the preference on cloud
├── utils/
│   ├── dataTables/                         + DataTableClient, buildSourceUrl, addressPolicy,
│   │                                         SecretMasker, parseRows, toCsv, sources
│   ├── fetch.ts                              validateAddress, pinAddress, logUrl
│   ├── requestFilteringAgent/index.ts        validateAddress
│   └── PluginManager.ts                      Hook.DataTableSource
├── middlewares/userRateLimiter.ts          +
├── policies/{dataConnection,dataTableRequest}.ts                +
├── presenters/{dataConnection,dataTable,dataTableRequest}.ts    +
├── presenters/{document,collection}.ts       remove sources when public
├── routes/api/{dataConnections,dataTables,dataTableRequests}/   +
├── routes/api/{documents,revisions}/         supply rows to exports
├── routes/app.ts                             rows in share Markdown
├── queues/
│   ├── tasks/FetchDataTableTask.ts         +
│   ├── tasks/RefreshDataTablesTask.ts      +
│   ├── tasks/CleanupDataTableResultsTask.ts          +
│   ├── tasks/DataTableRequestNotificationsTask.ts    +
│   ├── tasks/base/CronTask.ts                minute interval
│   ├── tasks/ExportDocumentTreeTask.ts       supply rows
│   └── processors/DataTablesProcessor.ts   +
├── services/cron.ts, routes/api/cron/cron.ts   minute interval
├── logging/Metrics.ts                        distribution
└── env.ts, types.ts                          settings, events

app/
├── editor/extensions/DataTableMenu.tsx     + opens dialogs, paste approval
├── editor/menus/block.tsx                    /data items
├── components/DataTables/                  + insert dialog, preview, inspector, account prompts
├── scenes/Settings/Data.tsx                + connections, internal access, needs a new owner
├── stores/, models/                        + connections, tables, requests
└── hooks/useSettingsConfig.ts

plugins/googlesheets/                       + connect, disconnect, token refresh, source, settings page
```

**Structure Decision**: Follow the existing monorepo layout. Data tables are core, because they touch the editor, documents, shares and exports. Only the Google connection is a plugin, matching Figma and Linear; it registers its source through a new hook so that core code does not import plugin code.

## Design

### Request flow

```text
Reader opens document
  └─ dataTables.info ─ document or share access ─ find block in saved content
       └─ DataTableAccess.resolve
            ├─ denied  → status only
            ├─ frozen  → stored rows, no fetch
            └─ allowed → stored rows now; if due and signed in, queue a fetch

FetchDataTableTask (from a view, Refresh now, or the schedule)
  └─ read document again → DataTableAccess.resolve → claim lease
       → DataTableClient → mask → parse
       → transaction: lock connection or author, resolve again, check lease, store
```

### Rules that must hold in every change

1. No code reads `data_table_results` or calls `DataTableClient` without a scope from `DataTableAccess`. Previews and connection tests are the exception: they check edit or admin rights, and connection availability, themselves.
2. Queued tasks carry ids only.
3. Masking happens before storage and before any response.
4. Public, HTML and exported Markdown output removes sources inside the helper, not in the caller.
5. Any code that ends a person's access does it in the same transaction as the change.

### Delivery order

Each phase can be tested alone. All phases sit behind the workspace flag.

| Phase | Contents | Stories |
|---|---|---|
| 1. Foundations | Tables, address policy, client, masking, parsing, access, lease, block, editor version, source removal on every public and export path, off switch | None |
| 2. Connections | Settings → Data, insert dialog, reading, schedule, Refresh now, internal-access preference | 1, 7 |
| 3. Links | Link source and its dialog | 5 |
| 4. Repair | Inspector and cURL | 3 |
| 5. Sheets and offboarding | Plugin, grants, requests, hooks, Needs a new owner | 2, 8 |
| 6. Shares and exports | Rows on shares and in exports, JSON round trip | 4 |
| 7. Personalized | Reader identity and per-reader results | 6 |
| 8. Release | Metrics, performance checks, retention, removing the flag | None |

- Story 7 is in phase 2, because connections must not ship without their address limits.
- Story 8 ships with story 2, as the spec requires.
- Source removal is in phase 1. A table on a shared page must never expose its path, even before rows are shown there.
- Until phase 7, **Send reader identity** is not offered.

Target dates from the spec: partner beta 1 March 2027, feature freeze 2 April, general availability 27 April in 1.15. Phases 1 to 5 are the suggested beta scope.

### Main risks

| Risk | Handling |
|---|---|
| An older client deletes the unknown block | Major editor version bump, in the first release that contains the node |
| A new code path reads rows without checking | One access class; the access matrix test covers every route |
| A proxy resolves a name differently from the check | `pinAddress`. A proxy that allows traffic by host name will refuse it, so this must be documented for operators |
| Large tables slow exports or the page | String-built HTML, virtual rows, and the performance checks in the quickstart |
| Large results fill the database | 10 MB limit, compression, 30-day retention; watch table size during beta |
| Google approval of the Sheets scope is late | Phases 2 to 4 do not depend on it; start the application now |

### Decisions to confirm at design review

The spec lists 14 changes to the PRD. This plan adds these:

1. Internal access is limited to the connection's exact origin, not every port on its host.
2. Changing a secret or address hides older rows until the next fetch.
3. Withdrawing one table hides its rows at once; disconnecting Google keeps them for 30 days.
4. After disconnecting and reconnecting, the author confirms each table again.
5. Demotion to guest is treated like suspension for Google access.
6. A manual or personalized table with no rows loads once on first view.
7. Approving Sheets access needs a browser session, not an API key.
8. Older revisions show a placeholder instead of rows.
9. The whole load has a 5-minute limit, in addition to 15 seconds per request.

## Complexity Tracking

No gates are violated. Recorded because a reviewer is likely to ask:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Five tables instead of one | Grants, results, placements and requests have different owners and lifetimes; results are shared across documents | One table per block cannot share a result (FR-032) or keep rows after a grant ends (FR-046) |
| Change to the vendored filtering agent | It checks its allow list before its deny list, and its private option also allows loopback and metadata | Checking before the request leaves a gap when DNS changes; a second agent would duplicate security code |
