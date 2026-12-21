# Implementation Plan: Policy Acknowledgements

**Branch**: `001-policy-acknowledgements` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-policy-acknowledgements/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Policy owners ask a defined audience to read a published document and confirm it, in the app or from an email link that needs no sign-in, and get an immutable, exportable record of who confirmed which version, when and how.

Technical approach, in the repository's existing stack:

- **Storage**: six new PostgreSQL tables (requests, covered documents, audience members, acknowledgements, acknowledged versions, deliveries) and two marker columns on existing tables. Acknowledgements and versions are immutable at the database level and keep their own snapshots so they outlive the document and the person.
- **Server**: Sequelize models, cancan policies, two RPC routers (`acknowledgementRequests.*`, `acknowledgements.*`), a server-rendered unauthenticated router for the email link, one event processor for document, group and user lifecycle, cron and queue tasks for emails, reminders, auto-close and evidence export, two read-only MCP tools.
- **Privacy**: individual-level data is only produced by a report presenter that is reachable by owners and admins; everyone else, including WebSocket rooms, receives counts and their own status.
- **Client**: MobX models and stores, a banner and a Report panel in the document scene, dialogs for requesting, recording in person and managing, a "To confirm" sidebar section, a workspace toggle and an admin overview in Settings.

Decisions and their alternatives are in [research.md](./research.md); entities in [data-model.md](./data-model.md); interfaces in [contracts/](./contracts/); validation in [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: TypeScript 7 in strict mode, on Node.js 22, 24 or 26 (ranges in `package.json` `engines`), for server, client and shared code

**Primary Dependencies**: Koa 3 with `@koa/router`, Sequelize 6 with `sequelize-typescript`, Bull on Redis, socket.io 4, zod 4 (request validation), React 19, MobX 6, styled-components, Vite, `@modelcontextprotocol/server`. Already present and reused: `@fast-csv/parse` (sign-in sheet), `yazl` (evidence ZIP), `express-useragent`, `rate-limiter-flexible`. **No new dependencies.**

**Storage**: PostgreSQL (six new tables, two new nullable columns, one trigger function); Redis for queues and rate limiting (`Redis.ephemeralClient` paths through the existing `RateLimiter`); existing file storage for evidence archives and uploaded sign-in sheets

**Testing**: Vitest (`yarn test path/to/file.test.ts`), collocated `.test.ts` files, factories in `server/test/factories.ts`; `yarn tsc`, `yarn lint` (Oxlint), `yarn format:check` (oxfmt)

**Target Platform**: Linux server (self-hosted and cloud), responsive web client including mobile browsers; the email-link page must work in any mobile browser without JavaScript

**Project Type**: Web application: monorepo with `server/` (API, workers), `app/` (React client) and `shared/`

**Performance Goals**: progress visible to viewers within 5 seconds of an acknowledgement (SC-008); evidence export for 10,000 audience members within 10 minutes (SC-010); creating a request for 10,000 people returns without waiting for email delivery; email link to recorded acknowledgement in at most two taps (SC-002)

**Constraints**: acknowledgements can never be changed or deleted by any product action and are kept at least seven years (FR-016, FR-048); individual-level data is withheld at the source from non-owners on every route (FR-038); the email link is unguessable, records nothing on open and is not disclosed to third parties (FR-019 to FR-023); at most one open request per document under concurrency (FR-002); at most one reminder per person per request per day (FR-024); all data confined to its workspace (FR-053); no new Markdown files outside `specs/`, no manual translation strings (AGENTS.md)

**Scale/Scope**: up to 10,000 audience members per request, 2,000 rows per sign-in sheet, policy packs of tens of documents; 9 user stories, 53 functional requirements; about 6 models, 1 policy file, 3 routers, 1 processor, 6 tasks, 3 email templates, 2 MCP tools, about 12 client components

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it contains placeholders only and no ratified principle. There are therefore **no constitutional gates to evaluate**, and none is violated. Ratifying a constitution is a separate step (`/speckit-constitution`) and was not done here.

So that the plan is still held to something, the repository's binding conventions in `AGENTS.md` are used as the gates:

| Gate (from `AGENTS.md`) | Pre-research | Post-design | How the design meets it |
|-------------------------|--------------|-------------|-------------------------|
| Existing stack and structure; yarn; no new Markdown files outside Spec Kit's own | PASS | PASS | No new dependency; all code in existing directories; documents only under `specs/` |
| Type safety: strict, no `any`, avoid assertions, interfaces for shapes, named exports, JSDoc on exports | PASS | PASS | Shared enums in `shared/types/acknowledgements.ts`; zod schemas infer request types |
| Thin routes; model methods or commands for logic; presenters for responses; validation middleware | PASS | PASS | Commands for multi-model operations; two presenters with disjoint shapes (research R9) |
| Policies in `server/policies/`, permissions verified before data access | PASS | PASS | `acknowledgementRequest.ts` policy; every ability starts with the feature gate (R2) |
| Transactions for multi-table work; row locks `NO_KEY_UPDATE` with `lock.of`; background work from `afterCommit`, non-fatal | PASS | PASS | R12 and R18 |
| Array and JSON attributes replaced, not mutated; independent filters intersected with `Op.and` | PASS | PASS | Audience arrays (data model); report filters (contracts) |
| Slug-accepting parameters resolved to canonical IDs | PASS | PASS | Stated in `contracts/api.md` common rules |
| Bulk deletions that drive authorization or sockets delete each model with request context | PASS | PASS | Grant removal (R8) |
| Rate limiting on sensitive endpoints; limits enforced while reading untrusted input | PASS | PASS | Link routes, nudge, export, confirm (R7); CSV streamed with byte and row limits (R13) |
| Email subscription checks in `beforeSend` | PASS | PASS | Request and reminder templates re-check everything at send time (R11) |
| No sensitive data in errors or logs | PASS | PASS | Token redaction and neutral page (R7); audit data without tokens, names or addresses (R16) |
| Client: stores in `app/stores/`, `CoalescedFetch` deduplication, narrow observers, no `useLocation` in sidebar | PASS | PASS | R17 |
| Tests collocated; server tests using `vi.mock` isolated | PASS | PASS | Test files listed in `quickstart.md` |

**Result**: no violations before research and none after design. Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-policy-acknowledgements/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md
│   ├── email-link.md
│   └── realtime-and-integrations.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files are marked `+`, changed files `~`.

```text
shared/
├── types/
│   ├── acknowledgements.ts                 + states, methods, statuses
│   ├── index.ts                            ~ re-export
│   ├── plans.ts                            ~ PlanFeature.PolicyAcknowledgements
│   ├── team.ts                             ~ TeamPreference.PolicyAcknowledgements
│   ├── notifications.ts                    ~ four event types and defaults
│   ├── fileOperations.ts                   ~ FileOperationFormat.AcknowledgementEvidence
│   └── attachments.ts                      ~ AttachmentPreset.AcknowledgementSheet
├── constants.ts                            ~ TeamPreferenceDefaults
├── validations.ts                          ~ AcknowledgementValidation
└── helpers/AuthenticationHelper.ts         ~ read scope for members, eligible, preview

server/
├── env.ts                                  ~ ACKNOWLEDGEMENTS_ENABLED
├── types.ts                                ~ event types
├── migrations/                             + tables, columns, indexes, immutability trigger
├── models/
│   ├── AcknowledgementRequest.ts           +
│   ├── AcknowledgementRequestDocument.ts   +
│   ├── AcknowledgementAudienceMember.ts    +
│   ├── Acknowledgement.ts                  +
│   ├── AcknowledgementVersion.ts           +
│   ├── AcknowledgementDelivery.ts          +
│   ├── helpers/AcknowledgementHelper.ts    + gate, token, audience resolution, bulk access, status, counts
│   ├── UserMembership.ts                   ~ acknowledgementRequestId, no cascade for request grants
│   ├── FileOperation.ts                    ~ acknowledgementRequestId
│   ├── Event.ts                            ~ audit event names
│   └── index.ts                            ~
├── policies/
│   ├── acknowledgementRequest.ts           +
│   ├── document.ts                         ~ createAcknowledgementRequest
│   ├── fileOperation.ts                    ~ evidence export branch
│   └── index.ts                            ~
├── commands/
│   ├── acknowledgementRequestCreator.ts    + also used for audience changes and new rounds
│   ├── acknowledgementRequestCloser.ts     + close and withdraw
│   ├── acknowledgementRecorder.ts          + app, email and in-person recording
│   └── teamPermanentDeleter.ts             ~ purge acknowledgement data
├── presenters/
│   ├── acknowledgementRequest.ts           + summary
│   ├── acknowledgementMember.ts            + report row and in-person picker row
│   └── index.ts                            ~
├── routes/
│   ├── acknowledge.ts                      + email link pages
│   ├── index.ts                            ~ mount before the app router
│   └── api/
│       ├── acknowledgementRequests/        + index.ts, schema.ts, acknowledgementRequests.ts
│       ├── acknowledgements/               + index.ts, schema.ts, acknowledgements.ts
│       ├── attachments/                    ~ new preset
│       ├── documents/documents.ts          ~ clear grant marker on manual membership update
│       ├── teams/schema.ts                 ~ new preference
│       └── index.ts                        ~ register routers
├── queues/
│   ├── processors/
│   │   ├── AcknowledgementsProcessor.ts    + document, group, user lifecycle
│   │   ├── WebsocketsProcessor.ts          ~ counts-only messages
│   │   ├── EmailsProcessor.ts              ~ recorded and access-missing notifications
│   │   └── FileOperationCreatedProcessor.ts ~ dispatch evidence export
│   └── tasks/
│       ├── AcknowledgementRequestNotificationsTask.ts   + first email per member
│       ├── AcknowledgementRemindersTask.ts              + hourly cron, selects requests
│       ├── AcknowledgementReminderTask.ts               + per request, also Nudge
│       ├── CloseExpiredAcknowledgementRequestsTask.ts   + daily cron
│       └── ExportAcknowledgementEvidenceTask.ts         +
├── emails/templates/
│   ├── AcknowledgementRequestEmail.tsx     +
│   ├── AcknowledgementReminderEmail.tsx    +
│   └── AcknowledgementRecordedEmail.tsx    +
├── mcp/tools/acknowledgements.ts           +
├── utils/csv.ts                            + spreadsheet-safe writer
└── test/factories.ts                       ~ builders for the new models

app/
├── models/
│   ├── AcknowledgementRequest.ts           +
│   └── AcknowledgementMember.ts            +
├── stores/
│   ├── AcknowledgementRequestsStore.ts     +
│   ├── AcknowledgementMembersStore.ts      +
│   └── RootStore.ts                        ~
├── actions/definitions/                    ~ request, record in person, export, ask again, close, withdraw
├── components/
│   ├── WebsocketProvider.tsx               ~ new messages
│   ├── Acknowledgements/                   + request dialog, audience picker, record-in-person dialog
│   └── Sidebar/components/ToConfirm.tsx    + sidebar section (and Sidebar/App.tsx ~)
├── scenes/
│   ├── Document/components/
│   │   ├── AcknowledgementBanner.tsx       +
│   │   ├── Acknowledgements/               + Report panel, rows, filters, earlier rounds, withdrawn
│   │   └── Document.tsx                    ~ render banner
│   └── Settings/
│       ├── Details.tsx                     ~ workspace toggle
│       └── Acknowledgements.tsx            + admin overview
├── hooks/useSettingsConfig.ts              ~ register the admin page
├── routes/authenticated.tsx                ~ /doc/:slug/acknowledgements
└── utils/routeHelpers.ts                   ~
```

Test files are collocated with each new server and client file (`*.test.ts`), as listed in [quickstart.md](./quickstart.md).

**Structure Decision**: The existing monorepo layout is kept unchanged: server code in `server/`, client code in `app/`, cross-cutting types and limits in `shared/`. The feature is part of core rather than a plugin because it extends document policies, the membership model and the document scene (research R1). No new top-level directory, project or test directory is introduced.

## Implementation Phasing

Ordered so that each step is independently testable and follows the priorities in the spec. `/speckit-tasks` turns this into tasks.

| Step | Delivers | Stories |
|------|----------|---------|
| 0. Foundations | Shared enums and limits, env switch, plan feature, workspace preference, migrations with trigger, models, `AcknowledgementHelper` (gate, status, counts), factories | all |
| 1. Core loop | Policies, `preview` / `create` / `info` / `list`, access grants without cascade, `acknowledgements.create`, summary presenter, banner, request dialog, To confirm section, audit events for these actions | US1 |
| 2. Email | Link token, `/acknowledge` pages, request and reminder emails, deliveries, reminder and auto-close tasks | US2 |
| 3. Report | Report presenter and `members`, device details for admins, `update`, `close`, `nudge`, lifecycle processor (groups, users, documents), counts-only socket messages, Report panel | US3 |
| 4. Export | File operation format and policy, export task, CSV writer, export action | US4 |
| 5. In person | `eligible`, `record`, `import`, sheet preset, recorded notification and email, dialog | US5 |
| 6. Rounds | `ask_again`, earlier rounds in report | US6 |
| 7. Packs | Covered set for nested documents, per-document progress in banner, report and link page | US7 |
| 8. Withdraw | `withdraw`, Withdrawn section | US8 |
| 9. Controls and automation | Settings toggle, admin overview, scope mapping, MCP tools, workspace deletion purge | US9 |

The data model in step 0 already carries rounds and covered documents, so steps 6 and 7 add behaviour without further schema changes.

## Requirement Coverage

| Requirements | Covered by |
|--------------|------------|
| FR-001 to FR-005, FR-009, FR-010 | `contracts/api.md` (preview, create, update, close), data model sections 1 and 2, research R4, R11 |
| FR-006 to FR-008 | research R8, data model sections 3, 7 and 9 |
| FR-011 to FR-017 | `acknowledgements.create`, data model section 4, research R5, R6, R12 |
| FR-018 to FR-025 | `contracts/email-link.md`, research R7, R11, data model section 6 |
| FR-026 to FR-031 | `acknowledgements.record` / `.import` / `acknowledgementRequests.eligible`, research R13 |
| FR-032 to FR-035 | `ask_again`, data model sections 1 to 3 |
| FR-036 to FR-043 | research R9, R10, `contracts/api.md` shapes, `contracts/realtime-and-integrations.md` section 1 |
| FR-044 to FR-046 | research R14, `contracts/realtime-and-integrations.md` section 4 |
| FR-047, FR-048 | `withdraw`, research R5 |
| FR-049, FR-050 | research R2 |
| FR-051 | research R15, `contracts/realtime-and-integrations.md` section 2 |
| FR-052 | research R16, `contracts/realtime-and-integrations.md` section 3 |
| FR-053 | `teamId` on every table, team-scoped loading in every route |

## Risks

| Risk | Mitigation |
|------|------------|
| The bulk access query drifts from the `read` policy and grants or withholds access wrongly | Parity test against `can(user, "read", document)` over the permission matrix (research R8) |
| A future code path returns report rows to non-owners | Disjoint presenters, and a contract test on the exact key set per route, tool and socket message |
| The immutability trigger blocks a legitimate maintenance operation | Only workspace deletion needs to delete; it sets the transaction-local purge setting. Documented in the migration |
| Changing `recreateSourcedMemberships` affects ordinary sharing | The early return is conditional on the new column being set; existing membership tests must stay green, plus a test that request grants do not reach nested documents |
| Link token leaks through logs or error reports | Path redaction for `/acknowledge/*` in request logging and tracing, with a test |
| UTC day boundary surprises workspaces far from UTC | Recorded as an open point in research; the due date is shown as a date, and reminders are tolerant of a day's shift |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Nothing to justify.
