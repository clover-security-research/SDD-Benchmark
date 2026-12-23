# Implementation Plan: Offboarding and Handover

**Branch**: `001-offboarding-handover` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-offboarding-handover/spec.md`

## Summary

Add a bundled Nextcloud app that schedules and authorizes offboarding plans, exposes a read-only handover view, captures private-folder choices and notes, and coordinates cutoff as resumable background work. Use app-owned persistence and OCS APIs, existing Nextcloud user, file, share, group, notification, and DAV capabilities, and a signed HR webhook API. Keep each cutoff operation auditable and independently retryable. Before implementation, open a design ticket for the cross-subsystem integrations and the unsigned setup-event security conflict recorded in [research.md](research.md).

## Technical Context

**Language/Version**: PHP 8.3 for server code; TypeScript/Vue 3 for the app interface, following the repository toolchain.

**Primary Dependencies**: Nextcloud 36 app framework and public OCP interfaces; existing bundled Files, Files Sharing, Files Trashbin, Files Versions, DAV, Settings, Notifications, and Provisioning API capabilities. No new external dependency is selected.

**Storage**: Nextcloud database through `IDBConnection`, app schema migrations, and app-local entity/mappers. Files remain in Nextcloud storage; connector secrets are encrypted with `OCP\Security\ICrypto`.

**Testing**: PHP unit and integration tests through the Nextcloud PHPUnit harness; Vitest for Vue/TypeScript; live-instance checks for permissions, preview behavior, cutoff, and cross-app effects.

**Target Platform**: Nextcloud Server 36, PHP 8.3, configured with a supported database and background-job mode.

**Project Type**: Bundled server app with OCS and signed webhook interfaces, background jobs, and a Vue user/admin interface.

**Performance Goals**: No numeric throughput target is specified. Plan creation and listing should use bounded database queries; cutoff and callback work must be queued and processed in bounded, resumable units so large accounts do not hold a web request open.

**Constraints**: Enforce authorization in services before reading or mutating plan data. Do not write directly to other apps' tables. Avoid depending on private cross-app services without an agreed integration contract. Personal folder names and contents stay visible only to the leaver. Step retries must not duplicate completed effects. Use the instance timezone for cutoff calculation. Do not add a third-party package without verifying its registry and maintenance status.

**Scale/Scope**: One open plan per leaver; multiple plans and connector deliveries per instance; potentially large file trees and share sets. Persist cursor/checkpoint data for operations whose work can exceed one background-job run.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The checked-in `.specify/memory/constitution.md` contains only the unfilled Spec Kit template, so it defines no operative project principles or gates. Repository `AGENTS.md` requirements still apply: use Nextcloud APIs and patterns, test changed logic and runtime behavior, perform authorization checks before operations, add license headers, and discuss sufficiently complex cross-subsystem changes in a ticket before implementation.

**Pre-research gate**: PASS. No constitution rule is available to violate. The feature is broad enough to warrant a maintainer design ticket before implementation; this plan records that as a prerequisite.

**Post-design gate**: PASS WITH PREREQUISITE. The selected app boundary, explicit authorization, persistent step journal, and narrow integration contracts fit the repository patterns. Implementation must resolve the unsigned setup-event conflict with maintainers and agree the public integration points for file transfer and open-ended DAV absence before code is started. The design intentionally treats unsigned setup events as preview-only; see [research.md](research.md#security-decision-unsigned-setup-events).

## Project Structure

### Documentation (this feature)

```text
specs/001-offboarding-handover/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── ocs-api.md
│   └── hr-webhook.md
└── tasks.md                 # Phase 2; not created by this command
```

### Source Code (repository root)

```text
apps/offboarding/
├── appinfo/                 # app metadata, OCS/routes, job registration
├── lib/
│   ├── AppInfo/             # bootstrap and listener registration
│   ├── Controller/          # OCS, webhook, and page controllers
│   ├── Db/                  # entities, mappers, query builders
│   ├── Migration/           # app-owned schema migrations
│   ├── BackgroundJob/       # cutoff, reminders, and callback retries
│   ├── Service/             # authorization, plan, cutoff, HR, report services
│   ├── Notification/        # in-app notification provider
│   └── Settings/            # delegated admin settings
├── src/                     # Vue/TypeScript plan and settings interfaces
├── templates/               # page shells and initial state
└── tests/                   # unit, integration, and controller tests

apps/files/                  # agree/expose ownership-transfer integration contract
apps/files_sharing/          # share-transfer behavior where existing API is insufficient
apps/files_trashbin/         # permanent removal path for marked folders
apps/files_versions/         # ensure personal data versions are removed
apps/dav/                    # open-ended out-of-office service integration
lib/public/                  # only if maintainers approve new cross-app OCP interfaces
```

**Structure Decision**: Keep feature-owned state, HTTP interfaces, authorization, jobs, and UI in the new `apps/offboarding` bundled app. Use existing public OCP APIs where available. Changes to `apps/files`, `apps/dav`, or `lib/public` are integration work for the design ticket, not permission to access their private database tables or controllers directly. Core Files contexts must be validated for the handover preview requirement before selecting the final mount/preview extension point.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|--------------------------------------|
| Cross-subsystem orchestration | Cutoff coordinates accounts, files, shares, groups, DAV, notifications, and HR status. | A single existing app does not own these workflows or the durable, retryable offboarding state. The design ticket must agree API boundaries before implementation. |
