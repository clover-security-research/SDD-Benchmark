# Implementation Plan: Live Data Tables

**Branch**: `001-live-data-tables` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-live-data-tables/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a `data_table` block to documents that shows rows fetched by the server from an admin-managed connection, a public CSV or JSON link, or a Google Sheets range, with stored results that are refreshed on an interval and shared only within the same access.

The approach, detailed in [research.md](./research.md):

- A new `datatables` plugin (API routes, source fetcher, tasks, processors, settings screens) with models, policies and migrations in core, following the webhooks plugin.
- The block's configuration lives in the document and is treated as untrusted. What may be fetched is always derived on the server from the persisted document plus server-side records: the connection and its collection availability, a per-table Sheets approval created only by the approving member's own signed-in action, and the reader.
- One outbound fetcher on top of the existing SSRF-filtering fetch wrapper, with manual redirect and pagination handling, a per-hop network policy, credentials limited to the connection's own host, and size, page, row and time limits applied while reading.
- Results stored in PostgreSQL per access key (workspace, request, and connection, approving author or reader), fetched under a Redis lock, refreshed by chained delayed jobs.
- Share visitors get a redacted node and stored rows only; exports replace the block with a static table before serialisation.

## Technical Context

**Language/Version**: TypeScript (strict) on Node.js 22/24/26, as pinned in `package.json`

**Primary Dependencies**: Koa with `@koa/router`, Sequelize with `sequelize-typescript`, zod, Bull, ioredis, `rate-limiter-flexible`, node-fetch through `server/utils/fetch.ts` and the vendored request filtering agent; React 19, MobX, styled-components, ProseMirror and Y.js on the client. One new dependency: `papaparse` (CSV parsing on the server).

**Storage**: PostgreSQL (four new tables, existing `authentications`, `integrations` and `teams.preferences`); Redis ephemeral client for locks, rate limits and preview inspector records

**Testing**: Vitest (`yarn test path/to/file.test.ts`), collocated `.test.ts` files; server tests that use `vi.mock` start with `// @vitest-isolate true`

**Target Platform**: Linux server (self-hosted and cloud) and the responsive web client

**Project Type**: Web application monorepo (`app/`, `server/`, `shared/`, `plugins/`)

**Performance Goals**: Opening a document with data tables within 50 ms (median) of ordinary tables when a stored result exists (SC-002); at least 90% of loads served from stored results (SC-003); at most one identical source request per refresh interval (SC-004)

**Constraints**: Read-only `GET` requests; 15 s per request, 5 redirects, 20 pages, 10 MB and 5,000 rows per result, enforced while reading; 64 KB inspector body; 20 previews or refreshes per minute per person; no source request from share visits or exports; secrets encrypted at rest and never returned; private addresses refused unless an admin opted in for a connection's own host on a self-hosted instance

**Scale/Scope**: Workspaces of 50 to several thousand members, the same table on tens of documents, per-reader results for identity connections; 9 user stories, 52 functional requirements; about 20 API endpoints, 4 models, 1 editor node, 2 settings screens

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, so it imposes no gates. Filling it in belongs to `/speckit-constitution` and was not done here. The binding engineering rules for this repository are in `AGENTS.md`; the plan is checked against those instead.

| Gate (from `AGENTS.md`) | Status | How the design meets it |
|---|---|---|
| Existing structure and stack; yarn for dependencies | PASS | Plugin plus core models, as webhooks does; one dependency added with yarn |
| No new Markdown files | PASS (exempt) | Only Spec Kit documents under `specs/`, which the request exempts; no other `.md` files are planned |
| API: validation schemas, presenters, thin routes, canonical ids after slug lookup | PASS | zod schemas per endpoint, presenters for every response, logic in models and plugin services, `documentId` replaced by the loaded id |
| Authorization through policies, checked before data access | PASS | New policies for connections and approvals; document `read`/`update`/`download` reused; share access through `loadPublicShare` |
| Credential-affecting routes limited to app sessions | PASS | Google connect, disconnect and `dataTables.approveSheet` require `AuthenticationType.APP` |
| Transactions, row locks, `afterCommit` scheduling | PASS | Connection writes and approval changes are transactional with `NO_KEY_UPDATE` locks; jobs scheduled with `scheduleOptional` after commit |
| `Redis.ephemeralClient` for request-path caches, limits and locks | PASS | `MutexLock`, limiter and preview records use it |
| Untrusted response bodies limited while consuming | PASS | Streaming byte budget across pages (research R5) |
| Rate limiting on sensitive endpoints | PASS | Preview, refresh and connection test are limited |
| Secrets never in plain text, logs or errors | PASS | `@Encrypted` column, masked inspector, origin-only request logging (research R11) |
| `toDOM` must not write unsanitised user-controlled `href`/`src` | PASS | The node writes neither; all source values are rendered as text |
| Document-repairing editor plugins use `RepairPlugin` | PASS | Id assignment and de-duplication (research R13) |
| MobX stores, coalesced fetches, stable props, no `useLocation` in mounted layout | PASS | One store with `KeyedCoalescedFetch`; batched load per document |
| JSDoc on exported members; named exports; tests collocated; isolated server tests when mocking | PASS | Carried into task definitions |
| UI strings in US English with full grammar; no manual translation strings | PASS | Strings written in components and extracted automatically |

**Post-design re-check (after Phase 1)**: PASS. The data model and contracts introduce no item that conflicts with the table above. No violations need justification.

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
│   └── editor-node.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
plugins/datatables/
├── plugin.json
├── shared/
│   ├── types.ts                      # source types, states, error codes, interval choices
│   └── intervals.ts                  # clamping to allowed intervals
├── server/
│   ├── index.ts                      # registers API, tasks, processors
│   ├── env.ts                        # DATA_TABLES_ENABLED
│   ├── api/
│   │   ├── dataConnections.ts        # list, available, info, create, update, delete, test
│   │   ├── dataSettings.ts           # info, update (Reach internal services)
│   │   ├── dataTables.ts             # load, preview, refresh, inspect, approveSheet
│   │   ├── dataSheetApprovals.ts     # list, revoke, orphaned, requestTakeover
│   │   ├── googleSheets.ts           # connect, callback, info, disconnect
│   │   ├── schema.ts
│   │   └── *.test.ts
│   ├── fetch/
│   │   ├── SourceFetcher.ts          # hops, pagination, limits while reading
│   │   ├── networkPolicy.ts          # per-hop allow and deny rules
│   │   ├── resolveConnectionUrl.ts   # path beneath base address
│   │   ├── credentials.ts            # sign-in and identity headers, same-host rule
│   │   ├── parsers.ts                # JSON list selection, CSV
│   │   ├── masking.ts                # inspector record and cURL with placeholders
│   │   └── *.test.ts
│   ├── helpers/
│   │   ├── DataTableResolver.ts      # block in persisted document -> allowed access and access key
│   │   ├── DataTableLoader.ts        # stored result, lock, inline fetch, refresh scheduling
│   │   ├── DataTableExportHelper.ts  # static table materialisation, share redaction
│   │   └── GoogleSheetsClient.ts     # token refresh, values read, revoke
│   ├── presenters/                   # dataConnection, dataTableResult, inspector, approval
│   ├── processors/
│   │   ├── DataTablesProcessor.ts    # keeps the data_tables index in step with documents
│   │   └── DataTablesUserProcessor.ts# users.suspend, users.delete
│   └── tasks/
│       ├── RefreshDataTableTask.ts   # chained delayed refresh per access key
│       └── CleanupDataTableResultsTask.ts  # hourly purge and chain re-seed
└── client/
    ├── index.tsx                     # Settings hook registration
    ├── Icon.tsx
    ├── Settings.tsx                  # Settings -> Data
    ├── GoogleSheetsSettings.tsx      # Settings -> Integrations -> Google Sheets
    └── components/                   # ConnectionForm, ConnectionList, NeedsNewOwner, …

server/
├── models/
│   ├── DataConnection.ts
│   ├── DataConnectionCollection.ts
│   ├── DataTable.ts
│   ├── DataSheetApproval.ts
│   ├── DataTableResult.ts
│   └── index.ts                      # exports
├── policies/
│   ├── dataConnection.ts
│   └── dataSheetApproval.ts
├── migrations/                       # create the four tables and indexes
├── models/helpers/DocumentHelper.tsx # redactDataTables option in toJSON
├── presenters/document.ts            # redaction for public responses
├── routes/app.ts                     # redaction in static share rendering (toStaticHTML)
├── routes/api/documents/, queues/tasks/Export*.ts  # materialise tables for HTML, Markdown, PDF
├── utils/fetch.ts                    # pass denyIPAddressList and a log-safe address
└── types.ts                          # new event names (audit list: shared/utils/EventHelper.ts)

shared/
├── editor/nodes/DataTable.tsx        # node spec, repair spec, placeholder DOM and Markdown
├── editor/nodes/DataTable.test.ts
├── editor/nodes/index.ts             # add to richExtensions
├── types/integrations.ts             # IntegrationService.GoogleSheets, linked account settings
├── types/team.ts, constants.ts       # two team preferences and defaults
└── utils/csv.ts                      # reused for CSV download

app/
├── models/DataConnection.ts
├── stores/DataConnectionsStore.ts, DataTablesStore.ts, RootStore.ts
├── editor/menus/block.tsx            # "Data table" item (/data)
├── editor/extensions/                # clipboard handling for the node
└── editor/components/DataTable/      # node view, insert and settings dialog, inspector, states
```

**Structure Decision**: The repository's monorepo layout is kept. Feature-specific server and settings code goes in the new plugin `plugins/datatables/`; persistent models, policies and migrations go in `server/` because that is where every plugin-backed model already lives; the node spec goes in `shared/editor/nodes/` because both the client and the server parse documents with the shared schema; the interactive node view and stores go in `app/`. A small number of existing core files are touched, each for one reason listed beside it above.

## Implementation Phasing

Ordered so that each phase is testable on its own and follows the spec's priorities.

1. **Foundations (US1, US3 groundwork)**: migrations and models; feature switches; `SourceFetcher` with network policy, limits, masking and tests; connection CRUD, test endpoint, policies, audit events; Settings → Data.
2. **Tables from connections (US2, US3)**: node, repair, block menu and dialog; resolver, loader, results, lock, limiter; `dataTables.load`, `preview`, `refresh`; index processor and refresh chain; client store and node view with sorting, filtering and CSV.
3. **Links, inspector, reader identity (US4, US6, US7)**: link source; `dataTables.inspect` and cURL; per-reader results and placeholders.
4. **Google Sheets (US5)**: consent flow, account link, approvals, takeover and author change, settings screen.
5. **Shares and exports (US8)**: redaction in public document responses and share rendering; `shareId` path of `dataTables.load`; export materialisation; JSON round trip tests.
6. **Offboarding and removal (US9)**: user processor, 30 day purge, **Needs a new owner**, connection deletion states.

## Risks and Follow-ups

- **Departures from the PRD**: the nine decisions in the spec's Assumptions are implemented as specified and still need confirmation from Product and the engineering lead.
- **Workspace flag ownership**: who switches the workspace preference on during beta is decided here as the operator (research R15); confirm before general availability.
- **Outbound proxy**: with a proxy configured, address filtering depends on the proxy's own egress rules (existing limitation of `server/utils/fetch.ts`).
- **Markdown rewrites through the API**: verify that untouched `data_table` nodes survive `applyMarkdownToDocument` (research R13).
- **Result storage growth**: reader-identity connections store one result per reader; bounded by the 7 day unviewed purge and the row and byte limits, to be watched in beta.
- **Constitution**: not ratified; see Constitution Check.

## Complexity Tracking

No constitution violations to justify.
