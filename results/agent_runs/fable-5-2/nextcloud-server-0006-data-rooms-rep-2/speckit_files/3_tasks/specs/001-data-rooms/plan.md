# Implementation Plan: Data Rooms

**Branch**: `001-data-rooms` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-data-rooms/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Turn a folder into a data room: internal accounts form a deal team, external visitors are grouped into bidder groups, each group sees only the folders granted to it, visitors sign in with an email code and accept an NDA, documents are read as watermarked page images, every item has an index number, bidder leads manage their own team, and the deal team follows activity in the room and through a webhook.

Technical approach, from [research.md](./research.md):

- A new bundled app `apps/data_rooms`, disabled by default (PHP app framework back end, Vue 3 front end).
- **No share is created for a room.** Visitors reach content only through the app's own public controllers, which read files through the room owner's view after the request has been authorised. The platform's existing public link, preview, search and WebDAV routes therefore have nothing to serve for a room, and ordinary public links are untouched.
- **Authorisation in two middlewares that refuse by default**: one for the deal team (role from the team table per request), one for visitors (room state and deadline, owner's right to share, session, participant, bidder group and NDA version, all per request). The bidder group of a visitor request always comes from the session.
- **Unwatermarked page renderings in app data, watermark drawn per delivery** for the person receiving the page; downloads of PDF and Office documents are watermarked PDFs or fail.
- **Webhook delivery from a background job** with the destination checked at save, test and send time; internal destinations only when approved by the instance admin.
- Room administration and admin settings are written to the audit log through the platform's audit event.

## Technical Context

**Language/Version**: PHP 8.3 (`composer.json`: `^8.3`); TypeScript with Vue 3.5 for the front end; Node 24 for the build

**Primary Dependencies**: Nextcloud server 36 public API (`OCP\AppFramework`, `OCP\Files`, `OCP\Share\IManager`, `OCP\Security` hasher, crypto, secure random, brute-force and rate limiting, `OCP\Http\Client`, `OCP\BackgroundJob`, `OCP\Mail`, `OCP\Settings\IDelegatedSettings`, `OCP\Log\Audit\CriticalActionPerformedEvent`, `OCP\Notification`, `OCP\Collaboration\Collaborators\ISearch`); `@nextcloud/vue` 9, `@nextcloud/files`, Pinia; PHP extensions `imagick` (with Ghostscript) for rendering and `zip` for XLSX; LibreOffice or a conversion provider for Office documents. No new Composer or npm package.

**Storage**: The instance database through the app framework's migrations, entities and mappers (11 tables with prefix `dr_`, see [data-model.md](./data-model.md)); app config for instance settings; app data (`IAppData`) for unwatermarked page renderings; server-side session for the visitor session token

**Testing**: PHPUnit through `./autotest.sh sqlite apps/data_rooms` (unit and database tests); Vitest for front-end units (`*.spec.ts` next to the sources); Playwright under `tests/playwright/e2e/data_rooms`; Psalm; validation on a live instance following [quickstart.md](./quickstart.md)

**Target Platform**: Nextcloud server 36 on Linux with any supported database; current browsers for deal team and visitors

**Project Type**: Bundled Nextcloud app inside the server repository (web application: PHP back end and Vue front end in one app directory)

**Performance Goals**: First page of a 300-page document visible in under 2 seconds in 95% of openings (SC-006); views and downloads in Activity within 1 minute (SC-005); webhook events at a working receiver within 1 minute in 95% of cases (SC-012, requires background jobs to run at least every minute)

**Constraints**: Every access rule is enforced on the server for each request and takes effect on the next request (FR-020); responses must not differ between "not granted" and "does not exist", nor between invited and uninvited addresses; no original file, unwatermarked rendering or document text for *View* grants on any route; visitor requests never wait for webhook delivery; no change to the behaviour of ordinary public links (FR-074)

**Scale/Scope**: Up to 50 bidder groups per room and 25 participants per group by default (1,250 visitors per room); documents of several hundred pages; about 60 API routes, two front-end surfaces (room management for the deal team, room for visitors), an admin settings section and two Files integrations

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it contains placeholders and no ratified principle, so it defines no gate. Planner's decision, recorded here because nobody was available: the repository's binding contributor rules in `AGENTS.md` are used as the gates for this plan. Ratifying a constitution is a separate Spec Kit step and was not done here.

| Gate (from `AGENTS.md`) | Before research | After design |
|---|---|---|
| Use the repository's existing languages, structure and conventions; reuse existing helpers | Pass | Pass: bundled app laid out like `webhook_listeners` and `sharebymail`; platform services for hashing, encryption, rate limiting, HTTP, mail, audit, settings delegation |
| Permission checks run before the operation they guard, never only in the interface | Pass | Pass: both middlewares run before the controller and refuse methods without a declared rule ([research.md](./research.md) R5) |
| User-facing functionality is wired up in every context where it is used (authenticated view, public pages, embedded contexts) | Pass | Pass: Files action and sharing-tab section for accounts, own public page for visitors; no room content is offered to the Smart Picker, reference widgets or unified search, deliberately |
| Every logic change comes with tests; runtime behaviour is validated on a live instance | Pass | Pass: test layout below, scenarios in [quickstart.md](./quickstart.md) |
| Dependencies are verified against real registries | Pass | Pass: no new package; rendering uses PHP extensions and tools the platform already supports optionally |
| New files carry SPDX headers; new PHP files are followed by `build/autoloaderchecker.sh` | Pass | Pass: part of every delivery slice |
| Pull requests are focused; warn when a change approaches several thousand lines; open a ticket first for complex features | **Attention** | **Attention**: see below |
| Security findings are not filed as public issues | Pass | Pass |

**Attention, not a violation**: the feature is several thousand lines and touches sharing rights, public access, rendering and outgoing requests. Under `AGENTS.md` it needs (1) a ticket in which maintainers agree on the direction before code is written, in particular on R2 (no share object), R8 (image PDFs) and the unconfirmed departures from the PRD listed in the spec, and (2) delivery as a series of focused pull requests, proposed under "Delivery slices". Neither blocks planning.

No gate failed; nothing is marked NEEDS CLARIFICATION.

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
│   └── exports.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/data_rooms/
├── appinfo/info.xml                 # app metadata, background jobs, settings, commands
├── composer/                        # app autoloader (build/autoloaderchecker.sh)
├── img/                             # app icons
├── openapi.json                     # generated API description
├── templates/                       # page shells for the management page and the visitor page
├── lib/
│   ├── AppInfo/Application.php      # registers middlewares, listeners, setup check
│   ├── Attribute/                   # RequireRoomRole, BeforeSignIn, BeforeNda
│   ├── Middleware/                  # DealTeamMiddleware, VisitorMiddleware
│   ├── Controller/
│   │   ├── Room/                    # deal team: rooms, team, groups, grants, participants,
│   │   │                            #   content, pages, download, index, activity, webhook
│   │   ├── Visitor/                 # public: page, sign-in, NDA, content, pages, download,
│   │   │                            #   index, my team
│   │   ├── SettingsController.php   # Administration → Data rooms
│   │   └── PageController.php       # management page for accounts
│   ├── Db/                          # entities and mappers for the dr_ tables
│   ├── Migration/                   # schema
│   ├── Model/                       # Role, GrantLevel, RoomState, VisitorContext
│   ├── Service/
│   │   ├── RoomService.php, OwnershipService.php, SharingRightService.php
│   │   ├── TeamService.php, BidderGroupService.php, ParticipantService.php
│   │   ├── GrantResolver.php, VisitorTreeService.php, RoomContentService.php
│   │   ├── SignInService.php, VisitorSessionService.php, NdaService.php
│   │   ├── Render/                  # RenderService, WatermarkService, ImagePdfWriter
│   │   ├── IndexService.php, Export/ # XlsxWriter, IndexExporter, ActivityCsvExporter
│   │   ├── ActivityService.php, AuditService.php, MailService.php
│   │   └── Webhook/                 # WebhookDispatcher, WebhookDestinationGuard
│   ├── BackgroundJob/               # room state job, pre-render job, webhook delivery job, cleanup job
│   ├── Listener/                    # node created/moved/deleted/written, user deleted or disabled, share deleted
│   ├── Settings/                    # admin section and delegated settings
│   ├── SetupChecks/                 # rendering requirements, background job mode
│   └── Command/                     # usage counts
├── src/
│   ├── files-init.ts                # Files action "Turn into data room", sharing-tab section
│   ├── main-room.ts                 # management page: documents, bidder groups, participants,
│   │                                #   activity, integrations, settings
│   ├── main-visitor.ts              # visitor page: sign-in, NDA, home, viewer, my team
│   ├── settings-admin.ts            # Administration → Data rooms
│   ├── components/, views/, services/, store/
│   └── **/*.spec.ts                 # Vitest
└── tests/
    ├── Service/, Middleware/, Controller/, Db/, BackgroundJob/, Listener/
    └── Security/                    # permission matrix, visitor isolation, sign-in, webhook destinations

tests/playwright/e2e/data_rooms/     # one journey: create, grant, invite, sign in, read, close

# existing files that register the new bundled app
core/shipped.json                    # shippedApps only (not defaultEnabled)
vite.config.ts                       # entry points of the app
.gitignore, psalm.xml, REUSE.toml    # allow-list, static analysis, licence info for l10n and images
```

**Structure Decision**: One bundled app at `apps/data_rooms`, following the layout of `apps/webhook_listeners` (back end) and `apps/sharebymail` / `apps/files_reminders` (front end sources in `src`, built by the root `vite.config.ts`). No file of `files_sharing`, `dav` or core is modified apart from the registration files listed above; the sharing tab is extended through its existing extension point.

## Design notes that bind implementation

These follow from the spec's security requirements and must not be weakened when tasks are cut:

1. **A room never creates or modifies a share** (R2). If a later change wants to build on shares, FR-019 has to be proven again for every public route.
2. **Controllers under `Controller\Room` and `Controller\Visitor` are refused unless they declare their rule** (R5); a test enumerates the routes and fails for an undeclared one.
3. **Visitor identity, group and role come from the session row and the database on each request**; request parameters never select a group, and participants are looked up within the session's group (FR-034).
4. **The owner's right to share the folder is checked on every content request** and room content is limited to the room folder's own storage (R3).
5. **Base renderings carry no identity and are read only by the page and download controllers after authorisation; a page is never sent without the recipient's watermark**; failure to watermark is an error, not a fallback (R8).
6. **Not granted equals not existing** in status, body and timing-relevant work for visitors; listings and exports for visitors are produced by one service, also used by *Preview as bidder group* (R7, R10).
7. **Webhook destinations are checked by the app's own guard at save, test and each attempt, independent of the instance-wide local-address setting; redirects are off; the secret is write-only** (R12).
8. **Codes are stored hashed, the wrong-code counter is separate from the code, and the code request answers identically for every address** (R6).
9. **Exports write every value as text** (R10, R11).
10. **Secrets and codes never reach logs, audit entries, events or API responses** (R14).

## Delivery slices

Proposed split into pull requests, each with its tests, in dependency order. Every slice leaves the app disabled by default.

| Slice | Content | Stories |
|---|---|---|
| 1 | App skeleton and registration, schema, admin settings and delegation, audit service, `SharingRightService`, room creation and lifecycle, deal team, ownership handover and succession, Files action and sharing-tab section | US1, US9 |
| 2 | Bidder groups, grants, `GrantResolver`, deal-team tree, *Preview as bidder group*, participants and invitation mail | US2 |
| 3 | Visitor page: sign-in codes, throttling, session, team choice, NDA, `VisitorMiddleware`, visitor tree and search | US3 |
| 4 | Rendering, watermark, viewer for visitors and deal team, watermarked download, pre-render and cleanup jobs, setup check | US4 |
| 5 | *My team* for bidder leads | US5 |
| 6 | Index entries, reordering, index export as XLSX and PDF | US6 |
| 7 | Activity recording, heartbeat, Activity tab, CSV export, room state job for opening and closing | US7 |
| 8 | Webhook settings, destination guard, delivery job with retries, test event | US8 |

Slices 1 to 4 are the P1 stories and form the smallest usable room.

## Risks and open points

| Risk or open point | Effect | Handling |
|---|---|---|
| The spec's ten departures from the PRD and the planner's decisions in [research.md](./research.md) ("Decisions taken without confirmation") are unreviewed | Rework if the PRD's author or maintainers decide otherwise | Review in the ticket before slice 1 |
| The PRD's system design (sections 8 to 10) is not in the repository | The plan may differ from names and tables the PRD expects | Follow the spec; reconcile in review |
| Rendering depends on Imagick, Ghostscript and LibreOffice, which are optional on an instance and absent in the planning environment | Without them documents show as file cards; SC-006 is unmeasured | Setup check; measure on a live instance in slice 4 before committing to the page size and pre-render count |
| Watermarked downloads and the PDF index are image PDFs | No text search in downloaded copies | Product decision; a text-preserving variant needs a PDF library in `3rdparty` |
| Response-time floor for code requests | A mail server slower than the floor makes invited addresses distinguishable | Measure in quickstart scenario 3; fall back to queued sending with a job worker if needed |
| Webhook timing depends on how often background jobs run | SC-012 is not met with the default 5-minute cron | Setup check and admin documentation recommend a job worker |
| Per-request check of the owner's right and of grants adds file lookups to every page request | Latency under load | Request-scoped caches only; measure with 40 concurrent readers (SC-004 test set-up) |
| Team folders are provided by an app outside this repository | FR-001 for team folders cannot be tested here | Access through the owner's user folder is storage-agnostic; verify on an instance with the team folders app |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. The constitution defines no gates, and the `AGENTS.md` gates pass; the size of the feature is handled by the ticket and the delivery slices above.
