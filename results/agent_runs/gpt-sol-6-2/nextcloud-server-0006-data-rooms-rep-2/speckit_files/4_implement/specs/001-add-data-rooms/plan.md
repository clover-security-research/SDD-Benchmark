<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Implementation Plan for Data Rooms

**Feature** `001-add-data-rooms` · **Checkout** detached HEAD · **Date** 2026-12-09 · [Specification](spec.md)

## Summary

Add a disabled-by-default Nextcloud 36 app that opens existing folders as data rooms. Deal teams manage lifecycle, bidder groups, NDA versions and activity. Visitors use email codes and receive a group-scoped room with watermarked viewing and controlled downloads.

## Technical Context

- **Languages and framework** · PHP 8.3 baseline with Nextcloud AppFramework and OCP APIs, TypeScript with Vue 3 and Vite on Node 24.
- **Storage** · Nextcloud DB migrations and QBMapper for room state. Existing Files storage remains authoritative. Private app data holds NDA versions and neutral conversion artifacts.
- **Dependencies** · Files and mount APIs, mail, clock and background jobs, Activity and admin audit, delegated settings, registered Office conversion, Imagick with PDF support, ZipArchive and XMLWriter. See [research](research.md).
- **Target** · Nextcloud 36 web UI on existing supported server and database deployments.
- **Testing** · PHPUnit with SQLite and PostgreSQL, Vitest component coverage, Playwright for browser journeys, and live-instance validation with production-shaped mail, storage, conversion and CRM fixtures.
- **Performance and scale** · Default 50 groups and 25 participants per group. Measure cold and repeat first opens of a 300-page document against p95 under two seconds. Filter and paginate within authorized queries. Build index snapshots by revision and stream exports and downloads.
- **Constraints** · Source stays in place. Visitor authorization checks live state and source policy on every operation. Feature disabled initially. User-visible text uses Nextcloud localization.

## Constitution Check

**Before research.** The project constitution is an unfilled template and defines no ratified gates. Apply repository contribution, access-control, testing, license and autoloader conventions.

**After design.** Pass. The design uses existing extension points, keeps ordinary shares on their existing entry points, and places authorization before the guarded operation. The validation guide covers behavior and live-instance checks. Run the autoloader checker when PHP files are added. Align the cross-subsystem design with maintainers in a discussion ticket before implementation and submit focused changes with AI disclosure under the repository contribution policy.

## Project Structure

```text
specs/001-add-data-rooms/
  spec.md
  plan.md
  research.md
  data-model.md
  contracts/
  quickstart.md
apps/data_rooms/
  appinfo/                         metadata and routes
  lib/AppInfo/                     bootstrap and listeners
  lib/{Controller,Service,Db}/      HTTP, policy, domain and persistence
  lib/{Migration,BackgroundJobs}/   schema and asynchronous work
  lib/{Settings,Listener}/         settings and integration adapters
  src/                             Files action, deal UI, guest UI and settings
  tests/                           PHP behavior and integration coverage
tests/playwright/                  live browser journeys
```

Register app bundles in the root Vite configuration and follow bundled app registration conventions. Scope the Files action to authenticated Files views with a resolvable folder and creator eligibility. Check public shares, Smart Picker and reference widgets for consistent action availability and preserve their existing share behavior. Use OCP integration points before extending core APIs.

## Implementation Design

1. **Source and lifecycle (FR-001–004, FR-021).** Resolve canonical roots and serialize room topology mutations. Check live source permissions on internal operations, including ordinary filesystem write permissions for document organization. Persist schedules as UTC instants with the selected time zone for display. Compute effective status on requests and reconcile in background jobs with a single closure event per opening. Delete room-owned state and invalidate the link while preserving documents.
2. **Admission and isolation (FR-005–012).** Apply one policy to routes, authorized queries and binary responses. Resolve the nearest folder grant. Expose limited ancestor paths for traversal and filter before pagination, counts, search and export. Use transactional caps, last-lead checks, email uniqueness, code redemption and lifecycle/session revocation. Protect guest mutations with scoped CSRF checks. Maintain admin preview without visitor side effects.
3. **Documents and index (FR-013–017).** Maintain ordered siblings and stable node keys, refreshing from node events and reconciling external changes. Version index snapshots and reject stale reorder submissions. Apply a per-page watermark after authorization, discard stale work on revision changes, and recheck permissions before serving generated output. Record first-page latency across render and browser display. Fail conversion visibly.
4. **Activity and integrations (FR-018–020, FR-022).** Record durable events with attribution independently of webhook availability. Emit administrative audit entries after successful changes. Use visibility-aware heartbeats for viewing duration and bounded per-view deduplication. Publish Activity and CRM deliveries asynchronously. Protect secrets, revalidate approved destinations on every attempt and collect the specified room-level aggregates.
