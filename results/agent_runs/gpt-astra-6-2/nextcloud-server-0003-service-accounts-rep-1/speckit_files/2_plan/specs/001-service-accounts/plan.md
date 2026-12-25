<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Implementation Plan: Service Accounts

**Feature** `001-service-accounts` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Represent a service account as a passwordless local Nextcloud user with named managers. Preserve its ordinary file, group and sharing relationships. Attach policy and inventory to existing app-password authentication so converted clients keep working, while disablement, expiry and human review take effect on the next request. Pairing, scheduled handover and personal scan delivery all depend on this account and credential boundary.

## Technical Context

- **Platform** Nextcloud 36.0.0 dev, PHP ^8.3, Vue 3, TypeScript/JavaScript and Node 24 for the frontend build. Bundled server, settings and Files components use existing Composer and npm dependencies.
- **Persistence** Portable core migrations and IDBConnection for identity extensions, inventory, pairing and delivery. Use the Files API for user data. Keep policy defaults in server configuration. Neither upgrades nor enabling the feature classify existing accounts automatically.
- **Tests** PHPUnit for PHP policies/state transitions, Vue component tests, Behat integrations under build/integration and live acceptance on a disposable instance with DAV clients and a controlled HTTPS receiver. Run concurrency cases on PostgreSQL as well as the SQLite development suite.
- **Bounds** Pair up to 50 devices per code, retain one pending generation per logical token, one receiver per account, at most three approved redirects and a ten-second HTTP budget. Stream file bodies, bound response capture and index due work. Measure installer time under one minute separately from time before first use. Scope is local accounts only.

## Constitution Check

**Before Phase 0 — pass.** The constitution is an unratified template with no concrete principles. The repository contribution rules apply. Use existing components, authorize before side effects and include behavior tests for new logic. Discuss the cross-subsystem design in a maintainer ticket before implementation.

**After Phase 1 — pass for planning.** The data model, role contracts and validation guide cover concurrency, immediate access decisions, migration and rollback on failure. Implementation gates include SPDX headers, autoloader regeneration/checking for new PHP files, review of access logic, automated tests and contributor validation on a live instance. Deliver focused reviewable changes across the milestones below. No exception is required.

## Project Structure

| Area | Existing or proposed location and responsibility |
|---|---|
| Identity and policy | New internal services under lib/private/ServiceAccounts; extend lib/private/User and lib/private/Authentication/Token. Add core/Migrations for new indexed records. Use core/Controller and core/Command for OCS and occ. |
| Administration and personal management | apps/settings/lib for section registration, delegation and personal settings, apps/settings/src/sections for Accounts and token inventory. Extend apps/provisioning_api for badge/type data and pre-pagination filters. |
| Shares and Files | core/ and apps/files_sharing for sharee results and shared picker consumers, apps/files for personal destination settings; use core Files/preview services for copier reads and writes. Preserve existing visibility restrictions in public and embedded consumers. |
| Operations | Core background jobs for reminders, due rotations, retries and cleanup. Publish Activity for affected accounts/managers, recipient activity for scan writes, audit events through apps/admin_audit, notification and mail through OCP. |
| Tests and documentation | tests/lib, tests/Core, app tests and co-located frontend specs; end-to-end features under build/integration. Coordinate admin manual content with the Nextcloud documentation project, supply a printable setup sheet in settings and document the integrator contract. |

Design artifacts: [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md), [validation guide](quickstart.md).

## Implementation sequence

1. **Identity foundation (FR-001–004, 020–023).** Ship additive schema and policy readers first. Establish the passwordless lifecycle, migration transaction and request guard before exposing creation. Resolve direct and group managers dynamically. Filter group candidates by sharing rules and require the actor's grant authority or recorded group approval for ordinary membership; keep privileged and delegated grants under existing administrator controls. Wire settings, Accounts and sharing surfaces to the same authorization service. Keep service use suspended if the instance setting is off.
2. **Credentials and pairing (FR-005–011).** Implement stable inventory IDs, one-time display, renewal, expiry, last-use metadata and independent human review. Issue reminders in-app and by email when crossing seven days, immediately for lifetimes of seven days or less. Publish lifecycle activity/audit after commit. Add conversion UI/CLI and concurrency-tested printable enrollment for the 14 January 2027 partner walkthrough.
3. **Fleet rotation (FR-012–015).** Register explicit delivery authority, approve endpoints and introduce versioned handovers, test delivery, sanitized history and recovery. Exercise deletion, expiry, receiver replacement, revocation and delivery-off against a running worker.
4. **Personal scan delivery (FR-016–019).** Add private badge and owner-folder settings, trusted recipient selection, group policy, streamed collision-safe creation, recent thumbnails and guarded print retrieval. Check receiver and copier acceptance together on 4 February.
5. **Operations and release (FR-024–025).** Map each event in FR-024 to its Activity audience and audit sink, including failed pairing without submitted codes. Deduplicate messages on retries. Provide administrator reports and all three operator/installer/integrator guides. Validate the five partner workflows and SC-001–006 before the 18 February freeze. Feature-off preserves records and denies use; delivery-off stops outbound traffic and cancels pending credentials.

No runtime or task-generation work belongs to this planning step.
