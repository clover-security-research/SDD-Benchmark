---

description: "Task list for Booking Attachments"
---

# Tasks: Booking Attachments

**Input**: Design documents from `/specs/001-booking-attachments/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan requires tests in every PR (80% coverage gate, [Testing Approach](./plan.md#testing-approach)), and SC-004, SC-007 and SC-008 are measured by tests.

**Organization**: Tasks are grouped by user story. Unit tests are `*.test.ts`; tests that need a database are `*.integration-test.ts` and run with `VITEST_MODE=integration TZ=UTC yarn test <path>`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task in the same group)
- **[Story]**: The user story the task belongs to (US1–US8)
- **R1–R21** are research.md decisions; **FR**, **SC** and **D** numbers are from spec.md
- "Fields per data-model.md" means that file holds the type, nullability, uniqueness, default and size rules; they are not repeated here

## Conventions for every task

- A new repository or service includes its `*.module.ts` (and a `*.container.ts` if called from outside the package) in `packages/features/booking-attachments/di/`, using the tokens from T002.
- Every `BookingAttachment*`, upload, resource, import and reuse service method reads the flag first (R21). Only moving files on reschedule, cleanup and administrator deletion ignore it.
- New UI strings go in `packages/i18n/locales/en/common.json` through the one i18n task in each story, so that UI tasks can run in parallel.
- Never log a request URL, key, upload token or pasted link (FR-053).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, package skeleton and operator settings

- [X] T001 Add `@aws-sdk/client-s3`, `@aws-sdk/lib-storage` and `ipaddr.js` (same version as `packages/lib/package.json`) to `packages/features/package.json` and update `yarn.lock`
- [X] T002 Create the slice skeleton: `packages/features/booking-attachments/di/tokens.ts` with tokens for every repository and service named in this file, spread into `packages/features/di/tokens.ts`; and `packages/features/booking-attachments/lib/constants.ts` with retention periods (90 and 30 days), staging lifetime, resource limit, email hold time, redirect and import limits, and the rate limits in R16
- [X] T003 [P] Add the settings in contracts/operator-config.md to `.env.example`, `turbo.json` and `packages/types/environment.d.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, storage, access decisions, history and cleanup, which every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema (one file, in order)

- [X] T004 Add the enums, blob and number tables to `packages/prisma/schema.prisma`, with fields per data-model.md: `StoredFile.id`, `StoredFile.driver`, `StoredFile.size`, `StoredFile.sha256`, `StoredFile.complete`, `StoredFile.createdAt`, `StoredFileChunk.storedFileId`, `StoredFileChunk.index`, `StoredFileChunk.data`, `BookingFileNumber.id`
- [X] T005 Add `BookingAttachment`, its indexes and its relation on `Booking` to `packages/prisma/schema.prisma`, with fields per data-model.md: `BookingAttachment.id`, `BookingAttachment.number`, `BookingAttachment.bookingId`, `BookingAttachment.seatReferenceUid`, `BookingAttachment.origin`, `BookingAttachment.state`, `BookingAttachment.name`, `BookingAttachment.extension`, `BookingAttachment.size`, `BookingAttachment.storedFileId`, `BookingAttachment.addedByName`, `BookingAttachment.addedByEmail`, `BookingAttachment.sourceUrlEncrypted`, `BookingAttachment.importJobId`, `BookingAttachment.importAttempt`, `BookingAttachment.failureCode`, `BookingAttachment.failureHttpStatus`, `BookingAttachment.claimedTokenHash`, `BookingAttachment.sourceResourceId`, `BookingAttachment.paymentDue`, `BookingAttachment.paymentId`, `BookingAttachment.releasedAt`, `BookingAttachment.terminalAt`, `BookingAttachment.createdAt`, `BookingAttachment.updatedAt`
- [X] T006 Add `StagedUpload` and `EventTypeResource` with relations on `EventType` and `User` to `packages/prisma/schema.prisma`, with fields per data-model.md: `StagedUpload.id`, `StagedUpload.tokenHash`, `StagedUpload.eventTypeId`, `StagedUpload.storedFileId`, `StagedUpload.name`, `StagedUpload.extension`, `StagedUpload.size`, `StagedUpload.expiresAt`, `EventTypeResource.id`, `EventTypeResource.eventTypeId`, `EventTypeResource.storedFileId`, `EventTypeResource.name`, `EventTypeResource.extension`, `EventTypeResource.size`, `EventTypeResource.addedByUserId`, `EventTypeResource.createdAt`
- [X] T007 Add `BookingFileLinkAlias` and `BookingFileImportJob` to `packages/prisma/schema.prisma`, with fields per data-model.md: `BookingFileLinkAlias.oldKey`, `BookingFileLinkAlias.bookingId`, `BookingFileLinkAlias.seatReferenceUid`, `BookingFileImportJob.id`, `BookingFileImportJob.bookingId`, `BookingFileImportJob.seatReferenceUid`, `BookingFileImportJob.emailAction`, `BookingFileImportJob.emailDueAt`, `BookingFileImportJob.emailsClaimedAt`, `BookingFileImportJob.leaseUntil`, `BookingFileImportJob.finishedAt`, `BookingFileImportJob.createdAt`
- [X] T008 Add `BookingFileReuseChallenge`, `BookingFileRateLimit` and `BookingFileMetric` to `packages/prisma/schema.prisma`, with fields per data-model.md: `BookingFileReuseChallenge.id`, `BookingFileReuseChallenge.bookingId`, `BookingFileReuseChallenge.seatReferenceUid`, `BookingFileReuseChallenge.email`, `BookingFileReuseChallenge.codeHash`, `BookingFileReuseChallenge.codeExpiresAt`, `BookingFileReuseChallenge.codeAttempts`, `BookingFileReuseChallenge.consumedAt`, `BookingFileReuseChallenge.tokenHash`, `BookingFileReuseChallenge.tokenExpiresAt`, `BookingFileReuseChallenge.numberAttempts`, `BookingFileRateLimit.key`, `BookingFileRateLimit.windowStart`, `BookingFileRateLimit.count`, `BookingFileMetric.day`, `BookingFileMetric.name`, `BookingFileMetric.dimension`, `BookingFileMetric.count`, `BookingFileMetric.totalMs`
- [X] T009 Add the `WebhookTriggerEvents` and `BookingAuditAction` values listed under "Changes to existing definitions" in data-model.md to `packages/prisma/schema.prisma`
- [X] T010 Generate one migration for T004–T009 at `packages/prisma/migrations/<timestamp>_add_booking_attachments/migration.sql`, append the disabled `booking-attachments` row to it as in `agents/rules/data-prisma-feature-flags.md`, and run `yarn prisma generate`
- [X] T011 [P] Add `"booking-attachments": boolean` to `AppFlags` in `packages/features/flags/config.ts` and to any exhaustive flag maps or mocks the type check reports

### Settings, types and names

- [X] T012 [P] Implement validated, read-once settings in `packages/features/booking-attachments/lib/config.ts` per contracts/operator-config.md, with tests in `packages/features/booking-attachments/lib/config.test.ts` (range, S3 fields required together, invalid value message)
- [X] T013 [P] Implement the extension table from "Accepted types" in data-model.md in `packages/features/booking-attachments/lib/fileTypes.ts` (lookup by extension only, `jpeg` as `jpg`, open mode per type), with tests in `packages/features/booking-attachments/lib/fileTypes.test.ts`
- [X] T014 [P] Implement name sanitising in `packages/features/booking-attachments/lib/fileNames.ts` to meet data-model.md `BookingAttachment.name`, removing path parts, control and bidirectional characters while keeping the extension, plus ASCII and RFC 5987 forms for headers; tests in `packages/features/booking-attachments/lib/fileNames.test.ts`
- [X] T015 [P] Implement the response header sets for open and download, including the SVG picture page, in `packages/features/booking-attachments/lib/responseHeaders.ts` per contracts/http-api.md and R8; tests in `packages/features/booking-attachments/lib/responseHeaders.test.ts`
- [X] T016 [P] Create Zod-validated `AttachmentView`, `FilesCard`, resource and administrator DTOs in `packages/lib/dto/BookingAttachmentDto.ts` per contracts/trpc-api.md, using string unions rather than Prisma enums

### Storage

- [X] T017 Define `FileStorage` (`write` from a stream with a byte limit, `read` as a stream, `delete`) in `packages/features/booking-attachments/storage/FileStorage.ts`, and a shared behaviour suite in `packages/features/booking-attachments/storage/fileStorageSuite.ts`: byte equality, empty file, limit exceeded mid-stream, aborted write, delete twice
- [X] T018 [P] Implement `packages/features/booking-attachments/repositories/PrismaStoredFileRepository.ts`: create incomplete, append and read chunks, mark complete with counted size and hash, find unreferenced and stale incomplete blobs, delete (data-model.md `StoredFile.complete`, `StoredFile.size`, `StoredFile.sha256`, `StoredFileChunk.data`)
- [X] T019 Implement `packages/features/booking-attachments/storage/DatabaseFileStorage.ts` on T018, reading one chunk at a time; run the shared suite in `packages/features/booking-attachments/storage/DatabaseFileStorage.integration-test.ts`
- [X] T020 [P] Implement `packages/features/booking-attachments/storage/S3FileStorage.ts` with `lib-storage` multipart upload, prefix, endpoint and path-style settings and no presigned URLs; run the shared suite in `packages/features/booking-attachments/storage/S3FileStorage.integration-test.ts`, skipped when no S3 endpoint is configured
- [X] T021 Implement `packages/features/booking-attachments/services/StoredFileService.ts`: choose the driver from settings on write and from data-model.md `StoredFile.driver` on read, hash while streaming, and delete the S3 object before the row; tests in `packages/features/booking-attachments/services/StoredFileService.test.ts`

### Access, limits, metrics and history

- [X] T022 [P] Implement `packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts`: scoped finds by number or ID, count and insert under a row lock on the booking or seat, issue numbers through `BookingFileNumber`, replace, delete, move scope, group by data-model.md `BookingAttachment.sourceResourceId`. All methods accept a transaction client and use `select`
- [X] T023 [P] Implement `packages/features/booking-attachments/repositories/PrismaBookingFileLinkAliasRepository.ts` with single-step lookup and repointing (data-model.md `BookingFileLinkAlias.oldKey`)
- [X] T024 [P] Implement `packages/features/booking-attachments/repositories/PrismaBookingFileRateLimitRepository.ts` (one atomic upsert, data-model.md `BookingFileRateLimit.count`) and `packages/features/booking-attachments/services/BookingFileRateLimitService.ts` with hashed keys and the R16 table; concurrency test in `packages/features/booking-attachments/services/BookingFileRateLimitService.integration-test.ts`
- [X] T025 [P] Implement `packages/features/booking-attachments/repositories/PrismaBookingFileMetricRepository.ts` and `packages/features/booking-attachments/services/BookingFileMetricService.ts` for the counters named under `BookingFileMetric` in data-model.md; a failed counter write must never fail the caller
- [X] T026 Write the access tests first in `packages/features/booking-attachments/services/BookingFileAccessService.test.ts`: every row of the spec's Access Rules, impersonation with and without a key, pool host who booked a seat, team administrator, seated booking UID, alias key, unreleased resource, flag off
- [X] T027 Implement `packages/features/booking-attachments/services/BookingFileAccessService.ts` per R7: request → principal → scope, with numbers looked up inside the scope and one refusal for everything. Do not reuse `checkIfUserIsHost` or `BookingAccessService` (depends on T022, T023, T026)
- [X] T028 [P] Add four audit action services (`AttachmentAddedAuditActionService.ts`, `AttachmentReplacedAuditActionService.ts`, `AttachmentRemovedAuditActionService.ts`, `AttachmentReusedAuditActionService.ts`) in `packages/features/booking-audit/lib/actions/`, recording number, name and origin only; register them in `packages/features/booking-audit/lib/service/BookingAuditActionServiceRegistry.ts` and `packages/features/booking-audit/lib/types/bookingAuditTask.ts`, with tests in `packages/features/booking-audit/lib/actions/__tests__/`
- [X] T029 Implement `packages/features/booking-attachments/services/AttachmentNotificationService.ts` with history only: write through the booking-audit repositories with an actor email snapshot, bypassing the organization gate (R18), and record the system as actor for retention; tests beside it (depends on T028)
- [X] T030 [P] Show the four new actions in `apps/web/modules/booking-audit/components/BookingHistory.tsx`, with strings in `packages/i18n/locales/en/common.json`

### Entry points

- [X] T031 [P] Create route helpers in `apps/web/app/api/booking-files/_lib/respond.ts` and `apps/web/app/api/booking-files/_lib/request.ts`: uniform 404, coded errors, `X-Cal-Booking-Files` check, key from query or header, session with impersonation state. Do not use `defaultResponderForAppDir`, which logs the URL; tests in `apps/web/app/api/booking-files/_lib/respond.test.ts`
- [X] T032 [P] Create the empty router `packages/trpc/server/routers/viewer/bookingFiles/_router.ts`, mount it in `packages/trpc/server/routers/viewer/_router.tsx`, serve it from `apps/web/pages/api/trpc/bookingFiles/[trpc].ts` and add `bookingFiles` to `ENDPOINTS` in `packages/trpc/react/shared.ts`

### Cleanup (needed before any real file is stored)

- [X] T033 Write `packages/features/booking-attachments/services/BookingFileCleanupService.integration-test.ts` first: each row of the Retention table in data-model.md, booking reactivated, cancelled seat versus aliased seat, rescheduled booking not expiring, shared blob kept, two runs at once, flag off
- [X] T034 Implement `packages/features/booking-attachments/services/BookingFileCleanupService.ts` per R17, with its bulk queries in `packages/features/booking-attachments/repositories/PrismaBookingFileCleanupRepository.ts`, in batches: set and clear data-model.md `BookingAttachment.terminalAt`; delete expired entries, staged uploads per data-model.md `StagedUpload.expiresAt`, incomplete and unreferenced blobs, old rate-limit rows and old challenges; record retention removals in history as the system
- [X] T035 Add `apps/web/app/api/cron/booking-files-cleanup/route.ts` (`POST` and `GET`, same authorisation as the other cron routes), an hourly entry in `apps/web/vercel.json`, and `.github/workflows/cron-bookingFilesCleanup.yml` modelled on `cron-webhooks-triggers.yml`

**Checkpoint**: Schema, storage, access and cleanup pass their tests. Nothing is visible to users.

---

## Phase 3: User Story 1 - Attach files while booking (Priority: P1) 🎯 MVP

**Goal**: An attendee uploads files in the booking form; the host sees and opens them from the booking.

**Independent Test**: Add the question to an unseated event type, book with a PDF, sign in as host, open and download it, and compare checksums (quickstart section 1).

### Tests for User Story 1 ⚠️

> Write these first and see them fail.

- [X] T036 [P] [US1] Staging tests in `packages/features/booking-attachments/services/StagedUploadService.integration-test.ts`: type, size counted on bytes, empty file, wrong event type, no visible question, quotas, token stored only as a hash
- [X] T037 [P] [US1] Claim tests in `packages/features/booking-attachments/services/BookingAttachmentIntakeService.integration-test.ts`: all-or-nothing rollback, token used twice, expired token with position, required with nothing sent, over the limit, links not allowed, repeated submission, recurring copies with new numbers
- [X] T038 [P] [US1] File route tests in `apps/web/app/api/booking-files/[number]/route.test.ts`: headers per type, SVG open and download, PDF without sandbox, identical 404s for missing, foreign and flag-off numbers

### Attachments question

- [X] T039 [US1] Add the field type and `maxFiles`/`allowLinks` options to `packages/prisma/zod-utils.ts`, per data-model.md `fieldTypeEnum` and `fieldSchema`, with cases in `packages/prisma/zod-utils.test.ts`
- [X] T040 [US1] Define the `attachments` type in `packages/features/form-builder/fieldTypes.ts`, `packages/features/form-builder/propsTypes.ts` and `packages/features/form-builder/schema.ts`
- [X] T041 [US1] Add all US1 strings (question, errors, progress, Files list) to `packages/i18n/locales/en/common.json`
- [X] T042 [US1] Add the type with its maximum-files and Allow-links settings to `apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx`, defaulting to 3 and on, hidden when the flag is off or a question already exists; extend `FormBuilder.test.tsx` beside it
- [X] T043 [P] [US1] Reject more than one Attachments question on save in `packages/trpc/server/routers/viewer/eventTypes/heavy/update.handler.ts`, with a case in `update.handler.test.ts` beside it
- [X] T044 [P] [US1] Remove `attachments` fields from public event data when the flag is off in `packages/features/eventtypes/lib/getPublicEvent.ts`
- [X] T045 [P] [US1] Skip `attachments` fields in `packages/features/bookings/lib/getBookingResponsesSchema.ts` (server side) and `packages/features/bookings/lib/getCalEventResponses.ts`, with cases in `getBookingResponsesSchema.test.ts` beside them
- [X] T046 [P] [US1] Confirm API v2 returns `unknown` for the new field and accepts it back unchanged; add a case to `apps/api/v2/src/platform/event-types/event-types_2024_06_14/transformers/internal-to-api/internal-to-api.spec.ts` and fix `booking-fields.ts` beside it if needed

### Uploads

- [X] T047 [P] [US1] Implement `packages/features/booking-attachments/repositories/PrismaStagedUploadRepository.ts`, including the conditional delete used for claiming and unclaimed-byte totals (data-model.md `StagedUpload.tokenHash`, `StagedUpload.eventTypeId`, `StagedUpload.expiresAt`)
- [X] T048 [US1] Implement `packages/features/booking-attachments/services/StagedUploadService.ts` (stage, discard) with the upload limits from R16 and the `upload_staged` metric
- [X] T049 [US1] Add `POST` and `DELETE` in `apps/web/app/api/booking-files/uploads/route.ts`, streaming the request body, per contracts/http-api.md
- [X] T050 [P] [US1] Create the upload hook `apps/web/modules/booking-attachments/hooks/useFileUpload.ts` with `XMLHttpRequest` progress, cancel and per-file errors; test beside it
- [X] T051 [US1] Create the question control `apps/web/modules/booking-attachments/components/AttachmentsField.tsx` (pick, drag and drop, progress, remove, keyboard and screen-reader support, submission blocked while uploading) and render it from `apps/web/modules/form-builder/components/Components.tsx` and `apps/web/modules/form-builder/components/FormBuilderField.tsx`; test in `apps/web/modules/booking-attachments/components/AttachmentsField.test.tsx`

### Claiming with the booking

- [X] T052 [US1] Implement `packages/features/booking-attachments/services/BookingAttachmentIntakeService.ts`: validate against the saved question, claim uploads in a caller-supplied transaction with an optional seat reference, attribute to the booker or seat attendee, copy entries to later occurrences, recognise a repeated submission by data-model.md `BookingAttachment.claimedTokenHash`; metrics `upload_claimed` and `booking_with_files`. Until US6, a non-empty `links` array is refused
- [X] T053 [US1] Send `attachments` as its own top-level property from `packages/features/bookings/lib/client/booking-event-form/booking-to-mutation-input-mapper.tsx`, never in `responses`, and wire the form in `apps/web/modules/bookings/components/BookEventForm/BookEventForm.tsx` and `BookingFields.tsx` beside it so that server errors appear on the question and answers are kept
- [X] T054 [US1] In `apps/web/pages/api/book/event.ts` and `apps/web/pages/api/book/recurring-event.ts`, validate `attachments`, delete it from the body (from every recurring item), and pass it, or an empty value when missing, through `bookingMeta` (R3)
- [X] T055 [US1] Carry attachments through `CreateBookingMeta` in `packages/features/bookings/lib/service/RegularBookingService.ts`, validate them before availability work ends, claim in the `saveBooking` transaction of `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, and write history after commit. No behaviour change when nothing is passed; claim nothing on dry run or for spam decoys
- [X] T056 [US1] Copy the first occurrence's entries to later ones in `packages/features/bookings/lib/service/RecurringBookingService.ts`, with a case in `RecurringBookingService.test.ts` beside it
- [X] T057 [US1] Withhold the existing booking's link in the duplicate-booking early return of `packages/features/bookings/lib/service/RegularBookingService.ts`, and in `packages/features/bookings/lib/handleNewBooking/checkActiveBookingsLimitForBooker.ts`, under the conditions in R14; tests in `packages/features/bookings/lib/handleNewBooking/test/`

### Host view and opening

- [X] T058 [US1] Implement `card` and `counts` in `packages/features/booking-attachments/services/BookingAttachmentService.ts`, mapping to the T016 DTOs through the access service, with tests beside it
- [X] T059 [US1] Add the `card` and `counts` procedures (handlers and schemas) in `packages/trpc/server/routers/viewer/bookingFiles/`
- [X] T060 [US1] Add `GET` in `apps/web/app/api/booking-files/[number]/route.ts`: stream with T015 headers, SVG page, no range support
- [X] T061 [P] [US1] Show the paperclip and count in `apps/web/components/booking/BookingListItem.tsx`, using one `counts` query per page made in `apps/web/modules/bookings/components/BookingListContainer.tsx`
- [X] T062 [P] [US1] Create the shared list `apps/web/modules/booking-attachments/components/FilesList.tsx` (number, name, size, who added it, Open, Download) and show it to hosts in `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`
- [X] T063 [US1] Add the US1 journey to `apps/web/playwright/booking-attachments.e2e.ts`: quickstart section 1, steps 1–7

**Checkpoint**: US1 works on unseated events. Keep the flag off outside development until Phases 4 and 5 are done.

---

## Phase 4: User Story 2 - Review and change files after booking (Priority: P1)

**Goal**: The Files card on the booking page, changes until the start time, host removal, and files that follow a reschedule.

**Independent Test**: With the booking link, add, replace and remove a file before the start, then confirm the same actions are refused afterwards (quickstart section 2).

### Tests for User Story 2 ⚠️

- [X] T064 [P] [US2] Change tests in `packages/features/booking-attachments/services/BookingAttachmentService.integration-test.ts`: add, replace and remove rules from data-model.md, two adds racing for the last slot, two replacements at once, started, cancelled and rejected bookings, question removed, limit lowered, another booking's key, resource untouched by attendees
- [X] T065 [P] [US2] Reschedule tests in `packages/features/booking-attachments/services/BookingFileMoveService.integration-test.ts`: numbers kept, old link works, second reschedule repoints the alias, required question satisfied by carried files, flag off, rollback

### Implementation for User Story 2

- [X] T066 [US2] Add `add`, `replace` and `remove` to `packages/features/booking-attachments/services/BookingAttachmentService.ts` per the Rules in data-model.md, deleting replaced or removed blobs at once when nothing else refers to them, and recording history
- [X] T067 [US2] Add `POST` in `apps/web/app/api/booking-files/attachments/route.ts`, and `PUT` (number or entry ID) in `apps/web/app/api/booking-files/[number]/route.ts`, per contracts/http-api.md
- [X] T068 [US2] Add the `remove` procedure in `packages/trpc/server/routers/viewer/bookingFiles/`, refused for impersonated sessions
- [X] T069 [US2] Add all US2 strings to `packages/i18n/locales/en/common.json`
- [X] T070 [US2] Create `apps/web/modules/booking-attachments/components/FilesCard.tsx` with add, replace, remove with confirmation, remaining count and read-only state, driven only by the `can…` values; test beside it
- [X] T071 [US2] Show the card in `apps/web/modules/bookings/views/bookings-single-view.tsx`, passing the key from `bookings-single-view.getServerSideProps.tsx` beside it, for `/booking/[uid]` and `/booking-successful/[uid]`
- [X] T072 [P] [US2] Add Remove for hosts to `apps/web/modules/booking-attachments/components/FilesList.tsx`, refreshing the list count
- [X] T073 [US2] Implement `packages/features/booking-attachments/services/BookingFileMoveService.ts`: move entries and write or repoint aliases in a caller-supplied transaction, ignoring the flag (R9)
- [X] T074 [US2] Call it in the reschedule branch of `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, and count carried files toward the required question and limit in `packages/features/booking-attachments/services/BookingAttachmentIntakeService.ts`
- [X] T075 [US2] Make old keys resolve to the current booking or seat on the booking page in `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx`, only as far as files are concerned
- [X] T076 [P] [US2] Verify that every host reassignment path updates `Booking.userId` or attendee rows, and add new-host-gains and old-host-loses cases to `packages/features/booking-attachments/services/BookingFileAccessService.test.ts`
- [X] T077 [US2] Add the US2 journey and an ordinary reschedule to `apps/web/playwright/booking-attachments.e2e.ts`

**Checkpoint**: US1 and US2 work on unseated events, including reschedules.

---

## Phase 5: User Story 3 - Seated events keep each person's files separate (Priority: P1)

**Goal**: Files belong to a seat, each seat sees only its own, and no seat link leaks.

**Independent Test**: Book two seats with a file each; each seat link shows only its own file and the host sees both (quickstart section 3).

### Tests for User Story 3 ⚠️

- [X] T078 [P] [US3] Seat claim tests in `packages/features/bookings/lib/handleSeats/create/createNewSeat.integration-test.ts`: first seat, later seat, limit per seat, rollback when the session is full, no change when no files are passed
- [X] T079 [P] [US3] Seat move tests in `packages/features/bookings/lib/handleSeats/test/seatAttachments.integration-test.ts`, one per row of the R9 table, plus a cancelled seat
- [X] T080 [P] [US3] Disclosure tests in `packages/features/bookings/lib/getUserBooking.test.ts` and `packages/trpc/server/routers/viewer/bookings/get.handler.test.ts`: no other seat's reference in the output, with attendees shown and hidden

### Close existing link disclosures first (R14)

- [X] T081 [US3] Return only the viewer's own seat and a has-seats boolean from `packages/features/bookings/lib/getUserBooking.ts`, and adapt `packages/features/bookings/lib/getBookingInfo.ts`, `apps/web/lib/booking.ts` and `apps/web/modules/bookings/views/bookings-single-view.tsx`
- [X] T082 [P] [US3] Return only their own `seatsReferences` to non-hosts from `packages/trpc/server/routers/viewer/bookings/get.handler.ts`, keeping `apps/web/components/booking/BookingListItem.tsx` and `apps/web/components/booking/actions/bookingActions.ts` working where they test for the presence of seats
- [X] T083 [P] [US3] Replace other attendees' `seatUid` with an opaque value, for callers who do not manage the event type, in `apps/api/v2/src/platform/bookings/2024-08-13/services/output.service.ts`, passing the caller from `bookings.service.ts` beside it. Keep the field and its type; extend `apps/api/v2/src/platform/bookings/2024-08-13/controllers/e2e/seated-bookings.e2e-spec.ts`

### Claiming and viewing per seat

- [X] T084 [US3] Move first-seat creation from `packages/features/bookings/lib/service/RegularBookingService.ts` into the `saveBooking` transaction in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, claiming files with that seat's reference; the existing `packages/features/bookings/lib/handleSeats/test/handleSeats.test.ts` must pass unchanged
- [X] T085 [US3] Pass attachments through `packages/features/bookings/lib/handleSeats/handleSeats.ts` and `packages/features/bookings/lib/handleSeats/types.d.ts`, and claim inside `addSeatToBooking` in `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`
- [X] T086 [US3] Return seat labels to hosts from `packages/features/booking-attachments/services/BookingAttachmentService.ts`, and group files by sender in `apps/web/modules/booking-attachments/components/FilesList.tsx`

### Seat moves

- [X] T087 [US3] Occupied slot: move the seat's entries in the transaction in `packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts` (uses T073)
- [X] T088 [US3] Empty slot: that same file deletes the old attendee and seat before the new booking exists, so carry the old seat reference through `packages/features/bookings/lib/service/RegularBookingService.ts` and reuse it for the first seat in `createBooking.ts`, moving the entries in that transaction
- [X] T089 [US3] Combined sessions: move each seat's entries in the transaction in `packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts`; for a deleted duplicate-email seat keep the old reference and write an alias, never merging into the surviving seat
- [X] T090 [US3] Add the US3 journey, and assertions on page data and network responses for the other seat's marker strings, to `apps/web/playwright/booking-attachments.e2e.ts`; run `booking-seats.e2e.ts`, `reschedule.e2e.ts` and `booking-duplicate-api-calls.e2e.ts` beside it

**Checkpoint**: All P1 stories work. The flag may now be turned on for a trial.

---

## Phase 6: User Story 4 - Deliver pre-read resources to people who booked (Priority: P2)

**Goal**: Hosts keep up to 5 resources on an event type; attendees receive them only when confirmed and paid.

**Independent Test**: Add a resource and make a free booking; repeat on a paid event and check it arrives only after payment (quickstart section 4).

### Tests for User Story 4 ⚠️

- [X] T091 [P] [US4] Release rule tests in `packages/features/booking-attachments/lib/releaseRule.test.ts`: free, pending, accepted but unpaid, paid, refunded, card hold, missing payment link, second seat unpaid
- [X] T092 [P] [US4] Resource tests in `packages/features/booking-attachments/services/EventTypeResourceService.integration-test.ts`: sixth resource refused under concurrency, editor access, managed child, later changes not affecting old bookings, seat copies grouped for the host, release surviving a reschedule without duplicates

### Implementation for User Story 4

- [X] T093 [P] [US4] Implement `packages/features/booking-attachments/repositories/PrismaEventTypeResourceRepository.ts` with the row-locked limit (data-model.md `EventTypeResource.eventTypeId`, `EventTypeResource.addedByUserId`)
- [X] T094 [P] [US4] Implement the pure release rule in `packages/features/booking-attachments/lib/releaseRule.ts` per "Release rule" in data-model.md
- [X] T095 [US4] Implement `packages/features/booking-attachments/services/EventTypeResourceService.ts`: add, list, view, remove, copy to a booking or seat, and an idempotent `release`. Attribution follows data-model.md `BookingAttachment.addedByName` and `BookingAttachment.addedByEmail`
- [X] T096 [US4] Add `POST` in `apps/web/app/api/booking-files/resources/route.ts` and `GET` in `apps/web/app/api/booking-files/resources/[id]/route.ts`, for non-impersonated event type editors only
- [X] T097 [P] [US4] Add `listResources` and `removeResource` in `packages/trpc/server/routers/viewer/bookingFiles/`, using `eventOwnerProcedure` from `packages/trpc/server/routers/viewer/eventTypes/util.ts`
- [X] T098 [US4] Add all US4 strings to `packages/i18n/locales/en/common.json`
- [X] T099 [US4] Create `apps/web/modules/booking-attachments/components/EventTypeResourcesTab.tsx` and add it to the tab map and navigation in `apps/web/modules/event-types/components/EventTypeWebWrapper.tsx`, `packages/features/eventtypes/lib/types.ts` and `packages/platform/atoms/event-types/hooks/useTabsNavigations.tsx`; hidden when the flag is off and on managed children
- [X] T100 [US4] Copy resources in the creating transactions (`packages/features/bookings/lib/handleNewBooking/createBooking.ts`, `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`), setting data-model.md `BookingAttachment.paymentDue` there. Copy for API v2 bookings too, and never on a reschedule
- [X] T101 [US4] After payment is started in `packages/features/bookings/lib/service/RegularBookingService.ts` and in the seat path, store data-model.md `BookingAttachment.paymentId` on that booking's or seat's resources; call `release` after a confirmed booking or seat
- [X] T102 [P] [US4] Call `release` before notifications are built in `packages/features/bookings/lib/handleConfirmation.ts`, including each booking of a recurring series
- [X] T103 [P] [US4] Call `release` after payment is recorded and before emails in `packages/app-store/_utils/payments/handlePaymentSuccess.ts`
- [X] T104 [US4] In `packages/features/booking-attachments/services/BookingAttachmentService.ts`, evaluate release on read, hide unreleased resources from attendees, show them to hosts as "not delivered yet", group copies under the lowest number, and remove a group together; count `resource_download` in `apps/web/app/api/booking-files/[number]/route.ts`
- [X] T105 [US4] Verify in `packages/trpc/server/routers/viewer/eventTypes/heavy/duplicate.handler.test.ts` that duplicating an event type copies the question and not the resources
- [X] T106 [US4] Add the US4 journey, including a check that the public page's source and data hold no trace of a resource, to `apps/web/playwright/booking-attachments.e2e.ts`

**Checkpoint**: US4 works. Resources on Stripe-paid events stay withheld (R10).

---

## Phase 7: User Story 5 - Files appear in emails, calendar events and webhooks (Priority: P2)

**Goal**: Each channel lists exactly what its audience may open.

**Independent Test**: Book with a file and a webhook subscriber; check both emails, the calendar event and the webhook, and fetch the file by the webhook's link (quickstart section 5).

### Tests for User Story 5 ⚠️

- [X] T107 [P] [US5] Presenter tests in `packages/features/booking-attachments/services/AttachmentPresenterService.test.ts`, one per row of "Who sees what" in contracts/notifications.md, plus fetching and failed entries, unreleased resources, and empty lists
- [X] T108 [P] [US5] Webhook payload tests in `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.test.ts` and `packages/features/webhooks/lib/sendPayload.test.ts`: new field, unchanged existing fields, Zapier, `{{attachments}}`, flag off

### Implementation for User Story 5

- [X] T109 [US5] Implement `packages/features/booking-attachments/services/AttachmentPresenterService.ts` with separate methods per audience; the result must never be placed on `evt` (R13)
- [X] T110 [US5] Add all US5 strings to `packages/i18n/locales/en/common.json`
- [X] T111 [US5] Create `packages/emails/src/components/FilesSection.tsx` and a plain-text form in `packages/emails/lib/filesText.ts`, escaping names and removing line breaks, with tests in `packages/emails/lib/filesText.test.ts`
- [X] T112 [US5] Fetch the list per recipient in `packages/emails/email-manager.ts` and pass it beside `calEvent` to the scheduled, requested, rescheduled, seat, reassigned and organizer templates in `packages/emails/templates/`, rendering it in `packages/emails/src/templates/BaseScheduledEmail.tsx`; extend `packages/emails/email-manager.test.ts`
- [X] T113 [P] [US5] Add numbers and names to the description in `packages/emails/lib/generateIcsString.ts`, supplied by its callers, and left out when calendar notes are hidden
- [X] T114 [P] [US5] Add the same block in `processEvent` in `packages/features/calendars/lib/CalendarManager.ts`, with cases in `CalendarManager.test.ts` beside it, and use the same presenter in `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts`
- [X] T115 [P] [US5] Offer `BOOKING_ATTACHMENTS_CHANGED` in `packages/features/webhooks/lib/constants.ts` and, when the flag is on, in `apps/web/modules/webhooks/components/WebhookForm.tsx`; handle it in `packages/features/webhooks/lib/factory/versioned/PayloadBuilderFactory.ts`
- [X] T116 [US5] Add `attachments` to created and rescheduled payloads per contracts/notifications.md: types in `packages/features/webhooks/lib/dto/types.ts`; builders in `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.ts` and `packages/features/webhooks/lib/sendPayload.ts`; and the callers in `RegularBookingService.ts`, `handleSeats.ts` and `handleConfirmation.ts` under `packages/features/bookings/lib/`
- [X] T117 [US5] Send the new trigger from `packages/features/booking-attachments/services/AttachmentNotificationService.ts` after commit, once per affected seat, with the reasons in contracts/notifications.md and not for retention; follow `packages/features/bookings/services/WrongAssignmentReportService.ts`
- [X] T118 [US5] Refresh the calendar description from the same service through `updateCalendarAttendees` in `packages/features/bookings/lib/EventManager.ts`, at most once per booking per minute; confirm that providers other than Google send no invitations, and skip any that do
- [X] T119 [US5] Send `released` from `packages/features/booking-attachments/services/EventTypeResourceService.ts` only when the booking webhook has already gone
- [X] T120 [P] [US5] Document the trigger and field in `agents/skills/calcom-api/references/webhooks.md`
- [X] T121 [US5] Add the US5 journey, including a reschedule email whose links open, to `apps/web/playwright/booking-attachments.e2e.ts`

**Checkpoint**: Files are visible in every channel, limited to their audience.

---

## Phase 8: User Story 6 - Add a file from a link (Priority: P2)

**Goal**: Pasted share links are copied to the booking safely, without delaying it.

**Independent Test**: Book with a public share link and open the copy after the original is removed; repeat with a restricted link and an internal address (quickstart section 6).

### Tests for User Story 6 ⚠️

- [X] T122 [P] [US6] Address tests in `packages/features/booking-attachments/lib/addressCheck.test.ts`: every range in R11, mapped, NAT64 and 6to4 forms, mixed DNS answers, DNS failure, approved host, approved host resolving to loopback
- [X] T123 [P] [US6] Fetcher tests in `packages/features/booking-attachments/lib/linkFetcher.test.ts` against local servers: redirect to an internal address, DNS rebinding, more than 5 redirects, credentials in the URL, HTML with a success status or a file content type, oversized body, stalled body, proxy settings ignored
- [X] T124 [P] [US6] Import tests in `packages/features/booking-attachments/services/LinkImportService.integration-test.ts`: success, retry, stale attempt, removed entry, cancelled booking, shared series job, emails sent once by two workers, emails sent at the deadline

### Implementation for User Story 6

- [X] T125 [P] [US6] Implement `packages/features/booking-attachments/lib/addressCheck.ts` with `ipaddr.js`
- [X] T126 [P] [US6] Implement Google Drive, Dropbox, OneDrive and Box conversion in `packages/features/booking-attachments/lib/providerLinks.ts`, including Drive's large-file confirmation page if it can be handled safely; tests in `packages/features/booking-attachments/lib/providerLinks.test.ts`
- [X] T127 [US6] Implement `packages/features/booking-attachments/lib/linkFetcher.ts`: per-hop check, connection pinned by a custom `lookup`, time and byte limits, name from the response or link, web page detection, and errors mapped to data-model.md `BookingAttachment.failureCode` with no remote text
- [X] T128 [P] [US6] Implement `packages/features/booking-attachments/repositories/PrismaBookingFileImportJobRepository.ts` with conditional lease and email claims (data-model.md `BookingFileImportJob.leaseUntil`, `BookingFileImportJob.emailsClaimedAt`, `BookingFileImportJob.emailDueAt`)
- [X] T129 [US6] Implement `packages/features/booking-attachments/services/LinkImportService.ts`: create entries and job, run, apply only a matching data-model.md `BookingAttachment.importAttempt`, retry, apply one result to a whole series, encrypt and clear data-model.md `BookingAttachment.sourceUrlEncrypted`, apply the R16 import limits, record the import metrics, log domain, status and duration only
- [X] T130 [US6] Accept `links` in `packages/features/booking-attachments/services/BookingAttachmentIntakeService.ts`, inserting `FETCHING` entries and the job in the booking transaction; an over-limit link becomes a failed entry and never blocks the booking
- [X] T131 [US6] Add the signed `apps/web/app/api/booking-files/internal/import/route.ts` per contracts/http-api.md, using `after()`, and call it after commit from both endpoints in `apps/web/pages/api/book/`
- [X] T132 [US6] Add the fallback task `packages/features/tasker/tasks/bookingFileImport.ts`, carrying only the job ID, and register it in `packages/features/tasker/tasks/index.ts` and `packages/features/tasker/tasker.ts`
- [X] T133 [US6] Add a seat action to `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts` that rebuilds one seat's emails from the booking and seat reference
- [X] T134 [US6] Hold emails for bookings with links in `packages/features/bookings/lib/service/RegularBookingService.ts` and `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`, setting data-model.md `BookingFileImportJob.emailAction`; other bookings' emails are sent exactly as today
- [X] T135 [US6] In `packages/features/booking-attachments/services/LinkImportService.ts`, send held emails through T133 when imports finish or the deadline passes, then notify `imported` or `import_failed` through `packages/features/booking-attachments/services/AttachmentNotificationService.ts`
- [X] T136 [US6] Add `addLink` and `retryImport` in `packages/trpc/server/routers/viewer/bookingFiles/`
- [X] T137 [US6] Add all US6 strings, including one plain explanation per failure code, to `packages/i18n/locales/en/common.json`
- [X] T138 [US6] Add link entry to `apps/web/modules/booking-attachments/components/AttachmentsField.tsx`, and link entry, polling, "Couldn't fetch" and "Try again" to `FilesCard.tsx` beside it, following contracts/trpc-api.md
- [X] T139 [US6] Add the US6 journey to `apps/web/playwright/booking-attachments.e2e.ts`, using a local file server as an approved host

**Checkpoint**: Links import in the background and no unapproved internal address is contacted.

---

## Phase 9: User Story 7 - Reuse a file sent before (Priority: P3)

**Goal**: A returning attendee attaches a copy of an earlier file after proving control of the email.

**Independent Test**: Reuse a file on another host's booking, then try the same number from a booking made by someone who only typed the first person's email (quickstart section 7).

### Tests for User Story 7 ⚠️

- [X] T140 [P] [US7] Reuse tests in `packages/features/booking-attachments/services/FileReuseService.integration-test.ts`: expiry, attempts and single use of code and token, token bound to its booking or seat, email case, identical answer for unknown, deleted, resource, unfinished and foreign numbers, limit reached, copy unaffected by changes to the original, placeholder address

### Implementation for User Story 7

- [X] T141 [P] [US7] Implement `packages/features/booking-attachments/repositories/PrismaBookingFileReuseChallengeRepository.ts` with atomic attempt counting and consumption (data-model.md `BookingFileReuseChallenge.codeAttempts`, `BookingFileReuseChallenge.numberAttempts`, `BookingFileReuseChallenge.consumedAt`)
- [X] T142 [US7] Implement `packages/features/booking-attachments/services/FileReuseService.ts` per R15 and the R16 limits, reusing the existing verification email in `packages/emails/auth-email-service.ts`, with the copy sharing the blob under a new number; record history and notify `reused`
- [X] T143 [US7] Add `requestReuseCode`, `verifyReuseCode` and `reuse` in `packages/trpc/server/routers/viewer/bookingFiles/`
- [X] T144 [US7] Add all US7 strings to `packages/i18n/locales/en/common.json`
- [X] T145 [US7] Create `apps/web/modules/booking-attachments/components/ReuseFileDialog.tsx` and open it from `FilesCard.tsx` beside it when `canReuse` is true; keep the reuse token in memory only
- [X] T146 [US7] Add the US7 journey to `apps/web/playwright/booking-attachments.e2e.ts`

**Checkpoint**: Reuse works and reveals nothing to someone who only knows an email.

---

## Phase 10: User Story 8 - Administrators manage storage without reading files (Priority: P3)

**Goal**: Administrators see totals and metadata and can delete, but never open.

**Independent Test**: As an administrator who hosts nothing, view a user's Storage section, delete a file, and confirm every way of opening one is refused (quickstart section 8).

### Tests for User Story 8 ⚠️

- [X] T147 [P] [US8] Administration tests in `packages/features/booking-attachments/services/BookingFileAdminService.integration-test.ts`: totals count shared blobs once, only the listed fields are returned, grouped resources, paging, deletion with the flag off, history names the administrator, impersonated session cannot open

### Implementation for User Story 8

- [X] T148 [US8] Implement `packages/features/booking-attachments/services/BookingFileAdminService.ts`: user and instance totals, paged file list, delete, and metrics with event types in use counted by query
- [X] T149 [US8] Add `adminUserStorage`, `adminDelete` and `adminMetrics` with `adminProcedure` in `packages/trpc/server/routers/viewer/bookingFiles/`; `adminDelete` needs the administrator's own session
- [X] T150 [US8] Add all US8 strings to `packages/i18n/locales/en/common.json`
- [X] T151 [US8] Create `apps/web/modules/booking-attachments/components/UserStorageSection.tsx` (totals, list, Delete with confirmation, no Open or Download) and show it in `apps/web/modules/users/views/users-edit-view.tsx`
- [X] T152 [P] [US8] Write one structured metrics log line per day from `packages/features/booking-attachments/services/BookingFileCleanupService.ts`
- [X] T153 [US8] Add the US8 journey to `apps/web/playwright/booking-attachments.e2e.ts`

**Checkpoint**: All user stories work.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Whole-feature proof, operator information and release checks

- [X] T154 [P] Write the table-driven access matrix (SC-007) in `packages/features/booking-attachments/__tests__/accessMatrix.integration-test.ts`: role × file kind × channel × event type kind, on both storage drivers where configured
- [X] T155 [P] Write the leak test in `packages/features/booking-attachments/__tests__/leak.integration-test.ts`: marked tokens, links, keys and names must be absent from captured emails, calendar payloads, webhooks, analytics, logs and another seat's data
- [X] T156 [P] Write the byte-identity test for every accepted type (SC-004) in `packages/features/booking-attachments/__tests__/byteIdentity.integration-test.ts`, and the hostile file cases (SC-008) in `apps/web/playwright/booking-attachments-hostile.e2e.ts`: scripted SVG, HTML named as PDF, TXT and PNG, markup in names
- [X] T157 [P] Test the flag in `packages/features/booking-attachments/__tests__/flagOff.integration-test.ts`: every entry point refuses, a required question does not block booking, reschedule still moves files, and access returns when it is turned on
- [X] T158 [P] Add the operator notes from contracts/operator-config.md, including the cron requirement, body size limits and the no-malware-scan warning, to `README.md`
- [X] T159 [P] Add release notes in `.changeset/booking-attachments.md`, covering the masked API v2 `seatUid` (needs the API owner's agreement), withheld links for unverified emails, the Stripe limitation, and files coming from the public. If changesets cannot describe an unpublished package, put the text in the PR description
- [X] T160 Measure the time added to confirming a booking with five 25 MB uploads on each driver (SC-005, under 1 second), and fix any regression in `packages/features/booking-attachments/services/BookingAttachmentIntakeService.ts`
- [ ] T161 Check by hand that PDFs open in Chrome, Firefox and Safari with the headers from `packages/features/booking-attachments/lib/responseHeaders.ts`, and that the card and question work by keyboard and screen reader **Open**: PDFs with these headers open in Chromium 143 and Firefox 144, and keyboard use works in Chromium, Firefox and WebKit. Still to do on a Mac: PDFs in Safari, and a pass with a real screen reader.
- [X] T162 Run `yarn type-check:ci --force`, `yarn biome check --write .`, `TZ=UTC yarn test` and `VITEST_MODE=integration TZ=UTC yarn test`, and confirm coverage of new code is at least 80%
- [X] T163 Follow every section of `specs/001-booking-attachments/quickstart.md`, including section 9 (retention, flag, S3) (Paid events, a real Drive link, retention dates and a real calendar were covered by automated tests instead of by hand.)

---

## Dependencies & Execution Order

### Phase dependencies

- **Setup** → **Foundational** → everything else.
- Within Foundational: T004–T010 in order; T017 and T018 → T019; T017 → T020; T018, T019 and T020 → T021; T022, T023 and T026 → T027; T028 → T029; T021, T022 and T029 → T034.
- **Polish** needs all stories that will ship.

### User story dependencies

```text
Foundational
   └─► US1 ──► US2 ──► US3 ──► (flag may be turned on)
                         ├─► US4 ─┐
                         ├─► US5 ─┼─► (US4 resources appear in US5 channels)
                         │    └──► US6
                         ├─► US7
                         └─► US8
```

| Story | Needs | Why |
|---|---|---|
| US1 | Foundational | – |
| US2 | US1 | Files must exist; shares the list and service |
| US3 | US1; T073 from US2 | Claiming service; moving entries |
| US4 | US1, US3 | Copies are made in both booking transactions |
| US5 | US1, US3 | Lists per seat; T119 also needs US4 |
| US6 | US2, US3, US5 | Files card; held seat emails list files; import notifications |
| US7 | US2 | Files card. The `reused` webhook is sent once US5 is in |
| US8 | US1 | Deletion and metadata only |

Each story can be tested alone once the stories it needs are in place.

### Within a story

- Tests first, and failing, then repositories → services → routes and procedures → UI → end-to-end.
- `RegularBookingService.ts`, `createBooking.ts`, `createNewSeat.ts`, `common.json`, `_router.ts` and `booking-attachments.e2e.ts` are touched by several stories. Tasks on them carry no [P]; do them one at a time.

### Pull requests

The limit is 500 lines and 10 code files, so a phase is several draft PRs, each including its tests.

| Plan step | Tasks |
|---|---|
| 1 Schema, flag, settings, DTOs | T001–T012, T016 |
| 2 Storage and file rules | T013–T015, T017–T021 |
| 3 Link disclosures | T080–T083 (web and API v2 separately) |
| 4 Access, limits, uploads, file route | T022–T027, T031, T032, T036, T038, T047–T049, T060 |
| 5 Question | T039–T046, T050, T051 |
| 6 Claiming | T037, T052–T057, T078, T084, T085 |
| 7 Moving files | T065, T073–T075, T079, T087–T089 |
| 8 Card, host view, history | T028–T030, T058, T059, T061–T064, T066–T072, T076, T077, T086, T090 |
| 9 Cleanup | T033–T035 |
| 10–14 | US4, US5, US6, US7, US8 |
| 15 | T154–T163 |

---

## Parallel Examples

```bash
# Foundational, once the migration is in:
T012 config.ts   T013 fileTypes.ts   T014 fileNames.ts   T015 responseHeaders.ts   T016 BookingAttachmentDto.ts
T022 attachment repository   T023 alias repository   T024 rate limits   T025 metrics   T028 audit actions

# US1: tests together, then independent edits
T036, T037, T038
T043 update.handler.ts   T044 getPublicEvent.ts   T045 response schema   T046 API v2   T047 staged upload repository

# US2
T064, T065      then   T072 host removal   T076 reassignment check

# US3
T078, T079, T080      then   T082 get.handler.ts   T083 API v2 masking

# US4
T091, T092, T093, T094      then   T102 handleConfirmation.ts   T103 handlePaymentSuccess.ts

# US5
T107, T108      then   T113 generateIcsString.ts   T114 CalendarManager.ts   T115 webhook trigger   T120 documentation

# US6
T122, T123, T124      then   T125 addressCheck.ts   T126 providerLinks.ts   T128 job repository

# US7: T140 with T141.   US8: T147 with T152.   Polish: T154–T159
```

After US3, one developer can take US4, another US5 then US6, and a third US7 and US8.

---

## Implementation Strategy

### MVP

1. Phases 1 and 2, then Phase 3 (US1). Stop and test US1 on an unseated event in development.
2. **Do not enable the flag for anyone yet.** It covers seated events and reschedules, so the first releasable increment is US1 + US2 + US3 (T001–T090).

### Incremental delivery

1. US1–US3: first release behind the flag, for design partners.
2. US4 and US5: resources and channels.
3. US6: links, after US5.
4. US7 and US8, in either order.
5. Polish, then the later migration that enables the flag at GA (not part of these tasks).

---

## Decisions made while writing these tasks

Nobody was available to ask, so these need a reader's eye:

1. **Tests are included**, because the plan and repository rules require them although the spec does not ask for test-first work.
2. **Cleanup is foundational**, not a story: the plan requires it before real files are stored, and no story covers it.
3. **Disclosure fixes are split.** Seat references are fixed first in US3; the two booking-link responses are in US1, where unseated bookings first hold files. The plan's step 3 may still go first, as T081–T083 depend only on Foundational.
4. **`BookingFileMoveService`, `StoredFileService`, `BookingFileRateLimitService` and `BookingFileMetricService` are additions** to the plan's service list. They keep moving, blobs, limits and counters out of the intake service.
5. **Until US6, links are refused by the server** even if the question allows them, and the form does not offer them.
6. **Integration tests need `VITEST_MODE=integration`.** The `vitest run` command in quickstart.md covers unit tests only.

## Notes

- Commit after each task or logical group, using conventional commits.
- Stop at any checkpoint to validate the story alone.
- Paths to existing files were checked against the repository. No code was run while writing this list.
