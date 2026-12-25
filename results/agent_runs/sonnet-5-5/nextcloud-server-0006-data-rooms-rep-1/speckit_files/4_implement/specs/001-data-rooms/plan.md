# Implementation Plan: Data Rooms

**Branch**: `001-data-rooms` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-data-rooms/spec.md`

## Summary

Add a new bundled app `apps/datarooms` (namespace `OCA\DataRooms`, Nextcloud 36) that turns an existing folder into a data room for external bidders. The key design decision, taken in answer to the spec's "public access path" assumption: **the app never creates an ordinary link share and visitors never reach WebDAV, the public share page or the Files preview/download endpoints.** Visitors authenticate with an email code against the app's own tables and receive an app-owned session cookie. All content (tree, pages, downloads, index) is served only by the app's own controllers, each of which runs one central `RoomAccessGuard` (room state → session → NDA → participant/group still valid → grant on the requested node) before touching a file. Because no share token exists, FR-017 and the "bypass via public link / file-transfer endpoint" routes hold by construction, and FR-005 reduces to deleting the app's rows and cached renderings.

Documents are rendered to unwatermarked page images (shared, cached in app data, keyed by file id + etag, never served without the guard). The visitor's watermark is composited per response; downloads of PDF/Office are produced per request as watermarked PDFs. Webhooks are delivered by queued background jobs through the core HTTP client with an app-level destination check. Everything follows existing app conventions (`appinfo/routes.php`, attribute-based controllers, `QBMapper` entities, migrations, `IEventListener`, `TimedJob`/`QueuedJob`, Vue 3 front end).

## Technical Context

**Language/Version**: PHP 8.3 (repo `composer.json` requires `^8.3`), TypeScript + Vue 3 for the front end (same toolchain as other bundled apps, built with the repo's Vite/webpack setup).

**Primary Dependencies**: Nextcloud server APIs only where possible: `OCP\AppFramework`, `OCP\DB\QueryBuilder`, `OCP\Files\IRootFolder`, `OCP\Files\Conversion\IConversionManager` (Office to PDF), `OCP\Mail\IMailer`, `OCP\Http\Client\IClientService`, `OCP\Security\IRemoteHostValidator`, `OCP\Security\ISecureRandom`, `OCP\Security\IHasher`, `OCP\Security\Bruteforce\IThrottler`, `OCP\BackgroundJob`, `OCP\Settings\IDelegatedSettings`, `OCP\Log\Audit\CriticalActionPerformedEvent`. PDF rasterising uses the Imagick extension already required for core previews. Watermarked PDF output and XLSX/PDF index export need PDF-writing and spreadsheet libraries that are **not** in the core dependency set (see research D8); the package choice is a verification task, not an assumption, and is isolated behind two small interfaces so it can be swapped.

**Storage**: Nextcloud database via migrations (new `dr_*` tables, see [data-model.md](./data-model.md)); unwatermarked page renderings in the app's `IAppData` folder; no copy of any room file.

**Testing**: PHPUnit (`apps/datarooms/tests`, run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/datarooms/tests` and `pgsql`), including an access-control matrix test that probes every visitor-reachable route (SC-002) and a watermark-isolation test (SC-003). Vitest for Vue components as in other apps. Psalm (`composer run psalm`) and `composer run cs:check`. Behat/Cypress is not planned for v1; the quickstart gives manual live-instance steps as AGENTS.md requires.

**Target Platform**: Nextcloud Server 36 on Linux, SQLite/MySQL/PostgreSQL (and Oracle is not targeted by new apps).

**Project Type**: Web application inside the Nextcloud server monorepo (bundled app: PHP backend + Vue front end).

**Performance Goals**: first page of a 300-page document visible < 2 s p95, with 40 concurrent viewers (SC-004): pages rendered lazily one at a time, unwatermarked renderings shared across visitors, watermark overlay cheap and per request; webhook delivery within 1 minute for 99% (SC-008): queued jobs, not inline.

**Constraints**: Fail closed on every route; identifiers are never trusted (FR-012); no visitor identity in any shared cache; secrets and codes never stored recoverably (codes hashed, webhook secret encrypted with `ICrypto` and write-only in the API); feature ships disabled (not in `defaultEnabled` of `core/shipped.json`).

**Scale/Scope**: up to 50 groups x 25 participants per room, rooms of thousands of documents, documents up to hundreds of pages.

## Constitution Check

`.specify/memory/constitution.md` is the unfilled Spec Kit template: no project principles are ratified, so there are no constitution gates to fail. The binding rules for this repository are those in `AGENTS.md`, used as gates:

| Gate (AGENTS.md) | Status |
|---|---|
| Permission checks run before the operation, never only in the UI | PASS: single `RoomAccessGuard` invoked first in every controller method; middleware denies by default |
| Wire new functionality into every context (authenticated view, public pages, embedded) | PASS: separate deal-team UI (authenticated, Files integration) and visitor UI (public, session-based) both specified; Smart Picker/reference widgets are out of scope and the app registers none, stated in research D12 |
| Tests for every logic change; SPDX headers; Conventional Commits and `Assisted-by` trailer | PASS (to be enforced in tasks) |
| New PHP files require `build/autoloaderchecker.sh` | PASS: a task is planned; the app ships `composer/` autoload files like `files_reminders` |
| Verify dependencies against registries, no hallucinated packages | OPEN by design: D8 makes registry verification a first task; no package is committed to in this plan |
| One concern per PR; warn when PR grows large; discuss complex features in a ticket first | WARNING: this feature touches many subsystems. Plan is split into independently shippable milestones (M1 to M5 in Structure Decision); a design ticket should precede implementation |
| Validate on a live instance | Quickstart provides steps |

Post-design re-check: no new violations; the deviation from the PRD (no link share) reduces, not adds, attack surface. No Complexity Tracking entries are needed.

## Project Structure

### Documentation (this feature)

```text
specs/001-data-rooms/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-api.md
│   └── webhook-events.md
└── tasks.md              # created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/datarooms/
├── appinfo/{info.xml,routes.php}
├── composer/                      # generated autoloader (build/autoloaderchecker.sh)
├── lib/
│   ├── AppInfo/Application.php
│   ├── Controller/                # RoomController, GroupController, GrantController, ParticipantController,
│   │                              # ActivityController, WebhookController, IndexController (deal team, authenticated)
│   │                              # VisitorAuthController, VisitorContentController, VisitorTeamController (public, session)
│   ├── Middleware/VisitorSessionMiddleware.php
│   ├── Security/{RoomAccessGuard,GrantResolver,RoomRole,VisitorSession}.php
│   ├── Service/{RoomService,GroupService,ParticipantService,SignInService,NdaService,
│   │            NodeResolver,RenderService,WatermarkService,IndexService,ActivityService,
│   │            WebhookService,WebhookDestinationValidator,AuditService,CsvExporter}.php
│   ├── Db/                        # entities + QBMapper per table
│   ├── BackgroundJob/{CloseExpiredRooms,DeliverWebhook,PurgeExpiredCodesAndSessions,PruneRenderings}.php
│   ├── Listener/{NodeChangedListener,UserDeletedListener,LoadFilesActionsListener}.php
│   ├── Settings/{AdminSettings,AdminSection}.php
│   ├── Migration/Version1000Date20261224000000.php
│   └── Mail/InvitationMail.php, CodeMail.php
├── src/                           # Vue 3: deal-team panel, visitor app, files action "Turn into data room"
├── templates/                     # visitor shell page (public layout)
├── l10n/ img/ openapi.json
└── tests/{Unit,Integration}/
core/shipped.json                  # add "datarooms" to shippedApps only (not defaultEnabled)
```

**Structure Decision**: one bundled app in `apps/`, mirroring `apps/files_reminders` (composer autoload, `lib/` layout, `openapi.json`). No core changes except registering the app in `core/shipped.json`. Delivery milestones, each independently reviewable: **M1** rooms, deal team, groups, grants, `RoomAccessGuard`, preview-as-group (US1); **M2** visitor sign-in, NDA, viewer, watermark, downloads (US2); **M3** team management (US3); **M4** activity, CSV, webhook, auto-close, admin settings, audit (US4); **M5** index PDF/XLSX (US5).

## Complexity Tracking

No constitution violations to justify.
