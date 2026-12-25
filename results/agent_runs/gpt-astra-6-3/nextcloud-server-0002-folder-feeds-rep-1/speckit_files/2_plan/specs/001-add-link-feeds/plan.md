<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Implementation Plan: Add from Link and Folder Feeds

**Branch** `001-add-link-feeds` (Spec Kit identifier, detached checkout at `f8338cb584e`) · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Extend the bundled Files app with authenticated link imports and folder-managed feeds. Submit durable work from Files, recurring checks and a narrow public build trigger. Share one retrieval, accounting and publication service so the same policy applies to every origin.

## Technical Context

| Area | Choice |
| --- | --- |
| Language and platform | Nextcloud 36, PHP ^8.3 on 64-bit workers, TypeScript and Vue 3.5, browser and cron |
| Dependencies | AppFramework OCS and route attributes, OCP Files, HTTP client, crypto, background jobs, Activity, notifications and audit, @nextcloud/files, Vue and Vite. No new packages. |
| Storage | Portable Nextcloud DB migrations, app configuration, private temporary streams and normal Files storage with versions and trash |
| Testing | PHPUnit, Vitest, Playwright, live multi-user instance and controlled HTTP fixtures |
| Performance | Immediate durable acknowledgement, 95 of 100 scheduled starts within five minutes, bounded memory independent of file size, indexed due scans and concurrent independent feeds |
| Constraints and scope | One file per request up to 50 GB, five redirects, 30 trigger calls/minute/feed, no mirroring or extraction. Provision staging space and minute cron. |

## Constitution Check

**Before research — pass.** `.specify/memory/constitution.md` is an unratified template with no substantive gates. Apply AGENTS.md for focused changes, licensing, permission checks, testing and human review. Recommend a maintainer discussion ticket before implementation given the cross-app storage and proxy decisions.

**After design — pass for planning.** Existing stack and scoped adapters suffice. Every entry point has server authorization or a limited trigger capability. [Validation](quickstart.md) covers logic, integration and live review. Require SPDX headers, localized UI, autoloader checks for new PHP files and independent contributor testing before submission. No runtime verification is claimed.

## Project Structure

### Documentation (this feature)

`specs/001-add-link-feeds/` contains [spec.md](spec.md), this plan, [research.md](research.md), [data-model.md](data-model.md), [contracts/files.md](contracts/files.md) and [quickstart.md](quickstart.md). Task generation is separate.

### Source code (repository root)

```text
apps/files/
  appinfo/info.xml
  lib/
    AppInfo/  Controller/  Settings/  ConfigLexicon.php
    Db/  Migration/  Service/  BackgroundJob/
    Listener/  Activity/  Notification/
  src/
    init.ts  newMenu/  components/  services/  store/
    main-sidebar.ts  sidebar/  main-settings-admin.ts  views/SettingsAdmin.vue
  tests/
tests/playwright/
```

Keep ownership in Files. Register services, listeners and jobs through Application and appinfo. Update Files app version for migration discovery and regenerate affected API schemas and autoload maps. Use existing DAV, versions and audit behavior through shared interfaces. Avoid changing global HTTP or storage defaults.

## Delivery design

1. **Policy and imports (FR-01–05, 17–20).** Build settings and effective-access resolution first. Register Add from link beside newFolder in init.ts. Debounce preview, discard stale responses, offer auth and editable suggestion. On Add poll requester status for a transient progress row, refresh listing on success and rely on notifications after navigation. Check authenticated, public and embedded menu consumers, exposing actions only with a real authorized folder. Use the [retrieval and publication decisions](research.md) for both imports and feeds.
2. **Feeds (FR-06–14).** Add Keep this up to date and a lazy folder sidebar tab following `apps/comments/src/files-sidebar.ts`. Show schedule, status, management and explicit takeover controls from the contract. Bind files by ID and serialize deliveries per [data model](data-model.md). Reconcile access on events and before dispatch and publication. Cancel stale revisions. Run due scans in bounded batches, with cleanup and lease recovery independent of feature switches.
3. **Triggers (FR-15–16).** Isolate the public POST route from session APIs. Apply shared rate accounting and Advanced signing before accepting ephemeral overrides. Dispatch immediately through the same queue.
4. **Accountability (FR-21–23).** Record sanitized events transactionally with transitions and retry consumer delivery by event ID. Derive link totals, feeds by schedule, daily runs, median transferred size, unchanged fraction of successful deliveries and repeat large-upload fraction only under explicit reporting consent. Include normal upload events, excluding automated refreshes from the repeat-upload metric.

## Complexity Tracking

No constitution exceptions. Review transport and publication guarantees before enabling release builds.
