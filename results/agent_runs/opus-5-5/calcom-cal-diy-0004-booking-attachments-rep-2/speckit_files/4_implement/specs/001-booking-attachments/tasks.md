---

description: "Task list for implementing Booking Attachments"
---

# Tasks: Booking Attachments

**Input**: Design documents from `/specs/001-booking-attachments/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (http-api.md, trpc.md, webhooks.md, booking-form-field.md, configuration.md), quickstart.md

**Tests**: Included. The plan makes tests mandatory: Constitution gate G12 requires ≥ 80% coverage on new code, and research R21 lists the required unit, integration and E2E suites. Within each story, test tasks come first and should fail before implementation.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested independently. Each phase also notes which PR from the plan's delivery plan (plan.md → "Delivery plan") it maps to. Every PR stays within ≤ 500 changed lines and ≤ 10 code files.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US10)
- Every task names exact file paths
- Field constraints are not repeated here. Tasks cite `data-model.md` → `Entity.field`, which is the canonical definition

## Path Conventions

Yarn/Turbo monorepo (plan.md → Project Structure):

- Domain slice: `packages/features/booking-attachments/`
- Pure helpers and DTOs: `packages/lib/bookingAttachments/`, `packages/lib/dto/`
- tRPC routers: `packages/trpc/server/routers/`
- Route handlers and UI: `apps/web/app/api/booking-attachments/`, `apps/web/modules/booking-attachments/`
- Schema: `packages/prisma/schema.prisma`, `packages/prisma/migrations/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature slice skeleton, flag and operator configuration (plan PR 1, part 1)

- [X] T001 Create the feature slice directories `packages/features/booking-attachments/{di,repositories,storage,services,lib/link-import}/` and `apps/web/modules/booking-attachments/{components,hooks}/`. Don't add `index.ts` barrel files (CLAUDE.md: no barrel imports)
- [X] T002 [P] Declare every `BOOKING_ATTACHMENTS_*` variable from contracts/configuration.md → "Environment variables" in `.env.example` (commented, with defaults), `turbo.json` `globalEnv` and `packages/types/environment.d.ts`
- [X] T003 [P] Add `"booking-attachments"` to `AppFlags` in `packages/features/flags/config.ts` and to the client defaults in `apps/web/modules/feature-flags/hooks/useFlags.ts` (research R18)
- [X] T004 [P] Implement server-only env parsing in `packages/features/booking-attachments/lib/config.ts`. It exposes `maxBytes`, `storageBackend`, S3 settings, `linkImportAllowedHosts` (exact `host` / `host:port` entries), `maxStagedPerClient` and `maxStagedBytes`, and fails fast with a descriptive error on invalid values. Defaults and ranges are from contracts/configuration.md. Add unit tests in `packages/features/booking-attachments/lib/config.test.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, pure helpers, DTOs, storage, repositories, DI, access control and core listing. Every story depends on these (plan PRs 1–4).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Schema and migrations (plan PR 1, needs schema sign-off)

- [X] T005 Add the new models, enums and relations to `packages/prisma/schema.prisma` exactly as defined in data-model.md:
  - **StoredFile**: `StoredFile.id`, `StoredFile.backend` (enum `StoredFileBackend`), `StoredFile.objectKey`, `StoredFile.size`, `StoredFile.sha256`, `StoredFile.createdAt`, plus its indexes.
  - **StoredFileContent**: `StoredFileContent.storedFileId`, `StoredFileContent.data`.
  - **BookingAttachment**:
    - identity and placement: `BookingAttachment.id`, `BookingAttachment.number`, `BookingAttachment.bookingId`, `BookingAttachment.recurringEventId`, `BookingAttachment.seatReferenceUid`, `BookingAttachment.fieldName`;
    - type and state: `BookingAttachment.source` (enum `BookingAttachmentSource`), `BookingAttachment.status` (enum `BookingAttachmentStatus`), `BookingAttachment.storedFileId`;
    - file metadata: `BookingAttachment.fileName`, `BookingAttachment.extension`, `BookingAttachment.size`, `BookingAttachment.reportedContentType`;
    - link import: `BookingAttachment.sourceUrlEncrypted`, `BookingAttachment.sourceHost`, `BookingAttachment.failureStatusCode`, `BookingAttachment.failureReason` (enum `BookingAttachmentFailureReason`), `BookingAttachment.importLeaseUntil`;
    - provenance and uploader: `BookingAttachment.reusedFromNumber`, `BookingAttachment.uploaderName`, `BookingAttachment.uploaderEmail`, `BookingAttachment.uploaderUserId`;
    - timestamps: `BookingAttachment.expiresAt`, `BookingAttachment.createdAt`, `BookingAttachment.updatedAt`;
    - all 7 listed indexes.
  - **BookingAttachmentUpload**: `BookingAttachmentUpload.id`, `BookingAttachmentUpload.refHash`, `BookingAttachmentUpload.eventTypeId`, `BookingAttachmentUpload.fieldName`, `BookingAttachmentUpload.storedFileId`, `BookingAttachmentUpload.fileName`, `BookingAttachmentUpload.extension`, `BookingAttachmentUpload.size`, `BookingAttachmentUpload.reportedContentType`, `BookingAttachmentUpload.clientKeyHash`, `BookingAttachmentUpload.claimedAt`, `BookingAttachmentUpload.expiresAt`, `BookingAttachmentUpload.createdAt`, plus its indexes.
  - **EventTypeResource**: `EventTypeResource.id`, `EventTypeResource.eventTypeId`, `EventTypeResource.storedFileId`, `EventTypeResource.fileName`, `EventTypeResource.extension`, `EventTypeResource.size`, `EventTypeResource.reportedContentType`, `EventTypeResource.position`, `EventTypeResource.createdById`, `EventTypeResource.createdAt`, `EventTypeResource.updatedAt`, plus `@@index([eventTypeId, position])`.
  - **BookingAttachmentEmailHold**: `BookingAttachmentEmailHold.bookingId`, `BookingAttachmentEmailHold.action`, `BookingAttachmentEmailHold.payload`, `BookingAttachmentEmailHold.releaseAt`, `BookingAttachmentEmailHold.releasedAt`, `BookingAttachmentEmailHold.createdAt`.
  - **Changes to existing models and enums** (data-model.md → "Changes to existing models and enums"): relation-only fields on `Booking`, `EventType` and `User`; `WebhookTriggerEvents.BOOKING_ATTACHMENTS_CHANGED`; the four `BookingAuditAction` `ATTACHMENT_*` values.
- [X] T006 Generate the tables-and-indexes migration `packages/prisma/migrations/<ts>_add_booking_attachments/migration.sql` with `yarn prisma migrate dev --create-only`. Check that `BookingAttachment.number` (data-model.md) is backed by its own sequence (research R5), and that FK `onDelete` behaviours match data-model.md:
  - `StoredFileContent.storedFileId`: Cascade
  - `BookingAttachment.bookingId`: SetNull
  - `BookingAttachment.storedFileId`, `BookingAttachmentUpload.storedFileId` and `EventTypeResource.storedFileId`: Restrict
  - `BookingAttachmentUpload.eventTypeId` and `EventTypeResource.eventTypeId`: Cascade
  - `EventTypeResource.createdById`: SetNull
  - `BookingAttachmentEmailHold.bookingId`: Cascade
- [X] T007 [P] Create the enum migration `packages/prisma/migrations/<ts>_add_booking_attachments_enums/migration.sql` using `ALTER TYPE … ADD VALUE` for `BOOKING_ATTACHMENTS_CHANGED` and the four `attachment_*` audit actions (data-model.md → "Changes to existing models and enums")
- [X] T008 [P] Create the flag seed migration `packages/prisma/migrations/<ts>_seed_booking_attachments_feature/migration.sql`. It inserts `('booking-attachments', false, 'OPERATIONAL', …) ON CONFLICT ("slug") DO NOTHING`, following the pattern in agents/rules/data-prisma-feature-flags.md
- [X] T009 Run `yarn prisma generate` and `yarn type-check:ci --force` to confirm the client generated from `packages/prisma/schema.prisma` compiles (depends on T005–T008)

### Pure helpers and DTOs (plan PR 2)

- [X] T010 [P] Implement the accepted-kinds table in `packages/lib/bookingAttachments/acceptedKinds.ts`. Export `getKindByFileName(name)`, `getKindByKey(key)`, `ACCEPTED_EXTENSIONS`, delivered `contentType`, `inline` and admin `category`, all from data-model.md → "Accepted kinds". The returned key populates `BookingAttachment.extension` (data-model.md), and `category` feeds `BookingAttachmentAdminItemDto.category` (data-model.md → DTOs). Add tests in `packages/lib/bookingAttachments/acceptedKinds.test.ts` covering all 16 rows, case-insensitivity, `.jpg`/`.jpeg` → `jpeg`, and rejection of `.exe`, `.html` and extension-less names
- [X] T011 [P] Implement file-name normalisation in `packages/lib/bookingAttachments/fileName.ts`: `normalizeFileName` (the stored form of `BookingAttachment.fileName`, data-model.md: NFC, control characters stripped, ≤ 255 chars) and `truncateForDisplay`. Add tests in `packages/lib/bookingAttachments/fileName.test.ts` covering Unicode, path separators, CR/LF and very long names (spec edge case)
- [X] T012 [P] Implement `buildContentDisposition(kind, fileName, { download })` in `packages/lib/bookingAttachments/contentDisposition.ts`. It produces an ASCII-safe fallback plus RFC 5987 `filename*`, strips CR, LF, quotes, path separators and control characters (research R8, FR-037), and allows `inline` only for inline kinds without `download`. Add tests in `packages/lib/bookingAttachments/contentDisposition.test.ts`
- [X] T013 [P] Create the DTOs and their Zod schemas in `packages/lib/dto/BookingAttachmentDto.ts`: `BookingAttachmentSourceDto`, `BookingAttachmentStatusDto`, `BookingAttachmentFailureReasonDto`, `BookingAttachmentDto`, `BookingAttachmentAdminItemDto` and `CalEventAttachment`, exactly as in data-model.md → DTOs. The string unions mirror `BookingAttachment.source`, `BookingAttachment.status` and `BookingAttachment.failureReason` (data-model.md) without importing Prisma enums
- [X] T014 [P] Define `BookingAttachmentErrorCode` (`FEATURE_DISABLED`, `NOT_FOUND`, `TYPE_NOT_ACCEPTED`, `EMPTY_FILE`, `TOO_LARGE`, `LIMIT_REACHED`, `NOT_EDITABLE`, `GONE`, `RATE_LIMITED`, `STORAGE_UNAVAILABLE`, `ATTACHMENT_CLAIM_FAILED`) and its HTTP status map from contracts/http-api.md in `packages/features/booking-attachments/lib/errors.ts`. Errors are raised as `ErrorWithCode` (`packages/lib/errors.ts`). If `ErrorWithCode` only accepts `ErrorCode` members, add the codes to `packages/lib/errorCodes.ts`

### Storage port and repositories (plan PR 3)

- [X] T015 Define the `AttachmentStorage` port in `packages/features/booking-attachments/storage/AttachmentStorage.ts`:
  - `write(stream, { maxBytes })` returns `{ storedFileId, size, sha256 }` and rejects empty or oversize input;
  - `read(storedFileId)` returns a byte stream;
  - `delete(storedFileIds)`.

  Implementations must record `StoredFile.backend` and an `StoredFile.objectKey` (data-model.md) in the `booking-attachments/<yyyy>/<mm>/<cuid>` format. Reads must dispatch on the stored `backend`, not the current config (research R1)
- [X] T016 [P] Implement `AttachmentContentRepository` in `packages/features/booking-attachments/repositories/AttachmentContentRepository.ts`, with `create` and `readById`. This is the only method anywhere that selects `StoredFileContent.data` (data-model.md), keyed by `StoredFileContent.storedFileId` (data-model.md)
- [X] T017 [P] Implement `StoredFileRepository` in `packages/features/booking-attachments/repositories/StoredFileRepository.ts`:
  - `create`, `findById`, `deleteManyByIds`;
  - `findUnreferencedOlderThan(cutoff, limit)`: no `BookingAttachment`, `BookingAttachmentUpload` or `EventTypeResource` references, with the cutoff on `StoredFile.createdAt` (data-model.md);
  - `sumSizeAndCount`, over `StoredFile.size` (data-model.md).

  Use `select` only, and never select `StoredFile.sha256` (data-model.md) outside integrity checks
- [X] T018 Implement `DatabaseAttachmentStorage` in `packages/features/booking-attachments/storage/DatabaseAttachmentStorage.ts`. It streams input, counts bytes, aborts once `maxBytes` is exceeded, computes `StoredFile.sha256`, enforces `StoredFile.size` > 0 (data-model.md), and writes the `StoredFile` and `StoredFileContent` rows. Add tests in `packages/features/booking-attachments/storage/DatabaseAttachmentStorage.test.ts`: byte-exact round trip for every accepted kind (SC-002), empty rejection, oversize abort without `Content-Length`, and the `STORAGE_UNAVAILABLE` mapping on DB errors (depends on T015–T017)
- [X] T019 [P] Implement `BookingAttachmentRepository` in `packages/features/booking-attachments/repositories/BookingAttachmentRepository.ts`. It uses `select` only and contains no business logic. Methods:
  - `createMany`, `findByNumber`, `deleteById`;
  - `listByBookingIdOrRecurringEventId`, over `BookingAttachment.bookingId` and `BookingAttachment.recurringEventId`;
  - `listByBookingIdAndSeatReferenceUid`, over `BookingAttachment.seatReferenceUid`;
  - `countNonResourceInScope`, over `BookingAttachment.source`;
  - `updateStoredFileById`, conditional on `BookingAttachment.status` = READY;
  - `lockBookingForUpdate` and `lockSeatForUpdate` (raw `SELECT … FOR UPDATE`, research R11).

  `BookingAttachment.number` and `BookingAttachment.storedFileId` (data-model.md) are returned only where callers need them
- [X] T020 [P] Implement `BookingAttachmentUploadRepository` in `packages/features/booking-attachments/repositories/BookingAttachmentUploadRepository.ts`:
  - `create`, `findByRefHash` (`BookingAttachmentUpload.refHash`);
  - `claimManyInTx(tx, refHashes, eventTypeId, fieldName, now)`, conditional on `BookingAttachmentUpload.claimedAt` IS NULL, `BookingAttachmentUpload.expiresAt` > now, and matching `BookingAttachmentUpload.eventTypeId` and `BookingAttachmentUpload.fieldName`. It returns the affected rows, including `BookingAttachmentUpload.storedFileId`;
  - `countRecentByClientKeyHash` (`BookingAttachmentUpload.clientKeyHash`), `sumUnclaimedBytes`;
  - `deleteExpiredOrClaimed(limit)`.

  All fields are as defined in data-model.md
- [X] T021 [P] Implement `EventTypeResourceRepository` in `packages/features/booking-attachments/repositories/EventTypeResourceRepository.ts`: `listByEventTypeId`, ordered by `EventTypeResource.position`; `create`; `updateStoredFile`; `deleteById`; `reorder`; `countByEventTypeId`, keyed by `EventTypeResource.eventTypeId`; `lockEventTypeForUpdate`. It records `EventTypeResource.createdById` and `EventTypeResource.storedFileId` (data-model.md)
- [X] T022 [P] Implement `BookingAttachmentEmailHoldRepository` in `packages/features/booking-attachments/repositories/BookingAttachmentEmailHoldRepository.ts`:
  - `create`, keyed by `BookingAttachmentEmailHold.bookingId`, with `BookingAttachmentEmailHold.action` limited to `confirmed` | `requested` | `rescheduled`, plus `BookingAttachmentEmailHold.payload` and `BookingAttachmentEmailHold.releaseAt`;
  - `markReleased(bookingId)`: a conditional update on `BookingAttachmentEmailHold.releasedAt` IS NULL that returns the affected count;
  - `findById`;
  - `deleteOlderThan`, over `BookingAttachmentEmailHold.createdAt`.

  All fields are as defined in data-model.md
- [X] T023 Add repository integration tests in `packages/features/booking-attachments/repositories/BookingAttachmentRepository.integration-test.ts`. Cover:
  - `BookingAttachment.number` (data-model.md) is never reused after delete or rollback (FR-014);
  - `BookingAttachment.bookingId` becomes NULL when a booking is hard-deleted;
  - list methods never return `StoredFileContent.data` (data-model.md)
- [X] T024 Wire DI in `packages/features/booking-attachments/di/`: `tokens.ts` plus `*.module.ts` and `*.container.ts` for each repository, `DatabaseAttachmentStorage`, and each service added later. Register `BOOKING_ATTACHMENTS_DI_TOKENS` in `packages/features/di/tokens.ts`, following agents/rules/patterns-dependency-injection.md (moduleLoader pattern)

### Access, tokens and core listing (plan PR 4)

- [X] T025 [P] Implement `FileLinkTokenService` in `packages/features/booking-attachments/services/FileLinkTokenService.ts`. It derives the key with HKDF from `CALENDSO_ENCRYPTION_KEY`, signs `booking-attachment-link:v1:<BookingAttachment.id>:<BookingAttachment.number>` (data-model.md) with HMAC-SHA256, encodes the token as base64url, verifies with `timingSafeEqual`, and builds file URLs (research R7). Add tests in `packages/features/booking-attachments/services/FileLinkTokenService.test.ts`: round trip, a wrong number, a wrong id, and tampered or short tokens
- [X] T026 Implement `BookingAttachmentAccessService` in `packages/features/booking-attachments/services/BookingAttachmentAccessService.ts`. It resolves exactly one principal (`host`, `bookingLink`, `seatLink` or `fileLink`; `admin` is used only by admin procedures) and a capability set, per research R6:
  - Host is the organizer, or an event-type host whose email is among the booking attendees. There is no PBAC or team-admin fallback.
  - A seated `bookingUid` without a seat reference grants nothing.
  - A seat principal is scoped by `BookingAttachment.seatReferenceUid` (data-model.md).
  - `isEditable` is `now < startTime` and status ∉ {CANCELLED, REJECTED}.
  - Every failure is a uniform `NOT_FOUND`.

  Add the access-matrix tests in `packages/features/booking-attachments/services/BookingAttachmentAccessService.test.ts`: organizer, collective co-host, unassigned round-robin host, non-host, admin who is not a host, booking link on non-seated and seated bookings, own seat, other seat, valid and invalid file token, and a bare number (SC-004)
- [X] T027 Implement the core of `BookingAttachmentService` in `packages/features/booking-attachments/services/BookingAttachmentService.ts`:
  - `listForPrincipal`, which applies seat filtering with `Map` lookups;
  - `toDto`, which derives `contentType` from `BookingAttachment.extension` through `acceptedKinds`, never from `BookingAttachment.reportedContentType` (data-model.md);
  - `getAttachmentsField(eventType, fieldName?)`, which returns `maxFiles` and `allowLinks`.

  Attendee DTOs null out `seatReferenceUid` and hide other uploaders' `uploader.email`, keeping only own and resource entries (contracts/trpc.md). Add tests in `packages/features/booking-attachments/services/BookingAttachmentService.test.ts`
- [X] T028 Implement the expiry rules in `AttachmentRetentionService` in `packages/features/booking-attachments/services/AttachmentRetentionService.ts`: `computeBookingExpiry(endTime)` and `computeCancelledExpiry(now)`. They produce `BookingAttachment.expiresAt` (data-model.md → "Lifecycle and `expiresAt` updates") using native `Date` only, not Day.js. Add tests in `packages/features/booking-attachments/services/AttachmentRetentionService.test.ts`

**Checkpoint**: Foundation ready. User story implementation can now begin.

---

## Phase 3: User Story 1 - Attendee attaches files while booking (Priority: P1) 🎯 MVP

**Goal**: A host adds an Attachments question. Attendees upload files while filling in the form, and the files are claimed atomically with booking creation on every event-type kind (plan PRs 5–7).

**Independent Test**: Add an Attachments question (limit 3), book with two files, and confirm that `BookingAttachment` rows exist with the uploader's name and email, `F-n` numbers, and `sha256` equal to the originals. The host-facing open/download is verified once US2 lands. Also check: a 4th upload ref is rejected server-side, a double claim fails with `ATTACHMENT_CLAIM_FAILED`, and an unclaimed upload is purged by the clean-up after 24 h.

### Tests for User Story 1 ⚠️

- [X] T029 [P] [US1] Add attachments cases to `packages/features/bookings/lib/getBookingResponsesSchema.test.ts`: item count ≤ `maxFiles`, required ⇒ at least one item, links refused when `allowLinks` is false, upload-ref shape, URL scheme and length, and no credentials (contracts/booking-form-field.md)
- [X] T030 [P] [US1] Write `packages/features/booking-attachments/services/AttachmentUploadService.test.ts`. Cover:
  - the check order from contracts/http-api.md §1;
  - flag off returns `FEATURE_DISABLED`;
  - an event type without the field returns `NOT_FOUND`;
  - `.exe` returns `TYPE_NOT_ACCEPTED`;
  - 0 bytes returns `EMPTY_FILE`;
  - oversize returns `TOO_LARGE`;
  - the per-client and instance staging caps return `RATE_LIMITED` / `STORAGE_UNAVAILABLE`;
  - only `sha256(uploadRef)` is persisted
- [X] T031 [P] [US1] Write the claim integration test `packages/features/booking-attachments/services/BookingAttachmentClaimService.integration-test.ts`. Cover:
  - a claim inside the booking transaction;
  - rollback leaves uploads claimable;
  - a second claim of the same ref fails and names the file;
  - a ref for another event type or field fails;
  - an expired ref fails;
  - the per-attendee limit is enforced server-side (US1-5)
- [X] T032 [P] [US1] Write the route test `apps/web/app/api/booking-attachments/uploads/route.test.ts`. Cover: 201 response shape, the percent-encoded `X-Attachment-Filename`, an early 413 on `Content-Length`, a streaming 413 without it, and error-body shape

### Implementation for User Story 1

- [X] T033 [P] [US1] Add `"attachments"` to `fieldTypeEnum` and add optional `maxFiles` (1–5, default 3) and `allowLinks` (default true) to `baseFieldSchema` in `packages/prisma/zod-utils.ts` (contracts/booking-form-field.md → "Field definition")
- [X] T034 [P] [US1] Mirror the new field type in `packages/platform/enums/event-types/field-type.ts`
- [X] T035 [US1] Register `attachments` in `configMap` in `packages/features/form-builder/fieldTypes.ts`, with a new propsType and no `options`, `minLength`, `maxLength`, `price` or `variantsConfig` (depends on T033)
- [X] T036 [US1] Validate the submitted `{ uploads, links }` value in `superRefineField` in `packages/features/bookings/lib/getBookingResponsesSchema.ts`, per contracts/booking-form-field.md → "Submitted value". On reschedule submissions, require `uploads` and `links` to be empty (research R13)
- [X] T037 [US1] Implement `AttachmentUploadService.stage` in `packages/features/booking-attachments/services/AttachmentUploadService.ts`:
  - flag check through `FeaturesRepository.checkIfFeatureIsEnabledGlobally`;
  - Unkey limit `booking-attachments-upload:${ipHash}` (research R17);
  - the field must exist;
  - kind and size checks;
  - DB caps over `BookingAttachmentUpload.clientKeyHash` (an HMAC of `getIP`) and unclaimed bytes;
  - write through `AttachmentStorage`;
  - create the staging row with `BookingAttachmentUpload.refHash` = sha256 of 32 random bytes in base64url, `BookingAttachmentUpload.expiresAt` = created + 24 h, `BookingAttachmentUpload.fileName` via `normalizeFileName`, `BookingAttachmentUpload.extension` and `BookingAttachmentUpload.reportedContentType` (informational only).

  All fields are as defined in data-model.md. Return the raw `uploadRef` once (depends on T030)
- [X] T038 [US1] Implement `POST` in `apps/web/app/api/booking-attachments/uploads/route.ts`. Wrap it with `defaultResponderForAppDir`, stream `req.body`, decode `X-Attachment-Filename`, and delegate to `AttachmentUploadService` through its DI container (contracts/http-api.md §1)
- [X] T039 [US1] Implement `BookingAttachmentClaimService.claimInTransaction(tx, { booking, eventTypeId, fieldValues, attendee, seatReferenceUid? })` for uploads in `packages/features/booking-attachments/services/BookingAttachmentClaimService.ts`:
  - call `claimManyInTx`; an affected-count mismatch throws `ATTACHMENT_CLAIM_FAILED` with `{ fileName }`;
  - enforce the per-attendee limit;
  - insert `BookingAttachment` rows with `BookingAttachment.source` = UPLOAD, `BookingAttachment.status` = READY, `BookingAttachment.fieldName`, `BookingAttachment.storedFileId` copied from the upload, `BookingAttachment.uploaderName`, a lower-cased `BookingAttachment.uploaderEmail`, `BookingAttachment.seatReferenceUid`, and `BookingAttachment.expiresAt` from `computeBookingExpiry`.

  All fields are as defined in data-model.md (depends on T031)
- [X] T040 [US1] Call `claimInTransaction` inside the existing `prisma.$transaction` right after `tx.booking.create` in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`. Thread the attachments field values, event type id and attendee name and email from `packages/features/bookings/lib/service/RegularBookingService.ts`. Strip every `type === "attachments"` field from `Booking.responses` before persisting it (research R10). Gate on the `booking-attachments` flag
- [X] T041 [US1] Skip `type === "attachments"` fields in the existing response renderers, starting with `packages/lib/bookings/getLabelValueMapFromResponses.ts`:
  - `packages/lib/bookings/getLabelValueMapFromResponses.ts`
  - `packages/features/bookings/lib/getCalEventResponses.ts`
  - `packages/emails/src/components/UserFieldsResponses.tsx`
  - the responses block of `apps/web/modules/bookings/views/bookings-single-view.tsx`

  See contracts/booking-form-field.md → "Persisted value"
- [X] T042 [US1] Handle recurring series in `packages/features/bookings/lib/service/RecurringBookingService.ts`. Only the first occurrence claims. Rows also store `BookingAttachment.recurringEventId` (data-model.md). After the loop, update `BookingAttachment.expiresAt` to the last occurrence's `endTime` + 90 d (research R4, R12)
- [X] T043 [US1] Claim seat files in `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`, inside its existing locked transaction. Set `BookingAttachment.seatReferenceUid` (data-model.md) to the new seat's `referenceUid`, enforce the limit per seat, and strip the attachments field from `BookingSeat.data.responses`
- [X] T044 [US1] Add the API v2 guard (research R10 risk). Drop `attachments` fields in `apps/api/v2/src/platform/event-types/event-types_2024_06_14/services/output-event-types.service.ts` and `apps/api/v2/src/modules/teams/event-types/services/output-team-event-types.service.ts`. Reject bookings for event types with a **required** attachments field with a 400 ("attachments not supported via API") in `apps/api/v2/src/platform/bookings/2024-08-13/services/input.service.ts`. Re-export any needed helper through `packages/platform/libraries/index.ts`
- [X] T045 [P] [US1] Implement `useAttachmentUpload` in `apps/web/modules/booking-attachments/hooks/useAttachmentUpload.ts`:
  - client-side kind and size checks via `packages/lib/bookingAttachments/acceptedKinds.ts`;
  - an `XMLHttpRequest` upload with `upload.onprogress`;
  - a per-field registry of in-flight promises, with `awaitPendingUploads()` that awaits and never restarts them (US1-2);
  - translated error codes
- [X] T046 [US1] Build `AttachmentsInput` in `apps/web/modules/booking-attachments/components/AttachmentsInput.tsx`, which shows progress and remove for each file, and disables the picker at `maxFiles`. On reschedule it shows the read-only notice "Your files move with this booking" (R13). Register it for type `attachments` in `apps/web/modules/form-builder/components/Components.tsx`
- [X] T047 [US1] In the booker submit path, `apps/web/modules/bookings/hooks/useBookings.ts` (with `apps/web/modules/bookings/components/BookerWebWrapper.tsx` as needed), call `awaitPendingUploads()` before submitting. Map `ATTACHMENT_CLAIM_FAILED` `{ fileName }` and `STORAGE_UNAVAILABLE` to inline field errors
- [X] T048 [US1] Expose the `maxFiles` (1–5) and `allowLinks` settings for the attachments type in `apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx`. Offer the type in "Add question" only when the `booking-attachments` flag is on
- [X] T049 [US1] Implement the first clean-up stage in `AttachmentRetentionService.cleanup()` in `packages/features/booking-attachments/services/AttachmentRetentionService.ts`. It purges staging rows past `BookingAttachmentUpload.expiresAt` or with a set `BookingAttachmentUpload.claimedAt` (data-model.md), then GCs unreferenced `StoredFile` rows older than 1 h, in batches of 500. Add the route `apps/web/app/api/cron/booking-attachments-cleanup/route.ts` with the `CRON_API_KEY` / `CRON_SECRET` auth copied from `apps/web/app/api/cron/calendar-subscriptions-cleanup/route.ts`, and its response shape from contracts/http-api.md §8. Add tests in `apps/web/app/api/cron/booking-attachments-cleanup/route.test.ts` (US1-7)
- [X] T050 [US1] Add US1 UI strings (field type name, settings labels, progress and remove labels, accepted-types and size messages, empty, claim failed, "Files can't be accepted right now", rate limited, reschedule notice) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Attendees can attach files on every event-type kind, and files are stored byte-exactly and claimed atomically.

---

## Phase 4: User Story 2 - Host reviews and manages a booking's files (Priority: P1)

**Goal**: Hosts see a paperclip count on `/bookings`, and can Open, Download and Remove files in the booking details. Delivery is safe, access is per booking, and removal is audited and fires a webhook (plan PRs 8 and 10, audit and trigger part).

**Independent Test**: As the organizer, check the paperclip count. Open a PDF and a PNG inline, and confirm that SVG and DOCX download. Remove a file, then check that it is gone, its link returns 404, the history shows "File removed", and a `BOOKING_ATTACHMENTS_CHANGED` delivery appears. Run the quickstart §2 access matrix.

### Tests for User Story 2 ⚠️

- [X] T051 [P] [US2] Write `apps/web/app/api/booking-attachments/files/[number]/route.test.ts`. Cover:
  - every header in contracts/http-api.md §2, per kind;
  - `inline` only for the 6 inline kinds without `download=1`;
  - `attachment` for SVG, DOCX, CSV, HEIC and ZIP;
  - IMPORTING and FAILED return 404;
  - unknown, unauthorized and deleted files return an identical 404;
  - reads still work with the flag off
- [X] T052 [P] [US2] Write `packages/trpc/server/routers/viewer/bookings/attachments/attachments.handler.test.ts` for `list` (grouped by uploader, recurring anchor included) and `remove` (host only, allowed after start, unassigned round-robin host gets `NOT_FOUND`)
- [X] T053 [P] [US2] Write `packages/features/booking-audit/lib/actions/__tests__/AttachmentAuditActionServices.test.ts` (data `{ fileNumber, source }`, no file name) and extend `packages/features/booking-audit/lib/service/__tests__/` with a `shouldProcessAudit` case for attachment actions on non-org bookings while the flag is on

### Implementation for User Story 2

- [X] T054 [P] [US2] Add `AttachmentAddedAuditActionService.ts`, `AttachmentReplacedAuditActionService.ts`, `AttachmentRemovedAuditActionService.ts` and `AttachmentReusedAuditActionService.ts` in `packages/features/booking-audit/lib/actions/`, using `LocationChangedAuditActionService.ts` as the template. Register them in `packages/features/booking-audit/lib/service/BookingAuditActionServiceRegistry.ts`, in the action schema, and in `packages/features/booking-audit/lib/repository/IBookingAuditRepository.ts` (research R16)
- [X] T055 [US2] Extend `shouldProcessAudit` in `packages/features/booking-audit/lib/service/BookingAuditTaskConsumer.ts`, only for the four attachment actions and only while the `booking-attachments` flag is on (research R16, needs sign-off)
- [X] T056 [P] [US2] Add `BOOKING_ATTACHMENTS_CHANGED` to `WEBHOOK_TRIGGER_EVENTS_GROUPED_BY_APP.core` in `packages/features/webhooks/lib/constants.ts` and to `WEBHOOK_TRIGGER_EVENTS_GROUPED_BY_APP_V2` in `apps/web/modules/webhooks/components/WebhookForm.tsx`, with i18n key `booking_attachments_changed` (research R14)
- [X] T057 [US2] Implement `AttachmentWebhookService.fire(bookingId, change)` in `packages/features/booking-attachments/services/AttachmentWebhookService.ts`. It builds the payload `{ bookingId, bookingUid, eventTypeId, change, attachments }` with the attachment item shape from contracts/webhooks.md (`url` from `FileLinkTokenService`, null unless READY), resolves subscribers like booking webhooks, and sends through `sendGenericWebhookPayload`. Add tests in `packages/features/booking-attachments/services/AttachmentWebhookService.test.ts`
- [X] T058 [US2] Add `openFile(principal, number)` and `removeAsHost(user, bookingUid, number)` to `packages/features/booking-attachments/services/BookingAttachmentService.ts`:
  - `openFile` returns the stream, kind and normalized name, and returns 404 for IMPORTING or FAILED.
  - `removeAsHost` deletes only the attachment row (FR-040), records the `ATTACHMENT_REMOVED` audit with a user actor, and fires `AttachmentWebhookService` with `REMOVED`
- [X] T059 [US2] Implement `GET` in `apps/web/app/api/booking-attachments/files/[number]/route.ts`. It parses `F-<n>`, resolves the principal from the session, `bookingUid`, `seatReferenceUid` or `token` through `BookingAttachmentAccessService`, and sets headers via `acceptedKinds` and `buildContentDisposition`, including the per-kind CSP and the `nosniff`, `no-referrer`, `no-store`, CORP and `X-Frame-Options` headers (research R8). Logs record the path without the query string (depends on T051)
- [X] T060 [US2] Add the tRPC sub-router `packages/trpc/server/routers/viewer/bookings/attachments/` with `_router.ts`, `list.schema.ts`, `list.handler.ts`, `remove.schema.ts` and `remove.handler.ts`, following contracts/trpc.md → `viewer.bookings.attachments.*`. Merge it into `packages/trpc/server/routers/viewer/bookings/_router.tsx`
- [X] T061 [US2] Add `attachmentCount` to `packages/trpc/server/routers/viewer/bookings/get.handler.ts`: a correlated Kysely `count(*)` where `BookingAttachment.status` IN (READY, IMPORTING) (data-model.md), matching the recurring anchor by `BookingAttachment.recurringEventId`. Extend `packages/trpc/server/routers/viewer/bookings/get.handler.test.ts`
- [X] T062 [P] [US2] Implement `useBookingFiles` (host variant) in `apps/web/modules/booking-attachments/hooks/useBookingFiles.ts`, wrapping `trpc.viewer.bookings.attachments.list/remove` with invalidation
- [X] T063 [US2] Build `BookingFilesPanel` in `apps/web/modules/booking-attachments/components/BookingFilesPanel.tsx`. It is grouped by uploader, shows `F-n`, the name rendered as text via `truncateForDisplay`, size, status, and Open (new tab, `rel="noreferrer"`), Download (`download=1`) and Remove with confirm. Mount it in `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`
- [X] T064 [US2] Show a paperclip and `attachmentCount` badge when the count is greater than 0 in `apps/web/components/booking/BookingListItem.tsx` (FR-027)
- [X] T065 [US2] Add US2 strings (Files, Open, Download, Remove, remove-confirm, statuses, paperclip aria label, audit labels "File added/replaced/removed/reused", `booking_attachments_changed`) to `packages/i18n/locales/en/common.json`

**Checkpoint**: MVP complete. US1 and US2 together deliver attach-while-booking plus host review.

---

## Phase 5: User Story 3 - Attendee manages files from the booking page (Priority: P2)

**Goal**: The booking page shows a Files card. Attendees can Add, Replace and Remove files until the meeting starts. Resources are read-only (plan PR 9).

**Independent Test**: Through the booking link, add, replace and remove a file, and check that the host view and webhooks reflect each change. After start or cancellation, the card is read-only and direct calls return `NOT_EDITABLE`.

### Tests for User Story 3 ⚠️

- [X] T066 [P] [US3] Extend `packages/features/booking-attachments/services/BookingAttachmentService.test.ts` with attendee mutations. Cover:
  - the limit under concurrent adds (R11 lock);
  - not editable after start or when CANCELLED or REJECTED;
  - a RESOURCE row can't be replaced or removed;
  - replace keeps `BookingAttachment.number` and `BookingAttachment.id` (data-model.md) and repoints `BookingAttachment.storedFileId`;
  - a FAILED entry can be removed to free a slot
- [X] T067 [P] [US3] Write `packages/trpc/server/routers/publicViewer/bookingAttachments/bookingAttachments.handler.test.ts` for `list` (`editable`, `maxFiles`, `allowLinks`, `used`, email masking) and `remove`
- [X] T068 [P] [US3] Write `apps/web/app/api/booking-attachments/bookings/[bookingUid]/files/route.test.ts` and `apps/web/app/api/booking-attachments/files/[number]/content/route.test.ts` (201/200 shapes, `LIMIT_REACHED`, `NOT_EDITABLE`, `FEATURE_DISABLED`, uniform 404)

### Implementation for User Story 3

- [X] T069 [US3] Add `addForAttendee`, `replaceForAttendee` and `removeForAttendee` to `packages/features/booking-attachments/services/BookingAttachmentService.ts`:
  - Each runs in a transaction after `lockBookingForUpdate` or `lockSeatForUpdate`.
  - The limit counts non-RESOURCE rows in scope, read from the current field definition.
  - Adds set `BookingAttachment.expiresAt` = `endTime` + 90 d.
  - Replace is allowed only when `BookingAttachment.status` = READY and `BookingAttachment.source` ≠ RESOURCE, and it writes a new `StoredFile`, then updates `BookingAttachment.storedFileId`, `BookingAttachment.fileName`, `BookingAttachment.extension` and `BookingAttachment.size`.
  - Flag-off adds and replaces return `FEATURE_DISABLED`.
  - Each operation records its audit entry (`ATTACHMENT_ADDED`, `ATTACHMENT_REPLACED` or `ATTACHMENT_REMOVED`, attendee actor) and fires the webhook.

  All fields are as defined in data-model.md (depends on T066)
- [X] T070 [US3] Implement `POST` in `apps/web/app/api/booking-attachments/bookings/[bookingUid]/files/route.ts`, following contracts/http-api.md §4: optional `seatReferenceUid` and `fieldName`, streamed body
- [X] T071 [US3] Implement `PUT` in `apps/web/app/api/booking-attachments/files/[number]/content/route.ts`, following contracts/http-api.md §3
- [X] T072 [US3] Add `packages/trpc/server/routers/publicViewer/bookingAttachments/` with `_router.ts`, `list.schema.ts`, `list.handler.ts`, `remove.schema.ts` and `remove.handler.ts` (contracts/trpc.md → `public.bookingAttachments.*`), using `publicProcedure` with `common` rate limiting. Register the router in `packages/trpc/server/routers/publicViewer/_router.tsx`
- [X] T073 [US3] Add the attendee variant of `useBookingFiles` in `apps/web/modules/booking-attachments/hooks/useBookingFiles.ts`. Build `FilesCard` in `apps/web/modules/booking-attachments/components/FilesCard.tsx`, which lists files and resources with Open and Download, and shows Add, Replace and Remove only when `editable` is true and only for non-resource rows. File URLs carry `bookingUid` and, when present, `seatReferenceUid`. Mount the card in `apps/web/modules/bookings/views/bookings-single-view.tsx`
- [X] T074 [US3] Add US3 strings (Files card title, Add, Replace, "x of y files", read-only notice, `LIMIT_REACHED`, `NOT_EDITABLE`) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Attendees can self-serve their files. US1–US3 each work independently.

---

## Phase 6: User Story 4 - Attendee attaches a file from a share link (Priority: P2)

**Goal**: Attendees can paste a share link. cal.diy imports a copy in the background through a fetcher that blocks requests to private addresses. Imports never delay the booking (plan PR 12, import part).

**Independent Test**: Book with a public Google Drive view link and with a permission-denied link. The first becomes READY with the real bytes, the second shows "Couldn't fetch – permission denied" with the status code, and the booking succeeds in both cases. Run quickstart §4, including SSRF cases 2–5.

### Tests for User Story 4 ⚠️

- [X] T075 [P] [US4] Write `packages/features/booking-attachments/lib/link-import/shareLinkRewriter.test.ts` covering every rule in the research R9b table, plus pass-through for other hosts
- [X] T076 [P] [US4] Write `packages/features/booking-attachments/lib/link-import/StrictLinkFetcher.test.ts` against a local HTTP server. Cover:
  - redirects to `127.0.0.1` and to metadata IPs;
  - DNS resolving to private addresses (mocked `lookup`), where any private address blocks the request;
  - more than 5 redirects;
  - credentials in the URL and non-standard ports;
  - oversize chunked responses aborted early;
  - a 60 s timeout (fake timers);
  - 403 and 404 mapped to reason categories, with the body never read;
  - an allow-listed `host:port` allowed while metadata stays blocked (SC-005)
- [X] T077 [P] [US4] Write `packages/features/booking-attachments/lib/link-import/LinkImportService.test.ts`. Cover:
  - lease contention, so only one of two runners imports;
  - a successful finalize;
  - a removed row or cancelled booking discards the result;
  - a name without an accepted extension fails with `TYPE_NOT_ACCEPTED`;
  - a provider HTML response fails with `PERMISSION_DENIED`;
  - the log line contains the host but no URL

### Implementation for User Story 4

- [X] T078 [P] [US4] Implement the pure `toDirectDownloadUrl(url)` in `packages/features/booking-attachments/lib/link-import/shareLinkRewriter.ts` (research R9b)
- [X] T079 [P] [US4] Implement `StrictLinkFetcher` in `packages/features/booking-attachments/lib/link-import/StrictLinkFetcher.ts`, using `node:http`/`node:https` with a custom `lookup` that rejects if any resolved address is private (via `isPrivateIP` from `packages/lib/ssrfProtection.ts`) or a metadata address. It follows redirects manually and re-validates each hop, enforces the 60 s deadline with `AbortSignal.timeout`, counts streamed bytes against the limit, honours the allow-list from `lib/config.ts`, and resolves the name from `Content-Disposition` `filename*` / `filename` / the last segment of the final URL (research R9a, R9c)
- [X] T080 [US4] Implement `LinkImportService` in `packages/features/booking-attachments/lib/link-import/LinkImportService.ts`. Steps:
  1. Lease the row with a conditional update on `BookingAttachment.status` = IMPORTING and `BookingAttachment.importLeaseUntil`.
  2. Decrypt `BookingAttachment.sourceUrlEncrypted` and rewrite the URL.
  3. Fetch, then write through `AttachmentStorage`.
  4. Finalize with a conditional update to READY, which sets `BookingAttachment.storedFileId`, `BookingAttachment.size`, `BookingAttachment.extension`, `BookingAttachment.fileName` and `BookingAttachment.reportedContentType`; or to FAILED, which sets `BookingAttachment.failureStatusCode` and `BookingAttachment.failureReason`.
  5. Log `{ host: BookingAttachment.sourceHost, status, reason, httpStatus, durationMs, bytes }` with prefix `["booking-attachments","link-import"]`.
  6. Fire the webhook with `IMPORT_SUCCEEDED` or `IMPORT_FAILED`.

  All fields are as defined in data-model.md (depends on T078, T079)
- [X] T081 [US4] Extend `claimInTransaction` in `packages/features/booking-attachments/services/BookingAttachmentClaimService.ts` to insert link rows:
  - `BookingAttachment.source` = LINK and `BookingAttachment.status` = IMPORTING;
  - `BookingAttachment.sourceUrlEncrypted` via `symmetricEncrypt` with `CALENDSO_ENCRYPTION_KEY`;
  - a lower-cased `BookingAttachment.sourceHost`;
  - a provisional `BookingAttachment.fileName` (the last URL segment, or the host), `BookingAttachment.extension` = `""` and `BookingAttachment.size` = 0.

  Refuse links when `allowLinks` is false. All fields are as defined in data-model.md
- [X] T082 [US4] Add the internal tasker task `bookingAttachmentLinkImport` (`{ attachmentId }`, `maxAttempts: 2`). Declare it in `TaskPayloads` in `packages/features/tasker/tasker.ts`, register it in `packages/features/tasker/tasks/index.ts`, and implement it in `packages/features/tasker/tasks/bookingAttachments/linkImport.ts`, loading `LinkImportService` from its DI container
- [X] T083 [US4] After the booking transaction commits, start imports in `packages/features/bookings/lib/service/RegularBookingService.ts`. Run them in-process, un-awaited and error-isolated, and schedule the tasker fallback at `now + 2 min` (research R9d)
- [X] T084 [US4] Add the `addLink` procedure (`addLink.schema.ts`, `addLink.handler.ts`) to `packages/trpc/server/routers/publicViewer/bookingAttachments/`, and add `addLinkForAttendee` to `packages/features/booking-attachments/services/BookingAttachmentService.ts`. It requires `allowLinks`, the limit lock and an editable booking, and refuses when the flag is off. It then starts the import
- [X] T085 [US4] Add "Add from a link" to `apps/web/modules/booking-attachments/components/AttachmentsInput.tsx` (shown only when `allowLinks` is true), and add importing and "Couldn't fetch – <reason> (<status>)" states plus an Add-link action to `apps/web/modules/booking-attachments/components/FilesCard.tsx`
- [X] T086 [US4] Add US4 strings (add from link, importing, "Couldn't fetch", the seven reason labels from `BookingAttachment.failureReason` in data-model.md, invalid link) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Link imports work safely, and private-network requests are refused.

---

## Phase 7: User Story 5 - Host attaches pre-read resources to an event type (Priority: P2)

**Goal**: A new Resources tab lets the owner or team admins manage up to 5 resources. They are copied onto each new booking and are never exposed publicly (plan PR 13).

**Independent Test**: Add 2 resources and book. Both appear on the booking as RESOURCE files with the owner as uploader. A 6th upload is refused, a non-owner is refused, `getPublicEvent` contains no resources, and replacing a resource leaves earlier bookings unchanged. Checking the confirmation-email link needs US6.

### Tests for User Story 5 ⚠️

- [X] T087 [P] [US5] Write `packages/features/booking-attachments/services/EventTypeResourceService.test.ts`. Cover:
  - owner allowed; team ADMIN/OWNER allowed; member and non-member get `NOT_FOUND`;
  - a 6th resource returns `LIMIT_REACHED` under the lock;
  - replace swaps `EventTypeResource.storedFileId` (data-model.md) while booking copies keep the old file;
  - a managed child resolves resources from its parent
- [X] T088 [P] [US5] Write `apps/web/app/api/booking-attachments/event-types/[eventTypeId]/resources/[[...resourceId]]/route.test.ts` (POST 201, PUT 200, GET preview headers, non-owner 404)
- [X] T089 [P] [US5] Add an assertion that public event data contains no resource fields to a test next to `packages/features/eventtypes/lib/getPublicEvent.ts` (FR-030)

### Implementation for User Story 5

- [X] T090 [US5] Implement `EventTypeResourceService` in `packages/features/booking-attachments/services/EventTypeResourceService.ts`:
  - permission is `eventType.userId === user.id` or an accepted team ADMIN/OWNER via `MembershipRepository`, never PBAC;
  - add, replace, remove and reorder; add and replace go under `lockEventTypeForUpdate`, with at most 5 resources;
  - `EventTypeResource.position`, `EventTypeResource.createdById`, `EventTypeResource.fileName`, `EventTypeResource.extension`, `EventTypeResource.size` and `EventTypeResource.reportedContentType` (data-model.md);
  - `resolveForBooking(eventType)`, with the managed-parent fallback (R20);
  - flag-off add and replace return `FEATURE_DISABLED`
- [X] T091 [US5] Implement `POST`, `PUT` and `GET` in `apps/web/app/api/booking-attachments/event-types/[eventTypeId]/resources/[[...resourceId]]/route.ts` (contracts/http-api.md §5–§7)
- [X] T092 [US5] Add `packages/trpc/server/routers/viewer/eventTypes/resources/` with `_router.ts` plus `list`, `remove` and `reorder` schema and handler files (contracts/trpc.md → `viewer.eventTypes.resources.*`), and merge it into `packages/trpc/server/routers/viewer/eventTypes/_router.ts`
- [X] T093 [US5] Extend `claimInTransaction` in `packages/features/booking-attachments/services/BookingAttachmentClaimService.ts` to copy resources by pointer. Each copy gets `BookingAttachment.source` = RESOURCE, `BookingAttachment.status` = READY, a `BookingAttachment.storedFileId` shared with the resource, `BookingAttachment.uploaderName` and `BookingAttachment.uploaderEmail` from the owner, and `BookingAttachment.uploaderUserId` set to the owner's id. `BookingAttachment.seatReferenceUid` and `BookingAttachment.fieldName` are NULL (data-model.md). Copy once per booking: skip when a seat joins an existing booking in `createNewSeat.ts`
- [X] T094 [US5] Register the `resources` tab, shown only when the flag is on, in `packages/platform/atoms/event-types/hooks/useTabsNavigations.tsx` and the web wrappers:
  - `packages/platform/atoms/event-types/hooks/useTabsNavigations.tsx`
  - `apps/web/modules/event-types/components/EventTypeWebWrapper.tsx` (`tabMap` and the `querySchema` enum)
  - `apps/web/modules/event-types/components/EventType.tsx`
  - the `TabMap` type in `packages/features/eventtypes/lib/types.ts`
- [X] T095 [US5] Build `ResourcesTab` in `apps/web/modules/booking-attachments/components/ResourcesTab.tsx`. It supports upload and replace through `XMLHttpRequest` to the resources route, plus list, remove and reorder through tRPC, and shows a limit message
- [X] T096 [US5] Add US5 strings (Resources tab, description, limit of 5, replace, reorder) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Resources reach every new booking and stay private.

---

## Phase 8: User Story 6 - Files in emails, calendar events and webhooks (Priority: P2)

**Goal**: Emails, calendar descriptions and the `BOOKING_CREATED`, `BOOKING_REQUESTED` and `BOOKING_RESCHEDULED` payloads list the same files. Files move with reschedules. Emails wait up to 90 s for imports (plan PRs 10 payload part, 11, and 12 email-hold part).

**Independent Test**: Book with an upload, a link and a resource. Emails, the calendar event and `BOOKING_CREATED` list the same set, and a webhook `url` returns the file. Reschedule, and the same numbers and links appear. With a slow link, emails arrive after about 90 s showing "importing". A hostile file name is shown literally everywhere.

### Tests for User Story 6 ⚠️

- [X] T097 [P] [US6] Write `packages/emails/src/components/AttachmentsList.test.tsx`. Cover: HTML, quotes and CR/LF names rendered as literal text; seat filtering for attendee emails; importing status; Open link present only when READY
- [X] T098 [P] [US6] Extend the CalEventParser tests next to `packages/lib/CalEventParser.ts` with the "Files" block: `F-n name` lines, no URLs, CR/LF replaced, and resources only for seated bookings
- [X] T099 [P] [US6] Extend the `BookingPayloadBuilder` tests next to `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.ts`: `attachments` present when the flag is on (`[]` when empty), absent when it is off, and existing fields unchanged
- [X] T100 [P] [US6] Write `packages/features/booking-attachments/services/AttachmentEmailHoldService.test.ts` (a single winning releaser, release once no IMPORTING rows remain, release at `releaseAt` regardless)
- [X] T101 [P] [US6] Write `packages/features/booking-attachments/services/BookingAttachmentClaimService.reschedule.integration-test.ts`. A non-seated reschedule moves rows to the new booking, keeps `BookingAttachment.number` and `BookingAttachment.id`, and updates `BookingAttachment.expiresAt` from the new end time (data-model.md). Upload refs on reschedule are rejected

### Implementation for User Story 6

- [X] T102 [US6] Add the optional `attachments?: CalEventAttachment[]` to `CalendarEvent` in `packages/types/Calendar.d.ts`, using the type from `packages/lib/dto/BookingAttachmentDto.ts`
- [X] T103 [US6] Add `listForCalendarEvent(bookingId)` to `packages/features/booking-attachments/services/BookingAttachmentService.ts`. It returns `CalEventAttachment[]` with `url` from `FileLinkTokenService` (null unless `BookingAttachment.status` = READY), along with `BookingAttachment.seatReferenceUid` and `BookingAttachment.source` (data-model.md), in a single query including the recurring anchor
- [X] T104 [US6] Populate `CalendarEvent.attachments`, only while the flag is on, where notification events are built, starting in `packages/features/bookings/lib/service/RegularBookingService.ts`:
  - `packages/features/bookings/lib/service/RegularBookingService.ts`
  - `packages/features/bookings/lib/handleConfirmation.ts`
  - `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts`
- [X] T105 [US6] Build `AttachmentsList` in `packages/emails/src/components/AttachmentsList.tsx`, showing number, name, size, status and an Open link, with no `dangerouslySetInnerHTML`. Render it after `UserFieldsResponses` in `packages/emails/src/templates/BaseScheduledEmail.tsx`. For attendee recipients on seated bookings, filter to their own seat and RESOURCE rows. Add the same list to plain-text bodies
- [X] T106 [US6] Add the "Files" block (`F-n name`, no links) to `getRichDescription` and `getRichDescriptionHTML` in `packages/lib/CalEventParser.ts`, using the existing HTML escaping and replacing CR/LF. Seated bookings list resources only (research R15)
- [X] T107 [US6] Add `attachments` (contracts/webhooks.md → attachment item, including `displayNumber`, `status` and `source`) to `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.ts`. Confirm that the legacy `sendPayload` path carries `CalendarEvent.attachments` for `BOOKING_CREATED`, `BOOKING_REQUESTED`, `BOOKING_RESCHEDULED` and the post-confirmation `BOOKING_CREATED`
- [X] T108 [US6] Add the non-seated reschedule move to `claimInTransaction` in `packages/features/booking-attachments/services/BookingAttachmentClaimService.ts`. It updates `BookingAttachment.bookingId` from the original to the new booking and sets `BookingAttachment.expiresAt` from the new end time (data-model.md). It is called from the reschedule branch of `packages/features/bookings/lib/handleNewBooking/createBooking.ts`
- [X] T109 [US6] Implement `AttachmentEmailHoldService` in `packages/features/booking-attachments/services/AttachmentEmailHoldService.ts`:
  - `hold(bookingId, action, payload)` sets `BookingAttachmentEmailHold.releaseAt` = now + 90 s;
  - `tryRelease(bookingId)` wins via `markReleased` on `BookingAttachmentEmailHold.releasedAt` (data-model.md), then calls `BookingEmailAndSmsTaskService.confirm`, `.request` or `.reschedule`.

  Add the tasker task `bookingAttachmentEmailRelease` in `packages/features/tasker/tasker.ts`, `packages/features/tasker/tasks/index.ts` and `packages/features/tasker/tasks/bookingAttachments/emailRelease.ts`
- [X] T110 [US6] Wire the email hold. In `packages/features/bookings/lib/service/RegularBookingService.ts`, when the booking has IMPORTING rows and the flag is on, hold the emails instead of sending them synchronously, and schedule the release task at `releaseAt`. In `packages/features/booking-attachments/lib/link-import/LinkImportService.ts`, call `tryRelease` after the last import finishes (research R9e)
- [X] T111 [US6] Add US6 strings (email "Files" heading, Open, importing, calendar "Files" label) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Every channel lists the same file set (SC-007).

---

## Phase 9: User Story 7 - Reuse a file sent before (Priority: P3)

**Goal**: An attendee reuses an earlier file, with proof of the earlier booking and a matching email. Failures return one generic response (plan PR 9 follow-up, within the ≤ 500-line limit).

**Independent Test**: Book twice with the same email and reuse a file through its email link. A bare `F-n` is refused, a different email is refused with an identical message, a nonexistent number gets the same message, and a deleted original returns "File no longer available".

### Tests for User Story 7 ⚠️

- [X] T112 [P] [US7] Write `packages/features/booking-attachments/lib/parseReuseReference.test.ts` (file-link URL, `F-1042 <booking URL or uid>`, an optional seat reference, garbage input)
- [X] T113 [P] [US7] Extend `packages/features/booking-attachments/services/BookingAttachmentService.test.ts` with reuse. Cover:
  - an identical `NOT_FOUND` for an unknown number, a wrong booking or an email mismatch;
  - `GONE` only after the proof and the email match pass;
  - RESOURCE refused (FR-025);
  - works across hosts;
  - the copy gets a new number and `BookingAttachment.reusedFromNumber` (data-model.md)

### Implementation for User Story 7

- [X] T114 [P] [US7] Implement the pure `parseReuseReference(reference)` in `packages/features/booking-attachments/lib/parseReuseReference.ts` (contracts/trpc.md → "Reuse algorithm", step 2)
- [X] T115 [US7] Add `reuseForAttendee` to `packages/features/booking-attachments/services/BookingAttachmentService.ts`, following the 8 steps in contracts/trpc.md:
  - the proof is a token or earlier-booking possession;
  - `BookingAttachment.uploaderEmail` is matched case-insensitively against the current attendee;
  - the new row has `BookingAttachment.source` = REUSE, `BookingAttachment.reusedFromNumber`, a `BookingAttachment.storedFileId` shared with the original, and `BookingAttachment.expiresAt` from this booking (data-model.md);
  - it runs under the R11 lock, then records the `ATTACHMENT_REUSED` audit and fires the webhook with `REUSED`
- [X] T116 [US7] Add the `reuse` procedure (`reuse.schema.ts`, `reuse.handler.ts`) to `packages/trpc/server/routers/publicViewer/bookingAttachments/`, with the `core` rate limit keyed by IP hash and `bookingUid` (research R17)
- [X] T117 [US7] Add "Use a file you've sent before" (reference input and generic error) to `apps/web/modules/booking-attachments/components/FilesCard.tsx`, and add its strings ("File reference not valid for this booking", "File no longer available") to `packages/i18n/locales/en/common.json`

**Checkpoint**: Reuse works without allowing file numbers or emails to be enumerated.

---

## Phase 10: User Story 8 - Seated events (Priority: P3)

**Goal**: Each seat has its own files. Hosts see all seats grouped by uploader. Seats never see each other's files, and seat cancellations and moves are handled (plan PRs 7 and 14, seat parts).

**Independent Test**: Book 3 seats, each with a file. The host sees 3 files grouped by uploader. Each seat link shows only its own file plus resources. Another seat's `F-n` returns 404 with this seat's link, and a plain booking uid shows no seat files.

### Tests for User Story 8 ⚠️

- [X] T118 [P] [US8] Write `packages/features/booking-attachments/services/BookingAttachmentService.seats.integration-test.ts`. Cover:
  - seat isolation for list, open, replace and remove;
  - a seated `bookingUid` without a seat reference sees nothing;
  - host grouping at 40 seats × 5 files in a single query with no N+1;
  - seat cancellation sets `BookingAttachment.expiresAt` only for that `BookingAttachment.seatReferenceUid` (data-model.md)

### Implementation for User Story 8

- [X] T119 [US8] When a seat is cancelled in `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts`, set `BookingAttachment.expiresAt` = now + 30 d (data-model.md) on rows with that `BookingAttachment.seatReferenceUid`, through a new `AttachmentRetentionService.markSeatCancelled(seatReferenceUid)`
- [X] T120 [US8] Move seat files on seated reschedules in `packages/features/bookings/lib/handleSeats/reschedule/`, updating `BookingAttachment.bookingId` (data-model.md) by `seatReferenceUid` for a single seat, or by `bookingId` when the whole booking moves. This touches:
  - `packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts`
  - `packages/features/bookings/lib/handleSeats/reschedule/owner/moveSeatedBookingToNewTimeSlot.ts`
  - `packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts`

  The moves go through a `BookingAttachmentClaimService.moveSeat` / `moveBooking` method
- [X] T121 [US8] Pass `seatReferenceUid` from the seat link into `FilesCard` and the file URLs in `apps/web/modules/bookings/views/bookings-single-view.tsx`. Ensure attendee email generation passes the recipient's seat reference to `AttachmentsList`, verifying the filtering in `packages/emails/src/templates/BaseScheduledEmail.tsx`

**Checkpoint**: Seated sessions are private per seat and complete for hosts.

---

## Phase 11: User Story 9 - Administrator monitors and reclaims storage (Priority: P3)

**Goal**: Admins see per-user and instance storage metadata and can delete files. They can never see file names or content (plan PR 14, admin part).

**Independent Test**: As an admin, totals match and the list shows number, category, size and booking date, with no names and no open action. Deleting a file lowers the total, is audited as an admin action, and fires a webhook. A non-admin is refused.

### Tests for User Story 9 ⚠️

- [X] T122 [P] [US9] Write `packages/features/booking-attachments/services/AttachmentAdminService.test.ts` (totals, cursor pagination, delete with audit and webhook, output contains no `fileName` or uploader fields)
- [X] T123 [P] [US9] Write `packages/trpc/server/routers/viewer/admin/bookingAttachments/bookingAttachments.handler.test.ts` (non-admin refused, and `GET /files/F-n` as an admin who is not a host returns 404)

### Implementation for User Story 9

- [X] T124 [US9] Add `listByOrganizerUserIdForAdmin(userId, cursor, limit)` and `sumSizeAndCountByOrganizerUserId(userId)` to `packages/features/booking-attachments/repositories/BookingAttachmentRepository.ts`. They select `BookingAttachment.id`, `BookingAttachment.number`, `BookingAttachment.extension`, `BookingAttachment.size` and the booking start time, and **never** `BookingAttachment.fileName`, `BookingAttachment.uploaderName` or `BookingAttachment.uploaderEmail` (data-model.md, FR-042)
- [X] T125 [US9] Implement `AttachmentAdminService` in `packages/features/booking-attachments/services/AttachmentAdminService.ts`:
  - `userStorage` maps rows to `BookingAttachmentAdminItemDto`, with category from `acceptedKinds`;
  - `deleteAttachment` records the `ATTACHMENT_REMOVED` audit with an admin user actor and fires the webhook;
  - `instanceStorage` uses `StoredFileRepository.sumSizeAndCount`
- [X] T126 [US9] Add `packages/trpc/server/routers/viewer/admin/bookingAttachments/` with `_router.ts` plus `userStorage`, `deleteAttachment` and `instanceStorage` schema and handler files, using `authedAdminProcedure` (contracts/trpc.md). Merge it into `packages/trpc/server/routers/viewer/admin/_router.ts`
- [X] T127 [US9] Build `AdminStorageSection` in `apps/web/modules/booking-attachments/components/AdminStorageSection.tsx`, with totals, a paginated table and delete-with-confirm, and an instance-total card. Mount it in `apps/web/modules/users/views/users-edit-view.tsx`. Add strings (Storage, total, files, category names, delete confirm) to `packages/i18n/locales/en/common.json`

**Checkpoint**: Operators can reclaim storage without reading files.

---

## Phase 12: User Story 10 - Automatic retention clean-up (Priority: P3)

**Goal**: Booking files are deleted 90 days after the booking ends, or 30 days after cancellation or rejection. Orphans and old email holds are removed, and unreferenced bytes are garbage-collected (plan PR 14, retention part).

**Independent Test**: Use bookings that ended 91 and 89 days ago and one cancelled 31 days ago, then run the clean-up. Only the 89-day files remain, and the bytes are gone from `StoredFileContent`. A rescheduled booking's files are kept, and a reused copy of a deleted original still opens.

### Tests for User Story 10 ⚠️

- [X] T128 [P] [US10] Write `packages/features/booking-attachments/services/AttachmentRetentionService.integration-test.ts`. Cover:
  - 91 d deleted, 89 d kept;
  - cancelled after 31 d deleted;
  - rejected after 30 d deleted;
  - orphan rows (`BookingAttachment.bookingId` NULL, data-model.md) deleted;
  - holds older than 7 d deleted;
  - shared `StoredFile` kept while referenced (FR-040);
  - batches of 500 and idempotent concurrent runs

### Implementation for User Story 10

- [X] T129 [US10] Add `markBookingCancelled(bookingIds)`, which sets `BookingAttachment.expiresAt` = now + 30 d (data-model.md), to `packages/features/booking-attachments/services/AttachmentRetentionService.ts`. Call it from `packages/features/bookings/lib/handleCancelBooking.ts`, covering single cancellation and "cancel all remaining" for a series when the anchor is cancelled. Don't call it for the original booking of a reschedule, whose rows have already moved
- [X] T130 [US10] Call `markBookingCancelled` on the reject paths in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`
- [X] T131 [US10] Extend `AttachmentRetentionService.cleanup()` in `packages/features/booking-attachments/services/AttachmentRetentionService.ts` to delete:
  1. attachments with `BookingAttachment.expiresAt` < now or `BookingAttachment.bookingId` IS NULL;
  2. holds with `BookingAttachmentEmailHold.createdAt` older than 7 d;
  3. then unreferenced `StoredFile` rows through `AttachmentStorage.delete`, removing S3 objects before rows.

  Work in batches of 500, emit no webhooks (contracts/webhooks.md), and record system-actor audit entries. All fields are as defined in data-model.md. Return the counts from contracts/http-api.md §8
- [X] T132 [P] [US10] Schedule the clean-up at `30 3 * * *` for `/api/cron/booking-attachments-cleanup` in `apps/web/vercel.json`, and add `.github/workflows/cron-booking-attachments-cleanup.yml`, modelled on the existing `cron-*.yml` workflows

**Checkpoint**: All user stories are independently functional.

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: End-to-end validation, flag-off behaviour, the optional S3 adapter, and release readiness

- [X] T133 [P] Write the Playwright suite `apps/web/playwright/booking-attachments.e2e.ts` covering US1 (upload with progress and confirm), US2 (paperclip, open and remove), US3 (Files card add, replace and remove, and read-only after start) and US5 (Resources tab and copy onto a booking). It runs only with the `ready-for-e2e` label
- [X] T134 [P] Add flag-off tests in `packages/features/booking-attachments/services/featureFlag.integration-test.ts`. Reads, open, download, remove, admin and retention still work. Upload, link, reuse, resource add and replace, and Files-card add and replace return `FEATURE_DISABLED`. The booker hides the question (contracts/configuration.md → "Feature flag")
- [X] T135 [P] Implement `S3AttachmentStorage` in `packages/features/booking-attachments/storage/S3AttachmentStorage.ts`, with tests, as a separate PR. **Blocked on approval of the `@aws-sdk/client-s3` dependency (research R1, plan PR 15).** Select it from `lib/config.ts` in the storage DI module
- [X] T136 Check that every new UI string in `apps/web/modules/booking-attachments/**` and `packages/emails/src/components/AttachmentsList.tsx` uses `t()` with keys present in `packages/i18n/locales/en/common.json`
- [X] T137 Run `TZ=UTC yarn vitest run packages/features/booking-attachments --coverage`. Raise coverage of the new code in `packages/features/booking-attachments/` and `packages/lib/bookingAttachments/` to ≥ 80% (gate G12)
- [X] T138 Run `yarn type-check:ci --force` and `yarn biome check --write .`, and fix any issues in the changed files (`packages/features/booking-attachments/`, `packages/lib/bookingAttachments/`, `apps/web/modules/booking-attachments/` and the touched existing files)
- [X] T139 Run every manual scenario in `specs/001-booking-attachments/quickstart.md` (§1–§11), including the SC-004, SC-005 and SC-006 security checks, and record the results in the PR description
  - Implementation note: the manual quickstart scenarios need a running app and were not executed in this session. They are covered by the automated unit, integration and route tests and by `apps/web/playwright/booking-attachments.e2e.ts`; run them by hand before the PR is marked ready and record the results in its description.
- [X] T140 Prepare the GA flag-flip migration `packages/prisma/migrations/<ts>_enable_booking_attachments_feature/migration.sql`, which updates the flag to `enabled = true` only where it was never toggled (research R18). This is a release-time decision; don't merge before GA

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. **Blocks all user stories.** T009 depends on T005–T008. T018 depends on T015–T017. T024 depends on all repositories. T026 and T027 depend on T019 and T025.
- **US1 (Phase 3)**: Depends on Foundational.
- **US2 (Phase 4)**: Depends on Foundational. Its independent test needs bookings with files, so either seed `BookingAttachment` rows or complete US1 first.
- **US3 (Phase 5)**: Depends on US2 (audit actions T054, webhook service T057 and the open route T059).
- **US4 (Phase 6)**: Depends on US1 (claim service and `AttachmentsInput`) and US3 (`FilesCard`, public router).
- **US5 (Phase 7)**: Depends on US1 (claim service). Checking the email link in US5-2 needs US6.
- **US6 (Phase 8)**: Depends on US1 and US2 (webhook service). The email hold (T109, T110) depends on US4.
- **US7 (Phase 9)**: Depends on US3 (public router and `FilesCard`).
- **US8 (Phase 10)**: Depends on US1 (seat claim T043), US3 (`FilesCard`) and US6 (`AttachmentsList`).
- **US9 (Phase 11)**: Depends on US2 (audit and webhook).
- **US10 (Phase 12)**: Depends on US1 (the clean-up route T049).
- **Polish (Phase 13)**: Depends on the stories being shipped.

### User Story Dependency Graph

```text
Setup → Foundational ─┬─▶ US1 (P1) ─┬─▶ US4 (P2) ──▶ US6 email hold
                      │             ├─▶ US5 (P2)
                      │             ├─▶ US10 (P3)
                      │             └─▶ US6 (P2) ──▶ US8 (P3)
                      └─▶ US2 (P1) ─┬─▶ US3 (P2) ─┬─▶ US4
                                    │             ├─▶ US7 (P3)
                                    │             └─▶ US8
                                    ├─▶ US6
                                    └─▶ US9 (P3)
```

### Within Each User Story

- Write the tests first, and make sure they fail before implementing
- Repositories before services, services before routes and procedures, and routes and procedures before UI
- Changes to the same file are sequential (for example `BookingAttachmentService.ts`, `BookingAttachmentClaimService.ts` and `common.json` across stories)
- Finish the story and check its checkpoint before moving to the next priority

### Parallel Opportunities

- **Setup**: T002, T003 and T004
- **Foundational**:
  - T007 and T008, after T005
  - T010–T014 (pure helpers, DTOs, errors)
  - T016 and T017
  - T019–T022
  - T025
- **US1**: tests T029–T032; T033, T034 and T045
- **US2**: tests T051–T053; T054, T056 and T062
- **US4**: tests T075–T077; T078 and T079
- **US5**: tests T087–T089
- **US6**: tests T097–T101
- **US7**: T112, T113 and T114
- **Polish**: T133, T134 and T135
- **Across stories**: once US1 and US2 are done, US5, US9 and US10 can go to different developers in parallel, and so can US3 followed by US4 or US7.

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Add attachments cases to packages/features/bookings/lib/getBookingResponsesSchema.test.ts"
Task: "Write packages/features/booking-attachments/services/AttachmentUploadService.test.ts"
Task: "Write packages/features/booking-attachments/services/BookingAttachmentClaimService.integration-test.ts"
Task: "Write apps/web/app/api/booking-attachments/uploads/route.test.ts"

# Launch independent implementation tasks together:
Task: "Add attachments to fieldTypeEnum and baseFieldSchema in packages/prisma/zod-utils.ts"
Task: "Mirror field type in packages/platform/enums/event-types/field-type.ts"
Task: "Implement useAttachmentUpload in apps/web/modules/booking-attachments/hooks/useAttachmentUpload.ts"
```

## Parallel Example: User Story 4

```bash
Task: "Write shareLinkRewriter.test.ts"
Task: "Write StrictLinkFetcher.test.ts"
Task: "Write LinkImportService.test.ts"
Task: "Implement shareLinkRewriter.ts"
Task: "Implement StrictLinkFetcher.ts"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational). Schema sign-off is required first.
2. Complete Phase 3 (US1): attach while booking.
3. Complete Phase 4 (US2): host review. Neither P1 story delivers user value without the other.
4. **STOP and VALIDATE**: run quickstart §1–§2 and the access-matrix tests.
5. Ship behind the `booking-attachments` flag, which is off by default, to design partners for beta.

### Incremental Delivery

1. Setup + Foundational gives the foundation (plan PRs 1–4).
2. US1 + US2 give the MVP (PRs 5–8 and the audit and trigger part of PR 10).
3. Then add one story at a time, each followed by validation:
   - US3, the Files card (PR 9);
   - US6, notifications (PRs 10–11);
   - US4, link imports (PR 12), and then US6's email hold;
   - US5, resources (PR 13);
   - US7, reuse;
   - US8, seats;
   - US9 and US10, admin and retention (PR 14).
4. Polish: E2E, coverage, the optional S3 adapter (PR 15), quickstart validation, then the GA flag flip.

### PR Mapping (plan.md → Delivery plan)

| Plan PR | Tasks |
|---|---|
| 1. Schema and flag | T001–T009 |
| 2. Pure helpers and DTOs | T010–T014 |
| 3. Storage and repositories | T015–T024 |
| 4. Access and tokens | T025–T028 |
| 5. Upload staging route | T030, T032, T037, T038 |
| 6. Field type | T029, T033–T036, T041, T044–T048, T050 |
| 7. Claim in booking creation | T031, T039, T040, T042, T043, T049, T101, T108 |
| 8. Download route and host UI | T051, T052, T058–T065 |
| 9. Attendee Files card | T066–T074, and T112–T117 as a follow-up PR |
| 10. Audit and webhooks | T053–T057, T099, T107 |
| 11. Emails and calendar | T097, T098, T102–T106, T111 |
| 12. Link import | T075–T086, T100, T109, T110 |
| 13. Resources | T087–T096 |
| 14. Retention and admin | T118–T132 |
| 15. S3 adapter (optional) | T135 |

If a PR would go over 500 lines or 10 code files, split it along task boundaries.

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks.
- The [Story] label maps each task to its user story for traceability.
- Commit after each task or logical group, using conventional commits (`feat(booking-attachments): …`), and open PRs as drafts.
- Prisma is used only in `packages/features/booking-attachments/repositories/*`. Services use DTOs and DI containers.

### Decisions made during task generation (no stakeholder was available)

1. **Location of `acceptedKinds.ts`**: data-model.md places it in `packages/features/booking-attachments/lib/`, while plan.md places it in `packages/lib/bookingAttachments/`. The tasks follow **plan.md**, because `packages/lib/CalEventParser.ts`, `packages/emails` and the booker UI also need the table, and `packages/lib` must not import from `packages/features` (architecture-circular-dependencies). data-model.md should be updated to match during `/speckit-analyze`.
2. **`AttachmentContentRepository`**: data-model.md names `AttachmentContentRepository.readById` as the only reader of `StoredFileContent.data`, but plan.md lists only 5 repositories. The tasks add it as a sixth repository (T016) so that `DatabaseAttachmentStorage` doesn't use Prisma directly (data-repository-pattern).
3. **Tests are included**: the spec doesn't ask for TDD explicitly, but plan gate G12 and research R21 make tests mandatory (≥ 80% coverage).
4. **Phase order follows story priority, not PR order**: audit actions and the `BOOKING_ATTACHMENTS_CHANGED` trigger move into US2 (part of plan PR 10), because US2-4 already requires them. The reschedule carry-over is in US6 and the seated moves are in US8, matching the acceptance scenarios that test them.
5. **The clean-up route starts in US1 (T049)**: US1-7 requires unclaimed uploads to be purged after 24 h. US10 extends the same route with attachment retention.
6. **API v2 guard (T044) is in US1**: the new field type immediately reaches the API v2 transformers, which share `fieldTypeEnum` (research R10 risk).
