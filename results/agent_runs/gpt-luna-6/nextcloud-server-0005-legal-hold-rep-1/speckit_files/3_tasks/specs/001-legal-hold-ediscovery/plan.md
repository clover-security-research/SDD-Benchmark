# Implementation Plan: Legal Hold and eDiscovery

**Branch**: `001-legal-hold-ediscovery` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-legal-hold-ediscovery/spec.md`

## Summary

Deliver a Nextcloud 36 bundled app that manages legal cases, membership, holds, case-scoped search and review, evidence exports, destinations, and durable case history. Keep the app available for administration while its feature-enabled setting defaults to false; keep its preservation listener registered whenever active holds exist. Use the repository's PHP app framework, OCS routes, Vue 3 UI, database migrations, and background jobs. Integrate Files, Calendars, and Contacts through the account-scoped search providers already registered in this Nextcloud 36 checkout. Preserve pre-change file content in private app data storage so normal trash and version cleanup cannot remove held evidence. Keep case authorization and hold state authoritative in app services and enforce them on every request and background operation.

This feature spans several server subsystems and carries data-loss, access-control, and network-request risks. Before implementation, discuss the feature and its preservation integration with maintainers in a ticket, and split implementation into focused deliverables if the resulting change approaches several thousand lines.

## Technical Context

**Language/Version**: PHP 8.3 (server composer platform); JavaScript/Vue 3 for the app UI.

**Primary Dependencies**: Nextcloud 36 app framework and public APIs; OCS controller/routes; `NCU\Search\IAccountScopedSearchProvider` registry (experimental in 36.0); `OCP\BackgroundJob`; `OCP\Files\IAppData` / SimpleFS; `OCP\Security\ICrypto`; `OCP\Http\Client\IClientService`; no new external package.

**Storage**: Nextcloud-supported SQL database through `IDBConnection` and app migrations for case data, jobs, metadata, access records, and audit history; private app data storage for preserved content and generated export packages. Encrypt destination credentials with `ICrypto` before database persistence.

**Testing**: PHPUnit for PHP unit/integration tests, using repository test conventions; Vitest for Vue behavior where needed; acceptance checks on a live Nextcloud 36 instance per repository guidance.

**Target Platform**: Nextcloud Server 36, self-hosted Linux/Unix installations with supported database and filesystem backends.

**Project Type**: Bundled Nextcloud server app with PHP backend, Vue UI, OCS API, scheduled/queued jobs, and Files/DAV integration.

**Performance Goals**: Searches, exports, reminder dispatch, and delivery must run asynchronously and in bounded batches; case list, membership, and paged result operations must remain interactive. The specification sets no numeric latency or throughput targets.

**Constraints**: Feature setting defaults to disabled and cannot be turned off while open cases have active holds; do not disable the bundled app while active holds exist because doing so removes preservation listeners. Support only custodian home storage and installed Files/Calendars/Contacts providers. Preserve copies must remain independent from normal trash/version expiration. Search interfaces are experimental in Nextcloud 36 and must be isolated behind an app-owned adapter. Destination requests are limited to saved destination records and the instance HTTP client's network policy. Authorize in service/controller paths before reading or mutating case data. Do not expose private app data paths or destination secrets. The UI and OCS API are authenticated case-team/admin surfaces; no public-share or embedded access path is introduced.

**Scale/Scope**: One instance can have multiple cases and overlapping case holds per account; exports accept at most 50,000 item references. Data-volume and concurrency targets are unspecified; use pagination, streaming, batching, bounded queue work, and indexed foreign keys.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The checked-in `.specify/memory/constitution.md` contains only template placeholders and defines no ratified principles, constraints, or workflow gates. There are therefore no constitution-specific violations to assess. Repository `AGENTS.md` requirements remain applicable: access checks before operations, behavior tests for logic, live-instance validation for runtime changes, and a maintainer discussion ticket for this multi-subsystem feature. The plan does not create implementation code or run tests.

**Pre-research gate**: PASS, with no assessable project constitution rules.

**Post-design gate**: PASS, with the same limitation. The proposed isolated app and adapters keep cross-subsystem coupling explicit; dedicated preservation, case ACL checks, encrypted secrets, and constrained outbound requests address the principal risks identified by the feature and repository guidance.

## Project Structure

### Documentation (this feature)

```text
specs/001-legal-hold-ediscovery/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── ocs-api.md
└── tasks.md                 # Phase 2; not created by this command
```

### Source Code (repository root)

```text
apps/ediscovery/
├── appinfo/                 # info.xml, routes.php, app bootstrap
├── lib/
│   ├── AppInfo/             # app registration and listeners
│   ├── Controller/          # OCS and page controllers
│   ├── Db/                  # entities, mappers, migrations
│   ├── Files/               # pre-write/delete capture and private evidence store
│   ├── Search/              # adapter around account-scoped provider registry
│   ├── Service/             # cases, ACL, holds, review, exports, destinations, logs
│   ├── BackgroundJob/       # search, export, reminder, delivery, cleanup jobs
│   ├── Notification/        # notice creation and acknowledgement handling
│   └── Settings/            # delegated admin settings and app configuration
├── src/                     # Vue 3 case, search/review, and admin UI
├── templates/               # app page shell
└── tests/
    ├── unit/
    └── integration/
```

**Structure Decision**: Implement as the `apps/ediscovery` bundled app rather than adding case workflows to core or changing the semantics of Files/DAV. Register a file-event listener and use the existing source-provider registry through a narrow adapter. Keep migrations, OCS API, access policy, job orchestration, UI, and tests in the app. Add core or provider changes only if implementation testing proves the existing Nextcloud 36 contracts cannot meet the specified behavior; review such changes separately with maintainers.

## Complexity Tracking

No constitution violations require an exception. The feature's cross-subsystem scope is inherent in its requirements; the dedicated app boundary and provider/listener adapters contain that complexity. The maintainer ticket and focused delivery sequence are planning recommendations, not exceptions to project rules.
