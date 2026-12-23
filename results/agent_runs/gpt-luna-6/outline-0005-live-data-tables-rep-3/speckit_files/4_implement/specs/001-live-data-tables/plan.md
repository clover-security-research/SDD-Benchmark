# Implementation Plan: Live Data Tables

**Branch**: `001-live-data-tables` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-live-data-tables/spec.md`

## Summary

Add a collaborative ProseMirror data-table block whose source configuration is stored in document content and whose latest parsed result is cached server-side. Add workspace-managed HTTP connections, public CSV/JSON and member-authorized Google Sheets sources, permission-aware refresh/preview/result APIs, background refresh and retention jobs, safe static export rendering, and editor/reader controls. Preserve Outline's document permission model, revision history, JSON/Markdown import-export behavior, and server-side outbound-request filtering.

## Technical Context

**Language/Version**: TypeScript, React 19, Node.js 22/24/26 (per `package.json` engines)

**Primary Dependencies**: Koa RPC API, Sequelize 6 with sequelize-typescript, PostgreSQL, Redis/Bull, React, MobX, ProseMirror, `node-fetch` wrapper, `@fast-csv/parse`

**Storage**: PostgreSQL for workspace connections, Google authorization references, table-use registry, cached results and inspector metadata; existing encrypted integration-authentication storage for Google OAuth tokens; document ProseMirror JSON for table configuration; Redis/Bull for deduplication, throttling and queued refresh work

**Testing**: Vitest app/shared/server projects; collocated unit and route/model tests following repository conventions

**Target Platform**: Outline web application and Koa server, including self-hosted deployments and hosted cloud workspaces

**Project Type**: React + TypeScript web application with Koa API server and shared editor packages

**Performance Goals**: Reads of current results must not make source requests or delay document rendering; match the specification's target of no more than 50 ms median additional page-load time for documents with current table results. Coalesce equivalent source requests by canonical request and reader context.

**Constraints**: Maximum 5,000 displayed rows, 20 pagination pages, five redirect hops, 64 KiB inspector body excerpt, 20 preview/manual-refresh requests per user per minute, 30-day removed-source and departed-owner transition periods. Validate every outbound URL and redirect against workspace private-network policy using `server/utils/fetch.ts`; never return or log credentials. Enforce bounded response consumption (10 MiB per source response) before parsing. Failed refreshes retain the last successful result.

**Scale/Scope**: Multiple tables and workspaces per Outline instance; cached source results shared only for equivalent source/configuration and reader identity; schema changes must support rolling deployments and old document content.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the untouched Spec Kit template placeholders; it has no ratified principles or enforceable gates. No constitutional violations can be assessed from that file. This plan follows the repository instructions supplied for this task: use existing TypeScript/React/Koa/Sequelize/ProseMirror conventions, protect secrets, use migrations and authorization policies, validate URLs, preserve document serialization, and test critical paths. **Gate: pass with no actionable constitution-defined constraints.**

## Project Structure

### Documentation (this feature)

```text
specs/001-live-data-tables/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── api.md
```

### Source Code (repository root)

```text
shared/
├── types/                         # Data-table and source configuration types
└── editor/
    ├── nodes/                     # DataTable node and static serialization
    ├── rules/                     # Markdown parse/serialize support
    └── lib/                       # Shared table configuration and validation helpers

app/
├── editor/                        # Data-table editor node view and insertion controls
├── stores/                        # Data-table and connection client stores
└── scenes/Settings/               # Admin connection and source-access management

server/
├── models/                        # DataConnection, DataTableUse, DataTableResult
├── migrations/                    # PostgreSQL schema and indexes
├── routes/api/dataConnections/    # Admin connection RPC routes, schemas and presenters
├── routes/api/dataTables/         # Preview, refresh, result, inspector and reassignment APIs
├── policies/                      # Connection/table access rules
├── presenters/                    # Safe connection, result and inspector output
├── commands/                      # Fetch, parse, normalize and coalesce source data
├── queues/tasks/                  # Refresh and 30-day cleanup/ownership jobs
└── utils/                         # Source URL validation, cache identity and response bounds
```

**Structure Decision**: Extend the existing monorepo packages rather than introducing a new package or service. Keep the document node and cross-runtime types in `shared/`; UI and MobX state in `app/`; API, persistence, source fetching, policy checks and jobs in `server/`. Route and model subfolders should follow the existing API and Sequelize model layout.

## Constitution Check (Post-Design)

The constitution file remains a placeholder with no project rules to re-evaluate. The design uses existing package boundaries and security helpers, and its only new persistence is required for reusable, durable results and source administration. **Post-design gate: pass; no unjustified constitutional violations identified.**

## Complexity Tracking

No constitution-defined violations require justification. The result cache and table-use index are separate from the document block because results must be available to readers without source credentials, deduplicated across equivalent tables, refreshed asynchronously, and retained after source removal while configuration remains in document history.
