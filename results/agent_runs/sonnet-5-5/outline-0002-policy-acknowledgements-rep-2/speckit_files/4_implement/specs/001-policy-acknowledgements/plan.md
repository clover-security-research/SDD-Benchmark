# Implementation Plan: Policy Acknowledgements

**Branch**: `001-policy-acknowledgements` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-policy-acknowledgements/spec.md`

## Summary

Let policy owners ask an audience (users, groups, Everyone) to read and confirm a published document, with confirmations from the app, from an unauthenticated email link, or in person. The feature adds reminders, a private Report tab and an evidence ZIP export. It follows the existing Outline architecture. Sequelize models and migrations store requests, audience members and immutable responses. Koa RPC routes, cancan policies and presenters expose them. Cron and event-driven tasks handle reminders, auto-close, audience sync and export. A React/MobX banner, To confirm list, request dialog and Report tab sit on the document scene. The key design decisions are in [research.md](./research.md): a two-step, HMAC-signed, round-bound email link (so prefetch records nothing), database-level immutability of responses, a unique `(request, document, user, round)` index for idempotency, and a unique reminder-slot ledger for exactly-once reminders.

## Technical Context

**Language/Version**: TypeScript (strict) on Node.js, React 18 front end, per the repository.

**Primary Dependencies**: Koa + `@koa/router`, Sequelize/sequelize-typescript, Zod (validation middleware), BullMQ-based tasks (`BaseTask`, `CronTask`), MobX, styled-components, React Email-style templates (`BaseEmail`), `@modelcontextprotocol/server`, existing ZIP/PDF export helpers. No new third-party dependencies are planned.

**Storage**: PostgreSQL (new tables, migrations via Sequelize CLI) and Redis (rate limits via `Redis.ephemeralClient`, websocket fan-out). The export ZIP uses the existing file storage (`FileOperation`).

**Testing**: Vitest. Server specs sit next to the code (`*.test.ts`), with test factories in `server/test/factories.ts`. App store tests are collocated. Specs using `vi.mock` start with `// @vitest-isolate true`.

**Target Platform**: Linux server (web, worker, cron services) and a responsive web client. Email-link pages must work on phones.

**Project Type**: Web application in a monorepo (`app/`, `server/`, `shared/`, `plugins/`).

**Performance Goals**: Audience of up to 10,000 per request. Export finishes within 10 minutes for 10,000 people (SC-007). Live progress is visible within 5 seconds (SC-006). The scheduler batches work with `findAllInBatches` and partitions.

**Constraints**: Responses are immutable and retained for 7 years. Non-owners must never receive other people's status or device data in REST, MCP or websocket payloads. The unauthenticated link endpoint is rate-limited and leaks nothing when invalid. Reminder slots are computed in UTC and are exactly-once. UI strings are US English and extracted automatically. Exported members have JSDoc.

**Scale/Scope**: About 4 new tables, about 12 API endpoints, 4 background tasks or processors, 1 email template family, 3 MCP tools, and about 8 front-end components. All plan-gated to Business/Enterprise, and always on for self-hosted.

No NEEDS CLARIFICATION markers remain. Open choices were decided in research.md.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no project-specific gates. The repository's `AGENTS.md` conventions serve as the gate instead:

| Gate (from AGENTS.md) | Status | How the plan complies |
|---|---|---|
| Use existing stack and structure (Koa, Sequelize, MobX, `plugins/` only for optional integrations) | Pass | Core feature goes in `server/`, `app/`, `shared/`. |
| Thin routes, policies in `server/policies/`, presenters, validation schemas | Pass | Business logic in commands and models. Policies `acknowledgementRequest.ts`. Zod schemas per route group. |
| Migrations via Sequelize CLI, indexes, transactions | Pass | One migration for all tables. Multi-table writes in transactions. |
| Optional background work scheduled from `afterCommit`, non-fatal | Pass | Emails, access grants and reminders are scheduled after commit. |
| Row locks use `NO_KEY_UPDATE` with `lock.of` | Pass | Used when changing round and state. |
| Authorization before data access, no leaks | Pass | Separate owner and member presenters. Websocket channels split. |
| Rate limit sensitive endpoints, `Redis.ephemeralClient` | Pass | Email-link endpoints rate-limited. |
| MCP tools preserve REST validation | Pass | MCP tools call the same commands. |
| Security: sanitize input, CSV/formula safety, bounded reads | Pass | CSV size limit and spreadsheet formula escaping. |
| Tests and JSDoc for public members | Pass | Planned in quickstart and tasks. |
| No new `.md` files except Spec Kit documents | Pass | Only files in `specs/`. |

**Post-design re-check**: Still passes. The only added complexity (4 tables and a reminder-slot ledger) is justified below.

## Project Structure

### Documentation (this feature)

```text
specs/001-policy-acknowledgements/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md           # RPC endpoints (authenticated + email link)
│   ├── mcp.md           # MCP tools
│   └── realtime-email.md # websocket events and email template contract
├── checklists/
└── spec.md
```

### Source Code (repository root)

```text
shared/
├── types/acknowledgements.ts        # enums: status, method, audience type; TeamPreference.PolicyAcknowledgements
└── utils/acknowledgements.ts        # reminder slot computation (pure, UTC), excerpt truncation

server/
├── migrations/2026…-create-acknowledgements.js
├── models/
│   ├── AcknowledgementRequest.ts
│   ├── AcknowledgementAudienceMember.ts
│   ├── AcknowledgementResponse.ts   # immutable (hooks block update/destroy)
│   ├── AcknowledgementReminder.ts   # slot ledger
│   └── helpers/AcknowledgementHelper.ts   # link tokens, audience resolution, status
├── commands/
│   ├── acknowledgementRequestCreator.ts / Updater.ts / Closer.ts / Withdrawer.ts / Reasker.ts
│   ├── acknowledgementConfirmer.ts      # app, email, in-person (shared rules)
│   └── acknowledgementAudienceSyncer.ts
├── policies/acknowledgementRequest.ts
├── presenters/acknowledgement*.ts       # owner view vs member view
├── routes/api/acknowledgements/{index,acknowledgements,schema}.ts (+ .test.ts)
├── routes/acknowledge.ts                # unauthenticated link pages/actions (rate-limited)
├── queues/processors/AcknowledgementsProcessor.ts   # group/user/doc events → audience sync, close, access
├── queues/tasks/AcknowledgementRemindersTask.ts     # CronTask, hourly
├── queues/tasks/AcknowledgementEmailTask.ts, AcknowledgementExportTask.ts
├── emails/templates/AcknowledgementRequestEmail.tsx, AcknowledgementExportEmail.tsx
├── mcp/tools/acknowledgements.ts
└── types.ts                         # new event names

app/
├── models/Acknowledgement*.ts, stores/AcknowledgementsStore.ts
├── scenes/Document/components/AcknowledgementBanner.tsx, AcknowledgementReport/…
├── components/AcknowledgementRequestDialog.tsx, RecordInPersonDialog.tsx
├── scenes/Acknowledge/            # public email-link page (mobile first)
└── scenes/Settings/Features (preference toggle), sidebar "To confirm" list
```

**Structure Decision**: Implement in core `server/`, `app/` and `shared/` rather than `plugins/`, because the feature touches documents, groups, policies, events, email and websockets, which the plugin system does not extend. It follows the existing per-resource layout (model, command, policy, presenter, route, store).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Separate `acknowledgement_reminders` slot ledger table | Exactly-once reminders when the cron runs repeatedly, late, or concurrently (FR-029, SC-005). | A "last reminded at" column cannot prevent duplicates under concurrent runs, nor give a per-day limit across nudges. |
| Separate audience-member table instead of resolving groups on demand | Needs stable counts, "Left the workspace" status, join/leave history and per-member email-sent state. | Live resolution loses who was asked and breaks evidence. |
| Database trigger blocking UPDATE/DELETE on responses | FR-020 immutability against "any feature". | Model hooks alone are bypassed by bulk queries and `destroy` cascades. |
