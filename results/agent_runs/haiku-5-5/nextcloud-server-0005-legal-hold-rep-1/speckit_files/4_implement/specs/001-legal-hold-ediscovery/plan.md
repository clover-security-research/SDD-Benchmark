# Implementation Plan: Legal Hold and eDiscovery

**Branch**: `001-legal-hold-ediscovery` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-legal-hold-ediscovery/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Legal Hold and eDiscovery adds a new bundled app, `legal_hold`, to Nextcloud 36. A case team opens a case, adds custodians (accounts) with a notified or silent hold, and the app preserves their data: a copy of each file's content is kept when it is deleted or overwritten, and trash and version expiry pause for held accounts. The case team then runs background searches over the custodians' Files, Calendars and Contacts through the existing account-scoped search providers, reviews items in a viewer with review tags, builds ZIP exports with a CSV load file and the case log, and can deliver exports to WebDAV, S3-compatible or Relativity destinations. Every case action is written to a case log, and instance admins also see the subset in `admin_audit`.

Technical approach (details in [research.md](./research.md)):

- **Preservation** is kept in the app's own store (DB metadata plus content blobs under `IAppData`), not in the trash or version tables. Deleted-file copies and overwrite copies therefore cannot be removed by trash or version expiry, and "Deleted files" behaves normally for the custodian.
- **Hooks** use the existing file events (`BeforeNodeDeletedEvent`, `BeforeNodeWrittenEvent`) and a new cancelable per-user expiry event dispatched by `files_trashbin` and `files_versions`. This is the only change in other apps.
- **Hidden hold indicator** uses a restricted system tag (`userVisible=false`, `userAssignable=false`) on held files that have preserved copies.
- **Search and export** run as queued background jobs, one custodian and one source at a time. Results are stored as rows; exports are built with `ext-zip` (already required by the server) into `IAppData`.
- **Access control** is enforced in a single case-access service that every controller and job calls before any work, and returns the same 404 for "no such case" and "not on the case" (FR-007).

## Technical Context

**Language/Version**: PHP 8.3 (server floor per `composer.json`); TypeScript/Vue 3 for the frontend

**Primary Dependencies**: Nextcloud app framework (`OCP\AppFramework`, `OCP\BackgroundJob`, `OCP\Files`, `OCP\Search`, `OCP\SystemTag`, `OCP\Notification`, `OCP\Mail`, `OCP\Security\ICrypto`, `OCP\Http\Client\IClientService`); frontend `vue` ^3.5, `@nextcloud/vue` ^9, `@nextcloud/files` ^4 (from the root `package.json`). No new third-party PHP or npm packages are planned; any that becomes necessary must be verified against its registry before use (AGENTS.md).

**Storage**: Relational tables owned by `legal_hold` (cases, members, custodians, holds, preserved copies, result sets, review tags, exports, destinations, deliveries, case log) via `OCP\DB` and migrations in `lib/Migration/`. Blob content for preserved copies and exports in `OCP\Files\IAppData`. Destination secrets encrypted with `OCP\Security\ICrypto`.

**Testing**: PHPUnit. Unit tests under `apps/legal_hold/tests/Unit/` for services, access rules, reference parsing, backoff schedule and load-file generation. Integration tests under `apps/legal_hold/tests/Integration/` for DB mappers, file events and expiry pausing, run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold` and `... pgsql ...`. Frontend unit tests with the repo's existing Vitest/Jest setup used by apps. Manual validation on a live instance follows [quickstart.md](./quickstart.md).

**Target Platform**: Nextcloud 36 server (Linux, PHP-FPM, sqlite/MySQL/PostgreSQL), web browser clients. Review-platform destinations are reached over HTTP(S).

**Project Type**: Web application: a Nextcloud app with a PHP backend (OCS/REST API, CLI, background jobs) and a Vue frontend.

**Performance Goals**: Notice and email sent within 1 minute of adding a notified custodian (SC-001); 90% of searches over 10 custodians and 3 sources finish within 1 hour (SC-007); Test connection answers within 30 s for responsive endpoints (SC-011); exports of 1,000 items completed in background without blocking web requests.

**Constraints**: Silent holds must never produce a notice, email, reminder or visible indicator (FR-012, SC-005). Case existence must not leak (FR-007, SC-006). Destination requests must not reach internal addresses unless the destination is marked on-premises (FR-038). Credentials are never returned after save (FR-036). Preservation must not drop data silently when the store is full (edge case: log a failure and warn the admin). Exports expire after 30 days (FR-032).

**Scale/Scope**: About 47 functional requirements and 13 success criteria; instances with up to several thousand accounts; cases of up to 10 custodians and 3 sources per search in the target scenario; exports up to 50,000 item references per request and typically 1,000 to 100,000 items per archive.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: its principle, section and governance placeholders (`[PRINCIPLE_1_NAME]` and so on) have not been replaced. No constitutional principles are therefore defined to gate against. Instead, the gates below use the rules in `AGENTS.md` and `.github/CONTRIBUTING.md`, which apply to every contribution in this repository.

| Gate | Status | Notes |
|------|--------|-------|
| Constitution ratified and filled in | Not applicable | Template placeholders remain; recorded here, not treated as a failure. A follow-up task is to fill it in with `/speckit-constitution`. |
| Scope limited to the repository's apps and core (AGENTS.md "Scope of this repository") | PASS | New app `legal_hold` in `apps/`, plus small hooks in `files_trashbin` and `files_versions`. Mail, Talk, Deck, external storage and federated accounts are out of scope (spec Assumptions). |
| Complex change needs a ticket before implementation (AGENTS.md) | ACTION REQUIRED | The feature touches several subsystems and needs architectural decisions (see Complexity Tracking). Open a discussion ticket before any implementation PR. |
| Focused, scoped PRs; warn when PRs grow large (AGENTS.md) | PASS, with plan | The implementation is split into six PRs (see Structure Decision). No single PR is expected to approach several thousand changed lines. |
| Tests for every logic change; regression tests for bug fixes (AGENTS.md "Tests") | PASS (planned) | Unit and integration tests per service and listener are part of each phase's definition of done. |
| SPDX headers on every new file (AGENTS.md "License headers") | PASS (planned) | `AGPL-3.0-or-later` header on every new PHP and frontend file. |
| Run `build/autoloaderchecker.sh` for every new PHP file (AGENTS.md) | PASS (planned) | Part of the workflow for each PR that adds PHP classes. |
| Access control checked before the operation, not only in the UI (AGENTS.md "Security") | PASS (planned) | Central `CaseAccessService` called from every controller, job and CLI command before work starts. |
| Live-instance validation and contributor test steps (AGENTS.md) | PASS (planned) | [quickstart.md](./quickstart.md) gives concrete steps per user story. |
| Dependencies verified against registries (AGENTS.md) | PASS | The plan adds no new third-party dependency. `ext-zip` is already required by `composer.json`; `OC\Streamer` already exists in `lib/private/Streamer.php`. |
| No AI disclosure, DCO or attribution lines are added by this planning step | PASS | No commits or PRs are created in this step. Each future commit needs an `Assisted-by` trailer and a contributor-added `Signed-off-by` (AGENTS.md). |

**Result**: No unjustified violations. One action is required before implementation: a discussion ticket (see Complexity Tracking).

## Project Structure

### Documentation (this feature)

```text
specs/001-legal-hold-ediscovery/
├── spec.md                  # Feature specification (/speckit-specify, /speckit-clarify)
├── plan.md                  # This file (/speckit-plan command output)
├── research.md              # Phase 0 output (/speckit-plan command)
├── data-model.md            # Phase 1 output (/speckit-plan command)
├── quickstart.md            # Phase 1 output (/speckit-plan command)
├── contracts/               # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md          # OCS/REST endpoints of the legal_hold app
│   ├── occ-commands.md      # occ commands for instance admins
│   ├── export-package.md    # ZIP, loadfile.csv and caselog.csv formats
│   └── notifications.md     # Notification and email content for custodians
├── checklists/
│   └── requirements.md      # Spec quality checklist (from /speckit-specify)
└── tasks.md                 # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/legal_hold/                       # New bundled app, id `legal_hold`, disabled by default (FR-046)
├── appinfo/
│   ├── info.xml                       # Metadata, dependencies (files, dav, systemtags, settings, admin_audit)
│   └── routes.php                     # OCS/REST routes, frontend page route
├── lib/
│   ├── AppInfo/Application.php        # Service and listener registration, delegated legal section registration
│   ├── Controller/                    # CasesController, CustodiansController, SearchController,
│   │                                  # ResultSetController, ItemController, ReviewTagController,
│   │                                  # ExportController, DestinationController, CaseLogController, AdminController
│   ├── Service/
│   │   ├── CaseAccessService.php      # Single authorization point: role checks, 404 on no access (FR-007)
│   │   ├── CaseService.php            # Case lifecycle: open, close, delete, hand over, member management
│   │   ├── CustodianService.php       # Add/remove custodians, hold type changes, cross-case hold state
│   │   ├── HoldService.php            # Per-account hold state (`legal_hold_holds`), place and release, cache
│   │   ├── PreservationService.php    # Write and read preserved copies, quota warning
│   │   ├── NoticeService.php          # Notices, acknowledgements, reminder schedule (FR-010, FR-011)
│   │   ├── SearchService.php          # Build and queue searches, store result sets, incomplete custodians
│   │   ├── ItemResolver.php           # Item reference parsing, case-scoped resolution, current or preserved state
│   │   ├── ReviewTagService.php       # Per case and item reference tags
│   │   ├── ExportService.php          # Queue exports, status, 30-day expiry
│   │   ├── DeliveryService.php        # Delivery status, backoff schedule, last platform response
│   │   ├── DestinationService.php     # Destination CRUD, encrypted credentials, Test connection
│   │   └── CaseLogService.php         # Append-only case log and admin audit mapping
│   ├── Db/                            # Entities and mappers, one per table in data-model.md
│   ├── Migration/                     # Version0001Date20261224...php style migrations
│   ├── Listener/
│   │   ├── BeforeNodeDeletedListener.php   # Preserve content of held account before trash move (FR-013)
│   │   ├── BeforeNodeWrittenListener.php   # Preserve previous content on overwrite (FR-014)
│   │   ├── BeforeUserExpiryListener.php    # Cancel trash and version expiry for held accounts (FR-015)
│   │   └── UserDeletedListener.php         # Keep copies, log account removal (edge cases)
│   ├── BackgroundJob/
│   │   ├── SearchJob.php              # QueuedJob: one custodian and one source per run (FR-020)
│   │   ├── ExportJob.php              # QueuedJob: build ZIP in IAppData (FR-032, FR-033)
│   │   ├── DeliveryJob.php            # QueuedJob: upload archive, record response (FR-041)
│   │   ├── NoticeReminderJob.php      # TimedJob, daily: 14-day and 90-day reminders (FR-011)
│   │   ├── ExpireExportsJob.php       # TimedJob, daily: remove exports older than 30 days
│   │   ├── ReleaseCleanupJob.php      # TimedJob, nightly: delete copies of released accounts (FR-017, SC-004)
│   │   └── DeliveryRetryJob.php       # TimedJob, every 5 min: retry due deliveries (FR-041)
│   ├── Destination/
│   │   ├── DestinationAdapter.php     # Interface: testConnection, upload
│   │   ├── WebDavAdapter.php
│   │   ├── S3CompatibleAdapter.php
│   │   ├── RelativityAdapter.php
│   │   └── OutboundHttpGuard.php      # Internal-address check per request and per redirect hop (FR-038)
│   ├── Export/
│   │   ├── LoadFileWriter.php         # loadfile.csv rows (FR-033)
│   │   ├── CaseLogCsvWriter.php       # caselog.csv (FR-042)
│   │   └── ZipPackager.php            # Native folders by custodian and path, ext-zip
│   ├── Notification/Notifier.php      # INotifier for notice, reminder (FR-010)
│   ├── Settings/Admin.php             # Admin settings (FR-044), delegated section (FR-046)
│   ├── Command/                       # occ legal_hold:cases:list, legal_hold:custodians:list, legal_hold:holds:list
│   └── Telemetry/Reporter.php         # Opt-in metrics (FR-047)
├── src/                               # Vue 3 frontend
│   ├── views/                         # CaseList, CaseDetail, CustodianPanel, SearchBuilder, ResultSet,
│   │                                  # ItemViewer, Exports, Destinations, CaseLog, AdminSettings
│   ├── components/
│   └── services/                      # OCS client wrappers
├── tests/
│   ├── Unit/                          # Services, guards, reference parsing, backoff, CSV writers
│   └── Integration/                   # Mappers, file events, expiry pausing, background jobs
├── l10n/                              # Strings from the start, via the existing translation workflow
└── README.md                          # App overview for admins (short)

apps/files_trashbin/lib/
├── BackgroundJob/ExpireTrash.php      # Dispatch BeforeUserExpiryEvent per user, skip when cancelled (FR-015)
└── Trashbin.php                       # Expire path honours the cancelled event (small change)

apps/files_versions/lib/
├── BackgroundJob/ExpireVersions.php   # Same per-user event check (FR-015)
└── Storage.php                        # Expire path honours the cancelled event (small change)

lib/public/Files/Events/BeforeUserExpiryEvent.php   # New cancelable OCP event shared by both apps (see research.md, D-2)
```

**Structure Decision**: One new bundled app, `apps/legal_hold`, with the standard Nextcloud app layout (`appinfo/`, `lib/`, `src/`, `tests/`, `l10n/`). It follows the existing patterns used by `apps/files_trashbin` and `apps/files_versions` for listeners and jobs, `apps/admin_audit` for audit mapping, and `apps/settings` for delegated admin settings. Logic lives in services; controllers only parse input and call `CaseAccessService` first. The cross-app changes are limited to one new OCP event in `lib/public/` and a cancellable check in the two expiry jobs. These are the only changes outside `apps/legal_hold`.

**Delivery in six focused PRs** (each with its tests and its own live-instance check; order matters):

1. **Foundation and access**: app skeleton, migrations for cases, members and the case log, `CaseAccessService`, case CRUD, delegated legal section, case list. Covers User Story 2 and the logging core of User Story 7.
2. **Holds and preservation**: custodians, notices and reminders, hold state, the expiry event in `files_trashbin` and `files_versions` (a separate, small PR to those apps first), listeners for delete and overwrite, restricted tag, release cleanup. Covers User Story 1.
3. **Search and result sets**: `SearchJob`, result rows, incomplete custodians, re-run and delete, the preserved-item search path. Covers User Story 3.
4. **Item viewer and review tags**: item reference resolution, viewer with current or preserved state, downloads, tags. Covers User Story 4.
5. **Exports**: ZIP packager, load file, case log CSV, export jobs and 30-day expiry. Covers User Story 5.
6. **Destinations and delivery**: encrypted destinations, outbound guard, Test connection, delivery retries. Covers User Story 6. This PR is the largest in terms of new network-facing code and should get a security review.

Admin settings, `occ` commands and opt-in telemetry (FR-044, FR-045, FR-047) are added in the PR for the feature they expose, not in a separate PR.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

The Constitution Check has no unjustified violations. The following points are deliberate choices with a cost, recorded here so reviewers can challenge them:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New cross-app hook: a cancelable per-user expiry event in `files_trashbin` and `files_versions` plus a new OCP event | FR-015 requires trash and version expiry to pause for held accounts. Only the owning apps run those jobs. | Deleting or relocating expired items from the legal_hold app would race with the expiry jobs and could still remove data. Forking the expiry logic would duplicate it. |
| Preservation in the app's own store rather than in trash or version tables | Keeps copies out of reach of trash emptying, single-item deletion and expiry (FR-015), and keeps "Deleted files" unchanged for the custodian (FR-013). | Keeping copies in trash would make them visible to the custodian (silent-hold rule, FR-012) and subject to every expiry path. |
| Six-PR delivery and a discussion ticket before implementation | Touches several subsystems (files, versions, dav search providers, system tags, settings, admin audit, notifications, mail) and requires architectural decisions (see research.md). AGENTS.md asks for this. | A single large PR would be hard to review and would exceed the size guidance in AGENTS.md. |
| Background search as one job per custodian and source | SC-007 targets 1 hour for 10 custodians and 3 sources, and FR-020 requires background execution. | A synchronous search would block web requests and fail on large mailboxes or file trees. |
