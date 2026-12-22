<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Implementation Plan for Service Accounts

**Feature branch identifier** `001-service-accounts` | **Checkout** detached HEAD at `f8338cb584e` | **Date** 2026-12-09 | [Specification](spec.md)

## Summary

Extend the existing Nextcloud user and app-password infrastructure with non-interactive service identities. Preserve UID-based storage, memberships and shares. Add account administration and device pairing first, then approved credential delivery and recipient-authorized Scan to me.

## Technical Context

| Area | Design |
|---|---|
| Language | PHP 8.3 or newer within the checkout's Composer constraint, TypeScript and Vue 3.5 |
| Dependencies | Existing Nextcloud AppFramework, OCS, Symfony Console, DAV, HTTP client, job queue, Vue components and notification APIs |
| Storage | Portable Nextcloud migrations and query builder for relational state, existing Files storage for scan binaries, instance config for policy and user preferences for folder selection |
| Testing | PHPUnit via autotest, Vitest, live browser and HTTP acceptance, concurrent requests on PostgreSQL |
| Target | Nextcloud 36 server and ordinary WebDAV/OCS clients, browser administration and supported copier/installer clients |
| Performance | Fifty simultaneous available pairing slots issue exactly fifty distinct credentials. Keep auth checks indexed and local. Bound delivery I/O and scan results. |
| Constraints | Next-request revocation, no interactive account login, retain converted app-password access, delivery retries at most 24 hours, no disclosure of scan metadata before authorization |
| Scope | FR-001 through FR-022 and SC-001 through SC-006. No additional package dependency. |

## Constitution Check

The constitution file is an unratified template. It supplies no project-specific gates. Apply the checkout's contribution and agent guidelines for scope, access checks, tests, licensing and live runtime validation.

Before research, the requirements fit the repository's architecture and preserve normal access checks. After design, each new entry point has a server-side authorization rule and a validation scenario. No constitution exception is required. The design remains subject to implementation tests, the autoloader checker for new PHP files and contributor-run live validation before submission. Discuss the cross-subsystem design with maintainers before implementation and keep contributions reviewable across identity, credentials and pairing, delivery, and Scan to me.

## Project Structure

| Existing source location | Planned responsibility |
|---|---|
| `lib/private/User/`, `lib/private/Authentication/Token/`, `core/Controller/` | Identity classification, authentication boundaries, token lifecycle and browser login restrictions |
| `core/Migrations/`, `core/BackgroundJobs/`, `core/Command/User/` | Schema, scheduled work and administrative conversion |
| `apps/settings/src/sections/account-management/`, `apps/provisioning_api/` | Accounts UI and account administration contracts |
| `apps/files_sharing/`, `apps/dav/` | Share recipient metadata and existing access paths |
| `apps/files/`, `apps/profile/`, `lib/private/Accounts/` | Recipient settings, verification, scans and private badge |
| `apps/admin_audit/`, `apps/settings/lib/Listener/` | Audit and Activity integration through typed events |
| `tests/Core/`, `tests/lib/`, app-local tests, `build/integration/`, `tests/playwright/` | Unit, contract and live workflow coverage |

Keep the classification and authorization policy server-owned because interactive login, DAV, OCS and account deletion need the same rules. Use app-local controllers and UI where they already own the workflow.

## Design Sequence

| Increment | Spec coverage | Readiness |
|---|---|---|
| Identity and delegation | FR-001–004, FR-017–019 | Shared account policy, UID-preserving conversion, ordinary share visibility |
| Credentials and pairing | FR-005–009, FR-020–022 | Auth gate, inventory, atomic issuance and pairing, notices and audit. Design-partner target January 14, 2027. |
| Delivery | FR-010–013, FR-020–022 | Approved receiver policy, acknowledged handoff, history and recovery |
| Scan to me | FR-014–016, FR-020–022 | Recipient verification, scan provenance and access checks. Delivery and scanning target February 4, ahead of February 18 feature freeze. |

Release documentation covers administration and conversion, installer pairing, and integration delivery and rotation. Report aggregate measurements during the design-partner trial using the validation guide.

## Design Artifacts

- [Research decisions](research.md)
- [Data model and state transitions](data-model.md)
- [Interface contracts](contracts/interfaces.md)
- [Live validation guide](quickstart.md)
