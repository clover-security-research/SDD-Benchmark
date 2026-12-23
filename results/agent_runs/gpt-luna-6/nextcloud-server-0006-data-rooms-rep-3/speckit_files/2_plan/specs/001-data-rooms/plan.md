# Implementation Plan: Data Rooms

**Branch**: `001-data-rooms` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-data-rooms/spec.md`

## Summary

Add Data Rooms as a feature-disabled-by-default bundled Nextcloud app in `apps/data_rooms`. The app stores room configuration and visitor activity in app-owned tables while referencing existing files through Nextcloud file IDs; it never copies or moves source content. Authenticated app routes manage rooms, deal teams, bidder groups, grants, and settings. Separate public routes provide email-code sign-in, NDA acceptance, filtered room content, and visitor-specific document delivery. One shared server-side authorization service must gate every tree, search, viewer, download, index, and export request. Instance audit events use the public critical-action event; visitor activity and webhook deliveries have room-scoped persistence.

## Technical Context

**Language/Version**: PHP 8.3; TypeScript and Vue 3 for the app UI.

**Primary Dependencies**: Nextcloud AppFramework and public OCP APIs, including `IRootFolder`/`Node`, `IDBConnection`, `IUserSession`, `IConfig`, `IEventDispatcher`, `IJobList`, `IMailer`, and `IClientService`; existing Nextcloud Vue components and frontend packages. No new Composer or npm dependency is selected in this plan.

**Storage**: App-scoped database tables via Nextcloud migrations and query-builder mappers. Room files stay in their existing Nextcloud storage. Instance-wide settings use app configuration.

**Testing**: PHPUnit tests under the app's `tests/` tree, Vitest tests for Vue/TypeScript, and live-instance validation for file access, visitor sessions, mail, and scheduled transitions.

**Target Platform**: Nextcloud Server 36, PHP 8.3+, supported database backends, and the configured Nextcloud mail and file-preview environment.

**Project Type**: Bundled Nextcloud server app with PHP endpoints and a Vue frontend.

**Performance Goals**: Meet SC-003: at least 95% of first-page requests for the same 300-page supported document complete in under two seconds with 40 concurrent visitors. Apply authorization before file reads and avoid repeated full-tree scans for page requests.

**Constraints**: Feature is disabled by default. No source-file mutation or copying. Every visitor request revalidates room state, membership, current NDA acceptance, and grant. Search, trees, viewer, exports, and errors must not reveal other bidder groups or hidden nodes. Codes expire in 10 minutes, are one-use, and lock an address after five failures for 15 minutes; sessions expire within 12 hours and are revoked on membership or room-state changes. Maximum group count is at most 50. The repository has no in-tree general-purpose PDF or XLSX library; document conversion, per-page PDF watermarking, and PDF export require a supported configured provider decision before implementation. See [research.md](research.md).

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled placeholders and no ratified project principles. No project-specific constitutional gate can be evaluated from that file. This plan applies repository contribution requirements: keep the feature scoped to its own bundled app, enforce access control server-side before file operations, add behavior tests with implementation, validate runtime behavior on a live Nextcloud instance, and run `build/autoloaderchecker.sh` when adding PHP files.

**Pre-design gate**: Pass with the integration risks captured in `research.md`; no implementation is included in this planning step.

**Post-design gate**: Pass subject to maintainer alignment on the renderer/export provider and webhook destination policy before implementation. These decisions affect server-wide integration and are tracked as risks below, not as unresolved spec questions.

## Project Structure

### Documentation (this feature)

```text
specs/001-data-rooms/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── openapi.yaml
└── tasks.md                 # Created by the separate speckit-tasks step
```

### Source Code (repository root)

```text
apps/data_rooms/
├── appinfo/
│   ├── info.xml
│   └── routes.php
├── lib/
│   ├── AppInfo/Application.php
│   ├── Controller/           # Authenticated management and public visitor endpoints
│   ├── Db/                   # Entities and query-builder mappers
│   ├── Listener/             # Audit/event integration
│   ├── Migration/            # Versioned schema changes
│   ├── BackgroundJob/        # Scheduled room transitions and webhook retries
│   └── Service/              # Room policy, grants, visitor auth, delivery, index, activity
├── src/                      # Vue room management and visitor surfaces
└── tests/
    ├── Controller/
    ├── Db/
    ├── Service/
    ├── Migration/
    └── Integration/
```

**Structure Decision**: A standalone bundled app follows `apps/files_sharing` and `apps/files_external` conventions while keeping Data Rooms' schema, routes, and lifecycle independent of ordinary shares. It integrates with Nextcloud file nodes, mail, audit events, background jobs, and preview/viewer facilities through public APIs. It must not create ordinary share links as a substitute for bidder-group grants or change existing public-share behavior.

## Architecture and Security Decisions

- Persist source file and storage identifiers, never paths as authority. Resolve the source through Nextcloud's filesystem APIs and recheck current availability and room policy for every operation. Creation must reject an existing room root or any nested room root.
- Centralize exact-folder and inherited grant resolution in one access-policy service. Internal deal-team membership permits reading the full room tree; room downloads require an explicit bidder-group context with an effective `Download` grant. Visitors are restricted to their own group's grants. A more specific descendant grant overrides its ancestor; all output is pruned before it reaches the client. Return indistinguishable not-found responses for hidden content.
- Keep visitor authentication separate from `IUserSession`: store only code/session token hashes, set an HttpOnly same-site cookie, enforce both email-keyed lockout and Nextcloud brute-force throttling, and revalidate authorization on each request.
- Use `CriticalActionPerformedEvent` for FR-026 instance audit actions. Keep visitor events queryable in a room activity table; enqueue signed webhook deliveries from committed activity events and persist attempt/status details.
- Enforce date transitions in request-time policy as well as background jobs so delayed cron execution cannot leave a room open past its deadline. Reopening after an expired deadline requires setting a future deadline or clearing it. A room closure or membership change invalidates visitor sessions immediately.
- Use `OCPPreview` only for preview functionality it actually provides; it does not satisfy the complete-document watermark requirement. Add a narrow server-side document-renderer/converter adapter and choose a supported implementation/provider with maintainers before implementation. This checkout contains no general PDF processing or spreadsheet package. Do not add an unverified dependency or silently reduce the PDF/XLSX requirements.
- Treat the webhook destination as a server-side request boundary. Allow HTTP/HTTPS as specified and support internal CRM targets, but settle an administrator-controlled destination/egress policy and redirect behavior before implementation. Never forward stored webhook secrets to a redirected host.

## Risks and Maintainer Alignment

This feature crosses file storage and permission policy, external authentication, document rendering, mail, audit, administration, exports, and outbound HTTP. Repository guidance recommends a maintainer discussion ticket before implementation for changes of this size. The implementation should wait for agreement on the document renderer/conversion provider, PDF/XLSX export strategy, webhook destination policy, and retention behavior for room activity after deletion. This plan selects the app boundary and data/access model so that discussion can focus on those integration decisions.
