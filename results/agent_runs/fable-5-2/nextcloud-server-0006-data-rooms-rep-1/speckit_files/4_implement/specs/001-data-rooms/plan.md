# Implementation Plan: Data Rooms

**Branch**: `001-data-rooms` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-data-rooms/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Turn a Nextcloud folder into a data room in place: a deal team of internal accounts invites bidder
groups of external people, grants folders per group as View or Download, and follows who opened
what. Visitors have no account; they sign in with an emailed code, accept the NDA, and read
documents as server-rendered page images that carry their own watermark.

Technical approach: a new bundled app `apps/datarooms`, shipped but not enabled by default, built
with the repository's PHP app framework and Vue 3 frontend. The app owns its tables, its public
routes and its visitor sessions. Three decisions shape the design (details in
[research.md](./research.md)):

1. **A room is not a share and has no public link** (R2). Visitors reach content only through the
   app's own routes, so the server's ordinary public-link pages, public WebDAV and preview
   endpoints cannot resolve a room token at all. This is how FR-017 is met without teaching each
   of those endpoints about groups, grants, watermarks and the NDA.
2. **Content is read through the room owner's own view, re-checked on every request** (R3, R4). A
   room can be opened only by someone who may share the folder with people outside the instance,
   never exposes more than its owner can read, and stops for visitors the moment the owner loses
   that standing.
3. **One gate and one resolver decide every visitor request from the database** (R7, R8).
   `VisitorGate` (session → participant → group → room open → NDA) and `GrantResolver` (nearest
   granted ancestor) are the only places where access is decided; nothing is cached in the session
   and nothing is filtered in the browser, so changes apply on the next request.

Un-watermarked page renderings are cached in app data and never served; the watermark is applied
per request for the requesting person (R10). The webhook validates its destination on save and
again at every delivery, never follows redirects, and accepts internal hosts only from an
admin-approved list (R14).

The spec lists eleven points where it departs from the PRD's design and asks for them to be
confirmed before planning. Nobody was available, so this plan follows the spec on all eleven; the
points a maintainer should still confirm are marked **Confirm** in research.md (R3, R5, R10, R12,
R16, R21).

## Technical Context

**Language/Version**: PHP 8.3+ (`composer.json` platform), TypeScript 5 with Vue 3.5 for the frontend

**Primary Dependencies**: Nextcloud server 36 public API (`OCP\AppFramework`, `OCP\Files`, `OCP\Share\IManager`, `OCP\Security\*`, `OCP\Http\Client`, `OCP\BackgroundJob`, `OCP\Mail`, `OCP\Notification`, `OCP\Settings`, `OCP\Log\Audit`); `@nextcloud/vue` 9, `@nextcloud/files` 4, Pinia 4, Vite 7. No new PHP or npm dependency (R21). Optional at runtime, as for existing previews: Imagick with Ghostscript, LibreOffice

**Storage**: the instance database through `QBMapper` entities and a migration (10 tables, [data-model.md](./data-model.md)); `IAppData` for un-watermarked page renderings; `IAppConfig` for instance settings

**Testing**: PHPUnit via `NOCOVERAGE=0 ./autotest.sh sqlite apps/datarooms`; Vitest 5 for Vue/TS; Playwright for end-to-end flows in `tests/playwright/e2e/datarooms`; Psalm and php-cs-fixer as configured in the repository; validation on a live instance per [quickstart.md](./quickstart.md)

**Target Platform**: Nextcloud server 36 on Linux, all databases the server supports; current browsers supported by the server frontend

**Project Type**: bundled Nextcloud server app (PHP backend with OCS and page controllers, Vue single-page frontends for the deal team and for visitors)

**Performance Goals**: first page of a document of up to 300 pages within 2 s for 95% of openings (FR-043); activity visible within 1 minute (SC-005); 99% of webhook events delivered within 5 minutes to a reachable endpoint, which requires system cron (SC-010, R14); room creation needs no file copy (SC-001)

**Constraints**: every access decision in the service layer before the operation (FR-017, FR-060, AGENTS.md); no visitor request served after the deadline (FR-012); no page or PDF without the requester's watermark (FR-039); identical behaviour for invited and non-invited addresses at sign-in (FR-024); no webhook traffic to unapproved internal hosts, no redirects (FR-053); visitor sessions end after 12 hours (FR-027); no change to `lib/public` or to ordinary public link sharing

**Scale/Scope**: up to 50 bidder groups per room and 25 participants per group by default (configurable); rooms with thousands of documents; 10 user stories, 60 functional requirements; about 20 visitor and 40 management endpoints; estimated well above the "several thousand lines" threshold of AGENTS.md, hence delivery in slices (below)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles and no
gates. The binding project rules are those in `AGENTS.md` (loaded through `CLAUDE.md`), so the
gates below are taken from there. Ratifying a constitution is a separate step
(`/speckit-constitution`) and is not done here.

| # | Gate (source: AGENTS.md) | Before research | After design | How the design meets it |
|---|---|---|---|---|
| G1 | Permission and access checks run before the operation they guard, in the service, never only in the UI | PASS | PASS | `RoomEligibilityService`, `RoomPermissionService`, `VisitorGate`, `GrantResolver` are called at the top of service methods; controllers and Vue code make no decisions (R3, R7, R16). Middleware rejects ungated visitor routes |
| G2 | Every logic change comes with behaviour tests that fail if the logic breaks | PASS | PASS | R20: access matrix, cross-group, sign-in indistinguishability, watermark identity, webhook destination, CSV escaping, public-endpoint refusal |
| G3 | Runtime behaviour is validated on a live instance, with steps for the contributor | PASS | PASS | [quickstart.md](./quickstart.md) |
| G4 | Reuse existing helpers instead of re-implementing them | PASS | PASS | Share rules from `IShareManager`; throttling from `IThrottler` and rate-limit attributes; `IHasher`, `ICrypto`, `ISecureRandom`; `IRemoteHostValidator` and `IClientService`; `IDelegatedSettings`; `CriticalActionPerformedEvent`; `IMailer` templates; `QBMapper` |
| G5 | Dependencies are verified against real registries; none hallucinated | PASS | PASS | No new dependency (R21). The `3rdparty` submodule is not checked out here, so nothing in it is assumed |
| G6 | New user-facing functionality is wired in every context of the affected component | PASS | PASS | Files action and indicator: authenticated Files view; deliberately absent on public share pages (R18). No new events for existing components |
| G7 | New files carry SPDX headers; new PHP files are followed by `build/autoloaderchecker.sh` | PASS | PASS | Listed as a task per slice; `apps/datarooms/composer` autoload files are generated, not hand-written |
| G8 | Conventional commits with `Assisted-by` trailer; no `Signed-off-by` by agents; no dead code or process comments | PASS | PASS | Applies to the implementation steps |
| G9 | Focused pull requests; warn when a change approaches several thousand lines | **FLAG** | **FLAG, mitigated** | The feature is far larger than one reviewable PR. Mitigation: delivery slices below, each a working, tested increment. See Complexity Tracking |
| G10 | Recommend a ticket before implementing a feature that spans subsystems or needs architectural decisions | **FLAG** | **FLAG, action for the contributor** | This feature qualifies (sharing rules, files, public access, rendering, mail, webhooks). The contributor should open a tracking ticket with this plan and the **Confirm** items before the first PR. Agents do not open it themselves |
| G11 | Security findings are not filed as public issues; access control logic is verified by a human | PASS | PASS | The PRD design weaknesses recorded in the spec are design input, not vulnerabilities in released code. The access model (R2 to R9, R14) must be reviewed by a maintainer |

No gate fails. G9 and G10 are flagged rather than failed because the plan contains their
mitigation; they are repeated in the completion report so the contributor sees them.

## Project Structure

### Documentation (this feature)

```text
specs/001-data-rooms/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── visitor-api.md       # public, no-account interface
│   ├── management-api.md    # OCS API for the deal team and instance settings
│   └── webhook-events.md    # outgoing activity webhook
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/datarooms/
├── appinfo/
│   └── info.xml                    # id, namespace DataRooms, NC 36, settings delegation, jobs, commands
├── composer/                       # generated app autoloader (build/autoloaderchecker.sh)
├── img/                            # app.svg, app-dark.svg
├── lib/
│   ├── AppInfo/Application.php     # listeners, middleware, notifier, capabilities, Sabre plugin
│   ├── Attribute/                  # VisitorSignedIn, VisitorNdaAccepted
│   ├── BackgroundJob/              # RoomScheduleJob (open/close), WebhookDeliveryJob, PreRenderJob, CleanupJob
│   ├── Command/                    # datarooms:list, datarooms:end
│   ├── Controller/
│   │   ├── RoomController.php          # rooms, state, owner, eligibility
│   │   ├── TeamController.php          # deal team
│   │   ├── GroupController.php         # bidder groups and grants
│   │   ├── ParticipantController.php
│   │   ├── DocumentController.php      # deal-team tree, viewer, order, index, preview as group
│   │   ├── ActivityController.php
│   │   ├── WebhookController.php
│   │   ├── SettingsController.php      # delegated instance settings
│   │   ├── PageController.php          # deal-team app page
│   │   ├── VisitorPageController.php   # sign-in, neutral pages, room home shell
│   │   ├── VisitorAuthController.php   # code request, verify, sign-out, NDA
│   │   ├── VisitorContentController.php# nodes, search, document, page image, download, index
│   │   └── VisitorTeamController.php   # My team
│   ├── Dav/DataRoomPropertiesPlugin.php
│   ├── Db/                         # entities and mappers for the tables in data-model.md
│   ├── Exception/
│   ├── Listener/                   # node deleted/moved/written, share deleted, user deleted/disabled, load Files scripts
│   ├── Middleware/VisitorGateMiddleware.php
│   ├── Migration/Version1000Date<timestamp>.php
│   ├── Model/                      # VisitorContext, WatermarkIdentity, IndexItem, enums (state, role, level)
│   ├── Notification/Notifier.php
│   ├── Service/
│   │   ├── RoomEligibilityService.php  # FR-002, FR-004
│   │   ├── RoomFolderResolver.php      # owner's view, owner validity, suspension (FR-003, FR-008)
│   │   ├── RoomPermissionService.php   # FR-060 for internal accounts
│   │   ├── RoomService.php             # create, edit, open, close, reopen, delete, ownership
│   │   ├── TeamService.php             # deal team
│   │   ├── GroupService.php · GrantService.php · GrantResolver.php
│   │   ├── ParticipantService.php      # admin side
│   │   ├── BidderTeamService.php       # lead side, confined to own group
│   │   ├── SignInService.php · SignInThrottle.php · VisitorGate.php · NdaService.php
│   │   ├── InvitationMailer.php
│   │   ├── RoomTreeService.php         # listing and search for a group or for the deal team
│   │   ├── IndexService.php · IndexExporter.php  # numbering, PDF and XLSX
│   │   ├── PageRenderer.php · WatermarkService.php · DownloadService.php · RenderCache.php
│   │   ├── ActivityService.php · CsvExporter.php
│   │   ├── WebhookService.php · WebhookDestinationValidator.php · WebhookSigner.php
│   │   ├── AuditService.php            # CriticalActionPerformedEvent for FR-059
│   │   └── SettingsService.php
│   ├── Settings/Admin.php · AdminSection.php
│   ├── Capabilities.php
│   └── ResponseDefinitions.php
├── src/
│   ├── init.ts                     # Files action "Turn into data room", folder indicator
│   ├── files-sidebar.ts            # "Data room" entry in the sharing sidebar
│   ├── main.ts                     # deal-team app
│   ├── public.ts                   # visitor app
│   ├── settings-admin.ts
│   ├── components/                 # shared: RoomViewer, DocumentTree, FileCard, IndexDownload
│   ├── views/                      # manage: RoomList, RoomDocuments, RoomGroups, RoomParticipants,
│   │                               #         RoomActivity, RoomIntegrations, RoomSettings
│   │                               # visitor: SignIn, Nda, RoomHome, MyTeam, RoomClosed
│   ├── services/                   # API clients for the two contracts
│   ├── store/                      # Pinia stores
│   └── **/*.spec.ts                # Vitest specs next to their sources
├── templates/                      # public-neutral.php, public.php, main.php, settings-admin.php
├── tests/
│   ├── Controller/                 # status codes, gates on every visitor route
│   ├── Service/                    # unit tests per service
│   ├── Integration/                # database-backed: access matrix, cascade delete, public endpoints refuse the token
│   └── Db/
├── openapi.json                    # generated
└── openapi.json.license

tests/playwright/e2e/datarooms/     # end-to-end flows from quickstart.md

Touched outside the app (wiring only):
core/shipped.json                   # add "datarooms" to shippedApps, not to defaultEnabled
.gitignore                          # !/apps/datarooms
vite.config.ts                      # datarooms entry points
psalm.xml                           # add <directory name="apps/datarooms"/>
openapi.json                        # regenerated aggregate, if the checker requires it
```

**Structure Decision**: one new bundled app under `apps/datarooms`, laid out like
`apps/files_reminders` and `apps/webhook_listeners` (`appinfo`, `lib` with `AppInfo`, `Controller`,
`Db`, `Service`, `Migration`, `BackgroundJob`, `Listener`, `Settings`; `src` for Vue/TypeScript;
`tests` for PHPUnit). Existing apps and `lib/` are not modified; the only edits outside the app are
the registration files listed above. Routes are declared with `#[ApiRoute]` and `#[FrontpageRoute]`
attributes on the controllers.

## Design overview

Details and alternatives are in research.md; this is the map from requirement groups to code.

| Requirement group | Where it is enforced | Research |
|---|---|---|
| Who may open a room; one room per folder (FR-001 to FR-004) | `RoomEligibilityService` before `RoomService::create()` | R3 |
| Never more than the owner can read; suspension (FR-003, FR-008) | `RoomFolderResolver` on every content read | R4 |
| Folder owner sees and can end the room (FR-005) | DAV property, sidebar entry, `RoomService::endByFolderAuthority()` | R5 |
| States, deadline (FR-007, FR-012) | `Room::isOpenAt()` in `VisitorGate`; `RoomScheduleJob` for visible transitions | R15 |
| Deal-team roles (FR-009, FR-010, FR-060) | `RoomPermissionService` at the top of each management service method | R16 |
| Grants and invisibility (FR-013 to FR-018, FR-020, FR-044) | `GrantService` (write), `GrantResolver` (read), common 404 | R7, R8 |
| Sign-in, lockout, indistinguishability (FR-021 to FR-025) | `SignInService`, `SignInThrottle`, rate-limit attributes | R6 |
| NDA and sessions (FR-026, FR-027) | `VisitorGate::requireAccepted()`; gate middleware | R7 |
| Bidder leads (FR-029 to FR-036) | `BidderTeamService` (own group from context), `ParticipantService` (admins) | R9 |
| Viewer, watermark, downloads, speed (FR-037 to FR-043) | `PageRenderer`, `RenderCache`, `WatermarkService`, `DownloadService`, `PreRenderJob` | R10, R11 |
| Index (FR-045, FR-046) | `IndexService`, `IndexExporter` | R12 |
| Activity (FR-047 to FR-050) | `ActivityService`, `CsvExporter`; nothing published outside the app | R13 |
| Webhook (FR-051 to FR-056) | `WebhookService`, `WebhookDestinationValidator`, `WebhookDeliveryJob` | R14 |
| Administration and audit (FR-057 to FR-059) | shipped disabled; `Settings\Admin` (delegated); `AuditService` | R1, R17 |
| Deletion (FR-011) | `RoomService::delete()`, `CleanupJob` | R19 |

### Delivery slices

Each slice is one pull request that leaves the app enabled-by-choice, working and tested. Slices 1
to 4 together are the P1 stories and form the minimum that may be shown to design partners;
nothing before slice 3 exposes content to external people.

| Slice | Content | Stories |
|---|---|---|
| 1 | App skeleton, registration, migration, instance settings with delegation and audit, room creation and eligibility, deal team, states, delete, Files action, folder indicator and owner controls | US1, US10 |
| 2 | Bidder groups, grants, `GrantResolver`, room tree for the deal team, preview as bidder group (listing only) | US2 |
| 3 | Participants and invitations, sign-in by code, throttling, sessions, NDA, `VisitorGate` and middleware, visitor room home with tree and search, access matrix tests | US3 (and the visitor half of US2) |
| 4 | Rendering, cache, watermark, viewer, downloads, pre-rendering; owner-validity suspension listeners | US4 |
| 5 | My team for bidder leads; Participants tab | US5 |
| 6 | Index numbers, reordering, PDF/XLSX index | US6 |
| 7 | Activity recording views, CSV export, time spent | US7 |
| 8 | Scheduled opening and closing, reopen, notifications | US8 |
| 9 | Webhook settings, validation, delivery with retries, test event | US9 |

Activity rows are written from slice 3 onwards by the services that perform the actions; slice 7
adds the reading side.

### Risks to watch

- **FR-043 for Office documents** depends on conversion having been done ahead of the first
  opening (R10). Measure early in slice 4; if the target is missed, show a "preparing" state for
  documents not yet converted and report it.
- **Image-based watermarked PDFs** are large and lose selectable text (R11). Accepted for this
  release; revisit when a PDF library can be verified (R21).
- **Team folders**: who "administers sharing" of a team folder is decided in an app outside this
  repository (R5). Needs a maintainer's confirmation.
- **Sign-in timing**: padding hides the invited/non-invited difference only while mail submission
  stays under the padding time (R6).
- **Instances without system cron** deliver webhooks and switch displayed room states late; access
  after the deadline is still refused (R14, R15).
- **Schedule**: beta 4 February 2027 and feature freeze 18 February 2027 leave about six weeks for
  nine slices. Slices 1 to 4 are the critical path; 5 to 9 can proceed in parallel after slice 3.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Feature exceeds the size of one focused pull request (G9) | The spec's ten stories form one product; P1 alone needs rooms, grants, sign-in and the watermarked viewer | Shipping it as one PR is unreviewable, especially its access control. It is cut into nine slices, each a working increment |
| Own token, session and access layer instead of an ordinary public link (R2) | FR-017: group, level, watermark, NDA and activity rules must hold on every route to room content | Reusing link shares and public-share authentication would let any signed-in visitor fetch originals through public pages, public WebDAV and previews |
| Own webhook delivery instead of `apps/webhook_listeners` (R14) | Per-room destinations set by non-admins, admin-approved internal hosts, retries with a visible failure state, test call with a bounded response | `webhook_listeners` registrations are instance-admin objects driven by generic server events; it has no destination approval, retry schedule or test call |
| Own page rendering instead of `IPreview` (R10) | Every page of a document is needed, and each delivery must carry the requester's watermark | `IPreview` renders the first page only and caches one result for all readers |
