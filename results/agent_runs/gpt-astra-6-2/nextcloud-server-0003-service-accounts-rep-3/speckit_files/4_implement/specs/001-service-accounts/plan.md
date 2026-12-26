<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Implementation Plan: Service Accounts

**Feature**: `001-service-accounts` (detached checkout) · **Date**: 2026-12-25 · **Input**: [spec.md](spec.md)

## Summary

Keep the service account’s Nextcloud UID as its file owner and share recipient. Place stewardship, credential inventory and lifecycle policy in core so that DAV, interactive login, background delivery and administrative commands all consult the same state. Layer management into Accounts and Personal settings. Integrate scan delivery through the recipient’s existing Files tree.

## Technical Context

| Area | Implementation target |
|---|---|
| Platform | Nextcloud 36 server, PHP ^8.3, AppFramework controllers and OCS routes, Symfony Console, Vue 3.5/TypeScript with repository build and translation tooling. |
| Persistence | Core versioned DBAL migrations on supported databases, typed config, existing local IUser and authentication provider, Files storage and previews. Additive schema on upgrade, ordinary users opt in through conversion only. |
| Dependencies | Existing token scope middleware, Sabre DAV, share and group managers, delegated settings, background jobs, HTTP client, notification/mail, Activity and administrative audit APIs. No new package or network service required. |
| Validation | PHPUnit on SQLite and PostgreSQL, database-backed concurrent integration checks, Vitest and Playwright, followed by a live Nextcloud upgrade and acceptance trial. |
| Scale and limits | Target 140-device handover trial; index due work, batch claims and page histories/inventories. Bound pairing to 50 devices/code, preview list to five files and callback wait to ten seconds. Time actual installer interaction separately from code age. |

## Constitution Check

**Before research — pass.** The checked-in constitution contains only unratified template text. Apply the repository contribution and testing rules. The feature spans authentication, files and provisioning; recommend maintainer design discussion before implementation and separately reviewable changes along the boundaries below.

**After design — pass for planning.** The design reuses the local identity and provider, places authorization before effects, specifies tests for concurrent and failed operations, and provides a live validation guide. Implementation gates include scoped storage tests, successful in-place credential migration, full regression suites for touched logic, SPDX headers, the autoloader check on new PHP files and contributor live verification. Runtime acceptance is pending implementation.

## Project Structure

### Documentation (this feature)

[Research decisions](research.md) · [Data model and lifecycle](data-model.md) · [Interface contracts](contracts/interfaces.md) · [Validation guide](quickstart.md)

### Source Code (repository root)

| Location | Planned responsibility |
|---|---|
| `lib/private/User/`, `lib/private/Authentication/Token/`, `lib/private/Lockdown/`, `lib/private/Files/Storage/Wrapper/` | Passwordless local identity, central request guard, inventory/provider coordination, effective read-only mount permissions. |
| `core/Migrations/`, `core/Controller/`, `core/Command/User/`, `lib/private/` | Add service records, domain services, OCS management/pairing/scan endpoints, conversion command and due-work jobs. Register core jobs for existing and new installs. |
| `apps/settings/lib/`, `apps/settings/src/sections/account-management/`, `apps/provisioning_api/` | Dedicated delegated admin setting, separate instance policy, Accounts filter/badge/detail/convert, manager Personal UI; apply the same group, password and deletion guards through existing user administration paths. |
| `apps/files_sharing/`, `apps/dav/`, `apps/files/src/components/`, `lib/public/Accounts/` | Sharee enrichment and UI, DAV scope enforcement, Scans folder preference, private badge field with owner/admin editor. |
| `apps/admin_audit/`, `lib/public/Activity/`, `lib/public/Notification/` | Emit typed audit events and use existing consumer APIs for localized activity/notifications. Account and manager Activity cover issue, renew, revoke, rotate, pair/exhaustion, groups, receiver change, failure and disable. Recipient sees delivered node and source account. Audit covers FR-025 successes/failures with actor and UID, never submitted code or secret. |
| `tests/lib/`, `tests/Core/`, `tests/integration/`, app test directories | Unit logic and authorization matrices, integration and live scenarios per quickstart. |

## Delivery sequence and release gates

1. **Account ownership and access (FR-001–004, 020–023).** Implement policy defaults, passwordless create/convert, role boundaries and manager reassignment. Use delegated settings membership for delegation and evaluate current manager eligibility on each action. Share through existing user shares. Filter `SHARE_TYPE_USER` direct shares to folders; group additions require existing grant authority. Preserve group-share revocation semantics. Suspend all service auth, scan, pairing and delivery when disabled instance-wide while retaining admin inspection.
2. **Credentials and pairing (FR-005–011).** Inventory all existing permanent app passwords by provider ID. Enforce both clocks and scope on every request, including cached auth. Refuse password recovery, interactive grants and alternate generic token issuance. Close existing interactive sessions on conversion. Send deduplicated in-product and email reminders seven days before effective expiry (immediately if already inside the window). Treat a fifth failure and final placement as serialized transitions. Gate the 14 January beta on US1–3 and legacy continuity.
3. **Delivery (FR-012–015).** Run due checks every cron cycle. Schedule from last secret replacement or issue +30 days. Claim work in short transactions, send outside locks, finalize with version checks. Validate trust, account, integration permissions and feature flags again before every send. Suspend queued work on changes. Keep samples secret-free. Verify retries and acknowledgement with a controlled HTTPS receiver.
4. **Scan to me (FR-016–019).** Keep off initially. Private username/badge lookup selects a recipient for upload; their authenticated personal confirmation unlocks device reads. Revalidate scope, group audience, session, device and folder each time. Resolve custom node under recipient-owned files, use Files locking and collision-safe creation with suffix, respect quota, and create default /Scans only on successful first delivery. Stream reprints only to the requesting device. Gate 4 February trial on US4–5.
5. **Operations (FR-024–027).** Ship admin manual content for policy, role boundaries, migration and recovery, a printable one-page pairing sheet and integrator guidance covering registration, idempotent delivery and failure handling. Expose local admin-only aggregates: active/existing account counts with converted/existing share, per-account token counts and paired/live token share, median time from create to first pair among paired accounts, successful/total real delivery attempts, auto-last-rotated/live token share and daily completed uploads and print retrievals. Display numerator/denominator and unavailable for empty samples. Validate telemetry and SC-001–006 with the named beta cohorts before 18 February freeze.

## Complexity Tracking

No ratified constitution gate requires an exception.
