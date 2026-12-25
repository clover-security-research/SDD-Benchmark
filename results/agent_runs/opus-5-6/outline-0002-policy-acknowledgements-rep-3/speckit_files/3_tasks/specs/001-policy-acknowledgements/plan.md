# Implementation Plan: Policy Acknowledgements

**Branch**: `001-policy-acknowledgements` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-policy-acknowledgements/spec.md`

## Summary

Document owners ask people, groups or Everyone to confirm that they read a policy, and get a private report and an evidence export. The feature is built into the core app (`server/`, `app/`, `shared/`), not as a plugin, because it changes document access, permanent deletion, exports and the document screen.

The main design choices, with reasons in [research.md](./research.md):

- **Eight new tables** hold the request, its rounds, covered documents, recipients, permanent acknowledgements, confirmed text, email deliveries and access given. Evidence rows have no foreign key to documents, so permanent deletion cannot remove them (R1).
- **Text is recorded by fingerprint.** The client sends a hash of the text on screen. The server only accepts it if it matches text the server knows, otherwise it shows a fixed copy to confirm. Text from the client is never stored (R2).
- **One idempotent reconcile command** calculates the audience, access and first emails. Requests, group events and an hourly job all call it, so a missed event repairs itself (R3).
- **The email link opens a server-rendered page without JavaScript.** GET shows the policy, and only a form POST records (R5).
- **Live updates carry counts only.** Clients refetch, and the server decides what each person may see (R7).

## Technical Context

**Language/Version**: TypeScript 7.0 in strict mode, Node.js 22, 24 or 26 (`package.json` engines)

**Primary Dependencies**: Koa 3, Sequelize 6 with sequelize-typescript, Bull, Zod 4, socket.io, React 19, MobX 6, styled-components, ProseMirror/Y.js, `@fast-csv/parse`, `yazl`, `rate-limiter-flexible`, `@modelcontextprotocol/server`. No new dependencies.

**Storage**: PostgreSQL (8 new tables, 1 new column on `file_operations`), Redis (queues, rate limits, rendered HTML cache), existing file storage for the export ZIP

**Testing**: Vitest with collocated `.test.ts` files and `server/test/factories.ts`. The `verify-outline` skill covers browser checks.

**Target Platform**: Existing Outline web, worker, websockets and cron services, cloud and self-hosted. Responsive web client. The email page must work in any mobile browser.

**Project Type**: Web application in one repository

**Performance Goals**: Request to 10,000 people returns in under 5 seconds, and all first emails are queued within 1 hour (SC-008). Progress reaches open documents within 5 seconds (SC-009).

**Constraints**: No other person's data leaves the server for non-owners (FR-040). Evidence is kept for at least seven years and survives document and user deletion (FR-043, FR-044). At most one confirmation per person, document and round (FR-017). All dates are UTC.

**Scale/Scope**: 10,000 recipients per request, 250 documents per pack (R12), 2,000 rows per CSV. 16 API methods, 1 public page, 3 MCP tools, 3 cron tasks, 3 email templates, 1 document tab, 1 settings page.

No item is left as NEEDS CLARIFICATION.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The binding rules are those in `AGENTS.md`, used here as gates.

| Gate (from AGENTS.md) | Before research | After design | How the design meets it |
|---|---|---|---|
| No new Markdown files | Pass | Pass | Only Spec Kit documents under `specs/`, which the user exempted |
| No `any`, strict types, JSDoc on exports | Pass | Pass | Interfaces for all payloads, Zod schemas per route |
| Thin routes, commands for logic across models | Pass | Pass | Routes validate, authorize and call `server/commands/acknowledgements/*` |
| Authorize before data access, cancan policies | Pass | Pass | New `acknowledgementRequest` policy, checked on every call (contracts/api.md) |
| Use the loaded model's `id` after slug lookup | Pass | Pass | `documentId` accepts a slug and is resolved before use |
| Transactions, `LOCK.NO_KEY_UPDATE`, `lock.of` | Pass | Pass | Locking rules in data-model.md. Confirming needs `FOR SHARE` (R4) |
| Optional background work from `afterCommit` | Pass | Pass | Non-fatal scheduling, with the hourly job as the safety net |
| Recheck email eligibility in `beforeSend` | Pass | Pass | Both recipient emails reload and check the person (R6) |
| `Redis.ephemeralClient` for limits and caches | Pass | Pass | Invalid link attempts and rendered HTML |
| Limits enforced while reading untrusted files | Pass | Pass | CSV parsing stops at row 2,001 |
| Stream attachments with bounded buffering | Pass | Pass | Export inlines images one at a time, with a size limit |
| Translations are extracted, not hand-edited | Pass | Pass | All strings use `t()` |
| License controls are not weakened | Pass | Pass | One new entitlement is added. Existing ones are unchanged (R10) |

**Result**: no violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-policy-acknowledgements/
├── spec.md
├── plan.md              # This file
├── research.md          # Decisions R1 to R13
├── data-model.md        # Tables, states, locking
├── quickstart.md        # How to validate the feature
├── contracts/
│   ├── api.md           # RPC methods, access rules, MCP tools
│   ├── email-link.md    # Public confirmation page
│   ├── events-and-jobs.md  # Events, websockets, tasks, emails
│   ├── evidence-export.md  # ZIP and CSV format
│   └── ui.md            # Screens and client behaviour
├── checklists/requirements.md
└── tasks.md             # Created later by /speckit-tasks
```

### Source Code (repository root)

New files are marked `+`, changed files `~`. Tests sit next to the file they cover.

```text
shared/
├── types/  ~ plans.ts, team.ts, notifications.ts, fileOperations.ts, index.ts
│           + acknowledgements.ts            # state, status, method, delivery enums
├── constants.ts, validations.ts           ~ # preference default, limits
└── utils/  ~ PlanHelper.ts, EventHelper.ts, csv.ts
            + contentFingerprint.ts          # canonical form used by client and server

server/
├── migrations/      + create-acknowledgement-tables, add-acknowledgement-request-to-file-operations
├── models/          + AcknowledgementRequest, AcknowledgementRound, AcknowledgementRoundDocument,
│                      AcknowledgementRecipient, Acknowledgement, AcknowledgementVersion,
│                      AcknowledgementDelivery, AcknowledgementGrant
│                    ~ index.ts, FileOperation.ts, UserMembership.ts, Team.ts (TeamFlag)
│   └── helpers/     + AcknowledgementHelper.ts       # availability, link tokens, reminder dates
│                    + AcknowledgementQueryHelper.ts  # set-based access, status, counts
├── commands/        ~ documentPermanentDeleter.ts, teamPermanentDeleter.ts
│   └── acknowledgements/
│                    + requestCreator, requestUpdater, requestCloser, requestWithdrawer,
│                      roundStarter, audienceReconciler, acknowledgementCreator,
│                      briefingRecorder, versionResolver, reminderScheduler
├── policies/        + acknowledgementRequest.ts   ~ index.ts, fileOperation.ts
├── presenters/      + acknowledgementRequest.ts, acknowledgement.ts, acknowledgementRecipient.ts
├── routes/
│   ├── index.ts                ~
│   ├── acknowledge/            + index.tsx, schema.ts   # public page, no JavaScript
│   └── api/
│       ├── acknowledgementRequests/  + routes, schema
│       ├── acknowledgements/         + routes, schema
│       ├── attachments/attachments.ts, documents/documents.ts, teams/schema.ts, index.ts  ~
├── middlewares/csp.ts          ~ # script-free policy for the public page
├── mcp/             + tools/acknowledgements.ts   ~ index.ts
├── emails/templates/  ~ BaseEmail.tsx (afterSend)
│                    + AcknowledgementRequestedEmail, AcknowledgementReminderEmail,
│                      AcknowledgementExportEmail
├── queues/
│   ├── processors/  + AcknowledgementsProcessor.ts
│   │                ~ WebsocketsProcessor.ts, NotificationsProcessor.ts, EmailsProcessor.ts
│   └── tasks/       + ReconcileAcknowledgementAudienceTask, SendAcknowledgementEmailsTask,
│                      ProcessAcknowledgementRequestsTask (cron), ReconcileAcknowledgementsTask (cron),
│                      CleanupAcknowledgementVersionsTask (cron), ExportAcknowledgementsTask
│                    ~ ExportTask.ts, DocumentAddUserNotificationsTask.ts
├── errors.ts, types.ts, test/factories.ts  ~

plugins/webhooks/server/tasks/DeliverWebhookTask.ts  ~ # never delivers acknowledgement events

app/
├── models/          + AcknowledgementRequest.ts, AcknowledgementRecipient.ts
├── stores/          + AcknowledgementRequestsStore.ts, AcknowledgementRecipientsStore.ts   ~ RootStore.ts
├── components/
│   ├── WebsocketProvider.tsx   ~
│   ├── Acknowledgements/       + RequestDialog, AudienceInput, Report, RecordInPersonDialog,
│   │                             ConfirmTextDialog, AskAgainDialog, WithdrawDialog
│   └── Sidebar/                ~ App.tsx   + components/ToConfirm.tsx
├── scenes/
│   ├── Document/components/    + AcknowledgementBanner.tsx, DocumentTabs.tsx   ~ Document.tsx
│   └── Settings/               + Acknowledgements.tsx   ~ Security.tsx
├── actions/definitions/documents.tsx, menus/DocumentMenu.tsx   ~
├── hooks/useSettingsConfig.ts, hooks/useDocumentMenuAction.tsx ~
└── routes/authenticated.tsx, routes/settings.tsx, utils/routeHelpers.ts   ~
```

**Structure Decision**: Follow the existing layout. Server logic that spans models goes in `server/commands/acknowledgements/`, because create, confirm and reconcile are each used by the API, the public page, MCP and background jobs.

## Delivery Order

Each step is usable and testable alone, and follows the story priorities in the spec.

1. **Foundation**: migrations, models, entitlement, preference, policy, access and status queries, fingerprint. The access query must match the document `read` policy before anything builds on it.
2. **US1**: create, reconcile, access grants, banner, To confirm, confirm in app.
3. **US2**: first email, public page.
4. **US3**: report, counts, live updates, and a privacy test across every channel.
5. **US4**: reminders, nudge, automatic closing.
6. **US7, US5, US6**: rounds, close and withdraw. Then the export, then in-person recording and CSV.
7. **US8, US9**: packs in the interface, admin list, exports after deletion. MCP tools.

The schema supports rounds and packs from step 1, so later steps need no data migration.

## Main Risks

| Risk | Handling |
|---|---|
| The set-based access query differs from the `read` policy | A parity test compares both for every role, collection type and membership type |
| Client and server fingerprints differ for the same text | The person confirms a fixed server copy instead. They are never blocked, and the wrong text is never recorded |
| Admins download an export with text they may not read | Only the person who asked for an evidence export can download it (R8) |
| An unrelated feature exposes individual data through events | Events carry no names or statuses, are left out of document activity, and are not sent to webhooks (R7) |
| Giving access to a parent also opens its nested documents | This is how sharing works today. The dialog says so before sending (R3) |

## For Product to Review

The spec left these open. The plan takes the safer option, and none blocks the build.

1. A pack may cover at most 250 documents (R12).
2. A person who confirmed part of a pack and then leaves the group stays in the round, so their record stays in the report (R3).
3. Giving access to a policy also gives access to its nested documents, as sharing does today (R3).
4. Images in a confirmed policy are kept when the document is permanently deleted (R9).

## Complexity Tracking

No violations to justify.
