# Implementation Plan: Data Rooms

**Branch**: `001-data-rooms` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-data-rooms/spec.md`

## Summary

Ship a new bundled app `apps/dataroom` (namespace `OCA\DataRoom`, app id `dataroom`), disabled by default, that turns a folder into a virtual data room for outside bidders. The room is **not** implemented as a public link share. It has its own unauthenticated "visitor" surface (`/apps/dataroom/r/{roomToken}/…`) whose every request is authorised by one server-side gate (`VisitorAccessGuard`) that checks session, participant, room state and folder grant before any content is touched. Files are read server-side through the owner-of-record's user folder, so no `IShare` exists and no route can hand out original bytes (FR-013/FR-014). Pages are rendered as per-view watermarked images (Imagick/GD on top of the core preview and Office-conversion pipeline); only un-watermarked rendering work is cached, behind the same guard (FR-035). Deal-team features (rooms, groups, grants, index, activity, webhook, preview-as-group) are authenticated OCS/AppFramework endpoints with a Vue 3 UI integrated into Files (action "Turn into data room") and a room management page. Webhook delivery uses `IClientService` (SSRF guard) plus a background job with retries. Admin settings use `IDelegatedSettings`; changes are audited via `admin_audit`.

## Technical Context

**Language/Version**: PHP ^8.3 (server), TypeScript + Vue 3 (frontend, built with Vite like other apps)

**Primary Dependencies**: Nextcloud core OCP APIs only (AppFramework, `IRootFolder`, `IPreview`, `IClientService`, `IMailer`, `IJobList`/`QueuedJob`, `IDBConnection`/QBMapper, `ICrypto`, `ISecureRandom`, `ILimiter`/`IThrottler`, `IEventDispatcher`, `IDelegatedSettings`), `@nextcloud/vue`, `@nextcloud/files`. Imagick (already optional core dependency) for watermarking; GD fallback for images. PDF/XLSX index export: see research.md R-9 (no new third-party library unless one is already vendored).

**Storage**: Nextcloud database (migrations via `OCP\Migration\SimpleMigrationStep`, sqlite/mysql/pgsql/oracle compatible), app data folder for the shared un-watermarked render cache. No files are copied from the room folder.

**Testing**: PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite apps/dataroom/tests`), Behat integration scenarios under `build/integration` for the visitor surface, Vitest for frontend, Cypress/Playwright smoke per repo convention.

**Target Platform**: Nextcloud 36 server (`min-version=36`, `max-version=36`), Linux, apache/nginx + PHP-FPM.

**Project Type**: Bundled Nextcloud app (web service + Vue frontend).

**Performance Goals**: First page of a 300-page document < 2 s at p95 with 40 concurrent openers (SC-003); webhook delivery within 1 min at p95 (SC-008); no deal-team operation blocked on webhook.

**Constraints**: Deadline enforced at request time (not by cron); removal/close denies the next request (no cached authorisation beyond one request); enumeration-resistant sign-in (constant response/timing); visitor-facing identifiers non-enumerable (random tokens, never autoincrement ids).

**Scale/Scope**: ≤50 groups/room, ≤25 participants/group (configurable), rooms of arbitrary folder size.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled Spec Kit template and defines no principles, so there are no project-specific gates from it. The binding project rules come from `AGENTS.md` and are used as the gates instead:

| Gate (AGENTS.md) | Status | How the design satisfies it |
|---|---|---|
| Permission checks run before the operation, not only in UI | PASS | `VisitorAccessGuard` and `RoomPermissionService` run first in every controller method; UI is never the only check. |
| Wire functionality into every context (public pages, embeds) | PASS | Visitor surface is the public context; Files action plus room page are the authenticated contexts; Smart Picker/reference widgets deliberately not used (visitor content must not be referenceable) — recorded in research.md R-12. |
| Reuse existing helpers | PASS | `IClientService`, `ILimiter`, `IMailer`, `IPreview`, share-permission checks, `admin_audit` events reused; no bespoke SSRF or throttling code. |
| New PHP files → run `build/autoloaderchecker.sh`; SPDX headers | PLANNED | Task requirement; composer autoload files generated for the new app. |
| Tests for every logic change; live-instance validation | PLANNED | Test layout below; quickstart.md gives manual steps. |
| Focused PRs; warn when too large | **WARNING** | This feature is far larger than a single PR. Recommend opening a design ticket first and splitting delivery into the phases in research.md R-13 (P1 stories → P2 → P3). Flagged for the contributor. |
| Commit format / `Assisted-by` trailer; no `Signed-off-by` | PLANNED | Applies at implementation/commit time. |

Post-design re-check (after Phase 1): PASS, no violations; the PR-size warning stands and is not a design violation, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-data-rooms/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── visitor-api.md      # unauthenticated bidder surface
│   ├── management-api.md   # authenticated OCS deal-team/admin surface
│   └── webhook-events.md   # outbound webhook payloads and signature
└── tasks.md                # created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/dataroom/
├── appinfo/{info.xml,routes.php}
├── composer/ (autoload generated via build/autoloaderchecker.sh)
├── lib/
│   ├── AppInfo/Application.php
│   ├── Controller/        # RoomController, GroupController, GrantController, ParticipantController,
│   │                      # TeamController (leads), ActivityController, WebhookController,
│   │                      # VisitorAuthController, VisitorRoomController, VisitorDocumentController
│   ├── Db/                # Room, BidderGroup, Grant, DealTeamMember, Participant, SignInCode,
│   │                      # VisitorSession, NdaAcceptance, RoomEvent, IndexOrder, WebhookDelivery (+ Mappers)
│   ├── Service/           # RoomService, RoomStateService, GrantResolver, VisitorAccessGuard,
│   │                      # SignInService, NdaService, ParticipantService, IndexService, IndexExportService,
│   │                      # RenderService, WatermarkService, ActivityService, WebhookService,
│   │                      # CsvSanitizer, RoomFileAccess, MetricsService
│   ├── BackgroundJob/     # WebhookDeliveryJob (QueuedJob), RoomScheduleJob (TimedJob), CleanupJob (TimedJob)
│   ├── Listener/          # file moved/deleted/versioned, user deleted/disabled, audit forwarding
│   ├── Settings/          # Admin (IDelegatedSettings), AdminSection
│   ├── Migration/         # Version1000Date20261224000000
│   ├── Mail/              # code + invitation templates
│   └── Exception/
├── src/                   # Vue 3: files action, room admin page, visitor viewer, admin settings
├── templates/             # visitor shell page(s)
├── l10n/, img/, openapi.json
└── tests/{Unit,Integration}/
build/integration/dataroom_features/   # Behat: isolation, sign-in, NDA, close, lead scoping
core/shipped.json                      # add "dataroom" to shippedApps only (disabled by default)
```

**Structure Decision**: Single new bundled app following the layout of `apps/files_reminders` and `apps/webhook_listeners` (AppInfo/Controller/Db/Migration/Service/BackgroundJob/Settings, `src/` Vue, `tests/`). Core (`lib/`) is not modified, except `core/shipped.json` and unavoidable registration lists.

## Complexity Tracking

No constitution violations to justify.
