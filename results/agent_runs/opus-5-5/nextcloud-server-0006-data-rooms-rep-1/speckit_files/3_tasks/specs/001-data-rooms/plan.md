# Implementation Plan: Data Rooms

**Branch**: `001-data-rooms` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-data-rooms/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Turn any folder a user may re-share into a virtual data room: a deal team (internal accounts with admin/editor/viewer roles) invites bidder groups of external visitors who sign in with an emailed 6-digit code, accept an NDA and read documents as server-rendered, per-visitor watermarked page images, with per-group View/Download grants, a numbered room index (PDF/XLSX), bidder-lead self-service, room activity with CSV export and a signed activity webhook.

Technical approach (see [research.md](./research.md)): a new bundled app `apps/data_rooms`, shipped disabled. **No link share or any other share is created** — every room request goes through the app's own controllers, which resolve the folder through the current room owner's view and require READ+SHARE on it at request time (R2). Visitors are not users: they use a DB-backed session checked on every request by a middleware that enforces room state, membership and NDA version (R3). Grants are resolved per request by nearest-ancestor lookup (R5). Pages are rasterised with Imagick (Office via `IConversionManager`), un-watermarked rasters are cached in app data and never served, and the watermark is composited per request (R6). Webhooks use the core HTTP client and its local-address protection with an admin-only override (R9).

## Technical Context

**Language/Version**: PHP 8.3+ (backend, per `composer.json`); TypeScript + Vue 3.5 with `@nextcloud/vue` 9, Pinia (frontend, per root `package.json`)

**Primary Dependencies**: Nextcloud AppFramework/OCP 36 (`IRootFolder`, `IAppData`, `IConversionManager`, `IClientService`, `IRemoteHostValidator`, `IThrottler`, `ISecureRandom`, `ICrypto`, `IMailer`, `IJobList`, `IAppConfig`, `IDelegatedSettings`, `CriticalActionPerformedEvent`, `ISetupCheck`), PHP `imagick` extension with Ghostscript (optional at install, required for rendering), PHP `zip` extension (XLSX), `@nextcloud/files` (file action), `@nextcloud/axios`, `@nextcloud/router`, `@nextcloud/initial-state`, `@nextcloud/l10n`. **No new third-party packages.**

**Storage**: Nextcloud database via `OCP\DB` migrations and `QBMapper` (11 tables, see [data-model.md](./data-model.md)); `IAppConfig` for admin settings; `IAppData` for un-watermarked page raster cache; folder files untouched

**Testing**: PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite|pgsql apps/data_rooms/tests`), Behat integration suite `build/integration/data_rooms_features/`, Vitest for frontend, Psalm, `build/autoloaderchecker.sh`, `build/openapi-checker.sh`

**Target Platform**: Nextcloud server 36 on Linux (all supported DBs: SQLite, MySQL/MariaDB, PostgreSQL, Oracle); modern browsers

**Project Type**: Web application — bundled Nextcloud app (PHP backend + Vue frontend) inside the server monorepo

**Performance Goals**: First page of a previously opened 300-page document < 2 s at p95 (SC-002) — cache hit + watermark composite target ≤ 300 ms server time; tree/listing endpoints < 500 ms for rooms with ≤ 5 000 nodes; room creation in < 2 min user time (SC-001)

**Constraints**: Zero unauthorized exposure on any route (SC-003); per-request revocation (FR-017); constant-shape responses for sign-in (FR-015); no unwatermarked bytes or other visitors' watermarks served to visitors (FR-026); outbound requests obey instance SSRF policy (FR-036); no change to ordinary sharing (FR-043); Oracle identifier length limits

**Scale/Scope**: ≤ 50 bidder groups/room, ≤ 25 participants/group by default (≈ 1 250 visitors/room), rooms of a few thousand documents, documents up to several hundred pages; 8 user stories, 43 FRs

All former unknowns (rendering stack, export formats without libraries, visitor session model, SSRF handling, deal-team Files access) are resolved in [research.md](./research.md); none remain open.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The binding project rules are those in `AGENTS.md` (and the Nextcloud contribution guidelines it references); they are used as the gates below.

| Gate (source: AGENTS.md) | Pre-research | Post-design | Evidence |
|---|---|---|---|
| Use existing languages, frameworks, structure, helpers | PASS | PASS | Bundled app layout like `files_reminders`/`webhook_listeners`; reuses OCP services (R1, R4, R6, R9, R11); no new dependencies (R7) |
| Permission checks run on the server **before** the guarded operation, not only in UI | PASS | PASS | Role check first in every deal-team endpoint; `VisitorSessionMiddleware` before controllers; grant check before render/stream ([contracts](./contracts/)) |
| Wire functionality into every context the component is used (default view, public pages, Smart Picker/reference widgets) | PASS (justified) | PASS (justified) | Default view: Files action + room SPA; public: visitor pages. Smart Picker/reference widgets intentionally **not** wired: room content must not be resolvable by generic providers (FR-010) — see R13 |
| Every logic change has behaviour tests | PASS | PASS | Test plan in R14 and Project Structure; isolation matrix as Behat suite |
| Validate on a live instance + give contributor test steps | PASS | PASS | [quickstart.md](./quickstart.md) |
| New PHP files → run `build/autoloaderchecker.sh`; SPDX headers on new files | PASS | PASS | Listed in quickstart automated checks; tasks must add headers |
| Focused, scoped PRs; warn when PR approaches several thousand lines; open a ticket first for complex features | **WARN** | **WARN** | Feature will be several thousand lines across backend, frontend and tests. Recommendation recorded in *Delivery and PR split* below; contributor should open a discussion ticket before implementation |
| Security reports go to HackerOne, not GitHub | N/A | N/A | No vulnerability in existing code identified |
| Commits: Conventional Commits, `Assisted-by` trailer, no agent `Signed-off-by` | N/A for planning | N/A | Applies during implementation |

Result: no unjustified violations; one process warning (PR size) carried into delivery planning.

## Project Structure

### Documentation (this feature)

```text
specs/001-data-rooms/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── deal-team-ocs-api.md
│   ├── visitor-api.md
│   ├── webhook-events.md
│   └── admin-and-files-integration.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/data_rooms/
├── appinfo/
│   ├── info.xml                     # id data_rooms, namespace DataRooms, nextcloud 36, background jobs, settings
│   └── routes.php                   # frontpage routes for visitor pages (`/r/{roomToken}`) and SPA
├── composer/                        # autoloader (generated like other bundled apps)
├── img/app.svg, app-dark.svg
├── lib/
│   ├── AppInfo/Application.php      # registers middleware, listeners, setup check
│   ├── BackgroundJob/
│   │   ├── RoomStateJob.php         # open/close by date, every 5 min (R10)
│   │   ├── WebhookDeliveryJob.php   # outbox with retries (R9)
│   │   ├── SendCodeJob.php          # queued sign-in code mail (R4)
│   │   ├── SendInvitationJob.php
│   │   ├── PrerenderPagesJob.php    # warm un-watermarked raster cache (R6)
│   │   └── CleanupJob.php           # expired codes/sessions, stale page caches
│   ├── Controller/
│   │   ├── RoomApiController.php            # rooms, NDA, state, owner
│   │   ├── MemberApiController.php          # deal team
│   │   ├── GroupApiController.php           # bidder groups, grants, preview
│   │   ├── ParticipantApiController.php     # deal-team side participants
│   │   ├── ContentApiController.php         # deal-team tree/order/pages/download/index
│   │   ├── ActivityApiController.php        # list + CSV
│   │   ├── WebhookApiController.php         # config + test
│   │   ├── AdminSettingsApiController.php
│   │   ├── PageController.php               # deal-team SPA
│   │   ├── VisitorPageController.php        # public pages (sign-in/NDA/home/closed)
│   │   ├── VisitorAuthController.php        # code request/verify, NDA, signout
│   │   ├── VisitorContentController.php     # tree, search, index, views, pages, download
│   │   └── VisitorTeamController.php        # My team (leads)
│   ├── Db/                          # Entities + QBMappers: Room, Member, BidderGroup, Grant, Participant,
│   │                                #   SigninCode, SigninFailure, VisitorSession, IndexOrder, RoomEvent, Delivery
│   ├── Exception/
│   ├── Listener/
│   │   ├── LoadFilesScriptsListener.php     # Files action + initial state
│   │   ├── NodeChangedListener.php          # invalidate page cache on write/delete (FR-029)
│   │   └── UserDeletedListener.php          # deal-team cleanup; room remains (FR-007)
│   ├── Middleware/VisitorSessionMiddleware.php
│   ├── Migration/Version1000Date20261212000000.php
│   ├── Model/                       # value objects: Role, GrantLevel, RoomState, VisitorContext, IndexEntry
│   ├── Service/
│   │   ├── RoomService.php                  # creation rules FR-001..007, transitions
│   │   ├── RoomAccessService.php            # folder resolution via owner + SHARE check, effective state, role checks
│   │   ├── GrantService.php                 # nearest-ancestor resolution, visible-tree filtering
│   │   ├── ParticipantService.php           # invites, limits, lead scoping FR-019..023
│   │   ├── SigninService.php                # codes, HMAC, lockout, rate limits, sessions
│   │   ├── IndexService.php                 # numbering + ordering
│   │   ├── IndexExporter/{XlsxWriter,PdfWriter}.php
│   │   ├── RenderService.php                # Imagick rasterisation, Office conversion, app-data cache
│   │   ├── WatermarkService.php             # template fill + compositing; only consumer of raw rasters
│   │   ├── DownloadService.php              # watermarked PDF assembly / original stream
│   │   ├── ActivityService.php              # events, CSV
│   │   ├── WebhookService.php               # URL validation, signing, enqueue, test
│   │   ├── AuditService.php                 # CriticalActionPerformedEvent dispatch
│   │   └── ConfigService.php                # typed IAppConfig access
│   ├── Settings/{Admin.php, AdminSection.php}
│   ├── SetupChecks/RenderingSupport.php
│   └── ResponseDefinitions.php      # OpenAPI psalm types
├── openapi.json                     # generated
├── src/
│   ├── files-init.ts                # Files action "Turn into data room"
│   ├── main.ts                      # deal-team SPA (rooms, settings, deal team, groups/grants, participants, activity, integrations)
│   ├── visitor.ts                   # public visitor app (sign-in, NDA, home, viewer, My team)
│   ├── settings-admin.ts
│   ├── components/ views/ store/ services/
│   └── __tests__/                   # Vitest
├── templates/                       # PHP templates mounting the Vue apps
└── tests/
    ├── Controller/                  # incl. authorization matrix per endpoint
    ├── Middleware/VisitorSessionMiddlewareTest.php
    ├── Service/                     # GrantService, SigninService, ParticipantService, IndexService,
    │                                #   WatermarkService, WebhookService, RoomService ...
    └── Db/                          # @group DB mapper tests

build/integration/data_rooms_features/  # Behat: sign-in, isolation matrix (SC-003), lead scoping, closing
build/integration/config/behat.yml      # + data_rooms suite
core/shipped.json                       # add "data_rooms" to shippedApps only (not defaultEnabled)
vite.config.ts                          # add data_rooms entries (files-init, main, visitor, settings-admin)
.gitignore / REUSE.toml                 # only if required for new paths (e.g. composer dir pattern)
```

**Structure Decision**: Single new bundled app `apps/data_rooms` following the existing bundled-app layout (`appinfo/`, `lib/` by type, `src/` Vue, `tests/` PHPUnit) with frontend built by the root `vite.config.ts`, plus a Behat suite under `build/integration/`. The only files touched outside the app are `core/shipped.json`, `vite.config.ts`, and Behat configuration; `files_sharing`, DAV and core preview code are not modified (FR-043).

## Key Design Decisions (summary)

| Concern | Decision | Ref |
|---|---|---|
| Exposure of folder | No share object; app controllers only; owner view + SHARE check per request; unavailable if lost | R2 |
| Visitor auth | Code → DB session in `ISession`; middleware re-checks room/participant/group/NDA/12 h each request | R3 |
| Enumeration | Uniform 200 for code requests; mail via queued job; lockout keyed by address hash for any address; silent per-address limit | R4 |
| Grants | Nearest-ancestor wins; request-time; refusals = 404 identical to non-existent | R5 |
| Watermark isolation | Raw rasters in app data never served; composite per request; `no-store` | R6 |
| Index | Positions over all siblings → stable numbers; filtered per group; own XLSX/PDF writers | R7 |
| Activity | Own `dr_events` table; deal team only | R8 |
| Webhook | Outbox + job; core client SSRF policy; admin-only internal override; HMAC-SHA256 with timestamp | R9 |
| Scheduling | 5-min job + request-time deadline evaluation | R10 |
| Admin & audit | `IDelegatedSettings`; `CriticalActionPerformedEvent` | R11 |

## Delivery and PR split

The full feature will exceed several thousand changed lines. Per AGENTS.md, the contributor should open a discussion ticket first and deliver in focused PRs, each with its tests:

1. **App skeleton, data model, admin settings, room + deal-team API** (US1, US8) — app shipped disabled.
2. **Bidder groups, grants, visitor sign-in/session/NDA, visitor tree/search** (US2, US3) — including the Behat isolation suite.
3. **Rendering, watermark viewer, downloads** (US4).
4. **My team** (US5) and **room index + exports** (US6).
5. **Activity, CSV, webhook, scheduling** (US7).
6. **Files action and deal-team/visitor frontends** may accompany each backend PR or follow per story.

Each PR keeps visitors unable to reach content until the gates it depends on exist (e.g. no content endpoint ships before the session middleware and grant checks).

## Risks

- **Imagick/Ghostscript availability and security**: rendering depends on them; mitigated by setup check, file card fallback, explicit format prefixes, resource limits.
- **Large watermarked downloads**: image-only PDFs of several hundred pages are large and slow to assemble; mitigated by reusing cached rasters, streaming output, and PHP time-limit extension for this route; revisit if beta feedback requires vector stamping.
- **Cron dependency**: open/close events within 5 min need system cron; access is still cut off at the deadline by request-time evaluation.
- **Sequential file ids**: visible to visitors for granted documents only; existence of other ids is not observable because all refusals are 404.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Own minimal XLSX and PDF writers instead of a library | FR-031 requires PDF and XLSX index exports | No such library in `3rdparty`; adding one requires a separate `3rdparty` change and review |
| Separate visitor session/auth layer (not Nextcloud users, not link shares) | FR-017/FR-018/FR-010 require per-request revocation and no generic route access | Link share + password-like session would expose public DAV/preview routes; guest accounts would expose Files/DAV |
| `409 email_unavailable` on lead invites reveals that an address is already in *some* group of the room | FR-023 forbids one address in two groups; the lead must get feedback | Silently ignoring the invite would confuse leads; the response names no group and reveals nothing else (FR-011 satisfied for group existence, names, counts) |
| Smart Picker / reference widgets not wired | AGENTS.md asks to wire all contexts | Exposing room content to generic reference providers would violate FR-010 |
| PR size above several thousand lines overall | Feature scope (8 stories) | Mitigated by the PR split above |
