<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Implementation Plan for Service Accounts

**Feature branch identifier** `001-service-accounts` · detached checkout at `f8338cb584e`  
**Date** 2026-12-09 · **Input** [Feature specification](spec.md)

## Summary

Add machine identities to Nextcloud user management while preserving native UID-based storage, sharing and groups. Extend existing client tokens with governed expiry, pairing and rotation. Add administrator-approved delivery and a recipient-verified Scan to me workflow on top of Nextcloud Files.

## Technical Context

| Area | Design |
| --- | --- |
| Language and platform | Repository PHP ^8.3, Vue 3 and TypeScript. Bundled Nextcloud Server feature targeting Nextcloud 36. |
| Dependencies | Nextcloud AppFramework/OCS, Symfony Console, existing token and DAV scope enforcement, Files/share APIs, BackgroundJob, HTTP client, notifications, mail, Activity and admin audit. |
| Storage | Existing database abstraction and portable migrations, native user data and Files storage. No added dependencies. |
| Testing | PHPUnit behavior and migration tests, Vitest UI tests, DAV/OCS integration tests, live acceptance on SQLite and PostgreSQL with multi-worker concurrency on PostgreSQL. |
| Performance and scale | Verify a 50-device shared-site batch and sub-minute enrollment target in the spec. Keep history paginated, recent scan results capped at five, cron batches bounded and DB due-work reads indexed. |
| Constraints | Keep existing user/client behavior compatible. Enforce request-time availability and permissions, authenticated approval for recipients, and endpoint approval before any secret transmission. |

## Constitution Check

The constitution file remains an unratified template and defines no operative gates. Repository contribution rules govern this design. Before research, the scope and artifact types passed the planning gate. After design, the plan retains the existing frameworks and calls for server-side permission checks before side effects, tests for each changed behavior, live validation across reachable surfaces, autoloader checks for new PHP files, and standard license and disclosure requirements. No exception is required.

## Project Structure

| Path | Responsibility |
| --- | --- |
| `lib/private/User/`, `lib/private/Authentication/Token/`, `core/Controller/` | Identity lifecycle, token and interaction enforcement, existing credential rotation route, session retirement. |
| Proposed `lib/private/ServiceAccount/`, existing `core/Migrations/`, `core/Command/` | Policy, service metadata, durable jobs and lifecycle services, schema, conversion and statistics commands. |
| `apps/settings/lib/`, `apps/settings/src/sections/account-management/` | Admin and delegated admin management, manager personal settings, badge settings and credential inventory. |
| `apps/files_sharing/lib/Controller/ShareesAPIController.php`, sharing UI consumers | Add authorized service-account discovery and consistent badge rendering across supported contexts. |
| `apps/dav/lib/Connector/Sabre/`, `apps/files/lib/`, `apps/files/src/` | Existing file access, scan delivery and preference integration. |
| `apps/admin_audit/`, settings Activity providers and notification components | Secret-free lifecycle events and reminders. |
| `tests/`, bundled app tests and colocated frontend specs | Behavior, interoperability, compatibility and UI coverage. |
| `specs/001-service-accounts/` | This plan, [research](research.md), [data model](data-model.md), [contracts](contracts/interfaces.md) and [quickstart](quickstart.md). |

Core owns identity and credential enforcement regardless of management UI state. Settings and Files own the user-facing controls, and the transports call shared authorization and lifecycle services.

## Implementation sequence

| Review slice | Scope and acceptance |
| --- | --- |
| Identity and administration | Core policy, schema, native identity, effective manager authorization, account screens, Sharees discovery and group policy. Validate FR-001–004, FR-020–022. |
| Credentials, conversion and pairing | Governed client authentication, TTL and reminders, lifecycle, conversion with in-place app-password preservation, and transactional enrollment. Validate FR-005–011, FR-023 and SC-001–003, SC-006. |
| Scheduled delivery | Approval, destination management, sample delivery, staged rotation, retries and attempt history. Validate FR-012–015 and SC-004. |
| Scan to me | Human browser verification, private badge management, folder preference, upload, previews and reprint. Validate FR-016–019 and SC-005. |
| Release acceptance | Verify Activity and admin audit with each slice, check aggregate definitions and produce administrator, installer and integration guides. Validate FR-024–025 and run the full quickstart. |

Seek maintainer design discussion before implementation. Review the slices independently, with shared identity and credential foundations landing before delivery and scan. Preserve the two beta milestones in the specification.

## Complexity Tracking

No constitution exceptions.
