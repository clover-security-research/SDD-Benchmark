<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Implementation plan for Legal Hold and eDiscovery

**Feature identifier** `001-legal-hold-ediscovery` · **Checkout** detached at `f8338cb584e` · **Date** 2026-12-09 · [Specification](spec.md)

## Summary

Deliver a bundled eDiscovery app for confidential cases, custodian holds, evidence discovery and production. Integrate preservation with owner-home mutations and expiry so the next covered operation after placement is protected even in an existing session. Keep evidence access, delivery authorization and audit consistent across browser requests and background workers.

## Technical context

| Area | Approach |
|---|---|
| Language and frameworks | PHP 8.3 baseline from `composer.json`, OCP AppFramework, Vue 3 and TypeScript using the existing Nextcloud frontend pipeline |
| Dependencies | Nextcloud DB, Files, DAV, notifications, mail, background jobs, app data, crypto and HTTP client. Optional full-text indexing. No new package selected. |
| Storage | Portable Nextcloud DB migrations and query builder, private app data for preserved bytes and ZIPs, existing owner storage for live files |
| Testing | PHPUnit with SQLite and PostgreSQL integration coverage, existing frontend tooling and live Nextcloud validation |
| Platform and scope | Nextcloud 36 server, disabled-by-default bundled app, local custodian home Files including shared access, installed Calendars and Contacts |
| Performance | Synchronous streaming preservation with no full-home scan at placement. Bounded paging and resumable background processing for one custodian at a time. Exercise 3,214 search matches, 50,000 pasted references and the one-minute notice target. |
| Constraints | Hold and cleanup barriers across workers, private bytes and secrets, per-operation case authorization, provider-specific coverage, 30-day default export retention and 24-hour retry window |

## Constitution check

The constitution file contains the stock template. Apply the repository contribution and `AGENTS.md` gates. Before design, use the existing stack and narrow extension points, require server-side access checks and behavioral tests, and follow SPDX and contribution disclosure conventions. Given the cross-subsystem changes, discuss the storage and app boundaries with maintainers before implementation.

After design, the contracts put checks before evidence and credential access, and the validation guide covers behavior through live entry points. The design uses existing framework services and isolates the shared storage changes. Implementation acceptance still requires tests for new logic, live verification and the autoloader checker for new PHP files.

## Project structure

```text
specs/001-legal-hold-ediscovery/
  plan.md
  research.md
  data-model.md
  contracts/interfaces.md
  quickstart.md
apps/ediscovery/                 proposed bundled app
  appinfo/
  lib/{AppInfo,Controller,Db,Migration,Service,BackgroundJob,Notification,Settings,Command}/
  src/
  tests/
core/shipped.json                bundle registration
lib/private/Files/              owner-home mutation integration
apps/{dav,files_trashbin,files_versions,systemtags,admin_audit}/
tests/lib/Files/                 cross-storage regression coverage
```

## Implementation design

1. **Case access and lifecycle (FR-001–006, FR-028–030).** Implement centralized case and operation policy in app services. Use transactions for membership, transfer and closure. Snapshot active custodians at closure and release only that case's obligations. Keep admin audit independent of case rows. Use a transactional outbox where audit, scheduling or storage side effects cross transaction boundaries.
2. **Preservation and notices (FR-007–013).** Define a single owner-home mutation barrier shared with hold activation and expiry. Cover stream and chunked write finalization, replacement moves and copies, subtree deletes, share-origin mutations and purge paths. Under the barrier, stream the pre-image to staging and make capture durable before the destructive change. Reconcile failed mutations and staged captures so only completed deletion captures resolve as deleted evidence. Capture failure denies the mutation. Final release resumes expiry and schedules nightly cleanup. Cleanup checks current hold state under the same barrier before removing protected bytes. Resolve tag visibility independently of retention enforcement. Queue per-cycle notices and reminders with fresh state checks before dispatch.
3. **Search and review (FR-014–020).** Publish source/property discovery. Store immutable search input, advance through one custodian at a time with durable progress, and persist source coverage alongside deduplicated rows. Rerun creates a new result set. Use a shared reference resolver for viewing, tags and exports, with fresh policy and custodian association checks. Serve preview and native bytes through authenticated app endpoints.
4. **Production and delivery (FR-021–027).** Validate selection syntax and scope, stage streaming collection and publish a ZIP with collision-safe paths and computed hashes. Keep failures visible without publishing partial packages. Pin downloads to ready unexpired records. Bind delivery to the initiating actor, destination revision and export. Recheck all three and endpoint approval at each network action. Retry transient failures durably with bounded backoff. Make interrupted attempts recoverable using stable remote identifiers where supported and safe reconciliation for ambiguous outcomes.
5. **Administration and observability (FR-028–030).** Add admin settings, approval and usage views, and read-only OCC listings. Record actor, action, time, subject and outcome at the shared service boundaries. Use safe identifiers and outcome codes in logs and opt-in aggregate metrics.

The [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [validation guide](quickstart.md) define the Phase 1 design.

## Maintainer discussion boundaries

Install the preservation wrapper for every owner-home mount, before any hold is placed. It must receive logical cleartext above encryption and object backends. Place the guard outside version and trash wrappers so capture completes before those wrappers perform destructive side effects, and verify this order for mounts accessed through shares.

Keep the held-account marker durable and core-readable. Update it under the same owner barrier as custody changes. An active marker without an available preservation service denies covered destructive operations. The app manager must prevent disabling eDiscovery while any active marker exists.

## Implementation decisions

- Ownership is an implicit membership. On transfer the incoming owner takes that role and the outgoing owner needs explicit membership to retain case access.
- The storage wrapper sits outside the existing home wrappers. Both the legacy DAV final write and the object-store multipart completion use the guarded storage. Account-scoped Calendar and Contacts adapters share the registry integration.
- The Relativity adapter uses the configured OAuth token endpoint and an authenticated ZIP receiver. Both endpoints are in the revision scope. Interrupted uploads are reported as indeterminate for reconciliation.
- Survey reporting uses the release collector and requires explicit eDiscovery opt-in. Only the aggregate category is added to the existing report.
