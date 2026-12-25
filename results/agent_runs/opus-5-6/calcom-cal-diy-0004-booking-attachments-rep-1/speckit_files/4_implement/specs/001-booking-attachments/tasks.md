---

description: "Task list for Booking Attachments"
---

# Tasks: Booking Attachments

**Input**: Design documents from `/specs/001-booking-attachments/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The spec requires access, hostile-file and hostile-link test sets (SC-004, SC-006, SC-007), and the plan requires tests and 80% coverage in every PR.

**Organization**: Grouped by user story, in the spec's priority order. Headings such as "PR 13" refer to the [Delivery table](./plan.md#delivery) in plan.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with its neighbours once any tasks it depends on are done, as it touches different files
- **[Story]**: The user story the task belongs to
- "Per data-model.md `Entity.field`" means that field's definition there is binding. It isn't repeated here

## Path shorthand

| Shorthand | Path |
|---|---|
| `BA/` | `packages/features/booking-attachments/` |
| `API/` | `apps/web/app/api/booking-files/` |
| `WEB/` | `apps/web/modules/booking-attachments/` |

## Rules for every task

- Prisma only in repositories, with `select` and never `include`. Services receive repositories through DI and throw `ErrorWithCode`. No `as any`.
- Each new service or repository gets its own `BA/di/<Name>.module.ts`, plus a `.container.ts` where other code calls it. Create these in the same task.
- Unit tests sit beside the source as `*.test.ts`. Tests that need the database are `*.integration-test.ts`.
- Write a group's tests first and see them fail.
- Never log a pasted link, upload reference, seat reference, code or remote response text.
- UI text uses `t()`, with keys from that story's translation task.
- Keep each PR under 500 lines and 10 code files, in draft. Run the type check, Biome and relevant tests before pushing.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Approvals, the empty slice and operator settings

- [ ] T001 Get maintainer approval for the schema changes, multi-package changes and E2E runs, and ask the PM which payment provider Brightline uses (research §13). Record the answers under "Needs attention before or during the build" in `specs/001-booking-attachments/plan.md`. **An agent must not approve this itself.** T009 and later tasks that touch shared packages wait for it
- [X] T002 Create `BA/di/tokens.ts` with service and module tokens for every repository and service named in this file, and merge it into `packages/features/di/tokens.ts`
- [X] T003 [P] Create `BA/lib/constants.ts` with the fixed limits from the spec and contracts: 4 MiB part size, file and resource maximums, 24-hour staging, 90-day and 30-day retention, import and email deadlines, redirect limit, and the rate limits in `contracts/http-api.md` ("Limits")
- [X] T004 [P] Document the `BOOKING_FILES_*` settings from `contracts/operator-settings.md` in `.env.example`, type them in `packages/types/environment.d.ts` and list them in `turbo.json`
- [X] T005 Create `BA/lib/config.ts` and `BA/lib/config.test.ts`: parse the settings with Zod and apply defaults. With invalid settings, refuse uploads and imports and log only the variable name (depends on T004)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Seat link fix, schema, storage, limits, access and audit, used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Seat reference exposure (PR 1, useful alone)

- [X] T006 [P] Write tests in `packages/features/bookings/lib/getUserBooking.integration-test.ts` and `packages/trpc/server/routers/viewer/bookings/get.handler.test.ts` (extend if present): a seat holder receives only their own `referenceUid`, a bare booking link receives none, and a host receives all
- [X] T007 Return only the viewer's own seat reference on the booking page. Change `packages/features/bookings/lib/getUserBooking.ts`, `packages/features/bookings/lib/getBookingInfo.ts` and `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx`, and keep the seat check in `apps/web/modules/bookings/views/bookings-single-view.tsx` working. `apps/api/v2/src/platform/bookings/2024-04-15/controllers/bookings.controller.ts` also calls `getBookingInfo`: keep its response shape, and note in the PR if it exposes seat references (research §11)
- [X] T008 [P] Reduce `seatsReferences` to the viewer's own seat for non-hosts in `packages/trpc/server/routers/viewer/bookings/get.handler.ts`. Check that cancel and reschedule still work in `apps/web/components/booking/actions/bookingActions.ts`

### Schema (PRs 2 and 3)

- [X] T009 Add the file tables and their enums to `packages/prisma/schema.prisma`, with a migration in `packages/prisma/migrations/`. Add the `BookingAttachment` indexes listed in data-model.md, including `lower(uploaderEmail)`. Follow these data-model.md fields exactly (depends on T001):
  - data-model.md `StoredFile.id`, `StoredFile.backend`, `StoredFile.size`, `StoredFile.sha256`, `StoredFile.completedAt`, `StoredFile.deletingAt`, `StoredFile.createdAt`
  - data-model.md `StoredFileChunk.storedFileId`, `StoredFileChunk.index`, `StoredFileChunk.size`, `StoredFileChunk.data`
  - data-model.md `StagedUpload.id`, `StagedUpload.referenceHash`, `StagedUpload.eventTypeId`, `StagedUpload.storedFileId`, `StagedUpload.name`, `StagedUpload.extension`, `StagedUpload.declaredType`, `StagedUpload.purpose`, `StagedUpload.claimKey`, `StagedUpload.expiresAt`
  - data-model.md `BookingAttachment.id`, `BookingAttachment.bookingId`, `BookingAttachment.eventTypeId`, `BookingAttachment.seatReferenceUid`, `BookingAttachment.origin`, `BookingAttachment.status`, `BookingAttachment.failureReason`, `BookingAttachment.failureHttpStatus`, `BookingAttachment.name`, `BookingAttachment.extension`, `BookingAttachment.declaredType`, `BookingAttachment.size`, `BookingAttachment.storedFileId`, `BookingAttachment.uploaderName`, `BookingAttachment.uploaderEmail`, `BookingAttachment.linkEncrypted`, `BookingAttachment.linkHost`, `BookingAttachment.importToken`, `BookingAttachment.cancelledAt`, `BookingAttachment.createdAt`, `BookingAttachment.updatedAt`
  - data-model.md `EventTypeResource.id`, `EventTypeResource.eventTypeId`, `EventTypeResource.storedFileId`, `EventTypeResource.name`, `EventTypeResource.extension`, `EventTypeResource.declaredType`, `EventTypeResource.size`, `EventTypeResource.position`, `EventTypeResource.createdById`, `EventTypeResource.createdAt`
- [X] T010 Add the remaining tables and columns to `packages/prisma/schema.prisma`, with a second migration in `packages/prisma/migrations/`. Include the partial unique index for calendar refresh jobs. Follow these data-model.md fields exactly (depends on T009):
  - data-model.md `BookingAttachmentJob.id`, `BookingAttachmentJob.kind`, `BookingAttachmentJob.bookingId`, `BookingAttachmentJob.attachmentId`, `BookingAttachmentJob.importToken`, `BookingAttachmentJob.payload`, `BookingAttachmentJob.runAt`, `BookingAttachmentJob.leaseUntil`, `BookingAttachmentJob.attempts`, `BookingAttachmentJob.doneAt`
  - data-model.md `BookingAttachmentSeatAlias.oldReferenceUid`, `BookingAttachmentSeatAlias.seatId`, `BookingAttachmentResourceAlias.oldAttachmentId`, `BookingAttachmentResourceAlias.attachmentId`
  - data-model.md `BookingAttachmentVerification.id`, `BookingAttachmentVerification.bookingId`, `BookingAttachmentVerification.seatReferenceUid`, `BookingAttachmentVerification.email`, `BookingAttachmentVerification.codeHash`, `BookingAttachmentVerification.codeExpiresAt`, `BookingAttachmentVerification.attempts`, `BookingAttachmentVerification.usedAt`, `BookingAttachmentVerification.sessionHash`, `BookingAttachmentVerification.sessionExpiresAt`
  - data-model.md `BookingFileRateLimit.key`, `BookingFileRateLimit.windowStart`, `BookingFileRateLimit.count`
  - data-model.md `BookingFileMetricEvent.id`, `BookingFileMetricEvent.type`, `BookingFileMetricEvent.host`, `BookingFileMetricEvent.outcome`, `BookingFileMetricEvent.durationMs`, `BookingFileMetricEvent.createdAt`
  - data-model.md `Booking.awaitingPayment`, `BookingSeat.awaitingPayment`, `BookingSeat.cancelledAt`, `Payment.seatReferenceUid`
- [X] T011 Add the enum values in data-model.md ("Changes to existing tables") for `WebhookTriggerEvents` and `BookingAuditAction` to `packages/prisma/schema.prisma`, in their own migration. In a separate migration, seed the disabled `booking-attachments` row in `Feature`, following `agents/rules/data-prisma-feature-flags.md`. Then run `yarn prisma generate` (depends on T010)
- [X] T012 Add `"booking-attachments"` to `AppFlags` in `packages/features/flags/config.ts` (and any mock that lists every flag), and create `BA/services/BookingAttachmentFeatureService.ts` with tests. It is on for an event type if enabled globally, for its team, or for its owner (research §24; depends on T011)

### Types, names and DTOs (PR 4)

- [X] T013 [P] Create `BA/lib/acceptedTypes.ts` and `BA/lib/acceptedTypes.test.ts`: the FR-004 extensions, served type and open/download choice per extension, and the declared-type disagreement rule from `contracts/http-api.md`. The rule covers missing and `application/octet-stream` types and the common browser variants
- [X] T014 [P] Create `BA/lib/fileName.ts` and `BA/lib/fileName.test.ts`: clean names per data-model.md `BookingAttachment.name`, derive data-model.md `BookingAttachment.extension`, and build an ASCII name plus `filename*` for `Content-Disposition`. Test paths, control characters, right-to-left overrides, quotes and very long names
- [X] T015 [P] Create `packages/lib/dto/BookingAttachmentDto.ts` with Zod schemas for the four DTOs in data-model.md ("Read models"), using string unions instead of Prisma enums

### Content storage (PRs 5 and 6)

- [X] T016 Create `BA/repositories/PrismaStoredFileRepository.ts` for file and chunk rows: create, append while incomplete, complete, lock for a new reference (`FOR SHARE`), find unreferenced, mark deleting, delete. Rules are in data-model.md `StoredFile.completedAt`, `StoredFile.deletingAt` and `StoredFileChunk.size` (depends on T009)
- [X] T017 Create `BA/storage/FileChunkStore.ts` (interface) and `BA/storage/DbChunkStore.ts`, which uses T016
- [X] T018 Create `BA/services/StoredFileService.ts` and `BA/services/StoredFileService.integration-test.ts`: write a stream in chunks while counting bytes and hashing, stop at the size limit, read as a stream one chunk at a time, and delete content once unreferenced. Choose the store from data-model.md `StoredFile.backend` when reading, and from the operator setting when creating (depends on T017, T005)
- [X] T019 [P] Create `BA/storage/awsSignature.ts` and `BA/storage/awsSignature.test.ts`: Signature V4 with `node:crypto`, tested with AWS's published vectors
- [X] T020 Create `BA/storage/S3ChunkStore.ts` and `BA/storage/S3ChunkStore.test.ts`: `PUT`, `GET` and `DELETE` with `fetch`, path-style addresses when an endpoint is set, and no credentials in errors. Register it in T018 (depends on T019, T018)

### Rate limits, access and audit (PRs 7, 8 and 20)

- [X] T021 [P] Create `BA/repositories/PrismaBookingFileRateLimitRepository.ts` (atomic upsert), `BA/services/BookingFileRateLimitService.ts` and `BA/services/BookingFileRateLimitService.integration-test.ts`: a sliding window over data-model.md `BookingFileRateLimit.key`, `BookingFileRateLimit.windowStart` and `BookingFileRateLimit.count`. Use the limits in T003, store source addresses as keyed hashes, and return a retry time. It must work without `UNKEY_ROOT_KEY` (depends on T010)
- [X] T022 Create `BA/repositories/PrismaBookingAttachmentRepository.ts` with lookups by number, booking and seat, and count with a row lock. Methods accept a transaction client (depends on T009)
- [X] T023 [P] Create `BA/repositories/PrismaBookingAttachmentAliasRepository.ts` for data-model.md `BookingAttachmentSeatAlias.oldReferenceUid`, `BookingAttachmentSeatAlias.seatId`, `BookingAttachmentResourceAlias.oldAttachmentId` and `BookingAttachmentResourceAlias.attachmentId` (depends on T010)
- [X] T024 Write `BA/services/BookingAttachmentAccessService.test.ts` as one table: every FR-012 role against see, open, add, replace, remove, retry and reuse. Add rows for started, cancelled and rejected bookings, unconfirmed resources, impersonation, a host who also holds a seat, expired files, feature off, and a seat's file after the event type stops being seated
- [X] T025 Create `BA/services/BookingAttachmentAccessService.ts`: turn a booking link, seat link or session into a host, link holder, seat holder or no grant, following research §10 and the "Confirmed", "Expiry" and "Rules enforced by services" sections of data-model.md. It follows `Booking.fromReschedule` for old booking links and the aliases for old seat links. Every denial gives the same `not_found` result (depends on T024, T022, T023, T012)
- [X] T026 [P] Add `AttachmentAddedAuditActionService.ts`, `AttachmentReplacedAuditActionService.ts`, `AttachmentRemovedAuditActionService.ts` and `AttachmentReusedAuditActionService.ts`, with tests, in `packages/features/booking-audit/lib/actions/`. They record file number and origin, never the name. Register them in `packages/features/booking-audit/lib/service/BookingAuditActionServiceRegistry.ts` and `packages/features/booking-audit/lib/repository/IBookingAuditRepository.ts` (depends on T011)
- [X] T027 Create `BA/services/BookingAttachmentAuditService.ts` and `BA/services/BookingAttachmentAuditService.integration-test.ts`: write directly through the audit repositories inside the caller's transaction, so records are kept without an organization or the audit flag (research §23). Link holders are recorded as such, with the email marked unverified unless proven (depends on T026)
- [X] T028 [P] Show the four actions in `apps/web/modules/booking-audit/components/BookingHistory.tsx`, with strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: Foundation ready. Nothing is visible to users yet

---

## Phase 3: User Story 1 - Attach files from a device while booking (Priority: P1) 🎯 MVP

**Goal**: A host adds an Attachments question, an attendee uploads files while booking, and the host can open them

**Independent Test**: Add the question to an event type, book with two files while signed out, then open `/api/booking-files/F-<n>` for both as the host and compare checksums ([quickstart](./quickstart.md) scenario 1)

### Tests for User Story 1

- [X] T029 [P] [US1] Write route tests in `API/staged/route.test.ts` from `contracts/http-api.md` ("Staged uploads"): offsets, completion, oversize while receiving, unaccepted type, event type without the question, feature off, rate limit, and a purpose mismatch
- [X] T030 [P] [US1] Write `BA/services/BookingAttachmentClaimService.integration-test.ts`: parallel double claim, rollback leaves uploads claimable, reference from another event type, expired or incomplete upload, too many files, and one claim key across a series
- [X] T031 [P] [US1] Write `API/[file]/route.test.ts`: exact headers per type, byte-for-byte content for each accepted type (SC-004), the hostile file set (SC-007), identical 404s for "no access" and "no such file", the sign-in redirect, and refusal while impersonating

### Staged uploads (PR 9)

- [X] T032 [US1] Create `BA/repositories/PrismaStagedUploadRepository.ts`: create, find by hash, conditional claim, delete, and find expired. Fields are data-model.md `StagedUpload.referenceHash`, `StagedUpload.claimKey`, `StagedUpload.purpose` and `StagedUpload.expiresAt`
- [X] T033 [US1] Create `BA/services/StagedUploadService.ts`: start, append at an exact offset, complete and discard. Validate name and type before storing. Check the event type's question and the feature flag, and count each upload once against both limits (depends on T032, T018, T021, T012)
- [X] T034 [US1] Create `API/staged/route.ts` with `POST`, `PATCH` and `DELETE`, streaming the raw body and never using `req.formData()`. Add the shared error response helper `API/_lib/errorResponse.ts`. Confirm `/api/booking-files` stays out of the `apps/web/proxy.ts` matcher (depends on T033, T029)

### Question type and settings (PR 10)

- [X] T035 [US1] Add the question, upload and error strings to `packages/i18n/locales/en/common.json`
- [X] T036 [US1] Add the `attachments` field type and its `{ maxFiles, allowLinks }` settings to `packages/prisma/zod-utils.ts`, per data-model.md `EventType.bookingFields` and the limits in `contracts/booking-submission.md`
- [X] T037 [US1] Register the type in `packages/features/form-builder/fieldTypes.ts`, `packages/features/form-builder/propsTypes.ts` and `packages/features/form-builder/schema.ts`. Its response schema accepts only the two `Entry` shapes (depends on T036)
- [X] T038 [US1] Add the settings to `apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx`. Offer the type only when the feature is on, only once per event type and never on platform atoms. Keep "Allow links" hidden and saved as off until T118 (depends on T037, T035)
- [X] T039 [US1] Refuse a second Attachments question when saving, in `ensureUniqueBookingFields` in `packages/trpc/server/routers/viewer/eventTypes/util.ts`, with a test beside it (depends on T037)
- [X] T040 [US1] Remove the question from the public event when the feature is off, in `packages/features/eventtypes/lib/getPublicEvent.ts`. Don't show or enforce it on reschedule, in `packages/features/bookings/lib/getBookingResponsesSchema.ts` (depends on T037)
- [X] T041 [P] [US1] Test that API v2 returns the question as its existing `unknown` type, and fix the mapping only if needed, in `apps/api/v2/src/platform/event-types/event-types_2024_06_14/transformers/internal-to-api/booking-fields.ts` (depends on T036)

### Upload field on the booking form (PR 11)

- [X] T042 [P] [US1] Create `WEB/hooks/useStagedUpload.ts` and `WEB/hooks/useStagedUpload.test.ts`: send 4 MiB parts, report progress, cancel and discard
- [X] T043 [US1] Create `WEB/components/AttachmentsField.tsx` and `WEB/components/AttachmentsField.test.tsx`: pick files, progress, remove, and errors naming the limit or accepted types. It must be usable by keyboard and screen reader (depends on T042, T035)
- [X] T044 [US1] Render the field from `apps/web/modules/form-builder/components/Components.tsx`, and make Confirm wait for running uploads in `apps/web/modules/bookings/components/BookEventForm/BookEventForm.tsx` (depends on T043, T037)

### Extraction and validation (PR 12)

- [X] T045 [US1] Add a server-only `attachmentsSupported` flag to `CreateBookingMeta` in `packages/features/bookings/lib/dto/types.d.ts`. Set it in `apps/web/pages/api/book/event.ts` and `apps/web/pages/api/book/recurring-event.ts`, never from the request body (research §9)
- [X] T046 [US1] Create `BA/lib/extractEntries.ts` and `BA/lib/extractEntries.test.ts`: take the answer out of `responses` and return typed entries. Enforce required, maximum and "Allow links", refuse entries from unsupported channels or on reschedule, and refuse link entries until T115 (depends on T036)
- [X] T047 [US1] Call it at the very start of `packages/features/bookings/lib/service/RegularBookingService.ts`, before any logging, analytics or calendar event building. Test that no reference reaches `Booking.responses`, logs, webhooks or emails (depends on T046, T045)

### Claim in the booking transaction (PRs 13 and 15)

- [X] T048 [US1] Create `BA/services/BookingAttachmentClaimService.ts`: inside a given transaction, claim every upload or throw, create `READY` rows with numbers, and set data-model.md `BookingAttachment.origin`, `BookingAttachment.status`, `BookingAttachment.storedFileId`, `BookingAttachment.uploaderName` and `BookingAttachment.uploaderEmail`. Refuse entries on seated event types until T078 (depends on T030, T032, T022, T027)
- [X] T049 [US1] Pass the entries to `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and claim them inside its transaction. A claim error becomes a message on the question, and early returns leave uploads unused (depends on T048, T047)
- [X] T050 [US1] In `packages/features/bookings/lib/service/RecurringBookingService.ts`, extract entries once, forward `attachmentsSupported`, generate one server-side claim key for the series, and delete the claimed staged rows afterwards. Test that each occurrence gets its own entries (depends on T049)

### Open and download (PR 16)

- [X] T051 [US1] Create `BA/services/BookingAttachmentService.ts` with `open`: resolve the grant, refuse files that aren't ready or have expired, and return a content stream with its type and disposition (depends on T025, T018, T013, T014)
- [X] T052 [US1] Create `API/[file]/route.ts` with `GET`, and the shared `API/_lib/fileResponse.ts` that sets every header in `contracts/http-api.md` ("One file"). Add a more specific `Referrer-Policy: no-referrer` rule after the site-wide one in `apps/web/next.config.ts` (depends on T051, T031)

### Retention (PR 23)

Built here because staged uploads need deleting from the first release.

- [X] T053 [US1] Write `BA/services/BookingAttachmentRetentionService.integration-test.ts`: expired staged uploads, both retention periods, moved bookings, deleted booking, event type, user and seat, shared content still in use, unfinished content under 1 hour old, a sweep during a new reference, and an S3 delete failure that is retried
- [X] T054 [US1] Create `BA/services/BookingAttachmentRetentionService.ts`: the four steps in research §22, in batches, except codes (T127) and metrics (T151), using data-model.md `BookingAttachment.cancelledAt`, `StagedUpload.expiresAt` and `StoredFile.deletingAt`. It keeps working with the feature off (depends on T053, T020)
- [X] T055 [US1] Create `apps/web/app/api/cron/booking-files/route.ts` and `apps/web/app/api/cron/booking-files/route.test.ts`: check the cron secret, run the sweep hourly and return counts only. Schedule it every minute in `apps/web/vercel.json`, and start an overdue sweep from file requests (depends on T054)

**Checkpoint**: Uploads work on non-seated bookings, and hosts can open files by address

---

## Phase 4: User Story 2 - Host reviews a booking's files (Priority: P1)

**Goal**: Hosts see which bookings have files, open or download them, and remove them

**Independent Test**: With files on a booking, sign in as organizer, participating co-host, non-participating host and unrelated user, and check the list, open and remove for each (quickstart scenario 2)

### Tests for User Story 2

- [X] T056 [P] [US2] Write `packages/trpc/server/routers/viewer/bookings/attachments/attachments.test.ts`: `list` and `remove` for each role, `NOT_FOUND` for everyone else, withheld resources listed for hosts, and no URLs while impersonating
- [X] T057 [P] [US2] Write `BA/services/BookingAttachmentService.integration-test.ts`: removal deletes unreferenced bytes, keeps shared bytes and writes an audit record

### Implementation for User Story 2 (PR 19)

- [X] T058 [US2] Add the host file list strings to `packages/i18n/locales/en/common.json`
- [X] T059 [US2] Add `listForHost` and `removeAsHost` to `BA/services/BookingAttachmentService.ts`, returning `BookingAttachmentDto` and respecting the hidden organizer email. Removal and its audit record share one transaction, and bytes are deleted after commit (depends on T057)
- [X] T060 [US2] Create `packages/trpc/server/routers/viewer/bookings/attachments/` with `_router.ts`, `list.schema.ts`, `list.handler.ts`, `remove.schema.ts` and `remove.handler.ts`. Register it in `packages/trpc/server/routers/viewer/bookings/_router.tsx`. Use `authedProcedure`, not `bookingsProcedure` (depends on T059, T056)
- [X] T061 [P] [US2] Add `attachmentCount` to `packages/trpc/server/routers/viewer/bookings/get.handler.ts` with one grouped query, `null` for anyone who isn't a host of that booking. Add a test for each role (depends on T022)
- [X] T062 [US2] Show the paperclip and count in `apps/web/components/booking/BookingListItem.tsx` and `apps/web/modules/bookings/hooks/useBookingListColumns.tsx` (depends on T061, T058)
- [X] T063 [US2] Create `WEB/components/HostFilesList.tsx` and `WEB/components/HostFilesList.test.tsx` with Open, Download and a confirmed Remove. Show it in `apps/web/modules/bookings/components/BookingDetailsSheet.tsx` (depends on T060, T058)

**Checkpoint**: Hosts can find, read and remove files from the app

---

## Phase 5: User Story 3 - Review and change files after booking (Priority: P1)

**Goal**: A booking link holder sees the Files card and can add, replace and remove files until the start time. Files follow a rescheduled booking

**Independent Test**: Open a booking link signed out, then add, replace and remove a file. Repeat after the start time (quickstart scenario 3)

### Tests for User Story 3

- [X] T064 [P] [US3] Write `API/route.test.ts`, and extend `API/[file]/route.test.ts`, for list, add, `PUT` and `DELETE`: session ignored on changes, `changes_closed` only for callers with access, `file_required`, `limit_reached`, resources refused, and identical 404s
- [X] T065 [P] [US3] Write `BA/services/BookingAttachmentService.changes.integration-test.ts`: parallel adds hold the limit, replace keeps the number and removes the old bytes, and all entries are added or none
- [X] T066 [P] [US3] Write `BA/services/BookingAttachmentMove.integration-test.ts` for a non-seated reschedule: same numbers, old link still opens, and data-model.md `BookingAttachment.cancelledAt` cleared

### Implementation for User Story 3 (PRs 17, 18 and 21)

- [X] T067 [US3] Add the Files card strings to `packages/i18n/locales/en/common.json`
- [X] T068 [US3] Add `list`, `add`, `replace` and `remove` for link holders to `BA/services/BookingAttachmentService.ts`. Lock the booking row before counting, attribute files to the booker (FR-022), and write audit records (depends on T065, T048)
- [X] T069 [US3] Create `API/route.ts` with `GET` (files, permissions, limits) and `POST` (depends on T068, T064)
- [X] T070 [US3] Add `PUT` and `DELETE` to `API/[file]/route.ts` (depends on T068, T064)
- [X] T071 [P] [US3] Create `WEB/hooks/useBookingFiles.ts`: list, add, replace, remove, and poll while anything is `PENDING`
- [X] T072 [US3] Create `WEB/components/FilesCard.tsx` and `WEB/components/FilesCard.test.tsx`: name, size, number, uploader and status, change controls driven by `permissions`, and a read-only state (depends on T071, T042, T067)
- [X] T073 [US3] Show the card on the booking page in `apps/web/modules/bookings/views/bookings-single-view.tsx`, only when the feature is on. Pass the booking or seat link from the page URL (depends on T072, T069, T070)
- [X] T074 [US3] Add `moveToBooking` to `BA/services/BookingAttachmentClaimService.ts`, and call it in the transaction in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` for non-seated reschedules (research §14; depends on T066)

**Checkpoint**: Attendees manage their files, and reschedules keep them

---

## Phase 6: User Story 4 - Private files on seated events (Priority: P1)

**Goal**: Files belong to a seat. Hosts see all of them, and seat holders see only their own

**Independent Test**: Book two seats with files, then try to reach seat 2's file from seat 1's link, from the bare booking link and as the host (quickstart scenario 2)

### Tests for User Story 4

- [X] T075 [P] [US4] Write `BA/services/BookingAttachmentSeats.integration-test.ts`: first and joining seats, limit per seat, seat 1's list and page data searched for any trace of seat 2, bare link refused, and host sees all with senders
- [X] T076 [P] [US4] Write `BA/services/BookingAttachmentSeatMove.integration-test.ts` with each seated path in research §14: seat to a new session, seat to an existing one, host moves or combines sessions, duplicate seats, and old links

### Seat claims (PR 14)

- [X] T077 [US4] In its own PR, move the first `bookingSeat.create` from `packages/features/bookings/lib/service/RegularBookingService.ts` into the transaction in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, without changing behaviour. Run the existing seat and payment suites before and after
- [X] T078 [US4] Set data-model.md `BookingAttachment.seatReferenceUid` when claiming, in `BA/services/BookingAttachmentClaimService.ts` and `packages/features/bookings/lib/handleNewBooking/createBooking.ts`. Remove the seated refusal from T048 (depends on T077, T075)
- [X] T079 [US4] Claim files in the `addSeatToBooking` transaction in `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`, passing entries through `packages/features/bookings/lib/handleSeats/handleSeats.ts` and `packages/features/bookings/lib/handleSeats/types.d.ts` (depends on T078)
- [X] T080 [US4] Make link holder operations in `BA/services/BookingAttachmentService.ts` work per seat: lock and count on the seat row, and attribute files to the seat's attendee (depends on T078)
- [X] T081 [P] [US4] Show who sent each file, grouped by attendee, in `WEB/components/HostFilesList.tsx`

### Seat moves and cancellation (PR 22)

- [X] T082 [US4] Move only that seat's files and keep its reference, in `packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts` and, for a new session, `packages/features/bookings/lib/handleNewBooking/createBooking.ts` (depends on T076, T078)
- [X] T083 [US4] Move files in `packages/features/bookings/lib/handleSeats/reschedule/owner/moveSeatedBookingToNewTimeSlot.ts` and `packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts`. Record a data-model.md `BookingAttachmentSeatAlias.oldReferenceUid` for each deleted duplicate seat, without merging its files (depends on T076, T023)
- [X] T084 [US4] Set data-model.md `BookingSeat.cancelledAt` when the holder cancels the last seat, in `packages/features/bookings/lib/handleCancelBooking.ts`. Test that the seat link loses access and hosts keep the files for 30 days, for this case and for `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts`

**Checkpoint**: All P1 stories work. Seated events are safe to enable in test environments

---

## Phase 7: User Story 5 - Deliver pre-read resources (Priority: P2)

**Goal**: Hosts add up to five resources to an event type, and confirmed attendees receive them on the booking and by email

**Independent Test**: Add a workbook to a paid event type, book, and check the Files card and emails before and after payment (quickstart scenario 5)

### Tests for User Story 5

- [X] T085 [P] [US5] Write `BA/services/EventTypeResourceService.integration-test.ts`: edit permission, five-resource limit under parallel adds, managed children read the parent, duplicated event types, and booking uploads refused as resources and the reverse
- [X] T086 [P] [US5] Write `BA/services/BookingAttachmentRelease.integration-test.ts`: free, paid, requires confirmation, both, an unpaid booking accepted by the host, and a paid seat joining an accepted session. Also test that public event data holds no resource names

### Resource operations (PRs 25 and 26)

- [X] T087 [US5] Add the resource and email file list strings to `packages/i18n/locales/en/common.json`
- [X] T088 [US5] Create `BA/repositories/PrismaEventTypeResourceRepository.ts`, enforcing the limit in data-model.md `EventTypeResource.eventTypeId` under its lock and keeping data-model.md `EventTypeResource.position` in order
- [X] T089 [US5] Create `BA/services/EventTypeResourceService.ts`: list, add from a `RESOURCE` upload, remove, open and copy to a duplicate (depends on T088, T085)
- [X] T090 [US5] Accept `X-Upload-Purpose: resource` in `API/staged/route.ts` and `BA/services/StagedUploadService.ts`, for signed-in users who may edit the event type
- [X] T091 [US5] Create `packages/trpc/server/routers/viewer/eventTypes/resources/` with a router, schemas and handlers for `list`, `add` and `remove`. Use the `eventOwnerProcedure` rule and register it in `packages/trpc/server/routers/viewer/eventTypes/_router.ts` (depends on T089)
- [X] T092 [P] [US5] Create `API/resources/[id]/route.ts` with the same edit check and `API/_lib/fileResponse.ts` headers (depends on T089)
- [X] T093 [P] [US5] Reference the original's resources when duplicating, in `packages/trpc/server/routers/viewer/eventTypes/heavy/duplicate.handler.ts` (depends on T089)
- [X] T094 [US5] Create `apps/web/modules/event-types/components/tabs/resources/EventResourcesTab.tsx` with a test. Add it to `apps/web/modules/event-types/components/EventTypeWebWrapper.tsx` and `packages/platform/atoms/event-types/hooks/useTabsNavigations.tsx`. Make it read-only on managed children, and hide it when the feature is off and on platform (depends on T091, T090, T087)

### Payment gate (PR 27)

- [X] T095 [US5] Set data-model.md `Booking.awaitingPayment` and `BookingSeat.awaitingPayment` in the creation transactions in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`, from the same condition that starts payment
- [X] T096 [US5] Record data-model.md `Payment.seatReferenceUid` in `packages/features/bookings/lib/handlePayment.ts`, passed from `packages/features/bookings/lib/service/RegularBookingService.ts` and `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts` (depends on T095)
- [X] T097 [US5] Clear the flag for the booking, or only the paying seat, in `packages/app-store/_utils/payments/handlePaymentSuccess.ts`, before emails are sent. Test repeated provider notifications (depends on T096, T086)

### Copy and release (PR 28)

- [X] T098 [US5] Add `copyResources` to `BA/services/BookingAttachmentClaimService.ts` and call it in both creation transactions. Copy once per session, attribute to the owner or team, and leave data-model.md `BookingAttachment.seatReferenceUid` unset (depends on T088, T078, T079)
- [X] T099 [US5] Handle resources on every reschedule path in `BA/services/BookingAttachmentClaimService.ts`: move or copy as research §14 says, record data-model.md `BookingAttachmentResourceAlias.oldAttachmentId`, and carry existing aliases forward. Extend `BA/services/BookingAttachmentSeatMove.integration-test.ts` (depends on T098, T082, T083)

### First email with files (PR 33, first part)

- [X] T100 [US5] Create `BA/services/BookingAttachmentPresenterService.ts` and `BA/services/BookingAttachmentPresenterService.test.ts`: the file list for each recipient per `contracts/notifications.md` ("Emails"), with an explicit "being confirmed" input. Test that no seat's list contains another seat's data, and that a hidden organizer email stays hidden
- [X] T101 [P] [US5] Create `packages/emails/src/components/BookingFiles.tsx` with a test, and render it in `packages/emails/src/templates/BaseScheduledEmail.tsx` (depends on T087)
- [X] T102 [US5] Accept a separate file list per recipient in the request, scheduled and seat functions in `packages/emails/email-manager.ts`, and pass it to the matching classes in `packages/emails/templates/`. Never put it on `CalendarEvent` (depends on T101)
- [X] T103 [US5] Pass the lists from `packages/features/bookings/lib/BookingEmailSmsHandler.ts`, `packages/features/bookings/lib/handleBookingRequested.ts`, `packages/features/bookings/lib/handleConfirmation.ts`, `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts` and `packages/app-store/_utils/payments/handlePaymentSuccess.ts`. Test that resources are linked in the first email after confirmation (depends on T100, T102, T097, T098)

**Checkpoint**: Both core requests, G1 and G2, are delivered

---

## Phase 8: User Story 6 - Attach a file from a link (Priority: P2)

**Goal**: An attendee pastes a share link and cal.diy keeps its own copy, without delaying or blocking the booking

**Independent Test**: Book with one public and one restricted share link. The first becomes a stored file, and the second shows a clear failure (quickstart scenario 6)

### Tests for User Story 6

- [X] T104 [P] [US6] Write `BA/lib/addressPolicy.test.ts` and `BA/lib/fetchPublicFile.test.ts` with the hostile link set (SC-007): IPv4 and IPv6 ranges, embedded addresses, changing DNS answers, redirects to private addresses, metadata addresses, allowed hosts and ports, slow bodies and oversize bodies. Assert that no connection reaches a blocked address
- [X] T105 [P] [US6] Write `BA/services/BookingAttachmentImportService.integration-test.ts`: each failure reason, sign-in page with a 200 status, remove or replace while importing, crash and lease expiry, and a log capture showing no link

### Fetcher and conversion (PRs 29 and 30)

- [X] T106 [US6] Export the address parsing used by `isPrivateIP` from `packages/lib/ssrfProtection.ts`, so the slice needs no direct `ipaddr.js` dependency. Existing webhook behaviour must not change
- [X] T107 [US6] Create `BA/lib/addressPolicy.ts`: public unicast only, normalised embedded IPv4, exact allowed hosts, and metadata addresses always blocked (research §15; depends on T106, T104)
- [X] T108 [US6] Create `BA/lib/fetchPublicFile.ts` on `node:http` and `node:https`: pinned DNS lookup, connected address checked again, manual redirects, one deadline and bytes counted (depends on T107)
- [X] T109 [P] [US6] Create `BA/lib/shareLinks.ts` and `BA/lib/shareLinks.test.ts`: one pure converter each for Drive, Dropbox, OneDrive and Box (research §16)
- [ ] T110 [US6] Test real public and restricted links from all four providers through T108 and T109. Record the success rates under "Open verifications" in `specs/001-booking-attachments/research.md`. If OneDrive or Box is below 95%, flag SC-008 for a product decision before T118

### Jobs and imports (PR 31)

- [X] T111 [US6] Create `BA/repositories/PrismaBookingAttachmentJobRepository.ts`: enqueue, lease due jobs with `SKIP LOCKED`, finish and retry, per data-model.md `BookingAttachmentJob.leaseUntil`, `BookingAttachmentJob.attempts`, `BookingAttachmentJob.runAt` and `BookingAttachmentJob.payload`
- [X] T112 [US6] Create `BA/services/BookingAttachmentJobService.ts` and `BA/services/BookingAttachmentJobService.integration-test.ts`: run due jobs by kind, start them with `waitUntil` after commit, and never delay the caller (depends on T111)
- [X] T113 [US6] Create `BA/services/BookingAttachmentImportService.ts`: decrypt, convert, fetch, check the type, store, then finish with the conditional update on data-model.md `BookingAttachment.importToken`. Set data-model.md `BookingAttachment.failureReason` and `BookingAttachment.failureHttpStatus`, and clear data-model.md `BookingAttachment.linkEncrypted` on success. Log host, outcome, status and duration only (depends on T112, T108, T109, T105)
- [X] T114 [US6] Run due jobs, including those due within the next minute, in `apps/web/app/api/cron/booking-files/route.ts`, and from list polling in `API/route.ts` (depends on T112)

### Links in the product (PR 32)

- [X] T115 [US6] Accept link entries in `BA/lib/extractEntries.ts` and create `PENDING` rows in `BA/services/BookingAttachmentClaimService.ts`, with data-model.md `BookingAttachment.linkEncrypted`, `BookingAttachment.linkHost` and `BookingAttachment.importToken`. Apply the rate limit, and start imports after commit from `packages/features/bookings/lib/service/RegularBookingService.ts` (depends on T113)
- [X] T116 [US6] Support links in `add` and `replace`, and add `retry`, in `BA/services/BookingAttachmentService.ts`. Create `API/[file]/retry/route.ts` with tests (depends on T115)
- [X] T117 [US6] Add the link, retry and failure reason strings to `packages/i18n/locales/en/common.json`
- [X] T118 [US6] Add link entry to `WEB/components/AttachmentsField.tsx`, and show the "Allow links" setting, on by default, in `apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx` (depends on T110, T115, T117)
- [X] T119 [US6] Show pending and "Couldn't fetch" states with Retry in `WEB/components/FilesCard.tsx` and `WEB/components/HostFilesList.tsx` (depends on T116, T117)

**Checkpoint**: Links import in the background, and failures are clear

---

## Phase 9: User Story 7 - Reuse a file sent before (Priority: P2)

**Goal**: A returning attendee proves their email address and copies an earlier file onto the current booking

**Independent Test**: Book two hosts with the same email, enter the emailed code and reuse the number. Repeat without the code (quickstart scenario 7)

### Tests for User Story 7

- [X] T120 [P] [US7] Write `BA/services/BookingAttachmentReuseService.integration-test.ts`: wrong, expired, used and exhausted codes, changed booking email, proof bound to one booking and browser, letter case, same message for every failed lookup, resources refused, copy unaffected when the original goes, and no reuse without an attendee email

### Implementation for User Story 7 (PRs 38 and 39)

- [X] T121 [US7] Create `BA/repositories/PrismaBookingAttachmentVerificationRepository.ts` for data-model.md `BookingAttachmentVerification.email`, `BookingAttachmentVerification.codeHash`, `BookingAttachmentVerification.codeExpiresAt`, `BookingAttachmentVerification.attempts`, `BookingAttachmentVerification.usedAt`, `BookingAttachmentVerification.sessionHash` and `BookingAttachmentVerification.sessionExpiresAt`, with atomic attempt counting
- [X] T122 [US7] Add the code email and reuse dialog strings to `packages/i18n/locales/en/common.json`
- [X] T123 [US7] Create `packages/emails/src/templates/AttachmentReuseCodeEmail.tsx` and `packages/emails/templates/attachment-reuse-code-email.ts`, and add a send function to `packages/emails/email-manager.ts`. The email names no files (depends on T122)
- [X] T124 [US7] Create `BA/services/BookingAttachmentReuseService.ts`: send and verify codes, then copy the file by locking its content for a new reference. Apply the file limit, rate limits and audit record, with the email marked verified (depends on T121, T123, T120)
- [X] T125 [US7] Create `API/reuse/route.ts`, `API/reuse/code/route.ts` and `API/reuse/verify/route.ts`, with tests from `contracts/http-api.md` ("Reuse"), including the cookie attributes (depends on T124)
- [X] T126 [US7] Create `WEB/components/ReuseDialog.tsx` and `WEB/components/ReuseDialog.test.tsx`, and open it from `WEB/components/FilesCard.tsx` when `canReuse` is true (depends on T125, T122)
- [X] T127 [US7] Delete expired codes and proofs in `BA/services/BookingAttachmentRetentionService.ts` (depends on T121)

**Checkpoint**: Reuse works across hosts without revealing anyone else's files

---

## Phase 10: User Story 8 - Files in emails, calendars and webhooks (Priority: P2)

**Goal**: Every email, calendar event and webhook shows the right files for its recipient

**Independent Test**: Book and reschedule with files, change one, then check every email, the calendar event and the webhook deliveries (quickstart scenario 8)

### Tests for User Story 8

- [X] T128 [P] [US8] Write `packages/features/webhooks/lib/__tests__/bookingAttachments.test.ts`: payload snapshots for every trigger, `attachments` only on the three allowed ones, none for instance-wide webhooks, `sharedFiles` never present, and per-seat URLs
- [X] T129 [P] [US8] Write `BA/services/BookingAttachmentDelayedEmail.integration-test.ts`: sent once, sent early when imports finish, sent at 90 seconds with "still being fetched", and equal to the immediate email for regular and seated bookings

### Remaining emails (PRs 33, second part, and 34)

- [X] T130 [US8] Pass file lists to the reschedule, seat reschedule and reassigned host emails in `packages/emails/email-manager.ts`, `packages/features/bookings/lib/BookingEmailSmsHandler.ts` and the owner and attendee files in `packages/features/bookings/lib/handleSeats/reschedule/`
- [X] T131 [US8] Add the pending file, calendar and webhook strings to `packages/i18n/locales/en/common.json`
- [X] T132 [US8] Add a seat variant and file lists to `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts` (depends on T130)
- [X] T133 [US8] When links are pending, queue an `EMAIL` job instead of sending, from each call site in T103 and T130, through one helper in `BA/services/BookingAttachmentJobService.ts`. Release it early after the last import (depends on T132, T129)
- [X] T134 [P] [US8] Show "still being fetched" and "Couldn't fetch" lines in `packages/emails/src/components/BookingFiles.tsx` (depends on T131)

### Calendars (PR 35)

- [X] T135 [US8] Add `sharedFiles` (numbers and names only) to `packages/types/Calendar.d.ts` and print it in `getRichDescription` in `packages/lib/CalEventParser.ts`, with tests in `packages/lib/CalEventParser.test.ts` (depends on T131)
- [X] T136 [US8] Fill it from T100 wherever a booking's calendar event is built: `packages/features/bookings/lib/service/RegularBookingService.ts`, `packages/features/bookings/lib/handleConfirmation.ts`, `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts` and `packages/app-store/_utils/payments/handlePaymentSuccess.ts`. Seated events list resources only, and only when every active seat is confirmed (depends on T135)
- [X] T137 [US8] Handle `CALENDAR_REFRESH` jobs in `BA/services/BookingAttachmentJobService.ts` using `updateEvent` in `packages/features/calendars/lib/CalendarManager.ts`, and queue one after file changes, imports and payments. Don't re-send invitations (depends on T136)

### Webhooks (PRs 36 and 37)

- [X] T138 [US8] Add `platform` to the select in `packages/features/webhooks/lib/getWebhooks.ts`, `packages/features/webhooks/lib/infrastructure/mappers/WebhookOutputMapper.ts` and the subscriber type in `packages/features/webhooks/lib/dto/types.ts`
- [X] T139 [US8] Add `attachments` per subscriber, and strip `sharedFiles`, on both delivery paths: `packages/features/webhooks/lib/sendPayload.ts`, and `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.ts` with `packages/features/webhooks/lib/service/data-fetchers/BookingWebhookDataFetcher.ts`. Leave the Zapier payload unchanged (depends on T138, T100, T128)
- [X] T140 [US8] Register `BOOKING_ATTACHMENTS_CHANGED` in `packages/features/webhooks/lib/constants.ts`, `packages/features/webhooks/lib/dto/types.ts`, `packages/features/webhooks/lib/factory/versioned/PayloadBuilderFactory.ts` and `packages/features/webhooks/lib/types/webhookTask.ts` (depends on T139)
- [X] T141 [US8] Fire it after commit when files are added, replaced, removed or reused, or an import finishes, from `BA/services/BookingAttachmentService.ts`, `BA/services/BookingAttachmentReuseService.ts` and `BA/services/BookingAttachmentImportService.ts`. Skip expiry and instance-wide webhooks (depends on T140)
- [X] T142 [P] [US8] Offer the trigger, with the note that its URLs give attendee access, in `apps/web/modules/webhooks/components/WebhookForm.tsx` (depends on T140, T131)
- [X] T143 [P] [US8] Regenerate `docs/api-reference/v2/openapi.json` for the new trigger value, and add the entry to `.github/oasdiff-err-ignore.txt` if the API check reports it (depends on T140)

**Checkpoint**: Files appear consistently everywhere a booking does

---

## Phase 11: User Story 9 - Administrator manages storage without reading files (Priority: P3)

**Goal**: Administrators see storage per user and delete files, without any way to open them

**Independent Test**: As an administrator who isn't on a booking, view a user's storage, delete a file and try every route to its contents (quickstart scenario 9)

### Tests for User Story 9

- [X] T144 [P] [US9] Write `BA/services/BookingAttachmentStorageService.integration-test.ts`: totals count shared content once, `bytesFreed` is 0 while content is shared, deletion is recorded against the administrator, both work with the feature off, and no output holds a URL, booking uid or attendee detail

### Implementation for User Story 9 (PR 24)

- [X] T145 [US9] Create `BA/services/BookingAttachmentStorageService.ts` with paged listing and deletion, returning `BookingAttachmentForStorageDto` (depends on T144)
- [X] T146 [US9] Add `storage` and `deleteBookingFile` to `packages/trpc/server/routers/viewer/users/_router.ts` on `authedAdminProcedure`, with schemas and handlers in the same folder (depends on T145)
- [X] T147 [US9] Add the Storage section strings to `packages/i18n/locales/en/common.json`, including why deleting a shared file may free no space
- [X] T148 [US9] Create `WEB/components/StorageSection.tsx` and `WEB/components/StorageSection.test.tsx` with a confirmed Delete and no way to open files. Show it in `apps/web/modules/users/views/users-edit-view.tsx` (depends on T146, T147)

**Checkpoint**: All user stories are complete

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Measurements, full-surface checks and release

### Measurements (PR 40, FR-044)

- [X] T149 Create `BA/repositories/PrismaBookingFileMetricRepository.ts`, `BA/services/BookingAttachmentMetricsService.ts` and an integration test. Record data-model.md `BookingFileMetricEvent.type`, `BookingFileMetricEvent.host`, `BookingFileMetricEvent.outcome` and `BookingFileMetricEvent.durationMs` from the download and import services
- [X] T150 Add `bookingFileMetrics` to `packages/trpc/server/routers/viewer/users/_router.ts` per `contracts/trpc-api.md` (depends on T149)
- [X] T151 Delete metric rows older than 180 days in `BA/services/BookingAttachmentRetentionService.ts` (depends on T149)

### Release checks (PRs 41 and 42)

- [X] T152 [P] Write `BA/__tests__/accessMatrix.integration-test.ts`: every FR-012 row against every surface, covering routes, tRPC, emails, calendars and webhooks (SC-006)
- [X] T153 [P] Write `BA/__tests__/leaks.integration-test.ts`: capture logs, emails, calendar events and payloads for a full booking flow, and search them for links, upload references and other seats' data
- [X] T154 [P] Write `apps/web/playwright/booking-attachments.e2e.ts`: booking with uploads, changing files, seated privacy, resources, links and administrator storage. Run it only with the approval from T001
- [X] T155 [P] Write `BA/__tests__/featureOff.integration-test.ts` from quickstart scenario 10. Also run the existing booking, seat, payment, webhook and email suites with the flag off
- [X] T156 [P] Extend the operator notes in `.env.example`: required cron, proxy headers and body size, database growth, backups, and files not being virus-scanned (`contracts/operator-settings.md`)
- [ ] T157 Run every scenario in `specs/001-booking-attachments/quickstart.md`, including PDFs in Chrome, Firefox and Safari, 4 MiB parts on a Vercel preview, and the SC-005 timing check. Record results under "Open verifications" in `specs/001-booking-attachments/research.md`
- [X] T158 Run `yarn type-check:ci --force`, `yarn biome check .` and `TZ=UTC yarn test`, and check coverage of `BA/` is at least 80%
- [ ] T159 At GA only, enable the flag by default with a new migration in `packages/prisma/migrations/` (depends on T157, T158)

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─► Foundational ─► US1 ─┬─► US2 ─────────────► US9
                              ├─► US3 ─┬─► US4 ─► US5 ─► US8
                              │        ├─► US6 ─────────► US8
                              │        └─► US7
                              └─────────────────────────────► Polish (after all)
```

- **Setup**: starts at once. The approval in T001 blocks the schema and shared packages. The seat link fix (T006 to T008) needs no schema and can go first.
- **Foundational**: blocks every story.
- **Polish**: needs all stories, apart from T156.

### User Story Dependencies

The stories share one booking transaction and one file service, so they aren't fully independent. Each can still be tested on its own once the stories it needs are done.

| Story | Needs | Why |
|---|---|---|
| US1 (P1) | Foundational | |
| US2 (P1) | US1 | Files to review, and the download route |
| US3 (P1) | US1 | Claims, uploads and the download route |
| US4 (P1) | US1, US3 | Per-seat claims and changes. T081 also needs US2 |
| US5 (P2) | US1, US3, US4 | Files card, and both creation transactions |
| US6 (P2) | US1, US3 | Entries, card and cron route. T119 also needs US2 |
| US7 (P2) | US1, US3 | Files card |
| US8 (P2) | US5, US6 | Presenter and email block, job runner. Reuse events also need US7 |
| US9 (P3) | US1, US2 | Files to manage, and the removal path |

### Within Each User Story

- Tests first, then repositories, services, routes or tRPC, and UI.
- Translation tasks come before the UI that uses them, so UI tasks don't edit `common.json` at the same time.
- Tasks that share a file run in ID order, even in different stories. The busiest are `createBooking.ts`, `createNewSeat.ts`, `RegularBookingService.ts`, `BookingAttachmentService.ts` and `BookingAttachmentClaimService.ts`.

### Parallel Opportunities

- **Foundational**: types, names and DTOs (T013, T014, T015) and the S3 signature (T019) need no schema. After T011, storage, rate limits and audit can proceed separately.
- **After US1**: US2 and US3 can run side by side.
- **After US3**: US4, US6 and US7 can run side by side.
- **After US2**: US9 can run at any time.

---

## Parallel Examples

```bash
# Foundational: pure helpers
Task: "T013 Accepted types in BA/lib/acceptedTypes.ts"
Task: "T014 File names in BA/lib/fileName.ts"
Task: "T015 DTOs in packages/lib/dto/BookingAttachmentDto.ts"
Task: "T019 Signature V4 in BA/storage/awsSignature.ts"

# User Story 1: tests, then the upload hook beside the server work
Task: "T029 Staged route tests"
Task: "T030 Claim tests"
Task: "T031 File response tests"
Task: "T042 Upload hook in WEB/hooks/useStagedUpload.ts"

# User Story 2
Task: "T056 tRPC tests"
Task: "T057 Removal tests"
Task: "T061 Bookings list count"

# User Story 3
Task: "T064 Route tests"
Task: "T065 Limit and replace tests"
Task: "T066 Reschedule tests"

# User Story 4
Task: "T075 Seat privacy tests"
Task: "T076 Seat move tests"

# User Story 5
Task: "T092 Resource route"
Task: "T093 Duplicate handler"
Task: "T101 Email file block"

# User Story 6
Task: "T104 Hostile link tests"
Task: "T105 Import tests"
Task: "T109 Share-link converters"

# User Story 7: T120 beside User Story 6 or User Story 9 work

# User Story 8, after T140
Task: "T142 Webhook form"
Task: "T143 OpenAPI update"

# User Story 9: T144 beside any User Story 5 to 7 work
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Finish Setup and Foundational.
2. Finish US1 and run quickstart scenario 1.
3. Demo it internally. The MVP isn't ready for design partners: hosts can open files only by address, seated events refuse files, and attendees can't correct a mistake.

### Beta (9 Feb 2027)

The plan's smallest safe set is phases A to E plus email lists. In this file that is:

1. Setup, Foundational and US1 to US4.
2. US9, moved ahead of US5, so that storage can be managed from the start.
3. US5.
4. From US8, T130, so reschedule emails also list files.
5. T152 and T153 for the surfaces built so far, and T156.

Don't turn the flag on for anyone before all of these are done. Until US6 ships, "Allow links" stays hidden and off.

### After beta

US6 and US7 can run in parallel, then the rest of US8, then Polish. T159 is the last step, at GA on 16 Mar 2027.

---

## Requirement Coverage

| Requirements | Main tasks |
|---|---|
| FR-001 to FR-003 | T036 to T050, T068, T078 to T080 |
| FR-004, FR-005 | T013, T018, T031, T033 |
| FR-006, FR-007, FR-009 | T032 to T034, T042 to T044, T048 to T050, T054, T079 |
| FR-008 | T021, T033, T115, T116, T124 |
| FR-010, FR-011 | T009, T025, T031, T048 |
| FR-012 to FR-015 | T006 to T008, T024, T025, T075 to T080, T152 |
| FR-016 to FR-019 | T013, T031, T052 |
| FR-020 to FR-023 | T059 to T063, T067 to T073, T080, T081 |
| FR-024 to FR-029 | T104 to T119 |
| FR-030, FR-031 | T120 to T127 |
| FR-032 to FR-034 | T085 to T103 |
| FR-035 to FR-038 | T047, T100 to T103, T128 to T143 |
| FR-039 | T074, T082, T083, T099 |
| FR-040 | T144 to T148 |
| FR-041, FR-042 | T053 to T055, T057, T059, T084 |
| FR-043 | T026 to T028, T059, T068, T124, T145 |
| FR-044 | T149 to T151 |
| FR-045 | T011, T012, T155, T159 |
| FR-046 | T028, T035, T058, T067, T087, T117, T122, T131, T147 |

SC-001 to SC-003 are measured 60 days after GA, so no build task covers them.

---

## Decisions made while generating these tasks

Nobody was available to confirm these.

| Decision | Reason |
|---|---|
| Phases follow the spec's story priority, while the beta order moves US9 ahead of US5 | The task format requires priority order, and the plan delivers storage administration before resources |
| The download route and retention sweep are in US1 | US1's test opens the files as the host, and its last scenario needs deletion after 24 hours |
| Audit actions are foundational | US1, US2, US3, US7 and US9 all write them |
| First and joining seats are in US4, and US1 refuses files on seated events until then | Avoids storing files that aren't tied to a seat |
| Email lists are split between US5 and US8 | US5 requires resources to be linked in the first email after confirmation |
| Four services beyond the plan's list: `StoredFileService`, `BookingAttachmentFeatureService`, `BookingAttachmentAuditService` and `BookingAttachmentStorageService` | The plan describes this work but names no service for it |

## Notes

- Check a task off only when its tests pass.
- If a task would push its PR past the size limits, split the PR, not the rule.
- If code differs from what a task describes, follow the contracts and data model, and record the difference in the PR.
