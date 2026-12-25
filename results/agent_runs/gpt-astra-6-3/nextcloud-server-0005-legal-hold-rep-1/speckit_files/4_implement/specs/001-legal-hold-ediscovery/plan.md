<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->
# Implementation Plan: Legal Hold and eDiscovery

**Branch** `001-legal-hold-ediscovery` (Spec Kit identifier, detached checkout) | **Date** 2026-12-24 | **Spec** [spec.md](spec.md)

## Summary

Ship a disabled-by-default Legal hold app for Nextcloud 36. Keep authorization, preservation, review and production in one app with narrow integration points for storage, expiry, DAV and Files. Protect bytes synchronously and process discovery and delivery through resumable jobs.

## Technical Context

- **Language/Version** PHP ^8.3, TypeScript, Vue 3.5 and SQL through OCP.
- **Primary dependencies** AppFramework bootstrap and DI, delegated settings, Symfony Console, OCP notifications, mail, crypto, locking, HTTP, background jobs, ext-zip, @nextcloud/vue and Vite.
- **Storage** Portable migrations, primary database for authority, private IAppData for evidence and archives, restricted temporary disk for packaging. No custodian quota or public file paths.
- **Testing** PHPUnit, SQLite and PostgreSQL integration, Vitest, browser and live multi-session trials.
- **Target platform and type** Bundled Nextcloud 36 server app, authenticated web UI and administrative CLI.
- **Performance and scale** Issue notices within one minute. Page 3,214 matches over five accounts and stream 50,000 natives with bounded memory. Measure disk high-water mark and lock duration during concurrent writes.
- **Constraints** No protection delay, no silent disclosure, fail closed on capture failure. Local home preservation only. Calendar and contact availability depends on installed sources. See [research](research.md) for integration decisions.

## Constitution Check

**Before research — pass.** The constitution contains unfilled template fields and imposes no ratified gates. Apply AGENTS.md requirements for scoped changes, SPDX, existing helpers, access checks before actions, behavioral tests and human live validation.

**After design — pass.** No additional packages or public evidence routes. Explicit authorization and lifecycle boundaries appear in the [contract](contracts/interfaces.md) and [model](data-model.md). [Validation](quickstart.md) covers failure paths and acceptance thresholds. Run build/autoloaderchecker.sh for new PHP files. Review with maintainers in a discussion ticket before implementation and split review by the boundaries below.

## Project Structure

### Documentation (this feature)

```text
specs/001-legal-hold-ediscovery/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/interfaces.md
└── quickstart.md
```

### Source Code (repository root)

```text
apps/legal_hold/
├── appinfo/info.xml
├── lib/
│   ├── AppInfo/ Controller/ Settings/ Command/
│   ├── Db/ Migration/ Service/ Listener/ Storage/
│   └── BackgroundJob/ Notification/ Provider/ Delivery/
├── src/ templates/ img/
└── tests/
core/shipped.json
vite.config.ts
apps/files_trashbin/lib/Trashbin.php
apps/files_versions/lib/Storage.php
apps/dav/lib/{CalDAV,CardDAV}/
lib/public/Files/Events/
tests/
```

**Structure decision** Register as shipped outside default enablement. Use attributed routes, localized Vue pages and Files integration loaded by event. Keep optional app dependencies behind adapters. Core events carry generic decisions without case data.

## Design boundaries

1. **Authority and history (FR-01–05, 24–26)** Centralize case policy and scoped queries. Use the same services for controllers, jobs and CLI with explicit process identities. Audit allowed and denied outcomes including reads, automated actions and failures. Keep admin controls separate from delegation.
2. **Protection and release (FR-06–12)** Commit hold and durable notice intent together. Dispatch immediately after commit, retry failed channels independently and schedule reminders with TimedJob. Install the storage barrier and expiry veto described in research. Block app disablement through supported management paths while holds remain. Exercise simultaneous placement, capture and cleanup before enabling collection.
3. **Discovery and review (FR-13–18)** Persist capability-validated criteria. Claim one custodian per search at a time, checkpoint bounded pages and continue other sources after failure. Display incomplete groups even with zero matches. Separate immutable observations from current viewer and review state.
4. **Production (FR-19–23)** Validate selections in batches, freeze selection and audit cutoff, resolve at collection, build privately and publish only verified complete archives. Use leased jobs for transfer and timed cleanup. Check expiry on access independently of deletion schedules.

## Complexity Tracking

No constitution exceptions. Cross-app changes are limited to enforcement and bounded source access that app-local listeners cannot guarantee.
