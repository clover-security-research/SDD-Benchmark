# Tasks: Booking Attachments

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/attachments.md) and [quickstart](quickstart.md).

## Format and path conventions

Paths start at repository root. [P] marks independent work within a ready group. Story IDs follow the specification. Field citations use the record names in data-model.md, splitting paired records and naming prose fields in camelCase. Apply the cited definitions including indexes, uniqueness and transitions.

## Phase 1: Setup (Shared Infrastructure)

- [X] T001 [P] Document private backend selection, optional capacity, decimal byte ceiling, proxy limits, encryption and worker settings in .env.example using research.md defaults without secrets or mandatory external setup.
- [X] T002 [P] Register booking-attachments initially off in packages/features/flags/config.ts and expose the administrator override through existing Flags controls.
- [ ] T003 [P] Prepare isolated PostgreSQL, clock, mail, provider, signed receiver and multi-role fixtures in packages/features/bookings/attachments/fixtures.ts following specs/001-booking-attachments/quickstart.md.

## Phase 2: Foundational (Blocking Prerequisites)

- [X] T004 Add additive persistence in packages/prisma/schema.prisma and packages/prisma/migrations/booking_attachments/migration.sql with no backfill per data-model.md Object.key, Object.backend, Object.byteCount, Object.originalFilename, Object.reportedType, Object.creationTime, Object.state, Object.ordinal, Attempt.digest, Attempt.event, Attempt.browserSecretDigest, Attempt.expiry, Attempt.claimedSubmissionId, Stage.attempt, Stage.question, Stage.object, Stage.completion, Stage.expiry, Submission.attempt, Submission.idempotencyKey, Submission.inputDigest, Submission.attendeeIdentity, Submission.protectedManifest, Submission.occurrenceDestinations, Submission.occurrence and Submission.item.
- [X] T005 Extend packages/prisma/schema.prisma and packages/prisma/migrations/booking_attachments/migration.sql with sequence, indexes and lifecycle relations per data-model.md Scope.bookingId, Scope.key, Scope.seatKey, Scope.bookingSeatId, Scope.attendeeIdentity, Scope.start, Scope.end, Scope.decisionTime, Scope.revision, Attachment.scope, Attachment.question, Attachment.origin, Attachment.contributorName, Attachment.contributorEmail, Attachment.status, Attachment.generation, Attachment.object, Attachment.number, Attachment.failureCode, Attachment.pendingUrl, Attachment.timestamps and Attachment.retentionDeadline.
- [X] T006 Add outbox and history tables to packages/prisma/schema.prisma and packages/prisma/migrations/booking_attachments/migration.sql per data-model.md Dispatch.scope, Dispatch.revision, Dispatch.effect, Dispatch.recipient, Dispatch.queuedTime, Dispatch.lease, Dispatch.completion, History.actorEmail, History.action, History.number, History.time, History.booking, ImportAttempt.generation, ImportAttempt.domain, ImportAttempt.status and ImportAttempt.elapsedMilliseconds. Generate Prisma types and deploy to the disposable database.
- [X] T007 [P] Implement bounded write, seal, read, independent copy and durable delete in packages/features/bookings/attachments/store.ts with private PostgreSQL chunks and optional S3-compatible adapter, routing old reads by stored backend. Enforce contracts/attachments.md filename, extension and declared/actual byte checks on every path.
- [X] T008 [P] Implement explicit metadata selects and ordered transaction locks in packages/features/bookings/attachments/repository.ts and current host, ordinary UID, matching seat, tombstone, expiry and uniform missing policies in packages/features/bookings/attachments/access.ts.
- [ ] T009 [P] Create Zod boundary helpers in packages/features/bookings/attachments/boundary.ts for authorization before detailed errors, mutation origin/CSRF, throttling, idempotency, revision conflicts, localized codes, secret redaction and collection flag checks at admission and commit.
- [ ] T010 Register ID-only work in packages/features/tasker/tasker.ts and packages/features/tasker/tasks/index.ts with leased polling recovery, immediate post-commit wakeup, compensation fences and ordered deduplicated effects in packages/features/bookings/attachments/dispatch.ts.

**Checkpoint** Verify an empty migration on existing bookings and that unsealed objects and uncommitted effects remain inaccessible.

## Phase 3: User Story 1 - Send documents with a booking (P1) 🎯 MVP

**Goal** Collect device and remote files and deliver private originals across all booking paths.

**Independent test** Book with a signed PDF and compare the recruiter's download byte for byte. Confirm a failed link leaves the booking intact and a corrected retry succeeds. Verify host and seat visibility at 40 × 5.

### Tests

- [X] T011 [P] [US1] Cover begin, stage, confirmation, list, retry, removal and direct read contracts in packages/features/bookings/attachments/collection.test.ts including all extensions, exact cap and overflow, required and disabled answers, unsafe rendering and uniform unauthorized responses.
- [X] T012 [P] [US1] Exercise real PostgreSQL races, replay, changed inputs, expired or foreign claims, rollback, recurring isolation, seat moves, cancellation and repeated sweeps in packages/features/bookings/attachments/commit.integration.test.ts.
- [ ] T013 [P] [US1] Test provider rewrites, redirects, destination policy, timeout through body completion, misleading content, redaction, source deletion and stale worker completion in packages/features/bookings/attachments/import.test.ts.
- [ ] T014 [P] [US1] Capture audience-specific first and reschedule mail, calendar, conferencing and signed create/reschedule/change contracts in packages/features/bookings/attachments/dispatch.test.ts including unsigned omission, retry ordering, revoked links and empty lists.

### Implementation

- [ ] T015 [US1] Extend packages/features/form-builder/schema.ts and packages/features/form-builder/fieldTypes.ts for web booking questions per data-model.md EventType.bookingFields, Question.key, Question.type, Question.label, Question.required, Question.maxFiles and Question.allowLinks. Reject impossible required seat configurations in packages/features/eventtypes/lib/bookingFieldsManager.ts and expose only enabled questions in packages/features/bookings/lib/getBookingFields.ts.
- [X] T016 [P] [US1] Wire flag-aware question controls into apps/web/modules/form-builder/components/FormBuilderField.tsx and apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx with English labels and intake errors in packages/i18n/locales/en/common.json.
- [X] T017 [P] [US1] Register attachments.begin in packages/trpc/server/routers/viewer/_router.tsx and implement browser-bound attempts and raw streaming in apps/web/app/api/booking-attachments/stage/route.ts with sealed metadata responses and overflow aborts.
- [X] T018 [US1] Send the optional private answers envelope from apps/web/modules/bookings/components/BookEventForm/BookEventForm.tsx and apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx with immediate upload, progress, rejection, removal and link validation. Exclude private values from generic responses and telemetry.
- [X] T019 [US1] Implement locked admission and replay in packages/features/bookings/attachments/commit.ts validating browser, event, stages, question snapshots, required answers, URLs and per-question and aggregate seat slots including outstanding rows. Publish claims, occurrence copies, first-ready F-numbers, protected pending work, history and effects atomically. Skip dry runs and purge spent manifests.
- [ ] T020 [US1] Move first-seat creation from packages/features/bookings/lib/service/RegularBookingService.ts into packages/features/bookings/lib/handleNewBooking/createBooking.ts and call T019 there and in packages/features/bookings/lib/handleSeats/create/createNewSeat.ts. Route instant, personal, collective, round-robin, paid and approval paths through commit before side effects and fan out independently in packages/features/bookings/lib/service/RecurringBookingService.ts.
- [X] T021 [P] [US1] Implement Drive, Dropbox, OneDrive short/full, Box and ordinary downloads in packages/features/bookings/attachments/import.ts using packages/lib/ssrfProtection.ts on every rewritten or redirected hop, pinned resolution, no credentials, ten redirects and one 60-second deadline. Validate decoded streams and signatures, reject login pages, derive names per contract, erase queued URLs and record only safe outcomes.
- [X] T022 [US1] Wire workers and list, corrected retry and remove procedures in packages/features/bookings/attachments/service.ts and packages/trpc/server/routers/viewer/attachments.ts. Fence publication by generation and live scope, allow initial late success, enforce current start for attendee edits and allow active host removal after start. Revoke immediately and queue deletion.
- [X] T023 [P] [US1] Serve authorized GETs in apps/web/app/api/booking-attachments/[number]/[action]/route.ts with scoped revocable grants, current subscription/assignment checks, contract security headers, safe dispositions, sandboxed SVG, inert fallback and original downloads.
- [X] T024 [P] [US1] Integrate ordinary moves in packages/features/bookings/lib/handleNewBooking/createBooking.ts and split/merge in packages/features/bookings/lib/handleSeats/reschedule/rescheduleSeatedBooking.ts. Preserve numbers, move deadlines and revoke obsolete mappings. Freeze affected scopes before packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts and on whole cancellation or rejection via packages/features/bookings/attachments/lifecycle.ts.
- [X] T025 [US1] Implement authenticated daily cleanup in apps/web/app/api/cron/booking-attachments/route.ts and schedule it via packages/features/tasker/tasker.ts for data-model.md deadlines, abandoned stages/manifests, orphan leases, deletion retries and attributed system history.
- [X] T026 [US1] Project authorized entries in packages/features/bookings/services/BookingDetailsService.ts and share apps/web/modules/bookings/components/Files.tsx between apps/web/modules/bookings/components/BookingSuccessCard.tsx and apps/web/modules/bookings/components/BookingDetailsSheet.tsx. Render contract metadata as text, pending and safe failure states, retry, remove, noopener Open and Download with packages/i18n/locales/en/common.json translations.
- [X] T027 [P] [US1] Batch authorized ready counts in packages/features/bookings/attachments/counts.ts through the host bookings query and show nonzero paperclips in apps/web/components/booking/BookingListItem.tsx.
- [ ] T028 [P] [US1] Build escaped ready projections in packages/features/bookings/attachments/audiences.ts and packages/emails/src/templates/BookingFiles.tsx. Wire first and reschedule templates without import wait, enforce host session and attendee scope, and feed common names/numbers to calendars and only common numbers to Zoom and Meet.
- [X] T029 [US1] Extend WebhookTriggerEvents in packages/prisma/schema.prisma with packages/prisma/migrations/attachment_event/migration.sql, regenerate types and wire subscription controls and schemas through packages/features/webhooks/lib/sendPayload.ts. Serialize and sign current organizer-authorized arrays per contract, including scoped URLs, late changes and final removal. Rebuild on retry and omit private data for unsigned or unauthorized deliveries.
- [ ] T030 [US1] Connect attributed history in packages/features/booking-audit/attachmentHistory.ts and run apps/web/playwright/booking-attachments.e2e.ts covering quickstart.md scenarios 1–2 and 4–5 with submissions only. Add missing browser cases before running.

**Checkpoint** Verify SC-004 and SC-006 with controlled sources and no owner templates.

## Phase 4: User Story 2 - Deliver private pre-reads (P1)

**Goal** Keep templates private and make independent copies available at booking creation.

**Independent test** Inspect public HTML and network data, then book a resource-only pending event. Open the first email link and remove the template. Only later bookings should omit it.

### Tests

- [X] T031 [P] [US2] Test owner list/add/remove contracts, team roles, concurrent limits, version conflicts and public omission in packages/features/bookings/attachments/resources.test.ts.
- [ ] T032 [P] [US2] Cover pending paid and approval delivery, recurring independence, seat joins, splits, merges and template removal across quickstart.md scenario 3 in apps/web/playwright/booking-resources.e2e.ts.

### Implementation

- [X] T033 [US2] Add template and snapshot relations in packages/prisma/schema.prisma and packages/prisma/migrations/booking_resources/migration.sql per data-model.md Resource.event, Resource.ownerUser, Resource.version, Resource.object, Resource.booking and Resource.sourceResourceId. Regenerate Prisma types.
- [X] T034 [US2] Implement event-locked owner management including team owner resolution in packages/features/bookings/attachments/resources.ts, packages/trpc/server/routers/viewer/resources.ts and apps/web/app/api/booking-attachments/resources/route.ts using private streaming, version checks and flag gates.
- [X] T035 [P] [US2] Add separate owner Resources controls to apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx and translations to packages/i18n/locales/en/common.json. Keep all template metadata off public pages.
- [X] T036 [P] [US2] Prepare owner-credited snapshots before locking, verify versions at commit even without answers in packages/features/bookings/attachments/commit.ts and reconcile destination resources in packages/features/bookings/attachments/lifecycle.ts. Exclude resources from submission slots and attendee edits, preserve templates on sweeps and include copies in first delivery and shared views.

**Checkpoint** Verify a full session has 200 private submissions and only five shared copies at maximum configuration.

## Phase 5: User Story 4 - Reclaim storage privately (P1)

**Goal** Allow storage management without granting content access.

**Independent test** As an unrelated administrator compare two organized bookings, delete one file and verify reduced totals, revoked links, intact sibling copies and no preview or download.

### Tests

- [ ] T037 [P] [US4] Test summary, cursor pagination and revision-checked delete contracts, unknown capacity, admin-only denial of content, signed updates and both backends in packages/features/bookings/attachments/storage.test.ts.

### Implementation

- [X] T038 [US4] Aggregate live sealed usage and organizer totals per data-model.md Booking.userId in packages/features/bookings/attachments/storage.ts. Separate physical cleanup accounting and expose metadata-only summary/files/delete in packages/trpc/server/routers/viewer/storage.ts using shared revocation, history and dispatch.
- [X] T039 [US4] Register storage in packages/trpc/server/routers/viewer/_router.tsx and enforce page permissions in apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/[id]/edit/page.tsx. Render totals, paged contract columns and Delete with refreshed totals and packages/i18n/locales/en/common.json labels.

**Checkpoint** Repeat quickstart.md scenario 7 with collection disabled.

## Phase 6: User Story 3 - Review, correct and reuse files (P2)

**Goal** Support safe edits and verified cross-host reuse before the current start.

**Independent test** Reuse across two hosts, replace the destination and compare both originals, numbers, history and notifications. Reschedule and check attendee cutoff and continued host removal.

### Tests

- [X] T040 [P] [US3] Test add/replace/remove/retry contracts, last-slot races, failed candidates, stable numbers and current-start enforcement in packages/features/bookings/attachments/edits.test.ts.
- [X] T041 [P] [US3] Test reuse request/redemption contracts for indistinguishable responses, wrong mailbox, stale proof, replay, resource exclusion, independent bytes and signed revisions in packages/features/bookings/attachments/reuse.test.ts.

### Implementation

- [X] T042 [US3] Add verification persistence in packages/prisma/schema.prisma and packages/prisma/migrations/attachment_challenge/migration.sql per data-model.md Challenge.mailbox, Challenge.destinationScope, Challenge.requesterDigest, Challenge.sourceNumber, Challenge.hashedCode, Challenge.attempts, Challenge.expiry and Challenge.consumedTime. Regenerate Prisma types.
- [X] T043 [P] [US3] Implement uniform request and atomic single-use proof in packages/features/bookings/attachments/reuse.ts using packages/emails/src/templates/VerifyEmailByCode.tsx and contract time/guess limits. Recheck instance, chronology, availability, origin and normalized contributor before independent admission with a fresh number.
- [X] T044 [P] [US3] Implement scoped streaming in apps/web/app/api/booking-attachments/edit/route.ts and locked upload/link additions and candidate swaps in packages/features/bookings/attachments/edits.ts. Recheck deadlines, generation, revision and limits at publication, preserving prior bytes and number on failure.
- [X] T045 [US3] Expose add, replace and reuse request/redemption in packages/trpc/server/routers/viewer/attachments.ts with attributed history and signed full-list changes. Add localized controls and mailbox verification to apps/web/modules/bookings/components/Files.tsx and packages/i18n/locales/en/common.json. Verify quickstart.md scenario 6.

**Checkpoint** Confirm old grants cannot expose deleted copies and replacement leaves the earlier booking untouched.

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T046 [P] Implement distinct active-event question, resource and union adoption, bookings with files, completed resource downloads, median duration and sanitized domain outcomes in packages/features/bookings/attachments/metrics.ts. Validate against fixtures and suppress private addresses and tokens.
- [X] T047 [P] Document partner enablement on 2027-02-09 and GA default on 2027-03-16 in specs/001-booking-attachments/quickstart.md and implement defaults preserving explicit overrides in packages/features/flags/config.ts. Verify rollback blocks new collection and retries while retaining committed work, reads, deletion and cleanup.
- [ ] T048 Run focused UTC Vitest, changed-file Biome, yarn type-check:ci --force and approved targeted browser checks per specs/001-booking-attachments/quickstart.md. Verify queue lag, orphan bytes, failure and mail timing on both stores and record results.
- [ ] T049 Record partner trial evidence for SC-004–006 including unaided first-email discovery and schedule GA +60 day aggregate adoption, Fernwood and support comparisons against specs/001-booking-attachments/spec.md in specs/001-booking-attachments/quickstart.md.

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → US4 → US3 → Polish is the recommended delivery order. US2, US4 and US3 each depend on US1's committed file service and can be exercised separately with fixtures. Complete resource integration before combined storage and reuse acceptance. Serialize shared schema, router and locale edits. Within each story start with its contract checks, then persistence, services, routes and UI. Run the independent test before advancing.

## Parallel examples by story

- US1 runs T011–T014 together, then T016 with T017 after T015.
- US2 runs T031 with T032 and T035 with T036 after T034.
- US4 runs T037 against the contract alongside US2's T031 once US1 lands. Finish T037 before T038.
- US3 runs T040 with T041 and T043 with T044 after T042.

## Implementation Strategy

Deliver phases 1–3 as the flag-gated MVP. Add pre-reads and storage controls before expanding to edits and reuse. Keep rollout gated on combined validation. Split each layer into reviewable changes under 500 code lines and ten code files, following plan.md approval boundaries. Keep historical bookings empty and exclude API v2, atoms and Routing Forms.
