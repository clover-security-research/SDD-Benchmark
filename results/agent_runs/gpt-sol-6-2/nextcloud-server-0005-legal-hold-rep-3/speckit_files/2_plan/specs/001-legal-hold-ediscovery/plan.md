<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Implementation Plan — Legal Hold and eDiscovery

**Feature branch** `001-legal-hold-ediscovery` (Spec Kit selection, detached Git checkout)  
**Date** 2026-12-09  
**Specification** [spec.md](spec.md)

## Summary

Ship Legal Hold and eDiscovery as an opt-in Nextcloud 36 app. Establish synchronous preservation for custodian home Files before enabling background discovery, case review or production. Use a shared case authorization service for HTTP, preview, cron and outbound delivery. Keep case records and private artifacts independent of user trash, versions and saved searches.

## Technical Context

| Area | Design |
|---|---|
| Language and frontend | PHP 8.3 baseline, Vue 3, TypeScript and existing Vite integration |
| Dependencies | OCP AppFramework, DBAL QueryBuilder, Nextcloud filesystem and locking, BackgroundJob, Notification and Mail, Symfony Console, Sabre DAV, existing AWS SDK and PHP ZipArchive |
| Storage | Portable Nextcloud migrations on supported databases. App-private native and export storage with staged writes and reconciliation |
| Testing | PHPUnit, Nextcloud integration harness, Vitest and live-instance validation across Files, DAV and supported shared or embedded mutation paths |
| Platform | Nextcloud 36 web, OCC and cron across single- and multi-worker server deployments |
| Performance | One custodian per search execution slice, bounded pages and stream I/O, 3,214-match acceptance fixture and 50,000 submitted references. Track preservation write latency and artifact bytes |
| Constraints | Immediate cross-worker activation, failure before mutation if capture fails, tenant/case isolation, silent hold invisibility, no automatic deletion of closed cases |
| Scope | Home Files preservation. Installed Files, Calendar and Contacts discovery. WebDAV, S3-compatible and Relativity transfer. No new daemon or datastore |

## Constitution Check

The constitution file contains an unratified template. Applied the repository AGENTS.md and Nextcloud contribution policies as the design gates.

| Gate | Before research | After design |
|---|---|---|
| Existing stack and focused changes | Pass | Pass. App owns workflows. Core changes cover only shared mutation, lifecycle and expiry seams |
| Authorization before operation | Pass | Pass. One case policy governs requests and workers. Transport authorizes each connection before credentials or bytes |
| Coverage and live testing | Pass | Pass. Quickstart covers user roles, shared mutation paths, concurrent activation, storage failures and controlled outbound delivery |
| Licensing, DCO and disclosure | Pass | Pass. SPDX headers on new files, autoloader checker for new PHP, AI disclosure and commit trailer for future submissions. Contributor signs DCO |

## Project Structure

```text
specs/001-legal-hold-ediscovery/
  plan.md
  research.md
  data-model.md
  contracts/interfaces.md
  quickstart.md
apps/files_legalhold/
  appinfo/               App metadata and routes
  lib/
    AppInfo/             Bootstrap and registration
    BackgroundJob/      Search, export, notices, delivery and cleanup
    Command/            Operator listings
    Controller/         Authorized routes and native streaming
    Db/                 Entities and mappers
    Migration/          Portable schema
    Service/            Case policy, preservation, sources and production
    Settings/           Instance controls
  src/                   Vue views and components
  tests/                 Unit and integration coverage
lib/private/Files/       Shared home storage mutation integration
apps/files_trashbin/     Owner-aware purge and expiry integration
apps/files_versions/     Owner-aware version removal and expiry integration
apps/dav/                Source access and integration coverage
apps/admin_audit/        Administrative event subscriber
tests/integration/       Cross-entry-point and concurrent storage coverage
```

Keep case workflow and persistence in the app. Use narrow server-side integration seams where the underlying storage or subsystem owns the mutation. Register app frontend entry points in the existing build and ship disabled through server app metadata.

## Design sequence

1. **Cases and preservation (FR-001–009, FR-020–021).** Provide case lifecycle, group delegation, scoped account lookup and two-channel notice outbox. Under the account barrier, read fresh hold state, capture and commit required evidence, then permit the mutation while still holding the barrier. Acquire multiple account barriers in stable order when an operation affects multiple owners. Resolve storage ownership independent of the acting user. Recheck under the same barrier before destructive cleanup. Atomically close the case and release its placements, using stable lock order and bounded retries. Preserve source and metadata before account storage removal and leave held snapshots available for authorized use.
2. **Discovery and review (FR-010–014).** Snapshot search inputs and process custodians sequentially with resumable source cursors. Persist deduplicated results and coverage outcomes. Recheck membership and current custodian scope before processing and before exposing results. Resolve jump-back and review independently of result sets. Use authorized streaming routes for current natives and preserved evidence, including thumbnails.
3. **Production (FR-015–019).** Persist item-level outcomes, package exact bytes and CSV snapshots, then publish only a final artifact. Authorize download through expiry. Revalidate actor, case, export, destination revision and approval before each transfer attempt or redirect. Coordinate revocation with active streams so a completed revocation prevents further sends. Persist retry schedule and connector completion state.
4. **Audit and release (FR-020–022).** Include append-only case events and the administrative subset, record failed as well as successful asynchronous outcomes, expose OCC and usage, and add aggregate opt-in reporting. Exercise SC-001–006 before rollout. Recommend an upstream design discussion before implementation, with independently reviewable changes for preservation, case discovery, and production/delivery.

Phase 0 decisions are recorded in [research.md](research.md). Phase 1 design is defined by the [data model](data-model.md), [interfaces](contracts/interfaces.md) and [validation guide](quickstart.md).

## Complexity Tracking

No constitution exceptions. The account barrier and private artifact store are required by synchronous preservation, overlap and cleanup deadlines.
