# Implementation Plan: Data Rooms

**Branch**: `001-data-rooms` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-data-rooms/spec.md`

## Summary

Build Data Rooms as a dedicated bundled Nextcloud app in `apps/data_rooms`. The app will keep room configuration, bidder groups, invitations, grants, visitor sessions, activity, index ordering, and webhook delivery state in app-owned tables. It will reference the existing source folder by its Nextcloud file identity and will never copy, move, or re-own source files. Internal users will manage rooms in the app UI and create one from the Files list. All visitor file listing, search, preview, and download requests will pass through a single server-side access policy before any file metadata or bytes are returned.

The first implementation checkpoint is an architectural review of durable resolution of owned, shared, and Team folder sources, plus the preview and PDF watermark pipeline. The repository contribution guidance recommends discussion before implementation for work spanning this many subsystems. Keep delivery in focused increments: room and grants; visitor authentication and NDA; viewer and index; activity and webhook integration.

## Technical Context

**Language/Version**: PHP 8.3 (Nextcloud 36 baseline), TypeScript, Vue 3.5

**Primary Dependencies**: Nextcloud OCP AppFramework and OCS routing, OCP Filesystem APIs (`IRootFolder`, `INode`), `IPreview`, `IConversionManager`, configured Imagick/PDF support, Nextcloud mail and HTTP client APIs, background jobs, and audit events. Reuse repository dependencies; add no third-party package in the plan.

**Storage**: Nextcloud-supported SQL databases through `OCP\IDBConnection`, query builder, and app migrations; Nextcloud file storage remains the source of room content. App settings use Nextcloud app configuration.

**Testing**: PHPUnit for PHP services/controllers/migrations and integration behavior; Vitest for Vue/TypeScript. Live Nextcloud validation is required before submission for runtime behavior.

**Target Platform**: Nextcloud Server 36 on supported PHP and database platforms.

**Project Type**: Bundled server app with PHP backend, Vue/TypeScript UI, OCS API, and public visitor pages.

**Performance Goals**: Deliver the first page of a 300-page document in under two seconds at p95 under the agreed operating conditions. Resolve authorization and room-state checks on each request; render/cache pages individually rather than eagerly processing a full document for first view.

**Constraints**: The app is disabled on first installation and must preserve source file ownership and placement. Core file permissions and room/group grants must be checked server-side before metadata or content is returned. Visitor identities are app-scoped email identities, not Nextcloud accounts. Email delivery, preview providers, Office-to-PDF conversion providers, and the core Imagick/PDF rendering support must be configured. Render and watermark one page on demand for the first-view target; build watermarked downloads from all pages via temporary files and clean them after response generation. Never reuse an unwatermarked shared preview cache entry as a visitor response.

**Scale/Scope**: Up to 50 bidder groups per room, configurable participant limits defaulting to 25, folders and files under one source folder, 300-page first-view performance target, one webhook integration per room, and CSV/PDF/XLSX exports as specified.

## Constitution Check

The constitution file contains only unfilled template placeholders, so it defines no active principles or gates. Repository contribution guidance is treated as binding: use existing Nextcloud APIs and conventions, preserve licensing and portability, test changed logic, enforce permissions before operations, and add no unrelated refactors.

**Pre-design gate**: Pass with no active constitution requirements to evaluate. The app boundary and supported APIs match repository conventions. The main design risks (stable source-folder resolution and watermark conversion) are called out for an implementation architecture checkpoint rather than hidden as assumed capabilities.

## Project Structure

### Documentation (this feature)

```text
specs/001-data-rooms/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── ocs-api.md
│   └── activity-webhook.md
└── tasks.md                 # Phase 2; not created by this plan
```

### Source Code (repository root)

```text
apps/data_rooms/
├── appinfo/                 # app metadata, routes, background jobs
├── lib/
│   ├── AppInfo/             # bootstrap, event listeners, registrations
│   ├── Controller/          # OCS, admin, Files integration, visitor routes
│   ├── Db/                  # entities and mappers
│   ├── Migration/           # portable schema migrations
│   ├── Service/             # room lifecycle, grants, auth, viewer, exports
│   ├── BackgroundJob/       # scheduled transitions and webhook retries
│   └── Settings/            # instance administration settings
├── src/                     # Vue/TypeScript room and admin interfaces
├── templates/               # guest visitor shell and app entry points
└── tests/                   # PHPUnit unit/integration tests and Vitest sources
```

**Structure Decision**: A single app owns its persistence, controllers, business rules, routes, UI, and tests under `apps/data_rooms`, following bundled app conventions such as `apps/files_sharing`. Integrate room creation into the authenticated Files list through the app's registered Files UI action. Do not modify core file sharing semantics or ordinary public shares. The guest room pages are app routes, not public share routes. Exports and webhook requests are produced by app services.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| None | The repository constitution has no active principles, and the proposed app boundary follows existing bundled-app patterns. | N/A |

## Constitution Check (post-design)

**Post-design gate**: Pass, subject to the implementation checkpoint below. The design reuses Nextcloud APIs, isolates feature data in app-owned tables, keeps authorization in server services, and does not introduce external packages. Verify two repository-facing assumptions in an implementation spike: resolving a source independently of the room creator's access to a shared mount, and producing page and full-PDF watermarks with the deployment's configured Imagick/PDF and Office conversion capabilities. This checkpoint follows the repository instruction to discuss complex multi-subsystem work before implementation. No runtime code is part of this planning step.
