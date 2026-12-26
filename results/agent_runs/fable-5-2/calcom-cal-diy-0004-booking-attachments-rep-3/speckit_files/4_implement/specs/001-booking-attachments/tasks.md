---

description: "Task list for the Booking Attachments feature"
---

# Tasks: Booking Attachments

**Input**: Design documents from `/specs/001-booking-attachments/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan requires each delivery slice to ship with its tests (plan.md gate G10, 80%+ coverage of new code) and quickstart.md names the suites that prove SC-008 and SC-009. Test tasks are listed first in each phase; write them so they fail before the implementation tasks of that phase.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own. Stories appear in the spec's priority order (US1, US2 = P1; US3, US4 = P2; US5–US8 = P3; US9 = P4).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: Which user story the task belongs to (US1 … US9)
- Every task names the file(s) it creates or changes

## Path Conventions

Existing Yarn/Turbo monorepo; paths are relative to the repository root.

- Domain slice: `packages/features/booking-attachments/` (`repositories/`, `storage/`, `services/`, `lib/`, `di/`, tests in `__tests__/` beside each area)
- Technology-neutral helpers and DTOs: `packages/lib/`
- tRPC: `packages/trpc/server/routers/`
- Binary routes, pages, tRPC-using hooks and UI: `apps/web/`
- UI strings: `packages/i18n/locales/en/common.json`

## Conventions that apply to every task

- Field definitions and constraints come from `data-model.md`; tasks cite them as `Entity.field` instead of repeating them. Interfaces come from `contracts/`; decisions from `research.md` (R1–R15).
- Repository rules in `CLAUDE.md` and `agents/rules/` are binding: Prisma only in `*Repository.ts` with `select`; `ErrorWithCode` outside tRPC routers; DI through module loaders; no barrel imports; no `as any`; `packages/features` never imports `@calcom/trpc`; UI text through `t()`.
- Every server entry point checks the `booking-attachments` feature first and returns the uniform refusal when it is off (`contracts/http-routes.md`, `contracts/trpc-procedures.md`).
- Every route and procedure obtains its access decision from `BookingAttachmentAccessService` (T020) and from nowhere else (research R6).
- Delivery is a series of draft PRs under 500 lines / 10 files, each merged with the feature switched off. The mapping of tasks to the plan's 16 slices is in "Delivery slices" at the end.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Skeleton, feature switch key and configuration that everything else reads

- [X] T001 Create the slice skeleton `packages/features/booking-attachments/` with `di/tokens.ts` exporting `BOOKING_ATTACHMENTS_DI_TOKENS`, and spread those tokens into `DI_TOKENS` in `packages/features/di/tokens.ts`
- [X] T002 [P] Add `"booking-attachments": boolean` to `AppFlags` in `packages/features/flags/config.ts` and to any exhaustive flag map the type check then reports
- [X] T003 [P] Add every variable in `contracts/configuration.md` to `.env.example` (with the request-body-cap note from research R1) and to the env lists in `turbo.json`
- [X] T004 [P] Implement env parsing with defaults and fail-fast descriptive errors (per-file limit, storage backend, link allowlist, upload quotas, email wait) in `packages/features/booking-attachments/lib/config.ts` with tests in `packages/features/booking-attachments/lib/__tests__/config.test.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, file-type and file-name rules, storage, and the single access service. Corresponds to plan slices 1–4.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

**⚠️ Sign-off (plan gate G12)**: T005–T007 change `schema.prisma`, which the repository lists under "ask first". Nobody was available during planning; the PR containing them must state this and be confirmed by a maintainer before merge.

- [X] T005 Add the models, enums, indexes, relations and back-relations to `packages/prisma/schema.prisma` exactly as defined in `data-model.md`: `AttachmentBlob.id`, `AttachmentBlob.size`, `AttachmentBlob.sha256`, `AttachmentBlob.backend`, `AttachmentBlob.storageKey`, `AttachmentBlob.createdAt`; `AttachmentBlobData.blobId`, `AttachmentBlobData.data`; `PendingUpload.id`, `PendingUpload.referenceHash`, `PendingUpload.eventTypeId`, `PendingUpload.fieldName`, `PendingUpload.blobId`, `PendingUpload.fileName`, `PendingUpload.extension`, `PendingUpload.declaredContentType`, `PendingUpload.source`, `PendingUpload.boundEmail`, `PendingUpload.sourceIpHash`, `PendingUpload.expiresAt`, `PendingUpload.claimedAt`, `PendingUpload.claimedRecurringEventId`, `PendingUpload.createdAt`; `BookingAttachment.id`, `BookingAttachment.number`, `BookingAttachment.bookingId`, `BookingAttachment.seatReferenceUid`, `BookingAttachment.seatCancelledAt`, `BookingAttachment.fieldName`, `BookingAttachment.source`, `BookingAttachment.state`, `BookingAttachment.failureReason`, `BookingAttachment.blobId`, `BookingAttachment.fileName`, `BookingAttachment.extension`, `BookingAttachment.size`, `BookingAttachment.declaredContentType`, `BookingAttachment.sourceUrl`, `BookingAttachment.sourceHost`, `BookingAttachment.importDurationMs`, `BookingAttachment.uploaderName`, `BookingAttachment.uploaderEmail`, `BookingAttachment.openCount`, `BookingAttachment.deleteAfter`, `BookingAttachment.createdAt`, `BookingAttachment.updatedAt`; `EventTypeResource.id`, `EventTypeResource.number`, `EventTypeResource.eventTypeId`, `EventTypeResource.blobId`, `EventTypeResource.fileName`, `EventTypeResource.extension`, `EventTypeResource.size`, `EventTypeResource.declaredContentType`, `EventTypeResource.addedByUserId`, `EventTypeResource.createdAt`; `AttachmentReuseChallenge.id`, `AttachmentReuseChallenge.emailHash`, `AttachmentReuseChallenge.codeHash`, `AttachmentReuseChallenge.sourceIpHash`, `AttachmentReuseChallenge.attempts`, `AttachmentReuseChallenge.expiresAt`, `AttachmentReuseChallenge.consumedAt`, `AttachmentReuseChallenge.createdAt`; the four enums in `data-model.md` § Enums; and the additions to `WebhookTriggerEvents` and `BookingAuditAction` in `data-model.md` § Changes to existing enums and data
- [X] T006 Create migration `packages/prisma/migrations/<timestamp>_add_booking_attachments/migration.sql` (tables, enums, enum values, and the `booking_attachment_number_seq` sequence used as the default of `data-model.md` `BookingAttachment.number` and `EventTypeResource.number`; blob references `onDelete: Restrict` as stated under `data-model.md` § AttachmentBlob), then run `yarn prisma generate`
- [X] T007 Create migration `packages/prisma/migrations/<timestamp>_seed_booking_attachments_feature/migration.sql` inserting the `booking-attachments` `Feature` row disabled, using the SQL pattern in `agents/rules/data-prisma-feature-flags.md`
- [X] T008 [P] Implement the accepted-extension list (spec FR-003) and the serving table of research R8 (last extension, lower-cased; content type and inline/attachment per extension) in `packages/lib/attachments/acceptedFileTypes.ts` with tests (SVG, HTML named `.pdf`, double extensions, upper case) in `packages/lib/attachments/acceptedFileTypes.test.ts`
- [X] T009 [P] Implement file-name sanitising per research R8 (path components, control and bidi characters, normalisation, trailing dots/spaces, 120-character cap keeping the extension, `file.<ext>` fallback) in `packages/lib/attachments/sanitizeFileName.ts` with tests in `packages/lib/attachments/sanitizeFileName.test.ts`
- [X] T010 [P] Implement `F-<n>` format and strict parse in `packages/lib/attachments/formatFileNumber.ts` with tests in `packages/lib/attachments/formatFileNumber.test.ts`
- [X] T011 [P] Define `BookingAttachmentDto`, `BookingAttachmentForSeatDto` and `BookingAttachmentWebhookDto` with Zod schemas and string-literal unions, exactly the fields listed in `data-model.md` § Application-layer DTOs, in `packages/lib/dto/BookingAttachmentDto.ts`
- [X] T012 [P] Implement `buildFileResponseHeaders` (headers of research R8, RFC 5987 `Content-Disposition`, derived only from `data-model.md` `BookingAttachment.extension`; never from `BookingAttachment.declaredContentType`) in `packages/features/booking-attachments/lib/buildFileResponseHeaders.ts` with tests in `packages/features/booking-attachments/lib/__tests__/buildFileResponseHeaders.test.ts`
- [X] T013 [P] Implement the uniform refusal factory (`ErrorWithCode`, 404 `not_available`) and the body-error codes of `contracts/http-routes.md` in `packages/features/booking-attachments/lib/errors.ts`
- [X] T014 [P] Implement the retention-date helper (end + 90 days; cancel/reject/seat-cancel now + 30 days; abandoned unpaid start + 30 days; native `Date`/`date-fns`, research R12) that produces `data-model.md` `BookingAttachment.deleteAfter` in `packages/features/booking-attachments/lib/retentionDates.ts` with tests in `packages/features/booking-attachments/lib/__tests__/retentionDates.test.ts`
- [X] T015 [P] Implement the server-side feature check (instance flag `booking-attachments` through the existing features repository) in `packages/features/booking-attachments/lib/isBookingAttachmentsEnabled.ts`
- [X] T016 Implement `PrismaAttachmentBlobRepository` (create with `data-model.md` `AttachmentBlob.size`, `AttachmentBlob.sha256`, `AttachmentBlob.backend`, `AttachmentBlob.storageKey`; count references across the three referencing tables; delete when unreferenced; read/write `AttachmentBlobData.data` only through dedicated methods) in `packages/features/booking-attachments/repositories/PrismaAttachmentBlobRepository.ts`
- [X] T017 Define the storage port (`put`, `get`, `delete`) in `packages/features/booking-attachments/storage/AttachmentStorage.ts`, implement `packages/features/booking-attachments/storage/DatabaseAttachmentStorage.ts` (computes SHA-256 at write; bytes unaltered, spec FR-012) and `packages/features/booking-attachments/storage/AttachmentStorageFactory.ts` (reads by `data-model.md` `AttachmentBlob.backend` of the blob, writes by configuration), with a byte-identity test in `packages/features/booking-attachments/storage/__tests__/DatabaseAttachmentStorage.test.ts`
- [X] T018 Implement `PrismaBookingAttachmentRepository` (find by number with booking/seat fields for access decisions, list by booking, list by booking and `data-model.md` `BookingAttachment.seatReferenceUid`, grouped count by booking ids, insert, update, delete; `select` only, never blob data) in `packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts`
- [X] T019 Add DI modules for T016–T018 (`PrismaAttachmentBlobRepository.module.ts`, `PrismaBookingAttachmentRepository.module.ts`, `AttachmentStorage.module.ts`) in `packages/features/booking-attachments/di/`
- [X] T020 Write the access matrix test first (every credential × booking state × file kind from research R6 and quickstart.md "Access matrix": other booking, other seat, bare `uid` on a seated booking, unreleased resource on unpaid/pending/rejected/cancelled bookings, cancelled seat, impersonated session, feature off, uniform refusal) in `packages/features/booking-attachments/services/__tests__/BookingAttachmentAccessService.test.ts`, then implement `packages/features/booking-attachments/services/BookingAttachmentAccessService.ts` (credential → booking/seat first, then the file must belong to it; session access through `BookingAccessService.doesUserIdHaveAccessToBooking`; "seated" as defined in R6; returns visible attachments and `canChange`) with `BookingAttachmentAccessService.module.ts` and `BookingAttachmentAccessService.container.ts` in `packages/features/booking-attachments/di/`

**Checkpoint**: Schema, helpers, storage and access decisions exist and are tested; user stories can start

---

## Phase 3: User Story 1 - Attendee attaches files while booking (Priority: P1) 🎯 MVP

**Goal**: A host adds an Attachments question; an attendee's files upload as they are picked and are attached to the booking when it is created.

**Independent Test**: Add an Attachments question to an event type, book it with two files, and confirm two `BookingAttachment` rows with their own numbers, the attendee's name and email, and byte-identical content exist for that booking (quickstart.md scenario 1, steps 1–2 and 5).

### Tests for User Story 1 ⚠️

> Write these first; they must fail before the implementation tasks below

- [X] T021 [P] [US1] Unit tests for upload acceptance, refusals (empty, too large while reading, extension), per-source and instance-wide quotas with no `UNKEY_ROOT_KEY`, and the claim rule (single use, wrong event type or field, expiry, recurring series) in `packages/features/booking-attachments/services/__tests__/PendingUploadService.test.ts`
- [X] T022 [P] [US1] Booking-flow integration tests (files attached in the same transaction; failed booking attaches nothing; invalid references dropped; required question with no valid file refuses the booking; value absent from stored `responses`; recurring, paid and requires-confirmation bookings) in `packages/features/bookings/lib/handleNewBooking/test/booking-attachments.test.ts`
- [X] T023 [P] [US1] Schema tests for the Attachments response value (count ≤ max, links refused, required) in `packages/features/bookings/lib/getBookingResponsesSchema.test.ts`

### Implementation for User Story 1

- [X] T024 [P] [US1] Implement `PrismaPendingUploadRepository` (insert; quota sums by `data-model.md` `PendingUpload.sourceIpHash` and instance-wide over unclaimed rows; the single conditional claim update of `data-model.md` § PendingUpload "Claim rule" using `PendingUpload.referenceHash`, `PendingUpload.expiresAt`, `PendingUpload.eventTypeId`, `PendingUpload.fieldName`, `PendingUpload.boundEmail`, `PendingUpload.claimedAt`, `PendingUpload.claimedRecurringEventId`; delete expired) in `packages/features/booking-attachments/repositories/PrismaPendingUploadRepository.ts`
- [X] T025 [US1] Implement `PendingUploadService` (verify the event type has that Attachments question; count bytes while reading and abort past the limit; sanitise name into `data-model.md` `PendingUpload.fileName` and `PendingUpload.extension`; record `PendingUpload.declaredContentType` and `PendingUpload.source`; issue a 256-bit reference and store only `PendingUpload.referenceHash`; quotas of research R5; `claim` taking the transaction client; `deleteExpired`) in `packages/features/booking-attachments/services/PendingUploadService.ts` with `PendingUploadService.module.ts` and `PendingUploadService.container.ts` in `packages/features/booking-attachments/di/`
- [X] T026 [US1] Implement `POST /api/booking-attachments/uploads` per `contracts/http-routes.md` (raw body stream, salted IP hash, outer `checkRateLimitAndThrowError`, status codes as listed) in `apps/web/app/api/booking-attachments/uploads/route.ts` with a route test in `apps/web/app/api/booking-attachments/uploads/__tests__/route.test.ts`
- [X] T027 [P] [US1] Add the `attachments` booking-form field type with options `maxFiles` and `allowLinks` as defined in `data-model.md` § Changes to existing enums and data (row "Booking-form field schema") to `fieldTypeEnum` and the field schema in `packages/prisma/zod-utils.ts`, and to `packages/features/form-builder/fieldTypes.ts` and `packages/features/form-builder/propsTypes.ts`; keep it out of Routing Forms, API v2 and platform types (research R15)
- [X] T028 [US1] Validate the question's value (`{ uploads, links }` shape of `contracts/trpc-procedures.md` § Booking submission; total ≤ `maxFiles`; required ⇒ at least one entry; `links` must be empty in this story — US5 relaxes this) in `packages/features/bookings/lib/getBookingResponsesSchema.ts`
- [X] T029 [US1] Implement `BookingAttachmentService.attachAtBooking` (claims references through T025 inside the caller's transaction; inserts `READY` rows with `data-model.md` `BookingAttachment.fieldName`, `BookingAttachment.source`, `BookingAttachment.state`, `BookingAttachment.blobId`, `BookingAttachment.fileName`, `BookingAttachment.extension`, `BookingAttachment.size`, `BookingAttachment.uploaderName`, `BookingAttachment.uploaderEmail`, `BookingAttachment.deleteAfter` from T014; enforces the per-question count rule of `data-model.md` § BookingAttachment "Validation rules"; drops invalid references and refuses only when a required question is left empty) in `packages/features/booking-attachments/services/BookingAttachmentService.ts` with `BookingAttachmentService.module.ts` and `BookingAttachmentService.container.ts` in `packages/features/booking-attachments/di/`
- [X] T030 [US1] Call `attachAtBooking` inside the existing `prisma.$transaction` in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, passing `recurringEventId` so later occurrences of one submission can claim the same references (research R4)
- [X] T031 [US1] Remove the Attachments question's value from the responses before they are stored or passed to emails, calendar and webhooks (`data-model.md` § Changes to existing enums and data, row "`Booking.responses`"; research R13) in `packages/features/bookings/lib/service/RegularBookingService.ts`
- [X] T032 [P] [US1] Add the question's options (maximum files 1–5, "Allow links") to the booking-questions editor, offered only when the feature is on, in `apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx`
- [X] T033 [P] [US1] Implement the upload hook (one request per picked file started immediately, progress, done/failed, retry, abort) in `apps/web/modules/booking-attachments/hooks/useFileUpload.ts`
- [X] T034 [US1] Implement the booking-form widget (picker, client-side extension/size/count checks with reasons, per-file state, value = upload references, blocks confirm while a required question has only failed uploads) in `apps/web/modules/booking-attachments/components/AttachmentsField.tsx` and register it for the `attachments` type in `apps/web/modules/form-builder/components/Components.tsx`
- [X] T035 [P] [US1] Create the daily clean-up route (same key check as `apps/web/app/api/cron/calendar-subscriptions-cleanup/route.ts`; this story: delete expired pending uploads and their unreferenced blobs; runs with the feature off; returns counts per `contracts/http-routes.md`) in `apps/web/app/api/cron/booking-attachments-cleanup/route.ts` and add the daily entry to `apps/web/vercel.json`
- [X] T036 [P] [US1] Add the strings for the question type, its options, upload states and refusal reasons to `packages/i18n/locales/en/common.json`

**Checkpoint**: Bookings of every non-seated kind carry the files submitted with them; unclaimed uploads expire

---

## Phase 4: User Story 2 - Host reviews and manages a booking's files (Priority: P1)

**Goal**: Hosts see a paperclip and count in the bookings list, and can open, download and remove files from the booking details.

**Independent Test**: With a booking that has files (from US1, or rows inserted by a test fixture), sign in as the organizer, see the count, open and download each file with identical checksums, remove one; an unrelated signed-in user gets the uniform refusal (quickstart.md scenario 1, steps 3–6).

### Tests for User Story 2 ⚠️

- [X] T037 [P] [US2] Route tests for `GET /api/booking-attachments/files/{number}` (byte identity, headers per extension, `download=1`, unrelated user and unknown number give the identical 404, impersonated session refused, redirect to login only with no credential at all, non-`READY` file refused) in `apps/web/app/api/booking-attachments/files/[number]/__tests__/route.test.ts`
- [X] T038 [P] [US2] Handler tests for `viewer.bookings.attachments.list` and `remove` (access re-checked per call, `NOT_FOUND` for a non-viewer, blob gone after remove) in `packages/trpc/server/routers/viewer/bookings/attachments/attachments.handler.test.ts`

### Implementation for User Story 2

- [X] T039 [US2] Implement `GET` in `apps/web/app/api/booking-attachments/files/[number]/route.ts` per `contracts/http-routes.md` (credential precedence; access via T020; bytes via the storage port; headers via T012; "This file isn't available" page for browser navigations)
- [X] T040 [US2] Add `removeAsHost` to `packages/features/booking-attachments/services/BookingAttachmentService.ts` (any file at any time, spec FR-023; deletes the row and, in the same transaction, the blob when no reference remains, research R2)
- [X] T041 [US2] Implement `viewer.bookings.attachments.list` and `remove` per `contracts/trpc-procedures.md` in `packages/trpc/server/routers/viewer/bookings/attachments/` (`_router.ts`, `list.handler.ts`, `list.schema.ts`, `remove.handler.ts`, `remove.schema.ts`) and mount the router in `packages/trpc/server/routers/viewer/bookings/_router.tsx`
- [X] T042 [US2] Add the additive `attachmentCount` to each booking using one grouped count per page (T018) in `packages/trpc/server/routers/viewer/bookings/get.handler.ts`, omitted when the feature is off
- [X] T043 [P] [US2] Implement the files query/mutation hook for host and booking-link use in `apps/web/modules/booking-attachments/hooks/useBookingFiles.ts`
- [X] T044 [US2] Implement the host file list (number, name, size, who added it, Open in new tab, Download, Remove with confirmation; hidden in impersonated sessions) in `apps/web/modules/booking-attachments/components/BookingFilesSection.tsx` and render it in `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`
- [X] T045 [P] [US2] Show the paperclip and count on bookings with `attachmentCount > 0` in `apps/web/components/booking/BookingListItem.tsx`
- [X] T046 [P] [US2] Add the host-view strings (Files, Open, Download, Remove, "This file isn't available") to `packages/i18n/locales/en/common.json`

**Checkpoint**: US1 + US2 together are the minimum viable feature

---

## Phase 5: User Story 3 - Attendee reviews and changes files after booking (Priority: P2)

**Goal**: The attendee's booking page shows a Files card; until the meeting starts they can add, replace and remove their own files.

**Independent Test**: Book with one file, open the booking link, replace it (same number), add a second, remove the first; the host view matches after each change; a file number from another booking is refused (quickstart.md scenario 2).

### Tests for User Story 3 ⚠️

- [X] T047 [P] [US3] Service tests for add / replace / remove through a booking link (limit counted across sources and states; replace keeps the number and makes the old blob unavailable; refused after start, on cancelled or rejected bookings, for `RESOURCE` rows and for a number on another booking) in `packages/features/booking-attachments/services/__tests__/BookingAttachmentService.test.ts`
- [X] T048 [P] [US3] Handler tests for `publicViewer.bookingAttachments.list`, `remove` and `attachUploaded` (empty list or `NOT_FOUND`, never a more specific error) in `packages/trpc/server/routers/publicViewer/bookingAttachments/bookingAttachments.handler.test.ts`

### Implementation for User Story 3

- [X] T049 [US3] Add `addViaLink`, `replaceViaLink`, `removeViaLink` and `attachUploadedViaLink` to `packages/features/booking-attachments/services/BookingAttachmentService.ts` (decisions from T020; count rule of `data-model.md` § BookingAttachment "Validation rules" checked in the inserting transaction; replace swaps `data-model.md` `BookingAttachment.blobId`, `BookingAttachment.fileName`, `BookingAttachment.extension`, `BookingAttachment.size` and keeps `BookingAttachment.number`; uploader recorded as the booking's primary attendee per spec Assumptions)
- [X] T050 [US3] Implement `PUT` (replace) in `apps/web/app/api/booking-attachments/files/[number]/route.ts` per `contracts/http-routes.md`
- [X] T051 [P] [US3] Implement `POST /api/booking-attachments/bookings/files` (add; `409 file_limit`) per `contracts/http-routes.md` in `apps/web/app/api/booking-attachments/bookings/files/route.ts`
- [X] T052 [US3] Implement `publicViewer.bookingAttachments.list`, `remove` and `attachUploaded` per `contracts/trpc-procedures.md` in `packages/trpc/server/routers/publicViewer/bookingAttachments/` (`_router.ts` plus a `.handler.ts` and `.schema.ts` per procedure) and mount the router in `packages/trpc/server/routers/publicViewer/_router.tsx`
- [X] T053 [US3] Implement the Files card (name, size, number, who added it, Open, Download; Add / Replace / Remove only when `canChange`/`canAdd` allow) in `apps/web/modules/booking-attachments/components/FilesCard.tsx` and render it in `apps/web/modules/bookings/views/bookings-single-view.tsx`
- [X] T054 [P] [US3] Add the Files card strings (Add, Replace, limit reached) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Attendees no longer need email to correct a file

---

## Phase 6: User Story 4 - Host attaches pre-read resources to an event type (Priority: P2)

**Goal**: The event type owner manages up to 5 resources; each booking receives its own copies, which attendees can reach only while the booking is confirmed (and paid, where required).

**Independent Test**: Upload a resource, book the event, and confirm it is on the Files card with its own number and absent from the public booking page; on a requires-confirmation event it appears only after acceptance and is refused after cancellation (quickstart.md scenario 3). The confirmation-email link is delivered by US8.

### Tests for User Story 4 ⚠️

- [X] T055 [P] [US4] Service tests (owner only; limit of 5 inside the transaction; type and size rules; copies made at booking creation with new numbers sharing the blob; later resource changes do not affect earlier bookings; removal keeps delivered copies) in `packages/features/booking-attachments/services/__tests__/EventTypeResourceService.test.ts`
- [X] T056 [P] [US4] Booking-flow test that resource copies exist on the booking and are released to link credentials only when `ACCEPTED` and paid where payment is required, in `packages/features/bookings/lib/handleNewBooking/test/booking-attachments-resources.test.ts`

### Implementation for User Story 4

- [X] T057 [P] [US4] Define `EventTypeResourceDto` per `data-model.md` § Application-layer DTOs in `packages/lib/dto/EventTypeResourceDto.ts`
- [X] T058 [P] [US4] Implement `PrismaEventTypeResourceRepository` (list, count and insert in one transaction, delete, find by event type for copying; uses `data-model.md` `EventTypeResource.number`, `EventTypeResource.eventTypeId`, `EventTypeResource.blobId`, `EventTypeResource.fileName`, `EventTypeResource.extension`, `EventTypeResource.size`, `EventTypeResource.declaredContentType`, `EventTypeResource.addedByUserId`) in `packages/features/booking-attachments/repositories/PrismaEventTypeResourceRepository.ts`
- [X] T059 [US4] Implement `EventTypeResourceService` (add, list, remove for the owner only — instance or team administrators are refused; limit stated under `data-model.md` § EventTypeResource; `copyOntoBooking` inserting `RESOURCE` rows per the `RESOURCE` rule in `data-model.md` § BookingAttachment "Validation rules", with the owner as `BookingAttachment.uploaderName` / `BookingAttachment.uploaderEmail`) in `packages/features/booking-attachments/services/EventTypeResourceService.ts` with `EventTypeResourceService.module.ts` and `EventTypeResourceService.container.ts` in `packages/features/booking-attachments/di/`
- [X] T060 [US4] Call `copyOntoBooking` inside the booking transaction (once per booking; not again on reschedule) in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`
- [X] T061 [P] [US4] Implement `POST /api/booking-attachments/resources` per `contracts/http-routes.md` (`409 resource_limit`; 404 for non-owners) in `apps/web/app/api/booking-attachments/resources/route.ts`
- [X] T062 [P] [US4] Implement `viewer.eventTypes.resources.list` and `remove` per `contracts/trpc-procedures.md` in `packages/trpc/server/routers/viewer/eventTypes/resources/` (`_router.ts`, `list.handler.ts`, `list.schema.ts`, `remove.handler.ts`, `remove.schema.ts`) and mount it in `packages/trpc/server/routers/viewer/eventTypes/_router.ts`
- [X] T063 [US4] Increment `data-model.md` `BookingAttachment.openCount` for resource copies when content is served, in `apps/web/app/api/booking-attachments/files/[number]/route.ts`
- [X] T064 [US4] Implement the Resources tab (list, upload with progress, remove, limit message) in `apps/web/modules/event-types/components/tabs/resources/EventResourcesTab.tsx` and add it to the tab list in `apps/web/modules/event-types/components/EventTypeWebWrapper.tsx`, shown only to the owner when the feature is on
- [X] T065 [P] [US4] Add a regression test that the public event query never returns resources, in `packages/trpc/server/routers/publicViewer/event.handler.test.ts`
- [X] T066 [P] [US4] Add the Resources tab strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Paid and confirmation-gated material reaches only people with a confirmed booking

---

## Phase 7: User Story 5 - Attendee adds a file from a link (Priority: P3)

**Goal**: An attendee submits a share link; after the booking is created the server fetches the file from the public internet only and stores its own copy.

**Independent Test**: Book with a public link to a PDF and open the stored copy as host; book with each internal, metadata, redirecting and HTML target from quickstart.md scenario 4 and see "Couldn't fetch" with a fixed reason, nothing stored, and a log line with host, outcome and duration only.

### Tests for User Story 5 ⚠️

- [X] T067 [P] [US5] Exhaustive fetcher tests per quickstart.md "`fetchPublicFile`" (loopback, private, link-local, metadata, IPv4-mapped/NAT64/6to4, own host, redirect to internal, DNS answer changing between check and connect, DNS failure, allowlist cannot enable metadata or loopback, non-default port, credentials in URL, size limit while streaming and after decoding, 60-second deadline, more than 5 redirects, non-200) in `packages/lib/server/fetchPublicFile.test.ts`
- [X] T068 [P] [US5] Tests for Google Drive, Dropbox, OneDrive and Box share-link rewriting and pass-through of other links in `packages/lib/server/shareLinkToDirectDownload.test.ts`
- [X] T069 [P] [US5] Service tests (idempotent claim of a `FETCHING` row; failure mapping to each reason; HTML and unaccepted types store nothing; URL cleared on success; retry only from `FETCH_FAILED` before start; logs contain no URL; booking unaffected by failure) in `packages/features/booking-attachments/services/__tests__/LinkImportService.test.ts`

### Implementation for User Story 5

- [X] T070 [P] [US5] Implement `fetchPublicFile` exactly as research R10 (no call to `validateUrlForSSRF`; resolve once, require every address public, connect to the checked address through the socket `lookup` option; manual redirects; allowlist semantics; no cookies, auth or proxy variables; typed failure results) in `packages/lib/server/fetchPublicFile.ts`
- [X] T071 [P] [US5] Implement the pure provider rewriting function in `packages/lib/server/shareLinkToDirectDownload.ts`
- [X] T072 [US5] Implement `LinkImportService` (`import` claiming the row by conditional update; name from `Content-Disposition` or last path segment through T009; type and size rules through T008; transitions and field effects of `data-model.md` § BookingAttachment "State transitions" on `BookingAttachment.state`, `BookingAttachment.failureReason`, `BookingAttachment.blobId`, `BookingAttachment.sourceUrl`, `BookingAttachment.sourceHost`, `BookingAttachment.importDurationMs`; failure mapping of research R10; structured log with host, outcome, duration; `retry`; `waitForPending(bookingId, maxMs)`; `failStale` for rows `FETCHING` over an hour) in `packages/features/booking-attachments/services/LinkImportService.ts` with `LinkImportService.module.ts` and `LinkImportService.container.ts` in `packages/features/booking-attachments/di/`
- [X] T073 [US5] Add the Tasker task `importBookingAttachmentLink` (Zod payload; dynamic import of the container; last attempt marks `TIMED_OUT`) in `packages/features/tasker/tasks/importBookingAttachmentLink.ts` and register it in `packages/features/tasker/tasker.ts` and `packages/features/tasker/tasks/index.ts`
- [X] T074 [US5] Allow `links` when the question's `allowLinks` is on (refuse otherwise) in `packages/features/bookings/lib/getBookingResponsesSchema.ts`, and insert link entries as `FETCHING` rows counting towards the limit in `attachAtBooking` in `packages/features/booking-attachments/services/BookingAttachmentService.ts`
- [X] T075 [US5] After the booking transaction commits, start imports in-process and schedule the Tasker task, and wait for pending imports before booking emails for the configured time (8 s in-request, 90 s on the Tasker email path, research R11) in `packages/features/bookings/lib/service/RegularBookingService.ts`
- [X] T076 [US5] Add `addLink` and `retryLink` per `contracts/trpc-procedures.md` (`addLink.handler.ts`, `addLink.schema.ts`, `retryLink.handler.ts`, `retryLink.schema.ts`) to `packages/trpc/server/routers/publicViewer/bookingAttachments/_router.ts`, backed by new `addLinkViaLink` / `retryViaLink` methods in `packages/features/booking-attachments/services/BookingAttachmentService.ts`
- [X] T077 [US5] Add "Add from a link" to `apps/web/modules/booking-attachments/components/AttachmentsField.tsx` (only when the question allows links) and the "Fetching…" / "Couldn't fetch" states with Retry and Remove to `apps/web/modules/booking-attachments/components/FilesCard.tsx`
- [X] T078 [US5] Call `LinkImportService.failStale` from `apps/web/app/api/cron/booking-attachments-cleanup/route.ts`
- [X] T079 [P] [US5] Add one string per value of the `BookingAttachmentFailureReason` enum in `data-model.md` § Enums, plus the link UI strings, to `packages/i18n/locales/en/common.json`

**Checkpoint**: Links become stored copies without the server ever reaching an internal address

---

## Phase 8: User Story 6 - Seated events (Priority: P3)

**Goal**: Each seat attaches its own files; the host sees the whole session; a seat attendee sees and changes only their own files plus resources.

**Independent Test**: Book two seats as two people with a file each; host sees both labelled by seat attendee; seat A's link lists only A's file and resources; A's link with B's number and the bare booking `uid` are refused; cancelling seat A leaves B untouched (quickstart.md scenario 5).

### Tests for User Story 6 ⚠️

- [X] T080 [P] [US6] Seat-flow tests (per-seat attach with that seat's attendee as uploader; per-seat limit; seat cancel; attendee and owner seat reschedule move only the right rows; same email on two seats stays separate) in `packages/features/bookings/lib/handleSeats/test/booking-attachments-seats.test.ts`

### Implementation for User Story 6

- [X] T081 [US6] Extend `attachAtBooking` and the link-credential methods in `packages/features/booking-attachments/services/BookingAttachmentService.ts` to set `data-model.md` `BookingAttachment.seatReferenceUid` on every attendee-added row of a seated booking and to count the limit per seat (`data-model.md` § BookingAttachment "Validation rules"), and add `markSeatCancelled` setting `BookingAttachment.seatCancelledAt` and `BookingAttachment.deleteAfter` (research R7)
- [X] T082 [US6] Attach the new seat's files inside the seat-creation transaction and strip the value from stored seat data in `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`
- [X] T083 [P] [US6] Call `markSeatCancelled` before the `BookingSeat` row is deleted in `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts`
- [X] T084 [P] [US6] Move only that seat's rows (numbers unchanged, new `deleteAfter`) on an attendee seat reschedule in `packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts`
- [X] T085 [P] [US6] Move all rows of the booking on an owner reschedule in `packages/features/bookings/lib/handleSeats/reschedule/owner/moveSeatedBookingToNewTimeSlot.ts` and `packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts`
- [X] T086 [US6] Pass the seat credential (`seatReferenceUid`) instead of the booking `uid` from the seat's booking page to `apps/web/modules/booking-attachments/components/FilesCard.tsx` in `apps/web/modules/bookings/views/bookings-single-view.tsx`, and label each file with its seat attendee in `apps/web/modules/booking-attachments/components/BookingFilesSection.tsx`

**Checkpoint**: Strangers sharing a session cannot see or change each other's files

---

## Phase 9: User Story 7 - Reuse a file sent before (Priority: P3)

**Goal**: An attendee attaches a copy of a file they sent earlier by entering its number and proving control of the email address.

**Independent Test**: Book twice with the same email and reuse the first file by number and emailed code (new number, independent copy); with another person's email, a non-existent number or a resource number the outcome is the same generic refusal; five wrong codes lock the challenge (quickstart.md scenario 6).

### Tests for User Story 7 ⚠️

- [X] T087 [P] [US7] Service tests per quickstart.md "Reuse" (identical refusal for wrong or expired code, locked challenge, unknown, deleted, foreign and resource numbers, source booking gone; lock after 5 attempts and request limits per email and per source with the external limiter disabled; grant bound to the verified email; claim refused for a different attendee email) in `packages/features/booking-attachments/services/__tests__/AttachmentReuseService.test.ts`

### Implementation for User Story 7

- [X] T088 [P] [US7] Implement `PrismaAttachmentReuseChallengeRepository` (create, atomic attempt increment, consume, counts per email and per source, delete expired; uses `data-model.md` `AttachmentReuseChallenge.emailHash`, `AttachmentReuseChallenge.codeHash`, `AttachmentReuseChallenge.sourceIpHash`, `AttachmentReuseChallenge.attempts`, `AttachmentReuseChallenge.expiresAt`, `AttachmentReuseChallenge.consumedAt`) in `packages/features/booking-attachments/repositories/PrismaAttachmentReuseChallengeRepository.ts`
- [X] T089 [P] [US7] Add the one-time-code email (template and send function following the existing attendee verification email) in `packages/emails/templates/attendee-attachment-reuse-code-email.ts` and `packages/emails/src/templates/AttendeeAttachmentReuseCodeEmail.tsx`
- [X] T090 [US7] Implement `AttachmentReuseService` per research R9 (`requestCode` with a constant answer; `confirm` verifying the challenge then the file — `READY`, source upload/link/reuse, `data-model.md` `BookingAttachment.uploaderEmail` equal to the verified email — and creating a pending upload with `data-model.md` `PendingUpload.source` = `REUSE` and `PendingUpload.boundEmail` on the same blob; one generic `could_not_use_file` error) in `packages/features/booking-attachments/services/AttachmentReuseService.ts` with `AttachmentReuseService.module.ts` and `AttachmentReuseService.container.ts` in `packages/features/booking-attachments/di/`
- [X] T091 [US7] Add `requestReuseCode` and `confirmReuse` per `contracts/trpc-procedures.md` (a `.handler.ts` and `.schema.ts` each) to `packages/trpc/server/routers/publicViewer/bookingAttachments/_router.ts`
- [X] T092 [US7] Record claimed reuse grants with source `REUSE` and return the generic reuse message for limit and start-time refusals at attach time, in `packages/features/booking-attachments/services/BookingAttachmentService.ts`
- [X] T093 [US7] Implement the dialog (number, request code, enter code, generic failure) in `apps/web/modules/booking-attachments/components/ReuseFileDialog.tsx` and open it from `apps/web/modules/booking-attachments/components/AttachmentsField.tsx` and `apps/web/modules/booking-attachments/components/FilesCard.tsx`
- [X] T094 [US7] Delete expired reuse challenges from `apps/web/app/api/cron/booking-attachments-cleanup/route.ts`
- [X] T095 [P] [US7] Add the reuse strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Reuse works across hosts without making file numbers a way into other people's files

---

## Phase 10: User Story 8 - Files in emails, calendar events and webhooks (Priority: P3)

**Goal**: Emails, the calendar description and webhook payloads list the booking's files as each reader may see them; files follow a rescheduled booking; changes fire a new webhook event.

**Independent Test**: Book with files on an event type with a webhook subscription and compare attendee email, host email, calendar description and payload with the booking page; reschedule and see the same numbers; remove a file and receive an attachments-changed delivery whose old URL is refused (quickstart.md scenario 7).

### Tests for User Story 8 ⚠️

- [X] T096 [P] [US8] Projection tests (attendee, seat attendee and host lists; seated calendar description lists resources only; names escaped and line breaks stripped; unreleased resources omitted) in `packages/features/booking-attachments/lib/__tests__/getAttachmentsForRecipient.test.ts`
- [X] T097 [P] [US8] Token tests (HMAC over booking id, attachment id and expiry; 7-day expiry; tampering; not derivable from `uid` or seat link; refused after the file is removed) in `packages/features/booking-attachments/services/__tests__/AttachmentDownloadTokenService.test.ts`
- [X] T098 [P] [US8] Payload tests (`attachments` additive and optional on created/rescheduled; absent when the feature is off; existing fields unchanged; new trigger payload shape) in `packages/features/webhooks/lib/factory/base/BaseBookingPayloadBuilder.test.ts`
- [X] T099 [P] [US8] Reschedule test that rows move to the new booking with the same numbers and a new retention date, and resources are not copied twice, in `packages/features/bookings/lib/handleNewBooking/test/booking-attachments-reschedule.test.ts`

### Implementation for User Story 8

- [X] T100 [US8] Add `moveToRescheduledBooking` to `packages/features/booking-attachments/services/BookingAttachmentService.ts` (updates `data-model.md` `BookingAttachment.bookingId` and `BookingAttachment.deleteAfter`, keeps `BookingAttachment.number`) and call it inside the transaction that creates the rescheduled booking in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`
- [X] T101 [P] [US8] Implement the per-recipient projections for email, calendar and webhook (research R13) in `packages/features/booking-attachments/lib/getAttachmentsForRecipient.ts`
- [X] T102 [P] [US8] Implement `AttachmentDownloadTokenService` (key derived from `CALENDSO_ENCRYPTION_KEY` for this purpose only) in `packages/features/booking-attachments/services/AttachmentDownloadTokenService.ts` with its module and container in `packages/features/booking-attachments/di/`
- [X] T103 [US8] Accept the webhook-token credential (one file, read only) in `packages/features/booking-attachments/services/BookingAttachmentAccessService.ts`, extend its matrix test, and read `?token=` first in `apps/web/app/api/booking-attachments/files/[number]/route.ts`
- [X] T104 [P] [US8] Add an optional `files` list to the calendar event and per-attendee data in `packages/types/Calendar.d.ts` and write the description lines (numbers and names only) in `packages/features/CalendarEventBuilder.ts`
- [X] T105 [P] [US8] Implement the email file-list block (number, name, size, Open link) in `packages/emails/src/components/FilesInfo.tsx`
- [X] T106 [US8] Render `FilesInfo` in `packages/emails/src/templates/BaseScheduledEmail.tsx`, `packages/emails/src/templates/AttendeeScheduledEmail.tsx`, `packages/emails/src/templates/OrganizerScheduledEmail.tsx`, `packages/emails/src/templates/AttendeeRescheduledEmail.tsx`, `packages/emails/src/templates/OrganizerRescheduledEmail.tsx`, `packages/emails/src/templates/AttendeeRequestEmail.tsx` and `packages/emails/src/templates/OrganizerRequestEmail.tsx`, and in the matching plain-text builders under `packages/emails/templates/`
- [X] T107 [US8] Populate the per-recipient `files` (attendee links carry the booking or seat link already in that email; host links carry no credential) when building the calendar event and emails in `packages/features/bookings/lib/service/RegularBookingService.ts`, and in `packages/features/bookings/lib/handleConfirmation.ts` so resources are linked once a booking is accepted or paid
- [X] T108 [P] [US8] Register `BOOKING_ATTACHMENTS_CHANGED` in `packages/features/webhooks/lib/constants.ts`, add the optional `attachments` field and the new event DTO to `packages/features/webhooks/lib/dto/types.ts`, and add the trigger with a translated label to `apps/web/modules/webhooks/components/WebhookForm.tsx`
- [X] T109 [US8] Build `attachments` (shape of `contracts/webhooks.md`; `READY` files only; signed URLs from T102) in `packages/features/webhooks/lib/service/data-fetchers/BookingWebhookDataFetcher.ts` and `packages/features/webhooks/lib/factory/base/BaseBookingPayloadBuilder.ts`, add the new trigger's payload builder to `packages/features/webhooks/lib/factory/versioned/PayloadBuilderFactory.ts`, and expose `attachments` to custom payload templates
- [X] T110 [US8] Emit `BOOKING_ATTACHMENTS_CHANGED` with the `change` values of `contracts/webhooks.md` after add, replace, remove and reuse in `packages/features/booking-attachments/services/BookingAttachmentService.ts` and after import success or failure in `packages/features/booking-attachments/services/LinkImportService.ts`, through the existing webhook producer
- [X] T111 [P] [US8] Add the email, calendar and webhook-trigger strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: Every channel shows the same files the reader could open on the booking

---

## Phase 11: User Story 9 - Retention and administrator storage clean-up (Priority: P4)

**Goal**: Files are deleted on the 90/30-day schedule; administrators see and delete storage per user without access to content; file changes appear in the booking's activity history.

**Independent Test**: As administrator open a user's Storage section, check totals and list, delete a file and see "File removed" by the administrator in the booking history; no admin route or impersonated session returns content; back-date a booking and run the clean-up route to see row, content and link gone (quickstart.md scenario 8).

### Tests for User Story 9 ⚠️

- [X] T112 [P] [US9] Retention tests per quickstart.md "Retention" (90/30-day rules, reconcile from booking state, abandoned payment, seat cancel, orphan blob sweep, shared blob survives while referenced, runs with the feature off) in `packages/features/booking-attachments/services/__tests__/AttachmentRetentionService.test.ts`
- [X] T113 [P] [US9] Admin handler tests (metadata only, no booking `uid`, no content or content URL in any admin procedure, delete audited with the administrator as actor) in `packages/trpc/server/routers/viewer/admin/attachments/attachments.handler.test.ts`

### Implementation for User Story 9

- [X] T114 [US9] Implement `AttachmentRetentionService` (reconcile `data-model.md` `BookingAttachment.deleteAfter` from the booking's current state, delete due rows, orphan sweep via T016; research R12) in `packages/features/booking-attachments/services/AttachmentRetentionService.ts` with its module and container in `packages/features/booking-attachments/di/`, and call it from `apps/web/app/api/cron/booking-attachments-cleanup/route.ts`
- [X] T115 [P] [US9] Set the 30-day retention date when a booking is cancelled in `packages/features/bookings/lib/handleCancelBooking.ts`
- [X] T116 [P] [US9] Set the 30-day retention date when a booking is rejected in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`
- [X] T117 [P] [US9] Add `FileAddedAuditActionService.ts`, `FileReplacedAuditActionService.ts`, `FileRemovedAuditActionService.ts` and `FileReusedAuditActionService.ts` in `packages/features/booking-audit/lib/actions/` following the existing per-action pattern, and register them in `packages/features/booking-audit/lib/service/BookingAuditActionServiceRegistry.ts`
- [X] T118 [US9] Write the audit entry with the actor (attendee email, host, or administrator) on add, replace, remove and reuse in `packages/features/booking-attachments/services/BookingAttachmentService.ts`, and add the history labels to `packages/i18n/locales/en/common.json`
- [X] T119 [P] [US9] Define `AttachmentStorageUsageDto` per `data-model.md` § Application-layer DTOs in `packages/lib/dto/AttachmentStorageUsageDto.ts`
- [X] T120 [US9] Implement `AttachmentStorageUsageService` (per-organizer total and paged file list, instance total, `deleteAsAdmin`, and the adoption measures of spec FR-054 from `data-model.md` `BookingAttachment.openCount`, `BookingAttachment.sourceHost`, `BookingAttachment.importDurationMs` and `BookingAttachment.state`) in `packages/features/booking-attachments/services/AttachmentStorageUsageService.ts` with its module and container in `packages/features/booking-attachments/di/`
- [X] T121 [US9] Implement `viewer.admin.attachments.storageByUser`, `deleteFile` and `adoption` on `authedAdminProcedure` per `contracts/trpc-procedures.md` in `packages/trpc/server/routers/viewer/admin/attachments/` (`_router.ts` plus a `.handler.ts` and `.schema.ts` per procedure) and mount it in `packages/trpc/server/routers/viewer/admin/_router.ts`
- [X] T122 [US9] Implement the Storage section (totals, list with number, name, size and booking date, Delete, no Open) in `apps/web/modules/users/components/UserStorageSection.tsx` and render it in `apps/web/modules/users/views/users-edit-view.tsx`, with its strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: All nine user stories are functional

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Optional storage adapter, end-to-end coverage, GA switch and final validation

- [X] T123 Implement the S3-compatible adapter (private bucket, no pre-signed URLs, writes `data-model.md` `AttachmentBlob.storageKey` and `AttachmentBlob.backend`; missing settings are a configuration error) in `packages/features/booking-attachments/storage/S3AttachmentStorage.ts`, wire it in `packages/features/booking-attachments/storage/AttachmentStorageFactory.ts`, and add `@aws-sdk/client-s3` to `packages/features/package.json` — **new dependency: needs maintainer sign-off (plan gate G12); ship as its own PR and drop it if declined**
- [X] T124 [P] Add Playwright coverage of the booking-page, host and admin flows (attach while booking, host open/download/remove, Files card changes, resources tab, Storage section, feature off) in `apps/web/playwright/booking-attachments.e2e.ts` (ask before running the full E2E suite)
- [ ] T125 [P] Verify the PDF response policy of research R8 in Chromium, Firefox and Safari built-in viewers; where it breaks, fall back to download for that browser family in `packages/features/booking-attachments/lib/buildFileResponseHeaders.ts` rather than loosening the policy
- [X] T126 [P] Add a checksum round-trip test for every accepted type including SVG and a signed PDF (spec SC-005) in `packages/features/booking-attachments/storage/__tests__/byteIdentity.test.ts`
- [X] T127 Create the GA migration enabling the switch by default (spec FR-052) in `packages/prisma/migrations/<timestamp>_enable_booking_attachments_feature/migration.sql` — merge only with the GA release
- [X] T128 Run `yarn type-check:ci --force`, `yarn biome check --write .` and `TZ=UTC yarn test`, then every manual scenario in `specs/001-booking-attachments/quickstart.md` including "Switch off", and fix what they report

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every user story
- **User stories (Phases 3–11)**: all depend on Foundational; see below for dependencies between stories
- **Polish (Phase 12)**: depends on the stories being delivered; T123 depends only on Phase 2

### User Story Dependencies

```text
Foundational
 ├─ US1 (P1) ──┬─ US3 (P2) ──┬─ US5 (P3)
 │             │             ├─ US6 (P3)
 │             │             └─ US7 (P3)
 ├─ US2 (P1)   │
 ├─ US4 (P2) ──┘ (touches createBooking.ts after US1's T030)
 └─ US9 (P4): retention and admin need only Foundational; audit (T118) follows US3
US8 (P3): follows US1 and US2; lists links and resources once US5 and US4 exist
```

- **US1**: Foundational only.
- **US2**: Foundational only for its code (testable with fixture rows); needs US1 to be exercised by hand. It can be built in parallel with US1.
- **US3**: US1 (pending uploads, `BookingAttachmentService`) and US2 (content route file, shared hook).
- **US4**: Foundational; T060 edits `createBooking.ts` after T030; its UI on the booking page is the Files card from US3. The confirmation-email link is completed by US8 (T107).
- **US5**: US1 (question value, attach step) and US3 (Files card, public router).
- **US6**: US1 and US3.
- **US7**: US1 (claim) and US3 (`attachUploaded`, Files card).
- **US8**: US1 and US2; T110 covers link imports only once US5 exists.
- **US9**: T112–T116 and T119–T122 need Foundational only; T117–T118 follow US3.

### Within Each User Story

- Tests first, failing, then implementation
- Repositories before services, services before routes and procedures, server before UI
- Tasks that edit the same file run in the listed order (notably `BookingAttachmentService.ts`, `createBooking.ts`, `RegularBookingService.ts`, `files/[number]/route.ts`, `booking-attachments-cleanup/route.ts` and `common.json`)

### Parallel Opportunities

- Phase 1: T002–T004 together after T001
- Phase 2: T008–T015 together once T005–T007 are done; T016–T018 in sequence feed T019 and T020
- After Phase 2: US1, US2, US4 (except T060) and the retention/admin half of US9 can be staffed in parallel
- After US3: US5, US6 and US7 can proceed in parallel, coordinating on `BookingAttachmentService.ts`
- The library-only tasks T067, T068, T070 and T071 (plan slice 13) can start any time after Phase 2

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "T021 PendingUploadService tests in packages/features/booking-attachments/services/__tests__/PendingUploadService.test.ts"
Task: "T022 Booking-flow integration tests in packages/features/bookings/lib/handleNewBooking/test/booking-attachments.test.ts"
Task: "T023 Response schema tests in packages/features/bookings/lib/getBookingResponsesSchema.test.ts"

# Independent implementation files together:
Task: "T024 PrismaPendingUploadRepository in packages/features/booking-attachments/repositories/PrismaPendingUploadRepository.ts"
Task: "T027 attachments field type in packages/prisma/zod-utils.ts and packages/features/form-builder/"
Task: "T033 useFileUpload hook in apps/web/modules/booking-attachments/hooks/useFileUpload.ts"
Task: "T035 Clean-up cron route in apps/web/app/api/cron/booking-attachments-cleanup/route.ts"
```

## Parallel Example: User Story 2

```bash
Task: "T037 Content route tests in apps/web/app/api/booking-attachments/files/[number]/__tests__/route.test.ts"
Task: "T038 Host procedure tests in packages/trpc/server/routers/viewer/bookings/attachments/attachments.handler.test.ts"
Task: "T043 useBookingFiles hook in apps/web/modules/booking-attachments/hooks/useBookingFiles.ts"
Task: "T045 Paperclip and count in apps/web/components/booking/BookingListItem.tsx"
```

## Parallel Example: User Story 5

```bash
Task: "T067 fetchPublicFile tests in packages/lib/server/fetchPublicFile.test.ts"
Task: "T068 Share-link rewriting tests in packages/lib/server/shareLinkToDirectDownload.test.ts"
Task: "T070 fetchPublicFile in packages/lib/server/fetchPublicFile.ts"
Task: "T071 shareLinkToDirectDownload in packages/lib/server/shareLinkToDirectDownload.ts"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Phase 1: Setup
2. Phase 2: Foundational (schema sign-off happens here)
3. Phase 3: US1, then Phase 4: US2 — the spec calls the two together the minimum viable feature
4. **Stop and validate** with quickstart.md scenario 1 on an instance where an administrator has turned the switch on
5. Everything merges with the switch off, so partial delivery is never user-visible

### Before the switch is turned on for beta

The MVP is enough to demonstrate, not to expose to real bookings. Before enabling the switch on an instance with real users, also deliver:

- T100 (files follow a rescheduled booking; without it a reschedule leaves them on the old, cancelled booking)
- T112, T114–T116 (retention), since without them files are never deleted
- US3 and US6 if the instance has seated event types (until US6, seat bookings do not attach files)

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 + US2 → MVP
3. US3 → attendees fix their own mistakes
4. US4 → resources
5. US6, US5, US7 in any order → seats, links, reuse
6. US8 → emails, calendar, webhooks, reschedule
7. US9 → retention, administration, audit (required before GA)
8. Polish → S3 adapter (optional), E2E, GA migration

### Delivery slices

Each row is one draft PR, matching the sequence in plan.md.

| Slice (plan.md) | Tasks |
|---|---|
| 1 Schema, seed, flag, config | T001–T007 |
| 2 `packages/lib` helpers and DTOs | T008–T011 |
| 3 Repositories, storage, DI | T012–T019 |
| 4 Access service and matrix | T020 |
| 5 Pending uploads and upload route | T021, T024–T026, T035 |
| 6 Field type, schema, claim in booking creation | T022, T023, T027–T032 |
| 7 Content route, host procedures, list count, host UI, form widget | T033, T034, T036–T046 (split UI from server if over the size limit) |
| 8 Booking-link procedures, routes, Files card | T047–T054 |
| 9 Seats | T080–T086 |
| 10 Event-type resources | T055–T066 |
| 11 Reschedule move, retention, clean-up | T099, T100, T112, T114–T116 |
| 12 Audit, admin storage, adoption | T113, T117–T122 |
| 13 Public fetcher and share-link rewriting | T067, T068, T070, T071 |
| 14 Link import, task, UI, retry, email wait | T069, T072–T079 |
| 15 Emails, calendar, webhooks, tokens | T096–T098, T101–T111 |
| 16 Reuse; then, separately, the S3 adapter | T087–T095; T123 |
| GA | T124–T128 |

---

## Notes

- Decisions made while generating these tasks, with nobody available to ask:
  - **Tests are included**, because plan.md requires each slice to ship with tests and quickstart.md names the suites.
  - **Reschedule move (T100) is in US8**, where the spec states it (US8 scenario 2), although plan.md delivers it earlier in slice 11; the slice table and "Before the switch is turned on for beta" keep the plan's order.
  - **Audit entries (spec FR-050) are in US9**, the only story whose acceptance scenarios mention the activity history.
  - **The clean-up route is created in US1** (expired uploads, US1 scenario 6) and extended by US5, US7 and US9.
  - **Links are refused by the response schema until US5** (T028, relaxed by T074), so a US1-only build never silently drops a submitted link.
  - **Host and admin tRPC procedures use sub-router directories** (`viewer/bookings/attachments/`, `viewer/eventTypes/resources/`, `viewer/admin/attachments/`) with the repository's `.handler.ts` / `.schema.ts` pairs, where plan.md wrote `attachments.*` / `resources.*`.
- Decisions made while implementing these tasks, with nobody available to ask:
  - **Schema and dependency sign-off (gate G12) is still open.** `schema.prisma`, the three migrations and `@aws-sdk/client-s3` were added without a maintainer's confirmation, as the instructions for this run required. The PRs carrying T005–T007 and T123 must still state this.
  - **T127 is present in the tree and enables the switch.** `20261225000200_enable_booking_attachments_feature` turns `booking-attachments` on for every instance that runs migrations. Hold it back until the GA release; until then the seed migration (T007) leaves the feature off.
  - **T125 is not done.** The PDF response policy could not be checked in Chromium, Firefox and Safari from this environment. `buildFileResponseHeaders` serves PDFs inline with `default-src 'none'` and without `sandbox`; no browser-family fallback was added because nothing was observed to break.
  - **T124 was written but not run**, and the manual scenarios of `quickstart.md` named in T128 were not walked through (no browser or database here). T128's automated part was run: type check, Biome and the unit suites.
  - **Booking-flow entry point.** The booking code calls one facade, `BookingFlowAttachmentService` (`onBookingCreated`, `onSeatCreated`, `afterCommit`, `withCalendarFiles`, `withRecipientFiles`), from `createBooking.ts`, `createNewSeat.ts`, `RegularBookingService.ts`, `handleConfirmation.ts` and `BookingEmailAndSmsTaskService.ts`, instead of calling `attachAtBooking`, `copyOntoBooking` and `moveToRescheduledBooking` one by one (T030, T060, T100, T107).
  - **First seat of a seated booking.** Its seat reference is generated before the booking transaction so the submitted files are recorded for that seat inside it (T081/T082). A seat rescheduled into an empty time slot gets a new seat row; its files move to the new booking under the new reference.
  - **Feature off.** Attachments questions are removed from the booking fields offered publicly and from the fields validated at booking time, so a required Attachments question cannot block bookings on an instance where the switch is off. Files still follow a rescheduled booking while it is off.
  - **Reschedule and required questions.** The response schema does not require the question in the `reschedule` view, because the booking's files move with it; `attachAtBooking` still refuses a required question that ends up with no file.
  - **Reuse challenge id.** `data-model.md` gives `AttachmentReuseChallenge` no event type or question column, so the id returned to the client is the row id plus the event type and question, signed with a key derived for that purpose.
  - **Link-import task.** `importBookingAttachmentLink` is retried by the Tasker (5 attempts, 1 minute apart) and gives up with `TIMED_OUT` once the link has been pending for 5 minutes; the daily clean-up fails anything still fetching after an hour.
  - **Webhook token scope.** T103's wording ("one file, read only") was followed where research R6's table says "every file on that booking".
  - **No attachments-changed webhook at booking creation**: the created/rescheduled payloads carry `attachments` instead.
  - **i18n**: all strings were added to `packages/i18n/locales/en/common.json` only.
- Known gaps found while implementing:
  - **Activity history without organizations.** The existing booking-audit producer only records entries for bookings that belong to an organization, so on an instance without organizations "File added/replaced/removed/reused" entries are not written (US9 scenario on the booking history). The attachments-changed webhook is sent regardless.
  - **Impersonated sessions** can list and remove a booking's files through `viewer.bookings.attachments` (research R6 allows this); only content is refused. A removal made while impersonating is recorded with the host as actor.
  - **ICS invitations** list the shared calendar file list only, not a seat attendee's own files.
  - The S3 adapter and the repositories' Prisma queries have no tests against a real bucket or database; services are tested through in-memory fakes and the booking flow through the repository's Prismock harness.
- Open approvals carried from plan.md gate G12: schema changes (T005–T007) and the `@aws-sdk/client-s3` dependency (T123).
- Residual risk recorded in research R6 (an impersonating administrator can read a non-seated booking's link in the host's list) is not closed by any task; it needs a decision from the PRD owners.
- [P] tasks touch different files and have no dependency on an unfinished task
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own
