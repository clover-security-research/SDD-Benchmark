<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# Implementation Plan: Service Accounts

**Branch** 001-service-accounts (Spec Kit selection, detached checkout f8338cb584e) · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Keep service identities as local Nextcloud users. Add core lifecycle and authorization services shared by OCS, occ, settings and background jobs. Bind existing app passwords to stable inventory records. Use transactional pairing, acknowledged replacement delivery and narrowly authorized recipient folder operations.

## Technical Context

- **Language/version** Nextcloud 36, PHP ^8.3, TypeScript and Vue 3.
- **Primary dependencies** Existing AppFramework DI, OCS ApiRoute, authentication provider, sharing, Files, preview, jobs, HTTP client, Activity, audit, mail and notifications. No new packages.
- **Storage** Core migrations and IDBConnection across supported databases, native user files and app config.
- **Testing** PHPUnit, Vitest, OCS/DAV integration tests, concurrent PostgreSQL workers and live pilot.
- **Target platform and type** Existing Nextcloud web server, browser settings, occ and cron workers.
- **Performance goals** 50 concurrent allocations, 140 devices recovering within 24h after two hours offline, five recent files, ten seconds per delivery attempt.
- **Constraints and scope** FR-01–26, local accounts only. No new scope vocabulary, federation, reverse conversion, OAuth grants or print engine. No network calls inside transactions.

## Constitution Check

**Before research — pass.** .specify/memory/constitution.md contains unratified placeholders only. Apply AGENTS.md requirements for scoped changes, prior authorization checks, existing utilities, SPDX, translations, behavioral coverage and human live validation.

**After design — pass.** The contracts separate delegation and routine authority. The model covers atomic changes, secret handling and cleanup. The validation guide maps all five stories to tests. Runtime gates remain for implementation. Discuss cross-subsystem design in a maintainer ticket before coding and split review by milestones below.

## Project Structure

### Documentation (this feature)

- [Research](research.md)
- [Data model](data-model.md)
- [Interface contracts](contracts/interfaces.md)
- [Validation guide](quickstart.md)

### Source code (repository root)

| Location | Responsibility |
| --- | --- |
| lib/private/ServiceAccounts/ (new), User/ and Authentication/ under lib/private/ | Policy, transactional services, credential checks and session restrictions |
| core/Migrations/, core/Controller/, core/Command/ | Schema, OCS endpoints, existing login and rotation flows, conversion command |
| apps/settings/lib/ and apps/settings/src/ | Section delegation, admin and personal pages, Accounts filter, conversion and private badge |
| apps/files_sharing/lib/Controller/ShareesAPIController.php and sharing picker consumers | Service metadata and translated badge wherever search results render |
| apps/files/lib/ and apps/files/src/views/FilesAppSettings.vue | Scan operations, previews, folder selection and recipient Activity |
| lib/private/BackgroundJob/, apps/admin_audit/lib/, apps/settings/lib/Activity/ | Job integration, typed event listeners and human-readable Activity |
| tests/lib/, tests/Core/, apps/*/tests/, build/integration/ | Domain, controller, component and end-to-end coverage |

**Structure decision** Keep enforcement in core so disabling a UI app cannot restore interactive login. Keep presentation with existing app owners. Use internal services and typed events without expanding public PHP APIs unnecessarily.

## Rollout and validation boundaries

1. **January 14 beta, FR-01–15.** Add additive migrations with absent-config defaults and no bulk user conversion. Enforce service guards before exposing creation or conversion. Reuse sharing group picker, check both membership authority and share policy server-side across Accounts and provisioning paths. Render “Everything this account can reach” first and selected. Show device inventory, one-click renewal and code replacement. Notify newly effective managers and reconcile owner loss. Dispatch in-app and email reminders once per deadline at seven days or immediately inside window. Schedule separate maximum-lifetime reviews independent of rotation.
2. **February 4, FR-16–23.** Add trusted delivery configuration and workers. Add private badge editing, own-folder picker and scan endpoints. Validate single-component names, current owned folder and direct child on every request. Create /Scans lazily only for default uploads. Use exclusive creation with suffix retry, quota checks and partial-write cleanup. Order direct files by mtime descending then ID. Attribute filename and destination to service actor in recipient Activity.
3. **Throughout, FR-24–26, before February 18 freeze.** Publish events after commit. Account and current managers receive issue, renewal, revoke, rotation, pairing, exhaustion, membership, destination, terminal delivery failure and disablement Activity. Audit creation, conversion, deletion, disablement, manager and membership updates, issue, revoke, pairing outcomes and destination changes with actor, time and UID. Exclude codes, badges, contents and secrets. Deliver translated UI and administrator recovery, printable installer and integrator guides alongside their stories.

Report current accounts by origin and inventory by UID/origin, paired fraction of inventory, median first-success delay among paired codes, acknowledged automatic attempts divided by all automatic attempts excluding tests, automatic fraction of successful rotations and UTC daily successful uploads and prints. Show empty denominators as unavailable. Verify against scripted records.

For operational rollback suspend service access, stop delivery and retain enforcement and inventory. Never downgrade to code unaware of service identities while they exist. Restore a coordinated pre-change backup if schema rollback is necessary.

## Complexity Tracking

No constitution exceptions.
