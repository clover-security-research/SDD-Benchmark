# Implementation Plan: Policy Acknowledgements

**Branch**: `001-policy-acknowledgements` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-policy-acknowledgements/spec.md`

## Summary

Let document owners ask an audience (users, groups, Everyone) to confirm they have read a published document. Delivered as a new vertical slice in the existing Outline monorepo: Sequelize models and a migration for requests, audience members, immutable responses and reminder slots; a new `acknowledgementRequests` RPC API router plus one unauthenticated token-gated email-confirmation surface; commands for the multi-model logic (create/update, confirm, record in person, ask again, close, withdraw); processors that keep audiences in sync with group, document and user events; a cron task for reminders and auto-close; an email template; a background evidence-export task; and MobX store, banner, sidebar "To confirm", Report tab and dialogs in `app/`. Key decisions (see [research.md](./research.md)): email links are HMAC-signed per-person tokens that show a confirm page and record only on an explicit POST; responses are write-once rows with unique constraints that make duplicates impossible; withdrawal is a status flip plus revocation of only the access grants the request created; live updates use two distinct websocket payloads (aggregate to everyone, per-person only to owners/admins).

## Technical Context

**Language/Version**: TypeScript (strict) on Node.js 22/24, React 18 front end

**Primary Dependencies**: Koa + `@koa/router`, Sequelize / sequelize-typescript, Zod schemas via `validate` middleware, Bull queues (tasks/processors), React + MobX + styled-components, `@fast-csv/parse` (CSV import, already present), `jsonwebtoken`/HMAC helpers in `server/utils`. New: one small PDF-writing library for the evidence export (see research R9).

**Storage**: PostgreSQL (new tables, partial unique indexes), Redis (rate limits, reminder/export locks), existing file storage for export ZIPs via `FileOperation`

**Testing**: Vitest (`yarn test path/to/file.test.ts`); server tests colocated; factories in `server/test/factories.ts`; tests using `vi.mock` start with `// @vitest-isolate true`

**Target Platform**: Linux server (web, worker, websockets, cron services) and responsive web client including mobile browsers

**Project Type**: Web application (monorepo: `app/`, `server/`, `shared/`)

**Performance Goals**: First screen of report/progress for a 10,000-person audience within 3 s (SC-004); live progress delivered within 5 s; email confirm page usable in <60 s on a phone (SC-001)

**Constraints**: Audience cap 10,000; CSV cap 2,000 rows; zero duplicate responses/reminders under concurrency; per-person data and device details never sent to non-owners/admins through REST, websockets or automation; responses immutable and retained 7 years; confirm page must not record on GET

**Scale/Scope**: ~4 new tables, ~1 new API router (~16 endpoints), 1 public route group (3 endpoints), 2 cron-driven tasks, 3 processors, 2 email templates, ~8 UI components

No NEEDS CLARIFICATION items remain; all were resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders only), so it defines no enforceable gates. The effective project rules are those in the repository `AGENTS.md`, and the plan is checked against them instead:

| Rule (AGENTS.md) | Status |
|---|---|
| Koa thin routes; commands for multi-model logic; presenters; validation schemas | Pass: routes call `server/commands/acknowledgement*.ts`; presenters strip per-person data |
| Policies in `server/policies/` with cancan | Pass: new `acknowledgementRequest` policy |
| Transactions, locks (`NO_KEY_UPDATE` with `of`), `afterCommit` for optional background work | Pass: see research R3, R6 |
| Migrations via Sequelize CLI, indexes | Pass: one migration, indexes in data-model |
| `Redis.ephemeralClient` for rate limits/locks | Pass |
| Rate limiter on sensitive/unauthenticated endpoints | Pass: email confirm endpoints limited |
| Subscription-style email checks in `beforeSend` | Pass: template re-checks request status, feature flag, recipient state |
| Untrusted input limits (CSV rows/bytes) | Pass: row and byte cap enforced while streaming |
| Exported members at top, JSDoc, named exports, no `any` | Applied at implementation |
| No `isFetching` early return; CoalescedFetch in stores | Applied at implementation |
| Do not create .md files | Exempt for Spec Kit documents per the task instruction |

**Gate result**: PASS (no violations; Complexity Tracking not needed). Re-checked after Phase 1 design: still PASS.

## Project Structure

### Documentation (this feature)

```text
specs/001-policy-acknowledgements/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md               # authenticated RPC endpoints
│   ├── email-confirmation.md# unauthenticated token-gated surface
│   ├── realtime.md          # websocket event payloads
│   └── evidence-export.md   # ZIP / CSV format
├── checklists/requirements.md
└── tasks.md                 # created later by /speckit-tasks
```

### Source Code (repository root)

```text
shared/
├── types/acknowledgements.ts          # enums: status, method, audience source, round state
├── types/team.ts                      # + TeamPreference.PolicyAcknowledgements
├── types/plans.ts                     # + PlanFeature.PolicyAcknowledgements
├── utils/PlanHelper.ts                # Business/Enterprise include it (Object.values already)
└── utils/acknowledgements.ts          # reminder-slot calculation, progress maths (unit-tested)

server/
├── migrations/<ts>-create-acknowledgements.js
├── models/AcknowledgementRequest.ts
├── models/AcknowledgementAudienceMember.ts
├── models/Acknowledgement.ts          # immutable response (hooks block update/destroy)
├── models/AcknowledgementReminder.ts  # reminder slots (unique request+round+user+slot)
├── models/helpers/AcknowledgementHelper.ts  # audience resolution, status computation, token sign/verify
├── policies/acknowledgementRequest.ts
├── presenters/acknowledgementRequest.ts, acknowledgement.ts
├── commands/acknowledgementRequestCreator.ts, acknowledgementRequestUpdater.ts,
│            acknowledgementConfirmer.ts, acknowledgementRecorder.ts,
│            acknowledgementRequestWithdrawer.ts
├── routes/api/acknowledgementRequests/{index,acknowledgementRequests,schema}.ts (+ .test.ts)
├── routes/api/acknowledgementConfirmations/…   # unauthenticated, token-gated
├── routes/app.ts                       # serves SPA for /acknowledge/:token
├── queues/processors/AcknowledgementsProcessor.ts   # group/user/doc/team events → audience sync, close, access revoke
├── queues/processors/WebsocketsProcessor.ts         # + aggregate vs per-person payloads
├── queues/tasks/AcknowledgementRemindersTask.ts     # CronTask (hourly): reminders + auto-close
├── queues/tasks/AcknowledgementAudienceTask.ts      # first-email + access grant fan-out
├── queues/tasks/AcknowledgementExportTask.ts        # ZIP evidence export
├── emails/templates/AcknowledgementRequestEmail.tsx # request + reminder variants
└── emails/templates/AcknowledgementExportEmail.tsx

app/
├── models/AcknowledgementRequest.ts, Acknowledgement.ts
├── stores/AcknowledgementRequestsStore.ts
├── scenes/Document/components/AcknowledgementBanner.tsx
├── scenes/Document/components/AcknowledgementReport/…   # Report tab (next to History)
├── scenes/Acknowledge/index.tsx                          # public email confirmation page
├── components/Sidebar/components/ToConfirmLink.tsx (+ section)
├── components/AcknowledgementRequestDialog.tsx, RecordInPersonDialog.tsx
├── menus/DocumentMenu / actions/definitions/documents.tsx # "Request acknowledgement"
└── scenes/Settings/Security.tsx                          # admin toggle
```

**Structure Decision**: Follow Outline's existing web-application monorepo layout, adding feature files beside their peers in `shared/`, `server/` and `app/` rather than a plugin, because the feature touches core models, policies, workspace preferences, plans and the document scene. Each backend piece mirrors an existing analogue: `InviteReminderTask` and `CronTask` for reminders, `ExportTask`/`FileOperation` for the export, `notifications.unsubscribe` for token-gated unauthenticated links, `DocumentSharedEmail` for the email, `UserMembership`/`GroupMembership` for access grants.

## Complexity Tracking

No constitution violations; nothing to justify.
