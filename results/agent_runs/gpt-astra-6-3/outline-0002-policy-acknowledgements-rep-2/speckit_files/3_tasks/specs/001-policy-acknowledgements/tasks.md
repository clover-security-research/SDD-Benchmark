# Tasks: Policy Acknowledgements

Use [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [RPC and package contracts](contracts/acknowledgements.md) and [quickstart.md](quickstart.md).

## Format and path conventions

Paths start at repository root. [P] identifies independent work within the indicated batch. US labels follow the specification. Field references use the relation and field labels in data-model.md, including descriptive labels. Use the CLI-generated timestamp for the migration path below.

## Phase 1: Setup

- [ ] T001 Check Node and Yarn against specs/001-policy-acknowledgements/plan.md, install immutable dependencies and configure separate disposable databases, Redis, private storage and SMTP capture per specs/001-policy-acknowledgements/quickstart.md.
- [ ] T002 [P] Define shared RPC projections, method and lifecycle enums in shared/types/acknowledgements.ts following specs/001-policy-acknowledgements/contracts/acknowledgements.md.
- [ ] T003 [P] Generate server/migrations/<timestamp>-create-acknowledgements.js with yarn sequelize migration:create --name=create-acknowledgements and map existing model registration in server/models/index.ts.

## Phase 2: Foundational prerequisites

- [ ] T004 Implement the complete additive schema in server/migrations/<timestamp>-create-acknowledgements.js per data-model.md including data-model.md fields Request.createdAt, Chapter.team, Member and source links.status, Member and source links.source, Member and source links.member, Invitation and delivery.request, Invitation and delivery.user, Invitation and delivery.local day, plus UUIDs, team and round composite keys, partial uniqueness, lookup indexes, independent historical IDs, immutable snapshots and responses, sealed history and cleanup protections. Migrate development and test databases with yarn db:migrate.
- [ ] T005 [P] Define and register the following Sequelize models in server/models/index.ts and server/models/AcknowledgementRequest.ts with sibling Chapter and Round model files per data-model.md: `Request.teamId`, `Request.rootId`, `Request.creator snapshot`, `Request.currentRoundId`, `Request.configuration generation`, `Request.requireName`, `Request.state`, `Request.endedAt`, `Request.reason`, `Request.retainUntil`, `Chapter.requestId`, `Chapter.documentId`, `Chapter.ordinal`, `Chapter.initial and last snapshot IDs`, `Chapter.releasedAt`, `Round.requestId`, `Round.number`, `Round.start`, `Round.zone`, `Round.dueDate`, `Round.closeAt`, `Round.message`, `Round.end`, `Round.outcome`, `Round.frozen totals`, `Round.nextReminderAt`.
- [ ] T006 [P] Implement server/models/AcknowledgementAudienceSource.ts, server/models/AcknowledgementMember.ts, server/models/AcknowledgementMemberSource.ts and server/models/AcknowledgementGrant.ts with incident persistence per data-model.md: `Audience source.roundId`, `Audience source.kind`, `Audience source.target ID and label`, `Audience source.effective interval and actor`, `Member and source links.round`, `Member and source links.user`, `Member and source links.identity snapshot`, `Member and source links.assignedAt`, `Member and source links.inactive reason`, `Member and source links.completedAt`, `Member and source links.confirmed chapter count`, `Member and source links.member/source pairs`, `Member and source links.group membership snapshots`, `Grant.request`, `Grant.document`, `Grant.user`, `Grant.grantor`, `Grant.issuedAt`, `Grant.endedAt`, `Grant.reason`, `Grant.blocked user/chapter`, `Grant.resolution`.
- [ ] T007 [P] Implement server/models/AcknowledgementVersion.ts, server/models/AcknowledgementResponse.ts and server/models/AcknowledgementAudit.ts per data-model.md: `Version.team`, `Version.document UUID`, `Version.title`, `Version.revisionCount`, `Version.optional matching revision UUID`, `Version.updatedAt`, `Version.capture time`, `Version.canonical editor JSON`, `Version.resolved display text`, `Version.content digest`, `Response.round`, `Response.member`, `Response.chapter`, `Response.Version`, `Response.Respondent and actor identity copies`, `Response.server time`, `Response.method`, `Response.optional typed name`, `Response.IP`, `Response.user agent`, `Response.briefing date`, `Audit.team`, `Audit.request`, `Audit.round`, `Audit.actor`, `Audit.instant`, `Audit.action`, `Audit.method`, `Audit.minimal change data`.
- [ ] T008 [P] Implement server/models/AcknowledgementInvitation.ts, server/models/AcknowledgementDelivery.ts and server/models/AcknowledgementExport.ts per data-model.md: `Invitation and delivery.hashed opaque token`, `Invitation and delivery.address binding`, `Invitation and delivery.round`, `Invitation and delivery.member`, `Invitation and delivery.chapter`, `Invitation and delivery.invalidation time`, `Invitation and delivery.due instant`, `Invitation and delivery.kind`, `Invitation and delivery.state`, `Invitation and delivery.attempts`, `Invitation and delivery.provider key`, `Export.team`, `Export.request`, `Export.round`, `Export.requester`, `Export.cutoff`, `Export.snapshot manifest`, `Export.status`, `Export.private object key`, `Export.expiry`, `Export.safe error`.
- [ ] T009 [P] Add admin-controlled enablement and IANA zone preferences in shared/types/team.ts and server/routes/api/teams/teams.ts. Resolve effective plan, cloud cohort and self-hosted defaults in server/models/Team.ts per research.md.
- [ ] T010 [P] Implement local date, UTC fallback, DST-safe scheduling, status and retention arithmetic in shared/utils/acknowledgements.ts.
- [ ] T011 Register remaining models in server/models/index.ts and implement document-first locking, targeted NO_KEY_UPDATE, stable request/round/member ordering, deadlock retry, generation and cutoff guards, immutable version capture and audit append in server/commands/acknowledgementTransaction.ts.
- [ ] T012 Implement current editor/admin, recipient, reader and managed-group abilities with live team, role, access and availability checks including retained access exceptions in server/policies/acknowledgement.ts.
- [ ] T013 Mount authenticated RPC in server/routes/api/index.ts with shared validation in server/routes/api/acknowledgements/schema.ts and server/routes/api/acknowledgements/acknowledgements.ts. Normalize slugs, enforce CSRF and rate limits, and map conflicts, invalid input and concealed targets per contract.

**Checkpoint** — Migrated models, policies and transaction helpers are ready for story work.

## Phase 3: User Story 1 – Assign a policy (P1, MVP)

**Goal and independent test** — A non-admin editor sends a pack to overlapping groups and a guest. Verify one invitation each, atomic denial on restricted sharing and last-source removal.

### Tests
- [ ] T014 [P] [US1] Cover preview/create/update, canonical IDs, eligibility, stale previews, concurrent overlapping packs and rollback in server/routes/api/acknowledgements/acknowledgements.test.ts.
- [ ] T015 [P] [US1] Cover quickstart scenarios 1–2 including non-inheritance, independent rights, capacity and membership changes in server/commands/acknowledgementAssign.test.ts.
### Implementation
- [ ] T016 [P] [US1] Build ordered descendant traversal, distinct active audience expansion, grant checks and fingerprinted preview in server/commands/acknowledgementPreview.ts.
- [ ] T017 [P] [US1] Integrate exact read grants in server/policies/document.ts and server/models/Document.ts across list, search, attachment and collaboration paths. Display scope and grantor in app/components/AcknowledgementGrants.tsx wired into sharing.
- [ ] T018 [US1] Revalidate preview and bulk persist fixed coverage, snapshots, dated sources, members, grants, audit and invitation work atomically in server/commands/acknowledgementAssign.ts. Support generation-checked audience, message and deadline edits.
- [ ] T019 [US1] Reconcile membership, group deletion, roles and permission changes in server/queues/processors/AcknowledgementProcessor.ts with repair in server/services/cron.ts. Preserve partial rejoin evidence and completed leaver totals, handle departures, revoke only attributable rights, invalidate sockets/caches and alert owners privately for blocked additions or lost access. Require explicit resolution.
- [ ] T020 [US1] Implement bound chapter invitations and mandatory subject, original-language excerpt and both actions in server/emails/templates/AcknowledgementEmail.tsx. Separate preference-aware inbox/chat notifications.
- [ ] T021 [US1] Dispatch durable work via server/queues/tasks/AcknowledgementDeliveryTask.ts with nonfatal afterCommit scheduling and server/services/cron.ts recovery. Serialize final eligibility, address, feature, access and outstanding checks with mutations and suppress ambiguous retries.
- [ ] T022 [US1] Expose preview/create/update in server/routes/api/acknowledgements/acknowledgements.ts with safe blockers and owner incident resolution.
- [ ] T023 [US1] Connect app/menus/DocumentMenu.tsx to app/components/AcknowledgementRequestDialog.tsx and app/stores/AcknowledgementsStore.ts for accessible creation and editing, live count, pack and sharing preview, local 14-day default, message, name option, incident handling and stale preview refresh.

## Phase 4: User Story 2 – Confirm each document (P1)

**Goal and independent test** — Confirm one chapter on a signed-out phone and another in Outline. Verify receipt replay, name checks, live progress and removal from To confirm.

### Tests
- [ ] T024 [P] [US2] Exercise list/info/confirm and email exchange, forwarding, inert previews, invalidation and receipt privacy in server/routes/api/acknowledgements/reader.test.ts.
- [ ] T025 [P] [US2] Race channels and edits, reload immutable winners and verify counters and leaver rules in server/commands/acknowledgementConfirm.test.ts.
- [ ] T026 [P] [US2] Verify personal scopes, explicit intent and schema parity in server/mcp/tools/acknowledgements.test.ts.
### Implementation
- [ ] T027 [P] [US2] Build paginated personal and chapter projections with accessible next chapter, counts, own status and displayed version in server/presenters/acknowledgement.ts.
- [ ] T028 [P] [US2] Implement scoped fragment exchange, explicit trusted matching session or original-mailbox challenge, ephemeral Redis limits, atomic consumption and secure bound cookies in server/routes/api/acknowledgements/email.ts. Apply contract privacy headers, generic denial and log redaction.
- [ ] T029 [US2] Implement locked first-writer receipt insertion in server/commands/acknowledgementConfirm.ts with fresh eligibility, explicit intent, trimmed name, displayed content comparison, server identity/device attribution, completion counters, audit and pending work cancellation. Preserve prior responses across edits.
- [ ] T030 [US2] Wire list/info/confirm and proof-bound reads and submits in server/routes/api/acknowledgements/acknowledgements.ts and server/routes/api/acknowledgements/email.ts. Derive channel, recheck binding each time and restrict replay to original receipts.
- [ ] T031 [P] [US2] Register list_acknowledgements, get_acknowledgement and confirm_acknowledgement in server/mcp/tools/acknowledgements.ts using shared schemas and commands, read/write scopes and explicit user intent after version disclosure.
- [ ] T032 [P] [US2] Wire inert mobile landing, verification, deliberate confirmation, stale text redisplay and personalized read-only receipt in app/scenes/AcknowledgementEmail.tsx and app/routes/index.tsx.
- [ ] T033 [P] [US2] Publish authorized user-channel invalidations after commits in server/queues/processors/AcknowledgementSocketsProcessor.ts and register the processor.
- [ ] T034 [US2] Add keyed coalesced refresh and denial eviction to app/stores/AcknowledgementsStore.ts. Wire sockets, To confirm navigation and responsive chapter banners in app/scenes/ToConfirm.tsx and app/components/AcknowledgementBanner.tsx with requester, message, deadline, progress, next chapter, confirmation action, name and date.

## Phase 5: User Story 3 – Prove what people confirmed (P1)

**Goal and independent test** — Collect responses across an edit, restart and close. Compare frozen rounds and recover dated evidence offline as admin after deletion.

### Tests
- [ ] T035 [P] [US3] Verify restart/close/history/report, combined filters, live privacy, lost roots and frozen results in server/routes/api/acknowledgements/report.test.ts.
- [ ] T036 [P] [US3] Verify export/download authority, cutoff, upload retries, multilingual rendering, offline mappings and device exclusion in server/queues/tasks/AcknowledgementExportTask.test.ts.
### Implementation
- [ ] T037 [P] [US3] Add PDFKit and typings via Yarn in package.json and yarn.lock. Implement embedded licensed font rendering in server/utils/AcknowledgementPdf.ts.
- [ ] T038 [P] [US3] Implement restart and shared termination in server/commands/acknowledgementLifecycle.ts per data-model.md rule 4. Freeze snapshots and totals, invalidate old work, preserve reservations on restart, refresh eligible sources and invitations, release rights on termination and start retention.
- [ ] T039 [US3] Integrate synchronous final capture and closure before archive, unpublish or deletion including bulk paths in server/models/Document.ts and schedule disabled-safe automatic closure in server/services/cron.ts.
- [ ] T040 [US3] Expose restart/close/history/report in server/routes/api/acknowledgements/acknowledgements.ts with server/presenters/acknowledgementReport.ts for intersected filters before pagination, individual chapter details, departure labels, admin recovery and separate withdrawn history.
- [ ] T041 [US3] Freeze authorized cutoff manifest and stream contract CSVs, formula-safe fields, labeled PDFs, differing versions, canonical files and digest mappings in server/queues/tasks/AcknowledgementExportTask.ts. Finalize private upload before publication, retry safely, notify readiness/failure and expire only temporary objects.
- [ ] T042 [US3] Implement audited export and requester-only guarded download in server/routes/api/acknowledgements/acknowledgements.ts with current authority checks and no storage URLs.
- [ ] T043 [US3] Wire Report beside History in app/scenes/AcknowledgementReport.tsx with live filtered rows, chapter details, collapsed earlier rounds, restart, close and selected-round export. Add admin discovery and dated actor/action audit in app/scenes/Settings/Acknowledgements.tsx.

## Phase 6: User Story 4 – Record a briefing (P2)

**Goal and independent test** — Compare manual and mixed-sheet recording for an Everyone audience. Verify only managed attendees are selectable and recorded with correct attribution.

### Tests
- [ ] T044 [P] [US4] Cover picker/record disclosure, revoked scope, date and version bounds and cross-channel races in server/routes/api/acknowledgements/briefing.test.ts.
- [ ] T045 [P] [US4] Cover malformed, mixed, 2,000 and 2,001 row sheets and zero writes on overflow in server/commands/acknowledgementBriefing.test.ts.
### Implementation
- [ ] T046 [P] [US4] Parse bounded UTF-8 email/date input with @fast-csv/parse before writes in server/utils/AcknowledgementSheet.ts. Validate local dates and classify duplicates with safe row numbers.
- [ ] T047 [P] [US4] Implement paginated names, opaque IDs and permitted version choices for current GroupUser admins under selected-group and Everyone rules in server/presenters/acknowledgementPicker.ts.
- [ ] T048 [US4] Implement manual and sheet saves in server/commands/acknowledgementBriefing.ts using exact case-insensitive team email, transactional scope rechecks, briefing-time version, local today default and shared receipt insertion. Attribute recorder, device and actual time without a typed name. Merge unknown and unauthorized reasons.
- [ ] T049 [US4] Expose picker/record in server/routes/api/acknowledgements/acknowledgements.ts and connect app/components/RecordInPerson.tsx to chapter actions for group, version, date, selection, upload and safe results without granting report access.

## Phase 7: User Story 5 – Control follow-up (P2)

**Goal and independent test** — Race nudges with scheduled mail, disable and resume, then withdraw partial work. Verify daily cap, no backlog, invalid links and audit-only visibility.

### Tests
- [ ] T050 [P] [US5] Verify nudge/withdraw and admin toggle access, retained reads and terminal denials in server/routes/api/acknowledgements/followUp.test.ts.
- [ ] T051 [P] [US5] Exercise DST, deadline changes, retries, restart, completion races and disabled closure in server/queues/tasks/AcknowledgementReminderTask.test.ts.
### Implementation
- [ ] T052 [P] [US5] Implement local minus-three, due and weekly slots plus manual claims in server/queues/tasks/AcknowledgementReminderTask.ts and server/services/cron.ts. Share daily uniqueness across rounds, skip missed and pre-join slots and recompute future slots on edits using guarded dispatch.
- [ ] T053 [P] [US5] Extend server/commands/acknowledgementLifecycle.ts with irreversible audited withdrawal and suspension/resume reconciliation. Suppress stale delivery and active surfaces, retain automatic closure, history and prepared downloads, block new exports and invalidate clients.
- [ ] T054 [US5] Wire nudge and withdraw in server/routes/api/acknowledgements/acknowledgements.ts and admin preference changes in server/routes/api/teams/teams.ts to guarded transitions.
- [ ] T055 [US5] Add owner controls and withdrawn audit navigation in app/scenes/AcknowledgementReport.tsx and admin Features toggle in app/scenes/Settings/Acknowledgements.tsx. Refresh availability and clear hidden work in app/stores/AcknowledgementsStore.ts.

## Phase 8: Polish and cross-cutting concerns

- [ ] T056 [P] Compute the five FR-022 metrics and unreached rounds without personal details in server/queues/tasks/AcknowledgementMetricsTask.ts and register aggregation in server/services/cron.ts.
- [ ] T057 [P] Verify database mutation protections, cleanup and restored evidence through year seven per specs/001-policy-acknowledgements/quickstart.md scenario 7 in server/models/AcknowledgementRequest.test.ts.
- [ ] T058 Run focused Vitest files above, yarn tsc and yarn lint per specs/001-policy-acknowledgements/quickstart.md. Exercise scenarios 1–7 with mobile, keyboard, two live windows, independent transactions and reloaded records.
- [ ] T059 Record rollout criteria and trial outcomes when available in specs/001-policy-acknowledgements/quickstart.md against SC-001–005. Verify schema-first deployment, internal and dated cloud cohorts, self-hosted defaults and rollback preserving evidence and closure per specs/001-policy-acknowledgements/plan.md.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 → US5 → polish. US4 branches from US2 and must also finish before polish. Merge shared RPC registrations serially. US3 owns restart and closure because its evidence trial spans multiple rounds. US5 reuses those transitions. Until US5, exercise reminder suppression against pending delivery records.

Complete T001 before T002–T003, then T004 before T005–T010. Join at T011. In each story write the listed tests first, run them to establish the missing behavior, implement in order and rerun before advancing. Use real PostgreSQL races and isolated mail/storage. Run the independent scenario at each story boundary.

## Parallel examples

| Story | Independent batches in order |
|---|---|
| US1 | T014 + T015, then T016 + T017 |
| US2 | T024–T026, then T027 + T028, then T031–T033 after T030 |
| US3 | T035 + T036, then T037 + T038 |
| US4 | T044 + T045, then T046 + T047 |
| US5 | T050 + T051, then T052 + T053 |

## Implementation strategy

Demonstrate US1 as the assignment MVP with captured mail. Keep external delivery off during that demonstration until US2 provides recipient actions. Deliver the P1 cycle through US3, then integrate briefing and follow-up before rollout. Teams can develop US4 alongside US3 using seeded rounds. Finish T056 and T057 together before the acceptance and release checks.
