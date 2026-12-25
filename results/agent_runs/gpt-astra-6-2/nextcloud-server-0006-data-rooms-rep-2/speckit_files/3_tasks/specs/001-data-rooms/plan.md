<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Implementation Plan: Data Rooms

**Feature** `001-data-rooms` · **Checkout** detached at `f8338cb584e` · **Date** 2026-12-25 · [Feature specification](spec.md)

## Summary

Ship an opt-in Nextcloud 36 app that turns an eligible existing folder into a deal room. Its private read-only binding keeps the seller's files in place. A room access service decides which nodes, names, page images and download representations each caller can receive. The same decisions drive the bidder home, search, exports and seller preview.

## Technical Context

| Area | Implementation baseline |
|---|---|
| Platform | Nextcloud 36.0.0 dev, PHP ^8.3, AppFramework controllers, dependency injection and OCP Files, Share, Mail, Activity, Log, HTTP Client and background jobs |
| Client | Vue 3, TypeScript, Nextcloud Vue and Files actions, root Vite 7 build on Node 24. Use translated strings, keyboard-operable controls and accessible status feedback. |
| Persistence | App migrations and portable query-builder transactions on supported Nextcloud databases. Source files remain in Files. Store private, revision-keyed neutral derivatives in appdata. |
| Test stack | PHPUnit with SQLite and PostgreSQL concurrency coverage, Vitest, Playwright and live Nextcloud smoke and load tests |
| Scale | Defaults of 50 bidder groups per room and 25 distinct addresses per group. Benchmark 40 concurrent visitors and a 300-page memo. |
| Delivery | Four-partner beta on 4 February 2027, freeze on 18 February 2027. Gate on the acceptance measurements in [quickstart](quickstart.md). |

## Constitution Check

**Before research.** The constitution in `.specify/memory/constitution.md` is an unratified template. The applicable gates come from the repository instructions. The design uses bundled-app conventions, existing dependencies, server-side authorization, behavior tests and human live validation. No exception required.

**After design.** The contracts put checks before reads, writes, jobs and deliveries. The validation guide covers direct requests, secondary Files contexts and isolation, with a concurrency and performance gate. Each implementation slice requires regression coverage and SPDX headers. Run the autoloader checker for new PHP files. Discuss the cross-subsystem design with maintainers before implementation and split review along the boundaries below.

## Project Structure

| Proposed location | Responsibility |
|---|---|
| `apps/data_rooms/appinfo/`, `lib/AppInfo/` | App manifest, boot registration, service wiring, jobs and Files listeners |
| `apps/data_rooms/lib/{Controller,Service,Db,Migration,BackgroundJob}/` | Thin HTTP adapters, common authorization, lifecycle, admission, renderer, index, durable activity and integration services |
| `apps/data_rooms/lib/{Settings,Activity,Listener}/` | Delegated section, feed formatting, audit and source-node changes |
| `apps/data_rooms/src/`, `templates/` within the app | Files action, internal room workspace, visitor entry/viewer and settings entry points |
| `core/shipped.json`, `vite.config.ts` | Ship disabled and compile the app entry points following files_reminders |
| `lib/private/Share20/` and corresponding OCP interface | Reuse the authoritative external-sharing eligibility decision for the new binding |
| `apps/data_rooms/tests/`, `tests/playwright/` | Domain, controller, database, component and live journey coverage following existing test discovery |
| `specs/001-data-rooms/` | [Research](research.md), [data model](data-model.md), [interface contract](contracts/rooms.md), [quickstart](quickstart.md) |

## Read path and background work

On each visitor request resolve the session, effective lifecycle, active group, current NDA, source binding and nearest live grant before loading content. Key neutral page preparation by room, source node, content revision, render options and page. Collapse duplicate conversions, prioritize page one and prepare later pages on demand. Stamp the requesting email, group and server time after the neutral cache lookup. Recheck authorization and revision before sending bytes. Neither the browser nor the public preview service receives neutral derivatives.

Keep product measurements separate from Activity visibility. Count actual room creations and distinct admitted visitors. Compute the webhook adoption fraction from currently configured rooms divided by current rooms, reporting an empty denominator explicitly. Measure latency from selection to first marked-page paint with the browser's monotonic clock. Exclude previews and duplicate acknowledgements. Report failures alongside latency. Publish Nextcloud Activity only to internal team recipients and recheck current membership on display. Emit structured audit events for create/delete/open/close, group creation/deletion, grant changes, invites/removals with inviter attribution, receiver URL and every settings change. Exclude codes and secrets from logs.

## Implementation sequence and acceptance boundaries

1. **Eligibility and lifecycle (FR-001–003, FR-018–019).** Register the app and Files entry point. Reserve canonical roots under a shared lock. Commit grants of internal authority, lifecycle changes and dedicated binding cleanup transactionally. Jobs advance scheduled transitions using compare-and-set. Every request evaluates the deadline with server time, even with delayed cron.
2. **Admission and group policy (FR-004–010).** Implement membership, OTP, NDA and role guards before exposing visitor endpoints. Apply nearest-folder grants under live source permissions. Preview uses the bidder projection in Draft without creating a real session or bidder activity.
3. **Documents and index (FR-011–014).** Consume node create/copy/write/rename/delete events, refresh paths and sibling positions, and invalidate replaced revisions. Reconcile out-of-band changes before serving stale results. Isolate conversion, prewarm the first page, burn attribution at delivery, and share the visibility projection between the viewer, direct file routes and exports.
4. **Evidence and administration (FR-015–020).** Add the team activity feed, page timing, CSV, audited settings, transactional webhook outbox and local metrics. Verify filtering and role checks on both UI and API. Enable partner testing after all five stories pass on a live instance.

Ordinary Files views, public shares and embedded pickers retain their native authority. Register conversion only in a context that provides an authenticated eligible source folder. Visitor pages use app-owned components and URLs throughout. The specified exclusions, including uploads and federation, apply across all slices.
