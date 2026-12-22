# Implementation Plan: Policy Acknowledgements

**Feature ID** — `001-policy-acknowledgements`  
**Checkout** — Detached at `a172a1775`  
**Date** — 2026-12-08  
**Specification** — [Policy Acknowledgements](spec.md)

## Summary

Add round-based document and pack acknowledgements using ordinary document sharing, a signed-out email reader, group-manager attendance, private reporting and durable evidence exports. Use the same lifecycle, version and authorization rules across Outline, email, workers, realtime and assistant actions.

## Technical context

| Area | Choice |
| --- | --- |
| Language and runtime | Strict TypeScript on the repository-supported Node.js 22, 24 or 26 ranges and Yarn 4 |
| Primary dependencies | React, MobX, styled-components, Koa, Sequelize, Bull, Socket.IO, ProseMirror/Y.js and existing CSV parsing |
| Storage | PostgreSQL for authoritative data and delivery claims, Redis for queues and realtime, configured private file storage for temporary ZIPs |
| Testing | Collocated Vitest tests with server PostgreSQL and Redis fixtures, plus responsive and signed-out smoke tests |
| Target platform | Responsive web, cloud Business and Enterprise by rollout stage, and all self-hosted editions |
| Project type | Existing Outline web monorepo |
| Performance goals | Resolve 10,000 distinct recipients with set-based queries, parse at most 2,000 CSV data rows, paginate reports, batch reconciliation and delivery, and bound export concurrency |
| Constraints | One open request per root, one immutable response per assignment and chapter, one reminder per recipient/request/local day, and seven years of response evidence |

## Constitution check

The constitution contains placeholders and defines no ratified gates. Apply the repository guidance for strict typing, ordinary policy checks, validated Koa routes, canonical IDs, transactional writes, after-commit scheduling, collocated tests and repository-native localization. The design passed these checks before research and after Phase 1. The PDF adapter is the only planned runtime addition and its deployment verification is included in the quickstart.

## Project structure

| Area | Repository paths |
| --- | --- |
| Persistence and business logic | `server/models/`, `server/migrations/`, `server/commands/`, `server/policies/` |
| RPC, reader and presentation | `server/routes/api/`, `server/routes/`, `server/presenters/`, `shared/types/` |
| Delivery, evidence and events | `server/services/cron.ts`, `server/queues/tasks/`, `server/queues/processors/`, `server/emails/templates/`, `server/storage/files/` |
| Outline and settings | `app/scenes/Document/`, `app/scenes/Settings/`, `app/stores/`, `app/components/WebsocketProvider.tsx` |
| Assistant | `server/mcp/index.ts`, `server/mcp/tools/`, existing app assistant action registration where applicable |

Keep the feature in the existing app, server and shared packages. Use additive migrations and shared business commands at each entry point.

## Implementation approach

1. **Requests, access and rollout (FR-001–004, FR-015).** Add lifecycle persistence and policy checks, including document editor and admin authorization. Extract the permission-checked read grant from `documents.add_user` without changing existing memberships or granting more access. Use group and user lifecycle events plus periodic repair for eligibility. Track group managers via `GroupUser` permissions. Combine `Team.plan`, entitlements and cloud environment with server-side rollout and an admin preference defaulting to on. Roll out internally, then to design partners on February 18, 2027, and target GA April 6, 2027.
2. **Read and attest (FR-005–006, FR-008, FR-012).** Use shared version-aware confirmation commands for authenticated RPC, signed-out POST and MCP. In the editor, associate the action with the canonical policy view used for the attestation, excluding unsaved collaborative state. Show own status and chapter navigation. Push safe invalidations to currently authorized users through the existing websocket processor. Re-fetch through access-checked presenters. Keep roster data out of reader payloads, socket events and assistant projections.
3. **Invitations and reminders (FR-007).** Produce durable delivery work from committed lifecycle changes. Schedule pre-due, due and weekly slots using the workspace-local calendar. Revalidate feature, assignment, progress and round immediately before delivery. Atomically claim a shared daily reminder key before sending. Retry known pre-send failures under the same claim and treat ambiguous transport outcomes as consumed to avoid duplicate sends. Dispatch settings-controlled inbox and existing chat notifications independently of required emails.
4. **Briefings and reporting (FR-009–011).** Scope searches and CSV rows to managed participating groups, or any managed group for Everyone. Validate current eligibility and selected chapter versions during writes. Process bounded chunks and report independent row outcomes. Add private, filtered round and chapter reports, scoped nudges and transactional reask with fresh invitations.
5. **Closure, audit and evidence (FR-013–016).** Close or withdraw atomically, suppress stale work and preserve authorized history. Reuse background export and email patterns for protected downloads. Keep retention references independent of user and document deletion. Add audit events and aggregate telemetry. Use staged pilots to measure completion time, method share, auditor acceptance and design-partner adoption.

## Phase outputs

- Phase 0 — [Research decisions](research.md)
- Phase 1 — [Data model](data-model.md), [Interface contracts](contracts/interfaces.md), [Validation quickstart](quickstart.md)
