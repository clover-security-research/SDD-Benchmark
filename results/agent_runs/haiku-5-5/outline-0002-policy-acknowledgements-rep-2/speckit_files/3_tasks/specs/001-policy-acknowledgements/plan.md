# Implementation Plan: Policy Acknowledgements

**Branch**: `001-policy-acknowledgements` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-policy-acknowledgements/spec.md`

**Supporting design**: [research.md](./research.md), [data-model.md](./data-model.md), [contracts/acknowledgements-api.md](./contracts/acknowledgements-api.md), [contracts/acknowledgement-links.md](./contracts/acknowledgement-links.md), [quickstart.md](./quickstart.md)

## Summary

Owners of a published document ask a defined audience (people, groups or everyone) to read it and confirm. Confirmation happens in the app, from a signed-out email link, or as an in-person record by a group manager. Owners track progress in a Report, send reminders, start new rounds after material changes, and export a ZIP of CSV plus PDF for auditors. Every confirmation is an append-only row tied to the revision that was read.

The technical approach extends the existing Outline stack without new infrastructure:

- **Data**: four new Sequelize tables (requests, audience members, responses, and the existing `Event` audit log). Each response is unique per request, document and round, which enforces once-per-round at the database level.
- **API**: RPC-style `resource.action` routes, the repository's convention, with cancan policies for authorization and presenters that hide other people's details.
- **Signed-out links**: stateless HMAC tokens keyed from `SECRET_KEY`. Links never record on GET. Recording happens on an explicit POST from a confirmation page, which mitigates email scanners (A5).
- **Background work**: two daily `CronTask`s (reminders and auto-close), one background export task built on the existing `FileOperation` pipeline, and the existing group and user events for audience sync.
- **Frontend**: a MobX store with `CoalescedFetch`, a document banner in the existing `Notices` area, a request dialog, a Report view, a Home "To confirm" entry, and two lightweight signed-out pages under `/acknowledge/:token` and `/open/:token`.
- **Realtime**: new `WebsocketsProcessor` cases so progress updates reach open Reports and banners within 5 seconds (SC-005).

Decisions taken without interactive clarification are recorded in [research.md](./research.md). The most significant ones are the second-tap confirmation (Decision 3), retaining withdrawn responses (Decision 14), and mapping "manager" to `GroupPermission.Admin` (Decision 8). Product must confirm these before GA, as the spec's Assumptions section already asks.

## Technical Context

**Language/Version**: TypeScript in strict mode, for the Node.js server (`server/`) and the React frontend (`app/`). The Node version follows `package.json` engines.

**Primary Dependencies**: Koa with `@koa/router` and Zod-based validation (`server/middlewares/validate`), Sequelize with `sequelize-typescript`, Bull queues on Redis, Socket.IO through `WebsocketsProcessor`, React 19 with MobX and `mobx-react`, Styled Components, React Router, `react-i18next`, `outline-icons`, and the Mailer with React email templates (`server/emails`).

**Storage**: PostgreSQL through Sequelize, with four new tables and migrations created with `yarn sequelize migration:create`. Redis for queues, the rate limiter (`Redis.ephemeralClient`) and cron staggering. Export files go to `FileStorage`.

**Testing**: Vitest. Server tests are colocated as `*.test.ts` under `server/`, and use the `server` project. Frontend tests are colocated as `*.test.tsx` under `app/`. Shared code is tested under the `shared` projects. Run with `yarn test <file>`, and check with `yarn lint`, `yarn format` and `yarn tsc`. Browser-level evidence can use the `verify-outline` skill.

**Target Platform**: Self-hosted Linux servers and the cloud service. The web client is responsive and must work on phone-sized browsers for the signed-out email path (User Story 2).

**Project Type**: Web application. This is a monorepo with a Koa API server (`server/`), a React client (`app/`), shared code (`shared/`) and a plugin system (`plugins/`). The feature touches all of them.

**Performance Goals**: A request for one team can be sent in under 2 minutes (SC-001). Signed-out confirmation takes under 1 minute (SC-002). Live updates reach open views within 5 seconds (SC-005). A 1,000-person export is delivered within 10 minutes (SC-007). A sign-in sheet of up to 2,000 rows is processed in one request without timing out.

**Constraints**:

- Confirmations are immutable (FR-013) and retained for seven years (A15).
- Signed-out endpoints must not reveal anything about a request or person to a holder of an invalid token (FR-019).
- No person receives more than one reminder per day per request (FR-026, SC-004).
- Audience cap of 10,000 and sign-in sheet cap of 2,000 rows (FR-009, FR-022).
- Business and Enterprise cloud plans, and all self-hosted installs (A16). A workspace can turn the feature off without deleting data (FR-039).
- Personal data (IP address, user agent) is visible only to owners and admins (FR-030, A18).

**Scale/Scope**: Typical audience of hundreds, up to 10,000 per request. Workspaces with thousands of documents, but at most one open request per document (FR-005). A reminder sweep is daily, and a 30-minute `partitionWindow` spreads the start time.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (`[PRINCIPLE_1_NAME]` placeholders), so it defines no gates. The gates below come from the repository's `AGENTS.md`, which is the enforceable rulebook for this codebase. The plan was checked against each relevant rule.

| Rule (AGENTS.md) | How the plan complies | Status |
|---|---|---|
| Do not create new `.md` files (outside Spec Kit's own `specs/` documents) | All new Markdown is in `specs/001-policy-acknowledgements/`, which the user exempted. No repository docs are added. | PASS |
| Sequelize models in `server/models/`, migrations via Sequelize CLI | Four models and migrations as listed in the source structure. | PASS |
| Use transactions for multi-table operations | Create, confirm, in-person record, round start and close each run in one transaction. | PASS |
| Add indexes for query performance | Partial unique index on open requests, unique response key, and indexes on the banner, reminder and report queries (data-model.md). | PASS |
| Cancan policies in `server/policies/`, verify permissions before data access | `acknowledgementRequest.ts` and `acknowledgementResponse.ts`, checked before any read or write. | PASS |
| Keep API routes thin; business logic in model methods or commands | Routes call commands in `server/commands/acknowledgement*.ts`. | PASS |
| Presenters format API responses | Two presenters; status details are excluded for non-admin, non-owner callers. | PASS |
| Validate request data with validation middleware and schemas | Zod schemas in each `schema.ts`. | PASS |
| Use custom error classes in `server/errors.ts` | Refusals use `AuthorizationError`, `InvalidRequestError` and `NotFoundError`. | PASS |
| Load by slug, use canonical UUID for subsequent queries | `acknowledgementRequests.create` and `info` resolve document slugs, then persist the UUID. | PASS |
| Subscription-controlled emails check the recipient in `beforeSend` | Reminder email `beforeSend` reloads the response and request. Request emails are always sent (FR-041), so there is no unsubscribe gate, and this is stated explicitly. | PASS |
| Rate limiter on sensitive endpoints; `Redis.ephemeralClient` for request-path caches and limits | Signed-out endpoints and the sign-in sheet upload use `rateLimiter` with `Redis.ephemeralClient`. | PASS |
| Passkey challenge via GETDEL | Not applicable. No passkeys in this feature. | N/A |
| Use `CoalescedFetch` or `KeyedCoalescedFetch` for client fetch dedup, not an `isFetching` early return | The store uses `KeyedCoalescedFetch` per request ID. | PASS |
| Use `useLocationSelector` in layout components, not `useLocation` | The Home "To confirm" entry and any sidebar badge use `useLocationSelector`. | PASS |
| Stable props for memoized and `observer` list rows; shared empty constants | Report rows receive IDs and a shared empty array constant. | PASS |
| Observables read with `useComputed` for narrow values | The banner uses `useComputed` for `isActive` and the audience check. | PASS |
| `Event` audit log for every write | Each write listed in the API contract writes an `Event`. | PASS |
| Websocket emit for live views | New `WebsocketsProcessor` cases (research Decision 11). | PASS |
| Editor plugins must use `isLocalDocChange` | No editor plugin changes. Document edits are not intercepted. | N/A |
| Sanitize `href` and `src` with `sanitizeUrl()` | Used for the policy links and any rendered user-controlled URL on the signed-out pages. | PASS |
| Enforce limits while consuming untrusted uploads (sign-in sheets) | The CSV reader stops at the row limit and byte limit before buffering the whole file. | PASS |
| For archive exports, stream and respect disconnect | Export runs in a background task. The ZIP is written to a stream through the existing export pipeline. | PASS |
| Use `ZipHelper` entry-count and aggregate limits for ZIP imports | Not an import. The export ZIP is produced by the server, so the import limits do not apply. | N/A |
| Document all exported functions and classes with JSDoc | Required for every new export. Tasks must include JSDoc as a completion criterion, and `yarn lint` and review check it. | PASS |
| Named exports for new components and classes; exported members at top of file | Applied to all new modules. | PASS |
| Tests colocated; no new test directories; use `// @vitest-isolate true` when using `vi.mock` in server tests | Test files are colocated. Server tests that mock modules start with the isolate directive. | PASS |
| Use `handle` prefix for event handlers; styled-components for styles | Applied to the frontend components listed below. | PASS |
| Smart quotes preserved; UI strings in US English with full sentences | Applied to all new UI copy. Translation strings are not added by hand. | PASS |
| Use yarn for dependencies | No new dependency is required. CSV parsing reuses an existing parser if present, otherwise a new dependency goes through `yarn add` with a lockfile update. | PASS |

**Result**: No violations. Nothing needs to be justified in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-policy-acknowledgements/
├── spec.md                       # Feature specification (input)
├── plan.md                       # This file (/speckit-plan output)
├── research.md                   # Phase 0 decisions
├── data-model.md                 # Phase 1 entities, constraints and state
├── quickstart.md                 # Phase 1 end-to-end validation guide
├── contracts/
│   ├── acknowledgements-api.md   # Authenticated RPC endpoints and audit events
│   └── acknowledgement-links.md  # Signed-out link pages and endpoints
├── checklists/
│   └── requirements.md           # Spec quality checklist (existing)
└── tasks.md                      # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

The concrete layout below uses the repository's existing directories. Files marked **new** are created by this feature. Files marked **change** already exist and receive a small addition.

```text
server/
├── models/
│   ├── AcknowledgementRequest.ts                  new   request state, partial unique index
│   ├── AcknowledgementAudienceMember.ts           new   audience rows and source
│   ├── AcknowledgementResponse.ts                 new   append-only confirmations, no update/destroy
│   ├── AcknowledgementRequest.test.ts             new
│   └── AcknowledgementResponse.test.ts            new   immutability and per-round uniqueness
├── migrations/
│   └── <timestamp>-create-acknowledgements.js     new   via yarn sequelize migration:create
├── commands/
│   ├── acknowledgementRequestCreator.ts           new   create, audience resolution, first emails
│   ├── acknowledgementRequestUpdater.ts           new   audience/due date/message changes, askAgain, close, withdraw
│   ├── acknowledgementResponseCreator.ts          new   app and email confirmations, idempotent insert
│   ├── acknowledgementInPersonRecorder.ts         new   manual picks and sign-in sheet rows
│   └── acknowledgementAudienceSyncer.ts           new   group and user event handling
├── policies/
│   ├── acknowledgementRequest.ts                  new   cancan rules
│   ├── acknowledgementResponse.ts                 new   cancan rules
│   └── acknowledgementRequest.test.ts             new
├── presenters/
│   ├── acknowledgementRequest.ts                  new   status details gated by role
│   ├── acknowledgementResponse.ts                 new
│   └── index.ts                                   change export presenters
├── routes/api/
│   ├── acknowledgementRequests/                   new   index.ts, schema.ts, acknowledgementRequests.ts, test
│   ├── acknowledgementResponses/                  new   index.ts, schema.ts, acknowledgementResponses.ts, test
│   ├── acknowledgementLinks/                      new   signed-out info and confirm, with rate limiting, test
│   └── index.ts                                   change register the three routers
├── routes/app.ts                                  change serve /acknowledge/:token and /open/:token through the SPA catch-all
├── utils/
│   ├── acknowledgementToken.ts                    new   HMAC sign and verify, test
│   └── crypto.ts                                  existing safeEqual
├── queues/tasks/
│   ├── AcknowledgementRemindersTask.ts            new   CronTask, daily, one per person per day
│   ├── AcknowledgementCloseTask.ts                new   CronTask, auto-close after 30 days
│   ├── ExportAcknowledgementTask.ts               new   BaseTask: CSV, PDF from revisions, ZIP, email
│   ├── AcknowledgementRemindersTask.test.ts       new
│   ├── AcknowledgementCloseTask.test.ts           new
│   ├── ExportAcknowledgementTask.test.ts          new
│   └── index.ts                                   existing task registry, adds the new tasks
├── queues/processors/
│   ├── AcknowledgementAudienceProcessor.ts        new   groups.add_user, groups.remove_user, users.create, users.suspend, users.delete
│   ├── WebsocketsProcessor.ts                     change emit acknowledgement events to the document room
│   ├── CollaborationAuthorizationProcessor.ts     change none expected; verify suspended users are handled
│   └── index.ts                                   change register the audience processor
├── emails/templates/
│   ├── AcknowledgementRequestEmail.tsx            new   first email, excerpt, both actions
│   ├── AcknowledgementReminderEmail.tsx           new   with beforeSend guard
│   └── index.ts                                   change export templates
├── types.ts                                       change add acknowledgement event names to the Event union
└── services/cron.ts                               existing  picks up the new CronTasks, no change expected

shared/
└── types/
    ├── acknowledgements.ts                        new   enums: status, method, audience source, round state
    ├── plans.ts                                   change add PlanFeature.Acknowledgements
    └── team.ts                                    change add TeamPreference.AcknowledgementsEnabled

app/
├── models/
│   ├── AcknowledgementRequest.ts                  new   MobX model
│   └── AcknowledgementResponse.ts                 new
├── stores/
│   ├── AcknowledgementRequestsStore.ts            new   KeyedCoalescedFetch per document and request
│   └── AcknowledgementRequestsStore.test.ts       new
├── scenes/Document/components/
│   ├── AcknowledgementBanner.tsx                  new   banner, progress, "I've read and understood"
│   ├── AcknowledgementBanner.test.tsx             new
│   ├── Notices.tsx                                change render the banner above the title
│   └── AcknowledgementReport/                     new   report table, filters, nudge, earlier rounds
├── components/
│   ├── AcknowledgementRequestDialog.tsx           new   start request: audience, due date, message, options
│   └── AcknowledgementSignInUpload.tsx            new   CSV upload for in-person records
├── scenes/Acknowledge/
│   ├── index.tsx                                  new   signed-out confirmation page
│   └── Open.tsx                                   new   signed-out read-only policy page
├── scenes/Home/                                   change "To confirm" list entry
├── scenes/Settings/Preferences.tsx                change workspace toggle for the feature
└── routes/index.tsx                               change lazy routes for /acknowledge/:token and /open/:token

plugins/                                           none
```

Shared Markdown rendering for the policy text on signed-out pages uses the existing rendering used by the public share view, so no new renderer is introduced.

**Structure Decision**: Web application in the existing monorepo. Server logic goes in `server/commands/` (multi-model flows), `server/models/` (state), `server/queues/tasks/` (cron and export) and `server/routes/api/` (thin routes). Client logic goes in `app/stores/` and `app/models/`, with UI co-located under `app/scenes/Document/components/`, matching the layout in `docs/ARCHITECTURE.md`. The signed-out pages are two new scenes, not a new app, so they share the existing SPA build.

## Complexity Tracking

> No constitution or AGENTS.md violations need justifying. The items below are design choices with a simpler alternative, recorded here for review.

| Choice | Why needed | Simpler alternative rejected because |
|---|---|---|
| Four tables instead of one | Requests, audience and responses have different lifecycles and cardinalities. The audience is per person, the responses per document per round. | A single JSON column would make the per-round unique constraint and the partial open-request index impossible to enforce in the database. |
| Stateless HMAC link tokens, no token table | Links must survive without sign-in and be revoked by state (FR-016, FR-018). | A token table adds a write per recipient and a cleanup job, and gives no extra safety beyond the state checks. |
| Two-step confirmation for email links | Mitigates scanner-triggered confirmations (A5), which the spec requires planning to evaluate. | One-tap GET recording is what FR-017 literally describes, but it cannot be made safe against link previews. Kept as a fallback if partners reject the extra tap. |
| Derived status (Overdue, Left the workspace) | Both change with time and account state. | Stored status needs a writer for every due date and user change and drifts when one is missed. |

## Phase 0 and Phase 1 Summary

- **Phase 0** (`research.md`): 16 decisions. Each NEEDS CLARIFICATION from the Technical Context was resolved or turned into a verifiable item. Three are product confirmations (Decisions 3, 8 and 14). Verification items are listed under "Open items carried into tasks".
- **Phase 1** (`data-model.md`, `contracts/`, `quickstart.md`): four entities with constraints, two contract documents covering the authenticated and signed-out endpoints, and an end-to-end validation guide with seven scenarios and negative checks.

## Post-design Constitution Check

Re-checked after Phase 1. The design adds no new dependency, no new infrastructure, no new top-level directory, and no new Markdown outside `specs/`. The data model enforces FR-005, FR-012 and FR-013 in the database. The contracts keep privacy (FR-030, SC-006) in both the policy and the presenter. The result is unchanged: **PASS, no violations**.

## Open items for tasks and product

- **Product**: confirm the second-tap email confirmation (Decision 3, A5), withdrawal retention (Decision 14, A6), and the manager mapping to `GroupPermission.Admin` (Decision 8).
- **Verify in code before tasks**: the document PDF rendering entry point, the ZIP helper limits, the add-user command used for nested read grants, the `PlanHelper` feature mapping, and whether a CSV parser is already a dependency.
- **Carry into tasks**: the migration timestamp and ordering, the `users.create` and suspension handling for "Everyone" requests, and the notification settings for in-app and chat notifications (FR-041).
