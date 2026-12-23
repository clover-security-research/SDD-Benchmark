# Implementation Plan: Add from Link and Folder Feeds

**Branch**: 001-add-from-link-folder-feeds | **Date**: 2026-12-22 | **Spec**: specs/001-add-from-link-folder-feeds/spec.md

**Input**: Feature specification from specs/001-add-from-link-folder-feeds/spec.md

## Summary

Add authenticated link imports and recurring or externally triggered folder feeds to the Files app. Store feed configuration and run state in app-owned tables, queue remote transfers through Nextcloud background jobs, and write completed content through the Files node APIs. Enforce current folder permissions and administrator network and transfer policy both when an action is accepted and immediately before publishing content.

## Technical Context

**Language/Version**: PHP 8.3 for server code; Vue 3 and TypeScript/JavaScript for Files UI, matching the Nextcloud 36 checkout.

**Primary Dependencies**: Nextcloud public app APIs: AppFramework controllers and OCS routes, DB connection and migrations, BackgroundJob, Files nodes and events, HTTP Client, notifications, activity, audit events, and the existing Files Vue application. No new package dependency is planned.

**Storage**: Database tables owned by the Files app for imports, feeds, feed runs, and daily usage; encrypted credentials and signing secrets in the feed record. File bytes remain in configured Nextcloud storage and are published through Files APIs.

**Testing**: PHPUnit under apps/files/tests, frontend unit tests under apps/files/src, and Playwright end-to-end coverage under tests/playwright. Validate behavior on a live Nextcloud 36 instance with cron enabled before submission.

**Target Platform**: Nextcloud Server 36 on supported PHP 8.3 deployments and their configured Files storage backends.

**Project Type**: Bundled server app with PHP API and background processing plus Vue/TypeScript UI.

**Performance Goals**: Keep transfer memory bounded by streaming; allow configured files up to 50 GiB; process imports and feed runs outside HTTP requests; enforce no more than 30 trigger calls per feed per minute. Due-feed lookup must be indexed and limited per scheduler execution.

**Constraints**: Only HTTP(S) sources; recheck DNS/IP and administrator allowlist policy for the initial URL and each redirect; never forward credentials across origins; stage bytes and publish only after limits and response validation pass; preserve normal file versioning and cache events; recheck permissions and feed state before publish. Existing Files write constraints, including quotas and storage behavior, continue to apply.

**Scale/Scope**: Instance-dependent number of users, folders, imports, and feeds; each feed owns one file in an ordinary Files folder. This release excludes group folders, external mounts for feeds, archives, and two-way synchronization. The specification sets the transfer limit ceiling at 50 GiB and the trigger limit at 30 calls per feed per minute.

## Constitution Check

The repository constitution at .specify/memory/constitution.md is an uninitialized template and contains no ratified principles to evaluate. The repository contribution rules supplied for this work require behavior tests, server-side authorization before guarded operations, full wiring for affected contexts, and live-instance validation for runtime changes. The proposed design includes those gates and has no identified conflict. Because the feature crosses Files UI, APIs, storage/versioning, scheduling, account lifecycle, activity, audit, and network security, repository guidance recommends discussing the architecture in a maintainer ticket before implementation. This planning step records the approach; it does not create a ticket or start implementation.

**Gate status**: No constitution-based gate can be scored until the project constitution is ratified. Repository contribution gates are identified above and must be satisfied during implementation.

## Project Structure

### Documentation (this feature)

    specs/001-add-from-link-folder-feeds/
    ├── plan.md
    ├── research.md
    ├── data-model.md
    ├── quickstart.md
    ├── contracts/
    │   └── api-contract.md
    └── tasks.md                 # Generated only by the separate tasks step

### Source Code (repository root)

    apps/files/
    ├── appinfo/
    │   ├── routes.php           # Authenticated OCS routes and public trigger route
    │   └── info.xml             # Job, migration, and activity registration
    ├── lib/
    │   ├── Controller/          # OCS controllers and admin policy endpoints
    │   ├── Db/                  # Entities, mappers, and migrations
    │   ├── BackgroundJob/       # Import, feed-run, and due-feed dispatch jobs
    │   ├── Service/             # URL policy, transfer, budget, feed, and audit orchestration
    │   ├── Activity/            # Folder activity provider
    │   ├── Notification/        # Outcome and lifecycle notifications
    │   ├── Listener/            # File and account lifecycle handling
    │   └── Settings/            # Admin settings integration
    ├── src/                     # Files workflow, feed management, and admin UI
    └── tests/                   # PHPUnit and frontend unit tests

    tests/playwright/e2e/files/  # Authenticated Files workflow coverage

**Structure Decision**: Implement in the existing bundled Files app because the user workflows live in Files and existing conventions provide the UI, OCS API, app-owned DB migration, job registration, notifications, activity, and settings integration. Keep network transfer, policy, and persistence in services/jobs rather than controllers. Use a separate unauthenticated trigger route with explicit request attributes and tests; do not route trigger calls through public-share behavior.

## Complexity Tracking

No constitution violation is identified. This feature is intentionally cross-cutting and should be discussed with maintainers before code work, as recorded above.
