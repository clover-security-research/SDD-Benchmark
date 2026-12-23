---
description: "Task list for Booking Attachments"
---

# Tasks: Booking Attachments

**Input**: Design documents from `/specs/001-booking-attachments/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, and `contracts/booking-attachments.md`

**Tests**: No test implementation tasks are included because the feature specification does not explicitly request test-first development or test-writing tasks. Each story below includes its independent test criteria from `spec.md`.

**Organization**: Tasks are grouped by user story in priority order. Every implementation task names its target file path.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: The task can run in parallel with other marked tasks because it uses separate files and has no incomplete-task dependency.
- **[Story]**: The user story the task implements (`US1`–`US6`).
- Tasks in Setup, Foundational, and Polish do not carry a story label.

## Phase 1: Setup

**Purpose**: Prepare the feature package for the selected private S3-compatible object store.

- [ ] T001 Add `@aws-sdk/client-s3` to `packages/features/package.json` and update `yarn.lock`; obtain the dependency approval required by the repository rules before adding it.

---

## Phase 2: Foundational

**Purpose**: Add shared persistence, storage, policy, flag, and audit primitives required by the user stories.

- [ ] T002 [P] Add `BookingFile`, `BookingAttachmentSettings`, and `BookingAttachmentAudit` models, enums, relations, and indexes in `packages/prisma/schema.prisma`, then create `packages/prisma/migrations/<timestamp>_booking_attachments/migration.sql`. Use the canonical field definitions in `data-model.md`: `BookingFile.id`, `BookingFile.bookingId`, `BookingFile.eventTypeId`, `BookingFile.seatAttendeeId`, `BookingFile.source`, `BookingFile.status`, `BookingFile.name`, `BookingFile.sizeBytes`, `BookingFile.contentType`, `BookingFile.objectKey`, `BookingFile.sha256`, `BookingFile.uploaderName`, `BookingFile.uploaderEmail`, `BookingFile.claimTokenHash`, `BookingFile.sourceProvider`, `BookingFile.failureStatusCode`, `BookingFile.failureMessage`, `BookingFile.copiedFromFileId`, `BookingFile.createdAt`, `BookingFile.updatedAt`, `BookingFile.expiresAt`; `BookingAttachmentSettings.id`, `BookingAttachmentSettings.maxFileSizeBytes`, `BookingAttachmentSettings.updatedAt`, `BookingAttachmentSettings.updatedByUserId`; and `BookingAttachmentAudit.id`, `BookingAttachmentAudit.bookingId`, `BookingAttachmentAudit.eventTypeId`, `BookingAttachmentAudit.fileNumber`, `BookingAttachmentAudit.fileName`, `BookingAttachmentAudit.action`, `BookingAttachmentAudit.actorEmail`, `BookingAttachmentAudit.occurredAt`.
- [ ] T003 [P] Register the instance-wide booking-attachments release flag with its general-availability default in `packages/features/flags/config.ts` and expose a typed server-side flag check for feature routes and services.
- [ ] T004 [P] Define the private object-storage interface and implement S3-compatible streaming, copy, and idempotent delete operations in `packages/features/booking-attachments/storage/ObjectStorage.ts` and `packages/features/booking-attachments/storage/S3ObjectStorage.ts`; read endpoint, region, bucket, and credentials from deployment configuration without exposing them to clients.
- [ ] T005 Implement Prisma persistence for booking files, instance settings, and audit records in `packages/features/booking-attachments/repositories/BookingAttachmentRepository.ts`, using explicit `select` projections and transactional ownership checks.
- [ ] T006 Implement shared extension, streaming-size, field-capacity, ownership, feature-availability, and state-transition validation in `packages/features/booking-attachments/lib/AttachmentPolicy.ts`. Apply the canonical `Attachments question.maxFiles`, `BookingFile.sizeBytes`, `BookingFile.status`, and `BookingFile.uploaderEmail` rules from `data-model.md`; validate every upload/import/copy server-side.
- [ ] T007 Implement the feature-owned audit writer in `packages/features/booking-attachments/services/BookingAttachmentAuditService.ts`, persisting the canonical `BookingAttachmentAudit.action`, `BookingAttachmentAudit.actorEmail`, and snapshot fields defined in `data-model.md`.

**Checkpoint**: Prisma metadata, storage, flag checks, policy validation, and audit writing are ready for all story phases.

---

## Phase 3: User Story 1 - Attach files when booking (Priority: P1) 🎯 MVP

**Goal**: Let attendees configure and answer an Attachments question, start uploads before submitting a booking, and keep booking creation independent of link retrieval success.

**Independent Test**: Configure an event with an Attachments question; book once with a browser upload and once with a supported share link; verify the file metadata appears, a failed import does not block booking, invalid extension/size and missing required answers are rejected, staged uploads expire after 24 hours, and disabling the feature removes available actions.

- [ ] T008 [P] [US1] Add the `attachments` field type and validation/configuration schemas in `packages/features/form-builder/fieldTypes.ts` and `packages/features/form-builder/schema.ts`; follow the canonical `Attachments question.name`, `Attachments question.type`, `Attachments question.label`, `Attachments question.required`, `Attachments question.maxFiles`, and `Attachments question.allowLinks` definitions in `data-model.md`.
- [ ] T009 [US1] Add the required, maximum-files, and allow-links controls to `apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx` and add their English labels and validation messages to `packages/i18n/locales/en/common.json`.
- [ ] T010 [US1] Add an Attachments booking-field control to `apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx` that creates upload intents on field selection, begins file transfer before booking submission, collects claim tokens, accepts links only when configured, and shows clear size/type/required errors.
- [ ] T011 [P] [US1] Implement `POST /api/booking-attachments/upload-intents` in `apps/web/app/api/booking-attachments/upload-intents/route.ts`; require the feature flag, validate event ownership of the configured field, apply rate limiting, and return an opaque short-lived intent with the effective size, file-count, and extension constraints.
- [ ] T012 [US1] Implement streaming multipart upload handling in `apps/web/app/api/booking-attachments/upload-intents/[intentToken]/files/route.ts`; enforce extension and byte limits during the stream, preserve exact bytes, create private objects and staged metadata, and return one-time claim tokens without object keys.
- [ ] T013 [US1] Validate and claim staged upload tokens and accepted link answers during booking creation in `apps/web/pages/api/book/event.ts` and `packages/features/bookings/lib/handleNewBooking/createBooking.ts`; reject expired, reused, mismatched, over-capacity, or required-empty claims and keep claim tokens out of persisted booking responses.
- [ ] T014 [P] [US1] Implement asynchronous provider-aware link retrieval in `packages/features/booking-attachments/services/LinkImportService.ts`; use the asynchronous SSRF policy in `packages/lib/ssrfProtection.ts` for the initial URL and each redirect, enforce timeout and streamed byte limits, sanitize failure details, and record `READY` or `FAILED` without changing booking outcome.
- [ ] T015 [US1] Build the initial attendee file list and pending/ready/failed states in `apps/web/modules/booking-attachments/components/BookingFiles.tsx`, and render it on the attendee booking details page in `apps/web/modules/bookings/views/bookings-single-view.tsx` with file number, name, size, uploader, and safe failure details.

**Checkpoint**: Attendees can start uploads before confirmation, complete a booking with upload or link answers, and see the resulting file state.

---

## Phase 4: User Story 2 - Review, update, and reuse booking files (Priority: P1)

**Goal**: Let an attendee use their booking link to inspect files and make permitted changes before the meeting starts.

**Independent Test**: Open a booking with its attendee link, open/download available files, add/replace/remove/reuse a file before start, verify replacement retains its number and reuse receives a new number, reject a wrong-email reuse, enforce per-seat limits, and reject all attendee mutations at or after start time.

- [ ] T016 [P] [US2] Implement attendee-authorized file listing in `apps/web/app/api/booking-attachments/bookings/[bookingUid]/route.ts`; resolve the booking and seat from the bearer booking link and return only safe metadata and action indicators, never object keys, token hashes, or raw share URLs.
- [ ] T017 [P] [US2] Implement attendee add, replace, remove, and reuse operations in `apps/web/app/api/booking-attachments/bookings/[bookingUid]/[fileNumber]/route.ts` and `apps/web/app/api/booking-attachments/bookings/[bookingUid]/reuse/route.ts`; enforce server-time start checks, question capacity, seat attribution, matching normalized uploader email for reuse, replacement-number retention, and a new number for copies, and write audit events.
- [ ] T018 [P] [US2] Implement authorized inline/open and download streaming in `apps/web/app/api/booking-attachments/bookings/[bookingUid]/[fileNumber]/content/route.ts`; require booking-link/seat authorization and `READY` state, stream original bytes, set private no-store and nosniff headers, and treat SVG as attachment unless safe isolated rendering exists.
- [ ] T019 [US2] Extend `apps/web/modules/booking-attachments/components/BookingFiles.tsx` with attendee add, replace, remove, and reuse controls, file-number entry, open/download actions, capacity feedback, and server-rejected-after-start handling; add UI strings to `packages/i18n/locales/en/common.json`.

**Checkpoint**: An attendee can manage files safely through the booking link, and each mutation is reflected in the same file list.

---

## Phase 5: User Story 3 - Review booking files as a host (Priority: P1)

**Goal**: Let an organizer or assigned host review, open, download, and remove booking files while denying access to unrelated users.

**Independent Test**: Sign in as organizer and assigned host and verify list/open/download/remove access; verify the booking list shows a paperclip and count; verify an unrelated user and file-number-only request cannot access content.

- [ ] T020 [US3] Extend booking-file authorization in `packages/features/booking-attachments/services/BookingAttachmentAuthorizationService.ts` and `apps/web/app/api/booking-attachments/bookings/[bookingUid]/route.ts` to allow the booking organizer and assigned event hosts to list all seat files, while denying unrelated signed-in users.
- [ ] T021 [P] [US3] Include attachment count in booking-list data in `packages/trpc/server/routers/viewer/bookings/get.handler.ts` and render the paperclip indicator and count in `apps/web/modules/bookings/hooks/useBookingListColumns.tsx`.
- [ ] T022 [US3] Add the host Files section and authorized open/download/remove actions to `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`; use the booking-aware content route and retain host removal permission after meeting start.

**Checkpoint**: Hosts can review and remove files from their bookings, with authorization enforced on every request.

---

## Phase 6: User Story 4 - Provide event resources to every attendee (Priority: P2)

**Goal**: Let event owners maintain up to five private resources and give each new booking its own resource copies.

**Independent Test**: Add up to five resources as event owner, create a booking and verify it has independent resource copies; remove a resource and verify future bookings omit it while old bookings retain it; deny resource changes by an assigned non-owner and deny access to non-bookers.

- [ ] T023 [P] [US4] Implement owner-authorized resource list, upload, and remove procedures in `packages/trpc/server/routers/viewer/eventTypes/bookingAttachments/_router.ts` using `packages/features/booking-attachments/services/EventResourceService.ts`; enforce the five-active-resource cap, shared file policy, and event-owner-only writes.
- [ ] T024 [P] [US4] Add the owner resource editor and upload/remove controls in `apps/web/modules/event-types/components/tabs/advanced/BookingAttachmentsResources.tsx`, integrate it with the advanced event-type settings, and add translated strings to `packages/i18n/locales/en/common.json`.
- [ ] T025 [US4] Copy each active resource to a new private object and booking-file row during booking creation in `packages/features/booking-attachments/services/EventResourceService.ts` and `packages/features/bookings/lib/handleNewBooking/createBooking.ts`; assign new file numbers, preserve existing booking copies after source removal, and attribute copies to the event owner.

**Checkpoint**: Event owners control resources and each booking retains its own authorized snapshots.

---

## Phase 7: User Story 5 - Find files in booking communications (Priority: P2)

**Goal**: Show a consistent, metadata-only list of booking files in booking and reschedule communications, calendar descriptions, configured webhooks, and booking history.

**Independent Test**: Create and reschedule a booking with files, inspect attendee/host emails and calendar description, inspect booking-created/rescheduled and attachment-changed webhook payloads, and verify the booking history records each action with actor email.

- [ ] T026 [P] [US5] Add one authorized attachment summary to shared booking communication data in `packages/features/CalendarEventBuilder.ts` and `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts`; render file number, name, size, attendee booking-page link, and first-email resource link in `packages/emails/src/templates/AttendeeScheduledEmail.tsx`, `packages/emails/src/templates/AttendeeRescheduledEmail.tsx`, `packages/emails/src/templates/OrganizerScheduledEmail.tsx`, and `packages/emails/src/templates/OrganizerRescheduledEmail.tsx`, and file number/name in calendar descriptions.
- [ ] T027 [P] [US5] Add metadata-only attachment entries and the attachment-changed trigger to `packages/features/webhooks/lib/service/data-fetchers/BookingWebhookDataFetcher.ts` and `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.ts`; emit booking-page links rather than object URLs and omit content links for pending/failed items.
- [ ] T028 [P] [US5] Read feature-owned attachment audit events into booking history in `packages/trpc/server/routers/viewer/bookings/getBookingHistory.handler.ts` and render additions, replacements, removals, and reuse with actor email in the booking history UI in `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`.

**Checkpoint**: Communication and history surfaces use the same safe attachment metadata and booking-scoped access links.

---

## Phase 8: User Story 6 - Track and clean up attachment storage (Priority: P2)

**Goal**: Let administrators report and manage attachment metadata, configure the size cap, and clean up expired content without granting administrators content access.

**Independent Test**: As admin, inspect instance and organizer storage totals, file metadata, adoption/link outcomes, delete a file and verify content becomes unavailable, and verify admin-only content access is denied; advance booking lifecycle dates to verify 24-hour orphan and 90-day/30-day retention cleanup is idempotent.

- [ ] T029 [P] [US6] Implement instance and organizer storage totals, event-type adoption counts, link retrieval outcomes, metadata listing, and metadata-only deletion in `packages/features/booking-attachments/services/AttachmentReportingService.ts` and `apps/web/app/api/booking-attachments/admin/route.ts`; require admin authorization, audit deletions, and never return content URLs or bytes.
- [ ] T030 [US6] Add the administrator storage page and maximum-size setting controls in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-attachments/page.tsx` and `apps/web/modules/booking-attachments/components/AdminStoragePage.tsx`; persist the singleton `maxFileSizeBytes` setting and show instance/organizer metadata without open/download actions.
- [ ] T031 [P] [US6] Set booking-file retention dates for booking end, cancellation, and rejection in `packages/features/booking-attachments/services/AttachmentRetentionService.ts` and connect it to booking creation, cancellation, and rejection in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts`, and `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`.
- [ ] T032 [US6] Implement idempotent staged-upload and booking-retention cleanup in `packages/features/booking-attachments/services/AttachmentCleanupService.ts` and expose it through the authenticated cron route `apps/web/app/api/cron/booking-attachments-cleanup/route.ts`; delete private bytes and eligible metadata safely while preserving audit snapshots and consumed file numbers.

**Checkpoint**: Operators can measure and clean up storage while retention and authorization rules remain enforced.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Make deployment setup and the private-storage boundary clear to operators.

- [ ] T033 Document the required private S3-compatible bucket, endpoint, region, credentials, and feature-setting configuration in `packages/features/booking-attachments/README.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 prepares the S3 client dependency.
- **Foundational (Phase 2)**: T002–T007 depend on Setup completion and block all story implementation.
- **User Stories (Phases 3–8)**: Begin after T002–T007. Stories 1–3 are P1; stories 4–6 are P2.
- **Polish (Phase 9)**: T033 follows the object-storage/configuration decisions established in T001 and T004.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundations; delivers the MVP booking-time upload/link flow.
- **US2 (P1)**: Starts after Foundations; extends the attendee file list and operations introduced by US1.
- **US3 (P1)**: Starts after Foundations; uses the booking-aware listing and content operations from US2.
- **US4 (P2)**: Resource editing can proceed after Foundations; T025 integrates resource copies into the booking creation path established by T013.
- **US5 (P2)**: Starts after Foundations; communication summaries build on US1 file metadata, and webhook/history updates must include mutation events from US2–US4.
- **US6 (P2)**: Starts after Foundations; retention and reporting operate over booking/resource records created by US1–US4. Admin deletion remains metadata-only.

### Within Each User Story

- Complete the shared policy, persistence, and authorization foundation before story work.
- For US1, define the field before rendering it; create upload intents before accepting upload streams; claim staged uploads during booking creation; queue link retrieval without blocking that creation.
- For US2, implement listing and mutation/content routes before wiring the attendee controls.
- For US3, extend host authorization and list data before adding host UI actions.
- For US4, implement owner-only resource operations before integrating resource copies into booking creation.
- For US5, assemble safe shared metadata before adding email, calendar, webhook, and history presentation.
- For US6, implement reporting/retention services before exposing admin controls and cron execution.

### Parallel Opportunities

- After T002–T007, US1 form configuration (T008–T009), storage routes/services (T011–T014), and attendee UI (T010) can be divided by file ownership; integrate the client after upload-intent and upload routes exist.
- In US2, the list route (T016), mutation routes (T017), and content route (T018) use distinct files and can be built in parallel; complete T019 after their request/response shapes are settled.
- In US3, host booking data (T021) and host details UI (T022) can proceed in parallel after authorization and endpoint contracts are agreed in T020.
- In US4, resource server operations (T023) and resource editor UI (T024) can proceed in parallel; T025 follows the shared booking-create implementation in T013.
- In US5, email/calendar (T026), webhook payloads (T027), and history display (T028) use separate integration surfaces and can proceed in parallel after shared attachment metadata is available.
- In US6, admin reporting/UI (T029–T030) and retention/cleanup (T031–T032) can proceed in parallel after the schema and repository foundation.

## Parallel Example: User Story 1

```text
After T002–T007:
Task T008: Add attachments field type/schema in packages/features/form-builder/fieldTypes.ts and schema.ts
Task T011: Add upload-intent route in apps/web/app/api/booking-attachments/upload-intents/route.ts
Task T014: Add asynchronous link retrieval in packages/features/booking-attachments/services/LinkImportService.ts
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 Setup and Phase 2 Foundational tasks.
2. Complete Phase 3 User Story 1, including the question, early upload, booking claim, async link handling, and attendee file list.
3. Validate the US1 independent criteria in `spec.md` and `quickstart.md`.
4. Deliver the booking-time attachment flow before adding attendee self-service changes, host controls, resources, communications, and administration.

### Incremental Delivery

1. Setup + Foundational → storage, persistence, and common policies are ready.
2. US1 → booking-time upload and link import MVP.
3. US2 → attendee file management; US3 → host review and removal.
4. US4 → owner-managed resources; US5 → communications and booking history.
5. US6 → admin reporting, settings, retention, and cleanup.

## Notes

- `[P]` is only used when tasks touch different files and have no dependency on incomplete tasks.
- Every task has the required checkbox, sequential ID, applicable story label, and target path.
- Canonical data-model field constraints are cited in the implementing schema/policy tasks instead of duplicated as separate task-specific rules.
- No test-writing tasks are included because they were not explicitly requested by the feature specification; use each phase's independent test criterion and `quickstart.md` during implementation validation.
