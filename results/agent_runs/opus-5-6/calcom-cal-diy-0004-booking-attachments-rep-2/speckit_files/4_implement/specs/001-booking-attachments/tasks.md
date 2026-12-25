---

description: "Task list for Booking Attachments"
---

# Tasks: Booking Attachments

**Input**: Design documents from `/specs/001-booking-attachments/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. SC-005 and SC-006 are defined as test results, and the plan requires 80% coverage of new code. Tasks that create a service, repository or library also include its colocated unit tests (`<file>.test.ts`), even where not repeated below. Separate test tasks cover behaviour that spans several files.

**Organization**: Tasks are grouped by user story. All paths are relative to the repository root.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring [P] tasks once the tasks it names are done (different files)
- **[Story]**: The user story the task serves (US1 to US8)

## Conventions for Every Task

- `SLICE` means `packages/features/booking-attachments`. `ROUTES` means `apps/web/app/api/booking-files`. `UI` means `apps/web/modules/booking-attachments`.
- Field rules live in `data-model.md`. A citation such as "`data-model.md` `BookingAttachment.name`" means: apply that field's rules exactly as written there. Every other `Entity.field` name in the same task also refers to `data-model.md`.
- Prisma is used only in `SLICE/repositories/`, with `select`. Repositories take a Prisma client in the constructor and accept a transaction client where a task says so.
- Services are registered in `SLICE/di/` using the module loader pattern in `agents/rules/patterns-dependency-injection.md`. Errors use `ErrorWithCode`.
- Never log file names, codes, tokens, booking or seat uids, or any part of a pasted link except its host.
- Every entry point checks the feature flag, except retention and administrator deletion.

## Gates

| Gate | Blocks |
|---|---|
| Maintainer approval of the Prisma schema changes | Merging T006 to T010 |
| Maintainer approval of `@aws-sdk/client-s3` | Starting T127 |
| Seat identifier fixes (T012 to T015) live in production | Enabling the flag for anyone |
| Retention, deletion and email tasks complete (T119 to T123, T060 to T062, T087) | Beta |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Slice skeleton, settings and pure helpers

- [X] T001 Create `SLICE/di/tokens.ts` with the feature's DI tokens and spread them into `packages/features/di/tokens.ts`
- [X] T002 [P] Implement `SLICE/lib/settings.ts`, which parses the `BOOKING_FILES_*` variables per [operations.md](./contracts/operations.md#settings), and add each name to `.env.example` and `turbo.json`. Errors name the variable, never its value
- [X] T003 [P] Define shared types and string-literal unions in `SLICE/lib/types.ts`: origin, state, failure reason, audience (host, attendee, seat, shared calendar, webhook) and caller identity
- [X] T004 [P] Implement `SLICE/lib/acceptedTypes.ts` from the "Accepted types" table in `data-model.md`: extension check, canonical type, and whether a file opens in the browser
- [X] T005 [P] Implement `SLICE/lib/fileName.ts` (safe display name per `data-model.md` `BookingAttachment.name`, plus the `Content-Disposition` value) and `SLICE/lib/fileNumber.ts` (strict parsing and formatting of `F-<n>`). Test path separators, control characters, markup and non-Latin names

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, storage, access decisions, audit, and the seat identifier fixes that all file access relies on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema

All six tasks edit the schema or build on it, so they run in order.

- [X] T006 Add blob and upload models to `packages/prisma/schema.prisma`: `data-model.md` `BookingFileBlob.id`, `BookingFileBlob.storage`, `BookingFileBlob.storageKey`, `BookingFileBlob.size`, `BookingFileBlob.completedAt`, `BookingFileBlob.purgingAt`; `BookingFileChunk.blobId`, `BookingFileChunk.index`, `BookingFileChunk.data`; `StagedBookingFile.id`, `StagedBookingFile.tokenHash`, `StagedBookingFile.eventTypeId`, `StagedBookingFile.name`, `StagedBookingFile.contentType`, `StagedBookingFile.size`, `StagedBookingFile.blobId`, `StagedBookingFile.claimKey`, `StagedBookingFile.expiresAt`. Follow the cascade and restrict rules under "Relationships"
- [X] T007 Add the attachment model with its unique constraint and indexes to `packages/prisma/schema.prisma`: `data-model.md` `BookingAttachment.id`, `BookingAttachment.bookingId`, `BookingAttachment.isSeated`, `BookingAttachment.seatReferenceUid`, `BookingAttachment.origin`, `BookingAttachment.state`, `BookingAttachment.name`, `BookingAttachment.size`, `BookingAttachment.contentType`, `BookingAttachment.blobId`, `BookingAttachment.uploaderName`, `BookingAttachment.uploaderEmail`, `BookingAttachment.uploaderEmailNormalized`, `BookingAttachment.sourceResourceId`, `BookingAttachment.sourceUrlEncrypted`, `BookingAttachment.failureReason`, `BookingAttachment.failureStatusCode`, `BookingAttachment.importLeaseToken`, `BookingAttachment.importLeaseUntil`, `BookingAttachment.formerAccessUids`, `BookingAttachment.cancelledAt`
- [X] T008 Add resource models and the two seat fields to `packages/prisma/schema.prisma`: `data-model.md` `EventTypeResource.eventTypeId`, `EventTypeResource.name`, `EventTypeResource.contentType`, `EventTypeResource.size`, `EventTypeResource.blobId`, `EventTypeResource.uploadedByUserId`, `EventTypeResource.createdAt`; `BookingResourceDelivery.bookingId`, `BookingResourceDelivery.deliveredAt`, `BookingResourceDelivery.unlockedAt`; `BookingSeat.paymentId`, `BookingSeat.resourcesUnlockedAt`
- [X] T009 Add supporting models and enum values to `packages/prisma/schema.prisma`: `data-model.md` `BookingFileReuseVerification.id`, `BookingFileReuseVerification.bookingId`, `BookingFileReuseVerification.seatReferenceUid`, `BookingFileReuseVerification.emailNormalized`, `BookingFileReuseVerification.codeHash`, `BookingFileReuseVerification.attempts`, `BookingFileReuseVerification.codeExpiresAt`, `BookingFileReuseVerification.sessionTokenHash`, `BookingFileReuseVerification.sessionExpiresAt`; `BookingFileEmailHold.id`, `BookingFileEmailHold.bookingId`, `BookingFileEmailHold.seatReferenceUid`, `BookingFileEmailHold.kind`, `BookingFileEmailHold.dueAt`, `BookingFileEmailHold.releasedAt`; `BookingFileRateLimit.key`, `BookingFileRateLimit.hits`; `BookingFileMetric.type`, `BookingFileMetric.eventTypeId`, `BookingFileMetric.hostDomain`, `BookingFileMetric.succeeded`, `BookingFileMetric.durationMs`; and the `WebhookTriggerEvents` and `BookingAuditAction` values listed under "Changes to existing enums and schemas"
- [X] T010 Create the migration with `yarn prisma migrate dev --create-only --name add_booking_attachments` in `packages/prisma/migrations/`, then run `yarn prisma generate`. Add raw SQL for a partial unique index allowing one unreleased email hold per booking and seat; it must treat a null seat as a value, which a plain unique index does not
- [X] T011 Add a second migration `seed_booking_attachments_feature` in `packages/prisma/migrations/` following `agents/rules/data-prisma-feature-flags.md`, and add `booking-attachments` to `packages/features/flags/config.ts` and any exhaustive flag list in `packages/features/flags/hooks/`

### Seat identifiers stop reaching other people (research R4)

- [X] T012 [P] Return only the viewer's own seat reference to non-hosts from `packages/features/bookings/lib/getUserBooking.ts`, `apps/web/lib/booking.ts` and `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx`. Check `packages/features/bookings/lib/get-booking.ts`, whose attendee select includes `bookingSeat`, for the same leak. Test that another seat's uid is absent from the page props
- [X] T013 [P] In `packages/trpc/server/routers/viewer/bookings/get.handler.ts`, return `seatsReferences` in full to hosts and only the caller's own seat to everyone else. Extend `get.handler.test.ts`
- [X] T014 [P] In `apps/api/v2/src/platform/bookings/2024-08-13/services/output.service.ts`, omit `seatUid` for attendees the caller is not entitled to, in both seated and recurring seated output. The create responses keep returning the caller's own `seatUid`. Update the callers and the tests in `apps/api/v2/src/platform/bookings/2024-08-13/controllers/e2e/`
- [X] T015 [P] Remove `attendeeSeatId` from events used for shared calendar entries in `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`, `packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts` and `packages/features/bookings/lib/service/RegularBookingService.ts`, while keeping it on the attendee's own email event. Test the resulting description from `packages/lib/CalEventParser.ts`

### Storage

- [X] T016 Implement `SLICE/repositories/PrismaBookingFileBlobRepository.ts` (depends on T010): create incomplete, append chunk, read chunk by index, complete, lock, count references from all three owning tables, mark purging, delete, and list unreferenced or stale blobs in batches
- [X] T017 Define the streaming `SLICE/storage/BlobStore.ts` interface and implement `SLICE/storage/DatabaseBlobStore.ts` using `data-model.md` `BookingFileChunk.data` chunk sizes. Never hold a whole file in memory (depends on T016)
- [X] T018 Implement `SLICE/services/BookingFileStorageService.ts` (depends on T017, T002): write with byte counting and the size limit enforced while streaming; read using the blob's own `data-model.md` `BookingFileBlob.storage`; purge following research R2. Add `BookingFileStorageService.integration-test.ts` covering byte-identical round trips, size mismatch, an interrupted write, and a purge racing with a new reference

### Shared services

- [X] T019 [P] Implement `SLICE/services/BookingFileFeatureService.ts`, which resolves the flag for an event type's owner or team (parent team for managed children) through `packages/features/flags/repositories/`
- [X] T020 [P] Implement `SLICE/repositories/PrismaBookingFileRateLimitRepository.ts` and `SLICE/services/BookingFileRateLimitService.ts` with exact rolling windows under a row lock, per `data-model.md` `BookingFileRateLimit.key` and `BookingFileRateLimit.hits` and its limits table. Return the retry delay. Test concurrent hits at the limit in an integration test
- [X] T021 Implement `SLICE/repositories/PrismaBookingAttachmentRepository.ts` (depends on T010): find by number, list by booking or seat, count by booking ids in one query, create, update, delete, and lock the `Booking` row. Write methods accept a transaction client
- [X] T022 [P] Define `FileItem`, `HostFileItem`, resource and storage DTOs with zod schemas in `packages/lib/dto/BookingFileDto.ts`, per [http-booking-files.md](./contracts/http-booking-files.md#file-item) and [trpc.md](./contracts/trpc.md)
- [X] T023 [P] Write `SLICE/services/BookingFileAccessService.integration-test.ts` with one test for every cell of [access-matrix.md](./contracts/access-matrix.md), plus: administrator without assignment, teammate without assignment, round-robin co-host, deleted event type, seats switched off after booking, and impersonation combined with a valid link
- [X] T024 Implement `SLICE/services/BookingFileAccessService.ts` following the decision order in [access-matrix.md](./contracts/access-matrix.md#decision-order-for-contents) and host rules in research R3 until T023 passes. Honour `data-model.md` `BookingAttachment.isSeated` and `BookingAttachment.formerAccessUids`. Do not use `doesUserIdHaveAccessToBooking` (depends on T021, T019)
- [X] T025 [P] Implement `apps/web/lib/booking-files/http.ts`: the single "Not found" response, `{ code, message }` errors, `no-store`, accepted request content types, caller identity from session and link parameters, and streaming a request body to a service

### Audit and logs

- [X] T026 [P] Add `FileAddedAuditActionService.ts`, `FileReplacedAuditActionService.ts`, `FileRemovedAuditActionService.ts` and `FileReusedAuditActionService.ts` to `packages/features/booking-audit/lib/actions/` and register them in `packages/features/booking-audit/lib/service/BookingAuditActionServiceRegistry.ts`. Data holds number, origin and reason only (research R15)
- [X] T027 In `packages/features/booking-audit/lib/service/BookingAuditTaskConsumer.ts`, record these four actions even without an organization or the audit flag, leaving other actions unchanged. Add `SLICE/services/BookingFileAuditService.ts`, which resolves the actor (host, attendee, administrator, impersonator, system) through `packages/features/booking-audit/lib/makeActor.ts` (depends on T026)
- [X] T028 [P] Log only task id, type and attempt counts in `packages/features/tasker/task-processor.ts`, never payloads or settled results (research F6)

**Checkpoint**: Contents can be stored and purged, every access decision is tested, and seat uids are private

---

## Phase 3: User Story 1 - Attach files while booking (Priority: P1) 🎯 MVP

**Goal**: An attendee uploads files on the booking form, and the host opens them from the booking.

**Independent Test**: Add the question to an event type, book it with a PDF, and open that PDF as the host from the booking details.

**Scope note**: Covers non-seated and recurring bookings. Seated events are completed in US4.

### Tests for User Story 1

- [X] T029 [P] [US1] Write `apps/web/playwright/booking-attachments.e2e.ts` for US1 scenarios 1 to 4 and 7, including a refused file keeping the other answers and a taken slot keeping the uploads
- [X] T030 [P] [US1] Write `apps/web/playwright/booking-attachments-display.e2e.ts` with the script-bearing fixtures from [quickstart.md](./quickstart.md): nothing runs script, and a normal PDF opens, in Chrome, Firefox and WebKit. Enable those browsers for this file in `playwright.config.ts`

### Implementation for User Story 1

- [X] T031 [US1] Add the `attachments` field type with `data-model.md` "Booking field type" `maxFiles` and `allowLinks` to `packages/prisma/zod-utils.ts`, and its entries in `packages/features/form-builder/fieldTypes.ts`, `packages/features/form-builder/propsTypes.ts` and `packages/features/form-builder/schema.ts`. Because `FieldType` maps are exhaustive, add a minimal entry in `apps/web/modules/form-builder/components/Components.tsx` too, so types pass
- [X] T032 [US1] Refuse a second Attachments question on save in `packages/trpc/server/routers/viewer/eventTypes/heavy/update.handler.ts`, and test it in `update.handler.test.ts`
- [X] T033 [US1] Validate the answer in `packages/features/bookings/lib/getBookingResponsesSchema.ts` per [booking-form.md](./contracts/booking-form.md): required, maximum, link format, links off. Ignore prefill from the page address, and ignore the question when the feature is off. Until US5, refuse links. Extend `getBookingResponsesSchema.test.ts`
- [X] T034 [US1] In `packages/features/bookings/lib/handleNewBooking/getBookingData.ts`, separate the answer from the responses before anything is saved or sent, and return it as a typed value. Test that no identifier reaches `responses`, `customInputs` or `CalendarEvent` (depends on T033)
- [X] T035 [P] [US1] Implement `SLICE/repositories/PrismaStagedBookingFileRepository.ts` with find by `data-model.md` `StagedBookingFile.tokenHash`, claim, set `StagedBookingFile.claimKey`, delete, and list by `StagedBookingFile.expiresAt`
- [X] T036 [US1] Implement `SLICE/services/StagedBookingFileService.ts`: check flag, Attachments question and extension, apply the upload limit, store, and return the identifier described by `data-model.md` `StagedBookingFile.tokenHash` (depends on T035, T018, T020, T031)
- [X] T037 [US1] Implement `POST` in `ROUTES/staged/route.ts` per [http-booking-files.md](./contracts/http-booking-files.md#post-staged), taking the client address from `packages/lib/getIP.ts`. Confirm `apps/web/proxy.ts` does not match the route (research R17). Test every listed status (depends on T036, T025)
- [X] T038 [US1] Implement `SLICE/services/BookingFileClaimService.ts` (depends on T035, T021): within a supplied transaction, lock the booking, check the question's limits, apply the claim rules under `StagedBookingFile` in `data-model.md`, and create `READY` rows with `BookingAttachment.uploaderEmailNormalized` set. Integration-test expiry, wrong event type, double claim, rollback and simultaneous claims
- [X] T039 [US1] Call the claim service inside the transaction in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and pass the answer from `packages/features/bookings/lib/service/RegularBookingService.ts`. A failed claim rolls back the booking and maps to the errors in [booking-form.md](./contracts/booking-form.md#booking-errors). Dry runs and the spam decoy path must not claim (depends on T038, T034)
- [X] T040 [US1] In `packages/features/bookings/lib/service/RecurringBookingService.ts`, generate the claim key on the server, claim for each occurrence with shared blobs, and delete the staged rows at the end. Do not accept a claim key from the request. Test independent removal on one occurrence and a failure part-way (depends on T039)
- [X] T041 [P] [US1] Implement `SLICE/lib/fileResponseHeaders.ts` producing the [response headers](./contracts/http-booking-files.md#response-headers) for a file and the `download` option. Test every accepted extension with matching and mismatched types
- [X] T042 [US1] Implement `GET` in `ROUTES/[number]/route.ts`: decide access, stream the contents, and apply the [common behaviour](./contracts/http-booking-files.md#common-behaviour), including the login redirect for every number. Test that refused, missing, malformed and deleted numbers give identical responses (depends on T024, T041, T025)
- [X] T043 [US1] Create `SLICE/services/BookingAttachmentService.ts` with host listing and host removal: delete the row, purge the blob after commit, write the audit record (depends on T024, T018, T027)
- [X] T044 [US1] Add the `attachments` sub-router (`list`, `remove`) under `packages/trpc/server/routers/viewer/bookings/attachments/` and mount it in `packages/trpc/server/routers/viewer/bookings/_router.tsx`, per [trpc.md](./contracts/trpc.md) (depends on T043, T022)
- [X] T045 [US1] Add `attachmentCount` for hosted bookings, loaded in one query per page, to `packages/trpc/server/routers/viewer/bookings/get.handler.ts` (depends on T021)
- [X] T046 [US1] Add all US1 interface text to `packages/i18n/locales/en/common.json`
- [X] T047 [P] [US1] Implement `UI/hooks/useStagedUploads.ts`: upload on selection, up to three at a time, progress, cancel, per-file errors, and a platform 413 shown as "too large" (depends on T037)
- [X] T048 [US1] Build `UI/components/AttachmentsQuestion.tsx` with keyboard use and screen reader announcements, and use it in `apps/web/modules/form-builder/components/Components.tsx`. Confirm waits for uploads in progress in `apps/web/modules/bookings/components/BookEventForm/BookEventForm.tsx`, and a failed booking keeps finished uploads (depends on T047, T046)
- [X] T049 [P] [US1] Offer the question with maximum files and Allow links in `apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx`, only for event types and only when the feature is on. Extend `FormBuilder.test.tsx` (depends on T031, T046)
- [X] T050 [US1] Build `UI/components/HostFileList.tsx` (Open, Download, confirmed Remove) and show it in `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`. Show the paperclip and count in `apps/web/components/booking/BookingListItem.tsx` (depends on T044, T045, T046)

**Checkpoint**: US1 works end to end for non-seated and recurring events

---

## Phase 4: User Story 2 - Review and change files after booking (Priority: P1)

**Goal**: Attendees see their files through the booking link and change them until the start time. Files follow a reschedule.

**Independent Test**: Open a booking link, exercise add, replace and remove, then repeat after the start time.

### Tests for User Story 2

- [X] T051 [P] [US2] Write `apps/web/playwright/booking-attachments-manage.e2e.ts` for US2 scenarios 1, 3 and 5
- [X] T052 [P] [US2] Write `SLICE/services/BookingAttachmentService.integration-test.ts`: simultaneous adds with one place left, interrupted replacement keeping the old file, changes after start or on cancelled bookings, resource rows refused, and lowered limits

### Implementation for User Story 2

- [X] T053 [US2] Extend `SLICE/services/BookingAttachmentService.ts` with attendee list, add, replace and remove, enforcing "Rules enforced under a lock on the `Booking` row" in `data-model.md`. Replacing keeps `BookingAttachment.id`, attaches a new blob, clears the `BookingAttachment.importLeaseToken`, and purges the old blob after commit (depends on T043, T038)
- [X] T054 [US2] Implement `GET` and `POST` in `ROUTES/route.ts` per [http-booking-files.md](./contracts/http-booking-files.md#get-), with adds sharing the upload limit (depends on T053)
- [X] T055 [US2] Add `PUT` (raw body) and `DELETE` to `ROUTES/[number]/route.ts`, requiring link parameters and never a session alone. Test the preflight and content type rules (depends on T053, T042)
- [X] T056 [US2] Move rows to the new booking inside the transaction in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, keeping numbers and adding the old uid to `data-model.md` `BookingAttachment.formerAccessUids`. Count carried-over files toward required and maximum in `packages/features/bookings/lib/service/RegularBookingService.ts`, and exempt hosts from the required check. Cover a reschedule requested by the host and booked later (depends on T039)
- [X] T057 [US2] Add all US2 interface and email text to `packages/i18n/locales/en/common.json`
- [X] T058 [US2] Build `UI/components/FilesCard.tsx` and `UI/hooks/useBookingFiles.ts` (list, add, replace, remove, states, remaining count, keyboard and screen reader use), and show the card in `apps/web/modules/bookings/views/bookings-single-view.tsx` (depends on T054, T055, T057)
- [X] T059 [US2] Show carried-over files in the question when rescheduling, in `UI/components/AttachmentsQuestion.tsx` (depends on T054, T048)
- [X] T060 [US2] Implement `SLICE/services/BookingFilePresenter.ts` for the host and non-seated attendee audiences, with links per the Emails table in [webhooks-emails-calendar.md](./contracts/webhooks-emails-calendar.md#emails). It returns no files for an audience it does not support (depends on T024)
- [X] T061 [US2] Add optional `files` to `CalendarEvent` in `packages/types/Calendar.d.ts`. Render it with a new `packages/emails/src/components/FilesInfo.tsx` used by `packages/emails/src/templates/BaseScheduledEmail.tsx`, and in the plain-text bodies of the request, scheduled and rescheduled emails in `packages/emails/templates/`. Render nothing when absent (depends on T057)
- [X] T062 [US2] Set `files` on a separate clone per recipient in `packages/emails/email-manager.ts` for request, confirmation, payment-confirmed and reschedule emails, fed by the presenter from `packages/features/bookings/lib/BookingEmailSmsHandler.ts` and `packages/app-store/_utils/payments/handlePaymentSuccess.ts`. Test that host and attendee copies differ and the shared event is never changed (depends on T060, T061)

**Checkpoint**: US1 and US2 work for non-seated events, including files in booking and reschedule emails

---

## Phase 5: User Story 3 - Receive pre-read resources (Priority: P1)

**Goal**: Event type resources reach attendees once the booking is confirmed and paid, and never before.

**Independent Test**: Add a resource to free, paid and requires-confirmation event types and check when the attendee can first see it.

**Known limit**: Stripe payments never complete in this codebase (plan, open item 1). Test paid cases with another provider or by calling `handlePaymentSuccess`.

### Tests for User Story 3

- [X] T063 [P] [US3] Write `SLICE/services/BookingResourceService.integration-test.ts`: free, paid, pending, rejected, and paid with confirmation in both orders; repeated delivery; a resource the host removed not returning; later event type changes not affecting existing bookings
- [X] T064 [P] [US3] Write `apps/web/playwright/booking-attachments-resources.e2e.ts` for US3 scenarios 1, 3 and 4, including that public page source and responses contain no resource names

### Implementation for User Story 3

- [X] T065 [P] [US3] Implement `SLICE/repositories/PrismaEventTypeResourceRepository.ts` and `SLICE/repositories/PrismaBookingResourceDeliveryRepository.ts`. The insert on `data-model.md` `BookingResourceDelivery.bookingId` decides which caller delivers
- [X] T066 [US3] Implement resource list, upload and remove in `SLICE/services/BookingResourceService.ts`, with the cap from `data-model.md` `EventTypeResource.eventTypeId`. Check real edit rights (owner, or team owner or administrator) without the always-true permission stub. Managed children read the parent's resources and are read-only (depends on T065, T018)
- [X] T067 [US3] Add idempotent `deliverResources` to `SLICE/services/BookingResourceService.ts`: one transaction copies rows sharing blobs with `data-model.md` `BookingAttachment.sourceResourceId`, and sets `BookingResourceDelivery.unlockedAt` only when the booking is confirmed and paid or its card hold has succeeded (depends on T066, T021)
- [X] T068 [P] [US3] Implement `POST` in `ROUTES/resources/route.ts` per [http-booking-files.md](./contracts/http-booking-files.md#post-resources) (depends on T066, T025)
- [X] T069 [P] [US3] Add the `resources` sub-router (`list`, `remove`) under `packages/trpc/server/routers/viewer/eventTypes/resources/` and mount it in `packages/trpc/server/routers/viewer/eventTypes/_router.ts` (depends on T066, T022)
- [X] T070 [US3] Call `deliverResources` before emails, webhooks and calendar descriptions are built in `packages/features/bookings/lib/service/RegularBookingService.ts` (automatic confirmation), `packages/features/bookings/lib/handleConfirmation.ts` and `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`. A delivery failure is logged and must not fail the booking (depends on T067)
- [X] T071 [US3] Call `deliverResources` in `packages/app-store/_utils/payments/handlePaymentSuccess.ts` after the payment transaction and before confirmation or emails. Cover payment arriving before and after confirmation, and a repeated provider callback (depends on T067)
- [X] T072 [US3] On reschedule in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, move resource rows and the delivery record without refreshing them, and clear `data-model.md` `BookingResourceDelivery.unlockedAt` if the new booking is unconfirmed or unpaid (depends on T056, T067)
- [X] T073 [P] [US3] Copy resources, sharing blobs, when an event type is duplicated in `packages/trpc/server/routers/viewer/eventTypes/heavy/duplicate.handler.ts`. Extend `duplicate.handler.test.ts` (depends on T065)
- [X] T074 [US3] Add all US3 interface text to `packages/i18n/locales/en/common.json`
- [X] T075 [US3] Build `UI/components/EventResourcesTab.tsx` and register the `resources` tab in `apps/web/modules/event-types/components/EventType.tsx` and `apps/web/modules/event-types/components/EventTypeWebWrapper.tsx`. Append its navigation entry in the web wrapper, not in `packages/platform/atoms`, which is out of scope. Hide it when the feature is off (depends on T068, T069, T074)
- [X] T076 [US3] Show unlocked resources in `UI/components/FilesCard.tsx` with the host's name only and no Replace or Remove, and include them in `SLICE/services/BookingFilePresenter.ts` for the attendee audience (depends on T067, T058, T060)

**Checkpoint**: Resources unlock at the right moment on non-seated events and appear in the first email after delivery

---

## Phase 6: User Story 4 - Private files on seated events (Priority: P1)

**Goal**: Each seat sees only its own files and unlocked resources. The host sees everything.

**Independent Test**: Book two seats with different files and compare what each seat link, the shared booking link and the host can see.

### Tests for User Story 4

- [X] T077 [P] [US4] Write `apps/web/playwright/booking-attachments-seats.e2e.ts` for US4 scenarios 1 to 6, searching page source and API responses for the other seat's name, email, file name and uid
- [X] T078 [P] [US4] Write `packages/features/bookings/lib/handleSeats/test/seatAttachments.integration-test.ts` for every row of the table in research R9, a second attendee claiming while the last place is taken, and payment for one seat only

### Implementation for User Story 4

- [X] T079 [US4] Claim files inside the `addSeatToBooking` transaction in `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`, passing the answer through `packages/features/bookings/lib/handleSeats/handleSeats.ts`. Set `data-model.md` `BookingAttachment.isSeated` and `BookingAttachment.seatReferenceUid`, and apply the limit per seat in `SLICE/services/BookingFileClaimService.ts` (depends on T038)
- [X] T080 [US4] Create the first seat inside the booking transaction: move `bookingSeat.create` from `packages/features/bookings/lib/service/RegularBookingService.ts` into `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, and claim its files there. Run the existing seat suites to confirm unchanged behaviour (depends on T079, T039)
- [X] T081 [US4] Set `data-model.md` `BookingSeat.paymentId` when a seat's payment is created, in `packages/features/bookings/lib/handlePayment.ts` and its callers in `createNewSeat.ts` and `RegularBookingService.ts` (depends on T080)
- [X] T082 [US4] Unlock per seat through `data-model.md` `BookingSeat.resourcesUnlockedAt` in `SLICE/services/BookingResourceService.ts`, using the seat's own payment. Call it from `createNewSeat.ts` for free seats, and from `handlePaymentSuccess.ts` for the seat matching the paid payment. Mark resource rows on seated bookings with `BookingAttachment.isSeated`, and never add a second copy of a resource (depends on T067, T071, T081)
- [X] T083 [US4] When an attendee moves a seat, in `packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts` and the new-booking path in `RegularBookingService.ts`: move only that seat's files, keep the seat's reference uid, payment and unlock state, and apply the resource rules in research R9 (depends on T080, T082)
- [X] T084 [US4] When a host merges sessions, in `packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts`: move files, reassign a dropped duplicate seat's files to the surviving seat, and keep each resource once. Confirm `moveSeatedBookingToNewTimeSlot.ts` needs no change (depends on T083)
- [X] T085 [US4] When a seat is cancelled, in `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts`: stamp `data-model.md` `BookingAttachment.cancelledAt` on that seat's files and keep them for the host, marked `seatCancelled` in the host list (depends on T079)
- [X] T086 [US4] Pass the seat from `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx` to `FilesCard`, use both link parameters, and show no card for a shared uid without a seat. Group `UI/components/HostFileList.tsx` by uploader for seated bookings (depends on T058, T012)
- [X] T087 [US4] Add the seat audience to `SLICE/services/BookingFilePresenter.ts` and use it for seat attendees in `packages/emails/email-manager.ts`. Point their "view booking" link at their own seat in `packages/emails/src/components/ManageLink.tsx` and `packages/lib/CalEventParser.ts`. Test two seats side by side (depends on T062, T082)

**Checkpoint**: All P1 stories work for every event type kind

---

## Phase 7: User Story 5 - Attach from a link (Priority: P2)

**Goal**: A pasted share link becomes a stored copy after booking, without reaching forbidden addresses.

**Independent Test**: Book with a working link, a permission-protected link and a disallowed address, and inspect the Files card.

### Tests for User Story 5

- [X] T088 [P] [US5] Write `SLICE/lib/SafeLinkFetcher.test.ts` against local servers: loopback, metadata, link-local and IPv4-mapped addresses, redirect to a forbidden address with no request received, DNS answer changing between lookups, private addresses hosted and self-hosted, embedded credentials, a sixth redirect, a slow body, an oversized body, and HTML returned with status 200
- [X] T089 [P] [US5] Write `apps/web/playwright/booking-attachments-links.e2e.ts` for US5 scenarios 3 and 5, plus retry and replace

### Implementation for User Story 5

- [X] T090 [P] [US5] Implement one small tested function per provider in `SLICE/lib/linkRewriting.ts` for Google Drive, Dropbox, OneDrive and Box, per research R10. Report native Google documents as unsupported
- [X] T091 [US5] Implement `SLICE/lib/SafeLinkFetcher.ts` per research R10 until T088 passes. Read the instance's webhook URL rules from `packages/lib/ssrfProtection.ts` without changing that file
- [X] T092 [US5] Implement `SLICE/services/BookingLinkImportService.ts` (depends on T091, T090, T018): take and check `data-model.md` `BookingAttachment.importLeaseToken` and `BookingAttachment.importLeaseUntil`, name the file per FR-024, and finish as `READY` or `FAILED` with `BookingAttachment.failureReason` and `BookingAttachment.failureStatusCode`. Clear `BookingAttachment.sourceUrlEncrypted` as specified. Test a removed row not returning, a lost lease, and an import finishing after the start time
- [X] T093 [US5] Add `SLICE/lib/tasker/` following `packages/features/calendars/lib/tasker/`, with the trigger.dev task `booking-attachments.import-link` in `SLICE/lib/tasker/trigger/`. Add that directory to `dirs` in `packages/features/trigger.config.ts`. Without trigger.dev, add `bookingAttachmentsImportLink` to `packages/features/tasker/tasker.ts` and `packages/features/tasker/tasks/index.ts`, plus an immediate run that is not awaited (depends on T092, T028)
- [X] T094 [US5] Accept links in `packages/features/bookings/lib/getBookingResponsesSchema.ts`, `SLICE/services/BookingFileClaimService.ts` and `SLICE/services/BookingAttachmentService.ts`: create `IMPORTING` rows with the address encrypted using `packages/lib/crypto.ts` as `data-model.md` `BookingAttachment.sourceUrlEncrypted`, count them toward the limit, and start jobs only after commit. Start jobs from every path that claims: booking, recurring, seat and `POST /` (depends on T093, T053, T080)
- [X] T095 [US5] Implement `POST` in `ROUTES/[number]/retry/route.ts` with the retry limit, and accept `{ link }` on failed entries in `PUT` in `ROUTES/[number]/route.ts` (depends on T094, T055)
- [X] T096 [US5] Add link entry text and one message per `data-model.md` `BookingAttachment.failureReason` value to `packages/i18n/locales/en/common.json`
- [X] T097 [US5] Add link entry to `UI/components/AttachmentsQuestion.tsx` and `UI/components/FilesCard.tsx` when Allow links is on, with importing and "Couldn't fetch" states, Retry and Replace. Poll only while something is importing (depends on T095, T096)
- [X] T098 [P] [US5] Add `scripts/check-booking-attachment-providers.ts` and a scheduled `.github/workflows/cron-booking-attachment-providers.yml` that fetch maintainer-supplied public links for the four providers and report success rate and time (SC-009). Read the links from repository variables (depends on T091, T090)

**Checkpoint**: Links import on every booking path, and a failure never affects the booking

---

## Phase 8: User Story 6 - Reuse an earlier file (Priority: P2)

**Goal**: An attendee who proves control of the booking's email copies an earlier file by number.

**Independent Test**: Reuse a file across two hosts as its owner, then try to obtain it by booking under the owner's email without access to their inbox.

### Tests for User Story 6

- [X] T099 [P] [US6] Write `SLICE/services/BookingFileReuseService.integration-test.ts`: expiry, sixth attempt, sixth send in an hour, another booking, seat or browser, a newer code invalidating an older one, email letter case, and identical answers for missing, deleted, foreign, resource and failed numbers

### Implementation for User Story 6

- [X] T100 [P] [US6] Implement `SLICE/repositories/PrismaBookingFileReuseVerificationRepository.ts` with atomic attempt counting for `data-model.md` `BookingFileReuseVerification.attempts`
- [X] T101 [P] [US6] Add the code email in `packages/emails/templates/booking-file-code-email.ts` and `packages/emails/src/templates/BookingFileCodeEmail.tsx`, containing only the code and its expiry, with its text in `packages/i18n/locales/en/common.json`
- [X] T102 [US6] Implement `SLICE/services/BookingFileReuseService.ts` (depends on T100, T101, T020, T053): send and check codes per `data-model.md` `BookingFileReuseVerification.emailNormalized`, `BookingFileReuseVerification.codeHash`, `BookingFileReuseVerification.codeExpiresAt`, `BookingFileReuseVerification.sessionTokenHash` and `BookingFileReuseVerification.sessionExpiresAt`. Copy by matching `BookingAttachment.uploaderEmailNormalized`, sharing the blob, under the booking lock and limit
- [X] T103 [US6] Implement `ROUTES/reuse/route.ts`, `ROUTES/reuse/code/route.ts` and `ROUTES/reuse/verify/route.ts` per [http-booking-files.md](./contracts/http-booking-files.md#reuse), with an `HttpOnly`, `SameSite=Lax` cookie. Check verification before looking up the number (depends on T102, T025)
- [X] T104 [US6] Build `UI/components/ReuseFileDialog.tsx` (number, send code, enter code) and open it from `UI/components/FilesCard.tsx`, with its text in `packages/i18n/locales/en/common.json` (depends on T103, T058)
- [X] T105 [US6] Write `apps/web/playwright/booking-attachments-reuse.e2e.ts` for US6 scenarios 1 to 3, reading the code from the test mailbox (depends on T104)

**Checkpoint**: Reuse works across hosts and reveals nothing without the code

---

## Phase 9: User Story 7 - See files in emails, calendars and webhooks (Priority: P2)

**Goal**: Calendars and webhooks carry file details, and emails wait briefly for links. Listing files in emails was delivered in US2 to US4.

**Independent Test**: Book with files and a webhook subscriber; inspect each message and follow each link.

### Tests for User Story 7

- [X] T106 [P] [US7] Write `SLICE/services/BookingFileEmailHoldService.integration-test.ts`: single release under concurrency, early release, release at the due time, a later kind replacing an earlier one, a booking cancelled during the hold, and no hold without links
- [X] T107 [P] [US7] Write `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.integration-test.ts` comparing rebuilt and direct emails for confirmation, request, reschedule and seats

### Calendars

- [X] T108 [US7] Add the shared calendar audience to `SLICE/services/BookingFilePresenter.ts`. List numbers and names, without links, in `packages/lib/CalEventParser.ts` and `packages/emails/lib/generateIcsString.ts`, so calendars, ICS files, Zoom and Google Meet follow the [Calendars rules](./contracts/webhooks-emails-calendar.md#calendars). Check that `packages/app-store/zoomvideo/lib/` uses that description
- [X] T109 [US7] Refresh the calendar entry once after later file changes, through `packages/features/bookings/lib/EventManager.ts`, in a new `SLICE/services/BookingFileCalendarService.ts`. A failure is logged and never fails the file change (depends on T108)

### Webhooks

- [X] T110 [P] [US7] Implement signed single-file read tokens in `SLICE/lib/fileToken.ts` with a key derived from `NEXTAUTH_SECRET` for this purpose only, and accept `token` in `GET` in `ROUTES/[number]/route.ts`. Test that a token fails for another number and for every other method
- [X] T111 [US7] Add the webhook audience to `SLICE/services/BookingFilePresenter.ts` and add `attachments` to created and rescheduled payloads in `packages/features/webhooks/lib/sendPayload.ts`, `packages/features/webhooks/lib/dto/types.ts`, `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.ts` and `packages/features/webhooks/lib/service/data-fetchers/BookingWebhookDataFetcher.ts`, including the Zapier payload. Feed it from `RegularBookingService.ts`, `handleConfirmation.ts` and the seat path in `handleSeats.ts`. Omit it when the feature is off (depends on T110, T060)
- [X] T112 [US7] Register `BOOKING_ATTACHMENTS_CHANGED` in `packages/features/webhooks/lib/constants.ts`, `packages/features/webhooks/lib/factory/versioned/PayloadBuilderFactory.ts`, `packages/features/webhooks/lib/types/webhookTask.ts`, `apps/web/modules/webhooks/components/WebhookForm.tsx`, `apps/api/v2/src/modules/webhooks/inputs/webhook.input.ts` and `packages/i18n/locales/en/common.json` (depends on T111)
- [X] T113 [US7] Implement `SLICE/services/BookingFileChangeNotifier.ts`, which sends the webhook and requests the calendar refresh once per completed change. Call it from attachment add, replace and remove, reuse, import success, and resource delivery after the first notification. Do not call it for the exclusions in [webhooks-emails-calendar.md](./contracts/webhooks-emails-calendar.md#webhooks) (depends on T112, T109, T092, T102)
- [X] T114 [US7] Extend `apps/web/playwright/webhook.e2e.ts`: fetch each `url` without cookies for a non-seated and a seated booking, and check that no seat uid appears (depends on T113)

### Email hold

- [X] T115 [US7] Add seat support to `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts` and look up the original booking through `fromReschedule`, until T107 passes (depends on T087)
- [X] T116 [US7] Implement `SLICE/repositories/PrismaBookingFileEmailHoldRepository.ts` and `SLICE/services/BookingFileEmailHoldService.ts` per research R12, using `data-model.md` `BookingFileEmailHold.kind`, `BookingFileEmailHold.dueAt` and `BookingFileEmailHold.releasedAt`. Release early when the last import finishes (depends on T115, T092)
- [X] T117 [US7] Add the `booking-attachments.release-emails` trigger.dev task and the internal `bookingAttachmentsReleaseEmails` task in `SLICE/lib/tasker/`, `packages/features/tasker/tasker.ts` and `packages/features/tasker/tasks/index.ts`. Without trigger.dev, also use an in-process timer, because the minute cron alone could release up to a minute late (depends on T116, T093)
- [X] T118 [US7] Create the hold in the booking or seat transaction when links are present, and skip direct sending while it is open, in `createBooking.ts`, `createNewSeat.ts`, `RegularBookingService.ts`, `handleConfirmation.ts`, `packages/features/bookings/lib/handleBookingRequested.ts` and `handlePaymentSuccess.ts`. Bookings without links keep today's path. Mark files still importing in the email (depends on T117, T094)

**Checkpoint**: Every message lists exactly what its recipient may open

---

## Phase 10: User Story 8 - Manage storage as an administrator (Priority: P2)

**Goal**: Files expire on time, every deletion path removes contents, and administrators can find and delete files without reading them.

**Independent Test**: As an administrator who hosts none of the bookings, view a user's storage, delete a file, and try every route to its contents.

**Order note**: The retention and deletion tasks are required for beta. They depend only on US1 and may be done earlier.

### Retention and deletion

- [X] T119 [US8] Stamp `data-model.md` `BookingAttachment.cancelledAt` when a booking is cancelled or rejected, in `packages/features/bookings/lib/handleCancelBooking.ts` and `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`. Files moved by a reschedule must not be stamped
- [X] T120 [US8] Implement `SLICE/services/BookingFileRetentionService.ts` per the "Retention" table in `data-model.md` and research R16: batches, missed cancellation stamps, expired uploads, codes and rate limit rows, stale and unreferenced blobs, unfinished purges, system audit records, and counts. Continue past individual failures (depends on T119, T043, T035)
- [X] T121 [US8] Expose the job at `apps/web/app/api/cron/booking-attachments-retention/route.ts` with `CRON_SECRET`, schedule it daily in `apps/web/vercel.json`, and add the scheduled trigger.dev task `booking-attachments.retention` in `SLICE/lib/tasker/trigger/`, with that directory listed in `packages/features/trigger.config.ts`. Create both if T093 has not done so yet. Remove a small batch of expired uploads from `packages/features/tasker/api/cron.ts` each minute (depends on T120)
- [X] T122 [US8] Collect blobs before deletion and purge them after commit in `packages/trpc/server/routers/viewer/eventTypes/delete.handler.ts`, `packages/features/users/lib/deleteUser.ts` and the user deletion in `packages/trpc/server/routers/viewer/users/_router.ts`. Paths not listed, including API v2, are covered by the daily sweep (depends on T018)
- [X] T123 [US8] Write `SLICE/services/BookingFileRetentionService.integration-test.ts`: both retention periods and whichever is earlier, cancelled seat, rescheduled booking untouched, shared blobs kept until the last reference, cascaded deletes, a failed purge retried, a second run changing nothing, and running with the flag off (depends on T121, T122)

### Administrator storage

- [X] T124 [US8] Add `userStorage`, `instanceStorage` and `remove` under `packages/trpc/server/routers/viewer/admin/attachments/` and mount them in `packages/trpc/server/routers/viewer/admin/_router.ts`, per [trpc.md](./contracts/trpc.md#vieweradminattachments). Deletion is audited against the administrator and notifies through `BookingFileChangeNotifier`. It works with the flag off, but sends no webhook then (depends on T043, T113, T022)
- [X] T125 [US8] Build `UI/components/UserStoragePanel.tsx` (user and instance totals, list, sorting, confirmed delete, no Open or Download) and show it in `apps/web/modules/users/views/users-edit-view.tsx`, with text in `packages/i18n/locales/en/common.json` (depends on T124)
- [X] T126 [US8] Write `apps/web/playwright/booking-attachments-admin.e2e.ts` for US8 scenarios 1 to 4, including impersonation with a valid booking link (depends on T125)

### S3 storage

- [X] T127 [US8] After approval, add `@aws-sdk/client-s3` to `packages/features/package.json` and update `yarn.lock`
- [X] T128 [US8] Implement `SLICE/storage/S3BlobStore.ts` with private objects, random `data-model.md` `BookingFileBlob.storageKey` values and streaming both ways, imported only when S3 is selected. Run the round-trip suite from T018 against both stores, and test reading old `DB` files after switching (depends on T127, T017)

**Checkpoint**: All user stories are complete

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T129 Implement `SLICE/repositories/PrismaBookingFileMetricRepository.ts` and record `data-model.md` `BookingFileMetric.type` events from booking claims, resource downloads and finished imports, with `BookingFileMetric.hostDomain` as host name only
- [X] T130 Add the `report` procedure to `packages/trpc/server/routers/viewer/admin/attachments/`, per [trpc.md](./contracts/trpc.md#vieweradminattachments) (depends on T129)
- [X] T131 [P] Write `apps/web/playwright/booking-attachments-flag-off.e2e.ts`: question, tab, card and links absent, required questions not blocking, and booking behaviour unchanged for personal, seated, recurring and paid event types
- [X] T132 [P] Test in `apps/api/v2/src/platform/bookings/2024-08-13/controllers/e2e/booking-fields.e2e-spec.ts` that a required Attachments question gives a clear field error, and that other responses are unchanged
- [X] T133 [P] Add a timing check to `apps/web/playwright/booking-attachments.e2e.ts` for SC-008, and an integration test that a 52-occurrence series stores each file once
- [X] T134 [P] Write `SLICE/lib/logging.test.ts`, which runs upload, import, reuse, webhook and purge failures and asserts that captured logs contain nothing FR-046 forbids
- [X] T135 [P] Document settings, storage choice, private bucket, proxy body limits, the daily and minute schedules, and the Vercel limit in `apps/docs/content/booking-attachments.mdx`, and link it in `apps/docs/content/_meta.ts`. Include the API v2 `seatUid` and required-question notices for integrators
- [ ] T136 Complete the attendee and host flows by keyboard and screen reader (quickstart scenario 9.4) and fix problems found in `UI/components/`
- [X] T137 Run `yarn type-check:ci --force`, `yarn biome check .` and the test commands in [quickstart.md](./quickstart.md#automated-checks), and confirm at least 80% coverage of `SLICE/`
- [ ] T138 Run every scenario in `specs/001-booking-attachments/quickstart.md`, including scenario 9.2 on S3 if T128 has landed, and fix what fails
- [ ] T139 At GA only, add a migration `enable_booking_attachments_feature` in `packages/prisma/migrations/` that enables the flag globally. Do not merge it earlier

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup → Foundational → US1 → US2 → US3 → US4 → US5 → US7 → US8 (administrator) → Polish → GA
                        │     │                       ↑
                        │     └────────→ US6 ─────────┘
                        └→ US8 (retention and deletion), needed for beta
```

| Story | Needs | Why |
|---|---|---|
| US1 | Foundational | — |
| US2 | US1 | Changes files that US1 creates |
| US3 | US2 | Uses the Files card, presenter, emails and reschedule move |
| US4 | US3 | Adds per-seat rules to claims, resources and emails |
| US5 | US2, US4 | Links must work on every path that claims files |
| US6 | US2 | Adds to the Files card and change service only |
| US7 | US4, US5, US6 | Reports changes from all of them. Calendars and payloads can start after US4 |
| US8 | US1 for retention, US7 for administrator deletion | Administrator deletion sends a webhook |

Stories build on each other rather than being fully independent, but each can be tested alone at its checkpoint. S3 (T127, T128) needs only Foundational and approval.

### Within Each Story

- Write story-level tests first and see them fail
- Repositories, then services, then routes and tRPC, then interface
- Interface text comes before the components that use it, because `packages/i18n/locales/en/common.json` is shared

### Parallel Opportunities

- **Setup**: T002, T003, T004, T005
- **Foundational**: the seat identifier tasks T012 to T015 need no schema and can start on day one. After T010: T019, T020, T022, T023, T025, T026, T028
- **Stories**: US6 beside US3 to US5; US8 retention beside US2 onward; S3 at any time after Foundational

---

## Parallel Examples

```text
US1: T029 + T030 (tests), then T035 + T041, then T047 + T049
US2: T051 + T052 (tests); after T053, one person on routes and card, another on T060 to T062
US3: T063 + T064 (tests), then T068 + T069 + T073
US4: T077 + T078 (tests); T086 beside T081 to T084
US5: T088 + T089 + T090, then T091; T098 beside T092
US6: T099 + T100 + T101
US7: T106 + T107 + T110; calendars, webhooks and email hold are separate tracks until T113 and T118
US8: T119 to T123 beside T127 to T128
```

---

## Implementation Strategy

### MVP First

1. Complete Setup and Foundational
2. Complete US1, then stop and validate it on a non-seated event type

The MVP is for internal validation only. It is not ready for design partners: seated events are incomplete until US4, and files have no expiry until US8 retention.

### Beta

US1 to US4, T119 to T123, and the seat identifier fixes in production. Fernwood's integration also needs the US7 webhooks. Then enable the flag for design partners.

### GA

US5 to US8, Polish, a decision on Stripe (plan, open item 1), and finally T139.

### Pull Requests

Keep each draft pull request under 500 lines and 10 code files. Start with one or two tasks each, and split T061, T111 and T118 further if they exceed the limits. Task groups match the plan's delivery slices as follows:

| Plan slice | Tasks |
|---|---|
| 1 Seat identifiers | T012 to T015 |
| 2 Schema and flag | T006 to T011, T031 |
| 3 Storage | T001 to T005, T016 to T018 |
| 4 Limiter, staged upload | T020, T035 to T037 |
| 5 Access, serving, host, audit | T019, T021 to T028, T041 to T044 |
| 6 Claims | T038 to T040, T079, T080 |
| 7 Question | T032 to T034, T047 to T049 |
| 8 Files card, list | T045, T050, T053 to T055, T058, T059, T086 |
| 9 Reschedule, merge, cancel | T056, T083 to T085 |
| 10 Resources | T065 to T076, T081, T082 |
| 11 Retention, administrator | T119 to T126 |
| 12 Emails, calendars | T060 to T062, T087, T108, T109 |
| 13 Webhooks | T110 to T114 |
| 14 Links | T090 to T098 |
| 15 Email hold | T115 to T118 |
| 16 Reuse | T100 to T105 |
| 17 S3 | T127, T128 |
| 18 Metrics | T129, T130 |
| 19 GA | T139 |

---

## Decisions Made While Generating Tasks

Nobody was available to confirm these.

1. **Tests are included**, for the reasons given at the top.
2. **Seat identifier fixes are foundational** rather than part of US4, because access decisions rely on them and they must be live before the flag is enabled.
3. **Email file lists are built in US2 to US4**, not US7. US2 scenario 5 and US3 scenarios 1 and 2 require them. US7 keeps calendars, webhooks and the email hold.
4. **S3 storage is in US8**, as in the plan, but nothing else depends on it.
5. **Helper services added to the plan's list**: storage, staged upload, feature flag, rate limit, audit, change notification and calendar refresh. Each keeps one responsibility out of the services the plan names.
6. **Files the plan did not list** but that need changes: `packages/features/trigger.config.ts`, `packages/emails/lib/generateIcsString.ts`, `packages/features/bookings/lib/handlePayment.ts` and `apps/web/lib/booking.ts`.
