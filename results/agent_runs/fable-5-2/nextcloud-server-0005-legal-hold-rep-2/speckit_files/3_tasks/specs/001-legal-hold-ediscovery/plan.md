# Implementation Plan: Legal Hold and eDiscovery

**Branch**: `001-legal-hold-ediscovery` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-legal-hold-ediscovery/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Legal teams get a *case* in Nextcloud: a team-only container in which they place accounts on hold, search those accounts' files, calendars and contacts, review and tag items in place, export them with a load file, and deliver exports to a review platform, with every step in a case log.

Technical approach, in one paragraph: a new bundled app `apps/legal_hold` (PHP backend, Vue 3 frontend, ships disabled). Preservation is done by a storage wrapper that copies content to the app's appdata before any delete, overwrite or purge on a held account's home storage; whether an account is held is read from the database at the moment of each such operation, so there is no gap. Trash and version expiry are paused through one new vetoable event in each of `files_trashbin` and `files_versions`. Custodian data is reached only through the existing account-scoped search sources (`NCU\Search`), and only after a single item-access check that binds every item reference to the case's current custodians. All case endpoints pass an app middleware that denies by default. Outbound traffic to review platforms goes through one guarded HTTP client that vets every address and every redirect hop against an admin-approved list.

Decisions and their evidence: [research.md](./research.md).

## Technical Context

**Language/Version**: PHP 8.2+ as required by Nextcloud server 36 (`declare(strict_types=1)`, attributes, enums); TypeScript + Vue 3.5 for the frontend

**Primary Dependencies**: Nextcloud app framework (`OCP\AppFramework`: OCS controllers, attribute routes, middleware, `Entity`/`QBMapper`, migrations, background jobs); `NCU\Search` account-scoped search sources (experimental, in this repo); `OCP\Files` storage wrappers and `IAppData`; `OCP\Notification`, `OCP\Mail`; `OCP\Http\Client\IClientService`; `OCP\Security\ICrypto`; `OCP\Log\Audit\CriticalActionPerformedEvent`; frontend `@nextcloud/vue` 9, `vue-router` 5, `pinia`, `@nextcloud/axios`. No new Composer or npm packages. ZIP writing and S3 request signing use libraries already in `3rdparty` (to verify once the submodule is checked out — research R15, R16)

**Storage**: Nextcloud database through the query builder (SQLite, MySQL/MariaDB, PostgreSQL, Oracle) — 15 tables prefixed `legalhold_` ([data-model.md](./data-model.md)); preserved copies and export archives in the app's appdata folder

**Testing**: PHPUnit via `./autotest.sh <sqlite|pgsql> apps/legal_hold/tests` (unit tests, plus database-backed and filesystem-backed integration tests using `Test\TestCase` and the `DB` group); Vitest for frontend units (`npm test`); Playwright end-to-end under `tests/playwright/e2e/legal_hold`; Psalm; OpenAPI check

**Target Platform**: Nextcloud server (Linux, web server + cron/occ), all supported databases and primary storages (local and object store)

**Project Type**: Bundled Nextcloud app (web application: PHP backend + single-page Vue frontend) plus two small additions to existing bundled apps

**Performance Goals**: SC-013 — no perceptible slowdown for accounts not on hold (one indexed query per delete/overwrite); SC-007 — search over 10 custodians × ~100,000 files within 30 minutes; SC-003 — notice within 5 minutes (sent in the request that adds the custodian); SC-009 — item viewer from reference in under 30 seconds

**Constraints**: hold effective at commit, everywhere (FR-012); preservation fails closed; nothing visible to a silently held custodian (FR-027); case existence not disclosed to non-team users (FR-007); item references honoured only for current custodians (FR-036); no outbound request to an internal address without admin approval, including via redirects (FR-048 to FR-051); credentials write-only (FR-046); only public (`OCP`) or already-used private APIs; every new file with SPDX header; tests for every logic change (AGENTS.md)

**Scale/Scope**: tens of open cases, up to hundreds of custodians per instance, ~100,000 files per custodian, exports up to 50,000 items; about 90 PHP classes, 3 frontend entry points, ~45 API endpoints; well above the size of one reviewable pull request — see [Delivery slices](#delivery-slices)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders only), so it defines no principles. The gates below are taken from the binding project rules in `AGENTS.md` instead. This substitution is a decision made here because nobody was available to ratify a constitution.

| # | Gate (source: AGENTS.md) | Before research | After design |
|---|---|---|---|
| G1 | Access checks run before the operation they guard, never only in the UI | PASS — required by FR-007 | PASS — deny-by-default middleware + single item-access service (research R3, R4; [contracts/ocs-api.md](./contracts/ocs-api.md)) |
| G2 | Every logic change comes with tests that fail if the logic breaks | PASS (planned) | PASS — test layout below; quickstart lists the behaviours |
| G3 | Reuse existing helpers and conventions; no unverified dependencies | PASS | PASS — search sources, HTTP client, crypto, notifications, audit event reused; no new packages; unverified library behaviour is marked in research |
| G4 | New PHP files: SPDX header, `build/autoloaderchecker.sh` | PASS (planned) | PASS — part of slice 1 |
| G5 | User-facing changes wired into every context where the component is used | PASS | PASS — the feature adds its own pages; it deliberately adds nothing to Files, public share pages or pickers (research R10, R11) |
| G6 | Focused pull requests; warn when a change grows to several thousand lines | **ATTENTION** | **Justified** — see Complexity Tracking and Delivery slices |
| G7 | Complex, multi-subsystem features: open a ticket for discussion first | **ATTENTION** | **Action for the contributor** — open a ticket with this plan before implementation; the plan cannot do that itself |
| G8 | Runtime behaviour validated on a live instance | PASS (planned) | PASS — [quickstart.md](./quickstart.md) |
| G9 | Security: verify access control, authentication patterns and dependency names by hand | PASS | PASS — the security-relevant decisions are listed below for human review |

No gate fails. G6 and G7 need action by the contributor, not a design change.

### Security decisions to review by hand (G9)

1. **Case boundary** — every endpoint declares an access rule; undeclared → refused; no-access and not-found are the same 404; child IDs always resolved together with the case ID.
2. **Item boundary** — an item reference is honoured only if its account is a current custodian of that case; checked for view, preview, download, tag, export request and export build. The search sources themselves check nothing.
3. **Search boundary** — scope user IDs and filter properties are validated before a search is created; custodians are re-checked when the job runs.
4. **Other cases' holds** — preserved copies are reachable only from a case's own hold start; notices and the picker reveal nothing about other cases.
5. **Admin vs. delegated manager** — delegation grants only "may open cases"; approved hosts, per-account usage and all settings are instance-admin only; the delegated class grants no app-config writes.
6. **Outbound requests** — one client; https only; own address classification that ignores `allow_local_remote_servers`; pinned address; manual redirects with per-hop check; credentials only to the configured or an approved host; 4 KB plain-text, secret-masked responses.
7. **Credentials** — encrypted at rest, never returned, re-entry on endpoint/type/flag change, absent from logs.
8. **Untrusted content** — previews are server-rendered images; downloads are attachments; all strings rendered as text; CSV values neutralised; ZIP paths sanitised and unique.
9. **Silent holds** — nothing written to the custodian's storage, tags, activity or notifications; custodian-facing endpoints identical for silent and no hold.

## Project Structure

### Documentation (this feature)

```text
specs/001-legal-hold-ediscovery/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── ocs-api.md       # endpoints, roles, access matrix, endpoint rules
│   ├── export-format.md # item reference, ZIP layout, CSV columns
│   └── occ-commands.md  # CLI, new events in trashbin/versions, audit operations
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/legal_hold/
├── appinfo/info.xml                 # id, namespace LegalHold, <types><filesystem/>, settings, commands, background jobs
├── composer/                        # generated by build/autoloaderchecker.sh
├── img/                             # app.svg, app-dark.svg
├── openapi.json (+ .license)        # generated
├── lib/
│   ├── AppInfo/Application.php      # listeners, middleware, notifier, storage wrapper registration
│   ├── ResponseDefinitions.php      # psalm types for API responses (no credentials field exists)
│   ├── Access/                      # CaseAccessService, CaseRole, CaseAction, ManagerCheck
│   │   └── Attribute/               # RequiresCaseAccess, RequiresManager, CustodianSelf
│   ├── Middleware/CaseAccessMiddleware.php
│   ├── Controller/                  # Page, Case, Member, Custodian, Notice, Search, Item, Tag,
│   │                                # Export, Destination, Delivery, Log, AdminSettings
│   ├── Db/                          # one Entity + Mapper per table in data-model.md
│   ├── Migration/Version1000Date<ts>.php
│   ├── Service/                     # CaseService, CustodianService, HoldService, NoticeService,
│   │                                # SearchService, FilterValidator, ItemService, TagService,
│   │                                # ExportService, DestinationService, DeliveryService,
│   │                                # CaseLogService, MetricsService, SettingsService
│   ├── Item/                        # ItemRef (parser/value object), ItemAccessService, ItemNotFoundException
│   ├── Storage/                     # PreservationWrapper, PreservationService, PreservedStore
│   ├── Export/                      # ArchiveBuilder, PathAllocator, CsvWriter
│   ├── Delivery/                    # GuardedHttpClient, EndpointPolicy, ResponseSanitizer,
│   │   └── Adapter/                 # IDestinationAdapter, WebDavAdapter, S3Adapter, RelativityAdapter
│   ├── Listener/                    # BeforeFileSystemSetup, BeforeUserDeleted, UserDeleted,
│   │                                # BeforeTrashExpired, BeforeVersionsExpired, AppDisable
│   ├── BackgroundJob/               # SearchJob, ExportJob, DeliveryJob (queued);
│   │                                # ReminderJob, CleanupJob (timed, nightly)
│   ├── Notification/Notifier.php
│   ├── Settings/                    # Admin, AdminSection, CaseManagers (delegation only)
│   └── Command/                     # Cases, Custodians, HeldAccounts, Metrics, Disable
├── src/
│   ├── main.ts, settings-admin.ts, notice.ts
│   ├── router/, store/, services/   # API client per resource
│   ├── views/                       # CaseList, CaseView (tabs), ItemViewer, NoticeView, AdminSettings
│   └── components/                  # CustodianPicker, FilterBuilder, ResultTable, TagChips,
│                                    # ExportDialog, DestinationForm, DeliveryStatus, CaseLog
├── templates/                       # mount points only
└── tests/
    ├── Access/, Item/, Service/, Controller/, Export/, Delivery/, Command/   # unit
    └── Integration/                 # preservation through the real filesystem, expiry pause,
                                     # access matrix over all routes, entitlement by hold period

apps/files_trashbin/lib/Events/BeforeTrashExpiredEvent.php        # new
apps/files_trashbin/lib/Trashbin.php                              # dispatch in expire()
apps/files_trashbin/tests/                                        # test for the skip
apps/files_versions/lib/Events/BeforeVersionsExpiredEvent.php     # new
apps/files_versions/lib/Storage.php                               # dispatch in expire(), expireOlderThanMaxForUser()
apps/files_versions/tests/

tests/playwright/e2e/legal_hold/                                  # end-to-end specs

# Lists that need the new app
core/shipped.json            # shippedApps only
.gitignore                   # !/apps/legal_hold
psalm.xml                    # project files + tests ignore
vite.config.ts               # modules.legal_hold entries
REUSE.toml, .tx/config, .github/CODEOWNERS
openapi.json, dist/          # regenerated
```

**Structure Decision**: One new bundled app following the layout of existing apps such as `apps/webhook_listeners` (attribute routes, `Db`/`Service`/`Controller`, delegated settings) with its frontend in `apps/legal_hold/src` built by the root Vite config. The only code outside the app is one event class and one dispatch point in each of `files_trashbin` and `files_versions`, plus the repository lists every new bundled app must be added to.

### Key design points per area

| Area | Requirement | Design | Research |
|---|---|---|---|
| Access | FR-002 to FR-009 | `CaseAccessMiddleware` + attributes; matrix in contracts | R3 |
| Items | FR-034 to FR-039, FR-042 | `ItemRef` + `ItemAccessService` as sole gate; viewer falls back to entitled preserved copy | R4, R14 |
| Hold state | FR-012, FR-015 | active custodian rows are the source of truth; checked per storage operation | R5 |
| Preservation | FR-013, FR-014, FR-018, FR-019, FR-021 | `PreservationWrapper` (priority 0, home mounts + target-side `moveFromStorage`), content-addressed blobs in appdata, fail closed | R6, R8 |
| Expiry pause | FR-014, FR-016 | new events in trashbin/versions; nightly `CleanupJob` applies FR-016 | R7 |
| Account deletion | FR-020 | highest-priority `BeforeUserDeletedEvent` listener throws | R9 |
| Marker | FR-028 | none placed | R10 |
| Notices | FR-022 to FR-026, FR-029 | `NoticeService`, notifier, mail, `ReminderJob` | R12 |
| Search | FR-030 to FR-033 | `FilterValidator`, `SearchJob` one custodian per run | R13 |
| Export | FR-041 to FR-044 | `ExportJob`, `ArchiveBuilder`, format contract | R15 |
| Delivery | FR-045 to FR-052 | `GuardedHttpClient`, `EndpointPolicy`, adapters, `DeliveryJob` with back-off | R16 |
| Logs | FR-053 to FR-055 | `CaseLogService` → table + audit event | R17 |
| Admin/CLI | FR-057 to FR-060 | settings classes, admin controller, occ commands | R18 |
| Metrics | FR-056 | `MetricsService`, occ only | R19 |

### Requirements not fully met by this plan

Stated plainly so they are not discovered late:

| Requirement | Gap | Why | Proposed handling |
|---|---|---|---|
| FR-060 (confirm before disabling) | `occ app:disable legal_hold` and the Apps page cannot ask for confirmation | core has no veto for disabling an app | own confirmed paths (`legal_hold:disable`, settings button), copies never deleted, audit entry, gap noted in case logs on re-enable; core change proposed separately |
| FR-056 (opted-in telemetry) | figures are computed and available via occ, not sent anywhere | no telemetry facility in this repository | wire into the usage-survey app in its own repository |
| Spec assumption: retention app honours a hold marker | no marker exists | a marker would be visible to admins and costly; retention app is not in this repo | preserved copies are safe regardless; confirm with PRD owners |
| FR-045 Relativity | upload contract assumed (bearer-token HTTPS upload) | no Relativity client or documentation in this repo | confirm with design partner; isolated behind the adapter interface |
| FR-013 under per-user-key server-side encryption | destructive operations by anyone other than the custodian are refused on held accounts | content cannot be read without the user's keys | documented limit; master-key encryption unaffected |
| FR-019 at rest | preserved copies are not encrypted by server-side encryption | appdata is excluded from it | documented for admins |
| FR-027 with a fixed `trashbin_size` | a full, paused trash makes deletes skip the trash | existing trashbin behaviour | documented limit; content still preserved |

### Delivery slices

The work is far larger than one reviewable pull request. Proposed order; each slice is testable on its own and keeps the app disabled by default:

1. **App skeleton, cases, team, access middleware, case log, audit** (US1, parts of US9) — includes the repository lists and autoloader.
2. **Expiry events in `files_trashbin` and `files_versions`** — two small pull requests to those apps, independent of the rest.
3. **Custodians, hold state, preservation wrapper, cleanup job, account-deletion block, CLI** (US2).
4. **Notices and reminders** (US3).
5. **Search and result sets** (US4).
6. **Item access, viewer, review tags** (US5).
7. **Exports** (US6).
8. **Destinations, guarded client, delivery** (US7).
9. **Close/delete, admin settings, metrics, disable flow** (US8, rest of US9).

Slices 1–3 are the minimum that is useful (a hold that preserves). The access middleware and its route-coverage test come first so every later endpoint is born behind it.

### Testing approach

- **Access matrix test**: iterates over every route of the app and fails if a controller method has no access attribute; then calls each case endpoint as outsider, other manager, admin, member and owner, on an open and a closed case, and compares with the matrix in the contract.
- **Item access tests**: hand-crafted references (other account, non-existent account, malformed, extra colons) against view, preview, download, tag and both export paths; identical response to a missing item; log entry written.
- **Preservation integration tests** (real filesystem, trashbin and versions enabled and disabled): each row of the table in research R6, the trash-bypass cases, cross-storage move, ownership transfer, version rollback, hold added mid-process, failure to write the copy.
- **Hold period tests**: overlapping cases, entitlement by start time, cleanup after release.
- **Endpoint policy tests**: loopback, private, link-local, IPv6 forms, names resolving to mixed addresses, `allow_local_remote_servers` on, approved host with and without the flag, redirect chains, credential forwarding.
- **Export tests**: path sanitising and uniqueness, checksum equality, omitted accounting, CSV neutralisation, 50,000 limit.
- **Silent hold test**: structured comparison of what a silently held account and a control account can query.
- **Frontend**: Vitest for stores, filter builder and reference parsing; Playwright for the main flows in the quickstart.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G6: the feature exceeds the size of one focused pull request | the spec covers nine user stories across hold, search, review, export and delivery | shipping it as one pull request is unreviewable; the plan splits it into nine slices instead |
| G7: multi-subsystem change planned without a prior maintainer ticket | nobody was available during planning | the contributor should open the ticket with this plan before implementation starts |
| Changes outside the new app (`files_trashbin`, `files_versions`) | FR-014 requires pausing expiry per account and neither app offers a hook | relying on preserved copies alone would keep the data but not meet the required pause |
| Private API use: `OC\Settings\AuthorizedGroupMapper`, `OC\Net\IpAddressClassifier`, `OC\Files\Search\*`, `OC\Files\Storage\Wrapper\Wrapper` | no public equivalent for "is delegated", address classification independent of instance config, building search operators, writing a storage wrapper | each has an in-repo precedent in a bundled app; re-implementing address classification would be riskier than reusing it |
| Storage wrapper on every mount (not only home storages) | a local-to-local move out of a held home storage is invisible to the source storage | adding the wrapper to core's cross-storage exclusion list would slow down such moves for all users |
