---

description: "Task list for Booking Attachments"
---

# Tasks: Booking Attachments

**Input**: Design documents from `/specs/001-booking-attachments/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification states its security and fidelity criteria (SC-003, SC-008 to SC-012) as test outcomes, plan.md sets a coverage target of at least 80% of new code, and research.md D18 defines the test approach. Test tasks sit next to the code they cover and ship in the same pull request; they are not written test-first.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Yarn/Turbo monorepo, paths relative to the repository root (plan.md → Project Structure):

- Domain slice: `packages/features/attachments/` (`repositories/`, `services/`, `lib/`, `di/`)
- Shared pure code and DTOs: `packages/lib/bookings/attachments/`, `packages/lib/dto/`
- tRPC: `packages/trpc/server/routers/{viewer,publicViewer}/`
- Byte routes: `apps/web/app/api/attachments/`
- UI and tRPC hooks: `apps/web/modules/attachments/`
- Unit tests are `*.test.ts` next to the source; database tests are `*.integration-test.ts`

## Rules every task must follow

- The twelve invariants in plan.md → "Design notes that tasks must preserve" apply to every task. Tasks name the ones they are most likely to break as "invariant N".
- Field constraints are defined once, in data-model.md. Tasks cite them as `Entity.field` and do not restate them.
- Repository rules in `CLAUDE.md` and `agents/rules/` apply: `select` not `include`, Prisma only in repositories, DI through `moduleLoader`, `ErrorWithCode` outside tRPC routers, DTOs from `packages/lib/dto`, every UI string in `packages/i18n/locales/en/common.json`, no `as any`, no barrel imports.
- Everything ships behind the `booking-attachments` flag, which stays disabled until the last pull request.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The slice skeleton, the feature switch and operator configuration

- [X] T001 Create the slice skeleton `packages/features/attachments/{repositories,services,lib/storage,lib/link-import,di}` with `packages/features/attachments/di/tokens.ts` exporting `ATTACHMENTS_DI_TOKENS`, and spread it into `packages/features/di/tokens.ts`
- [X] T002 [P] Add `"booking-attachments"` to `AppFlags` in `packages/features/flags/config.ts` and its default (off) in `apps/web/modules/feature-flags/hooks/useFlags.ts`
- [X] T003 [P] Declare the `ATTACHMENTS_*` variables listed in research.md D14 in `.env.example` (with the operator notes from D2 "Known limit" and D3 on body-size caps) and in `turbo.json`
- [X] T004 Implement `packages/features/attachments/lib/config.ts` with `config.test.ts`: reads the D14 variables once, server-only, defaults per D14, parses `ATTACHMENTS_LINK_ALLOWED_INTERNAL_HOSTS` into `host` / `host:port` entries, and exposes no serialisable credential values (FR-050)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, stored content, the file-type table, the rate limiter and activity-history plumbing that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema (pull request 1: schema only, needs sign-off per plan.md → Complexity Tracking)

- [X] T005 Add the new enums `AttachmentStorageBackend`, `AttachmentSource`, `AttachmentState`, `AttachmentFailureReason`, `AttachmentFileKind` and the added values of `WebhookTriggerEvents` and `BookingAuditAction` to `packages/prisma/schema.prisma`, with exactly the values in data-model.md → "New enums" and "Extended enums"
- [X] T006 Add models `AttachmentContent` and `AttachmentBlob` to `packages/prisma/schema.prisma` per data-model.md: `AttachmentContent.id`, `AttachmentContent.backend`, `AttachmentContent.sizeBytes`, `AttachmentContent.sha256`, `AttachmentContent.createdAt`, `AttachmentContent.deleteRequestedAt`, `AttachmentBlob.contentId`, `AttachmentBlob.data`, with the relations listed there
- [X] T007 Add model `AttachmentUpload` to `packages/prisma/schema.prisma` per data-model.md: `AttachmentUpload.id`, `AttachmentUpload.refHash`, `AttachmentUpload.eventTypeId`, `AttachmentUpload.contentId`, `AttachmentUpload.fileName`, `AttachmentUpload.fileKind`, `AttachmentUpload.inlineSafe`, `AttachmentUpload.reportedContentType`, `AttachmentUpload.sizeBytes`, `AttachmentUpload.visitorHash`, `AttachmentUpload.createdAt`, `AttachmentUpload.expiresAt`, `AttachmentUpload.consumedAt`, its three indexes, and the `EventType.attachmentUploads` relation
- [X] T008 Add model `BookingAttachment` to `packages/prisma/schema.prisma` per data-model.md: `BookingAttachment.id`, `BookingAttachment.bookingId`, `BookingAttachment.recurringEventId`, `BookingAttachment.seatReferenceUid`, `BookingAttachment.seatCancelledAt`, `BookingAttachment.closedAt`, `BookingAttachment.source`, `BookingAttachment.state`, `BookingAttachment.failureReason`, `BookingAttachment.contentId`, `BookingAttachment.fileName`, `BookingAttachment.fileKind`, `BookingAttachment.inlineSafe`, `BookingAttachment.reportedContentType`, `BookingAttachment.sizeBytes`, `BookingAttachment.sourceUrl`, `BookingAttachment.sourceHost`, `BookingAttachment.importStartedAt`, `BookingAttachment.importDurationMs`, `BookingAttachment.addedByName`, `BookingAttachment.addedByEmail`, `BookingAttachment.addedByUserId`, `BookingAttachment.openCount`, `BookingAttachment.createdAt`, `BookingAttachment.updatedAt`, its six indexes, and the `Booking.attachments` relation
- [X] T009 Add models `EventTypeResource` and `AttachmentRateLimit` to `packages/prisma/schema.prisma` per data-model.md: `EventTypeResource.id`, `EventTypeResource.eventTypeId`, `EventTypeResource.contentId`, `EventTypeResource.fileName`, `EventTypeResource.fileKind`, `EventTypeResource.inlineSafe`, `EventTypeResource.reportedContentType`, `EventTypeResource.sizeBytes`, `EventTypeResource.position`, `EventTypeResource.uploadedByUserId`, `EventTypeResource.createdAt`, `AttachmentRateLimit.key`, `AttachmentRateLimit.windowStart`, `AttachmentRateLimit.count` (composite id), and the `EventType.resources` relation
- [X] T010 Create the migration `packages/prisma/migrations/<timestamp>_add_booking_attachments/migration.sql` for T005–T009, including the `Feature` seed row `booking-attachments` (disabled, pattern in `agents/rules/data-prisma-feature-flags.md`), then run `yarn prisma generate`

### DTOs and pure rules

- [X] T011 [P] Create `packages/lib/dto/BookingAttachmentDto.ts`, `packages/lib/dto/EventTypeResourceDto.ts`, `packages/lib/dto/AdminStorageFileDto.ts` and `packages/lib/dto/AttachmentQuestionDto.ts` with Zod schemas, fields exactly as data-model.md → "DTOs", string-literal unions for kind, state, source and failure reason, no Prisma imports
- [X] T012 [P] Implement `packages/features/attachments/lib/fileKinds.ts` with `fileKinds.test.ts`: extension → `AttachmentFileKind` (data-model.md → "Validation rules", FR-004 row) and kind → canonical content type and inline eligibility (research.md D5 table); the test covers every kind and every refused extension class (invariant 6)
- [X] T013 [P] Implement `packages/features/attachments/lib/normalizeFileName.ts` with `normalizeFileName.test.ts` per data-model.md → "Validation rules" (FR-007 row); cases: path separators, control and bidi-override characters, over-long names, empty result, names differing only by case
- [X] T014 [P] Implement `packages/features/attachments/lib/sniffInlineSafe.ts` with `sniffInlineSafe.test.ts`: leading-byte match for PDF, PNG, JPEG, GIF, WebP only; HTML named `.pdf` or `.png` and every other kind return false (research.md D5)
- [X] T015 [P] Implement `packages/lib/bookings/attachments/toInertText.ts` with `toInertText.test.ts` for surfaces without automatic escaping (contracts/webhooks.md → "Text safety")

### Stored content

- [X] T016 Define the interface in `packages/features/attachments/lib/storage/AttachmentStorage.ts` (`put(stream, { maxBytes })` returning key, `sizeBytes` and `sha256`; `get`; `delete`) and implement `packages/features/attachments/lib/storage/DatabaseAttachmentStorage.ts`, the only code that selects `AttachmentBlob.data`; `put` counts received bytes, aborts past `maxBytes`, refuses zero bytes (data-model.md → "Validation rules", FR-005 row) and computes the digest while receiving
- [X] T017 Implement `packages/features/attachments/repositories/AttachmentContentRepository.ts`: create, find by id, lock-and-add-reference, delete-if-unreferenced with the content row locked, stamp `AttachmentContent.deleteRequestedAt`, find unreferenced in batches; no update path (research.md D2 "Deletion mechanics")
- [X] T018 Implement `packages/features/attachments/lib/storage/AttachmentStorageFactory.ts` choosing the backend once from `config.ts` (database only for now; the S3 branch is T115) and add `packages/features/attachments/di/AttachmentStorage.module.ts` and `packages/features/attachments/di/AttachmentContentRepository.module.ts`
- [X] T019 Add `packages/features/attachments/lib/storage/DatabaseAttachmentStorage.integration-test.ts`: bytes read back are identical for every accepted kind including binary and zero-padded content (SC-003), over-limit and empty bodies are refused and leave nothing stored, and releasing the last reference removes the content and blob rows

### Rate limiter

- [X] T020 [P] Implement `packages/features/attachments/repositories/AttachmentRateLimitRepository.ts` (single-statement increment and delete-old-windows per data-model.md → `AttachmentRateLimit`) and `packages/features/attachments/services/AttachmentRateLimitService.ts` with `AttachmentRateLimitService.test.ts`: fixed windows, `piiHasher`-hashed identifiers, limits from research.md D11 and D13, refusal when the counter cannot be read (invariant 10); add `packages/features/attachments/di/AttachmentRateLimitService.module.ts`

### Activity history (FR-051)

- [X] T021 [P] Create `packages/features/booking-audit/lib/actions/FileAddedAuditActionService.ts`, `FileReplacedAuditActionService.ts`, `FileRemovedAuditActionService.ts` and `FileReusedAuditActionService.ts` in the same directory, following `AttendeeAddedAuditActionService.ts`; action data is file number, name, size, `actorKind` and `verifiedBySignIn` per research.md D16, never the pasted link; add a test for each under `packages/features/booking-audit/lib/actions/__tests__/`
- [X] T022 Register the four actions in `packages/features/booking-audit/lib/service/BookingAuditActionServiceRegistry.ts` and `packages/features/booking-audit/lib/types/bookingAuditTask.ts`, and add `queueFileAddedAudit`, `queueFileReplacedAudit`, `queueFileRemovedAudit`, `queueFileReusedAudit` to `packages/features/booking-audit/lib/service/BookingAuditProducerService.interface.ts` and `packages/features/booking-audit/lib/service/BookingAuditTaskerProducerService.ts`
- [X] T023 Implement `packages/features/attachments/services/AttachmentNotificationService.ts` with `AttachmentNotificationService.test.ts` and `packages/features/attachments/di/AttachmentNotificationService.module.ts`: one `fileChanged({ booking, file, action, actor })` entry point that maps the actor per research.md D16 and queues the audit record; every later mutation calls this method, and webhook dispatch is added inside it by T104. Verify the open item in research.md about the audit consumer and the `booking-audit` flag and state the result in the pull request

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Attendee attaches files while booking (Priority: P1) 🎯 MVP

**Goal**: A host adds an Attachments question; an attendee uploads files while filling the form; confirming the booking attaches them

**Independent Test**: Add an Attachments question (max 3, required) to an event type, book it from a private window with two files, and confirm in the database (or, once US2 is in, as the host) that the booking has two `BookingAttachment` rows with different numbers and content digests equal to the uploaded files. Confirm the refusals in quickstart.md scenario 1.

### Attachments question (pull request 4)

- [X] T024 [US1] Add `attachments` to `fieldTypeEnum` and optional `maxFiles` and `allowLinks` to `baseFieldSchema` in `packages/prisma/zod-utils.ts` per data-model.md → "Changes to existing structures" (`EventType.bookingFields` row) and → "Validation rules" (FR-001 row), including refusal of a second `attachments` field
- [X] T025 [US1] Register the type in `packages/features/form-builder/fieldTypes.ts`, `packages/features/form-builder/propsTypes.ts` and `packages/features/form-builder/schema.ts`, and make `packages/features/bookings/lib/getBookingResponsesSchema.ts` treat it as carrying no response value and drop anything submitted under its name (contracts/trpc-api.md → "Booking submission" rule 7, invariant 4); extend `packages/features/bookings/lib/getBookingResponsesSchema.test.ts`
- [X] T026 [P] [US1] Add the type-level entries that exhaustive field-type maps need in `packages/platform/enums/event-types/field-type.ts`, `packages/platform/types/event-types/event-types_2024_06_14/outputs/booking-fields.output.ts` and `apps/api/v2/src/platform/event-types/event-types_2024_06_14/transformers/internal-to-api/booking-fields.ts`; API v2 input validation must still reject the type and existing outputs must not change (research.md D4 "API v2 / platform")
- [X] T027 [US1] Add the `maxFiles` and `allowLinks` editors and the one-question-per-event-type guard for the `attachments` type to `apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx`, with strings in `packages/i18n/locales/en/common.json`
- [X] T028 [US1] Omit `attachments` fields from the public event query while the switch is off in `packages/features/eventtypes/lib/getPublicEvent.ts` (contracts/trpc-api.md → "Booking form field")

### Uploading before submitting (pull request 3)

- [X] T029 [P] [US1] Implement `packages/features/attachments/repositories/AttachmentUploadRepository.ts`: create, atomic claim and release exactly as data-model.md → `AttachmentUpload` rules, delete by `AttachmentUpload.refHash`, pending counts and byte sums per `AttachmentUpload.visitorHash` and per `AttachmentUpload.eventTypeId`, find expired in batches; no method returns a pending upload's content
- [X] T030 [US1] Implement `packages/features/attachments/services/AttachmentUploadService.ts` and `packages/features/attachments/di/AttachmentUploadService.module.ts` + `AttachmentUploadService.container.ts`: preconditions and response of contracts/http-api.md → "POST `/api/attachments/uploads`", name from T013, kind from T012, `inlineSafe` from T014, quotas from research.md D13, reference generated and hashed per `AttachmentUpload.refHash`, `AttachmentUpload.expiresAt` set per data-model.md; a shared `receiveFile()` used later by add, replace and resources
- [X] T031 [US1] Implement `apps/web/app/api/attachments/uploads/route.ts` (`POST`, `DELETE`) wrapped in `defaultResponderForAppDir`: raw `application/octet-stream` body streamed to the service, early refusal on `Content-Length`, error codes per contracts/http-api.md → "Conventions"; confirm `/api/attachments/*` is outside the `apps/web/proxy.ts` matcher (research.md D3 "To verify")
- [X] T032 [P] [US1] Add `packages/features/attachments/services/AttachmentUploadService.integration-test.ts`: accepted and refused types, over-limit by received bytes with a lying `Content-Length`, empty file, switch off, event type without the question and unknown event type giving the same `NOT_ALLOWED`, per-visitor and per-event-type quotas, and no route or repository method that reads a pending upload back (FR-009)

### Intake at booking creation (pull request 5)

- [X] T033 [US1] Add the optional `attachments` array to `packages/features/bookings/lib/bookingCreateBodySchema.ts` per data-model.md → "Changes to existing structures" (booking request body row)
- [X] T034 [P] [US1] Implement `packages/features/attachments/repositories/BookingAttachmentRepository.ts` with the methods this story needs: create many, count attendee-added rows for a booking with the booking row locked, re-point `BookingAttachment.bookingId` for a reschedule, stamp `BookingAttachment.closedAt`; add `packages/features/attachments/di/BookingAttachmentRepository.module.ts`
- [X] T035 [US1] Implement `packages/features/attachments/services/BookingAttachmentIntakeService.ts` with DI module and container: rules 1–7 of contracts/trpc-api.md → "Booking submission" in the order validate → claim → (booking created by caller) → attach → release on failure (research.md D4, invariant 5); `BookingAttachment.addedByName` and `BookingAttachment.addedByEmail` taken from the booking (invariant 3); the pending row is deleted after attach; each attached file reported through `AttachmentNotificationService.fileChanged`
- [X] T036 [US1] Call intake from `packages/features/bookings/lib/service/RegularBookingService.ts`: validate and claim before the booking is created, attach after, release the claim when creation fails, skip on reschedule submissions
- [X] T037 [US1] Make `packages/features/bookings/lib/service/RecurringBookingService.ts` pass an internal, non-request option so only the first occurrence claims and attaches, with `BookingAttachment.recurringEventId` set (research.md D4 "Recurring")
- [X] T038 [US1] Move files to the new booking on reschedule in `packages/features/bookings/lib/service/RegularBookingService.ts` (numbers and content untouched, `BookingAttachment.closedAt` stays null; FR-042, research.md D10)
- [X] T039 [US1] Stamp `BookingAttachment.closedAt` when a booking is cancelled in `packages/features/bookings/lib/handleCancelBooking.ts` (not when the cancellation is a reschedule) and when it is rejected in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` (FR-044)
- [X] T040 [P] [US1] Add `packages/features/attachments/services/BookingAttachmentIntakeService.integration-test.ts`: each of rules 1–7, two concurrent submissions with the same reference (exactly one succeeds), a reference made for another event type, an expired reference, release after a failed booking, recurring series attaches once, reschedule keeps numbers, cancel and reject stamp `closedAt` while reschedule does not

### Booking page field (pull request 4)

- [X] T041 [P] [US1] Implement `apps/web/modules/attachments/hooks/useFileUpload.ts`: uploads each file as soon as it is selected, tracks progress and per-file errors by code, discards a removed file with `DELETE`
- [X] T042 [US1] Implement `apps/web/modules/attachments/components/AttachmentsField.tsx` (file picker limited to `maxFiles`, per-file status and remove, required validation) and register it in `apps/web/modules/form-builder/components/Components.tsx`; strings, including one message per upload error code, in `packages/i18n/locales/en/common.json`
- [X] T043 [US1] Carry the field's uploads in the top-level `attachments` array, not in `responses`, in `packages/features/bookings/lib/client/booking-event-form/booking-to-mutation-input-mapper.tsx`, and block Confirm while an upload is in progress
- [X] T044 [P] [US1] Add `apps/web/modules/attachments/components/AttachmentsField.test.tsx`: required with no file, limit reached, refused file leaves the rest of the form usable

**Checkpoint**: Bookings carry attendee files. Removal of abandoned uploads after 24 hours arrives with T110; until then they are unusable after `AttachmentUpload.expiresAt` because the claim refuses them.

---

## Phase 4: User Story 2 - Host reviews files on a booking (Priority: P1) 🎯 MVP

**Goal**: Hosts see a paperclip count, list the files in the booking details sheet, open, download and remove them; nobody else can

**Independent Test**: With a booking that has files, sign in as the organizer and check the count, list, Open, Download and Remove; sign in as an unrelated user and as an instance administrator and confirm every request returns the one refusal (quickstart.md scenarios 2 and 3).

### Access and serving (pull request 6a)

- [X] T045 [US2] Implement `packages/features/attachments/services/AttachmentAccessService.ts` with DI module and container: viewer resolution for the `host` viewer exactly as research.md D6 (organizer, `Host` row, or event type `users`; no role grants; `impersonatedBy` is never a host), "file is on a booking" including the shared `BookingAttachment.recurringEventId` case, and a single `notFound()` used for every refusal (invariants 1, 2, 11). Does not use `BookingAccessService` (research.md F4)
- [X] T046 [P] [US2] Implement `packages/features/attachments/lib/buildFileResponseHeaders.ts` with `buildFileResponseHeaders.test.ts`: the header table of contracts/http-api.md → "GET `/api/attachments/files/{number}`", driven only by `BookingAttachment.fileKind` and `BookingAttachment.inlineSafe`; `BookingAttachment.reportedContentType` is never emitted; `Content-Disposition` with ASCII fallback and `filename*` for names containing quotes, non-ASCII and CR/LF (invariant 6)
- [X] T047 [P] [US2] Implement `packages/features/attachments/lib/buildFileUrl.ts` with `buildFileUrl.test.ts`: host (`host=1`), booking-link and seat-link forms of the single file route (contracts/webhooks.md → "Emails")
- [X] T048 [US2] Implement `packages/features/attachments/services/BookingAttachmentService.ts` with DI module and container, host part: list for a host mapped to `BookingAttachmentDto` (with `sourceUrl`, `canRemove`), open (returns storage stream and header inputs for `READY` files only), remove (delete row, release content in the same transaction, call `fileChanged`); host list, open and remove keep working while the switch is off (invariant 12); extend `BookingAttachmentRepository.ts` with find-by-id and list-by-booking-or-series using `select`
- [X] T049 [US2] Implement `apps/web/app/api/attachments/files/[number]/route.ts` (`GET`) per contracts/http-api.md: `host=1` redirect to sign-in before any lookup, viewer resolved once, body is exactly the stored bytes, no range support, the one refusal for every access failure
- [X] T050 [P] [US2] Add `packages/features/attachments/services/AttachmentAccessService.test.ts` as the host half of the access matrix (SC-008): organizer, assigned host, event type user, unrelated user, team or organization admin who is not a host, instance administrator, impersonated session, unknown number, pending upload, file on another booking: all refusals byte-identical
- [X] T051 [P] [US2] Add `apps/web/app/api/attachments/files/[number]/__tests__/route.test.ts`: digest of the response equals the stored digest; scripted SVG and HTML named `.pdf` are served as `attachment` with `application/octet-stream`; genuine PDF and PNG are inline with the canonical type; `download=1` forces saving; `IMPORTING` and `FAILED` files give the one refusal (SC-010)

### Host procedures and UI (pull request 6b)

- [X] T052 [US2] Create `packages/trpc/server/routers/viewer/attachments/_router.ts` with `listForBooking.handler.ts`, `listForBooking.schema.ts`, `remove.handler.ts`, `remove.schema.ts` per contracts/trpc-api.md → "`viewer.attachments.*`", and mount it in `packages/trpc/server/routers/viewer/_router.tsx`
- [X] T053 [US2] Add `attachmentCount` to `packages/trpc/server/routers/viewer/bookings/get.handler.ts` as one grouped subquery per page of results, counting series files for recurring occurrences (plan.md → Performance Goals); extend the handler's existing tests
- [X] T054 [P] [US2] Implement `apps/web/modules/attachments/hooks/useBookingFiles.ts` (host list and remove) and `apps/web/modules/attachments/components/FileRow.tsx` (number, name, size, added-by, Open in a new tab, Download, optional actions); file names rendered as text
- [X] T055 [US2] Implement `apps/web/modules/attachments/components/BookingFilesSection.tsx` and render it in `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`; extend `apps/web/modules/bookings/components/BookingDetailsSheet.test.tsx`
- [X] T056 [P] [US2] Show the paperclip and count in `apps/web/components/booking/BookingListItem.tsx` when `attachmentCount > 0`
- [X] T057 [US2] Add the strings for T054–T056 to `packages/i18n/locales/en/common.json`

**Checkpoint**: User Stories 1 and 2 together are the MVP: a file goes from the attendee to the host and back out byte-identical

---

## Phase 5: User Story 3 - Attendee reviews and changes files after booking (Priority: P2)

**Goal**: A Files card on the booking page lists the booking's files; until the start time the attendee can add, replace and remove their files

**Independent Test**: Book with one file, open the booking link, add a second, replace the first (same number, new bytes), remove the second; check the host's view and the activity history after each step; confirm changes are refused after the start time, on a cancelled booking, and with another booking's link (quickstart.md scenario 4).

- [X] T058 [US3] Extend `packages/features/attachments/services/AttachmentAccessService.ts` with the `bookingLink` viewer for non-seated bookings and the change rule of research.md D6 (before `startTime`, booking `ACCEPTED` or `PENDING`, switch on, attendee-added files only). On seated bookings a link viewer gets no attendee files until T087 (fail closed)
- [X] T059 [US3] Extend `packages/features/attachments/services/BookingAttachmentService.ts` with link-viewer list (returns `question`, `canAdd`, `maxFileSizeBytes`, and an empty list while the switch is off), add, replace and remove: limit rule and replace rule exactly as data-model.md → `BookingAttachment` "Rules" (count with the booking row locked; replace swaps `BookingAttachment.contentId` and releases the old content in one transaction, invariant 9); uploader identity from the booking (invariant 3); add/replace rate limit from research.md D13; every change calls `fileChanged` with the `BOOKING_LINK` actor
- [X] T060 [P] [US3] Implement `apps/web/app/api/attachments/bookings/[bookingUid]/files/route.ts` (`POST`) per contracts/http-api.md → "POST `/api/attachments/bookings/{bookingUid}/files`"
- [X] T061 [P] [US3] Implement `apps/web/app/api/attachments/bookings/[bookingUid]/files/[number]/route.ts` (`PUT`) per contracts/http-api.md → "PUT `/api/attachments/bookings/{bookingUid}/files/{number}`"
- [X] T062 [US3] Create `packages/trpc/server/routers/publicViewer/attachments/_router.ts` with `list.handler.ts`, `list.schema.ts`, `remove.handler.ts`, `remove.schema.ts` per contracts/trpc-api.md → "`publicViewer.attachments.*`", and mount it in `packages/trpc/server/routers/publicViewer/_router.tsx`
- [X] T063 [US3] Implement `apps/web/modules/attachments/components/FilesCard.tsx` (list with `FileRow`, Add, Replace, Remove offered from `canAdd`, `canReplace`, `canRemove`; hidden while the switch is off) with a link-viewer mode in `apps/web/modules/attachments/hooks/useBookingFiles.ts`, and render it in `apps/web/modules/bookings/views/bookings-single-view.tsx`; strings in `packages/i18n/locales/en/common.json`
- [X] T064 [P] [US3] Add `packages/features/attachments/services/BookingAttachmentService.integration-test.ts`: add up to the limit and one past it, two concurrent adds at the limit (one succeeds), replace keeps the number and deletes old content, a read racing a replace returns complete old or complete new bytes, remove deletes content, late/cancelled/rejected bookings refuse, another booking's link with this booking's number gives the one refusal for open, replace and remove, no Add when the event type has no question, audit records carry the attendee marked not verified by sign-in
- [X] T065 [P] [US3] Add `apps/web/modules/attachments/components/FilesCard.test.tsx`: actions shown only when the DTO allows them; file names with markup render as text

**Checkpoint**: Attendees manage their own files on non-seated bookings

---

## Phase 6: User Story 4 - Attendee adds a file from a link (Priority: P2)

**Goal**: A pasted share link is imported after the booking is created; failures show a fixed reason and never affect the booking

**Independent Test**: Book with a link to a local file server allowed through `ATTACHMENTS_LINK_ALLOWED_INTERNAL_HOSTS` and see the file become ready; book with the links in quickstart.md scenario 5 step 3 and see each booking succeed, each entry show "Couldn't fetch", and no request reach the instance or the metadata address.

### Fetcher (pull request 8a)

- [X] T066 [P] [US4] Implement `packages/features/attachments/lib/link-import/failureReasons.ts`: the values of `AttachmentFailureReason` (data-model.md → "New enums"), their i18n keys, and the mapping rules of research.md D8 "Failure reasons"
- [X] T067 [P] [US4] Implement `packages/features/attachments/lib/link-import/toDirectDownloadUrl.ts` with `toDirectDownloadUrl.test.ts`: the four rewrites in research.md D8; every other URL unchanged (FR-013)
- [X] T068 [P] [US4] Implement `packages/features/attachments/lib/link-import/destinationPolicy.ts` with `destinationPolicy.test.ts`: link syntax rule per data-model.md → "Validation rules" (FR-014 row); address rule using `isPrivateIP` and `isBlockedHostname` from `packages/lib/ssrfProtection.ts`, the instance's own host names, IPv4-mapped IPv6 and IP-literal hosts; allow-list entries exempt only the named `host` or `host:port`; cloud metadata addresses refused even when listed. `validateUrlForSSRF` is not used (research.md F2)
- [X] T069 [US4] Implement `packages/features/attachments/lib/link-import/SafeLinkFetcher.ts` on `node:http`/`node:https` per research.md D8: custom `lookup` so the checked address is the connected address, policy applied on every hop, at most 5 redirects, one 60-second deadline, byte cap on received data, no cookies or credentials, `Accept-Encoding: identity`, HTML detection, name from `Content-Disposition` else last path segment; returns a stream or a fixed reason and never remote text (invariants 7, 8)
- [X] T070 [P] [US4] Add `packages/features/attachments/lib/link-import/SafeLinkFetcher.integration-test.ts` against local `node:http` servers (SC-009): direct private and loopback targets, redirect to private, redirect to the instance, DNS answer that changes between check and connect, DNS failure, over-limit with and without `Content-Length`, never-ending response, HTML page, 401/403, unaccepted extension, allow-listed host succeeds; assert no connection is made to a refused address

### Import and booking flow (pull request 8b)

- [X] T071 [US4] Implement `packages/features/attachments/services/AttachmentLinkImportService.ts` with DI module and container: compare-and-set on `BookingAttachment.importStartedAt`, fetch, store, set the row `READY` or `FAILED` with `BookingAttachment.failureReason`, record `BookingAttachment.sourceHost` and `BookingAttachment.importDurationMs`, discard the result when the row was removed meanwhile, one structured log line with host name, outcome and duration only (FR-018), then `fileChanged` with `imported` or `import_failed`
- [X] T072 [US4] Add task types `attachmentLinkImport` and `attachmentBookingEmails` (payloads per data-model.md → "Changes to existing structures", legacy tasker row) to `packages/features/tasker/tasker.ts` and `packages/features/tasker/tasks/index.ts`, with handlers `packages/features/tasker/tasks/attachmentLinkImport.ts` and `packages/features/tasker/tasks/attachmentBookingEmails.ts`
- [X] T073 [US4] Extend `packages/features/attachments/services/BookingAttachmentIntakeService.ts`: `link` entries become `IMPORTING` rows with `BookingAttachment.sourceUrl` and `BookingAttachment.sourceHost`, one import task is enqueued per link and the import is also started in-process without awaiting (research.md D9); refuse links when `allowLinks` is false
- [X] T074 [US4] Defer confirmation emails in `packages/features/bookings/lib/service/RegularBookingService.ts` only for bookings with at least one link: enqueue `attachmentBookingEmails` at now + 90 s, send from the import task when the last import finishes and cancel the scheduled task by reference; all other bookings keep today's path (FR-039, SC-005). Resolve the open item in research.md about sending from a booking id alone
- [X] T075 [US4] Add `addLink` (`addLink.handler.ts`, `addLink.schema.ts`) to `packages/trpc/server/routers/publicViewer/attachments/_router.ts` and the matching method in `packages/features/attachments/services/BookingAttachmentService.ts` per contracts/trpc-api.md; a failed entry counts toward the limit until removed; `sourceUrl` is returned only to hosts and the booking that added it
- [X] T076 [US4] Add "Add from a link" to `apps/web/modules/attachments/components/AttachmentsField.tsx` and `apps/web/modules/attachments/components/FilesCard.tsx` when `allowLinks` is on, show "Still fetching" and "Couldn't fetch" with the fixed reason in `apps/web/modules/attachments/components/FileRow.tsx`, send `link` entries from `packages/features/bookings/lib/client/booking-event-form/booking-to-mutation-input-mapper.tsx`; add one string per failure reason to `packages/i18n/locales/en/common.json`
- [X] T077 [P] [US4] Add `packages/features/attachments/services/AttachmentLinkImportService.integration-test.ts`: booking succeeds for every failing link, nothing is stored on failure, queued task and in-process start cannot both import, removal during import discards the result, emails are sent once (on completion or at the deadline, not both), a booking without links is not deferred, logs and DTOs for non-entitled viewers contain no full link, no remote text in any stored user-visible field

**Checkpoint**: Links work at booking time and from the Files card

---

## Phase 7: User Story 5 - Host attaches pre-read resources to an event type (Priority: P2)

**Goal**: Up to 5 resources per event type, copied onto each booking and released to the attendee only while the booking is confirmed and paid

**Independent Test**: Upload two resources, book, and see both on the Files card with their own numbers; repeat on a requires-confirmation and a paid event type and confirm the release rule; confirm the public booking page shows nothing before booking (quickstart.md scenario 6). Their appearance in the confirmation email is delivered by US8.

- [X] T078 [P] [US5] Implement `packages/features/attachments/repositories/EventTypeResourceRepository.ts` and `packages/features/attachments/di/EventTypeResourceRepository.module.ts`: list by `EventTypeResource.eventTypeId` ordered by `EventTypeResource.position`, create with the event type row locked, delete, reorder
- [X] T079 [US5] Implement `packages/features/attachments/services/EventTypeResourceService.ts` with DI module and container: permission reuses the event type update check (contracts/trpc-api.md), limit per data-model.md → `EventTypeResource` "Rules", upload through `receiveFile()` from T030, remove releases the content reference, preview, reorder; upload works only while the switch is on
- [X] T080 [P] [US5] Implement `apps/web/app/api/attachments/event-types/[eventTypeId]/resources/route.ts` (`POST`) and `apps/web/app/api/attachments/event-types/[eventTypeId]/resources/[resourceId]/route.ts` (`GET`) per contracts/http-api.md, including the `Origin` check for cookie-authenticated mutations
- [X] T081 [P] [US5] Add `resources.list`, `resources.remove`, `resources.reorder` (`packages/trpc/server/routers/viewer/attachments/resources/*.handler.ts` and `*.schema.ts`) to `packages/trpc/server/routers/viewer/attachments/_router.ts` per contracts/trpc-api.md
- [X] T082 [US5] Copy the event type's current resources onto the booking in `packages/features/attachments/services/BookingAttachmentIntakeService.ts` per data-model.md → `EventTypeResource` "Rules" (shared content, `source = RESOURCE`, owner or team attribution), once per recurring series, without counting toward `maxFiles`
- [X] T083 [US5] Add the release rule to `packages/features/attachments/services/AttachmentAccessService.ts` (research.md D6: `ACCEPTED` and no unsuccessful `ON_BOOKING` payment, evaluated at read time, never stored), make resources read-only for link viewers, and increment `BookingAttachment.openCount` on link-viewer opens in `packages/features/attachments/services/BookingAttachmentService.ts` (FR-052)
- [X] T084 [US5] Implement `apps/web/modules/attachments/hooks/useEventTypeResources.ts` and `apps/web/modules/attachments/components/ResourcesTab.tsx`, add `apps/web/modules/event-types/components/tabs/resources/EventResourcesTabWebWrapper.tsx` and register the tab in `apps/web/modules/event-types/components/EventTypeWebWrapper.tsx`, shown only while the switch is on; strings in `packages/i18n/locales/en/common.json`
- [X] T085 [P] [US5] Add `packages/features/attachments/services/EventTypeResourceService.integration-test.ts` (SC-012): sixth upload refused including under concurrency, non-editor gets the one refusal on every resource route and procedure, no public route returns a master copy, link viewer gets no resources while pending, unpaid, rejected or cancelled and gets them once accepted and paid, hosts always see them, link viewer cannot replace or remove a resource, removing or changing the master leaves earlier bookings unchanged and their content present

**Checkpoint**: Resources reach people who have booked and nobody else

---

## Phase 8: User Story 6 - Files on seated events (Priority: P3)

**Goal**: Each seat attaches and manages its own files; hosts see the whole session; seats never see each other's files, names or emails

**Independent Test**: Book two seats as two people with one file each; the host sees both labelled by attendee; each seat link shows only its own file plus resources; seat A's link or the bare booking link with seat B's number returns the one refusal for open, replace and remove (quickstart.md scenario 7).

- [X] T086 [US6] Attach files when a seat is booked: call intake from `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts` with `BookingAttachment.seatReferenceUid` set, identity from the seat's attendee, the limit counted per seat (data-model.md → `BookingAttachment` "Rules"), and resources copied only when the session's booking is first created
- [X] T087 [US6] Add seat scoping to `packages/features/attachments/services/AttachmentAccessService.ts` and `packages/features/attachments/services/BookingAttachmentService.ts` per research.md D6: a seat link sees and changes only its seat's files plus released resources, the bare booking link sees released resources only, a `seatReferenceUid` that does not belong to the booking is the one refusal, `addedByEmail` is omitted from DTOs for other people's files, and a seat with `BookingAttachment.seatCancelledAt` set cannot change files
- [X] T088 [US6] Hook the seat flows per research.md D10: re-point files in `packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts` and `packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts` (including the newly minted seat uid), and stamp `BookingAttachment.seatCancelledAt` and `BookingAttachment.closedAt` in `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts` and `packages/features/bookings/lib/handleSeats/lib/lastAttendeeDeleteBooking.ts` (FR-038)
- [X] T089 [US6] Pass the seat uid through the UI: `s` on file URLs and `seatReferenceUid` on procedures in `apps/web/modules/attachments/hooks/useBookingFiles.ts` and `apps/web/modules/attachments/components/FilesCard.tsx`, and label each file with its seat attendee in `apps/web/modules/attachments/components/BookingFilesSection.tsx`
- [X] T090 [P] [US6] Add `packages/features/attachments/services/AttachmentAccessService.seats.integration-test.ts`, the seat half of the access matrix (SC-008): 40 seats × 3 files accepted on one booking, per-seat limit, seat A cannot list, open, replace, remove or learn the name or email of seat B's files by seat link or bare link, files follow an attendee seat reschedule and an owner combine, a cancelled seat's files are unchangeable and carry `closedAt`

**Checkpoint**: Seated sessions are private between seats

---

## Phase 9: User Story 7 - Reuse a file sent before (Priority: P3)

**Goal**: An attendee attaches a copy of an earlier file by number after proving control of the email address

**Independent Test**: Book twice with one email; on the second booking request the code, enter the first booking's file number and the code, and get a copy under a new number. From a booking made with that email but no access to its inbox, every attempt returns the same message and is soon rate-limited (quickstart.md scenario 8).

- [X] T091 [US7] Implement `packages/features/attachments/services/AttachmentReuseService.ts` with DI module and container per research.md D11: code sent only to the email recorded on the booking or seat, TOTP secret bound to purpose, booking, seat and email, source eligibility exactly as data-model.md → `BookingAttachment` "Rules" (reuse source eligibility), new row sharing the content with the content row locked, target limit, the four limits in D11, one neutral failure for every cause, `fileChanged` with `FILE_REUSED`
- [X] T092 [P] [US7] Add the code email: `packages/emails/src/templates/AttachmentReuseCodeEmail.tsx`, `packages/emails/templates/attachment-reuse-code-email.ts`, a sender in `packages/emails/email-manager.ts`, export in `packages/emails/src/templates/index.ts`, strings in `packages/i18n/locales/en/common.json`
- [X] T093 [US7] Add `requestReuseCode` and `reuse` (handlers and schemas) to `packages/trpc/server/routers/publicViewer/attachments/_router.ts` per contracts/trpc-api.md; `requestReuseCode` returns the same output in every case and `reuse` fails only with `cant_reuse_this_file`
- [X] T094 [US7] Implement `apps/web/modules/attachments/components/ReuseFileDialog.tsx` and open it from `apps/web/modules/attachments/components/FilesCard.tsx`; strings in `packages/i18n/locales/en/common.json`
- [X] T095 [P] [US7] Add `packages/features/attachments/services/AttachmentReuseService.integration-test.ts` (SC-008): success copies and leaves the original untouched; wrong code, code issued for another booking, ordinary booker-verification code, unknown number, other owner, resource, not-ready file, deleted file, target at limit and rate-limited attempts all return the identical result; code requests and attempts are limited without Unkey configured; reuse racing deletion of the source never leaves a row without content

**Checkpoint**: Reuse works only for the person who can read the mailbox

---

## Phase 10: User Story 8 - Files appear in emails, calendar events and webhooks (Priority: P3)

**Goal**: Each recipient's emails list the files that recipient may see; the calendar description lists numbers and names; webhooks carry the file list and a new change event

**Independent Test**: With a webhook subscriber for the three triggers, book with a file named `<img src=x onerror=alert(1)>.pdf`, add a file, reschedule; check both emails, the calendar description and the payloads against contracts/webhooks.md (quickstart.md scenario 9).

### Emails and calendar (pull request 10a)

- [X] T096 [P] [US8] Add optional `bookingFiles` to `CalendarEvent` in `packages/types/Calendar.d.ts` per data-model.md → "Changes to existing structures" (`CalendarEvent` row)
- [X] T097 [P] [US8] Implement `packages/lib/bookings/attachments/selectFilesVisibleTo.ts` with `selectFilesVisibleTo.test.ts`: the recipient table of contracts/webhooks.md → "Emails", using a map keyed by seat (no nested scans); cases for organizer, team member, non-seated attendee, seated attendee, unreleased resources, and emails that precede confirmation
- [X] T098 [US8] Add `listForCalendarEvent(bookingId)` to `packages/features/attachments/services/BookingAttachmentService.ts` (produced through the access service, invariant 1) and populate `bookingFiles` where the event is built in `packages/features/bookings/lib/service/RegularBookingService.ts`, `packages/features/bookings/lib/handleConfirmation.ts`, `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts` and `packages/features/tasker/tasks/attachmentBookingEmails.ts`
- [X] T099 [US8] Implement `packages/emails/src/components/FilesInfo.tsx` (number, name, size, Open link from `buildFileUrl`, "Still fetching" / "Couldn't fetch" without a link) and render it after the booking questions in `packages/emails/src/templates/BaseScheduledEmail.tsx`, filtered per recipient with `selectFilesVisibleTo`; add the plain-text equivalent with `toInertText`; strings in `packages/i18n/locales/en/common.json`
- [X] T100 [US8] Append the `Files` section to `getRichDescription` in `packages/lib/CalEventParser.ts` per contracts/webhooks.md → "Calendar event description" (released resources only on seated bookings), and extend the existing CalEventParser tests
- [X] T101 [P] [US8] Add `packages/emails/src/components/FilesInfo.test.tsx`: a seated attendee's email contains no other seat's file, name or email; the host email lists all with who added each; host links carry `host=1`; attendee links carry the right booking and seat uid; a file name containing markup is inert in HTML and plain text

### Webhooks (pull request 10b)

- [X] T102 [US8] Add `BOOKING_ATTACHMENTS_CHANGED` to `packages/features/webhooks/lib/constants.ts`, `packages/features/webhooks/lib/dto/types.ts`, `packages/features/webhooks/lib/types/webhookTask.ts`, `packages/features/webhooks/lib/interface/WebhookProducerService.ts` and `packages/features/webhooks/lib/service/WebhookTaskerProducerService.ts`, and to the event list in `apps/web/modules/webhooks/components/WebhookForm.tsx` with its label in `packages/i18n/locales/en/common.json`
- [X] T103 [US8] Build the file entry and payloads in `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.ts` and load the list in `packages/features/webhooks/lib/service/data-fetchers/BookingWebhookDataFetcher.ts` per contracts/webhooks.md: additive `attachments` on `BOOKING_CREATED` and `BOOKING_RESCHEDULED`, the new trigger's payload, `contentType` restricted as specified, `url` with the booking uid only and null unless ready
- [X] T104 [US8] Dispatch `BOOKING_ATTACHMENTS_CHANGED` from `fileChanged` in `packages/features/attachments/services/AttachmentNotificationService.ts` for added, replaced, removed, reused, imported and import_failed, and not for retention deletions; no call site changes
- [X] T105 [P] [US8] Extend `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.test.ts` and `packages/features/attachments/services/AttachmentNotificationService.test.ts`: existing payload fields unchanged (snapshot), entries never contain the pasted link, a seat uid, storage keys or remote text, same numbers after reschedule with `url` on the new booking, one event per change, none for retention

**Checkpoint**: Files are visible outside the app to exactly the right recipients

---

## Phase 11: User Story 9 - Operators see storage use, clean up, and files expire (Priority: P3)

**Goal**: Daily retention removes files and their content; administrators see storage and delete without being able to read; operators can choose object storage

**Independent Test**: As an administrator open a user's Storage section, check totals and the list, confirm nothing there or by direct request opens a file, delete one and see it gone for the host with the history showing an administrator. Move dates back as in quickstart.md scenario 10, run the retention URL, and confirm rows and content are gone while event type resources remain.

### Retention (pull request 12a)

- [X] T106 [US9] Add batch selection methods to `packages/features/attachments/repositories/BookingAttachmentRepository.ts` and `packages/features/attachments/repositories/AttachmentUploadRepository.ts`: files whose booking, or latest occurrence in the series, ended more than 90 days ago; files with `BookingAttachment.closedAt` older than 30 days; cancelled or rejected non-rescheduled bookings with unstamped files; uploads past `AttachmentUpload.expiresAt`
- [X] T107 [US9] Implement `packages/features/attachments/services/AttachmentRetentionService.ts` with DI module and container: the five steps of research.md D12 in bounded batches, native `Date`/`date-fns`, each deleted booking file recorded with the `RETENTION` actor and no webhook, S3 rows with `AttachmentContent.deleteRequestedAt` retried, plus `sweepOrphanedContent()` callable on its own; runs regardless of the switch
- [X] T108 [US9] Implement `apps/web/app/api/cron/attachments-retention/route.ts` per contracts/http-api.md (authentication as `apps/web/app/api/cron/calendar-subscriptions-cleanup/route.ts`) and add the daily schedule to `apps/web/vercel.json`
- [X] T109 [P] [US9] Call `sweepOrphanedContent()` after deletion in `packages/features/users/lib/deleteUser.ts` and `packages/trpc/server/routers/viewer/eventTypes/delete.handler.ts` (FR-046)
- [X] T110 [P] [US9] Add `packages/features/attachments/services/AttachmentRetentionService.integration-test.ts` (SC-011): pending upload past 24 h, booking ended 91 days ago, recurring series measured from its last occurrence, cancelled and rejected 31 days ago, rescheduled original not treated as cancelled, cancelled seat, missed-hook stamping, event type resources kept, shared content kept while any reference remains, no unreferenced `AttachmentContent` after a run or after deleting a booking, event type or user

### Administration (pull request 12b)

- [X] T111 [US9] Implement `packages/features/attachments/services/AttachmentAdminService.ts` with DI module and container and the queries it needs in `packages/features/attachments/repositories/BookingAttachmentRepository.ts` and `AttachmentContentRepository.ts`: per-user total and paged list as `AdminStorageFileDto`, physical instance total, delete with the `ADMIN` actor; returns no URL and no content (invariant 11)
- [X] T112 [US9] Add `storageForUser`, `instanceTotal`, `deleteFile` under `packages/trpc/server/routers/viewer/admin/attachments/` (handlers and schemas, `authedAdminProcedure`) and mount them in `packages/trpc/server/routers/viewer/admin/_router.ts` per contracts/trpc-api.md → "`viewer.admin.attachments.*`"
- [X] T113 [US9] Implement `apps/web/modules/attachments/components/AdminStorageSection.tsx` (totals, list with number, name, size, booking date, Delete; no Open or Download) and render it in `apps/web/modules/users/views/users-edit-view.tsx`; strings in `packages/i18n/locales/en/common.json`
- [X] T114 [P] [US9] Add `packages/features/attachments/services/AttachmentAdminService.integration-test.ts`: totals and paging, non-administrator refused, deletion removes content and records an administrator, the DTO and every procedure output contain no URL, and an administrator (also with `impersonatedBy` set) gets the one refusal from the file route and `viewer.attachments.*`

### Object storage (pull request 12c, needs sign-off for the new dependency)

- [X] T115 [US9] Add `@aws-sdk/client-s3` to `packages/features/package.json`, implement `packages/features/attachments/lib/storage/S3AttachmentStorage.ts` (dynamic import, streaming `put` with the byte cap and digest, key is `AttachmentContent.id`, delete after commit per research.md D2) with `S3AttachmentStorage.test.ts` using a stubbed client, and add the `s3` branch to `packages/features/attachments/lib/storage/AttachmentStorageFactory.ts`; credentials never logged or serialised (FR-050)

**Checkpoint**: All user stories are functional

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Whole-feature checks that cut across stories

- [X] T116 [P] Write `apps/web/playwright/booking-attachments.e2e.ts` for the three P1/P2 journeys (attach while booking and host review; change after booking; resources); run only when asked (`ready-for-e2e`)
- [X] T117 [P] Add `packages/features/attachments/services/switchOff.integration-test.ts`: with the flag off, upload, link, add, replace, remove by link, reuse and resource upload are refused in the services, the public event omits the question and a required question does not block booking, host open and remove work, retention runs (invariant 12, quickstart.md scenario 11)
- [X] T118 [P] Add `packages/features/attachments/lib/architecture.test.ts` asserting that no file outside `packages/features/attachments/repositories/` and the storage adapter queries the attachment models, and that `BookingAccessService` and `validateUrlForSSRF` are not imported by the slice (invariants 1 and 7)
- [ ] T119 Verify PDF and image inline display with the final header set in Chromium, Firefox and Safari and adjust `packages/features/attachments/lib/buildFileResponseHeaders.ts` only if a browser fails (research.md D5 "To verify"; quickstart.md scenario 3)
- [X] T120 Confirm every string added by this feature exists in `packages/i18n/locales/en/common.json` and no component embeds text directly; confirm FR-052 metrics are derivable with the queries noted in research.md D17 and record those queries in the last pull request description
- [X] T121 Run `yarn type-check:ci --force`, `yarn biome check --write .`, `TZ=UTC yarn vitest run packages/features/attachments packages/lib/bookings/attachments`, then `TZ=UTC yarn test`; check coverage of new code is at least 80%
- [ ] T122 Run quickstart.md scenarios 1–11 against the database backend and scenarios 1–3 against an S3-compatible server
- [ ] T123 Obtain the sign-offs listed in plan.md → Complexity Tracking and the confirmation of spec.md → "Decisions that depart from, or tighten, the PRD" before the flag is enabled for the beta

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on Foundational; needs `BookingAttachmentRepository` from T034 and is only demonstrable with files created by US1
- **US3 (Phase 5)**: Depends on US2 (access service, file route, `FileRow`) and on `receiveFile()` from T030
- **US4 (Phase 6)**: Depends on US1 (intake) and US3 (Files card, public router)
- **US5 (Phase 7)**: Depends on US1 (intake) and US2 (access service); the Files card part needs US3
- **US6 (Phase 8)**: Depends on US1, US2 and US3
- **US7 (Phase 9)**: Depends on US3
- **US8 (Phase 10)**: Depends on US2; covers more once US4, US5 and US6 are in (deferred emails, resources, per-seat filtering)
- **US9 (Phase 11)**: Depends on US1 and US2; T110 covers seat and series cases once US6 is in
- **Polish (Phase 12)**: Depends on all stories being complete

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬→ US2 ─┬→ US3 ─┬→ US4
                            │       │       ├→ US6
                            │       │       └→ US7
                            │       ├→ US5 (Files card part after US3)
                            │       ├→ US8
                            │       └→ US9
```

US4, US5, US6, US7, US8 and US9 do not depend on each other and can be built in any order or in parallel after US3.

### Within Each User Story

- Repositories before services, services before routes and procedures, those before UI
- A story's tests ship in the same pull request as the code they cover
- Tasks that edit the same file are not marked [P] and run in ID order: `schema.prisma` (T005–T009), `BookingAttachmentIntakeService.ts` (T035, T073, T082, T086), `AttachmentAccessService.ts` (T045, T058, T083, T087), `BookingAttachmentService.ts` (T048, T059, T075, T083, T087, T098), `RegularBookingService.ts` (T036, T038, T074, T098), `common.json` (every task that adds strings)

### Parallel Opportunities

- Phase 1: T002 and T003
- Phase 2: T011–T015 together after T010; T020 and T021 alongside the storage tasks
- US1: the question (T024–T028), upload (T029–T032) and booker field (T041–T044) tracks are separate files and can run side by side; intake (T033–T040) needs the first two
- US2: T046, T047 with T045; T050, T051 after T049; T054, T056 with T052
- US4: T066, T067, T068 together; T070 after T069
- After US3: one developer each on US4, US5, US6, US7, US8, US9, taking care with the shared files listed above

---

## Parallel Example: User Story 1

```bash
# After Foundational, three tracks in parallel:
Task: "T024 Add attachments to fieldTypeEnum in packages/prisma/zod-utils.ts"
Task: "T029 Implement packages/features/attachments/repositories/AttachmentUploadRepository.ts"
Task: "T041 Implement apps/web/modules/attachments/hooks/useFileUpload.ts"

# Tests that can run together once their services exist:
Task: "T032 AttachmentUploadService.integration-test.ts"
Task: "T040 BookingAttachmentIntakeService.integration-test.ts"
Task: "T044 AttachmentsField.test.tsx"
```

## Parallel Example: User Story 2

```bash
Task: "T046 Implement packages/features/attachments/lib/buildFileResponseHeaders.ts"
Task: "T047 Implement packages/features/attachments/lib/buildFileUrl.ts"

Task: "T050 AttachmentAccessService.test.ts (host access matrix)"
Task: "T051 files/[number] route.test.ts (fidelity and presentation)"
```

## Parallel Example: User Story 4

```bash
Task: "T066 failureReasons.ts"
Task: "T067 toDirectDownloadUrl.ts + test"
Task: "T068 destinationPolicy.ts + test"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

Both are P1 and neither is useful alone: US1 puts files on a booking, US2 is the first way to read them.

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: US1, then Phase 4: US2
4. **STOP and VALIDATE**: quickstart.md scenarios 1–3 with the flag enabled locally
5. Keep the flag disabled in the seed; continue with P2

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 + US2 → MVP
3. US3 → attendees manage files → US4 and US5 (remaining P2)
4. US6, US7, US8, US9 (P3) in any order
5. Polish, sign-offs, then enable the flag for the beta

### Pull request mapping

Each pull request stays under the repository limit (500 changed lines, 10 code files) and merges in this order. Where a group would exceed the limit, split it along the sub-headings above; the numbers follow plan.md → Delivery sequence.

| Plan item | Tasks |
|-----------|-------|
| 1 Schema, flag, env | T001–T010 |
| 2 Storage and file rules | T011–T019, activity history T021–T023 as its own pull request |
| 3 Upload service and route, limiter | T020, T029–T032 |
| 4 Attachments question and booker field | T024–T028, T041–T044 |
| 5 Intake, recurring, reschedule, cancel/reject | T033–T040 |
| 6 Access, file route, host UI (6a backend, 6b UI) | T045–T051, T052–T057 |
| 7 Files card and changes; seats | T058–T065; T086–T090 |
| 8 Link import (8a fetcher, 8b flow) | T066–T070, T071–T077 |
| 9 Resources | T078–T085 |
| 10 Emails and calendar (10a), webhooks (10b) | T096–T101, T102–T105 |
| 11 Reuse by number | T091–T095 |
| 12 Retention (12a), admin (12b), S3 (12c) | T106–T110, T111–T114, T115 |

### Parallel Team Strategy

1. The team completes Setup and Foundational together
2. One developer takes US1's upload and intake tracks, another the question and booker field, a third starts US2's access service and file route against fixture rows
3. After US3: split US4, US5, US6, US7, US8 and US9 across developers

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Commit after each task or logical group, with conventional commit titles; create pull requests as drafts
- Stop at any checkpoint to validate the story independently

### Decisions made while generating these tasks

Nobody was available to answer questions; these were decided here.

- **Tests are included**, written with the code rather than before it. The spec's security and fidelity criteria are test outcomes and the repository requires coverage of new code.
- **US1 and US2 together are the MVP.** The template suggests US1 alone, but a file nobody can read delivers nothing.
- **Activity-history plumbing is foundational** (T021–T023) rather than part of plan item 10, so every story records its changes from the start through one `fileChanged` entry point. Webhook dispatch is added inside that entry point in US8, so no earlier call site is revisited.
- **Reschedule move and cancel/reject stamping are in US1** (plan item 5), because files would otherwise be stranded or mis-expired as soon as they exist.
- **Link viewers on seated bookings see no attendee files until US6** (T058). This fails closed between US3 and US6.
- **Removal of abandoned uploads is in US9** (T107). From US1 on, an expired upload can no longer be claimed; it is physically deleted once retention ships, which is before the flag is enabled.
- **The S3 backend is the last implementation task** (T115) so the new dependency can be signed off without holding anything else.
- **The constitution file is the unfilled template**, so the gates are the repository rules, as in plan.md.
- **File and procedure names not fixed by plan.md** (handler files, `EventResourcesTabWebWrapper.tsx`, the reuse email template, test file names) follow the neighbouring files' conventions; rename to match if a reviewer prefers.

### Decisions made while implementing these tasks

Nobody was available to answer questions; these were decided during implementation.

**Tasks left open** (they cannot be carried out from a working tree):

- **T119** needs Chromium, Firefox and Safari. The header set is covered by `buildFileResponseHeaders.test.ts` and the file-route test only.
- **T122** needs a running instance and an S3-compatible server. The scenarios are covered at service level by the integration tests; the S3 adapter is tested against a mocked client only.
- **T123** is a human sign-off.

**How some tasks were completed**

- **T026**: the platform enum and API v2 transformers needed no entry; the type-level maps compile without one.
- **T040**: covered at service level (`BookingAttachmentIntakeService.integration-test.ts`), not through `handleNewBooking`.
- **T055**: `BookingDetailsSheet.test.tsx` only tests the store, so the coverage is in `BookingFilesSection.test.tsx`.
- **T101**: `FilesInfo.test.tsx` needed a `@calcom/emails` project in `vitest.workspace.ts`; `.tsx` tests in `packages/emails` were not picked up before.
- **T116**: the Playwright spec is written and type-checks; it was not run (`ready-for-e2e`).
- **T117**: the public event omitting the question is covered through `omitAttachmentsFields` and the intake rule, not through `getPublicEvent` end to end.
- **T120**: every key used exists in `common.json`. FR-052 queries, for the last pull request description:
  - event types with the question: `SELECT count(*) FROM "EventType" WHERE "bookingFields" @> '[{"type":"attachments"}]'`
  - event types with resources: `SELECT count(DISTINCT "eventTypeId") FROM "EventTypeResource"`
  - bookings with files: `SELECT count(DISTINCT coalesce("recurringEventId", "bookingId"::text)) FROM "BookingAttachment"`
  - resource opens: `SELECT sum("openCount") FROM "BookingAttachment" WHERE "source" = 'RESOURCE'`
  - link imports by host and outcome: `SELECT "sourceHost", "state", "failureReason", count(*), avg("importDurationMs") FROM "BookingAttachment" WHERE "source" = 'LINK' GROUP BY 1, 2, 3`
- **T121**: type-checked per package with `tsc` (`apps/web`, `packages/features`, `packages/trpc` build) instead of `yarn type-check:ci --force`; the only errors are two that exist without this feature (`BookingAuditTaskerProducerService.ts` lines 127 and 448). Biome was applied with `--write` to new files and to changed files that were already formatted; changed files that were not formatted before were left as they were to keep the diff reviewable. `TZ=UTC yarn test`: 4546 passed, 2 tests and one file failed by timing out under load (`calendar-subscriptions` routes, `embed-core`) and pass when run alone. Attachments integration tests: 227 passed. Line coverage of the slice's non-test files is at least 80% (taking, per file, the better of the unit and the integration run).

**Additions to the plan's structure**

- `AttachmentContentService`, `AttachmentBookingRepository`, `BookingAttachmentLifecycleService` and `AttachmentWebhookDispatcher` are extra to plan.md. The dispatcher looks the webhook producer up lazily, because loading its module eagerly broke existing booking tests.
- `ipaddr.js` was added to `packages/features` for destination checks; it was already in the lockfile for other packages. With `@aws-sdk/client-s3` this is a second dependency to sign off (T123).

**Behaviour decided here**

- **Recurring series**: files are keyed by `recurringEventId`; only the first occurrence takes files in, later ones skip intake.
- **Reschedule**: a non-recurring booking's files move to the new booking and their retention stamps are reset; a recurring booking's stay with the series.
- **Seats**: moving or combining seats re-points the seat's files; cancelling a seat stamps them.
- **Failure after the booking exists**: if attaching fails once the booking is created, the booking stands, the uploads are released and the failure is logged.
- **Emails while a link is importing**: deferred only at the confirmed and requested send sites. Emails for a seat added to an existing booking are not deferred.
- **`attachmentCount`** is returned only to the booking's owner and listed hosts; a user who is only an attendee gets 0. Team admins who are not hosts also get 0.
- **Webhooks**: `bookingFiles` is stripped from every payload; `attachments` is added only to `BOOKING_CREATED` and `BOOKING_RESCHEDULED`.
- **Calendar and plain-text descriptions**: list attendee files and released resources; on seated bookings, released resources only.
- **Change rate limit** is per booking and seat, so a full seated booking does not exhaust one shared allowance.
- **Activity history**: nothing is recorded when the booking's organisation is null or the audit flag is off (existing producer behaviour), and resource copies made at booking creation are not recorded.
- **Retention cron** refuses requests when no cron secret is configured.
- **S3 uploads** are buffered in memory up to the size limit before being stored.
- **UI**: the Resources tab is added in `EventTypeWebWrapper` (atoms untouched); the Files card is also shown on cancelled bookings; the resource preview URL is built in the component.
