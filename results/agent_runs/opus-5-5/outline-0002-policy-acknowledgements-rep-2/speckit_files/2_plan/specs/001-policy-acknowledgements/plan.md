# Implementation Plan: Policy Acknowledgements

**Branch**: `001-policy-acknowledgements` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-policy-acknowledgements/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let policy owners (anyone who can edit a published document, plus workspace admins) ask an audience of people, groups or
Everyone to read a document (optionally with its nested documents) and confirm it. Confirmations can be made in Outline,
from a personal email link without signing in, or recorded in person by group admins. Owners get a trustworthy,
immutable record of who confirmed, when, how and exactly which version, plus an auditor-ready evidence ZIP.

Technical approach: a core feature in the existing Koa/Sequelize/React/MobX monorepo. Seven new Postgres tables
(requests, rounds, audience members, access grants, content-addressed document version snapshots, immutable responses,
and an email delivery ledger) enforce the key invariants at the database level: one open request per document, one
response per person, round and document, and at most one reminder per slot and per day. New RPC routes
(`acknowledgementRequests.*`, `acknowledgements.*` and the unauthenticated `acknowledgementLinks.*`) follow the existing
validate/auth/transaction/presenter pattern, with cancan policies. Email links are stateless HMAC tokens bound to
person, request, round and link generation, checked against live DB state, and they only record on an explicit button
press. Reminders and auto-close run as `CronTask`s. Evidence export reuses `FileOperation`/`ExportTask` and adds a
pdfkit-based renderer, because this edition has no PDF renderer. Live progress goes over the existing websocket
channels as aggregates only. Per-person data is served solely by the authorised report endpoint.

## Technical Context

**Language/Version**: TypeScript (repo `typescript ^7`), strict mode; Node.js `>=22.23.5 <23 || >=24.22.3 <25 || >=26.13.1 <27`

**Primary Dependencies**: Koa 3 + `@koa/router` (RPC API), Sequelize 6 + sequelize-typescript (ORM), zod (validation), Bull queues (tasks/processors), socket.io (live updates), React 19 + MobX 6 + styled-components + React Router (web app), ProseMirror (read-only rendering), `@modelcontextprotocol/server` (MCP), `yazl` (ZIP), `@fast-csv/parse` (CSV import). **New**: `pdfkit` + `@types/pdfkit` (evidence PDFs, see research R17)

**Storage**: PostgreSQL (7 new tables, 1 new column on `notifications`); Redis (`Redis.ephemeralClient` for per-link rate limiting); file storage (existing `FileOperation` uploads for evidence ZIPs, existing `Attachment` uploads for CSV sign-in sheets)

**Testing**: Vitest (`yarn test <file>`), with server tests using `server/test/factories.ts` and a real Postgres. Isolation header `// @vitest-isolate true` for any file that uses `vi.mock`

**Target Platform**: Linux server (cloud and self-hosted Docker), modern desktop and mobile browsers (the public confirm page is mobile-first)

**Project Type**: Web application (monorepo: `server/`, `app/`, `shared/`)

**Performance Goals**: Live progress visible ≤ 5 s after a confirmation (SC-007). Evidence for 10,000 people ready ≤ 10 min (SC-008). Request creation for 10,000 people responds in ≤ 2 s (fan-out is async in batches of 500). Banner and To confirm lookups are indexed O(1) per user

**Constraints**: At most 10,000 audience members per request. Message ≤ 1,000 characters. Typed name ≤ 255 characters. CSV ≤ 2,000 rows. Due date between today and +1 year. Never record on GET. Per-person data only for owners and admins on every channel. Responses immutable and kept 7 years. Confirmation only from an APP session or a personal link. Every recording, nudge and export endpoint is rate-limited

**Scale/Scope**: Up to 10,000 audience members per request and packs of a handful to dozens of documents. Roughly 7 tables, 3 routers (~18 endpoints), 3 cron or fan-out tasks, 1 export task, 1 processor, 3 email templates, 2 MCP tools, about 8 new client components and 1 public scene

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the **unfilled template**: no principles have been ratified. Since nobody was
available to ratify one, the repository's binding engineering rules in `AGENTS.md` are used as the gate set. Each gate
below is evaluated against this design.

| # | Gate (source: AGENTS.md) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Use existing monorepo structure: models in `server/models`, policies in `server/policies`, stores in `app/stores`. No new test directories | PASS | PASS | Project Structure below. Tests are collocated `*.test.ts` |
| G2 | Strict TS, no `any`, avoid `as`/`!`, interfaces for object shapes, named exports, JSDoc on all exported members | PASS | PASS | A rule for `/speckit-tasks` and implementation. Contracts use typed shapes |
| G3 | Migrations through Sequelize CLI, transactions for multi-table operations, indexes for queries, `Op.and` when filters on the same field are combined | PASS | PASS | data-model.md indexes. Create, update, confirm and withdraw run in a single transaction |
| G4 | Replace array and JSON attributes instead of mutating them; reload in tests | PASS | PASS | `audienceGroupIds`, `audienceUserIds`, `sources` (data-model.md) |
| G5 | Background work from `afterCommit`, with non-fatal scheduling | PASS | PASS | R13: emails, fan-out and export are scheduled after commit |
| G6 | Row locks with `LOCK.NO_KEY_UPDATE` and `lock.of` | PASS | PASS | R4 (document lock on create), R7 (document locks on confirm), R14 (`UserMembership.findOneForUpdate`) |
| G7 | Thin routes, presenters, validation middleware, consistent errors from `server/errors.ts` | PASS | PASS | contracts/api.md. Business logic lives in `server/commands/acknowledgement*.ts` |
| G8 | Slug inputs: use the loaded model's `id` afterwards | PASS | PASS | `documentId` accepts a slug in preview, create and info, and the commands use `document.id` |
| G9 | Authorization through cancan policies; sensitive routes restricted to `AuthenticationType.APP` | PASS | PASS | R3, R10 |
| G10 | Subscription-controlled email checks in `beforeSend` | PASS (N/A, transactional) | PASS | R13: request and reminder emails are transactional by spec (FR-028) but still re-check validity in `beforeSend`. The owner notice email checks the subscription in `beforeSend` |
| G11 | `Redis.ephemeralClient` for request-path rate limits | PASS | PASS | R18 |
| G12 | Enforce limits while consuming untrusted input (CSV/ZIP) | PASS | PASS | R12: streaming CSV parse with row and byte caps |
| G13 | Archive exports stream; honour cancellation | PASS | PASS | R17: streaming yazl and batched rows. The export task follows `ExportTask` cancellation |
| G14 | MCP tools preserve REST validation and visibility | PASS | PASS | R16: the same presenter and policies, read-only |
| G15 | React: functional components, `handle*` handlers, no `useLocation` in persistent layout, stable props, `useComputed`/`observable.map` for per-row checks, `CoalescedFetch` dedup | PASS | PASS | R21 |
| G16 | UI strings in US English, no manual translation entries; do not create new `.md` files in the codebase | PASS | PASS | Only Spec Kit documents under `specs/` are Markdown, as the user explicitly permitted |
| G17 | Security: sanitize input, CSRF, rate limits, never expose sensitive info in errors | PASS | PASS | R8 (generic invalid-link), R9 (no GET side effects), R15 (privacy), R17 (CSV injection) |
| G18 | Tests: collocated, focused on critical paths, `vi.mock` files isolated | PASS | PASS | quickstart.md test list. Concurrency tests for R4 and R11 use separate transactions |

**Result**: all gates pass. No violations, so Complexity Tracking only lists notable choices.

## Project Structure

### Documentation (this feature)

```text
specs/001-policy-acknowledgements/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md                   # authenticated RPC endpoints
│   ├── email-link.md            # public Acknowledge link + page
│   ├── evidence-export.md       # ZIP / CSV / PDF format
│   └── realtime-mcp-email.md    # websockets, MCP tools, emails, notifications, audit events
├── checklists/requirements.md   # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
shared/
├── types/team.ts                  # + TeamPreference.PolicyAcknowledgements
├── types/plans.ts                 # + PlanFeature.PolicyAcknowledgements
├── types/notifications.ts         # + NotificationEventType.RequestAcknowledgement
├── types/fileOperations.ts        # + FileOperationFormat.AcknowledgementEvidence
├── types/acknowledgements.ts      # NEW: AcknowledgementMethod, RequestState, ReportStatus, SkipReason enums
├── utils/csv.ts (+ .test.ts)      # extend sanitizeValue for leading TAB/CR
└── env.ts                         # + POLICY_ACKNOWLEDGEMENTS_ENABLED (public)

server/
├── env.ts                                         # + POLICY_ACKNOWLEDGEMENTS_ENABLED
├── errors.ts                                      # + AcknowledgementVersionChangedError, AcknowledgementLinkInvalidError
├── types.ts                                       # + AcknowledgementRequestEvent, AcknowledgementEvent
├── migrations/<ts>-create-acknowledgements.js     # 7 tables + indexes
├── migrations/<ts>-add-acknowledgement-to-notifications.js
├── models/
│   ├── AcknowledgementRequest.ts (+ .test.ts)
│   ├── AcknowledgementRound.ts
│   ├── AcknowledgementAudienceMember.ts
│   ├── AcknowledgementAccessGrant.ts
│   ├── AcknowledgementDocumentVersion.ts (+ .test.ts)
│   ├── AcknowledgementResponse.ts (+ .test.ts)    # immutability hooks
│   ├── AcknowledgementDelivery.ts
│   ├── helpers/AcknowledgementHelper.ts (+ .test.ts)        # availability, progress, status, audience resolution
│   ├── helpers/AcknowledgementAccessHelper.ts (+ .test.ts)  # bulk "who cannot read", grant/revoke
│   ├── helpers/AcknowledgementVersionHelper.ts (+ .test.ts) # fingerprint + snapshot upsert
│   └── index.ts                                   # export new models
├── commands/
│   ├── acknowledgementRequestCreator.ts (+ .test.ts)
│   ├── acknowledgementRequestUpdater.ts (+ .test.ts)        # audience/due/message, newRound, close, withdraw
│   ├── acknowledgementRecorder.ts (+ .test.ts)              # confirm (app/email), in-person, CSV import
│   └── teamPermanentDeleter.ts                              # + delete acknowledgement tables
├── policies/acknowledgementRequest.ts (+ .test.ts), policies/document.ts (+ requestAcknowledgement), policies/fileOperation.ts (evidence source check), policies/index.ts
├── presenters/acknowledgementRequest.ts, presenters/acknowledgementReport.ts, presenters/index.ts
├── routes/api/
│   ├── acknowledgementRequests/{index,acknowledgementRequests,schema}.ts (+ .test.ts)
│   ├── acknowledgements/{index,acknowledgements,schema}.ts (+ .test.ts)
│   ├── acknowledgementLinks/{index,acknowledgementLinks,schema}.ts (+ .test.ts)   # unauthenticated
│   └── index.ts                                   # mount routers
├── utils/
│   ├── AcknowledgementLinkHelper.ts (+ .test.ts)  # HKDF key, sign/verify/load
│   └── AcknowledgementPdfRenderer.ts (+ .test.ts) # pdfkit renderer
├── emails/templates/
│   ├── AcknowledgementRequestEmail.tsx
│   ├── AcknowledgementReminderEmail.tsx
│   ├── AcknowledgementOwnerNoticeEmail.tsx
│   └── index.ts
├── queues/
│   ├── processors/AcknowledgementAudienceProcessor.ts (+ .test.ts)  # groups.add_user/remove_user/delete, users.suspend/delete, documents.archive/delete
│   ├── processors/WebsocketsProcessor.ts           # + acknowledgement events (aggregate only)
│   ├── processors/FileOperationCreatedProcessor.ts # + evidence format
│   ├── tasks/AcknowledgementRequestNotificationsTask.ts (+ .test.ts) # first email + in-app notification fan-out
│   ├── tasks/AcknowledgementRemindersTask.ts (+ .test.ts)            # hourly CronTask
│   ├── tasks/CloseExpiredAcknowledgementRequestsTask.ts (+ .test.ts) # daily CronTask
│   ├── tasks/ExportAcknowledgementEvidenceTask.ts (+ .test.ts)       # extends ExportTask
│   └── tasks/DocumentAddUserNotificationsTask.ts   # skip acknowledgement grants
├── routes/app.ts / routes/index.ts                 # /acknowledge/:token headers (no-referrer, noindex), log masking
└── mcp/tools/acknowledgements.ts (+ .test.ts), mcp/index.ts

app/
├── models/AcknowledgementRequest.ts
├── stores/AcknowledgementRequestsStore.ts, stores/RootStore.ts
├── actions/definitions/acknowledgements.tsx        # Request acknowledgement, Record in person, Nudge, Export, Close, Withdraw, Ask everyone again
├── scenes/Document/components/Acknowledgements/
│   ├── AcknowledgementBanner.tsx                   # rendered from Document.tsx/Notices
│   ├── RequestAcknowledgementDialog.tsx            # audience picker + live count + access summary
│   ├── ManageAcknowledgementDialog.tsx             # edit audience/due/message
│   ├── RecordInPersonDialog.tsx                    # picker + CSV upload results
│   └── AcknowledgementReport.tsx                   # Report tab beside History (/doc/:slug/acknowledgements)
├── scenes/Acknowledge/index.tsx                    # public /acknowledge/:token page
├── components/Sidebar/components/ToConfirm.tsx     # To confirm list (sidebar section, hidden when empty)
├── scenes/Settings/Details.tsx                     # workspace toggle (beside other TeamPreference switches)
├── routes/index.tsx, routes/authenticated.tsx      # new routes
└── utils/routeHelpers.ts                           # documentAcknowledgementsPath()
```

**Structure Decision**: Use the existing web-application monorepo layout (`server/`, `app/`, `shared/`). Everything lives in
core (research R1), with collocated tests and no new top-level directories.

## Phase 0: Research (complete)

See [research.md](./research.md). There were no `NEEDS CLARIFICATION` items in the Technical Context. Twenty-two decisions are recorded, including:
gating (R2), the owner and permission matrix (R3), concurrency invariants (R4, R11), audience materialisation (R5), version
fingerprints and snapshots (R7), the email-link token (R8, R9), access grants and revocation (R14), privacy across channels
(R15), and evidence export with a pdfkit renderer (R17).

## Phase 1: Design & Contracts (complete)

- [data-model.md](./data-model.md): entities, columns, indexes, state transitions, derived statuses and validation.
- [contracts/api.md](./contracts/api.md): authenticated RPC endpoints.
- [contracts/email-link.md](./contracts/email-link.md): public link format, page and endpoints.
- [contracts/evidence-export.md](./contracts/evidence-export.md): ZIP, CSV and PDF format.
- [contracts/realtime-mcp-email.md](./contracts/realtime-mcp-email.md): websockets, MCP, emails, notifications and audit events.
- [quickstart.md](./quickstart.md): 27 validation scenarios mapped to spec requirements.

**Post-design Constitution Check**: re-evaluated above (column "Post-design"). All gates pass.

## Delivery order (input for /speckit-tasks)

1. Foundations: shared types, env, migrations, models with immutability, availability helper, policies.
2. US1 (P1): create, info, list, confirm, banner, To confirm list, live progress.
3. US2 (P1): link helper, public endpoints and page, request and reminder emails, delivery ledger, reminder cron.
4. US3 (P1): report endpoint and UI, nudge, evidence export, PDF renderer, CSV hardening.
5. US7 (P2): access preview, grant and revoke. Needed before US1 ships to audiences with guests.
6. US5 (P2): update audience/due/message, new round, close, withdraw, auto-close, group processor.
7. US4 (P2): in-person picker and CSV import.
8. US6 (P3): packs.
9. Cross-cutting: MCP tools, audit events, workspace toggle, team deleter, rate limits.

## Complexity Tracking

> No constitution violations. Notable choices, recorded for reviewers:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|--------|------------|-------------------------------------|
| New dependency `pdfkit` | FR-042 requires PDFs, and this edition has no PDF renderer (`documents.export` refuses PDF) | Headless Chromium is too heavy for self-hosted images. HTML does not meet FR-042 |
| Own version snapshot table instead of `revisions` | Revisions lag the live document and are destroyed on permanent delete, which breaks "exact version" and 7-year retention | Referencing `revisions.id` or `revisionCount` (R7) |
| Materialised audience table | Needed for history, per-member links, grants, O(1) banner lookup and reminders at 10,000 scale | On-the-fly resolution from sources (R5) |
| Delivery ledger table | DB-enforced "one per slot" and "one per day" guarantees across retries | Redis throttling or a `lastRemindedAt` column (R13) |
