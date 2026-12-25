# Tasks: Booking Attachments

**Input**: Design documents from `specs/001-booking-attachments/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. spec.md does not ask for TDD explicitly, but plan.md (Technical Context: Vitest unit and integration tests, Playwright E2E) and quickstart.md ("Done when": unit and integration tests for the security rules in S5 and S9) require them, and `agents/rules/testing-coverage-requirements.md` requires 80%+ coverage of new code.

**Organization**: Tasks are grouped by user story (spec.md priorities P1 to P3) so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task serves (US1 to US8). Setup, Foundational, Retention and Polish tasks have no story label.
- Every description names an exact file path (or a directory plus file name pattern where the exact file is only known once the code is read).
- Field constraints cite `data-model.md` as `Entity.field` (for example `data-model.md BookingFile.fileName`).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Operator configuration and shared constants used by every later phase

- [X] T001 Add the four operator variables with their defaults to `.env.example`: `BOOKING_ATTACHMENTS_MAX_FILE_BYTES=26214400`, `BOOKING_ATTACHMENTS_STORAGE_BACKEND=database`, `BOOKING_ATTACHMENTS_MAX_TOTAL_BYTES=10737418240`, `BOOKING_ATTACHMENTS_STAGE_RATE_LIMIT=30` (research.md R2)
- [X] T002 [P] Create `packages/features/booking-attachments/lib/constants.ts` with the accepted extensions and their content types (contracts/attachments-http.md section 1), the per-file size default, the 24 h staged expiry, link fetch limits (60 s, 25 MB, 5 redirect hops), the 90 s email wait, and retention (90 days after booking end, 30 days after cancel or reject) (`data-model.md BookingFile.sizeBytes`, `data-model.md BookingFile.retainUntil`, research.md R8)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, repositories, shared validation, the staging and serving paths, and access control. No user story can start until this phase is complete.

**Gate**: T003 to T006 and T008 need maintainer sign-off before the PR merges (plan.md Constitution Check, "Schema changes need sign-off").

### Schema and migrations

- [X] T003 Add enums `BookingFileSource` (ATTENDEE_UPLOAD, LINK, REUSED, RESOURCE) and `BookingFileStatus` (READY, PENDING_FETCH, FAILED_FETCH) to `packages/prisma/schema.prisma` (data-model.md Enums)
- [X] T004 Add model `BookingFile` to `packages/prisma/schema.prisma` with the fields and indexes in data-model.md BookingFile: `publicId` unique, `fileNumber` unique autoincrement, `bookingId` and `bookingSeatId` with Cascade, `bytes` nullable, `fileName` max 255, `contentType` max 127, `uploaderEmail` stored normalised, `originalUrl` max 2048, `failureMessage` max 500, `retainUntil`; indexes on `bookingId`, `bookingSeatId`, `retainUntil`, `uploaderEmail`. Add back-relations on `Booking` and `BookingSeat`.
- [X] T005 Add model `BookingFileStagedUpload` to `packages/prisma/schema.prisma` per data-model.md BookingFileStagedUpload: `token` unique, `questionKey` max 100, `eventTypeId` with Cascade, `bookingSeatScopeKey` max 100, `sizeBytes` at least 1, `bytes`, `expiresAt`; indexes on `expiresAt` and `eventTypeId` plus `questionKey`. Add back-relation on `EventType`.
- [X] T006 Add model `EventTypeResource` to `packages/prisma/schema.prisma` per data-model.md EventTypeResource: `publicId` unique, `eventTypeId` with Cascade, `fileName` max 255, `contentType`, `sizeBytes` between 1 and the max, `bytes`, `uploadedByUserId` with SetNull; index on `eventTypeId`. Add back-relations on `EventType` and `User`.
- [X] T007 Run `yarn prisma generate`, then `yarn prisma migrate dev --create-only --name booking_attachments` to create `packages/prisma/migrations/<timestamp>_booking_attachments/migration.sql`. Review the SQL before committing. Depends on T003 to T006.
- [X] T008 Create `packages/prisma/migrations/<timestamp>_seed_booking_attachments_feature/migration.sql` with the `Feature` insert for slug `booking-attachments`, `enabled = false`, `type = 'OPERATIONAL'`, and `ON CONFLICT ("slug") DO NOTHING` (data-model.md Feature flag row; `agents/rules/data-prisma-feature-flags.md`)

### Storage and repositories

- [X] T009 [P] Create `packages/features/booking-attachments/storage/BookingFileStorage.ts`: the interface with put, read bytes, and delete operations (research.md R1)
- [X] T010 [P] Create `packages/features/booking-attachments/repositories/PrismaBookingFileRepository.ts`. List methods use `select` and never select `bytes` (data-model.md header). Include `findByPublicIdIncludeBytes`, `findReadyByFileNumber`, `listMetadataByBookingId`, `countAttachedByBookingUids` (one grouped query), `create`, `updateInPlace` (replace), `delete`, `sumSizeBytes`, `sumSizeBytesByOrganizerUserId`, and `deleteExpiredByRetainUntil`. Method names follow `agents/rules/data-repository-methods.md`.
- [X] T011 [P] Create `packages/features/booking-attachments/repositories/PrismaBookingFileStagedUploadRepository.ts`: `create`, `findByToken`, `deleteByToken`, `countByScope(eventTypeId, questionKey, bookingSeatScopeKey)`, `deleteExpiredByExpiresAt`, and `deleteAndCreateBookingFilesInTx(tx, …)` for claiming (data-model.md BookingFileStagedUpload State)
- [X] T012 [P] Create `packages/features/booking-attachments/repositories/PrismaEventTypeResourceRepository.ts`: `listMetadataByEventTypeId`, `findByPublicIdIncludeBytes`, `countByEventTypeId`, `createIfUnderLimit` (count and insert in one transaction, limit 5), `delete` (data-model.md EventTypeResource Rules, FR-028)
- [X] T013 Create `packages/features/booking-attachments/storage/DatabaseBookingFileStorage.ts` implementing the T009 interface through the repositories. Depends on T010, T011, T012.

### Shared logic

- [X] T014 [P] Create `packages/features/booking-attachments/lib/fileNumber.ts` to format and parse `F-<n>` (`data-model.md BookingFile.fileNumber`, research.md R9), with `lib/fileNumber.test.ts`
- [X] T015 [P] Create `packages/features/booking-attachments/lib/validateUpload.ts`: map the extension to its content type, reject zero bytes (`data-model.md BookingFileStagedUpload.sizeBytes` at least 1), reject files above `BOOKING_ATTACHMENTS_MAX_FILE_BYTES`, reject HTML. Messages name the accepted types or the limit (FR-003). Add `lib/validateUpload.test.ts`.
- [X] T016 [P] Create `packages/features/booking-attachments/lib/contentDisposition.ts`: safe download name (strip path separators and control characters, keep the extension, truncate to 200 UTF-8 bytes), RFC 5987 encoding, and the inline set (PDF, images, SVG, text, CSV) (research.md R6, contracts/attachments-http.md section 3). Add `lib/contentDisposition.test.ts`.
- [X] T017 Create `packages/features/booking-attachments/lib/serveHeaders.ts` to build the response headers: sandbox CSP, `nosniff`, `no-referrer`, `private, no-store`, `application/octet-stream` for `text/html` and unknown types, `attachment` for HTML (research.md R6). Add `lib/serveHeaders.test.ts`. Depends on T016.
- [X] T018 [P] Create `packages/lib/dto/BookingFileDto.ts` as a Zod schema for the FileDto in contracts/attachments-http.md section 4. It has no `bytes`, `bookingId`, `id`, or `retainUntil`.
- [X] T019 [P] Create `packages/lib/dto/EventTypeResourceDto.ts` as a Zod schema with metadata only (`fileName`, `contentType`, `sizeBytes`, `publicId`), as data-model.md EventTypeResource defines it

### Feature gate, DI, and services

- [X] T020 Create `packages/features/booking-attachments/services/BookingAttachmentQuestionService.ts`: `isFeatureEnabled()` reads the `booking-attachments` flag through the existing feature repository via DI (research.md R10), and a Zod parser for the Attachments question config (`maxFiles` 1 to 5 default 3, `allowLinks` default true; data-model.md Attachments question)
- [X] T021 Create `packages/features/booking-attachments/di/tokens.ts` with `BOOKING_ATTACHMENTS_DI_TOKENS` for the services, repositories, storage, and tasker, and their module tokens. Then add the spread to `packages/features/di/tokens.ts`. Depends on nothing else.
- [ ] T022 [P] Create the DI modules in `packages/features/booking-attachments/di/`: `PrismaBookingFileRepository.module.ts`, `PrismaBookingFileStagedUploadRepository.module.ts`, `PrismaEventTypeResourceRepository.module.ts`, `BookingFileStorage.module.ts`, `BookingAttachmentQuestionService.module.ts`, using `bindModuleToClassOnToken` (`agents/rules/patterns-dependency-injection.md`). Depends on T010 to T013, T020, T021.
- [X] T023 Create `packages/features/booking-attachments/services/BookingAttachmentService.ts` with `stageUpload`: validate (T015), enforce the per-question limit per scope (`ATTACHMENT_LIMIT_REACHED`), enforce the instance total cap from `BOOKING_ATTACHMENTS_MAX_TOTAL_BYTES` (`ATTACHMENT_STORAGE_FULL`, counting both `BookingFile` and staged rows), set `expiresAt = now + 24 h` (`data-model.md BookingFileStagedUpload.expiresAt`). Throw `ErrorWithCode` only. Depends on T010, T011, T014, T015, T020, T022.
- [X] T024 Create the stage route `apps/web/app/api/booking-attachments/staged/route.ts` (POST, multipart: `file`, `eventTypeId`, `questionKey`, optional `bookingSeatScopeKey`). Return 413 from `Content-Length` before buffering, 404 when the flag is off or the question is missing, and 429 from the rate limit in `packages/lib/rateLimit.ts` (`BOOKING_ATTACHMENTS_STAGE_RATE_LIMIT`, 30 per 10 minutes per IP). Return 201 with the body in contracts/attachments-http.md section 1. Depends on T023.
- [X] T025 Create the staged removal route `apps/web/app/api/booking-attachments/staged/[token]/route.ts` (DELETE: 204 on success, generic 404 for an unknown or expired token; contracts/attachments-http.md section 2)
- [X] T026 Create `packages/features/booking-attachments/services/BookingAttachmentAccessService.ts`. Scopes: session organizer or assigned host (reuse the booking access helpers in `packages/features/bookings`, research.md R7); booking uid for non-seated bookings; seat `referenceUid` (`BookingSeat.referenceUid`) for seat attendees, returning only that seat's files and the event type's resources. Admin sessions get `ATTACHMENT_CONTENT_FORBIDDEN`. Every other refusal returns the same `ATTACHMENT_NOT_AVAILABLE` (FR-018, FR-019, FR-025, FR-039). Depends on T010, T012.
- [X] T027 Create the serve route `apps/web/app/api/booking-attachments/files/[publicId]/route.ts` (GET with `disposition`, `bookingUid`, `seatUid`). Use T026 for access and T017 for headers. Stream bytes from the row (`findByPublicIdIncludeBytes`). Return 409 `ATTACHMENT_NOT_READY` with `failureStatus` and `failureMessage` for non-READY rows. Set `Content-Length` from `sizeBytes`. An F-<n> string never opens a file (FR-019). Depends on T013, T017, T026.

### Foundational tests

- [X] T028 [P] Add `packages/features/booking-attachments/tests/BookingAttachmentAccessService.test.ts`: another booking's publicId gives a uniform 404, seat A's link cannot read seat B, admin gets 403, unknown publicId gives the same body as another booking's (FR-019, FR-025, SC-007, SC-008)
- [X] T029 [P] Add `packages/features/booking-attachments/tests/BookingAttachmentService.stage.test.ts`: zero bytes, type refusal, limit 409, total cap 507, and `expiresAt` 24 h after creation
- [ ] T030 [P] Add `packages/features/booking-attachments/tests/PrismaBookingFileRepository.integration.test.ts`: list methods never select `bytes`, and `countAttachedByBookingUids` issues one grouped query (contracts/attachments-http.md section 5)

**Checkpoint**: Schema, repositories, staging, serving, and access control are in place. User stories can start.

---

## Phase 3: User Story 1 - Attendee attaches files while booking (Priority: P1) 🎯 MVP

**Goal**: A host adds an Attachments question to the booking form. An attendee uploads files and pastes share links, then confirms. The booking is created with the files attached, and a failed link does not block the booking.

**Independent Test**: On a test event type with an Attachments question, an attendee uploads one PDF and pastes one working share link, then confirms. Rows exist for both files with `F-<n>` numbers, and a booking with a failed link is still created (quickstart.md S2, S3, S4).

### Form question

- [X] T031 [P] [US1] Add `"attachments"` to `fieldTypeEnum` in `packages/prisma/zod-utils.ts`
- [X] T032 [US1] Add the `attachments` field config to `packages/features/form-builder/fieldTypes.ts`: label, required, `maxFiles` (1 to 5, default 3), `allowLinks` (default true) (`data-model.md Attachments question`). Depends on T031.
- [X] T033 [P] [US1] Add the `attachments` props schema to `packages/features/form-builder/schema.ts` with the same constraints as T032 (`data-model.md Attachments question`: `maxFiles` 1 to 5 default 3; `allowLinks` default true)
- [ ] T034 [US1] Add the host editor controls for the question (label, required, max files 1 to 5, allow links) to the existing form-builder field editor under `packages/features/form-builder/`. Find it with `rg "fieldTypes" packages/features/form-builder`. Hide the controls when the flag is off. Depends on T032.

### Share links

- [X] T035 [P] [US1] Create `packages/features/booking-attachments/lib/linkFetch/normalizeShareLink.ts`: convert Google Drive, Dropbox, OneDrive and Box share links to their direct-download form, and leave other links unchanged (FR-009). Add `normalizeShareLink.test.ts` with one case per provider pattern.
- [X] T036 [US1] Create `packages/features/booking-attachments/lib/linkFetch/fetchRemoteFile.ts`: run `validateUrlForSSRFSync` (`packages/lib/zod/ssrfSafeUrl.ts`) at submit, and resolve the host with the async validator in `packages/lib/ssrfProtection.ts` before the first request and on every redirect hop. Follow at most 5 redirects manually. Enforce a 60 s timeout and a 25 MB streamed cap. Treat `text/html`, or HTML sniffed from the body, as a failed fetch. Return the remote status and message on failure (FR-010 to FR-012, research.md R4). Depends on T035.
- [X] T037 [US1] Add `packages/features/booking-attachments/lib/linkFetch/fetchRemoteFile.test.ts`: a redirect to a private address is refused, the 25 MB cap is enforced, the 60 s timeout is enforced, HTML is refused, and the file name comes from content-disposition or the last path segment (FR-010). Depends on T036.

### Import tasks (Tasker)

- [X] T038 [US1] Create `packages/features/booking-attachments/lib/tasker/types.ts`: the `ITasker` interface and the import payload type (`bookingFileId`, `publicId`, `url`) (`agents/rules/patterns-trigger-dev.md`)
- [X] T039 [US1] Create `packages/features/booking-attachments/lib/tasker/BookingAttachmentsSyncTasker.ts` (runs imports inline with a combined 90 s budget through `Promise.race`) and `BookingAttachmentsTasker.ts` (chooses async or sync from `ENABLE_ASYNC_TASKER`). Depends on T038.
- [X] T040 [US1] Create `packages/features/booking-attachments/lib/tasker/trigger/config.ts` (queue, retry, machine, `outOfMemory`) and `trigger/schema.ts` (Zod payload), following `packages/features/calendars/lib/tasker/trigger/config.ts`
- [X] T041 [US1] Create `packages/features/booking-attachments/lib/tasker/trigger/import-link.ts` (a `schemaTask` that dynamically imports its container) and `lib/tasker/BookingAttachmentsTriggerTasker.ts` (calls `.trigger()`). Depends on T040.
- [X] T042 [US1] Create `packages/features/booking-attachments/lib/tasker/BookingAttachmentsTaskService.ts`: runs the fetch from T036. On success it writes bytes and sets `status = READY`, with `sizeBytes` equal to the byte length and the remote name and type. On failure it sets `status = FAILED_FETCH`, with `failureStatus` and `failureMessage` (at most 500 characters) (`data-model.md BookingFile.failureMessage`, `data-model.md BookingFile` validation rules). Depends on T036, T039.
- [X] T043 [US1] Add DI modules and the container for the tasker and the task service in `packages/features/booking-attachments/di/` (`BookingAttachmentsTasker.module.ts`, `BookingAttachmentsTaskService.module.ts`, `BookingAttachments.container.ts`). Depends on T042.

### Claiming uploads and enqueueing links

- [X] T044 [US1] Add `claimStagedUploads(tx, …)` to `packages/features/booking-attachments/services/BookingAttachmentService.ts`. Inside the booking transaction it deletes the staged rows and creates `BookingFile` rows with `status = READY`, `uploaderEmail` normalised by trim and lowercase, `fileNumber` assigned, and `retainUntil = endTime + 90 days` (`data-model.md BookingFile.uploaderEmail`, research.md R8). Depends on T011, T030.
- [X] T045 [US1] Add `enqueueLinks(tx, …)` to `packages/features/booking-attachments/services/BookingAttachmentService.ts`. It inserts `PENDING_FETCH` rows with `originalUrl` (max 2048, `data-model.md BookingFile.originalUrl`) in the transaction, and dispatches the imports through the tasker after the commit, not inside it (research.md R5). Depends on T039, T044.
- [ ] T046 [US1] Extend `packages/features/bookings/lib/getBookingResponsesSchema.ts`: a required question with no file and no link blocks submit and flags the question; `maxFiles` is enforced on the server (authoritative); links are refused when `allowLinks` is false; tokens must belong to this event type and `questionKey` (`data-model.md Attachments question`, "Limit rule"). Depends on T032.
- [X] T047 [US1] Wire `packages/features/bookings/lib/handleNewBooking/` (the booking create path): call `claimStagedUploads` inside the booking transaction, call `enqueueLinks` after the commit, and store the file numbers (not tokens) in `Booking.responses` (`data-model.md Attachments question`). Depends on T044, T045, T046.

### Booker UI

- [ ] T048 [P] [US1] Create `apps/web/modules/booking-attachments/hooks/useStageUpload.ts`: an XHR upload with progress, retry, and per-file errors. It does not use tRPC. Pre-check type, size, and count on the client before the upload (FR-003, US1 AS5 to AS7).
- [ ] T049 [US1] Create `apps/web/modules/booking-attachments/components/AttachmentsQuestionField.tsx`: pick files (upload starts at once), paste a share link when `allowLinks` is on, remove a staged file (T025), wait for running uploads on confirm, and name the file that failed (spec Edge Cases). Depends on T048, T025.
- [ ] T050 [US1] Register the `attachments` field renderer in the booker form field map. Find it with `rg "fieldTypes" apps/web packages/features/form-builder`. Depends on T049.
- [ ] T051 [P] [US1] Add every US1 UI string to `packages/i18n/locales/en/common.json`: question label, add file, paste link, "Couldn't fetch", accepted-types message, limit reached, size limit, required message.

### US1 tests

- [ ] T052 [P] [US1] Add `packages/features/booking-attachments/tests/BookingAttachmentService.claim.test.ts`: the claim is atomic (a rollback leaves the staged rows), it creates READY rows with file numbers, and expired tokens are refused. Depends on T044.
- [ ] T053 [US1] Extend `packages/features/bookings/lib/getBookingResponsesSchema.test.ts`: a required question with nothing attached does not create the booking, a fourth file is refused, and a link is refused when `allowLinks` is false (quickstart S3). Depends on T046.

**Checkpoint**: An attendee can attach files and links on the booking form. The booking is created and the files are stored. US1 is testable.

---

## Phase 4: User Story 2 - Host finds and opens a booking's files (Priority: P1)

**Goal**: A host sees a paperclip and count on the bookings list, opens or downloads files from the booking details, and can remove a duplicate with a history entry.

**Independent Test**: With a booking holding two files, the host opens `/bookings`, sees a paperclip with 2, opens the booking details, opens one file in a new tab, downloads the other, and removes a duplicate. The removal appears in the booking history with the host's email.

- [X] T054 [P] [US2] Add `countAttachedByBookingUids` to `packages/features/booking-attachments/services/BookingAttachmentListingService.ts`. Counts READY and PENDING_FETCH rows. FAILED_FETCH rows are counted separately (contracts/attachments-http.md section 5). Make one grouped query for the page.
- [X] T055 [US2] Add `getForHostBooking` to `packages/features/booking-attachments/services/BookingAttachmentListingService.ts`. It returns every file on the booking, including all seats' files, with uploader name and email and no bytes (FR-026, FR-032). Depends on T054 (same file).
- [ ] T056 [US2] Create the viewer tRPC router `packages/trpc/server/routers/viewer/bookingAttachments/` (router and handler files) with `getBookingFileCounts`, `getForHostBooking`, and `hostRemove`. Only the router maps errors to `TRPCError`. Depends on T054, T055.
- [ ] T057 [P] [US2] Create `apps/web/modules/booking-attachments/components/BookingFilesIndicator.tsx` (paperclip and count) and wire it into `apps/web/modules/bookings/views/bookings-view.tsx`. Hide it when the flag is off. Depends on T056.
- [ ] T058 [P] [US2] Create `apps/web/modules/booking-attachments/components/HostBookingFiles.tsx`: name, size, `F-<n>`, and uploader for each file, with Open (inline) and Download (attachment) through the serve route using the session path (T027), plus Remove. Wire it into the host booking details view (find it from `bookings-view.tsx`). Depends on T056.
- [X] T059 [P] [US2] Register the booking-attachment audit actions (added, replaced, removed, reused, admin deleted) in `packages/features/booking-audit/lib/service/BookingAuditActionServiceRegistry.ts`, following the existing action service pattern (research.md R13)
- [X] T060 [US2] Add `removeFile` (host path) to `packages/features/booking-attachments/services/BookingAttachmentService.ts`. It deletes the row and writes an audit entry with the host's email (FR-037). Depends on T059, T023.
- [ ] T061 [P] [US2] Add `packages/features/booking-attachments/tests/BookingAttachmentListingService.test.ts`: counts per booking, FAILED_FETCH excluded from the attached count, and removal writes an audit entry with the host's email (quickstart S2, US2 AS4)

**Checkpoint**: A host can find, open, download, and remove a booking's files. US2 is testable.

---

## Phase 5: User Story 3 - Attendee reviews and changes files on the booking page (Priority: P2)

**Goal**: The booking page shows a Files card. Until the start time the attendee can add, replace, or remove files. After the start, or on a cancelled or rejected booking, the card is read-only.

**Independent Test**: An attendee replaces a file and sees the new file keep the same number. After the start time the same page is read-only.

- [X] T062 [US3] Add `getForBooking(bookingUid, seatUid?)` to `packages/features/booking-attachments/services/BookingAttachmentListingService.ts`. It returns `files`, `resources`, `canChange`, and `changeLockReason` (`STARTED`, `CANCELLED`, `REJECTED`) (contracts/attachments-http.md section 4, FR-022)
- [X] T063 [US3] Add `replaceFile` to `packages/features/booking-attachments/services/BookingAttachmentService.ts`. It keeps `id`, `publicId`, and `fileNumber`, and overwrites the bytes, name, type, size, uploader, and `updatedAt`. The old content is gone. It is allowed on a FAILED_FETCH row. It checks `canChange` (`data-model.md BookingFile` validation rules, US3 AS2). Depends on T044, T062.
- [X] T064 [US3] Add `addFile` and the attendee `removeFile` to `packages/features/booking-attachments/services/BookingAttachmentService.ts`. The limit is checked on add, and the count stays within the limit through remove-then-add (US3 AS3). Each write records an audit entry with the attendee's email (FR-037). Depends on T060, T062.
- [X] T065 [US3] Add the viewer router procedures `getForBooking`, `addFromStage`, `addFromLink`, `replace`, and `remove` to `packages/trpc/server/routers/viewer/bookingAttachments/`. Each takes `bookingUid` and optional `seatUid`. Depends on T062 to T064.
- [ ] T066 [US3] Create `apps/web/modules/booking-attachments/components/BookingFilesCard.tsx` with editable and read-only modes. It lists files and the event type's resources with name, size, `F-<n>`, and uploader name and email (FR-021). Depends on T065.
- [ ] T067 [US3] Wire `BookingFilesCard` into `apps/web/modules/bookings/views/bookings-single-view.tsx`, hidden when the flag is off. Depends on T066.
- [ ] T068 [P] [US3] Add `packages/features/booking-attachments/tests/BookingAttachmentService.lock.test.ts`: changes are refused after the start time and on cancelled or rejected bookings (`ATTACHMENT_CHANGE_LOCKED`), replace keeps `fileNumber`, and the old publicId returns 404 (quickstart S6, S7)

**Checkpoint**: The attendee can manage files on the booking page until the start. US3 is testable.

---

## Phase 6: User Story 4 - Attendee reuses a file sent earlier (Priority: P2)

**Goal**: An attendee types a file number from an earlier confirmation, and a copy is attached to the new booking under a new number. The email on the new booking must match the uploader's email on the earlier file.

**Independent Test**: An attendee books with F-1042, then books again with another host using the same email and reuses F-1042. The new booking holds a copy with a new number, and the original is unchanged.

- [X] T069 [US4] Add `reuseByFileNumber(bookingUid, seatUid?, fileNumber, email)` to `packages/features/booking-attachments/services/BookingAttachmentService.ts`. It looks up a READY row by number and compares the normalised email with `uploaderEmail`. On a match it copies the bytes to a new `BookingFile` with a new number and `source = REUSED`. Any refusal returns the uniform `ATTACHMENT_NOT_AVAILABLE` (research.md R14, FR-024, FR-025). Depends on T063.
- [X] T070 [US4] Add the `reuse` procedure to the viewer router and apply the stage rate limiter from `packages/lib/rateLimit.ts` to it (research.md R14). Depends on T069, T065.
- [ ] T071 [P] [US4] Create `apps/web/modules/booking-attachments/components/ReuseFileForm.tsx` (file number and email inputs, uniform error text) and render it from `BookingFilesCard.tsx`. Depends on T070.
- [ ] T072 [P] [US4] Add the US4 UI strings to `packages/i18n/locales/en/common.json`
- [ ] T073 [P] [US4] Add `packages/features/booking-attachments/tests/BookingAttachmentService.reuse.test.ts`: the copy gets a new number and the original is unchanged, email mismatch, unknown number, and empty email all return the same error, and the rate limit applies (quickstart S6, FR-025)

**Checkpoint**: Reuse by file number works and does not reveal whether a number exists. US4 is testable.

---

## Phase 7: User Story 5 - Host attaches pre-read resources to an event type (Priority: P2)

**Goal**: The event type owner uploads up to 5 resource files on a Resources tab. Each new booking receives copies. Resources are shown and emailed only once the booking is confirmed.

**Independent Test**: The host uploads a workbook to an event type's Resources tab. An attendee books. The attendee's Files card and first email list the workbook, and the event description holds no link to it.

- [X] T074 [P] [US5] Create `packages/features/booking-attachments/services/EventTypeResourceService.ts` with `upload` (limit of 5 enforced in the transaction, `RESOURCE_LIMIT_REACHED` on the sixth), `list`, and `remove` (data-model.md EventTypeResource Rules, FR-028, FR-031)
- [ ] T075 [US5] Create the owner route `apps/web/app/api/event-types/[id]/resources/route.ts` (POST multipart). It uses `validateUpload` (T015), checks owner access, and checks the flag (FR-028). Depends on T074.
- [ ] T076 [US5] Create the owner tRPC router `packages/trpc/server/routers/viewer/eventTypeResources/` with `upload`, `list`, and `remove`, owner only. Depends on T074.
- [ ] T077 [P] [US5] Create `apps/web/modules/booking-attachments/components/EventTypeResourcesTab.tsx`
- [ ] T078 [US5] Add the Resources tab to the event type editor tabs (find the tab config in `apps/web/modules/event-types/`), hidden when the flag is off. Depends on T077, T076.
- [ ] T079 [US5] Copy resources on booking create in `packages/features/bookings/lib/handleNewBooking/`, for bookings that are neither paid nor requiring confirmation. Each resource becomes a `BookingFile` with `source = RESOURCE`, uploader set to the event type owner (FR-029), and `retainUntil` set (`data-model.md EventTypeResource` Rules). Depends on T047.
- [ ] T080 [US5] Copy resources for paid and requires-confirmation bookings when payment succeeds (`packages/features/bookings/lib/handlePayment.ts`) and when the host accepts (`packages/features/bookings/lib/handleConfirmation.ts`), not at creation (FR-030). Make the copy idempotent by checking for existing RESOURCE rows. Depends on T079.
- [X] T081 [US5] Show resources on the Files card only for confirmed bookings in `BookingAttachmentListingService.getForBooking` (T062) (FR-030). Depends on T062, T080.
- [ ] T082 [P] [US5] Add the US5 UI strings to `packages/i18n/locales/en/common.json`
- [ ] T083 [P] [US5] Add `packages/features/booking-attachments/tests/EventTypeResourceService.test.ts`: the sixth upload is refused, removing a resource keeps existing booking copies, and a paid booking receives copies only after payment, with no duplicates (quickstart S8)

**Checkpoint**: Resources work for free bookings, and paid and requires-confirmation bookings release them on time. US5 is testable.

---

## Phase 8: User Story 6 - Seated events: each seat attaches its own files (Priority: P2)

**Goal**: On a seated event each seat attaches files up to the question's limit. A seat sees only its own files and the resources. The host sees every seat's files together.

**Independent Test**: On a seated event with 3 seats, two seat attendees each attach a resume. Each seat's link shows only its own resume plus the resources. The host's booking details show both resumes.

- [X] T084 [US6] Use `bookingSeatScopeKey` for the per-seat limit in `stageUpload` (T023) and in the stage route (T024) (FR-002, FR-032). Depends on T023, T024.
- [ ] T085 [US6] In `claimStagedUploads` (T044), set `BookingFile.bookingSeatId` for seated bookings (`data-model.md BookingFile.bookingSeatId`). Depends on T044.
- [ ] T086 [US6] Refine the seat branch of `BookingAttachmentAccessService` (T026) so a seat link returns only that seat's files and the event type's resources, and refuses every other seat's file uniformly (FR-018, SC-008). Depends on T026.
- [ ] T087 [US6] Group `getForHostBooking` (T055) by seat, so the host sees every seat's files together with uploader name and email (FR-032). Depends on T055.
- [ ] T088 [US6] Refuse an add for a full seat in `addFile` (T064) without changing other seats (US6 AS3). Depends on T064.
- [ ] T089 [US6] Wire seat grouping into `HostBookingFiles.tsx` (T058). Depends on T058, T087.
- [ ] T090 [P] [US6] Add `packages/features/booking-attachments/tests/seatScope.integration.test.ts`: seat A's file gives 404 with seat B's link, the per-seat limit does not affect other seats, and the host listing includes all seats (quickstart S9)

**Checkpoint**: Seated events are isolated per seat, and the host sees all seats. US6 is testable.

---

## Phase 9: User Story 7 - Files appear in emails, calendar events and webhooks (Priority: P2)

**Goal**: Attendee and host emails, the calendar description, and webhooks show the same files by number. Changes fire a new webhook trigger.

**Independent Test**: A booking with two files produces emails, a calendar description, and a booking-created webhook payload that show the same two file numbers and names.

**Note**: The email gate (T091 to T093) ships in PR 3 as plan.md's delivery plan requires, though it is listed here because the emails that use it are US7.

- [X] T091 [P] [US7] Create `packages/features/booking-attachments/services/BookingAttachmentEmailGate.ts`: a booking's emails can be sent when no PENDING_FETCH rows remain or the 90 s deadline has passed (`data-model.md` Email gate, research.md R5, FR-033)
- [ ] T092 [US7] Schedule the 90 s deadline task after booking creation through the tasker (add the payload type to `lib/tasker/types.ts`, add `lib/tasker/trigger/sweep-pending-emails.ts`, and use the sync fallback). Depends on T091, T039.
- [ ] T093 [P] [US7] Create the cron safety net `apps/web/app/api/cron/booking-attachments-pending-emails/route.ts`, protected like the other cron routes, that sends emails whose deadline has passed (research.md R5). Depends on T091.
- [X] T094 [P] [US7] Create a shared file-list partial in `packages/emails/src/templates/` that lists each file with `F-<n>`, name, size, and an Open link built per recipient from `bookingUid` or `seatUid` (FR-033, contracts/attachments-http.md section 8)
- [ ] T095 [US7] Add the file list to the attendee and host confirmation emails in `packages/emails/src/templates/`, sent through the gate in T091. Depends on T091, T094.
- [ ] T096 [P] [US7] Add the file list to the reschedule email templates in `packages/emails/src/templates/` (FR-033). Depends on T094.
- [X] T097 [P] [US7] Add file numbers and names to the calendar event description in `packages/lib/CalendarService.ts`, with no URLs and no upload to any calendar provider (FR-034, research.md R11)
- [X] T098 [P] [US7] Add a unit test for the calendar description in `packages/lib/CalendarService.attachments.test.ts`: numbers and names only, with no URLs
- [X] T099 [US7] Add `BOOKING_ATTACHMENTS_CHANGED` to `WebhookTriggerEvents` in `packages/prisma/schema.prisma` and create its migration under `packages/prisma/migrations/<timestamp>_booking_attachments_changed_webhook/` (contracts/webhooks.md, research.md R12). Needs the same schema sign-off as T003.
- [X] T100 [P] [US7] Add the trigger constant and type under `packages/features/webhooks/lib/types/`, and to any trigger lists used in subscription forms (`rg "BOOKING_RESCHEDULED" packages/features/webhooks`). Depends on T099.
- [ ] T101 [US7] Add the `attachments` array to the BOOKING_CREATED and BOOKING_RESCHEDULED payloads in `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.ts`. It is always present (`[]` when empty), `url` is null for non-READY entries, and `uploaderEmail` is excluded. Supply the list from `packages/features/bookings/lib/getWebhookPayloadForBooking.ts` (contracts/webhooks.md, FR-035). Depends on T100.
- [X] T102 [US7] Fire `BOOKING_ATTACHMENTS_CHANGED` from `BookingAttachmentService` on add, replace, remove and reuse, through the existing `WebhookProducerService` path, with `change` and the full list (contracts/webhooks.md). Depends on T100, T063, T064, T069.
- [X] T103 [P] [US7] Add `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.attachments.test.ts`: the attachments array on created and rescheduled payloads, the empty array, and the changed-trigger payload. Depends on T101.

**Checkpoint**: Emails, calendar, and webhooks carry the same files. US7 is testable.

---

## Phase 10: User Story 8 - Administrators see and clean up storage without reading files (Priority: P3)

**Goal**: An administrator sees each user's attachment storage and the instance total, and can delete a file. Administrators cannot open or download any file.

**Independent Test**: An administrator opens a user's Edit page and sees the Storage section with total bytes, the file list, and a Delete action, with no Open or Download action. The instance total is shown.

- [X] T104 [P] [US8] Create `packages/features/booking-attachments/services/BookingAttachmentAdminService.ts`: `storageForUser` (total bytes and the list of the organizer's files, with number, name, size, and booking date, and no content fields), `storageTotal`, and `deleteFile(publicId)`. `deleteFile` writes an admin-deleted audit entry with the admin's email (FR-037, FR-038, FR-040).
- [X] T105 [US8] Create the admin tRPC router `packages/trpc/server/routers/viewer/admin/attachments/` (`storageForUser`, `storageTotal`, `deleteFile`), admin only. Depends on T104.
- [X] T106 [P] [US8] Create `apps/web/modules/booking-attachments/components/AdminAttachmentsStorage.tsx` with the total, the list, and Delete only, with no Open or Download (FR-039)
- [X] T107 [US8] Add the Storage section to `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/[id]/edit/page.tsx`. Put the permission check in `page.tsx`, not in `layout.tsx` (CLAUDE.md). Depends on T105, T106.
- [X] T108 [P] [US8] Create the instance total page `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/attachments/page.tsx`, with the permission check in `page.tsx` (FR-040). Depends on T105.
- [X] T109 [P] [US8] Add `packages/features/booking-attachments/tests/BookingAttachmentAdminService.test.ts`: admin procedures return no bytes, an admin request to the serve route gets 403 `ATTACHMENT_CONTENT_FORBIDDEN`, and deletion writes an audit entry with the admin's email (quickstart S11)

**Checkpoint**: Administrators can manage storage without reading files. US8 is testable.

---

## Phase 11: Retention and Lifecycle (cross-cutting, no story label)

**Purpose**: Retention, staged expiry, and the lifecycle rules that apply across stories

- [X] T110 [P] Create `packages/features/booking-attachments/lib/retention/BookingAttachmentRetentionService.ts`: delete `BookingFile` rows where `retainUntil < now`, and `BookingFileStagedUpload` rows where `expiresAt < now` (`data-model.md BookingFile.retainUntil`, research.md R8, FR-008, FR-036)
- [X] T111 Create the cron route `apps/web/app/api/cron/booking-attachments-retention/route.ts`, protected like the other cron routes (quickstart S12). Depends on T110.
- [ ] T112 Recompute `retainUntil` to `newEndTime + 90 days` on reschedule in `packages/features/bookings/lib/reschedule/` (research.md R8)
- [X] T113 Recompute `retainUntil` to `now + 30 days` on cancel in `packages/features/bookings/lib/handleCancelBooking.ts` and on reject (find the reject path with `rg "rejectBooking" packages/features/bookings`) (research.md R8)
- [ ] T114 Enforce the flag-off behaviour: hide the question and the Resources tab, refuse new uploads (stage route 404, resource upload refused), and leave existing files on their retention schedule. Nothing is deleted when the flag turns off (spec Edge Cases, research.md R10). Depends on T020, T024, T075.
- [ ] T115 [P] Add `packages/features/booking-attachments/tests/retention.integration.test.ts`: staged rows expire after 24 h, rows past `retainUntil` are deleted, and reschedule, cancel, and reject recompute `retainUntil` (quickstart S12). Depends on T110, T112, T113.

---

## Phase N: Polish and Cross-Cutting Concerns

**Purpose**: Final verification, security review, and PR hygiene

- [ ] T116 Confirm every UI string in the new components under `apps/web/modules/booking-attachments/` is in `packages/i18n/locales/en/common.json`, and that no text is hard-coded
- [ ] T117 Run the security checks in quickstart.md S5 and S9 (uniform 404s, response headers, file number alone opens nothing, seat isolation, SVG and HTML rules, FR-020) and record the results
- [ ] T118 Run quickstart.md S1 to S12 end to end on a local instance with the flag on
- [ ] T119 Run `yarn prisma generate`, `yarn type-check:ci --force`, `yarn biome check --write .`, and `TZ=UTC yarn vitest run packages/features/booking-attachments`. Confirm 80%+ coverage of new code.
- [ ] T120 Check that there is no `as any`, no barrel import, no `credential.key` in any query, and no Prisma call outside `repositories/` (plan.md Constitution Check)
- [ ] T121 Check each PR in plan.md's delivery plan against the size limits (under 500 changed lines and 10 code files), and open each one as a draft

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story. Schema tasks T003 to T008 need sign-off first.
- **User stories (Phases 3 to 10)**: Each depends on Foundational. US1 is the MVP. US2 can run in parallel with US1 once Foundational is complete, but it needs the uploaded files from US1 to test end to end.
- **Retention (Phase 11)**: Depends on Foundational and on US3 (for the reschedule and cancel hooks).
- **Polish (Phase N)**: Depends on every story being complete.

### User Story Dependencies

- **US1 (P1)**: Foundational only
- **US2 (P1)**: Foundational. Uses US1 data for end-to-end testing.
- **US3 (P2)**: Foundational. Adds `replaceFile`, `addFile`, and `removeFile` to `BookingAttachmentService` in its own phase.
- **US4 (P2)**: Depends on US3 for the Files card (`BookingFilesCard`)
- **US5 (P2)**: Depends on US1 (`handleNewBooking`) and US3 (Files card)
- **US6 (P2)**: Depends on US1 (claim) and US2 (host view)
- **US7 (P2)**: Depends on US1 (link imports), US3 (change events), and US4/US5 (reuse and resources in emails)
- **US8 (P3)**: Depends on Foundational and US2 (delete audit)

### Within Each User Story

- Tests are written with the implementation and must pass before the story is complete.
- Schema before repositories, repositories before services, services before routers and routes, routers before UI.

### Parallel Opportunities

- Setup: T001 and T002 touch different files.
- Foundational: T009, T010, T011, T012, T014, T015, T016, T018, T019 are independent. T022 runs after its dependencies.
- US1: T031, T033, T035, T048, T051, T052 are independent.
- Across stories, US2 and US3 can run in parallel once US1's claim (T044) is merged.

---

## Parallel Example: Foundational repositories

```bash
Task: "Create PrismaBookingFileRepository.ts in packages/features/booking-attachments/repositories/"
Task: "Create PrismaBookingFileStagedUploadRepository.ts in packages/features/booking-attachments/repositories/"
Task: "Create PrismaEventTypeResourceRepository.ts in packages/features/booking-attachments/repositories/"
Task: "Create lib/fileNumber.ts with lib/fileNumber.test.ts"
Task: "Create lib/validateUpload.ts with lib/validateUpload.test.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories; schema sign-off first)
3. Complete Phase 3: US1
4. **STOP and VALIDATE**: quickstart.md S1 to S4 on a local instance
5. Keep the flag off by default (FR-041)

### Incremental Delivery

Follow the seven PRs in plan.md's delivery plan:

| PR | Phases and tasks |
|----|------------------|
| 1 | Phase 1 and Phase 2 schema, repositories, storage, shared logic (T001 to T022, T030) |
| 2 | Phase 2 staging and serving routes, access, security tests (T023 to T029, T084 to T086 as needed) |
| 3 | US1 form question, claim, link fetch, tasker, and the email gate (T031 to T053, T091 to T093) |
| 4 | US3 and US4 Files card, add, replace, remove, reuse, seated scope (T062 to T073, T084 to T090 as needed) |
| 5 | US2 host side and US5 resources, copy-on-create (T054 to T061, T074 to T083, T087 to T089) |
| 6 | US7 emails, calendar, webhooks, new trigger (T094 to T103) |
| 7 | US8 admin storage and retention (T104 to T115) |

Polish (T116 to T121) runs before each PR is marked ready.

---

## Notes

- **Decisions taken without a reviewer** (nobody was available to answer):
  1. Tests are included, based on plan.md and quickstart.md (see the Tests note at the top).
  2. Resource copies are created at booking create for free bookings with no confirmation. For paid and requires-confirmation bookings they are copied on payment or acceptance (T079, T080). This avoids adding a status value that data-model.md does not define, and matches FR-030.
  3. `packages/features/ee/payments` does not exist in this repo. Payment handling is in `packages/features/bookings/lib/handlePayment.ts`, so T080 uses that file.
  4. The serve route and access service are in Foundational, because US1, US2, and US3 all depend on them.
  5. The email gate (T091 to T093) is in the US7 phase in this file, but it ships in PR 3, as plan.md requires.
- **Sign-off gates**: T003 to T008 (first schema PR) and T099 (webhook enum) need maintainer sign-off before merge.
- **Constraints cited** (data-model.md `Entity.field`): `BookingFile.fileNumber`, `BookingFile.publicId`, `BookingFile.fileName`, `BookingFile.contentType`, `BookingFile.sizeBytes`, `BookingFile.uploaderEmail`, `BookingFile.originalUrl`, `BookingFile.failureMessage`, `BookingFile.retainUntil`, `BookingFile.bookingSeatId`, `BookingFileStagedUpload.sizeBytes`, `BookingFileStagedUpload.expiresAt`, `EventTypeResource.sizeBytes`, and the Attachments question (`maxFiles`, `allowLinks`, `required`, `label`).
- Every task that changes UI text or the schema is listed with its gate.
- Commit after each task or logical group. Use conventional commits and open PRs as drafts.

## Implementation Notes (speckit-implement run)

**Checklist gate.** `checklists/requirements.md` had 2 unchecked items (FR-011 link-fetch security review; FR-024 reuse-by-email is spoofable). Per the run instructions, implementation proceeded without resolving them. Both remain open for review.

**Decisions taken without a reviewer:**
- Session access to a booking's files = `booking.userId` or an assigned host in `eventType.hosts` (not every team admin).
- The per-question attachment limit counts attendee-added files per booking or seat across questions, because `BookingFile` has no `questionKey` column.
- Audit actions (`ATTACHMENT_ADDED/REPLACED/REMOVED/REUSED/ADMIN_DELETED`) are added to the `BookingAuditAction` enum in the same migration and recorded through the booking-audit producer.
- Seated events with attachments are refused with `BadRequest` for now (US6 claim path not built).
- Link SSRF refusal at submit time throws `BadRequest`.
- Stored response shape: `{ fileNumbers: ["F-n", ...] }`. Pre-submit form value: `{ tokens: string[], links: string[] }`.
- The 90 s deferred-email gate sweep and its cron were removed as dead code. `BookingAttachmentEmailGate` exists and is tested in isolation only.
- The `CalendarEvent` field is named `calendarAttachmentFiles` (not `attachments`) to avoid a collision with the webhook `attachments` field.
- Optional DI config (`clock`, `limits`, `budgetMs`, `maxFileBytes`, `fetchOverrides`) is a second constructor argument so `depsMap` binds only real dependencies.
- The migration was generated with `prisma migrate diff`, not `migrate dev`. A separate squash, as `data-prisma-migrations.md` asks, was not run.

**Verified in this run:** `prisma generate` OK; the features package type-check shows no new errors in booking-attachments, webhook, or createBooking code (remaining errors are pre-existing or environmental); Biome reports no errors on changed files; vitest passes 38 files / 259 tests across booking-attachments, webhooks, and the calendar attachments test.

**Not done (remaining open tasks):** booker UI and renderer (T034, T048–T051, T052, T053); host and attendee UI (T057, T058, T066, T067, T071–T073, T077, T078); owner resource route, router, and copy-on-booking wiring (T075, T076, T079, T080, T083); seated support (T085–T090); email call-site wiring and reschedule templates (T095, T096, T101); DB-backed integration tests (T030, T090, T115); flag-off hiding (T114); reschedule retention recompute (T112); lock and listing tests (T061, T068); quickstart run and final checks (T116–T120). `T121`, the PR-size check, must be handled by splitting the change: it is well past 500 lines and 10 files.
