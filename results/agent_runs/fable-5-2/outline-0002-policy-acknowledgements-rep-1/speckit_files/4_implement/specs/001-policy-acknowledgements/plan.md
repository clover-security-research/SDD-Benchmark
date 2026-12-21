# Implementation Plan: Policy Acknowledgements

**Branch**: `001-policy-acknowledgements` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-policy-acknowledgements/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Policy owners ask an audience (people, groups or Everyone) to confirm they have read a published document, optionally with its nested documents. People confirm in the app or from a no-sign-in page reached from their email; group managers can record people briefed in person. Owners and workspace admins get a report and an evidence export; everyone else sees only overall progress and their own status.

Technical approach, in the repository's existing stack:

- **Server**: seven new Sequelize models and three migrations; two new RPC route groups (`acknowledgementRequests.*`, `acknowledgements.*`); cancan policies; two presenters that keep the reader view and the report rows apart; one event processor; background tasks for audience sync, emails, reminders, auto-close and export; three email templates; two read-only assistant tools.
- **Evidence integrity**: each acknowledgement points at a content-addressed snapshot of the exact text shown, carries its own copy of names, email and title, has no cascading foreign keys, and is protected from update and delete by model hooks and a database trigger.
- **Access**: view access is given as a marked `UserMembership` (a *request grant*) on covered documents only, never propagated to nested documents, created only when the grantor may share the document, and removed on withdrawal.
- **Email link**: an HMAC token bound to one audience member row; opening it shows a page and records nothing; a second explicit call records. Validity is re-checked on every call and all failures look the same.
- **Client**: MobX model and store, a document banner, a request dialog, a *To confirm* sidebar entry, a Report sidebar next to History, the public Acknowledge scene, and a Settings → Features page.

Details and the reasoning behind each choice are in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript 7 (strict) on Node.js 22 / 24 / 26, for server, client and shared code

**Primary Dependencies**: Koa 3 with `@koa/router` (RPC API), Sequelize 6 with `sequelize-typescript`, zod 4 (request schemas), Bull queues on Redis (processors, tasks, cron), socket.io (live updates), React 19 with MobX 6 and styled-components (client), React Email templates via `BaseEmail`, `@fast-csv/parse` (sign-in sheets). No new runtime dependency is required.

**Storage**: PostgreSQL (new tables `acknowledgement_requests`, `acknowledgement_rounds`, `acknowledgement_audience_entries`, `acknowledgement_audience_members`, `acknowledgement_covered_documents`, `acknowledgement_snapshots`, `acknowledgements`; one new column on `user_permissions`). Redis for rate limits and queues. Existing file storage for export ZIPs. See [data-model.md](./data-model.md).

**Testing**: Vitest, collocated `.test.ts` files, factories in `server/test/factories.ts`; `yarn tsc`, `yarn lint` (Oxlint), `yarn format` (oxfmt)

**Target Platform**: Linux server (self-hosted and cloud); responsive web client including phones for the email page

**Project Type**: Web application — monorepo with `server/` (API, workers), `app/` (React client), `shared/` (types and utilities)

**Performance Goals**: Progress visible to viewers within 5 seconds of a confirmation (SC-008); evidence export for 10,000 audience members within 10 minutes (SC-010); request creation responds without waiting for audience materialisation, which runs in batched background tasks

**Constraints**: At most 10,000 people per request and 2,000 rows per sign-in sheet; acknowledgements immutable and kept at least seven years; no individual data in socket payloads; no confirmation by API key, OAuth client or assistant tool; email-link failures indistinguishable from one another; at most one reminder per person per request in 24 hours

**Scale/Scope**: Workspaces up to tens of thousands of users; policy packs of tens of documents; 6 user stories, 51 functional requirements; roughly 7 models, 17 endpoints, 5 tasks, 1 processor, 3 email templates, 2 assistant tools, 6 client surfaces

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles and no gates. Nothing in it can be violated. So that the plan is still held to something, the checked-in project rules in `AGENTS.md` are used as the gates.

| Gate (from `AGENTS.md`) | Status | How the plan meets it |
|---|---|---|
| Use the existing stack and structure; no new test directories | Pass | Core `server/`, `app/`, `shared/` only; collocated tests; no new dependency |
| Models in `server/models/`, migrations via Sequelize CLI, transactions for multi-table writes, indexes for queries | Pass | [data-model.md](./data-model.md); every lifecycle action runs in one transaction |
| Row locks use `LOCK.NO_KEY_UPDATE`; background work scheduled from `afterCommit`, non-fatal | Pass | Request row locked for ask again, close, withdraw, confirm; sync and emails scheduled after commit |
| Thin routes, validation schemas, presenters, policies, `authorize` before data access | Pass | [contracts/api.md](./contracts/api.md); two presenters; policy table in research R3 |
| Slug-accepting parameters resolve to the model id for all later reads and writes | Pass | Stated in the API conventions; test listed in quickstart |
| Routes that change credentials-like state restricted by `AuthenticationType` | Pass | Recording routes are `AuthenticationType.APP` only (research R8) |
| Rate limits on sensitive endpoints, using `Redis.ephemeralClient` | Pass | Research R13 |
| Never expose sensitive information; sanitize input; enforce limits while reading untrusted input | Pass | Uniform email-link failures; CSV capped at 1 MB and 2,001 parsed rows; CSV output neutralised |
| Mandatory-condition emails check in the template's `beforeSend` | Pass | Research R12; tests on the send path |
| Bulk deletions that drive authorization load models and delete each with context | Pass | Request grants are removed one by one with context so `documents.remove_user` fires |
| Client: MobX stores hold logic; narrow observation in long-lived components; `KeyedCoalescedFetch` for deduplication; named exports; styled-components; a11y | Pass | Research R18 |
| JSDoc on all exported members; no `any`; no new Markdown files outside Spec Kit documents | Pass | Applies to implementation; the only Markdown created is under `specs/` |
| Do not add translation strings manually; UI strings in US English with full grammar | Pass | Strings go through `t()` and are extracted automatically |

**Result before Phase 0**: Pass, no violations.

**Re-check after Phase 1 design**: Pass. The design adds one database trigger (immutability) and one new column on an existing table (`user_permissions.acknowledgementRequestId`). Both are the smallest change found that meets FR-037 and FR-011; neither conflicts with a gate. The Complexity Tracking table records them for reviewers because they are unusual for this codebase.

**Recommendation**: run `/speckit-constitution` before `/speckit-tasks` if the project wants gates of its own; this plan does not depend on it.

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
│   ├── evidence-export.md
│   └── realtime-events.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files are marked `+`, changed files `~`.

```text
shared/
├── types/
│   ├── acknowledgements.ts                    + enums for state, method, status, audience type, access state
│   ├── index.ts                               ~ re-export
│   ├── plans.ts                               ~ PlanFeature.PolicyAcknowledgements
│   ├── team.ts                                ~ TeamPreference.PolicyAcknowledgements
│   ├── notifications.ts                       ~ two NotificationEventType values and defaults
│   └── fileOperations.ts                      ~ FileOperationFormat.AcknowledgementEvidence
├── constants.ts                               ~ TeamPreferenceDefaults
├── validations.ts                             ~ AcknowledgementValidation limits
└── utils/
    ├── PlanHelper.ts                          ~ feature added to Plan.Community
    ├── EventHelper.ts                         ~ AUDIT_EVENTS
    └── csv.ts (+ csv.test.ts)                 + cell encoding for exports

server/
├── env.ts                                     ~ POLICY_ACKNOWLEDGEMENTS_ENABLED
├── migrations/
│   ├── …-create-acknowledgement-requests.js   +
│   ├── …-create-acknowledgements.js           + includes immutability trigger
│   └── …-add-acknowledgement-request-to-user-permissions.js  +
├── models/
│   ├── AcknowledgementRequest.ts              + (and .test.ts)
│   ├── AcknowledgementRound.ts                +
│   ├── AcknowledgementAudienceEntry.ts        +
│   ├── AcknowledgementAudienceMember.ts       +
│   ├── AcknowledgementCoveredDocument.ts      +
│   ├── AcknowledgementSnapshot.ts             +
│   ├── Acknowledgement.ts                     + (and .test.ts) Acknowledgement.record is the only writer
│   ├── UserMembership.ts                      ~ request grants excluded from propagation and copy
│   ├── FileOperation.ts                       ~ options type, createExport for evidence
│   ├── index.ts                               ~
│   └── helpers/
│       ├── AcknowledgementHelper.ts           + isAvailable, isEnabled, status and progress queries, content hash
│       ├── AcknowledgementLinkHelper.ts       + token create and verify (and .test.ts)
│       └── AcknowledgementAudienceHelper.ts   + resolve audience, access partition, preview (and .test.ts)
├── policies/
│   ├── acknowledgementRequest.ts              + (and .test.ts)
│   ├── fileOperation.ts                       ~ evidence export rule
│   └── index.ts                               ~
├── presenters/
│   ├── acknowledgementRequest.ts              + summary; owner fields only with readReport
│   ├── acknowledgementRow.ts                  + report rows
│   ├── membership.ts                          ~ acknowledgementRequestId
│   ├── team.ts / env.ts                       ~ availability flag for the client
│   └── index.ts                               ~
├── routes/api/
│   ├── acknowledgementRequests/               + acknowledgementRequests.ts, schema.ts, index.ts, tests
│   ├── acknowledgements/                      + acknowledgements.ts, schema.ts, index.ts, tests
│   ├── documents/documents.ts                 ~ documents.add_user converts a request grant
│   ├── fileOperations/fileOperations.ts       ~ list excludes evidence exports
│   ├── teams/schema.ts                        ~ preference accepted
│   └── index.ts                               ~ mount routers
├── routes/app.ts                              ~ headers for /acknowledge/*
├── queues/
│   ├── processors/
│   │   ├── AcknowledgementsProcessor.ts       + group and document events (and .test.ts)
│   │   ├── DocumentMovedProcessor.ts          ~ ignore request grants
│   │   ├── FileOperationCreatedProcessor.ts   ~ dispatch evidence export
│   │   └── WebsocketsProcessor.ts             ~ two new events
│   └── tasks/
│       ├── AcknowledgementAudienceSyncTask.ts           +
│       ├── AcknowledgementRequestEmailsTask.ts          +
│       ├── AcknowledgementRemindersTask.ts              + hourly cron
│       ├── CloseExpiredAcknowledgementRequestsTask.ts   + hourly cron
│       ├── ExportAcknowledgementEvidenceTask.ts         +
│       └── DocumentAddUserNotificationsTask.ts          ~ skip request grants
├── emails/templates/
│   ├── AcknowledgementRequestEmail.tsx        +
│   ├── AcknowledgementReminderEmail.tsx       +
│   └── AcknowledgementRecordedEmail.tsx       +
├── commands/teamPermanentDeleter.ts           ~ ordered purge with the trigger setting
├── mcp/tools/acknowledgements.ts              + two read-only tools (and .test.ts)
├── utils/RateLimiter.ts                       ~ strategies if missing
├── types.ts                                   ~ event types
└── test/factories.ts                          ~ buildAcknowledgementRequest and helpers

app/
├── models/AcknowledgementRequest.ts           +
├── models/Membership.ts                       ~ acknowledgementRequestId
├── stores/AcknowledgementRequestsStore.ts     + (and RootStore.ts ~)
├── actions/definitions/acknowledgements.tsx   + request, ask again, nudge, close, withdraw, export, record in person
├── menus/DocumentMenu.tsx                     ~ Request acknowledgement entry
├── components/
│   ├── Acknowledgements/                      + AcknowledgementBanner, RequestDialog, AudiencePicker,
│   │                                            RecordInPersonDialog, SheetUploadResults, RequestMenu
│   ├── Sidebar/App.tsx                        ~ To confirm link
│   ├── Sidebar/components/ToConfirmLink.tsx   +
│   ├── Sharing/Document/DocumentMemberListItem.tsx  ~ label for request grants
│   └── WebsocketProvider.tsx                  ~ two handlers
├── scenes/
│   ├── Document/components/Notices.tsx        ~ render the banner
│   ├── Document/components/Acknowledgements/  + Report sidebar (rows, filters, earlier rounds)
│   ├── Acknowledge/                           + public email page
│   ├── ToConfirm.tsx                          + list scene
│   └── Settings/Features.tsx                  +
├── hooks/useSettingsConfig.ts                 ~ Features page
├── routes/index.tsx, routes/authenticated.tsx ~ /acknowledge/:token, /to-confirm, report route
└── utils/routeHelpers.ts                      ~ paths
```

**Structure Decision**: The feature is built into the existing monorepo layers — `shared/` for types and limits, `server/` for models, policies, routes, queues and emails, `app/` for models, stores, components and scenes — following the directory conventions already in each. No new top-level directory, package or plugin is added.

## Implementation Order

For `/speckit-tasks`. Each step is testable on its own and maps to the spec's user stories.

1. **Foundation** — shared enums and limits, plan feature, preference, env switch, migrations, models, `AcknowledgementHelper`, policies, factories, `UserMembership` changes for request grants with their tests. Nothing user-visible yet.
2. **User Story 1 (P1)** — preview, create, info, list, confirm in the app; audience sync task with grants; both presenters; socket events; banner, request dialog, To confirm, sharing-panel label.
3. **User Story 2 (P2)** — link helper, `email_info` and `email_confirm`, Acknowledge scene, request and reminder emails, reminder cron, in-app notifications.
4. **User Story 3 (P2)** — `acknowledgements.list`, Report sidebar, nudge, evidence export task, `FileOperation` policy change, CSV helper.
5. **User Story 4 (P3)** — candidates, record, import, recorded email and notification, dialogs.
6. **User Story 5 (P3)** — update, ask again, close, withdraw, auto-close cron, `AcknowledgementsProcessor` for group and document events.
7. **User Story 6 (P3)** — Settings → Features, client hiding when unavailable, admin `managed` list, assistant tools, audit events check.
8. **Hardening** — rate limits, concurrency tests, 10,000-member export timing, `teamPermanentDeleter`, full walkthrough in [quickstart.md](./quickstart.md).

## Risks

| Risk | Handling |
|---|---|
| A code path that copies or recreates memberships is missed and a request grant spreads to nested documents | Tests for create child, publish child, move in, move out and permission update; a grep for every use of `UserMembership.create`, `bulkCreate`, `copy` and `sourceId` is part of step 1 |
| The set-based "who can already read" query drifts from the `read` policy | Used for preview numbers only; the sync re-checks with the real policy before granting; a parity test covers every role and membership combination |
| The email link is a bearer credential for one person | It can only record that person's acknowledgement and show the policy text; it is revoked with the member row; failures are uniform; both endpoints are rate limited; records are labelled `email` |
| The path token appears in proxy or application logs | Page replaces the URL on load, `no-referrer` is set; operators are advised not to log full paths for `/acknowledge/` (research R7) |
| The immutability trigger blocks legitimate clean-up | Only `teamPermanentDeleter` deletes these rows, with the transaction-local setting; covered by its test |
| A document under active editing keeps answering `409 content_changed` | The client refreshes on `documents.update`; the message tells the person to review and confirm again |
| Evidence exports become readable by other admins through existing `FileOperation` paths | Format-specific rule in the policy, the list route excludes the format, tests for another admin and for a former owner |

## Open Points for Review

Decided here because nobody was available; none blocks implementation.

1. **Everyone is not kept live for new workspace joiners** (research R5). They are included at the next round or audience save.
2. **Token in the URL path, not the fragment** (research R7).
3. **Reminder limit is a rolling 24 hours**, and the first email of a round counts towards it for nudges (research R12).
4. **A new Settings → Features page** is created, since none exists (research R2).
5. **Closing and withdrawing are refused while the feature is off**, following FR-049's "refuse to … change requests".
6. **Images are not embedded in snapshots or exports** (research R6).
7. **No seven-year purge job** is built in this release (research R6).
8. The spec's own open question on **showing device details to owners** is implemented as specified (owners and admins see them; exports omit them).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. Two design elements are unusual for this codebase and are recorded for reviewers.

| Element | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Database trigger rejecting `UPDATE` and `DELETE` on `acknowledgements` and `acknowledgement_snapshots` | FR-037 and FR-038 must hold against every code path, including bulk deletes and cascades written for other features | Model hooks alone do not run for raw queries, `hooks: false` bulk operations or foreign-key cascades |
| `acknowledgementRequestId` on `user_permissions` with propagation exclusions in `UserMembership` and `DocumentMovedProcessor` | FR-011: access must reach covered documents only and be identifiable in the sharing panel; FR-012: it must be removable on withdrawal | An ordinary membership spreads to every nested document; a separate access table would be invisible to the sharing panel and to every membership-based authorization scope |
