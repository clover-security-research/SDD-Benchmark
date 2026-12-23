# Implementation Plan: Legal Hold and eDiscovery

**Branch**: `001-legal-hold-ediscovery` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-legal-hold-ediscovery/spec.md`

## Summary

Add a bundled `legalhold` server app that owns cases, membership and custodian holds, case-scoped review, exports, destinations, and an exportable case log. The app integrates with file lifecycle events and the account-scoped search providers present in this Nextcloud 36 checkout. Held file content needs an app-managed protected preservation store: ordinary versions and trashbin content are both subject to normal expiry and quota cleanup and cannot be the sole record of held material. Search, export, notice, delivery, and cleanup work runs through background jobs. Authorization is checked in the app service layer before case data or preserved content is resolved.

## Technical Context

**Language/Version**: PHP 8.3 for server code; Vue/TypeScript for app UI, following bundled app conventions.

**Primary Dependencies**: Nextcloud App Framework/OCP APIs; Doctrine DBAL via Nextcloud app migrations and mappers; `NCU\Search\IAccountScopedSearchProvider` for Files, Calendar, and Contacts where available; existing OCP notification, background-job, file, DAV, and HTTP client APIs. The account-scoped search API is marked unstable in this checkout and will be isolated behind app-owned source adapters.

**Storage**: App-owned database tables for case metadata and workflow records; app-private storage for preserved bytes and temporary/completed export packages. No user-facing trash or versions storage is the source of truth for preservation.

**Testing**: PHP unit/integration tests under `apps/legalhold/tests` and app UI tests following existing Vue/TypeScript conventions. Runtime behavior also requires validation on a live test Nextcloud instance.

**Target Platform**: Nextcloud Server 36 and PHP 8.3, using supported app interfaces available in this checkout.

**Project Type**: Bundled Nextcloud server app with PHP backend, Vue/TypeScript app UI, OCS API, database migrations, and background jobs.

**Performance Goals**: Searches, exports, cleanup, reminders, and deliveries are asynchronous. Support export selection of up to 50,000 references without loading the full package into memory. The specification sets no fixed completion-time or request-latency targets.

**Constraints**: Preserve normal custodian file operations; preserve files across delete, overwrite, trash expiry, and version expiry; independent case holds must compose; preserve case-level confidentiality; report partial source searches; retain export packages for configured duration (30 days default); cap destination response text at 4 KB and retry deliveries for no more than 24 hours. Private-network destinations are required, so outbound destination handling needs explicit URL, DNS, redirect, and credential controls while allowing organization-authorized private endpoints.

**Scale/Scope**: One case may select up to 50,000 item references per export. The specification gives no maximum for cases, custodians, or total preserved bytes. V1 covers home storage plus Files, CalDAV, and CardDAV sources; it excludes group folders, external storage, federated accounts, Mail, Talk, and Deck.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The repository constitution at `.specify/memory/constitution.md` contains template placeholders rather than ratified principles or gates. No project-constitution violations can be assessed from that file. Repository contribution requirements still apply:

- **Access control**: Pass by design. Case membership, owner-only actions, administrator access, and item authorization are enforced in controller/service boundaries before loading case data or resolving content.
- **Tests and runtime validation**: Pass as an implementation condition. New or changed logic needs behavior-focused tests; preservation and case workflows need live-instance validation before submission.
- **Scope and design review**: Pass for planning. This feature crosses file storage, DAV sources, background processing, notices, UI, exports, and network delivery. Repository guidance recommends discussing complex cross-subsystem work in a ticket before implementation; create that discussion checkpoint before implementation begins.
- **Contribution size**: Pass for planning. Keep delivery focused and split implementation into reviewable PRs by subsystem if the resulting change approaches several thousand lines.

**Post-design gate**: Pass with the implementation conditions above. The design keeps the data and authorization boundary in one app, uses asynchronous jobs for long-running work, and treats behavior tests and live-instance validation as required gates. No constitution exception is requested.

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
apps/legalhold/
├── appinfo/                 # App metadata and OCS routes
├── lib/
│   ├── AppInfo/             # Bootstrap and event registration
│   ├── Controller/          # OCS and page controllers
│   ├── Db/                  # Entities and mappers
│   ├── Listener/            # File lifecycle and account events
│   ├── Migration/           # App-owned schema
│   ├── Search/              # Files, CalDAV, and CardDAV adapters
│   ├── Service/             # Authorization, cases, holds, review, exports
│   ├── BackgroundJob/       # Queued work and timed maintenance
│   ├── Notification/        # Notice and acknowledgement handling
│   └── Settings/            # Admin settings and oversight
├── src/                     # Vue/TypeScript case and admin UI
├── templates/               # App page templates
├── tests/                   # PHP and UI tests
└── appinfo/routes.php
```

Focused integration changes may be needed in existing apps or public interfaces if current file lifecycle hooks do not cover all delete/overwrite/expiry paths. The ownership boundary remains `apps/legalhold`; do not put case workflow tables or authorization rules in files, DAV, or admin_audit.

**Structure Decision**: Use a dedicated bundled app at `apps/legalhold`, matching the `apps/<app_id>` structure, app migrations, controllers, Vue UI, and job registration used by other server apps. Register file and DAV integration through app-owned adapters and supported event/provider interfaces. The app owns its case log; system audit records are an additional administrative trail, not a substitute for the exportable case log.

## Complexity Tracking

No constitution violations are identified. The feature's cross-subsystem scope requires architecture review before upstream release. No maintainers were available during this implementation, so the following local implementation decision records the event coverage assumption for the T002 checkpoint; it is not a claim of maintainer approval.

### T002 lifecycle architecture decision

The app registers its preservation listener for `BeforeNodeWrittenEvent` and `BeforeNodeDeletedEvent` at higher priority than ordinary listeners. For both events it reads the source node content while the original is still available and stores a durable app-private copy before normal write/delete processing continues. Normal WebDAV and DAV mutations use the same file node lifecycle and are covered by these events. Storage-backed quota cleanup that deletes through the node API is covered by the pre-delete event; trash and version expiry operate on already-deleted/versioned copies, so they do not replace the app-owned snapshot. The app-private storage is outside user home quota and normal trash/version cleanup.

The pre-change node content is read through the filesystem API, which exposes the server-readable content for encrypted home storage; this must be verified on a configured encryption instance. The implementation does not claim coverage for out-of-band storage mutations that bypass the Nextcloud node API. If testing identifies such a path, that path requires a focused integration change before release. DAV, storage-wrapper, cleanup, encryption, and quota event ordering still requires validation on a disposable Nextcloud 36 instance.
