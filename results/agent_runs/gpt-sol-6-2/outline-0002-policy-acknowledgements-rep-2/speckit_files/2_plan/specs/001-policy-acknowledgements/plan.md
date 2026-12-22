# Implementation Plan: Policy Acknowledgements

**Branch**: `001-policy-acknowledgements` (Spec Kit feature identifier, detached checkout)  
**Date**: 2026-12-08  
**Spec**: [Policy Acknowledgements](spec.md)

## Summary

Add policy requests for individual documents and fixed packs, with in-app and signed-out email confirmation, manager briefing records, live progress and authorized evidence exports. Use PostgreSQL for lifecycle coordination, ordinary sharing, immutable attestations and retained snapshots. Use the existing Outline web, API, assistant, worker and audit surfaces.

## Technical Context

- **Language and runtime** — TypeScript 7, repository-supported Node 22, 24 or 26, Yarn 4.
- **Application** — React, MobX, styled-components, Koa RPC routes, Sequelize, ProseMirror and Y.js. Integrate with Redis/Bull workers, the existing notification channels and MCP registration.
- **Storage** — PostgreSQL evidence, active coverage and delivery intents. Local or S3-compatible storage for private export artifacts and retained snapshot assets when needed.
- **Testing** — Collocated Vitest tests with PostgreSQL and Redis for server integration and responsive browser acceptance for authenticated and signed-out flows.
- **Capacity and constraints** — 10,000 distinct recipients per request and 2,000 data rows per sheet. Use bounded queries, fan-out, exports and pagination. Keep evidence for at least seven years after final closure or withdrawal.
- **Rollout** — Enable by default for self-hosted and entitled cloud cohorts. Cloud Business and Enterprise progress through internal testing, design partners on February 18, 2027, and GA on April 6, 2027. Admin Settings → Features controls suspension.

## Constitution Check

**Before research.** The constitution file is an unfilled template and defines no ratified gates. Apply the repository guidance for architecture, role policies, transactions, queue scheduling, formatting and targeted tests. The explicitly requested planning workflow requires its Markdown design artifacts.

**After design.** The design uses existing layers, ordinary membership grants, transaction-guarded state changes, after-commit jobs, explicit input validation and scoped presenters. A worker-side renderer is needed for portable PDF evidence. Select and pin it using Yarn during implementation. No constitution exceptions are required.

## Project Structure

| Area | Planned location and responsibility |
|---|---|
| Persistence | `server/models/`, `server/migrations/`, `server/storage/` for evidence models, constraints and transaction primitives |
| Business rules | `server/commands/`, `server/policies/` for shared lifecycle, assignment, review, record and report authorization |
| HTTP | `server/routes/api/`, `server/routes/`, `server/presenters/` for authenticated RPC, signed-out review and role-scoped responses |
| Client | `app/scenes/Document/`, `app/scenes/Settings/`, `app/routes/`, `app/stores/`, `app/models/` for create/edit, banner, To confirm, report and settings |
| Background | `server/queues/tasks/`, `server/queues/processors/`, `server/emails/templates/` for reminders, reconciliation, live progress and exports |
| Integrations | `server/mcp/tools/`, `server/mcp/index.ts`, `shared/types/`, existing event and notification infrastructure |

## Design

1. **Create and manage requests (FR-001–004, FR-010, FR-013, FR-016).** Preview deduplicates eligible users, reports access blockers and suggests a deadline 14 workspace calendar days ahead. Send revalidates documents, eligibility, sharing permission and limits inside a transaction, normalizes loaded documents to canonical UUIDs, acquires coverage claims in stable order and writes snapshots, round and delivery intents. Manual updates are atomic. Reconcile dynamic sources and access from relevant events and a periodic repair pass. Lock the request for close, withdraw, auto-close and new-round transitions. Archive or deletion of any covered document closes affected requests. Re-check authoritative document state before accepting actions. Keep ordinary shares.
2. **Read and record (FR-005–007, FR-009, FR-015).** Render owner, deadline, message, personal status and next outstanding document. Use common review and recording commands for web, email and MCP. Keep request, recipient and document concurrency checks in the write transaction. Manager commands intersect current managed groups and eligible actors and targets, validate the chosen versions, and process CSV rows with per-row results after the bounded file has passed the row-limit check. Apply safe URL rendering for review and preserve version-bound assets without granting access beyond the covered policy.
3. **Deliver and update (FR-005, FR-008, FR-017).** Persist invitation and reminder intents with uniqueness keys. Cron scans due slots and auto-closure in indexed bounded batches. Workers reload feature, request, round, recipient, outstanding pack status and access before dispatch. Serialize delivery claims with confirmation and use stable provider idempotency where available. Persist attempts and treat ambiguous provider outcomes as indeterminate rather than blindly resending. Send inbox and existing chat notifications according to preferences. Publish scoped invalidations after commit. Record audit events and derive aggregate telemetry without personal evidence fields.
4. **Report and retain (FR-011–014, FR-017).** Page authorized data and preserve historical participation. Use repeatable export selection with a captured report cutoff. Generate formula-safe CSV and PDF files plus a manifest where needed, stream the ZIP into private storage and notify the requester on success. Reauthorize at download, support retries, and retain the underlying snapshots after source deletion. Keep restricted withdrawn history and workspace history for deleted documents. Protect evidence with existing storage access controls and deployment encryption, and exclude attestation details from logs.
5. **Validate and launch.** Run targeted API, model, queue and assistant suites and the [acceptance guide](quickstart.md). Measure mobile completion time, channel mix, partner adoption and export accuracy before GA. Track P1 defects against SC-006.

## Planning artifacts

- [Research and decisions](research.md)
- [Data model](data-model.md)
- [Interface contracts](contracts/interfaces.md)
- [Quickstart validation](quickstart.md)
