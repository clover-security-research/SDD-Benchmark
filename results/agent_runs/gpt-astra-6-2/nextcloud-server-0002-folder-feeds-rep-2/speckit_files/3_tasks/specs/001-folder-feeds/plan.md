<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Implementation Plan: Add from Link and Folder Feeds

**Feature** `001-folder-feeds` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Extend the bundled Files app with asynchronous one-off imports and single-file feeds. Folder members manage the source and schedule through Files or authenticated OCS. Each run resolves the accountable user's current permissions, downloads into private staging under a shared transfer budget, then publishes through the Files storage layer. A refresh preserves the file ID used by bookmarks, shares and Versions.

## Technical context

| Area | Implementation choice |
| --- | --- |
| Platform | Nextcloud 36.0.0 dev, PHP 8.3+, TypeScript, Vue 3, Node 24 and Vite. Use existing Composer and npm dependencies. |
| Persistence | Nextcloud DBAL migrations, indexed feed/run rows, 64-bit byte counters, typed app config and private temporary files. Exercise SQLite and PostgreSQL and keep queries portable across supported databases. |
| Runtime | Background jobs driven by cron, Files node and mount APIs, instance HTTP client, locking, Versions, Activity, notifications, audit and optional OpenMetrics. |
| Resource bounds | Stream up to the configured 50 GB maximum with bounded memory. Acquire budget before reading. Serialize publication per feed and process independent feeds concurrently. Cron cadence determines scheduled start latency. |
| Delivery | Nextcloud 36, four design partners, beta 14 January 2027, freeze 18 February 2027. Discuss storage and HTTP interfaces with maintainers before implementation. |
| Validation | PHPUnit, Vitest, Playwright, integration tests and a contributor-run live instance. Cover policy and concurrent failure paths as well as successful uploads. |

## Constitution check

**Before research:** `.specify/memory/constitution.md` contains only template placeholders. No ratified project principles can be evaluated there. Apply AGENTS.md gates for bounded scope, access checks before operations, coverage of changed logic, public and embedded contexts, SPDX, localized UI, live validation and human review.

**After design:** Planning passes those gates. The contract defines server authorization for each entry point and the quickstart identifies live acceptance evidence. Runtime, migration, concurrency and storage-backend checks remain release gates for implementation. Run the autoloader checker for added PHP files, regenerate affected API descriptions and include AI disclosure and human DCO sign-off on submission.

## Project structure

| Repository location | Responsibility |
| --- | --- |
| `apps/files/lib/{Controller,Service,Db,Migration,BackgroundJob,Listener}` | Thin OCS and public controllers, shared authority and transfer services, durable records, dispatch and lifecycle reconciliation. Register routes and jobs following Files controller attributes and appinfo conventions. |
| `apps/files/lib/{Activity,Notification,Settings}`, `ConfigLexicon.php`, `apps/files/appinfo/` | Actor-aware events, targeted notifications, Files admin section, typed config and consent-gated metric families. |
| `apps/files/src/{newMenu,sidebar,components,services,views}`, `init.ts`, `reference-files.ts` | Dialog, scoped progress and sidebar, admin form and shared API client. Bind the same handlers wherever authenticated folder operations are offered. |
| `lib/private/Http/Client/`, `lib/private/Files/`, `apps/dav/lib/Connector/Sabre/`, `apps/files_versions/` | Scope transport policy to feed requests and share staged publication semantics with the existing storage stack. |
| `apps/files/tests/`, colocated Vue/TS tests, `build/integration/`, `tests/playwright/` | Service/controller tests, UI behavior, HTTP/storage and multi-user live acceptance. |

## Design and delivery sequence

1. **Authority and settings (FR-001, 006, 013–014).** Build one eligibility service for UI capabilities, management, preview and workers. Require a signed-in user with effective CREATE on the addressed folder for management, including status reads. Resolve the creator again before any network request or publication. Update of a bound file also requires native update/rename rights. Hide recurring controls on ineligible backing mounts. Admin-only settings validate the entire change before applying it.
2. **One-off path (FR-002–003, 007, 012, 015).** Preview with bounded metadata requests and no response-body download. Prefer a safe Content-Disposition filename, then the final path segment; ask for a name if neither works. Queue with a run ID. Render progress from that record without creating a visible file. Recheck current policy and limits in the worker. On success link the notification to the actual numbered file. Remove staging and disposable secrets on every terminal path.
3. **Feeds and scheduling (FR-004–005, 009–011, 016).** Persist creation and immediate first run together. A TimedJob advances due instants and inserts a uniquely keyed occurrence in one transaction. Dispatch queued records by ID with retryable handoff. Process pending runs for a feed in order. Distinguish manual, policy, failure and creator-loss pauses. A stricter interval suppresses scheduled dispatch until a compliant edit. User and node events plus a periodic sweep reconcile membership, folder moves and deletion. Recheck at use time even if an event was missed.
4. **Publication.** Hold a short per-feed mutation fence and native parent/target locks in consistent order. Validate current switches, limits, revision, authority, target ID and desired name inside the publication boundary. Serialize settings changes with final admission. Compare the staged digest with current bytes (reuse a digest only with matching target ID and etag). Rename-only refreshes preserve mtime and versions. For changed content capture one ordinary version and publish atomically to the existing ID. Require functioning Versions before replacing changed content. For initial collisions reserve the next free name under the parent lock. A later conflict fails. Keep a recoverable publish intent with prior ID/etag, desired name and digest. Reconcile interrupted rename, version and file operations under lock before retry, using backend atomic staging or rollback of the prior state. Verify backend guarantees before enabling a write path. Deletion invalidates pending work and never permits late recreation.
5. **External trigger (FR-008).** The capability grants enqueue only. Validate active mode, creator, signature, per-feed admission and ephemeral overrides before queueing. The worker applies the same publication rules as a scheduled run.
6. **Observability (FR-017–018).** Emit folder Activity after committed adds, lifecycle actions and changed editions. Include editor identity or accountable creator and feed as appropriate. Send each terminal one-off result to its requester, failed feed runs to creator, fifth-failure pause to creator and owner, and takeover requests to current eligible members. Audit settings, changed field names, sanitized source, initiator, byte count and outcome, including rejections with an identifiable run. Suppress credentials, capability paths, query values and raw exceptions from logs. Deduplicate side effects by durable event ID. With explicit metrics consent count adds, feeds by schedule and daily runs; derive median size and unchanged share from completed refresh observations. For SC-005 retain keyed folder/name fingerprints for 48 hours locally. Divide repeated successful ordinary uploads over 50 MB by all successful ordinary uploads over 50 MB. Compare first full GA quarter with the approximately 11% baseline and under-4% target.

[Research decisions](research.md) · [Data model and transitions](data-model.md) · [Interface contracts](contracts/interfaces.md) · [Validation guide](quickstart.md)
