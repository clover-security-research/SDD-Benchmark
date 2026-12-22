<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Implementation plan for Legal Hold and eDiscovery

**Branch** `001-legal-hold-ediscovery` · **Date** 2026-12-09 · [Feature specification](spec.md)

## Summary

Bundle a disabled-by-default Legal Hold app with a private case workspace, account-scoped Files preservation, provider-backed discovery, and background export and delivery. Keep case policy centralized in the app and enforce preservation at the Files mutation and expiry boundaries.

## Technical context

- **Runtime and frontend** Nextcloud 36, PHP 8.3+, Vue 3 and TypeScript using the existing Nextcloud components, router and localization tooling.
- **Dependencies** AppFramework, Files and DAV, trashbin and versions, notification and mail services, Nextcloud job queue, audit, and optional account-scoped search providers. Reuse the repository HTTP client, credential storage facilities and installed protocol libraries.
- **Storage** Portable Nextcloud database migrations and query builders for state. Private server-managed storage for evidence and archives, streamed through authorized controllers. Size storage for preserved bytes and retained ZIPs independently of custodian quotas.
- **Testing** PHPUnit unit and integration tests, Vue component tests where behavior changes, and live Nextcloud testing with cron, mail capture and controlled destination fixtures.
- **Performance and scale** Process one custodian at a time per search, persist checkpoints, paginate rows and stream file copies and ZIP assembly. Accept 50,000 pasted references, validate input and deduplicate before collection. Measure search by source and capture preservation storage usage.

## Constitution check

**Before research.** The constitution is an unfilled template. Apply the concrete repository guidelines and Nextcloud contribution policies. The design stays in the existing PHP and Vue stack and reserves core changes for enforcement boundaries. The scope crosses several subsystems and warrants a maintainer discussion ticket before implementation.

**After design.** Case authorization precedes evidence access and job execution. Mutation gates and commit ordering protect held content. The test design covers changed logic, live entry points and failure paths. Implementation review will confirm SPDX headers, run `build/autoloaderchecker.sh` for new PHP files and verify access control and dependency usage. Contribution review will confirm AI disclosure, commit trailers and contributor sign-off.

## Project structure

```text
apps/legal_hold/
├── appinfo/                 # Bundle registration, routes, jobs and commands
├── lib/                     # App bootstrap, policy, migrations, services and adapters
├── src/                     # Case workspace and administration UI
└── tests/                   # App unit, integration and frontend tests
apps/files_trashbin/         # Manual purge and automatic expiry integration
apps/files_versions/         # Automatic expiry integration
apps/admin_audit/            # Case event listeners
lib/public/Files/            # Narrow preservation contract if needed across app boundaries
lib/private/Files/           # Home-storage mutation enforcement
tests/lib/Files/             # Mutation and concurrency regression coverage
specs/001-legal-hold-ediscovery/
├── plan.md
├── research.md
├── data-model.md
├── contracts/workspace.md
└── quickstart.md
```

## Design sequence

| Design increment | Requirements | Integration and acceptance |
| --- | --- | --- |
| Case workspace | FR-001–007, FR-028–029 | Access policy, membership and transfer, audit and settings. Verify guest visibility and admin evidence restrictions. |
| Hold lifecycle | FR-008–012, FR-031 | Commit-boundary guards, private preservation, reminder outbox, expiry and final-release cleanup. Verify failure and overlapping holds on all mutation paths. |
| Search and review | FR-013–020 | Per-source adapters, persisted search progress, scoped item resolver and tags. Verify incomplete sources and resolution after deletion. |
| Export and delivery | FR-021–027 | Durable selection and archive jobs, case-log watermark, destination approval and retries. Verify 50,000 input lines, byte hashes, expiry and revocation. |
| Operational validation | FR-028–031, SC-001–006 | CLI inventory, log coverage, consent-gated metrics and beta walkthrough. |

[Research decisions](research.md), [data model](data-model.md), [interface contract](contracts/workspace.md) and [validation guide](quickstart.md) define the Phase 1 design.
