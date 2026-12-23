# Implementation Plan: Directory Sync (SCIM 2.0 Provisioning)

**Branch**: `001-directory-sync` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-directory-sync/spec.md`

## Summary

Add a workspace-scoped SCIM 2.0 service for identity-provider provisioning, backed by new directory connection, identity, group, manager, and diagnostic records. Keep SCIM bearer authentication and protocol handling outside the signed-in Outline RPC API; route normalized User and Group operations through transactional commands that reuse Outline account, group, suspension, mail, queue, and authorization behavior. Add focused directory management screens and admin APIs for configuration, role mapping, manager access, and diagnostics. Track interactive access revocation separately from the 14-day API-key and connected-application handover.

## Technical Context

**Language/Version**: TypeScript on the repository's Node.js runtime; React/TypeScript for the web client.

**Primary Dependencies**: Koa and `@koa/router`; Sequelize with `sequelize-typescript`; PostgreSQL; Redis and the existing Bull queue infrastructure; React, MobX, and styled-components.

**Storage**: PostgreSQL models and migrations under `server/models/` and `server/migrations/`; Redis for existing session/cache/queue infrastructure. Store only hashes of SCIM and welcome credentials.

**Testing**: Vitest. Add collocated server tests for protocol routes, commands, authorization, models, queue/email behavior, and feature-gated settings; add app tests for the settings and managed-member UI. Use existing server test support and factories.

**Target Platform**: Outline cloud workspaces on Business and Enterprise when rollout/plan gates permit; self-hosted installations when the feature is enabled by default or explicitly hidden by configuration.

**Project Type**: Full-stack web application with Koa server, React client, shared TypeScript types, PostgreSQL, and Redis.

**Performance Goals**: Sustain repeated lookups and paginated imports for 9,000 in-scope people at approximately 3.75 requests per second; apply deactivation in under 5 seconds median and under 60 seconds at p99; finish role recalculation within one minute.

**Constraints**: Provisioning must be idempotent and scoped to the credential's workspace; account matching is case-insensitive and connection-local before company-domain fallback; password attributes are discarded; all request/response diagnostics redact bearer credentials, passwords, and equivalent secrets; pagination is bounded; only profile and active status propagate to same-email accounts in workspaces joined through shared allowed domains.

**Scale/Scope**: One active directory connection per workspace, up to 9,000 in-scope people per directory, associated groups and memberships, 30-day request diagnostics, and 14-day integration credential handover.

## Constitution Check

The repository constitution at `.specify/memory/constitution.md` is the uncustomized Spec Kit placeholder and defines no ratified project gates. The implementation follows the repository's `AGENTS.md` constraints: TypeScript strictness, Sequelize models and migrations, thin routes with command-level business logic, policy-based authorization, transaction use for multi-model operations, queue scheduling after commit, provider-specific data isolation, validation, secret redaction, and focused Vitest coverage.

**Pre-design gate**: Pass. The chosen architecture uses existing server, app, shared, and queue layers; the new persistent entities and public SCIM interface are required by the specification. No constitution-defined violation or unresolved technical clarification remains.

## Project Structure

### Documentation (this feature)

```text
specs/001-directory-sync/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── scim.yaml
```

### Source Code (repository root)

```text
server/
├── models/                 # DirectoryConnection, DirectoryUser, DirectoryGroup,
│                           # DirectoryGroupUser, DirectoryRoleRule, DirectoryManager,
│                           # DirectoryProvisioningRecord
├── migrations/             # Directory persistence, uniqueness constraints, indexes
├── routes/scim/            # Public SCIM router, schemas, SCIM error/list presenters
├── routes/api/directory/   # Signed-in connection, rule, manager, and log actions
├── commands/               # Provisioning, group sync, role recalculation,
│                           # cross-workspace propagation, credential lifecycle
├── policies/               # Directory manager capability and admin-only enable/disable
├── middlewares/            # Workspace-scoped SCIM bearer authentication and redaction
├── queues/tasks/           # Recalculation, log retention, handover notices/revocation
└── emails/templates/       # Welcome, email-change, and handover notifications
app/
├── scenes/Settings/        # Directory connection, mappings, managers, sync log screens
├── actions/definitions/    # Typed directory management requests
├── models/                 # Directory connection and diagnostic client models
└── stores/                 # Directory settings and log state
shared/
├── types/                  # Directory configuration and presenter types
└── validations.ts          # Shared role, mapping, and configuration constraints
```

**Structure Decision**: Extend the existing full-stack Outline application. Add the SCIM protocol as a dedicated Koa router mounted in the server's HTTP routing layer before the frontend catch-all and outside `server/routes/api/index.ts`, whose middleware is for authenticated Outline API requests. Keep administrative settings in the existing signed-in `/api/` action conventions, and keep domain logic in commands and Sequelize models. Reuse existing `Group`, `GroupUser`, `User`, `ApiKey`, `OAuthAuthentication`, `IntegrationAuthentication`, `TeamDomain`, policy, and queue infrastructure where behavior already matches.

## Complexity Tracking

No constitution-defined violations require justification.

## Design Decisions

- Treat RFC 7643 and RFC 7644 as the wire contract. Implement only the advertised filter forms, validate filter syntax before database access, and use SCIM `PUT` replacement, `PATCH`, list pagination, standard discovery, and SCIM error responses.
- Keep external directory identity links distinct from `User` and `Group` records. This gives every identity and group an external ID unique within a connection, preserves a last-known membership snapshot for reactivation, and avoids interpreting existing authentication-provider group records as SCIM state.
- Store current and previous SCIM credential hashes on the connection; the previous hash has an explicit one-hour expiry. Return the generated plaintext only in the rotate response and clear both hashes when the connection is disabled.
- Perform each SCIM mutation and its managed identity/group state update in a database transaction. Use unique constraints for connection/external ID and idempotent upsert logic to make provider retries safe. Schedule follow-up work through `afterCommit` and make queue failures non-fatal to committed provisioning.
- Keep role source explicit: directory-supplied role, then highest matching group rule, then configured default. Persist a mapping rule per directory group, and recalculate the affected managed users in bounded background batches after mapping changes.
- Use a distinct directory-manager grant scoped to a workspace. Authorization checks for settings, credential rotation, mappings, and log access must not change the grant holder's workspace role; only workspace admins can enable/disable the feature or grant/revoke managers.
- Suspend a directory-managed account to revoke sessions and collaboration access, without deleting its content. Preserve integration handover with a credential-level `handoverUntil` or equivalent validity field and narrowly allow those existing API/OAuth credentials through the suspended-user check until 14 days after deactivation; interactive session credentials remain rejected immediately. Revoke the integration credential at expiry.
- Identify same-person workspace records by normalized pre-change email plus matching shared allowed domains. Apply profile and active-status changes across that set; keep role and group updates in the connected workspace only.
- Persist diagnostics after redaction at the request boundary. Index connection/time, status, method/resource, normalized email, and external ID for filtered lookup; delete records older than 30 days with a scheduled task.
- Enforce cloud rollout and plan availability in server-side feature checks as well as settings visibility. Default self-hosted availability on, with an instance-level hide option.

## Post-design Constitution Check

Pass. The design uses separate protocol and management authorization paths, new normalized persistence for directory-owned identities, indexes for the required import scale, post-commit background work, and explicit credential redaction and expiry. It adds no alternate framework or broad privilege grant. No unresolved clarifications remain.
