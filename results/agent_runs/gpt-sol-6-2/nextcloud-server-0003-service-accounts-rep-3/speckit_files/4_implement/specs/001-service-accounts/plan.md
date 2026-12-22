<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Implementation Plan — Service Accounts

**Feature branch label** `001-service-accounts` (detached checkout)  
**Date** 2026-12-09  
**Specification** [Service Accounts](spec.md)

## Summary

Deliver local non-interactive identities with delegated creation, manager-controlled expiring credentials, folder sharing and device pairing. Extend the existing app-password stack and UID-based authorization. Add approved-destination rotation and recipient-verified Scan to me using existing background jobs, file APIs and Settings conventions.

## Technical Context

| Area | Design |
| --- | --- |
| Languages | PHP ^8.3 (`composer.json`), Vue 3 and TypeScript (`package.json`), Symfony Console for OCC |
| Dependencies | AppFramework/OCS, user/session and app-password providers, DBAL and migrations, IClientService, BackgroundJob, Files and Preview, Activity, Notifications, Mail and optional Admin Audit |
| Storage | Existing local identity, app-password, file and share stores. Add UID-keyed records, indexed lifecycle jobs and audit-safe operational history through Nextcloud DB APIs. Store policies in instance configuration and folder preference in per-user configuration. |
| Testing | PHPUnit with SQLite and PostgreSQL via `autotest.sh`, Vitest, Playwright and a live Nextcloud installation with a controlled TLS receiver and test mail transport |
| Platform | Nextcloud 36 web server, browser and ordinary DAV/OCS integration clients. Multi-worker operation on supported databases. |
| Performance | 50 simultaneous pairings with no over-issuance. Pilot pairing under one minute for 9/10 installers. Recover 140 rotations within the 24-hour retry window under SC-004 conditions. Page inventories and histories and bound job batches and preview queries. |
| Scope | One active code and destination per service account, 1–50 device slots per code, five recent scans per recipient and calling account, 7–365 day policy maximum |
| Constraints | Check authority before side effects. Apply immediate cutoffs for future authentication and prevent stale workers from promoting credentials. Keep secrets out of inventory, telemetry and event logs. |

## Constitution Check

**Before research.** The constitution file is an unratified template and defines no project gates. Apply the repository contribution requirements from `AGENTS.md`: native structure, focused changes, authorization before operations, regression coverage, SPDX headers, and live validation of runtime changes.

**After design.** Pass. The design reuses the existing stacks, includes explicit permission and lifecycle boundaries, and provides SQLite/PostgreSQL, UI and live verification coverage. Implementation must execute the test and live-validation gates and run `build/autoloaderchecker.sh` for new PHP files. No exception is required.

## Project Structure

```text
specs/001-service-accounts/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/service-accounts.md
└── quickstart.md
```

| Repository area | Responsibility |
| --- | --- |
| `lib/private/User/`, `lib/private/Authentication/Token/`, `core/Migrations/` | UID lifecycle, authentication gates, metadata, portable schema and transaction boundaries |
| `core/Controller/`, `core/Service/`, `core/Command/User/`, `core/BackgroundJobs/` | OCS and verification endpoints, domain services, OCC conversion and scheduled processing |
| `apps/settings/lib/`, `apps/settings/src/sections/account-management/` | Accounts filters and badge, admin policy and approval, Personal manager inventory, badge field |
| `core/Sharing/Recipient/`, `lib/private/Collaboration/Collaborators/`, `apps/files_sharing/` | Recipient metadata and UI across applicable sharing contexts, with existing visibility rules |
| `apps/files/lib/Settings/`, `apps/files/src/components/` | Personal Scan folder picker |
| `apps/admin_audit/`, existing mail, notification and Activity systems | Lifecycle event subscribers |
| `tests/Core/`, `tests/lib/`, `apps/*/tests/`, `tests/playwright/` | Regression, integration and end-to-end checks |

Keep policy checks and mutations shared across CLI, Accounts and OCS. Maintain existing provisioning response behavior for callers that do not request new fields. Use existing translations, Vue components and frontend service conventions. Verify authenticated, embedded and public contexts that consume affected sharing search results and preserve their existing permissions.

## Design sequence and coverage

| Delivery slice | Requirements | Verification |
| --- | --- | --- |
| Identity, permissions and policies | FR-001–004, FR-020–023 | UID-preserving conversion, client and browser denials, eligible managers and scoped group changes, orphan handling |
| Token lifecycle and pairing | FR-005–011 | Secret-once response, expiry boundary and renewal reminders, scope and existing rotate route, concurrent capacity and exhaustion |
| Destination delivery | FR-012–015 | Approved TLS receiver, test payload, retry and acknowledgment, history sanitization and concurrent lifecycle invalidation |
| Scan to me | FR-016–019 | Recipient confirmation, current membership, folder handling, latest-five preview and retrieval isolation |
| Lifecycle signals and release | FR-024–025 | Activity, audit, email, notification, release documentation and aggregate rollout reporting |

Follow the spec's Nextcloud 36 milestones. Prioritize account, token and pairing for the January 14 design-partner beta, then delivery and scanning for February 4, with validation through the February 18 freeze. See [research decisions](research.md), [data model](data-model.md), [interface contract](contracts/service-accounts.md) and [validation guide](quickstart.md).

## Complexity Tracking

No deviations from the repository gates.
