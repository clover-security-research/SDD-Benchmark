# Implementation Plan: Policy Acknowledgements

**Branch**: `001-policy-acknowledgements` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-policy-acknowledgements/spec.md`

## Summary

Let policy owners ask people, groups or Everyone to read a published document and confirm it. The server gets four new Sequelize models (request, audience member, immutable response, reminder log), a `acknowledgements.*` RPC API, a signed-link public confirmation page, cron/background tasks (reminders, audience sync, auto-close, evidence export), emails, notifications and audit events. The web client gets a request dialog, a document banner, a To confirm list, a Report tab beside History, and a Settings → Features toggle. Technical approach and rejected alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript (strict), Node.js, React 18 and MobX (client), Koa (server)

**Primary Dependencies**: Sequelize/sequelize-typescript, BullMQ-style task queue (`server/queues`), styled-components, `@fast-csv/parse` (sheet import), existing `ExportDocumentTreeTask` PDF/ZIP export path, `server/utils/jwt.ts` signing helpers, existing mailer (`server/emails`)

**Storage**: PostgreSQL (4 new tables, one migration), Redis (rate limits, task queue)

**Testing**: Vitest, collocated `*.test.ts` (server model/route/task/policy tests, app store tests)

**Target Platform**: Linux server, responsive web client (mobile web for the email confirm page)

**Project Type**: web-service with web client (monorepo: `server/`, `app/`, `shared/`)

**Performance Goals**: Live progress within 5 s (SC-003); 2,000-person evidence export under 10 min (SC-004); 300-row sheet in one request (SC-010)

**Constraints**: Audience ≤ 10,000; sheet ≤ 2,000 rows; responses immutable and retained 7 years; non-owners never receive other people's data, including websocket payloads; no response can be created via API key or MCP

**Scale/Scope**: 4 tables, ~14 endpoints, 5 tasks, 3 emails, ~10 UI components

No NEEDS CLARIFICATION items remain; decisions are in research.md.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it sets no principles. The binding gates are the repository rules in `AGENTS.md`:

| Gate | Status |
|------|--------|
| Policies in `server/policies/`, cancan checks, presenters for responses | Pass: new `acknowledgementRequest` policy and presenters |
| Thin routes, validation schemas, rate limiting on sensitive endpoints | Pass: Zod schemas per route; link endpoints rate limited |
| Migrations via Sequelize CLI, transactions, indexes | Pass: one migration, unique/partial indexes |
| Background work scheduled from `afterCommit`, non-fatal | Pass |
| API-key must not do protected actions (`AuthenticationType.APP`) | Pass: confirm/record routes are APP only (FR-013) |
| WebSocket data must not leak | Pass: per-audience events (see research R7) |
| Named exports, JSDoc, no new dependencies, tests collocated | Pass |
| Sanitise CSV/user input | Pass: formula-character neutralising (R9) |

Post-design re-check: still passes; no violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-policy-acknowledgements/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── acknowledgements-api.md
├── checklists/requirements.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
server/
├── migrations/<ts>-create-acknowledgements.js
├── models/{AcknowledgementRequest,AcknowledgementMember,AcknowledgementResponse,AcknowledgementReminder}.ts (+ tests)
├── models/helpers/AcknowledgementHelper.ts      # audience resolution, covered docs, progress, link tokens
├── commands/acknowledgement{Create,Confirm,RecordInPerson,AskAgain}.ts
├── policies/acknowledgementRequest.ts
├── presenters/acknowledgement{Request,Response,Progress}.ts
├── routes/api/acknowledgements/{index,acknowledgements,schema}.ts (+ test)
├── routes/acknowledge.ts                        # public signed-link JSON + page host (rate limited)
├── queues/tasks/Acknowledgement{Reminders,AudienceSync,AutoClose,Export}Task.ts
├── queues/processors/AcknowledgementsProcessor.ts   # group/user/document lifecycle events
├── emails/templates/Acknowledgement{Request,Reminder,EvidenceReady}Email.tsx
├── mcp/tools/acknowledgements.ts                # list/info only
shared/
├── types/{team.ts,plans.ts,notifications.ts}    # preference, enums
├── utils/acknowledgements.ts                    # status/progress helpers
app/
├── models/Acknowledgement*.ts, stores/AcknowledgementsStore.ts
├── scenes/Document/components/{AcknowledgementBanner,AcknowledgementDialog,AcknowledgementReport,RecordInPersonDialog}.tsx
├── scenes/Acknowledge/index.tsx                 # no-session confirm page
├── scenes/Home/ToConfirm.tsx, scenes/Settings/Features.tsx (toggle)
```

**Structure Decision**: Follow the existing monorepo layout and mirror existing analogues: `ShareSubscription` (signed email links), `ExportDocumentTreeTask` (export), `GroupUser` events (audience sync), `CronTask` (reminders).

## Complexity Tracking

No violations to justify.
