# Implementation Plan: Data Rooms

**Branch**: `001-data-rooms` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-data-rooms/spec.md`

## Summary

Implement Data Rooms as a bundled Nextcloud app under `apps/data_rooms`. The app owns room configuration, bidder groups, folder grants, visitor identity and sessions, NDA acceptances, indexing, activity records, exports, and integrations. It uses Nextcloud Files nodes as the source of truth and never copies or moves room files. All visitor browse, search, preview, page, download, and index requests pass through one server-side grant and session authorization service. A dedicated renderer and export path provides visitor watermarks; regular Files and preview URLs are not exposed to visitors.

The app follows Nextcloud's PHP app framework and Vue 3 conventions. Its authenticated navigation entry opens a room dashboard and creation wizard with the standard Files folder picker, so users can select owned, shared, or team folders they can open. The server validates the selected folder independently. It uses app migrations and query-builder mappers, OCP Files, mail, brute-force, settings, audit, and HTTP client APIs, with scheduled jobs for room transitions and webhook delivery. The core repository does not include a page-level document renderer or room index exporters, so those remain app-owned components and use the server's configured document-conversion capabilities.

## Technical Context

**Language/Version**: PHP 8.3; TypeScript and Vue 3, as used by this Nextcloud Server checkout.

**Primary Dependencies**: Nextcloud Server 36 app framework and OCP APIs; `@nextcloud/vue`, `@nextcloud/axios`, `@nextcloud/router`, and the repository Vite build. No new Composer or npm packages are planned. Existing configured LibreOffice and PDF/image conversion support are required for Office/PDF page conversion and PDF/XLSX exports.

**Storage**: Nextcloud database through `OCP\IDBConnection`, `QBMapper`, and versioned `SimpleMigrationStep` migrations. Store source node IDs and their owning account, not source paths or duplicate file contents. Store hashed visitor codes/session tokens and encrypted activity destination secrets. Use the app data folder for short-lived rendered pages and export files.

**Testing**: PHPUnit app tests for services, mappers, migrations, controllers, and jobs; Vitest for Vue/TypeScript UI. Repository integration tests use `NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms/tests` (and pgsql in CI where available). Runtime behavior also requires validation on a live Nextcloud 36 instance.

**Target Platform**: Bundled Nextcloud Server 36 app, installed with the server and feature disabled by default in app configuration.

**Project Type**: Server app with PHP controllers/services and a Vue single-page management interface, plus public visitor pages.

**Performance Goals**: Meet SC-003: 95th-percentile first-page display below 2 seconds for a supported 300-page document under representative room use. Meet SC-002 and SC-004 by checking authorization before returning cached or generated content and rendering visitor-specific watermarks on every page and eligible download.

**Constraints**: Preserve source files and existing permissions; do not depend on browser-only filtering for access control; return indistinguishable code-request confirmations for invited and uninvited addresses; enforce current room state, membership, and NDA acceptance on every visitor request; use the room owner's IANA time zone for scheduled dates; respect instance-level creation and group/participant limits. A configured LibreOffice binary and the server's PDF/image conversion capability are prerequisites for required page rendering and PDF/XLSX output. CRM destinations may be on internal networks, so outbound delivery needs feature-scoped address validation and DNS pinning rather than a generic HTTP-client bypass.

**Scale/Scope**: One bundled app; default cap 50 bidder groups per room and 25 participants per group, both instance-configurable. No page-count field in the index; room contents and order changes trigger index refresh. Page-render caching is isolated by file version, page, visitor watermark identity, and room settings.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled template placeholders, so it defines no ratified project principles to evaluate. The repository's active `AGENTS.md` contribution requirements are used as the concrete gates:

- **Focused scope and existing conventions — PASS**: one bundled app with Nextcloud controllers, services, app migrations, OCP APIs, Vue UI, and app-local tests.
- **Server-side access checks — PASS by design**: central room access service checks the actor, group grant, room state, visitor membership/session, and NDA before node reads or returning cached data.
- **Tests and runtime validation — PASS as planned**: service and endpoint behavior tests plus live-instance scenarios are specified in [quickstart.md](quickstart.md). No code or tests are generated in this planning step.
- **Licensing and dependencies — PASS**: no new package dependencies are proposed; implementation must use repository SPDX conventions and run `build/autoloaderchecker.sh` for each new PHP file as required by the repository guidance.
- **Complexity — REVIEW REQUIRED BEFORE IMPLEMENTATION**: the feature crosses file permissions, custom visitor authentication, document conversion, audit, export, and outbound delivery. Open a maintainer discussion ticket before implementation to agree on the visitor identity/session boundary and supported rendering/conversion prerequisites.

The post-design review reaches the same result. The blank constitution remains an explicit project governance gap; it does not introduce an additional feature constraint or an unresolved technical choice in this plan.

## Project Structure

### Documentation (this feature)

```text
specs/001-data-rooms/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── http-api.md
└── tasks.md             # Phase 2 output; not created here
```

### Source Code (repository root)

```text
apps/data_rooms/
├── appinfo/
│   ├── info.xml
│   └── routes.php
├── lib/
│   ├── AppInfo/
│   ├── BackgroundJob/
│   ├── Controller/
│   ├── Db/
│   ├── Listener/
│   ├── Migration/
│   ├── Service/
│   └── Settings/
├── src/
│   ├── components/
│   ├── services/
│   └── views/
├── templates/
└── tests/
    ├── Controller/
    ├── Integration/
    ├── Migration/
    ├── Service/
    └── unit/
```

**Structure Decision**: Use a new shipped app rather than adding the domain to `files_sharing`. This keeps room-specific identity, grants, rendering, and retention behind one app boundary while using public OCP APIs to access the file tree and Nextcloud admin/user settings. The app registers standard authenticated OCS routes for deal-team APIs and public app routes for visitors.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|--------------------------------------|
| Dedicated visitor session and authorization model | Visitors are invited email identities, not necessarily Nextcloud accounts; access is specific to one room and bidder group. | Reusing public-share tokens or browser filtering cannot enforce NDA acceptance, group isolation, visitor removal, and checks on every direct document request. |
| Dedicated page renderer and export pipeline | Required pages and PDF/Office downloads must carry visitor-specific watermarks; room index exports must filter by group grants. | Core `IPreview` produces cached previews/thumbnails and its standard routes do not apply room grants or visitor watermarks. |
| Feature-scoped internal CRM delivery | The feature explicitly permits internal company endpoints. | The default HTTP client blocks local addresses; globally weakening that protection would exceed this feature's needs. |
