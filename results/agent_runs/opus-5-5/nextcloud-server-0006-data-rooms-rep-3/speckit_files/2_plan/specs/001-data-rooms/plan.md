# Implementation Plan: Data Rooms

**Branch**: `001-data-rooms` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-data-rooms/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Turn any Nextcloud folder into a virtual data room with a deal team, isolated bidder groups of
external email-identified visitors, per-folder View/Download grants, email-code sign-in with NDA
gate, a server-rendered watermarked viewer, a position-based room index, bidder self-service team
management, activity tracking and a signed activity webhook.

Technical approach: a new bundled, disabled-by-default app `apps/datarooms` (PHP 8.3, Nextcloud
AppFramework, Vue 3). It creates **no shares**: all access is served by the app's own controllers,
which resolve the room folder by file id through a *backing user* (room owner, falling back to
another room admin) who must keep read **and** share permission (research R2). Every visitor
request passes a `VisitorMiddleware` (session → participant → group → room open → NDA) and a
`GrantResolver` (nearest-ancestor grant of the caller's own group); everything else is an identical
404. Pages are rasterised once (Imagick/Ghostscript, Office via conversion) into an un-watermarked
`IAppData` cache keyed by etag, and the visitor's watermark is burned in with GD on every delivered
page. Activity is stored with snapshots, mirrored to the activity app for deal-team members, the
admin audit log via `CriticalActionPerformedEvent`, and to a per-room webhook delivered by queued
jobs through the core HTTP client's local-network policy.

## Technical Context

**Language/Version**: PHP 8.3+ (server `composer.json` requires `^8.3`); TypeScript + Vue 3.5 for the frontend

**Primary Dependencies**: Nextcloud OCP/AppFramework (36), `@nextcloud/vue` 9, `@nextcloud/files`,
`@nextcloud/l10n`, `@nextcloud/axios`, `@nextcloud/initial-state`; runtime: `ext-gd`, `ext-zip`
(required by server), `ext-imagick` + Ghostscript (PDF/Office rendering, setup check when missing),
LibreOffice or an `IConversionManager` provider (Office → PDF). No new composer or npm packages.

**Storage**: Server database via migrations (10 `dr_*` tables, see [data-model.md](./data-model.md));
`IAppData` for un-watermarked page renderings; `IAppConfig` for admin settings; distributed
`ICache` for the computed index.

**Testing**: PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite|pgsql apps/datarooms/tests`), Vitest
(`*.spec.ts` next to sources), Behat integration (`build/integration/datarooms_features`),
optional Playwright for viewer hardening.

**Target Platform**: Nextcloud server 36 on Linux (Apache/nginx + PHP-FPM), cron background jobs

**Project Type**: Bundled Nextcloud app inside the server monorepo (PHP backend + Vue frontend)

**Performance Goals**: first page of a prepared 300-page document < 2 s p95 (SC-006); room
creation < 2 min end to end (SC-001); access revocation effective on next request (SC-008);
99% webhook delivery within 30 min (SC-009).

**Constraints**: zero routes exposing ungranted content or originals under View (SC-002/003);
watermark only per delivery, never in shared cache (FR-030); no new 3rdparty dependency;
deadline close ≤ 5 min (cron); code request response time independent of invitation status
(padded floor 1500 ms).

**Scale/Scope**: ≤ 50 bidder groups/room (configurable), 25 participants/group default (instance
max 100), rooms of thousands of documents, documents up to several hundred pages; 4 design
partners in beta. 7 user stories, 49 FRs.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles). The
binding project rules are therefore taken from `AGENTS.md` / `CLAUDE.md`; each is a gate:

| Gate (AGENTS.md) | Status (pre-research) | Status (post-design) |
|---|---|---|
| Use existing languages, frameworks, helpers; no re-implementation of existing utilities | PASS — OCP security, HTTP client, mailer, activity, audit, jobs, AppFramework middleware reused | PASS — only genuinely missing pieces are new (multi-page renderer, minimal XLSX writer, CSV escaping); justified in research R7–R10 |
| Verify dependencies against registries; no hallucinated packages | PASS — no new packages | PASS |
| Permission checks run **before** the operation, on the server, never only in UI | PASS — middleware design (R15, R5) | PASS — contracts define middleware order; UI hiding is in addition |
| Wire feature into every context (authenticated, public pages, embedded) | PASS — Files action, app page, public visitor page, admin settings; no Smart Picker/reference provider (visitor content must not be embeddable — intentional, documented) | PASS |
| Every logic change has behaviour tests; regression tests for security rules | PASS — test strategy R17 | PASS — quickstart lists suites; security table below maps FRs to tests |
| SPDX headers on every new file; `build/autoloaderchecker.sh` after new PHP files | PASS (planned) | PASS |
| Conventional Commits with `Assisted-by` trailer, no `Signed-off-by` from agent | PASS (process) | PASS |
| Focused PRs; warn when approaching thousands of lines; recommend a ticket for complex features | **WARN** — feature spans many subsystems | **WARN, justified** — split into 7 PRs (research R18) behind a tracking issue; see Complexity Tracking |
| All user-facing text translatable; user input rendered as text | PASS — `t('datarooms', …)`, no `v-html`, `IL10N` for mails | PASS |
| Live-instance validation | PASS — [quickstart.md](./quickstart.md) | PASS |

No unjustified violations → proceed.

### Security-critical requirements → enforcement point → mandatory tests

| Requirement | Enforcement | Test (must fail without the rule) |
|---|---|---|
| FR-005/020/032 no shares, backing user share permission | `BackingNodeResolver` | unit: backing user without `PERMISSION_SHARE` → room unavailable; integration: no `oc_share` row after create |
| FR-011/047 not-granted = not-found | `GrantResolver`, `VisitorDocumentService` | unit: tree/search/page/download/index for ungranted & foreign file ids → same 404 |
| FR-010 nearest grant wins | `GrantResolver` | unit: Download parent / View child |
| FR-012/022 own-group confinement | `VisitorMiddleware`, `TeamService` | unit + behat: lead targets other group's participant id → 404, no change |
| FR-015/016/017 codes, lockout, uniform response | `SignInService` | unit: 6th attempt refused with correct code; uninvited → no mail, same body |
| FR-018/019 NDA gate & per-request recheck | `VisitorMiddleware` | unit: each failing precondition → denial |
| FR-030 un-watermarked cache only | `PageRenderer`, `Watermarker` | unit: cache writer never receives visitor data; two visitors get different overlays |
| FR-039 CSV injection | `CsvExporter` | unit: `=`,`+`,`-`,`@` prefixed |
| FR-043/044 webhook SSRF | `WebhookClient` | unit: local host refused unless allow-listed; redirects disabled; excerpt ≤ 1024 |
| FR-046 matrix | `PermissionMatrix`, `RoomPermissionMiddleware` | data-provider test over full matrix |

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
│   ├── webhook-events.md
│   └── admin-settings.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/datarooms/
├── appinfo/
│   └── info.xml                       # id datarooms, NC 36, settings, delegation, jobs, activity
├── composer/                          # app autoloader (generated, checked by autoloaderchecker.sh)
├── img/app.svg, app-dark.svg
├── openapi.json
├── templates/                         # main.php, visitor.php, settings-admin.php (mount points only)
├── lib/
│   ├── AppInfo/Application.php        # register middleware, listeners, setup check, activity
│   ├── Activity/{Provider,Setting}.php
│   ├── Attribute/{RequireRoomPermission,RequireVisitor}.php
│   ├── BackgroundJob/{RoomScheduleJob,PrepareDocumentJob,WebhookDeliveryJob,CleanupJob}.php
│   ├── Controller/
│   │   ├── RoomApiController.php      # rooms, owner, open/close
│   │   ├── MemberApiController.php
│   │   ├── GroupApiController.php     # groups, grants, preview-as-group
│   │   ├── ParticipantApiController.php
│   │   ├── DocumentController.php     # deal-team tree/order/pages/download/index
│   │   ├── ActivityApiController.php  # list + CSV
│   │   ├── WebhookApiController.php
│   │   ├── AdminSettingsController.php
│   │   ├── PageController.php         # authenticated app page
│   │   ├── VisitorPageController.php  # /r/{token} public page
│   │   ├── VisitorAuthController.php  # code, verify, signout, NDA
│   │   ├── VisitorApiController.php   # me, tree, search, documents, views, pages, download, index
│   │   └── TeamApiController.php      # My team (lead only)
│   ├── Db/                            # Room, Member, Nda, BidderGroup, Grant, Participant,
│   │                                  # SignInCode, VisitorSession, Position, RoomEvent + Mappers
│   ├── Exception/                     # NotFound, Forbidden, Conflict, RoomNotOpen …
│   ├── Listener/                      # NodeDeleted/NodeWritten, UserDeleted, LoadAdditionalScripts (Files)
│   ├── Middleware/{RoomPermissionMiddleware,VisitorMiddleware}.php
│   ├── Migration/Version1000Date2026121200000.php
│   ├── Model/{Permission,PermissionMatrix,GrantLevel,RoomState,VisitorContext}.php
│   ├── Service/
│   │   ├── RoomService.php            # create (FR-001/002), state, delete, ownership
│   │   ├── BackingNodeResolver.php    # backing user + share permission (R2)
│   │   ├── MemberService.php
│   │   ├── GroupService.php, GrantResolver.php
│   │   ├── ParticipantService.php, TeamService.php, InvitationMailer.php
│   │   ├── SignInService.php, VisitorSessionService.php, NdaService.php
│   │   ├── TreeService.php, IndexService.php, IndexExporter/{PdfIndexWriter,XlsxIndexWriter}.php
│   │   ├── Rendering/{DocumentConverter,PageRenderer,PageCache,Watermarker,WatermarkedPdfBuilder}.php
│   │   ├── ActivityService.php, CsvExporter.php
│   │   ├── WebhookService.php, WebhookClient.php
│   │   ├── AuditLogger.php            # CriticalActionPerformedEvent dispatch
│   │   └── SettingsService.php
│   ├── Settings/{Admin,AdminSection}.php
│   ├── SetupChecks/RenderingAvailable.php
│   └── ResponseDefinitions.php
├── src/
│   ├── files-init.ts                  # "Turn into data room" Files action
│   ├── main.ts, visitor.ts, settings-admin.ts
│   ├── views/                         # RoomList, RoomSettings, BidderGroups, GrantEditor, Participants,
│   │                                  # Activity, Integrations, VisitorSignIn, VisitorNda, VisitorHome,
│   │                                  # VisitorViewer, MyTeam, AdminSettings
│   ├── components/, services/ (axios clients), store/ (pinia), shared/ (logger, types)
│   └── **/*.spec.ts
└── tests/
    ├── Controller/, Middleware/, Service/, Service/Rendering/, Db/, BackgroundJob/
    └── fixtures/ (sample.pdf, sample.docx, sample.png)

build/integration/datarooms_features/   # Behat: room, grants, isolation, my-team, webhook
build/integration/features/bootstrap/DataRoomsContext.php
core/shipped.json                        # add "datarooms" to shippedApps (not defaultEnabled)
.gitignore                               # !/apps/datarooms
vite.config.ts                           # datarooms entry points
openapi.json                             # regenerated merged spec
```

**Structure Decision**: A self-contained bundled app following the layout of `apps/webhook_listeners`
and `apps/files_reminders` (AppFramework controllers with `#[ApiRoute]`/`#[FrontpageRoute]`,
QBMapper entities, `Migration/`, `Settings/` with delegation, `src/` built by the root
`vite.config.ts`). The only edits outside `apps/datarooms` are registration points (`core/shipped.json`,
`.gitignore`, `vite.config.ts`, root `openapi.json`, `build/integration`). No core (`lib/`) changes
are needed.

## Phase 0: Research — complete

See [research.md](./research.md). Key decisions: no shares, backing-user resolution (R2);
nearest-ancestor grants with navigation-only parents (R3); hashed codes + DB sessions + padded
uniform response (R5); NDA version table (R6); Imagick rasterisation with un-watermarked etag cache
and per-delivery GD watermark (R7); raster watermarked PDF downloads without new deps (R8);
etag-keyed computed index, XLSX via `ZipArchive` (R9); `dr_events` snapshots, audit via
`CriticalActionPerformedEvent` (R10); queued webhook with core SSRF policy and host allow-list
(R11); 60 s schedule job (R12); Vue 3 frontends (R13); editors reorder only (R14);
attribute-driven permission middleware (R15); PR split (R18). No `NEEDS CLARIFICATION` remains.

Additional defaults decided here: instance maximum participant limit per group = 100;
code-send rate limit = 3 per address per 15 min; viewer page widths 800/1600 px.

## Phase 1: Design — complete

- [data-model.md](./data-model.md): 10 tables, validation rules, room state machine.
- [contracts/deal-team-api.md](./contracts/deal-team-api.md): authenticated OCS + binary routes, role per route.
- [contracts/visitor-api.md](./contracts/visitor-api.md): public page, sign-in, content, *My team*, uniform error rules.
- [contracts/webhook-events.md](./contracts/webhook-events.md): payload, signature, retry, destination policy.
- [contracts/admin-settings.md](./contracts/admin-settings.md): admin section, delegation, defaults.
- [quickstart.md](./quickstart.md): automated suites and 16 live-instance scenarios + performance check.

Post-design Constitution Check: re-evaluated above — all gates PASS, PR-size gate WARN with
justification.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Feature exceeds one focused PR (AGENTS.md size rule) | The spec is one product feature with 49 FRs across sharing, rendering, auth, activity, webhooks | A single PR would be unreviewable; split into 7 stacked PRs (R18) behind a tracking issue opened for maintainer alignment before implementation |
| Own visitor session table instead of core sessions/link-share auth | Visitors have no accounts; revocation must apply on next request (FR-019) | `AuthPublicShareController` requires an `IShare`, which would expose standard public routes (FR-020/032) |
| Own multi-page renderer instead of core preview `Generator` | Need every page, fixed widths, and per-visitor watermark on delivery | Core previews render page 0 only and are served by `PublicPreviewController` without grant checks |
