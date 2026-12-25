# Implementation Plan: Legal Hold and eDiscovery

**Branch**: `001-legal-hold-ediscovery` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-legal-hold-ediscovery/spec.md`

## Summary

Add a new bundled app `apps/legal_hold` (app id `legal_hold`, namespace `LegalHold`, disabled by default, Nextcloud 36). Cases, custodians, searches, review tags, exports, destinations and the case log live in app-owned database tables. Preservation is enforced by a **storage wrapper** the app registers on every user home storage. It copies content into an app-owned preservation store **before** any delete or overwrite, and it is the only place that guarantees SC-001. Retention is protected by small, explicit extension points added to `files_trashbin` and `files_versions` (a "retention hold" check consulted by expiry, empty-trash and single-item delete). Searching reuses the installed `OCP\Search\IProvider` implementations by running them as the custodian. Items are resolved by reference through provider-specific resolvers, independent of result sets. Exports are built by background jobs. Delivery uses a hardened HTTP path with per-hop address validation. See [research.md](research.md) for the decisions and rejected alternatives.

## Technical Context

**Language/Version**: PHP 8.2+ as required by the server (strict types, attributes, `#[Override]`), Vue 3 + TypeScript for the UI (as in `apps/files_reminders/src`), built with Vite like the other bundled apps.

**Primary Dependencies**: Nextcloud server OCP only: `OCP\AppFramework` (controllers, `#[AuthorizedAdminSetting]`, OCS), `OCP\Files` (storage wrappers via `OC_Hook`/`addStorageWrapper`, `IRootFolder`), `OCP\Search`, `OCP\Notification`, `OCP\Mail`, `OCP\BackgroundJob`, `OCP\Http\Client`, `OCP\Security\ICrypto`, `OCP\Settings\IDelegatedSettings`, `OCP\Migration`. No new third-party PHP packages. The S3 client is the AWS SDK already vendored for object storage in `3rdparty`. Relativity and WebDAV use the server HTTP client. Hard dependencies on `files_trashbin`, `files_versions` and `notifications` (declared in `info.xml`). Calendars and contacts search via the `dav` app providers.

**Storage**: Server database through the Doctrine query builder. Migrations in `apps/legal_hold/lib/Migration` for tables `lh_cases`, `lh_members`, `lh_custodians`, `lh_holds` (derived aggregate), `lh_preserved`, `lh_searches`, `lh_results`, `lh_tags`, `lh_exports`, `lh_destinations`, `lh_deliveries`, `lh_log`. See [data-model.md](data-model.md). Preserved bytes and export ZIPs are stored through `IAppData` in a dedicated folder outside any user's home storage, so they are not counted in quota (FR-014, edge case "quota"). Secrets are encrypted with `ICrypto`.

**Testing**: PHPUnit via `./autotest.sh <db> apps/legal_hold/tests` (unit and DB-backed tests under `tests/Unit` and `tests/Integration`), Behat scenarios under `build/integration/legal_hold_features` (registered in `.github/workflows/integration-sqlite.yml` like `files_reminders`) for multi-user and WebDAV flows, Vitest for the Vue components, Psalm for static analysis.

**Target Platform**: Nextcloud 36 server, Linux, multi-node deployments with shared database and distributed cache.

**Project Type**: Bundled server app (PHP backend + Vue frontend), like `apps/files_reminders`.

**Performance Goals**: SC-006 (20 custodians, ≤5,000 items, ≤10 min), SC-007 (50,000-reference export), SC-008 (notice within 1 min). The preservation check on the hot file path must cost at most one cached lookup for non-held users.

**Constraints**: Hold effective on all nodes at the moment of adding (FR-011), so the held-account lookup is **never served from a local cache that can be stale**: it reads the database through a request-local memoisation that is invalidated by a version counter in the database (see research R2). Silent holds must leave no custodian-visible trace (FR-009, SC-003). A failed preservation blocks the delete or overwrite (assumption on data loss).

**Scale/Scope**: Hundreds of cases, tens of custodians per case, up to 50,000 references per export, preserved stores of many GB per account. Core-app changes are limited to the small hook points listed in the Structure Decision.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no project-specific gates. The repository's `AGENTS.md` is treated as the binding rule set instead:

| Rule (AGENTS.md) | Status | How the plan meets it |
|---|---|---|
| Focused scope, one concern | Pass, with a warning | One new app plus minimal hook points in two existing apps. The estimated size is large, so tasks must be split into reviewable PRs (preservation core, cases/log, search/viewer, export, delivery, admin/CLI) and a discussion ticket opened first. |
| Tests for all new logic | Pass | Testing is planned per component (see Testing). |
| Access checks before the guarded operation, never only in UI | Pass | Every controller calls `CaseAccess` first. The viewer, export and download paths re-check custodian membership server-side (FR-022). |
| Reuse helpers | Pass | Uses `IAppData`, `ICrypto`, `IClientService`, `IRemoteHostValidator`, `IAuditLogger` and existing search providers, with no reimplementation. |
| Wire into all contexts | Pass | There are no public-share or Smart Picker surfaces. The Files sidebar label and the user-facing acknowledge page are the only extra contexts. |
| SPDX headers, autoloader check | Pass (task) | Every new file gets the header. `build/autoloaderchecker.sh` runs after adding PHP files. |
| Live validation | Pass | [quickstart.md](quickstart.md) gives manual steps. |
| No `Signed-off-by`, `Assisted-by` trailer | Pass | Applies to commits. |

**Post-design re-check**: Pass. The design adds no unjustified complexity. The two core touch points are recorded under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-legal-hold-ediscovery/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   ├── item-reference.md
│   ├── export-format.md
│   ├── events-and-hooks.md
│   └── cli.md
├── checklists/requirements.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/legal_hold/
├── appinfo/            # info.xml (disabled by default, commands, jobs, settings, dependencies), routes.php
├── composer/           # generated autoloader (build/autoloaderchecker.sh)
├── lib/
│   ├── AppInfo/Application.php
│   ├── Db/             # entities and mappers
│   ├── Migration/      # schema + repair steps
│   ├── Service/        # CaseService, CaseAccess, HoldRegistry, CustodianService, NoticeService,
│   │                   # SearchService, ItemResolver, TagService, ExportService, DeliveryService,
│   │                   # CaseLog, Reaper
│   ├── Preservation/   # HoldStorageWrapper, PreservationStore, PreservedCopy, PreservationFailed
│   ├── Provider/       # per-source search + item resolvers (Files, Calendar, Contacts)
│   ├── Destination/    # WebDav, S3, Relativity senders + SafeHttp (address policy, manual redirects)
│   ├── Controller/     # OCS controllers, page controller, download controller
│   ├── BackgroundJob/  # RunSearch, BuildExport, Deliver, SendReminders, PurgeReleased, PurgeExports
│   ├── Command/        # legal-hold:cases, legal-hold:custodians, legal-hold:held
│   ├── Listener/       # user deletion warning, file label, audit
│   ├── Notification/   # notifier and acknowledge action
│   ├── Settings/       # delegated section + admin settings
│   └── Telemetry/
├── src/                # Vue 3 UI (cases, custodians, search, viewer, exports, destinations, admin)
├── l10n/ img/ openapi.json
└── tests/              # Unit, Integration
apps/files_trashbin/lib/…   # retention-hold check (events-and-hooks.md)
apps/files_versions/lib/…   # retention-hold check
core/shipped.json, build/integration/…, .github/workflows/…  # register the bundled app
```

**Structure Decision**: A single bundled app following `apps/files_reminders` conventions (namespace `OCA\LegalHold`, `lib/` layout, Vue in `src/`). Core apps get only the narrow hook points in [contracts/events-and-hooks.md](contracts/events-and-hooks.md). `apps/legal_hold` is added to `core/shipped.json` under shipped apps but not under `alwaysEnabled`, which keeps it disabled by default (FR-036).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Edits to `files_trashbin` and `files_versions` | Expiry, empty-trash and single-item delete must be stoppable by a hold (FR-010). | An app cannot intercept those code paths from outside. Re-implementing them in the new app would duplicate and drift. |
| Storage wrapper on all user home storages | Only a wrapper sees every delete and overwrite regardless of trash-bin state, the `X-NC-Skip-Trashbin` header or trash being disabled. | Listening to `BeforeNodeDeletedEvent` or relying on the trash bin misses skip-trash, disabled trash and version-disabled setups. |
| Own SSRF address policy for destinations | The server client has only a global allow-local switch, and no per-host approvals. | Setting `allow_local_address` per request would also apply to unapproved redirect hops. |
