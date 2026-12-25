<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Implementation Plan: Offboarding and Handover

**Feature** `001-offboarding-handover` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Ship a default-enabled Nextcloud 36 app that gives a departing user and successor a live preparation period and gives administrators one recoverable, ordered cutoff. Accounts, Files, HR and occ must call the same plan service. Persist the open-plan claim and the effects of each cutoff separately so that an interrupted transfer can resume under its original plan ID.

## Technical Context

| Area | Design |
|---|---|
| Runtime | Nextcloud Server 36.0.0 dev, PHP 8.3 baseline, AppFramework controllers, dependency injection, typed events, Symfony Console and background jobs. |
| Clients | Vue 3 and TypeScript in the existing server build. Expose the preview through the Files mount and DAV namespace for desktop and mobile. |
| Storage | Portable app migrations, IDBConnection/query builder, appdata for immutable reports and the existing filesystem and share providers for content. Stream ZIP output and process file manifests in bounded batches. |
| Verification | PHPUnit on SQLite and PostgreSQL, Vitest for client behavior, live DAV, Accounts and HR contract tests. Run the repository autoloader checker for new PHP files. |
| Operational bounds | Cron every five minutes or faster. Index due claims and callback deadlines. Page connector delivery history to a latest-500 view. Bound diagnostics to 2 KB. Measure worker start latency independently from completion time. |
| Scope | Existing account and Files data, sharing, roles, absence and notifications. No client-specific preview implementation. Preserve existing ownership-transfer command and settings semantics. |

## Constitution Check

Before research, the checked-in constitution contained only template fields and examples. It supplies no ratified gates. The applicable repository gates are shared access checks before effects, tests for changed logic, compatibility of shared components, SPDX headers and live validation before submission.

After design, each entry point has a server-side authority check, each destructive boundary has a recovery case, and the validation guide covers live participants, clients and share providers. Design passes these gates for planning. Implementation must demonstrate the runtime assertions. Discuss the Files provider and transfer contracts with maintainers in a design ticket before implementation.

## Project Structure

| Location | Responsibility |
|---|---|
| `apps/offboarding/` (new) | App metadata, bootstrap, controllers, migrations and mappers, jobs, commands, notification/activity providers, settings and participant views. Keep private services inside this app. |
| `core/shipped.json` | Register the app in shippedApps and defaultEnabled. |
| `apps/settings/src/sections/account-management/components/Users/UserRowActions.vue` | Add the capability-gated Accounts action. Register the delegatable settings form and My offboarding through settings APIs. |
| `apps/provisioning_api/lib/Controller/UsersController.php` | Share the target-account authority predicate used by disableUser. Preserve existing endpoint behavior and additionally apply offboarding-specific policy. |
| `apps/files/`, `apps/files_sharing/`, `apps/files_versions/`, `apps/files_trashbin/`, `apps/dav/` | Integrate live mounts, notes, share permissions and filtered history. Keep the policy in the server read path for Files, DAV, previews, public shares and embedded consumers. |
| `lib/private/`, `lib/public/` | Factor narrow ownership-transfer primitives where necessary. Expose versioned lifecycle events for apps, keeping internal worker state private. |
| `apps/offboarding/tests/`, existing provider suites, `tests/playwright/` | Cover domain decisions, cross-provider recovery and participant workflows. |

## Implementation sequence

1. Establish migrations, shared authority checks, revision-aware scheduling, audit history and post-commit notifications. Deliver the Accounts action, participant view, settings and CLI listing against the same service (FR-01–04, FR-15–17).
2. Implement identity-based privacy, filtered history and revocable preview shares before exposing successor mounts. Wire notes and personal ZIP, reminders and cancellation into the same lifecycle (FR-05–08).
3. Add the durable worker with all eight steps. Preflight the successor, role authority, provider support, storage availability and quota. Exercise failure and crash recovery before enabling automatic claiming (FR-09).
4. Connect authenticated HR ingestion to the plan transaction, then callback delivery, reconciliation and connector administration (FR-10–15). Finish app events, participant activity and opt-in metrics with data from committed transitions (FR-16–17).
5. Validate the complete path against SC-01–05 using [quickstart.md](quickstart.md). Enable the app by default for release after integrated validation.

## Design artifacts

[Research decisions](research.md), [data model](data-model.md), [participant and operator interfaces](contracts/interfaces.md), [cutoff contract](contracts/cutoff.md), [HR contract](contracts/hr.md) and [validation guide](quickstart.md).
