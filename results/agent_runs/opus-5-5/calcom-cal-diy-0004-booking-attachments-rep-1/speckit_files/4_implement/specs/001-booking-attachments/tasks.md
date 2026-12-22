---

description: "Task list for Booking Attachments implementation"
---

# Tasks: Booking Attachments

**Input**: Design documents from `/specs/001-booking-attachments/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not ask for TDD explicitly. Tests are generated because the project's binding rules require ≥ 80% coverage of new code (plan.md gate G11, `agents/rules/testing-coverage-requirements.md`), and research.md R18 and quickstart.md list the specific unit, integration and e2e suites. The SC-007 and SC-008 security cases are explicit test tasks. *(Decision made without a reviewer; see "Generation decisions" at the end.)*

**Organization**: Tasks are grouped by user story, so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1–US9)
- Every task names its exact file path(s)

## Path Conventions

Yarn/Turbo monorepo (plan.md "Project Structure"):

- New vertical slice: `packages/features/booking-attachments/`
- Pure helpers and DTOs: `packages/lib/bookingAttachments/`, `packages/lib/dto/`
- Schema: `packages/prisma/`
- tRPC: `packages/trpc/server/routers/viewer/`
- Web: `apps/web/app/api/` (route handlers), `apps/web/modules/` (UI and tRPC hooks)

Constraint citations use the form `data-model.md BookingAttachment.<field>`. data-model.md is the canonical source for those constraints. Tasks restate a constraint only when they narrow or add to it.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Approvals, flag and package skeleton (delivery slice 1, part)

- [X] T001 Get explicit approval for the schema changes, the multi-package scope and the new `@aws-sdk/client-s3` dependency (plan.md gate G14 and Complexity Tracking). Record the outcome at the top of specs/001-booking-attachments/plan.md under "Complexity Tracking" before any task touches packages/prisma/schema.prisma or a package.json
- [X] T002 [P] Add `"booking-attachments": boolean` to `AppFlags` (and its default) in packages/features/flags/config.ts
- [X] T003 [P] Create the feature-flag seed migration packages/prisma/migrations/<ts>_seed_booking_attachments_feature/migration.sql (`'booking-attachments'`, `enabled = false`, `OPERATIONAL`, `ON CONFLICT ("slug") DO NOTHING`) per data-model.md "Migrations" item 3
- [X] T004 [P] Create the slice skeleton: packages/features/booking-attachments/di/tokens.ts with `BOOKING_ATTACHMENTS_DI_TOKENS` (repository, storage, service and module tokens for every class listed in plan.md), and merge it into packages/features/di/tokens.ts

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, pure helpers, DTOs, storage, repositories, access service and form-field type. Every story depends on these (delivery slices 1–5).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema (slice 1)

- [X] T005 Add the enums `BookingAttachmentSource`, `BookingAttachmentStatus`, `BookingAttachmentFailureReason`, `BookingAttachmentAddedBy`, the models `BookingAttachment`, `EventTypeResource`, `BookingAttachmentBlob`, and the back-relations `Booking.attachments`, `BookingSeat.attachments`, `EventType.resources` to packages/prisma/schema.prisma, exactly as in data-model.md "Prisma schema additions" (including every index and the `fileNumber` `dbgenerated` default from data-model.md BookingAttachment.fileNumber)
- [X] T006 Create packages/prisma/migrations/<ts>_add_booking_attachments/migration.sql: `CREATE SEQUENCE "BookingAttachment_fileNumber_seq" START 1000;` before the tables, then the enums, tables and indexes generated from T005 (data-model.md "Migrations" item 1, BookingAttachment.fileNumber)
- [X] T007 Create packages/prisma/migrations/<ts>_add_booking_attachment_enum_values/migration.sql with `ALTER TYPE "WebhookTriggerEvents" ADD VALUE 'BOOKING_ATTACHMENTS_CHANGED'` and the four `BookingAuditAction` values `file_added`, `file_replaced`, `file_removed`, `file_reused`; add the matching enum members to packages/prisma/schema.prisma (data-model.md "Enum extensions"; separate migration per "Migrations" item 2)
- [X] T008 Run `yarn prisma generate` and `yarn type-check:ci --force`; fix any exhaustive-switch errors caused by the new `WebhookTriggerEvents` / `BookingAuditAction` members in their existing files (for example packages/features/webhooks/lib/constants.ts and packages/features/booking-audit/lib/service/BookingAuditActionServiceRegistry.ts) with placeholder branches that T067/T068 complete

### Pure helpers and DTOs (slice 2)

- [X] T009 [P] Implement packages/lib/bookingAttachments/fileRules.ts: `ALLOWED_EXTENSIONS` and `ACCEPT_ATTRIBUTE` (spec FR-002, contracts/booking-field.md "File picker"), the canonical MIME map, `getExtension`, `sanitizeFileName` (data-model.md BookingAttachment.fileName), `normalizeDeclaredType` (data-model.md BookingAttachment.declaredType), `validateFileMeta({ name, size, maxBytes })` returning a fixed error code `UNSUPPORTED_TYPE | EMPTY_FILE | FILE_TOO_LARGE` (data-model.md BookingAttachment.size), and `formatFileNumber` / `parseFileNumber` (data-model.md BookingAttachment.fileNumber; also accepts bare digits per contracts/http-routes.md route 2)
- [X] T010 [P] Implement packages/lib/bookingAttachments/serveDisposition.ts: `resolveServeDisposition(extension, declaredType)` (inline only for `pdf png jpg jpeg gif webp` with a matching canonical declared type; everything else `attachment` + `application/octet-stream`), `encodeContentDisposition(disposition, fileName)` (RFC 6266/5987 ASCII fallback + `filename*`), and `buildFileResponseHeaders(...)` returning the exact header set in contracts/http-routes.md route 2 (research.md R3, spec FR-013, FR-014)
- [X] T011 [P] Unit tests for T009 in packages/lib/bookingAttachments/fileRules.test.ts: every allowed extension, `.exe`/no extension rejected, case-insensitive extension, 0-byte and over-limit sizes, control characters and `/`, `\` replaced in names, 255-character cap, `F-1042` / `1042` / `F-abc` / `F-12345678901` parsing
- [X] T012 [P] Unit tests for T010 in packages/lib/bookingAttachments/serveDisposition.test.ts: SVG, HEIC, ZIP, DOCX always `attachment`; `png` declared `text/html` → `attachment` + octet-stream; `pdf` declared `application/pdf` → inline; missing declared type → attachment; every response has `nosniff`, sandbox CSP, `private, no-store`, `no-referrer`; non-ASCII and quote-containing file names encode safely (SC-008 "0 uploaded files run script")
- [X] T013 [P] Create packages/lib/dto/BookingAttachmentDto.ts with `BookingAttachmentDto`, `BookingAttachmentAdminItemDto`, `EventTypeResourceDto`, the string-literal `BookingAttachmentStatusDto` / `BookingAttachmentSourceDto` unions, and their Zod schemas, as in data-model.md "Read models". The DTOs must not contain data-model.md BookingAttachment.storageKey, BookingAttachment.stagedTokenHash or BookingAttachment.pendingImportUrl
- [X] T014 [P] Add `CalendarEventAttachment` (`{ number, name, size, contentType, status, seatReferenceUid?, isResource }`) and `attachments?: CalendarEventAttachment[]` on `CalendarEvent` in packages/types/Calendar.d.ts (research.md R10)

### Configuration and storage (slice 3)

- [X] T015 [P] Implement packages/features/booking-attachments/lib/config.ts: a Zod-validated, lazily parsed `getBookingAttachmentsConfig()` for every variable in contracts/configuration.md (`maxFileBytes` derived from `BOOKING_ATTACHMENTS_MAX_FILE_MB` 1–200, storage `database|s3`, S3 settings, `linkAllowlist` as lower-cased exact hostnames). Throw a descriptive `ErrorWithCode` on invalid values; never log secret values
- [X] T016 [P] Unit tests for T015 in packages/features/booking-attachments/lib/config.test.ts (defaults, MB→bytes, out-of-range MB, `s3` without bucket, allow-list parsing and trimming)
- [X] T017 [P] Define the storage port in packages/features/booking-attachments/lib/storage/AttachmentStorage.ts: `put(stream, { maxBytes }) → { storageKey, size }` (counting bytes and aborting with `FILE_TOO_LARGE` past the limit), `get(storageKey) → ReadableStream`, `copy(storageKey) → newStorageKey`, `delete(storageKey)`; keys follow data-model.md BookingAttachment.storageKey; storage failures map to `ErrorWithCode` code `STORAGE_UNAVAILABLE`
- [X] T018 Implement packages/features/booking-attachments/lib/storage/PrismaAttachmentBlobStorage.ts (keys `db:<uuid>`, bytes in `BookingAttachmentBlob.data` unaltered per data-model.md BookingAttachmentBlob.data and spec FR-003; `copy` via `INSERT … SELECT`; accepts an optional transaction client so copies can run in the booking transaction)
- [X] T019 Implement packages/features/booking-attachments/lib/storage/AttachmentStorageFactory.ts: picks the adapter for writes from config, and resolves the adapter for reads/deletes from the `db:` / `s3:` prefix of data-model.md BookingAttachment.storageKey (S3 adapter is plugged in by T121; until then `s3:` keys throw `STORAGE_UNAVAILABLE`)
- [X] T020 Create packages/features/booking-attachments/di/AttachmentStorage.module.ts and packages/features/booking-attachments/di/AttachmentStorage.container.ts using `bindModuleToClassOnToken` / moduleLoader (agents/rules/patterns-dependency-injection.md)
- [X] T021 Integration test packages/features/booking-attachments/lib/storage/PrismaAttachmentBlobStorage.integration-test.ts: round-trip of a binary fixture is byte-identical (SC-005), streaming abort at limit leaves no blob row, `copy` produces an independent key, `delete` removes the row

### Repositories (slice 4)

- [X] T022 [P] Implement packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts (instance methods, `select` only, never returning `stagedTokenHash`/`pendingImportUrl` except to the methods that need them): `createStaged`, `claimStagedByTokenHashes(tx, …)` (conditional update with `fileNumber = nextval(...)` through raw SQL per the note under data-model.md "Migrations" and data-model.md BookingAttachment.fileNumber), `createMany(tx, …)`, `findByNumberAndBookingIds`, `findManyByBookingIds`, `countByBookingIdsGroupedByBookingId`, `countAttendeeFilesByBookingId`, `countAttendeeFilesBySeatId`, `updateById`, `deleteById`, `moveToBooking(tx, fromBookingId, toBookingId)`, `moveSeatToBooking(tx, seatId, toBookingId)`, `setRetainUntilByBookingId`, `setRetainUntilBySeatId`, `findExpiredStaged`, `findRetentionDue`, `sumSizeByOrganizerUserId`, `findManyByOrganizerUserIdOrderBySizeDesc`, `findImportingByBookingId` (naming per agents/rules/data-repository-methods.md)
- [X] T023 [P] Implement packages/features/booking-attachments/repositories/PrismaEventTypeResourceRepository.ts: `findManyByEventTypeId`, `findByIdAndEventTypeId`, `countByEventTypeId(tx)`, `create(tx)`, `update`, `deleteById`, `updatePositions`, and a `withEventTypeLock(eventTypeId, fn)` transaction helper using `pg_advisory_xact_lock` (data-model.md "EventTypeResource" limit enforcement)
- [X] T024 Create DI modules and containers for both repositories in packages/features/booking-attachments/di/BookingAttachmentRepository.module.ts and packages/features/booking-attachments/di/EventTypeResourceRepository.module.ts (prisma dependency via the existing prisma module loader)

### Access control (slice 4)

- [X] T025 Extract the existing private `isUserAHost` rule from packages/features/bookings/services/BookingAccessService.ts into a pure exported helper packages/features/bookings/lib/isUserHostParticipant.ts (organizer, or event-type host/user whose email is among the booking's attendees) and make `BookingAccessService` call it with no behaviour change (research.md R6)
- [X] T026 Implement packages/features/booking-attachments/lib/editWindow.ts: `getEditDeadline(booking, seriesFirstStartTime?)` and `canAttendeeMutate(booking, now)` (status ∈ ACCEPTED, PENDING, AWAITING_HOST and `now < deadline`; recurring uses the earliest occurrence) per research.md R7
- [X] T027 Implement packages/features/booking-attachments/services/BookingAttachmentAccessService.ts: `resolveViewer({ booking, sessionUserId?, bookingUidCredential?, seatRefCredential? })` returning `HostViewer | AttendeeViewer | SeatViewer | ResourceOnlyViewer | null` exactly as research.md R6 (team/org/instance-admin roles grant nothing; bare booking uid on a seated booking → `ResourceOnlyViewer`); `canSee(viewer, row)` and `canMutate(viewer, row)` using data-model.md BookingAttachment.seatId, BookingAttachment.source and BookingAttachment.addedBy (invariants 3 and 4); `loadBookingForCredential` via repositories only. Not-found and not-authorised both throw `ErrorWithCode` NotFound
- [X] T028 Create packages/features/booking-attachments/di/BookingAttachmentAccessService.module.ts and packages/features/booking-attachments/di/BookingAttachmentAccessService.container.ts
- [X] T029 [P] Unit tests in packages/features/booking-attachments/lib/editWindow.test.ts (before/after start, cancelled, rejected, pending, recurring first occurrence)
- [X] T030 [P] Unit tests in packages/features/booking-attachments/services/BookingAttachmentAccessService.test.ts covering every SC-007 case: organizer, collective co-host, un-assigned round-robin pool member (denied), team admin and instance admin without participation (denied), booking uid on non-seated, booking uid on seated (resources only), own seat ref, other seat's ref against a file (denied), credential for a different booking (denied)

### Booking-form field type (slice 5)

- [X] T031 Add `"attachments"` to `fieldTypeEnum` and the optional `maxFiles` / `allowLinks` properties to `baseFieldSchema` in packages/prisma/zod-utils.ts (data-model.md "Booking-form field" table: `maxFiles`, `allowLinks`)
- [X] T032 [P] Register the `attachments` type in packages/features/form-builder/fieldTypes.ts, packages/features/form-builder/propsTypes.ts (new `propsType: "attachments"`) and packages/features/form-builder/schema.ts (`isTextType: false`, no length check; excluded from Routing Forms per spec A19)
- [X] T033 Add attachments response validation in packages/features/bookings/lib/getBookingResponsesSchema.ts: the `AttachmentsResponseInput` union and every rule listed under data-model.md "Response shape" (required → ≥ 1, ≤ data-model.md `maxFiles`, links only when data-model.md `allowLinks` is not false, URL rules, unique tokens); also accept the stored `string[]` of file numbers so existing stored responses re-validate
- [X] T034 [P] Unit tests in packages/features/bookings/lib/getBookingResponsesSchema.attachments.test.ts for every rule in T033, including a link rejected when `allowLinks: false` and URLs with credentials or `ftp:`
- [X] T035 Add the `maxFiles` number input (1–5) and `allowLinks` toggle when `type === "attachments"`, and hide the type from "Add question" when the flag is off, in apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx (contracts/booking-field.md "Field definition")
- [X] T036 [P] Add every i18n key listed in contracts/booking-field.md "i18n keys" to packages/i18n/locales/en/common.json (spec FR-029)

**Checkpoint**: Foundation ready. User story work can now begin.

---

## Phase 3: User Story 1 - Attendee attaches files while booking (Priority: P1) 🎯 MVP

**Goal**: An attendee uploads files on the booking form as soon as they are selected, and they are attached to the booking atomically with file numbers (slices 6–7).

**Independent Test**: Configure an Attachments question, book anonymously with two uploads, then confirm as the host (via the DB, or the host list once US2 lands) that both rows are READY with `F-<n>` numbers and byte-identical content (quickstart V1–V4).

### Tests for User Story 1

- [X] T037 [P] [US1] Unit tests in packages/features/booking-attachments/services/BookingAttachmentStagingService.test.ts: flag off, event type without the field or with the field hidden, unsupported extension, empty file, oversize stream, token returned once and only its SHA-256 hash persisted
- [X] T038 [P] [US1] Integration test packages/features/booking-attachments/services/BookingAttachmentClaimService.integration-test.ts: successful claim assigns sequential numbers ≥ 1000; replayed token → `attachment_reference_invalid` and booking rolled back; token from another event type, expired token and unknown token each roll back; partial claim (one good, one bad token) leaves no booking and no claimed row (spec FR-006, FR-007, quickstart V4)
- [X] T039 [P] [US1] Integration test packages/features/bookings/lib/handleNewBooking/attachments.integration-test.ts: booking through the regular path, the seated path (`createNewSeat`), a requires-confirmation event, a paid event (before payment) and a recurring series (attached to the first occurrence) all claim files (US1 scenario 6); a reschedule keeps the same numbers on the new booking (spec edge case "Rescheduling")

### Implementation for User Story 1

- [X] T040 [US1] Implement packages/features/booking-attachments/services/BookingAttachmentStagingService.ts: `stage({ eventTypeId, fieldName, fileName, declaredType, body })` checking flag, event-type field presence, extension and size (T009), streaming to storage (T017), and creating the STAGED row with data-model.md BookingAttachment.stagedTokenHash, BookingAttachment.stagedEventTypeId, BookingAttachment.stagedFieldName and `stagedExpiresAt = now + 24h`; returns `{ token, name, size, expiresAt }` (research.md R4)
- [X] T041 [US1] Create packages/features/booking-attachments/di/BookingAttachmentStagingService.module.ts and packages/features/booking-attachments/di/BookingAttachmentStagingService.container.ts
- [X] T042 [US1] Implement the route handler apps/web/app/api/booking-attachments/stage/route.ts (`runtime = "nodejs"`): checks in the order of contracts/http-routes.md route 1, rate limit `bookingAttachmentStage:<ipHash>` (research.md R16), early 413 on `Content-Length`, percent-decoded `X-File-Name`, streams `request.body` to the service, maps `ErrorWithCode` to the contract's error table
- [X] T043 [US1] Implement packages/features/booking-attachments/services/BookingAttachmentClaimService.ts: `claimForBooking(tx, { bookingId, eventTypeId, seatId?, fieldName, entries, uploader })` hashing tokens and calling `claimStagedByTokenHashes`, throwing `ErrorWithCode` BadRequest `attachment_reference_invalid` on count mismatch; setting uploader fields per data-model.md BookingAttachment.uploaderName / BookingAttachment.uploaderEmail and data-model.md BookingAttachment.seatId (invariant 4); returning the assigned `F-<n>` list for the response rewrite. Link entries and resource copies are added by T091 and T101; `moveForReschedule(tx, fromBookingId, toBookingId)` per research.md R15
- [X] T044 [US1] Create packages/features/booking-attachments/di/BookingAttachmentClaimService.module.ts and packages/features/booking-attachments/di/BookingAttachmentClaimService.container.ts
- [X] T045 [US1] Call `claimForBooking` inside the existing `saveBooking` `prisma.$transaction` in packages/features/bookings/lib/handleNewBooking/createBooking.ts, rewrite `responses[fieldName]` to the assigned numbers in the same transaction, and call `moveForReschedule` when `originalRescheduledBooking` is set; refuse the attachments answer when the flag is off (research.md R4, R14, R15)
- [X] T046 [US1] Call `claimForBooking` with the new `seatId` inside the seat transaction in packages/features/bookings/lib/handleSeats/create/createNewSeat.ts, and move the seat's rows to the target booking in packages/features/bookings/lib/handleSeats/reschedule/rescheduleSeatedBooking.ts (research.md R15)
- [X] T047 [US1] Ensure recurring bookings (packages/features/bookings/lib/service/RegularBookingService.ts recurring path) pass the attachments entries only to the first occurrence's `saveBooking` call (research.md R15)
- [X] T048 [US1] Implement the Booker input apps/web/modules/form-builder/components/AttachmentsInput.tsx: `accept` attribute from `ACCEPT_ATTRIBUTE`, client-side `validateFileMeta`, upload on select via `fetch` + `AbortController` with per-file progress and cancel, Retry/Remove on failure, "Add from a link" only when `allowLinks`, Add disabled at `maxFiles` with `attachments_limit_reached`; exposes an "uploads pending or failed" state (contracts/booking-field.md "Booker behaviour")
- [X] T049 [US1] Render `AttachmentsInput` for `type === "attachments"` in apps/web/modules/form-builder/components/FormBuilderField.tsx, disable the Booker submit button while any upload is in flight or failed, and filter `attachments` fields out of the Booker's fields when the flag is off (contracts/booking-field.md "Submit gating"; research.md R14)

**Checkpoint**: Attendees can book with files; files are claimed atomically for every booking kind.

---

## Phase 4: User Story 2 - Host reviews and manages a booking's files (Priority: P1)

**Goal**: Hosts see a paperclip count in the bookings list, and list, open, download and remove files in the details sheet (slices 8–9, completes the MVP).

**Independent Test**: With a booking that has files, sign in as the organizer, check the count, open the PDF, download the PNG, remove one file, and confirm the count drops and "File removed" appears in history; as an unrelated user every content request returns 404 (quickstart V3, V5, V6, V7).

### Tests for User Story 2

- [X] T050 [P] [US2] Integration test apps/web/app/api/booking-attachments/[number]/route.integration-test.ts: host session → 200 with exact bytes and headers from contracts/http-routes.md route 2; no credential, guessed number, another booking's uid, instance-admin session, un-assigned pool member → 404; `evil.svg` and a PNG declared `text/html` → `attachment` + octet-stream; IMPORTING/FAILED → 409 (SC-007, SC-008)
- [X] T051 [P] [US2] Unit tests packages/features/booking-attachments/services/BookingAttachmentService.test.ts for `listForViewer` (host grouping on seated bookings, cancelled-seat rows hidden) and `remove` by host (any file including resource copies, any time; audit + webhook emitted)
- [X] T052 [P] [US2] Extend packages/trpc/server/routers/viewer/bookings/get.handler.integration-test.ts: `attachmentCount` correct per booking, computed with one grouped query, and 0 for bookings the viewer sees only through a team/org role

### Implementation for User Story 2

- [X] T053 [US2] Implement packages/features/booking-attachments/services/BookingAttachmentService.ts (core): `listForViewer(viewer, booking)` mapping rows to `BookingAttachmentDto` through its Zod schema (computing `canReplace`, `canRemove`, `inline`), `getContent(viewer, number)` returning `{ stream, headers }` via T010 and the storage factory, and `remove({ viewer | adminActor, number })` deleting the blob before the row (research.md R11 ordering). Audit and webhook emission are injected collaborators wired in T076–T078
- [X] T054 [US2] Create packages/features/booking-attachments/di/BookingAttachmentService.module.ts and packages/features/booking-attachments/di/BookingAttachmentService.container.ts
- [X] T055 [US2] Implement apps/web/app/api/booking-attachments/[number]/route.ts with `GET` and `HEAD`: parse the number, resolve the viewer from the session and `booking`/`seat` query, honour `download=1`, stream with the headers from T010, 404 for not-found and not-authorised, 409 for non-READY; flag not checked (contracts/http-routes.md route 2; research.md R14)
- [X] T056 [P] [US2] Create packages/trpc/server/routers/viewer/bookings/attachments/list.schema.ts and packages/trpc/server/routers/viewer/bookings/attachments/remove.schema.ts (Zod inputs from contracts/trpc.md `viewer.bookings.attachments`)
- [X] T057 [US2] Implement packages/trpc/server/routers/viewer/bookings/attachments/list.handler.ts and packages/trpc/server/routers/viewer/bookings/attachments/remove.handler.ts delegating to `BookingAttachmentService` (no Prisma), and packages/trpc/server/routers/viewer/bookings/attachments/_router.ts; mount it as `attachments` in packages/trpc/server/routers/viewer/bookings/_router.tsx
- [X] T058 [US2] Add `attachmentCount` to each booking in packages/trpc/server/routers/viewer/bookings/get.handler.ts using one `countByBookingIdsGroupedByBookingId` call over the page's ids, only for bookings where the viewer is a host participant (contracts/trpc.md "Paperclip counts")
- [X] T059 [P] [US2] Create tRPC hooks apps/web/modules/booking-attachments/hooks/useHostBookingAttachments.ts (list + remove mutation with list invalidation)
- [X] T060 [P] [US2] Create apps/web/modules/booking-attachments/components/AttachmentRow.tsx: number, name, human-readable size, uploader name and email, status (ready / importing / couldn't fetch with status and reason key), Open (new tab, only when `inline`), Download (`?download=1`), optional Replace/Remove slots
- [X] T061 [US2] Create apps/web/modules/booking-attachments/components/HostFilesSection.tsx (list via T059, grouped by uploader on seated bookings, Remove with confirmation dialog) and render it in apps/web/modules/bookings/components/BookingDetailsSheet.tsx
- [X] T062 [US2] Show a paperclip icon with `attachmentCount` when > 0 in apps/web/components/booking/BookingListItem.tsx

**Checkpoint**: MVP complete (US1 + US2). Hosts can find, open, download and remove files.

---

## Phase 5: User Story 8 - Files appear in emails, calendar events and webhooks (Priority: P2)

**Goal**: Activity history, the new webhook trigger and payload field, and the "Files" block in emails and calendar descriptions (slices 9 and 13). Placed first among P2 stories because US3–US7 emit audit entries and webhooks through it.

**Independent Test**: Book with an uploaded file; the confirmation emails list it with a working Open link, the calendar description lists `F-<n> name` with no URL, BOOKING_CREATED contains `attachments`, and a later host removal fires BOOKING_ATTACHMENTS_CHANGED (quickstart V17, V20). The link-import timing part (scenario 2) is completed in US4 (T090).

### Tests for User Story 8

- [X] T063 [P] [US8] Unit tests packages/lib/CalEventParser.attachments.test.ts: "Files:" section lists numbers and names only, no URLs or sizes; seated bookings list resources only
- [X] T064 [P] [US8] Unit tests packages/emails/src/components/AttachmentsInfo.test.tsx: per-recipient filtering (organizer all; attendee all attendee files + resources; seat attendee own seat + resources), `?booking=` vs `?seat=` Open links, IMPORTING shows "still importing" with no link, FAILED shows "Couldn't fetch"
- [X] T065 [P] [US8] Unit tests packages/features/webhooks/lib/bookingAttachmentsPayload.test.ts: `attachments` array shape from contracts/webhooks.md, `url` null unless ready, empty array when no files, never contains a storage key

### Implementation for User Story 8

- [X] T066 [P] [US8] Create packages/features/booking-audit/lib/actions/FileAddedAuditActionService.ts, FileReplacedAuditActionService.ts, FileRemovedAuditActionService.ts and FileReusedAuditActionService.ts with versioned Zod data schemas `{ fileNumber, fileName, source }` (+ `fromFileNumber`, `fromBookingUid` for reuse), following the existing `*AuditActionService` pattern in the same folder (research.md R13)
- [X] T067 [US8] Register the four actions in packages/features/booking-audit/lib/service/BookingAuditActionServiceRegistry.ts (replacing T008 placeholders) and add display strings `audit_file_added`, `audit_file_replaced`, `audit_file_removed`, `audit_file_reused` usage in the history viewer
- [X] T068 [US8] Add `BOOKING_ATTACHMENTS_CHANGED` with label `booking_attachments_changed` to the trigger lists in packages/features/webhooks/lib/constants.ts (replacing T008 placeholders)
- [X] T069 [US8] Implement packages/features/webhooks/lib/bookingAttachmentsPayload.ts building `BookingWebhookAttachment[]` and the BOOKING_ATTACHMENTS_CHANGED payload (`bookingUid`, `bookingId`, `eventTypeId`, `change`, `attachments`) exactly as contracts/webhooks.md
- [X] T070 [US8] Add the optional, additive `attachments` field to the BOOKING_CREATED / BOOKING_REQUESTED / BOOKING_RESCHEDULED payload builder under packages/features/webhooks/lib/factory/versioned/ (no existing key changed; agents/rules/api-no-breaking-changes.md)
- [X] T071 [US8] Implement `BookingAttachmentService.listForCalendarEvent(bookingId)` (series files for recurring, resources flagged `isResource`, cancelled-seat rows excluded) in packages/features/booking-attachments/services/BookingAttachmentService.ts
- [X] T072 [US8] Populate `evt.attachments` where the calendar event is built in packages/features/bookings/lib/service/RegularBookingService.ts and packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts, and pass `attachments` to the webhook payload in the same places
- [X] T073 [US8] Append the "Files:" section (numbers and names only, resources only for seated bookings) to `getRichDescription` / `getRichDescriptionHTML` in packages/lib/CalEventParser.ts (spec FR-021, A14)
- [X] T074 [US8] Create packages/emails/src/components/AttachmentsInfo.tsx (recipient-filtered list, Open link built from `bookerUrl`/`WEBAPP_URL` + `/api/booking-attachments/F-<n>?booking=<uid>` or `?seat=<ref>`, all strings via `t()`) and export it from the components module used by the templates
- [X] T075 [US8] Render `AttachmentsInfo` in packages/emails/src/templates/BaseScheduledEmail.tsx (covers AttendeeScheduledEmail and OrganizerScheduledEmail), and verify or add it in AttendeeRequestEmail.tsx, OrganizerRequestEmail.tsx, OrganizerRequestEmailV2.tsx, AttendeeRescheduledEmail.tsx and OrganizerRescheduledEmail.tsx in packages/emails/src/templates/
- [X] T076 [US8] Implement packages/features/booking-attachments/services/BookingAttachmentEventsService.ts: `recordChange({ booking, change, actor })` that produces the audit entry through `BookingAuditProducerService` (actor mapping from research.md R13) and emits BOOKING_ATTACHMENTS_CHANGED with the booking's full current list through `WebhookTaskerProducerService`
- [X] T077 [US8] Create packages/features/booking-attachments/di/BookingAttachmentEventsService.module.ts and wire it as a dependency of `BookingAttachmentService` in packages/features/booking-attachments/di/BookingAttachmentService.module.ts
- [X] T078 [US8] Call `recordChange` from `BookingAttachmentService.remove` (host and admin actors) in packages/features/booking-attachments/services/BookingAttachmentService.ts, and record `FILE_ADDED` entries for files claimed at booking creation after the booking transaction commits in packages/features/bookings/lib/service/RegularBookingService.ts

**Checkpoint**: Uploaded files appear in emails, calendar descriptions, webhooks and history.

---

## Phase 6: User Story 3 - Attendee reviews and changes files after booking (Priority: P2)

**Goal**: The booking page Files card with Add, Replace and Remove until the start time (slice 10).

**Independent Test**: From the confirmation link, add a file, replace it (number unchanged), remove another; the host view reflects each change and history shows the entries; after moving `startTime` into the past the controls disappear and the API returns 403 (quickstart V8).

### Tests for User Story 3

- [X] T079 [P] [US3] Integration test apps/web/app/api/booking-attachments/manage/route.integration-test.ts: add/replace/remove happy path (replace keeps the number per data-model.md BookingAttachment.fileNumber), limit reached → `LIMIT_REACHED`, past start / cancelled / rejected → 403, replacing a resource or another attendee's file → 403, flag off → 404 for add/replace but remove still allowed, event type without attachments field → no add

### Implementation for User Story 3

- [X] T080 [US3] Add `add`, `replace` and `remove` for attendee viewers to packages/features/booking-attachments/services/BookingAttachmentService.ts: edit window via T026, ownership via `canMutate`, per-booking count ≤ field `maxFiles` (data-model.md invariant 5), replace swaps the blob and updates data-model.md BookingAttachment.fileName / BookingAttachment.declaredType / BookingAttachment.size in place, then deletes the old blob; each mutation calls `recordChange`
- [X] T081 [US3] Implement `getAttendeeView(viewer, booking)` returning `{ attachments, canAdd, remainingSlots, editDeadline, allowLinks, maxFiles }` (contracts/http-routes.md route 3; recurring series included) in packages/features/booking-attachments/services/BookingAttachmentService.ts
- [X] T082 [US3] Implement apps/web/app/api/booking-attachments/route.ts (`GET` list for `booking=`/`seat=` credentials, contracts/http-routes.md route 3)
- [X] T083 [US3] Implement apps/web/app/api/booking-attachments/manage/route.ts for `action=add|replace|remove` (raw body uploads as in route 1, rate limit `bookingAttachmentManage:<ipHash>`, flag check except `remove`, error mapping from the contract); returns the updated list. `retryLink` and `reuse` are added by T096 and T108
- [X] T084 [P] [US3] Create apps/web/modules/booking-attachments/hooks/useAttendeeBookingAttachments.ts (fetch list, upload/replace with progress, remove; plain `fetch`, since the routes are not tRPC)
- [X] T085 [US3] Create apps/web/modules/booking-attachments/components/FilesCard.tsx (title `attachments_files_card_title`, rows via `AttachmentRow`, Add/Replace/Remove only when the API's flags allow, resources read-only, no Add when the event type has no attachments field) and render it in apps/web/modules/bookings/views/bookings-single-view.tsx when there is any visible file or an attachments field

**Checkpoint**: Attendees can fix their files without contacting the host.

---

## Phase 7: User Story 4 - Attendee attaches a file from a share link (Priority: P2)

**Goal**: Link entries are imported in the background through an SSRF-safe fetcher; emails wait for imports or 90 s (slices 11–12).

**Independent Test**: Book with a public Dropbox `?dl=0` link and a Google Drive `/file/d/<id>/view` link → both READY with correct names; a 403 link → booking confirmed, entry shows "Couldn't fetch · 403 · not shared publicly"; private/metadata/redirect-to-localhost links → "address not allowed" (quickstart V10–V13).

### Tests for User Story 4

- [X] T086 [P] [US4] Unit tests packages/features/booking-attachments/lib/shareLinks.test.ts for every rewrite in research.md R8 step 2 and the `wasKnownProvider` flag
- [X] T087 [P] [US4] Test suite with a local HTTP server in packages/features/booking-attachments/lib/SafeLinkFetcher.test.ts: loopback, `10.0.0.5` via a stubbed resolver, `169.254.169.254` (blocked even when allow-listed), allow-listed `localhost` succeeds, 302 to `http://localhost` blocked, 6 redirects refused, DNS failure → unreachable, oversize `Content-Length` and oversize stream → too large, short configurable timeout → timed out, HTML on a known-provider link → not shared publicly, 403/404/410/413/500 mapping, remote body never surfaced, log lines contain no query string or fragment (SC-008, FR-028)
- [X] T088 [P] [US4] Integration test packages/features/booking-attachments/services/LinkImportService.integration-test.ts: link entries create IMPORTING rows with numbers inside the booking transaction; import success → READY with blob and cleared data-model.md BookingAttachment.pendingImportUrl; failure → FAILED with reason and status; notify claim on the Task row is exactly-once between the `waitUntil` path and the 90 s task

### Implementation for User Story 4

- [X] T089 [P] [US4] Implement packages/features/booking-attachments/lib/shareLinks.ts: `rewriteShareLink(url) → { url, wasKnownProvider }` and `toDisplayUrl(url)` producing data-model.md BookingAttachment.originalUrlDisplay
- [X] T090 [US4] Implement packages/features/booking-attachments/lib/SafeLinkFetcher.ts exactly as research.md R8 steps 1–9 (resolve with `dns.lookup({ all: true })`, `isPrivateIP` from packages/lib/ssrfProtection.ts, exact allow-list from config, metadata always blocked, pinned `node:http`/`node:https` request with custom `lookup` and preserved `servername`, ≤ 5 manually followed redirects, 60 s overall `AbortSignal`, streamed size cap, fixed reason mapping to data-model.md BookingAttachment.failureReason values, file name from `Content-Disposition` then path, `{ host, finalStatus, durationMs, reasonCode }` logging only)
- [X] T091 [US4] Extend `claimForBooking` in packages/features/booking-attachments/services/BookingAttachmentClaimService.ts to create IMPORTING rows for link entries (source LINK, data-model.md BookingAttachment.pendingImportUrl and BookingAttachment.originalUrlDisplay set, number from the column default) only when the flag is on and the field allows links
- [X] T092 [US4] Implement packages/features/booking-attachments/services/LinkImportService.ts: `runForBooking(bookingId)` (parallel imports, each via `SafeLinkFetcher` → storage → READY, or FAILED with data-model.md BookingAttachment.failureReason / BookingAttachment.failureHttpStatus; clears `pendingImportUrl`; increments `importAttempts`; `recordChange` with `import_succeeded` / `import_failed`), `runOne(attachmentId)`, and `claimNotification(bookingUid)` using the conditional `UPDATE "Task" … WHERE "succeededAt" IS NULL` from research.md R10 (via a repository method)
- [X] T093 [US4] Create packages/features/booking-attachments/di/LinkImportService.module.ts and packages/features/booking-attachments/di/LinkImportService.container.ts
- [X] T094 [US4] Implement the tasker handlers packages/features/booking-attachments/lib/tasker/bookingAttachmentsNotify.ts (claim, then call `BookingEmailAndSmsTaskService` confirm/request/reschedule by booking id) and packages/features/booking-attachments/lib/tasker/bookingAttachmentLinkImport.ts (durable retry of `runOne`), and register both task types in packages/features/tasker/tasks/index.ts
- [X] T095 [US4] In packages/features/bookings/lib/service/RegularBookingService.ts, when the new booking has IMPORTING rows: skip the inline confirmed/requested/rescheduled email send, call `waitUntil(linkImportService.runForBooking(id).then(() => notify))`, and create the `bookingAttachmentsNotify` task with `referenceUid = booking.uid` and `scheduledAt = createdAt + 90 s` (research.md R10; completes US8 scenario 2)
- [X] T096 [US4] Add `action=retryLink` (FAILED own entry, new URL, edit window, flag on, links allowed) to apps/web/app/api/booking-attachments/manage/route.ts and `retryLink` to packages/features/booking-attachments/services/BookingAttachmentService.ts; show "Try another link" on FAILED rows in apps/web/modules/booking-attachments/components/FilesCard.tsx
- [X] T097 [US4] Allow `X-Attachment-Kind: link` JSON bodies for `action=add` in apps/web/app/api/booking-attachments/manage/route.ts (contracts/http-routes.md route 4) and an "Add from a link" input in apps/web/modules/booking-attachments/components/FilesCard.tsx when `allowLinks`

**Checkpoint**: Links become stored files; failures never affect the booking.

---

## Phase 8: User Story 5 - Host attaches pre-read resources to an event type (Priority: P2)

**Goal**: A Resources tab with up to 5 files, copied onto every new booking in the booking transaction (slice 14).

**Independent Test**: Upload 2 resources, try a 6th (refused), book, confirm both appear on the booking and in the email but not on the public page; remove one resource and confirm the old booking keeps its copy (quickstart V14).

### Tests for User Story 5

- [X] T098 [P] [US5] Integration test packages/features/booking-attachments/services/EventTypeResourceService.integration-test.ts: 6th resource refused including two concurrent uploads at 4 (advisory lock), non-owner host can list but not change, team ADMIN/OWNER can change, removal leaves booking copies intact, copy-on-booking creates RESOURCE rows with their own storage keys for regular, paid-before-payment and pending bookings

### Implementation for User Story 5

- [X] T099 [US5] Implement packages/features/booking-attachments/services/EventTypeResourceService.ts: `add`/`replace` (same file rules as data-model.md BookingAttachment.fileName / BookingAttachment.size; limit per data-model.md "EventTypeResource" inside `withEventTypeLock`), `list` (returns `canEdit`), `remove`, `reorder`, and the ownership rule from research.md R9; flag required for writes
- [X] T100 [US5] Create packages/features/booking-attachments/di/EventTypeResourceService.module.ts and packages/features/booking-attachments/di/EventTypeResourceService.container.ts
- [X] T101 [US5] Extend `claimForBooking` in packages/features/booking-attachments/services/BookingAttachmentClaimService.ts to copy the event type's current resources in the booking transaction: blob `copy` per resource and a RESOURCE row per data-model.md BookingAttachment.source / BookingAttachment.addedBy (invariant 3) with uploader from data-model.md BookingAttachment.uploaderName / BookingAttachment.uploaderEmail; recurring series get them on the first occurrence only; resources are copied even when the event type has no attachments field
- [X] T102 [US5] Implement apps/web/app/api/event-type-resources/route.ts (`POST`, session required, `replaceId` optional; contracts/http-routes.md route 5)
- [X] T103 [P] [US5] Create packages/trpc/server/routers/viewer/eventTypes/resources/list.schema.ts, remove.schema.ts, reorder.schema.ts and the handlers list.handler.ts, remove.handler.ts, reorder.handler.ts plus _router.ts in packages/trpc/server/routers/viewer/eventTypes/resources/ (contracts/trpc.md `viewer.eventTypes.resources`); mount as `resources` in packages/trpc/server/routers/viewer/eventTypes/_router.ts
- [X] T104 [P] [US5] Create apps/web/modules/booking-attachments/hooks/useEventTypeResources.ts (tRPC list/remove/reorder + upload via `fetch` to the route)
- [X] T105 [US5] Create apps/web/modules/event-types/components/tabs/resources/EventResourcesTab.tsx (list, upload up to 5 with `event_type_resources_limit`, Replace/Remove for owners, read-only for other hosts) and add the `resources` tab to the whitelists in apps/web/modules/event-types/components/EventTypeWebWrapper.tsx and apps/web/modules/event-types/components/EventType.tsx (shown when the flag is on or resources exist)

**Checkpoint**: Pre-read resources reach every new booking and never the public page.

---

## Phase 9: User Story 6 - Attendee reuses a file sent on an earlier booking (Priority: P3)

**Goal**: Copy an earlier own file onto the current booking using proof of access to the earlier booking (slice 15).

**Independent Test**: Paste the earlier email's Open link into "Reuse" → a copy with a new number and "File reused" history; bare number, another attendee's file or a resource → refused (quickstart V15).

### Tests for User Story 6

- [X] T106 [P] [US6] Integration test packages/features/booking-attachments/services/BookingAttachmentReuse.integration-test.ts: valid Open link → new number and independent blob; bare number with matching typed email → 404; another attendee's file, a resource, a different seat's file → 404; deleted source with a valid credential → 410 `NO_LONGER_AVAILABLE`; target past its deadline → 403; per-booking limit respected (SC-007 "reuse with a spoofed email")

### Implementation for User Story 6

- [X] T107 [US6] Implement `reuse(viewer, { sourceNumber, sourceCredential })` in packages/features/booking-attachments/services/BookingAttachmentService.ts per research.md R17 (resolve the source viewer with `BookingAttachmentAccessService`, require data-model.md BookingAttachment.source ∈ UPLOAD/LINK/REUSE and BookingAttachment.addedBy = ATTENDEE and READY, blob `copy`, new row with source REUSE and data-model.md BookingAttachment.reusedFromNumber, `recordChange` with FILE_REUSED), plus an Open-link parser in packages/lib/bookingAttachments/fileRules.ts
- [X] T108 [US6] Add `action=reuse` (both body forms from contracts/http-routes.md route 4) to apps/web/app/api/booking-attachments/manage/route.ts, and the "Reuse a file from an earlier booking" input (`attachments_reuse_from_earlier`, `attachments_no_longer_available`) to apps/web/modules/booking-attachments/components/FilesCard.tsx

**Checkpoint**: Returning attendees reuse files safely.

---

## Phase 10: User Story 7 - Seat attendees attach files on a seated event (Priority: P3)

**Goal**: Per-seat limits, per-seat visibility and seat-cancel cleanup (slices 7, 10 and 16 for seats).

**Independent Test**: Book two seats with a resume each; each seat link shows only its own resume plus resources; the host sees both grouped; cancelling seat A hides A's file and sets `retainUntil` (quickstart V16).

### Tests for User Story 7

- [X] T109 [P] [US7] Integration test packages/features/booking-attachments/services/SeatAttachments.integration-test.ts: per-seat limit (2 seats × `maxFiles` each), seat A's link cannot list, open, replace or remove seat B's files, booking uid on the seated booking sees resources only, host list grouped by seat, seat cancel hides rows and sets data-model.md BookingAttachment.retainUntil / BookingAttachment.seatCancelledAt, seat reschedule moves rows

### Implementation for User Story 7

- [X] T110 [US7] Enforce the per-seat count (data-model.md invariant 5, counted by data-model.md BookingAttachment.seatId) for seat viewers in `add`/`reuse` in packages/features/booking-attachments/services/BookingAttachmentService.ts and in `claimForBooking` for `createNewSeat` in packages/features/booking-attachments/services/BookingAttachmentClaimService.ts
- [X] T111 [US7] Implement `markForCancellationRetention({ bookingId } | { seatId })` in packages/features/booking-attachments/services/BookingAttachmentService.ts (sets data-model.md BookingAttachment.retainUntil = now + 30 d and, for seats, BookingAttachment.seatCancelledAt) and call it for seats in packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts; emit `recordChange` so hosts' webhooks see the seat's files leave
- [X] T112 [US7] Use the seat reference for seat attendees' Open links and filtering in apps/web/modules/booking-attachments/components/FilesCard.tsx and packages/emails/src/components/AttachmentsInfo.tsx (verify the per-seat email filter from T074 with seated fixtures)

**Checkpoint**: Seated sessions keep candidates' files private from each other.

---

## Phase 11: User Story 9 - Instance administrator monitors and reclaims storage (Priority: P3)

**Goal**: Metadata-only Storage section with Delete in the admin user editor, plus retention (slices 16–17).

**Independent Test**: As admin, the total equals the sum of listed sizes (largest first), deleting a file lowers the total and logs "File removed" with the admin actor, and no control or endpoint returns content to the admin (quickstart V9, V18).

### Tests for User Story 9

- [X] T113 [P] [US9] Integration test packages/features/booking-attachments/services/BookingAttachmentAdminService.integration-test.ts: total = SUM of item sizes, ordering by size desc, cursor pagination, DTO has no storage key or URL, delete records a USER actor and removes blob then row
- [X] T114 [P] [US9] Integration test packages/features/booking-attachments/services/BookingAttachmentRetentionService.integration-test.ts: expired STAGED rows, booking ended > 90 d, cancelled/rejected with `retainUntil` passed, cancelled seats; blob deleted before row; batches of 500 with `hasMore`; audit actor "retention"; idempotent re-run

### Implementation for User Story 9

- [X] T115 [US9] Implement packages/features/booking-attachments/services/BookingAttachmentAdminService.ts (`storageForUser`, `deleteForAdmin` via `BookingAttachmentService.remove` with an admin actor; research.md R12) and its DI module/container in packages/features/booking-attachments/di/BookingAttachmentAdminService.module.ts
- [X] T116 [P] [US9] Create packages/trpc/server/routers/viewer/admin/bookingAttachments/storageForUser.schema.ts, storageForUser.handler.ts, deleteForAdmin.schema.ts, deleteForAdmin.handler.ts and _router.ts (`authedAdminProcedure`, contracts/trpc.md `viewer.admin.bookingAttachments`); mount in packages/trpc/server/routers/viewer/admin/_router.ts
- [X] T117 [US9] Add the Storage section (total, file count, table of number/name/size/booking date, Delete with confirmation, no Open/Download) to apps/web/modules/users/views/users-edit-view.tsx, with its tRPC hook in apps/web/modules/booking-attachments/hooks/useAdminUserStorage.ts
- [X] T118 [US9] Implement packages/features/booking-attachments/services/BookingAttachmentRetentionService.ts (`runBatch()` for the four categories in research.md R11, blob then row, `recordChange` with SYSTEM "retention") and its DI module/container in packages/features/booking-attachments/di/BookingAttachmentRetentionService.module.ts
- [X] T119 [US9] Implement apps/web/app/api/cron/booking-attachments-retention/route.ts (`GET`/`POST`, `CRON_API_KEY` header or `apiKey` query as in apps/web/app/api/cron/webhookTriggers/route.ts; response per contracts/http-routes.md route 6) and add the `0 2 * * *` schedule to apps/web/vercel.json
- [X] T120 [US9] Call `markForCancellationRetention({ bookingId })` on booking cancellation in packages/features/bookings/lib/handleCancelBooking.ts and on rejection in packages/features/bookings/lib/handleConfirmation.ts (or the reject path it delegates to) (spec FR-024, A17)

**Checkpoint**: Storage is visible and reclaimable without content access; retention runs daily.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Optional S3 backend, docs, e2e and final validation (slices 18–19)

- [X] T121 Add `@aws-sdk/client-s3` to packages/features/package.json **only if T001 approved it**, and implement packages/features/booking-attachments/lib/storage/S3AttachmentStorage.ts (dynamic `import()`, `forcePathStyle` when an endpoint is set, `CopyObject` for `copy`, `s3:<uuid>` keys, credentials never logged); plug it into packages/features/booking-attachments/lib/storage/AttachmentStorageFactory.ts
- [X] T122 [P] Document every `BOOKING_ATTACHMENTS_*` variable from contracts/configuration.md, the reverse-proxy body-size note and the self-hosted retention cron in .env.example
- [X] T123 [P] Playwright e2e apps/web/playwright/booking-attachments.e2e.ts: US1 booking with two uploads, required/limit/type errors; US2 host open/download/remove and paperclip; seat isolation (US7). Ask before running the full E2E suite (CLAUDE.md "Ask first")
- [X] T124 [P] Security review pass over the SC-007/SC-008 test cases (T030, T050, T087, T106, T109): confirm each case in quickstart V6, V7, V11, V15 is covered by an automated test and add any missing case to the relevant test file
- [ ] T125 Verify PDF "Open" renders inline under the sandbox CSP in current Chrome, Firefox and Safari (quickstart V7). If any browser fails, apply the research.md R3 fallback in packages/lib/bookingAttachments/serveDisposition.ts **only after** recording a spec amendment in specs/001-booking-attachments/spec.md
  - Implementation note (2026-12-12): not verified. No Chrome, Firefox or Safari is available in the implementation environment, and headless Chromium has no built-in PDF viewer. The sandbox CSP stays as specified; the R3 fallback was not applied and no spec amendment was made. Run quickstart V7 manually before release.
- [X] T126 Run `yarn type-check:ci --force`, `yarn biome check --write .`, `TZ=UTC yarn vitest run packages/features/booking-attachments packages/lib/bookingAttachments` and `VITEST_MODE=integration TZ=UTC yarn vitest run packages/features/booking-attachments`; fix failures
  - Implementation note (2026-12-12): apps/web type check has 2 errors, both already at HEAD (BookingAuditTaskerProducerService passes an object where the tasker types `bookingAudit` as a string). Feature unit tests 221/221 and integration tests 92/92 pass. Existing suites built on the prismock booking scenario fail to load here (`Cannot find module '.prisma/client/default'`, the default Prisma client isn't generated in this environment); this includes unchanged suites, and must be re-run in CI. Biome: no errors in new code; two pre-existing formatting issues remain in untouched regions of handleCancelBooking.ts and confirm.handler.ts.
- [ ] T127 Run the manual scenarios V1–V20 in specs/001-booking-attachments/quickstart.md and tick its "Done when" list
  - Implementation note (2026-12-12): not run. The manual scenarios V1–V20 need a running app, real browsers, mail delivery and external share links, none of which are available here. Automated coverage of the V6, V7 (headers), V11 and V15 security gates is listed under T124.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 (approval) blocks T005–T007 and T121. T002–T004 can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story.
- **US1 (Phase 3)** and **US2 (Phase 4)**: Both P1. US2's tests need files, which US1 produces (or seed rows directly). Together they are the MVP.
- **US8 (Phase 5)**: After Foundational. Ordered before the other P2 stories because `BookingAttachmentEventsService` (T076) is the audit/webhook channel used by US3–US7 and US9. Its scenario 2 (90 s email timing) is finished by US4's T095.
- **US3 (Phase 6)**: After US2 (reuses `BookingAttachmentService`, `AttachmentRow`) and US8 (`recordChange`).
- **US4 (Phase 7)**: After US1 (claim service) and US3 (manage route and Files card for retry). T095 also needs US8's `evt.attachments`.
- **US5 (Phase 8)**: After US1 (claim service). The UI is independent of US3; resources appear on the Files card once US3 is done.
- **US6 (Phase 9)**: After US3 (manage route, Files card).
- **US7 (Phase 10)**: After US1 (seat claim) and US3 (attendee mutations).
- **US9 (Phase 11)**: After US2 (`remove`) and US8 (`recordChange`). Retention (T118–T120) also serves FR-024 for every story.
- **Polish (Phase 12)**: After the desired stories.

### User Story Dependency Graph

```text
Setup → Foundational ─┬─▶ US1 ─┬─▶ US2 ─┬─▶ US3 ─┬─▶ US4
                      │        │        │        ├─▶ US6
                      │        │        │        └─▶ US7
                      │        └────────┼──────────▶ US5
                      └─▶ US8 ──────────┴──────────▶ US9
```

### Within Each User Story

- Tests are written first and fail before implementation
- Services before route handlers and tRPC handlers
- Route/tRPC before hooks and UI
- Same-file tasks run in order (for example T053 → T071 → T080 → T081 in `BookingAttachmentService.ts`)

### Parallel Opportunities

- Phase 1: T002, T003, T004
- Phase 2: T009–T014 together; T015–T017 together; T022 with T023; T029 with T030; T032, T034, T036 alongside T031/T033
- US1: T037, T038, T039 together
- US2: T050, T051, T052 together; T056, T059, T060 together
- US8: T063, T064, T065, T066 together
- US4: T086, T087, T088, T089 together
- US5: T098, T103, T104 together after T099
- US9: T113, T114, T116 together
- After US3, US4, US5, US6 and US7 can be staffed in parallel

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "Unit tests in packages/features/booking-attachments/services/BookingAttachmentStagingService.test.ts"
Task: "Integration test packages/features/booking-attachments/services/BookingAttachmentClaimService.integration-test.ts"
Task: "Integration test packages/features/bookings/lib/handleNewBooking/attachments.integration-test.ts"
```

## Parallel Example: User Story 2

```bash
Task: "tRPC schemas in packages/trpc/server/routers/viewer/bookings/attachments/{list,remove}.schema.ts"
Task: "Hook apps/web/modules/booking-attachments/hooks/useHostBookingAttachments.ts"
Task: "Component apps/web/modules/booking-attachments/components/AttachmentRow.tsx"
```

## Parallel Example: User Story 4

```bash
Task: "Share-link rewrite in packages/features/booking-attachments/lib/shareLinks.ts"
Task: "SafeLinkFetcher local-server tests in packages/features/booking-attachments/lib/SafeLinkFetcher.test.ts"
Task: "LinkImportService integration test in packages/features/booking-attachments/services/LinkImportService.integration-test.ts"
```

---

## Implementation Strategy

### MVP First (User Stories 1 + 2)

1. Phase 1: Setup (get T001 approval first)
2. Phase 2: Foundational
3. Phase 3: US1 → validate quickstart V1–V4
4. Phase 4: US2 → validate quickstart V3, V5–V7
5. **STOP and VALIDATE**: the MVP is "attendees upload, hosts find and manage". Keep the flag off in production until ready.

### Incremental Delivery (matches plan.md "Delivery slices", each PR < 500 LOC / < 10 code files)

| PR slice | Tasks |
|----------|-------|
| 1 Schema | T001–T008 |
| 2 Helpers + DTOs | T009–T014 |
| 3 Storage | T015–T021 |
| 4 Repos + access | T022–T030 |
| 5 Form field | T031–T036 |
| 6 Stage + Booker | T037, T040–T042, T048–T049 |
| 7 Claim in tx | T038–T039, T043–T047 |
| 8 Host surfaces | T050–T062 |
| 9 Audit + webhooks | T063–T070, T076–T078 |
| 13 Emails + calendar | T071–T075 |
| 10 Files card | T079–T085 |
| 11–12 Links | T086–T097 |
| 14 Resources | T098–T105 |
| 15 Reuse | T106–T108 |
| 10/16 Seats | T109–T112 |
| 16–17 Retention + admin | T113–T120 |
| 18 S3 + docs | T121–T122 |
| 19 E2E + validation | T123–T127 |

Slices that exceed the PR limit while implementing (for example slice 8 or 11–12) should be cut further along the task boundaries above.

### Parallel Team Strategy

1. Everyone: Setup + Foundational
2. Then Developer A: US1 → US2; Developer B: US8 (audit, webhooks, emails)
3. After MVP: A: US3 → US6; B: US4; C: US5 → US7; D: US9

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- Every flagged write path checks `booking-attachments`; read paths, host remove and retention do not (research.md R14)
- Never put `storageKey`, `stagedTokenHash`, `pendingImportUrl` or S3 credentials in DTOs, logs, webhooks or admin views
- No API v1/v2 or Platform atoms changes (spec A19)
- Commit after each task or logical group with conventional commits; open PRs as drafts

## Generation decisions (no reviewer available)

- **Tests included**: required by project rules (80% coverage) and listed in research.md R18; spec.md did not request TDD explicitly.
- **US8 moved ahead of US3–US5**: spec priority is P2 for all four; US8 provides the audit/webhook service that the others call, so placing it first avoids cross-story stubs. Its 90 s email-timing scenario completes in US4 (T095).
- **Retention lives in US9's phase**: it supports FR-024 for all stories but shares the admin delete path and cron infrastructure; it is independently testable there.
- **Rejection hook location**: T120 targets `handleConfirmation.ts`; if the reject path lives elsewhere (for example a tRPC confirm handler), the implementer should add the call there instead.
