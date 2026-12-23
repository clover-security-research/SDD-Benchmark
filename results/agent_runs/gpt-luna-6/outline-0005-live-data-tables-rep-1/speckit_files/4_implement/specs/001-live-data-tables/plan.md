# Implementation Plan: Live Data Tables

**Branch**: `001-live-data-tables` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-live-data-tables/spec.md`

## Summary

Add a ProseMirror live-table block whose configuration participates in document revisions, while fetching, caching, and diagnostics remain in backend data models. Build admin-managed connections, link and Google Sheets adapters, safe paginated retrieval, scheduled/manual refresh, authorization-aware result reads, and static export rendering. Keep results durable outside document content so document open and public share reads never wait for source requests and refreshes do not create document revisions.

## Technical Context

**Language/Version**: TypeScript, strict mode; Node.js versions supported by the repository (`>=22.23.5 <23 || >=24.22.3 <25 || >=26.13.1 <27`); React and shared editor TypeScript.

**Primary Dependencies**: Existing React, MobX, ProseMirror/Yjs, Koa, `sequelize-typescript`, PostgreSQL, Redis, Bull queues, Zod validation, and `node-fetch` wrapper in `server/utils/fetch.ts`. No additional dependency is planned; use the existing CSV parser and native JSON parsing.

**Storage**: PostgreSQL for source connections, selected-collection mappings, table reference projections, encrypted Google author grants, and durable table results; Redis ephemeral client for distributed refresh locks/coalescing; document ProseMirror JSON/Yjs state for live table configuration.

**Testing**: Vitest for collocated shared editor, model, route, task, export, and authorization tests. Tests are implementation validation targets in `quickstart.md`; none are created or run in this planning step.

**Target Platform**: Outline's web application and Koa API/worker/cron services, self-hosted and hosted deployments, authenticated documents and public/custom-domain shares.

**Project Type**: TypeScript monorepo web application with React frontend, Koa RPC backend, shared ProseMirror editor, PostgreSQL, Redis, and background workers.

**Performance Goals**: Serve a recent cached result without source work on document open; avoid more than one non-personalized source request per request key and freshness interval; return result reads from local persistence; target the specified median document load difference of no more than 50 ms.

**Constraints**: Max 20 pages, five redirects, 5,000 displayed rows, 10 MiB aggregate response bytes per refresh, 15-second per-request timeout, and 64 KiB diagnostic response body. Enforce private-network filtering at DNS resolution/connection and each redirect. Preserve cached results on source failures and feature disablement. Keep stored credentials out of documents, result reads, logs, and diagnostics.

**Scale/Scope**: New shared editor block, admin connection management, source preview/refresh/inspection, durable result cache and indexed refresh projection, Google Sheets read-only authorization, reader-identity cache isolation, workspace/instance controls, share reads, CSV download, and static HTML/Markdown/PDF export. Direct databases, write-back, charts, computed columns, and joins remain out of scope per spec.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the unfilled Spec Kit placeholder template and establishes no ratified project gates. The repository `AGENTS.md` instructions supply applicable implementation constraints:

- **Type safety and style**: use strict TypeScript, avoid `any`, use Zod route schemas, preserve oxfmt conventions, and document exported public functions/classes.
- **Outline architecture**: use named Koa RPC routes, Sequelize models/migrations, policies, presenters, app stores, and shared ProseMirror extensions in their existing directories.
- **Security**: encrypt source and OAuth credentials, authorize before data access, sanitize diagnostics, use the outbound request filtering helper for every source request and redirect, and bound untrusted response consumption.
- **Lifecycle**: keep table configuration in document content; use existing revision/collaboration paths; keep fetched results outside document content; preserve last good data through errors and removal windows.
- **Validation**: add collocated Vitest coverage for core behavior during implementation. Do not introduce implementation tests as part of this planning step.

**Gate result**: PASS. No ratified constitution requirement is violated. The sidecar projection is the smallest bounded addition needed to schedule due tables and find tables needing author reassignment without scanning all document bodies.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-data-tables/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── data-tables-api.md
```

`tasks.md` is intentionally left for `$speckit-tasks`.

### Source Code (repository root)

```text
shared/
├── editor/nodes/DataTable.tsx                 # live block schema, parse/serialize, editor extension
├── editor/components/DataTable.tsx             # reusable static/live table rendering where shared
├── editor/commands/insertDataTable.ts           # insertion and slash-command entry
└── types/dataTables.ts                         # shared configuration, result and status types

app/
├── editor/components/DataTableView.tsx          # editor controls, sort/filter, result states
├── models/DataTable.ts                          # client model
├── stores/DataTablesStore.ts                    # result fetch coalescing and connection/result state
└── scenes/Settings/DataTables.tsx               # connection and feature settings UI

server/
├── models/DataTableConnection.ts                # workspace source definitions
├── models/DataTableConnectionCollection.ts      # collection availability
├── models/DataTableReference.ts                 # indexed projection from document nodes
├── models/DataTableResult.ts                    # durable result and diagnostics
├── models/GoogleSheetAuthorization.ts            # per-user encrypted Sheets grant
├── commands/dataTables/                         # connection, preview, refresh, export and repair logic
├── routes/api/dataTables/                       # validated named RPC methods
├── policies/dataTable.ts                        # connection/table permissions
├── presenters/dataTable.ts                      # allowlisted client-safe responses
├── queues/tasks/RefreshDataTableTask.ts          # refresh task
├── queues/tasks/RefreshDueDataTablesTask.ts      # cron scan and queue due work
├── queues/tasks/CleanupDataTableResultsTask.ts   # grace-period result cleanup
└── migrations/                                   # connection, projection, result and grant schema
```

**Structure Decision**: Follow the existing monorepo split: ProseMirror configuration/types in `shared`, interactive UI and client fetch state in `app`, and persistence, API, OAuth, scheduling, and export resolution in `server`. Do not add a separate service or package. The exact component placement can follow the closest existing editor and settings components during task implementation.

## Design Overview

1. Add a block atom node with stable ID and validated source configuration. Its standard ProseMirror JSON representation is the source of truth for table configuration and revision history.
2. Add source connection, collection availability, durable result, Google Sheets authorization, and derived table reference models. Sync table references in the same document lifecycle paths that save content and when import/copy/move/reassignment changes nodes.
3. Implement source adapters for approved connections, direct CSV/JSON links, and Google Sheets. Normalize rows before applying the saved column selection. Parse JSON using the editor-selected row array and parse CSV with first-row headings.
4. Route every outbound HTTP request through `server/utils/fetch.ts`. Add explicit redirect handling to cap hops, check each target, prevent credential forwarding across origins, and enforce streamed response byte/time/page/row limits.
5. Persist success and last-attempt diagnostics independently. A failure updates safe error/diagnostic state but never replaces successful rows. Use request-keyed Redis ephemeral locks to avoid duplicate refreshes across workers.
6. Schedule due references from an indexed cron query. Keep manual refresh behind rate limits and queue work; result reads remain local and return immediately.
7. Expose safe result reads through authenticated document and share contexts. Hide write/inspect controls without edit permission and gate CSV serialization on existing document download permission.
8. Resolve persisted results when rendering public shares and static exports. Convert live blocks to ordinary tables for HTML, Markdown, and PDF; retain live config only in JSON output.
9. Add an explicit read-only Google Sheets consent flow and encrypted per-user token lifecycle. Preserve author during ordinary range/column edits; update the document block and reference only for explicit ownership change or admin reassignment.
10. Add instance and workspace enablement plus private-network policy settings. Disabled mode blocks create/refresh while keeping existing cached rows readable.

## Constitution Check (post-design)

**Gate result**: PASS. The design uses existing Outline layers and conventions, keeps secrets encrypted and out of presenters, performs authorization before source/result access, bounds network reads, and avoids refresh writes to collaborative document content. The derived table reference and OAuth grant are justified by indexed background scheduling, admin reassignment, and explicit scope consent. No unresolved technical clarifications remain; decisions and bounds are recorded in [research.md](research.md).

## Complexity Tracking

| Addition | Why needed | Simpler alternative rejected because |
|---|---|---|
| `DataTableReference` projection | Indexed due refresh scheduling and admin lookup/reassignment for affected tables. | Scanning every document body on each cron run is an unbounded recurring workload and cannot efficiently list tables by author/source state. The document node remains authoritative and the projection is rebuildable. |
| Explicit Google Sheets authorization model | Sheet reading needs user consent and independent encrypted token refresh/revocation. | Existing Google sign-in grants are not documented to contain a Sheets read scope, and reusing them would conflate login consent with source access. |
