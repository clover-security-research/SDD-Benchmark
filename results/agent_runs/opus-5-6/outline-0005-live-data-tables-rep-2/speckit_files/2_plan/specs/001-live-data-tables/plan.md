# Implementation Plan: Live Data Tables

**Branch**: `001-live-data-tables` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-data-tables/spec.md`

## Summary

Add a `data_table` editor block whose rows come from an admin-created connection, a public CSV or JSON link, or a Google Sheets range. The document holds only settings. The server treats them as untrusted, decides separately whether the document may use the source, fetches in the worker, and stores the last good result in Postgres.

The design rests on four parts:

1. **One resolver** (`dataTableResolver`) that every path uses to authorize a table before showing or fetching anything.
2. **Approvals outside the document**, so editing, copying or importing content never grants access.
3. **One request client** (`DataSourceClient`) that applies address rules, credential scoping, limits and redaction to every request.
4. **One public form** of the block, applied at every place document content leaves for people who are not signed in.

Reasons and rejected options are in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript 7 (strict), Node.js 22, 24 or 26

**Primary Dependencies**: Koa 3, Sequelize 6 with sequelize-typescript, Bull 4, Zod 4, node-fetch 2.7 with the vendored request filtering agent, React 19, MobX 6, ProseMirror, Y.js, `@tanstack/react-table`, `@tanstack/react-virtual`, `@fast-csv/parse`. No new packages.

**Storage**: PostgreSQL, five new tables; Redis for the queue and rate limits

**Testing**: Vitest with collocated `.test.ts` files; the `verify-outline` skill for browser checks

**Target Platform**: Linux server, cloud and self-hosted; current desktop and mobile browsers

**Project Type**: Web application in the existing monorepo

**Performance Goals**: Median page load within 50 ms of ordinary tables; 90% of loads served from stored results; 95% of recently viewed tables no older than their interval plus 5 minutes

**Constraints**: 15 seconds per request; 60 seconds, 10 MB, 20 pages and 5,000 rows per load; no secrets in any output or log; no private addresses on cloud

**Scale/Scope**: 8 user stories, 72 functional requirements; about 20 endpoints, 5 models, 1 editor block, 1 plugin, 1 settings page, 1 new queue

No open clarifications remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The binding rules in the repository's `AGENTS.md` are used instead.

| Gate (from `AGENTS.md`) | Before research | After design |
|---|---|---|
| Strict types; no `any`; named exports; JSDoc | Pass | Pass |
| Thin routes; logic in models or commands; Zod validation; presenters | Pass | Pass. Commands `dataTableResolver`, `dataTableLoader` |
| Policies checked before data access | Pass | Pass. New policy file and the shared resolver |
| Credential routes use `AuthenticationType.APP` | Pass | Pass. Connection changes, approvals, Google connect |
| Limits enforced while consuming untrusted responses | Pass | Pass. Counted per chunk, after decompression |
| `RepairPlugin` for document repairs | Pass | Pass. Block IDs |
| Block Markdown correct inside lists and quotes | Pass | Pass. Round-trip tests required |
| `NO_KEY_UPDATE` locks; optional jobs after commit | Pass | Pass |
| `Redis.ephemeralClient` for limits; Postgres for lasting data | Pass | Pass |
| No sensitive data in logs; secrets encrypted | Pass | Pass. Needs the `fetch` change in research R12 |
| Yarn only; no hand-written translation strings | Pass | Pass |
| No new Markdown files | Pass | Pass. Spec Kit files are exempt by instruction |

No violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-data-tables/
├── spec.md
├── plan.md                      # This file
├── research.md                  # Decisions R1–R24
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md
│   ├── data-table-block.md
│   └── source-requests.md
├── checklists/requirements.md
└── tasks.md                     # Created by /speckit-tasks
```

### Source Code (repository root)

`+` is new, `~` is changed.

```text
shared/
├── editor/
│   ├── nodes/DataTable.tsx                  + node, commands, Markdown
│   ├── nodes/index.ts                       ~ add to richExtensions
│   ├── components/DataTable/                + table view, states, virtual rows
│   ├── rules/dataTables.ts                  + Markdown block rule
│   ├── lib/dataTable.ts                     + Zod schema, settingsKey, public form
│   ├── lib/markdown/serializer.ts           ~ dataTables mode and rows
│   └── version.ts                           ~ major version
├── types/                                   ~ preferences, integration service, table types
├── constants.ts                             ~ preference defaults
└── utils/EventHelper.ts                     ~ audit events

server/
├── migrations/                              + five tables and indexes
├── models/
│   ├── DataConnection.ts, DataTable.ts, DataTableApproval.ts,
│   │   DataTableResult.ts, DataTableOwnershipRequest.ts          +
│   ├── User.ts                              ~ revoke in the same transaction
│   └── helpers/
│       ├── DataTableHelper.ts               + find blocks, public form, rows for export
│       ├── DocumentHelper.tsx               ~ public form, Markdown modes
│       └── ProsemirrorHelper.tsx            ~ static HTML tables
├── commands/
│   ├── dataTableResolver.ts                 + the only authorization path
│   ├── dataTableLoader.ts                   + lease, fetch, save
│   ├── dataTablePreviewer.ts                + preview and connection test
│   ├── dataTableApprover.ts                 + approvals, takeover, requests
│   ├── teamUpdater.ts                       ~ refuse internal reach on cloud
│   └── teamPermanentDeleter.ts              ~ delete new tables
├── utils/
│   ├── fetch.ts                             ~ addressFilter, sensitive, pinAddress
│   ├── requestFilteringAgent/index.ts       ~ accept a filter callback
│   ├── PluginManager.ts                     ~ Hook.DataTableProvider
│   └── dataTables/
│       ├── DataSourceClient.ts              + redirects, pages, limits, credentials
│       ├── DataSourceAddressPolicy.ts       +
│       ├── SecretRedactor.ts                +
│       ├── parseRows.ts, rowsPath.ts, buildSourceUrl.ts, toCurl.ts   +
│       └── DataTableRateLimiter.ts          +
├── policies/dataConnection.ts               +
├── presenters/                              + dataConnection, dataTable; ~ document
├── routes/
│   ├── api/dataConnections/, api/dataTables/   +
│   ├── api/cron/cron.ts                     ~ minute interval
│   └── app.ts                               ~ public Markdown, bot HTML cache key
├── queues/
│   ├── index.ts                             ~ dataTables queue
│   ├── processors/DataTablesProcessor.ts    +
│   └── tasks/
│       ├── base/BaseTask.ts, base/CronTask.ts   ~ queue choice, minute interval
│       ├── LoadDataTableTask.ts, RefreshDataTablesTask.ts, CleanupDataTablesTask.ts   +
│       ├── DocumentUpdateTextTask.ts        ~ leave settings out of text
│       └── ExportDocumentTreeTask.ts        ~ pass rows
├── services/cron.ts, services/worker.ts     ~ minute tasks, new queue
├── logging/Metrics.ts                       ~ timing method for p95
└── env.ts, .env.sample                      ~ new variables

plugins/googlesheets/
├── plugin.json
├── client/                                  + settings page, icon
├── server/                                  + env, OAuth, provider, tests
└── shared/

app/
├── models/DataConnection.ts, stores/DataConnectionsStore.ts, stores/DataTablesStore.ts   +
├── editor/
│   ├── menus/block.tsx                      ~ /data item
│   └── components/DataTableDialog/          + source, preview, columns, inspector
├── scenes/Settings/Data.tsx                 + connections, internal reach, needs a new owner
└── hooks/useSettingsConfig.ts               ~ Settings → Data
```

**Structure Decision**: Extend the existing `app`, `server`, `shared` and `plugins` layout. No new top-level directories.

## Design

### Showing a table

```text
dataTables.info(documentId, id, shareId?)
  → load the document through policy or share
  → dataTableResolver: find block → validate → check source, approval, account
       ├ not allowed → status, no rows
       └ allowed → result key
  → read stored result → keep chosen columns → respond
  → signed in, stale or missing, retryAfter passed → queue LoadDataTableTask
```

### Loading a table

```text
LoadDataTableTask(documentId, id, viewerId?)
  → dataTableResolver again, in the worker
  → take the lease, or stop
  → DataSourceClient: for each request → check address → attach credentials only for the exact site
       → stream with limits → redact → parse
  → Sheets: check member, approval and account before each request and before saving
  → save rows and inspection where leaseId matches; or save the failure only
  → log and record metrics
```

### Security-critical rules

These need tests before the code that depends on them is merged.

| Rule | Where | Spec |
|---|---|---|
| Content never grants access | `dataTableResolver` | FR-015, FR-016, FR-049 |
| Address checked is the address used | `DataSourceAddressPolicy`, `fetch` | FR-030 to FR-036 |
| Secret and identity go to the exact site only | `DataSourceClient` | FR-026 |
| Secrets removed before parsing and storing | `SecretRedactor` | FR-002, FR-066 |
| Identity results belong to one person | result key and `userId` | FR-011, SC-010 |
| Settings never public | `DataTableHelper.toPublic` at all exits in research R18 | FR-061 |
| Offboarding stops requests at once | `User` hooks, provider checks | FR-056, SC-011 |

### Configuration

| Variable | Default | Purpose |
|---|---|---|
| `DATA_TABLES_ENABLED` | `true` | Installation switch |
| `DATA_TABLES_ALLOW_PRIVATE_NETWORK` | `true` | Overrides the workspace preference when `false` |
| `WORKER_CONCURRENCY_DATA_TABLES` | `5` | Loads at once per worker |
| `GOOGLE_SHEETS_CLIENT_ID`, `GOOGLE_SHEETS_CLIENT_SECRET` | Google sign-in pair | Sheets OAuth client |

### Logs and metrics

Each load logs table ID, source type, status, duration, size, row count and whether a stored result was used. Metrics: `data_tables.load` (by source type and outcome), `data_tables.serve` (stored or not) and `data_tables.fetch_duration` (for the 95th percentile). URLs, emails and rows are never logged.

## Delivery Order

Each step can be shipped behind the workspace switch.

| Step | Contents | Stories |
|---|---|---|
| 1. Foundations | Migrations and models, `fetch` options, address policy, client, redactor, parser, node and Markdown, public form, switches | – |
| 2. Connections | Settings → Data, resolver, loader, queue, minute scheduler, insert dialog, table view | US1 |
| 3. Links | Link source, row list picker | US2 |
| 4. Inspector | Inspect and cURL | US4 |
| 5. Shares and exports | Share rows, HTML and Markdown rows, re-import, CSV | US5 |
| 6. Google Sheets | Plugin, approvals, holder changes | US3 |
| 7. Offboarding | Same-transaction revocation, ownership list, requests | US7 |
| 8. Identity | Per-person results and notices | US6 |
| 9. Network controls | Internal reach preference and messages | US8 |
| 10. Hardening | Security tests for SC-009 to SC-012, load tests, release notes | All |

- The public form belongs in step 1: otherwise any document published during the beta would expose its settings.
- The revocation part of step 7 must ship together with step 6. The ownership list may follow.
- Internal reach stays off until step 9.

## Risks

| Risk | Response |
|---|---|
| Google approval of the spreadsheet scope takes too long for the 1 March 2027 beta | Start now. Sheets is a separate plugin, so the beta can start without it |
| A new exit for document content skips the public form | One test publishes a table with marker values and searches every public response for them |
| An egress proxy refuses pinned addresses | Documented for operators; internal sources can use `NO_PROXY` |
| External cron callers do not call `cron.minute` | Release notes; opening a document still refreshes it |
| Large results grow the database | Shared results, 30-day limit, size metric |
| The 13 departures from the PRD are not confirmed by Product | Approvals and redaction are the costly ones to reverse; confirm before step 6 |

## Complexity Tracking

No violations to justify.
