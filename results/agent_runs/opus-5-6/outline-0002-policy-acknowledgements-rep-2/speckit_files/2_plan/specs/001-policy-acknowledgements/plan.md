# Implementation Plan: Policy Acknowledgements

**Branch**: `001-policy-acknowledgements` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-policy-acknowledgements/spec.md`

## Summary

Policy owners ask people, groups or everyone to read a published document and confirm it. People confirm in the app, from an email without signing in, or through a manager at a briefing. Owners and auditors get a record that survives edits, deletion and staff changes.

The feature follows the existing layers: Sequelize models, cancan policies, commands, Koa RPC routes, Bull tasks and MobX stores. Five design choices carry most of the risk:

1. **Evidence has its own store.** Confirmed text, names, emails and images are kept in new tables that do not depend on the document, its history or the user ([R1](./research.md#r1-which-version-did-the-person-see), [R2](./research.md#r2-keeping-evidence-for-seven-years)).
2. **The version recorded is the one displayed.** The server accepts it only if it was captured in the current round.
3. **The email link opens a server-rendered page.** Only a button press records anything ([R5](./research.md#r5-the-email-link)).
4. **Access grants are flagged memberships that do not cascade** to nested documents ([R4](./research.md#r4-granting-access-without-widening-it)).
5. **State is derived, not stored.** Open, paused, overdue and "Needs access" are computed on read, so late jobs cannot produce wrong evidence.

## Technical Context

**Language/Version**: TypeScript 7 in strict mode; Node.js 22, 24 or 26

**Primary Dependencies**: Koa, Sequelize 6 (sequelize-typescript), Bull, Zod, cancan policies, React 19, MobX 6, styled-components, Prosemirror/Yjs, nodemailer, `@fast-csv/parse`, `yazl`. No new dependencies.

**Storage**: PostgreSQL (10 new tables, 3 new columns), Redis (queues, rate limits, rendered page cache), existing file storage for exports and retained images

**Testing**: Vitest, collocated `.test.ts` files; `verify-outline` journeys for end-to-end checks

**Target Platform**: Linux server, self-hosted and cloud; modern browsers; the email page also works without JavaScript

**Project Type**: Web application (monorepo: `app/`, `server/`, `shared/`, `plugins/`)

**Performance Goals**: Start a 10,000-person request within 10 s; hand off its first emails within 1 h; progress visible within 5 s; evidence export for 10,000 people within 15 min

**Constraints**: Nobody but owners and admins learns who confirmed, in any channel; confirmations are immutable; seven-year retention; link tokens never logged; works on plain-HTTP self-hosted installs and where only the daily cron runs

**Scale/Scope**: 10,000 people per request; packs of tens of documents; about 17 API methods, 3 MCP tools, 1 public page, 2 emails, 4 app screens and 1 banner

No item is marked NEEDS CLARIFICATION.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The project rules in `AGENTS.md` are used instead.

| Gate from AGENTS.md | Before research | After design |
|---|---|---|
| No new Markdown files outside `specs/` | Pass | Pass |
| No `any`, no `unknown`, few assertions; JSDoc on exports | Pass | Pass, checked by `yarn lint` and `yarn tsc` |
| Policies in `server/policies/`, thin routes, commands for multi-model logic | Pass | Pass |
| Transactions for multi-table writes; `NO_KEY_UPDATE` with `lock.of` | Pass | Pass. Confirming needs `SHARE`; see Complexity Tracking |
| Background work scheduled from `afterCommit`, non-fatal when optional | Pass | Pass. The hourly sweep repairs anything lost |
| Subscription checks in `beforeSend` | Pass | Pass. These emails ignore subscriptions by requirement, but recheck everything else there |
| Bulk deletes that affect authorization destroy per item with context | Pass | Pass, for grants |
| `Redis.ephemeralClient` for limits and request caches | Pass | Pass |
| Limits enforced while reading uploads | Pass | Pass, sheet import |
| Canonical ids after slug lookup; array and JSON attributes replaced | Pass | Pass |
| No `useLocation` in layout components; stable props; no list scans per row | Pass | Pass |
| Translation strings are not added by hand | Pass | Pass |

**Result**: no unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-policy-acknowledgements/
├── spec.md
├── plan.md                        # This file
├── research.md                    # Decisions and alternatives
├── data-model.md                  # Tables, derived state, permissions, retention
├── quickstart.md                  # How to validate the feature
├── contracts/
│   ├── api.md                     # RPC methods and MCP tools
│   ├── email-page.md              # Emails and the no-sign-in page
│   └── events-and-export.md       # Audit, live updates, webhooks, ZIP format
├── checklists/requirements.md
└── tasks.md                       # Created by /speckit-tasks
```

### Source Code (repository root)

New files unless marked *(edit)*. Tests are collocated.

```text
shared/
├── types/                         # (edit) plans, team, notifications, fileOperations; new acknowledgements.ts
├── constants.ts                   # (edit) preference default
├── validations.ts                 # (edit) AcknowledgementValidation limits
├── helpers/AuthenticationHelper.ts # (edit) read scopes for new list methods
└── utils/                         # (edit) PlanHelper, EventHelper

server/
├── migrations/                    # tables; one concurrent migration per existing table
├── env.ts                         # (edit) ACKNOWLEDGEMENTS_ROLLOUT, ACKNOWLEDGEMENTS_TEAM_IDS
├── errors.ts                      # (edit) PolicyVersionChangedError
├── models/
│   ├── Acknowledgement*.ts        # 10 models from data-model.md
│   ├── UserMembership.ts          # (edit) non-cascading grants
│   ├── Attachment.ts              # (edit) retention check before the file is deleted
│   ├── Document.ts, FileOperation.ts, Notification.ts   # (edit)
│   └── helpers/
│       ├── AcknowledgementHelper.ts        # feature gate, state, status, progress
│       ├── AcknowledgementTokenHelper.ts   # sign and verify links
│       ├── PolicyVersionHelper.ts          # canonical form, hash, capture, match
│       └── DocumentAccessHelper.ts         # readable user ids in bulk
├── policies/
│   ├── acknowledgementRequest.ts
│   └── document.ts, fileOperation.ts       # (edit)
├── commands/
│   ├── acknowledgementRequestCreator.ts
│   ├── acknowledgementRequestUpdater.ts
│   ├── acknowledgementRoundStarter.ts      # used by create and ask again
│   ├── acknowledgementRequestCloser.ts     # close, auto-close, withdraw
│   ├── acknowledgementAudienceSyncer.ts
│   ├── acknowledgementAccessGranter.ts     # grant and remove
│   ├── acknowledgementCreator.ts           # the only code that writes confirmations
│   ├── acknowledgementInPersonRecorder.ts
│   └── documentPermanentDeleter.ts, teamPermanentDeleter.ts   # (edit)
├── presenters/                    # acknowledgementRequest.ts, acknowledgement.ts; (edit) fileOperation, notification
├── routes/
│   ├── acknowledge.tsx            # email page
│   ├── index.ts                   # (edit) registered before shares
│   └── api/acknowledgementRequests/, api/acknowledgements/
├── emails/templates/              # AcknowledgementRequestedEmail, AcknowledgementRecordedEmail
├── emails/mailer.tsx              # (edit) filter link tokens from development output
├── queues/
│   ├── processors/
│   │   ├── AcknowledgementsProcessor.ts    # group, user, revision and document events
│   │   └── NotificationsProcessor.ts, WebsocketsProcessor.ts, DocumentMovedProcessor.ts   # (edit)
│   └── tasks/
│       ├── AcknowledgementAccessTask.ts, AcknowledgementEmailsTask.ts
│       ├── AcknowledgementAudienceSyncTask.ts, AcknowledgementProgressTask.ts
│       ├── AcknowledgementSweepTask.ts     # hourly
│       ├── CleanupAcknowledgementsTask.ts  # daily retention purge
│       └── ExportEvidenceTask.ts
├── mcp/tools/acknowledgements.ts
└── test/factories.ts              # (edit)

app/
├── models/, stores/               # AcknowledgementRequest, Acknowledgement
├── components/WebsocketProvider.tsx, Sidebar/App.tsx      # (edit)
├── actions/definitions/documents.tsx, menus/              # (edit)
├── routes/                        # (edit) /to-confirm, /doc/:slug/acknowledgements
├── scenes/
│   ├── Document/components/Acknowledgements/   # Banner, Report, filters, dialogs
│   ├── ToConfirm.tsx
│   └── Settings/Acknowledgements.tsx, Security.tsx (edit)
└── hooks/useSettingsConfig.ts     # (edit)

plugins/webhooks/server/tasks/DeliverWebhookTask.ts   # (edit)
```

**Structure Decision**: Build in the core `app/`, `server/` and `shared/` packages, not as a plugin. The feature changes memberships, attachments, retention and policies, which plugins cannot extend.

## Key Flows

**Start**
1. Authorize, then resolve the audience and check its size.
2. In one transaction: close an expired open request, then insert the request, round, covered documents, first versions, selection and members.
3. After commit: grant access in batches, then send first emails to people who can now open the document. Both steps are safe to repeat.

**Confirm** (all methods go through `acknowledgementCreator`)
1. Lock the request with `SHARE`. Check feature, state, round, audience and read access.
2. Return the existing confirmation if there is one.
3. Match the version, check the typed name and insert with `ON CONFLICT DO NOTHING`.
4. If a row was inserted, write the audit event and schedule the progress update.

**Record in person**: as Confirm, with the manager check from [data-model.md](./data-model.md#permissions). It captures the current version and sends the recorded person an in-app notification and an email.

**Audience change, new round, close, withdraw**: lock the request with `NO_KEY_UPDATE`. Withdrawing also removes grants. A withdrawn request keeps its rows.

**Feature off or plan lost**: every write except `export_evidence` is refused, sweeps skip the workspace and links show the inactive page. Reads for owners and admins still work.

## Delivery Order

Each step can be released behind the rollout setting, which starts at 0 with design partners listed.

| Step | Stories | Contains | Done when |
|---|---|---|---|
| 1. Foundation | – | Types, gate, migrations, models, policies, versions, access helper, retention guards | Parity, immutability and deletion tests pass |
| 2. App flow | 1 | Start, confirm, report, banner, To confirm, progress | Story 1 scenarios pass with people who already have access |
| 3. Email | 2, 4 | Page, emails, sweep, nudge | Link and reminder tests pass |
| 4. Evidence | 3 | Export, reports on deleted documents, retention purge | Export matches text after permanent deletion |
| 5. Audience and access | 6, 7 | Sync, grants, ask again, withdraw | No nested access; removals work |
| 6. In person | 5 | Picker, sheet | Boundary tests pass |
| 7. Packs and control | 8, 9 | Covered documents, admin list, setting | Stories 8 and 9 pass |
| 8. Integrations | – | MCP, webhooks, audit list | Channel privacy matrix passes |

Until step 5, people without access are shown as "Needs access". Until step 4 ships the guards in step 1 already keep evidence, so no early confirmation can be lost. The rollout must not go beyond design partners before step 5.

## Requirement Coverage

| Requirements | Where |
|---|---|
| FR-001–008 | Commands, `acknowledgementRequest` policy, partial unique index, derived state |
| FR-009–014 | Audience syncer, access granter, `UserMembership` changes, `preview` |
| FR-015–019 | Banner, To confirm, `acknowledgementCreator`, `PolicyVersionHelper` |
| FR-020–027 | [email-page.md](./contracts/email-page.md) |
| FR-028–033 | `acknowledgementInPersonRecorder`, [api.md](./contracts/api.md) |
| FR-034–036 | Round starter; edits only capture versions |
| FR-037–039 | Sweep, deliveries table, `beforeSend` |
| FR-040–045 | Policies, presenter levels, [events-and-export.md](./contracts/events-and-export.md) |
| FR-046–052 | `ExportEvidenceTask`, evidence tables, purge task |
| FR-053–054 | Plan feature, preference, rollout settings |
| FR-055–056 | Audit events, API, MCP |
| FR-057–058 | Validation, [R15](./research.md#r15-performance), [R16](./research.md#r16-measuring-success-fr-058) |

## Test Focus

Beyond ordinary coverage, these need explicit tests because a mistake would be silent:

- **Privacy matrix**: every channel × reader, viewer, guest, group manager, owner, admin (SC-005).
- **Access**: a grant never reaches a nested document after publishing a child, moving, importing or changing a permission (SC-006).
- **Evidence**: edit, delete history, delete the user, permanently delete the document, then export and match text and images (SC-003).
- **Races**, with separate transactions: two starts; confirming twice; confirming while a round ends; reminder while confirming.
- **Links**: `GET` and `HEAD` record nothing; altered, old-round, withdrawn and feature-off links give identical pages; no token in logs, queue props or events.
- **Time**: reminder dates and closing across time zones and daylight saving, and with daily cron only.

## Risks and Items to Confirm

| Item | Handling |
|---|---|
| The spec's 12 departures from the PRD are unconfirmed | Built as specified. Items 1, 3 and 8 are the costliest to reverse |
| Seven-year storage of names and emails against erasure requests | Legal review before general availability |
| `Plan.Community` may also cover free hosted workspaces | See [R11](./research.md#r11-plan-rollout-and-setting) |
| No PDF renderer here | HTML copies, with one replaceable function ([R10](./research.md#r10-evidence-export)) |
| Audit log is a paid feature | Events are always written, but only plans with the audit log can read them. Community installs rely on the report |
| Evidence rows are immutable in the application, not against a database administrator | Accepted. The content hash in the export helps detect changes |
| Rotating `SECRET_KEY` breaks links already sent | Nudge sends new ones |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| 10 new tables | Rounds, people, versions, evidence, grants and sends have different lifetimes and uniqueness rules | Fewer tables with JSON columns cannot enforce one confirmation per document, one reminder per day or non-cascading retention |
| `LOCK.SHARE` when confirming, instead of `NO_KEY_UPDATE` | Thousands may confirm at once, and must only be blocked by a round ending | `NO_KEY_UPDATE` would make every confirmation of a request wait for the others |
| Server-rendered page outside the SPA | The link must not reach analytics scripts and must work signed out on old phones | The SPA shell exposes the token in the URL to workspace analytics |
| `documentId` without a foreign key | Evidence must outlive the document | `SET NULL` loses the identity; `CASCADE` loses the evidence |
