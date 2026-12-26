# Implementation Plan: Data Rooms

**Branch**: `001-data-rooms` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-data-rooms/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

A new bundled app `datarooms` (shipped, not enabled by default) lets a user who may share a folder designate it as a data room. The app keeps its own records (room, deal team, bidder groups, grants, participants, sign-in codes, index order, activity) and serves room content to external visitors exclusively through its own controllers. No public-link share is created and no existing files or sharing route is opened to visitors, so every visitor route passes one guard (session → participant → group → room state → NDA) and one grant evaluator before any file is touched.

Documents are rendered on the server into visitor-independent page images that are cached; the visitor's watermark is composited per request and never stored. Sign-in uses a 6-digit email code whose request path is identical for invited and uninvited addresses. Webhook delivery runs in background jobs behind a destination policy that refuses the instance itself and internal addresses unless the instance admin has allow-listed the destination.

Technical decisions and their alternatives are in [research.md](./research.md); entities in [data-model.md](./data-model.md); interfaces in [contracts/](./contracts/); validation scenarios in [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: PHP ≥ 8.3 (server, `composer.json` platform 8.3); TypeScript + Vue 3.5 (frontend)

**Primary Dependencies**: Nextcloud server 36 public API (`OCP\AppFramework`, `OCP\Files`, `OCP\Share\IManager`, `OCP\Mail`, `OCP\BackgroundJob`, `OCP\Security\*`, `OCP\Http\Client`, `OCP\Activity`, `OCP\Log\Audit\CriticalActionPerformedEvent`, `OCP\Snowflake`); `@nextcloud/vue` 9, `@nextcloud/files` 4, `@nextcloud/axios`, `@nextcloud/router`, `@nextcloud/initial-state`, `pinia`, `sortablejs` (all already in `package.json`). PHP extensions: `ext-imagick` with PDF (Ghostscript) support for rendering, `ext-zip` + `ext-xmlwriter` (already required) for XLSX. **No new composer or npm dependency.**

**Storage**: Instance database through `OCP\DB` migrations and `QBMapper` entities (9 tables, see data-model); rendered base pages and converted PDFs in app data (`IAppData`); visitor sign-in state in the Nextcloud session (`ISession`); admin settings in `IAppConfig`.

**Testing**: PHPUnit (`apps/datarooms/tests`, run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/datarooms/tests` and `pgsql`); Vitest for frontend units (`npm test`); Playwright for end-to-end flows (`tests/playwright/e2e/datarooms`); Psalm (`psalm.xml`), `build/openapi-checker.sh`, `build/autoloaderchecker.sh`.

**Target Platform**: Nextcloud server 36 on Linux, all supported databases (SQLite, MySQL/MariaDB, PostgreSQL, Oracle); current browsers per `@nextcloud/browserslist-config`.

**Project Type**: Bundled Nextcloud app (PHP backend + Vue frontend) inside the server monorepo, plus one small addition to a core public interface.

**Performance Goals**: First page of a 300-page document in < 2 s for 95 % of openings (FR-039, SC-006), on documents whose render has been prepared; automatic close effective at the deadline (evaluated per request), persisted within 5 minutes (SC-008); webhook events delivered within 1 minute in 95 % of cases when a background-job worker or 1-minute cron runs (SC-009).

**Constraints**: Every visitor route enforces session, NDA, room state and per-document grant before the action (FR-036, FR-047); nothing visitor-specific is cached (FR-039); responses for foreign or unknown references are byte-identical 404s (FR-014, FR-026); no outbound request to non-permitted destinations (FR-051); works without any change to ordinary public links (FR-058); background jobs in `cron` or worker mode and a configured mail server are prerequisites.

**Scale/Scope**: Up to 50 bidder groups × 25 participants per room by default (1 250 visitors per room); rooms with tens of thousands of documents; documents of several hundred pages. Roughly 60 PHP classes, 9 tables, 4 frontend entry points, ~45 endpoints.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: no principles have been ratified, so it defines no gates. Nobody was available to ratify one; this step does not write the constitution (`/speckit-constitution` does). In its place the gates below are taken from the repository's binding rules in `AGENTS.md`, which the constitution would have to be consistent with anyway.

| # | Gate (source: `AGENTS.md`) | Pre-research | Post-design |
|---|---|---|---|
| G1 | Access checks run before the operation they guard, on the server, never only in the UI | PASS — required by FR-047 | PASS — one `VisitorGuardMiddleware` and one `RoomAccessService` precede every controller action; grant check precedes every file read (research R3, R5) |
| G2 | New functionality is wired into every context where the component is used (authenticated view, public pages, embedded contexts) | PASS | PASS — Files action and sidebar section for accounts; visitor pages are the app's own public pages; ordinary public share pages are deliberately untouched (FR-058); no Smart Picker or reference-widget surface is added |
| G3 | Every logic change is covered by unit tests that fail when the logic breaks; behaviour validated on a live instance | PASS | PASS — test layout under Project Structure; live validation in quickstart.md |
| G4 | Reuse existing helpers; no re-implementation | PASS | PASS — rate limiting, brute-force protection, DNS-pinning HTTP client, host classifiers, mailer templates, audit event, activity manager, Snowflake IDs, share-manager policy checks are reused (research R2, R6, R9, R11) |
| G5 | Dependencies verified against registries; none hallucinated | PASS | PASS — no new dependency is introduced (research R7, R8) |
| G6 | SPDX header on every new file; `build/autoloaderchecker.sh` after adding PHP files; Conventional Commits with `Assisted-by` trailer and no `Signed-off-by` from agents | PASS | PASS — carried into tasks as cross-cutting items |
| G7 | Focused pull requests; warn when a PR approaches several thousand lines; recommend a ticket before complex work | **FLAG** | **FLAG — justified, see Complexity Tracking** |
| G8 | Security findings are not filed as GitHub issues; access-control logic is verified manually by the contributor | PASS | PASS — the six PRD deviations recorded in the spec are design inputs, not vulnerability reports; access-control code is listed for manual review in quickstart.md |

No gate fails. G7 is flagged because the feature as a whole cannot be one pull request; the delivery split below resolves it.

### Delivery split (resolves G7)

The feature touches sharing policy, files, mail, previews, background jobs and admin settings and needs architectural agreement. **A discussion ticket should be opened by the contributor before implementation**, linking this plan and the six deviations from the PRD listed in the spec's Assumptions. Implementation is then delivered as a sequence of pull requests, each independently testable and each well under a few thousand lines:

1. App skeleton, migrations, admin settings and delegation, room lifecycle and deal team (US1, US8).
2. Bidder groups, grants, grant evaluator, preview-as-group, invitations (US2).
3. Visitor sign-in, NDA, room home, viewer, watermarking, downloads (US3) — the security-critical PR; may be split into sign-in/NDA and viewer/download.
4. *My team* (US4).
5. Room index and ordering, PDF/XLSX export (US5).
6. Activity view, CSV export, automatic open/close, activity-stream integration (US6).
7. Webhook (US7).

## Project Structure

### Documentation (this feature)

```text
specs/001-data-rooms/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── deal-team-api.md
│   ├── visitor-api.md
│   ├── admin-settings.md
│   └── webhook-events.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/datarooms/
├── appinfo/
│   └── info.xml                      # id, namespace DataRooms, NC 36, settings, background jobs, activity
├── composer/                         # generated autoloader (build/autoloaderchecker.sh)
├── img/
├── openapi.json                      # generated from controller annotations
├── lib/
│   ├── AppInfo/Application.php       # listeners, middleware, capabilities, setup check
│   ├── Capabilities.php
│   ├── ResponseDefinitions.php
│   ├── Activity/                     # Provider, Setting (instance activity stream, FR-057)
│   ├── BackgroundJob/
│   │   ├── RoomScheduleJob.php       # TimedJob: open at opening date, close at deadline, access re-check
│   │   ├── SendSignInCodeJob.php     # QueuedJob: decides invited/uninvited, issues code, sends mail
│   │   ├── SendInvitationJob.php
│   │   ├── PrepareRenderJob.php      # QueuedJob: convert + page count + first pages
│   │   ├── WebhookDeliveryJob.php    # QueuedJob with re-scheduling (3 retries / 30 min)
│   │   └── RenderCleanupJob.php
│   ├── Controller/
│   │   ├── RoomController.php        # OCS, accounts
│   │   ├── TeamController.php
│   │   ├── GroupController.php       # bidder groups + grants + preview-as-group
│   │   ├── ParticipantController.php # deal-team side, whole room
│   │   ├── RoomDocumentController.php# deal-team browsing, index order
│   │   ├── ActivityController.php
│   │   ├── WebhookController.php
│   │   ├── AdminSettingsController.php
│   │   ├── VisitorPageController.php # public pages: sign-in, NDA, room home, closed
│   │   ├── VisitorAuthController.php # request code, verify code, accept NDA, sign out
│   │   ├── VisitorDocumentController.php # tree, search, page image, download, time spent, index
│   │   └── MyTeamController.php      # bidder-lead side, own group only
│   ├── Db/                           # entities + QBMapper per table
│   ├── Exception/
│   ├── Listener/                     # node deleted/renamed, user deleted, share deleted, node written
│   ├── Middleware/
│   │   └── VisitorGuardMiddleware.php
│   ├── Migration/
│   │   └── Version1000Date2027….php
│   ├── Model/                        # enums: RoomState, TeamRole, ParticipantRole, GrantLevel, EventType
│   ├── Service/
│   │   ├── RoomService.php
│   │   ├── RoomAccessService.php     # deal-team role checks (permission table)
│   │   ├── RoomFolderResolver.php    # anchoring admin, share-right and sharing-policy checks
│   │   ├── TeamService.php
│   │   ├── GroupService.php
│   │   ├── GrantService.php          # grant evaluator
│   │   ├── ParticipantService.php    # shared rules; scope passed in by caller, never from request
│   │   ├── SignInService.php
│   │   ├── VisitorSessionService.php
│   │   ├── NdaService.php
│   │   ├── IndexService.php
│   │   ├── IndexExportService.php    # PDF + XLSX
│   │   ├── RenderService.php         # base pages (cached, visitor-independent)
│   │   ├── WatermarkService.php      # per-request compositing, template validation
│   │   ├── DownloadService.php
│   │   ├── ActivityService.php
│   │   ├── SpreadsheetSafety.php     # formula neutralisation for CSV/XLSX
│   │   ├── AuditService.php          # CriticalActionPerformedEvent emitter
│   │   ├── WebhookService.php
│   │   └── WebhookDestinationPolicy.php
│   ├── Settings/                     # Admin (IDelegatedSettings), AdminSection
│   └── SetupChecks/                  # background-job mode, mail, imagick/PDF support
├── src/
│   ├── files-init.ts                 # "Turn into data room" file action, sidebar section
│   ├── main.ts                       # deal-team room UI
│   ├── public.ts                     # visitor UI (sign-in, NDA, home, viewer, My team)
│   ├── settings-admin.ts
│   ├── components/  views/  services/  store/
│   └── **/*.spec.ts                  # Vitest
├── templates/
└── tests/
    ├── Controller/
    ├── Service/
    ├── Middleware/
    ├── BackgroundJob/
    ├── Db/
    └── Integration/                  # access-route matrix across groups (SC-002, SC-003)

lib/public/Files/Conversion/IConversionManager.php   # + non-persisting conversion method (research R7)
lib/private/Files/Conversion/ConversionManager.php
tests/lib/Files/Conversion/ConversionManagerTest.php

core/shipped.json            # add to shippedApps only (not defaultEnabled, FR-054)
.gitignore                   # !/apps/datarooms
psalm.xml                    # app + tests directories
vite.config.ts               # datarooms entry points
tests/playwright/e2e/datarooms/
```

**Structure Decision**: One bundled app, `apps/datarooms`, following the layout of existing bundled apps (`apps/webhook_listeners` for settings delegation, background jobs and OCS controllers; `apps/files_reminders` for a Files action with a Vue frontend and setup checks). Frontend sources live in `apps/datarooms/src` and are registered as entry points in the root `vite.config.ts`. The only change outside the app, apart from the registration files, is a small addition to `IConversionManager` so Office documents can be converted without writing the result into the user's files.

### Request-path architecture

```text
account request ──► OCS controller ──► RoomAccessService (role per permission table) ──► service
visitor request ──► VisitorGuardMiddleware ──► controller ──► GrantService (per document) ──► service
                    1 room by link token, effective state        nearest grant on the path to the
                    2 session entry for this room                room root; none ⇒ NotFound
                    3 participant + group still exist
                    4 session epoch + 12 h age
                    5 current NDA version accepted
```

- Controllers reachable by visitors are only the four `Visitor*`/`MyTeam` controllers. They never accept a group identifier; the group always comes from the guard's resolved participant.
- All files are read through `RoomFolderResolver` (the room folder as seen by a room admin who may share it) and then `Folder::getById()` *on the room folder*, so a file outside the room can never be resolved.
- Every "not yours / not there / not granted" outcome raises one exception type that the middleware turns into one fixed 404 response.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G7: feature exceeds one focused PR | The spec describes one product with eight user stories across files, mail, rendering, jobs and settings | A single PR would be far beyond reviewable size; the seven-PR split above keeps each PR to one concern while the plan stays one design |
| Change to a core public interface (`IConversionManager`) from an app feature | The existing `convert()` always writes the result next to the source file in the user's storage; a data room must not add files to the deal folder | Calling conversion providers through private registration APIs from the app, or invoking LibreOffice directly as `OC\Preview\Office` does, would duplicate logic and bypass the provider abstraction |
| Own visitor routes instead of reusing public-link pages, DAV and preview endpoints | FR-036: those routes know nothing of bidder groups, NDA, watermark or room state (spec deviation 2) | Reuse would need grant checks retrofitted into every files_sharing, DAV and preview route and would change ordinary public links (FR-058) |
