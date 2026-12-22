<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Implementation plan for Offboarding and Handover

**Spec Kit feature** — `001-offboarding-handover` | **Checkout** — detached HEAD at `f8338cb584e` | **Date** — 2026-12-09 | **Specification** — [spec.md](spec.md)

## Summary

Build a bundled Nextcloud app that schedules departures from Accounts, provides a live read-only Files handover, and runs an ordered, recoverable cutoff. The same workflow accepts signed HR events. Keep account, storage, sharing and messaging effects on their native server paths.

## Technical context

| Area | Design |
| --- | --- |
| Language and framework | PHP ^8.3 with Nextcloud AppFramework, OCP and Symfony Console through OCC. Vue 3.5 and existing Nextcloud Vue components, TypeScript and the checkout's Node 24 toolchain. |
| Dependencies | Existing account management, Files, WebDAV, share providers, trash/version backends, notification, mail, background jobs, activity and audit. No new packages planned. |
| Storage | Nextcloud relational DB via portable migrations, native Files storage for content, private app data for reports, encrypted connector secrets. |
| Target and scope | Nextcloud 36 server with web UI and standard Files/DAV clients. Support configured storage backends where native transfer and provenance are available. Test SQLite and PostgreSQL and exercise MySQL/MariaDB portability where available. |
| Performance | Start at least 95% of due plans within five minutes on a healthy instance with one-minute cron in acceptance. Index due work and paginate inventories and admin logs. Stream archive and document downloads. |
| Constraints | Immediate privacy enforcement across cached and direct access, single open plan, serial mutations, durable retries, bounded callback/log data and no network access outside approved destination scope. |
| Tests | PHPUnit behavior and DB integration, Files/DAV and share integration, Playwright for Accounts and Files, CLI and signed HTTP fixtures, live instance validation. |

## Constitution check

The constitution file is an unratified template. The pre-design gate uses the repository's contribution requirements. The design stays within bundled app conventions, reuses native authority and storage, applies access checks before effects, requires behavioral tests and live validation, and introduces no dependency. Contributor review, SPDX headers, AI disclosure and human DCO sign-off apply at submission.

Post-design review passes these planning gates. Each externally reachable path has a contract and validation coverage. Preview, history, credential and callback controls must be verified in implementation, including secondary entry points. The cross-subsystem design merits a maintainer discussion ticket before implementation. A contribution can be reviewed in focused slices covering plan and Accounts, Files privacy and continuity, cutoff and reporting, and HR integration.

## Project structure

```text
specs/001-offboarding-handover/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── user-and-operator.md
    └── hr.md

apps/offboarding/                   proposed bundled app
├── appinfo/
├── lib/                            AppInfo, Controller, Db, Migration, Service,
│                                   BackgroundJob, Command, Settings, Notification
├── src/
└── tests/
apps/settings/src/sections/account-management/
apps/files/
apps/files_sharing/
apps/files_trashbin/
apps/files_versions/
apps/dav/
lib/private/Authentication/
lib/public/                         public lifecycle event types
core/shipped.json
tests/playwright/
```

## Design sequence

1. **Schedule and prepare (FR-001–005, FR-007, FR-017–018).** Register the bundled app, delegated setting and server policy. Add Accounts actions, successor lookup, typed plan views, settings and reminders. Use the unique open claim and revision transaction for save, cancellation and worker claim. Emit notification, activity and lifecycle intents only after commit. Use a shared service for manual and HR mutation and an indexed due-job fallback.
2. **Project and protect (FR-006–008).** Mount a successor-only live projection via native mount registration with storage and cache filtering. Gate listings, direct IDs, reads, versions, trash, download, derived shares and reuse through public/share/embedded paths. Use stable identities and lineage across rename and deletion. Gate access on current revision and membership before reading. Snapshot eligible personal ZIP traversal under leaver authority and invalidate streaming access at cutoff. Preserve work from older histories when verified. Surface unsupported provenance or transfer capabilities during preflight.
3. **Execute and reconcile (FR-009–010).** Claim cutoff, revalidate successor and storage/policy eligibility, bind one collision-safe destination, and fence stale workers. Run the eight steps in specification order. Disable and revoke with wipe-only protocol state, purge personal work/history permanently, move and reconcile remaining content, retarget eligible outgoing and derived grants in place, continue permitted same-group incoming shares or notify the original sharer, copy allowed memberships and group-admin assignments, set indefinite absence and deliver the private report. Preserve instance admin exclusion and original memberships. Checkpoint per effect using stable keys and reconcile observed effects after ambiguous failure before retrying. Report completion after durable report and notification delivery intents exist. Maintain per-channel delivery outcomes including ambiguous mail.
4. **Integrate HR and operations (FR-011–018).** Add connector settings, signed receipt and status routes, scoped callback policy and retry outbox. Revalidate scope before delivery, including pending work after pause, approval removal and deletion. Implement the administrative OCC surfaces and shared authorization. Persist durable audits and publish approved lifecycle events after state commits. Use native notification, activity and audit integrations.
5. **Measure outcomes (FR-019, SC-001–005).** Prefer the shipped opt-in survey mechanism for aggregated monthly metrics and verify integration in a packaged instance. Compute counts, fractions and medians from plan timestamps and step outcomes without exporting identities or content. Validate timing and usability with the beta cohort and use the quickstart for technical acceptance.

## Design artifacts

[Research decisions](research.md) · [Data model](data-model.md) · [User and operator contract](contracts/user-and-operator.md) · [HR contract](contracts/hr.md) · [Quickstart](quickstart.md)
