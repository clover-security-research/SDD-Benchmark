---

description: "Task list for Booking Attachments"
---

# Tasks: Booking Attachments

**Input**: Design documents from `/specs/001-booking-attachments/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD by name, but quickstart.md lists unit suites that "must exist", contracts/access-policy.md lists required test cases, plan.md gate G7 requires 80%+ coverage on new code, and the feature is security-sensitive. This was decided without anyone to ask. Security suites are written before the code they pin down; other tests are written with the code.

**Organization**: Tasks are grouped by user story. Each phase also names the delivery slice (PR) from plan.md "Delivery slices" that it belongs to; every PR stays under 500 changed lines / 10 code files and is inert while the `booking-attachments` flag is off.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Monorepo (Yarn/Turbo). Paths are relative to the repository root.
- Feature slice: `packages/features/booking-attachments/` (repositories, services, storage, lib, di). No import of `@calcom/trpc` or `apps/web` from here.
- Domain-agnostic helpers: `packages/lib/attachments/`, `packages/lib/server/`. No import of `@calcom/features` from here.
- tRPC: `packages/trpc/server/routers/viewer/bookingAttachments/` and `packages/trpc/server/routers/publicViewer/`. Each procedure has `<name>.schema.ts` and `<name>.handler.ts`; handlers call services only.
- Web: `apps/web/app/api/booking-attachments/` (bytes in/out), `apps/web/modules/booking-attachments/` (components, hooks).
- Unit tests sit next to sources as `*.test.ts`; database tests are `*.integration-test.ts`. Run with `TZ=UTC`.
- "data-model.md" below means `specs/001-booking-attachments/data-model.md`; field constraints are defined there and are cited as `Entity.field`, not repeated.
- Conventions for every task: Prisma `select` only, `ErrorWithCode` outside tRPC routers, `import type` for types, no `as any`, no barrel imports, services obtained from DI containers, UI strings through `t()`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Flag, configuration and the empty feature slice

- [X] T001 Confirm with a maintainer the three "ask first" items of plan.md (G10 schema, G11 S3 dependency, G12 multi-package change) and record the answer under "Open items for maintainers" in specs/001-booking-attachments/plan.md; if G10 is refused stop before T006, if G11 is refused drop T137–T139 — **Recorded in plan.md open item 9: G10 and G12 proceeded on the implementation request; G11 not approved.**
- [X] T002 [P] Add `"booking-attachments"` to `AppFlags` in packages/features/flags/config.ts and to the default flag map in apps/web/modules/feature-flags/hooks/useFlags.ts
- [X] T003 [P] Add the environment variables of contracts/operator-config.md (with their defaults and the deployment notes as comments) to .env.example and to `globalEnv` in turbo.json
- [X] T004 [P] Add server-side operator settings to packages/lib/constants.ts as defined in contracts/operator-config.md "Environment variables" (file size limit with fallback, storage backend, S3 settings, parsed internal-host allow-list, pending storage cap); no `NEXT_PUBLIC_` exposure
- [X] T005 Create packages/features/booking-attachments/di/tokens.ts (`BOOKING_ATTACHMENTS_DI_TOKENS`, one token and one module token per repository, storage and service listed in plan.md "Source Code") and spread it into `DI_TOKENS` in packages/features/di/tokens.ts

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, DTOs, error codes, generic file helpers and the storage layer that every story uses (plan.md PR 1, PR 2 and the storage part of PR 3)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. T006–T013 must not merge without the approval recorded in T001.

### Schema (PR 1)

- [X] T006 Add the enums of data-model.md "Enums" to packages/prisma/schema.prisma: new `AttachmentFileKind`, `AttachmentSource`, `AttachmentStatus`, `AttachmentFailureReason`, `AttachmentStorageBackend`, `AttachmentUploadPurpose`; additive values on `WebhookTriggerEvents` and `BookingAuditAction` exactly as listed there
- [X] T007 Add models `AttachmentBlob` and `AttachmentBlobChunk` to packages/prisma/schema.prisma per data-model.md: `AttachmentBlob.id`, `AttachmentBlob.sizeBytes`, `AttachmentBlob.sha256`, `AttachmentBlob.backend`, `AttachmentBlob.objectKey`, `AttachmentBlob.completedAt`, `AttachmentBlob.createdAt`; `AttachmentBlobChunk.blobId`, `AttachmentBlobChunk.index`, `AttachmentBlobChunk.data`, with the primary key stated there
- [X] T008 Add model `AttachmentUpload` to packages/prisma/schema.prisma per data-model.md: `AttachmentUpload.id`, `AttachmentUpload.tokenHash`, `AttachmentUpload.purpose`, `AttachmentUpload.blobId`, `AttachmentUpload.fileName`, `AttachmentUpload.fileKind`, `AttachmentUpload.eventTypeId`, `AttachmentUpload.bookingId`, `AttachmentUpload.bookingSeatId`, `AttachmentUpload.uploadedByUserId`, `AttachmentUpload.visitorHash`, `AttachmentUpload.reservedBy`, `AttachmentUpload.reservedAt`, `AttachmentUpload.expiresAt`, `AttachmentUpload.createdAt`, with the indexes and `onDelete` rules stated there
- [X] T009 Add model `BookingAttachment` to packages/prisma/schema.prisma per data-model.md: `BookingAttachment.id`, `BookingAttachment.bookingId`, `BookingAttachment.bookingSeatId`, `BookingAttachment.recurringEventId`, `BookingAttachment.source`, `BookingAttachment.status`, `BookingAttachment.failureReason`, `BookingAttachment.blobId`, `BookingAttachment.fileName`, `BookingAttachment.fileKind`, `BookingAttachment.sizeBytes`, `BookingAttachment.addedByName`, `BookingAttachment.addedByEmail`, `BookingAttachment.addedByAttendeeId`, `BookingAttachment.sourceUrlEncrypted`, `BookingAttachment.sourceHost`, `BookingAttachment.fetchAttempts`, `BookingAttachment.fetchLeaseAt`, `BookingAttachment.resourceId`, `BookingAttachment.reusedFromId`, `BookingAttachment.releasedAt`, `BookingAttachment.openCount`, `BookingAttachment.deleteAfter`, `BookingAttachment.createdAt`, `BookingAttachment.updatedAt`, with the indexes and `onDelete` rules stated there, plus back-relations on `Booking` and `BookingSeat`
- [X] T010 Add model `EventTypeResource` to packages/prisma/schema.prisma per data-model.md: `EventTypeResource.id`, `EventTypeResource.eventTypeId`, `EventTypeResource.blobId`, `EventTypeResource.fileName`, `EventTypeResource.fileKind`, `EventTypeResource.sizeBytes`, `EventTypeResource.position`, `EventTypeResource.createdByUserId`, `EventTypeResource.createdAt`, plus the back-relation on `EventType`
- [X] T011 Add models `BookingAttachmentReuseChallenge`, `BookingAttachmentEmailHold` and `AttachmentLinkFetchLog` to packages/prisma/schema.prisma per data-model.md: `BookingAttachmentReuseChallenge.id`, `BookingAttachmentReuseChallenge.sourceAttachmentId`, `BookingAttachmentReuseChallenge.emailHash`, `BookingAttachmentReuseChallenge.codeHash`, `BookingAttachmentReuseChallenge.attempts`, `BookingAttachmentReuseChallenge.visitorHash`, `BookingAttachmentReuseChallenge.bookingId`, `BookingAttachmentReuseChallenge.expiresAt`, `BookingAttachmentReuseChallenge.consumedAt`, `BookingAttachmentReuseChallenge.createdAt`; `BookingAttachmentEmailHold.bookingId`, `BookingAttachmentEmailHold.emailKind`, `BookingAttachmentEmailHold.dueAt`, `BookingAttachmentEmailHold.releasedAt`, `BookingAttachmentEmailHold.createdAt`; `AttachmentLinkFetchLog.id`, `AttachmentLinkFetchLog.host`, `AttachmentLinkFetchLog.outcome`, `AttachmentLinkFetchLog.durationMs`, `AttachmentLinkFetchLog.createdAt`, with the indexes stated there
- [X] T012 Create the migration packages/prisma/migrations/<timestamp>_add_booking_attachments/migration.sql with `yarn prisma migrate dev --create-only --name add_booking_attachments` (tables and enums of T006–T011 only) and run `yarn prisma generate`
- [X] T013 Create packages/prisma/migrations/<timestamp>_seed_booking_attachments_feature/migration.sql inserting the `Feature` row described in data-model.md "Changes to existing data" (`Feature`), following agents/rules/data-prisma-feature-flags.md
- [X] T014 [P] Create packages/lib/dto/BookingAttachmentDto.ts with `BookingAttachmentDto`, `BookingAttachmentSummaryDto`, `EventTypeResourceDto`, `AttachmentUploadResultDto`, `AdminAttachmentDto` and the string-literal unions mirroring the enums, exactly the fields of data-model.md "DTOs", with Zod schemas for each; no Prisma imports
- [X] T015 [P] Add attachment error codes to packages/lib/errorCodes.ts, one per message key in contracts/http-api.md "Errors" and contracts/trpc-api.md "Errors", plus `attachments_required`

### Generic helpers (PR 2)

- [X] T016 [P] Create packages/lib/attachments/fileKinds.ts: extension → kind per data-model.md enum `AttachmentFileKind`, and per kind the served content type, inline-capable flag (table in contracts/http-api.md) and leading-byte signature check; unit tests in packages/lib/attachments/fileKinds.test.ts covering every accepted extension, rejected extensions, case-insensitivity and signature mismatches
- [X] T017 [P] Create packages/lib/attachments/sanitizeFileName.ts (FR-009: path separators, control characters and markup removed; result fits `AttachmentUpload.fileName` in data-model.md) with unit tests in packages/lib/attachments/sanitizeFileName.test.ts
- [X] T018 [P] Create packages/lib/attachments/formatFileNumber.ts (format `F-<n>`; parse `F-<n>` case-insensitively or `<n>`; reject anything else) and a human-readable size formatter, with unit tests in packages/lib/attachments/formatFileNumber.test.ts

### Storage layer (PR 3, first half)

- [X] T019 [P] Write the byte-fidelity and size-limit suite packages/features/booking-attachments/storage/DatabaseAttachmentStorage.integration-test.ts: write then read a sample of each accepted kind and compare SHA-256 (SC-004); a stream longer than `maxBytes` is aborted and leaves no completed blob (FR-003); reads return one chunk at a time — **Written; not run — no database in the implementation environment.**
- [X] T020 Create packages/features/booking-attachments/storage/IAttachmentStorage.ts (`write(stream, maxBytes)`, `read(blob)`, `delete(blob)` as in research.md R2)
- [X] T021 Create packages/features/booking-attachments/repositories/PrismaAttachmentBlobRepository.ts: create incomplete blob, append chunk, mark complete (sets `AttachmentBlob.sizeBytes`, `AttachmentBlob.sha256`, `AttachmentBlob.completedAt` per data-model.md), read chunk by `(blobId, index)`, delete, find unreferenced blobs older than a cutoff, sum stored bytes
- [X] T022 Create packages/features/booking-attachments/storage/DatabaseAttachmentStorage.ts implementing `IAttachmentStorage` over `AttachmentBlobChunk` (chunk size per data-model.md `AttachmentBlobChunk.data`), counting received bytes and hashing while writing, deleting the partial blob on abort or overflow
- [X] T023 Create packages/features/booking-attachments/storage/AttachmentStorageFactory.ts choosing the write backend once from the constant of T004 and the read backend from `AttachmentBlob.backend` (data-model.md); selecting `s3` without the S3 backend or its required settings throws a logged configuration error and never falls back (contracts/operator-config.md "Misconfiguration")
- [X] T024 Create DI modules packages/features/booking-attachments/di/AttachmentBlobRepository.module.ts and packages/features/booking-attachments/di/AttachmentStorage.module.ts using `bindModuleToClassOnToken` and the Prisma module loader

**Checkpoint**: Schema migrated, helpers tested, bytes can be written and read back identically

---

## Phase 3: User Story 1 - Attendee attaches files while booking, host finds them with the booking (Priority: P1) 🎯 MVP

**Goal**: A host adds an Attachments question; an attendee uploads files while booking; the host sees a paperclip with a count and can open and download each file unchanged. Nobody else can obtain a file.

**Independent Test**: quickstart.md scenarios 1, 2 and 3 — book with two files, host opens/downloads both with matching checksums; every access by number without the right credential returns the same 404; an unattached upload disappears after expiry.

### Tests for User Story 1 (write first, they must fail) ⚠️

- [X] T025 [P] [US1] Write packages/features/booking-attachments/services/BookingAttachmentAccessService.test.ts as a table-driven suite with a fake repository covering all 17 "Required test cases" and both matrices of contracts/access-policy.md (seated cases included now, so seated bookings fail closed before US6)
- [X] T026 [P] [US1] Write packages/features/booking-attachments/services/AttachmentServeService.test.ts: headers per kind exactly as contracts/http-api.md, with hostile samples (HTML named `.pdf`, `.png`, `.txt`; SVG with script; PDF/HTML polyglot) asserting `attachment` disposition whenever the leading bytes do not match, `download=1` forcing `attachment`, and unchanged body bytes (SC-008)
- [X] T027 [P] [US1] Write packages/features/booking-attachments/services/AttachmentUploadService.test.ts: lying `Content-Length` and missing `Content-Length` (FR-003), unaccepted extension, flag off, event type without the question, each of the three pending caps of research.md R4, and that the returned token is not stored (data-model.md `AttachmentUpload.tokenHash`)
- [X] T028 [P] [US1] Write packages/features/booking-attachments/services/BookingAttachmentSubmissionService.test.ts: over `maxFiles`, required with nothing, token reused by a second submission, token from another event type, expired token, short reserve count refuses before any booking exists, reservation released on failed booking, non-web creation source carrying `attachments` refused and not subject to "required" (rules table in contracts/booking-and-webhook-payloads.md "Booking request")
- [X] T029 [P] [US1] Write the booking-flow test packages/features/bookings/lib/handleNewBooking/test/booking-attachments.test.ts with `bookingScenario`: booking with two tokens creates two `READY` rows attributed to the booker's `Attendee` row, the field leaves nothing in `Booking.responses`, the response carries `attachments.attached`, a recurring submission binds once with `recurringEventId`

### Upload intake (PR 3, second half)

- [X] T030 [US1] Create packages/features/booking-attachments/repositories/PrismaAttachmentUploadRepository.ts: create, reserve (the conditional update of data-model.md "AttachmentUpload" rules, returning the affected count), release reservation, find reserved by submission, delete on bind, delete expired, pending counts by `visitorHash` and by `eventTypeId`, pending byte total. No method returns contents
- [X] T031 [P] [US1] Create packages/features/booking-attachments/lib/attachmentsFieldSchema.ts: Zod for the question options (data-model.md "Changes to existing data" → `EventType.bookingFields`: `maxFiles`, `allowLinks`), Zod for the submission object of contracts/booking-and-webhook-payloads.md, and `getAttachmentsQuestion(bookingFields)` returning the single question or null; unit tests in packages/features/booking-attachments/lib/attachmentsFieldSchema.test.ts
- [X] T032 [US1] Create packages/features/booking-attachments/services/AttachmentUploadService.ts: processing order of contracts/http-api.md (flag → scope → extension → quotas → stream → create), `eventTypeId` scope only in this task, visitor hash via `packages/lib/server/PiiHasher.ts`, 32-byte random token returned once, `AttachmentUpload.expiresAt` per data-model.md, rate limit via `checkRateLimitAndThrowError` in addition to the database caps; with DI module and container in packages/features/booking-attachments/di/AttachmentUploadService.module.ts and packages/features/booking-attachments/di/AttachmentUploadService.container.ts
- [X] T033 [US1] Create the route handler apps/web/app/api/booking-attachments/uploads/route.ts (`POST`, Node runtime, `defaultResponderForAppDir`): read `X-File-Name`, refuse on declared `Content-Length` above the limit, pass the body stream to the service, return `201` with `AttachmentUploadResultDto`, map errors to the statuses and keys of contracts/http-api.md; no rules in the handler

### Access and serving (PR 4)

- [X] T034 [US1] Create packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts: content/metadata reads take `(bookingId | recurringEventId, attachmentId)` or `(bookingSeatId, attachmentId)` and never `attachmentId` alone (plan.md invariant 1); list by booking; list by seat; create many in a transaction; delete; count attendee-source rows per booking or seat under a row lock on the booking (data-model.md "BookingAttachment" validation rules); grouped count by booking ids for the bookings list
- [X] T035 [US1] Create packages/features/booking-attachments/services/BookingAttachmentAccessService.ts with `resolveViewer(credential)` and `authorize(viewer, action, attachment)` implementing contracts/access-policy.md in full (credential table, host definition, "on the booking", read matrix, change matrix, flag-off rule, impersonation rule, uniform refusals); the narrow host rule is implemented here from booking, event-type host and attendee data and does not call `doesUserIdHaveAccessToBooking`; DI module and container in packages/features/booking-attachments/di/BookingAttachmentAccessService.module.ts and .container.ts
- [X] T036 [US1] Create packages/features/booking-attachments/services/AttachmentServeService.ts building the response headers and body stream from the stored kind and leading bytes per contracts/http-api.md `GET` tables; DI module and container in packages/features/booking-attachments/di/AttachmentServeService.module.ts and .container.ts
- [X] T037 [US1] Create the route handler apps/web/app/api/booking-attachments/[number]/route.ts (`GET` and `HEAD`): with neither `uid` nor `seat` and no session redirect to sign-in before any lookup; otherwise resolve viewer → authorize → serve; every refusal is the fixed `404` of contracts/http-api.md with identical body and headers; unit test apps/web/app/api/booking-attachments/[number]/route.test.ts asserting byte-identical refusals for unknown number, foreign booking and signed-in non-host

### Attachments question (PR 5)

- [X] T038 [US1] Add `attachments` to `fieldTypeEnum` and the optional `maxFiles` / `allowLinks` members to the field schema in packages/prisma/zod-utils.ts and packages/features/form-builder/schema.ts, and register the type in packages/features/form-builder/fieldTypes.ts (constraints: data-model.md "Changes to existing data" → `EventType.bookingFields`)
- [X] T039 [US1] Validate the question in packages/trpc/server/routers/viewer/eventTypes/heavy/update.handler.ts as stated in contracts/trpc-api.md "Existing procedures touched" (`viewer.eventTypes` update), with cases added to packages/trpc/server/routers/viewer/eventTypes/heavy/update.handler.test.ts
- [X] T040 [US1] Make packages/features/bookings/lib/getBookingResponsesSchema.ts skip fields of type `attachments` so the question never has a stored response, with a test case in the existing schema test next to it
- [X] T041 [US1] Offer the Attachments field type with its options (label, required, maximum files, allow links) in apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx only while the flag is on and only when the event type has no such field yet
- [X] T042 [US1] Expose the per-file size limit and accepted extensions on the public event query in packages/trpc/server/routers/publicViewer/event.handler.ts (only when the event type has the question and the flag is on)
- [X] T043 [P] [US1] Create the hook apps/web/modules/booking-attachments/hooks/useAttachmentUpload.ts: one `XMLHttpRequest` per file started on selection, progress, client-side pre-checks for size and extension with messages naming the limit or accepted types, cancel, result token kept in form state
- [X] T044 [US1] Create apps/web/modules/booking-attachments/components/AttachmentsField.tsx (file picker, per-file progress and error, remove before submit, count limited to `maxFiles`, required message) and register it as the renderer for `attachments` in apps/web/modules/form-builder/components/Components.tsx; it writes `attachments.uploadTokens` into the booking request, not into `responses`

### Booking submission (PR 6)

- [X] T045 [US1] Add the optional `attachments` member (schema from T031) to packages/features/bookings/lib/bookingCreateBodySchema.ts and pass it from the booker form submission in apps/web/modules/bookings/components/BookEventForm/BookEventForm.tsx
- [X] T046 [US1] Create packages/features/booking-attachments/services/BookingAttachmentSubmissionService.ts with `validate`, `reserve`, `bind` and `releaseReservation` per plan.md "Booking submission" steps 1–3 and 5 for upload tokens: limits read from the stored event type, bind in one transaction creating `READY` rows with `BookingAttachment.addedByName` / `BookingAttachment.addedByEmail` / `BookingAttachment.addedByAttendeeId` copied from the `Attendee` row and `BookingAttachment.deleteAfter` set (data-model.md), upload rows deleted; DI module and container in packages/features/booking-attachments/di/BookingAttachmentSubmissionService.module.ts and .container.ts
- [X] T047 [P] [US1] Create the four audit action services packages/features/booking-audit/lib/actions/AttachmentAddedAuditActionService.ts, AttachmentReplacedAuditActionService.ts, AttachmentRemovedAuditActionService.ts and AttachmentReusedAuditActionService.ts with the `data` shape of data-model.md "Changes to existing data" → `BookingAudit`, register them in packages/features/booking-audit/lib/service/BookingAuditActionServiceRegistry.ts and the producer interface, with tests in packages/features/booking-audit/lib/actions/__tests__/
- [X] T048 [US1] Call validate → reserve before booking creation and bind (with "File added" audit entries) after it in packages/features/bookings/lib/service/RegularBookingService.ts, releasing the reservation when the booking fails, and add `attachments.attached` to the booking response
- [X] T049 [US1] Bind once per recurring submission in packages/features/bookings/lib/service/RecurringBookingService.ts: files go on the first occurrence with `BookingAttachment.recurringEventId` set (data-model.md), later occurrences must not repeat the object

### Host views (PR 7)

- [X] T050 [US1] Create packages/features/booking-attachments/services/BookingAttachmentService.ts with `listForHost(user, bookingUid)` and `removeByHost(user, bookingUid, number)` (any file, any time, flag on or off, "File removed" audit entry with `via: "host"`), mapping rows to `BookingAttachmentDto`; DI module and container in packages/features/booking-attachments/di/BookingAttachmentService.module.ts and .container.ts; unit tests in packages/features/booking-attachments/services/BookingAttachmentService.test.ts
- [X] T051 [US1] Create the router packages/trpc/server/routers/viewer/bookingAttachments/_router.ts with `listForBooking` and `remove` (schema and handler files beside it, contracts/trpc-api.md "Hosts and event type editors") and mount it in packages/trpc/server/routers/viewer/_router.tsx
- [X] T052 [US1] Add `attachmentCount` to the bookings list in packages/trpc/server/routers/viewer/bookings/get.handler.ts using one grouped query per page and counting only for hosts of each booking, with a case in packages/trpc/server/routers/viewer/bookings/get.handler.test.ts
- [X] T053 [P] [US1] Show the paperclip and count in apps/web/components/booking/BookingListItem.tsx and apps/web/modules/bookings/hooks/useBookingListColumns.tsx
- [X] T054 [P] [US1] Create apps/web/modules/booking-attachments/components/HostFilesSection.tsx (number, name, size, sender name and email, Open in a new tab, Download, Remove with confirmation) using `viewer.bookingAttachments.listForBooking`, and render it in apps/web/modules/bookings/components/BookingDetailsSheet.tsx
- [X] T055 [P] [US1] Render the four new audit actions as "File added / replaced / removed / reused" in apps/web/modules/booking-audit/components/BookingHistory.tsx
- [X] T056 [US1] Add the UI strings and error-message keys used by T033–T055 to packages/i18n/locales/en/common.json
- [X] T057 [US1] Create apps/web/playwright/booking-attachments.e2e.ts with the US1 journey (add question, book with two files, paperclip count, open, download with checksum compare, required blocked, oversized and wrong-type refused) and the starred access cases 1, 2, 4, 9, 10 of contracts/access-policy.md — **Written; E2E not run (no browser or database).**

**Checkpoint**: User Story 1 works end to end and is the MVP

---

## Phase 4: User Story 2 - Attendee reviews and changes files after booking (Priority: P2)

**Goal**: The booking page shows a Files card; until the start time the attendee can add, replace (same number) and remove their files.

**Independent Test**: quickstart.md scenario 4 — replace, add, hit the limit, remove; host view matches after each step; all three changes are refused after the start time when called directly.

### Tests for User Story 2 ⚠️

- [X] T058 [P] [US2] Extend packages/features/booking-attachments/services/BookingAttachmentService.test.ts for link-holder changes: add within and at the limit (counted under lock), replace keeps the number and swaps `blobId`, remove, foreign number → one `NOT_FOUND`, start time passed / cancelled / rejected → refused, flag off → refused, attribution always from the `Attendee` row, replace still allowed after the question was removed while add is not

### Implementation for User Story 2 (PR 8)

- [X] T059 [US2] Add the booking scope (`uid` / `seat`) to packages/features/booking-attachments/services/AttachmentUploadService.ts: viewer resolved by the access service, change preconditions checked, `AttachmentUpload.bookingId` / `AttachmentUpload.bookingSeatId` set (data-model.md), and accept those parameters in apps/web/app/api/booking-attachments/uploads/route.ts
- [X] T060 [US2] Add `listForViewer`, `add`, `replace` and `remove` for booking-link holders to packages/features/booking-attachments/services/BookingAttachmentService.ts per contracts/access-policy.md "Change matrix" and contracts/trpc-api.md outputs (`canAdd`, `remaining`, `allowLinks`, `windowOpen`), each change writing its audit entry with the attendee actor and `via: "booking_link"`
- [X] T061 [US2] Create the public router packages/trpc/server/routers/publicViewer/bookingAttachments/_router.ts with `list`, `add` (upload token), `replace` and `remove` (schema and handler files beside it, inputs and error codes of contracts/trpc-api.md; no name or email input) and mount it in packages/trpc/server/routers/publicViewer/_router.tsx
- [X] T062 [P] [US2] Create the hook apps/web/modules/booking-attachments/hooks/useBookingFiles.ts wrapping the public procedures and the booking-scoped upload
- [X] T063 [US2] Create apps/web/modules/booking-attachments/components/FilesCard.tsx (name as plain text, size, number, who added it, Open, Download; Add / Replace / Remove shown only when the list response allows them) and render it in apps/web/modules/bookings/views/bookings-single-view.tsx with the `uid` or seat credential from the page
- [X] T064 [US2] Add the Files card strings and the `attachments_window_closed`, `attachments_limit_reached`, `attachments_invalid_upload`, `attachments_not_found` messages to packages/i18n/locales/en/common.json
- [X] T065 [US2] Add the US2 journey and starred access case 12 of contracts/access-policy.md to apps/web/playwright/booking-attachments.e2e.ts — **Written; E2E not run (no browser or database).**

**Checkpoint**: User Stories 1 and 2 work

---

## Phase 5: User Story 3 - Host shares pre-read resources with people who book (Priority: P2)

**Goal**: A Resources tab holds up to 5 files per event type; confirmed bookings receive them; unpaid, pending, rejected and cancelled bookings do not.

**Independent Test**: quickstart.md scenario 5 — resources appear on an ordinary booking at once, only after acceptance or payment otherwise, never for someone who has not booked; attendees cannot change them; a sixth upload is refused.

### Tests for User Story 3 ⚠️

- [X] T066 [P] [US3] Write packages/features/booking-attachments/services/EventTypeResourceService.test.ts: add within and at the limit of data-model.md "EventTypeResource" rules (counted under lock), token must be a `RESOURCE` upload for the same event type, only editors may add/remove, managed child cannot manage and reads the parent's
- [X] T067 [P] [US3] Write packages/features/booking-attachments/services/BookingAttachmentLifecycleService.test.ts for release: snapshot rows carry `releasedAt` at creation only for an `ACCEPTED` booking with no payment outstanding; `releaseResources` sets it once on acceptance and on payment success; a booking keeps its snapshot after the Resources tab changes; no blob is copied (FR-031)

### Implementation for User Story 3 (PR 9)

- [X] T068 [US3] Create packages/features/booking-attachments/repositories/PrismaEventTypeResourceRepository.ts (list by event type ordered by `EventTypeResource.position`, count under a lock on the event type row, create, delete) with DI module packages/features/booking-attachments/di/EventTypeResourceRepository.module.ts
- [X] T069 [US3] Add the `purpose=resource` scope to packages/features/booking-attachments/services/AttachmentUploadService.ts and apps/web/app/api/booking-attachments/uploads/route.ts: session required, same edit-permission check as the event type update procedure, `AttachmentUpload.purpose` and `AttachmentUpload.uploadedByUserId` set (data-model.md)
- [X] T070 [US3] Create packages/features/booking-attachments/services/EventTypeResourceService.ts (`list`, `add`, `remove`) returning `EventTypeResourceDto`, with DI module and container in packages/features/booking-attachments/di/EventTypeResourceService.module.ts and .container.ts
- [X] T071 [US3] Add `resources.list`, `resources.add` and `resources.remove` to packages/trpc/server/routers/viewer/bookingAttachments/_router.ts with schema and handler files under packages/trpc/server/routers/viewer/bookingAttachments/resources/ (contracts/trpc-api.md)
- [X] T072 [US3] Create apps/web/modules/booking-attachments/components/ResourcesTab.tsx (list, upload with progress, remove, limit message) and add the `resources` tab to apps/web/modules/event-types/components/EventTypeWebWrapper.tsx, shown only while the flag is on and not on managed child event types
- [X] T073 [US3] Extend `bind` in packages/features/booking-attachments/services/BookingAttachmentSubmissionService.ts to snapshot the event type's (or managed parent's) resources as `RESOURCE` rows pointing at the same blob, with `BookingAttachment.resourceId`, attribution to the organizer and `BookingAttachment.releasedAt` per data-model.md and research.md R8; skipped while the flag is off; applies to every creation source
- [X] T074 [US3] Create packages/features/booking-attachments/services/BookingAttachmentLifecycleService.ts with `releaseResources(bookingId, seatId?)` (idempotent conditional update) and DI module and container in packages/features/booking-attachments/di/BookingAttachmentLifecycleService.module.ts and .container.ts
- [X] T075 [US3] Call `releaseResources` when a host accepts in packages/features/bookings/lib/handleConfirmation.ts so the confirmation email that follows can list the resources
- [X] T076 [US3] Release on payment success: confirm the hook named in research.md R8 "Verify", then call `releaseResources` from the booking-confirmation path that packages/app-store/_utils/payments/handlePaymentSuccess.ts already invokes, or through a callback passed into it by its caller; packages/app-store must not import `@calcom/features/booking-attachments`
- [X] T077 [US3] Increment `BookingAttachment.openCount` (data-model.md) when a released resource is served to a link holder in apps/web/app/api/booking-attachments/[number]/route.ts via a repository method added to packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts
- [X] T078 [US3] Show resources in apps/web/modules/booking-attachments/components/HostFilesSection.tsx collapsed by origin resource with a "not yet shared" state, and as read-only entries (no Replace / Remove) in apps/web/modules/booking-attachments/components/FilesCard.tsx
- [X] T079 [US3] Add the Resources strings to packages/i18n/locales/en/common.json
- [X] T080 [US3] Add the US3 journey and starred access case 11 of contracts/access-policy.md (requires-confirmation: nothing while pending or rejected, available after acceptance; attendee cannot remove a resource) to apps/web/playwright/booking-attachments.e2e.ts — **Written; E2E not run (no browser or database).**

**Checkpoint**: User Stories 1–3 work

---

## Phase 6: User Story 4 - Files appear in emails, calendar events and webhooks (Priority: P3)

**Goal**: Emails, the calendar description and webhook payloads all describe the booking's files for their recipient, and files stay with a rescheduled booking.

**Independent Test**: quickstart.md scenario 6 — host email, attendee email, calendar description and webhook body describe the same files; each webhook `url` returns the file; reschedule keeps and repeats them; a replacement fires the new trigger.

### Tests for User Story 4 ⚠️

- [X] T081 [P] [US4] Write packages/features/booking-attachments/services/BookingAttachmentNotificationService.test.ts: one query builds host list, per-attendee lists, calendar summary and webhook list; only `READY` files; resources only when released and the booking is `ACCEPTED`; never `sourceUrlEncrypted`, failed or fetching entries; link forms per recipient as in contracts/booking-and-webhook-payloads.md "Emails"
- [X] T082 [P] [US4] Add cases to packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.test.ts asserting the `attachments` shape of contracts/booking-and-webhook-payloads.md, its omission when empty, and that `CalendarEvent.attachments` is never serialised into the payload
- [X] T083 [P] [US4] Add cases to the `getRichDescription` tests for packages/lib/CalEventParser.ts: numbers and names, no links, section absent when there are no files

### Implementation for User Story 4 (PR 10)

- [X] T084 [US4] Add the optional `attachments` member (`hostFiles`, `attendeeFilesByEmail`, `calendarSummary`) to `CalendarEvent` in packages/types/Calendar.d.ts
- [X] T085 [US4] Create packages/features/booking-attachments/services/BookingAttachmentNotificationService.ts with `buildForBooking(bookingId)` returning `{ hostFiles, attendeeFilesByEmail, calendarSummary, webhookFiles(seatId?) }` as `BookingAttachmentSummaryDto` lists, grouped with a `Map` (no nested scans); DI module and container in packages/features/booking-attachments/di/BookingAttachmentNotificationService.module.ts and .container.ts
- [X] T086 [US4] Fill `CalendarEvent.attachments` where the event is built for confirmation, request and reschedule emails: packages/features/bookings/lib/service/RegularBookingService.ts, packages/features/bookings/lib/handleConfirmation.ts and packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts (which rebuilds the event from the booking id)
- [X] T087 [P] [US4] Create packages/emails/src/components/AttachmentsInfo.tsx (number, plain-text name, human-readable size, Open link) and render it with the recipient's list in packages/emails/src/templates/BaseScheduledEmail.tsx, OrganizerScheduledEmail.tsx, OrganizerRequestEmail.tsx and AttendeeRequestEmail.tsx so that scheduled, rescheduled and request emails carry the Files block
- [X] T088 [P] [US4] Append the plain-text "Files:" section from `calendarSummary` in `getRichDescription` and `getRichDescriptionHTML` in packages/lib/CalEventParser.ts
- [X] T089 [US4] Write `attachments` on `BOOKING_CREATED` and `BOOKING_RESCHEDULED` payloads from `webhookFiles` in packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.ts and its types in packages/features/webhooks/lib/factory/versioned/v2021-10-20/types.ts and packages/features/webhooks/lib/dto/types.ts
- [X] T090 [US4] Add the `BOOKING_ATTACHMENTS_CHANGED` trigger: packages/features/webhooks/lib/constants.ts, payload builder for the shape in contracts/booking-and-webhook-payloads.md "New trigger", a send method in packages/features/webhooks/lib/service/BookingWebhookService.ts, and make it selectable in apps/web/modules/webhooks/components/WebhookForm.tsx
- [X] T091 [US4] Emit `BOOKING_ATTACHMENTS_CHANGED` after each successful change in packages/features/booking-attachments/services/BookingAttachmentService.ts (`added`, `replaced`, `removed`) and from `releaseResources` in packages/features/booking-attachments/services/BookingAttachmentLifecycleService.ts (`released`), through an injected webhook port so the services stay testable
- [X] T092 [US4] Add `moveToRescheduledBooking(oldId, newId, seatId?)` to packages/features/booking-attachments/services/BookingAttachmentLifecycleService.ts (repoints `BookingAttachment.bookingId`, recomputes `BookingAttachment.deleteAfter`, re-evaluates release when the new booking needs confirmation; research.md R14) and call it from the reschedule path in packages/features/bookings/lib/service/RegularBookingService.ts after the new booking row exists; add a case to packages/features/bookings/lib/handleNewBooking/test/reschedule.test.ts
- [X] T093 [US4] Add a test in packages/features/booking-attachments/services/BookingAttachmentAccessService.test.ts or a booking-flow test proving case 16 of contracts/access-policy.md end to end with round-robin reassignment (no attachment write, access follows the new host)
- [X] T094 [US4] Add the email, calendar and webhook-form strings to packages/i18n/locales/en/common.json

**Checkpoint**: User Stories 1–4 work

---

## Phase 7: User Story 5 - Attendee adds a file from a link (Priority: P3)

**Goal**: An attendee pastes a share link; after the booking is made the server fetches the file safely and stores its own copy; failures show a fixed reason and can be retried.

**Independent Test**: quickstart.md scenario 7 — provider links are fetched; restricted links show "needs permission"; every internal destination, directly or by redirect, shows "link not allowed" with no request reaching it; an operator-allowed internal host works; the pasted URL is absent from emails, webhooks, logs and the row after the fetch.

### Tests for User Story 5 (write first, they must fail) ⚠️

- [X] T095 [P] [US5] Write packages/lib/server/publicFetch.test.ts as the table of research.md R10 "Tests" with a stub resolver and a local server: every non-public range, IPv4-mapped IPv6, alternative IP spellings, user-info in URL, non-http schemes, redirect to private, more than 5 redirects, DNS rebinding (public then private answer), own host names, metadata names, allow-listed internal host, allow-list never unlocking the destinations of contracts/operator-config.md "What the allow-list can never unlock", 60-second deadline, byte ceiling (SC-009)
- [X] T096 [P] [US5] Write packages/features/booking-attachments/lib/providerLinks.test.ts with fixtures for each rewrite rule of research.md R11 and pass-through for other hosts
- [X] T097 [P] [US5] Write packages/features/booking-attachments/services/AttachmentLinkFetchService.test.ts: duplicate task delivery is harmless (claim by conditional update), each `AttachmentFailureReason` of data-model.md is reachable, HTML response classification, name from response else from the URL, `sourceUrlEncrypted` erased at every terminal state, nothing from the remote response body or headers is stored on failure, the log row holds host, outcome and duration only, the last pending fetch releases the email hold

### Implementation for User Story 5 (PR 11)

- [X] T098 [US5] Create packages/lib/server/publicFetch.ts on `node:http` / `node:https` exactly as research.md R10 (address-class check inside the socket `lookup`, manual redirects re-checked, refusal list, operator allow-list from T004, single deadline, streamed body with ceiling, result `{ ok, stream, headers } | { ok: false, reason }`); it must not call `validateUrlForSSRF` and must not import from `@calcom/features`
- [X] T099 [P] [US5] Create packages/features/booking-attachments/lib/providerLinks.ts with the rewrite table of research.md R11
- [X] T100 [US5] Add to packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts: create `FETCHING` link rows, claim by `BookingAttachment.status` and `BookingAttachment.fetchLeaseAt`, mark `READY` / `FAILED` with `BookingAttachment.failureReason` while clearing `BookingAttachment.sourceUrlEncrypted`, increment `BookingAttachment.fetchAttempts`, count pending fetches per booking, append `AttachmentLinkFetchLog`, and create / conditionally release `BookingAttachmentEmailHold` (all fields per data-model.md)
- [X] T101 [US5] Create packages/features/booking-attachments/services/AttachmentLinkFetchService.ts (claim → decrypt → rewrite → `publicFetch` streamed into storage → validate extension and leading bytes → terminal state → fetch log → "File added" audit entry by the system actor → `BOOKING_ATTACHMENTS_CHANGED` → release hold if last) with DI module and container in packages/features/booking-attachments/di/AttachmentLinkFetchService.module.ts and .container.ts; operational logs carry host, outcome and duration only (FR-015)
- [X] T102 [US5] Add the task types `fetchBookingAttachmentLink` and `releaseBookingAttachmentEmails` to packages/features/tasker/tasker.ts and packages/features/tasker/tasks/index.ts with handlers in packages/features/tasker/tasks/bookingAttachments/fetchBookingAttachmentLink.ts and packages/features/tasker/tasks/bookingAttachments/releaseBookingAttachmentEmails.ts (Zod payloads `{ attachmentId }` and `{ bookingId }`, services loaded from containers by dynamic import)
- [X] T103 [US5] Add email-hold release to packages/features/booking-attachments/services/BookingAttachmentNotificationService.ts: whoever first sets `BookingAttachmentEmailHold.releasedAt` (data-model.md) sends the held email set once through packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts
- [X] T104 [US5] Extend packages/features/booking-attachments/services/BookingAttachmentSubmissionService.ts for `links`: validation rules of contracts/booking-and-webhook-payloads.md (allowed by the question, `http`/`https`, length), `FETCHING` rows with `BookingAttachment.sourceUrlEncrypted` (via `symmetricEncrypt` in packages/lib/crypto.ts) and `BookingAttachment.sourceHost`, links counted toward `maxFiles`, `attachments.fetching` in the response
- [X] T105 [US5] In packages/features/bookings/lib/service/RegularBookingService.ts, when the submission has links: enqueue one fetch task per link, create the email hold with `BookingAttachmentEmailHold.emailKind` and `BookingAttachmentEmailHold.dueAt` (data-model.md), schedule `releaseBookingAttachmentEmails`, and skip the inline confirmation email (FR-035); bookings without links send email inline as before
- [X] T106 [US5] Add `add` with `{ link }` and `retryLink` to packages/features/booking-attachments/services/BookingAttachmentService.ts and packages/trpc/server/routers/publicViewer/bookingAttachments/ (retry cap per data-model.md `BookingAttachment.fetchAttempts`; errors per contracts/trpc-api.md); the pasted link is never returned by any procedure
- [X] T107 [US5] Add "Add from a link" to apps/web/modules/booking-attachments/components/AttachmentsField.tsx (only when `allowLinks`) and to apps/web/modules/booking-attachments/components/FilesCard.tsx, with "being fetched" and "Couldn't fetch — <fixed reason>" states showing only the host name, and retry by pasting a new link
- [X] T108 [US5] Add the link strings and one message per `AttachmentFailureReason` to packages/i18n/locales/en/common.json
- [ ] T109 [US5] Verify the provider rewrite rules of T099 against live public shares from Google Drive, Dropbox, OneDrive and Box (plan.md open item 6), correct the table and fixtures in packages/features/booking-attachments/lib/providerLinks.ts and providerLinks.test.ts, and record the verified forms and date in specs/001-booking-attachments/research.md R11 — **NOT DONE: no outbound access to the providers from the implementation environment; the rewrite table is unverified against live shares.**

**Checkpoint**: User Stories 1–5 work

---

## Phase 8: User Story 6 - Each seat attaches files on a seated event (Priority: P3)

**Goal**: Each seat attaches up to the limit; the host sees the whole session's files with senders; each seat attendee sees only their own files and the resources.

**Independent Test**: quickstart.md scenario 8 — three seats with a file each; host sees three; seat A's link lists one; B's number with A's seat and A's number with the shared `uid` both return 404; cancelling seat A makes its file host-only with a 30-day deadline.

### Tests for User Story 6 ⚠️

- [X] T110 [P] [US6] Add a seated booking-flow suite to packages/features/bookings/lib/handleSeats/test/handleSeats.test.ts: each seat binds with `BookingAttachment.bookingSeatId`, limit counted per seat, per-seat resource rows, seat cancel leaves host-only rows with the 30-day `deleteAfter`, seat reschedule moves only that seat's rows
- [X] T111 [P] [US6] Add seated cases to packages/features/booking-attachments/services/BookingAttachmentNotificationService.test.ts: attendee email lists only their own files and resources, calendar summary lists resources only, webhook list is for one seat, no other seat's name, email, file name or count in any attendee-facing output

### Implementation for User Story 6 (PR 12)

- [X] T112 [US6] Run validate → reserve → bind per seat in packages/features/bookings/lib/handleSeats/create/createNewSeat.ts through `BookingAttachmentSubmissionService`, passing the new seat so rows get `BookingAttachment.bookingSeatId` (data-model.md) and the limit is counted per seat
- [X] T113 [US6] Make resource snapshot and release per seat in packages/features/booking-attachments/services/BookingAttachmentSubmissionService.ts and BookingAttachmentLifecycleService.ts, and confirm the per-seat payment and confirmation hooks against packages/features/bookings/lib/handleSeats/handleSeats.ts and handlePaymentSuccess (plan.md open item 8)
- [X] T114 [US6] Before the seat is deleted in packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts, stamp the seat's rows with the cancelled-seat deadline through `BookingAttachmentLifecycleService.stampSeatCancelled(seatId)`; the `SetNull` on `BookingAttachment.bookingSeatId` (data-model.md) then makes them host-only
- [X] T115 [US6] Move a seat's rows on seat reschedule in packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts, and the session's rows on owner reschedule in packages/features/bookings/lib/handleSeats/reschedule/owner/moveSeatedBookingToNewTimeSlot.ts and combineTwoSeatedBookings.ts, via `moveToRescheduledBooking`
- [X] T116 [US6] Apply the seated rules in packages/features/booking-attachments/services/BookingAttachmentNotificationService.ts (per-seat attendee lists with `seat` URLs, resources-only calendar summary, `webhookFiles(seatId)`) and pass the seat when seat booking emails and webhooks are built in packages/features/bookings/lib/handleSeats/handleSeats.ts
- [X] T117 [US6] Pass the seat reference uid as the credential to apps/web/modules/booking-attachments/components/FilesCard.tsx from apps/web/modules/bookings/views/bookings-single-view.tsx on seated bookings, and render no card when only the shared booking uid is present
- [X] T118 [US6] Add the seated journey and starred access cases 5 and 6 of contracts/access-policy.md to apps/web/playwright/booking-attachments.e2e.ts — **Written; E2E not run (no browser or database).**

**Checkpoint**: User Stories 1–6 work

---

## Phase 9: User Story 7 - Attendee reuses a file they sent before (Priority: P4)

**Goal**: An attendee enters an earlier file number, proves control of the mailbox with a one-time code, and a reference copy is attached under a new number.

**Independent Test**: quickstart.md scenario 9 — reuse with the code works and storage does not grow; someone else typing the same email gets nothing without the code; every failure shows the same message; repeated attempts are refused.

### Tests for User Story 7 (write first, they must fail) ⚠️

- [X] T119 [P] [US7] Write packages/features/booking-attachments/services/AttachmentReuseService.test.ts: `request` returns the same body for eligible, unknown, someone else's, deleted, resource and non-`READY` numbers and sends a code only when eligible; a challenge row is written for misses too; `confirm` fails identically for wrong, expired, consumed and over-attempt codes (limits per data-model.md `BookingAttachmentReuseChallenge.attempts`, `BookingAttachmentReuseChallenge.expiresAt`, `BookingAttachmentReuseChallenge.consumedAt`); caps of research.md R13; success creates a `REUSE` row on the same blob within limit and window, attributed to the booking's attendee

### Implementation for User Story 7 (PR 13)

- [X] T120 [US7] Create packages/features/booking-attachments/repositories/PrismaAttachmentReuseChallengeRepository.ts (create, find active by source and `BookingAttachmentReuseChallenge.emailHash`, increment attempts, consume by conditional update, counts per email hash / visitor hash / booking in a time window) with DI module packages/features/booking-attachments/di/AttachmentReuseChallengeRepository.module.ts, and add the eligibility lookup by `(id, addedByEmail, status, source)` to packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts returning no contents
- [X] T121 [P] [US7] Create the reuse code email packages/emails/src/templates/AttachmentReuseCodeEmail.tsx with its sender in packages/emails, and a task handler packages/features/tasker/tasks/bookingAttachments/sendAttachmentReuseCode.ts registered in packages/features/tasker/tasker.ts and tasks/index.ts so response time does not depend on eligibility
- [X] T122 [US7] Create packages/features/booking-attachments/services/AttachmentReuseService.ts with `request` and `confirm` per research.md R13 (random 6-digit code stored as HMAC in `BookingAttachmentReuseChallenge.codeHash`; the existing booker-email TOTP is not used; "File reused" audit entry with `BookingAttachment.reusedFromId`; `BOOKING_ATTACHMENTS_CHANGED` with `reused`), DI module and container in packages/features/booking-attachments/di/AttachmentReuseService.module.ts and .container.ts
- [X] T123 [US7] Add `requestReuse` and `confirmReuse` to packages/trpc/server/routers/publicViewer/bookingAttachments/ per contracts/trpc-api.md (always `{ ok: true }` from `requestReuse`; one `attachments_reuse_failed` message; `attachments_too_many_attempts` at the caps)
- [X] T124 [US7] Handle `reuse` entries in packages/features/booking-attachments/services/BookingAttachmentSubmissionService.ts: verify each code for the booker email in the request, drop invalid entries into `attachments.notReused`, count valid ones toward `maxFiles`, re-check "required" afterwards (contracts/booking-and-webhook-payloads.md)
- [X] T125 [US7] Create apps/web/modules/booking-attachments/components/ReuseDialog.tsx (enter number → neutral "check your email" → enter code) and offer it from AttachmentsField.tsx and FilesCard.tsx in apps/web/modules/booking-attachments/components/
- [X] T126 [US7] Add the reuse strings (one neutral failure message) to packages/i18n/locales/en/common.json

**Checkpoint**: User Stories 1–7 work

---

## Phase 10: User Story 8 - Administrator sees storage use and cleans up, without reading files (Priority: P4)

**Goal**: Files are deleted on schedule; an administrator sees per-user and instance storage and can delete files but never open them; operators can choose an object store.

**Independent Test**: quickstart.md scenarios 10 and 3 — Storage section lists and deletes with no Open/Download; the clean-up route removes files past their deadline and unattached uploads, and their URLs return 404; cancelling stamps a 30-day deadline.

### Tests for User Story 8 ⚠️

- [X] T127 [P] [US8] Write packages/features/booking-attachments/services/AttachmentRetentionService.test.ts with frozen time: selection of expired uploads, rows past `BookingAttachment.deleteAfter`, clamp for cancelled/rejected bookings and for seatless rows on seated bookings, unreferenced-blob collection only when no `AttachmentUpload`, `BookingAttachment` or `EventTypeResource` references it, pruning of fetch log and challenges, idempotence (SC-010)
- [X] T128 [P] [US8] Write packages/features/booking-attachments/services/AttachmentAdminService.test.ts: `userStorage` totals and paging for bookings where the user is organizer, output is `AdminAttachmentDto` with no URL, `delete` writes an audit entry naming the administrator, `metrics` figures of contracts/trpc-api.md

### Implementation for User Story 8 (PR 14)

- [X] T129 [US8] Add `stampCancelledOrRejected(bookingId)` to packages/features/booking-attachments/services/BookingAttachmentLifecycleService.ts (deadline rule of research.md R18 applied to `BookingAttachment.deleteAfter`) and call it from packages/features/bookings/lib/handleCancelBooking.ts and from the rejection path in packages/trpc/server/routers/viewer/bookings/confirm.handler.ts
- [X] T130 [US8] Create packages/features/booking-attachments/services/AttachmentRetentionService.ts running the steps of research.md R18 in batches by id (object deleted before its row), returning the counters of contracts/http-api.md; add the batch queries it needs to the upload, booking-attachment, blob and reuse-challenge repositories; DI module and container in packages/features/booking-attachments/di/AttachmentRetentionService.module.ts and .container.ts
- [X] T131 [US8] Create apps/web/app/api/cron/booking-attachments-cleanup/route.ts authorised like apps/web/app/api/cron/webhookTriggers/route.ts and running regardless of the flag; schedule it hourly in apps/web/vercel.json and in a new .github/workflows/cron-booking-attachments-cleanup.yml modelled on cron-webhooks-triggers.yml
- [X] T132 [US8] Create packages/features/booking-attachments/services/AttachmentAdminService.ts (`userStorage`, `delete`, `metrics`) with the by-id metadata and aggregate queries added to packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts (none selects blob contents); DI module and container in packages/features/booking-attachments/di/AttachmentAdminService.module.ts and .container.ts
- [X] T133 [US8] Add `admin.userStorage`, `admin.delete` and `admin.metrics` behind the existing admin procedure under packages/trpc/server/routers/viewer/bookingAttachments/admin/ (contracts/trpc-api.md "Instance administrators"); no procedure returns contents or a content URL
- [X] T134 [US8] Create apps/web/modules/booking-attachments/components/AdminStorageSection.tsx (user total, instance total, paged list of number, name, size, booking date, Delete with confirmation; no Open or Download) and render it from apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/[id]/edit/page.tsx, which keeps the permission check
- [X] T135 [US8] Add the Storage section strings to packages/i18n/locales/en/common.json
- [X] T136 [US8] Add the administrator journey to apps/web/playwright/booking-attachments.e2e.ts: delete from the Storage section removes the file for host and attendee with a history entry; admin and impersonated sessions get the fixed 404 from the file route — **Written; E2E not run (no browser or database).**
- [X] T137 [US8] If G11 was approved in T001: add `@aws-sdk/client-s3` and `@aws-sdk/lib-storage` to packages/features/package.json and run `yarn` — **Dropped: G11 was not approved (plan.md open item 9).**
- [X] T138 [US8] If G11 was approved: create packages/features/booking-attachments/storage/S3AttachmentStorage.ts (streamed multipart write with the byte ceiling and hash, random `AttachmentBlob.objectKey` per data-model.md, proxied reads only, no presigned URLs, SDK loaded by dynamic import) with unit tests against a stubbed client in packages/features/booking-attachments/storage/S3AttachmentStorage.test.ts — **Dropped: G11 was not approved (plan.md open item 9).**
- [X] T139 [US8] If G11 was approved: wire the `s3` backend into packages/features/booking-attachments/storage/AttachmentStorageFactory.ts and run the fidelity suite of T019 against a local MinIO — **Dropped: G11 was not approved; `s3` is refused as a configuration error, with no fall-back.**

**Checkpoint**: All user stories work

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories

- [X] T140 [P] Write packages/features/booking-attachments/services/featureSwitch.test.ts proving FR-046 at every entry point: with the flag off the upload service, submission validation, public changes, link fetch, reuse and resource management refuse, resource snapshot is skipped, while host list/open/remove, admin list/delete and retention still work
- [X] T141 [P] Add a test in packages/features/bookings/lib/handleNewBooking/test/booking-attachments.test.ts for FR-047: API v2 / platform / routing-form creation sources carrying `attachments` are refused, book normally without it even when the question is required, and still receive resources under FR-029
- [X] T142 Add hostile-sample checks to apps/web/playwright/booking-attachments.e2e.ts: open each sample of T026 in Chromium, Firefox and WebKit and assert nothing executes (SC-008); confirm inline PDF renders under the response CSP in each engine and, where one refuses, make PDF download-only in packages/lib/attachments/fileKinds.ts rather than loosening the policy (plan.md open item 7), recording the result in specs/001-booking-attachments/research.md R6 — **Checks written in the E2E spec; never run (no browser or database). Firefox/WebKit and the inline-PDF fallback remain unverified.**
- [X] T143 [P] Review every new log statement under packages/features/booking-attachments/ and packages/lib/server/publicFetch.ts: no pasted URL, upload token, reuse code or remote response text is logged; file names are logged only after cleaning
- [X] T144 [P] Check import boundaries: nothing under packages/features/booking-attachments/ imports `@calcom/trpc` or `apps/web`; nothing under packages/lib/attachments/ or packages/lib/server/publicFetch.ts imports `@calcom/features`; packages/app-store has no import of the feature slice; Prisma is imported only in the five repositories
- [X] T145 Run `yarn type-check:ci --force`, `yarn biome check --write .` and the `TZ=UTC yarn vitest run` commands of specs/001-booking-attachments/quickstart.md "Automated checks"; fix type errors before test failures
- [ ] T146 Run the manual scenarios 1–11 of specs/001-booking-attachments/quickstart.md and tick its "Success criteria cross-check" table, noting any scenario that could not be run (for example scenario 5 step 4 without a payment app, scenario 7 without live provider links) — **NOT DONE: no database, browser or mail catcher in the implementation environment; none of scenarios 1–11 was run.**
- [ ] T147 Confirm each delivery slice of plan.md is its own draft PR under 500 changed lines and 10 code files with a conventional-commit title, splitting any slice that exceeds the limit — **NOT DONE: the work was left uncommitted in the working tree as instructed; no PRs exist. The change far exceeds the PR size limits and must be split along the plan's slices before review.**

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 gates the schema tasks and the S3 tasks.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Story 1 (Phase 3)**: Depends on Foundational. It carries the upload intake, the access policy, the file route and the booking-flow hook that every later story uses.
- **User Stories 2–8 (Phases 4–10)**: Each depends on User Story 1. See below for the few cross-story dependencies.
- **Polish (Phase 11)**: Depends on the stories being delivered.

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─▶ US2 ─┬─▶ US5 (Files card states, retry)
                            │        ├─▶ US6 (Files card with seat credential)
                            │        └─▶ US7 (reuse from the Files card)
                            ├─▶ US3 ─▶ US6 (per-seat resources)
                            ├─▶ US4 ─▶ US5 (email hold reuses the notification service)
                            │        └▶ US6 (per-seat notification lists)
                            └─▶ US8 (retention, admin; no dependency on US2–US7)
```

- **US1 (P1)**: No dependency on other stories.
- **US2 (P2)**: Needs US1. Independent of US3.
- **US3 (P2)**: Needs US1 (bind hook, file route). Independent of US2 except T078, which touches the Files card if it exists.
- **US4 (P3)**: Needs US1; lists resources if US3 is present; T091 emits from US2's changes if present.
- **US5 (P3)**: Needs US1, US2 (Files card, public router) and US4 (notification service for the email hold).
- **US6 (P3)**: Needs US1–US4. The access rules for seats already ship in US1 (T025, T035), so seated bookings fail closed until this story is delivered.
- **US7 (P4)**: Needs US1 and US2.
- **US8 (P4)**: Needs US1. T129–T131 (retention) can be pulled forward to follow US1 directly if files should not accumulate during beta.

### Within Each User Story

- Tests marked "write first" must exist and fail before the code they cover.
- Repositories before services, services before tRPC handlers and route handlers, those before UI.
- `packages/prisma/schema.prisma` tasks (T006–T011) are sequential; so are tasks that share a file (`BookingAttachmentSubmissionService.ts`, `RegularBookingService.ts`, `PrismaBookingAttachmentRepository.ts`, `common.json`, `booking-attachments.e2e.ts`).
- After any change that affects tRPC types run `yarn prisma generate` then `cd packages/trpc && yarn build`.

### Parallel Opportunities

- Setup: T002, T003, T004 together.
- Foundational: T014–T018 together once T012 is done; T019 alongside T020.
- US1: the five test tasks T025–T029 together; then T031, T043, T047 alongside the main chain; T053–T055 together once T051–T052 exist.
- US3: T066 and T067 together. US4: T081–T083 together, then T087 and T088. US5: T095–T097 together, T099 alongside T098.
- After US1, US2, US3, US4 and US8 can be staffed in parallel; US5, US6 and US7 follow as their dependencies land.

---

## Parallel Example: User Story 1

```bash
# Write the US1 suites together (they must fail first):
Task: "Access policy table suite in packages/features/booking-attachments/services/BookingAttachmentAccessService.test.ts"
Task: "Serve headers and hostile samples in packages/features/booking-attachments/services/AttachmentServeService.test.ts"
Task: "Upload intake suite in packages/features/booking-attachments/services/AttachmentUploadService.test.ts"
Task: "Submission limits suite in packages/features/booking-attachments/services/BookingAttachmentSubmissionService.test.ts"
Task: "Booking-flow test in packages/features/bookings/lib/handleNewBooking/test/booking-attachments.test.ts"

# Host views once the tRPC procedures exist:
Task: "Paperclip and count in apps/web/components/booking/BookingListItem.tsx"
Task: "HostFilesSection in apps/web/modules/booking-attachments/components/HostFilesSection.tsx"
Task: "Audit actions in apps/web/modules/booking-audit/components/BookingHistory.tsx"
```

## Parallel Example: User Story 5

```bash
Task: "publicFetch address and redirect table in packages/lib/server/publicFetch.test.ts"
Task: "Provider rewrite fixtures in packages/features/booking-attachments/lib/providerLinks.test.ts"
Task: "Link fetch service suite in packages/features/booking-attachments/services/AttachmentLinkFetchService.test.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (record the sign-off of T001)
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenarios 1–3 and the access policy suite
5. Enable the flag on a test instance. Note that without US8's retention job files are only removed by host action, so pull T129–T131 forward before any real beta use.

### Incremental Delivery

1. Setup + Foundational → PR 1, PR 2, storage half of PR 3
2. US1 → PR 3–7 → validate → MVP
3. US2 → PR 8; US3 → PR 9 → validate each
4. US4 → PR 10; US5 → PR 11; US6 → PR 12
5. US7 → PR 13; US8 → PR 14
6. Polish, then the quickstart run
7. Every PR is a draft, merges in order, and is inert while the flag is off

### Parallel Team Strategy

1. One developer owns the schema and the booking-flow touch points (`RegularBookingService.ts`, `handleSeats/**`) to avoid conflicts in those files
2. After US1: developer A takes US2 then US7, developer B takes US3 then US6, developer C takes US4 then US5, developer D takes US8

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps a task to its user story for traceability
- Decisions made while generating this list, with nobody available to ask:
  - Tests are included (see **Tests** at the top).
  - plan.md says "5 enums"; data-model.md defines six new enums. data-model.md is followed (T006).
  - plan.md assigns blob storage to PR 3 under US1; it is placed in Foundational here because resources, link fetches and reuse use it without the Attachments question. The PR sequence is unchanged.
  - Email-hold and fetch-log data access is placed in `PrismaBookingAttachmentRepository` (T100) because plan.md lists five repositories and none for those two tables.
  - Reschedule moves are placed in US4 (its acceptance scenario 2) and cancel/reject retention stamps in US8; the hourly clean-up clamp of research.md R18 covers bookings cancelled before US8 ships.
  - The GA migration that turns the flag on by default (FR-045) is not in this list; it is a release step for v6.4.
- Items still needing a maintainer: T001 (schema, dependency, multi-package), and plan.md open items 2–5, which this list implements as planned.
- Items that need verification against live systems during implementation: T076 and T113 (payment hooks), T109 (provider links), T142 (inline PDF under CSP).
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own.
