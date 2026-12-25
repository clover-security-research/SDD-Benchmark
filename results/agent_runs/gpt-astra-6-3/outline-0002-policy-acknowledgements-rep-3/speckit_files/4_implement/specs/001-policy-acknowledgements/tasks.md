# Tasks: Policy Acknowledgements

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [persistence](data-model.md), [RPC contract](contracts/rpc.md) and [validation](quickstart.md).

## Format and path conventions

Paths start at the repository root. [P] identifies independent work within the batches below. Story numbers follow spec.md. For descriptive fields in data-model.md, camelCase names below identify the corresponding phrases, with paired records split into separate models. Use the generated timestamp in place of TIMESTAMP. Keep the feature internal until the release checks pass.

## Phase 1: Setup

Prepare the shared contract and local integration environment.

- [X] T001 [P] Prepare disposable development and test services, SMTP capture and private storage in .env.development and .env.test following specs/001-policy-acknowledgements/quickstart.md. Verify Node and Yarn versions and immutable install before dependency changes.
- [X] T002 [P] Define typed RPC inputs, paginated projections, statuses, methods and errors in shared/types/acknowledgements.ts per specs/001-policy-acknowledgements/contracts/rpc.md. Separate reader, recorder and evidence projections.

## Phase 2: Foundational prerequisites

Complete before any story. Protect persisted evidence and enforce lifecycle boundaries from the first send.

- [X] T003 Generate server/migrations/TIMESTAMP-create-acknowledgements.js with yarn sequelize migration:create --name=create-acknowledgements. Implement all data-model.md tables, UUIDs, team composite references, indexes, uniqueness, immutable evidence guards and cleanup isolation. Migrate fresh development and test databases.
- [X] T004 [P] Map ownership and disposition in server/models/AcknowledgementRequest.ts. Apply data-model.md definitions for `Request.id`, `Request.teamId`, `Request.rootId`, `Request.creatorId`, `Request.creatorIdentity`, `Request.message`, `Request.requireName`, `Request.zone`, `Request.currentRoundId`, `Request.state`, `Request.generation`, `Request.createdAt`, `Request.endedAt`, `Request.retainUntil`.
- [X] T005 [P] Map fixed coverage and reservation release in server/models/AcknowledgementChapter.ts. Apply data-model.md definitions for `Chapter.id`, `Chapter.teamId`, `Chapter.requestId`, `Chapter.documentId`, `Chapter.position`, `Chapter.lastVersionId`, `Chapter.releasedAt`.
- [X] T006 [P] Map round history and dated audience, message and deadline changes in server/models/AcknowledgementRound.ts. Apply data-model.md definitions for `Round.id`, `Round.teamId`, `Round.requestId`, `Round.number`, `Round.openedAt`, `Round.dueDate`, `Round.dueAt`, `Round.closeAt`, `Round.frozenAt`, `Round.first90At`, `Round.finalCounts`, `Round.configurationChanges`.
- [X] T007 [P] Map targeting intervals in server/models/AcknowledgementSelection.ts. Apply data-model.md definitions for `Selection.id`, `Selection.teamId`, `Selection.roundId`, `Selection.kind`, `Selection.sourceId`, `Selection.label`, `Selection.validFrom`, `Selection.validTo`.
- [X] T008 [P] Map inclusion history in server/models/AcknowledgementInclusion.ts. Apply data-model.md definitions for `Inclusion.id`, `Inclusion.teamId`, `Inclusion.selectionId`, `Inclusion.participantId`, `Inclusion.joinedAt`, `Inclusion.leftAt`.
- [X] T009 [P] Map historical identities, eligibility transitions and group snapshots in server/models/AcknowledgementParticipant.ts. Apply data-model.md definitions for `Participant.id`, `Participant.teamId`, `Participant.roundId`, `Participant.userId`, `Participant.name`, `Participant.email`, `Participant.state`, `Participant.reason`, `Participant.statusAtFreeze`, `Participant.completedChapterCount`, `Participant.transitions`, `Participant.groups`.
- [X] T010 [P] Map independent access records in server/models/AcknowledgementGrant.ts. Apply data-model.md definitions for `Grant.id`, `Grant.teamId`, `Grant.participantId`, `Grant.chapterId`, `Grant.userId`, `Grant.documentId`, `Grant.actorId`, `Grant.grantedAt`, `Grant.endedAt`.
- [X] T011 [P] Map preserved policy snapshots in server/models/AcknowledgementVersion.ts. Apply data-model.md definitions for `Version.id`, `Version.teamId`, `Version.documentId`, `Version.sourceRevisionId`, `Version.title`, `Version.body`, `Version.text`, `Version.updatedAt`, `Version.digest`, `Version.capturedAt`.
- [X] T012 [P] Map attestations and enforce association consistency in server/models/AcknowledgementResponse.ts. Apply data-model.md definitions for `Response.id`, `Response.teamId`, `Response.requestId`, `Response.roundId`, `Response.participantId`, `Response.chapterId`, `Response.versionId`, `Response.signerIdentity`, `Response.recordedAt`, `Response.method`, `Response.typedName`, `Response.actorId`, `Response.actorIdentity`, `Response.ip`, `Response.userAgent`, `Response.briefingDate`.
- [X] T013 [P] Map scoped invitations in server/models/AcknowledgementInvitation.ts. Apply data-model.md definitions for `Invitation.id`, `Invitation.teamId`, `Invitation.tokenDigest`, `Invitation.participantId`, `Invitation.roundId`, `Invitation.chapterId`, `Invitation.issuedAt`, `Invitation.revokedAt`.
- [X] T014 [P] Map mailbox verification in server/models/AcknowledgementProof.ts. Apply data-model.md definitions for `Proof.id`, `Proof.teamId`, `Proof.invitationId`, `Proof.challengeDigest`, `Proof.browserBinding`, `Proof.attemptCount`, `Proof.expiresAt`, `Proof.consumedAt`.
- [X] T015 [P] Map delivery claims and deduplication in server/models/AcknowledgementDelivery.ts. Apply data-model.md definitions for `Delivery.id`, `Delivery.teamId`, `Delivery.requestId`, `Delivery.roundId`, `Delivery.userId`, `Delivery.chapterId`, `Delivery.kind`, `Delivery.localDay`, `Delivery.generation`, `Delivery.state`, `Delivery.claimedAt`, `Delivery.sentAt`.
- [X] T016 [P] Map export jobs and immutable result and version manifests in server/models/AcknowledgementExport.ts. Apply data-model.md definitions for `Export.id`, `Export.teamId`, `Export.requesterId`, `Export.roundId`, `Export.cutoff`, `Export.manifest`, `Export.status`, `Export.objectKey`, `Export.expiresAt`, `Export.errorCategory`.
- [X] T017 [P] Map append-only audit history in server/models/AcknowledgementAudit.ts. Apply data-model.md definitions for `Audit.id`, `Audit.teamId`, `Audit.requestId`, `Audit.time`, `Audit.actor`, `Audit.action`, `Audit.roundId`, `Audit.method`, `Audit.changeSummary`.
- [X] T018 Register associations in server/models/index.ts and apply versioned server-key encryption to identity and device attributes via server/models/AcknowledgementResponse.ts and related models. Verify retained key lookup across rotation.
- [X] T019 [P] Implement default-on TeamPreference in shared/types/index.ts and server/models/Team.ts and fail-closed cloud plan/cohort adapter in server/policies/acknowledgement.ts. Bypass cloud checks on self-hosting. Separate activity, cleanup, restricted history, admin and all-chapter editor abilities. Exclude public shares and viewer/guest initiation.
- [X] T020 [P] Implement canonical saved-body text conversion in shared/editor/acknowledgementText.ts and locked snapshot capture and reuse in server/commands/acknowledgementVersion.ts independently of revision cleanup.
- [X] T021 [P] Implement workspace calendar arithmetic, UTC fallback, deadline enforcement, overdue status, eligible totals, empty state and first 90% crossing on membership or response changes in server/commands/acknowledgementProgress.ts.
- [X] T022 Implement ordered document then request locks, scoped NO_KEY_UPDATE, conflict retries, generation checks, transactional audit append and nonfatal afterCommit dispatch in server/commands/acknowledgementTransaction.ts.
- [X] T023 Implement idempotent freeze and disposition in server/commands/acknowledgementClose.ts including final snapshots, retention start, reservation release, grant and token revocation, pending work cancellation and invalidation. Enforce expiry on access even with workers stopped.
- [X] T024 Hook single and bulk archive, deletion and purge before content loss in server/models/Document.ts and schedule overdue closure repair in server/services/cron.ts even while disabled. Preserve evidence through user, revision and file cleanup.
- [X] T025 Register Koa routes in server/routes/api/index.ts and shared Zod envelopes in server/routes/api/acknowledgements/schema.ts with authenticated defaults, CSRF, canonical slug resolution, uniform denials, context-derived metadata and stale-generation conflicts.
- [X] T026 Verify cross-team constraints, immutable rows, lock behavior across transactions, expiry and bulk deletion snapshots in server/models/AcknowledgementRequest.test.ts using reloaded rows.

## Phase 3: User Story 1 — Run a policy campaign (P1) 🎯 MVP

**Goal** Let editors send and maintain a fixed pack with least-privilege access.

**Independent test** Send to a group plus its guest. Compare grants and one invitation each against preview. Change membership and verify restricted sends leave no writes.

### Acceptance tests

- [X] T027 [P] [US1] Cover preview/create/update contracts, slug IDs, role gates, stale previews, overlapping send races and 10,000 versus 10,001 people in server/routes/api/acknowledgements/acknowledgements.test.ts.
- [ ] T028 [P] [US1] Cover restricted children, overlapping reasons, suspension, rejoin, blocked additions, independent permissions and socket revocation in server/commands/acknowledgementAudience.test.ts.
- [X] T029 [P] [US1] Exercise invitation deduplication, access before mail, preferences and worker retries in server/queues/tasks/AcknowledgementDeliveryTask.test.ts.

### Implementation

- [X] T030 [US1] Resolve ordered active published non-template subtree and set-based active audience in server/commands/acknowledgementPreview.ts. Return unique count, authorized titles, paged missing grants, safe restriction guidance and fingerprint after manageUsers and recipient checks.
- [X] T031 [US1] Implement exact current eligible grant reads in server/policies/document.ts and server/models/Document.ts for lookup and listing, with sharing history, cache eviction and revoked socket disconnects in server/queues/processors/AcknowledgementProcessor.ts. Prevent descendant inheritance and ordinary sharing mail.
- [X] T032 [US1] Implement bulk audience reconciliation in server/commands/acknowledgementAudience.ts. Serialize live source checks, preserve overlapping intervals and rejoin credit, end only obsolete grants, retry blocked automatic additions and expose reasons only to owners.
- [X] T033 [US1] Implement atomic create and update in server/commands/acknowledgementSend.ts. Recompute preview under ordered locks, require renewed approval on drift, validate all additions and future dates, reserve chapters, snapshot round one, persist grants and invitation intents together. Restrict edits per contract and invalidate obsolete schedules.
- [X] T034 [US1] Observe GroupUser, User, permission and team changes in server/queues/processors/AcknowledgementProcessor.ts and add bounded drift repair in server/services/cron.ts. Recheck sources synchronously on reads, mutations and delivery.
- [ ] T035 [US1] Implement mandatory invitation content and final eligibility check in server/emails/AcknowledgementEmail.tsx per contracts/rpc.md including source excerpt and both actions. Route inbox and chat through existing preference-aware notifications.
- [X] T036 [US1] Implement bounded claim, scoped random invitation issuance for next unfinished chapter, retry repair and ambiguous handoff quarantine in server/queues/tasks/AcknowledgementDeliveryTask.ts. Keep original invitations valid within scope and secrets out of logs.
- [X] T037 [US1] Expose preview, create and update with owner projections in server/routes/api/acknowledgements/acknowledgements.ts and server/presenters/acknowledgement.ts.
- [X] T038 [US1] Register keyed observable campaign state in app/stores/RootStore.ts and app/stores/AcknowledgementsStore.ts with KeyedCoalescedFetch, paged grants, preview refresh and mutation conflicts.
- [X] T039 [US1] Wire Request acknowledgement into app/menus/DocumentMenu.tsx and build accessible send/edit dialog in app/components/AcknowledgementRequest.tsx with nested option, people/groups/Everyone, live count, local +14 default, message, name option, grant review and blocked resolution.

## Phase 4: User Story 2 — Confirm on a phone or in Outline (P1)

**Goal** Collect deliberate, version-bound responses across channels.

**Independent test** Finish separate chapters on a signed-out phone and tablet. Verify named receipt, live totals, sidebar removal and no further reminders.

### Acceptance tests

- [X] T040 [P] [US2] Cover list/info/confirm, blank names, stale text, concurrent channel submissions and projection privacy in server/routes/api/acknowledgements/reader.test.ts.
- [X] T041 [P] [US2] Cover passive previews, forwarded links, challenge expiry, browser binding, revoked scope and authorized repeats in server/routes/api/acknowledgements/email.test.ts.
- [X] T042 [P] [US2] Cover all three tool schemas, scopes, explicit intent and privacy in server/mcp/tools/acknowledgements.test.ts.
- [X] T043 [P] [US2] Race nudge with scheduled slots across DST, edits, completion and disablement in server/queues/tasks/AcknowledgementReminderTask.test.ts.

### Implementation

- [X] T044 [US2] Implement authorized first-write command in server/commands/acknowledgementConfirm.ts. Require affirmative action and configured trimmed name, compare locked saved version, refresh stale reviews, return original on repeats and update progress, audit and scoped invalidations only on insert.
- [X] T045 [US2] Implement paginated list, info and confirm in server/routes/api/acknowledgements/reader.ts with reader-only summaries, personal progress, readable next chapter and named immutable receipt in server/presenters/acknowledgementReader.ts.
- [X] T046 [P] [US2] Implement generic no-store no-referrer GET/HEAD, token-redacted POST exchange, challenge, verify, review, confirm and receipt in server/routes/api/acknowledgements/email.ts. Rate limit by invitation/IP, use verified matching session or ten-minute single-use mailbox code and secure HttpOnly browser proof, nonce and fresh next-chapter scope. Reauthorize each step without workspace login.
- [X] T047 [P] [US2] Register list_acknowledgements, get_acknowledgement and confirm_acknowledgement in server/mcp/tools/acknowledgements.ts and server/mcp/index.ts using reader schemas and policies. Bind explicit user consent to inspected version and record as app.
- [X] T048 [P] [US2] Implement owner nudge RPC in server/routes/api/acknowledgements/nudge.ts and local 09:00 due −3, due and weekly slots in server/queues/tasks/AcknowledgementReminderTask.ts and server/services/cron.ts. Share daily claims, skip missed or stale slots and recheck unfinished eligibility at mail handoff.
- [X] T049 [US2] Publish only scoped invalidations in server/queues/processors/AcknowledgementProcessor.ts and force authorized keyed refetches in app/stores/AcknowledgementsStore.ts. Remove ended prompts and stale private data.
- [X] T050 [US2] Build responsive read-only review, explicit confirmation, required name, focused errors, stale review and receipt with next link in app/components/AcknowledgementReview.tsx.
- [X] T051 [P] [US2] Mount requester, message, deadline and accessible live personal and aggregate progress banner in app/scenes/Document/index.tsx and paginated To confirm in app/components/Sidebar/App.tsx. Expose owner Nudge.
- [X] T052 [P] [US2] Register standalone phone flow in app/routes/index.tsx and app/scenes/AcknowledgementEmail.tsx with mailbox proof, verified one-tap control and generic unavailable state. Never submit on navigation or verification.

## Phase 5: User Story 3 — Prove what people confirmed (P1)

**Goal** Preserve round-specific results and produce auditable evidence.

**Independent test** Confirm around an edit, reopen and close via the disposition command. Compare both ZIPs after document and signer deletion.

### Acceptance tests

- [X] T053 [P] [US3] Test reopenRound and report contracts, expired deadlines, combined filters, frozen counts, old links and role changes in server/routes/api/acknowledgements/report.test.ts.
- [X] T054 [P] [US3] Test export, exportInfo, retry, notification and download contracts including revocation, expiry, failed storage and CSV-to-PDF integrity in server/routes/api/acknowledgements/export.test.ts.

### Implementation

- [X] T055 [P] [US3] Implement transactional rollover in server/commands/acknowledgementReopen.ts. Freeze prior results, expire links and deliveries, keep coverage, validate deadline and selections again, reset obligations and invite anew.
- [X] T056 [P] [US3] Implement paginated owner/admin report in server/presenters/acknowledgementReport.ts with intersected status/group/method filters, current and frozen totals, all response and device details by chapter, departed and removed markers.
- [X] T057 [P] [US3] Add PDFKit and types using Yarn in package.json and yarn.lock and bundle licensed fonts and license in server/storage/fonts/LICENSE.txt. Verify shaping and glyph coverage.
- [X] T058 [US3] Expose report and reopenRound in server/routes/api/acknowledgements/report.ts and add Report beside History in app/scenes/Document/index.tsx and app/components/AcknowledgementReport.tsx with open/closed history, collapsed earlier rounds, filters, live refresh and Ask everyone again.
- [X] T059 [US3] Capture a consistent current or selected round cutoff, results and current or last preserved policy in server/commands/acknowledgementExport.ts. Audit export and authorize status and retry against the original manifest.
- [X] T060 [US3] Stream formula-safe acknowledgements.csv and labeled policy.pdf and versions/<versionId>.pdf per contracts/rpc.md in server/storage/AcknowledgementArchive.ts. Page rows, omit devices and fail on unsupported text or unresolved references.
- [X] T061 [US3] Build private ZIPs in server/queues/tasks/AcknowledgementExportTask.ts, clean partial failures, reauthorize requester at execution and ready email, and schedule 24-hour object expiry in server/services/cron.ts.
- [X] T062 [US3] Expose export, exportInfo, retry and authenticated expiring streamed download in server/routes/api/acknowledgements/export.ts. Recheck original requester rights and add progress and retry to app/components/AcknowledgementReport.tsx.

## Phase 6: User Story 4 — Record a staff briefing (P2)

**Goal** Let current group managers attest to selected versions for eligible attendees.

**Independent test** Submit mixed valid, duplicate, unknown and out-of-group rows and repeat manual selection under Everyone. Check attribution and every outcome.

### Acceptance tests

- [X] T063 [P] [US4] Test attendee lookup and recordInPerson contracts, revoked authority, Everyone, privacy and competing self-confirmation in server/routes/api/acknowledgements/briefing.test.ts.
- [X] T064 [P] [US4] Test 2,000 versus 2,001 rows, case matching, invalid dates, duplicate chapters and retained version dates in server/commands/acknowledgementBriefing.test.ts.

### Implementation

- [X] T065 [P] [US4] Implement current targeted GroupUser admin intersection and paginated names/IDs only in server/policies/acknowledgementBriefing.ts including Everyone and no implicit workspace admin override.
- [X] T066 [P] [US4] Stream @fast-csv/parse into bounded staging in server/commands/acknowledgementAttendance.ts. Reject oversize before writes, match exact team emails case-insensitively and validate optional local ISO dates from round start through today.
- [X] T067 [US4] Implement manual and CSV submissions in server/commands/acknowledgementBriefing.ts. Recheck each attendee, manager, chapter and round-relevant version available by briefing date. Reuse first-write logic with recorder identity replacing typed name and recorder device metadata.
- [X] T068 [US4] Expose attendee search, authorized version choices and recordInPerson in server/routes/api/acknowledgements/briefing.ts with safe numbered per-chapter outcomes and totals.
- [X] T069 [US4] Launch app/components/AcknowledgementBriefing.tsx from app/scenes/Document/index.tsx with manager-only picker, CSV, date, explicit chapter/version review and accessible recorded, duplicate, invalid and unmatched/ineligible results.

## Phase 7: User Story 5 — Stop outreach and retain history (P2)

**Goal** Give owners disposition controls and admins independent oversight.

**Independent test** Withdraw a partial pack, close another and disable a third across a reminder and expiry. Verify blocked activity, preserved exports and restricted audit history.

### Acceptance tests

- [X] T070 [P] [US5] Test close, withdraw and admin history contracts, races, withdrawn visibility, audit completeness and deleted roots in server/routes/api/acknowledgements/history.test.ts.
- [X] T071 [P] [US5] Test preference authorization, hosting, tiers, missing cohort, paused outreach and future-only resumption in server/policies/acknowledgement.test.ts.

### Implementation

- [X] T072 [US5] Expose generation-checked close and withdraw in server/routes/api/acknowledgements/history.ts using shared disposition. Hide withdrawn requests from ordinary lists and add owner controls in app/components/AcknowledgementReport.tsx.
- [X] T073 [US5] Implement admin-only preference mutation in server/routes/api/teams/teams.ts and server/routes/api/teams/schema.ts and Settings → Features in app/scenes/Settings/Features.tsx and app/routes/settings.tsx. Replace the legacy Features redirect while preserving AI access. Invalidate prompts and schedules immediately, reconcile before resuming and preserve expiry and restricted evidence access.
- [X] T074 [US5] Provide paginated team history without a document and restricted owner history in server/routes/api/acknowledgements/history.ts. Present admin-only actor, action, method, time, request and round for every FR-20 event in server/presenters/acknowledgementAudit.ts outside ordinary feeds.
- [X] T075 [US5] Register app/scenes/Settings/Acknowledgements.tsx in app/routes/settings.tsx with admin audit, withdrawn markers and historical report and export access after deletion or disablement.

## Phase 8: Polish and cross-cutting concerns

- [X] T076 [P] Compute all five FR-21 measures per plan.md in server/queues/tasks/AcknowledgementMetricsTask.ts and verify fixture ratios in server/queues/tasks/AcknowledgementMetricsTask.test.ts. Use opaque team keys, suppress undefined ratios and separate unreached rounds.
- [ ] T077 [P] Run mobile, keyboard, screen reader, privacy and 10,000-person exercises from specs/001-policy-acknowledgements/quickstart.md. Check bounded queries, memory, worker repair and no duplicate or post-completion mail.
- [ ] T078 [P] Restore seven-year backups with retained keys and validate every sampled CSV reference, signer, time, method and text against PDFs using specs/001-policy-acknowledgements/quickstart.md after deletion, departure and edits.
- [X] T079 Run all changed Vitest files individually plus yarn tsc, yarn lint and yarn format:check per specs/001-policy-acknowledgements/quickstart.md. Resolve failures and verify activity rollback preserves cleanup and reporting.
- [ ] T080 Gate rollout per specs/001-policy-acknowledgements/plan.md on trusted cloud inputs, internal checks and staged pilot evidence. Record SC-01–05 outcomes separately from automation, including partner cycles, Tallis acceptance, P1 count, phone timing and email share.

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → US3 → US5 → Polish. US2 → US4 → Polish is a second branch. US4 uses the shared confirmation command and can proceed alongside US3 once edits to app/scenes/Document/index.tsx are serialized. US5 reuses US3 reporting. Verify briefing audit coverage after both branches merge.

Run numbered tasks in order except for the parallel batches below. Write each story’s acceptance tests first, verify expected failures, then rerun after integration. Mount each new RPC module through server/routes/api/acknowledgements/acknowledgements.ts as part of its endpoint task, serializing registration edits. Validate each independent test before moving on.

### Parallel opportunities

Start T001 and T002 together. After T003 split T004–T017 by model, then join at T018. Run T019–T021 together. After all stories, run T076–T078 together using separate disposable environments.

## Parallel Example: User Story 1

Run T027–T029 together against the shared contracts before implementing preview.

## Parallel Example: User Story 2

Run T040–T043 together. After T045 split email, MCP and reminder work across T046–T048. After T050 split T051 and T052.

## Parallel Example: User Story 3

Start T053 and T054 together. Then run T055–T057 concurrently before integrating the report.

## Parallel Example: User Story 4

Run T063 and T064 together, then develop T065 and T066 independently before T067.

## Parallel Example: User Story 5

Run T070 and T071 together before wiring disposition and workspace settings.

## Implementation Strategy

Use phases 1–3 as the internal campaign MVP with captured mail. Keep external sends off until recipients can complete US2 and owners can recover evidence and stop outreach. Demonstrate the P1 workflow with US3, add briefings and administrative controls, then complete the validation and rollout gates. Use fixtures for earlier stories when testing a single increment.
