---
description: "Implementation tasks for release 1.15 policy acknowledgements"
---

# Tasks: Policy Acknowledgements

Use [the plan](plan.md), [specification](spec.md), [data model](data-model.md), [research decisions](research.md), [interface contracts](contracts/interfaces.md) and [validation guide](quickstart.md). Paths in tasks are relative to the repository root. New module names are proposed implementation paths. A [P] marks work that can run alongside the named peers once its prerequisites are met.

## Phase 1 — Setup

- [ ] T001 Prepare the development and isolated test databases, Redis, worker, SMTP sink and private storage using `specs/001-policy-acknowledgements/quickstart.md`; verify the baseline migrations run with the Node and Yarn versions in `.nvmrc` and `package.json`.

## Phase 2 — Foundation

- [ ] T002 [P] Generate the additive migration with Sequelize CLI under `server/migrations/` (target name `20261223000000-create-policy-acknowledgements.js`; use the generated timestamp). Implement all records, scoped composite references, unique and partial indexes, pending/history/report lookup indexes and append-only evidence from the field citations below. Exercise migrate/rollback on a disposable database and ensure live document/user cleanup cannot cascade to evidence.
  - [data-model.md](data-model.md) — `Request.ID`, `Request.team ID`, `Request.canonical root ID`, `Request.owner ID`, `Request.display snapshot`, `Request.optimistic version`, `Request.created time`, `Request.open/closed/withdrawn state`, `Request.terminal time`, `Request.reason`, `Request.retain-until`.
  - [data-model.md](data-model.md) — `Round.Request ID`, `Round.ordinal`, `Round.start/end times`, `Round.current/superseded/closed/withdrawn state`, `Round.message`, `Round.due date`, `Round.calendar zone`, `Round.typed-name option`, `Round.nested option`, `Round.first time reaching 90%`.
  - [data-model.md](data-model.md) — `Audience rule.Round`, `Audience rule.source kind`, `Audience rule.stable subject key`, `Audience rule.display label`, `Audience rule.effective start/end`.
  - [data-model.md](data-model.md) — `Covered document.Round`, `Covered document.document UUID`, `Covered document.ordered position`, `Covered document.last known title`, `Covered document.retained reference snapshot ID`.
  - [data-model.md](data-model.md) — `Participant.Round`, `Participant.user UUID`, `Participant.name/email at admission`, `Participant.admitted/removed/departed timestamps`, `Participant.active flag`, `Participant.completed chapter count`, `Participant.completion time`.
  - [data-model.md](data-model.md) — `Participant source.Participant`, `Participant source.audience rule`, `Participant source.effective start/end`, `Participant source.selected group labels`, `Participant source.round group membership`.
  - [data-model.md](data-model.md) — `Snapshot.Stable snapshot ID`, `Snapshot.team/document UUID`, `Snapshot.source version marker`, `Snapshot.source revision ID`, `Snapshot.title`, `Snapshot.updated time`, `Snapshot.immutable ProseMirror JSON`, `Snapshot.retained policy-bearing assets`, `Snapshot.render format version`.
  - [data-model.md](data-model.md) — `Attestation.Participant`, `Attestation.covered document`, `Attestation.reviewed snapshot ID`, `Attestation.timestamp`, `Attestation.method`, `Attestation.recipient identity at response`, `Attestation.optional typed name`, `Attestation.submitter identity`, `Attestation.IP`, `Attestation.browser`, `Attestation.optional briefing date/group`.
  - [data-model.md](data-model.md) — `Delivery intent.Team`, `Delivery intent.request`, `Delivery intent.round`, `Delivery intent.participant`, `Delivery intent.purpose`, `Delivery intent.local delivery date`, `Delivery intent.state`, `Delivery intent.attempt time`, `Delivery intent.delivery key. Challenge mail has independent short-lived state`.
  - [data-model.md](data-model.md) — `Export operation.Request`, `Export operation.round`, `Export operation.team`, `Export operation.requesting user`, `Export operation.generation status`, `Export operation.export snapshot time`, `Export operation.pinned reference snapshot IDs`, `Export operation.private storage key`, `Export operation.expiry`.
- [ ] T003 [P] Define shared methods, statuses and contract payload types in `shared/types/policyAcknowledgements.ts` and the workspace feature in `shared/types/plans.ts` and `shared/utils/PlanHelper.ts`. Expose the server capability through `server/models/Team.ts` using host plan, cloud cohort and default-on admin preference, with all self-hosted editions eligible. Expose workspace calendar zone with UTC fallback.
- [ ] T004 Map the migration to registered Sequelize models starting at `server/models/PolicyAcknowledgementRequest.ts` and `server/models/index.ts`. Implement associations, encrypted sensitive fields/private retained assets, frozen round reads and transaction guards in team/request/round, participant, document order. Check effective local expiry and capability on every active path, including queued work.
- [ ] T005 Implement active vs historical authorization in `server/policies/policyAcknowledgement.ts` and register it with the policy loader. Scope by workspace and current authority on the root or covered document as appropriate. Reserve deleted-root history for workspace admins. Define typed transactional lifecycle and export events in `server/models/Event.ts` with restricted admin visibility and no device or typed-name payload.
- [ ] T006 Mount authenticated validated RPC in `server/routes/api/index.ts` with common schemas in `server/routes/api/policyAcknowledgements/schema.ts`. Use the contract’s pagination, canonical document UUID resolution, envelope and validation/access/conflict semantics. Add the admin-only Features switch in `app/routes/settings.tsx` and `app/scenes/Settings/Features.tsx`, persisting the preference through authorized team updates.

## Phase 3 — US1 Run a policy request (P1, MVP)

**Independent test.** A non-admin editor shares a handbook and chapter with a guest selected twice. Check one recipient and invitation, both ordinary view grants, the date and next chapter after the first confirmation, and an empty To confirm list after the second. Have another reader confirm an edited revision and compare receipts.

- [ ] T007 [P] [US1] Specify preview/create/list/info/confirm contract cases in `server/routes/api/policyAcknowledgements/policyAcknowledgements.test.ts`, including slug persistence, eligibility, stale shares, zero partial writes, limits, receipts across edits, concurrent confirmations and reader privacy.
- [ ] T008 [P] [US1] Specify list/detail/self-confirm tool parity, OAuth scope, actor/device attribution and retry behavior in `server/mcp/tools/policyAcknowledgements.test.ts`.
- [ ] T009 [US1] Implement side-effect-free distinct audience expansion and ordered published pack preview in `server/commands/policyAcknowledgementPreview.ts`. Resolve people, groups and Everyone including active guests/viewers, page missing grants and report blockers. Check editor/admin authority, chapter sharing and target-user access.
- [ ] T010 [US1] Implement atomic creation and reusable admission in `server/commands/policyAcknowledgementCreate.ts`; extract ordinary membership creation from `server/routes/api/documents/documents.ts`. Lock root, revalidate exact preview, capacity and open-root uniqueness; retry serialization conflicts, return refreshed preview on changes, batch only missing Read grants, first round, sources, roster, audit and invitation intents together. Owe all covered chapters implicitly.
- [ ] T011 [P] [US1] Capture scoped retained review text and policy assets from one persisted version in `server/commands/policyAcknowledgementReview.ts`. Bind issued snapshot to reader/assignment and chapter, including title and version; require review of persisted text when live collaboration is ahead.
- [ ] T012 [P] [US1] Implement registered invite worker and recoverable pending-intent drain in `server/queues/tasks/PolicyAcknowledgementDeliveryTask.ts` and transactional mail in `server/emails/templates/PolicyAcknowledgementEmail.tsx`. Enqueue non-fatally after commit, serialize final eligibility and dispatch claim with completion/closure, use stable delivery keys and reconcile ambiguous handoffs. Include current owner message, deadline, 600-character original-language excerpt and both actions for one outstanding chapter. Link to authenticated review until US2 connects mailbox review. Respect preferences for optional inbox/chat via `server/queues/processors/NotificationsProcessor.ts`.
- [ ] T013 [US1] Implement first-response insertion in `server/commands/policyAcknowledgementConfirm.ts`. Check current access, eligibility, reviewed snapshot and trimmed required name under transaction guards; derive actor/time/device from context. Return the eligible winner on retries and races, update chapter/active-completion counts, first 90% timestamp and audit once. Preserve existing assignments after edits.
- [ ] T014 [US1] Expose preview/create/list/info/confirm in `server/routes/api/policyAcknowledgements/policyAcknowledgements.ts`; use a reader-specific presenter in `server/presenters/policyAcknowledgement.ts` for own status/date, accessible next chapter and completed/active totals. List overdue obligations in stable deadline order. Exclude public shares.
- [ ] T015 [P] [US1] Register the three contract tools in `server/mcp/tools/policyAcknowledgements.ts` and `server/mcp/index.ts`, reusing RPC validation, scopes, presenters and commands with observed transport context. Apply read-only/idempotent annotations.
- [ ] T016 [P] [US1] Reconcile group, Everyone, access and user changes in `server/queues/processors/PolicyAcknowledgementProcessor.ts` with current owner authority and T010 admission checks. Dedupe blocked-admission owner alerts, retain partial evidence, stop delivery on last-source loss, reactivate prior progress on rejoin and label departures. Broadcast identity-free invalidations on authorized document channels.
- [ ] T017 [US1] Connect coalesced, paginated viewer-specific data in `app/stores/PolicyAcknowledgementsStore.ts` and `app/stores/RootStore.ts`. Refetch on invalidation, evict on permission, feature, account or workspace change.
- [ ] T018 [US1] Mount the launch dialog and personal banner in `app/scenes/Document/index.tsx`, and To confirm navigation and scene via `app/routes/authenticated.tsx`. Support live count, optional descendants/message/name, default +14-day deadline, explicit share acceptance and refreshed previews. Show requester, deadline, message, live totals, deliberate chapter review/submit, dated receipt, pack count and next link on desktop and mobile.

## Phase 4 — US2 Confirm from a phone (P1)

**Independent test.** Open a forwarded link signed out and verify it reveals no policy. On the addressed recipient’s phone, prove mailbox access, deliberately confirm, and revisit the same receipt. Check a blank required name leaves the assignment outstanding.

- [ ] T019 [P] [US2] Specify neutral GET/HEAD, scoped proof, typed-name, replay, shared-device exit and disabled/ended-round behavior in `server/routes/policyAcknowledgementEmail.test.ts`.
- [ ] T020 [P] [US2] Cover invite/reminder content, preference-independent mail, stale eligibility and dispatch retries with mocked mail and a test clock in `server/queues/tasks/PolicyAcknowledgementDeliveryTask.test.ts`.
- [ ] T021 [US2] Implement scoped opaque email actions and mailbox-code issuance/verification in `server/routes/policyAcknowledgementEmail.ts` and wire `server/routes/index.ts` and `server/emails/templates/PolicyAcknowledgementEmail.tsx`. Serve inert private non-cacheable landings. Rate-limit via ephemeral Redis, expire and atomically consume proof, bind it to browser/recipient/chapter/round, require fresh proof on shared devices, protect POSTs from CSRF and grant only scoped review. Reuse review/confirm with method email and current access checks.
- [ ] T022 [US2] Mount signed-out mobile review in `app/routes/index.tsx` and `app/scenes/PolicyAcknowledgementEmail.tsx`. Support matching personal session or mailbox challenge, explicit consent, required name, exact read-only receipt and separately scoped next chapter. Clear session and private state on exit. Time the standard flow against one minute.

## Phase 5 — US3 Supply evidence to an auditor (P1)

**Independent test.** Seed two rounds, mixed versions, a partial pack and a departed employee. Compare owner report and offline ZIP, delete the root and repeat as admin. Observe a reader’s live totals and inspect their RPC/socket payloads for named data.

- [ ] T023 [P] [US3] Cover combined report filters, frozen rosters, history discovery, report/export role differences and revoked download access in `server/routes/api/policyAcknowledgements/report.test.ts`.
- [ ] T024 [P] [US3] Specify offline reconciliation and private ZIP expiry/regeneration with mock storage in `server/queues/tasks/PolicyAcknowledgementExportTask.test.ts`, including mixed revisions, methods, Unicode, departed people and deleted chapters.
- [ ] T025 [US3] Implement paginated named report and workspace historical lookup in `server/routes/api/policyAcknowledgements/report.ts` with a dedicated `server/presenters/policyAcknowledgementReport.ts`. Include current-first rounds, frozen historical group membership, intersected status/group/method filters, removed and departed labels, pack status and restricted chapter/time/device attribution per contract.
- [ ] T026 [US3] Capture final reference snapshots before archive/deletion including `server/commands/documentPermanentDeleter.ts`; close affected root requests transactionally, retain inaccessible child obligations and private evidence. Register terminal-time retention cleanup in `server/queues/tasks/PolicyAcknowledgementRetentionTask.ts` for seven years and collect only unreferenced snapshots/assets.
- [ ] T027 [US3] Implement edition-independent structured-content PDF rendering in `server/utils/PolicyAcknowledgementPdf.ts` using embedded licensed Unicode fonts; declare any required PDFKit dependency in `package.json` and update `yarn.lock`. Preserve chapter order, tables, lists, text alternatives and deleted-text labels.
- [ ] T028 [US3] Implement queue/render/download authorization and private operation lifecycle in `server/routes/api/policyAcknowledgements/export.ts` and `server/queues/tasks/PolicyAcknowledgementExportTask.ts`. Restrict generic file-operation list/info/redirect in `server/routes/api/fileOperations/fileOperations.ts`. Pin consistent export-time references and roster, stream contract ZIP entries including both escaped/formula-safe CSVs, manifest, reference PDF and safe offline HTML per attested snapshot. Email a protected app link, audit export once and expire generated files independently.
- [ ] T029 [US3] Mount Report beside History via `app/scenes/Document/index.tsx` and historical admin lookup in `app/routes/settings.tsx`. Implement expandable round, filtering, pagination, person/chapter detail and selected-round export in `app/scenes/Document/components/PolicyAcknowledgementReport.tsx`, retaining authorized historical access during disablement.

## Phase 6 — US4 Record a shift briefing (P2)

**Independent test.** Import an attendee, duplicate, unknown email and another shift’s member. Compare picker and CSV outcomes under selected-group and Everyone rules. Verify a retry preserves recorder, briefing date and recording device.

- [ ] T030 [P] [US4] Cover briefingCandidates/recordBriefing authorization, minimal picker fields and first-response races in `server/routes/api/policyAcknowledgements/briefing.test.ts`.
- [ ] T031 [P] [US4] Cover importBriefing row outcomes, invalid dates, duplicate and existing confirmations, retry and zero writes for 2,001 rows in `server/routes/api/policyAcknowledgements/importBriefing.test.ts`.
- [ ] T032 [US4] Implement minimal paginated candidate query and shared per-attendee/chapter write command in `server/commands/policyAcknowledgementBriefing.ts`. Intersect explicit GroupUser Admin, managed group membership, selected group or Everyone, active assignment and current access. Reject personal-name rounds. Preserve reviewed snapshots, recorder context and separate briefing date (today by default) through first-response insertion and audit.
- [ ] T033 [US4] Mount briefingCandidates, recordBriefing and importBriefing in `server/routes/api/policyAcknowledgements/briefing.ts`. Bound CSV parsing, validate email column, optional dates, format and total rows before writes; process eligible rows through T032 and return numbered per-chapter outcomes without unrelated account detail.
- [ ] T034 [US4] Expose manager picker and sheet upload from `app/scenes/Document/components/PolicyAcknowledgementBriefing.tsx` in the document scene. Include group selection, reviewed chapters, briefing date, accessible skip reasons and existing receipts.

## Phase 7 — US5 Manage changes and end a cycle (P2)

**Independent test.** Reissue a partially completed pack, try the old link, confirm once in the new round and withdraw. Verify all active surfaces and queued sends stop while authorized history retains both rounds.

- [ ] T035 [P] [US5] Specify update/nudge/reissue/close/withdraw contract and competing write cases in `server/routes/api/policyAcknowledgements/lifecycle.test.ts`, including stale versions, preview changes, frozen roster and prior-link isolation.
- [ ] T036 [P] [US5] Extend `server/queues/tasks/PolicyAcknowledgementDeliveryTask.test.ts` for due-date edits, timezone changes, auto-close, disable/resume and nudge/scheduler races using separate transactions and reloaded records.
- [ ] T037 [US5] Implement versioned update/reissue/close/withdraw commands in `server/commands/policyAcknowledgementLifecycle.ts` and mount lifecycle RPCs via `server/routes/api/policyAcknowledgements/policyAcknowledgements.ts`. Reuse launch checks and source reconciliation, freeze ended rounds, reset eligible obligations once, enqueue fresh invitations and audit transitions. Terminal actions invalidate active views/links and pending delivery immediately, retaining ordinary shares.
- [ ] T038 [US5] Register calendar sweep in `server/queues/tasks/PolicyAcknowledgementScheduleTask.ts`. Close at local due+30 before dispatch, enqueue due−3, due and weekly overdue reminders, and route nudge through the same request/person/local-day ledger and final send checks. Handle deadline changes and re-enable without catch-up sends.
- [ ] T039 [US5] Expose audience/message/deadline edits, nudge, Ask everyone again, close and withdraw in `app/scenes/Document/components/PolicyAcknowledgementManage.tsx` from the document scene. Handle expected-version conflicts and preview acceptance, refresh current round and preserve labeled terminal history.

## Phase 8 — Polish and cross-cutting verification

- [ ] T040 [P] Implement and verify the five FR-017 aggregate measures from durable counts in `server/queues/tasks/PolicyAcknowledgementMetricsTask.ts` using `server/logging/Metrics.ts`. Include zero-request active workspaces, first 90% time, method mix, delivered reminders and distinct export operations; define empty denominators and exclude identifying dimensions.
- [ ] T041 [P] Execute the load, concurrency, retention, privacy and community/cloud rollout matrix in `specs/001-policy-acknowledgements/quickstart.md`. Reconcile the 10,000-person roster and 2,000-row import, queue outage recovery, indexes, memory and contention. Verify disablement during each active path and historical regeneration before retention expiry.
- [ ] T042 Run focused Vitest suites, types, lint, formatting and desktop/phone walkthroughs per `specs/001-policy-acknowledgements/quickstart.md`. Record release evidence against SC-001–005, distinguishing fixture checks from beta observations (three of four partners, frontline email share and auditor acceptance). Track Feb 18 beta, Mar 12 freeze and Apr 6 2027 GA with zero open P1 defects.

## Dependencies and parallel execution

Setup → foundation → US1. After the US1 checkpoint, US2, US3, US4 and US5 can each be exercised against seeded rounds without requiring another story’s UI. Integrate the four submission methods for the final concurrency check. Serialize edits to shared router registration, email templates and document scene entry points when integrating branches. Finish all stories before the release checks.

| Phase | Parallel example |
| --- | --- |
| Foundation | T002 and T003 after setup; integrate both before T004. |
| US1 | Start T007 and T008 together. After T010, run T011 with T012. After T014, run T015 with T016. |
| US2 | Start T019 and T020 together before the email route and mobile UI. |
| US3 | Start T023 and T024 together using seeded historic rounds. |
| US4 | Start T030 and T031 together against the shared interface contract. |
| US5 | Start T035 and T036 together after US2’s delivery tests have merged, or serialize edits to that test file. |

## Implementation strategy

Deliver the foundation and US1 as the first demonstrable increment. Validate one full signed-in pack cycle before adding signed-out phone review and offline evidence, the remaining P1 stories. Then validate manager briefings and lifecycle controls at their independent checkpoints. Run each story’s contract tests before implementation to observe the missing behavior, and again at its checkpoint. Complete the integrated validation guide before evaluating the release gates.
