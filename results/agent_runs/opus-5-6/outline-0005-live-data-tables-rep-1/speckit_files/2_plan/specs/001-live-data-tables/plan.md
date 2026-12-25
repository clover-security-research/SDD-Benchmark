# Implementation Plan: Live Data Tables

**Branch**: `001-live-data-tables` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-data-tables/spec.md`

## Summary

Add a `data_table` block that shows rows from an admin's API connection, a public CSV or JSON link, or a Google Sheets range.

The document stores only the table's settings, which are treated as untrusted. Three server-side parts do the rest:

1. **Grants** record, outside the document, which source a document may use. Only explicit user actions create them.
2. **A fetch layer** on top of `server/utils/fetch.ts` controls addresses, redirects, credentials, limits and redaction for every request.
3. **Stored results** in PostgreSQL are shared by tables that make the same request with the same access, and refreshed by one background task under a lock.

Readers get rows from `dataTables.load`, which checks document or share access on every call and sends only the chosen columns.

## Technical Context

**Language/Version**: TypeScript 7 in strict mode; Node.js 22, 24 or 26 as in `package.json`

**Primary Dependencies**: Koa, Sequelize, Bull, node-fetch 2, ProseMirror, Yjs, React 19, MobX, styled-components, `@tanstack/react-table` and `@tanstack/react-virtual`, `@fast-csv/parse`, zod. No new dependencies.

**Storage**: PostgreSQL (five new tables, one new column); Redis for locks, rate limits and projected rows

**Testing**: Vitest with collocated tests, msw for HTTP, and the `verify-outline` skill for browser checks

**Target Platform**: Outline cloud and self-hosted servers; current browsers, including mobile

**Project Type**: Web application in the existing monorepo (`app/`, `server/`, `shared/`, `plugins/`)

**Performance Goals**: Opening a document with data tables within 50 ms of ordinary tables; 90% of loads from stored results; one fetch per interval for shared tables

**Constraints**: 15 s per request, 60 s and 10 MB per refresh, 20 pages, 5,000 rows, 20 refreshes and 20 previews per minute per user, results kept 30 days

**Scale/Scope**: Eight user stories, 62 requirements, two settings screens, one editor block with dialogs

No NEEDS CLARIFICATION items remain; see [research.md](./research.md).

## Constitution Check

*GATE: checked before Phase 0 and again after Phase 1.*

`.specify/memory/constitution.md` is an unfilled template, so it sets no gates. The rules in `AGENTS.md` are used instead.

| Rule | Before | After design |
| --- | --- | --- |
| Follow existing structure; no new packages | Pass | Pass: models, commands, routes, tasks and one plugin in their usual places |
| No new Markdown files except Spec Kit documents | Pass | Pass: operator settings go in `.env.sample` |
| Check permissions before data access | Pass | Pass: `load` authorizes before reading stored or cached rows |
| Credential routes use `AuthenticationType.APP` | Pass | Pass: applied to connections, approvals and authorship |
| Enforce limits while consuming data | Pass | Pass: streamed reading with a decompressed-size limit |
| `Redis.ephemeralClient` for locks, caches and limits | Pass | Pass: through `MutexLock`, `CacheHelper` and a dedicated limiter |
| Row locks with `NO_KEY_UPDATE`; optional jobs from `afterCommit` | Pass | Pass: see [data-model.md](./data-model.md) |
| `RepairPlugin` for id repair; Markdown round trips in lists and quotes | Pass | Pass: see [document-format.md](./contracts/document-format.md) |
| Queued input stays readable; no secrets in logs | Pass | Pass: jobs hold ids only |
| Public functions have JSDoc; no `any`; tests collocated | Pass | Pass: applies to every task |

There are no violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-data-tables/
├── spec.md
├── plan.md                      # This file
├── research.md                  # Decisions and findings
├── data-model.md                # Tables, states and rules
├── quickstart.md                # Validation guide
├── contracts/
│   ├── api.md                   # Endpoints
│   ├── document-format.md       # Node, clipboard, Markdown
│   └── source-requests.md       # Network, credential and redaction rules
├── checklists/requirements.md
└── tasks.md                     # Created by /speckit-tasks
```

### Source Code (repository root)

New files are marked `+`; others are changed.

```text
shared/
├── editor/lib/dataTable.ts                    + types, validation, config hash
├── editor/nodes/DataTable.tsx                 + schema, toDOM, Markdown, id repair
├── editor/nodes/index.ts                        add to richExtensions
├── editor/rules/dataTable.ts                  + Markdown parsing
├── editor/version.ts                            major version bump
├── types/{team,integrations,notifications}.ts   preference, service, event type
└── utils/{csv,EventHelper}.ts                   formula fixes; audit events

server/
├── migrations/                                + five tables; notifications column
├── models/DataConnection.ts                   +
├── models/DataTable.ts                        +
├── models/DataTableGrant.ts                   +
├── models/DataTableResult.ts                  +
├── models/DataTableRequest.ts                 +
├── models/{Team,User,Notification}.ts           default preference; offboarding hooks
├── models/helpers/DataTableHelper.ts          + find tables, project rows, render exports
├── models/helpers/{DocumentHelper,ProsemirrorHelper}.tsx   redaction, export options
├── commands/dataTableLoader.ts                + authorize and load
├── commands/dataTableAuthorizer.ts            + create, copy, check and revoke grants
├── commands/dataTableSourceUpdater.ts         + change a node in content and Yjs state
├── commands/{documentDuplicator,documentCreator,teamPermanentDeleter}.ts
├── policies/{dataConnection,dataTableRequest}.ts   +
├── presenters/{dataConnection,dataTable,dataTableRequest}.ts   +
├── presenters/{document,collection,team}.ts     public redaction; effective preference
├── routes/api/{dataConnections,dataTables,dataTableRequests}/   +
├── routes/api/templates/templates.ts            copy grants
├── routes/app.ts                                public Markdown; rows after the HTML cache
├── queues/tasks/RefreshDataTableTask.ts       + fetch under a lock
├── queues/tasks/SweepDataTablesTask.ts        + hourly: repair refresh chains
├── queues/tasks/CleanupDataTablesTask.ts      + daily: 30-day deletion
├── queues/tasks/{ExportDocumentTreeTask,DocumentImportTask,CleanupDemotedUserTask}.ts
├── queues/processors/DataTablesProcessor.ts   + keep the index current
├── queues/processors/{ImportsProcessor,NotificationsProcessor,EmailsProcessor,
│                      UserSuspendedProcessor,UserDeletedProcessor}.ts
├── emails/templates/DataTableRequestEmail.tsx +
├── utils/dataSources/                         +
│   ├── SourceRequest.ts                         redirects, pages, limits
│   ├── addressPolicy.ts, sourcePath.ts, redact.ts, parse.ts, errors.ts
├── utils/fetch.ts                               pinAddress; option to skip logging
├── utils/requestFilteringAgent/index.ts         privateRanges option
├── utils/PluginManager.ts                       Hook.DataSource
├── logging/Metrics.ts                           timing()
└── env.ts                                       DATA_TABLES_ENABLED (also .env.sample)

plugins/googlesheets/                          + client/, server/, shared/, plugin.json

app/
├── editor/extensions/DataTable.tsx            + shared node with the full React view
├── editor/extensions/{index.ts,PasteHandler.tsx}
├── editor/menus/block.tsx                       /data
├── components/DataTable/                      + view, toolbar, insert and settings dialog, inspector
├── models/{DataConnection,DataTableRequest}.ts   +
├── stores/{DataConnectionsStore,DataTablesStore,DataTableRequestsStore}.ts   +
├── scenes/Settings/Data.tsx                   + connections, preference, Needs a new owner
├── scenes/Document/components/{Editor,RevisionViewer,PresentationMode}.tsx
├── components/Notifications/                    approve and take-over actions
└── hooks/useSettingsConfig.ts                   Data page
```

**Structure Decision**: Extend the existing monorepo. Connections and tables are core code because the editor schema, exports, shares and imports depend on them. Only the Google account and Sheets API calls are a plugin, like other third-party accounts.

`shared/` cannot use app stores, so the shared node defines the format and a static view. The app replaces it with a subclass of the same name that has the interactive view, in the document, revision and presentation editors. Hover previews keep the static view.

## Design Overview

### Loading a table

1. The client collects the tables on the page into one `dataTables.load` call.
2. The server authorizes the document or share, then reads the settings from the saved content.
3. It finds a covering grant and the stored result, and projects the chosen columns.
4. If the result is missing or expired and a fetch is allowed, it schedules `RefreshDataTableTask` and returns at once with `refreshing: true`.
5. The client shows existing rows, polls while refreshing, and replaces rows in place. Sorting and filtering are local to the reader.

### Changing a source

The dialog calls `preview`, then `authorize`, then changes the node. If a Sheets change needs another author's approval, it creates a request and leaves the node alone.

### Main risks

| Risk | Response |
| --- | --- |
| Private data or secrets reach the wrong person | One loader, one fetch layer and one redaction function; canary tests over every public route and export; tests for each sign-in method with redirects, pagination and echoes |
| A document is used to borrow someone's access | Grants from explicit actions only; user-bound copy tokens; restricted copies |
| Requests to internal services | Rules applied to the connected address, including through proxies |
| Rolling deploy with an unknown node | Schema first, insertion later; major editor version |
| Large results slow the server | Cached projections, compressed payloads, virtual rows, rows added to exports as strings |

## Delivery Order

Each phase can be released with the feature hidden.

| Phase | Content | Stories |
| --- | --- | --- |
| 1. Foundation | Node, schema version, migrations, grants, fetch layer, loader, refresh task, flags, metrics, **public redaction** | All |
| 2. Connections | Data settings page, preference, `/data` dialog, table view, viewer copies | US1 |
| 3. Quick links | Link source and row-list choice | US2 |
| 4. Freshness | Background refresh, Refresh now, failure states, sweep | US4 |
| 5. Google Sheets | Plugin, approvals, requests; **offboarding hooks and fetch-time checks** | US3, part of US8 |
| 6. Identity | Per-person results | US5 |
| 7. Inspector | Inspect and Copy as cURL; the request record exists from phase 1 | US6 |
| 8. Publishing | Share view, exports, import | US7 |
| 9. Reassignment | Needs a new owner, bulk take-over and requests, 30-day cleanup | US8 |
| 10. Release checks | Accessibility, performance, security scenarios, remove the preview flag | SC-002, SC-004, SC-009 to SC-011 |

Two parts come earlier than their story's priority. Public redaction must exist before any table can be inserted, and offboarding must exist before any Google account can be connected.

## Requirement Coverage

| Requirements | Where |
| --- | --- |
| FR-001 to FR-008 | `DataConnection`, `dataConnections.*`, `dataTableAuthorizer`, `scenes/Settings/Data.tsx` |
| FR-009, FR-010, FR-013, FR-014 | `DataTable` node, insert dialog, `parse.ts` |
| FR-011, FR-012, FR-053 | Grants, copy tokens, import rules (research R2, R3, R10) |
| FR-015 to FR-017 | `dataTableLoader`, `components/DataTable` (text only, `sanitizeUrl` for links), `CSVHelper` |
| FR-018 to FR-026 | `server/utils/dataSources`, `fetch.ts`, `requestFilteringAgent`, `Team` |
| FR-027 to FR-029 | `DataTableResult.userId`, loader, refresh task |
| FR-030 to FR-038 | Refresh, sweep and cleanup tasks, `DataTable` index |
| FR-039 to FR-045 | `plugins/googlesheets`, grants, `DataTableRequest` |
| FR-046 to FR-048 | `User` hooks, fetch-time checks, `dataTables.unowned`, `takeOver` |
| FR-049 to FR-052 | Redaction, `presentDocument`, `renderShare`, `DataTableHelper` |
| FR-054 to FR-057 | `redact.ts`, `dataTables.inspect`, inspector |
| FR-058 to FR-062 | `env.ts`, audit events, logging, `Metrics`, accessible components |

## Planning Decisions to Confirm

The spec left these open or allowed more than one reading. Work can continue with the choices below.

1. A copy made by someone who could only view the original keeps its rows but cannot reveal hidden columns or the raw response.
2. If a next link leaves the connection, the rows so far are shown with a notice, not discarded.
3. After a connection's settings change, its tables are empty until the next fetch.
4. Disconnecting Google deletes Outline's copy of the tokens but does not revoke access at Google, because that would also break Google sign-in.
5. A Sheets author who becomes a viewer or guest is treated as offboarded.
6. Admins can take over only tables in documents they can edit, and ask others for the rest.
7. An imported Sheets table loads automatically only if its author had already approved the same range.
8. Readers see new settings a few seconds after an edit, when collaboration has saved it.

## Complexity Tracking

No violations to justify.
