# Implementation Plan: Live Data Tables

**Branch**: `001-live-data-tables` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-live-data-tables/spec.md`

## Summary

Add a configurable data-table block to rich Outline documents, with administrator-managed HTTP connections, public CSV/JSON URLs, and per-member Google Sheets authorization. Persist connection credentials and Google tokens encrypted, store refresh results outside collaborative document state, and render only cached results to readers, shares, and exports. A queue-backed refresh service will deduplicate equivalent source requests, honor the shortest configured interval, enforce bounded pagination and response sizes, and preserve the last successful result when refreshes fail or a source is removed.

## Technical Context

**Language/Version**: TypeScript, Node.js 22.23.5+ (supported runtime range is declared in `package.json`)

**Primary Dependencies**: React, ProseMirror, MobX, Koa, Sequelize, PostgreSQL, Redis, Bull queue, Zod, existing `server/utils/fetch.ts`, and existing `@fast-csv/parse`; Google Sheets access uses the Google REST API and OAuth rather than a new Sheets SDK.

**Storage**: PostgreSQL for data connections, Google authorization, result snapshots, and table-reference indexes; the data-table block configuration remains in document ProseMirror JSON. Redis is used for request coalescing/locks and refresh coordination, not as the only copy of retained results.

**Testing**: Vitest with collocated app/shared/server tests; focused commands are documented in [quickstart.md](quickstart.md). Tests are not run during this planning step.

**Target Platform**: Outline web app and Koa server, including self-hosted installations and cloud workspaces; browser and Node.js runtimes.

**Project Type**: TypeScript React/Koa monorepo with shared ProseMirror editor components.

**Performance Goals**: A reader uses a cached result without waiting for a source request; median document page load with cached tables stays within the spec's 50 ms comparison target. Refresh results are shared across equivalent requests, except viewer-specific requests, which are isolated per member.

**Constraints**: Enforce 5,000 rows, 20 pages, five redirect hops, and 64 KB of retained response sample; preview is limited to 50 rows. Bound request time and response-body consumption. Use filtered outbound fetch for every HTTP source, mask secrets from responses/logging/inspection, and never let share views initiate refresh. Retain last successful data for up to 30 days after source removal/disconnection.

**Scale/Scope**: Team-level connections and settings, per-member Google authorization, document-level block configurations, and shared request-result snapshots. First release supports read-only GET requests to HTTP/HTTPS CSV/JSON and Google Sheets; no writes, joins, charts, formulas, or direct database connections.

## Constitution Check

The project's `.specify/memory/constitution.md` contains only template placeholders and no ratified principles or gates. Apply the repository's supplied `AGENTS.md` guidance: use the existing TypeScript/React/Koa/Sequelize/ProseMirror structure, thin API routes with schemas and policies, encrypted secret storage, safe outbound fetch, and focused Vitest coverage during implementation. The design below uses those patterns and introduces no additional project or dependency requirement. **Pre-research gate: PASS** (no applicable ratified constitution gates; repository guidance can be met).

**Post-design gate**: PASS. The design keeps request processing on the server, isolates viewer-specific results, uses the shared fetch filter for SSRF controls, keeps secrets encrypted and redacted, and serves shares/exports from cached state only. Durable PostgreSQL snapshots satisfy the 30-day retention requirement. Complexity is limited to the required cross-cutting editor, API, OAuth, cache, and export integration; no constitution exception is required.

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

### Source Code (repository root)

```text
shared/
├── types/                         # Data table config/result types and team preference
└── editor/
    ├── nodes/                     # DataTable ProseMirror node and node view
    ├── commands/                  # Insert/update commands
    └── lib/markdown/              # Outline config round-trip and static export behavior
app/
├── editor/                        # /data insertion menu, editor controls, inspector
├── components/                    # Reader table, local sort/filter, permitted CSV download
├── models/                        # API response models
├── stores/                        # Data table/connection client stores
└── scenes/Settings/               # Admin connections and private-network controls
server/
├── models/                        # DataConnection, Google authorization, TableResult, TableReference
├── migrations/                    # Sequelize schema and indexes
├── commands/                      # Connection, preview, refresh, reassignment, result resolution
├── routes/api/dataConnections/    # Authenticated, validated RPC endpoints
├── routes/api/dataTables/         # Preview, refresh, cached result and reassignment endpoints
├── policies/                      # Admin, document edit/read and download checks
├── presenters/                    # Safe connection/table/result projections
├── queues/tasks/                  # Refresh and retention tasks
├── editor/                        # Server node schema registration
├── converters/                    # Static export resolution
└── utils/                         # Bounded CSV/JSON parsing and request redaction
```

**Structure Decision**: Use the existing monorepo layers. Shared code owns the node schema and serializable configuration; app code owns insertion and display; server commands own business logic, policy checks, source access, result resolution, and export substitutions. PostgreSQL records are registered through `server/models/index.ts` and migrations. API route modules follow the action-based `/api/<resource>.<action>` convention in `server/routes/api/`.

## Complexity Tracking

No constitution violations require justification.
