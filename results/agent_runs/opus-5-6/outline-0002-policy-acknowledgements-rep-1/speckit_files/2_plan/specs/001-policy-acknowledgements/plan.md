# Implementation Plan: Policy Acknowledgements

**Branch**: `001-policy-acknowledgements` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-policy-acknowledgements/spec.md`

## Summary

People who can edit a policy ask others to confirm they have read it. Recipients confirm in Outline, from an email without signing in, or through a group manager after a briefing. Owners follow progress and export evidence that survives deletion of the policy and its readers.

The approach adds acknowledgement models, commands, policies and RPC routes in the existing server structure, and matching stores and components in the app. Five design choices carry most of the risk:

1. **Confirmed text is stored as an immutable, content-addressed version.** Revisions lag behind the screen by minutes and are deleted with the document ([R1](./research.md#r1-recording-the-exact-text-shown-fr-020-d6)).
2. **Evidence tables have no foreign keys to documents or users**, and attachments used in confirmed versions are pinned against deletion ([R2](./research.md#r2-evidence-that-survives-deletion-fr-055-to-fr-057-d9)).
3. **One idempotent job owns the audience**: it expands groups, grants access and sends first emails, driven by events and an hourly sweep ([R4](./research.md#r4-rounds-and-audience)).
4. **Access grants use ordinary memberships with a new flag** that stops them spreading to nested documents ([R5](./research.md#r5-giving-access-only-to-covered-documents-fr-011-to-fr-015)).
5. **The email page is plain server-rendered HTML** that ignores sessions, and only a form `POST` records a response ([R6](./research.md#r6-email-links-without-sign-in-fr-024-to-fr-030)).

## Technical Context

**Language/Version**: TypeScript 7 in strict mode, Node.js 22, 24 or 26

**Primary Dependencies**: Koa 3, Sequelize 6 with sequelize-typescript, Bull, Zod, cancan-style policies, React 19, MobX 6, styled-components, ProseMirror, Yjs and Hocuspocus. No new dependencies

**Storage**: PostgreSQL (9 new tables, 2 changed). Redis for queues and rate limits. Existing file storage for exports

**Testing**: Vitest with collocated `.test.ts` files and `server/test/factories.ts`; `verify-outline` skill for end-to-end checks

**Target Platform**: Linux server, self-hosted and cloud; modern browsers including phones

**Project Type**: Web application in a monorepo (`app/`, `server/`, `shared/`, `plugins/`)

**Performance Goals**: At 10,000 people: create returns in under 5 s, first emails handed off within 1 h, report opens in under 3 s, live progress within 5 s

**Constraints**: No response may be created by opening a link; one response per person, document and round under any concurrency; personal details only to owners and admins; responses kept for at least 7 years

**Scale/Scope**: 63 functional requirements and 9 user stories; up to 10,000 people per request and 2,000 rows per CSV

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The binding rules in the repository's `AGENTS.md` were used instead.

| Gate | Before research | After design |
|---|---|---|
| Thin routes; logic in models and commands | Pass | Pass: commands listed below |
| Zod validation, policies, presenters on every route | Pass | Pass: three presenters, chosen by role |
| Transactions, `LOCK.NO_KEY_UPDATE`, `afterCommit` scheduling | Pass | Pass: see R3 and R4 |
| Canonical IDs from slug input | Pass | Pass: API contract |
| Subscription and state checks in `beforeSend` | Pass | Pass: acknowledgement emails recheck state; preferences do not apply (FR-043) |
| No sensitive data in logs, events or plain-text storage | Pass | Pass: tokens derived, never stored; `@SkipChangeset` on personal data |
| Bounded reads of uploaded files; streamed archive attachments | Pass | Pass: 1 MB CSV limit; `AttachmentHelper.addToArchive` |
| Named exports, JSDoc, no `any`, accessible UI, no manual translation strings | Pass | Pass: applied during implementation |
| No new Markdown files | Exempt | Exempt: Spec Kit documents only, as instructed |

No violations need justification.

## Project Structure

### Documentation (this feature)

```text
specs/001-policy-acknowledgements/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md
│   ├── email-page.md
│   └── events-export-mcp.md
└── tasks.md              # Created by /speckit-tasks
```

### Source Code (repository root)

`+` is new and `~` is changed. Tests sit next to the files they cover.

```text
shared/
├── ~ types/{plans,team,notifications,index}.ts, constants.ts, validations.ts
├── ~ utils/PlanHelper.ts, utils/EventHelper.ts
└── + utils/AcknowledgementHelper.ts          # normalise and hash text; status and slot rules

server/
├── + migrations/*-create-acknowledgements.js
├── + migrations/*-add-include-child-documents-to-user-permissions.js
├── + migrations/*-add-acknowledgement-request-to-file-operations.js
├── models/
│   ├── + AcknowledgementRequest.ts, AcknowledgementRound.ts, AcknowledgementRoundDocument.ts
│   ├── + AcknowledgementAudienceSource.ts, AcknowledgementRecipient.ts, AcknowledgementAccessGrant.ts
│   ├── + AcknowledgementVersion.ts, AcknowledgementVersionAttachment.ts, AcknowledgementResponse.ts
│   ├── + helpers/AcknowledgementAudienceHelper.ts   # set-based audience and access SQL
│   ├── + helpers/AcknowledgementLinkHelper.ts       # link tokens
│   └── ~ UserMembership.ts, Attachment.ts, FileOperation.ts, Team.ts, index.ts
├── policies/
│   ├── + acknowledgementRequest.ts
│   └── ~ document.ts, team.ts, fileOperation.ts, utils.ts, index.ts
├── + presenters/acknowledgement{Request,Recipient,Response}.ts
├── commands/
│   ├── + acknowledgementRequestCreator.ts, acknowledgementRequestUpdater.ts
│   ├── + acknowledgementRequestRestarter.ts, acknowledgementRequestEnder.ts   # close and withdraw
│   ├── + acknowledgementCreator.ts                  # the only writer of responses
│   ├── + acknowledgementAttendanceRecorder.ts, acknowledgementNudger.ts
│   └── ~ documentPermanentDeleter.ts, teamPermanentDeleter.ts
├── routes/
│   ├── + acknowledge.tsx                            # email page
│   ├── + api/acknowledgement{Requests,Recipients,Versions,Attendance}/, api/acknowledgements/
│   └── ~ index.ts, api/index.ts, api/documents/documents.ts, api/attachments/attachments.ts
├── emails/templates/
│   └── + AcknowledgementRequestEmail.tsx, AcknowledgementReceiptEmail.tsx
├── queues/
│   ├── + processors/AcknowledgementAudienceProcessor.ts
│   ├── ~ processors/{WebsocketsProcessor,EmailsProcessor,DocumentMovedProcessor,NotificationsRevokeProcessor}.ts
│   ├── + tasks/ReconcileAcknowledgementAudienceTask.ts
│   ├── + tasks/AcknowledgementRemindersTask.ts      # hourly: close, sweep, remind
│   ├── + tasks/ExportAcknowledgementsTask.ts, CleanupAcknowledgementVersionsTask.ts
│   └── ~ tasks/{ExportTask,DeleteAttachmentTask,DocumentAddUserNotificationsTask}.ts
├── + mcp/tools/acknowledgements.ts                  ~ mcp/index.ts
└── ~ env.ts, types.ts, test/factories.ts

plugins/webhooks/server/tasks/~ DeliverWebhookTask.ts   # ignore the new events

app/
├── + models/Acknowledgement{Request,Recipient}.ts, stores/Acknowledgement{Requests,Recipients}Store.ts
├── + components/Acknowledgements/                   # request, nudge, restart, attendance and export dialogs
├── + scenes/Document/components/AcknowledgementBanner.tsx
├── + scenes/DocumentAcknowledgements/               # report at /doc/:slug/acknowledgements
├── + scenes/Acknowledgements.tsx                    # To confirm at /acknowledgements
├── + scenes/Settings/Acknowledgements.tsx           # setting; admin list including deleted documents
├── + components/Sidebar/components/ToConfirmLink.tsx
└── ~ actions/definitions/documents.tsx, menus, hooks/useSettingsConfig.ts, routes/, stores/RootStore.ts,
      components/WebsocketProvider.tsx, scenes/Settings/Notifications.tsx, models/{FileOperation,Notification}.ts
```

**Structure Decision**: Core code in the existing `app/`, `server/` and `shared/` directories, not a plugin. The feature changes memberships, attachments, permanent deletion, file operations and the document scene, which plugins cannot extend.

## Key Flows

**Start a request**: route authorises → command counts the audience, then writes request, round, documents and sources in one transaction → responds → after commit, the reconcile job adds recipients, grants access, creates notifications and claims and schedules first emails.

**Reconcile**: take the advisory lock → calculate who should be in the audience → add, keep or remove recipients → work out who can open each available document → grant where the chooser has `manageUsers`, otherwise mark **Needs access** → recalculate `completedAt` → ask anyone eligible who has not been asked → repeat if the audience became dirty meanwhile.

**Confirm** (all methods): lock the request `FOR SHARE` → recheck open, feature, audience and access → check the version → insert or return the existing response → pin attachments → set `completedAt` → write the event → after commit, send live updates and any receipt.

**Remind**: hourly, close expired requests → sweep open audiences → claim people due for the latest slot → schedule low-priority emails, which recheck before sending.

## Delivery Phases

| Phase | Contents | Stories |
|---|---|---|
| 1. Foundation | Types, switches, migrations, models, versions, pinning, deletion paths, membership flag, policies, events, webhooks | - |
| 2. Ask and confirm | Create, reconcile, confirm in Outline, banner, **To confirm**, basic report | US1 (P1) |
| 3. Email | Page, templates, tokens, limits, receipts | US2 (P1) |
| 4. Progress and evidence | Filters, nudge, reminders, live updates, export | US3, US4 (P2) |
| 5. Briefings | Attendance picker and CSV | US5 (P2) |
| 6. Long-running requests | New rounds, audience changes, access edge cases, packs, close and withdraw, settings, MCP | US6 to US9 (P3) |

The data model supports rounds, packs and evidence retention from phase 1, so later phases need no data migration. Audience expansion, access checks and **Needs access** are needed in phase 2 for safety; phase 6 completes their interface and edge cases. Automatic closing ships with reminders in phase 4. The operator switch stays off in production until phase 3 is complete.

## Risks

| Risk | Mitigation |
|---|---|
| Set-based access query drifts from the `read` policy | Parity test across roles and access types; the real policy is rechecked before every email and confirmation |
| Pinning changes destructive code paths | Tests for each deletion path, including workspace deletion and an attachment shared with another document |
| A scanner submits the form | Receipt to the named person; real-scanner testing in beta (SC-003) |
| Screen and saved text never match | After 15 s, the dialog shows and confirms the server's version |
| 10,000 grants create 10,000 membership events | Batches at background priority; no sharing emails |
| Personal data kept for 7 years | Needs privacy and legal sign-off before beta (from the spec) |

## Complexity Tracking

No gate violations. Nine tables is more than usual for one feature; each holds data with a different lifetime or key, and merging them would lose per-round evidence ([R4](./research.md#r4-rounds-and-audience)) or the shared immutable text ([R1](./research.md#r1-recording-the-exact-text-shown-fr-020-d6)).
