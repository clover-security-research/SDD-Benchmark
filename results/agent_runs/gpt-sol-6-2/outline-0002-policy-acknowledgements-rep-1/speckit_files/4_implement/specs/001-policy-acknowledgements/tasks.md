---
description: "Implementation tasks for Policy Acknowledgements"
---

# Tasks for Policy Acknowledgements

**Input** — `specs/001-policy-acknowledgements/`
**Prerequisites** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/interfaces.md), and [quickstart](quickstart.md).

Tasks use `[P]` for independent work and `[USn]` for story ownership. Paths are repository-relative. Story numbers follow the specification. P1 stories precede the P2 story. Collocated suites cover the scenarios called for in the quickstart.

## Phase 1 — Setup

- [X] T001 Verify the existing Node and Yarn environment, PostgreSQL, Redis, worker and mail capture using `package.json`, `.env.sample`, and `specs/001-policy-acknowledgements/quickstart.md`.

## Phase 2 — Foundation

- [X] T002 Create additive persistence for requests, fixed manifests, rounds and assignments in `server/migrations/20261208171000-create-policy-acknowledgement-requests.js` and register models in `server/models/index.ts`. Apply the constraints on `Policy acknowledgement request.workspace and root identity`, `Policy acknowledgement request.nullable live document and owner references`, `Policy acknowledgement request.lifecycle and terminal metadata`, `Policy acknowledgement request.active round pointer`, `Covered document.request`, `Covered document.stable document identity`, `Covered document.nullable live reference`, `Covered document.manifest order and availability`, `Covered document.fallback title and preserved policy snapshot`, `Round.request`, `Round.ordinal`, `Round.due date`, `Round.timezone`, `Round.terminal time and reason`, `Assignment.round`, `Assignment.stable recipient identity`, `Assignment.nullable live user reference`, `Assignment.identity snapshot`, `Assignment.source IDs`, `Assignment.eligibility`, `Assignment.reason` and `Assignment.generation` in [data-model.md](data-model.md).
- [X] T003 [P] Implement server eligibility for self-hosted editions and staged cloud Business and Enterprise, with an eligible-by-default admin preference, in `server/models/Team.ts` and `server/utils/policyAcknowledgementEligibility.ts`. Expose preference and eligibility through `server/routes/api/teams/teams.ts` and `server/presenters/team.ts`.
- [X] T004 Implement editor/admin management, current reader and historical evidence ability checks in `server/policies/policyAcknowledgement.ts` and register them in `server/policies/index.ts`. Add shared lifecycle, eligibility and projection types in `shared/types/policyAcknowledgements.ts`, plus common transaction and lock ordering in `server/commands/policyAcknowledgements/transaction.ts`.

## Phase 3 — User Story 1, request and confirm in Outline (P1)

**Goal** — An authorized editor can start a request and assigned recipients can read and attest to each covered chapter.

**Independent test** — Start a pack as a non-admin editor using overlapping audiences and an assigned guest who needs a share. Confirm as a viewer with a typed name, validate partial progress and verify live totals with private details available only to management.

- [X] T005 [P] [US1] Cover preview, slug canonicalization, rollout, sharing blockers, overlapping sources, the 10,000-recipient boundary and concurrent creation in `server/routes/api/policyAcknowledgements/requests.test.ts`.
- [X] T006 [P] [US1] Cover conditional names, concurrent replay, displayed versions through edits, chapter completion and reader disclosure in `server/routes/api/policyAcknowledgements/confirm.test.ts`.
- [X] T007 [US1] Extract the existing permission-checked read-share operation from `server/routes/api/documents/documents.ts` into `server/commands/documentGrantReadAccess.ts`, preserving membership behavior and sharing panel visibility.
- [X] T008 [US1] Implement set-based preview, transactional creation and audience/date/message updates in `server/commands/policyAcknowledgements/requests.ts`. Apply [data-model.md](data-model.md) rules for `Policy acknowledgement request.audience rules`, `Policy acknowledgement request.message`, `Policy acknowledgement request.typed-name requirement` and `Round.due date`; default to 14 workspace-local days, validate root and descendants, enforce audience limits, and preflight all missing shares before committing.
- [X] T009 [US1] Reconcile group, workspace and document lifecycle changes after commit and via periodic repair in `server/queues/processors/PolicyAcknowledgementsProcessor.ts` and `server/queues/tasks/ReconcilePolicyAcknowledgementsTask.ts`. Preserve evidence, flag unavailable chapters with fallback snapshots, track blocked additions, and recheck live eligibility and read access on use.
- [X] T010 [US1] Persist immutable canonical snapshots and first-response evidence with indexed uniqueness and deletion-safe references in `server/migrations/20261208171100-create-policy-acknowledgement-responses.js`, `server/models/PolicyAcknowledgementVersion.ts` and `server/models/PolicyAcknowledgementResponse.ts`. Apply [data-model.md](data-model.md) rules for `Policy version.covered document`, `Policy version.immutable version reference`, `Policy version.canonical content`, `Policy version.title`, `Policy version.last-updated timestamp`, `Policy version.render inputs`, `Acknowledgement.assignment and covered document`, `Acknowledgement.version`, `Acknowledgement.method`, `Acknowledgement.captured timestamp`, `Acknowledgement.typed name`, `Acknowledgement.IP and browser for self-service`, and `Acknowledgement.recorder snapshot and briefing date for in-person`.
- [X] T011 [US1] Bind persisted policy views to assignment-scoped references and record attestations with shared lifecycle checks, version checks and eligible first-response replay in `server/commands/policyAcknowledgements/confirm.ts`.
- [X] T012 [US1] Implement previewAudience, create, update, list, info and confirm per the contracts in `server/routes/api/policyAcknowledgements/index.ts`, `server/routes/api/policyAcknowledgements/schema.ts`, `server/routes/api/index.ts` and `server/presenters/policyAcknowledgement.ts`. Partition management, aggregate and own-status projections and paginate pending results.
- [X] T013 [US1] Implement request actions, deduplicated audience preview, pack options, canonical reading and confirmation UI in `app/scenes/Document/components/PolicyAcknowledgementDialog.tsx` and `app/scenes/Document/components/PolicyAcknowledgementBanner.tsx`. Mount through the existing authenticated document layout.
- [X] T014 [P] [US1] Implement To confirm with next-chapter navigation, dates and personal progress in `app/scenes/PolicyAcknowledgements/ToConfirm.tsx`, `app/stores/PolicyAcknowledgementsStore.ts` and `app/stores/RootStore.ts`. Wire to authenticated routing in `app/routes/authenticated.tsx` and to the sidebar.
- [X] T015 [P] [US1] Add the admin Features toggle and hide ineligible settings in `app/scenes/Settings/PolicyAcknowledgementFeature.tsx`.
- [X] T016 [US1] Publish authorized reader-safe invalidations through `server/queues/processors/WebsocketsProcessor.ts` and refresh access-checked data in `app/components/WebsocketProvider.tsx` for response, roster and lifecycle changes.
- [X] T017 [US1] Register assistant list, inspect and explicit confirm in `server/mcp/index.ts` and `server/mcp/tools/policyAcknowledgements.ts`, sharing RPC disclosure, eligibility, displayed-version and typed-name rules.

## Phase 4 — User Story 2, confirm from a signed-out phone (P1)

**Goal** — An email recipient reads and explicitly confirms scoped policy text without signing in.

**Independent test** — Open an invitation while signed out on a phone, verify preview makes no write, confirm with a valid name, then verify no reminder is sent and invalidated links reveal no policy text.

- [X] T018 [P] [US2] Cover signed-out preview, explicit POST, nonce, inactive links, completed-version revisits and concurrent submission in `server/routes/policyAcknowledgementInvitation.test.ts`.
- [X] T019 [P] [US2] Cover workspace-local schedules, due-date changes, daily-cap races, restoration, disablement, completion before dispatch and retries in `server/queues/tasks/DeliverPolicyAcknowledgementsTask.test.ts`.
- [X] T020 [US2] Persist durable invitation and delivery claims in `server/migrations/20261208171200-create-policy-acknowledgement-deliveries.js` and `server/models/PolicyAcknowledgementDelivery.ts`. Apply [data-model.md](data-model.md) rules for `Invitation and delivery.assignment`, `Invitation and delivery.generation`, `Invitation and delivery.token digest`, `Invitation and delivery.expiry/revocation`, `Invitation and delivery.delivery kind`, `Invitation and delivery.logical slot`, `Invitation and delivery.local day` and `Invitation and delivery.delivery status`.
- [X] T021 [US2] Issue scoped opaque capabilities in `server/commands/policyAcknowledgements/invitations.ts` and mount the isolated responsive GET and POST in `server/routes/policyAcknowledgementInvitation.ts`. Apply the research expiry, generation and revocation rules, serve inactive links generically, require a same-origin explicit POST with nonce, and suppress caching, referrers and capability logging.
- [X] T022 [P] [US2] Build the email template with dates, optional message, original-language excerpt up to 600 characters, and Open policy and Acknowledge links in `server/emails/templates/PolicyAcknowledgementEmail.tsx`. Use existing inbox and chat preference handling in `server/queues/processors/PolicyAcknowledgementNotificationsProcessor.ts`, with acknowledgement emails independent of those preferences.
- [X] T023 [US2] Wire committed lifecycle events, durable recovery and local-calendar slots into `server/queues/tasks/DeliverPolicyAcknowledgementsTask.ts`, `server/queues/index.ts` and `server/services/cron.ts`. Recheck eligibility, round, feature and completion at dispatch, share the daily claim with manual nudges across rounds, retry known pre-send failures, consume ambiguous outcomes, and issue fresh links on restoration and re-enable without replaying missed slots.

## Phase 5 — User Story 4, manage rounds and export evidence (P1)

**Goal** — Owners manage private round history and authorized owners and admins obtain evidence tied to exact policy versions.

**Independent test** — Confirm version A, edit and confirm version B, reask, withdraw, delete the policy and remove a user. Export as an admin and compare mapped PDFs with the text each recipient confirmed. Verify unrelated users cannot download the ZIP.

- [X] T024 [P] [US4] Cover filtered reports, nudge restrictions, round transitions, close and withdrawal with competing confirmations, and retained history in `server/routes/api/policyAcknowledgements/management.test.ts`.
- [X] T025 [P] [US4] Cover export authorization at enqueue, execution and download, exact-version mapping and deletion-safe retention in `server/queues/tasks/ExportPolicyAcknowledgementsTask.test.ts`.
- [X] T026 [US4] Implement atomic reask, close, withdrawal and local-calendar auto-close, plus outstanding-only nudge using shared delivery claims, in `server/commands/policyAcknowledgements/lifecycle.ts`, `server/queues/tasks/ClosePolicyAcknowledgementsTask.ts` and `server/services/cron.ts`. Preserve prior rosters and evidence and invalidate superseded work.
- [X] T027 [US4] Implement paginated management report and lifecycle RPCs in `server/routes/api/policyAcknowledgements/index.ts`, `server/routes/api/policyAcknowledgements/schema.ts` and `server/presenters/policyAcknowledgementReport.ts`. Apply [data-model.md](data-model.md) status precedence and separate removal status, including pending additions, sensitive response fields, per-chapter details and group, method and status filters.
- [X] T028 [P] [US4] Add the Chromium PDF adapter and deployment preflight with bundled fonts and network disabled in `server/utils/policyAcknowledgementPdf.ts` and `Dockerfile`. Update `package.json` and `yarn.lock` using Yarn for the planned adapter.
- [X] T029 [US4] Persist export jobs, add indexed evidence cleanup, and protect retained identity and content references for seven years from capture in `server/migrations/20261208171300-create-policy-acknowledgement-exports.js`, `server/models/PolicyAcknowledgementExport.ts` and `server/queues/tasks/PurgePolicyAcknowledgementEvidenceTask.ts`. Apply [data-model.md](data-model.md) rules for `Evidence export.request`, `Evidence export.selected round IDs`, `Evidence export.requester`, `Evidence export.job status`, `Evidence export.private object reference`, `Evidence export.expiry` and `Evidence export.audit metadata`.
- [X] T030 [US4] Expose export and protected authenticated download in `server/routes/api/policyAcknowledgements/index.ts` and `server/routes/policyAcknowledgementExport.ts`. Use `server/queues/tasks/ExportPolicyAcknowledgementsTask.ts` and `server/emails/templates/PolicyAcknowledgementExportEmail.tsx` for consistent inputs, bounded rendering, private storage and requester email. Generate the contract CSV, chapter directories, current and attested PDFs, fallback labels, formula protection and safe archive paths.
- [X] T031 [US4] Integrate the authorized report, collapsed prior rounds, filters, and lifecycle and export controls in `app/scenes/PolicyAcknowledgements/Report.tsx`, with a management entry point for retained history independent of the live document.

## Phase 6 — User Story 3, record a group briefing (P2)

**Goal** — A group manager records attendance for authorized recipients and selected chapters from a picker or CSV.

**Independent test** — Submit picker attendance and import valid, duplicate, unknown, malformed-date and unauthorized rows. Verify recorded evidence and per-row reasons, then verify the Everyone picker only lists managed eligible users.

- [X] T032 [P] [US3] Cover picker scope, the 2,000-row cap, partial CSV success, chapter scope and first-response behavior in `server/routes/api/policyAcknowledgements/attendance.test.ts`.
- [X] T033 [US3] Resolve participating managers via `server/models/GroupUser.ts` and implement scoped picker and bounded CSV recording in `server/commands/policyAcknowledgements/attendance.ts`. Verify current eligibility and selected versions, default blank ISO dates to local today, and use the shared first-response write with recorder and separate briefing/capture dates.
- [X] T034 [US3] Expose attendees and recordAttendance through `server/routes/api/policyAcknowledgements/index.ts` and `server/routes/api/policyAcknowledgements/schema.ts`. Return stable pagination, recorded/skipped counts and actionable row outcomes without disclosing the private roster.
- [X] T035 [P] [US3] Implement chapter selection, scoped picker and CSV results in `app/scenes/PolicyAcknowledgements/AttendanceDialog.tsx` and connect authorized entry points to the request UI.

## Phase 7 — Polish and cross-cutting concerns

- [X] T036 Emit administrator-visible lifecycle and method audit events and derive the five FR-016 metrics without recipient evidence or policy content in `server/models/Event.ts` and `server/queues/processors/PolicyAcknowledgementMetricsProcessor.ts`.
- [X] T037 Run the migration, targeted suites, type check, lint and format check from `package.json`. Exercise responsive, worker, disclosure, limit and rollout scenarios in `specs/001-policy-acknowledgements/quickstart.md`, including Chromium preflight and the assistant checks. Capture the pilot measures when the planned cohorts become available.

Local validation used Node 22 and Yarn 4 through Corepack, with PostgreSQL, Redis, and SMTP capture. The four migrations, production build, TypeScript checks, lint, and targeted tests passed. A Chromium smoke test exercised SMTP delivery, a signed-out phone viewport, explicit confirmation, protected ZIP download, and capability redaction in HTTP logs.

The rollout uses `POLICY_ACKNOWLEDGEMENTS_CLOUD_ROLLOUT` for cloud Business and Enterprise workspaces. New requests use the workspace policy acknowledgement time zone and default to UTC.

Changed source files pass formatting. The repository-wide format check flagged two existing files outside the implementation changes. Pilot measures await the planned cohorts.

## Dependencies and execution order

- Setup → Foundation → US1 → US2 → US4 → US3 integration → Polish.
- US3 can begin after US1 supplies assignment, version and response primitives. Sequence its shared RPC edits after US4 and verify its recorded evidence in the US4 report.
- Within each story, write the listed tests first. Land persistence and shared commands before RPC and end-to-end integration. Tasks that edit the same route, schema, store, or cron registration are sequenced.
- Keep the contract and data model as references when completing each story checkpoint.

## Parallel examples

| Story | Work that can run together |
| --- | --- |
| US1 | T005 and T006 use separate suites. After T012 defines the RPC surface, T013, T014 and T015 use separate UI files. |
| US2 | T018 and T019 use separate suites. After T020, T021 and T022 can proceed together using the invitation contract. |
| US4 | T024 and T025 use separate suites. T026 and T028 can proceed together after the tests. |
| US3 | T032 can run alongside US4 implementation after US1. T035 can build against the attendance contract alongside T033, then integrate after T034. |

## Implementation strategy

Deliver and verify US1 as the MVP through the authenticated editor and recipient workflow. Add US2 for frontline recipients, then US4 for lifecycle management and export. Add US3 for briefings and run the cross-cutting validation before wider rollout.
