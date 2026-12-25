# Tasks: Booking Attachments

Use [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/attachments.md](contracts/attachments.md) and [quickstart.md](quickstart.md). Paths are repository-relative. New module names are proposed. [P] marks independent work within the waves below. Use the independent checks as acceptance gates.

## Phase 1: Setup

- [X] T001 Review packages/prisma/schema.prisma and packages/features/bookings/lib/handleNewBooking/createBooking.ts against research.md. Secure implementation approvals for schema, cross-package edits and S3 dependencies before affected work. Split reviews below 500 code lines and 10 code files.
- [X] T002 [P] Define server-only backend, endpoint, region, bucket, credentials and positive byte cap configuration in packages/features/bookings/attachments/config.ts with PostgreSQL and 25 MiB defaults. Document placeholders in .env.example.
- [X] T003 [P] Register booking-attachments in packages/features/flags/config.ts and expose in Admin Flags with explicit overrides, initially off, partner activation 2027-02-09 and default activation 2027-03-16.

## Phase 2: Foundational prerequisites

Complete before any story. Each data-model.md field group below refers to the corresponding record row, including descriptive field names.

- [X] T004 Define folder, submission and entry relations, database numbering and allowance indexes in packages/prisma/schema.prisma per data-model.md (AttachmentFolder.bookingId, AttachmentFolder.frozen question JSON, AttachmentFolder.revision, AttachmentFolder.decisionAt, AttachmentFolder.expiresAt, Submission.attempt, Submission.client operation ID, Submission.request digest, Submission.committed occurrence/seat mapping, BookingAttachment.UUID, BookingAttachment.sequence, BookingAttachment.folderId, BookingAttachment.questionId, BookingAttachment.allowanceKey, BookingAttachment.resource lineage, BookingAttachment.origin, BookingAttachment.contributor name, BookingAttachment.contributor email, BookingAttachment.normalized email, BookingAttachment.blob, BookingAttachment.name, BookingAttachment.MIME, BookingAttachment.size, BookingAttachment.state, BookingAttachment.generation, BookingAttachment.safe error, BookingAttachment.timestamps).
- [X] T005 Add storage, staging and original relations in packages/prisma/schema.prisma per data-model.md (AttachmentBlob.ID, AttachmentBlob.backend, AttachmentBlob.private object key, AttachmentBlob.chunks, AttachmentBlob.blobId, AttachmentBlob.ordinal, AttachmentBlob.byte length, AttachmentBlob.checksum, AttachmentBlob.lifecycle, AttachmentBlob.creation time, StagedUpload.ID, StagedUpload.hashed attempt secret, StagedUpload.event, StagedUpload.question, StagedUpload.blob, StagedUpload.sanitized basename, StagedUpload.reported MIME, StagedUpload.createdAt, StagedUpload.expiresAt, StagedUpload.claim batch, StagedUpload.state, EventResource.ID, EventResource.eventTypeId, EventResource.ownerId, EventResource.owner credit snapshot, EventResource.blob, EventResource.filename, EventResource.MIME, EventResource.size, EventResource.createdAt).
- [X] T006 Add durable work and indexes to packages/prisma/schema.prisma per data-model.md (AttachmentJob.ID, AttachmentJob.kind, AttachmentJob.folder, AttachmentJob.entry, AttachmentJob.generation, AttachmentJob.revision, AttachmentJob.encrypted temporary source, AttachmentJob.dueAt, AttachmentJob.leaseUntil, AttachmentJob.startedAt, AttachmentJob.status, AttachmentJob.delivery key, AttachmentJob.operation key). Generate additive packages/prisma/migrations/20261224000100_booking_attachments/migration.sql and Prisma client via tooling without historical backfill.
- [X] T007 [P] Implement bounded chunk streaming, checksum sealing and deletion in packages/features/bookings/attachments/PostgresStore.ts behind packages/features/bookings/attachments/BlobStore.ts with backend routing and immutable reference handling.
- [X] T008 [P] Centralize final suffix allowlist from plan.md, path/control rejection and inclusive streamed and copy size limits in packages/features/bookings/attachments/validation.ts.
- [X] T009 [P] Implement request-time expiry, active Booking.uid or BookingSeat.referenceUid scope, organizer and assigned Host checks in packages/features/bookings/attachments/access.ts. Separate session and participant authority. Gate configuration and intake on the flag, bypass disabled required fields and preserve reads, removal, committed jobs and cleanup.
- [X] T010 [P] Implement scoped Prisma select projections and stable folder/blob locks in packages/features/bookings/attachments/repository.ts. Queue orphan checks before cascades.
- [X] T011 Implement private multipart S3 streaming, abort and deletion in packages/features/bookings/attachments/S3Store.ts using T007 and persisted backend selection.
- [X] T012 Implement transactional revisions, deduplicated jobs, leases, immediate wakeup and bounded continuous polling in packages/features/bookings/attachments/jobs.ts and packages/features/tasker/tasks/attachmentRecovery.ts with tasker recovery and independent deadline processing.
- [X] T013 Add shared strict Zod, same-origin mutation, attempt/client rate limiting, private no-store and log redaction guards in packages/features/bookings/attachments/transport.ts. Map service ErrorWithCode to contract tRPC errors only at router boundaries.

## Phase 3: User Story 1 – Send documents with a booking (P1, MVP)

**Goal** A candidate submits local and linked files that a recruiter can retrieve.

**Independent check** Follow quickstart.md §1–2. Compare both downloads after remote removal, check count two and verify restricted-link failure and corrected retry without losing the booking.

- [X] T014 [P] [US1] Extend packages/features/form-builder/fieldTypes.ts and apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx for booking-only questions with server save validation per data-model.md EventType.bookingFields.
- [X] T015 [P] [US1] Implement attachments.begin in packages/trpc/server/routers/publicViewer/attachments.ts and packages/features/bookings/attachments/attempt.ts with cap, expiry, secure cookie and in-memory embedded header fallback per Intake.
- [X] T016 [P] [US1] Implement Drive, Dropbox, OneDrive short/full, Box and direct URL resolution in packages/features/bookings/attachments/fetch.ts using packages/lib/ssrfProtection.ts on each rewrite and up to five redirects, approved DNS pinning, permitted internal hosts, no credentials, interstitial rejection, response filename fallback and bounded decoded streaming.
- [X] T017 [US1] Stream raw scoped uploads in apps/web/app/api/attachments/upload/route.ts and packages/features/bookings/attachments/stage.ts. Validate purpose headers, bind attempt/question, seal before 201 and return contract 413/422 errors. Recheck scope on consumption.
- [X] T018 [US1] Add separate web submission input in packages/features/bookings/attachments/submission.ts and packages/features/bookings/lib/service/RegularBookingService.ts for attempt, operation and ordered exclusive upload or HTTP(S) link answers. Enforce current or frozen rules, localized field errors and handle uniqueness without propagating secrets to generic answers.
- [X] T019 [US1] Implement locked folder initialization even when empty, frozen fields, contributor credit, seat-aware slot accounting, single claims, link reservations and encrypted import jobs in packages/features/bookings/attachments/claim.ts. Persist digest-based replay results and reject changed operations.
- [X] T020 [US1] Call T019 inside packages/features/bookings/lib/handleNewBooking/createBooking.ts and packages/features/bookings/lib/handleSeats/create/createNewSeat.ts before payment or approval. Publish only on commit, suppress replay effects and compensate downstream rollback.
- [X] T021 [US1] Resolve series submissions once and map independent committed occurrence copies in packages/features/bookings/lib/service/RecurringBookingService.ts including partial failure and replay.
- [X] T022 [US1] Implement packages/features/tasker/tasks/attachmentImport.ts with a persisted 60-second deadline including DNS and worker loss, safe bounded status/message, terminal secret erasure and generation/lifetime checks. Allow valid pre-start work to finish after start.
- [X] T023 [US1] Implement Folder list and pre-start corrected retry in packages/trpc/server/routers/publicViewer/attachments.ts and host list in packages/trpc/server/routers/viewer/attachments.ts. Register procedures and project scoped paths, revision, remaining slots, editability and state-specific details.
- [X] T024 [P] [US1] Serve GET and HEAD in apps/web/app/api/attachments/[id]/open/route.ts and apps/web/app/api/attachments/[id]/download/route.ts via packages/features/bookings/attachments/stream.ts with uniform pre-header denial, exact sandbox and disposition headers from Folder, safe MIME and unchanged private bytes.
- [X] T025 [P] [US1] Add shared visibility, email, editing and integration notices before selection, immediate upload progress, retry, link entry and sealed-only confirmation in apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx. Submit handles once and localize US1 in packages/i18n/locales/en/common.json.
- [X] T026 [US1] Mount apps/web/modules/bookings/components/FilesCard.tsx on confirmation/manage and apps/web/modules/bookings/components/BookingDetailsSheet.tsx with all Folder fields, isolated new-tab Open, Download, corrected retry and pending/focus/revision refresh.
- [X] T027 [US1] Add authorized grouped ready counts and nonempty paperclip to apps/web/components/booking/BookingListItem.tsx backed by packages/features/bookings/attachments/repository.ts for personal, collective, round-robin and shared bookings.

## Phase 4: User Story 2 – Deliver pre-reads automatically (P1)

**Goal** Owners privately distribute originals at creation.

**Independent check** Use quickstart.md §3 with resource-only unpaid and approval bookings. Verify first mail and continued access after original deletion, then book again and confirm omission.

- [X] T028 [P] [US2] Implement explicit team-authorized single owner designation for ownerless events, owner-only upload scope and locked original management in packages/features/bookings/attachments/resources.ts and apps/web/app/api/attachments/upload/route.ts per data-model.md EventResource.ownerId and EventResource.eventTypeId.
- [X] T029 [P] [US2] Build recipient-specific escaped ready lists in packages/emails/components/BookingAttachments.tsx with number, filename, size and scoped Open links. Keep host links capability-free.
- [X] T030 [US2] Register owner-only resources.list/add/remove in packages/trpc/server/routers/viewer/resources.ts with sealed scope consumption. Add private Resources controls in apps/web/modules/event-types/components/tabs/advanced/Resources.tsx, mount in event setup and translate in packages/i18n/locales/en/common.json.
- [X] T031 [US2] Snapshot originals under event lock in packages/features/bookings/attachments/claim.ts once per new session including resource-only bookings and each occurrence. Preserve independent numbers, owner credit and zero allowance cost.
- [X] T032 [US2] Integrate first host and attendee mail in packages/features/bookings/lib/service/RegularBookingService.ts and packages/features/tasker/tasks/attachmentMail.ts across seat and recurring flows. Release once on initial settlement or creation + 90 seconds, including preparation mail for deferred payment/approval flows.

## Phase 5: User Story 3 – Manage a shared folder (P1)

**Goal** Share visibility while enforcing participant limits and host moderation.

**Independent check** Use quickstart.md §4. Start with two one-slot seats, check cross-seat replacement and start cutoff, host removal and unrelated denial, then find all 200 entries in the scale trial.

- [X] T033 [P] [US3] Implement locked idempotent additions, generation conflicts, cross-seat and resource copy replacement and removal in packages/features/bookings/attachments/mutations.ts. Count pending and failed slots, swap successful candidates only, update credit, preserve number and allowance and invalidate removed generations.
- [X] T034 [P] [US3] Implement cancellation/rejection decision clocks, outstanding write invalidation and departed seat revocation in packages/features/bookings/attachments/lifecycle.ts and wire booking decision and departure handlers under packages/features/bookings/lib/.
- [X] T035 [US3] Extend apps/web/app/api/attachments/upload/route.ts for folder and replacement scope. Register participant add/replace/remove and host ready removal in packages/trpc/server/routers/publicViewer/attachments.ts and packages/trpc/server/routers/viewer/attachments.ts with Folder response and conflict semantics.
- [X] T036 [US3] Add shared edit controls, remaining limits, stale refresh, host pagination and contributor filtering in apps/web/modules/bookings/components/FilesCard.tsx and packages/features/bookings/attachments/repository.ts. Translate in packages/i18n/locales/en/common.json.

## Phase 6: User Story 5 – Manage storage privately (P1)

**Goal** Administrators reclaim space without gaining read access.

**Independent check** Compare two organizers as an unrelated admin using quickstart.md §6. Delete one copy, verify immediate denial and totals, then advance clocks and repeat cleanup while preserving independent references.

- [X] T037 [P] [US5] Calculate live logical instance and organizer totals, separate physical capacity and paginated metadata-only rows in packages/features/bookings/attachments/usage.ts per data-model.md. Exclude participant paths and require independent host access for Open.
- [X] T038 [P] [US5] Schedule authenticated daily apps/web/app/api/cron/attachment-cleanup/route.ts and implement packages/features/bookings/attachments/cleanup.ts for abandoned writes, expired stages and folders per data-model.md StagedUpload.expiresAt and AttachmentFolder.expiresAt. Lock and mark unreferenced blobs deleting before I/O and retry safely.
- [X] T039 [US5] Register admin-only storage.summary/list/delete in packages/trpc/server/routers/viewer/storage.ts. Resolve opaque selected copy through T033 with admin actor, immediate revocation and revision work.
- [X] T040 [US5] Display instance bytes and organizer Storage tab with contract columns and Delete in apps/web/modules/users/components/UserTable/EditSheet/EditUserSheet.tsx. Refresh totals and translate in packages/i18n/locales/en/common.json.

## Phase 7: User Story 4 – Reuse documents and keep recipients informed (P2)

**Goal** Copy retained submissions across hosts and synchronize recipient views.

**Independent check** Follow quickstart.md §3 and §5. Compare mismatch and missing denials, remove the source, reschedule and compare surviving copy, mail, calendar and signed current lists including late successes and empty lists.

- [X] T041 [P] [US4] Implement stable dual locks, live non-resource ready lookup, trimmed case-insensitive destination contributor match and independent fresh numbered copies in packages/features/bookings/attachments/reuse.ts. Return identical unavailable errors without preview.
- [X] T042 [P] [US4] Integrate successor transfers in packages/features/bookings/attachments/lifecycle.ts and packages/features/bookings/lib/handleNewBooking/createBooking.ts plus seat rescheduling under packages/features/bookings/lib/handleSeats/reschedule/. Apply data-model.md move and merge rules, preserve numbers, remap allowances, revoke old links and recompute deadlines.
- [X] T043 [P] [US4] Register BOOKING_ATTACHMENTS_CHANGED in packages/prisma/schema.prisma with additive migration and regenerated client. Extend subscription validation and webhook UI with signing and transferable-access disclosure in packages/features/webhooks/components/AttachmentNotice.tsx.
- [X] T044 [US4] Wire exclusive reuseNumber input into packages/features/bookings/attachments/submission.ts, packages/features/bookings/attachments/claim.ts and packages/features/bookings/attachments/mutations.ts. Add number entry to apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx and apps/web/modules/bookings/components/FilesCard.tsx. Translate US4 in packages/i18n/locales/en/common.json.
- [X] T045 [US4] Enqueue revisioned calendar and notification work transactionally in packages/features/bookings/attachments/jobs.ts for creation, moves, additions, reuse, successful replacements, all removals and import success. Deduplicate by recipient or destination and read current ready rows at dispatch.
- [X] T046 [P] [US4] Extend packages/features/webhooks/lib/sendPayload.ts and booking dispatch for created, rescheduled and changed events per Deliveries. Sign final body with attachments including empty arrays and active participant/seat URLs. Omit privileged fields for unsigned legacy events.
- [X] T047 [P] [US4] Render escaped numbers and names only in packages/features/CalendarEventBuilder.ts and numbers only for Zoom/Meet. Serialize provider updates in packages/features/tasker/tasks/attachmentCalendar.ts and retry stale revisions without uploading bytes.
- [X] T048 [P] [US4] Wire T029 into reschedule notifications via packages/features/tasker/tasks/attachmentMail.ts for both audiences. Preserve sent snapshots and refresh open Files cards on revision changes in apps/web/modules/bookings/components/FilesCard.tsx.

## Phase 8: Polish and cross-cutting concerns

- [X] T049 [P] Integrate booking-audit actions in packages/features/bookings/attachments/audit.ts for added, replaced, removed and reused copies including admin changes. Record actor email and distinguish represented from authenticated identity.
- [X] T050 [P] Instrument packages/features/bookings/attachments/metrics.ts for question/resource adoption, bookings with files, resource downloads, median download duration, storage bytes and domain success. Record only scheme, hostname, outcome and duration per import. Exclude participant identifiers from aggregates.
- [X] T051 Review packages/i18n/locales/en/common.json and changed code for localization, explicit projections, direct typed imports and private response/log boundaries. Run scoped Biome and yarn type-check:ci --force.
- [X] T052 Execute specs/001-booking-attachments/quickstart.md §1–6 on PostgreSQL and private S3 with focused Vitest, integration and targeted Playwright coverage. Include flag rollback, replay, races and worker loss. Obtain approval before full suites. See the quickstart trial record for fixture coverage and outstanding live release checks.
- [X] T053 Record SC-04–06 trial evidence and SC-01–03 measurement owners, windows and aggregate formulas in specs/001-booking-attachments/quickstart.md §7. Schedule the post-GA review separately.

## Dependencies and execution order

Setup → foundation → US1 → {US2, US3} → US5 (requires US3) → US4 → polish. US5 can proceed while US2 finishes. US4 integrates first mail, shared mutations and admin deletion. Use fixtures for preceding story outputs at independent checkpoints. Follow task order outside the parallel waves and serialize shared-file edits.

## Parallel examples

- Setup and foundation — T002/T003 after T001, then T007–T010 after T006.
- US1 — T014–T016 after foundation and T024/T025 after T023.
- US2 — T028/T029 after US1.
- US3 — T033/T034 after US1.
- US5 — T037/T038 after US3.
- US4 — T041–T043 before integration and T046–T048 after T045.
- Polish — T049/T050 before final checks.

## Implementation strategy

Demonstrate US1 behind the disabled-by-default flag in a disposable environment. Add resource delivery and shared management, then storage controls, reuse and downstream updates. Validate each increment independently. Gate production rollout on cleanup, privacy, delivery and operational checks. Keep API v2, platform atoms, Routing Forms and historical bookings outside scope.
