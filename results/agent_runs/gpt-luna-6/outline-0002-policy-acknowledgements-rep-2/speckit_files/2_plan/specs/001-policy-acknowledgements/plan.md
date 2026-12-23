# Implementation Plan: Policy Acknowledgements

**Branch**: `001-policy-acknowledgements` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-policy-acknowledgements/spec.md`

## Summary

Implement workspace policy acknowledgement requests as durable, server-authorized workflows attached to published documents. Add Sequelize records and transactional commands for requests, rounds, covered documents, audience membership, immutable responses, and evidence exports; expose them through validated Koa API routes and policies; process notification, reminder, group reconciliation, closure, and export work through existing queues; and add document, inbox, report, and workspace-setting UI in the React/MobX client. Use request-scoped audience access for covered documents, idempotent responses backed by database uniqueness, and a dedicated evidence store rather than relying on the expiring generic event log.

## Technical Context

**Language/Version**: TypeScript, Node.js `>=22.23.5 <23 || >=24.22.3 <25 || >=26.13.1 <27`.

**Primary Dependencies**: React, MobX, Koa, Sequelize with sequelize-typescript, PostgreSQL, Redis/Bull queues, Zod validation, existing email/notification and document export services.

**Storage**: PostgreSQL for request and evidence records; Redis/Bull for asynchronous notifications, reminders, group reconciliation, automatic closure, and export work; existing private file storage for completed ZIP exports.

**Testing**: Vitest with collocated server, shared, and app tests; add focused model/command/API/queue and UI coverage as implementation proceeds. No tests are added or run during this planning step.

**Target Platform**: Outline web application and Koa API, cloud and self-hosted deployments.

**Project Type**: TypeScript web application monorepo (`app/`, `server/`, `shared/`).

**Performance Goals**: Audience preview and request creation support up to 10,000 unique users; sign-in sheet import accepts up to 2,000 rows. Response status and aggregate progress should reflect a successful response within five seconds for at least 95% of confirmations.

**Constraints**: Apply authorization on the server before sensitive reads or writes. Keep response evidence immutable and available for at least seven years, including after user or document deletion. Keep multi-record mutations transactional, enforce idempotency in PostgreSQL, re-check request/round/feature state when queued work executes, and avoid sending duplicate reminders more than once per person per day. Public email confirmation is a bearer-link flow and must mutate only on explicit POST. Honor the 10,000-person and 2,000-row limits. Use existing notification preferences and cloud plan entitlement conventions; self-hosted editions remain enabled regardless of commercial cloud plan.

**Scale/Scope**: Workspace teams, requests covering a root policy and its nested documents, up to 10,000 unique recipients per request, multiple rounds, and seven-year response evidence retention.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled placeholders and defines no ratified principles or gates. Therefore there are no constitution-specific pass/fail gates to evaluate. Apply repository engineering instructions as constraints: use strict TypeScript and existing React/Koa/Sequelize conventions, validate API input, authorize before data access, use transactions for multi-table writes, keep routes thin, and schedule transaction-dependent work after commit with non-fatal queue scheduling.

**Gate result**: No constitution violations can be assessed from the placeholder constitution. Repository conventions are reflected in this plan.

## Project Structure

### Documentation (this feature)

```text
specs/001-policy-acknowledgements/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── acknowledgements-api.md
```

### Source Code (repository root)

```text
shared/
├── types/                         # acknowledgement, plan, preference, notification, and event types
└── utils/                         # shared acknowledgement status/contract helpers as needed

server/
├── commands/                      # transactional lifecycle, audience resolution, response, and export commands
├── emails/templates/              # request, reminder, and export-ready email templates
├── migrations/                    # request, audience, round, response, audit, and export schema
├── models/                        # acknowledgement records and model registration
├── models/helpers/                # audience resolution, authorization context, and report helpers
├── policies/                      # acknowledgement owner, admin, audience, and manager abilities
├── presenters/                    # privacy-filtered progress, report, and export presenters
├── queues/tasks/                  # notification, reminder, reconciliation, closure, and evidence export tasks
└── routes/api/acknowledgements/   # validated authenticated operations and public bearer confirmation

app/
├── models/                        # acknowledgement request/export client models
├── stores/                        # acknowledgement listing and fetch state
└── scenes/
    ├── Document/                  # request setup, document notices, and progress/report entry points
    ├── Acknowledgements/          # To confirm list and owner report flows
    └── Settings/                  # workspace feature setting
```

**Structure Decision**: Extend the existing three-project monorepo. Keep shared enums and client/server types under `shared/types`, persistent business logic in server models and transactional commands, route validation and presentation in the existing API layers, and UI state in MobX models/stores with feature UI in document and acknowledgement scenes. The concrete endpoint and entity contracts are in [contracts/acknowledgements-api.md](contracts/acknowledgements-api.md) and [data-model.md](data-model.md).

## Complexity Tracking

No constitution-defined gate failures or justified deviations apply. The multiple durable records are required to represent immutable per-document responses, dynamic audiences, and multi-round history; the existing generic event log is not a substitute because it is periodically cleaned up.

## Planning Gates

**Pre-design gate**: Passed. The stack and integration points are known from the repository. The constitution is a placeholder, and this limitation is recorded above.

**Post-design gate**: Passed with repository constraints applied. Design retains authorization in server policies and commands, uses transactions and unique constraints for state changes, leaves response records immutable, stores evidence separately from transient audit events, and sends optional queued work after commit with send-time eligibility checks.
