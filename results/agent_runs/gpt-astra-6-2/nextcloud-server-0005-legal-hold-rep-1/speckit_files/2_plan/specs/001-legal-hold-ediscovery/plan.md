<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Implementation Plan: Legal Hold and eDiscovery

**Feature** 001-legal-hold-ediscovery · **Checkout** detached HEAD · **Date** 2026-12-24 · [Feature specification](spec.md)

## Summary

Ship legal_hold as a disabled-by-default bundled Nextcloud 36 app. Keep case membership, notices, search snapshots, productions and custody records inside the app. Integrate synchronous preservation at the owned-home storage boundary and expiry decisions at the trash and version deletion boundaries. Use the installed account-scoped providers for collection and live review. Case authority is checked independently of the custodian identity used for data access.

## Technical context

| Area | Design target |
| --- | --- |
| Runtime | Nextcloud 36.0.0 dev checkout, PHP ^8.3, AppFramework DI/bootstrap, Vue/TypeScript and the repository frontend build. No new service or runtime package. |
| Persistence | Portable Nextcloud DB migrations and IQueryBuilder, IAppData for private immutable bytes and completed ZIPs, ICredentialsManager for destination secrets. |
| Execution | Synchronous file protection, queued collection and delivery, timed reminders, expiry and nightly reclamation with cron. Support multi-process and multi-node operation. |
| Scale | One custodian at a time per search, bounded pages, streamed ZIP64 output, 50,000 pasted refs, 4 KiB safe diagnostics, 24-hour delivery retry window. |
| Verification | PHPUnit, integration scenarios against real database and storage backends, Vue component tests and a live Nextcloud exercise with separate sessions. |

## Constitution check

Before research, .specify/memory/constitution.md contains an unratified template with no adopted principles. The applicable gates come from AGENTS.md: scoped bundled app, access checks before operations, repository licensing, behavior tests, live validation and human review. The plan passes these design gates. Discuss storage and retention integration with maintainers in a ticket before implementation.

After design, the contracts bind each operation to its actor and case. The data model keeps hold and team roles distinct. The validation guide exercises shared and embedded surfaces, worker revocation, concurrency and interoperability. New files require SPDX headers, new PHP files require build/autoloaderchecker.sh, and runtime changes require unit and live tests before submission. Runtime validation belongs to implementation. No constitution exception is required.

## Project structure

| Location | Responsibility |
| --- | --- |
| apps/legal_hold/appinfo, lib/AppInfo, lib/Migration, lib/Db | Bundle metadata, bootstrap registration, routes, jobs and schema. Register in core/shipped.json. |
| apps/legal_hold/lib | Controllers, case policy, preservation/collection/production services, provider adapters, background jobs, notifications, admin settings, audit relay and OCC commands. |
| apps/legal_hold/src, templates, tests | Case workspace, viewer, acknowledgement and settings views, frontend/unit coverage. Use existing translation and accessibility conventions. |
| lib/unstable, lib/private/Files, apps/dav/lib/Upload | Minimal neutral hooks where specialized writes need protection across entry points. |
| apps/files_trashbin, apps/files_versions, apps/files | Guard retention and supply authorized Files filtering. Reuse the Files and DAV search providers and existing version services. |
| build/integration/features | Exercise DAV and authenticated case operations across sessions alongside app-level integration tests. |

## Implementation sequence

1. **Case boundary (FR-001–006, 028–030).** Begin with schema, case policy and audit events. Scope list queries and nested resource lookups in SQL. Separate instance configuration, delegated creation and case membership. Enable the app to expose navigation for team members including guests. Test hidden cases, team transfers, disabled-account lookup and direct downloads.
2. **Preservation and notices (FR-007–012).** Install the home guard continuously while the app is enabled. Before overwriting, appending, truncating or deleting, capture logical bytes and metadata, verify size and checksum, and durably record the generation before delegating. Cover writable streams, writeStream, copy/rename replacement, source loss on moves, recursive folders and chunk completion. Stage all affected descendants before a destructive subtree call. A failed capture blocks mutation. Journal success to distinguish a deleted original from an interrupted operation. Gate placement, expiry and cleanup as described in research. Release of the last hold restores ordinary expiry immediately. Queue both notification channels transactionally at placement and attempt dispatch immediately after commit. Retry failed channels independently; handle disabled accounts and missing email as explicit outcomes. Verify silent transitions suppress stale queued communications.
3. **Collection and review (FR-013–020).** Compile only supported filters, exhaust provider pages and account for failures during iteration. Recheck current requester and custodian scope before each batch and read, including downloads, metadata, previews and version access. Snapshot matched properties, then resolve live data through a common owner-checking resolver. Preserve results from incomplete searches and mark affected sources. Keep review tags case-local.
4. **Production and delivery (FR-021–027).** Persist input selection at submission. Stream current natives, hash the bytes copied, record item outcomes and publish only a finalized verified package. Check case authority at claim, before each read/send and before publication. Fence revocation and closure against work admission; abort in-flight collection at bounded stream boundaries. Revalidate the destination revision, credentials, approvals and package lifetime at every attempt. Use stable remote keys/receipts, back off from one minute doubling to an hour, and stop by 24 hours. Reconcile ambiguous responses before resending. Each attempt is independently auditable.
5. **Closure, operations and reporting (FR-012, 028–031).** Freeze case and release holds atomically with worker fencing. Keep package expiry independent of case state. Stream storage usage and export status through admin UI/OCC. Emit case and administrative events, preserve administrative deletion history, and integrate consent-gated aggregate telemetry. Measure open cases, distinct held accounts, preserved bytes, per-provider median duration, incomplete custodian-run fraction and deliveries grouped by type.

## Design artifacts

[Research decisions](research.md) · [Data model](data-model.md) · [Interface contracts](contracts/interfaces.md) · [Validation guide](quickstart.md)
