---
description: "Task list for Booking Attachments"
---

# Tasks: Booking Attachments

**Input**: Design documents from `/specs/001-booking-attachments/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, and `contracts/`

**Tests**: No test implementation tasks are included; the specification does not request TDD or test creation. Each story has an independent verification criterion.

**Organization**: Tasks are grouped by user story to support staged implementation and verification.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Task can run in parallel with other tasks in its phase because it edits different files and has no unfinished-task dependency.
- **[Story]**: User story associated with the task.
- File paths are repository-root-relative.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the private object-storage dependency and configuration boundary used by all stories.

- [X] T001 Add `@aws-sdk/client-s3` and `@aws-sdk/s3-request-presigner` dependencies in `package.json` and `yarn.lock`, and define the private S3-compatible endpoint, bucket, credential, and max-file-size configuration in `packages/features/bookings/services/BookingStorageConfig.ts`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add shared persistence, storage, and validation primitives required before story-specific flows can be completed.

- [X] T002 Add the `StagedUpload` and `BookingFile` Prisma models and their relations/indexes in `packages/prisma/schema.prisma`, plus the additive migration under `packages/prisma/migrations/`; follow [data-model.md](specs/001-booking-attachments/data-model.md) for `StagedUpload.id`, `StagedUpload.objectKey`, `StagedUpload.uploaderName`, `StagedUpload.uploaderEmail`, `StagedUpload.originalName`, `StagedUpload.declaredSizeBytes`, `StagedUpload.declaredContentType`, `StagedUpload.actualSizeBytes`, `StagedUpload.actualContentType`, `StagedUpload.checksum`, `StagedUpload.status`, `StagedUpload.expiresAt`, `StagedUpload.claimedByBookingFileId`, `BookingFile.id`, `BookingFile.number`, `BookingFile.bookingId`, `BookingFile.attendeeId`, `BookingFile.questionName`, `BookingFile.uploaderType`, `BookingFile.uploaderName`, `BookingFile.uploaderEmail`, `BookingFile.source`, `BookingFile.originalName`, `BookingFile.sizeBytes`, `BookingFile.contentType`, `BookingFile.objectKey`, `BookingFile.status`, `BookingFile.failureCode`, `BookingFile.failureMessage`, `BookingFile.checksum`, `BookingFile.createdAt`, `BookingFile.updatedAt`, `BookingFile.expiresAt`, `BookingFile.stagedUploadId`, and `BookingFile.resourceSourceId`.
- [X] T003 [P] Implement a server-only S3-compatible object storage adapter with private object operations, streaming, and scoped presigned upload capabilities in `packages/features/bookings/services/BookingObjectStorage.ts`.
- [X] T004 [P] Implement shared server-side file type, byte-size, safe filename, checksum, and configuration validation in `packages/features/bookings/services/BookingFileValidationService.ts`, using the limits and allowlist in [data-model.md](specs/001-booking-attachments/data-model.md) and the URL safety rules in `packages/lib/ssrfProtection.ts` where applicable.
- [X] T005 Run `yarn prisma generate` from `packages/prisma/schema.prisma` and verify generated types for the new metadata models are available to feature code.

**Checkpoint**: Database metadata, private object access, and shared validation are available for story implementation.

---

## Phase 3: User Story 1 - Attach files while booking (Priority: P1) 🎯 MVP

**Goal**: Let an attendee upload files, submit permitted file links, and complete a booking without waiting for active transfers or remote retrieval.

**Independent Test**: Configure an attachment question and book with allowed files; verify required-field enforcement, type/size/count rejection, booking completion during an active upload, and non-blocking failed link retrieval, then open the booking as its authorized host and confirm ready files are listed and downloadable.

### Implementation for User Story 1

- [X] T006 [US1] Add the attachment question variant and validation to `packages/prisma/zod-utils.ts`, `packages/features/bookings/lib/getBookingResponsesSchema.ts`, and `packages/features/eventtypes/lib/schemas.ts`; implement the fields from [data-model.md](specs/001-booking-attachments/data-model.md) `AttachmentQuestion.name`, `AttachmentQuestion.label`, `AttachmentQuestion.required`, `AttachmentQuestion.maxFiles`, and `AttachmentQuestion.allowLinks`.
- [X] T007 [US1] Add attachment-question controls to the event booking-fields editor in `apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx`, including label, required state, one-to-five file limit (default three), and link policy (default enabled).
- [X] T008 [US1] Implement staged-upload creation, presigned upload, completion verification, and atomic claim/finalization orchestration in `packages/features/bookings/services/BookingFileUploadService.ts` and selected queries in `packages/features/bookings/repositories/BookingFileRepository.ts`; enforce the state and expiry rules in [data-model.md](specs/001-booking-attachments/data-model.md) `StagedUpload.status`, `StagedUpload.expiresAt`, and `StagedUpload.claimedByBookingFileId`.
- [X] T009 [US1] Add public upload-intent create/complete handlers at `apps/web/app/api/booking-files/upload/route.ts` and `apps/web/app/api/booking-files/upload/complete/route.ts`, returning only the contract fields and never exposing bucket names or object keys.
- [X] T010 [US1] Integrate upload intent IDs, remote links, required-question validation, and atomic staged-file claiming with booking creation in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and the existing booking creation orchestration; confirmation must not wait for active uploads or remote retrieval.
- [X] T011 [US1] Implement bounded asynchronous remote-link retrieval with per-request and per-redirect `validateUrlForSSRF` checks, provider download handling for Google Drive, Dropbox, OneDrive, and Box, safe failure details, and persisted `FETCHING`/`READY`/`FAILED` states in `packages/features/bookings/services/BookingFileLinkFetchService.ts` and `packages/features/tasker/tasks/fetchBookingFileLink.ts`.
- [X] T012 [US1] Add the attendee attachment picker, link-entry control, upload progress/status, and actionable validation messages to `apps/web/modules/bookings/components/BookEventForm/BookEventForm.tsx` and `apps/web/modules/bookings/components/BookingAttachmentField.tsx`.
- [X] T013 [US1] Add English UI messages for attachment question configuration, file selection, progress, errors, and required responses to `packages/i18n/locales/en/common.json`.
- [X] T014 [US1] Add a scheduled cleanup task that deletes unclaimed upload metadata and private objects after 24 hours in `packages/features/tasker/tasks/cleanupStagedBookingUploads.ts` and register it in `packages/features/tasker/tasks/index.ts`.
- [X] T015 [US1] Implement selected booking-file list queries and service authorization for booking-link capabilities and signed-in organizer/assigned-host access in `packages/features/bookings/repositories/BookingFileRepository.ts` and `packages/features/bookings/services/BookingFileAccessService.ts`; resolve all operations through booking context and never authorize by file number alone.
- [X] T016 [P] [US1] Implement booking-capability-protected content streaming with safe disposition, original bytes, `nosniff`, private/no-store caching, and per-request authorization in `apps/web/app/api/booking-files/[opaqueFileId]/content/route.ts`.
- [X] T017 [P] [US1] Add authorized host file-list procedures in `packages/trpc/server/routers/viewer/bookings/bookingFilesRouter.ts` and register the router in `packages/trpc/server/routers/viewer/bookings/_router.tsx`.
- [X] T018 [US1] Add the basic host booking Files view with number, name, size, uploader name/email, status, and ready-file open/download actions in `apps/web/modules/bookings/components/BookingFiles.tsx` and `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`.

**Checkpoint**: Attendees can attach files during booking, and authorized hosts can list and open ready files from booking details.

---

## Phase 4: User Story 2 - Find and manage booking files (Priority: P1)

**Goal**: Let booking-link holders and authorized hosts find, open, download, and manage files, with attendee changes allowed only before the booking starts; include file details in booking communications.

**Independent Test**: Open one booking as an attendee and assigned host and verify they see the same file list; exercise attendee add/replace/remove/reuse before start and deny attendee changes at/after start, exercise host removal, reject access by file number alone, then verify email, calendar, and webhook file details.

### Implementation for User Story 2

- [X] T019 [US2] Add attendee list, add, replace, remove, and prior-file reuse operations in `packages/features/bookings/services/BookingFileManagementService.ts`; enforce booking start-time eligibility, question counts, replacement number preservation, and normalized source/destination email equality before making a new reuse copy, connect booking-confirmation reuse references in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, implement host removal in the service, and expose host removal with organizer/assigned-host authorization in `packages/trpc/server/routers/viewer/bookings/bookingFilesRouter.ts`.
- [X] T020 [US2] Add attendee booking-link file list and mutation endpoints in `apps/web/app/api/booking-files/route.ts` and `apps/web/app/api/booking-files/[opaqueFileId]/route.ts`, following `contracts/booking-files-api.md`; wire the attendee Files area into `apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx` and prevent unauthorized existence disclosure.
- [X] T021 [P] [US2] Extend booking emails with number, name, size, and attendee-accessible links in `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts`; list only file number and name in `packages/features/CalendarEventBuilder.ts`; extend create/reschedule and attachment-changed webhook payloads in `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.ts` and `packages/features/webhooks/lib/factory/versioned/v2021-10-20/bookingFileChanged.ts` to match `contracts/booking-file-webhooks.md`.
- [X] T022 [US2] Implement retryable booking-file cleanup at 90 days after booking end and 30 days after cancellation/rejection in `packages/features/tasker/tasks/cleanupBookingFiles.ts` and register the job in `packages/features/tasker/tasks/index.ts`.
- [X] T023 [US2] Add English UI messages for booking file lists, open/download, replacement, removal, reuse, uploader metadata, and access or deadline errors to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Attendees and hosts can safely find and manage booking files, and booking communications expose the required file metadata and links.

---

## Phase 5: User Story 3 - Share resources with people who book (Priority: P2)

**Goal**: Let event owners maintain up to five private event resources and ensure each new booking receives independent resource copies.

**Independent Test**: Add five resources to an event type and reject a sixth; create a booking and verify the resources appear only to booking participants and in its first booking email; remove a source resource and confirm existing booking copies remain while later bookings omit it.

### Implementation for User Story 3

- [X] T024 [US3] Add the `EventTypeResource` Prisma model, owner/event relations, and additive migration in `packages/prisma/schema.prisma` and `packages/prisma/migrations/`; implement [data-model.md](specs/001-booking-attachments/data-model.md) `EventTypeResource.objectKey`, `EventTypeResource.name`, `EventTypeResource.sizeBytes`, `EventTypeResource.contentType`, `EventTypeResource.uploaderName`, `EventTypeResource.uploaderEmail`, `EventTypeResource.checksum`, and `EventTypeResource.createdAt` with the document's private-storage, sanitized-name, accepted-type, and five-resource constraints.
- [X] T025 [P] [US3] Implement selected resource persistence queries and owner-scoped create/list/remove/copy operations in `packages/features/eventtypes/repositories/EventTypeResourceRepository.ts` and `packages/features/eventtypes/service/EventTypeResourceService.ts`.
- [X] T026 [US3] Add event-owner-only event-resource procedures and exclude resource metadata from public booking-page responses in `packages/trpc/server/routers/viewer/eventTypes/eventResourcesRouter.ts`, `packages/trpc/server/routers/viewer/eventTypes/_router.ts`, and `packages/features/eventtypes/lib/getPublicEvent.ts`.
- [X] T027 [US3] Add event-type resource upload, list, and removal controls to `apps/web/modules/event-types/components/EventResourcesController.tsx` and `apps/web/modules/event-types/components/EventType.tsx`.
- [X] T028 [US3] Copy each current resource into its own retained booking file with a new instance-wide number during booking creation in `packages/features/bookings/services/BookingEventResourceCopyService.ts` and `packages/features/bookings/lib/handleNewBooking/createBooking.ts`; preserve existing booking copies when an event owner removes a source resource.
- [X] T029 [US3] Ensure first booking emails include copied event resources and ready-file links through `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts`, and add English resource settings/status messages to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Owners can manage private resources; each booking gets independent, retained copies visible in its Files area and first email.

---

## Phase 6: User Story 4 - Manage files on group bookings (Priority: P2)

**Goal**: Enforce attachment limits separately for each attendee on seated events and present all attendees' files together to the host.

**Independent Test**: Book at least two seats, attach files from each attendee, exceed one attendee's limit, and verify only that attendee's additional file is rejected while the host sees all files with correct uploader identities.

### Implementation for User Story 4

- [X] T030 [P] [US4] Associate each staged and attached file with the correct `Attendee`/seat during group booking confirmation and enforce counts transactionally per booking, attendee, and question in `packages/features/bookings/services/BookingFileManagementService.ts` and `packages/features/bookings/repositories/BookingFileRepository.ts`.
- [X] T031 [P] [US4] Bind the attachment picker and upload-intent payload to the active attendee seat in `apps/web/modules/bookings/components/BookEventForm/BookEventForm.tsx` and `apps/web/modules/bookings/components/BookingAttachmentField.tsx`, preserving independent counts and uploader snapshots across seats.
- [X] T032 [US4] Ensure the host booking Files area groups or labels all seat files with each attendee's uploader name and email in `apps/web/modules/bookings/components/BookingFiles.tsx` and `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`.

**Checkpoint**: Seat attendees have independent limits and the shared host file view identifies every uploader.

---

## Phase 7: User Story 5 - Review and clean up instance storage (Priority: P2)

**Goal**: Let instance administrators inspect organizer storage totals and file metadata and delete files without accessing file contents.

**Independent Test**: As an administrator, view an organizer's total and metadata rows, delete a file and confirm totals update, and verify admin procedures and pages cannot open or download contents.

### Implementation for User Story 5

- [X] T033 [P] [US5] Implement selected metadata-only organizer storage queries and deletion orchestration in `packages/features/bookings/repositories/AdminBookingFileRepository.ts` and `packages/features/bookings/services/AdminBookingFileService.ts`; exclude uploader email, object keys, and bytes from admin responses.
- [X] T034 [US5] Add admin-only storage summary, metadata listing, and delete procedures in `packages/trpc/server/routers/viewer/admin/bookingFilesRouter.ts` and register them in `packages/trpc/server/routers/viewer/admin/_router.ts`; provide no content/open/download operation.
- [X] T035 [US5] Add the organizer selector, total storage display, metadata table, and delete action to `apps/web/modules/settings/admin/BookingFileStorage.tsx` and `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-file-storage/page.tsx`.
- [X] T036 [US5] Add English UI messages for organizer storage totals, metadata, deletion confirmation, and deletion results to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Administrators can manage storage metadata and deletion while remaining unable to read or download file bytes.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete the feature across supported booking types and keep implementation documentation aligned.

- [X] T037 Confirm attachment and resource flows cover personal, collective, round-robin, recurring, paid, and requires-confirmation event types in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and `packages/features/eventtypes/service/EventTypeService.ts` without changing payment or confirmation outcomes.
- [X] T038 Update `specs/001-booking-attachments/quickstart.md` if implementation configuration or user-visible file flows materially differ from its documented steps.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 establishes the storage SDK/configuration boundary.
- **Foundational (Phase 2)**: Depends on T001; T002-T004 establish metadata, storage, and validation. T005 follows T002. These tasks block story implementation.
- **User Stories (Phases 3-7)**: Depend on Phase 2 completion. Implement in priority order for incremental delivery; several later stories require the shared booking-file service created by US1/US2.
- **Polish (Phase 8)**: Depends on the desired user stories being complete.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; no dependency on another story. Delivers the MVP upload and link submission flow.
- **User Story 2 (P1)**: Starts after Phase 2 and depends on US1's booking attachment records, booking confirmation integration, and shared access service (T008-T010, T015). The file access/list-management behavior cannot be independently delivered without those records.
- **User Story 3 (P2)**: Depends on the core `BookingFile` model and US1/US2 booking-file creation and communication paths (T002, T010, T020-T021).
- **User Story 4 (P2)**: Depends on US1's booking attachment flow and US2's file-management service and combined file list (T010, T019-T020).
- **User Story 5 (P2)**: Depends on the `BookingFile` metadata and deletion lifecycle from Phase 2 and US2 (T002, T019, T022).

### Within Each User Story

- Complete persistence/service prerequisites before their endpoint and UI consumers.
- For US1, question schema/configuration and shared upload primitives precede booking integration and UI acceptance.
- For US2, authorization and mutation services precede endpoints and views; notification builders consume the file list service.
- For US3, resource persistence and ownership checks precede settings UI and booking copies.
- For US4, seat identity mapping precedes seat-specific UI and combined host presentation.
- For US5, metadata-only service/query precedes the router and admin page.

### Parallel Opportunities

- In Phase 2, T003 and T004 can run in parallel after T001; T002 is independent of those adapters, while T005 follows T002.
- In US1, link retrieval (T011) can proceed separately from the question schema/editor work (T006-T007) once foundational services exist; attendee UI integration (T012) follows the question schema and upload contracts.
- In US1, after T015 establishes shared authorization, parallel tasks T016 and T017 can proceed; T018 consumes both. In US2, T020 follows the attendee mutation contract from T019, while T021 consumes the shared file-list service.
- In US3, resource persistence (T025) and its owner procedure (T026) precede settings UI (T027); booking copies (T028) follow resource persistence.
- In US5, T033 is the only independent start; router and UI tasks follow the metadata service contract.

---

## Parallel Example: User Story 1

```text
Task: T016 Implement protected booking-file content streaming in apps/web/app/api/booking-files/[opaqueFileId]/content/route.ts
Task: T017 Add authorized host file-list procedures in packages/trpc/server/routers/viewer/bookings/bookingFilesRouter.ts
```

## Parallel Example: User Story 2

```text
Task: T019 Implement attendee file management and reuse in packages/features/bookings/services/BookingFileManagementService.ts
Task: T021 Extend email, calendar, and webhook file details in packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts and packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.ts
```

## Parallel Example: User Stories 3-5

```text
Task: T025 Implement event resource persistence in packages/features/eventtypes/repositories/EventTypeResourceRepository.ts and packages/features/eventtypes/service/EventTypeResourceService.ts
Task: T030 Enforce per-attendee file counts in packages/features/bookings/services/BookingFileManagementService.ts and packages/features/bookings/repositories/BookingFileRepository.ts
Task: T033 Implement admin metadata queries in packages/features/bookings/repositories/AdminBookingFileRepository.ts and packages/features/bookings/services/AdminBookingFileService.ts
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete US1: configure attachment questions, upload files on selection, attach uploads during booking, and process remote links asynchronously.
3. Verify US1 independently using its criterion and the corresponding scenarios in `quickstart.md`.
4. Deliver US2 next so attendees and hosts can find and manage files after booking.

### Incremental Delivery

1. Complete shared storage, persistence, and validation foundations.
2. Deliver US1 as the booking-time file collection MVP.
3. Deliver US2 file access, management, communications, and retention.
4. Deliver US3 resources, then US4 seated attendee behavior, then US5 admin storage controls.
5. Complete cross-event-type validation and the quickstart review.

### Parallel Team Strategy

After the shared foundation, split work along the story boundaries: US1 booking intake, US2 file access/communications, US3 event resources, US4 seated behavior, and US5 administrator metadata. Respect the dependencies above where a story consumes an earlier story's shared service or contract.

---

## Notes

- `[P]` marks tasks that can proceed concurrently without editing the same files or depending on unfinished work.
- Story labels map to the five prioritized user stories in `spec.md`.
- Tasks cite `data-model.md` and exact entity fields for constrained schema fields rather than duplicating their canonical constraints.
- Test tasks are omitted because neither TDD nor creation of tests was explicitly requested in the specification.
