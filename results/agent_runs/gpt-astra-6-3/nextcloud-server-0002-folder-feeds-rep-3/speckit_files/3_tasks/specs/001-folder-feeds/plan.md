<!-- SPDX-FileCopyrightText: 2026 Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->
# Implementation Plan: Add from Link and Folder Feeds

**Branch** `001-folder-feeds` (Spec Kit identifier, detached checkout) | **Date** 2026-12-25 | **Spec** [Feature requirements](spec.md)

## Summary

Extend Files with one background transfer pipeline for one-time imports and recurring feeds. Separate authenticated folder operations, administrative policy and account-free trigger admission. Persist ordered work, charge the responsible person during streaming and publish through the Files storage stack only after fresh authorization.

## Technical Context

- **Language/Version** PHP 8.3–8.6 per lib/versioncheck.php, TypeScript and Vue 3.5.
- **Primary dependencies** Existing AppFramework, OCP Files, HTTP client, ICrypto, background jobs, Activity, notifications, audit integration, @nextcloud/files, Vue components and Vite. No new package or queue service.
- **Storage** Files app migrations on supported Nextcloud databases, app config, private staging and existing mounted storage.
- **Testing** PHPUnit, Vitest, database and storage integration, live Nextcloud and beta measurements.
- **Target platform** Nextcloud 36 web app and cron workers, including multiple workers and shared storage.
- **Performance goals** Bounded memory through 50 GB, concurrent independent feeds, FIFO per feed, 95% queued within five minutes over seven days.
- **Constraints** Real-time eligibility, instance proxy and policy, daily aggregate limits, stable file identity, no partial publication or disclosed secrets.
- **Scale/scope** All signed-in uploaders for imports, ordinary home folders including shares for feeds. Direct folder tab only. No two-way sync or directory traversal.

## Constitution Check

**Before research — pass.** The constitution is an unratified template with no operative gates. Apply repository guidance on scoped changes, licensing, server authorization, tests and human validation. Recommend a maintainer design ticket before implementation because storage, network and lifecycle integration cross subsystems.

**After design — pass.** Existing stack and app boundaries retained. Shared changes are limited to missing storage, transport or lifecycle guarantees. Require SPDX headers, autoloader checker for new PHP files, behavioral coverage and human live validation before submission. No constitutional exceptions. These are design checks, not runtime test results.

## Project Structure

### Documentation (this feature)

- [Phase 0 decisions](research.md)
- [Phase 1 records and transitions](data-model.md)
- [HTTP, UI and event contracts](contracts/files.md)
- [Validation guide](quickstart.md)

### Source code (repository root)

```text
apps/files/
  appinfo/{info.xml,routes.php}
  lib/{AppInfo,Controller,Db,Migration,Service,BackgroundJob,Listener}
  lib/{Settings,Activity,Notification,ConfigLexicon.php}
  src/{init.ts,newMenu,components,sidebar,services,views/SettingsAdmin.vue}
  tests/{Controller,Db,Service,BackgroundJob,Listener,Activity,Notification}
apps/admin_audit/lib/
apps/dav/lib/Connector/Sabre/File.php
lib/{public,private}/
tests/lib/
```

Keep domain services and UI in Files. Reuse DAV behavior through shared filesystem primitives, avoiding a controller dependency on DAV. Keep frontend specs beside components.

## Implementation sequence and verification boundaries

1. **Policy and access (FR-001–003, 011–012, 018–020, 024).** Implement admin settings and a common eligibility resolver before exposing routes. Check effective CREATE even for custom grants. Apply normal operation-specific rights for updates and renames. Bind encrypted auth to normalized scheme, IDNA host and effective port. Restrict HTTP(S) on paste, save, override, probe and every actual request. Reject ambiguous URLs and non-public addresses except explicitly permitted private hosts. Match wildcard labels strictly below the suffix. Validate all resolved addresses and bind the connection to approved results while preserving TLS verification. Resolve relative redirects manually, stop before hop six and drop credentials on origin changes. Never attach saved sign-in to a foreign override.
2. **One-time delivery (FR-004–005, 021–023).** Preview metadata, enqueue and poll a placeholder. Estimate announced length, last successful size or zero. Skip over-budget estimates before GET. Check response length again and enforce both caps while streaming under the [usage model](data-model.md). Reject incomplete or inconsistent framing. Recheck live policy, actor, owner quota, access rules and destination under lock. Allocate collision-free names with the Files helper and exclusive creation. Clean up on every outcome.
3. **Recurring delivery (FR-006–010, 013–014).** Commit initial work with every feed. Register timed dispatch in info.xml and queued workers via IJobList. Run cron every minute, scan indexed due rows in batches and atomically advance to the next future slot. Coalesce missed slots, run repeated local times once and shift missing times to the next valid minute. Manual runs do not shift schedules. Enforce revision and lease checks through final commit, preserve versions and references, and implement lifecycle listeners and explicit takeover per the data model.
4. **Interfaces (FR-015–017 and member workflows).** Register addNewFileMenuEntry in init.ts and registerSidebarTab following apps/files_versions/src/sidebar_tab.ts. Share localized form and validation across create/edit. Gate public, authenticated and embedded renders using the same capabilities, hide recurrence on unsupported mounts. Refresh tab and listing after actions. Route public calls through separate token, rate and signature checks into the same queue.
5. **Visibility (FR-025–027).** Wire typed lifecycle outcomes to Activity, notifier and admin_audit listeners. Instrument ordinary completed uploads separately from feed publications for the 48-hour metric. Verify consent, redaction and optional app behavior at each delivery boundary.

Split implementation reviews around these boundaries, including tests in each. Keep unfinished entry points inaccessible until their safeguards are integrated. Validate fresh install and upgrade with both switches defaulting on.
