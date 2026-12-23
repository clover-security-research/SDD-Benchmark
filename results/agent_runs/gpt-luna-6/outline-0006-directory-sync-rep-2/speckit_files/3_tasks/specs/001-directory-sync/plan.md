# Implementation Plan: Directory Sync (SCIM 2.0 Provisioning)

**Branch**: `001-directory-sync` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-directory-sync/spec.md`

## Summary

Implement a workspace-scoped SCIM 2.0 service and Directory Sync settings in Outline’s existing TypeScript monorepo. A dedicated Koa router will authenticate bearer tokens, validate SCIM resources and filters, and call transactional commands for user and group provisioning. New Sequelize records will link external identities and groups to Outline records, manage directory permissions and role mappings, track sync logs and welcome links, and support the credential handover period. Existing user suspension and authentication flows will be extended through a distinct directory lifecycle so browser and collaboration access end immediately while API keys and connected app authorizations retain access for 14 days.

## Technical Context

**Language/Version**: TypeScript on Node.js 22.23.5+, 24.22.3+, or 26.13.1+ (per `package.json`).

**Primary Dependencies**: Koa 3, `@koa/router`, Sequelize 6 with `sequelize-typescript`, PostgreSQL, Redis, Bull 4, React, MobX, and Vitest. No additional SCIM runtime dependency is planned; the supported filter subset will use a bounded parser and an explicit attribute allowlist.

**Storage**: PostgreSQL for connection, external identity, group mapping, role mapping, manager assignment, sync log, welcome link, and handover state; Redis for existing queues, session coordination, and short-lived coordination where needed.

**Testing**: Vitest with server tests colocated with routes, commands, models, queue tasks, and UI components. Use focused endpoint, command, model, queue, and app tests.

**Target Platform**: Outline cloud and self-hosted web application, served by the Koa API and background worker.

**Project Type**: TypeScript monorepo web application with React frontend and Koa backend.

**Performance Goals**: Apply deactivation with median latency below 5 seconds and p99 below 60 seconds. Reevaluate role settings for all affected managed users within one minute. Keep paged searches responsive for 9,000 people using indexed workspace-scoped lookups and bounded page sizes.

**Constraints**: One active SCIM connection per workspace; every SCIM operation is isolated to the token’s workspace except the explicitly allowed same-email profile and activation propagation across workspaces linked by an allowed email domain. Never persist or display plaintext connection tokens. Apply group membership replacement atomically. Preserve web/collaboration revocation and the 14-day API/OAuth handover behavior as separate lifecycle actions. Retain visible sync records for 30 days.

**Scale/Scope**: Four named identity providers (Okta, Microsoft Entra ID, JumpCloud, and OneLogin), generic provider labels, 9,000 managed users, workspace-local groups and roles, and linked-workspace profile/activation propagation.

## Constitution Check

The checked-in `.specify/memory/constitution.md` still contains template placeholders and does not define ratified project gates. No constitutional violation is identified. The plan follows the repository instructions and architecture: strict TypeScript, Koa routes with validation and policy checks, Sequelize migrations and transactions, cancan authorization, Bull tasks for background work, React/MobX settings UI, and focused Vitest coverage. Security, transaction, and performance decisions are recorded in [research.md](research.md).

**Gate result**: PASS. Recheck after design: PASS; the design adds focused feature models and commands within existing app/server/shared projects and introduces no new project or external runtime dependency.

## Project Structure

### Documentation (this feature)

```text
specs/001-directory-sync/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── scim-openapi.yaml
└── tasks.md                 # Created by the separate speckit-tasks step
```

### Source Code (repository root)

```text
server/
├── commands/                 # directoryProvisioner, directoryRoleReevaluator,
│                             # directoryDeactivator, directoryCredentialHandover
├── emails/templates/         # DirectoryWelcomeEmail and existing email-change template
├── migrations/               # connection, identities, groups, permissions, logs, links
├── models/                   # DirectoryConnection, DirectoryPerson, DirectoryGroup,
│                             # DirectoryRoleMapping, DirectoryManager,
│                             # DirectorySyncLog, DirectoryWelcomeLink,
│                             # DirectoryHandover
├── policies/                 # narrow directory management abilities
├── queues/tasks/             # role reevaluation, log retention, handover notices/expiry
├── routes/api/
│   ├── directorySync/        # Outline settings and manager APIs (RPC convention)
│   └── scim/                 # SCIM HTTP router, schemas, serializers, filter parser
└── test/                     # existing fixtures and test helpers; feature tests colocated
app/
├── models/                   # directory settings/member state
├── routes/settings.tsx       # settings scene registration
└── scenes/Settings/          # Directory Sync settings, manager and sync-log screens
shared/
└── types/                    # role/provider and presented directory state types
```

**Structure Decision**: Extend the existing `server/`, `app/`, and `shared/` projects. Keep SCIM protocol handling separate from Outline’s RPC-style settings routes. Put cross-model provisioning and lifecycle behavior in commands, persistence in Sequelize models, and scheduled work in existing Bull task patterns. Register narrow settings abilities through the existing cancan policies. No new top-level project is needed.

## Complexity Tracking

No constitution gate violations or additional project layers are introduced.
