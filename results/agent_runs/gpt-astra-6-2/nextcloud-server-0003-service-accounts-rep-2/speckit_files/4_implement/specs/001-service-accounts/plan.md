<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Implementation Plan: Service Accounts

**Feature** `001-service-accounts` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Keep each service account's existing Nextcloud UID as the owner of files and shares. Core authentication enforces noninteractive access and credential lifecycle across DAV and OCS. The Settings app exposes delegated administration and personal management, while Files and Sharing use the same account and recipient services. All tenancies in this design are local to the instance.

## Technical context

| Area | Design target |
| --- | --- |
| Platform | Nextcloud 36 dev, PHP ^8.3, existing AppFramework/OCS controllers, Symfony Console, Vue 3 and TypeScript. Use checkout-managed dependencies. |
| Storage | Core schema migrations and DBAL query builder for relational state. Native user, group, share and auth-token records remain authoritative. Use the Files node API for content and typed configuration for policy. |
| Scale and latency | Pair one device in under one minute, handle 50 devices behind one address and recover 140 due rotations during the 24-hour window. Page inventories, index due jobs, use bounded worker batches, and never hold a DB lock over network I/O. |
| Verification | PHPUnit with SQLite and PostgreSQL, Vitest for settings/pickers, Behat under `build/integration`, and live DAV, browser, SMTP and HTTPS receiver exercises. Include migration from 35 and clean install. |
| Delivery | January 14 beta for ownership, credentials and pairing. February 4 for handover and Scan to me. February 18 freeze after cross-client and design-partner validation. |

## Constitution check

Before research, inspection of `.specify/memory/constitution.md` found an unratified template with no operative principles. Repository gates apply. After design, the proposed changes fit core and bundled apps, reuse existing libraries, specify authorization before each guarded operation, and assign tests and live validation to each behavior. No exception is needed. Before implementation, discuss the multi-subsystem design in a maintainer ticket. Split review at the boundaries below and coordinate public interface changes across the dependent slices.

## Project structure

| Repository location | Responsibility |
| --- | --- |
| `lib/private/Authentication/Token/`, `lib/private/User/`, `core/Controller/` | Native admission, interactive/reset guards, Login Flow v2, self-rotation and cache invalidation. Core owns lifecycle services and versioned `core/Migrations/`. |
| `core/Command/`, `apps/settings/lib/`, `apps/settings/src/` | Admin CLI, settings registration/delegation, controllers, notifications, activity integration, admin Accounts and personal manager screens. |
| `apps/provisioning_api/`, `lib/private/Collaboration/Collaborators/`, `apps/files_sharing/` | Filter service accounts before pagination, enrich native user share results, list direct folder shares. |
| `apps/files/`, `apps/dav/`, `apps/admin_audit/` | Recipient folder/settings and scan operations, native device file access, structured audit listener integration. |
| `tests/`, bundled app test directories, `build/integration/` | Unit and component tests, cross-database concurrency, end-to-end acceptance and backward compatibility. |

Phase 0 decisions are in [research.md](research.md). Phase 1 includes the [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [validation guide](quickstart.md).

## Integration and release sequence

1. **Ownership and policy (FR-01, 03, 04, 20–23).** Establish account marker, typed policy, delegation and lifecycle first. Use the settings section's authorized-admin attribute for delegate actions. Use a separate account-aware policy service for manager actions. Route UI and CLI conversion through one service. Query direct user-type incoming folder shares via the share manager. Write native group membership through the group manager only after checking target authority. Track deleted principals and group changes. Retain direct shares when group access changes.
2. **Credentials (FR-02, 05–08, 23).** Extend native admission and session restoration. Guard both completion paths in LoginFlowV2Service, browser login, lost-password completion, alternate password setters and token minting. Recheck lifecycle on cache hits. Adopt permanent tokens without reissuing them and preserve access beyond periodic backend-password revalidation. Test service DAV/OCS login alongside interactive rejection and ordinary user regression cases. Send seven-day expiry and review reminders with deduplication and separate review confirmation.
3. **Pairing (FR-09–11).** Add one active code per account, atomic slot allocation, code-local failure accounting and printable one-time setup sheet. Use secure random generation and existing secret verification facilities. Exercise concurrent correct and incorrect requests, same-address installs, replacement, expiry and disablement before releasing to warehouse and copier partners.
4. **Delivery (FR-12–15).** Add approved endpoint registration, immediate test and paged diagnostic history. Use indexed timed work and bounded leases. Record an attempt before sending and finalize or mark interrupted after lease recovery. Retry a single stable generation through the approved client. Commit terminal transitions with generation checks. Verify cutoffs with a controlled clock, including when cron is late. Preserve independent account-review suspension throughout rotation.
5. **Scanning (FR-16–19).** Add private profile field, recipient-owned folder preference and device-session endpoints. Resolve the live folder through the recipient's user root. Recheck scope and membership, guard thumbnails and downloads, and invalidate an earlier session when the copier changes user. Use native storage locking, quota and preview services. On failed first delivery clean up only empty folders created by that request. Publish Activity for the recipient with sending account attribution.
6. **Activity, audit, operations and guidance (FR-24–26, SC-06).** Emit typed committed events from each slice. Publish account/manager Activity for token changes, rotation, pairing, exhaustion, membership, destination, terminal delivery failure and disablement. Notify managers of assignments, code exhaustion and terminal failures, and send both in-app and email expiry reminders. Audit creation, conversion, deletion, disablement, manager/membership and destination changes, issuance/revocation and both pairing outcomes with actor and target UID. Project metrics through native OpenMetrics exporters. Report exact token counts in authorized account inventories and aggregate origin, median first-pair delay, acknowledged/terminal delivery fraction, automatic/completed rotation fraction, daily scan deliveries and print retrievals. Exclude tests from success rates. Supply administrator policy/conversion guidance, printable site instructions, and integration examples covering retry, self-rotation and recovery.

## Post-design verification

Exercise successful and denied actions at the API as well as in the UI. Unit tests cover state transitions and deadline boundaries with injected time. Database integration tests race pairing, revocation, destination updates and worker acknowledgements across independent connections. UI tests cover Accounts filtering, scope defaults, secret display, owner switching and public/embedded picker consumers wherever native sharee results appear. Run the autoloader checker for added PHP files and regenerate affected OCS/OpenAPI definitions using repository tooling. The [quickstart](quickstart.md) defines the live release checks and measurable outcomes.
