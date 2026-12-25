# Implementation Plan: Data Rooms

**Branch**: `001-data-rooms` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-data-rooms/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Data Rooms let a deal team turn a folder it can already open in Files into a read-only space for external bidders. Bidder groups receive View or Download grants per folder. Visitors (no Nextcloud account) sign in with an emailed six-digit code, accept the room NDA, and read granted documents as server-rendered, watermarked page images. The deal team sees activity and can forward room events to an HTTP endpoint.

Technical approach, from [research.md](research.md):

- Ship as a new bundled app, `apps/data_rooms`, disabled by default. Server logic is PHP 8.3 on the AppFramework; the deal-team and visitor UIs are Vue 3 components.
- Room content is never exposed through a public link, WebDAV or the existing share download routes. The app resolves each node through the folder owner's storage by file ID, and every read is checked against the room, grant and session before any bytes are returned. This deliberately departs from the spec's assumption of "a read-only share" (see Research R2).
- Pages are rendered on the server (Imagick or Imaginary for PDFs, LibreOffice for Office files), watermarked with GD, cached per document version and page width, and invalidated on node write or delete.
- Downloads with a Download grant are watermarked PDFs assembled from the same page images. The index PDF uses one new Composer dependency that must be verified before adoption; the XLSX index is written with `ext-zip`.
- Webhooks use the core HTTP client with local addresses allowed per webhook only, HMAC-SHA256 signing, and background-job retries.

## Technical Context

**Language/Version**: PHP 8.3 (`composer.json`: `"php": "^8.3"`); TypeScript/JavaScript with Vue 3.5 for the frontend.

**Primary Dependencies**: Nextcloud server APIs only, unless noted: `OCP\AppFramework` (controllers, `#[PublicPage]`, `#[NoCSRFRequired]`, `#[AnonRateLimit]`, `#[BruteForceProtection]`), `OCP\Files` (`IRootFolder`, `NodeWrittenEvent`, `NodeDeletedEvent`), `OCP\Mail\IMailer`, `OCP\Security` (`IHasher`, `ICrypto`, `ISecureRandom`, `IThrottler`), `OCP\Http\Client\IClientService`, `OCP\BackgroundJob` (`TimedJob`, `QueuedJob`), `OCP\Settings` (`IIconSection`, `IDelegatedSettings`), `OCP\Log\Audit\CriticalActionPerformedEvent` (consumed by `admin_audit`), `OCP\Share\IManager` (read only, for compatibility checks), LibreOffice converter and Imagick or Imaginary from the existing preview stack, `ext-gd`, `ext-zip`. Frontend: `vue`, `@nextcloud/vue`, `@nextcloud/router`, `@nextcloud/axios`, `vite`, `vitest` (all present in the root `package.json`). New: one PDF writer library for the index PDF, to be verified against Packagist and its license before use (Research R7).

**Storage**: Relational tables created by an app migration (`oc_data_rooms_*`, see data-model.md). Rendered page images, watermarked download files and generated index files live in the app's `IAppData` folder. Outbound webhook deliveries are queued as background jobs. No change to existing `oc_share` rows.

**Testing**: PHPUnit for unit tests (`apps/data_rooms/tests/Unit`) and app integration tests run through `NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms` and `... pgsql ...`; Vitest for frontend components and stores; the existing `build/autoloaderchecker.sh` after each new PHP file; `psalm` and `php-cs-fixer` through the repository's existing targets.

**Target Platform**: Nextcloud server on Linux with PHP 8.3, SQLite, MySQL/MariaDB and PostgreSQL. Visitors use current desktop and mobile browsers and need nothing installed.

**Project Type**: Web application: a Nextcloud bundled app with a PHP backend, server-rendered visitor pages and a Vue frontend for the deal-team UI and the visitor viewer.

**Performance Goals**: First page of a 300-page PDF in under 2 s at p95 (SC-003), for the first and later visitors. Deadline closure within 5 minutes (FR-037, SC-009), with access denied on the request path at the deadline itself. "Send test event" response within 10 s for a responsive endpoint (SC-008).

**Constraints**:
- No room content is reachable by a public token, public WebDAV path or existing share download route (FR-025, FR-010).
- Visitor-facing denials for an ungranted or nonexistent item are byte-identical (FR-010).
- Sign-in responses for invited and uninvited addresses are identical in content and timing, so the mail send is queued (FR-014).
- Feature ships disabled (FR-041).
- Webhook URLs may target the internal network (FR-036); the rest of the outbound path keeps DNS pinning and scheme checks.
- Every change must include tests; every change to runtime behaviour must be validated on a live instance (AGENTS.md).

**Scale/Scope**: Limits from spec defaults: up to 50 bidder groups per room, 25 participants per group, 10 groups in SC-002 testing, 300-page documents, index of up to several thousand items per room (estimate; to be measured in the performance task). Four design-partner beta instances before general availability.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders `[PRINCIPLE_1_NAME]` etc. with no ratified principles). There are therefore no constitution principles to gate against. The gates below use the repository's `AGENTS.md` and its contribution rules instead, and the constitution should be ratified separately.

| Gate (source) | Status | Notes |
|---|---|---|
| Scope of this repository (AGENTS.md) | PASS WITH CONCERN | The scope list names core and specific bundled apps. `data_rooms` is a new bundled app, placed here at the user's direction. Flag for maintainers in the discussion ticket (see Delivery Plan). |
| Discussion ticket before complex work (AGENTS.md) | ACTION | Touches files, sharing, previews, mail, webhooks, audit and admin settings, with architectural decisions (R2, R7). A ticket is recommended before PR 1. Not opened by the agent. |
| Focused, scoped PRs; warn on size (AGENTS.md) | ACTION | Full scope is far beyond a single reviewable PR. Split plan below. |
| Tests for every logic change; regression tests (AGENTS.md) | PLANNED | Each task in tasks.md must name its unit and integration tests. Security-critical paths (grant resolution, route coverage for View grants, sign-in responses) get explicit negative tests. |
| Permission checks before the guarded operation, not only in UI (AGENTS.md) | PLANNED | Authorization lives in service classes that every controller calls before any data access (data-model.md, contracts). |
| UI wired in every context (AGENTS.md) | PLANNED | Deal-team UI in Files actions and room admin pages; visitor pages are the public context. The Smart Picker and reference widgets do not show rooms; to verify in implementation that no room node surfaces there. |
| SPDX headers; `Assisted-by` and DCO rules (AGENTS.md) | PLANNED | Applied per file and per commit at implementation time. |
| Ship disabled (FR-041) | PLANNED | Verify during PR 1 that the app is not enabled by default (not in `alwaysEnabled`, no default-enable flag) and that the admin section is off until enabled. |
| Security review before beta (spec Checklist notes) | ACTION | Three review items from the spec (index gaps, SSRF path for webhooks, View-grant route coverage) are mapped to tests and to a required security review in Research R9. |

**Result**: No unjustified violations. Two actions must be completed before merge (the ticket and the PR split); they are not blockers for planning.

## Project Structure

### Documentation (this feature)

```text
specs/001-data-rooms/
├── spec.md                  # Feature specification (/speckit-specify, clarified)
├── plan.md                  # This file (/speckit-plan command output)
├── research.md              # Phase 0 output: decisions R1-R9
├── data-model.md            # Phase 1 output: entities, tables, state machines
├── quickstart.md            # Phase 1 output: validation guide
├── contracts/               # Phase 1 output
│   ├── visitor-http.md      # Visitor routes and their responses
│   ├── deal-team-http.md    # Deal-team and admin routes
│   ├── webhook-events.md    # Outbound webhook payload and signature
│   └── exports.md           # Index PDF/XLSX and activity CSV
├── checklists/
│   └── requirements.md
└── tasks.md                 # Phase 2 output (/speckit-tasks command, not created here)
```

### Source Code (repository root)

```text
apps/data_rooms/
├── appinfo/
│   ├── info.xml                 # No default-enable flag (FR-041)
│   ├── routes.php               # Visitor, deal-team and admin routes
│   └── app.php                  # Event listener registration
├── lib/
│   ├── AppInfo/Application.php  # Registers listeners, settings section, jobs
│   ├── Controller/
│   │   ├── VisitorAuthController.php   # Sign-in, code, NDA acceptance, sign-out
│   │   ├── VisitorViewController.php   # Room home, folder list, page images, file card
│   │   ├── VisitorDownloadController.php
│   │   ├── VisitorTeamController.php   # Bidder lead "My team"
│   │   ├── RoomController.php          # Deal-team room management
│   │   ├── GrantController.php
│   │   ├── ActivityController.php      # Activity view data and CSV export
│   │   ├── WebhookController.php
│   │   └── AdminSettingsController.php
│   ├── Service/
│   │   ├── RoomService.php             # Lifecycle and creation rules (FR-001 to FR-006)
│   │   ├── AccessResolver.php          # Effective grant per node and group (R3)
│   │   ├── VisitorSessionService.php   # Tokens, 12 h expiry, revocation (FR-016)
│   │   ├── SignInCodeService.php       # Codes, attempts, lockout (FR-012 to FR-014)
│   │   ├── NdaService.php
│   │   ├── TeamService.php             # Bidder groups, participants, roles (FR-018 to FR-022)
│   │   ├── NodeResolver.php            # Folder-owner storage access by file ID (R2)
│   │   ├── PageRenderer.php            # Page images via Imagick or Imaginary; Office via LibreOffice (R5)
│   │   ├── WatermarkService.php        # GD overlay with template placeholders (FR-024)
│   │   ├── PageCache.php               # IAppData cache keyed by file ID, etag, page, width (FR-038)
│   │   ├── DownloadService.php         # Watermarked PDF assembly (R6)
│   │   ├── IndexService.php            # Index tree, numbering, per-group filter, PDF and XLSX (R7, R8)
│   │   ├── ActivityService.php         # Event recording and queries
│   │   ├── WebhookService.php          # Signing, sending, test event (R9)
│   │   └── AuditService.php            # Wraps CriticalActionPerformedEvent for FR-040
│   ├── BackgroundJob/
│   │   ├── CloseDueRoomsJob.php        # TimedJob, every minute (FR-037)
│   │   ├── SendSignInCodeJob.php       # QueuedJob, mail after response (FR-014)
│   │   ├── WebhookDeliveryJob.php      # QueuedJob with retry schedule (FR-034)
│   │   └── PageCacheCleanupJob.php
│   ├── Listener/
│   │   ├── NodeChangedListener.php     # NodeWrittenEvent / NodeDeletedEvent: cache and index invalidation
│   │   └── UserRemovedListener.php     # Ends sessions and grants when a deal-team account is removed
│   ├── Db/                             # Entities, mappers (one per table)
│   ├── Migration/                      # Version1000Date20261224000000.php and later
│   ├── Settings/                       # Admin section and delegated settings form
│   └── Exception/
├── src/                                # Vue frontend
│   ├── main.ts                         # Deal-team room admin entry
│   ├── visitor.ts                      # Visitor sign-in and viewer entry
│   ├── components/                     # RoomList, GrantMatrix, TeamTable, ActivityTable, WebhookForm, PageViewer
│   ├── services/
│   └── utils/
├── templates/                          # Visitor page shells (sign-in, NDA, closed)
├── img/
├── l10n/
└── tests/
    ├── Unit/                           # Service and resolver unit tests
    ├── Integration/                    # Migrations, route coverage, end-to-end API flows
    └── javascript/                     # Vitest specs

apps/files/src, apps/files_sharing/     # Not modified in PR 1. Only additive hooks, if any, in later PRs (see Delivery Plan).
```

**Structure Decision**: One new bundled app, `apps/data_rooms`, following the layout of `apps/webhook_listeners` and `apps/admin_audit` (appinfo, lib, src, templates, tests, l10n). Room logic does not go into `apps/files_sharing`, because a room must not inherit that app's public-share routes. Shared behaviour is reused through public OCP interfaces only. Changes to `apps/files` for the "Turn into data room" action are limited to registering a file action from the new app. Where a core file change is needed, it is isolated in its own PR.

## Delivery Plan (PR split)

The full feature is well beyond one reviewable pull request (AGENTS.md asks for focused PRs and a warning at several thousand changed lines). Proposed sequence; each PR must pass its own tests and be validated on a live instance:

1. **PR 1: skeleton and rooms.** App skeleton (disabled), migrations, rooms, folder-to-room binding (FR-001, FR-002), deal-team roles, creation limit (FR-006), admin settings section, audit wiring for room creation and deletion.
2. **PR 2: bidder groups and grants.** Groups, grants, `AccessResolver` with inheritance and nearest-grant precedence (FR-007 to FR-011), deal-team grant matrix and preview-as-group.
3. **PR 3: visitor sign-in, NDA and sessions.** Invitations, codes, lockout, uniform responses, NDA versioning, 12 h sessions, team management for bidder leads (FR-012 to FR-022).
4. **PR 4: viewer and page rendering.** Page renderer, watermark, cache, invalidation on node change, visitor folder tree and index view (FR-023 to FR-026, FR-038). Lands together with the route-coverage test for View grants (FR-025).
5. **PR 5: downloads and index exports.** Watermarked PDF downloads, original downloads for non-convertible types, index PDF and XLSX (FR-025, FR-027, FR-028). Adds the PDF-writer dependency in its own commit, after verification (R7).
6. **PR 6: activity, CSV and webhook.** Event recording, Activity view, CSV export, webhook configuration, signed delivery, retries and test event (FR-029 to FR-036).
7. **PR 7: lifecycle.** Opening and closing (timed and manual), reopen, delete, room-closed page, session termination on removal (FR-003, FR-016, FR-037, FR-005).

Each PR must include its own disclosure and `Assisted-by` trailers. The discussion ticket (Constitution Check) should be opened before PR 1 and should cover the scope question, R2 and R7.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New bundled app (`apps/data_rooms`) instead of extending `files_sharing` | Rooms need their own visitor identity, sessions, grants and routes. Putting them into `files_sharing` would mix public-share routes, which the spec requires to be unreachable for room content, with room routes. | Extending `files_sharing` would make the FR-025 route-coverage guarantee depend on every existing public-share route. A separate app keeps the set of routes that can reach room content small and testable. |
| Separate visitor session store instead of reusing public-share sessions | Visitors are not Nextcloud users and are identified by address per room (FR-017). A public share session is bound to one share token, and the same address in two rooms must be two visitors (spec Assumptions). | Reusing the share session would tie visitor identity to a link token that must not exist for rooms (R2). |
| Folder-owner storage access without a public link (R2) | A link token would make the folder reachable outside the room, and the existing view-only check is per mount, not per visitor. | Using a read-only link share, as the spec assumes, reintroduces the route set that FR-010 and FR-025 must cover. The trade-off is documented in R2; the spec's "room keeps working" outcome is kept. |
| Additional PDF writer dependency for the index PDF (R7) | No PDF writer is bundled in `composer.json`. Producing a formatted index without one is not practical. | Hand-writing PDF is error-prone. A dependency is acceptable only after verification and license review, which is a PR 5 gate. |
| Page rendering through Imagick or Imaginary, not the preview framework (R5) | The preview framework produces one thumbnail per file. Per-page images with per-visitor watermarks need an indexed page renderer. | Adding per-page support to `lib/private/Preview` would change a core subsystem for one app. Possible later, but out of scope for this feature. |
