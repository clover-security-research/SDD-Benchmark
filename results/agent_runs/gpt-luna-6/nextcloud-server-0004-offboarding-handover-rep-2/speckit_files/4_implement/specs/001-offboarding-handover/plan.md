# Implementation Plan: Offboarding and Handover

**Branch**: `001-offboarding-handover` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-offboarding-handover/spec.md`

## Summary

Add a bundled `offboarding` app to manage scheduled handovers and HR connectors, with persistent plan state, authorization, audit history, notifications, and administration UI. Implement cutoff as an ordered, persisted workflow with one checkpoint per step so failures stop safely and retries resume without repeating completed steps. Integrate Files and DAV through supported service or mount seams; do not mutate their storage tables directly. The existing Files ownership transfer service is a useful reference but is not sufficient as-is because it is monolithic, does not provide the required checkpoint semantics, and does not implement the feature’s personal-folder and incoming-share rules.

This feature crosses account security, Files, sharing, trash, versions, group administration, DAV, notifications, and external HR callbacks. The repository contribution guidance recommends maintainer discussion before implementation for changes of this scope. Open a design ticket to agree on the Files/DAV integration contracts and delivery sequencing before implementation begins.

## Technical Context

**Language/Version**: PHP 8.3; Vue 3 and TypeScript for the app UI (root `composer.json` sets PHP `^8.3`).

**Primary Dependencies**: Nextcloud AppFramework, OCP user/group/files/sharing/background-job/notification/audit APIs; existing Files, Files Trashbin, Files Versions, DAV, Settings, and Provisioning API capabilities. Use an app-scoped PDF renderer dependency behind a report-renderer service; [research.md](research.md) records the Dompdf candidate and required dependency review.

**Storage**: Nextcloud database through `OCP\AppFramework\Db\Entity`/`Mapper` and schema migrations. Persist plans, active-leaver uniqueness, personal-folder markers and notes, cutoff steps, connectors, HR deliveries, callback attempts, and report summaries. Store connector secrets encrypted through `OCP\Security\ICrypto`.

**Testing**: PHPUnit for services, entities/mappers, controllers, and cutoff/HR integration behavior; Vitest for Vue components; API contract validation through app OpenAPI; acceptance validation on a live Nextcloud instance.

**Target Platform**: Nextcloud Server 36 bundled app runtime, using the repository's supported database backends and background-job runner.

**Project Type**: Bundled Nextcloud app with scoped integration work in existing server apps where a supported Files or DAV seam is missing.

**Performance Goals**: Plan and connector administration should remain responsive for normal interactive use. Cutoff work must be bounded to one durable step at a time, and HR event processing must acknowledge duplicate identifiers without reapplying work. The specification provides no numeric throughput or latency target.

**Constraints**: Enforce authorization in services/controllers before every protected mutation; serialize edit/cancel/cutoff transitions; enforce one open plan per leaver; keep personal-folder names and contents private; avoid direct writes to Files, trash, versions, shares, group, or DAV tables; persist step and callback retry state; protect secrets and callback requests; do not delete the leaver account.

**Scale/Scope**: One Nextcloud instance, many plans and connectors, up to 500 recent HR events shown per connector. No external service or new infrastructure is required beyond the configured Nextcloud database, background jobs, and mail/notification services.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the Spec Kit placeholder text; it has no ratified principles or gates to evaluate. No constitution-specific violations can be identified from that file. The repository contribution rules still apply: logic changes require behavior-focused tests, runtime behavior requires live-instance validation, and cross-subsystem architecture should be discussed with maintainers before implementation. The plan reflects these constraints through staged integration, unit/contract/acceptance coverage, and the pre-implementation design ticket recommendation.

**Gate**: Pass with no ratified constitution gates available; implementation must follow the repository contribution requirements above.

## Project Structure

### Documentation (this feature)

```text
specs/001-offboarding-handover/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── hr-api.md
```

### Source Code (repository root)

```text
apps/offboarding/
├── appinfo/                 # app metadata, routes, permissions, job registration
├── lib/
│   ├── AppInfo/             # bootstrap and event registration
│   ├── BackgroundJob/       # cutoff, reminder, and callback retry jobs
│   ├── Controller/          # authenticated OCS and signed HR API controllers
│   ├── Db/                  # entities and mappers
│   ├── Migration/           # schema migrations
│   ├── Service/             # authorization, plans, preview, cutoff, HR, reports
│   ├── Settings/            # delegated admin settings registration
│   └── Notification/        # app notifier for plan and report notices
├── src/                     # Vue 3 / TypeScript plan and administration UI
├── tests/                   # PHPUnit services/controllers and frontend specs
└── openapi.json             # app API contract

apps/files/                  # supported preview mount and resumable transfer seam
apps/files_trashbin/         # permanent-deletion integration if needed
apps/files_versions/         # permanent version cleanup / preview integration
apps/dav/                    # supported out-of-office integration seam
```

**Structure Decision**: Keep plan orchestration, state, HR integration, user-facing routes, and admin UI in a cohesive `apps/offboarding` app following the bundled app conventions in `apps/webhook_listeners` and `apps/workflowengine`. Add narrow, tested integration APIs or adapters to Files/DAV only where existing public or app-level APIs cannot meet the preview, per-step transfer, permanent personal-data removal, or out-of-office requirements. Maintain OpenAPI and response definitions alongside the app routes. Do not introduce direct cross-app database access.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|--------------------------------------|
| Multiple subsystem integration points | The required behavior spans account security, Files and its trash/version apps, sharing, groups, DAV, notifications, and HR callbacks. | Putting all behavior in one existing app would couple unrelated ownership domains and encourage unsupported direct table access. A dedicated orchestration app plus narrow integration seams keeps state and authorization coherent while preserving subsystem ownership. |

## Constitution Check (Post-Design)

The placeholder constitution still supplies no additional gates. The design keeps security checks in server-side services, persists cutoff progress and retry state, uses behavior-focused tests at service and contract boundaries, and leaves live-instance acceptance validation in the implementation/release workflow. The main unresolved project-level decision is maintainers' approval of the Files and DAV integration seams; record that decision in the recommended design ticket before implementation.
