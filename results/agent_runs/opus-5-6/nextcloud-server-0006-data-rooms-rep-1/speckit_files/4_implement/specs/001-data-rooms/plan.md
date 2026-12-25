# Implementation Plan: Data Rooms

**Branch**: `001-data-rooms` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-data-rooms/spec.md`

## Summary

Data Rooms becomes a new bundled app, `apps/data_rooms`, shipped disabled. A room is a record that points at an existing folder; files are never copied. External visitors sign in with an emailed code, accept the NDA and read documents as page images. The deal team works with normal Nextcloud accounts.

Four decisions shape the design ([research.md](./research.md)):

1. **No public link behind a room.** The room has its own token and no `oc_share` row, so existing public pages, DAV, previews and share APIs cannot reach it (R2).
2. **One gate for all content.** Every read by visitors, deal team and group preview goes through `RoomContentService`, which evaluates current state and grants per request. Controllers without a declared access rule are refused (R7).
3. **Only unmarked pages are reused; the watermark is drawn per delivery** and never stored (R13, R14).
4. **Webhooks use their own guarded client** that checks and pins the address of every hop, independent of instance-wide relaxations (R18).

## Technical Context

**Language/Version**: PHP 8.3 to 8.6 (CI range); TypeScript with Vue 3, Node 24

**Primary Dependencies**: Nextcloud public API (`OCP`: files, app data, mail, HTTP client, background jobs, notifications, settings, audit event); bundled `deepdiver/zipstreamer`; `@nextcloud/vue` 9, `@nextcloud/files` 4, `marked`, `dompurify`. No new Composer or npm dependency.

**Storage**: Instance database (SQLite, MySQL/MariaDB, PostgreSQL, Oracle) through `IDBConnection` and `QBMapper`; unmarked page images in app data; distributed cache for the folder tree, optional

**Testing**: PHPUnit (`autotest.sh`), Behat (`build/integration`), Vitest, Playwright (`tests/playwright`)

**Target Platform**: Nextcloud 36 server on Linux; browsers of `@nextcloud/browserslist-config`

**Server needs**: Imagick with PDF support, Ghostscript, GD with FreeType, LibreOffice or a conversion app for Office files, outgoing mail. A setup check reports missing parts.

**Project Type**: Web application (bundled server app with PHP backend and Vue frontend)

**Performance Goals**: First page under 2 s in 95% of openings of a 300-page document, also with 40 parallel readers; events in Activity within 1 minute (written synchronously); 99% of webhook events within 5 minutes

**Constraints**: Access ends on the next request; no unmarked PDF or Office page leaves the server; no answer differs between hidden and non-existing content, or between invited and other addresses; no change to ordinary link sharing

**Scale/Scope**: 50 groups per room, 25 participants per group, thousands of documents per room; about 70 endpoints, 14 tables, 4 frontend entries

**Schedule**: Design-partner beta 4 February 2027, feature freeze 18 February 2027

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no principles. The binding rules of `AGENTS.md` serve as gates instead.

| Gate (AGENTS.md) | Before research | After design |
|---|---|---|
| Access checks run before the guarded operation, on the server | Pass | Pass: middlewares with default deny, `RoomContentService` (R7) |
| Every logic change has tests that fail without it; runtime behaviour checked on a live instance | Pass | Pass: test plan below, [quickstart.md](./quickstart.md) |
| Reuse existing helpers | Pass | Pass: OCP services; own renderer only because core previews stop at page one (R13) |
| No unverified dependencies | Pass | Pass: none added; `zipstreamer` checked in the pinned `3rdparty` |
| License headers, Conventional Commits, `Assisted-by` trailer, no `Signed-off-by` by agents | Pass | Pass: applies to implementation |
| New PHP files: run `build/autoloaderchecker.sh` | Pass | Pass: part of each slice |
| Works in every context where the component is used | Pass | Pass: the Files action is registered only for the authenticated Files view; public share pages are deliberately excluded |
| Focused pull requests; ticket before complex work | **Needs action** | **Needs action**: see *Delivery* |

No violation needs a justification. The feature is far too large for one pull request, which the delivery slices address.

## Project Structure

### Documentation (this feature)

```text
specs/001-data-rooms/
├── spec.md
├── plan.md                    # This file
├── research.md                # Decisions R1 to R25
├── data-model.md              # Tables, rules, state transitions
├── quickstart.md              # Validation guide
├── contracts/
│   ├── visitor-api.md
│   ├── deal-team-api.md
│   ├── webhook.md
│   └── administration.md      # Settings, commands, audit operations
├── administration-notes.md    # Draft for nextcloud/documentation
└── tasks.md                   # Created by /speckit-tasks
```

### Source Code (repository root)

```text
apps/data_rooms/
├── appinfo/info.xml                 # Navigation, settings, commands, jobs
├── composer/                        # Autoloader, as in other bundled apps
├── img/
├── openapi.json                     # Generated
├── lib/
│   ├── AppInfo/Application.php
│   ├── ConfigLexicon.php
│   ├── ResponseDefinitions.php
│   ├── Access/                      # RoomActor, GrantResolver, RoomStateResolver,
│   │                                # RoomCreationPolicy, RequireRoomRole, RequireVisitor
│   ├── Middleware/                  # RoomRoleMiddleware, VisitorMiddleware
│   ├── Controller/                  # Room, Member, Group, Grant, Participant, Nda, Content,
│   │                                # Activity, Webhook, Admin, Page;
│   │                                # Visitor: Session, Nda, Content, Team, Page
│   ├── Service/                     # Room, RoomLifecycle, RoomDeletion, RoomFolderResolver,
│   │                                # RoomTree, RoomContent, Index, Participant, Nda,
│   │                                # SignIn, VisitorSession, Activity, Audit, Settings, Stats
│   ├── Mail/                        # Invitation, SignInCode, DeferredMailer
│   ├── Rendering/                   # OfficeConverter, PageRenderer, PageStore,
│   │                                # WatermarkRenderer, JpegPdfWriter
│   ├── Export/                      # IndexXlsx, IndexPdf, ActivityCsv
│   ├── Webhook/                     # WebhookTargetGuard, WebhookClient, WebhookDispatcher
│   ├── BackgroundJob/               # RoomLifecycle, PrepareDocument, SendInvitation,
│   │                                # DeliverWebhook, CleanUp
│   ├── Listener/                    # Files scripts, file changes, room folder moves,
│   │                                # account changes, app config audit
│   ├── Notification/Notifier.php
│   ├── Settings/                    # Admin (IDelegatedSettings), AdminSection
│   ├── SetupChecks/RenderingSupport.php
│   ├── Command/                     # List, End, Stats
│   ├── Db/                          # Entities and mappers
│   └── Migration/
├── src/
│   ├── files-init.ts                # "Turn into data room" / "Open data room"
│   ├── main.ts                      # Deal team
│   ├── room.ts                      # Visitors
│   ├── settings-admin.ts
│   ├── components/viewer/           # Page viewer shared by both sides
│   ├── views/  services/  store/
└── tests/                           # PHPUnit, same layout as lib/

build/integration/data_rooms_features/                     # Behat features
build/integration/features/bootstrap/DataRoomsContext.php
tests/playwright/e2e/data_rooms/
```

**Registration in shared files** (needed for every bundled app): `core/shipped.json` (`shippedApps` only), `.gitignore`, `vite.config.ts`, `psalm.xml`, `psalm-strict.xml`, `build/rector-strict.php`, `REUSE.toml`, `.tx/config`, `.github/CODEOWNERS`, `.github/workflows/integration-sqlite.yml`, `build/integration/behat.php`, and the merged `openapi.json`. The app list in `build/integration/features/provisioning-v1.feature` names enabled apps only and stays unchanged. The built files in `dist/` are generated after merging.

**Structure Decision**: One self-contained app with the layout of `apps/files_reminders` and `apps/webhook_listeners`. No change to `lib/`, `core/` code, `files_sharing` or `dav` is needed.

## How a visitor request is handled

```text
GET /apps/data_rooms/r/{token}/documents/{fileId}/pages/{n}?version=…
  VisitorMiddleware   room → sharing allowed → effectively open → session
                      → participant and group → current NDA       (all from the database)
  RoomContentService  file id inside the room folder, same storage → grant ≥ View
                      otherwise the common "not found"
  PageStore           unmarked page of this version, rendered once under a lock
  ActivityService     write the row; stop if that fails
  WatermarkRenderer   draw this reader's details on a copy
  Response            image/jpeg, private, no-store
```

## Test strategy

| Risk | Test |
|---|---|
| A route without an access rule | PHPUnit reflects over all controllers and requires an access attribute |
| Leak between groups (SC-003) | Behat: three groups, every endpoint, search for foreign names, numbers and ids; identical 404 bodies; room token on all public share routes |
| Wrong reader's details on a page (SC-004) | Parallel requests from two groups; no stored file differs after a delivery; no route matches the service worker rule |
| Grants | PHPUnit data provider for nesting, *No access*, moves, copies, download ceiling and mounted folders |
| Guessing codes and finding addresses | Parallel attempts, count across codes, equal answers for invited and other addresses |
| Creator's limits bypassed | Policy test per rule, and the same through the API |
| Webhook reaching the internal network | Guard tests for IPv4, IPv6, mapped addresses, redirects, changing DNS, proxy; Behat runs with `allow_local_remote_servers` on |
| Access after deadline or removal (SC-007) | Fake `ITimeFactory` with jobs not running; removal between two requests |
| Limits and last lead under parallel requests | Tests with the group lock on SQLite and PostgreSQL |
| Delegated admin gaining host approval | Requests to the own API and to the provisioning API |
| Speed (SC-002) | 40 parallel readers of a 300-page PDF, before the beta and on the release candidate |

## Delivery

Open a ticket with maintainers before implementation: the feature touches sharing policy, file access, mail, rendering and security. Then submit separate pull requests, each with its tests:

| Slice | Content | Stories |
|---|---|---|
| 1 | App skeleton, registration, tables, settings lexicon, access layer with default deny | – |
| 2 | Rooms, deal team, folder resolution, lifecycle, succession, folder owner, Files action | US1 |
| 3 | Bidder groups, grants, tree, preview as group | US2 |
| 4 | Participants, invitations, sign-in, sessions, NDA, visitor page | US3 |
| 5 | Rendering, watermark, viewer, downloads, recording of views and downloads | US4 |
| 6 | Index order, numbers, gap check, exports | US5 |
| 7 | *My team* | US6 |
| 8 | Activity views, CSV, deadline handling in the UI | US7 |
| 9 | Webhook | US8 |
| 10 | Administration page, delegation, commands, metrics | US9 |

- Slices 1 to 5 are the smallest usable product and are strictly ordered. Slices 6 to 10 depend only on them.
- The beta needs 1 to 8. If time runs short before the feature freeze, 9 and 10 can move, since defaults work without the administration page.
- Until slice 5 is merged, the app must not be used with real documents. It stays disabled by default in any case.
- Audit events belong to the slice that adds the action, not to a slice of their own.
- Rendering speed (R13) is the largest technical risk. Measure it with a prototype at the start of slice 5, or earlier in parallel.

## Decisions to confirm

Made without stakeholders; all can be changed without a new design:

1. Team folders are read with the rights of a room admin, so one admin with share access must remain (R4).
2. If the folder owner's account is disabled, the room becomes unavailable, following the setting for ordinary links (R4).
3. Watermarked PDFs contain page images: not searchable, larger, and not accessible to screen readers (R15).
4. When the folder owner ends a room, it is closed and held, not deleted (R20).
5. Folders on external storage and end-to-end encrypted folders cannot become rooms (R3).
6. If the creator may not download the folder's content, the deal team cannot download it through the room either, only view it. This lets FR-002 prevail over the permission table.

## Complexity Tracking

No gate violations to justify.
