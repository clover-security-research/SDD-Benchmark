<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Implementation Plan: Legal Hold and eDiscovery

**Feature** `001-legal-hold-ediscovery` · **Date** 2026-12-25 · **Checkout** detached HEAD · [Feature specification](spec.md)

## Summary

Ship a disabled-by-default bundled app for Nextcloud 36. Make preservation synchronous with destructive storage operations. Run discovery and production asynchronously against explicitly authorized custodians. Case membership governs the review workspace, including direct links and queued deliveries. Protect copies once per storage owner across overlapping cases.

## Technical Context

| Area | Decision |
| --- | --- |
| Runtime and UI | PHP ^8.3, AppFramework controllers and services, Vue 3, TypeScript, Nextcloud Vue components, Node 24 and repository Vite build. |
| Persistence | Portable schema migrations and query builder through IDBConnection. Store large objects in protected app storage. Keep credentials separate from displayable destination configuration. |
| Integrations | Home storage wrappers, DAV, trashbin, versions, account-scoped search, Notifications, mail, delegated settings, cron jobs, Symfony Console and admin audit. Use installed integrations through capability checks. |
| Scope and load | Local home files for preservation. Files, calendars and contacts for discovery. Process one custodian at a time per search, page through providers, stream natives, support 50,000 pasted references. No full-file buffering or full-dataset database transactions. |
| Validation | PHPUnit service and integration tests, Vitest UI tests, live instance acceptance with cron and an approved receiver. Exercise SQLite and PostgreSQL and validate portable migrations in repository CI. |
| Milestones | Target partner beta 2027-01-28 and feature freeze 2027-02-18. Establish byte recovery and release correctness before validating review and delivery with counsel. |

## Constitution Check

**Before research:** The checked-in constitution is an unratified template with no project-specific gates. Apply repository contribution requirements to the design. Use existing services, require server-side authorization before access, keep changes scoped and require behavioral tests and live human validation before submission.

**After design:** Pass for planning. The design separates account preservation from case access, bounds temporary data, and specifies tests for cross-case access, copy failure, release races, coverage gaps and delivery authorization. No dependency installation or runtime change is required for this step. A maintainer design ticket is recommended before implementation because the storage interception and provider contracts span subsystems.

## Project Structure

| Repository path | Planned responsibility |
| --- | --- |
| `core/shipped.json`, `apps/legal_hold/appinfo/` | Register shipped app, omit from defaultEnabled, declare routes, navigation, settings, commands and jobs. |
| `apps/legal_hold/lib/` | AppInfo bootstrap, controllers, case authorization, DB mappers and migrations, preservation, provider resolution, notice delivery, export, audit, jobs and inspection commands. |
| `apps/legal_hold/src/`, `templates/` within the app | Case list and case workspace, staff picker, notices, review, exports, destination settings. Translate strings through Nextcloud l10n. |
| `lib/`, `apps/files_trashbin/`, `apps/files_versions/`, `apps/files/`, `apps/dav/` | Small shared integration points for pre-change preservation, expiry and provider coverage. Core and bundled apps must operate normally with Legal hold disabled. |
| `apps/legal_hold/tests/` and tests alongside changed integrations | Service, persistence, storage, provider, controller and UI regressions. Test all changed logic and run the autoloader checker for added PHP files. |
| `specs/001-legal-hold-ediscovery/` | Specification, this plan, [research](research.md), [data model](data-model.md), [interface contracts](contracts/) and [validation guide](quickstart.md). |

## Implementation sequence

1. **Case authority and accountability (FR-001–004, FR-021–023).** Register the app and establish the case schema, policy and append-only log first. Keep instance configuration and endpoint approval admin-only. Use delegated settings to identify eligible creators and ownership targets. Use the same case policy from controllers, CLI services and jobs, with separate narrow authority for self-acknowledgement. Audit automated work under its own actor and retain the initiating identity.
2. **Immediate preservation and release (FR-005–009).** Apply account holds transactionally, serialize activation and release with destructive file operations, and capture recoverable preimages before allowing mutation. Support folder trees, share writes, trash and historical versions. Queue notices after hold commit, retry channels independently and invalidate stale reminders on release or mode change. Derive staff badges from authorized assignments inside the app.
3. **Discovery and review (FR-010–014).** Use the existing account-scoped search interface and persist a per-source checkpoint and independent result snapshots. Resolve stable references afresh for review, preview, versions and original content. Restrict all source reads to actual owned records. Keep tag assignments independent of saved searches.
4. **Production and delivery (FR-015–020).** Freeze export selection, resolve current authority and content, stream a private archive, record a manifest and audit watermark, then publish atomically. Test destinations and deliver through the same endpoint authorization policy. Apply expiry and membership checks to each download and retry.
5. **Operations and acceptance (FR-022–023, SC-001–006).** Surface per-account usage and read-only occ reports. Supply aggregate metrics to an installed opted-in reporting integration. Exercise overlap, disabled users, incomplete providers, large exports, credential redaction and closed-case access in the validation guide.

## Complexity Tracking

No constitution exceptions. Cross-app changes are limited to operations whose correctness depends on the component performing the mutation, expiry, or provider query.
