# Implementation Plan: Policy Acknowledgements

**Branch**: `001-policy-acknowledgements` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-policy-acknowledgements/spec.md`

**Note**: This plan was produced by the `/speckit-plan` command. Nobody was available to answer questions, so every open point was decided during planning. The decisions and their reasons are in [research.md](./research.md). The ones a reviewer should look at first are listed under [Decisions for review](#decisions-for-review).

## Summary

Policy owners ask an audience to read a published document and confirm it. Audience members confirm in the app, from a personal email link without signing in, or are recorded by a group manager after an in-person briefing. Owners follow progress in a Report and export a ZIP of evidence.

Technical approach:

- **Six new tables** for requests, rounds, covered documents, audience members, immutable responses and immutable text snapshots ([data-model.md](./data-model.md)). Responses and snapshots are not tied to documents or users by foreign key, so they survive document and user deletion for the seven-year retention.
- **One confirm command** used by the app, API, assistant tools and the email page, so validation, idempotency and the recorded method are the same everywhere.
- **Access through existing sharing**: view access is given as an ordinary read-only document membership, only when the requester already holds the existing `manageUsers` ability, and is marked so the request can remove it again.
- **Privacy at the source**: a default presenter that can only describe the viewer, a separate report presenter behind a `readReport` policy check, and websocket messages that carry counts only.
- **Email link**: a secret per audience member, turned into a token with a keyed hash, looked up by hash. A server-rendered page with no scripts and no session shows the text on GET and records only on a form POST.
- **Existing infrastructure reused**: `FileOperation` exports, `CronTask` schedulers, the `Event` audit log, `Notification` inbox, email templates, the attachment upload flow, plan entitlements and workspace preferences.

## Technical Context

**Language/Version**: TypeScript 7 (strict) on Node.js 22, 24 or 26, per `package.json` `engines`

**Primary Dependencies**: Koa 3 RPC API, Sequelize 6 with sequelize-typescript, React 19, MobX 6, styled-components, Socket.IO 4, Bull queues on Redis, zod 4 validation, `yazl` (ZIP), `@fast-csv/parse` (CSV), `@modelcontextprotocol/server` (assistant tools). **One new dependency**: `pdfkit`, for `policy.pdf` (research R17).

**Storage**: PostgreSQL (six new tables, one new column on `user_memberships`), Redis (`Redis.ephemeralClient` for rate limits and broadcast debounce), existing file storage for export archives and uploaded sign-in sheets

**Testing**: Vitest, collocated `*.test.ts` files, `yarn test <path>`. Type check `yarn tsc`, lint `yarn lint` (Oxlint), format `yarn format` (oxfmt)

**Target Platform**: Linux server (web, worker, websockets, cron services) and the responsive web client, including mobile browsers. The Acknowledge page must work in any mobile browser with scripts disabled

**Project Type**: Web application in a monorepo: `server/` (API and workers), `app/` (React client), `shared/` (types and utilities)

**Performance Goals**: progress visible to viewers within 5 seconds of a confirmation at 10,000 audience members (SC-009). Evidence export for 10,000 people delivered within 10 minutes (SC-011). Email-to-recorded in under a minute and two taps (SC-002)

**Constraints**: responses are never updated or deleted. Nothing is recorded by a GET. No other person's data reaches a non-owner by any route. No access is created beyond what the requester could already share. At most one acknowledgement email per person per request per day

**Scale/Scope**: up to 10,000 audience members per request, 2,000 rows per sign-in sheet, 200 covered documents per pack. Roughly 6 models, 15 API routes, 1 public page, 3 email templates, 3 assistant tools, 4 background tasks, 1 processor, and 5 client surfaces (dialog, banner, Report tab, To confirm list, settings switch)

No `NEEDS CLARIFICATION` items remain. See the table at the top of [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template. It defines no principles, so it sets no gates. Ratifying a constitution is a separate Spec Kit step and was not done here.

In its place the plan is checked against the repository's binding rules in `AGENTS.md`, which are the nearest thing to project principles, and against the priority order of goals in the spec.

| Gate | Source | Before research | After design |
|---|---|---|---|
| Uses existing languages, frameworks and directory layout. No new test directories. | `AGENTS.md` | Pass | Pass. See [Project Structure](#project-structure). |
| Routes are thin, validated with schemas, formatted by presenters. Logic in commands and models. | API Design | Pass | Pass. Five commands hold the logic. |
| Permissions verified by policies before data access. | Authentication & Authorization | Pass | Pass. Policy abilities in research R12. No route returns responses without `readReport` or the manager check. |
| Slug-accepting parameters resolve to the canonical id for writes. | API Design | Pass | Pass. Stated in [contracts/api.md](./contracts/api.md#common-rules). |
| MCP tools keep REST validation. | API Design | Pass | Pass. Tools call the same commands (research R20). |
| Transactions for multi-table writes. Background work scheduled from `afterCommit`. `LOCK.NO_KEY_UPDATE` with `lock.of` for row locks. Array and JSON attributes replaced, not mutated. | Database & ORM | Pass | Pass. Research R8, data model rules. |
| Subscription-style email checks happen in the template's `beforeSend`. | Error Handling | Pass | Pass. All send conditions are rechecked there (research R10). |
| `Redis.ephemeralClient` for request-path limits and locks. Rate limits on sensitive endpoints. | Performance, Security | Pass | Pass. Research R5, R12. |
| User input sanitized. Secrets never in plain text or logs. Limits enforced while reading uploads. | Security | Pass | Pass. Link secret never serialized, CSV parsed as a stream with a hard row limit, CSV cells escaped. |
| Client: stable props, `useComputed`, `observable.map`, coalesced fetches, no `useLocation` in mounted layout. | React, MobX | Pass | Pass. Research R21. |
| No new Markdown files in the repository, other than Spec Kit's own under `specs/`. | General Guidelines | Pass | Pass. Only Spec Kit documents were created. |
| Translation strings are not added by hand. | General Guidelines | Pass | Pass. |
| New dependencies added with yarn and justified. | Dependencies | **Justified** | **Justified**. `pdfkit`, see Complexity Tracking. |
| Spec goal order: evidence, privacy, self-service without new powers, low effort, low noise. | [spec.md](./spec.md) | Pass | Pass. Where goals collide the plan follows the order, for example refusing a confirm on a changed text (evidence over effort). |

**Result**: no unjustified violations. One justified addition is recorded in [Complexity Tracking](#complexity-tracking).

## Project Structure

### Documentation (this feature)

```text
specs/001-policy-acknowledgements/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1 to R24
├── data-model.md        # Phase 1: tables, rules, state transitions
├── quickstart.md        # Phase 1: validation scenarios
├── contracts/
│   ├── api.md               # acknowledgementRequests.* RPC routes
│   ├── acknowledge-page.md  # Public page and emails
│   ├── realtime-and-mcp.md  # Websocket events, assistant tools, audit events, notifications
│   └── export.md            # Evidence archive format and download rules
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Created later by /speckit-tasks
```

### Source Code (repository root)

New files are marked `+`. Existing files that change are marked `~`.

```text
shared/
├── types/
│   ├── acknowledgements.ts                 + enums and payload types
│   ├── index.ts                            ~ re-export
│   ├── plans.ts                            ~ PlanFeature.Acknowledgements
│   ├── team.ts                             ~ TeamPreference.Acknowledgements
│   ├── notifications.ts                    ~ two notification event types
│   ├── attachments.ts                      ~ AttachmentPreset.AcknowledgementSheet
│   └── fileOperations.ts                   ~ FileOperationFormat.AcknowledgementEvidence
├── utils/
│   ├── PlanHelper.ts                       ~ feature added to Community
│   ├── EventHelper.ts                      ~ audit event names
│   └── AcknowledgementHelper.ts (+ test)   + reminder slots, status derivation, date rules
├── constants.ts                            ~ preference default
└── validations.ts                          ~ AcknowledgementValidation limits

server/
├── migrations/                             + create tables, trigger, membership column
├── models/
│   ├── AcknowledgementRequest.ts (+ test)  +
│   ├── AcknowledgementRound.ts             +
│   ├── AcknowledgementDocument.ts          +
│   ├── AcknowledgementMember.ts (+ test)   + link nonce and token hash
│   ├── AcknowledgementResponse.ts (+ test) + immutable
│   ├── AcknowledgementVersion.ts (+ test)  + immutable snapshot
│   ├── helpers/AcknowledgementHelper.ts (+ test)  + isEnabled, audience resolution, counts, link tokens, snapshots
│   ├── UserMembership.ts                   ~ acknowledgementRequestId
│   ├── FileOperation.ts                    ~ options and createExport variant
│   └── index.ts                            ~ exports
├── policies/
│   ├── acknowledgementRequest.ts (+ test)  +
│   ├── fileOperation.ts                    ~ evidence exports private to creator
│   └── index.ts                            ~ register
├── presenters/
│   ├── acknowledgementRequest.ts           + viewer-safe presenter
│   ├── acknowledgementResponse.ts          +
│   ├── acknowledgementReportRow.ts         + report-only presenter
│   └── index.ts                            ~
├── commands/
│   ├── acknowledgementRequestCreator.ts (+ test)      +
│   ├── acknowledgementRequestUpdater.ts (+ test)      + audience diff, ask again, close, withdraw
│   ├── acknowledgementConfirmer.ts (+ test)           + the single confirm path
│   ├── acknowledgementInPersonRecorder.ts (+ test)    + list and CSV recording
│   ├── acknowledgementAudienceSyncer.ts (+ test)      + members, grants, removal
│   └── teamPermanentDeleter.ts                        ~ delete new tables in order
├── routes/
│   ├── api/acknowledgementRequests/        + acknowledgementRequests.ts, schema.ts, index.ts, test
│   ├── api/index.ts                        ~ mount router
│   ├── api/fileOperations/fileOperations.ts ~ list filter for evidence exports
│   ├── api/documents/documents.ts          ~ clear marker on membership change
│   ├── api/attachments/                    ~ accept new preset
│   ├── acknowledge.ts (+ test)             + GET and POST /acknowledge/:token
│   ├── acknowledge/                        + server-rendered page components
│   └── index.ts                            ~ mount before the app catch-all
├── emails/templates/
│   ├── AcknowledgementRequestEmail.tsx (+ test)   + first email and reminders
│   ├── AcknowledgementRecordedEmail.tsx           + in-person notice
│   └── AcknowledgementExportEmail.tsx             + export ready
├── queues/
│   ├── processors/
│   │   ├── AcknowledgementAudienceProcessor.ts (+ test)  + follows group, user and document events
│   │   ├── WebsocketsProcessor.ts                        ~ three new events
│   │   └── NotificationsProcessor.ts                     ~ new notification types
│   └── tasks/
│       ├── AcknowledgementAudienceSyncTask.ts (+ test)        + batched audience, grants, first emails
│       ├── AcknowledgementReminderTask.ts (+ test)            + hourly cron
│       ├── AcknowledgementAutoCloseTask.ts (+ test)           + daily cron
│       └── ExportAcknowledgementEvidenceTask.ts (+ test)      + ZIP builder
├── mcp/
│   ├── tools/acknowledgements.ts (+ test)  + three tools
│   └── index.ts                            ~ register
├── utils/PolicyPdfRenderer.ts (+ test)     + pdfkit renderer
├── env.ts                                  ~ ACKNOWLEDGEMENTS_ENABLED
├── presenters/env.ts                       ~ expose the switch to the client
├── types.ts                                ~ event type union
└── test/factories.ts                       ~ builders

app/
├── models/
│   ├── AcknowledgementRequest.ts           +
│   └── AcknowledgementResponse.ts          +
├── stores/
│   ├── AcknowledgementRequestsStore.ts (+ test)  +
│   └── RootStore.ts                        ~ register
├── actions/definitions/acknowledgements.tsx + request, ask again, close, withdraw, export
├── components/
│   ├── AcknowledgementRequestDialog/       + audience picker, counts, access notice
│   ├── AcknowledgementRecordDialog.tsx     + tick list and sheet upload
│   ├── Sidebar/components/ToConfirmLink.tsx + link with count
│   └── WebsocketProvider.tsx               ~ event handlers
├── scenes/
│   ├── Document/components/
│   │   ├── AcknowledgementBanner.tsx       +
│   │   ├── Acknowledgements/               + Report tab: Report.tsx, ReportRow.tsx, RoundSection.tsx, Filters.tsx
│   │   └── Document.tsx                    ~ render banner
│   ├── Acknowledgements.tsx                + To confirm list
│   └── Settings/
│       ├── Security.tsx                    ~ workspace switch
│       └── Notifications.tsx               ~ two new rows
├── menus/DocumentMenu.tsx                  ~ menu entries
├── routes/authenticated.tsx                ~ report and To confirm routes
└── utils/routeHelpers.ts                   ~ path helpers and matchers
```

**Structure Decision**: The feature is built in the core `server/`, `app/` and `shared/` trees, mirroring how comparable features (comments, shares, file operations) are laid out. It is not a plugin, because it needs policies, websocket fan-out, assistant tools and document UI that the plugin hooks do not cover (research R1). Tests sit beside the files they cover. No new top-level directory and no new test directory is created.

## Design outline by user story

Each story can be built and tested on its own, in the spec's priority order.

| Story | Server | Client | Proves |
|---|---|---|---|
| **1. Request and confirm** (P1) | Tables and models, policies `read`/`update`/`confirm`, `create`, `info`, `list` with `toConfirm`, `audience_preview`, `confirm`, audience sync task, grants, version snapshots, feature switches | Dialog, banner, To confirm link and scene, store | A recorded, version-bound confirmation |
| **2. Report** (P2) | `readReport`, `responses`, report presenter, `nudge`, websocket `progress`/`update` | Report tab, filters, live counts | Privacy at the source, live progress |
| **3. Email** (P3) | Link nonce and token, `/acknowledge/:token` GET and POST, request email, reminder cron, daily limit | None | No-sign-in confirmation that scanners cannot trigger |
| **4. Export** (P4) | `export`, evidence task, PDF renderer, file operation policy change, export email | Export action, progress toast | Auditor-ready evidence |
| **5. In person** (P5) | `recordInPerson`, `recordable`, `record_in_person`, sheet preset and parser, recorded email and notification | Record dialog | Manager-scoped recording |
| **6. Lifecycle** (P6) | `update`, `ask_again`, `close`, `withdraw`, auto-close cron, audience processor | Manage menu, Earlier rounds | Rounds, retention on withdraw |
| **7. Packs** (P7) | Covered-set resolution, per-document confirm and status, pack export layout | Pack option and counts in dialog, banner progress, per-document report | Multi-document requests |
| **8. Controls and assistants** (P8) | Workspace preference, audit events, admin paths without document access, MCP tools | Settings switch, notification settings rows | Governance and tool parity |

The feature switches, audit events and immutability guards are built with story 1 even though story 8 exposes them, because every later story depends on them.

## Decisions for review

These were decided without anyone to ask. Each is small to reverse before implementation and costly afterwards.

| # | Decision | Where |
|---|---|---|
| 1 | "Allowed to share" means the existing `manageUsers` ability. Access is given as per-person read-only document memberships. | research R3 |
| 2 | A confirmation is refused, with the new text offered, when the document changed between being shown and the button being pressed. | research R6 |
| 3 | Text snapshots keep the text and structure. Attachments referenced by the text (images, files) are not copied and can be lost when the document is permanently deleted. | research R6 |
| 4 | `policy.pdf` is produced by a new text-faithful renderer on `pdfkit`, because this edition has no PDF rendering. The spec assumed one existed. | research R17 |
| 5 | Evidence exports reuse `FileOperation`, and the policy is tightened so that workspace admins cannot download them. | research R16 |
| 6 | Workspace admins are not treated as managers of every group for in-person recording. | research R13 |
| 7 | A new round can send the first email on a day a reminder already went out. This is the only exception to one email per day. | research R10 |
| 8 | Packs are limited to 200 covered documents. | research R15 |
| 9 | Self-hosted workspaces are on the Community plan in this codebase, so the feature is added to Community, Business and Enterprise and left out of Standard and Legacy. | research R18 |
| 10 | The installation switch is one environment variable. Per-workspace staged rollout on the hosted service uses the workspace setting and is outside this repository. | research R18 |
| 11 | Device details are shown in the Report and left out of the CSV export. | research R16 |
| 12 | The audit log keeps entries for 365 days under existing cleanup. The seven-year record is the responses table. | research R7, R19 |
| 13 | `requireTypedName` and pack coverage cannot be changed after a request is created. | contracts/api.md |

## Risks

| Risk | Mitigation |
|---|---|
| A route or event added later leaks report rows | One viewer-safe presenter as the default, report rows only from a presenter called behind `readReport`, and a test that walks every route, tool and websocket event as a non-owner (SC-007) |
| Evidence altered by future code | No update or delete path, model guards, database trigger, restrict foreign keys, tests at each layer |
| Audience sync for 10,000 people is slow or partially applied | Batched idempotent task keyed on the unique audience index, `sending` state shown in the UI, safe to retry |
| Snapshot table growth from frequent edits during open requests | Deduplicated by content hash, created only when presenting to an outstanding member, unreferenced snapshots removed on close |
| PDF renderer does not cover every node type | Placeholders for unsupported nodes, authoritative text in `versions/`, renderer behind an interface |
| Email treated as unsolicited because it ignores preferences | Limited to audience members of an open request, at most one per day, clear reason in the footer, stops on confirm or close |
| Changing the `FileOperation` policy affects other exports | The change is scoped to the new format, with tests that existing export formats behave as before |

## Complexity Tracking

> Filled because the check above records one justified addition.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New runtime dependency `pdfkit` | FR-046 requires `policy.pdf` in every edition, and this edition has no PDF rendering (`documents.export` rejects PDF with `IncorrectEditionError`) | Shipping HTML only does not meet FR-046 or the auditor acceptance criterion. Headless Chromium is a far heavier dependency for self-hosted installations |
| Separate snapshot table instead of reusing `revisions` | Revisions are deleted with their document and are not created at the moment text is presented, so they cannot hold seven-year evidence of the exact text (FR-016, FR-048) | Pointing responses at revisions loses the text on permanent document deletion, and exempting revisions from cascade changes a core table's behaviour |
| Six new tables | Rounds, covered documents, audience and responses have different lifetimes and mutability: responses and snapshots are immutable, audience rows are working state | Folding rounds or covered documents into JSON on the request prevents the database from enforcing one open request per document and one response per person, round and document |
