# Implementation Plan: Data Rooms

**Branch**: `001-data-rooms` (spec-kit feature id; no git branch created in this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-data-rooms/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Data Rooms turn any folder a user can open in Files into a bidder-facing room without copying files. The room is a new bundled app, `data_rooms` (`apps/data_rooms`), that stores only metadata: the room, its bidder groups, per-folder grants, visitor identities, sign-in codes, NDA acceptances, sessions, an ordered item list used for the numbered index, activity events and webhook deliveries. File bytes stay in the owner's storage and are read through the server's file APIs, keyed by file ID.

Technical approach, decided in [research.md](research.md):

- **Own access model, not core public shares.** Visitors enter through a room-owned, high-entropy token URL and an email-code sign-in. Room access is not implemented as `IShare` link shares, so the core public-share API cannot expose a room folder outside the grant rules.
- **Server-side grant enforcement in one service.** Every visitor request (tree, search, index, page, download, direct file link) resolves access through one `AccessResolver` that walks up from the requested node to the room root and applies the nearest grant. Controllers call it before any file operation.
- **Server-rendered page images with per-version caching.** Pages are rendered on the server, cached by file ID, ETag and page number, and watermarked on output. Watermarked PDF downloads use FPDI, which is MIT-licensed and verified on Packagist.
- **Queued webhook delivery.** Deliveries run as Nextcloud background jobs with three retries over 30 minutes, HMAC-SHA256 signatures and an egress policy that blocks loopback, link-local and the instance's own hosts while allowing the private ranges the PRD requires.
- **Standard server conventions.** App framework controllers and `#[PublicPage]` routes, `QBMapper` entities with migrations, `IDelegatedSettings` for the admin section, `CriticalActionPerformedEvent` for the audit trail, `IThrottler` and `ILimiter` for brute-force and rate limits, and Vue 3 with `@nextcloud/vue` for the front end.

## Technical Context

**Language/Version**: PHP ^8.3 (repository `composer.json` requires `php ^8.3`); TypeScript/Vue 3.5 for the front end (`package.json`: `vue ^3.5.46`).

**Primary Dependencies**: Nextcloud server APIs in `lib/public` (AppFramework, `IRootFolder`, `IPreview`, `IMailer`, `IThrottler`, `ILimiter`, `ICrypto`, `IHasher`, `ISecureRandom`, `IAppConfig`, `IJobList`, `IDelegatedSettings`, `CriticalActionPerformedEvent`). New Composer dependencies: `setasign/fpdi` 2.6.x (MIT, PHP >=7.2 <8.7, verified on Packagist) and `setasign/fpdf` 1.9.x (MIT, verified on Packagist), used for watermarked PDF downloads. `phpoffice/phpspreadsheet` 5.x (MIT, PHP ^8.2, verified on Packagist) for the XLSX index. Front end: `@nextcloud/vue ^9.15.0`, `@nextcloud/router`, `@nextcloud/vite-config`, all already in `package.json`.

**Storage**: Nextcloud database via `OCP\AppFramework\Db\QBMapper` and app migrations (new tables prefixed `data_rooms_`). File bytes remain in the folder owner's storage. Rendered page images are cached under the app's appdata folder via `IAppData`. Operational settings use `IAppConfig`.

**Testing**: PHPUnit (unit tests under `apps/data_rooms/tests/Unit`, integration tests under `apps/data_rooms/tests/Integration` for controllers and mappers, run with `NOCOVERAGE=0 ./autotest.sh <sqlite|pgsql> apps/data_rooms`). Vitest for front-end components (`vitest` ^5 in `package.json`). Psalm via `build/psalm-checker.sh` and the security Psalm config in `build/psalm-baseline-security.xml`. End-to-end acceptance on a live instance (quickstart.md).

**Target Platform**: Nextcloud 36 server (Linux, PHP-FPM, MySQL/MariaDB, PostgreSQL, SQLite), modern browsers. Visitor pages are standalone public pages without a Nextcloud account.

**Project Type**: Bundled Nextcloud app (server-side PHP plus front-end bundle), inside the Nextcloud server monorepo.

**Performance Goals**: First page of a 300-page PDF in under 2 s for at least 95% of requests (SC-003). Rendered pages reused across visitors of the same file version. Index regeneration does not block reads (spec edge case, 5,000 documents). Activity visible within 1 minute (SC-007). Test event response shown within 15 s (SC-008).

**Constraints**: Server-side access check on every request (FR-010, spec Assumptions). Secrets stored hashed or encrypted and never returned (webhook secret, sign-in codes, session tokens). Deleting a room must not touch folder contents (FR-005). The room must keep working when the owner is disabled (FR-006). Webhook egress must not reach loopback, link-local or the instance's own hosts and must not follow redirects (spec Security and privacy). Downloads refused after close (spec edge case). Sign-in responses identical for invited and uninvited addresses (FR-016).

**Scale/Scope**: Up to 50 bidder groups and 25 participants per group by default (FR-008, FR-022), rooms of up to about 5,000 documents, four design-partner instances in beta.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: all principle names, sections and version fields are placeholders. No ratified project principles exist to gate against, so no constitution gate is evaluated. The binding rules come from `AGENTS.md`, `.github/CONTRIBUTING.md` and the Nextcloud AI Contribution Policy. Applied as gates:

| Rule (source) | Status | How the plan satisfies it |
|---|---|---|
| Every logic change has tests that fail without the change (AGENTS.md, Tests) | PASS (planned) | Unit and integration tests per service and controller in Phase 1 scope; bug-fix regression tests in tasks. |
| Every new PHP file is checked with `build/autoloaderchecker.sh` (AGENTS.md) | PASS (planned) | Required step in every slice that adds PHP classes. |
| SPDX headers on new files (AGENTS.md) | PASS (planned) | `SPDX-FileCopyrightText` and `SPDX-License-Identifier: AGPL-3.0-or-later` in each new file. |
| Access checks before the guarded operation, server-side (AGENTS.md) | PASS (planned) | `AccessResolver` and `RoomPermissions` are called in controllers before file reads. |
| Wire new functionality in every context where the component is used (AGENTS.md) | PASS (planned) | The room is used in three contexts: the Files app entry point ("Turn into data room"), the standalone visitor pages, and the admin section. The room is not a Smart Picker or reference-widget provider, so no reference wiring is planned. This is recorded as a decision in research.md. |
| Live validation on a Nextcloud instance and concrete steps for the contributor (AGENTS.md) | PASS (planned) | quickstart.md defines the steps. |
| Focused PRs; warn when a PR approaches thousands of changed lines (AGENTS.md) | PASS (planned) | The work is split into delivery slices (see Project Structure). Each slice is a separate PR. |
| Ticket before implementation for complex features (AGENTS.md) | ACTION | This feature spans several subsystems (Files, sharing-adjacent access, mail, webhooks, admin, audit). Open a discussion ticket on the Nextcloud server repository before PR 1 starts. The plan does not open it; the contributor does. |
| No AI-disclosure or trailer omissions (AGENTS.md) | ACTION (later steps) | Every commit gets `Assisted-by` and the PR gets an AI disclosure. Not applicable to this planning step. |

**Initial result**: PASS, with one ACTION for the contributor (open the discussion ticket before implementation) and two later-step obligations.

## Project Structure

### Documentation (this feature)

```text
specs/001-data-rooms/
├── spec.md              # Feature specification (/speckit-specify)
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-api.md      # Deal-team, bidder-lead and visitor HTTP endpoints
│   └── webhook.md       # Outgoing webhook envelope, headers and events
├── checklists/
│   └── requirements.md  # Spec quality checklist
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

The feature is one bundled app, following the layout of `apps/webhook_listeners` and `apps/admin_audit`. It is not split into several apps, because the room, its groups, its grants, its visitors and its webhook share one data model and one permission model.

```text
apps/data_rooms/
├── appinfo/
│   ├── info.xml                  # id data_rooms, min/max-version 36, default disabled (FR-042)
│   └── routes.php                # deal-team (/api/v1/rooms...), lead, and visitor (/r/{token}...) routes
├── lib/
│   ├── AppInfo/Application.php   # registers listeners, settings, Files action
│   ├── Controller/
│   │   ├── RoomController.php        # deal team: rooms, lifecycle, admins, reopen, delete
│   │   ├── GroupController.php       # deal team: groups, grants, preview as group
│   │   ├── TeamController.php        # bidder lead: "My team" (own group only)
│   │   ├── IndexController.php       # numbered index reorder and PDF/XLSX download
│   │   ├── ActivityController.php    # deal team: activity list and CSV export
│   │   ├── WebhookController.php     # admin: webhook URL, secret, test event, status
│   │   ├── VisitorController.php     # PublicPage: request code, verify code, NDA, sign out
│   │   ├── RoomViewController.php    # PublicPage: room home, tree, search, file card
│   │   ├── PageController.php        # PublicPage: rendered page images
│   │   └── DownloadController.php    # PublicPage: file, watermarked PDF
│   ├── Service/
│   │   ├── RoomService.php           # create/open/close/reopen/delete, FR-002 nesting checks
│   │   ├── AccessResolver.php        # nearest-grant resolution, single source of truth (FR-009, FR-010)
│   │   ├── RoomPermissions.php       # deal-team roles and lead checks, FR-020, FR-023
│   │   ├── GroupService.php          # groups, limits (FR-008, FR-022), unique email per room (FR-013)
│   │   ├── VisitorAuthService.php    # codes, throttle, session tokens, NDA gate (FR-014..FR-018)
│   │   ├── MailService.php           # sign-in code mail via IMailer (FR-016 identical responses)
│   │   ├── ItemIndexService.php      # item positions, numbering, regeneration (FR-030, FR-031)
│   │   ├── IndexExportService.php    # PDF and XLSX index for one group view (FR-032)
│   │   ├── PageRenderService.php     # page images, cache by fileid+etag+page (SC-003, edge case)
│   │   ├── WatermarkService.php      # rendered-page overlay, watermarked PDF (FR-026, FR-027)
│   │   ├── ActivityService.php       # event recording and CSV rows (FR-033..FR-035)
│   │   ├── WebhookService.php        # signing, egress policy, test event (FR-037..FR-041)
│   │   ├── AuditService.php          # CriticalActionPerformedEvent emission (FR-036)
│   │   └── SettingsService.php       # instance settings and defaults (FR-043)
│   ├── BackgroundJobs/
│   │   ├── WebhookDeliveryJob.php    # queued delivery with 3 retries over 30 min (FR-039)
│   │   ├── ExpireRoomJob.php         # TimedJob: open/close at dates, end sessions (FR-003, FR-007)
│   │   └── CleanupJob.php            # expired codes/sessions, stale page cache
│   ├── Db/                           # entities and QBMapper classes, one pair per table
│   ├── Listener/
│   │   ├── NodeEventListener.php     # rename, move, delete, new version of room files (edge cases)
│   │   └── UserEventListener.php     # group and user deletion, owner disabled (FR-006)
│   ├── Migration/                    # Version1000Date20261224000000.php and later
│   ├── Settings/
│   │   ├── Admin.php                 # IDelegatedSettings, #[AuthorizedAdminSetting]
│   │   └── AdminSection.php          # "Data rooms" section (FR-043)
│   ├── Exception/                    # typed exceptions mapped to HTTP responses
│   └── Files/                        # Files-app action registration ("Turn into data room")
├── src/
│   ├── admin/                        # admin settings Vue component
│   ├── files/                        # "Turn into data room" dialog
│   ├── deal-team/                    # room, groups, grants, activity, webhook views
│   ├── lead/                         # "My team" view
│   ├── visitor/                      # sign-in, NDA, room home, viewer, file card
│   └── components/                   # shared UI pieces
├── templates/                        # public page shells for visitor routes
├── tests/
│   ├── Unit/                         # services, AccessResolver, WebhookService, VisitorAuthService
│   ├── Integration/                  # controllers and mappers against the test database
│   └── Js/                           # Vitest for front-end components
├── img/
├── l10n/
├── css/
└── package.json, vite.config.ts      # via @nextcloud/vite-config (same as other bundled apps)
```

**Structure Decision**: One bundled app, `apps/data_rooms`, namespace `OCA\DataRooms`, Nextcloud 36 only. The app follows the conventions of `apps/webhook_listeners` (AppInfo/Application, `Db`, `Migration`, `Settings`, `BackgroundJobs`) and `apps/sharebymail` (services, Activity and Settings). No changes to core `lib/` are planned in the first slices. The only core-facing additions are optional and marked in research.md (for example a shared IRemoteHostValidator-style egress policy if the core validator cannot express the required private-network exceptions).

**Delivery slices (one PR each; each slice is reviewable and mergeable on its own)**:

1. **Skeleton and rooms**: app info, migrations for rooms and items, `RoomService`, draft/open/closed states, room creation from a Files folder with the FR-002 nesting check, deal-team roles, delete keeps files (FR-001..FR-007 except visitor flows). Target: under 1,500 changed lines.
2. **Groups and grants**: groups, limits, unique email per room, `AccessResolver`, deal-team and "Preview as group" (FR-008..FR-013). Target: under 1,200 lines.
3. **Visitor sign-in and NDA**: codes, throttle, sessions, NDA versioning and gating, bidder-lead "My team" (FR-014..FR-024). Target: under 1,800 lines.
4. **Viewer and page rendering**: page rendering, cache, watermark overlay, viewer UI with disabled selection and print, file card (FR-025, FR-026, FR-028, FR-029). Target: under 2,000 lines.
5. **Downloads and watermarked PDF**: Download grant enforcement, PDF/Office watermarked downloads, close-time refusal (FR-027, FR-029). Target: under 1,000 lines.
6. **Room index**: positions, numbering, PDF/XLSX export per group (FR-030..FR-032). Target: under 1,200 lines.
7. **Activity and audit**: event recording, activity view, CSV export, audit events (FR-033..FR-036). Target: under 1,200 lines.
8. **Webhook**: configuration, signing, egress policy, queued retries, test event, status (FR-037..FR-041). Target: under 1,200 lines.
9. **Administration and lifecycle**: instance settings, delegated section, scheduled open/close (FR-042, FR-043, FR-003, FR-007 timing). Target: under 800 lines.

Slices 3 and 4 may be merged if reviewers prefer fewer PRs. The total planned change is about 12,000 lines across nine PRs. This is larger than a typical PR. The plan therefore splits it at the boundaries above and recommends that each slice be reviewed separately. A PR nearing several thousand changed lines must be split before it is opened (AGENTS.md).

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

No unresolved constitution violations. The constitution is unfilled, so there are no gate violations to justify. The following deliberate choices add complexity and are recorded here so reviewers can challenge them:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Own token and session model instead of `IShare` link shares | Visitors need email-code sign-in, per-group grants, NDA gating and per-visitor attribution, which core link shares cannot express | Core link shares expose the folder through the public-share API and cannot enforce per-group rules, so one link would leak across groups |
| Item table with stored positions alongside the file tree | Index numbers must follow editor reordering and stay stable across regenerations | Computing numbers from the live file tree alone cannot persist a manual order |
| Separate page-render cache keyed by file version | Required for the 2 s first-page target and to avoid showing stale renderings after a new version | Rendering on every request misses SC-003; caching by path would show old versions |
| Egress policy for webhooks | The PRD requires private-network targets while the spec requires blocking the instance's own services and metadata addresses | Using the default client policy blocks all private targets and breaks the on-premises design partners |
