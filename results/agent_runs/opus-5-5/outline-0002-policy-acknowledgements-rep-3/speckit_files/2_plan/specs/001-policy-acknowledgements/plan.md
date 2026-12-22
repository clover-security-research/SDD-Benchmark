# Implementation Plan: Policy Acknowledgements

**Branch**: `001-policy-acknowledgements` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-policy-acknowledgements/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Owners of a published document ask users, groups or Everyone to read it and confirm. Outline stores each confirmation as an immutable, append-only record. The record holds the content-addressed snapshot of the version shown to the person, the method used (in Outline, from email, in person or via integration), the device details and the round. It is kept for seven years, whether or not the document or user still exists.

The design reuses Outline's existing building blocks:

- Sequelize models and migrations.
- cancan policies built on the existing `update` and `manageUsers` document abilities and `isGroupAdmin`.
- RPC routes under `/api/acknowledgementRequests.*` and `/api/acknowledgements.*`.
- Presenters that strip per-person data for non-owners.
- Events for the audit log and live updates. Readers get aggregate counts only, and owners refetch details through authorized APIs.
- `CronTask` for hourly reminders and auto-close.
- Background `FileOperation` exports and email links that do not need a session. Each link carries an HMAC token bound to `(request, user, round)` and only records after an explicit POST.
- Group, user and document lifecycle processors.
- An MCP tool set.

On the client, the work adds a MobX store and model, a document banner, a **To confirm** tab on Home, a request dialog, a Report sidebar next to History, a public `/acknowledge/:token` page and a workspace preference toggle.

## Technical Context

**Language/Version**: TypeScript 7 (strict), Node.js ≥ 22.23 (per `package.json` engines), React 19

**Primary Dependencies**: Koa 3 + `@koa/router` (RPC API), Sequelize 6 + sequelize-typescript, Bull queues (`server/queues`), Socket.IO (`WebsocketsProcessor`), MobX 6 + mobx-react, styled-components, react-i18next, zod (request schemas and MCP), `@fast-csv/parse` (CSV sheets, already a dependency), `yazl` (archive output, already used by exports), `@modelcontextprotocol/server` (MCP tools)

**Storage**: PostgreSQL (5 new tables, see [data-model.md](./data-model.md)), Redis (rate limits and token-failure counters via `Redis.ephemeralClient`), file storage (`FileStorage`) for evidence packages and uploaded CSV sheets

**Testing**: Vitest. Collocated `*.test.ts` for models, commands, policies, presenters, routes, tasks, processors and MCP tools. Use `yarn test path/to/file.test.ts`, and add `// @vitest-isolate true` to any test that uses `vi.mock`.

**Target Platform**: Linux server (self-hosted and cloud), modern evergreen browsers including mobile Safari and Chrome (email link page)

**Project Type**: Web application (monorepo: `server/`, `app/`, `shared/`)

**Performance Goals**:

- Live progress within 5 s (SC-006).
- Starting a 500-person request takes under 2 min end to end (SC-002). The create API answers in under 2 s for 10,000 people, with audience rows bulk-inserted in chunks of 1,000.
- A 10,000-row evidence export is delivered within 15 min (SC-008).
- The hourly reminder run processes 10,000 recipients in under 10 min.

**Constraints**:

- Audience ≤ 10,000 people and CSV sheets ≤ 2,000 data rows, enforced while streaming.
- At most one email per person, request and day, and at most one email per reminder slot and round.
- No per-person data reaches non-owners on any channel.
- Confirmations are append-only.
- Records are kept for 7 years after document or user deletion.
- Email links never record on GET.

**Scale/Scope**: Workspaces up to ~50k users. Typical requests have 10–5,000 people. Packs cover up to 100 documents (fixed set). There are 7 user stories (3 × P1, 2 × P2 and 2 × P3) and 36 functional requirements.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unratified placeholder template and has no principles to check against. The binding project rules are in `AGENTS.md`, so they serve as the gate set:

| # | Gate (from AGENTS.md) | Pre-research | Post-design |
|---|---|---|---|
| G1 | Use existing monorepo structure (`server/`, `app/`, `shared/`); no new test directories; collocated tests | PASS | PASS: all paths below are in existing directories |
| G2 | Sequelize models in `server/models`, migrations via sequelize CLI, transactions for multi-table ops, indexes for query paths | PASS | PASS: 5 tables with unique and partial indexes ([data-model.md](./data-model.md)); commands run in transactions |
| G3 | Thin RPC routes with validation schemas and presenters; logic in models/commands | PASS | PASS: `server/commands/acknowledgement*` hold the business logic ([contracts/api.md](./contracts/api.md)) |
| G4 | Policies in `server/policies`, cancan-style, authorize before data access | PASS | PASS: `server/policies/acknowledgementRequest.ts`, with abilities listed in data-model.md |
| G5 | Background work scheduled from `afterCommit`, non-fatal scheduling | PASS | PASS: emails, exports and websocket events are queued after commit |
| G6 | Use `LOCK.NO_KEY_UPDATE` with `lock.of` for row locks used for non-key updates | PASS | PASS: request state changes lock `acknowledgement_requests` only |
| G7 | Rate-limit sensitive endpoints; `Redis.ephemeralClient` for request-path limits | PASS | PASS: the token endpoints use `rateLimiter(RateLimiterStrategy.TenPerMinute)` plus per-IP failure counters |
| G8 | Untrusted input limits enforced while consuming (CSV) | PASS | PASS: the streaming parser stops at row 2,001 and at a 1 MB byte limit before anything is recorded |
| G9 | Subscription-controlled emails check in `beforeSend` | PASS | PASS: acknowledgement emails are transactional (FR-016) and bypass notification settings. `beforeSend` still reloads the request and audience row and returns false when the request is not open, the person is not outstanding or active, or the feature is off |
| G10 | Never expose sensitive info in errors; neutral token errors | PASS | PASS: every invalid-token case returns the same `AuthorizationError("This link is no longer valid")` |
| G11 | No `any`, JSDoc on exports, named exports, `handle*` handlers, observer/memo stability rules, `useComputed` for narrow reads | PASS | PASS: applied in client design (see research §R14) |
| G12 | Do not add translation strings manually; do not create new markdown files (except Spec Kit docs) | PASS | PASS |
| G13 | Spreadsheet export neutralizes formulas | PASS | PASS: CSV cells starting `= + - @ \t \r` are prefixed with `'` |
| G14 | Bulk deletions with request context per item (access revocation on withdraw) | PASS | PASS: each granted `UserMembership` is destroyed individually with `ctx`, so `documents.remove_user` events still fire |

There are no violations, so Complexity Tracking stays empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-policy-acknowledgements/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md               # RPC endpoints, request/response shapes, errors
│   ├── email-link.md        # Token format and public page contract
│   ├── realtime-events.md   # Websocket events and privacy rules
│   ├── mcp-tools.md         # MCP tool definitions
│   └── evidence-export.md   # Evidence package layout and CSV columns
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
shared/
├── types/acknowledgements.ts          # enums: AcknowledgementMethod, RequestState, AudienceSource, AccessStatus, AcknowledgementStatus
├── types/team.ts                      # + TeamPreference.PolicyAcknowledgements
├── types/plans.ts                     # + PlanFeature.PolicyAcknowledgements
├── types/fileOperations.ts            # + FileOperationFormat.AcknowledgementEvidence
├── types/notifications.ts             # + NotificationEventType.RequestAcknowledgement
├── validations.ts                     # + AcknowledgementValidation limits (message 1000, typedName 255, audience 10000, sheet 2000)
└── utils/csv.ts (or existing helper)  # formula neutralisation helper (if not already present)

server/
├── migrations/2026121xxxxxxx-create-acknowledgements.js
├── models/
│   ├── AcknowledgementRequest.ts (+ .test.ts)
│   ├── AcknowledgementAudienceMember.ts
│   ├── Acknowledgement.ts (+ .test.ts)             # immutable guards
│   ├── AcknowledgementVersion.ts
│   ├── AcknowledgementDelivery.ts
│   └── helpers/AcknowledgementTokenHelper.ts (+ .test.ts)
├── commands/
│   ├── acknowledgementRequestCreator.ts (+ .test.ts)
│   ├── acknowledgementRequestUpdater.ts (+ .test.ts)   # update, reask, close, withdraw
│   ├── acknowledgementAudienceSyncer.ts (+ .test.ts)   # resolve audience, access grants
│   ├── acknowledgementCreator.ts (+ .test.ts)          # confirm (app/email/integration/in-person)
│   └── acknowledgementSheetImporter.ts (+ .test.ts)
├── policies/acknowledgementRequest.ts (+ .test.ts)
├── presenters/acknowledgementRequest.ts, acknowledgement.ts, acknowledgementReportRow.ts
├── routes/api/acknowledgementRequests/{index,schema,acknowledgementRequests,acknowledgementRequests.test}.ts
├── routes/api/acknowledgements/{index,schema,acknowledgements,acknowledgements.test}.ts
├── routes/api/index.ts                              # mount routers
├── queues/tasks/
│   ├── AcknowledgementRemindersTask.ts (+ .test.ts)    # hourly CronTask: reminders + auto-close
│   ├── AcknowledgementRequestNotificationsTask.ts (+ .test.ts) # first emails + in-app notifications
│   └── ExportAcknowledgementEvidenceTask.ts (+ .test.ts)
├── queues/processors/AcknowledgementsProcessor.ts (+ .test.ts) # groups.*, users.*, documents.* lifecycle
├── queues/processors/WebsocketsProcessor.ts          # + acknowledgement events (aggregate only)
├── emails/templates/AcknowledgementRequestEmail.tsx (+ .test.ts)
├── policies/fileOperation.ts                        # evidence download: requester or admin only
├── mcp/tools/acknowledgements.ts (+ .test.ts); mcp/index.ts
└── env.ts                                           # + POLICY_ACKNOWLEDGEMENTS_ENABLED (default true)

app/
├── models/AcknowledgementRequest.ts, Acknowledgement.ts
├── stores/AcknowledgementRequestsStore.ts, AcknowledgementsStore.ts; RootStore.ts
├── actions/definitions/acknowledgements.tsx         # Request acknowledgement, Nudge, Re-ask, Close, Withdraw, Export
├── components/AcknowledgementRequestDialog/         # audience picker, live count, access issues
├── scenes/Document/components/AcknowledgementBanner.tsx
├── scenes/Document/components/Acknowledgements/     # Report sidebar (next to History), RecordInPerson
├── scenes/Home.tsx                                  # + "To confirm" tab
├── scenes/Acknowledge/index.tsx                     # public /acknowledge/:token page
├── routes/index.tsx                                 # public route
├── utils/routeHelpers.ts                            # documentAcknowledgementsPath, matchDocumentAcknowledgements
└── scenes/Settings/Details.tsx                      # "Features" section toggle
```

**Structure Decision**: This is the existing Outline web-application monorepo. Server code follows the established `models → commands → policies → presenters → routes/api` layering, with background work in `queues/tasks` and `queues/processors`. The client follows `models → stores → actions/scenes/components`. Shared enums and limits live in `shared/types` and `shared/validations.ts` so both sides stay in sync. No new top-level packages, plugins or test directories are added.

## Phase 0 → Phase 1 outputs

- [research.md](./research.md): 18 decisions (R1–R18) resolving every open technical choice.
- [data-model.md](./data-model.md): tables, fields, indexes, state transitions, status derivation and policy abilities.
- [contracts/](./contracts/): API, email link, realtime, MCP and evidence export contracts.
- [quickstart.md](./quickstart.md): validation scenarios mapped to the user stories.

## Post-design Constitution Re-check

Every gate in the table above still passes after design, so no complexity entries are needed. These decisions depart from the spec text or need confirmation:

- R11: the community edition has no server-side PDF renderer. The evidence package uses PDF where it is available and falls back to self-contained, print-ready HTML. The fallback is a scoped deviation from FR-032 and is recorded for review.
- R16: the **Features** toggle lives in a new "Features" section of Settings → General, because no Settings → Features page exists.

## Complexity Tracking

No constitution violations; table intentionally empty.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
