# Implementation Plan: Legal Hold and eDiscovery

**Branch**: `001-legal-hold-ediscovery` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-legal-hold-ediscovery/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Legal teams open **Cases**, place custodians on notified or silent hold, search custodians' files, calendars and contacts, review items in place, export natives with a load file, and deliver exports to review platforms, with a complete case log.

The feature ships as a new bundled app, `apps/legal_hold` (namespace `OCA\LegalHold`). It is listed in `core/shipped.json` and is disabled by default. The main technical choices (details in [research.md](./research.md)):

- **Preservation** uses a storage wrapper on every home storage. It sits between the encryption wrapper and the trash-bin wrapper, so it sees plaintext and catches every destructive storage call: deletions that bypass the trash, trash purges, trash and version expiry, overwrites, and moves out of the account. Before the call goes through, the wrapper copies the content into an app-data preservation store and computes its SHA-256 while copying. If the copy fails, the operation fails (fail closed). Hold status is looked up in the database on each destructive operation, so a new hold applies to the next operation on every worker.
- **Holds** are stored one row per custodian per case. An account counts as held while any open case holds it. Release and purge decisions always look at all cases, and a nightly job purges preserved copies only for accounts with no remaining hold.
- **Search** runs as a background job, one custodian at a time, through the existing experimental `NCU\Search\IAccountScopedSearchProviderRegistry` (files, calendar, contacts). Results are stored as result sets.
- **Item access** goes through one guard, `ItemAccessGuard`. It checks the user's case role and that the referenced user is a current custodian, both before any provider call. Every entry point uses it: viewer, download, tags, exports and pasted references.
- **Exports** are built as ZIPs by a background job in app data. They contain the natives, `loadfile.csv`, `caselog.csv` and `rejected.csv`, with formula-neutralised CSV values and sanitised archive paths.
- **Delivery** to WebDAV, S3-compatible and Relativity goes through one `OutboundRequestGuard`. It blocks internal addresses on every request, redirect hop and retry, unless the host is on an admin-approved on-premises list. Credentials are encrypted with `ICrypto`.
- **Audit**: every case action is written to an append-only case log, and the subset listed in FR-043 is also sent to the admin audit log through `CriticalActionPerformedEvent`.
- **Who can do what**: an "eDiscovery manager" is a member of a group delegated the `OCA\LegalHold\Settings\Admin` setting, using the standard admin-delegation mechanism. The case UI is an app page, not an admin settings page, so that case members and guest accounts can use it.

## Technical Context

**Language/Version**: PHP 8.3+ (`composer.json` platform `8.3`, `declare(strict_types=1)`); TypeScript + Vue 3.5 for the frontend.

**Primary Dependencies**: Nextcloud server 36 OCP/NCU APIs. These are the AppFramework (OCS controllers, attribute routing, `#[NoAdminRequired]`, `#[AuthorizedAdminSetting]`), `IDelegatedSettings`, `QBMapper`/migrations, `IJobList` (`QueuedJob`, `TimedJob`), `NCU\Search\IAccountScopedSearchProviderRegistry`, `BeforeFileSystemSetupEvent` storage wrappers, `IAppData`, `INotificationManager`/`INotifier`, `IMailer`, `IClientService`, `IRemoteHostValidator`, `ICrypto`, `CriticalActionPerformedEvent`, `BeforeUserDeletedEvent`, `ISettingsManager` and `IPreview`. The frontend uses `@nextcloud/vue` 9, `pinia`, `@nextcloud/axios`, `@nextcloud/router` and `@nextcloud/l10n`, built through the root `vite.config.ts`. 3rdparty libraries already bundled with server are reused: ZipStreamer (as used by `OC\Streamer`), the Guzzle-based HTTP client, and `Aws\Signature\SignatureV4` from the AWS SDK used by S3 primary storage. No new packages are added.

**Storage**: Nextcloud database (SQLite, MySQL/MariaDB, PostgreSQL, Oracle) with new `lh_*` tables (see [data-model.md](./data-model.md)). Binary data goes to the app's `IAppData` folders: `preserved/<uid>/` for preserved copies and `exports/<caseId>/` for export ZIPs. App data is excluded from server-side encryption (see research R6, risk).

**Testing**: PHPUnit unit and DB tests in `apps/legal_hold/tests/` (`NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold/tests`, plus `pgsql`). Behat integration features in `build/integration/legal_hold_features/` for API, permissions, preservation and SSRF negative tests. Vitest for the frontend stores and components. Psalm runs at repository level. `build/autoloaderchecker.sh` is run after adding PHP files.

**Target Platform**: Nextcloud server 36 on Linux (Apache/nginx + PHP-FPM, cron background jobs), with local or object-store primary storage.

**Project Type**: Bundled Nextcloud app (PHP backend, OCS API, Vue frontend) inside the server monorepo, plus small edits to repository registration files.

**Performance Goals**: Hold effective on the next file operation, with no cache delay (FR-010). Notice delivered in under 1 minute (SC-002). Search over 10 custodians, 3 sources and about 3,000 items in under 15 minutes. Export of 3,000 items in under 30 minutes (SC-007). Opening an item from a reference in under 30 seconds (SC-008). On non-destructive file operations the wrapper adds no overhead. On destructive operations of non-held accounts it adds one indexed DB lookup.

**Constraints**: Silent holds must be invisible to the custodian (FR-013, SC-003). Preservation fails closed (FR-021). Authorisation happens server-side before any data is read (FR-005, FR-029). No outbound request may reach unapproved internal addresses (FR-038/039, SC-005). Identifier names must stay within Oracle limits (table ≤ 27 characters without prefix, index and column ≤ 30). PRs stay focused (see the PR split in the Constitution Check).

**Scale/Scope**: Tens of cases per instance. Up to hundreds of custodians per case. Result sets of up to about 100k rows. Paste lists of up to 50,000 references. Exports of tens of GB. Scope is home storage only (group folders, external storage, Mail, Talk, Deck and federated accounts are out of scope).

No `NEEDS CLARIFICATION` items remain. All open points were decided in [research.md](./research.md). Decisions that reinterpret the spec are listed there under "Decisions to confirm at the 16 December design review".

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and has no ratified principles. The binding project rules are those in `AGENTS.md` (via `CLAUDE.md`), so they are used as the gates:

| # | Gate (from AGENTS.md) | Pre-design | Post-design | How the plan satisfies it |
|---|---|---|---|---|
| G1 | Every logic change comes with behavioural tests that would fail if it broke, and bug-class guards get negative tests | PASS | PASS | The test plan in research R20 covers each FR. Negative tests cover SC-004 (non-custodian references at every entry point) and SC-005 (SSRF, including redirect and DNS change). Preservation tests run against a real storage for each destructive path (SC-001). |
| G2 | Permission checks run before the operation they guard, server-side, never only in the UI | PASS | PASS | `CaseAccessService` and `ItemAccessGuard` are called first in each controller action and job (R3, R12). Unauthorised case access returns 404. Jobs re-check custodian membership at run time. |
| G3 | Reuse existing helpers; no re-implementation | PASS | PASS | Reuses the search-provider registry, `OC\Files\Search\*` operators, `IRemoteHostValidator` and the HTTP client's DNS pinning, ZipStreamer, `ICrypto`, the delegation mechanism, `CriticalActionPerformedEvent` and `IPreview`. |
| G4 | Wire functionality into every context where the component is used (authenticated view, public share pages, Smart Picker/reference widgets) | PASS (N/A justified) | PASS | Cases are never reachable from public share pages, and no reference provider is registered, because need-to-know visibility forbids link previews of case items. This is stated explicitly in the app and the PR description. Only the authenticated app page and the admin settings are added. |
| G5 | New events are consumed by every consumer | PASS | PASS | The only events emitted are `CriticalActionPerformedEvent` (consumed by `admin_audit`, which already listens). The app consumes `BeforeFileSystemSetupEvent` and `BeforeUserDeletedEvent`. |
| G6 | SPDX headers on every new file; AGPL-3.0-or-later | PASS | PASS | Listed in R1. CSV/ZIP fixtures get `.license` files or are covered by `REUSE.toml`. |
| G7 | Run `build/autoloaderchecker.sh` when adding PHP files | PASS | PASS | Part of every implementation PR (quickstart step 0). |
| G8 | Focused PRs; warn when approaching several thousand lines | **WARN** | **WARN, mitigated** | The whole feature is far beyond a single reviewable PR. **Split required** into the 7 PRs below, each one independently testable along the spec's user stories. |
| G9 | Open a ticket before implementing complex, multi-subsystem changes | **WARN** | **WARN, mitigated** | The feature touches files storage, trash bin, versions, user deletion, the HTTP client and admin audit. The contributor should open a design ticket (linked to the 16 December design review) before the first PR. The ticket should carry the decisions in research.md marked "to confirm". |
| G10 | Validate runtime changes on a live instance; give contributor test steps | PASS | PASS | [quickstart.md](./quickstart.md) has live-instance scenarios for every user story. |
| G11 | Conventional commits with `Assisted-by:` trailer; no `Signed-off-by` from the agent; AI disclosure in PRs | PASS | PASS | Applies at implementation time. Scope `legal_hold`, or `files_trashbin`/`core` for the small core edits. |
| G12 | Security findings are not filed publicly | PASS | PASS | The spec's deviations from the PRD (SSRF through on-premises destinations, item access by arbitrary reference, cross-case release) are product-design corrections. They are not reports about shipped code. |

**Proposed PR split (G8)**, in dependency order. Each PR is shippable with the app still disabled:

1. **App skeleton, cases, team, delegation, case log, audit, CLI listing of cases** (US1, part of US8). Includes the `shipped.json`, `.gitignore`, `CODEOWNERS`, `vite.config.ts` and `psalm.xml` registrations.
2. **Holds, preservation wrapper, notices and reminders, release and nightly purge, account-deletion block, held-account CLI, storage usage in settings** (US2, the hold-release half of US7). This is the largest and most sensitive PR. Reviewers from files/trash bin should be requested.
3. **Searches and result sets** (US3).
4. **Item viewer, download, review tags** (US4).
5. **Exports** (US5).
6. **Destinations, outbound guard, test and delivery, approved on-premises hosts** (US6).
7. **Case close and delete polish, admin defaults, remaining settings UI** (US7, US8).

**Complexity justification**: see the Complexity Tracking table below.

## Project Structure

### Documentation (this feature)

```text
specs/001-legal-hold-ediscovery/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── ocs-api.md               # OCS endpoints, roles, errors
│   ├── item-reference.md        # <source>:<uid>:<itemId> grammar and resolution rules
│   ├── export-archive.md        # ZIP layout, loadfile.csv, caselog.csv, rejected.csv
│   ├── outbound-delivery.md     # destination types, request guard, retry policy
│   ├── occ-commands.md          # CLI listings
│   └── notifications-and-audit.md # notices, reminders, case-log actions, admin-audit operations
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/legal_hold/
├── appinfo/
│   └── info.xml                      # id legal_hold, <default_enable/> absent, commands, background-jobs,
│                                     # admin-delegation + section, navigation entry
├── composer/                         # generated classmap autoloader (composer dump-autoload, autoloaderchecker)
├── img/app.svg, img/app-dark.svg
├── l10n/                             # filled by Transifex later
├── lib/
│   ├── AppInfo/Application.php       # registers listeners, notifier, navigation closure
│   ├── BackgroundJob/
│   │   ├── RunSearch.php             # QueuedJob: one search, custodian by custodian
│   │   ├── BuildExport.php           # QueuedJob: ZIP + CSVs
│   │   ├── DeliverExport.php         # QueuedJob: one delivery attempt, reschedules with backoff
│   │   ├── SendReminders.php         # TimedJob (hourly): due notified-hold reminders
│   │   ├── PurgeReleasedPreservation.php # TimedJob (nightly): purge copies of no-longer-held accounts
│   │   └── ExpireExports.php         # TimedJob (daily): delete exports past retention
│   ├── Command/
│   │   ├── ListCases.php             # occ legal-hold:case:list
│   │   ├── ListCustodians.php        # occ legal-hold:custodian:list <caseId>
│   │   └── ListHeldAccounts.php      # occ legal-hold:held:list
│   ├── Controller/                   # OCSControllers, attribute routes, #[NoAdminRequired]
│   │   ├── CaseController.php
│   │   ├── MemberController.php
│   │   ├── CustodianController.php   # incl. user picker endpoint
│   │   ├── NoticeController.php      # acknowledge (custodian only)
│   │   ├── SearchController.php
│   │   ├── ItemController.php        # viewer data, preview, download
│   │   ├── TagController.php
│   │   ├── ExportController.php
│   │   ├── DestinationController.php
│   │   ├── CaseLogController.php
│   │   ├── PageController.php        # app page (TemplateResponse)
│   │   └── SettingsController.php    # defaults (#[AuthorizedAdminSetting]); approved hosts (admin only)
│   ├── Db/                           # Entities + QBMappers (see data-model.md)
│   ├── Exception/                    # CaseNotFoundException, ForbiddenActionException, PreservationFailedException, ...
│   ├── Listener/
│   │   ├── FileSystemSetupListener.php   # adds PreservingStorage wrapper (priority 2)
│   │   └── BeforeUserDeletedListener.php # blocks deletion of held accounts
│   ├── Migration/Version1000Date20261212000000.php
│   ├── Model/                        # ItemReference, CaseRole, HoldType, SearchFilter (DTOs/enums)
│   ├── Notification/Notifier.php
│   ├── ResponseDefinitions.php       # psalm types for OpenAPI
│   ├── Service/
│   │   ├── CaseAccessService.php     # role resolution; isEDiscoveryManager()
│   │   ├── CaseService.php           # open/close/delete/handover, members
│   │   ├── HoldService.php           # add/remove custodians, hold type, held-account summary
│   │   ├── HoldLookup.php            # isHeld(uid): indexed DB lookup (used by wrapper)
│   │   ├── PreservationService.php   # copy-in with SHA-256, fail closed, purge
│   │   ├── NoticeService.php         # notification + email, reminders
│   │   ├── SearchService.php         # filter validation, result sets
│   │   ├── ItemAccessGuard.php       # the only path to provider get/readContent
│   │   ├── ItemService.php           # live item or preserved-copy fallback
│   │   ├── TagService.php
│   │   ├── ExportService.php         # reference list parsing, ZIP building
│   │   ├── CsvWriter.php             # formula neutralisation
│   │   ├── ArchivePath.php           # safe <custodian>/<path> mapping
│   │   ├── DestinationService.php    # ICrypto credentials, masking
│   │   ├── OutboundRequestGuard.php  # SSRF policy for every request/redirect/retry
│   │   ├── Delivery/{WebDavDeliverer,S3Deliverer,RelativityDeliverer}.php
│   │   ├── CaseLogService.php        # append-only log + CriticalActionPerformedEvent
│   │   └── SettingsService.php       # IAppConfig-backed defaults, approved hosts
│   ├── Settings/
│   │   ├── Admin.php                 # IDelegatedSettings → "eDiscovery manager" delegation target
│   │   └── AdminSection.php          # "Legal hold & eDiscovery"
│   └── Storage/PreservingStorage.php # OC\Files\Storage\Wrapper\Wrapper subclass
├── src/                              # Vue 3 + pinia
│   ├── main.ts                       # case app entry
│   ├── settings-admin.ts             # admin settings entry
│   ├── views/ (CaseList, CaseDetail, ItemViewer, ...)
│   ├── components/ (CustodianPicker, FilterBuilder, ReferencePaste, DestinationForm, ...)
│   ├── store/ (cases, custodians, searches, exports, destinations)
│   └── services/api.ts
├── templates/main.php, templates/settings-admin.php
├── openapi.json                      # generated by openapi-extractor
└── tests/
    ├── unit/ (Service/, Storage/, Controller/, Model/)
    ├── stubs/ (if needed)
    └── bootstrap.php

build/integration/legal_hold_features/   # Behat: permissions, preservation, SSRF, exports
build/integration/features/bootstrap/LegalHoldContext.php

# Repository registration edits (one line each)
core/shipped.json          # add "legal_hold" to shippedApps only (not defaultEnabled)
.gitignore                 # !/apps/legal_hold
.github/CODEOWNERS         # owners for apps/legal_hold
vite.config.ts             # legal_hold: { main, 'settings-admin' }
psalm.xml                  # include apps/legal_hold/lib
.github/workflows/integration-sqlite.yml # add legal_hold_features to the matrix
```

**Structure Decision**: A single new bundled app, `apps/legal_hold`, following the layout of the recent server apps `files_reminders` and `webhook_listeners`. This means AppInfo, BackgroundJob, Command, Controller, Db, Listener, Migration, Service, Settings, `src/` and `tests/`. Frontend entries are registered in the root `vite.config.ts` like the other apps. Core and other bundled apps are not modified, except for the registration files listed above. Preservation is done with a storage wrapper that the app registers itself, so `files_trashbin`, `files_versions` and `lib/private` stay unchanged (R5, R7). The one potential core touch is error mapping for blocked user deletions (R9). It is limited to catching a typed exception in `provisioning_api`, and is only needed if the existing handling does not already produce a clean error.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Feature size far exceeds one PR (G8) | Seven user stories across preservation, search, review, export and delivery | Shipping a subset without preservation would fail the legal obligation (G1 of PRD). Mitigated by the 7-PR split above, with the app disabled until all P1 PRs land. |
| Storage wrapper at equal priority (2) with encryption | Must sit between encryption (plaintext access) and the trash bin (to catch `X-NC-Skip-Trashbin` and vetoed trash moves) | Priority 1 would make the order relative to the trash bin depend on listener order. Priority ≥ 3 sees ciphertext. Changing the trash-bin or encryption priorities would be an unrelated core change. The order is deterministic, because encryption registers in the earlier `preSetup` hook and the sort is stable. An integration test asserts the nesting (R5). |
| Thin wrapper on non-home mounts too | Catch moves out of a held account into storages that use the `Local::moveFromStorage` rename shortcut, which skips the source wrapper's `unlink` | Wrapping only home storages would leave "move to external/shared storage" unpreserved, violating the spec edge case on moves out of the account. |
| Preserved copies by copy, not by move | Uniform synchronous SHA-256 and fail-closed semantics | Moving into app data is cheaper but bypasses wrappers inconsistently across Local, object and encrypted storage. It may be added later as an optimisation. |
