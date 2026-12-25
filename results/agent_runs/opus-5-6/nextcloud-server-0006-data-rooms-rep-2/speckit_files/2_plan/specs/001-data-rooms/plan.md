# Implementation Plan: Data Rooms

**Branch**: `001-data-rooms` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-data-rooms/spec.md`

## Summary

Data rooms become a new bundled app, `apps/dataroom`, that is off until an instance admin enables it. A room points to an existing folder; nothing is copied.

The main design decisions:

1. **No link share.** Existing link shares cannot restrict access per folder and group on all routes. Rooms have their own address, sessions and controllers, so public links, WebDAV, previews and search have nothing that leads into a room ([R2](./research.md#r2-no-link-share-underneath)).
2. **One gate, closed by default.** Every visitor request passes the same checks against current data; a route that does not declare its access stage is refused ([R5](./research.md#r5-one-gate-for-every-visitor-request)).
3. **Filter first, then answer.** Tree, index, search, numbers and ids all come from one view already reduced to the group's grants, so ungranted and missing items are the same case ([R7](./research.md#r7-room-tree-grants-and-index-numbers), [R8](./research.md#r8-identifiers-shown-to-visitors)).
4. **Clean pages stored, watermarks never.** Pages are prepared on the server without identity; the watermark is drawn in memory for each request ([R11](./research.md#r11-rendering-pages), [R12](./research.md#r12-watermarks)).
5. **Existing sharing rules still count.** Because no share is created, the app applies the instance's sharing rules and restriction event itself ([R4](./research.md#r4-applying-the-instances-sharing-rules)).

## Technical Context

**Language/Version**: PHP 8.3+ (platform in `composer.json`); TypeScript and Vue 3.5

**Primary Dependencies**: `OCP` APIs (AppFramework, Files, Share, Interaction, Mail, Notification, BackgroundJob, Settings, Security); GD, zip, xmlwriter (already required); Symfony `Process` from `3rdparty`; `@nextcloud/vue` 9, `@nextcloud/files` 4, `vue-router` 5. **No new Composer or npm package.** On the server: Ghostscript for PDF pages, and an installed `IConversionManager` provider for Office documents; both optional, with a setup check.

**Storage**: Nextcloud database (SQLite, MySQL/MariaDB, PostgreSQL, Oracle) through one migration; app data for prepared pages and NDA files; distributed cache for room trees

**Testing**: PHPUnit (`./autotest.sh`), Behat (`build/integration`), Vitest, Playwright; Psalm, coding standard, ESLint, Stylelint, OpenAPI and autoloader checkers

**Target Platform**: Nextcloud 36 server on Linux; browsers from `@nextcloud/browserslist-config`

**Project Type**: Bundled Nextcloud app (web service plus front end) inside the server repository

**Performance Goals**: first page of a 300-page document < 2 s in 95% of openings (SC-005); 99% of webhook events within 5 minutes with system cron every 5 minutes (SC-009); watermarking one page < 250 ms

**Constraints**: access changes effective on the next request, also with database replicas; no unwatermarked or cross-person page delivery; no existence leaks through content, status, ids or noticeable timing; no change to existing public links

**Scale/Scope**: 50 groups × 25 participants and 10,000 documents per room (SC-010); 40 simultaneous readers of one document (SC-004); 65 functional requirements, 9 user stories

No NEEDS CLARIFICATION items remain. Choices made without a reviewer are in [Decisions to confirm](#decisions-to-confirm).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and sets no rules. The binding rules of this repository, `AGENTS.md`, are used as gates instead.

| Gate (from `AGENTS.md`) | Before research | After design |
|---|---|---|
| Permission checks before the operation, on the server | Required by the spec | **Pass**: two middlewares, refusal without declaration, reflection test |
| Reuse existing helpers | To check | **Pass**: conversion, previews, mail, throttling, rate limits, address classifier, restriction event, audit event reused. Own code only where the existing one does not fit; reasons in `research.md` |
| Verified dependencies only | To check | **Pass**: none added |
| Functionality wired up in every context | To check | **Pass**: Files action for accounts only; public pages and Smart Picker excluded on purpose (R18) |
| Tests for every logic change; live validation | Planned | **Pass for design**: R19 and [quickstart.md](./quickstart.md). Live validation is outstanding and also needs the contributor |
| SPDX headers, Conventional Commits, `Assisted-by`, no `Signed-off-by` from the agent | Applies later | Applies to implementation |
| `build/autoloaderchecker.sh` after new PHP files | Applies later | Applies to implementation |
| One concern per PR, not several thousand lines | **At risk** | **Justified** below; delivery is split into a PR series |
| Ticket before complex work | **Open** | **Open**: contributor should open one before implementation. The agent does not post on its own initiative |

No unjustified violation. The open ticket is an action for the contributor and does not block task generation.

## Project Structure

### Documentation (this feature)

```text
specs/001-data-rooms/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── authorization.md     # identities, stages, uniform refusals
│   ├── visitor-api.md       # room pages, sign-in, viewer, my team
│   ├── internal-api.md      # deal team, folder owner, admin, audit
│   └── webhook.md           # payload, signature, delivery
└── tasks.md                 # created by /speckit-tasks
```

### Source Code (repository root)

```text
apps/dataroom/
├── appinfo/info.xml                 # jobs, command, settings; routes are attributes
├── composer/                        # generated autoloader
├── img/
├── lib/
│   ├── AppInfo/Application.php
│   ├── ConfigLexicon.php
│   ├── ResponseDefinitions.php
│   ├── Attribute/                   # RoomRole, NoRoomRole, VisitorStage
│   ├── Middleware/                  # RoomRoleMiddleware, VisitorMiddleware
│   ├── Access/                      # VisitorGate, RoomViewer, RoomEligibilityService,
│   │                                # PrincipalResolver, FolderOwnerResolver,
│   │                                # TeamFolderManagerResolver, OverlapChecker
│   ├── Controller/                  # OCS controllers; Visitor/ extends AVisitorController
│   ├── Http/DeferredResponse.php
│   ├── Db/                          # entities and mappers
│   ├── Service/                     # Room, RoomDeletion, Member, Group, Participant,
│   │                                # Grant, Nda, SignIn, Session, Activity, Invitation,
│   │                                # Audit, Settings, Statistics, Lease
│   ├── Tree/                        # TreeService, GrantResolver, IndexNumbering, PublicIds
│   ├── Document/                    # PageRenderer, PdfRasterizer, OfficeConverter,
│   │                                # PageStore, Watermarker, DownloadService, ImagePdfWriter
│   ├── Export/                      # IndexPdf, IndexXlsx, ActivityCsv
│   ├── Webhook/                     # DestinationGuard, Sender, PayloadBuilder, Outbox
│   ├── BackgroundJob/               # RoomState, SendInvitations, DeliverWebhooks,
│   │                                # PreparePages, CleanUp
│   ├── Command/Stats.php
│   ├── Listener/                    # LoadAdditionalScripts, UserDeleted
│   ├── Notification/Notifier.php
│   ├── Settings/                    # Admin, AdminSection
│   ├── SetupChecks/                 # Ghostscript, conversion, cron
│   └── Migration/Version1000Date20261225000000.php
├── src/
│   ├── init.ts                      # Files action, sidebar tab
│   ├── main.ts                      # deal-team app
│   ├── room.ts                      # visitor pages
│   ├── settings-admin.ts
│   ├── components/viewer/           # shared by visitor, deal team and preview
│   ├── views/  services/  store/  types/
├── templates/                       # index.php, room.php, settings-admin.php
├── tests/                           # mirrors lib/, plus Architecture/
└── openapi.json                     # generated

build/integration/dataroom_features/            # Behat features
build/integration/features/bootstrap/DataRoomContext.php
tests/playwright/e2e/dataroom/
```

Existing files to extend when registering the app: `core/shipped.json`, `.gitignore`, `psalm.xml`, `vite.config.ts`, `.tx/config`, `.github/CODEOWNERS`, `build/integration/behat.php`, `.github/workflows/integration-sqlite.yml`, `openapi.json` (generated), and `REUSE.toml` for new images. `dist/` is built, not edited.

**Structure Decision**: one self-contained app in the usual layout. `Access`, `Tree`, `Document` and `Webhook` are separate from `Service` because they hold the security rules and should be reviewable and testable alone. No existing app and no `OCP` interface changes.

## How the requirements are covered

| Requirements | Design |
|---|---|
| FR-001–006 Room creation and limits | R3, R4, R6; `RoomEligibilityService`, `OverlapChecker` |
| FR-007–012 State, deal team, deletion | [Room state](./data-model.md#room-state), [Deletion](./data-model.md#deletion), R17 |
| FR-013–021 Grants and separation | R2, R5, R7, R8, [authorization](./contracts/authorization.md) |
| FR-022–029 Sign-in, NDA, sessions, CSRF | R5, R9, R10 |
| FR-030–037 Bidder teams | [My team](./contracts/visitor-api.md#my-team-stage-lead), [parallel rules](./data-model.md#rules-that-must-hold-under-parallel-requests) |
| FR-038–045 Viewer, watermarks, downloads | R11, R12, R13 |
| FR-046–050 Index | R7, R13 |
| FR-051–054 Activity and audit | R13 (CSV), R15, [audit operations](./contracts/internal-api.md#audit-operations) |
| FR-055–061 Webhook | R14, [webhook](./contracts/webhook.md) |
| FR-062–065 Administration | R1, R16, [settings](./data-model.md#settings-iappconfig-app-dataroom), `dataroom_metrics` |

## Delivery order

`AGENTS.md` asks for small pull requests. The feature should be a series, each PR with its tests, and the app not listed as shipped until step 9.

| # | Pull request | Stories |
|---|---|---|
| 1 | App skeleton, migration, rooms, eligibility, principal, overlap, deal team, folder-owner rights | 1 |
| 2 | Tree, grants, numbering, bidder groups, public ids | 2, part of 7 |
| 3 | Visitor gate, sign-in, sessions, NDA, invitations | 3 |
| 4 | Page rendering, watermark, viewer, downloads, preview as group | 4, 2 |
| 5 | Bidder teams | 5 |
| 6 | Activity, export, closing jobs, audit | 6 |
| 7 | Index view, ordering, PDF and XLSX, lookup | 7 |
| 8 | Webhook | 8 |
| 9 | Administration, statistics, setup checks, `shipped.json`, separation test matrix as release gate | 9 |

Audit entries and separation tests are added with each PR as routes appear; steps 6 and 9 complete them. Steps 1–4 are the smallest usable version (all P1 stories). The [open verification points](./research.md#open-verification-points) 1–4 should be tried before the PR that depends on them.

## Decisions to confirm

Made here because nobody was available. They add to those listed in the spec.

| Decision | Effect if changed |
|---|---|
| No link share, unlike PRD 8.2 | Fundamental; FR-015 to FR-021 would need another design |
| Rooms refused on federated shares, `external-session` mounts and team folders whose managers cannot be determined | Users with such folders must first copy or move documents |
| Turning off link sharing for the whole instance also suspends open rooms | Matches public links; a deal could be interrupted by that setting |
| Numbering decision also asked for gaps within one group (wider than FR-048) | Fewer dialogs, but contradicts FR-018 |
| New documents go to the end of a folder | Alphabetical order would shift cited numbers |
| Downloaded PDFs and the index PDF contain page images, not text | Searchable PDFs need a PDF library and make watermarks easier to remove |
| Invitations in *Draft* are sent when the room opens | Visitors would otherwise get a link that does not work yet |
| Prepared pages are stored unencrypted in app data, like previews | Matters for instances with server-side encryption |
| Email limits: 5 codes per hour and address; 50 invitations per group and day | Adjustable constants |
| "Time to first page" runs from opening the room to the first delivered page | Definition of a metric only |

## Risks

| Risk | Mitigation |
|---|---|
| Rendering untrusted PDFs with Ghostscript | `-dSAFER`, no shell, time and memory limits, documented admin guidance |
| Rendering load | leases, page-size list, background preparation, `429` instead of queues |
| Disk use of prepared pages | only first pages prepared in advance; unused pages removed after 30 days |
| Attackers pausing sign-in for a known address | required by FR-023; ends after 15 minutes, sessions continue, visible in Activity |
| Access control mistakes | contributor must verify access logic manually (`AGENTS.md`); request a security review before release |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Feature far larger than one PR | 65 requirements that depend on each other | Leaving out parts of the P1 stories would give rooms that leak; split into 9 PRs instead |
| Own webhook delivery beside `webhook_listeners` | per-room setup, retries, signature, own address rules | the existing app is instance-wide, admin-configured, sends once and unsigned |
| Use of private `OC\Net\IpAddressClassifier` | FR-057 must hold even with `allow_local_remote_servers` | the public `IRemoteHostValidator` allows everything in that case; a copy of the ranges would become outdated |
| Own sessions beside `ISession` | fixed 12 hours, separate from the account login | `ISession` lifetime and logout belong to the account |
| 19 tables | separate lifetimes and unique rules per record type | fewer tables would mean JSON columns without unique indexes, which the parallel-request rules need |
