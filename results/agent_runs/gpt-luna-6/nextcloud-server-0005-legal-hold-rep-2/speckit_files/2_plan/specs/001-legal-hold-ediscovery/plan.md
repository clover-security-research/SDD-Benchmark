# Implementation Plan: Legal Hold and eDiscovery

**Branch**: `001-legal-hold-ediscovery` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-legal-hold-ediscovery/spec.md`

## Summary

Add a first-party `legal_hold` app for case administration, case scoped authorization, holds, search, review, exports, and delivery. Keep case workflow and durable metadata in the app. Use the existing account-scoped search provider registry for files, calendars, and contacts. Preserve file states in private app data before overwrite or deletion, and coordinate with the files, trashbin, and versions cleanup paths so expiry and quota cleanup cannot remove held evidence. Use server background jobs for searches, exports, delivery retries, reminders, and cleanup. Enforce case access in services before returning or mutating any case data, and emit the required instance audit events.

This crosses several Nextcloud subsystems and has security and retention implications. The repository guidance recommends an alignment ticket before implementation; this plan records that recommendation, but does not create a ticket.

## Technical Context

**Language/Version**: PHP 8.3; TypeScript and Vue 3, matching the server toolchain.

**Primary Dependencies**: Nextcloud AppFramework, DB/query builder, `IAccountScopedSearchProviderRegistry` (experimental), `IJobList`/background jobs, notification and mail APIs, `IClientService`, `ICrypto`, and existing ZIP support. No new runtime dependency is planned.

**Storage**: Nextcloud database for case and workflow metadata; private `IAppData` storage for preserved file content and generated export packages. Encrypt delivery credentials with `OCP\Security\ICrypto`. Reconcile active preserved bytes and usage per custodian; remove preserved content after the final active hold during nightly cleanup.

**Testing**: App PHPUnit unit, API, and integration tests; existing files, trashbin, and versions tests for lifecycle integration; Vitest for Vue behavior; live Nextcloud acceptance validation for hold, authorization, search, review, and export flows.

**Target Platform**: Self-hosted Nextcloud Server instances on supported PHP 8.3+ platforms and configured database/file storage backends.

**Project Type**: Bundled Nextcloud server app with targeted integration changes to files, files_trashbin, files_versions, DAV, settings, and audit event handling.

**Performance Goals**: Meet the spec's 95% within five minutes target for a representative 1,000-item search. Search and export work must be paged and queued so large result sets do not run in a web request. Accept up to 50,000 item references per export request.

**Constraints**: Preservation must complete before a destructive file mutation; if durable preservation fails, fail that mutation rather than silently lose held evidence. Hold state is the union of all active case holds for a custodian. Every API, job, download, and content lookup must enforce case access. Private delivery endpoints require explicit administrator authorization and policy checks on every redirect. Metrics stay disabled unless opted in, and must exclude item content.

**Scale/Scope**: Cases, multiple case members and custodians per case, overlapping holds across cases, paged provider results, and asynchronous searches/exports/deliveries. Version 1 is limited to home storage and installed file, calendar, and contact providers as specified.

## Constitution Check

The checked-in `.specify/memory/constitution.md` still contains the untouched template placeholders, so it defines no ratified project principles. Planning gates use the repository's `AGENTS.md` requirements and the feature's acceptance criteria:

- **Access control**: Pass as a design gate. Authorization belongs in backend services and must run before case, result, item, log, or export data is read or changed. Unauthorized lookups must not reveal whether a case or item exists.
- **Preservation and integrity**: Pass as a design gate. Use a protected evidence store and cover normal mutation plus direct trash/version deletion and expiry paths. Never delete held content because of quota or routine retention.
- **Tests and runtime validation**: Pass as a design gate. Add behavior tests for each changed logic path and validate runtime behavior on a live Nextcloud instance before submission.
- **Dependencies and scope**: Pass. Reuse server APIs and installed providers; no third-party package is proposed. Keep implementation in one bundled app with narrowly scoped lifecycle integrations.
- **Complexity**: Requires maintainer alignment before implementation due to cross-subsystem lifecycle changes, persistent legal evidence, outbound delivery, and security boundaries. Recommend opening a design ticket before code work.

No constitution violation is identified. Re-evaluate these gates after design and during implementation review.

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
└── tasks.md                 # Phase 2, created by $speckit-tasks
```

### Source Code (repository root)

```text
apps/legal_hold/
├── appinfo/                 # App registration and route declarations
├── lib/
│   ├── AppInfo/
│   ├── Controller/          # Web and OCS API controllers
│   ├── Db/                  # Entities, QBMapper classes, migrations
│   ├── Service/             # ACL, case, hold, search, review, export, delivery
│   ├── BackgroundJob/       # Search/export/delivery workers and timed cleanup
│   ├── Notification/       # Hold notices and acknowledgement handling
│   └── Settings/            # Instance administration
├── src/                     # Vue 3 / TypeScript case and admin interfaces
└── tests/                   # PHPUnit unit/API/integration tests and frontend tests

apps/files_versions/lib/     # Pre-mutation preservation and version expiry guards
apps/files_trashbin/lib/     # Manual and scheduled trash deletion guards
apps/files/lib/Search/       # Existing file provider reused
apps/dav/lib/{CalDAV,CardDAV}/Search/  # Existing calendar/contact providers reused
apps/admin_audit/lib/        # Existing audit integration patterns reused
```

**Structure Decision**: Implement case workflow as one bundled app under `apps/legal_hold`, following existing app registration, `Db/*Entity`, `QBMapper`, migration, controller, Vue, and test conventions. Keep file evidence lifecycle integration in the existing files, trashbin, and versions owners, where their mutation and cleanup paths are implemented. Use the DAV account-scoped providers and audit infrastructure through their existing extension points rather than duplicating those subsystems.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Cross-subsystem lifecycle integration | Held file content must survive overwrite, deletion, manual trash removal, expiry, quota cleanup, and overlapping holds while normal user file operations continue. | Keeping copies only in the standard trashbin or versions storage does not protect every direct deletion and cleanup route. |
| Persistent case evidence and outbound delivery | Search results, case logs, exports, credentials, and delivery attempts need durable, case-scoped records and asynchronous processing. | A single controller or existing retention feature cannot provide the required auditability, access boundary, and retry behavior. |
