<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# Implementation Plan for Offboarding and Handover

**Feature branch identifier** `001-offboarding-handover` (Spec Kit, detached checkout)  
**Date** 2026-12-09 · **Input** [Feature specification](spec.md)

## Summary

Add a default-enabled bundled offboarding app for Nextcloud 36. Its domain service owns scheduling, authorization, recovery, reports and HR ingestion. Accounts and Files expose the workflow through existing Nextcloud interfaces, with a filtered, read-only Files mount for handover. Cutoff uses durable step and item checkpoints across account, Files, sharing and group operations.

## Technical Context

| Area | Choice |
|---|---|
| Language and runtime | PHP 8.3+ per root Composer constraints, Vue and TypeScript with the root frontend toolchain, Symfony Console for OCC |
| Dependencies | Nextcloud AppFramework, background jobs, Accounts and group services, Files/DAV and share providers, authentication tokens, notifications, mail, activity, events and the existing out-of-office service |
| Storage | AppFramework mappers and portable migrations via IDBConnection. Use existing Files storage, file cache, trash and version backends for content |
| Testing | PHPUnit via `autotest.sh` on SQLite and PostgreSQL, Vitest, Playwright and live client/DAV verification |
| Platform | Nextcloud 36 server deployments. Existing desktop, mobile and WebDAV clients use server Files interfaces |
| Performance | Target 95% of due cutoffs starting within five minutes on available instances. Use one-minute background job dispatch in validation, indexed due-work queries, chunked execution and streaming ZIP generation |
| Scope | Accounts, personal and delegated settings, Files previews, cutoff and reports, HR HTTP, OCC, audit, activity and opt-in metrics |

## Constitution Check

**Before research** — The constitution file is an unfilled template and supplies no enforceable project-specific gates. Apply the repository's contribution requirements, with a focused design, tests for changed behavior, access checks before operations and Nextcloud-native integration.

**After design** — Pass. The design uses existing service boundaries and portable storage. The contracts and quickstart cover permission checks, race conditions, Files privacy and client entry points, cutoff recovery and connector isolation. Runtime changes require automated coverage and live contributor validation before submission. New PHP files require the autoloader checker. Publish AI disclosure and the required commit trailer on contribution, with DCO sign-off supplied by the human contributor. See the [AI policy](https://github.com/nextcloud/.github/blob/master/AI_POLICY.md) and [contribution guidelines](https://github.com/nextcloud/.github/blob/master/CONTRIBUTING.md).

## Project Structure

```text
specs/001-offboarding-handover/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── nextcloud.md
│   └── hr-v1.md
└── quickstart.md

apps/offboarding/             # Proposed bundled app
├── appinfo/
├── lib/                      # AppFramework, services, DB, migrations, jobs and commands
├── src/                      # My offboarding and delegated administration
└── tests/
apps/settings/                # Accounts controls
apps/files/                   # Native Files actions and sidebar
apps/dav/                     # Preview history and DAV integration
apps/files_sharing/           # Preview-share lifecycle and ownership continuity
apps/files_trashbin/          # Historical privacy and purge
apps/files_versions/          # Historical privacy and transfer
apps/federatedfilesharing/    # Federated outgoing share continuity
apps/sharebymail/             # Mail share continuity
apps/admin_audit/             # Audit subscriptions
lib/public/                   # Lifecycle event types available to subscribing apps
tests/playwright/             # Browser journeys
```

Keep persistence and policy in the bundled app. Integrate feature-specific behavior through small changes to each owning subsystem and the existing default app registration. Group implementation reviews around lifecycle and Accounts, Files privacy and cutoff continuity, and connectors and reporting. Discuss these cross-subsystem interfaces with maintainers before implementation.

## Design phases

- **Phase 0** resolves integration and policy choices in [research.md](research.md).
- **Phase 1** defines the [data model](data-model.md), [Nextcloud surfaces](contracts/nextcloud.md), [HR v1](contracts/hr-v1.md) and [validation guide](quickstart.md).

## Implementation boundaries

| Requirements | Boundary |
|---|---|
| FR-001–005 | Central authorization, open-plan reservation, cutoff scheduler, Accounts and participant notifications |
| FR-006–009 | Virtual preview mount, Files notes and personal marks, history filtering, export and reminder |
| FR-010–012 | Ordered cutoff executor, per-provider continuity, owner consent, privilege approvals and report delivery |
| FR-013–017 | Connector administration, event mapping and receipt ledger, callbacks and polling |
| FR-018–020 | Default registration, delegated settings and OCC, audit/activity/events and opt-in telemetry |

## Complexity Tracking

No constitution exceptions.
