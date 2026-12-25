# Tasks: Policy Acknowledgements

Use [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [RPC contracts](contracts/rpc.md) and [quickstart.md](quickstart.md). Paths are repository-relative. [P] marks independent work within the indicated batch. Story labels follow the specification. Field citations use the literal record and field descriptions in the model table.

## Phase 1: Setup

Prepare an isolated environment. Proceed when both databases migrate and mail and private storage are isolated.

- [X] T001 Configure development and test services from `.env.sample` following `specs/001-policy-acknowledgements/quickstart.md`, check Node against `package.json`, install with Yarn and establish clean database baselines.
- [X] T002 [P] Define separate typed personal, aggregate, manager and evidence DTOs, lifecycle values and RPC inputs in `shared/types/acknowledgements.ts` following contracts/rpc.md.
- [X] T003 [P] Extend `shared/types/plans.ts` and `shared/types/team.ts` with the capability, default-on preference and optional validated workspace IANA zone.

## Phase 2: Foundational prerequisites

Complete before story work. Verify migrations on fresh PostgreSQL and check that unavailable workspaces retain evidence and cleanup access.

- [X] T004 Generate `server/migrations/<timestamp>-create-acknowledgements.js` with Yarn Sequelize CLI (use generated timestamp). Implement the core records cited in T005–T008, tenant keys, compound references, indexes, partial uniqueness, immutable history protections and non-cascading live IDs per data-model.md. Apply to both databases.
- [X] T005 [P] Map the lifecycle tables in `server/models/AcknowledgementRequest.ts`, `server/models/AcknowledgementChapter.ts` and `server/models/AcknowledgementRound.ts` per data-model.md — `Request.rootId`, `Request.creatorId and identity snapshot`, `Request.message`, `Request.requireName`, `Request.currentRoundId`, `Request.state`, `Request.createdAt`, `Request.endedAt`, `Request.retainUntil`, `Request.change counter`. `Chapter.requestId`, `Chapter.documentId`, `Chapter.position`, `Chapter.initial and last retained version IDs`, `Chapter.releasedAt`. `Round.requestId`, `Round.number unique per request`, `Round.zone`, `Round.deadline`, `Round.expiresAt`, `Round.openedAt`, `Round.frozenAt`, `Round.final configuration and counts`.
- [X] T006 [P] Map audience history and membership provenance in `server/models/AcknowledgementSelection.ts`, `server/models/AcknowledgementParticipant.ts` and `server/models/AcknowledgementGrant.ts` per data-model.md — `Selection and source interval.roundId`, `Selection and source interval.direct user/group/Everyone selector`, `Selection and source interval.group label`, `Selection and source interval.userId for matched source`, `Selection and source interval.start/end and reason`. `Participant.unique round/user`, `Participant.identity and email snapshot`, `Participant.entry generation`, `Participant.joinedAt`, `Participant.removedAt`, `Participant.departedAt`, `Participant.completedAt`, `Participant.confirmed chapter count`, `Participant.frozen status`. `Grant.request/document/user`, `Grant.granting actor`, `Grant.membershipId`, `Grant.createdAt`, `Grant.releasedAt`, `Grant.blockedAt`.
- [X] T007 [P] Map append-only evidence in `server/models/AcknowledgementVersion.ts`, `server/models/AcknowledgementResponse.ts` and `server/models/AcknowledgementJournal.ts` per data-model.md — `Version.team/document`, `Version.revision identifier when present`, `Version.persisted update time`, `Version.title`, `Version.canonical editor JSON`, `Version.deterministic readable text`, `Version.content digest`, `Version.capturedAt`. `Response.unique participant/chapter`, `Response.roundId`, `Response.versionId bound to chapter document`, `Response.recipient snapshot`, `Response.recordedAt`, `Response.app/email/in_person`, `Response.optional trimmed name`, `Response.IP and user agent`, `Response.recorder identity and briefingDate required only for in_person`. `Journal.request`, `Journal.round`, `Journal.actor snapshot or system`, `Journal.action`, `Journal.method`, `Journal.time`, `Journal.change details and audience deltas`.
- [X] T008 [P] Map durable invitation and channel reservations in `server/models/AcknowledgementDelivery.ts` per data-model.md — `Invitation and delivery.participant`, `Invitation and delivery.generation`, `Invitation and delivery.chapter scope`, `Invitation and delivery.mailbox binding`, `Invitation and delivery.opaque token digest`, `Invitation and delivery.revocation`, `Invitation and delivery.kind`, `Invitation and delivery.slot`, `Invitation and delivery.local day`, `Invitation and delivery.state and handoff time`.
- [X] T009 Register models and associations in `server/models/index.ts`. Implement pinned local calendar and expiry guards in `server/utils/acknowledgementDates.ts` using UTC fallback.
- [X] T010 Implement and register abilities in `server/policies/acknowledgement.ts` and `server/policies/index.ts` for cohort and tier or self-hosted availability, active roles, creator/root ownership with all-chapter edit rights, admin history, current read and sharing rights. Separate operational checks from evidence and automatic cleanup.
- [X] T011 Mount `server/routes/api/acknowledgements/acknowledgements.ts` in `server/routes/api/index.ts` with authenticated context, shared Zod validation in `server/routes/api/acknowledgements/schema.ts`, canonical IDs, scoped lookups, standard errors and pagination. Exclude public shares.
- [X] T012 Implement transactional journal writes and sanitized after-commit invalidations in `server/commands/acknowledgementEvents.ts` and `server/queues/processors/AcknowledgementsProcessor.ts`. Register the processor and target only authorized channels.

## Phase 3: US1 — Run a policy cycle without an administrator (P1, MVP)

An editor sends a fixed pack and readers finish it in Outline. Verify two overlapping viewer/guest selections produce two invitations, one per person. Reject blank names, show one of two and the next link, then retry the final chapter and verify one receipt and no outstanding item.

### Tests

- [X] T013 [P] [US1] Cover preview/create/list/info/review/confirm in `server/routes/api/acknowledgements/acknowledgements.test.ts`, including slug IDs, exclusions, roles, stale preview/text, counts at 0/10,000/10,001, overlap races, grant rollback, descendant isolation and duplicate retries with persisted reloads.
- [X] T014 [P] [US1] Cover scoped list/view/confirm, explicit assent, stale versions, forbidden proxy data and competing app submissions in `server/mcp/tools/acknowledgements.test.ts`.
- [X] T015 [P] [US1] Verify forced fetch coalescing, progress, receipt replacement and cache eviction in `app/stores/AcknowledgementsStore.test.ts`.
- [X] T016 [P] [US1] Verify entry deduplication, preference handling, revoked access and queue recovery in `server/queues/tasks/AcknowledgementDeliveryTask.test.ts`.

### Implementation

- [X] T017 [US1] Build set-based chapter traversal and active direct/group/Everyone union in `server/commands/acknowledgementPreview.ts`. Return ordered eligible coverage, permitted exclusions, distinct count, paginated share blockers and drift fingerprint.
- [X] T018 [US1] Add provenance to `server/models/UserMembership.ts` and implement reversible sender-attributed reads in `server/commands/acknowledgementGrants.ts`. Exclude from inheritance, descendant queries and ordinary share mail. Preserve independent rights, detach upgrades and block revoked grants in `server/routes/api/documents/documents.ts`.
- [X] T019 [US1] Implement atomic send in `server/commands/acknowledgementCreate.ts`. Lock canonical documents in UUID order before request and participants with targeted NO_KEY_UPDATE where applicable. Revalidate fingerprint, authority, coverage, future deadline and audience bounds. Bulk reserve chapters, round, sources, grants and initial intents with audit and nonfatal after-commit enqueue.
- [X] T020 [US1] Capture immutable titled ProseMirror snapshots with DocumentHelper fallback in `server/commands/acknowledgementReview.ts`. Serialize with edits and deduplicate using revision and payload.
- [X] T021 [US1] Implement shared first-receipt insertion in `server/commands/acknowledgementConfirm.ts`. Recheck live eligibility and expiry under ordered locks before returning retries, validate assent, name and reviewed version for inserts, derive actor and network facts, update counts only on insertion and journal completion.
- [X] T022 [US1] Implement aggregate and personal projections in `server/presenters/acknowledgement.ts` per model transition 2, including readable next chapter, overdue status and dated receipts. Wire preview/create/list/info/review/confirm with operation schemas in `server/routes/api/acknowledgements/acknowledgements.ts` and sibling `server/routes/api/acknowledgements/schema.ts`.
- [X] T023 [P] [US1] Register list_acknowledgements, view_acknowledgement and write tool confirm_acknowledgement in `server/mcp/tools/acknowledgements.ts` and `server/mcp/index.ts`. Reuse caller scopes, schemas and commands, require explicit version and consent, classify as app.
- [X] T024 [P] [US1] Implement mandatory entry mail and preference-aware inbox/chat in `server/queues/tasks/AcknowledgementDeliveryTask.ts` and `server/emails/templates/Acknowledgement.tsx`. Render FR-10 content with both actions targeting authenticated review until US2. Recheck under participant lock at bounded handoff and beforeSend, quarantine uncertain attempts and sweep stranded intents in `server/queues/tasks/AcknowledgementSweepTask.ts`.
- [X] T025 [P] [US1] Register `app/stores/AcknowledgementsStore.ts` in `app/stores/RootStore.ts` with keyed coalescing, separate observable projections, scoped socket refetch and eviction on access changes, disable, logout and reconnect.
- [X] T026 [P] [US1] Add Request acknowledgement to `app/menus/DocumentMenu.tsx` and build `app/scenes/Acknowledgements/Create.tsx` with descendants, live audience preview, exclusions, share repair guidance, message, name option, local +14 default and blocked or stale Send handling.
- [X] T027 [P] [US1] Register To confirm in `app/routes/index.tsx` with navigation and paginated `app/scenes/Acknowledgements/List.tsx`. Mount `app/components/AcknowledgementBanner.tsx` in `app/scenes/Document/index.tsx` with responsive FR-08 details, read-only review, explicit assent, stale refresh, progress and receipt.

## Phase 4: US2 — Confirm from a phone (P1)

Enable passwordless review. Open a forwarded reminder signed out and verify no disclosure. Verify by mailbox, confirm deliberately, revisit the initial link and check the original receipt. Race a nudge with a scheduled reminder and complete before dispatch.

### Tests

- [X] T028 [P] [US2] Exercise requestCode/verify/emailReview/emailConfirm and scope exchange in `server/routes/api/acknowledgements/email.test.ts` with Redis, including passive opens, generic failures, limits, failed and concurrent consumption, expiry, changed mailbox, revocation and receipt revisits.
- [X] T029 [P] [US2] Test nudge authorization and daily races, DST, deadline edits, disabled slots, uncertain retries and completion before handoff in `server/queues/tasks/AcknowledgementDeliveryTask.test.ts` with fake time and captured mail.

### Implementation

- [X] T030 [US2] Implement opaque invitation issuance and mailbox-bound challenges in `server/commands/acknowledgementInvitation.ts` and `server/emails/templates/AcknowledgementCode.tsx`. Replace five-minute keyed digests, consume via GETDEL even on failure and issue ten-minute scoped secure cookies per contract.
- [X] T031 [US2] Register origin-checked, CSRF-protected and IP/invitation-limited public POST handlers in `server/routes/api/acknowledgements/email.ts` via `server/routes/api/acknowledgements/acknowledgements.ts`. Reauthorize every scoped request and chapter exchange, reuse first receipts with email attribution and prevent caching or secret logging.
- [X] T032 [P] [US2] Mount neutral signed-out `app/scenes/Acknowledgements/Email.tsx` through `app/routes/index.tsx`. Capture and erase fragments, suppress referrers, support code, name, explicit review, receipt revisits and next chapter, clear state on exit or expiry. Point both actions in `server/emails/templates/Acknowledgement.tsx` to this flow.
- [X] T033 [P] [US2] Implement local −3, due and weekly overdue slots in `server/queues/tasks/AcknowledgementSweepTask.ts` and `server/queues/tasks/AcknowledgementDeliveryTask.ts`. Share daily reservations with nudges, skip missed or disabled slots, recheck current slot and next text at dispatch and preserve prior eligible invitations.
- [X] T034 [US2] Wire owner/admin nudge with expected round and queued count in `server/routes/api/acknowledgements/acknowledgements.ts` and `app/components/AcknowledgementBanner.tsx`.

## Phase 5: US3 — Demonstrate what staff confirmed (P1)

Deliver historical reporting. Confirm two revisions, reask, observe live reset, close and export both rounds. After deletion match receipts offline through admin history and verify ordinary readers see only permitted progress.

### Tests

- [X] T035 [P] [US3] Cover reask/close/history/report in `server/routes/api/acknowledgements/report.test.ts`, including competing submissions, frozen totals, historical filters, deletion, revocation and retention boundaries.
- [X] T036 [P] [US3] Cover export/exportInfo/download in `server/queues/tasks/AcknowledgementExportTask.test.ts`, checking consistent capture, private requester access, retry, Unicode, CSV safety, version joins and device exclusion across ZIP entries.

### Implementation

- [X] T037 [P] [US3] Generate `server/migrations/<timestamp>-add-acknowledgement-evidence-jobs.js` via Sequelize CLI, migrate and register `server/models/AcknowledgementEvidenceJob.ts` per data-model.md — `Evidence job.team/request/round/requester`, `Evidence job.capture time`, `Evidence job.frozen manifest`, `Evidence job.private object key`, `Evidence job.state`, `Evidence job.safe failure reason and expiry`.
- [X] T038 [P] [US3] Install PDFKit and required typings via Yarn in `package.json` and `yarn.lock`. Embed licensed Unicode fonts with license notices for paginated worker rendering in `server/utils/AcknowledgementPdf.ts`.
- [X] T039 [US3] Implement freeze, future-dated reask and close in `server/commands/acknowledgementLifecycle.ts` per transitions 2–3. Serialize against responses, rotate generations, reconcile grants, reset live totals, invalidate sessions, cancel obsolete deliveries and journal each transition.
- [X] T040 [US3] Integrate pre-loss text capture and pack closure into `server/models/Document.ts`. Run local day-30 expiry even while disabled in `server/queues/tasks/AcknowledgementSweepTask.ts`. Protect evidence from ordinary cleanup and enforce transition 4 in `server/queues/tasks/AcknowledgementRetentionTask.ts`.
- [X] T041 [US3] Build paginated owner/admin summaries and full chapter detail with historical group and method filters in `server/presenters/acknowledgementReport.ts`. Wire history/report/reask/close with current authorization in `server/routes/api/acknowledgements/acknowledgements.ts`.
- [X] T042 [US3] Capture selected or current round manifest and reference versions in one snapshot in `server/commands/acknowledgementExport.ts`. Implement export/exportInfo/download with requester reauthorization, progress, retry, audit and private streaming in `server/routes/api/acknowledgements/acknowledgements.ts`.
- [X] T043 [P] [US3] Stream both CSVs, joined version texts, labeled policy.pdf and manifest exactly per contracts/rpc.md in `server/queues/tasks/AcknowledgementExportTask.ts`. Escape formulas, omit device fields, expire private objects, handle failures and reauthorize before processing and authenticated link mail in `server/emails/templates/AcknowledgementExport.tsx`.
- [X] T044 [P] [US3] Add separately invalidated evidence state in `app/stores/AcknowledgementsStore.ts` and Report beside History in `app/menus/DocumentMenu.tsx`. Register admin history in `app/routes/index.tsx`. Build `app/scenes/Acknowledgements/Report.tsx` with collapsed rounds, filters, chapter detail, reask, close, export status, retry and protected download.

## Phase 6: US4 — Record a shift briefing (P2)

Compare manual and CSV attendance across two shifts. Verify eligible rows only, generic skips, original self-receipts, manager and briefing date. Process 2,000 valid rows exactly once.

### Tests

- [X] T045 [P] [US4] Cover attendees/record/import in `server/routes/api/acknowledgements/attendance.test.ts` including Everyone, cross-shift privacy, lost manager rights, name rules, stale versions and self-confirmation races.
- [X] T046 [P] [US4] Exercise mixed dates, duplicates, exact email matching, absent header and 2,000/2,001 boundaries in `server/commands/acknowledgementAttendance.test.ts` with persisted counts and atomic rejection.

### Implementation

- [X] T047 [P] [US4] Add live GroupUser manager and same-group participant intersection to `server/policies/acknowledgement.ts`, requiring chapter access and excluding personal-name requests.
- [X] T048 [P] [US4] Parse authorized bounded sheets before writes with @fast-csv/parse in `server/utils/acknowledgementSheet.ts`. Enforce FR-14 header and row limits, validate local dates through today and retain row numbers.
- [X] T049 [US4] Implement paginated eligible search and bulk exact case-insensitive workspace resolution in `server/commands/acknowledgementAttendance.ts`. Recheck scope and covered version under lock, reuse receipt insertion with recorder and briefing facts and return privacy-safe row outcomes.
- [X] T050 [US4] Wire validated attendees/record/import in `server/routes/api/acknowledgements/acknowledgements.ts`. Add Record in person to `app/components/AcknowledgementBanner.tsx` and implement picker, date, authorized upload, explicit text coverage and result summary in `app/scenes/Acknowledgements/Attendance.tsx`.

## Phase 7: US5 — Manage changes and stop outreach (P2)

Change group sources, disable across a reminder, restore and withdraw partial work. Verify no replay, stale links or temporary rights, and retained marked evidence.

### Tests

- [X] T051 [P] [US5] Cover update/withdraw, stale counters, fixed coverage, owner loss, tier and admin settings, disabled operations and historical access in `server/routes/api/acknowledgements/lifecycle.test.ts`.
- [X] T052 [P] [US5] Race membership events, capacity releases and repairs in `server/queues/processors/AcknowledgementsProcessor.test.ts`. Verify last-source removal, partial and completed leavers, suspension, re-entry, upgraded and revoked shares and no disabled catch-up.

### Implementation

- [X] T053 [US5] Generate and apply `server/migrations/<timestamp>-add-acknowledgement-pending.js` via Sequelize CLI and register `server/models/AcknowledgementPending.ts` per data-model.md — `Pending addition.request/user`, `Pending addition.source`, `Pending addition.capacity or permission reason`, `Pending addition.firstSeenAt`, `Pending addition.resolvedAt`.
- [X] T054 [US5] Implement locked stable-order audience diffs per transition 1 in `server/commands/acknowledgementReconcile.ts`. Preserve intervals and receipts, release owned grants, retry capacity and permission blocks without overriding revocation, alert owners and enqueue fresh entries after commit.
- [X] T055 [US5] Subscribe to group, user, membership and access changes in `server/queues/processors/AcknowledgementsProcessor.ts`. Add bounded periodic repair in `server/queues/tasks/AcknowledgementSweepTask.ts` and suppress new obligations during disablement while continuing cleanup.
- [X] T056 [US5] Extend `server/commands/acknowledgementLifecycle.ts` and `server/routes/api/acknowledgements/acknowledgements.ts` with preview-checked update, expected round and counter checks, immediate message/deadline rescheduling, pending list and withdrawal with terminal cleanup, listing suppression and evidence labels.
- [X] T057 [P] [US5] Enforce admin-only preference updates in `server/routes/api/teams/teams.ts` and expose the Features switch in `app/scenes/Settings/Features.tsx` via `app/routes/index.tsx`. Invalidate active views and suppress outreach across availability changes.
- [X] T058 [P] [US5] Add audience and share repreview, pending repair, deadline/message edits, withdrawal confirmation and retained labels in `app/scenes/Acknowledgements/Report.tsx` and `app/stores/AcknowledgementsStore.ts`.

## Phase 8: Polish and cross-cutting concerns

Verify release readiness against SC-01–05. Keep partner outcomes pending until measured.

- [X] T059 [P] Expose FR-21 admin audit events through `shared/types/events.ts` and `server/commands/acknowledgementEvents.ts`. Compute all five deduplicated metrics in `server/queues/tasks/AcknowledgementMetricsTask.ts`, separating unreached rounds from first 90% crossings. Check logs and sockets for sensitive fields.
- [ ] T060 [P] Check keyboard focus, screen readers, translated US English, narrow layouts and shared-device clearing in `app/components/AcknowledgementBanner.tsx` and `app/scenes/Acknowledgements/Email.tsx`. Measure signed-out completion time.
- [ ] T061 Run targeted Vitest suites including all added files, Yarn type, lint and formatting checks and scenarios 1–7 in `specs/001-policy-acknowledgements/quickstart.md`. Record scale, query, memory, concurrency, offline evidence and queue recovery results.
- [X] T062 Document schema-first worker/client rollout, capability rollback preserving expiry and cleanup, partner cycles, P1 defect count, Tallis acceptance, mobile and frontline thresholds in `specs/001-policy-acknowledgements/quickstart.md`. Gate widening on actual results.

## Dependencies and execution order

Setup → foundation → US1 → {US2, US3, US4} → US5 → polish. US4 uses US1 receipts directly. US5 integrates US2 schedules and US3 lifecycle and can proceed independently of US4 once shared edits land. Finish all stories before polish.

Within each story run contract tests first, then implementation in order except for the batches below. Rerun that story’s tests and independent scenario before advancing. Serialize edits to common routers, policies, workers, stores and navigation across stories. Each migration placeholder denotes the exact suffix with the CLI-assigned timestamp.

## Parallel examples

- Setup T002 + T003. After T004 run T005–T008 together.
- US1 runs T013–T016 together, then T023–T025 after T022 and T026 + T027 after T025.
- US2 runs T028 + T029, then T032 + T033 after T031.
- US3 runs T035 + T036, T037 + T038, then T043 + T044 after T042.
- US4 runs T045 + T046, then T047 + T048.
- US5 runs T051 + T052, then T057 + T058 after T056.
- Polish runs T059 + T060 before T061.

## Implementation strategy

Demo US1 in an isolated workspace as the MVP. Keep rollout gated until lifecycle safeguards and acceptance checks pass. Add mobile and evidence for the remaining P1 scope, then briefing and management. Parallel teams can use independent fixtures for each story and integrate shared files in task order.

## Implementation and verification notes

The core migration includes the evidence jobs and pending audience tables from T037 and T053 so the schema can deploy before any worker. The registered models use the same composite constraints. Team administration reuses the existing team update policy. Notification delivery uses the existing workspace notification infrastructure.

T060 and T061 have automated coverage and local results in quickstart.md. Real assistive technology, timed mobile use and staging outage recovery remain unverified. Keep those checks open until observations are available.
