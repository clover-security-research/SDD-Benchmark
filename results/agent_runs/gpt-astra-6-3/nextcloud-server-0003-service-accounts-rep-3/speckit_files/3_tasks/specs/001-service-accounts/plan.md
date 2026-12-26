<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Implementation Plan: Service accounts

**Branch** `001-service-accounts` (Spec Kit identifier, Git HEAD detached) | **Date** 2026-12-25 | **Spec** [Service accounts](spec.md)

## Summary

Extend local identities with managed credentials and live ownership checks. Keep authentication enforcement in core so disabling a UI app cannot remove restrictions. Deliver account management, pairing and conversion first, then hub delivery and recipient file operations.

## Technical Context

- Nextcloud 36 server, PHP ^8.3, Vue 3.5, TypeScript and existing JavaScript. Use AppFramework OCS controllers, Symfony Console, settings delegation, DAV, notifications, mail, Activity, admin_audit and cron. No additional packages.
- Core schema migrations and query builder on supported Nextcloud databases. Use existing file storage and provider tokens. See [data model](data-model.md).
- PHPUnit, Vitest, HTTP/DAV integration and live pilot trials. Exercise concurrent writes on PostgreSQL and portability on SQLite and MySQL.
- Target 50 successful pairings from 60 concurrent requests and recovery of 140 devices in 24 hours. Index due work, paginate inventory and fetch only five recent file descriptors before generating previews. Bound each outbound attempt to ten seconds. Keep network I/O outside database transactions.

## Constitution Check

**Before research — pass.** The constitution contains template placeholders only. Apply AGENTS.md for scope, SPDX, authorization before access, shared components, localization, behavior tests and human live validation. Recommend a maintainer discussion ticket before implementation because authentication, sharing and device trust cross subsystem boundaries.

**After design — pass.** [Research](research.md) resolves the design choices. [Contracts](contracts/interfaces.md) separate delegated, manager, integration and public operations. [Validation](quickstart.md) covers access changes and failure paths. No gate exceptions. Runtime checks remain implementation and submission requirements.

## Project Structure

### Documentation (this feature)

`specs/001-service-accounts/` contains spec.md, plan.md, research.md, data-model.md, contracts/interfaces.md and quickstart.md. Task generation is separate.

### Source code (repository root)

| Area | Responsibility |
| --- | --- |
| lib/private/ServiceAccounts/ (new), lib/private/User/, lib/private/Authentication/Token/ | Policy, identity, transactional lifecycle and request authentication |
| core/Migrations/, core/Db/, core/Controller/, core/Command/, core/register_command.php | Schema, mappers, typed OCS responses, conversion command |
| core/AppInfo/, core/Listener/, core/BackgroundJobs/, core/Notification/ | Event registration, reconciliation, reminders and delivery |
| apps/settings/lib/, apps/settings/src/sections/, apps/provisioning_api/ | Settings, Accounts list/filter/actions, profile and protected user mutations |
| apps/files_sharing/lib/Controller/, apps/files_sharing/src/, apps/files/src/main-settings-personal.ts | Sharee metadata, picker and folder preference |
| apps/admin_audit/, core/doc/, tests/, apps/*/tests/, build/integration/ | Audit listeners, guides, unit and integration coverage |

### Delivery sequence

1. **14 January 2027 beta, FR-001–013 and FR-021–023.** Install additive schema with default-on policy for fresh and upgraded instances. Centralize actor checks before reads and writes, including legacy provisioning and group endpoints. Block service web sessions, password reset, client flow approval and redemption, ordinary token minting and password changes. Validate actual presented credential on each client request including cached DAV access. Share conversion between Accounts and occ. Serialize pairing and lifecycle mutations as in the model.
2. Add delegated Administration and filtered Personal sections, Accounts UserList, UserRow and UserRowActions, separate direct folder and membership lists, and translated one-time secret and print views. Extend ShareesAPIController, ShareSearch.js and SharingInput.vue across authenticated, public and embedded consumers where sharing is allowed. Preserve discovery limits. Resolve manager changes on user deletion, disablement, group or policy events and reconcile periodically.
3. **4 February beta, FR-014–020.** Add destination and history views, bounded cron workers, recipient profile and Files preferences, scan and reprint routes. Recheck eligibility at stream open. Test with a controlled hub and real file storage.
4. **Both releases, FR-024–027.** Publish typed lifecycle events after commit and sanitized failures on rejection. Feed Activity, audit and aggregate reporting per model. Ship administrator policy and migration instructions, printable pairing sheet and integration recovery guide with their respective interfaces. Regenerate OpenAPI and run build/autoloaderchecker.sh for new PHP files. Before 18 February freeze complete pilot and regression checks. Split review by identity, management and pairing, delivery, and scanning. Roll back operationally via the feature switch while retaining authentication guards and inventory.
