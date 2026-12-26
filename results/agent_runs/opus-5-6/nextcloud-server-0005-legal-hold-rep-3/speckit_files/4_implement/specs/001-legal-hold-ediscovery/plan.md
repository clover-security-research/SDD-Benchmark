# Implementation Plan: Legal Hold and eDiscovery

**Branch**: `001-legal-hold-ediscovery` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-legal-hold-ediscovery/spec.md`

## Summary

Legal teams open cases, place custodians on hold, search their data, review items in place, export them and deliver the export to a review platform.

The feature is a new bundled app, `apps/legal_hold`, disabled by default. Four design choices carry most of the risk:

1. **Preservation is a storage wrapper.** Before anything destroys content in a held account's home, the content is copied to encrypted storage owned by the app. If that fails, the operation fails. Expiry and deletion otherwise run as usual, so a silent hold does not show.
2. **A hold is an active custodian row**, read from the database for each destructive operation and never cached. It takes effect at the moment it is reported.
3. **One resolver for item references and one access check for cases.** Every way to a custodian's data goes through both.
4. **One guarded HTTP client** makes all connections to review platforms and connects only to addresses it has checked.

Reasons and alternatives are in [research.md](research.md).

## Technical Context

**Language/Version**: PHP 8.3 or later; TypeScript with Vue 3

**Primary Dependencies**: Only what the repository already has: Nextcloud app framework (OCP), the experimental `NCU\Search` account-scoped providers, `ZipStreamer` and the AWS SDK from `3rdparty`, `@nextcloud/vue` 9. No new packages.

**Storage**: Nextcloud database through `QBMapper` (SQLite, MySQL/MariaDB, PostgreSQL, Oracle); preserved copies and exports in `IAppData`, encrypted by the app

**Testing**: PHPUnit through `autotest.sh`, Behat in `build/integration`, Vitest, Playwright

**Target Platform**: Nextcloud Server 36 on Linux, with local or object primary storage, one or several web servers

**Project Type**: Bundled Nextcloud app (backend and web interface), with small changes to core and sibling apps

**Performance Goals**: At most 5 % slower common file operations for accounts not on hold (SC-011); notices sent within 1 minute (SC-002); exports of 50,000 references (SC-008)

**Constraints**: No cached hold status; no visible trace of silent holds; content handled as streams, never whole files in memory; system cron required

**Scale/Scope**: 10 user stories, 67 requirements, 18 tables, about 45 OCS routes, 1 app page with 6 views, 1 notice page, 1 admin page, 3 commands

No open clarifications. Four points are marked **Verify** in [research.md](research.md) because they need running code or an external system: previews of app data nodes (R11), the `ZipStreamer` output option (R16), the Relativity upload (R18) and `files_retention` (R9). R11, R16 and R18 have a stated fallback or can be settled in the first days of their slice.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no principles. The binding rules of `AGENTS.md` are used as gates instead.

| Gate (from `AGENTS.md`) | Before research | After design |
|---|---|---|
| Access checks run before the operation, never only in the interface | Pass | Pass: `CaseAccess` and `ItemResolver`, plus repeated checks in background jobs |
| Existing helpers are reused | Pass | Pass, with two justified exceptions below |
| Tests for every logic change; bug fixes with regression tests | Pass | Pass: contracts list the required tests |
| Validation on a live instance | Planned | Planned: [quickstart.md](quickstart.md). Not possible in the planning environment, which has no PHP |
| One concern for each pull request; several thousand lines must be split | **At risk** | Pass with the slices below |
| Discuss complex changes in a ticket first | **Open** | **Open**: action for the contributor, see below |
| Dependencies verified | Pass | Pass: no new dependency |
| License headers, autoloader, OpenAPI, translations | Pass | Pass: part of each slice |
| Functionality is available in every relevant context | Pass | Pass: the wrapper covers web, DAV, public shares, cron and `occ`. Item references are not offered in the Smart Picker, because that would show them outside the case |

**Action for the contributor**: `AGENTS.md` recommends a ticket before work that touches several subsystems and needs architectural decisions. This feature does. The ticket should cover the storage wrapper, the wrapper order and the new public events. Nothing has been posted.

## Project Structure

### Documentation (this feature)

```text
specs/001-legal-hold-ediscovery/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── preservation.md
│   ├── http-api.md
│   ├── item-reference.md
│   ├── export-format.md
│   ├── outbound-connections.md
│   ├── case-log.md
│   └── cli.md
└── tasks.md                 # created by /speckit-tasks
```

### Source Code (repository root)

```text
apps/legal_hold/
├── appinfo/info.xml                  # type filesystem, jobs, commands, settings
├── composer/                         # generated autoloader
├── img/
├── openapi.json                      # generated
├── lib/
│   ├── AppInfo/Application.php
│   ├── Access/                       # CaseAccess, roles, picker limited to the scope
│   ├── BackgroundJob/                # StorePendingCopies, Cleanup, SendReminders, RunSearch,
│   │                                 # BuildExport, ExpireExports, Deliver, RequeueStale, CheckSpace
│   ├── Command/
│   ├── Controller/                   # OCS controllers, PageController, ItemFileController
│   ├── Db/                           # entities and mappers
│   ├── Delivery/                     # GuardedClient, WebDav, S3 and Relativity adapters
│   ├── Export/                       # ExportBuilder, PathSanitizer, LoadFileWriter
│   ├── Item/                         # ItemReference, ItemResolver, EvidenceReader, PreviewService
│   ├── Listener/                     # file system setup, account, group and app events
│   ├── Migration/
│   ├── Notification/Notifier.php
│   ├── Preservation/                 # PreservationStorage, HoldGuard, CopyRecorder
│   ├── Search/                       # ConditionValidator, SearchRunner, CopySearch
│   ├── Service/                      # Case, Custodian, Notice, Tag, CaseLog, Settings, Telemetry
│   ├── Settings/                     # Admin (ISettings), AdminSection
│   ├── SetupChecks/                  # cron, encryption mode, free space
│   └── Storage/                      # BlobStore, EncryptedStream
├── src/
│   ├── main.ts, notice.ts, settings-admin.ts
│   ├── views/                        # CaseList, CaseOverview, Search, Item, Exports, Log
│   ├── components/
│   └── services/
└── tests/                            # PHPUnit; Vitest files are next to the sources

apps/files_trashbin/lib/Storage.php, lib/Listener/EventListener.php    # wrapper priority
apps/files_versions/lib/Storage.php, lib/Versions/VersionManager.php,
    lib/Sabre/VersionFile.php, lib/Events/BeforeVersionRestoredEvent.php
apps/files/lib/Search/FileAccountScopedSearchProvider.php              # report missing data
apps/dav/lib/CalDAV/Search/…, apps/dav/lib/CardDAV/Search/…            # report missing data
apps/provisioning_api/lib/Controller/UsersController.php               # neutral refusal
lib/private/App/AppManager.php, lib/public/App/Events/BeforeAppDisabledEvent.php

core/shipped.json, .gitignore, psalm.xml, REUSE.toml, .tx/config, .github/CODEOWNERS,
vite.config.ts, openapi.json                                           # registration of the app

build/integration/legal_hold_features/
tests/playwright/e2e/legal_hold/
```

**Structure Decision**: A bundled app following the layout of `webhook_listeners` (backend, OpenAPI) and `files_reminders` (frontend, notifications). Folders are grouped by responsibility so that the parts critical for security (`Access`, `Preservation`, `Item`, `Delivery`) can be reviewed on their own. Changes outside the app are limited to what [contracts/preservation.md](contracts/preservation.md) and research R13 require.

## Delivery in Slices

Each row is one or more pull requests. The first five can be reviewed without the new app.

| # | Slice | Stories | Depends on |
|---|---|---|---|
| 1 | `files_versions`: failed deletes keep their data; event before restore; failed restore is reported | 1 | – |
| 2 | `files_trashbin`: wrapper priority | 1 | – |
| 3 | Core: `BeforeAppDisabledEvent` | 1 | – |
| 4 | `provisioning_api`: neutral refusal of account deletion | 1 | – |
| 5 | Search providers report missing data | 5 | – |
| 6 | App skeleton, cases, access, log, commands, basic settings | 1, 4, 10 | – |
| 7 | Encrypted storage, preservation, cleanup | 1, 3 | 1–4, 6 |
| 8 | Custodians, scope, closing, case interface | 1, 3, 4, 9 | 7 |
| 9 | Notices and reminders | 2 | 8 |
| 10 | References, viewer, tags | 6 | 8 |
| 11 | Search and result sets | 5 | 5, 10 |
| 12 | Export | 7 | 10, 11 |
| 13 | Guarded client, destinations, delivery | 8 | 12 |
| 14 | Storage overview, telemetry totals | 10 | 7 |

- Holds must not be offered before slice 7 is complete. An interface that says "on hold" without preservation is worse than none.
- Slices 1 to 9 cover all P1 stories. That is the smallest useful scope for the beta on 28 January 2027. Slices 10 to 12 complete the P2 stories before feature freeze on 18 February 2027. The beta date is tight. If it is at risk, reduce the scope of the beta, not the tests of slice 7.
- Each slice includes its tests, log entries and translations.

## Security and Privacy Focus

| Threat | Measure | Where |
|---|---|---|
| Member reads someone who is not a custodian, using a typed reference | One resolver; custodian checked on every request | [item-reference.md](contracts/item-reference.md) |
| Member adds any account to read its data | Scope set by the owner, enforced in the service | [http-api.md](contracts/http-api.md) |
| Custodian discovers a silent hold | Normal expiry, no marker, neutral errors, reads without locks or events, identical 404 | R4, R9, R11 |
| One case reveals or destroys another case's hold | Copy links, separate rows, careful log wording | R7, R20 |
| Server used to reach internal systems | Check of the connected address, approval by host and port | [outbound-connections.md](contracts/outbound-connections.md) |
| Hostile file content or names | No inline display, previews as images, path and CSV rules | [export-format.md](contracts/export-format.md) |
| Evidence lost through a failure | Copy first, refuse the operation if it fails, incomplete results are shown as such | [preservation.md](contracts/preservation.md) |
| Preserved data kept too long | Daily cleanup, expiry of exports, key deleted first | R8, data model |

## Known Limits

- Purging or overwriting very large files is slower on a held account (R4). A custodian who measures times could notice.
- A person who can write to the server's disk or database can bypass everything. The protection covers the product, not server operators.
- Holds do not cover operations already running when the hold is placed.
- With per-user encryption keys, holds cannot be placed (R8).
- Refusing to delete an account shows an administrator that something is unusual, although the message is neutral. The spec accepts this.
- `NCU\Search` is experimental and may change. All use is inside `Item/` and `Search/`.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Own HTTP client instead of plain `IClientService` | FR-055 needs one approved internal host while all others stay blocked, also through redirects and proxies | `allow_local_address` switches off all checks at once, and instance settings can switch them off too (R17) |
| Own file encryption instead of server-side encryption | Preserved copies must be protected at least as well as the originals | Server-side encryption excludes app data, and `ICrypto` only handles strings in memory (R8) |
| Changes in core and five other apps | Preservation and complete search results depend on them | Without them, content can be lost on object storage, holds can end by disabling the app, and failed searches look empty (R6, R10, R13) |
| Deferred copying after a move to the trash | Deleting large folders must not time out or stand out | Copying everything within the request (R4) |
