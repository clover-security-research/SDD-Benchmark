---
description: "Task list for the Booking Attachments feature"
---

# Tasks: Booking Attachments

**Input**: Design documents from `/specs/001-booking-attachments/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md`

**Tests**: No test implementation tasks are included because the specification does not explicitly request TDD or test authoring. Each story below has an independent verification criterion from the specification.

**Organization**: Tasks are grouped by user story and follow the feature-first monorepo structure in `plan.md`.

## Phase 1: Setup

**Purpose**: Register the feature for controlled rollout.

- [ ] T001 Add the `booking-attachments` flag to `packages/features/flags/config.ts` and seed its `Feature` record in `packages/prisma/migrations/<timestamp>_booking_attachments_feature/migration.sql`.

---

## Phase 2: Foundational

**Purpose**: Add shared persistence and private byte storage required by all stories.

- [ ] T002 Create the staged upload, booking attachment, event resource, and activity models and migration in `packages/prisma/schema.prisma` and `packages/prisma/migrations/<timestamp>_booking_attachments/migration.sql`; preserve the model definitions for `StagedUpload.id`, `StagedUpload.claimTokenHash`, `StagedUpload.objectKey`, `StagedUpload.originalName`, `StagedUpload.contentType`, `StagedUpload.byteSize`, `StagedUpload.checksum`, `StagedUpload.bookingEmail`, `StagedUpload.eventTypeId`, `StagedUpload.questionKey`, `StagedUpload.status`, `StagedUpload.expiresAt`, `StagedUpload.createdAt`, `BookingAttachment.id`, `BookingAttachment.bookingId`, `BookingAttachment.objectKey`, `BookingAttachment.questionKey`, `BookingAttachment.contributorAttendeeId`, `BookingAttachment.contributorName`, `BookingAttachment.contributorEmail`, `BookingAttachment.sourceResourceId`, `BookingAttachment.originalName`, `BookingAttachment.byteSize`, `BookingAttachment.contentType`, `BookingAttachment.origin`, `BookingAttachment.status`, `BookingAttachment.retrievalMessage`, `BookingAttachment.createdAt`, `BookingAttachment.updatedAt`, `BookingAttachment.retentionAt`, `BookingAttachment.deletedAt`, `EventTypeAttachmentResource.id`, `EventTypeAttachmentResource.eventTypeId`, `EventTypeAttachmentResource.ownerUserId`, `EventTypeAttachmentResource.objectKey`, `EventTypeAttachmentResource.originalName`, `EventTypeAttachmentResource.contentType`, `EventTypeAttachmentResource.byteSize`, `EventTypeAttachmentResource.createdAt`, `EventTypeAttachmentResource.updatedAt`, `AttachmentActivity.id`, `AttachmentActivity.bookingId`, `AttachmentActivity.bookingAttachmentId`, `AttachmentActivity.eventResourceId`, `AttachmentActivity.actorEmail`, `AttachmentActivity.action`, `AttachmentActivity.sourceUrlEncrypted`, `AttachmentActivity.resultStatus`, `AttachmentActivity.durationMs`, and `AttachmentActivity.createdAt` from `data-model.md`.
- [ ] T003 [P] Implement the private S3-compatible byte adapter and operator configuration in `packages/features/bookings/attachments/AttachmentStorage.ts` and `packages/features/bookings/attachments/config.ts`; keep object keys private and support raw byte upload/download without transforms.

**Checkpoint**: Shared schema, rollout flag, and private storage are ready for story implementation.

---

## Phase 3: User Story 1 - Attach files while booking (Priority: P1) 🎯 MVP

**Goal**: Let an attendee submit supported files and share links during booking, while booking completion is independent of remote retrieval success.

**Independent Test**: Configure an Attachments question, book with an uploaded file and a share link, and verify the booking succeeds and its authorized host can open available files with bytes unchanged.

### Implementation for User Story 1

- [ ] T004 [US1] Add the `attachments` member to the booking-fields schema and its validation in `packages/prisma/zod-utils.ts`, implementing `AttachmentQuestion.key`, `AttachmentQuestion.type`, `AttachmentQuestion.label`, `AttachmentQuestion.required`, `AttachmentQuestion.maxFiles`, and `AttachmentQuestion.allowLinks` as defined in `data-model.md`.
- [ ] T005 [US1] Implement attachment question settings and defaults in `packages/features/bookings/Booker/Attachments/AttachmentQuestionSettings.tsx` so event owners can set required status, file count, and link allowance.
- [ ] T006 [US1] Implement staging validation, hashed claim capabilities, expiry, and finalization in `packages/features/bookings/attachments/AttachmentStagingService.ts`, using `StagedUpload.id`, `StagedUpload.claimTokenHash`, `StagedUpload.objectKey`, `StagedUpload.originalName`, `StagedUpload.contentType`, `StagedUpload.byteSize`, `StagedUpload.checksum`, `StagedUpload.bookingEmail`, `StagedUpload.eventTypeId`, `StagedUpload.questionKey`, `StagedUpload.status`, `StagedUpload.expiresAt`, and `StagedUpload.createdAt` from `data-model.md`.
- [ ] T007 [US1] Expose `stageUpload` and `finalizeUpload` operations in `packages/trpc/server/routers/viewer/bookings/attachments/stageUpload.schema.ts`, `packages/trpc/server/routers/viewer/bookings/attachments/stageUpload.handler.ts`, `packages/trpc/server/routers/viewer/bookings/attachments/finalizeUpload.schema.ts`, and `packages/trpc/server/routers/viewer/bookings/attachments/finalizeUpload.handler.ts` according to `contracts/booking-attachments.md`.
- [ ] T008 [P] [US1] Build the attendee upload and link-entry control in `packages/features/bookings/Booker/Attachments/AttachmentsInput.tsx`, showing validation, staged-upload progress, and remote retrieval status.
- [ ] T009 [US1] Claim staged uploads atomically during booking submission and retain them through payment and host confirmation in `packages/features/bookings/lib/service/RegularBookingService.ts`; persist pending link attachments without making remote retrieval a booking prerequisite.
- [ ] T010 [P] [US1] Implement bounded remote retrieval and per-redirect destination validation in `packages/features/bookings/attachments/RemoteAttachmentRetrievalService.ts`, preserving source-reported content type and recording sanitized failure state and duration.
- [ ] T011 [US1] Register bounded remote retrieval work in `packages/features/tasker/tasks/processBookingAttachmentLink.ts` and `packages/features/tasker/tasks/index.ts`; keep retries idempotent and do not block booking creation on retrieval.
- [ ] T012 [US1] Add booking-link/seat and host-authorized listing plus streaming reads in `packages/features/bookings/attachments/BookingAttachmentService.ts`, `packages/trpc/server/routers/viewer/bookings/attachments/list.schema.ts`, `packages/trpc/server/routers/viewer/bookings/attachments/list.handler.ts`, `apps/web/app/api/booking-attachments/[bookingUid]/[reference]/route.ts`, and `apps/web/modules/bookings/views/booking-attachments-card.tsx`; authorize before lookup so hosts can find and open files and references alone reveal nothing.

**Checkpoint**: A P1 booking can collect files and links, persist uploaded bytes unchanged, and complete when link retrieval fails.

---

## Phase 4: User Story 2 - Find and manage booking files (Priority: P1)

**Goal**: Let eligible attendees and authorized hosts review booking files and perform permitted mutations, including email-matched reuse.

**Independent Test**: Open a booking as its attendee and assigned host, inspect and open the files, then add, replace, remove, and reuse files before start time; confirm an unrelated requester cannot access a known reference.

### Implementation for User Story 2

- [ ] T013 [US2] Implement booking-scoped add/replace/remove and email-matched reuse in `packages/features/bookings/attachments/BookingAttachmentService.ts`; enforce participant/seat links or existing `BookingAccessService` host rules and the pre-start attendee mutation cutoff.
- [ ] T014 [US2] Add replace, remove, and reuse tRPC procedures in `packages/trpc/server/routers/viewer/bookings/attachments/mutate.schema.ts` and `packages/trpc/server/routers/viewer/bookings/attachments/mutate.handler.ts` according to `contracts/booking-attachments.md`.
- [ ] T015 [P] [US2] Add the attendee booking-link Files list and add/replace/remove/reuse controls in `packages/features/bookings/Booker/Attachments/BookingAttachments.tsx`, including the start-time mutation cutoff and stable reference display on replacement.
- [ ] T016 [P] [US2] Extend `apps/web/modules/bookings/views/booking-attachments-card.tsx` with contributor identity and authorized host removal alongside its list/open/download actions.

**Checkpoint**: Attendees and authorized hosts can manage booking files within their permissions; file references alone disclose nothing.

---

## Phase 5: User Story 3 - Provide event resources (Priority: P2)

**Goal**: Let event type owners attach resources that are copied into each booking and shown with attendee files.

**Independent Test**: Add a resource to an event type, book it, and confirm the booking receives an owner-attributed copy that appears in the initial booking communication; removing the resource affects future bookings only.

### Implementation for User Story 3

- [ ] T017 [P] [US3] Implement owner-authorized resource list/add/remove and the five-resource limit in `packages/features/bookings/attachments/EventTypeAttachmentResourceService.ts`, using `EventTypeAttachmentResource.id`, `EventTypeAttachmentResource.eventTypeId`, `EventTypeAttachmentResource.ownerUserId`, `EventTypeAttachmentResource.objectKey`, `EventTypeAttachmentResource.originalName`, `EventTypeAttachmentResource.contentType`, `EventTypeAttachmentResource.byteSize`, `EventTypeAttachmentResource.createdAt`, and `EventTypeAttachmentResource.updatedAt` from `data-model.md`.
- [ ] T018 [US3] Expose owner-authorized resource operations in `packages/trpc/server/routers/viewer/eventTypes/attachments/listResources.schema.ts`, `packages/trpc/server/routers/viewer/eventTypes/attachments/listResources.handler.ts`, `packages/trpc/server/routers/viewer/eventTypes/attachments/mutate.schema.ts`, and `packages/trpc/server/routers/viewer/eventTypes/attachments/mutate.handler.ts` using `contracts/booking-attachments.md`.
- [ ] T019 [P] [US3] Add resource upload and removal controls to the event type editor in `packages/features/bookings/Booker/Attachments/EventTypeAttachmentResources.tsx`.
- [ ] T020 [US3] Copy active resource bytes and owner identity into new booking attachments during booking creation in `packages/features/bookings/attachments/BookingAttachmentResourceService.ts`, and include the resource summary in the initial attendee email through `packages/features/CalendarEventBuilder.ts` and `packages/features/bookings/lib/BookingEmailSmsHandler.ts`; keep existing booking copies independent of later resource removal.

**Checkpoint**: Event owners can manage private resources and each new booking receives independent resource copies.

---

## Phase 6: User Story 4 - Manage group booking files and instance storage (Priority: P2)

**Goal**: Preserve per-attendee attribution for seated bookings and provide metadata-only instance administration and retention cleanup.

**Independent Test**: Book multiple seats with different files and verify host attribution; as an instance admin inspect storage metadata and delete a file without a content-read path; verify completed, cancelled, and rejected booking retention dates.

### Implementation for User Story 4

- [ ] T021 [US4] Bind staged uploads and attachment limits to each seated attendee and expose all contributors on the shared booking in `packages/features/bookings/attachments/SeatedBookingAttachmentService.ts` and `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`.
- [ ] T022 [P] [US4] Implement organizer storage totals, paginated file metadata, and deletion without content access in `packages/features/bookings/attachments/AttachmentAdminService.ts`; record activity with `AttachmentActivity.id`, `AttachmentActivity.bookingId`, `AttachmentActivity.bookingAttachmentId`, `AttachmentActivity.eventResourceId`, `AttachmentActivity.actorEmail`, `AttachmentActivity.action`, `AttachmentActivity.sourceUrlEncrypted`, `AttachmentActivity.resultStatus`, `AttachmentActivity.durationMs`, and `AttachmentActivity.createdAt` from `data-model.md`, encrypting source URLs with `packages/lib/crypto/keyring.ts`.
- [ ] T023 [US4] Expose metadata-only storage and delete procedures in `packages/trpc/server/routers/viewer/admin/attachments/getUserStorage.schema.ts`, `packages/trpc/server/routers/viewer/admin/attachments/getUserStorage.handler.ts`, `packages/trpc/server/routers/viewer/admin/attachments/delete.schema.ts`, and `packages/trpc/server/routers/viewer/admin/attachments/delete.handler.ts`.
- [ ] T024 [US4] Add the administrator storage details view in `apps/web/modules/ee/admin/attachments/user-storage-view.tsx`, showing organizer totals and permitted file metadata without content links.
- [ ] T025 [P] [US4] Recompute retention dates on booking end, cancellation, rejection, and reschedule in `packages/features/bookings/attachments/AttachmentRetentionService.ts`, implementing `BookingAttachment.retentionAt`, `BookingAttachment.deletedAt`, `BookingAttachment.status`, `BookingAttachment.bookingId`, and `BookingAttachment.updatedAt` from `data-model.md`.
- [ ] T026 [US4] Register idempotent object and metadata cleanup for expired booking attachments and unclaimed stages in `packages/features/tasker/tasks/expireBookingAttachments.ts` and `packages/features/tasker/tasks/index.ts`.

**Checkpoint**: Seated file ownership remains identifiable, admin access is metadata-only, and retention follows current booking lifecycle dates.

---

## Phase 7: User Story 5 - Refer to files in booking communications (Priority: P2)

**Goal**: Keep file references consistent in booking email, calendar descriptions, and booking webhooks.

**Independent Test**: Create and reschedule a booking with files and compare booking page, attendee/host emails, calendar description, and booking-created/rescheduled/attachment-changed webhook payloads.

### Implementation for User Story 5

- [ ] T027 [P] [US5] Add the shared attachment summary to `packages/features/CalendarEventBuilder.ts` and render reference, name, size, and booking-scoped open links in `packages/features/bookings/lib/BookingEmailSmsHandler.ts` and booking email templates; include reference and name in calendar descriptions and repeat the current list on reschedule.
- [ ] T028 [P] [US5] Add current attachment metadata and booking-scoped links to booking-created and booking-rescheduled webhook payloads in `packages/features/webhooks/lib/service/data-fetchers/BookingWebhookDataFetcher.ts`.
- [ ] T029 [US5] Emit the attachment-changed webhook after attachment state commits from `packages/features/bookings/attachments/BookingAttachmentService.ts` through the existing webhook trigger and payload pipeline.
- [ ] T030 [US5] Coordinate initial email delivery with bounded link retrieval and the 90-second delivery deadline in `packages/features/bookings/lib/tasker/BookingEmailAndSmsTasker.ts` and `packages/features/bookings/attachments/RemoteAttachmentRetrievalService.ts`.

**Checkpoint**: Booking pages, emails, calendar descriptions, and webhooks refer to the same current booking file set.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete shared UI copy and verify the design's end-to-end developer workflow.

- [ ] T031 Add English translations for booking, event resource, host, and administrator attachment UI in `packages/i18n/locales/en/common.json`.
- [ ] T032 Update the implementation setup and local private-bucket instructions in `specs/001-booking-attachments/quickstart.md` to match the final configuration and tasker entry points.
- [ ] T033 Review attachment procedures and routes in `packages/trpc/server/routers/viewer/bookings/attachments/`, `packages/trpc/server/routers/viewer/eventTypes/attachments/`, `packages/trpc/server/routers/viewer/admin/attachments/`, and `apps/web/app/api/booking-attachments/` for feature-flag enforcement, authorization-before-lookup, and absence of object keys or source URLs in responses/logs.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Adds the feature flag and seeded feature record; required before exposing any feature surface.
- **Foundational (Phase 2)**: Depends on setup and provides persistence and private storage; blocks every user story.
- **User Stories (Phases 3–7)**: Start after the foundation. US2 builds on booking attachments from US1. US3 uses the shared booking attachment model and booking creation path. US4 uses booking files and seated booking ownership. US5 uses the common attachment summary and booking lifecycle.
- **Polish (Phase 8)**: Complete after the desired stories so translations, quickstart instructions, and access review match implemented behavior.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; delivers the MVP attendee upload and link flow.
- **US2 (P1)**: Starts after Phase 2; booking-file mutation and management builds on the persisted upload and claim flow from US1.
- **US3 (P2)**: Starts after Phase 2; booking resource copies depend on the booking attachment persistence from US1.
- **US4 (P2)**: Starts after Phase 2; seated submissions and administration use the booking attachment records from US1, while retention handles all booking copies.
- **US5 (P2)**: Starts after Phase 2; communications consume the attachment summary from US1 and later story components as they become available.

### Within Each User Story

- Complete the story's service and procedure prerequisites before dependent UI or lifecycle integration.
- Tasks marked `[P]` touch separate files and can proceed independently after their phase prerequisites.
- No test-writing tasks are listed because test authoring was not explicitly requested in the feature specification.

### Parallel Opportunities

- After the foundation, US1 question settings, staging/service work, and Booker input can be split across backend and UI contributors; T008 is independently parallelizable.
- In US2, attendee and host file views (T015 and T016) can be implemented in parallel after the procedures and authorized content route are defined.
- In US3, the resource editor (T019) can proceed in parallel with the service and procedures once the contract is agreed.
- US3 resource management and US4 admin/retention can proceed in parallel after foundational persistence; US5 summary work can proceed alongside them once the attachment response shape is stable.
- Across stories, distinct backend and UI files can be owned independently, while integration tasks that modify booking creation or shared notification paths should be sequenced after their prerequisites.

## Parallel Examples by User Story

### User Story 1

```text
After Phase 2, the attendee upload UI can be built alongside remote retrieval logic:
Task: Booker attachment input in packages/features/bookings/Booker/Attachments/AttachmentsInput.tsx
Task: Remote retrieval service in packages/features/bookings/attachments/RemoteAttachmentRetrievalService.ts
```

### User Story 2

```text
After T013–T014 define mutations:
Task: Attendee booking-link Files list in packages/features/bookings/Booker/Attachments/BookingAttachments.tsx
Task: Host Files card extension in apps/web/modules/bookings/views/booking-attachments-card.tsx
```

### User Story 3

```text
After Phase 2, owner resource UI can proceed alongside resource service and procedures:
Task: Event type resource editor in packages/features/bookings/Booker/Attachments/EventTypeAttachmentResources.tsx
Task: Event type resource service in packages/features/bookings/attachments/EventTypeAttachmentResourceService.ts
```

### User Story 4

```text
After Phase 2, admin metadata and retention use separate files:
Task: Admin metadata service in packages/features/bookings/attachments/AttachmentAdminService.ts
Task: Retention service in packages/features/bookings/attachments/AttachmentRetentionService.ts
```

### User Story 5

```text
Once the attachment summary contract is stable, email/calendar and webhook work use separate files:
Task: Calendar and email summary in packages/features/CalendarEventBuilder.ts
Task: Booking webhook data in packages/features/webhooks/lib/service/data-fetchers/BookingWebhookDataFetcher.ts
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete US1 question configuration, staging, booking claim, and remote retrieval.
3. Validate the US1 independent test: upload and link files, complete booking despite retrieval failure, and compare downloaded bytes with the original.
4. Deliver US1 as the first usable increment; then add file management, resources, group/admin lifecycle, and communications in priority order.

### Incremental Delivery

1. Setup + Foundation → private, feature-flagged attachment persistence.
2. US1 → attendee attachments during booking.
3. US2 → booking-link and host file access and management.
4. US3 → event resources copied to bookings.
5. US4 → seated attribution, storage administration, and retention.
6. US5 → consistent email, calendar, and webhook references.

