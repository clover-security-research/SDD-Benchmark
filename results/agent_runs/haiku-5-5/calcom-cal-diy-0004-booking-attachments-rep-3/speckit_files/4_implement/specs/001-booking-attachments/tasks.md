# Tasks: Booking Attachments

**Input**: Design documents from `/specs/001-booking-attachments/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan (Testing section and PR descriptions) and the repository's `testing-coverage-requirements` rule require unit tests for services and repositories and integration tests for the Prisma-backed parts. Test tasks are marked per story and come before the implementation they cover.

**Organization**: Tasks are grouped by user story (spec.md priorities P1 to P3) so each story can be implemented and tested independently. The plan's seven delivery PRs are layer-based and cut across stories; the mapping is in "Delivery Mapping to Plan PRs" below.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 to US7). Setup, Foundational and Polish tasks have no story label.
- Every task names exact file paths. Where a path is not fixed by the plan, the task says how to locate it with `rg` instead of guessing.

## Path Conventions

- Feature slice: `packages/features/booking-attachments/`
- Web routes and UI: `apps/web/app/api/booking-attachments/`, `apps/web/modules/booking-attachments/`
- tRPC: `packages/trpc/server/routers/viewer/bookingAttachments/`
- Schema and migrations: `packages/prisma/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Constants and types shared by every later phase. No behaviour yet.

- [X] T001 Create `packages/features/booking-attachments/constants.ts` with limits: max files per question 5 (spec FR-002), default max files 3, resource limit 5 (FR-034), operator max bytes default 25 MB read from env (FR-004), staging TTL 24 h (FR-012), retention 90 days after booking end and 30 days after cancel or reject (FR-046, FR-047), email link wait 90 s (FR-017), link download timeout 60 s (FR-015), retention batch size 500 (research R-12)
- [X] T002 [P] Create `packages/features/booking-attachments/types.ts` with string-literal unions for attachment source (`UPLOAD`, `LINK`, `REUSE`, `RESOURCE`), attachment status (`READY`, `FAILED`, `PENDING_IMPORT`), staging kind and status, failure reason codes, and change actions (`ADDED`, `REPLACED`, `REMOVED`, `REUSED`). Do not import Prisma enums (`data-dto-boundaries`)
- [X] T003 [P] Add the operator max-size variable (`BOOKING_ATTACHMENT_MAX_BYTES`, default 26214400) to `.env.example` with a one-line comment explaining why it exists

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, storage, numbering, repositories, DTO and DI wiring. Every user story depends on these. No user story work begins until this phase is complete.

**⚠️ CRITICAL**: Schema changes need explicit reviewer approval (CLAUDE.md "Ask first"; research R-9). Flag the migration PR for approval.

- [X] T004 Add Prisma models to `packages/prisma/schema.prisma`: `BookingAttachment`, `BookingAttachmentContent`, `BookingAttachmentStaging`, `EventTypeResource`, `EventTypeResourceContent`, with the fields and relations in data-model.md. Enforce `BookingAttachment.fileNumber` unique (data-model.md `BookingAttachment.fileNumber`), `BookingAttachment.bookingId` FK with `onDelete: Cascade`, `BookingAttachment.source` and `BookingAttachment.status` as string values per data-model.md, `BookingAttachmentContent.attachmentId` as PK and FK (data-model.md `BookingAttachmentContent.sha256`), `BookingAttachmentStaging.expiresAt` indexed (data-model.md `BookingAttachmentStaging.expiresAt`), and `EventTypeResource.position` (data-model.md `EventTypeResource.position`). Add back-relations on `Booking`, `BookingSeat`, `Attendee`, `User` and `EventType`
- [X] T005 Generate the tables migration with `yarn prisma migrate dev --create-only --name booking_attachments`, then edit `packages/prisma/migrations/<timestamp>_booking_attachments/migration.sql` to create the sequence `booking_attachment_number_seq` used for `BookingAttachment.fileNumber` (data-model.md `BookingAttachment.fileNumber`; research R-7). Include the indexes listed in data-model.md: `bookingId`, `bookingSeatId`, `uploaderEmail`, `ownerUserId`
- [X] T006 Create `packages/prisma/migrations/<timestamp>_seed_booking_attachments_feature/migration.sql` inserting `Feature` slug `booking-attachments`, `enabled = false`, `type = 'OPERATIONAL'`, with `ON CONFLICT ("slug") DO NOTHING` (`data-prisma-feature-flags`; FR-055)
- [X] T007 Run `yarn prisma generate` and confirm `yarn type-check:ci --force` reports no new errors from the schema change
- [X] T008 [P] Create `packages/features/booking-attachments/lib/fileNumber.ts`: format a number as `F-<n>` and parse a string back, returning `null` for any malformed input rather than throwing (data-model.md `FileNumber`; FR-018; FR-023 requires malformed numbers to look like missing ones)
- [X] T009 [P] Create `packages/features/booking-attachments/lib/fileTypes.ts`: extension allow-list (`pdf, doc, docx, xls, xlsx, ppt, pptx, txt, csv, png, jpg, jpeg, gif, webp, heic, svg, zip`), checked on the file name, with a content-type mapping and a function that returns the accepted-types list for messages (data-model.md Validation rules, extension allow-list; FR-003)
- [X] T010 [P] Create `packages/features/booking-attachments/lib/emailAddress.ts`: normalise by trimming and lowercasing, and a compare helper for two addresses (FR-032; data-model.md `BookingAttachment.uploaderEmail`)
- [X] T011 [P] Unit tests in `packages/features/booking-attachments/tests/lib/fileNumber.test.ts`, `tests/lib/fileTypes.test.ts` and `tests/lib/emailAddress.test.ts`, covering valid and malformed numbers, allowed and refused extensions with mixed case, and email normalisation
- [X] T012 [P] Create `packages/lib/dto/BookingAttachmentDto.ts`: Zod schema, inferred type and a pure mapper from a plain attachment record to the DTO. Field list from `contracts/webhook-attachments.md` and `contracts/attachments-http-api.md`. No Prisma types and no `credential` fields
- [X] T013 [P] Unit test `packages/lib/dto/BookingAttachmentDto.test.ts` for schema parsing and the mapper, including that content bytes never appear in the DTO
- [X] T014 Create `packages/features/booking-attachments/repositories/BookingAttachmentRepository.ts` with: `findByBookingId` (metadata only, never selects `BookingAttachmentContent`), `findByFileNumber`, `create`, `updateStatus`, `markReplaced`, `markRemoved`, `nextFileNumber` (reads `nextval('booking_attachment_number_seq')`), `lockBookingForUpdate` (`SELECT ... FROM "Booking" WHERE id = $1 FOR UPDATE`), and `countForAttendeeOrSeat`. Every query uses `select`. No business logic (`data-repository-pattern`, `data-repository-methods`). Cite data-model.md `BookingAttachment.fileNumber` and `BookingAttachment.bookingSeatId`
- [X] T015 Create `packages/features/booking-attachments/repositories/BookingAttachmentStagingRepository.ts` with: `create` (sets `BookingAttachmentStaging.expiresAt` to createdAt + 24 h), `findActiveById` (excludes expired rows), `updateStatus` (`BookingAttachmentStaging.status` transitions only per data-model.md), `markClaimed` (sets `BookingAttachmentStaging.claimedAt` and `BookingAttachmentStaging.claimedBookingId`), `findExpiredUnclaimed` (for retention, batch-limited). Uses `select` throughout
- [X] T016 Create `packages/features/booking-attachments/repositories/EventTypeResourceRepository.ts` with: `listMetadataByEventTypeId`, `countByEventTypeId`, `create` assigning the next free `EventTypeResource.position` (1 to 5), `delete`, and `findContentById`. Cite data-model.md `EventTypeResource.position`
- [X] T017 [P] Create `packages/features/booking-attachments/storage/StorageAdapter.ts`: interface with `put`, `get` and `delete` by key, returning the stored content hash (FR-053 keeps an S3 implementation possible later)
- [X] T018 Create `packages/features/booking-attachments/storage/DatabaseStorageAdapter.ts` implementing `StorageAdapter` over `BookingAttachmentContent` and `EventTypeResourceContent`. Compute `BookingAttachmentContent.sha256` on write (data-model.md `BookingAttachmentContent.sha256`; SC-004). Reads happen only for open and download, never in list queries
- [X] T019 Create `packages/features/booking-attachments/lib/isBookingAttachmentsEnabled.ts` that reads the `booking-attachments` flag through the existing `packages/features/flags/features.repository.ts` (FR-054)
- [X] T020 Add attachment tokens to `packages/features/booking-attachments/di/tokens.ts` and merge them into `packages/features/di/tokens.ts` (`patterns-dependency-injection`)
- [X] T021 Create DI modules `packages/features/booking-attachments/di/BookingAttachmentRepository.module.ts`, `di/BookingAttachmentStagingRepository.module.ts`, `di/EventTypeResourceRepository.module.ts` and `di/DatabaseStorageAdapter.module.ts`, each exporting a `moduleLoader` built with `bindModuleToClassOnToken`
- [X] T022 [P] Integration test `packages/features/booking-attachments/repositories/BookingAttachmentRepository.integration-test.ts`: `fileNumber` is never reused after a delete (FR-018, data-model.md `BookingAttachment.fileNumber`); `findByBookingId` returns no content bytes; the row lock serialises two concurrent inserts on one booking
- [X] T023 [P] Integration test `packages/features/booking-attachments/repositories/BookingAttachmentStagingRepository.integration-test.ts`: `expiresAt` is 24 h after `createdAt`; `findActiveById` excludes expired rows; `markClaimed` only sets claim fields on unclaimed rows

**Checkpoint**: Schema, storage, numbering and DI are in place. User stories can start.

---

## Phase 3: User Story 1 - Attendees attach files while booking (Priority: P1) 🎯 MVP

**Goal**: An Attachments question on the booking form accepts uploads (started on select) and share links. On confirmation, staged files attach to the booking, links import in the background, and confirmation emails wait up to 90 s for links.

**Independent Test**: Create an event type with an Attachments question. Book as an attendee with one uploaded file and one pasted Google Drive link. Confirm the booking succeeds and the attachments are stored on it (verified in the database or through the host view once US2 is in). A link that fails is stored as "Couldn't fetch" and the booking still goes through.

### Tests for User Story 1

> Write these first. They should fail before implementation.

- [X] T024 [P] [US1] Unit tests `packages/features/booking-attachments/tests/services/BookingAttachmentStagingService.test.ts`: unsupported extension refused with a message that names the accepted types (US1 scenario 5); size over `ATTACHMENT_MAX_BYTES` refused with the limit stated (FR-004); staged row created with `kind` UPLOAD and `status` READY (data-model.md `BookingAttachmentStaging.kind`, `BookingAttachmentStaging.content` for UPLOAD only)
- [X] T025 [P] [US1] Unit tests `packages/features/booking-attachments/tests/lib/providerLinks.test.ts`: Google Drive `/file/d/<id>/view` and `open?id=` forms, Dropbox `dl=0` to `dl=1`, OneDrive and Box conversions, other URLs returned unchanged (FR-009; research R-5)
- [X] T026 [P] [US1] Unit tests `packages/features/booking-attachments/tests/services/BookingAttachmentLinkImportService.test.ts` with a mocked fetch: HTML response recorded as FAILED and not stored (FR-016); 25 MB cap enforced while streaming with no `Content-Length` (FR-015); 60 s timeout; SSRF check repeated on every redirect hop (research R-4); file name taken from the response header, then the URL path (FR-010); remote status and message stored on failure (FR-014)
- [X] T027 [P] [US1] Unit tests `packages/features/booking-attachments/tests/services/BookingAttachmentService.attach.test.ts`: attaching staged uploads respects the question limit (FR-013); a link that settles after claim is attached through `attachImportedLink`; a staging row claimed twice is refused (data-model.md `BookingAttachmentStaging.claimedAt`)
- [X] T028 [P] [US1] Integration test `packages/features/booking-attachments/tests/services/BookingAttachmentService.race.integration-test.ts`: two concurrent attaches on a booking with one file slot left store exactly one file (Edge Case race; research R-7)
- [ ] T029 [P] [US1] Route tests `apps/web/app/api/booking-attachments/staged/route.test.ts` and `apps/web/app/api/booking-attachments/links/route.test.ts`: `400 UNSUPPORTED_TYPE`, `413 TOO_LARGE`, `429`, `202` for links, `400 BLOCKED_HOST` with the webhook SSRF message, and generic `404` for every route when the flag is off (contracts/attachments-http-api.md §1, §3, Compatibility)

### Implementation for User Story 1

- [ ] T030 [US1] Add the `attachments` field type to `packages/features/form-builder/fieldTypes.ts` with label, required flag, `maxFiles` 1 to 5 defaulting to 3 (data-model.md `AttachmentsQuestion.maxFiles`), `allowLinks` defaulting to true (data-model.md `AttachmentsQuestion.allowLinks`), and `required` (data-model.md `AttachmentsQuestion.required`). Hidden when the flag is off (FR-054)
- [ ] T031 [US1] Extend `packages/features/bookings/lib/getBookingResponsesSchema.ts` so the Attachments answer is an array of staged ids, with length at most the question's `maxFiles` (data-model.md `AttachmentsQuestion.maxFiles`; research R-10)
- [X] T032 [US1] Create `packages/features/booking-attachments/lib/providerLinks.ts` with pure URL functions for Google Drive, Dropbox, OneDrive and Box direct-download conversion; other links are returned as given (FR-009; research R-5)
- [X] T033 [US1] Create `packages/features/booking-attachments/services/BookingAttachmentStagingService.ts`: `stageUpload` (checks extension with `fileTypes.ts` and size against `ATTACHMENT_MAX_BYTES`; stores bytes in `BookingAttachmentStaging.content`, which is used only for UPLOAD rows; sets `BookingAttachmentStaging.kind` to UPLOAD; `BookingAttachmentStaging.id` is a UUID v4), `stageLink`, `getStatus`, and `discardStaged` (always returns success so the response does not leak existence). Use `ErrorWithCode`, not `TRPCError` (`quality-error-handling`)
- [X] T034 [US1] Create `packages/features/booking-attachments/services/BookingAttachmentLinkImportService.ts`: validates the URL with the async SSRF check in `packages/lib/ssrfProtection.ts` (find the exported async function there and use it; do not write a new one), follows redirects manually and re-validates each hop, enforces the 60 s timeout and the 25 MB streaming cap, rejects `text/html` and any name outside the allow-list, and moves `BookingAttachmentStaging.status` from PENDING_IMPORT to READY or FAILED with `failureReason` and `failureMessage` (data-model.md state transitions for staging)
- [ ] T035 [US1] Create the tasker layer under `packages/features/booking-attachments/lib/tasker/`: `BookingAttachmentTasker.ts` (dispatches async or sync), `BookingAttachmentTriggerTasker.ts` (calls `.trigger()`), `BookingAttachmentSyncTasker.ts` (inline fallback when `ENABLE_ASYNC_TASKER=false`), `trigger/config.ts` (queue, machine, retry with `maxAttempts: 2` per research R-6), `trigger/schema.ts` (Zod payload), and `trigger/import-link.ts` (`schemaTask`, dynamic import of the service). Follow `packages/features/calendars/lib/tasker/`
- [ ] T036 [US1] Create `packages/features/tasker/tasks/bookingAttachmentLinkImport.ts` and register it in `packages/features/tasker/tasks/index.ts` alongside `tasksConfig`
- [X] T037 [US1] Create `packages/features/booking-attachments/services/BookingAttachmentService.ts` with `attachStagedUploads(bookingId, actor, stagedIds)`: in one transaction, lock the booking row, count against the question limit (FR-013; data-model.md `BookingAttachment.bookingSeatId` for seats later), assign `nextFileNumber`, create `BookingAttachment` rows with `source` UPLOAD and `status` READY (data-model.md `BookingAttachment.source`, `BookingAttachment.status`), copy `sizeBytes` (data-model.md `BookingAttachment.sizeBytes`) and the content hash, then mark the staging rows claimed (data-model.md `BookingAttachmentStaging.claimedAt`, `BookingAttachmentStaging.claimedBookingId`)
- [X] T038 [US1] Add `attachImportedLink(stagedId)` to `packages/features/booking-attachments/services/BookingAttachmentService.ts`: once an import settles and its staging row is claimed, create one `BookingAttachment` with `source` LINK, `sourceUrl` set (data-model.md `BookingAttachment.sourceUrl`, only for LINK), and `status` READY or FAILED with `failureReason` and `failureMessage` copied from the staging row (FR-014). If the row is not yet claimed, leave it for the claim step. Enforce the limit again under the booking lock
- [X] T039 [US1] Create `apps/web/app/api/booking-attachments/staged/route.ts` with `POST` (multipart `file`, `eventTypeId`, `questionName`; contract §1). Return `201` with the DTO, `400 UNSUPPORTED_TYPE`, `413 TOO_LARGE`, and `429 RATE_LIMITED`. Also map a platform body-limit rejection to `413` with the limit message (research R-3). Return the generic `404` when the flag is off
- [X] T040 [US1] Create `apps/web/app/api/booking-attachments/staged/[stagedId]/route.ts` with `GET` (status; `404` for unknown or expired ids; contract §4) and `DELETE` (always `204`; contract §2)
- [X] T041 [US1] Create `apps/web/app/api/booking-attachments/links/route.ts` with `POST` (contract §3): check that the question allows links (data-model.md `AttachmentsQuestion.allowLinks`), parse the URL, run the async SSRF check, create the staging row in PENDING_IMPORT, enqueue the import through `BookingAttachmentTasker`, and return `202`. Rate-limit per client
- [ ] T042 [US1] Integrate the claim step into the confirmation path in `packages/features/bookings/lib/` (locate `handleNewBooking` with `rg -n "handleNewBooking" packages/features/bookings`): after the booking is created, call `attachStagedUploads` for upload ids and mark link ids as claimed. Then wait for pending link imports for up to 90 s before sending confirmation emails (FR-017; data-model.md `BookingAttachmentStaging.status`). Booking creation is never blocked by a failed link (FR-014)
- [ ] T043 [US1] Create `apps/web/modules/booking-attachments/hooks/useStagedUpload.ts`: starts the upload on file select, polls `GET .../staged/[stagedId]`, and deletes a staged item. Plain `fetch`, not tRPC
- [ ] T044 [US1] Create `apps/web/modules/booking-attachments/components/AttachmentsQuestionInput.tsx`: per-file rows with uploading, "Importing…", ready, and "Couldn't fetch" (showing the remote status and message) states. Refuses a file at the limit with a limit message (US1 scenario 2), refuses a disallowed type before confirm naming the types (US1 scenario 5), shows the size limit (FR-004), shows a link field only when `allowLinks` is on (data-model.md `AttachmentsQuestion.allowLinks`). Confirm is not blocked by an in-progress upload (FR-007)
- [ ] T045 [US1] Register the `attachments` field renderer in the booking form field registry (locate with `rg -n "fieldTypes|FieldType" packages/features/form-builder apps/web/modules/bookings`). Render nothing when the flag is off
- [ ] T046 [US1] Add all new user-facing strings for the Attachments question to `packages/i18n/locales/en/common.json`

**Checkpoint**: The attendee booking flow works end to end. Files are stored on confirmation, and failed links are recorded. Host and attendee views come in US2.

---

## Phase 4: User Story 2 - One place to find a booking's files (Priority: P1)

**Goal**: The booking page, the confirmation page and the host's booking details all show the same Files card with the same numbers. Open and Download are gated by the access rules. Emails, calendar descriptions and the booking-created and rescheduled webhooks list the files.

**Independent Test**: Attach files as two attendees. Open the booking page from the confirmation email link and the host's booking details. Both list the same file numbers, names, sizes and uploaders. A visitor with a wrong booking uid or a bare file number gets the same `404` as for a file that does not exist.

### Tests for User Story 2

- [X] T047 [P] [US2] Unit tests `packages/features/booking-attachments/tests/services/BookingAttachmentAccessService.test.ts`: a host or organizer session is allowed; a matching booking uid and file number is allowed; a mismatched uid, a missing file, a malformed number and no session each return the same `{ allowed: false }` (data-model.md `AccessDecision`; FR-022, FR-023; SC-005)
- [X] T048 [P] [US2] Unit tests `packages/features/booking-attachments/tests/lib/contentDisposition.test.ts`: RFC 5987 encoding of non-ASCII names, an ASCII fallback, and truncation of very long names (Edge Case, unusual characters)
- [X] T049 [P] [US2] Unit tests `packages/features/booking-attachments/tests/services/BookingAttachmentService.list.test.ts`: list results contain no content bytes; the cap of 200 rows is applied with `total` and `truncated` returned (data-model.md Pagination and bounds)
- [ ] T050 [P] [US2] Route test `apps/web/app/api/booking-attachments/files/[fileNumber]/route.test.ts`: the three not-found cases (unknown number, another booking's uid, no session) return byte-identical `404` bodies (FR-023; contract §5). A correct request returns exact bytes with `Content-Type`, `Content-Disposition`, `Content-Length`, `Cache-Control: private, no-store`, `X-Content-Type-Options: nosniff` and `Content-Security-Policy: sandbox`
- [ ] T051 [P] [US2] Unit tests `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.attachments.test.ts`: `attachments` is present only when the flag is on, is `[]` when there are no files, lists only READY items with the `F-<n>` number and an attendee-style link, and is absent for FAILED and PENDING_IMPORT (contracts/webhook-attachments.md §1)
- [ ] T052 [P] [US2] Component test `apps/web/modules/booking-attachments/components/FilesCard.test.tsx`: each row shows name, size, number, uploader name and email, Open and Download; a failed link shows the remote status and message (FR-020; US1 scenario 4)

### Implementation for User Story 2

- [X] T053 [US2] Create `packages/features/booking-attachments/services/BookingAttachmentAccessService.ts` with a single decision function. It accepts either a host session (checked against the booking's organizer and hosts through the existing booking repository, using `select`) or a booking uid together with a parsed file number, and returns `AccessDecision` (data-model.md `AccessDecision`; FR-022, FR-023). This is the only place the rule is applied (plan, Constitution Check)
- [X] T054 [US2] Create `packages/features/booking-attachments/lib/contentDisposition.ts` to build `Content-Disposition` from the stored name: `inline` or `attachment`, RFC 5987 for non-ASCII, and an ASCII fallback (FR-011; research R-8)
- [X] T055 [US2] Add `list(bookingId, scope)` to `packages/features/booking-attachments/services/BookingAttachmentService.ts`. It returns DTOs through the repository, never reads content, caps at 200 rows, and returns `total` and `truncated` (data-model.md Pagination and bounds). Non-seated bookings list every attendee's files (FR-020)
- [X] T056 [US2] Create `apps/web/app/api/booking-attachments/files/[fileNumber]/route.ts` with `GET` (contract §5). It checks the flag, calls the access decision, streams the stored bytes unchanged (FR-005), sets the headers from T054 and the ones listed in T050, and returns the same `404` body for every denial. `download=1` gives `attachment` and `download=0` gives `inline` (FR-021)
- [X] T057 [US2] Create `packages/trpc/server/routers/viewer/bookingAttachments/_router.ts` and `list.handler.ts` (`bookingAttachments.listByBooking`, host or organizer only, returns the DTO list with `total` and `truncated`; FR-027). Register the router in the viewer router (locate with `rg -n "viewer" packages/trpc/server/routers/viewer/_router.ts`). Use `TRPCError` here, since this is a tRPC router
- [ ] T058 [US2] Create `apps/web/modules/booking-attachments/components/FilesCard.tsx`: name, size, `F-<n>`, uploader name and email, Open and Download. Each Open and Download link carries the booking uid (FR-024). Shows "Couldn't fetch" for failed links
- [ ] T059 [US2] Add the Files card to the booking page in `apps/web/app/(booking-page-wrapper)/booking/[uid]/` and gate it in `page.tsx` on the flag and the booking uid (CLAUDE.md: permission checks in `page.tsx`, not `layout.tsx`). Load data server-side with `select`
- [ ] T060 [US2] Add the Files card to the confirmation page in `apps/web/app/(booking-page-wrapper)/booking-successful/` so that the confirmation link shows the same list (US1 scenario A step 7)
- [ ] T061 [US2] Create `apps/web/modules/booking-attachments/components/BookingFilesSection.tsx` for the host's booking details sheet on `/bookings`. It shows the same numbers and sizes and uses the session for Open (US2 scenario 2). Locate the sheet with `rg -n "BookingDetails|booking.*Sheet" apps/web/modules/bookings`
- [ ] T062 [US2] Add an attachment count to the bookings list query used by `/bookings` (locate the handler with `rg -n "bookings.get" packages/trpc/server/routers/viewer/bookings`). Use `select` with `_count` on `attachments` where `removedAt` is null, not `include`. The row shows a paperclip and the count only when the flag is on (US2 scenario 3)
- [ ] T063 [US2] Add the file list to attendee and host booking confirmation emails and to reschedule emails. Each entry shows the number, name, size and an Open link with the booking uid (FR-019, FR-024, FR-041). Locate the templates with `rg -ln "BookingConfirmation|booking.*Email" packages/emails`. Show nothing when the flag is off
- [ ] T064 [US2] Add the file numbers and names to the calendar event description builder. Locate it with `rg -n "description" packages/features/calendars packages/app-store --glob "*.ts" | rg -i "calendar|event"`. List file numbers and names only, with no links and no file upload to the external calendar (FR-042; research R-11; Assumption 6d)
- [ ] T065 [US2] Add `attachments` to `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.ts` for `BOOKING_CREATED` and `BOOKING_RESCHEDULED`. Map from the DTO, never from a Prisma row. Omit the field when the flag is off (FR-043; contracts/webhook-attachments.md §1, §4)
- [ ] T066 [US2] Add all new strings for the Files card, the host section, the bookings row and the email section to `packages/i18n/locales/en/common.json`

**Checkpoint**: Both attendee and host see one list with the same numbers. Access rules are enforced and tested.

---

## Phase 5: User Story 3 - Attendees change their files until the meeting (Priority: P2)

**Goal**: Until start time, attendees can add a file within the limit, replace their own file (the number is kept), and remove their own file. Hosts can remove any file. Every change is audited and emits the changed webhook.

**Independent Test**: Book with one file. Replace it before start time and confirm the number is unchanged and the old content is no longer returned. Move the start time into the past and confirm adds, replaces and removes are refused.

### Tests for User Story 3

- [X] T067 [P] [US3] Unit tests `packages/features/booking-attachments/tests/services/BookingAttachmentService.change.test.ts`: replace keeps `fileNumber` and sets `replacedAt` (data-model.md `BookingAttachment.replacedAt`); the old bytes are deleted; a FAILED entry becomes READY on replace (US3 scenario 4); a non-uploader attendee is refused (FR-028); a host can remove any file (FR-027); changes are refused after start time or for CANCELLED and REJECTED bookings (Assumption 8)
- [X] T068 [P] [US3] Unit tests for the removal rule: `remove` sets `BookingAttachment.removedAt` and deletes the bytes, and the file is not listed afterwards (data-model.md `BookingAttachment.removedAt`)
- [ ] T069 [P] [US3] Unit tests `packages/features/webhooks/lib/tasker/tests/bookingAttachmentsChanged.test.ts`: the `BOOKING_ATTACHMENTS_CHANGED` payload carries `change.action` and the full READY list, and is omitted when the flag is off (contracts/webhook-attachments.md §2)
- [ ] T070 [P] [US3] Route tests `apps/web/app/api/booking-attachments/files/[fileNumber]/replace/route.test.ts` and `apps/web/app/api/booking-attachments/files/route.test.ts`: `403 CHANGES_CLOSED` after start time, `404 NOT_FOUND` for a non-owner with the same body as contract §5 (FR-028)

### Implementation for User Story 3

- [X] T071 [US3] Add `canChange(booking, actor)` to `packages/features/booking-attachments/services/BookingAttachmentAccessService.ts`: now is before `startTime` and the status is not CANCELLED or REJECTED (FR-025; Assumption 8). Pending bookings accept changes (edge case)
- [ ] T072 [US3] Add `add(bookingUid, actor, stagedId)` to `packages/features/booking-attachments/services/BookingAttachmentService.ts`. It enforces the question limit under the booking lock (FR-013, FR-025), assigns a new number, and records `source` UPLOAD or LINK (data-model.md `BookingAttachment.source`)
- [X] T073 [US3] Add `replace(fileNumber, actor, stagedId)` to `BookingAttachmentService.ts`. Keep `fileNumber`, set `replacedAt`, update name, type, `sizeBytes` and hash, delete the old content, and set `status` to READY (FR-026; data-model.md state transitions for attachment status)
- [X] T074 [US3] Add `remove(fileNumber, actor)` to `BookingAttachmentService.ts`. Attendees may remove only files whose `uploaderEmail` matches their own, using `emailAddress.ts`; hosts may remove any file. Set `removedAt` and delete the bytes (FR-025, FR-027, FR-028; data-model.md `BookingAttachment.removedAt`)
- [X] T075 [US3] Extend the `files/[fileNumber]/route.ts` created in T056 with `DELETE` (contract §7: `204`, `403 CHANGES_CLOSED`, `404 NOT_FOUND`). Put DELETE on this route, not on the `remove/route.ts` path the plan lists, so the URL matches the contract `DELETE /api/booking-attachments/files/{fileNumber}?booking=`. Record this in the plan
- [ ] T076 [US3] Create `apps/web/app/api/booking-attachments/files/[fileNumber]/replace/route.ts` with `PUT` (multipart `file`; contract §6). Return the DTO with `200`
- [ ] T077 [US3] Create `apps/web/app/api/booking-attachments/files/route.ts` with `POST ?booking=<uid>` and body `{ stagedId }`, which calls `add` (adds after booking, FR-025). Not defined in the original contract, so add a short §6a to `specs/001-booking-attachments/contracts/attachments-http-api.md` describing it
- [X] T078 [US3] Create `packages/trpc/server/routers/viewer/bookingAttachments/remove.handler.ts` (`bookingAttachments.removeAsHost`, host or organizer only, any file on the booking; FR-027). Uses `TRPCError`
- [ ] T079 [US3] Add audit actions for ADDED, REPLACED, REMOVED and REUSED with actor email and time in `packages/features/booking-audit/lib/actions/` (FR-029). Surface them in `packages/trpc/server/routers/viewer/bookings/getBookingHistory.handler.ts`
- [X] T080 [US3] Add `BOOKING_ATTACHMENTS_CHANGED` to the `WebhookTriggerEvents` enum in `packages/prisma/schema.prisma`, with a migration `packages/prisma/migrations/<timestamp>_add_booking_attachments_changed_trigger/migration.sql`. Flag for reviewer approval (research R-9). Add the same constant to `packages/features/webhooks/lib/constants.ts`
- [ ] T081 [US3] After add, replace, remove and reuse, emit `BOOKING_ATTACHMENTS_CHANGED` through the existing `webhookDelivery` task in `packages/features/tasker/tasks/index.ts`. Payload: `uid`, `eventTypeId`, `startTime`, `endTime`, `change` and the full READY list (contracts/webhook-attachments.md §2; FR-044, FR-045). Skipped when the flag is off
- [ ] T082 [US3] Update `apps/web/modules/booking-attachments/components/FilesCard.tsx`: Replace and Remove only on the attendee's own files, Replace on FAILED entries, an add control that shows the limit message, and a "changes closed" message after start time (US3 scenarios 1, 2 and 4)
- [ ] T083 [US3] Add a Remove action for any file to `apps/web/modules/booking-attachments/components/BookingFilesSection.tsx`, calling `removeAsHost` (US3 scenario 3)
- [ ] T084 [US3] Add the new strings for change controls and messages to `packages/i18n/locales/en/common.json`

**Checkpoint**: Attendees and hosts can change files up to start time, every change is audited, and the webhook fires.

---

## Phase 6: User Story 4 - Hosts attach pre-read resources to an event type (Priority: P2)

**Goal**: The event type owner uploads up to 5 resources. Each new booking receives copies as files owned by the owner. Resources never appear on a public page without a booking link.

**Independent Test**: Upload two resources to an event type. Book it. Both appear on the booking's Files card and in the first confirmation email. The public booking page does not list them.

### Tests for User Story 4

- [X] T085 [P] [US4] Unit tests `packages/features/booking-attachments/tests/services/EventTypeResourceService.test.ts`: the sixth upload is refused with `TOO_MANY` (US4 scenario 3); only the owner can upload or remove (FR-034, FR-037); positions run 1 to 5 (data-model.md `EventTypeResource.position`); the stored hash matches the content (data-model.md `EventTypeResource.sha256`)
- [X] T086 [P] [US4] Unit tests `packages/features/booking-attachments/tests/services/BookingAttachmentService.resources.test.ts`: a new booking receives one RESOURCE row per resource with `ownerUserId` set and `attendeeId` null (data-model.md `BookingAttachment.ownerUserId`, `BookingAttachment.attendeeId`); removing a resource does not change earlier bookings (Assumption 9; research R-13)
- [ ] T087 [P] [US4] Test that no public event-type or booking-page query selects `EventTypeResource` or resource content (FR-036), in `packages/features/booking-attachments/tests/visibility.test.ts`

### Implementation for User Story 4

- [X] T088 [US4] Create `packages/features/booking-attachments/services/EventTypeResourceService.ts`: `upload` (owner check, count below 5, size and extension checks, content stored through `DatabaseStorageAdapter`), `listMetadata`, `remove` (owner only; FR-037). Uses `ErrorWithCode`
- [X] T089 [US4] Add `copyResourcesToBooking(bookingId, eventTypeId)` to `BookingAttachmentService.ts`. It creates one RESOURCE row per resource with a new `fileNumber` each, `ownerUserId` set to the resource owner, `attendeeId` null, and the same `sha256` (FR-035; data-model.md `BookingAttachment.ownerUserId`, `BookingAttachment.attendeeId`)
- [ ] T090 [US4] Call `copyResourcesToBooking` from the new-booking path in `packages/features/bookings/lib/handleNewBooking` (same file as T042) after the attachments claim. Do not run it on reschedule (Assumption 9)
- [ ] T091 [US4] Create `packages/trpc/server/routers/viewer/eventTypes/resources/` with `_router.ts`, `list.handler.ts` (metadata only) and `remove.handler.ts` (owner only). Register it in the event types router. Uses `TRPCError`
- [ ] T092 [US4] Create `apps/web/app/api/booking-attachments/event-types/[eventTypeId]/resources/route.ts` with `POST` (multipart `file`). Decision: upload is a multipart route, not a tRPC procedure as contract §10 lists, because a 25 MB file does not fit a JSON procedure body. Update contract §10 to match
- [ ] T093 [US4] Create `apps/web/modules/booking-attachments/components/ResourcesTab.tsx` and register a "Resources" tab on the event type page (locate the tab list with `rg -n "tabs" apps/web/modules/event-types`). Tab is shown only when the flag is on (FR-034)
- [ ] T094 [US4] Add the new strings for the Resources tab and its messages to `packages/i18n/locales/en/common.json`

**Checkpoint**: Resources flow into new bookings and stay off the public page.

---

## Phase 7: User Story 5 - Reuse a file from an earlier booking by number (Priority: P3)

**Goal**: An attendee who uses the same email can attach a copy of an earlier file by typing its number. Every failure returns the same response.

**Independent Test**: Book with a file under `a@example.com`, note its number, then book a different event type with the same email and reuse the number. A copy with a new number appears. Using a different email, or a number that does not exist, returns the same generic error.

### Tests for User Story 5

- [X] T095 [P] [US5] Unit tests `packages/features/booking-attachments/tests/services/BookingAttachmentService.reuse.test.ts`: the email compare ignores case and surrounding spaces (FR-032; data-model.md `BookingAttachment.uploaderEmail`); a different email, a removed source, a missing number and a full question limit all return the same error (FR-033; contract §8)
- [ ] T096 [P] [US5] Route test `apps/web/app/api/booking-attachments/reuse/route.test.ts`: `201` with `source` REUSE and a new number; every failure is the same generic `404 NOT_FOUND`

### Implementation for User Story 5

- [X] T097 [US5] Add `findByUploaderEmailAndFileNumber` to `BookingAttachmentRepository.ts` (`select` only, uses the `uploaderEmail` index; data-model.md `BookingAttachment.uploaderEmail`). It works across all hosts on the instance (FR-031)
- [ ] T098 [US5] Add `reuse(newBookingUid, fileNumber)` to `BookingAttachmentService.ts`. It compares normalised emails (FR-032), copies bytes and `sha256` under a new `fileNumber`, sets `source` to REUSE (data-model.md `BookingAttachment.source`), checks the limit under the booking lock (FR-013), and emits the changed webhook and audit row (FR-029, FR-044). Every failure maps to the same error (FR-033)
- [ ] T099 [US5] Create `apps/web/app/api/booking-attachments/reuse/route.ts` with `POST` (contract §8), rate-limited
- [ ] T100 [US5] Add a reuse-by-number input to `apps/web/modules/booking-attachments/components/AttachmentsQuestionInput.tsx`. It shows the single generic error message
- [ ] T101 [US5] Add the new strings for reuse to `packages/i18n/locales/en/common.json`

**Checkpoint**: Reuse works across event types and hosts and reveals nothing about which check failed.

---

## Phase 8: User Story 6 - Seated events: each seat attaches its own files (Priority: P3)

**Goal**: Each seat has its own limit. The host sees every seat's files. A seat link shows only that seat's files plus the event type's resources.

**Independent Test**: Run a seated event with three seats, each attaching one file. The host sees three files with uploader names. Each seat link shows only its own file plus the resources.

### Tests for User Story 6

- [ ] T102 [P] [US6] Unit tests `packages/features/booking-attachments/tests/services/BookingAttachmentService.seats.test.ts`: the limit is per seat and other seats are unaffected (FR-038); the host list includes every seat (FR-039); a seat link returns only its own seat's files and the resources (FR-040). A seat id that does not belong to the booking is refused
- [ ] T103 [P] [US6] Unit test for the 200-row cap at seat scale (40 seats × 5 files), checking that `truncated` and `total` are returned (data-model.md Pagination and bounds)

### Implementation for User Story 6

- [X] T104 [US6] Make `attachStagedUploads`, `add` and `reuse` in `BookingAttachmentService.ts` seat-aware. Count per `bookingSeatId` under the booking lock and store `BookingAttachment.bookingSeatId` (FR-038; data-model.md `BookingAttachment.bookingSeatId`)
- [ ] T105 [US6] Extend `BookingAttachmentAccessService.ts` and `BookingAttachmentService.list` with a seat scope. A seat scope returns that seat's rows plus RESOURCE rows. A host scope returns all rows (FR-039, FR-040)
- [ ] T106 [US6] Pass the seat scope from the seat link page into `FilesCard.tsx` (locate the seat route with `rg -n "seat" "apps/web/app/(booking-page-wrapper)"`)
- [ ] T107 [US6] Add the seated per-seat limit message and the seat-scoped empty state to `packages/i18n/locales/en/common.json`

**Checkpoint**: Seated bookings keep each seat's files private from other seats while the host sees all of them.

---

## Phase 9: User Story 7 - Instance administrators see storage and clean up (Priority: P3)

**Goal**: An administrator sees a user's storage on the admin edit page, with metadata only, plus the instance total. The administrator can delete a file but cannot open or download it.

**Independent Test**: As an administrator, open a user with two files. The sizes and booking dates match the database. Delete one. The booking's Files card no longer lists it. No open or download action is present. A non-administrator gets refused.

### Tests for User Story 7

- [X] T108 [P] [US7] Unit tests `packages/features/booking-attachments/tests/services/BookingAttachmentAdminService.test.ts`: `userStorage` totals and pages of 50 sorted by `createdAt` descending; `instanceTotal`; `deleteFile` removes the file from its booking. No method reads content (FR-049 to FR-051; contract §11)
- [ ] T109 [P] [US7] Test in `packages/trpc/server/routers/viewer/bookingAttachments/storage.handlers.test.ts`: a non-administrator receives `FORBIDDEN` on every admin procedure (FR-052)

### Implementation for User Story 7

- [X] T110 [US7] Create `packages/features/booking-attachments/services/BookingAttachmentAdminService.ts` with `userStorage`, `instanceTotal` and `deleteFile`. Metadata only, through the repository (FR-049 to FR-051)
- [X] T111 [US7] Create `packages/trpc/server/routers/viewer/bookingAttachments/storage.handlers.ts` exposing `adminBookingAttachments.userStorage`, `instanceTotal` and `deleteFile`, behind the existing admin procedure. Register it in the router from T057. Contains no content-access procedure (contract §11)
- [ ] T112 [US7] Create `apps/web/modules/booking-attachments/components/AdminStorageSection.tsx` showing the user total, the instance total, paginated rows with number, name, size and booking date, and a Delete action only (FR-050)
- [ ] T113 [US7] Add the Storage section to `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/[id]/edit/page.tsx`. Check the admin role in `page.tsx`, not in the layout (FR-052; CLAUDE.md)
- [ ] T114 [US7] Add the new strings for the Storage section to `packages/i18n/locales/en/common.json`

**Checkpoint**: Administrators can see and delete storage, with no path to file contents.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Retention, storage configuration, flag-off behaviour, security checks and final validation. Retention is listed here because it spans every story. The plan places it in PR 7.

- [X] T115 Create `packages/features/booking-attachments/services/BookingAttachmentRetentionService.ts` applying the rules in data-model.md "Retention rules": staging rows unclaimed and past `expiresAt` (FR-012); cancelled or rejected bookings 30 days after the change (FR-047); any booking 90 days after end (FR-046). Resources are excluded. Deletes run in batches of 500 (research R-12) and each logs the file number, booking id and rule name (FR-048)
- [X] T116 [P] Unit tests `packages/features/booking-attachments/tests/services/BookingAttachmentRetentionService.test.ts`: each rule, the exclusion of resources, batching, and the log content
- [X] T117 Create `apps/web/app/api/cron/bookingAttachmentRetention/route.ts` following the existing `apps/web/app/api/cron/*` routes for authentication. Register it in `apps/web/vercel.json` `crons` as a daily job
- [ ] T118 Create `packages/features/booking-attachments/di/BookingAttachmentService.module.ts`, `di/BookingAttachmentService.container.ts` and the matching modules and containers for the other services. The feature code uses these containers, not manual `new` (`patterns-dependency-injection`)
- [ ] T119 Make `DatabaseStorageAdapter` the default in the storage DI wiring. Read the operator storage setting from config and reject unknown values. Do not implement an S3 adapter: it needs its own approval (research R-2; FR-053)
- [ ] T120 Verify flag-off behaviour (FR-054; quickstart Scenario K): every attachment route returns the generic `404`; no question, Files card, paperclip, email section, calendar text or webhook field appears. Add a test in `packages/features/booking-attachments/tests/flagOff.test.ts`
- [ ] T121 Security check: verify on a served file that `Content-Security-Policy: sandbox` and `X-Content-Type-Options: nosniff` are set, and that an SVG or HTML upload cannot run script in the app origin (FR-011; Assumption 3). Confirm no `credential.key` appears in any new query or response
- [ ] T122 [P] Audit new UI strings: every user-facing string is in `packages/i18n/locales/en/common.json` and none is hard-coded in components
- [ ] T123 Run `yarn type-check:ci --force`, `yarn biome check --write .` and `TZ=UTC yarn vitest run packages/features/booking-attachments packages/lib/dto packages/features/webhooks`. Confirm roughly 80% coverage on new code (`testing-coverage-requirements`). Compare type errors against main if any appear (`ci-type-check-first`)
- [ ] T124 Run the quickstart scenarios A to K for each merged PR's scope and record the results in the PR descriptions
- [ ] T125 Confirm each PR stays under 500 changed lines and 10 code files, or state the reason in its description (CLAUDE.md PR size; plan Constitution Check). Open every PR as a draft and use a conventional-commit title

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks every user story
- **User Stories (Phases 3 to 9)**: All depend on Foundational. Recommended order is P1 (US1, US2), then P2 (US3, US4), then P3 (US5, US6, US7)
- **Polish (Final Phase)**: Retention (T115 to T117) can start once US1 is in. Other tasks depend on the stories they verify

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No story dependency
- **US2 (P1)**: Starts after Foundational. Its Files card reads what US1 writes, so run its integration checks after US1
- **US3 (P2)**: Depends on US1 (add flow reuses staging) and US2 (access and card)
- **US4 (P2)**: Starts after Foundational. Its copy step is in the same booking path as US1's claim step, so merge after US1's T042
- **US5 (P3)**: Depends on US1 and US2 (spec: "It depends on User Stories 1 and 2")
- **US6 (P3)**: Depends on US1 and US2
- **US7 (P3)**: Depends on US2 (metadata list) and US3 (delete path)

### Within Each User Story

- Tests come first and must fail before implementation
- Repositories and services before routes
- Routes and tRPC before UI
- Story complete before the next priority

### Parallel Opportunities

- Setup: T002 and T003 in parallel
- Foundational: T008 to T013 in parallel after T007; T017 in parallel with T014 to T016
- Tests within each story can run in parallel with each other
- US1 and US4 services can be built in parallel by different developers once Foundational is done
- US5, US6 and US7 are independent of one another once US1 and US2 are merged

---

## Parallel Example: User Story 1

```bash
# Launch the US1 tests together:
Task: "T024 Unit tests for BookingAttachmentStagingService"
Task: "T025 Unit tests for providerLinks"
Task: "T026 Unit tests for BookingAttachmentLinkImportService"
Task: "T029 Route tests for staged and links routes"

# Then the independent pure pieces:
Task: "T032 providerLinks.ts"
Task: "T033 BookingAttachmentStagingService.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 and 2)

1. Complete Phase 1 and Phase 2
2. Complete Phase 3 (US1): attendees attach files and links
3. Complete Phase 4 (US2): one shared Files card and secured access
4. **STOP and VALIDATE** with quickstart Scenarios A to D
5. Ship behind the `booking-attachments` flag, off by default

Both P1 stories are needed for the MVP. Without US2, attendee files cannot be seen by the host.

### Incremental Delivery

1. Foundation (Phases 1 and 2): no visible change, flag off
2. US1 and US2: beta-ready core
3. US3 (changes and webhook changed event): corrections and integrations
4. US4 (resources): event-type-level files
5. US5, US6 and US7: reuse, seats and admin storage
6. Polish: retention is required before beta, since it is the data-deletion obligation

### Delivery Mapping to Plan PRs

| Plan PR | Tasks |
|---------|-------|
| PR 1 data foundation | T001 to T023 (T004 to T007 need schema approval) |
| PR 2 staged uploads | T024, T029 (staged part), T033, T039, T040, T043, T044 (upload part) |
| PR 3 link import | T025, T026, T032, T034 to T036, T041 |
| PR 4 booking integration and Files card | T030, T031, T037, T038, T042, T045, T046, T047 to T066 |
| PR 5 changes and audit | T067 to T084 (T080 needs schema approval) |
| PR 6 resources, seats and reuse | T085 to T107 |
| PR 7 administration and retention | T108 to T119 and T115 to T117 |
| Verification | T120 to T125 |

Stories span PRs because the plan splits by layer. Keep the flag off until PR 6 is merged. Each PR must stay under the size limits.

---

## Notes

- `[P]` tasks touch different files and have no dependency on incomplete tasks
- `[Story]` labels map each task to a spec user story for traceability
- Each user story is independently testable at its checkpoint
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate the story independently

### Decisions Taken While Generating These Tasks

Nobody was available to answer, so these were decided here and should be confirmed in review:

1. **Test tasks included.** The spec does not ask for TDD, but the plan requires unit and integration tests per PR, and the repository's coverage rule applies. They are marked per story.
2. **Retention placed in Polish, not in US7.** Retention covers every story and staging expiry. The plan still assigns it to PR 7.
3. **Link rows are attached when their import settles, not at confirmation.** Confirmation claims all staging rows. Upload rows attach immediately. A link row attaches when its import finishes (T038). The email wait (T042) covers the gap.
4. **DELETE for attachment removal lives on `files/[fileNumber]/route.ts`** (T075), not on the `remove/` path the plan lists, so the URL matches the contract.
5. **Add-after-booking route added** (T077): `POST /api/booking-attachments/files?booking=`. The contract did not cover it, so §6a is added there.
6. **Resource upload is a multipart route** (T092), not a tRPC procedure as contract §10 lists. Reason: a 25 MB file does not fit a JSON procedure body. Contract §10 is updated to match.
7. **Resource removal affects future bookings only** (T086, T088). This follows Assumption 9 and research R-13, which resolve the conflict with US4 scenario 4 in favour of Assumption 9. Confirm before beta.
8. **Feature flag gates every surface**, including the paperclip, emails, calendar text, webhook fields and routes (T120).
