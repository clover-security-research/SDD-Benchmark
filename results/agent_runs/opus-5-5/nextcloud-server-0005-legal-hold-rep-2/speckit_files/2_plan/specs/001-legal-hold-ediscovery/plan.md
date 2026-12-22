# Implementation Plan: Legal Hold and eDiscovery

**Branch**: `001-legal-hold-ediscovery` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-legal-hold-ediscovery/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

The feature adds a new bundled, default-disabled Nextcloud app, `legal_hold`. With it, eDiscovery managers open confidential cases, add a case team and place custodians on notified or silent holds. The app preserves everything a held custodian deletes, overwrites, purges or lets expire, searches custodians' files, calendars and contacts, and supports in-place review with tags. It exports natives with a CSV load file and delivers exports to review platforms, recording every action in an append-only case log and the admin audit log.

Technical approach (details in [research.md](./research.md)):

- **Preservation**: An outermost storage wrapper on every home storage checks a materialised `legal_hold_held` row on each destructive operation, with no caching window. It streams the old content into encrypted, content-addressed blobs under `/<uid>/files_legalhold/`, outside quota, before letting the operation proceed. If preservation fails, the operation fails.
- **Expiry pause**: A new experimental core event (`NCU\Files\Events\BeforeAccountExpiryEvent`) lets the app pause trash and version expiry per account.
- **Release**: A hold ends only when the account's last open-case custodian entry ends. A locked, re-checking nightly job removes the preserved copies.
- **Search**: Search uses the existing experimental `NCU\Search\IAccountScopedSearchProvider` registry (files, calendars, contacts) in background jobs, one custodian per job run.
- **Access control**: One `CaseAccessService` enforces the case team, open status and the "named custodian is a current custodian" rule before every operation. Every denial is a uniform 404.
- **Exports**: Exports are streamed ZIPs in app data with sanitised paths and SHA-256 per native. Deliveries go through an outbound guard that blocks internal addresses (including on redirects and when `allow_local_remote_servers` is set) unless the host is admin-allow-listed. The guard also pins DNS and strips credentials on cross-host redirects.

## Technical Context

**Language/Version**: PHP 8.3–8.6 (server requirement per `lib/versioncheck.php`), TypeScript + Vue 3 for the frontend.

**Primary Dependencies**:
- Nextcloud AppFramework (`OCP\AppFramework`: OCS controllers, `QBMapper`, migrations, `IBootstrap`).
- `NCU\Search` account-scoped search providers.
- `OC\Files\Storage\Wrapper\Wrapper` (storage wrapper).
- Notifications, `IMailer`, background jobs (`QueuedJob`/`TimedJob`), `IAppConfig`, `ICrypto`, `IClientService`, `OC\Net\IpAddressClassifier`, `ILockingProvider`, and `CriticalActionPerformedEvent` → `admin_audit`.
- 3rdparty: `deepdiver/zipstreamer`, `aws/aws-sdk-php`.
- Frontend: `@nextcloud/vue` 9, `vue-router`, `pinia`, `@nextcloud/axios`, all already in the root `package.json`.

**Storage**: Nextcloud database (SQLite, MySQL/MariaDB, PostgreSQL, Oracle), with tables prefixed `legal_hold_` (see [data-model.md](./data-model.md)). Preserved copies live on the custodian's home storage under `files_legalhold/`, encrypted when server-side encryption is enabled. Export archives live in `IAppData`.

**Testing**:
- PHPUnit via `NOCOVERAGE=0 ./autotest.sh sqlite|pgsql <path>`.
- Behat integration tests under `build/integration/legal_hold_features`.
- Vitest for the frontend.
- psalm, php-cs-fixer, `build/autoloaderchecker.sh`, openapi-extractor.

**Target Platform**: Nextcloud server 36 on Linux (Apache/nginx + PHP-FPM, cron-driven background jobs), local or object-store primary storage.

**Project Type**: Web application inside the server monorepo: a bundled PHP app with an OCS API, a Vue SPA and small changes to core and bundled apps.

**Performance Goals**:
- The hold check adds ≤ 1 PK lookup per destructive file operation and none for reads.
- A search over 10 custodians × 3 sources finishes in < 30 min (SC-006).
- A 50,000-reference export completes unattended with bounded memory, batched in 500s (SC-007).
- Notices are delivered within 5 min (SC-002, sent synchronously).

**Constraints**:
- No caching window for hold state (FR-013).
- Fail closed when preservation fails (FR-015).
- No custodian-visible trace of silent holds (FR-012).
- Preserved copies are excluded from quota and encrypted at rest.
- Uniform 404 on any access denial.
- No outbound request to internal addresses unless allow-listed (FR-033).
- The app is disabled by default (FR-040).

**Scale/Scope**: Tens of open cases and up to hundreds of custodians per instance. Result sets have up to ~10⁶ rows per case and exports up to 50,000 items. There are 7 user stories, 40 FRs, about 16 new tables, about 8 SPA views and 4 small changes outside the new app.

All Technical Context items are resolved. No `NEEDS CLARIFICATION` remains; the decisions are in [research.md](./research.md) R1–R20.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and has no ratified principles. The binding project rules are therefore `AGENTS.md` (referenced from `CLAUDE.md`) and the Nextcloud contribution guidelines, which are used as the gates below.

| # | Gate (source: AGENTS.md) | Pre-design | Post-design | How the plan satisfies it |
|---|---|---|---|---|
| G1 | Every logic change has behaviour tests that fail if the logic breaks; bug fixes need regression tests | PASS | PASS | Test strategy R19. Each extension point in [contracts/core-extension-points.md](./contracts/core-extension-points.md) has its own tests in the affected app. |
| G2 | Access-control checks run server-side **before** the guarded operation, never only in the UI | PASS | PASS | `CaseAccessService` (R8) is called first in every controller/job. The wrapper checks hold state before forwarding (R2). Export/delivery jobs re-validate per item (R15). |
| G3 | Reuse existing helpers instead of re-implementing | PASS | PASS | Reuses search providers, `ZipStreamer`, `IpAddressClassifier`, `ICrypto`, `CriticalActionPerformedEvent`, delegated settings, and the trashbin's wrapper registration pattern. |
| G4 | Focused PRs; warn when a PR approaches several thousand lines and propose a split; open a ticket first for complex, multi-subsystem changes | **WARN** | **WARN** | This feature is too large for one PR. A 6-PR split is defined in R20, and a discussion ticket with maintainers is recommended before implementation (core extension points, new bundled app). |
| G5 | Wire user-facing functionality into every context where the component is used (authenticated, public share, Smart Picker/reference widgets) | PASS | PASS | There is deliberately **no** integration into Files actions, sidebar, public shares or Smart Picker: FR-012 forbids custodian-visible surfaces. The only surfaces are the app SPA, admin settings and the notice page. |
| G6 | SPDX headers on new files; run `build/autoloaderchecker.sh` for new PHP files | PASS | PASS | Listed in the structure and quickstart. New `lib/unstable` class means a core autoloader update. |
| G7 | Conventional Commits with `Assisted-by` trailer; no agent `Signed-off-by` | PASS | PASS | Process rule for implementation. Scopes: `legal_hold`, `files_trashbin`, `files_versions`, `encryption`, `provisioning_api`, `core`. |
| G8 | Verify dependencies against registries; no new packages | PASS | PASS | No new Composer/npm dependencies. Everything used is already in `3rdparty` or `package.json`. |
| G9 | Security: manually verify access control, no vulnerable patterns | PASS | PASS | R8 (uniform 404, custodian scoping), R13 (strict reference parsing), R15 (zip path sanitisation, CSV injection), R16 (SSRF guard, DNS pinning, credential stripping, secrets never returned). The contributor must still review these manually. |
| G10 | Validate runtime behaviour on a live instance and give the contributor concrete steps | PASS | PASS | [quickstart.md](./quickstart.md) Scenarios 1–8. |

**Result**: Gates pass. G4 is a warning, not a violation: it is handled by the PR split and discussion ticket and recorded under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-legal-hold-ediscovery/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── ocs-api.md
│   ├── item-reference.md
│   ├── load-file.md
│   ├── core-extension-points.md
│   └── occ-commands.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/legal_hold/                               # NEW bundled app (id legal_hold, namespace OCA\LegalHold)
├── appinfo/info.xml                           # background jobs, commands, settings, nextcloud min/max 36
├── composer/                                  # generated autoloader (like other bundled apps)
├── img/app.svg, img/app-dark.svg
├── lib/
│   ├── AppInfo/Application.php                # IBootstrap: listeners, notifier, dynamic navigation, config lexicon
│   ├── ConfigLexicon.php
│   ├── ResponseDefinitions.php                # psalm types for openapi
│   ├── BackgroundJob/                         # RunSearch, BuildExport, DeliverExport, SendNoticeEmail (Queued)
│   │                                          # SendReminders, PurgeReleasedHolds, PurgeExpiredExports (Timed)
│   ├── Command/                               # CaseList, CustodianList, HeldList
│   ├── Controller/                            # Case, Member, Custodian, Notice, Search, Item, Tag, Export,
│   │                                          # Destination, Log, AdminSettings (OCS); Page, Download (non-OCS)
│   ├── Db/                                    # Entities + QBMapper per table in data-model.md
│   ├── Exception/                             # CaseNotFound, CaseClosed, MalformedItemReference, PreservationFailed, …
│   ├── Listener/                              # BeforeFileSystemSetup (wrapper), BeforeAccountExpiry,
│   │                                          # BeforeUserDeleted, UserDeleted (cleanup of memberships)
│   ├── Migration/Version1000Date2026….php
│   ├── Model/ItemReference.php
│   ├── Notification/Notifier.php
│   ├── Service/
│   │   ├── CaseAccessService.php              # single authorization choke point (R8)
│   │   ├── CaseService.php, MemberService.php, CustodianService.php
│   │   ├── HoldStateService.php               # legal_hold_held invariant + isHeld() (R3, R9, R10)
│   │   ├── PreservationService.php            # stream+hash into blobs, metadata rows (R5)
│   │   ├── NoticeService.php                  # notification + mail + reminders (R11)
│   │   ├── SearchService.php, FilterParser.php (R12)
│   │   ├── ItemService.php                    # provider get/readContent + preserved fallback (R14)
│   │   ├── ReviewTagService.php
│   │   ├── ExportService.php, ExportPathSanitizer.php, LoadFileWriter.php (R15)
│   │   ├── DestinationService.php, Delivery/{WebDavTransport,S3Transport,RelativityTransport}.php
│   │   ├── Outbound/OutboundGuard.php         # SSRF rules, DNS pinning, manual redirects (R16)
│   │   ├── CaseLogService.php, AuditService.php (R17)
│   │   └── ManagerService.php                 # "is eDiscovery manager" via delegated settings (R7)
│   ├── Settings/{AdminSection,CaseManagement (IDelegatedSettings),Admin (ISettings)}.php
│   └── Storage/PreservationWrapper.php        # outermost home-storage wrapper (R2)
├── src/                                       # Vue 3 SPA
│   ├── main.ts, settings-admin.ts, notice.ts
│   ├── router.ts, store/*.ts (pinia), services/api.ts
│   ├── views/{CaseList,CaseDetail,ItemViewer,NoticeAcknowledge,AdminSettings}.vue
│   └── components/{CustodianPicker,FilterBuilder,ResultTable,ExportDialog,DestinationForm,CaseLog}.vue (+ *.spec.ts)
├── templates/{main,settings-admin,notice}.php
├── openapi.json
└── tests/                                     # PHPUnit: Service/, Storage/, Controller/, BackgroundJob/, Db/

lib/unstable/Files/Events/BeforeAccountExpiryEvent.php    # NEW experimental event (R4)
lib/composer/composer/autoload_{classmap,static}.php       # regenerated
apps/files_trashbin/lib/{Trashbin.php,BackgroundJob/ExpireTrash.php,Command/ExpireTrash.php,Command/Expire.php}   # dispatch event
apps/files_versions/lib/{Storage.php,BackgroundJob/ExpireVersions.php,Command/Expire.php,Command/ExpireVersions.php} # dispatch event
apps/encryption/lib/Crypto/Encryption.php                  # shouldEncrypt(): files_legalhold (R5)
apps/provisioning_api/lib/Controller/UsersController.php   # surface HintException on delete (R6)
core/Command/User/Delete.php                               # surface HintException on delete (R6)
core/shipped.json, .gitignore, psalm.xml, vite.config.ts, REUSE.toml, .github/CODEOWNERS,
.github/workflows/integration-sqlite.yml                   # bundled-app wiring (R1)
build/integration/legal_hold_features/*.feature, build/integration/features/bootstrap/LegalHoldContext.php
```

**Structure Decision**: The feature follows the monorepo's bundled-app convention (`apps/<id>/{appinfo,lib,src,templates,tests}`, modelled on `apps/files_reminders` and `apps/webhook_listeners`). The frontend is built by the root `vite.config.ts`. The four changes outside the app are limited to the extension points documented in [contracts/core-extension-points.md](./contracts/core-extension-points.md), and each can ship as a separate, independently tested PR ahead of the app (R20).

## Phase 0 / Phase 1 Outputs

- Phase 0: [research.md](./research.md). It covers 20 decisions, including the resolutions of the spec's planning concerns: immediate hold effect without a cache (R3), the silent-hold marker (R11: no tag or marker at all; `files_retention` integration is out of scope for 36), and preservation storage, quota and encryption (R5).
- Phase 1: [data-model.md](./data-model.md), [contracts/](./contracts/) (OCS API, item reference, export/load file, core extension points, occ) and [quickstart.md](./quickstart.md).

## Known Risks and Follow-ups

- **Experimental APIs**: `NCU\Search` and the new `NCU\Files\Events` event may change. Both the app and its dependencies are in this repository, so changes are caught by CI.
- **Preservation cost**: deleting a large folder while held copies every contained file before the delete returns. This is accepted (defensibility over availability, spec Assumptions), and the cost is visible in admin usage.
- **Residual trash sizing effect** (R5): `Trashbin::calculateFreeSpace()` counts `files_legalhold` in the window between release and nightly purge.
- **Relativity transport** is limited to authenticated upload of the archive to a configured endpoint. Full import orchestration is a follow-up.
- **Sub-admins** deleting a held user see a generic legal-hold hint (R6). The case is not revealed.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G4: feature exceeds a single focused PR | 7 user stories spanning storage, notifications, search, export and outbound delivery | A single PR would be unreviewable. The 6-PR split in R20 keeps each PR to one concern. |
| Changes outside the new app (core `lib/unstable`, trashbin, versions, encryption, provisioning_api, core command) | Expiry pause (FR-014), encryption at rest of preserved copies, and a visible deletion veto (FR-018) cannot be achieved from inside the app | Per-user config overrides leak silent holds (R4). Appdata storage is excluded from encryption (R5). Throwing without caller handling shows only a generic error (R6). |
| Own outbound guard instead of plain `IClient` | FR-033 requires refusal of internal addresses even when `allow_local_remote_servers` is on, and redirect checks for allow-listed hosts | `IClient` skips both checks once local addresses are allowed (`Client::buildRequestOptions`). |
