# Implementation Plan: Offboarding and Handover

**Branch**: `001-offboarding-handover` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-offboarding-handover/spec.md`

## Summary

Add a bundled `offboarding` app as the owner of plans, permissions, personal-folder designations, notes, connectors, HR event idempotency, cutoff progress, notifications, and reports. Integrate it with existing user, token, remote-wipe, group, Files ownership-transfer, sharing, trashbin/version, DAV, audit, and notification services. Extend DAV absence storage/service semantics to support an out-of-office reply with no end date; the current service requires a last day. Use OCS APIs for authenticated plan and administration operations, a signature-checked inbound HR event endpoint, and persisted background work for reminders, cutoff steps, and callback retries. Treat the live read-only Files preview and resumable transfer/deletion orchestration as explicit cross-app integrations; the repository does not currently expose them as a single service.

## Technical Context

**Language/Version**: PHP 8.3; Vue 3 and TypeScript/JavaScript for web settings and Files UI.

**Primary Dependencies**: Nextcloud App Framework and OCP APIs; Doctrine DB abstraction through `IDBConnection`/schema migrations; existing Files, sharing, DAV, user, group, notification, HTTP client, and audit services. Use `OCP\AppFramework\Http\ZipResponse` for personal archive delivery. For PDF reports, use a small server-side renderer adapter backed by `dompdf/dompdf` after locking the compatible release and checking the repository's dependency/license review; Packagist lists the package and its PHP/runtime requirements ([Packagist package record](https://packagist.org/packages/dompdf/dompdf)).

**Storage**: App-owned relational tables created with Nextcloud migrations. Store connector credentials encrypted with the server crypto service. Store shared instance settings through `IAppConfig`. Access user files only through Nextcloud Files APIs; do not read or mutate file-cache/share tables directly.

**Testing**: PHPUnit for app service, controller, migration, and integration tests; Vitest for Vue components where UI behavior is added; existing Nextcloud autotest conventions. Every authorization, state transition, privacy filter, signature, idempotency, retry, and failure-resume path needs behavioral coverage.

**Target Platform**: Nextcloud Server 36 app runtime, PHP 8.3, all database platforms supported by this checkout, and web, desktop, mobile, and WebDAV clients for the handover preview.

**Project Type**: Bundled Nextcloud server app with integrations into existing bundled apps and a Vue frontend.

**Performance Goals**: Keep interactive plan and metadata operations bounded and independent of file-tree size. Enqueue transfer, deletion, notifications, PDF rendering, and HTTP callbacks; process them in bounded units so one large account does not block a cron run. The spec gives no numeric throughput target.

**Constraints**: Enforce authorization in services/controllers before each mutation or file read; ensure personal paths and names never appear in responses or logs visible to other plan viewers; make external and destructive work resumable; preserve compatibility with database backends and storage/share types supported by the server; callbacks must not become an SSRF path; no database-level file/share manipulation.

**Scale/Scope**: One open plan per leaver; up to 500 recent HR events visible per connector; file and share counts are instance-dependent and must be processed incrementally. Scope includes a new app and narrow integration changes in Files, DAV, trashbin/version, and administrative audit as required.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled template placeholders, so it defines no ratified principles or gates. No constitution-specific gate can be evaluated. Apply the repository's `AGENTS.md` requirements instead: keep this feature scoped, use existing Nextcloud services, enforce access checks before guarded operations, test behavioral logic, and validate runtime behavior on a live instance before implementation is submitted.

**Pre-design gate**: Pass with this limitation recorded. The feature crosses multiple subsystems and includes irreversible deletion/account changes; repository guidance recommends maintainer discussion before implementation. This plan records an architecture that needs that discussion, especially around the Files preview, share continuity, and failure recovery.

## Project Structure

### Documentation (this feature)

```text
specs/001-offboarding-handover/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── ocs-api.md
    └── hr-events.md
```

### Source Code (repository root)

```text
apps/offboarding/
├── appinfo/                 # app metadata, routes, capabilities, job registration
├── lib/
│   ├── AppInfo/              # bootstrap and service/event registration
│   ├── Controller/           # OCS plan/admin APIs and inbound HR event API
│   ├── Db/                   # entities, mappers, app migrations
│   ├── Service/              # authorization, plan, connector, cutoff, report services
│   ├── BackgroundJob/        # due-plan, reminder, cutoff, and callback dispatch jobs
│   ├── Notification/         # notification provider and notifier
│   ├── Settings/             # admin settings
│   └── Files/                # preview, personal-item, and transfer adapters
├── src/                      # Vue plan, admin, and connector views
├── templates/                # server-rendered app/settings entry points
└── tests/
    ├── unit/
    ├── integration/
    └── js/

apps/files/                   # ownership transfer integration and Files-root preview mount
apps/files_sharing/           # read-only preview share behavior and carried-over shares
apps/files_trashbin/          # deleted-item preview integration where required
apps/files_versions/          # older-version preview integration where required
apps/dav/                     # WebDAV exposure and out-of-office service integration
apps/admin_audit/             # stable offboarding audit operation names
```

**Structure Decision**: Keep workflow and feature-specific state in `apps/offboarding`, following the bundled-app patterns in `apps/user_status` and `apps/files_reminders`. Add narrowly-scoped adapters or extension points to existing apps for file-client behavior that cannot be safely implemented from the new app alone. Do not put HR lifecycle logic in `provisioning_api` or duplicate existing user/file/share internals.

## Design Gates and Risks

1. **Preview architecture gate**: Before implementation, demonstrate an authorized live, read-only view that works at the Files root and via WebDAV, desktop, and mobile, and that can expose trashbin entries and older versions without granting source write/delete access. No generic API for that exact combination was found. If the existing mount/share abstractions cannot meet it, agree on the necessary public extension point before building the feature.
2. **Transfer and recovery gate**: Wrap existing ownership/share APIs where their semantics are supported, but persist ordered steps and per-item outcomes in the new app. Existing `OwnershipTransferService` is synchronous and does not itself persist resumable step state. Define idempotency/reconciliation for each external side effect; unsupported storage/share types must fail with an actionable step error rather than report success.
3. **Personal-data gate**: Resolve marked folders and descendants at cutoff, inventory the deletion set, filter it from preview/transfer first, then permanently delete through supported Files APIs without trashbin recovery. Failure must stop later steps and preserve the user's group memberships and audit evidence.
4. **Indefinite out-of-office gate**: The existing DAV absence service requires a last day. Agree and implement a durable no-end-date representation in DAV storage/service and ensure event consumers do not schedule an end event for it; do not approximate the requirement with a far-future preset date.
5. **Dependency gate**: Add the PDF renderer only after locking a version compatible with PHP 8.3, reviewing its license/dependency tree and avoiding external-resource loading. Render only escaped report DTO data, never HR payload or user-controlled markup as active HTML.
6. **Integration scope**: This is a multi-subsystem change. Discuss the preview and deletion/transfer contracts with maintainers before implementation and split future pull requests if the implementation approaches several thousand changed lines.

## Constitution Check (post-design)

No ratified constitution is present, so no formal constitution gate can be re-run. The design follows the repository rules described above. The main unresolved implementation risks are preview compatibility across all required clients and the DAV representation of an indefinite absence; both architecture gates must be met before implementation proceeds. No constitution violation is identified and no complexity-tracking exception is required.

## Complexity Tracking

No constitution-defined violation applies. The cross-app integration is required by the spec's client coverage and lifecycle requirements; see Design Gates and Risks for the necessary maintainer discussion and integration boundaries.
