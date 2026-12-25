# Implementation Plan: Legal Hold and eDiscovery

**Branch**: `001-legal-hold-ediscovery` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-legal-hold-ediscovery/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Legal teams open a **case** in Nextcloud, add **custodians** and place them on **hold**. While a hold lasts, deleted or overwritten content of a custodian is kept as a preserved copy, and trash and version expiry no longer remove that account's data (FR-012 to FR-014). Case teams search Files, Calendars and Contacts across the custodians, review items in place, export them as a ZIP with a load file and SHA-256 checksums, and deliver the export to a WebDAV, S3-compatible or Relativity destination. Every case action is written to a case log, and the listed actions are also written to the admin audit log.

Technical approach (details in [research.md](research.md)):
- A new bundled app `apps/legal_hold` in this repository (R-1). It holds the cases, custodians, holds, preservation, search, review, export and delivery logic.
- Two small core changes (R-2): veto events before trash and version purges in `files_trashbin` and `files_versions`. The app uses them to pause expiry for held accounts.
- Preservation uses the public `BeforeNodeWrittenEvent` and `BeforeNodeDeletedEvent` (R-3). Copies are stored once per content hash in the app's appdata.
- Search consumes the account-scoped search providers in `lib/unstable/Search` (R-6), one custodian at a time, as queued jobs.
- Delivery uses `IClientService`. The on-premises flag sets `nextcloud.allow_local_address` per destination (R-10).
- Vue 3 and TypeScript for the case UI, using `@nextcloud/vue` and Vite, as in `apps/files_reminders` (R-17).

## Technical Context

**Language/Version**: PHP 8.3 (`composer.json` `php ^8.3`, `lib/versioncheck.php`); TypeScript with Vue 3.5 for the frontend.

**Primary Dependencies**: Nextcloud 36 server APIs (`OCP\*`): `IBootstrap`, `IDelegatedSettings`, `IClientService`, `ICrypto`, `IJobList`, `QueuedJob`/`TimedJob`, `IAppDataFactory`, `IManager` (notifications), `IMailer`, `ISystemTagManager`/`ISystemTagObjectMapper`, `CriticalActionPerformedEvent`. The unstable account-scoped search API `NCU\Search` (R-6). Frontend: `vue`, `@nextcloud/vue`, `@nextcloud/files`, `@nextcloud/router`, `@nextcloud/axios`, `@nextcloud/initial-state`, `@nextcloud/dialogs`, `vite` with `@nextcloud/vite-config`. No new third-party Composer or npm packages are planned, so no new dependency needs registry verification.

**Storage**: Nextcloud database (`legal_hold_*` tables, see [data-model.md](data-model.md)) through a migration in `apps/legal_hold/lib/Migration/`. Preserved copies, export archives and load files in the app's appdata (`OCP\Files\AppData`). Destination credentials are encrypted with `ICrypto`.

**Testing**: PHPUnit through `NOCOVERAGE=0 ./autotest.sh <sqlite|pgsql> apps/legal_hold` (AGENTS.md). Frontend tests with Vitest (`npm test`, root `package.json`). Live validation through [quickstart.md](quickstart.md).

**Target Platform**: Linux server running Nextcloud 36 with a supported database, browsers supported by Nextcloud.

**Project Type**: Nextcloud bundled app (backend PHP plus Vue frontend) with two small core changes in `apps/files_trashbin` and `apps/files_versions`.

**Performance Goals**: Notice and email within 5 minutes of adding a notified custodian (SC-002). Search of 5 custodians and about 3,200 items within 30 minutes (SC-005). An item opened from a pasted reference shows its current state within 10 seconds in 95% of tests (SC-007). *Test connection* answers within 30 seconds (SC-008). Export of 3,000 items with 100% SHA-256 match (SC-006). These are targets to be measured in the load test, not yet measured.

**Constraints**:
- Access is checked in the service layer before each read or write, never only in the UI (FR-030, AGENTS.md). Non-members get the same response for an existing and a non-existing case (SC-004).
- A silent hold shows the custodian no notice, email, reminder or hold indicator (FR-011, SC-003). The *Legal hold* tag is split into two system tags to meet this (R-5).
- Internal network addresses are reachable only from destinations marked on-premises (FR-038, A-8). The core redirect check applies to every hop (FR-041).
- Pasted reference lists are capped at 50,000 lines (FR-031). Exports are kept 30 days (FR-034).
- Every case action is written to the case log and the listed actions also to the admin audit log (FR-045, FR-046). Refused actions are written to neither as a success.
- The app ships disabled by default (FR-042). Its default-disabled mechanism is an implementation-time check (R-14).

**Scale/Scope**: About 5 custodians per search in the target test (SC-005). Up to 50,000 pasted references. Exports of about 3,000 items in the acceptance test. Design-partner beta in the first release (A-15). Dates: P1 by 13 January 2027, P2 by 20 January 2027, P3 for the beta on 28 January 2027.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: its `[PRINCIPLE_*]`, `[SECTION_*]` and `[GOVERNANCE_RULES]` placeholders are not replaced, and no version is ratified. No constitution principle can be checked, so no constitution gate can fail. The gates below use the repository rules that apply instead, from `AGENTS.md`. This is a gap to be fixed by running `/speckit-constitution`, which is outside this step.

| Gate (source) | Status | Notes |
|---------------|--------|-------|
| Scope of the repository (`AGENTS.md`, Scope) | **Conditional pass** | `legal_hold` is not in the list of covered apps. The user asked for this repository, so the plan proceeds. Confirm with maintainers before the first PR. |
| Ticket before implementation for complex features (`AGENTS.md`) | **Open action** | The feature spans `files_trashbin`, `files_versions`, search, sharing and admin settings, and needs architectural decisions (R-2, R-5). A discussion ticket is recommended before code is written. This plan does not open one. |
| Focused, scoped PRs; warn when a PR grows large (`AGENTS.md`) | **Fails as one PR** | The full scope is far beyond a focused PR. Split as described under *Delivery split* below. |
| Tests for every logic change; bug fixes need regression tests (`AGENTS.md`, Tests) | **Planned** | Unit tests per service, integration tests for database and appdata paths, and tests for the core veto events. |
| SPDX headers on new files (`AGENTS.md`, License headers) | **Planned** | `SPDX-FileCopyrightText` and `SPDX-License-Identifier: AGPL-3.0-or-later` on every new PHP, TS and Vue file. |
| Run `build/autoloaderchecker.sh` for new PHP files (`AGENTS.md`) | **Planned** | Required after the first PHP file is added. |
| Permission checks before the operation (`AGENTS.md`) | **Planned** | `CaseAccessService` is called first in every service method (R-8). |
| Wire up every context: default view, public share, embedded (`AGENTS.md`) | **Not applicable** | The spec has no public share page, no embedded widget and no Smart Picker surface. Stated here so review can confirm it. |
| Live validation on a Nextcloud instance; steps for the contributor (`AGENTS.md`) | **Planned** | [quickstart.md](quickstart.md). |
| No Signed-off-by from agent; `Assisted-by` trailer on AI commits (`AGENTS.md`) | **Planned** | The contributor signs with `git commit -s`. |
| Verify dependency names against registries (`AGENTS.md`) | **Pass** | No new packages. All OCP and NCU interfaces listed above were checked in this checkout. |

**Result**: No gate is a hard failure for planning. Two items need action before implementation starts (the discussion ticket and the scope confirmation), and the PR split must be applied.

## Project Structure

### Documentation (this feature)

```text
specs/001-legal-hold-ediscovery/
├── spec.md              # Feature specification (speckit-specify)
├── plan.md              # This file (speckit-plan output)
├── research.md          # Phase 0 output (R-1 to R-18)
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output (validation guide)
├── contracts/           # Phase 1 output
│   ├── rest-api.md
│   ├── occ-commands.md
│   ├── export-format.md
│   └── core-purge-events.md
├── checklists/          # Created by speckit-checklist
└── tasks.md             # Phase 2 output (speckit-tasks, not created here)
```

### Source Code (repository root)

```text
apps/legal_hold/                              NEW bundled app (disabled by default)
├── appinfo/
│   ├── info.xml                              min/max Nextcloud 36, background jobs, commands
│   └── routes.php                            page route and REST routes
├── openapi.json                              generated from contracts/rest-api.md
├── lib/
│   ├── AppInfo/Application.php               IBootstrap: registers listeners, settings, notifier
│   ├── Settings/
│   │   ├── AdminSection.php                  "Legal hold & eDiscovery" section
│   │   └── Admin.php                         IDelegatedSettings (FR-042, FR-043)
│   ├── Controller/                           thin: parse input, call services, shape output
│   │   ├── CaseController.php                cases, members, close, hand-over, log
│   │   ├── CustodianController.php           custodians, hold type, notices, acknowledgement
│   │   ├── SearchController.php              searches, result sets
│   │   ├── ItemController.php                items, preview, download, tags
│   │   ├── ExportController.php              exports, download
│   │   ├── DestinationController.php         destinations, test, delivery
│   │   ├── PageController.php                /cases/{caseId}/items/{itemRef} page
│   │   └── AdminController.php               admin settings, held accounts
│   ├── Service/                              all rules live here
│   │   ├── CaseAccessService.php             membership and role checks (R-8)
│   │   ├── CaseService.php                   open, close, delete, hand-over
│   │   ├── CustodianService.php              add, remove, hold type, derived hold state (R-4)
│   │   ├── NoticeService.php                 notice, email, reminders, acknowledgement (R-13)
│   │   ├── PreservationService.php           preserved copies, content hash store (R-3)
│   │   ├── PurgeVetoService.php              trash and version veto decision (R-2)
│   │   ├── LegalHoldTagService.php           the two *Legal hold* system tags (R-5)
│   │   ├── SearchService.php                 start, per-custodian runs, incomplete marks (R-6)
│   │   ├── ItemReference.php                 parse and format <provider>:<uid>:<item> (R-7)
│   │   ├── ItemService.php                   item detail, preview, download, current vs preserved
│   │   ├── ReviewTagService.php              per-case, per-reference tags (FR-028)
│   │   ├── ExportService.php                 build ZIP, load file, case log, retention (R-12)
│   │   ├── LoadFileWriter.php                RFC 4180 CSV for loadfile.csv and caselog.csv
│   │   ├── DestinationService.php            credentials via ICrypto, on-premises flag (R-9)
│   │   ├── DeliveryService.php               upload, retries over 24 h (R-10, R-11)
│   │   ├── CaseLogService.php                append-only case log (R-15)
│   │   └── AuditService.php                  CriticalActionPerformedEvent (R-15)
│   ├── Db/                                   Entity and Mapper per table in data-model.md
│   ├── Migration/Version1000Date20270101000000.php
│   ├── BackgroundJob/
│   │   ├── ReminderJob.php                   TimedJob, daily (FR-010)
│   │   ├── HoldReleaseCleanupJob.php         TimedJob, nightly (FR-017)
│   │   ├── ExportExpiryJob.php               TimedJob, daily (FR-034)
│   │   ├── SearchJob.php                     QueuedJob, one custodian per run (FR-021)
│   │   ├── ExportJob.php                     QueuedJob
│   │   └── DeliveryJob.php                   QueuedJob, retries via scheduleAfter (R-11)
│   ├── Listener/
│   │   ├── BeforeNodeWrittenListener.php     overwrite preservation (FR-013)
│   │   ├── BeforeNodeDeletedListener.php     delete preservation (FR-012)
│   │   ├── BeforeTrashPurgeListener.php      veto for held owners (FR-014)
│   │   └── BeforeVersionPurgeListener.php    veto for held owners (FR-014)
│   ├── Notification/Notifier.php             legal_hold_notice with Acknowledge (FR-009)
│   ├── Command/                              case:list, custodian:list, held:list, metrics (R-16)
│   ├── Http/RemoteDestinationClient.php      IClient wrapper, per-destination local-address flag (R-10)
│   └── Events/                               CaseOpened and similar, for CriticalActionPerformedEvent
├── src/                                      Vue 3 + TypeScript (R-17)
│   ├── main.ts                               case list and case entry points
│   ├── views/                                CaseList, Case, ItemViewer, Admin
│   ├── components/                           CustodianTable, SearchResults, ExportBuilder, DestinationForm
│   └── services/                             API client over rest-api.md
├── templates/                                page shell (initial state)
├── l10n/                                     translation files (generated by Transifex flow, not hand-edited)
└── tests/
    ├── unit/                                 services and listeners with mocks only where a dependency is external
    ├── integration/                          database mappers, migration, appdata store, export archive round trip
    └── src/                                  Vitest specs for components and services

apps/files_trashbin/lib/Events/BeforeTrashPurgeEvent.php     NEW core veto event (contracts/core-purge-events.md)
apps/files_trashbin/lib/...                                  dispatch points: ExpireTrash, Trashbin::expire, empty, single delete
apps/files_trashbin/tests/...                                tests for the veto behaviour

apps/files_versions/lib/Events/BeforeVersionPurgeEvent.php   NEW core veto event
apps/files_versions/lib/...                                  dispatch points: ExpireVersions, Storage expiry and user delete
apps/files_versions/tests/...                                tests for the veto behaviour
```

**Structure Decision**: One new bundled app, `apps/legal_hold`, with the business rules in `lib/Service` and thin controllers, following the layout of existing apps such as `apps/files_reminders`. The frontend is a Vue app in `src` and is built with the root Vite configuration. Two core changes are isolated in `apps/files_trashbin` and `apps/files_versions`, so they can be reviewed and merged separately.

### Delivery split (AGENTS.md: focused PRs)

The full scope is very large and would exceed the "several thousand lines" warning in AGENTS.md. Proposed order, each PR with its own tests:

1. **core: veto events for trash and version purge** (`apps/files_trashbin`, `apps/files_versions`). Small, no behaviour change without listeners. Reviewed by the files maintainers first.
2. **legal_hold: skeleton, cases, members, custodians, holds, notices** (P1 part 1). Includes the migration, access service, reminders, admin settings and CLI listing.
3. **legal_hold: preservation and the *Legal hold* tags** (P1 part 2). Listeners for write and delete, purge vetoes, release cleanup.
4. **legal_hold: search, result sets, item viewer and review tags** (P2 part 1).
5. **legal_hold: exports with load file and case log** (P2 part 2).
6. **legal_hold: destinations and delivery** (P3).
7. **legal_hold: frontend polish and admin UI** as the frontend follows each backend PR. Possibly merged into 2 to 6.

Before PR 2 is opened, the discussion ticket recommended in the gates should be settled, so the split and the R-2 and R-5 decisions are agreed.

## Decisions recorded for review

The full reasoning is in [research.md](research.md). The decisions with the widest effect:

| ID | Decision | Why it matters |
|----|----------|----------------|
| R-1 | New app `apps/legal_hold`, in this repository | Scope is not in AGENTS.md's covered list |
| R-2 | New veto events in `files_trashbin` and `files_versions` | Cross-app change needing its own review |
| R-5 | Two *Legal hold* system tags, one hidden | Manager Files filter is not delivered; admin custodians can see the hidden tag. A-6 review needed |
| R-6 | Consume the `NCU\Search` unstable API | Unstable API; pinned to Nextcloud 36 |
| R-10 | Per-destination `allow_local_address` from on-premises flag | `allow_local_remote_servers` overrides it system-wide |
| R-16 | Metrics stay on the instance, behind an opt-in `occ` command | FR-047 asks for opted-in telemetry, but no transport exists in this checkout |

## Risks and open items

- **Schedule**: P1 by 13 January 2027 is about 20 days from today, over the holiday period. The P1 split above is the first thing to cut if the schedule slips.
- **Cross-repository work**: FR-019 requires `files_retention` to skip tagged files. That app is not in this checkout (A-13). It needs a separate change in its own repository.
- **Open implementation checks**: default-disabled app mechanism (R-14), user ID character set (R-7), export performance at 3,000 items (R-12), telemetry transport (R-16). None changes the design.
- **Constitution**: The constitution file is unfilled, so there are no ratified principles to check against. `/speckit-constitution` should be run before the tasks step, if the project wants those gates.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

The constitution has no ratified principles, so no constitution violation is recorded. The table lists the choices that add complexity relative to the simplest design, and why each was accepted.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New bundled app, with its own database tables, background jobs and frontend | The spec names the `legal_hold` app and route, and the feature is large and separable | Putting the feature in core would bloat core and force the feature into every release (R-1) |
| Two cross-app core events (veto before purge) | Expiry and manual purge in `files_trashbin` and `files_versions` have no hook today (R-2) | Checking a flag inside those apps couples them to this feature. Skipping only the scheduled jobs misses manual purge (FR-014) |
| Two system tags with the same display name | Visibility is per tag in `canUserSeeTag`, and one tag cannot be visible to notified custodians and hidden from silent ones (R-5) | A single tag breaks either US1 scenario 10 or SC-003 |
| Preserved copies in appdata with a content-hash store and a database index | Copies must survive trash and version expiry, must be independent of versions, and must not be stored twice for identical content (FR-012, FR-013) | Relying on trash and version data alone loses content when those expire (FR-013, FR-014) |
| Per-custodian queued search jobs and a 24-hour retry schedule | Searches must run in the background, mark custodians incomplete, and retry deliveries over 24 hours (FR-021, FR-022, FR-040) | A single synchronous search cannot meet SC-005 and cannot retry across a 24-hour outage |
