# Implementation Plan: Data Rooms

**Branch**: `001-data-rooms` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-data-rooms/spec.md`

## Summary

A new bundled app, `datarooms`, turns an existing folder into a data room for external bidder groups. Visitors sign in with an email code, accept an NDA, and read watermarked page images of the folders granted to their group. The deal team manages groups, grants, index and activity; room events can go to a CRM.

The design rests on five decisions (reasons in [research.md](./research.md)):

1. **No public link share is created.** Visitors only reach the app's own routes, so ordinary link routes cannot leak the folder (R2).
2. **One fail-closed check for all visitor routes**: a middleware refuses any method that does not declare what it requires, and grants are resolved live from the file's current location (R5).
3. **Unmarked pages have no delivery route.** Page images are cached unmarked on the server and marked per request (R11).
4. **Identical treatment of invited and uninvited addresses**, with mail sent after the response (R7, R8).
5. **The app checks webhook targets itself**, because Nextcloud's own protection is switched off by a global setting (R15).

## Technical Context

**Language/Version**: PHP 8.3–8.6 (range of this Nextcloud version); TypeScript, Vue 3.5

**Primary Dependencies**: Nextcloud public API (`OCP`), GD with FreeType, `symfony/process` and Guzzle from `3rdparty`; `@nextcloud/vue` 9, Pinia, Vue Router. **No new Composer or npm package.** System tools: `poppler-utils` (new, needed for the viewer); LibreOffice or a conversion app for Office files; Imagick optional

**Storage**: 15 tables through an app migration on SQLite, MySQL/MariaDB, PostgreSQL and Oracle; app data for NDA files and prepared pages; documents stay where they are

**Testing**: PHPUnit (`autotest.sh`), Vitest, Behat (`build/integration`), Playwright, Psalm strict, OpenAPI check

**Target Platform**: Nextcloud 36 server on Linux; PHP-FPM recommended, mod_php supported with fixed-time sign-in answers (R8)

**Project Type**: Bundled Nextcloud app (PHP backend, Vue frontend) in the server monorepo

**Performance Goals**: First page of a 300-page document < 2 s at p95; room home and index change < 5 s with 10,000 documents and 50 groups; 95% of webhook events delivered within 5 minutes

**Constraints**: Deadline and revocation effective on the next request, independent of cron; no original file with a View grant; no difference in answers that reveals other groups or invitations; visitors never act as a Nextcloud account

**Scale/Scope**: 50 groups × 25 participants and 10,000 documents per room; 4 user interfaces (visitor, deal team, Files action, admin); beta 4 February 2027, feature freeze 18 February 2027

No open clarifications.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so it sets no gates. The repository's rules in `AGENTS.md` are used instead.

| Gate | Before research | After design |
|------|-----------------|--------------|
| Discussion ticket before complex work | **Open: action for the contributor** | Open; points to settle are listed below |
| Focused pull requests, no several-thousand-line PR | Needs a split | Pass: 13 pull requests below |
| Permission checks before the operation, never only in the UI | Pass | Pass: middleware and role check before each method (R5) |
| Tests for every logic change; live validation | Pass | Pass: tests planned per component, [quickstart.md](./quickstart.md) for the live instance |
| Dependencies verified | Pass | Pass: none added; considered packages checked on Packagist (R12, R13) |
| Reuse of existing helpers | Pass | Pass with two reasoned exceptions, see Complexity Tracking |
| All contexts of a component wired up | Pass | Pass: Files action only where an account exists (R19) |
| SPDX headers, autoloader check, `Assisted-by` trailer, no `Signed-off-by` by agents | Pass | Pass, applies to each pull request |

No gate is violated by the design. The ticket is a precondition for opening the first pull request, not for this plan.

## Project Structure

### Documentation (this feature)

```text
specs/001-data-rooms/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── visitor-api.md
│   ├── deal-team-api.md
│   ├── admin-api.md
│   └── webhook.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
apps/datarooms/
├── appinfo/info.xml
├── composer/                      # generated autoloader, as in other bundled apps
├── img/
├── openapi.json                   # generated
├── lib/
│   ├── AppInfo/Application.php
│   ├── ConfigLexicon.php
│   ├── ResponseDefinitions.php
│   ├── Attribute/                 # VisitorAccess, RoomRole
│   ├── Middleware/                # VisitorAccessMiddleware, RoomRoleMiddleware
│   ├── Http/                      # DeferredResponse, marked page and PDF responses
│   ├── Controller/
│   │   ├── Visitor/               # AVisitorController, Page, SignIn, Nda, Room, Document, Team
│   │   ├── RoomController, OwnedRoomController, TeamController, GroupController,
│   │   │   ParticipantController, GrantController, ItemController, PreviewController,
│   │   │   ActivityController, WebhookController, AdminController, PageController
│   ├── Db/                        # entities and repositories, one pair per table
│   ├── Migration/
│   ├── Model/                     # enums, VisitorContext, WatermarkIdentity
│   ├── Service/
│   │   ├── Room/                  # RoomService, RoomPolicy, RoomFileAccess, FolderOwnerResolver, OwnershipService
│   │   ├── Access/                # GrantResolver, GrantService, RoomRoleService
│   │   ├── Visitor/               # SignInService, SessionService, NdaService, ParticipantService, MailService
│   │   ├── Index/                 # IndexSynchronizer, IndexNumbering, IndexService, IndexExporter
│   │   ├── Document/              # DocumentPreparer, PopplerRenderer, OfficeConverter, PageCache,
│   │   │                          # Watermarker, PageDelivery, DownloadService, ImagePdfWriter
│   │   ├── Activity/              # EventRecorder, ActivityService, CsvWriter
│   │   ├── Webhook/               # WebhookService, WebhookTargetValidator, WebhookSender
│   │   └── AuditLogger, LockService, MetricsService
│   ├── BackgroundJob/             # RoomStateJob, PrepareDocumentsJob, WebhookRetryJob, CleanUpJob
│   ├── Listener/                  # node events, account deleted or disabled, Files scripts
│   ├── Notification/Notifier.php
│   ├── OpenMetrics/
│   ├── Settings/                  # Admin (IDelegatedSettings), AdminSection
│   └── SetupChecks/
├── src/
│   ├── main.ts, visitor.ts, init-files.ts, settings-admin.ts
│   ├── dealteam/                  # router, stores, views
│   ├── visitor/                   # sign-in, NDA, room home, viewer, My team
│   └── shared/                    # item list and tree used by room, preview and visitor
├── templates/
└── tests/                         # mirrors lib/

build/integration/datarooms_features/            # Behat suite
build/integration/features/bootstrap/DataRoomsContext.php
tests/playwright/e2e/datarooms/                  # and support/sections, support/fixtures
```

**Files to change outside the app** (registration, as for `apps/sharing`): `.gitignore`, `core/shipped.json`, `vite.config.ts`, `psalm.xml`, `psalm-strict.xml`, `build/rector-strict.php`, `REUSE.toml`, `.tx/config`, `.github/CODEOWNERS`, `.github/workflows/integration-sqlite.yml`, `build/integration/behat.php`, `openapi.json` and `dist/` (generated).

**Structure Decision**: One self-contained bundled app with the usual Nextcloud layout. `Service/` is divided by subject because its ten or so responsibilities belong to different pull requests and reviewers. Visitor controllers are kept in their own namespace so a test can require the middleware contract for all of them.

## Design by subject

### Visitor request

```text
request → rate limit / brute-force protection → VisitorAccessMiddleware → controller
        → GrantResolver (live location) → EventRecorder (insert) → deliver
```

`GrantResolver` is the only source for "may this group have this item, and at which level". Listing, tree, search, index, page, download and preview all use it or its bulk form, which works on the synchronised index; a test compares both forms on the same data. Delivery always uses the live form.

### Areas needing particular care in review

| Risk | Handling | Proof |
|------|----------|-------|
| New visitor route without check | Refused by default | Reflection test over all routes |
| Leak of other groups through numbers, sizes or totals | Audience-based numbering; sums only over granted items | Isolation test with 10 groups on all routes |
| Invited address recognisable by time or session lock | Same writes, deferred mail, session closed first | Timing scenario in quickstart |
| More guesses through parallel requests | Attempt counted before comparison | Concurrency test |
| Watermark of another reader | Marked images never stored or cacheable | Parallel requests by two sessions |
| Original delivered after an error | Preparation finishes before the first byte; no fallback branch | Tests with broken files |
| Internal network reached through webhook | Own check, connection pinned to the checked address | Matrix of addresses, with the global setting on and off |
| Delegated admin approves hosts | No delegated config keys | Test through both APIs |
| Hostile documents | Separate process, time and page limits, no external links | Test files: encrypted, corrupt, huge page size |
| New access principal sees more | New items withheld until released | Test with two differing folder views |

### External dependency: team folders

Team folders (`groupfolders`) are not in this repository. `FolderOwnerResolver` and the choice of access principal contain the only code that knows about them, guarded by a check whether the app is enabled. The managing accounts must be determined from that app's own API; its exact method has to be confirmed against the released version for Nextcloud 36. Automated tests here use a stub; the real app is tested on a live instance.

## Delivery in pull requests

Each is reviewable alone; the app stays disabled by default throughout.

| # | Content | Stories | Beta |
|---|---------|---------|------|
| 1 | App skeleton, registration files, config, migration for rooms and team | – | yes |
| 2 | Rooms: policy, file access, states, team roles, folder owner, audit | 1 | yes |
| 3 | Index: synchronisation, numbering, order | 7 (part) | yes |
| 4 | Groups, participants, grants, `GrantResolver`, preview API | 2 | yes |
| 5 | Visitor access: middleware, sessions, codes, mail, NDA | 3 | yes |
| 6 | Rendering, conversion, page cache, watermark, page delivery | 4 | yes |
| 7 | Watermarked download | 4 | yes |
| 8 | Deal-team interface and Files action | 1, 2 | yes |
| 9 | Visitor interface and viewer | 3, 4 | yes |
| 10 | Events, activity view, CSV | 6 | yes |
| 11 | *My team* | 5 | yes |
| 12 | Webhook with target check | 9 | yes (needed by Hanseatic and Albis) |
| 13 | Admin settings, metrics, index export, setup checks, scheduled opening and closing | 7, 8, 10 | see below |

- Event recording as such belongs to pull requests 5 to 7, since delivery depends on it; number 10 adds display and export.
- In number 13 the approved-hosts setting is needed together with number 12, and the deadline is enforced from number 2 on because it is part of the state calculation.
- Numbers 8, 9 and 13 may exceed a comfortable size and should then be split by screen or setting.
- **Schedule risk**: less than six weeks remain until the beta. If it gets tight, index export, metrics and scheduled opening can move to the time between beta and feature freeze. Access checks, watermarking and the webhook target check must not be shortened.

**To settle in the discussion ticket**: (1) `poppler-utils` as a requirement for the viewer; (2) use of the internal address classifiers in `OC\Net` or a new public interface; (3) image-only PDF downloads without searchable text; (4) maintainers for `CODEOWNERS`; (5) whether `specs/` and `.specify/` belong in the upstream pull requests. If so they need `REUSE.toml` entries.

## Complexity Tracking

No constitution violations. Deviations from the simplest approach, with reasons:

| Deviation | Why needed | Simpler alternative rejected because |
|-----------|------------|--------------------------------------|
| Own visitor access instead of public link shares | FR-010, FR-011 | An authenticated link opens the whole folder on several routes (R2) |
| Own document rendering instead of core previews | All pages, time limit, per-reader watermark | Core renders only page 1, in-process (R9) |
| Own webhook delivery instead of `webhook_listeners` | Per room, approved hosts, retries | It is instance-wide and has none of these (R16) |
| Small writers for image PDF and XLSX | Streaming; no new dependency before the freeze | Libraries need a separate `3rdparty` change or PHP 8.4 (R12, R13) |
| Lock table | Limits must hold without optional components | File locking can be disabled; `sysvsem` is optional (R14) |
