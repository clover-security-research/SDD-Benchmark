# Implementation Plan — Directory Sync (SCIM 2.0)

**Feature branch** — `001-directory-sync` (Spec Kit identifier, detached HEAD at `a172a1775`)  
**Date** — 2026-12-09  
**Specification** — [Directory Sync](spec.md)

## Summary

Add a workspace-scoped SCIM 2.0 provider surface, Directory Sync settings and delegation, and transactional provisioning against Outline’s existing users, groups and roles. Use explicitly approved identity links for cross-workspace profile and activity changes. Enforce suspension across browser, collaboration, API keys and OAuth, and support single-use onboarding and email-change links.

## Technical Context

| Area | Design |
| --- | --- |
| Language and runtime | Strict TypeScript using the Node engine ranges and Yarn 4 declared in `package.json` |
| Dependencies | Koa, Sequelize, PostgreSQL, Redis/Bull, React, MobX, styled-components and Hocuspocus. Use existing validation and infrastructure. |
| Project and platform | Existing Outline monorepo, cloud and self-hosted web/worker/collaboration services |
| Storage | PostgreSQL is authoritative for identity, authorization, and committed reads. Redis supports rate limiting, queues and cross-node notifications. |
| Testing | Collocated Vitest API, model, command and worker tests with PostgreSQL and Redis, plus browser acceptance and provider sandbox tests. |
| Performance | 50 requests per second per connection, 25 requests per second supported burst at 9,000 users, 100-record pages and 1,000 group membership changes per write. Connection test visible within one second. Suspension median under five seconds and p99 under 60 seconds, with all four access channels closed within 60 seconds in acceptance. Mapping edits converge within one minute. |
| Constraints | No secrets in persisted diagnostics. One-hour token overlap, seven-day single-use links and 30-day diagnostic availability. Every mutation is scoped and atomic. Profile and activity fan-out requires dual approval and explicit account association. |
| Scope | Inbound user and group provisioning, connection settings, delegation, links, access revocation, invitations and diagnostics for four provider presets. |

## Constitution Check

Pre-research check passed. `.specify/memory/constitution.md` contains the unfilled template. The supplied AGENTS.md instructions govern repo conventions, and the explicitly requested Spec Kit artifacts are the Markdown deliverables for this step.

Post-design check passed. The design uses current models, policy checks and queue infrastructure, with new storage for directory-specific facts. It preserves transaction boundaries, role and tenant isolation, collocated tests, and post-commit scheduling for optional work. No constitution exceptions were identified.

## Project Structure

| Path | Responsibility |
| --- | --- |
| `server/routes/` | Mount SCIM separately from RPC and browser authentication. Keep discovery, request normalization, response projection and SCIM errors in the dedicated router. |
| `server/routes/api/`, `server/policies/`, `server/presenters/` | APP-authenticated settings, directory manager policy, link approvals, log/export and managed indicators. |
| `server/commands/`, `server/models/`, `server/migrations/` | Provisioning, transactional membership and role reconciliation, durable connections and identity state, indexes and constraints. |
| `server/middlewares/`, `server/collaboration/`, `server/emails/`, `server/queues/` | Access enforcement, one-time sign-in, notifications, photo handling, diagnostics retention and deadline-bound work. |
| `app/scenes/Settings/`, `app/stores/`, `app/models/`, `shared/` | Authentication, Members, Groups and Profile settings with policy-aware controls and shared types. |
| `specs/001-directory-sync/` | [Research](research.md), [data model](data-model.md), [provider contract](contracts/scim.md), [management contract](contracts/management.md), and [quickstart](quickstart.md). |

## Delivery Sequence

1. Establish connection, credentials, eligibility, delegation and the SCIM router boundary. Validate discovery and attributable errors before accepting provider writes (FR-001–004, FR-013–016).
2. Implement identity matching, explicit links, transactional user/profile operations and committed response projection. Add suspension and credential revocation across services and single-use sign-in (FR-005–008, FR-011–012, FR-015).
3. Add groups, atomic membership deltas and role calculation, including source and target admin safeguards. Reconcile configuration edits with versioned work (FR-009–010).
4. Expose setup, status, management, managed field indicators and diagnostics. Verify each provider and run isolation, race, deadline and scale acceptance before enabling rollout (FR-003–004, FR-006, FR-014–017, SC-001–004). Track eligible-workspace adoption and offboarding support trends after GA (SC-005).
