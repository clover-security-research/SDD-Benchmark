<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Implementation Plan: Add from Link and Folder Feeds

**Feature** `001-folder-feeds` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Extend the bundled Files app so uploading members can import a remote document or maintain a single shared copy on a schedule. Both workflows use the same background transfer service. The requester or feed creator pays for downloaded bytes. Files resolves the destination in that person's current filesystem view and charges storage to its owner. A successful refresh preserves the output's file ID.

## Technical Context

| Area | Design target |
|---|---|
| Platform | Nextcloud 36.0.0, PHP ^8.3 per root Composer manifest, Vue 3.5 and TypeScript through the existing Vite build, Node 24 and npm 11 |
| Services | Files controllers and OCS, background jobs, OCP HTTP client, Files nodes, locking, Versions, Activity, Notifications and admin audit. Use existing platform libraries. |
| Storage | Files app migrations using the server database abstraction across supported databases. Persist feed definitions, run identities, usage and concurrency state. Keep transfer staging private and disk-backed. |
| Performance | Return promptly after queueing. Bound memory by the transfer chunk size across files up to the configured 50 GB ceiling. Serialize publication per feed and use short budget transactions per accountable user. Independent feeds can progress concurrently. |
| Verification | PHPUnit for PHP behavior, database integration with concurrent workers, Vitest for Vue and TypeScript, Playwright and live Files/DAV acceptance on a disposable instance. |
| Release scope | One HTTP(S) object per import or feed, in the current folder. Scheduled jobs operate without an interactive session. Beta target 14 January 2027, feature freeze 18 February 2027. |

## Constitution Check

**Before research — pass.** The checked-in constitution contains only the unratified template. The applicable gates come from the repository instructions and contribution guidelines. The design targets the existing Files app and Nextcloud 36 major-release migrations. Every changed behavior needs tests and live contributor validation before submission.

**After design — pass for planning.** The contracts distinguish authenticated management, admin settings and anonymous capability calls. The worker rechecks rights, destination policy and limits before acting. The validation guide covers direct requests, shared and embedded contexts, storage identity and failure paths. Include SPDX headers, translatable UI strings, schema/API generation and the autoloader check for new PHP files during implementation. Discuss the transfer policy and storage publication design in a maintainer ticket before implementation given their cross-subsystem impact.

## Project Structure

| Repository path | Responsibility |
|---|---|
| `apps/files/appinfo/`, `apps/files/lib/AppInfo/` | Register controllers, timed jobs, listeners and app migration version |
| `apps/files/lib/{Controller,Service,Db,Migration,BackgroundJob}/` | Management, trigger, admin and run APIs, policy, orchestration, accounting and persistence |
| `lib/private/Http/Client/`, `lib/public/Http/Client/` | Implement and expose narrowly scoped transport policy where required by the Files client |
| `apps/files/src/{newMenu,sidebar,components,services,views}/` | Add from link, transfer placeholders, folder Feeds tab, credential controls and Files admin settings |
| `apps/files/lib/{Activity,Notification,Listener,Settings}/`, `apps/files/lib/ConfigLexicon.php` | Register activity subjects, localized notifications, lifecycle handlers and settings |
| `apps/files/tests/`, `tests/lib/`, `tests/playwright/e2e/` | Worker, transport, API and live browser regressions. Place frontend unit specs beside their components. |

The feature documents are [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [quickstart](quickstart.md).

## Implementation design

1. **Policy and import (FR-001–003, FR-007, FR-010–012, FR-015).** Implement the admin settings, actor-aware folder lookup, credential handling and bounded transfer before exposing Add from link. Validate the proposed source during entry. Queue only a durable run ID and return progress state to Files. At execution resolve the folder again, preflight the source and reserve budget. Download into private staging, then publish through normal Files write semantics. Notify with a link derived from the resulting node ID and clear transient state.
2. **Scheduled publication (FR-004–006, FR-012–014).** Detect mount eligibility on the server, including shared views of the backing mount. Atomically create the feed and first run for every schedule. A timed dispatcher selects indexed due times, creates at most one run per due slot and advances the calendar in the saved time zone. During DST gaps use the next valid local instant, and during folds use the first occurrence. Avoid a backlog of duplicate catch-up runs after downtime. A raised minimum suppresses only ineligible schedules. Reconcile creator access for all feeds including trigger-only feeds on account/share changes and by periodic sweep. Recheck at execution and publish. On access loss invalidate queued work, pause once, and notify remaining eligible members via current sharing membership. On explicit takeover check the new creator's rights and charge future runs to them.
3. **Triggers (FR-008–010).** Issue a confidential copyable capability only for trigger-only feeds. Limit calls across workers and callers per feed. Authenticate the exact raw body with the standard PHP HMAC and constant-time comparison when signing is enabled. Validate run-only overrides and apply the same transport policy as a scheduled run. Return acceptance only after durable enqueue.
4. **Activity and accountability (FR-013, FR-014, FR-016).** Record lifecycle events with folder ID and acting member. Attribute a changed publication to the feed and creator. Publish notifications through the Files notifier, including reason and next action. Emit sanitized structured operations through `OCP\Log\Audit\CriticalActionPerformedEvent` for settings, feed changes and every terminal run. Include initiator, manual actor or trigger client IP, feed/run ID, sanitized source, bytes and outcome. Log changed field names, substituting “sign-in changed” for credential changes. Strip userinfo, query values, fragments, capability tokens and secret headers before constructing log or activity payloads.
5. **Measurement (FR-017, SC-001–005).** Add a separate default-off admin telemetry preference. Gate metric collection and reporting on consent. Expose aggregate counts to the instance administrator for opt-in reporting without requiring an external service in this checkout. Count completed link additions and daily runs, group active feeds by schedule, compute median transferred run size and unchanged/finished ratio with explicit denominators. For the re-upload metric, observe ordinary uploads over 50 MB and compare the folder ID and normalized name to uploads in the preceding 48 hours. Use instance-keyed opaque match keys with 48-hour expiry. Exclude feed refreshes from ordinary uploads. Export only totals, ratios and median for matching periods, clear measurement state on opt-out and keep required operational auditing independent. Compare beta completion across four design partners and the specified 11% baseline against the under-4% target.

## Complexity Tracking

The plan requires no exception to a repository gate. The most consequential integration checks are proxy-aware destination enforcement, concurrent budget accounting and failure-safe publication that preserves file identity. Exercise these before enabling the Files controls in release builds.
