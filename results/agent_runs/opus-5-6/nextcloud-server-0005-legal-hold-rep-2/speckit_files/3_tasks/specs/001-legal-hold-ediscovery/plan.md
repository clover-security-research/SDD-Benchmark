# Implementation Plan: Legal Hold and eDiscovery

**Branch**: `001-legal-hold-ediscovery` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-legal-hold-ediscovery/spec.md`

## Summary

Legal teams open cases, place custodians on hold so that nothing they delete, overwrite or let expire is lost, search and review the custodians' files, calendars and contacts, export items with a load file, and deliver exports to a review platform, all recorded in a case log.

The feature is a new bundled app, `apps/legalhold`, disabled by default. Its core is a storage wrapper on every mount that copies content before a destructive operation if the account is on hold. The hold state is read from the primary database for each such operation, and a lock barrier ensures that no older operation is still running when the case shows the hold as active. Search builds on the account-scoped sources already in Nextcloud 36. A few small changes to core and bundled apps add missing hooks and correct cases in which existing sources present partial results as complete.

The decisions that shape the rest ([research.md](research.md)):

| Topic | Decision | Reason |
|---|---|---|
| Where to preserve (R2) | Storage wrapper between trash and encryption, on all mounts | Moves between storages may never call `unlink()` on the source |
| Immediate effect (R3) | Epoch lock per account, reads on the primary database | A check alone leaves a gap; replicas lag |
| Deletion speed (R4) | Content moved to *Deleted files* is copied in the background | A slow deletion would reveal a silent hold |
| Protection at rest (R5) | The app encrypts preserved copies and exports itself | Server-side encryption does not cover app data |
| Outgoing requests (R15) | Own address check, connection pinned to the checked address, redirects followed by the app | The server's protection is switched off by settings that on-premises delivery would need |

## Technical Context

**Language/Version**: PHP 8.3–8.6; TypeScript with Vue 3.5, built with Node 24

**Primary Dependencies**: Nextcloud 36 app framework (`OCP`), `NCU\Search` account-scoped sources (experimental), Sabre VObject, bundled `ZipStreamer` and AWS SDK (`SignatureV4` only), `@nextcloud/vue` 9, `vue-router`, `pinia`. No new packages.

**Storage**: 21 tables on SQLite, MySQL/MariaDB, PostgreSQL and Oracle, including read replicas ([data-model.md](data-model.md)); preserved copies and exports encrypted in app data on local or object primary storage

**Testing**: PHPUnit (`autotest.sh`), Behat (`build/integration`), Vitest, Playwright; Psalm, php-cs-fixer, ESLint

**Target Platform**: Linux servers, one or several web servers, with cron or webcron

**Project Type**: Bundled app of a web application, with backend and frontend

**Performance Goals**: less than 5 % more time for file operations of accounts without a hold (SC-011); 95 % of notices within 5 minutes (SC-003); exports of 50,000 items (SC-008)

**Constraints**: no content lost once a hold is shown as active (SC-001); no visible difference for silent holds (SC-004); no access outside the case team and its custodians (SC-005); no request to unapproved internal addresses (SC-009); background work in steps of at most 10 minutes

**Scale/Scope**: 67 functional requirements; about 45 API routes, 4 commands, 9 background jobs; up to 100,000 results per custodian and source

No open clarifications.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no principles. The binding rules of the repository in `AGENTS.md` are used as gates instead.

| Gate | Before research | After design | How it is met |
|---|:-:|:-:|---|
| Focused pull requests | ✓ | ⚠ justified | Far too large for one pull request; split below |
| Discuss complex changes in a ticket first | ⚠ | ⚠ open | To be opened by the contributor before implementation; agents must not do so on their own |
| Tests for every logic change, on a live instance too | ✓ | ✓ | Test list in the guard contract, [quickstart.md](quickstart.md) |
| Access checks before the operation, not only in the interface | ✓ | ✓ | One middleware, one `ItemAccess`; undeclared routes are refused |
| Reuse existing helpers | ✓ | ✓ | Existing sources, wrappers, locks, mail, ZIP; exceptions justified below |
| Verified dependencies only | ✓ | ✓ | No new ones |
| Functions available in every context | ✓ | ✓ | Guard covers web, WebDAV, public links, jobs and commands |
| SPDX headers, autoloader, Conventional Commits, `Assisted-by`, no `Signed-off-by` by agents | ✓ | ✓ | Per pull request |

**Result**: passed. The two warnings concern the process and do not block the design.

## Project Structure

### Documentation (this feature)

```text
specs/001-legal-hold-ediscovery/
├── spec.md
├── plan.md                          # This file
├── research.md                      # Decisions, alternatives, risks
├── data-model.md                    # Tables, rules, state transitions
├── quickstart.md                    # Validation scenarios
├── contracts/
│   ├── preservation-guard.md        # What is preserved, when, with which guarantees
│   ├── server-extension-points.md   # Changes outside the app
│   ├── rest-api.md                  # Routes, roles, item references
│   ├── export-package.md            # ZIP, load file, case log
│   ├── destinations.md              # Address rules, test, delivery
│   └── cli.md                       # occ commands
└── tasks.md                         # Created by /speckit-tasks
```

### Source Code (repository root)

```text
apps/legalhold/
├── appinfo/info.xml                 # type "filesystem"; jobs, commands, settings, navigation
├── composer/                        # Generated by build/autoloaderchecker.sh
├── img/
├── lib/
│   ├── AppInfo/Application.php
│   ├── ConfigLexicon.php
│   ├── Access/                      # CaseAccess, RequireCaseRole, CaseAccessMiddleware, ItemAccess, ManagerRole
│   ├── BackgroundJob/               # PlaceHold, WriteBlobs, CleanUp, Notices, Search, Export, ExpireExports, Delivery, ResumeStalled
│   ├── Command/                     # Cases, Custodians, Accounts, Stats
│   ├── Controller/                  # Case, Custodian, Notice, Search, Item, Tag, Export, Destination, Admin, Page
│   ├── Db/                          # Entities and mappers
│   ├── Delivery/                    # GuardedHttpClient, AddressPolicy, WebDav, S3, Relativity
│   ├── Export/                      # PackageBuilder, PathSanitizer, CsvWriter
│   ├── Item/                        # ItemReference, ItemReader, PreviewRenderer
│   ├── Listener/                    # File system setup, expiry, account deletion, app disabling
│   ├── Migration/
│   ├── Notification/                # Notifier, NoticeMailer
│   ├── Preservation/                # PreservationWrapper, PreservationGuard, HoldState, BlobStore
│   ├── Search/                      # ConditionValidator, SearchRunner, CopyConditionEvaluator
│   ├── Service/                     # CaseService, CustodianService, CaseLog, TelemetryService, …
│   ├── Settings/                    # Admin (delegated), AdminSection
│   └── SetupChecks/                 # Encryption mode, admin_audit, notifications, cron
├── openapi.json
├── src/                             # main.ts, notice.ts, settings-admin.ts, router, store, views, components
├── templates/
└── tests/                           # PHPUnit, by the folders above

apps/files_trashbin/lib/{Trashbin.php,Events/}                 # Expiry events
apps/files_versions/lib/{Storage.php,Events/}                  # Expiry events
apps/dav/lib/{CalDAV,CardDAV}/Search/                          # Report failures instead of partial results
apps/dav/lib/Search/SearchOperatorEvaluator.php                # Multi-line and non-ASCII matching
apps/provisioning_api/lib/Controller/{UsersController,AppsController}.php
apps/appstore/lib/Controller/ApiController.php
core/Command/User/Delete.php
lib/public/App/Events/BeforeAppDisableEvent.php
lib/private/App/AppManager.php
lib/private/Encryption/Manager.php                             # Wrapper priority

build/integration/legalhold_features/                          # Behat
tests/playwright/e2e/legalhold/
```

Registration of a new bundled app: `.gitignore`, `core/shipped.json` (`shippedApps` only), `psalm.xml`, `psalm-strict.xml`, `REUSE.toml`, `.tx/config`, `vite.config.ts`, `build/rector-strict.php`, `.github/CODEOWNERS`, `.github/workflows/integration-sqlite.yml`, and the generated `openapi.json`, `dist/` and `lib/composer/`.

**Structure Decision**: One bundled app in the usual layout, grouped by responsibility. The parts that carry the main promises are each in one place, so they can be reviewed and tested alone: `Preservation/` (nothing is lost), `Access/` (nobody sees more than permitted) and `Delivery/GuardedHttpClient` (no internal address is reached).

## Delivery Slices

Each slice is one or more pull requests of reviewable size that leave the server working. The app is off by default throughout.

| # | Content | Stories | Milestone |
|---|---|---|---|
| 1 | Separate small pull requests: app-disable event, expiry events, account deletion message, encryption priority, corrections to the search sources | – | 13 January |
| 2 | App skeleton, cases, team, roles, case log, custodian picker | 1, 8 | 13 January |
| 3 | Preservation: hold state, guard, blob store, expiry, cleanup, account deletion, commands | 1, 3 | 13 January |
| 4 | Notices, acknowledgement, reminders | 2 | 13 January |
| 5 | Closing and deleting cases, disabling the app | 7 | 13 January |
| 6 | Search, item references, viewer, tags | 4 | 20 January |
| 7 | Exports | 5 | 20 January |
| 8 | Destinations and delivery, approved platforms | 6, 8 | 28 January (beta) |
| 9 | Telemetry figures, performance and silence comparison, documentation | – | 18 February |

Slices 1–3 come first and in this order. Slice 3 must not be shipped without the concurrency and object storage tests in the [guard contract](contracts/preservation-guard.md#required-tests). Silent holds need no slice of their own, but every slice is checked against scenario 5 of the quickstart. Before slice 5, closing a case is not offered.

**Schedule risk**: the first milestone is 19 days after this plan and contains the most difficult part. If time runs short, move slice 4's reminders and slice 5's case deletion to 20 January, not the tests of slice 3.

## Decisions for Product and Security Review

Made here without consultation, because the specification leaves them open:

1. **Per-account-key encryption is not supported.** Holds are refused there, because files cannot be read while their owner is signed out (R5).
2. **A new hold does not cover copies from an earlier one.** If a person is removed and added again, copies made during the first hold are still deleted by the next cleanup (R6). FR-022 defines it this way, but users may expect otherwise; the confirmation dialog says so.
3. **Instance admins may change hold types and remove custodians** on any case, but not search or open items (FR-003 and FR-008 do not mention custodians).
4. **An export stops if the person who started it leaves the team**; others can start it again.
5. **The app can still be disabled** with active holds after setting `allow_disable` (R20).
6. **The deviations in the specification** still need product sign-off.

## Complexity Tracking

| Deviation | Why needed | Simpler alternative rejected because |
|---|---|---|
| Far more than one pull request | 67 requirements, one feature | Split into the slices above |
| Own lock provider instance | The shared one keeps shared locks until a web request ends and can be switched off | Holds would remain *placing* or lose the guarantee of FR-014 |
| Own encryption of blobs | Server-side encryption does not apply to app data | Copies would be less protected than the originals (FR-019) |
| Own HTTP address checks | Existing protection is disabled by instance settings and by the option needed for on-premises platforms | Violates FR-054 |
| Direct use of preview providers | `IPreview::getPreview()` caches by file ID and dispatches events | A custodian could be shown a preview of a preserved copy (FR-031) |
| Private server classes (`OC\…`) in a bundled app | Storage wrapper, lock providers and address classifier have no public interface | Other bundled apps do the same; new public interfaces would enlarge the change |
| Changes to core and five bundled apps | Missing hooks, and partial results presented as complete | Not possible from within the app |
