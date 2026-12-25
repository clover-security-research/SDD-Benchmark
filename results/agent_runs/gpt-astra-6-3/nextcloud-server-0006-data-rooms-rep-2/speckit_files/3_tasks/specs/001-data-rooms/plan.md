<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Implementation Plan: Data Rooms

**Branch** `001-data-rooms` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [Data Rooms](spec.md)

## Summary

Add a disabled bundled app that overlays an existing Files folder. A single server policy resolves live source rights and room membership before building any projection or releasing bytes. Keep visitor identity separate from account sessions. Use one ordered index for browsing, citations and exports and a durable event log for reporting and delivery.

## Technical Context

- **Language and platform** Nextcloud 36 web app, PHP ^8.3, TypeScript, Vue 3.5, @nextcloud/vue, Vite and localized templates.
- **Dependencies** OCP AppFramework, Files, Settings, mail, Activity, audit events, HTTP client, background jobs and isolated rendering described in [research](research.md).
- **Storage** Portable IDBConnection migrations and query builders, private IAppData for disposable derivatives. Source files remain in place.
- **Testing** PHPUnit 11.5+, SQLite and PostgreSQL integration including independent concurrent connections, Vitest and Vue Testing Library, live browser validation.
- **Targets** Draft under two minutes per folder type. First readable page p95 below two seconds over 100 opens by 40 visitors on 300 pages. Default 50 groups × 25 seats. No cross-group disclosures or successful revoked actions.
- **Scope** All three priorities for 4 February 2027 partners and 18 February freeze. Preserve spec exclusions and independent public sharing.

## Constitution Check

Before research, pass. The constitution contains unratified placeholders and imposes no additional gates. AGENTS.md requires scoped changes, SPDX, server authorization, tests and human live verification. This planning step changes only feature documents.

After design, pass for planning. Each interface maps to a policy and a validation scenario. Implementation must include behavioral tests for changed logic, build/autoloaderchecker.sh for new PHP, registry and license review for dependencies, and contributor live checks before submission. Recommend a maintainer discussion ticket before implementation and focused reviews along the boundaries below.

## Project Structure

### Documentation (this feature)

```text
specs/001-data-rooms/
  spec.md
  plan.md
  research.md
  data-model.md
  contracts/http.md
  contracts/events.md
  quickstart.md
```

### Source Code (repository root, proposed)

```text
core/shipped.json
vite.config.ts
apps/data_rooms/
  appinfo/info.xml
  lib/{AppInfo,Settings,Controller,Db,Migration,Service,Listener,BackgroundJob,Activity}/
  templates/
  src/{components,services,views}/
  tests/{Unit,Integration}/
  src/components/*.spec.ts
```

Use attribute routes and constructor injection. Register Files action, settings, authenticated dashboard and public shell as distinct assets. Keep shared policy and projection services inside the app. No core Files schema changes.

## Implementation sequence and review boundaries

1. **Foundation and lifecycle (US1/5, FR-001–006)** Register the app and delegated section, migrations and audit writer. Resolve source identity, serialize overlap checks and implement ownership and timed state transitions per [model](data-model.md). Test aliases, competing creates, clock boundaries, transfer and deletion before exposing creation.
2. **Identity and policy (US2/3, FR-007–013)** Build membership transactions, mail, code verification, NDA gates and scoped principals. Bind Participants and My team to the same mutations. Test simultaneous seat claims and all role transitions through [HTTP contracts](contracts/http.md).
3. **Disclosure (US2, FR-014–018)** Connect Files change listeners and live reconciliation to ordered projections. Reuse them in preview, search and export. Integrate private conversion and viewer, verify stamped output and measure latency early. Keep visitor routes unavailable until audit and policy checks pass.
4. **Evidence (US4, FR-019–023)** Wire [event contracts](contracts/events.md) into all preceding operations, activity feed, CSV, delivery worker and instance metrics. Validate outage recovery and historical attribution. Run the complete [quickstart](quickstart.md) before rollout.

## Complexity Tracking

No constitutional exceptions. The isolated renderer and delivery queue address document fidelity and independent failure recovery.
