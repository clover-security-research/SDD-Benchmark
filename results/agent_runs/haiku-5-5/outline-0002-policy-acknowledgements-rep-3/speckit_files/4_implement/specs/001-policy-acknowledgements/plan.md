# Implementation Plan: Policy Acknowledgements

**Branch**: `001-policy-acknowledgements` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-policy-acknowledgements/spec.md`

**Note**: This plan was produced by the `/speckit-plan` command. Decisions taken without a human reviewer are marked **Decision** and collected under [Decisions Taken Without Review](#decisions-taken-without-review) so they can be confirmed or redirected.

## Summary

Add a policy acknowledgement workflow to Outline. An owner starts a request on a published document for an audience (users, groups, or everyone in the workspace) with a due date, optional message, optional typed name, and optional coverage of nested documents (a pack). Audience members confirm in the app, from a reminder email without signing in, or are recorded in person by a group manager. Confirmations are recorded per document per round with method, time, revision, IP address and browser. Owners and admins get a live report, filters, and a background evidence export (CSV plus PDF in a ZIP). Reminders, auto-close, and group-driven audience changes run through the existing queue and cron infrastructure.

The technical approach follows the existing Outline patterns: new Sequelize models and migrations, commands for multi-model logic, cancan policies, RPC-style routes under `server/routes/api/`, `ExportTask` for background evidence export, `CronTask` for reminders, `EmailTask` templates for email, `Notification` for in-app notices, the event bus and `WebsocketsProcessor` for live updates, and MobX stores plus styled-components on the frontend. Plan gating reuses `PlanFeature` and team entitlements, and a server environment setting supports staged cloud rollout.

## Technical Context

**Language/Version**: TypeScript (strict mode) on Node.js; React 19 frontend
**Primary Dependencies**: Koa 3 with `@koa/router`, Sequelize 6 with `sequelize-typescript`, Bull (Redis queues), socket.io, MobX and mobx-react, styled-components, zod, yazl, date-fns
**Storage**: PostgreSQL (new tables via Sequelize CLI migrations); Redis for request-path rate limits and locks through `Redis.ephemeralClient`
**Testing**: Vitest, colocated `*.test.ts` files, run per file with `yarn test path/to/file.spec.ts`; shared factories in `server/test/factories.ts`
**Target Platform**: Linux server (self-hosted and cloud); web browsers on desktop and mobile, including signed-out phone browsers for the email flow
**Project Type**: Web application (monorepo: `server/` Koa API and workers, `app/` React SPA, `shared/` types and utilities)
**Performance Goals**: Start a 260-person request in under 2 minutes of owner time (SC-001); a confirmation appears in other open views within 5 seconds (SC-003); the email confirmation page loads and records within 1 minute for the user (SC-002); a 10,000-person evidence export is ready within 15 minutes (SC-007)
**Constraints**: Email links work without sign-in and are unforgeable; no person is recorded twice per document and round, including under concurrent requests (SC-004); reminders at most one per person per day (FR-023); audience capped at 10,000 and sign-in sheets at 2,000 rows (FR-003, FR-017); confirmations retained for seven years and never edited or deleted (FR-036, FR-037); rejected actions leave state unchanged (FR-045); report data and other people's statuses hidden from non-owners (FR-030); no personal data in logs beyond what the existing audit model records
**Scale/Scope**: Many requests per workspace, at most one open per document; up to 10,000 audience members per request, each confirming up to the size of a pack (13 documents in the example, but unbounded in principle); roughly 260,000 confirmation rows for a 10,000-person pack of 26 documents

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders such as `[PRINCIPLE_1_NAME]` remain), so it defines no ratified principles or gates. The gates below are taken from the repository's `AGENTS.md` rules, which govern the code.

| Gate (source: AGENTS.md) | Status | How the plan satisfies it |
|---|---|---|
| Use Sequelize models and CLI-generated migrations; add indexes; transactions for multi-table writes | Pass | New models in `server/models/`; migrations created with `yarn sequelize migration:create`; partial unique indexes and an index per foreign key |
| Policies in `server/policies/`, cancan checks, authorize before data access | Pass | New `server/policies/acknowledgementRequest.ts`; every route calls `authorize` before reads and writes |
| Keep routes thin; business logic in commands; presenters for responses | Pass | Routes validate and delegate to `server/commands/acknowledgement*.ts`; presenters in `server/presenters/` |
| Validate input with the validation middleware and zod schemas | Pass | `schema.ts` per route group |
| Rate-limit sensitive endpoints | Pass | `rateLimiter` on the email link and confirm endpoints and on in-person recording |
| Email-subscription-like sends check state in `beforeSend` | Pass | Request email template reloads the request and returns false when it is closed, withdrawn, or the person has confirmed |
| Background work scheduled from `afterCommit`, non-fatal | Pass | Reminder and notification enqueueing uses `afterCommit`, and a queue failure does not fail the committed confirmation |
| Redis `GETDEL` for challenges | Not applicable | No passkey or challenge flow. Email tokens are validated against stored hashes |
| Store secrets in environment; never plain text | Pass | Email link tokens are random 256-bit values stored only as SHA-256 hashes |
| Reuse `Redis.ephemeralClient` for request-path caches, locks | Pass | Used if a lock is needed for export or in-person sheet processing |
| Bulk deletions load models in the transaction and delete with request context | Applies only if a cleanup task deletes rows | The plan deletes no confirmations (FR-036/037). Audience removal sets `removedAt` rather than deleting |
| Use `getEventTargetElement`, `sanitizeUrl`, `isLocalDocChange`, `RepairPlugin` | Applies only if the plan changes editor code | The read-only policy text uses the existing shared renderer. No editor plugin is added |
| Frontend: functional components, `handle*` handlers, MobX stores in `app/stores/`, `CoalescedFetch` for deduplicated fetches, `useLocationSelector` in layout components, stable props for list rows | Pass | Store and component design in the Project Structure section |
| Translation strings extracted, not hand-written; US English with full sentences | Pass | All UI strings use `useTranslation` with `t()`; no hand-written locale files |
| JSDoc on every exported function and class; `@param`/`@return` lowercase start, period end | Pass | Required in each new export; reviewed at implementation |
| Tests colocated; no new test directories; `// @vitest-isolate true` for `vi.mock` in server tests | Pass | Tests sit next to each new module |
| Do not create new Markdown files | Pass for code | No Markdown is created under `docs/` or `server/`. The Spec Kit documents under `specs/` are exempt by the user's instruction |

**Result**: No violations. No Complexity Tracking entries are needed.

## Project Structure

### Documentation (this feature)

```text
specs/001-policy-acknowledgements/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── rest-api.md      # HTTP RPC endpoints and their behavior
│   ├── mcp-tools.md     # MCP tool surface
│   └── events-and-email.md  # Audit events, realtime events, notifications, email templates
├── checklists/
│   └── requirements.md  # Spec quality checklist (existing)
└── tasks.md             # Phase 2 output (/speckit-tasks, NOT created by /speckit-plan)
```

### Source Code (repository root)

The feature touches the three existing workspaces. No new top-level directory is added.

```text
shared/
├── types/
│   ├── acknowledgements.ts        # NEW: AcknowledgementMethod, AcknowledgementStatus, AudienceSource, request/state enums, shared limits
│   ├── notifications.ts           # EDIT: add NotificationEventType.AcknowledgementRequest ("acknowledgements.request")
│   ├── plans.ts                   # EDIT: add PlanFeature.Acknowledgements
│   ├── team.ts                    # EDIT: add TeamPreference.Acknowledgements (default on)
│   └── index.ts                   # EDIT: re-export new types
└── utils/
    ├── PlanHelper.ts              # EDIT: grant PlanFeature.Acknowledgements to Business and Enterprise
    └── csv.ts                     # NEW: minimal RFC 4180 escape and parse helpers, shared by server export and sheet upload (+ csv.test.ts)

server/
├── env.ts                         # EDIT: ACKNOWLEDGEMENTS_ENABLED (server-side staged rollout switch, FR-041)
├── types.ts                       # EDIT: add acknowledgement* audit event names to the Event union
├── models/
│   ├── AcknowledgementRequest.ts          # NEW
│   ├── AcknowledgementRequestDocument.ts  # NEW: pack snapshot, one row per covered document
│   ├── AcknowledgementRound.ts            # NEW
│   ├── AcknowledgementAudienceMember.ts   # NEW: audience row, source, removal, email token hash, reminder state
│   ├── AcknowledgementConfirmation.ts     # NEW: one confirmation per person, document, round
│   ├── index.ts                           # EDIT: register models and associations
│   └── *.test.ts                          # NEW alongside each model with the scopes and invariants under test
├── migrations/
│   └── <timestamp>-create-acknowledgements.js   # NEW: created with `yarn sequelize migration:create`
├── policies/
│   ├── acknowledgementRequest.ts  # NEW: start, read, manage, record-in-person, confirm abilities
│   ├── index.ts                   # EDIT: register policy module
│   └── acknowledgementRequest.test.ts
├── commands/
│   ├── acknowledgementRequestCreator.ts     # NEW: validate, resolve audience, snapshot pack, create round 1, grant access
│   ├── acknowledgementRequestUpdater.ts     # NEW: audience, due date, message changes (audited)
│   ├── acknowledgementRequestCloser.ts      # NEW: close, withdraw, auto-close
│   ├── acknowledgementRoundStarter.ts       # NEW: "Ask everyone again"
│   ├── acknowledgementConfirmer.ts          # NEW: single idempotent confirmation path for app, email, and in-person methods
│   ├── acknowledgementAudienceSyncer.ts     # NEW: group, user, and workspace membership changes
│   ├── acknowledgementAccessGranter.ts      # NEW: read access for audience members (FR-007/008)
│   └── *.test.ts
├── presenters/
│   ├── acknowledgementRequest.ts  # NEW: viewer-aware presenter (privileged vs. audience-only view)
│   └── acknowledgementConfirmation.ts  # NEW
├── routes/
│   ├── api/acknowledgements/
│   │   ├── index.ts               # NEW: router mounted in routes/api/index.ts
│   │   ├── acknowledgements.ts    # NEW: authenticated RPC endpoints
│   │   ├── emailLink.ts           # NEW: unauthenticated email link info and confirm endpoints
│   │   ├── schema.ts              # NEW: zod request schemas
│   │   └── acknowledgements.test.ts
│   └── api/index.ts               # EDIT: mount the router
├── mcp/tools/
│   ├── acknowledgements.ts        # NEW: list open requests, read status, confirm own
│   └── acknowledgements.test.ts
├── queues/
│   ├── processors/
│   │   ├── AcknowledgementAudienceProcessor.ts   # NEW: reacts to groups.add_user, groups.remove_user, users.*, documents.archive/delete
│   │   ├── AcknowledgementNotificationsProcessor.ts  # NEW: first email and in-app notification on request start and changes
│   │   ├── index.ts                              # EDIT: register processors
│   │   └── WebsocketsProcessor.ts                # EDIT: acknowledgement entity channels
│   └── tasks/
│       ├── AcknowledgementRemindersTask.ts       # NEW: CronTask, daily, partitionWindow, at most one reminder per person per day
│       ├── AcknowledgementAutoCloseTask.ts       # NEW: CronTask, daily, closes requests 30 days past due
│       ├── AcknowledgementEvidenceExportTask.ts  # NEW: ExportTask subclass producing CSV and PDF in a ZIP
│       ├── AcknowledgementEmailTask.ts           # NEW: EmailTask wrapper that sends the request email
│       └── *.test.ts
├── emails/templates/
│   ├── AcknowledgementRequestEmail.tsx   # NEW: first email, reminders, and new-round emails share one template and link
│   └── AcknowledgementRequestEmail.test.ts
├── utils/
│   └── AcknowledgementTokens.ts          # NEW: generate and hash 256-bit email link tokens (+ test)
└── test/factories.ts                     # EDIT: acknowledgement factories

app/
├── models/
│   └── AcknowledgementRequest.ts         # NEW: MobX model
├── stores/
│   ├── AcknowledgementRequestsStore.ts   # NEW: CoalescedFetch / KeyedCoalescedFetch for requests per document and the "To confirm" list
│   ├── RootStore.ts                      # EDIT: register store
│   └── index.ts                          # EDIT
├── components/
│   └── AcknowledgementRequestDialog.tsx  # NEW: start a request (audience picker with live count, due date, message, typed name, nested toggle)
├── scenes/
│   ├── Document/components/
│   │   └── AcknowledgementBanner.tsx     # NEW: banner with progress, pack progress, and confirm button
│   ├── Document/components/Notices.tsx   # EDIT: render the banner above the title
│   ├── Acknowledgements/                 # NEW: report scene (lazy route) with filters and export
│   ├── Acknowledge/                      # NEW: public email confirmation page (route outside authentication)
│   └── Home/                             # EDIT: "To confirm" section
├── routes/
│   └── index.tsx                         # EDIT: lazy routes for report and public confirmation page
└── hooks/ or utils/                      # Only where a shared hook or helper is needed
```

**Structure Decision**: Web application in the existing monorepo. Server logic lives in a new command, model, policy, and route group per Outline convention. Frontend UI lives in the existing document scene (banner, notices) plus new lazy-loaded scenes for the report and the public email page. Shared constants and CSV helpers sit in `shared/`. No new workspace, service, or external dependency is added. The CSV helper is written in-repo because the repository has no CSV library in `package.json`, and the 2,000-row limit keeps the parser simple.

## Design Overview

### Data model (summary; details in `data-model.md`)

- `acknowledgement_requests`: one request per document start, with an open or closed or withdrawn status. A partial unique index allows only one **open** request per document (FR-002).
- `acknowledgement_request_documents`: snapshot of the covered documents (the document and, when "covers nested documents" is chosen, its descendants at start time). Used for banners, reports, and export.
- `acknowledgement_rounds`: round number per request; a new round is inserted on "Ask everyone again".
- `acknowledgement_audience_members`: one row per request and person, with `source` (`direct`, `group`, `everyone`), `groupId` where relevant, `addedAt`, `removedAt`, `addedInRound`, `emailTokenHash`, and reminder state (`lastReminderAt`, `reminderCount`).
- `acknowledgement_confirmations`: one row per request document, round, and person. Unique index on `(roundId, documentId, userId)` enforces FR-011 and SC-004 at the database level. Columns: method, `revisionId`, `confirmedAt`, `typedName`, `ipAddress`, `userAgent`, `recordedById`, `briefingDate`. No `ON DELETE CASCADE` to documents or users, so records outlive those rows (FR-036).

### Commands and flows

- **Start** (`acknowledgementRequestCreator`): checks policy, validates due date (future) and audience (non-empty, at most 10,000), snapshots covered documents, creates round 1, inserts audience rows from direct users, groups, or everyone, grants read access through the existing document membership path (FR-007/008), writes the audit event, and after commit enqueues the first email and in-app notification.
- **Confirm** (`acknowledgementConfirmer`): one path used by in-app, email, and in-person methods. Runs in a transaction, checks the request is open and the person is an outstanding audience member, checks typed name, reads the latest revision of each document, inserts the confirmation, and on unique-violation reloads and returns the existing row. Audit event per confirmation. Realtime event after commit.
- **Edit** (`acknowledgementRequestUpdater`): audience, due date, and message changes, recorded in the audit log (FR-006). Removed members who have not confirmed in the current round get `removedAt`. Newly added members get access and the first email (FR-021, US7).
- **New round** (`acknowledgementRoundStarter`): inserts the next round, marks all current audience members outstanding, and sends the request email again (FR-020).
- **Close and withdraw** (`acknowledgementRequestCloser`): close and auto-close set status to closed. Withdraw sets status to withdrawn. Withdrawn confirmations are kept and excluded by the default query scope (FR-031).
- **Audience sync** (`AcknowledgementAudienceProcessor`): consumes `groups.add_user` and `groups.remove_user` for open requests whose audience includes the group, and `users.create`, `users.suspend`, `users.delete` for everyone-audiences. Calls `acknowledgementAudienceSyncer`. Membership changes are idempotent.
- **Reminders** (`AcknowledgementRemindersTask`, daily cron with `partitionWindow`): computes the reminder points for each open request (3 days before due, the due date, then weekly), skips confirmed people, and records `lastReminderAt` so no person receives more than one reminder per day per request (FR-022/023). Uses `scheduledAt` for time-of-day decisions.
- **Auto-close** (`AcknowledgementAutoCloseTask`, daily): closes requests 30 days after their due date (FR-025).
- **Evidence export** (`AcknowledgementEvidenceExportTask`): a `FileOperation` created by the owner. Builds a CSV (one row per audience member per covered document, header rows with title and last-updated date) and renders the PDF of each covered document through the existing PDF rendering used by `ExportDocumentTreeTask`. Packs into a ZIP with `yazl`, uploads through `FileStorage`, and notifies the owner through the existing export notification path (FR-032).

### Access and visibility

- `server/policies/acknowledgementRequest.ts` defines:
  - `start` on a document: the user can edit the document, it is published, not archived, not a template or draft.
  - `read` report and `export` on a request: owner, workspace admin.
  - `manage` (update, nudge, new round, close, withdraw): owner or workspace admin, and the document still accessible.
  - `recordInPerson`: a user with `GroupPermission.Admin` in a group that is part of the audience (or any workspace group for everyone audiences).
  - `confirm`: the actor is the audience member named in the request.
- The presenter takes the viewer and returns the full audience and statuses only to privileged viewers. Other readers receive their own status and overall progress count (FR-030, SC-006). This is enforced in the presenter and in the list endpoints, not only in the UI.

### Email link (unauthenticated)

- Each audience row has a random 256-bit token. Only its SHA-256 hash is stored. The email contains `/acknowledge/<token>`.
- `POST`/`GET` endpoints under `acknowledgements.emailLink.*` resolve the token by hash, load the request and person, and apply the same confirm rules with method `email`. Rate limited. Records IP and user agent from the request. Shows the policy text and first name.
- The token stays valid while the request is open and the person is in the audience; removal or closure makes the link inert (FR-013). Tokens are stable across rounds, so earlier-round emails still record for the current round (US2 scenario 4).
- Forwarded links record for the named person and the forwarding browser (US2 scenario 6).

### Realtime

- Event names follow `acknowledgements.<action>` and are persisted to the `events` table as the audit log (FR-038).
- `WebsocketsProcessor` emits `entities` updates to the document channel for confirmations and request changes. Report and banner stores update in place (SC-003).

### Feature availability

- Server setting `ACKNOWLEDGEMENTS_ENABLED` (env) gates all routes, tasks, and banners for staged cloud rollout (FR-041). When off, email links show a notice and record nothing, and data is kept (FR-040).
- Workspace preference `TeamPreference.Acknowledgements` (default on) gates the feature per workspace (FR-040).
- Plan entitlement `PlanFeature.Acknowledgements` is granted to Business and Enterprise (`shared/utils/PlanHelper.ts`) and checked with `teamHasEntitlement` in the policy. Self-hosted editions are allowed by the entitlement rules (FR-039). See Decision D7.

### MCP

- `server/mcp/tools/acknowledgements.ts` exposes list open requests where the user is in the audience, read one request's status for the user, and confirm on the user's own behalf. It calls the same commands and policies as the REST API and is gated by `TeamPreference.MCP` (FR-042).

### Frontend

- Banner (`AcknowledgementBanner`) rendered in `Notices.tsx` on covered documents: shows the message, due date, progress (for example "3 of 13 documents confirmed"), a link to the next unconfirmed document, and the confirm button with typed name field when required.
- Start dialog (`AcknowledgementRequestDialog`) from the document menu for editors: audience picker with live count, due date default 14 days, message, typed name toggle, covers nested documents toggle.
- Report scene (`app/scenes/Acknowledgements`) lazy-loaded: summary, table with filters for status, group, and method, earlier rounds, export button, nudge and ask-again actions, live updates.
- Public page (`app/scenes/Acknowledge`) lazy-loaded route outside authentication: first name, confirmation message, read-only policy text, and a notice variant when no response is needed.
- "To confirm" section on Home lists open requests for the user.
- Stores use `CoalescedFetch` for request loads and `KeyedCoalescedFetch` per document id (client rules in AGENTS.md).

## Phases

- **Phase 0 (research.md)**: resolves technical unknowns and records the decisions with rationale and alternatives.
- **Phase 1 (data-model.md, contracts/, quickstart.md)**: entities, fields, indexes, state transitions, interface contracts, and runnable validation steps.
- **Phase 2 (tasks.md)**: produced by `/speckit-tasks`. Not created by this step.

## Decisions Taken Without Review

These choices were made without a human reviewer. Each one is a reasonable default that a reviewer should confirm before implementation.

- **D1 - Group "manager" maps to the existing group admin permission.** The spec says "manager role in a group". The repository has `GroupPermission.Member` and `GroupPermission.Admin` (`shared/types/permissions.ts`) and no separate manager role. Group managers are members whose group permission is `Admin`.
- **D2 - Pack coverage is a snapshot taken at request start.** Documents added to or removed from the pack after the start do not change the request. The change is recorded if the owner edits the request. Alternative (live pack) would make per-document confirmations and exports unstable.
- **D3 - Email link tokens are random and stored hashed, per audience row.** Chosen over a stateless HMAC of the ids using the server secret, because the token is then revocable by data change and the secret is not an authority. Tokens are not rotated while the audience row exists. Amended by DT1 in `tasks.md`: the token is also kept in `emailTokenEncrypted` (encrypted with `server/models/decorators/Encrypted.ts`), because a hash cannot reproduce the link for reminders, nudges, and new-round emails. The hash remains the lookup key.
- **D4 - CSV header carries title and last-updated date in leading metadata rows.** The spec asks that the CSV header state them. Rows precede the column header line, which keeps every field in one table and avoids a separate sidecar file.
- **D5 - Sign-in sheet upload sends CSV text in the JSON body, capped at 1 MB and 2,000 data rows.** Chosen over multipart upload to avoid new storage handling for a small file. Rows beyond 2,000 reject the whole upload (spec edge case).
- **D6 - Reminder times use the workspace time zone when the workspace has one, else the server default (UTC).** Verify whether the team model exposes a time zone; if not, the server default applies and the spec wording stands.
- **D7 - Plan entitlement and self-hosted availability.** `PlanFeature.Acknowledgements` is granted to Business and Enterprise. Self-hosted editions are expected to receive it through the same entitlement rules. This must be verified in `shared/utils/PlanHelper.ts` and the team entitlement computation before tasks are written. Verified in quickstart section 18 item 1 with a negative result: `Team.plan` always returns the community default in this repository, so no team has the entitlement here, and self-hosted availability depends on a plan source outside this repository. The entitlement is granted to Business and Enterprise by `PlanHelper`. The check in `teamHasEntitlement` stays, and the self-hosted behavior is re-reviewed before GA.
- **D8 - Evidence PDF for documents deleted or permanently removed after the request.** Confirmation rows keep `documentId` without a cascading foreign key. If the document no longer exists, the export still includes the CSV rows with the recorded title snapshot and omits that document's PDF, and the export notification says so. Product must confirm this before GA, since the spec asks for the PDF "as it reads at the time of export".
- **D9 - Confirmation rows store the document title snapshot.** Needed so the CSV and report remain readable after the document is archived or deleted (FR-036).
- **D10 - Auto-close and reminder jobs run daily** through `CronTask` with `partitionWindow`, not hourly. Reminder points are day-granular, so daily scheduling matches the spec and keeps load low.

## Complexity Tracking

> Constitution Check has no violations. This table is intentionally empty.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| (none) | | |
