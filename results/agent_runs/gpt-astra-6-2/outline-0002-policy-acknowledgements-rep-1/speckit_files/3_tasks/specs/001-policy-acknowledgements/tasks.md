---
description: "Implementation tasks for policy acknowledgements"
---

# Tasks: Policy acknowledgements

Use [the specification](spec.md), [implementation plan](plan.md), [research decisions](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [validation guide](quickstart.md). Paths below are repository-relative. A [P] marks work on separate files that can run together at the indicated checkpoint. Write the listed story tests first and observe the missing behavior before implementing it.

## Phase 1 · Setup

Establish the shared vocabulary used by server, web and tools.

- [ ] T001 Define wire types for lifecycle, methods, statuses, projections and RPC inputs/results from the contract in `shared/types/acknowledgements.ts`. Keep private report and public summary types distinct.

## Phase 2 · Foundation

Complete these shared persistence, authorization and lifecycle prerequisites before starting the stories.

- [ ] T002 [P] Generate the additive migration with Yarn Sequelize CLI under `server/migrations/` (planned filename `server/migrations/20261223000000-create-policy-acknowledgements.js`). Implement all relations, local dates, tenant-composite references, active partial uniqueness, indexes and DB-level append-only evidence protections from data-model.md. Protect referenced identities, chapters and versions from cascading cleanup.
- [ ] T003 [P] Add the shared plan feature, server-controlled cohort gates and default-on admin-only team preference in `shared/utils/PlanHelper.ts`, `shared/constants.ts` and `server/models/Team.ts`. Apply FR-017 dates and all self-hosted editions. Expose the switch under Features in `app/scenes/Settings/Application.tsx`.
- [ ] T004 [P] Implement round-zone calendar operations in `shared/utils/acknowledgementDates.ts` for default dates, overdue, reminder days and effective closure, including UTC fallback and DST.

- [ ] T005 [P] Map the request relation and its keys in `server/models/AcknowledgementRequest.ts` following [data-model.md](data-model.md#ownership-and-coverage): `Request.Team ID`, `Request.original requester ID and retained identity`, `Request.root document UUID`, `Request.current round ID`, `Request.lifecycle`, `Request.created/closed/withdrawn instants and actor`.

- [ ] T006 [P] Map the round relation and its keys in `server/models/AcknowledgementRound.ts` following [data-model.md](data-model.md#ownership-and-coverage): `Round.Request ID`, `Round.sequence`, `Round.creator identity`, `Round.opened and ended instants`, `Round.end reason`, `Round.due date`, `Round.calendar zone`, `Round.message`, `Round.typed-name flag`, `Round.include-descendants flag`.

- [ ] T007 [P] Map the round document relation and its keys in `server/models/AcknowledgementChapter.ts` following [data-model.md](data-model.md#ownership-and-coverage): `Round document.Round`, `Round document.canonical document UUID`, `Round document.stable pack order`, `Round document.title at issue`, `Round document.issue snapshot ID`, `Round document.terminal snapshot ID`.

- [ ] T008 [P] Map the open coverage relation and its keys in `server/models/AcknowledgementCoverage.ts` following [data-model.md](data-model.md#ownership-and-coverage): `Open coverage.Team`, `Open coverage.document`, `Open coverage.request`, `Open coverage.round`.

- [ ] T009 [P] Map the evidence version relation and its keys in `server/models/AcknowledgementVersion.ts` following [data-model.md](data-model.md#ownership-and-coverage): `Evidence version.Team`, `Evidence version.original document UUID`, `Evidence version.evidence version UUID`, `Evidence version.source revision metadata`, `Evidence version.title`, `Evidence version.canonical ProseMirror JSON`, `Evidence version.stable offline-renderable policy text`, `Evidence version.original updated instant`, `Evidence version.capture instant`.

- [ ] T010 [P] Map the selection relation and its keys in `server/models/AcknowledgementSelection.ts` following [data-model.md](data-model.md#audience-and-read-access): `Selection.Round`, `Selection.kind`, `Selection.canonical target ID`, `Selection.retained group label`, `Selection.effective dates`.

- [ ] T011 [P] Map the roster member relation and its keys in `server/models/AcknowledgementMember.ts` following [data-model.md](data-model.md#audience-and-read-access): `Roster member.Round`, `Roster member.original user UUID`, `Roster member.name and email at assignment`, `Roster member.eligibility`, `Roster member.reason and effective times`, `Roster member.departed flag`.

- [ ] T012 [P] Map the member source relation and its keys in `server/models/AcknowledgementSource.ts` following [data-model.md](data-model.md#audience-and-read-access): `Member source.Roster member`, `Member source.selection`, `Member source.effective start/end`, `Member source.group label`.

- [ ] T013 [P] Map the admission issue relation and its keys in `server/models/AcknowledgementAdmissionIssue.ts` following [data-model.md](data-model.md#audience-and-read-access): `Admission issue.Round`, `Admission issue.selection`, `Admission issue.affected user`, `Admission issue.reason`, `Admission issue.detected/resolved instants`.

- [ ] T014 [P] Map the receipt relation and its keys in `server/models/AcknowledgementReceipt.ts` following [data-model.md](data-model.md#receipts-progress-and-retention): `Receipt.ID`, `Receipt.team`, `Receipt.round`, `Receipt.chapter`, `Receipt.recipient roster ID`, `Receipt.original recipient identity`, `Receipt.evidence version ID`, `Receipt.UTC recorded instant`, `Receipt.method`, `Receipt.typed name`, `Receipt.actor ID/name/email`, `Receipt.actor IP and browser`, `Receipt.briefing date`.

- [ ] T015 [P] Map the invitation relation and its keys in `server/models/AcknowledgementInvitation.ts` following [data-model.md](data-model.md#receipts-progress-and-retention): `Invitation.Opaque token digest`, `Invitation.team`, `Invitation.round`, `Invitation.chapter`, `Invitation.roster member`, `Invitation.issue/revocation instants`.

- [ ] T016 [P] Map the delivery relation and its keys in `server/models/AcknowledgementDelivery.ts` following [data-model.md](data-model.md#receipts-progress-and-retention): `Delivery.request ID`, `Delivery.Round`, `Delivery.roster member`, `Delivery.purpose`, `Delivery.channel`, `Delivery.scheduled local day`, `Delivery.state`, `Delivery.claimed/sent instants`, `Delivery.provider correlation`.

- [ ] T017 Register models and associations in `server/models/index.ts`. Verify migration and ORM mapping against PostgreSQL, including cross-round references, duplicate claims and forbidden bulk receipt/version modifications.
- [ ] T018 Implement shared operational, management, chapter-read, self, report, restricted evidence and export checks in `server/policies/acknowledgement.ts`. Enforce team, active identity, effective expiry, feature gates and current grants on every entry point. Permit authorized historical evidence access during disablement or after disposal.
- [ ] T019 Implement version capture and retrieval in `server/commands/acknowledgementSnapshot.ts` from locked persisted title/content and source identity, normalizing legacy Markdown and collaborative state. Preserve necessary private assets independently of cleanup for offline rendering.
- [ ] T020 Implement transactional seal/withdraw primitives in `server/commands/acknowledgementEndRound.ts`. Freeze roster, sources, progress and texts, release coverage, revoke invitations, stop deliveries and emit scoped audit events. Serialize with admission, confirmation, disposal and final handoff.

## Phase 3 · US1 · Run a policy cycle without an administrator (P1, MVP)

Independent test: A direct-grant editor sends to a group plus an overlapping guest. The guest appears once, gains access, confirms twice with a required name and leaves To confirm. A reader sees updated totals and the editor sees the guest’s row.

- [ ] T021 [P] [US1] Exercise preview/create/update/list/info/confirm, minimal editor report and scope parity via authenticated MCP in `server/routes/api/acknowledgements/acknowledgements.test.ts`. Cover canonical slug IDs, unauthorized descendant grants, stale versions, concurrent first submit, reader/public privacy and disabled stale clients.
- [ ] T022 [P] [US1] Exercise competing sends, 10,000/10,001 boundaries, multi-source removal, blocked admissions, departure and retry with separate transactions in `server/commands/acknowledgementAudience.test.ts`.
- [ ] T023 [US1] Resolve stable eligible chapter packs, distinct selections and per-chapter grant obstacles in `server/commands/acknowledgementAudience.ts`. Batch set-based preview and redact hidden chapters. Snapshot Everyone and track direct and selected-group sources independently.
- [ ] T024 [US1] Implement atomic create/update in `server/commands/acknowledgementSave.ts`. Recompute under ordered chapter locks, validate expected round, capacity and manageUsers/target visibility, preserve stronger rights, create requester-attributed shares with ordinary events, and commit roster, coverage, audit and durable initial intents together. Wake workers non-fatally after commit.
- [ ] T025 [US1] Reconcile selected groups and departures on events and catch-up scans in `server/queues/processors/AcknowledgementsProcessor.ts` and `server/queues/tasks/ReconcileAcknowledgementsTask.ts`. Lock admissions, recheck owner grant rights, surface and retry blocked candidates, preserve other sources and partial receipts, revoke invitations on last-source loss and snapshot identities before anonymization.
- [ ] T026 [US1] Implement eligible-person progress, personal next chapter and role-filtered projections in `server/presenters/acknowledgement.ts`. Provide paginated self outstanding work, aggregate live counts, an editor roster and completed-at attribution from the last chapter.
- [ ] T027 [US1] Implement shared first-writer confirmation in `server/commands/acknowledgementConfirm.ts`. Recheck access and eligibility under round/member/document locks, return authorized prior receipt before version comparison, require affirmative action and typed name as configured, return updated text/version on stale first submit, and record actor, transport, audit and progress once.
- [ ] T028 [US1] Wire preview/create/update/list/info/confirm and basic report into authenticated routes in `server/routes/api/acknowledgements/acknowledgements.ts`, shared Zod validation in `server/routes/api/acknowledgements/schema.ts` and `server/routes/api/index.ts`. Intersect tenant and visibility filters before pagination.
- [ ] T029 [US1] Register list_acknowledgement_requests, get_acknowledgement_request and confirm_acknowledgement in `server/mcp/tools/acknowledgements.ts` and `server/mcp/index.ts`. Apply OAuth scopes and workspace MCP gate, reuse RPC schemas/commands/projections and derive actor, IP and actual or unavailable user agent from transport.
- [ ] T030 [US1] Add the document management action and accessible request/edit dialog in `app/actions/definitions/documents.tsx` and `app/scenes/Document/components/AcknowledgementDialog.tsx`. Show live distinct count, per-chapter share impact, conflicts, admission issues and all creation controls.
- [ ] T031 [US1] Implement MobX projections and coalesced refreshes in `app/stores/AcknowledgementsStore.ts`. Connect authenticated post-commit invalidations via `server/queues/processors/WebsocketsProcessor.ts`; refetch by visibility, clear private data on role, eligibility, workspace or preference change and keep public shares outside the flow.
- [ ] T032 [US1] Mount chapter banner, basic editor roster and responsive To confirm navigation in `app/scenes/Document/index.tsx`, `app/scenes/ToConfirm.tsx` and `app/routes/authenticated.tsx`. Display exact version, requester, dates, message, personal receipt or action, pack progress and next chapter. Require fresh review after conflict.

## Phase 4 · US2 · Confirm from a phone (P1)

Independent test: In a signed-out phone browser preview an invitation twice, then affirm once and revisit its dated receipt and exact text. A removed recipient or superseded round reveals no text.

- [ ] T033 [P] [US2] Cover sessionless GET/HEAD/POST, forwarded previews, stale display, authorized repeats, invalidation after re-add and simultaneous app/email confirmation in `server/routes/acknowledgementInvitation.test.ts`.
- [ ] T034 [P] [US2] Cover scheduled/manual/retried claims across DST and rounds, opt-out behavior, disable/resume and close/confirm versus final handoff in `server/queues/tasks/AcknowledgementDeliveryTask.test.ts`.
- [ ] T035 [US2] Issue chapter-scoped opaque invitations and verify their digest, issuance generation and current access before any disclosure in `server/commands/acknowledgementInvitation.ts`. Redact tokens from request logs and analytics.
- [ ] T036 [US2] Mount sessionless mobile read and same-origin affirmative POST handlers in `server/routes/acknowledgementInvitation.ts` and `server/routes/index.ts`. Render intended person, exact chapter, required name, stale-review state and dated retained receipt, using private/no-store, no-referrer and rate limits. Use the shared confirm command with email attribution.
- [ ] T037 [US2] Build the all-edition policy email in `server/emails/templates/AcknowledgementEmail.tsx` with title, deadline, message, original-language 600-character excerpt, Open policy and Acknowledge actions for next and remaining outstanding chapters.
- [ ] T038 [US2] Implement bounded initial/reminder delivery in `server/queues/tasks/AcknowledgementDeliveryTask.ts`. Recheck gate, date, outstanding work and access at serialized final handoff, bypass routine email opt-outs, respect inbox/chat settings, use bounded timeouts and suppress retries after ambiguous SMTP acceptance.
- [ ] T039 [US2] Register cron sweeps and the manager Nudge RPC/action in `server/queues/tasks/ScheduleAcknowledgementsTask.ts`, `server/routes/api/acknowledgements/acknowledgements.ts` and `app/scenes/Document/components/AcknowledgementDialog.tsx`. Recover unwoken intents and share request/person/local-day claims across triggers and rounds. Schedule due −3, due day and weekly thereafter, skip missed dates on resume, and invoke seal at due +30 even while disabled.

## Phase 5 · US3 · Deliver evidence to an auditor (P1)

Independent test: Export a seeded round with two acknowledged versions and a departed recipient. Match each receipt offline and repeat as admin after document deletion. Only the initiating authorized identity can download each archive.

- [ ] T040 [P] [US3] Cover report filters, retained access, withdrawals and export/list/info/download authorization in `server/routes/api/acknowledgements/evidence.test.ts`, including another workspace, former owner and generic FileOperation routes.
- [ ] T041 [P] [US3] Verify retry-stable ZIP contents, mixed revisions, Unicode, private assets, formula cells, deleted documents and seven-year retention across cleanup in `server/queues/tasks/AcknowledgementExportTask.test.ts`.
- [ ] T042 [US3] Extend report/list projections in `server/presenters/acknowledgement.ts` and `server/routes/api/acknowledgements/acknowledgements.ts`. Intersect status, historical group and method before counting/paging, include chapter attribution, removal/departure, frozen earlier rounds and explicitly restricted withdrawals.
- [ ] T043 [US3] Build the Report tab beside History in `app/scenes/Document/components/AcknowledgementReport.tsx` and `app/scenes/Document/index.tsx`. Show scoped filters, four statuses, eligibility, timestamps, typed name, recorder and labelled device data, collapsed prior rounds and authorized per-round export.
- [ ] T044 [US3] Capture a transactionally consistent retryable export manifest and extend `server/models/FileOperation.ts` with a migrated evidence kind and associations from data-model.md: `FileOperation.team`, `FileOperation.request`, `FileOperation.round`, `FileOperation.requester`, `FileOperation.evidence cut-off`. Implement authenticated export enqueue and audit in `server/commands/acknowledgementExport.ts`. Retain terminal snapshots on archive/deletion, including documents with only historical rounds, before content is cleared in `server/models/Document.ts`.
- [ ] T045 [US3] Add all-edition PDFKit and embedded Unicode fonts through `package.json` and `yarn.lock`; render paginated, selectable chapter text with lists, tables, code, captions and dates in `server/utils/acknowledgementPdf.ts`.
- [ ] T046 [US3] Stream the private expiring ZIP from the manifest in `server/queues/tasks/AcknowledgementExportTask.ts`. Reauthorize at execution, batch reads, write one roster row/person with actual dated title in header, chapter receipts with labelled actors and version paths, export-time policy.pdf and self-contained version HTML/assets. Implement standard quoting and formula neutralization per contracts/interfaces.md.
- [ ] T047 [US3] Email an authenticated download link in `server/emails/templates/AcknowledgementExportEmail.tsx` and enforce same-team requester plus current export authority on all listing, info, redirect and download paths in `server/routes/api/fileOperations/fileOperations.ts`. Permit authorized admin regeneration after deletion and separate artifact expiry from evidence retention.

## Phase 6 · US4 · Record a shift briefing (P2)

Independent test: A manager imports a sheet with a duplicate, unknown address, invalid date and another shift’s member. Only briefed chapters receive receipts. The picker and row results reveal only eligible attendees in the managed group.

- [ ] T048 [P] [US4] Test attendees/recordAttendance/importAttendance, Everyone, revoked manager rights and picker/CSV parity in `server/routes/api/acknowledgements/attendance.test.ts`.
- [ ] T049 [P] [US4] Test 2,000/2,001 rows, zero writes on oversized input, exact case-insensitive matching, stale chapters and duplicate mixed chapter outcomes in `server/commands/acknowledgementAttendance.test.ts`.
- [ ] T050 [US4] Implement scoped lookup, bounded CSV preflight and transactional per-chapter recording in `server/commands/acknowledgementAttendance.ts`. Recheck group admin and current eligible membership, selected chapters and versions. Preserve first receipts; attribute name/device to recorder, record briefing date and audit method in_person.
- [ ] T051 [US4] Add validated attendees, recordAttendance and importAttendance RPCs in `server/routes/api/acknowledgements/acknowledgements.ts` and `server/routes/api/acknowledgements/schema.ts`. Paginate picker and return row/attendee and chapter outcomes with identical no-match for unknown and out-of-scope people.
- [ ] T052 [US4] Expose a manager-accessible attendance action and responsive picker/CSV form in `app/scenes/Document/components/AcknowledgementAttendance.tsx` and `app/scenes/Document/index.tsx`. Show chapter/version selection, default local briefing date and row results independently of report permission.

## Phase 7 · US5 · Maintain a handbook across rounds (P2)

Independent test: Confirm one of two chapters and correct a typo. Re-ask after changing pack membership. Verify fresh outstanding work, historical receipts and frozen roster, then close while a reminder is pending.

- [ ] T053 [P] [US5] Test newRound/close/withdraw with expected round IDs, forbidden stale clients and restricted historical evidence in `server/routes/api/acknowledgements/lifecycle.test.ts`.
- [ ] T054 [P] [US5] Test re-ask versus competing send, close versus confirmation/delivery, and covered chapter disposal under separate transactions in `server/commands/acknowledgementLifecycle.test.ts`.
- [ ] T055 [US5] Implement atomic full-audience re-ask, manual close and withdrawal in `server/commands/acknowledgementLifecycle.ts` using seal and create primitives. Re-resolve current pack and sources, share checks, claims and fresh invitations; roll back entire replacement on conflict. Hook archive and deletion into the same disposal transaction in `server/models/Document.ts` and `server/commands/documentPermanentDeleter.ts`.
- [ ] T056 [US5] Expose validated newRound/close/withdraw in `server/routes/api/acknowledgements/acknowledgements.ts`. Audit transitions and invalidate live clients after commit. Enforce due +30 synchronously against delayed scheduler activity.
- [ ] T057 [US5] Add Ask everyone again, close and withdraw controls in `app/scenes/Document/components/AcknowledgementDialog.tsx` and round navigation in `app/scenes/Document/components/AcknowledgementReport.tsx`. Show the effect on current work and retained prior evidence before submitting.

## Phase 8 · Polish and release validation

Validate the combined workflow and measure the rollout.

- [ ] T058 Implement FR-019 aggregation in `server/queues/processors/AcknowledgementMetricsProcessor.ts` and capture the first committed 90% crossing on receipt or denominator changes in `server/commands/acknowledgementConfirm.ts` and `server/commands/acknowledgementAudience.ts`. Deduplicate committed starts, methods, reminder sends and successful exports. Use matching activity/reporting windows and predefine frontline cohort. Exclude identifying data and text.
- [ ] T059 Run targeted collocated Vitest cases, TypeScript and lint per `specs/001-policy-acknowledgements/quickstart.md`. Exercise the real worker, signed-out phone timing, mixed-version offline ZIP, permission changes, lifecycle races, retention and capacity fixtures. Reconcile audit and telemetry with known counts.
- [ ] T060 Record field evidence against SC-001–005 in `specs/001-policy-acknowledgements/quickstart.md` during pilot and GA review: mobile time under one minute, ≥40% frontline email share, three of four annual cycles, Tallis auditor acceptance, editor-led export and zero open P1 bugs at 1.15 GA.

## Dependencies and parallel execution

Setup → foundation → US1. US2, US3 and US4 can then build on US1 using seeded recipients, mixed-version rounds or managed groups respectively. US5 integrates the US1 pack, US2 delivery and US3 historical report. US4 is independent of US5. Complete all stories before release validation. Serialize edits to shared RPC, document and report files across stories.

Within foundation, run the migration, gate and calendar tasks together, then implement the individual model files in parallel before registration. In each story, its two initial [P] test tasks can run together. US1 splits RPC behavior from audience transactions, US2 splits mobile routes from worker timing, US3 splits authorization from archive contents, US4 splits manager scope from CSV recording, and US5 splits lifecycle RPCs from database races.

## Implementation strategy

Deliver US1 first as the authenticated editor-to-recipient MVP and validate the editor, guest and reader views independently. Add signed-out completion and auditor export as the remaining P1 increments. Validate witnessed briefings and handbook renewal separately against their independent tests. Use the feature gate for rollout and rollback while retaining authorized evidence readers and automatic closure.
