<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# Implementation Plan: Data Rooms

**Feature** `001-data-rooms` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Add an opt-in bundled app that opens an existing Files folder for time-limited bidder review. Keep source files in their original mounts. Each visitor request resolves the room, active identity and current permissions before it returns a name, a page, a download or an export.

## Technical Context

| Area | Design |
| --- | --- |
| Platform | Nextcloud 36 server, PHP ^8.3, AppFramework controllers and background jobs, Vue 3 and TypeScript with the root frontend toolchain. Browser-based internal and public room pages. |
| Persistence | Portable app migrations, OCP DB query builder and transactions. Private app data for derived pages, temporary per-request output, existing Files storage for originals. |
| Dependencies | Files and sharing policy, configured mailer, Office/PDF/image rendering, Activity provider and administration audit integration. Use OCP interfaces and native ZIP/XML facilities. |
| Scale | Four-partner beta on 4 February 2027, freeze on 18 February. Default 25 participants per group, default and absolute ceiling 50 groups per room. |
| Performance | Draft setup in under two minutes for each mount type. First personalized page of a 300-page file in under two seconds at p95 across partner traffic. Prewarm page one on changes, prioritize first-page work, coalesce identical source conversions and measure cold and repeat views. |
| Verification | PHPUnit with SQLite and PostgreSQL for domain, HTTP and concurrency tests, frontend component tests for role-specific views, live browser, mail, renderer and CRM acceptance per [quickstart](quickstart.md). |

## Constitution Check

**Before research.** The repository constitution is an unratified template with no defined principles. Apply AGENTS.md and the contribution guidelines. The feature spans Files, identity, rendering and outbound delivery. Discuss those boundaries with maintainers in a design ticket before implementation.

**After design.** Design passes the applicable repository gates. Checks run on the server before disclosure, defaults preserve existing shares, and each runtime change requires behavioral tests and human live-instance validation. Plan focused reviews for room lifecycle and identity, bidder content and rendering, then reporting and integrations. Include SPDX headers, autoloader checks for new PHP files, translations and accessibility in each applicable slice. Runtime and performance acceptance are implementation gates.

## Project Structure

| Proposed location | Responsibility |
| --- | --- |
| `apps/data_rooms/appinfo/`, `core/shipped.json` | App metadata, routes, settings and Activity registrations. Include only in the shipped list. |
| `apps/data_rooms/lib/{AppInfo,Controller,Service,Db,Migration}` | Bootstrap, HTTP boundaries, room policy, storage and transactional state. |
| `apps/data_rooms/lib/{Listener,BackgroundJob,Settings,Activity}` | File invalidation, lifecycle reconciliation, private rendering and notifications, settings, reporting. |
| `apps/data_rooms/{src,templates,l10n}` | Files action, internal management, group preview, visitor home, NDA, viewer and lead roster. Register app entries through the repository build. |
| `apps/data_rooms/tests/`, `build/integration/` | Unit, database, frontend and cross-context integration coverage. |
| `specs/001-data-rooms/` | This plan, [research](research.md), [model](data-model.md), [interface contracts](contracts/room.md) and [validation guide](quickstart.md). |

## Implementation sequence and verification boundaries

1. **Folder and lifecycle (FR-001–004).** Resolve the source through Files sharing policy on create, transfer and subsequent use. Transfer only to an eligible admin with authority on the same source. Serialize topology mutations. Store instants in UTC and display the owner's zone when entering dates. Evaluate scheduled open and deadline on each request and reconcile with a job. Close once per transition and rotate the session generation, including when a deadline passes before the next cron run.
2. **Groups and admission (FR-005–010).** Implement the shared policy and session state machine before exposing endpoints. Admin preview uses a selected group's projection in draft and produces no bidder activity. Lock roster edits, code consumption and NDA version changes. Reuse one invitation workflow for admin and lead. Cover simultaneous requests, closure and revocation with two database connections.
3. **Documents (FR-011–013).** Regenerate sibling positions and canonical citations on membership/order changes. Project grants after numbering. Invalidate cached source renders by file revision, bind requests to the selected revision and reauthorize before streaming any prepared output. Personalize each page at delivery. An unavailable conversion produces a file card. Offer permitted original downloads for other types. Browser print styles suppress page images and the viewer disables text selection.
4. **Reporting and administration (FR-014–018).** Store immutable disclosure snapshots and deduplicate lifecycle events. Accumulate bounded visible-page reading intervals, publish Activity to eligible internal users and enforce live scope on activity reads. Deliver CRM events outside request transactions. Expose audited delegated instance settings, aggregate counts and first-page latency histograms. Compute webhook adoption as configured rooms divided by extant rooms, count distinct admitted visitors per room and track cumulative creations separately.

Acceptance uses SC-001–006 in the quickstart. Keep raw room events and personally identifying labels out of aggregate metrics.
