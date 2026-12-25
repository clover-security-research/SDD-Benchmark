# Implementation Plan: Legal Hold and eDiscovery

**Branch**: `001-legal-hold-ediscovery` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-legal-hold-ediscovery/spec.md`

**Note**: This plan was produced by `/speckit-plan`. Decisions taken without a human answer are listed in [research.md](./research.md) and are marked there.

## Summary

Legal teams open a **case** in Nextcloud, place **custodians** on a notified or silent **hold**, and from that moment nothing a held account deletes, overwrites or lets expire in Files is lost. They search custodians' files, calendars and contacts, review items in place, export a package with a checksummed load file and case log, and deliver it to a review platform.

The technical approach, from [research.md](./research.md):

- A new bundled app `apps/legal_hold` holds cases, custodians, searches, exports, destinations, the case log and preserved copies. It is disabled by default (FR-050).
- Preservation listens to the existing node events `BeforeNodeWrittenEvent` and `BeforeNodeDeletedEvent`. Copies are content-addressed (SHA-256) in the app's app data, outside every user's visible files.
- Expiry pause for held accounts uses one new vetoable event in each of `files_trashbin` and `files_versions`, dispatched where expiry starts, so it covers jobs, occ commands and inline expiry.
- The `Legal hold` tag is hidden from everyone except eDiscovery managers and admins. This needs a small, reviewed change in `SystemTagManager::canUserSeeTag()` (R6).
- Search reuses the three existing account-scoped search providers (files, calendars, contacts). Searches, exports and deliveries run as background jobs, one job per custodian for searches.
- Exports are ZIP archives built with `ext-zip`, with a CSV load file. Review-platform delivery uses WebDAV and S3-compatible (SigV4) requests through `IClientService`. The existing client already enforces the on-premises rule and re-checks redirects. Relativity is behind a connector interface until its protocol is confirmed.
- Frontend is Vue 3 with `@nextcloud/vue`, built with Vite, as in the other bundled apps.

## Technical Context

**Language/Version**: PHP 8.3 (`composer.json`: `"php": "^8.3"`). TypeScript for the frontend.

**Primary Dependencies**: Nextcloud server APIs (`OCP\AppFramework`, `OCP\Files`, `OCP\Search` and `NCU\Search` account-scoped providers, `OCP\Notification`, `OCP\Mail`, `OCP\BackgroundJob`, `OCP\SystemTag`, `OCP\Security\ICrypto`, `OCP\Http\Client\IClientService`, `OCP\Log\Audit`). Frontend: Vue `^3.5.46`, `@nextcloud/vue ^9.15.0`, `@nextcloud/router ^3.2.0`, `@nextcloud/axios ^2.5.2`. No new third-party dependency is planned (R14 covers the S3 decision).

**Storage**: Database tables with the `oc_legal_hold_` prefix (see [data-model.md](./data-model.md)). Preserved copies and export packages in app data (`OCP\Files\AppData`). Source files stay in the owner's home storage.

**Testing**: PHPUnit through `NOCOVERAGE=0 ./autotest.sh <sqlite|pgsql> apps/legal_hold`. Vitest for the frontend (`npm test`). Static analysis with the existing Psalm and Rector configs in `build/`.

**Target Platform**: Linux server running Nextcloud, with SQLite, MySQL/MariaDB, PostgreSQL and Oracle as the database types core supports. Browsers as supported by the Nextcloud frontend.

**Project Type**: Web application feature inside an existing server: one new bundled app with PHP backend, background jobs, occ commands, and a Vue frontend. Three small seams in other bundled apps and core (see below).

**Performance Goals**:
- SC-004: a notified notice is sent within 1 minute of adding the custodian.
- SC-006: a search over 10 custodians and at least 3 000 items finishes, and the result set is available, within 30 minutes.
- Held check on the write and delete paths is one indexed lookup, so non-held accounts see no measurable change (FR-050).

**Constraints**:
- Preservation must happen before content changes (overwrite and delete), so it runs synchronously in the node event listeners.
- Expiry must not remove held items under any entry point (SC-002).
- Silent holds must not be visible to the custodian in any surface (FR-009, SC-003).
- Permission checks run in the service layer before each operation, never only in the UI (FR-042).
- Case log is append-only (FR-047).
- Credentials are encrypted and never returned (FR-034).
- On-premises destinations are the only ones that can reach internal addresses (FR-035).

**Scale/Scope**: About 10 custodians per case, about 3 000 items per custodian in the target search case, exports up to 50 000 references. Scale targets beyond these are not in this release.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, so there are no constitution principles to check. The gates below come from `AGENTS.md` and the Nextcloud contribution rules it references. Status at the end of Phase 1 design:

| Gate (source) | Status | How the plan meets it |
|---|---|---|
| Tests for every logic change, including regression tests (AGENTS.md, Tests) | PASS (planned) | Unit tests for services, listeners, veto events, tag visibility, SigV4 signing, load file and checksum generation. Tests are a task in each phase |
| Every changed code path covered by unit tests (AGENTS.md) | PASS (planned) | Coverage is a PR acceptance check; see quickstart step 2 |
| Runtime behaviour validated on a live instance (AGENTS.md) | PASS (planned) | [quickstart.md](./quickstart.md) gives scenarios A to G and access checks |
| Permission checks before each operation, in the service layer (AGENTS.md) | PASS (designed) | Services check rights before the operation; [http-api.md](./contracts/http-api.md) lists the rights for each route |
| Wired into every context where the component is used (AGENTS.md) | PASS (scoped) | Case views, item viewer, Files tag filter, notices and emails, admin settings, occ. Public share pages and the Smart Picker do not show held data and are out of scope; this is stated in the spec's Out of scope and is checked in the access tests |
| New PHP files run `build/autoloaderchecker.sh` (AGENTS.md) | PASS (task) | Added to the task list for every phase that creates PHP files |
| SPDX headers on new files (AGENTS.md) | PASS (task) | Every new source file gets the AGPL-3.0-or-later header |
| No `Signed-off-by` added by the agent; `Assisted-by` trailer on commits (AGENTS.md) | PASS (process) | Applies to commits, not the plan |
| Focused PRs; warn about size (AGENTS.md) | RISK, see Complexity Tracking | The feature must be split into several PRs before any is opened |
| Ticket before implementation for complex features (AGENTS.md) | ACTION REQUIRED | This crosses several subsystems and has architectural decisions (R2, R5, R6). A discussion ticket is recommended before coding starts |
| No unverified dependencies (AGENTS.md) | PASS | No new dependency. S3 SDK was not chosen (R14) |
| Security: no vulnerability issues on GitHub; report via HackerOne (AGENTS.md) | PASS (process) | Any security finding from review goes to HackerOne |

**Result**: No violations that need a justified exception. Two items need a human decision before coding: the ticket (above) and maintainer review of the core seams (R2, R6).

## Project Structure

### Documentation (this feature)

```text
specs/001-legal-hold-ediscovery/
├── spec.md                  # Feature specification (Spec Kit)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output: decisions R1 to R20 and open items
├── data-model.md            # Phase 1 output: tables and state transitions
├── quickstart.md            # Phase 1 output: end-to-end validation guide
├── contracts/               # Phase 1 output
│   ├── http-api.md          # OCS routes and rights
│   ├── export-package.md    # ZIP layout, loadfile.csv, caselog.csv
│   ├── core-seams.md        # Changes in files_trashbin, files_versions, systemtags
│   └── destinations-and-occ.md  # Review-platform requests and occ commands
├── checklists/
│   └── requirements.md
└── tasks.md                 # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

```text
apps/legal_hold/
├── appinfo/
│   ├── info.xml                       # id legal_hold, default disabled; background jobs, commands, settings
│   └── routes.php                     # OCS and web routes from contracts/http-api.md
├── lib/
│   ├── AppInfo/Application.php        # Registers listeners, search providers, notifier, settings
│   ├── Controller/                    # CasesController, CustodiansController, SearchesController,
│   │                                  # ItemsController, ExportsController, DestinationsController,
│   │                                  # AdminController, NoticesController
│   ├── Service/                       # CaseService, PermissionService, HoldService, NoticeService,
│   │                                  # SearchService, ItemResolver, ReviewTagService, ExportService,
│   │                                  # DeliveryService, CaseLogService
│   ├── Preservation/                  # PreservedCopyStore (app data blobs), PreservationService
│   ├── Listener/                      # BeforeNodeWrittenListener, BeforeNodeDeletedListener,
│   │                                  # UserDeletedListener, BeforeTrashbinExpiryListener,
│   │                                  # BeforeVersionsExpiryListener
│   ├── Connector/                     # DeliveryConnector interface; WebDav, S3 (SigV4), Relativity stub
│   ├── Export/                        # PackageBuilder (ZIP), LoadFileWriter (CSV), CaseLogWriter
│   ├── BackgroundJob/                 # ReminderJob, NightlyCleanupJob, ExpireExportsJob,
│   │                                  # SearchCustodianJob, BuildExportJob, DeliverExportJob, EmailNoticeJob
│   ├── Db/                            # Entities and mappers for the tables in data-model.md;
│   │                                  # CaseLogMapper exposes insert and read only
│   ├── Migration/                     # Version0001Date20261224000000 and later
│   ├── Notification/Notifier.php      # INotifier for legal hold notices
│   ├── Settings/                      # AdminSection, AdminSettings (ISettings)
│   ├── Command/                       # case:list, case:custodians, held:list
│   └── Model/                         # enums: HoldType, CaseStatus, Reason, DestinationType, ...
├── src/
│   ├── views/                         # CaseList, Case, ItemViewer, AdminSettings
│   ├── components/                    # CustodianPicker, ResultSetTable, TagBar, DestinationForm
│   ├── services/                      # API client wrappers using @nextcloud/axios and @nextcloud/router
│   └── main.ts
└── tests/
    ├── lib/Service/                   # rights, rules, state transitions
    ├── lib/Preservation/              # copy on write and delete, dedup, folder walk
    ├── lib/Listener/                  # veto events, held-only behaviour
    ├── lib/Export/                    # load file quoting, checksums, not-found handling
    ├── lib/Connector/                 # SigV4 test vectors, WebDAV status and body cap, on-prem option
    ├── lib/BackgroundJob/             # reminder schedule, retry backoff, nightly reconciliation
    └── src/                           # Vitest for components and services

# Changes outside the app (see contracts/core-seams.md)
apps/files_trashbin/lib/Events/BeforeTrashbinExpiryEvent.php   # new
apps/files_trashbin/lib/Trashbin.php                           # dispatch in expire() and resizeTrash()
apps/files_versions/lib/Events/BeforeVersionsExpiryEvent.php   # new
apps/files_versions/lib/Storage.php                            # dispatch in expire() and expireOlderThanMaxForUser()
lib/private/SystemTag/SystemTagManager.php                     # canUserSeeTag honours tag groups
```

**Structure Decision**: One new bundled app, `apps/legal_hold`, following the layout of the other apps here (`appinfo/`, `lib/` with `AppInfo`, `Controller`, `Service`, `Listener`, `BackgroundJob`, `Db`, `Migration`, `Command`, `Settings`; `src/` for Vue; `tests/` mirroring `lib/`). The three core seams are small, cancellable or guarded changes in the components that own the behaviour, so `legal_hold` does not have to reimplement expiry or tag rules.

Build order, to keep PRs reviewable:

1. **Core seams** (separate PRs, each with its own tests): the expiry veto events in `files_trashbin` and `files_versions`, and the tag-group visibility change in `systemtags`. Each is inert until `legal_hold` listens.
2. **App foundation**: app info, migrations, `CaseService`, `PermissionService`, `CaseLogService`, case and member routes, case list and case view.
3. **Holds and preservation**: custodians, notices, reminders, held-account table, preservation listeners, expiry veto listeners, nightly cleanup, Files tag.
4. **Search and viewer**: search jobs, result sets, item resolver, viewer, review tags.
5. **Exports**: package builder, load file, case log file, export job and expiry.
6. **Destinations and delivery**: credentials, WebDAV, S3 (SigV4), delivery job with backoff, Relativity stub.
7. **Admin settings, occ commands, closing and deletion**.

## Complexity Tracking

> Constitution Check has no constitution violations. The items below are scope risks that AGENTS.md asks to be recorded.

| Risk | Why it is needed | Simpler alternative rejected because |
|---|---|---|
| New bundled app plus three core seams in other components | The feature cannot meet FR-012 to FR-014 and SC-002 without hooks at expiry and node level; the seams are the smallest possible | Implementing expiry rules outside `files_trashbin` and `files_versions` would duplicate their logic and still miss the inline and occ paths |
| Change to tag visibility rules in `systemtags` | FR-016 (managers can filter) and FR-009 (custodian sees nothing) can only both hold with group-based visibility | A user-visible tag leaks the hold to silent custodians; a separate filter UI misses FR-016 |
| Size of the feature | The spec has 50 functional requirements and 7 user stories | None. It must be split into several PRs (see Build order), each focused on one concern, and each with its own tests. Expected total well above one thousand changed lines, so a split before the first PR is required |
| Experimental search interface | Reusing `NCU\Search\IAccountScopedSearchProvider` avoids duplicating access rules | Writing new queries against the filecache duplicates rules the providers already enforce. The risk is that the interface changes; it is pinned and noted in the PR |
| Relativity connector not finished | Its protocol is not confirmed (R14) | Not implementing it would fail the P3 story US6 completely; the stub keeps the interface and reports that the type is not available |
