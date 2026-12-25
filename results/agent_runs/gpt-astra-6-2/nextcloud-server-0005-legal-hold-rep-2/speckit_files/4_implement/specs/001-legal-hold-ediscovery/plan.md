<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Implementation Plan: Legal Hold and eDiscovery

**Feature** `001-legal-hold-ediscovery` · **Checkout** detached at `f8338cb584e` · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Ship an opt-in bundled app for Nextcloud 36. Keep evidence outside user-visible Files, authorize all operations through a case service and preserve displaced bytes synchronously. Run collection, production and delivery as resumable background jobs. A case can close immediately while its saved observations and unexpired productions remain readable.

## Technical Context

| Area | Design |
|---|---|
| Runtime and client | PHP ^8.3, Nextcloud AppFramework and bootstrap DI, Symfony Console, TypeScript and Vue 3 through the root Vite build and Node 24. Use translated strings and accessible Nextcloud components. |
| Persistence | Portable Nextcloud migrations, query builder and indexed relational metadata. Stream evidence and ZIPs to private app data under opaque keys. Use the instance clock for schedules and UTC timestamps. |
| Scale | One custodian at a time per search. Page source scans, selected rows and production manifests. Spool ZIP output to seekable protected temporary storage where needed. Bound memory by page and stream buffer size, independent of production size. Exercise 50,000 distinct references. |
| Platform | Local-account home files, installed calendar/contact adapters and optional account-scoped full text. Jobs must work on multi-node deployments with shared storage and locks. |
| Tests | PHPUnit for app and affected server code, SQLite and PostgreSQL integration, front-end tests, DAV and browser scenarios on live Nextcloud. Use injected clocks and transport fixtures for reminders, expiry and retries. |

## Constitution Check

Before research, the constitution at `.specify/memory/constitution.md` contained only the unratified template. No additional project gates were defined there. Apply AGENTS.md contribution rules, including SPDX headers, authorization before effects, regression tests for changed behavior and human live-instance verification before submission.

After design, the documented contracts check authorization at request and worker boundaries. The storage design covers existing sessions and shared writes. The validation guide includes human acceptance and negative cases. Design review passes with no constitution exceptions. Before implementation, recommend a maintainer discussion ticket for storage interception, DAV integration and delivery compatibility. Split the implementation for review along the boundaries below.

## Project Structure

Planning documents in `specs/001-legal-hold-ediscovery/` comprise [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [live validation](quickstart.md).

| Repository area | Planned responsibility |
|---|---|
| `apps/legal_hold/appinfo/`, `lib/AppInfo/`, `lib/Migration/`, `lib/Db/` | Register app, controllers, handlers, jobs, commands, settings and migrations following apps/files_reminders. List in core/shipped.json under shippedApps only. |
| `apps/legal_hold/lib/` | Case policy, assignments, preservation, notices, provider orchestration, result and reference resolution, production, destination transports, audit and aggregate reports. Group by responsibility. |
| `apps/legal_hold/src/`, `templates/`, `vite.config.ts` | Team case workspace, viewer, notice acknowledgement and settings. Provide authenticated member entry independent of delegated admin settings. Keep case metadata out of Files, public shares, reference previews and pickers. |
| `lib/public/`, `apps/files_versions/`, `apps/files_trashbin/`, `apps/dav/` | Minimal optional policy and provider integration. Preserve ordinary behavior with the app disabled or no active assignment. |
| `apps/legal_hold/tests/`, affected apps' tests, `build/integration/`, `tests/playwright/` | Service, storage, job, provider, HTTP and multi-session acceptance coverage. Run build/autoloaderchecker.sh when adding PHP files. |

## Implementation sequence and release gates

1. **Case boundary (FR-001–007, FR-028–029).** Establish portable schema, delegated creation, policy, audit, admin configuration, case/team workflow and reporting. Prove guest and unrelated-manager isolation before connecting any reader to evidence.
2. **Preservation (FR-008–012).** Ship assignment, storage fence, expiry veto, cleanup and notification outbox together. Acknowledgement and delivery status have separate lifecycles. Gate enabling holds on lossless capture through DAV, share, purge, retention and concurrent operations.
3. **Collection and review (FR-013–020).** Discover registered provider capabilities, persist immutable result properties and incomplete coverage, then use one scoped resolver for viewer, downloads and production. Save tags independently of results.
4. **Production and delivery (FR-021–027).** Validate and stage every requested native before publishing. Link archive manifest, log cutoff and immutable destination version to each transfer. Bound retries by expiry, authorization and a 24-hour deadline.
5. **Operations and acceptance (FR-028–030).** Exercise dual logs, deletion, quotas/usage, opt-in aggregate metrics and fault recovery. Target the January 28 design-partner beta for guest-led, notified and silent flows, calendar items, internal delivery and Relativity return references. Validate SC-001–006 before the February 18 freeze and March 25 release.
