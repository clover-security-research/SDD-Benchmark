# Implementation Plan: Directory Sync (SCIM 2.0 Provisioning)

**Branch**: `001-directory-sync` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-directory-sync/spec.md`

## Summary

Add a tenant-scoped SCIM 2.0 service for provisioning users and groups, with a separately authorized Outline settings surface for connection management. Implement it in the existing Koa, Sequelize, PostgreSQL, Redis, Bull, React, and MobX architecture. Store connection credentials as hashes, use transactional user and group upserts, reuse Outline suspension and event flows, add a persisted user title field, and record redacted request history with 30-day retention. Add explicit directory identity, manager, group-link, role-mapping, welcome-link, and credential-handover records. See [research.md](research.md) for protocol and integration decisions.

## Technical Context

**Language/Version**: TypeScript, strict mode; Node.js versions supported by the repository (`>=22.23.5 <23`, `>=24.22.3 <25`, or `>=26.13.1 <27`).

**Primary Dependencies**: Koa 3, `@koa/router`, Sequelize with `sequelize-typescript`, PostgreSQL, Redis, Bull, React, MobX, and Styled Components. No SCIM dependency is present; use a small, constrained SCIM adapter and filter/PATCH parsers rather than adding a broad protocol package.

**Storage**: PostgreSQL for directory connections, identity links, managed groups, manager grants, role mappings, welcome links, credential-handover records, and request logs; Redis for existing event/session invalidation and queue infrastructure.

**Testing**: Vitest. Add collocated model, command, route, task, policy, and component tests following existing server and app test patterns. Validate provider behavior using the SCIM contract scenarios in [quickstart.md](quickstart.md).

**Target Platform**: Outline cloud and self-hosted deployments running the existing Koa API and worker services; responsive React web application.

**Project Type**: Full-stack TypeScript web application in a monorepo.

**Performance Goals**: Support 9,000 assigned people and recurring identity checks with indexed lookups, bounded SCIM pages, and batched background work. Keep deactivation interactive access revocation below 5 seconds median and within 60 seconds at p99. Apply role-mapping changes within one minute. Persist completed request diagnostics so they appear within one second. Sustain at least 25 SCIM requests/second per tenant for Microsoft Entra validation.

**Constraints**: SCIM endpoints must be tenant-scoped and bearer-authenticated. Keep the supported filter grammar explicit; reject unsupported filters without side effects. User create/update/patch and group membership writes must be atomic. Hash bearer tokens, show newly generated or rotated tokens only once, accept the prior token for one hour after rotation, and redact credentials and password fields from logs. Deactivation retains accounts and content; directory disablement revokes provisioning access but preserves current account state. Retain request history for 30 days and integration credentials for the 14-day handover interval. Do not create new Markdown outside `specs/`.

**Scale/Scope**: One active directory connection per workspace; supported launch providers are Okta, Microsoft Entra ID, JumpCloud, and OneLogin. Provision up to 9,000 assigned people per directory. Directory-controlled profile and lifecycle changes may propagate to same-email accounts in workspaces sharing an allowed domain; role and group assignment stays local to the connected workspace.

## Constitution Check

The repository constitution at `.specify/memory/constitution.md` contains only unfilled template placeholders and has no ratified principles or gates. No constitution violations are identified. The plan follows the supplied repository instructions and existing architecture: named TypeScript modules, Sequelize migrations, Koa routes, CanCan policies, Bull tasks, and React/MobX settings UI. Security boundaries, persistence, asynchronous work, and external contracts are represented in the design artifacts.

**Gate before research**: PASS — no ratified constitution gate is present; technical stack and repository constraints are identified.

**Gate after design**: PASS — SCIM is isolated behind bearer authentication; admin permissions remain narrowly scoped; user/group mutations are transactional; credentials and request logs have explicit storage and redaction rules; load and latency requirements have implementation and validation paths.

## Project Structure

### Documentation (this feature)

```text
specs/001-directory-sync/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── scim-v2.openapi.yaml
    └── admin-api.md
```

### Source Code (repository root)

```text
server/
├── models/
│   ├── User.ts                          # title field and directory lifecycle integration
│   ├── DirectoryConnection.ts
│   ├── DirectoryUser.ts
│   ├── DirectoryGroup.ts
│   ├── DirectoryManager.ts
│   ├── DirectoryRoleMapping.ts
│   ├── DirectorySyncLog.ts
│   ├── DirectoryWelcomeLink.ts
│   └── CredentialHandover.ts
├── migrations/                         # Sequelize schema and indexes
├── routes/
│   ├── scim/                            # SCIM 2.0 resources and discovery
│   └── api/directorySync/               # Outline RPC management surface
├── commands/                            # Transactional provision, role, and handover logic
├── policies/                            # Directory manager/admin checks
├── queues/tasks/                        # Role recalculation, retention, and notices
├── utils/                               # SCIM validation, mapping, and log redaction
└── middlewares/authentication.ts        # Integration-token handover checks

app/
└── scenes/Settings/DirectorySync/       # Connection, mappings, managers, and log UI

shared/
└── types/                               # Shared directory DTOs and enums as needed
```

**Structure Decision**: Extend the existing full-stack application in place. SCIM routes live outside `/api/` so protocol responses and token-only authentication do not inherit Outline's user-session RPC behavior. Connection management uses the existing `/api/` RPC route structure and CanCan policies. Persist domain-specific data in Sequelize models and use the worker for work that can be batched or scheduled.

## Complexity Tracking

No constitution violations require justification. The separate SCIM route and directory-specific records are required to isolate an external protocol and keep external identity, permissions, and audit history explicit within the current application architecture.
