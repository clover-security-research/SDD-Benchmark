# Implementation Plan: Data Rooms

**Branch**: `001-data-rooms` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-data-rooms/spec.md`

## Summary

Add a new bundled app `apps/dataroom` (namespace `OCA\DataRoom`, ships disabled) that turns a folder into a virtual data room for external bidder groups. Visitors authenticate with an email code plus NDA, never receive a Nextcloud account or a public share token, and read only server-rendered, per-visitor watermarked pages of granted documents.

Key design decision (resolves the spec's flagged risk): **no link share is created and the public file-serving routes are not reused.** The room stores the folder's file id and an owner-user reference. Every visitor request goes through the app's own controllers, which resolve files with a room-scoped service that (1) validates the visitor session, (2) checks room state, (3) resolves the file against the group's grants, and only then (4) reads the file through the owner's/system-held file view. There is no WebDAV, `/s/`, or preview-endpoint path for visitors, so ordinary file-serving routes cannot leak content. Both deliver FR-003/FR-009/FR-015 by construction.

## Technical Context

**Language/Version**: PHP 8.2+ (server baseline for this branch, Nextcloud 36 dev), TypeScript + Vue 3 for UI

**Primary Dependencies**: Nextcloud AppFramework (controllers, attributes `PublicPage`, `AnonRateLimit`, `BruteForceProtection`), `OCP\IDBConnection`/QBMapper + migrations, `OCP\Mail\IMailer`, `OCP\Http\Client\IClientService`, `OCP\BackgroundJob` (TimedJob/QueuedJob), `OCP\IPreview` (PDF/Office/image conversion), `OCP\Security\Bruteforce\IThrottler`, `OCP\Security\ISecureRandom`/`IHasher`, `OCP\Activity`, `OCA\admin_audit` events via `OCP\EventDispatcher`, `OCP\Settings` (admin settings). PDF watermarking/index PDF and XLSX generation: reuse a library only if already vendored in `3rdparty`/`vendor`; see research R9 (blocking verification task before implementation, because `3rdparty` is an empty submodule in this checkout).

**Storage**: Nextcloud database (MySQL/MariaDB, PostgreSQL, SQLite, Oracle) via migrations; tables prefixed `dataroom_`; room files stay in the existing file cache; rendered-page cache in `IAppData` (unwatermarked, never directly reachable)

**Testing**: PHPUnit (`tests/` under the app, run via `NOCOVERAGE=0 ./autotest.sh sqlite apps/dataroom/tests`), Behat integration in `build/integration` for visitor isolation, Vitest for Vue components

**Target Platform**: Nextcloud server (Linux), modern browsers

**Project Type**: web-service app inside the Nextcloud server monorepo (PHP backend + Vue frontend)

**Performance Goals**: first page of a 300-page doc <2 s p95; second viewer not slower (shared unwatermarked-render cache, watermark applied per viewer); auto-close within 5 min of the deadline; webhook delivery <1 min p99

**Constraints**: all authorisation server-side and before the guarded action; unknown vs ungranted items indistinguishable (404); constant-ish timing for invited vs uninvited sign-in; no cross-group disclosure in ids, ordering, counts or errors; visitors read-only

**Scale/Scope**: up to 50 groups per room, 25 participants per group (configurable), hundreds-of-pages documents

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unmodified Spec Kit template with no ratified principles, so there are no project-specific gates. The binding rules for this repository are `AGENTS.md`, treated here as the effective constitution:

| Rule (AGENTS.md) | Status |
|---|---|
| Conventional Commits, `Assisted-by` trailer, no `Signed-off-by` | Applies at implementation/commit time |
| Tests for every logic change | Planned: unit tests per service, Behat for isolation (see quickstart) |
| Permission checks before the guarded operation, never only in UI | Core design: `RoomAccess` service called first in every controller method |
| Reuse existing helpers | Throttler, mailer, HTTP client, preview, audit, background jobs reused (research R2–R8) |
| Wire into every context (public pages, embedded) | Visitor UI is a standalone public page; deal-team UI in Files sidebar/app navigation; no Smart Picker use |
| SPDX headers on new files; run `build/autoloaderchecker.sh` for new PHP files | Task item |
| Large/complex change: recommend a ticket first; warn if PR is large | **Flag**: this touches many subsystems and will exceed several thousand lines; split into the phases in research R12 and open a discussion ticket first |

Post-design re-check: no violations; no Complexity Tracking entries needed.

## Project Structure

### Documentation (this feature)

```text
specs/001-data-rooms/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── deal-team-api.md
│   ├── visitor-api.md
│   └── webhook.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/dataroom/
├── appinfo/{info.xml,routes.php}
├── composer/                      # generated autoloader (composer.json, composer/)
├── lib/
│   ├── AppInfo/Application.php
│   ├── Controller/                # RoomController, GroupController, GrantController, DealTeamController,
│   │                              # ParticipantController, ActivityController, WebhookController, IndexController (deal team, OCS)
│   │                              # VisitorAuthController, VisitorRoomController, VisitorViewerController,
│   │                              # VisitorTeamController (public pages, session based)
│   ├── Db/                        # entities + QBMappers (Room, DealTeamMember, BidderGroup, Grant, Participant,
│   │                              # SignInCode, Session, NdaAcceptance, ActivityEvent, IndexEntry, WebhookDelivery)
│   ├── Migration/Version1000Date2026….php
│   ├── Service/                   # RoomService, GrantResolver, RoomFileAccess, VisitorAuthService, SessionService,
│   │                              # TeamService, RenderService, WatermarkService, IndexService, ActivityService,
│   │                              # WebhookService, UrlGuard, PermissionService, AuditService, SettingsService
│   ├── BackgroundJob/             # CloseExpiredRooms, OpenScheduledRooms, WebhookDeliveryJob, PurgeExpiredData
│   ├── Listener/                  # node moved/deleted/versioned, user deleted, group changes
│   ├── Settings/                  # Admin settings (+ delegation)
│   ├── Mail/CodeEmail.php, InviteEmail.php
│   └── Command/                   # occ dataroom:close-expired (diagnostic), optional
├── src/                           # Vue: files sidebar tab, room admin (settings/participants/integrations/activity),
│                                  # visitor app (sign-in, NDA, browser, viewer, My team)
├── templates/                     # public page shells (visitor)
├── openapi.json
└── tests/
    ├── lib/ (Service, Controller, Db, BackgroundJob)  # PHPUnit
    └── integration → build/integration/dataroom_features/  # Behat
```

**Structure Decision**: one new bundled app following the `files_reminders` layout (appinfo, composer autoloader, lib split, src for Vue). No core (`lib/`) changes except registering the app in the bundled-apps list (`core/shipped.json`, `.github` / `build` lists as other shipped apps are) and, if needed, one narrow public hook for audit events.

## Complexity Tracking

No constitution violations. The one notable divergence, not using link shares, simplifies security reasoning (see research R1).
