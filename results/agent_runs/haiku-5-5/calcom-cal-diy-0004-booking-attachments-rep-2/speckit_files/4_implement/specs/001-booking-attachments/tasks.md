# Tasks: Booking Attachments

**Input**: Design documents from `/specs/001-booking-attachments/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md's Constitution Check requires unit tests for the pure `lib/` modules, integration tests for repository and service code, and route tests for access control (`testing-coverage-requirements`, 80%+ on new code).

**Organization**: Tasks are grouped by user story (spec.md priorities P1 to P3) so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1 to US8). Setup, Foundational, and Polish tasks have no story label.
- Every task names the file it changes. Where a task implements a constrained field from `data-model.md`, it cites `data-model.md` and the `Entity.field` it implements.

## Gates before merge

- **Schema approval** (CLAUDE.md "Ask first"): T001, T002 and T088 change `packages/prisma/schema.prisma`. Do not merge until a reviewer confirms (plan.md Constitution Check; research.md Decision 1).
- **Enum approval**: T088 adds `WebhookTriggerEvents` and `BookingAuditAction` values. It needs the same confirmation (research.md Decision 19).
- **No new dependencies**: the default storage is Postgres `bytea`. Do not add an S3 SDK (research.md Decision 2).
- **Feature flag**: `booking-attachments` stays off in the seed migration (T003). Turning it on for design partners is a manual step after the last PR, not a code task.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Data model and sequence that every later task depends on (plan PR 1).

- [X] T001 Add the `BookingAttachment` and `BookingAttachmentBlob` models, the `BookingAttachmentSource` and `BookingAttachmentStatus` enums, and their indexes and relations to `packages/prisma/schema.prisma`. Follow `data-model.md` Entities, Enums and Indexes. `BookingAttachment.bookingId` uses `onDelete: Cascade` to `Booking`. `BookingAttachment.blobId` has no cascade. Needs schema approval.
- [X] T002 Create the migration `packages/prisma/migrations/<ts>_booking_attachments/migration.sql`. It creates the tables, enums, unique index on `BookingAttachment.number` and `stagedTokenHash`, the listed indexes, the foreign keys, and `CREATE SEQUENCE booking_attachment_number_seq` (`data-model.md` Sequence; research.md Decision 6). Needs schema approval.
- [X] T003 [P] Create the seed migration `packages/prisma/migrations/<ts>_seed_booking_attachments_feature/migration.sql`. It inserts `Feature { slug: "booking-attachments", enabled: false, type: OPERATIONAL }` with `ON CONFLICT ("slug") DO NOTHING` (`data-model.md` Feature flag row; research.md Decision 16).
- [ ] T004 Run `yarn prisma generate` after T001 and T002, then record a baseline with `yarn type-check:ci --force` on `main` and on this branch so new type errors can be compared (`ci-type-check-first`).

**Checkpoint**: Schema, migration, sequence and flag seed exist, and the generated types build.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Pure libraries, storage port, repository, and DI wiring. No user story can start until this phase is done.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T005 [P] Create `packages/features/booking-attachments/lib/fileTypes.ts`. It holds the extension allowlist (`pdf, doc, docx, xls, xlsx, ppt, pptx, txt, csv, png, jpg, jpeg, gif, webp, heic, svg, zip`), the extension-to-content-type map, and the inline-safe set (PDF, PNG, JPEG, GIF, WebP). The type comes from the extension only (`data-model.md` · `BookingAttachment.contentType`; `data-model.md` Validation rules "Accepted types"; FR-002, FR-016; research.md Decision 10).
- [X] T006 [P] Create `packages/features/booking-attachments/lib/fileName.ts`. It strips path separators and control characters, collapses whitespace, caps length, falls back to the last URL path segment and then `file`, and keeps the extension only if it is allowlisted (`data-model.md` · `BookingAttachment.name`; research.md Decision 11; spec edge case on unsafe names).
- [X] T007 [P] Create `packages/features/booking-attachments/lib/fileNumber.ts`. It formats `F-<n>` and parses it, accepting an optional `F-` prefix and rejecting non-integers (`data-model.md` · `BookingAttachment.number`; FR-011).
- [X] T008 [P] Create `packages/features/booking-attachments/lib/retention.ts`. It computes the cut-off dates: staged 24 h after staging, 90 days after `Booking.endTime`, 30 days after cancellation or rejection, and resources never (`data-model.md` Retention; FR-005, FR-029).
- [X] T009 [P] Create `packages/features/booking-attachments/lib/accessPolicy.ts`. It holds pure rules for who may open, replace, remove and reuse, and the before-start rule (`startTime > now`). Email matching is case-insensitive and trims whitespace (`data-model.md` · `BookingAttachment.uploaderEmail`; `data-model.md` Access rules and Validation "Time"; FR-014, FR-015, FR-019).
- [X] T010 [P] Create `packages/features/booking-attachments/lib/types.ts`. It holds `BookingAttachmentDto` and the source and status string-literal unions, with no Prisma import (`contracts/trpc-procedures.md` Shared output; `data-model.md` Enums; `data-repository-pattern`).
- [X] T011 [P] Create `packages/features/booking-attachments/lib/limits.ts`. It reads `ATTACHMENT_MAX_BYTES` (default `26214400`) and exposes the per-seat cap of 5 and the per-resource-list cap of 5 (`data-model.md` · `BookingAttachment.sizeBytes`; `data-model.md` Validation rules "Size" and "Count"; FR-002, FR-020, FR-023, FR-031).
- [X] T012 [P] Create the port `packages/features/booking-attachments/storage/BlobStorage.ts` with `put`, `get`, `delete` and `size` (research.md Decision 2).
- [X] T013 Create `packages/features/booking-attachments/storage/PrismaBlobStorage.ts`, the default `bytea` adapter. It writes `BookingAttachmentBlob.bytes` and computes `BookingAttachmentBlob.sha256`. It selects only the columns it needs and never returns bytes from list calls (`data-model.md` · `BookingAttachmentBlob.bytes`, `BookingAttachmentBlob.sha256`; research.md Decision 3). Depends on T012.
- [X] T014 Create `packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts`. It uses `select` only, never `include`, and never selects `BookingAttachmentBlob.bytes` in listing methods. Method names follow `data-repository-methods` (for example `findByNumber`, `findByBookingId`, `countByBookingIds`, `claimStagedById`). Business rules stay out of it (depends on T001; `data-prefer-select-over-include`).
- [X] T015 Create `packages/features/booking-attachments/services/BookingAttachmentService.ts` as a skeleton. It has an `IBookingAttachmentServiceDeps` interface and checks the `booking-attachments` flag through `FeaturesRepository.checkIfFeatureIsEnabledGlobally` on write paths only. It throws `ErrorWithCode`, never `TRPCError` (depends on T010, T014; `quality-error-handling`).
- [X] T016 Create the DI wiring under `packages/features/booking-attachments/di/`: `tokens.ts`, `PrismaBookingAttachmentRepository.module.ts`, `PrismaBlobStorage.module.ts`, `BookingAttachmentService.module.ts`, and `BookingAttachmentService.container.ts`. Register the tokens in `packages/features/di/tokens.ts` (depends on T013, T014, T015; `patterns-dependency-injection`).
- [X] T017 [P] Add `packages/features/booking-attachments/tests/fileTypes.test.ts`. Cover every allowlisted extension, a rejected one, the inline-safe set, and that SVG, HTML and ZIP are never inline (FR-002, FR-016).
- [X] T018 [P] Add `packages/features/booking-attachments/tests/fileName.test.ts`. Cover path separators, control characters, empty names, URL-segment fallback, and the `file` fallback (edge case on unsafe names).
- [X] T019 [P] Add `packages/features/booking-attachments/tests/fileNumber.test.ts`, `retention.test.ts` and `accessPolicy.test.ts`. Cover the `F-` prefix, the 24 h and 30 d and 90 d windows, and the case-insensitive email match with the before-start rule.
- [ ] T020 [P] Add `packages/features/booking-attachments/tests/PrismaBookingAttachmentRepository.integration-test.ts`. Cover that the sequence never reuses a value after delete, and that two conditional claims on the same staged id leave exactly one winner (research.md Decision 5, Decision 6).

**Checkpoint**: Foundation ready. User story work can start.

---

## Phase 3: User Story 1 - Attendees attach files while booking (Priority: P1) 🎯 MVP

**Goal**: An Attachments question on an event type. An attendee uploads files or pastes share links while booking, and confirming attaches them with file numbers.

**Independent Test**: On an event type with an Attachments question, book a slot, attach one PDF and paste one share link, then confirm. The booking shows both files with `F-<n>` numbers. Each file can be opened by the host (US2 covers the host side).

### Tests for User Story 1

- [ ] T021 [P] [US1] Add `apps/web/app/api/booking-attachments/stage/route.test.ts`. Cover 403 with the flag off, 400 for a disallowed type (message names the accepted types), 413 over the limit, and 429 from the rate limit (contracts/http-endpoints.md POST stage; FR-033).
- [X] T022 [P] [US1] Add `packages/features/booking-attachments/tests/BookingAttachmentService.stage.test.ts`. Cover the per-booking `maxFiles` limit, the required-question refusal, and the size check against `ATTACHMENT_MAX_BYTES` (data-model.md Validation rules; FR-001, FR-002).
- [ ] T023 [P] [US1] Add `packages/features/booking-attachments/tests/claimStaged.integration-test.ts`. Cover a double submit that attaches a file at most once, and a booking that fails when the claim count does not match the requested ids (research.md Decision 5).
- [X] T024 [P] [US1] Add `packages/features/booking-attachments/tests/shareLinks.test.ts`. Cover Google Drive `/file/d/<id>/view` and `open?id=`, Dropbox `dl=0` to `dl=1`, OneDrive and Box, and unknown URLs passing through unchanged (FR-006; research.md Decision 9).
- [X] T025 [P] [US1] Add `packages/features/booking-attachments/tests/LinkImportService.test.ts` with a mocked fetch. Cover an HTML response (FAILED with the remote status), a redirect to a metadata address (refused), the 25 MB stop, the 60 s timeout, and the 5-hop redirect limit (FR-007, FR-008, FR-009; research.md Decision 8).

### Implementation for User Story 1

- [X] T026 [US1] Add `attachments` to `fieldTypeEnum` in `packages/prisma/zod-utils.ts`, with the question settings: `label` (default "Attachments"), `required` (default false), `maxFiles` (integer 1 to 5, default 3), `allowLinks` (default true). No migration is needed (`data-model.md` · Event type Attachments question; FR-001; research.md Decision 12 for the field).
- [X] T027 [P] [US1] Add the `attachments` field config to `packages/features/form-builder/fieldTypes.ts`, with its props type for the booking form (`data-model.md` · Event type Attachments question).
- [X] T028 [P] [US1] Add the Attachments question settings to the booking-question editor under `apps/web/modules/event-types/`. Fields: label, required toggle, max files select (1 to 5), Allow links toggle (`data-model.md` · Event type Attachments question; FR-001).
- [X] T029 [US1] Implement `BookingAttachmentService.stage` in `packages/features/booking-attachments/services/BookingAttachmentService.ts`. It checks the flag and reads the question from the event type's `bookingFields` (select only). It validates the type, the size and the name, writes the blob, and inserts a `STAGED` row with `number = NULL`. The staged id is 128 random bits, returned to the client, and only its SHA-256 is stored in `stagedTokenHash` (`data-model.md` · `BookingAttachment.stagedTokenHash`, `BookingAttachment.name`, `BookingAttachment.sizeBytes`, `BookingAttachment.contentType`, `BookingAttachment.uploaderName`, `BookingAttachment.uploaderEmail`, `BookingAttachment.status`; research.md Decision 4).
- [X] T030 [US1] Add the route `apps/web/app/api/booking-attachments/stage/route.ts` (POST, multipart). It refuses `Content-Length` above the limit with 413 before reading the body, caps the stream, applies `checkRateLimitAndThrowError` keyed by client IP, and returns 201, 400, 409, 413, 429 or 503. Use `defaultResponderForAppDir` (contracts/http-endpoints.md; research.md Decision 20). Depends on T029.
- [X] T031 [US1] Add the route `apps/web/app/api/booking-attachments/stage/[stagedId]/route.ts` (DELETE). It requires a matching `uploaderEmail` and returns 204. Unknown or claimed ids return 404 with no hint which (contracts/http-endpoints.md DELETE stage). Depends on T029.
- [X] T032 [US1] Implement `claimStaged(tx, ...)` in `BookingAttachmentService`, inside the booking transaction. Each claim is one conditional update: `bookingId` set, `number = nextval('booking_attachment_number_seq')`, `status = READY`, with `WHERE id = ? AND status = STAGED AND bookingId IS NULL`. Throw if the updated count does not match the requested count (`data-model.md` · `BookingAttachment.number`, `BookingAttachment.bookingId`, `BookingAttachment.status`; research.md Decisions 5 and 6). Depends on T014, T029.
- [X] T033 [US1] Enforce the question's `maxFiles` per booking and the `required` flag at claim time. The refusal names the limit (`data-model.md` · Event type Attachments question `maxFiles`, `required`; FR-001; spec US1 acceptance 4 and 6). Depends on T032.
- [X] T034 [US1] Accept `attachmentStagedIds` and `attachmentLinks` in `packages/features/bookings/lib/bookingCreateBodySchema.ts`. Validate them in the service, not in the route (research.md Decision 12).
- [X] T035 [US1] Call `claimStaged` and the link creation inside the booking creation transaction in the booking creation handler under `packages/features/bookings/lib/` (the handler that opens the create transaction; confirm the file at implementation). Depends on T032, T034.
- [X] T036 [US1] Write only the attachment count and the question label into `Booking.responses`. Staged ids and link URLs stay out of `responses`, so webhooks, emails and the bookings list cannot expose them (research.md Decision 12; FR-015).
- [X] T037 [US1] Add the server-side required check to the booking creation schema: when the Attachments question is `required` and no file or link is present, refuse the booking and report the question (spec US1 acceptance 6). Depends on T034.
- [X] T038 [US1] Add `packages/features/booking-attachments/lib/shareLinks.ts`. It converts Google Drive, Dropbox, OneDrive and Box share links to direct-download URLs and passes other URLs through unchanged (`data-model.md` · `BookingAttachment.sourceUrl`; FR-006; research.md Decision 9). Depends on T024's test file.
- [X] T039 [US1] Add `packages/features/booking-attachments/services/LinkImportService.ts`. It calls `validateUrlForSSRF` (async) on the first URL and on every redirect hop, follows at most 5 hops, applies a 60 s timeout and a 25 MB stream cap, takes the file name from `Content-Disposition` or the last URL segment, and sets `FAILED` with `failureReason` for any refusal (`data-model.md` · `BookingAttachment.failureReason`, `BookingAttachment.sizeBytes`, `BookingAttachment.status`; FR-007, FR-008, FR-009; research.md Decisions 7 and 8). Depends on T006, T038.
- [X] T040 [US1] Create LINK rows as `PENDING_IMPORT` with `sourceUrl` set at claim time, then run `LinkImportService` in-process after the booking commits (`data-model.md` · `BookingAttachment.source` = LINK, `BookingAttachment.status` = PENDING_IMPORT, `BookingAttachment.sourceUrl`; FR-010). Depends on T035, T039.
- [X] T041 [US1] Add the Tasker task `packages/features/tasker/tasks/bookingAttachmentImport.ts`. It validates the payload with Zod, loads the container through a dynamic import, and calls `LinkImportService`. Register it with its retry settings in `packages/features/tasker/tasks/index.ts` (`patterns-trigger-dev`; research.md Decision 7). Depends on T039.
- [X] T042 [US1] In `packages/features/bookings/lib/BookingEmailSmsHandler.ts`, wait for pending imports for up to 90 s, then enqueue T041 for any row still `PENDING_IMPORT` (FR-010; research.md Decision 7). Depends on T040, T041.
- [X] T043 [US1] Add the attendee procedure `bookingAttachments.importLink` in `packages/trpc/server/routers/viewer/bookingAttachments/`. It replaces a `FAILED` link with a new URL, is rate-limited, and returns the DTO (contracts/trpc-procedures.md; FR-009, FR-033). Depends on T039.
- [X] T044 [US1] Add the attendee procedure `bookingAttachments.listForBooking` in `packages/trpc/server/routers/viewer/bookingAttachments/`. It returns DTOs only, never `sourceUrl` of other people's files, `attendeeId`, `sourceAttachmentId`, or bytes. Register the router in `packages/trpc/server/routers/viewer/_router.tsx` (contracts/trpc-procedures.md; `data-prefer-select-over-include`).
- [X] T045 [P] [US1] Add `apps/web/modules/booking-attachments/components/AttachmentsField.tsx`. It starts each upload on selection, shows progress, rejects a disallowed type before upload with a message naming the accepted types, shows the `maxFiles` limit, and keeps Confirm disabled until every upload has finished or failed (FR-004; spec US1 acceptance 2, 4, 5).
- [X] T046 [P] [US1] Add `apps/web/modules/booking-attachments/hooks/useStageUpload.ts`. It sends the upload to the stage route with progress reporting and calls the DELETE route to remove a staged file (contracts/http-endpoints.md; FR-004).
- [X] T047 [US1] Register `AttachmentsField` in the form-builder field renderer under `packages/features/form-builder/`, and send `attachmentStagedIds` and `attachmentLinks` from the booker's submit. Depends on T027, T045, T046.
- [X] T048 [P] [US1] Add `apps/web/modules/booking-attachments/components/FilesCard.tsx` in its attendee read-only form. It lists name, size, `F-<n>`, uploader name and email, and shows "Couldn't fetch" with `failureReason` for a failed link, with a retry that calls `importLink`. Mount it on the attendee booking page (FR-013; FR-009; SC-008). Depends on T044.
- [X] T049 [US1] Add every new US1 UI string and error message to `packages/i18n/locales/en/common.json` (CLAUDE.md "Add translations").

**Checkpoint**: User Story 1 works end to end. An attendee can attach files and links, and the booking shows them with numbers.

---

## Phase 4: User Story 2 - Hosts review, open and download a booking's files (Priority: P1)

**Goal**: Hosts see which bookings have files, open or download any of them, and remove a file.

**Independent Test**: Use a booking with files from US1. As the signed-in host, the bookings list shows a count, Open opens the PDF in a new tab, Download saves identical bytes, and Remove deletes one file.

### Tests for User Story 2

- [ ] T050 [P] [US2] Add `apps/web/app/api/booking-attachments/[number]/route.test.ts`. Cover identical 404 bodies for no uid, a wrong-booking uid, and an unrelated signed-in user. Cover 200 for the organizer with no uid, and the `F-` prefix (contracts/http-endpoints.md GET; FR-015; SC-007).
- [X] T051 [P] [US2] Add `packages/features/booking-attachments/tests/downloadHeaders.test.ts`. Cover the inline-versus-attachment rule by server-derived type, `nosniff`, `Content-Security-Policy: sandbox`, `Cache-Control: private, no-store`, and the RFC 5987 file name (FR-016; research.md Decision 10).
- [ ] T052 [P] [US2] Add `packages/features/booking-attachments/tests/BookingAttachmentService.host.integration-test.ts`. Cover host remove, that the number is not reused, and that the blob is removed only when no attachment still references it (`data-model.md` · `BookingAttachmentBlob` invariant; FR-011).

### Implementation for User Story 2

- [X] T053 [US2] Add `packages/features/booking-attachments/lib/downloadHeaders.ts`. It builds the response headers. Inline only for PDF, PNG, JPEG, GIF and WebP by `BookingAttachment.contentType` from the server map. Every other type is `attachment` (`data-model.md` · `BookingAttachment.contentType`; FR-016; research.md Decision 10).
- [X] T054 [US2] Implement `BookingAttachmentService.getForOpen(number, { bookingUid, sessionUserId })` using `accessPolicy`. A missing file, a wrong-booking file, and an unauthorized caller all throw the same not-found error (`data-model.md` Access rules; FR-015; research.md Decision 15).
- [X] T055 [US2] Add the route `apps/web/app/api/booking-attachments/[number]/route.ts` (GET). It parses the number, reads `?booking=` and the session, calls T054 and T053, and returns the bytes or the shared 404 (contracts/http-endpoints.md GET). Depends on T053, T054.
- [X] T056 [US2] Add the host procedure `bookingAttachments.host.listForBooking` under `packages/trpc/server/routers/viewer/bookingAttachments/host/`. It checks that the caller is the organizer or an assigned host, and returns every seat's files together (contracts/trpc-procedures.md; FR-017, FR-024).
- [X] T057 [US2] Implement the host remove in `BookingAttachmentService`, with `host.remove` in the router. It deletes the row and removes the blob when nothing references it. The audit entry for the removal is written in T089, after the enum values land in T088 (`data-model.md` · `BookingAttachmentBlob` invariant; FR-017; research.md Decision 19).
- [ ] T058 [P] [US2] Add the bookings-list indicator in `apps/web/modules/bookings/views/bookings-view.tsx`, with a `countByBookingIds` repository method that selects only the count (FR-017; spec US2 acceptance 1; `data-prefer-select-over-include`).
- [X] T059 [P] [US2] Add `apps/web/modules/booking-attachments/components/HostFilesPanel.tsx` to the host booking details view. It has Open (new tab to the GET route), Download, and Remove. Locate the view at implementation (FR-017; spec US2 acceptance 2 to 4).
- [X] T060 [US2] Add the US2 strings to `packages/i18n/locales/en/common.json`.

**Checkpoint**: The host can find, open, download and remove a booking's files. Access checks pass the route tests.

---

## Phase 5: User Story 3 - Attendees review, replace and remove their files until the meeting (Priority: P2)

**Goal**: On the booking page, an attendee can add, replace or remove files they uploaded, until the booking starts.

**Independent Test**: Open a booking page as the attendee, replace an uploaded file, and check that it keeps its number and the host sees the new version. After the start time, changes are refused.

### Tests for User Story 3

- [X] T061 [P] [US3] Add `packages/features/booking-attachments/tests/BookingAttachmentService.edit.test.ts`. Cover that replace keeps the number, that another attendee's file cannot be changed, that changes are refused after start, and that a removed number is not reused (FR-013, FR-014; spec US3 acceptance 1 to 3).

### Implementation for User Story 3

- [X] T062 [US3] Implement `replace(bookingUid, number, uploaderEmail, stagedId)` in `BookingAttachmentService`. It checks `accessPolicy` (uploader or host). If the blob is not shared, it overwrites `BookingAttachmentBlob.bytes` in place; otherwise it creates a new blob and repoints `blobId`. It updates `name`, `sizeBytes`, `contentType` and `uploaderName`, keeps `number`, and sets `status = READY` (`data-model.md` · `BookingAttachment.number`, `BookingAttachment.blobId`, `BookingAttachment.name`, `BookingAttachment.sizeBytes`, `BookingAttachment.contentType`, `BookingAttachmentBlob.bytes`; FR-013).
- [X] T063 [US3] Implement `remove(bookingUid, number, uploaderEmail)` in `BookingAttachmentService`, with blob cleanup. The number is not reused (`data-model.md` · `BookingAttachment.number`; FR-011, FR-014).
- [X] T064 [US3] Implement `addFile(bookingUid, uploaderEmail, stagedId)`. It checks the before-start rule and the per-booking `maxFiles`, then claims the staged id with `claimStaged` (`data-model.md` · Event type Attachments question `maxFiles`; FR-013; spec US3 acceptance 2).
- [X] T065 [US3] Add the attendee procedures `bookingAttachments.replace`, `bookingAttachments.remove` and `bookingAttachments.add` under `packages/trpc/server/routers/viewer/bookingAttachments/`. Map `ErrorWithCode` to the tRPC codes FORBIDDEN and BAD_REQUEST. `add` is not in `contracts/trpc-procedures.md`, so add it to that contract in this task (contracts/trpc-procedures.md).
- [X] T066 [US3] Enforce the before-start rule in the service: `startTime <= now` refuses add, replace, remove and reuse. Also make the FilesCard read-only in that state (`data-model.md` · Validation rules "Time"; FR-013; spec US3 acceptance 2).
- [X] T067 [P] [US3] Add edit controls to `apps/web/modules/booking-attachments/components/FilesCard.tsx`: add, replace and remove, shown according to `canReplace` and `canRemove` in the DTO (FR-013, FR-014). Depends on T065.
- [X] T068 [US3] Add the US3 strings to `packages/i18n/locales/en/common.json`.

**Checkpoint**: The attendee can edit their own files until the booking starts. Other attendees' files stay read-only for them.

---

## Phase 6: User Story 4 - Hosts attach pre-read resources to an event type (Priority: P2)

**Goal**: The host stores up to 5 resource files per event type. Each new booking receives a copy, and the public booking page never shows them.

**Independent Test**: Upload 2 resources to an event type, book it, and check that the booking's Files card and first email list both resources. The public booking page exposes none.

### Tests for User Story 4

- [ ] T069 [P] [US4] Add `packages/features/booking-attachments/tests/resources.integration-test.ts`. Cover the 5-resource limit, the copy onto a new booking, that removing a resource leaves existing bookings unchanged, and that the copy shares the blob (FR-020, FR-021; research.md Decision 13).
- [ ] T070 [P] [US4] Add `packages/features/booking-attachments/tests/publicVisibility.test.ts`. Cover that no public event-type or booking-page query returns resources to a visitor who has not booked (FR-022; spec US4 acceptance 2).

### Implementation for User Story 4

- [X] T071 [US4] Implement `uploadResource(eventTypeId, ownerUserId, stagedId)` and `removeResource(eventTypeId, ownerUserId, number)` in `BookingAttachmentService`. Check the flag and the owner, and refuse the sixth resource. The row has `source = EVENT_TYPE_RESOURCE`, `eventTypeId` set, `bookingId = NULL`, and a new `number` (`data-model.md` · `BookingAttachment.eventTypeId`, `BookingAttachment.source`, Event type resource; FR-020).
- [X] T072 [US4] Implement `copyResourcesToBooking(tx, eventTypeId, bookingId)` in `BookingAttachmentService`. Each resource becomes a new row with a new number from `nextval`, the same `blobId`, `source = EVENT_TYPE_RESOURCE`, and `bookingId` set. It is called in the same transaction as the claim (`data-model.md` · `BookingAttachment.bookingId`, `BookingAttachment.blobId`, `BookingAttachment.number`; FR-021; research.md Decision 13).
- [X] T073 [US4] Call `copyResourcesToBooking` in the booking creation handler next to the claim in T035 (depends on T072).
- [X] T074 [US4] Add the host procedures `bookingAttachments.host.resources.list`, `.upload` and `.remove` under `packages/trpc/server/routers/viewer/bookingAttachments/host/`. Check the owner (contracts/trpc-procedures.md; `data-model.md` Access rules "Resource upload or remove"). Depends on T071.
- [X] T075 [P] [US4] Add the Resources tab to the event type page under `apps/web/app/(use-page-wrapper)/event-types/[type]/page.tsx` and its components under `apps/web/modules/event-types/`. Put the permission check in `page.tsx`, not `layout.tsx`. Hide the tab when the flag is off (CLAUDE.md "Put permission checks in page.tsx"; FR-032).
- [X] T076 [US4] Add the US4 strings to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Resources are copied onto new bookings. Public pages stay free of them.

---

## Phase 7: User Story 5 - Attendees reuse a file they sent before (Priority: P2)

**Goal**: An attendee can reuse an earlier file with the file number and the earlier booking link. The copy gets a new number.

**Independent Test**: Book once with a file. Book again with the same email, enter the first file's number and the first booking's uid. The new booking shows a copy with a new number. A different email is refused.

### Tests for User Story 5

- [ ] T077 [P] [US5] Add `packages/features/booking-attachments/tests/reuse.test.ts`. Cover the copy under a new number with the original unchanged, a different email refused, a missing or wrong earlier uid refused, a booking that has started refused, and one generic FORBIDDEN message for every mismatch (FR-018, FR-019; spec US5 acceptance 1 to 4).

### Implementation for User Story 5

- [X] T078 [US5] Implement `reuse(bookingUid, number, earlierBookingUid, attendeeEmail)` in `BookingAttachmentService`. It checks that the file's `bookingId` matches `earlierBookingUid`, that `uploaderEmail` matches `attendeeEmail`, and that the booking has not started. It inserts a `REUSE` row with `sourceAttachmentId` set, a new number, and the same blob (`data-model.md` · `BookingAttachment.source` = REUSE, `BookingAttachment.sourceAttachmentId`, `BookingAttachment.uploaderEmail`, `BookingAttachment.number`; FR-018, FR-019).
- [X] T079 [US5] Add the procedure `bookingAttachments.reuse` in `packages/trpc/server/routers/viewer/bookingAttachments/`. Map every refusal to FORBIDDEN with one message (contracts/trpc-procedures.md; SC-007). Depends on T078.
- [X] T080 [P] [US5] Add the "Reuse a file" control to `apps/web/modules/booking-attachments/components/FilesCard.tsx`. It takes a file number and an earlier booking link, and shows the generic error (FR-018). Depends on T079.
- [X] T081 [US5] Add the US5 strings to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Reuse works within the rules and refuses every mismatch the same way.

---

## Phase 8: User Story 6 - Every attendee on a seated event attaches their own files (Priority: P2)

**Goal**: Each seat attendee attaches up to the question's limit (max 5) for their own seat. Seat attendees see only their own files and the resources. The host sees all seats together.

**Independent Test**: Run a seated event with 3 seats, each uploading a different resume. The host sees all 3. Each seat's page shows only its own resume plus the resources.

### Tests for User Story 6

- [X] T082 [P] [US6] Add `packages/features/booking-attachments/tests/seatVisibility.test.ts`. Cover that a seat sees only its own files and the resources, that the host sees every seat's files, and that the per-seat limit of 5 is counted by `uploaderEmail` and booking (FR-023, FR-024; spec US6 acceptance 1 to 3).

### Implementation for User Story 6

- [ ] T083 [US6] Set `attendeeId` from the seat reference when a seated booking claims files, so each file is attributed to its seat (`data-model.md` · `BookingAttachment.attendeeId`; FR-023; research.md Decision 14).
- [X] T084 [US6] Implement `listForAttendee(bookingUid, seatReferenceUid?)` in `BookingAttachmentService`. For a seated booking it filters to the seat's `uploaderEmail` plus `EVENT_TYPE_RESOURCE` rows. The host list is unchanged (`data-model.md` · `BookingAttachment.uploaderEmail`; FR-024; research.md Decision 14).
- [ ] T085 [US6] Enforce the per-seat limit at stage, claim and add: at most `min(maxFiles, 5)` per `uploaderEmail` per booking (`data-model.md` · Event type Attachments question `maxFiles`; FR-023; spec US6 acceptance 3).
- [X] T086 [US6] Update `bookingAttachments.listForBooking` to accept `seatReferenceUid` (contracts/trpc-procedures.md; FR-024). Depends on T084.
- [X] T087 [P] [US6] Group the host's view by seat, with uploader name and email, in `apps/web/modules/booking-attachments/components/HostFilesPanel.tsx` (FR-024; spec US6 acceptance 1).

**Checkpoint**: Seated events show each seat its own files, and the host sees all of them.

---

## Phase 9: User Story 7 - Emails, calendar events and webhooks show the same files (Priority: P2)

**Goal**: Booking emails, reschedule emails, the calendar description, and webhook payloads list the same files. The new `BOOKING_ATTACHMENTS_CHANGED` event is sent on each change. Each change is audited.

**Independent Test**: Make a booking with 2 files. Check the attendee email, the host email, the calendar description and a `BOOKING_CREATED` payload. All list the same numbers and names.

### Schema for User Story 7

- [X] T088 [US7] Add `BOOKING_ATTACHMENTS_CHANGED` to `WebhookTriggerEvents`, and `ATTACHMENT_ADDED`, `ATTACHMENT_REPLACED`, `ATTACHMENT_REMOVED` and `ATTACHMENT_REUSED` to `BookingAuditAction`, in `packages/prisma/schema.prisma` and a new migration. Needs enum approval before merge (data-model.md "Additions to existing enums"; research.md Decision 19).

### Tests for User Story 7

- [X] T089 [P] [US7] Add `packages/features/booking-attachments/tests/attachmentsPayload.test.ts`. Cover ordering by number ascending, the empty array when the flag is on and there are no files, `url` omitted for `FAILED`, and `url` built as `/api/booking-attachments/<n>?booking=<uid>` (contracts/webhook-booking-attachments.md; FR-027).
- [ ] T090 [P] [US7] Add `packages/features/booking-attachments/tests/calendarDescription.test.ts`. Cover that the description has file numbers and names and no URLs (FR-026; spec US7 acceptance 3).

### Implementation for User Story 7

- [X] T091 [US7] Record audit entries with the actor's email for add, replace, remove and reuse, through `packages/features/booking-audit`. This also covers the remove in T057 and the reuse in T078 (FR-028). Depends on T088.
- [X] T092 [US7] Add `packages/features/booking-attachments/lib/attachmentsPayload.ts`. It builds the `attachments` list (`number`, `name`, `sizeBytes`, `contentType`, `url`) used by webhooks, emails and calendar output (contracts/webhook-booking-attachments.md; FR-027).
- [ ] T093 [US7] Add an optional `attachments` array to the `BOOKING_CREATED` and `BOOKING_RESCHEDULED` builders under `packages/features/webhooks/lib/factory/versioned/v2021-10-20/`. Existing fields do not change (contracts/webhook-booking-attachments.md; `api-no-breaking-changes`). Depends on T092.
- [X] T094 [US7] Emit `BOOKING_ATTACHMENTS_CHANGED` through the existing `webhookDelivery` task in `packages/features/tasker/tasks/webhookDelivery.ts`, after add, replace, remove and reuse. Send the full current list and `actorEmail`. Signing stays with `createWebhookSignature` (contracts/webhook-booking-attachments.md Signing and Delivery; FR-027). Depends on T088, T092.
- [X] T095 [P] [US7] Add the attachment list component under `packages/emails/src/templates/`. Each entry shows number, name, size and an Open link (FR-025). Depends on T092.
- [X] T096 [US7] Add the attachments list to the attendee and host confirmation data, and to the reschedule email data, in `packages/features/bookings/lib/BookingEmailSmsHandler.ts`. It runs after the T042 wait (FR-025; spec US7 acceptance 1 and 2). Depends on T042, T095.
- [ ] T097 [P] [US7] Add the file numbers and names to the calendar event description builder (confirm the file at implementation under `packages/features/bookings/lib/` or `packages/features/calendars/`). The description has no URLs, and files are never uploaded to Google or Microsoft calendars (FR-026; spec US7 acceptance 3). Depends on T092.
- [X] T098 [US7] Add the US7 email, calendar and webhook strings to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Every output channel lists the same files, and every change is audited and sent as a webhook.

---

## Phase 10: User Story 8 - Administrators see storage use and clean up without reading files (Priority: P3)

**Goal**: An instance admin sees a user's attachment storage and can delete files from it. Admins cannot open or download contents.

**Independent Test**: As an admin, open a user with files. Check the total and the list, that Delete frees the storage, and that no Open or Download control is shown.

### Tests for User Story 8

- [ ] T099 [P] [US8] Add `packages/features/booking-attachments/tests/adminStorage.test.ts`. Cover that a non-admin is refused, that the list has no URL and no bytes, and that a delete frees the size (FR-030; spec US8 acceptance 1 to 4).

### Implementation for User Story 8

- [X] T100 [US8] Implement `getStorageForUser(userId)` and `adminDelete(number, actorEmail)` in `BookingAttachmentService`. The total is the sum of `sizeBytes` across the bookings the user organizes. `adminDelete` writes an `ATTACHMENT_REMOVED` audit entry (`data-model.md` · `BookingAttachment.sizeBytes`; FR-030; FR-028). Depends on T091.
- [X] T101 [US8] Add the procedures `bookingAttachments.admin.storageForUser` and `bookingAttachments.admin.delete` under `packages/trpc/server/routers/viewer/bookingAttachments/admin/`. Check the instance admin in the procedure (contracts/trpc-procedures.md Admin procedures). Depends on T100.
- [X] T102 [US8] Add the Storage section to the admin user edit page at `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/[id]/edit/page.tsx`. Check the admin permission in `page.tsx`, not `layout.tsx`. The section shows the total, the list (number, name, size, booking date) and a Delete action, with no Open or Download control (FR-030; spec US8 acceptance 2). The plan named `admin/users/[id]/`, but the page lives under `[id]/edit/`. Depends on T101.
- [X] T103 [US8] Add the US8 strings to `packages/i18n/locales/en/common.json`.

**Checkpoint**: Admins can see and delete storage, and they cannot read contents.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Retention (FR-029), operator configuration, end-to-end coverage, and final checks.

- [X] T104 [P] Implement `cleanup(now)` in `BookingAttachmentService`. It deletes staged rows older than 24 h, attachments 90 d after `Booking.endTime`, attachments 30 d after cancellation or rejection, and blobs with no remaining reference. Resources stay (`data-model.md` Retention; FR-029; research.md Decision 17). Depends on T008.
- [ ] T105 [P] Add `packages/features/booking-attachments/tests/retention.integration-test.ts`. It covers each retention rule, that a second run changes nothing (idempotency), and that resources are kept.
- [X] T106 Add the cron route `apps/web/app/api/cron/bookingAttachmentsCleanup/route.ts`. Follow `apps/web/app/api/cron/calendar-subscriptions-cleanup/route.ts`: accept `CRON_API_KEY` or `Bearer ${CRON_SECRET}`, return 403 otherwise, and return `{ deletedStaged, deletedAttachments, deletedBlobs }` (contracts/http-endpoints.md; research.md Decision 17). Depends on T104.
- [ ] T107 [P] Add `apps/web/app/api/cron/bookingAttachmentsCleanup/route.test.ts`. Cover 403 without a valid key and the 200 response shape.
- [X] T108 Add `ATTACHMENT_MAX_BYTES` to `.env.example` with a comment and no secret. Its default of 26214400 is in `packages/features/booking-attachments/lib/limits.ts` (quickstart.md Setup; FR-031).
- [ ] T109 [P] Add the Playwright spec `apps/web/playwright/booking-attachments.e2e.ts`. It covers the US1 attendee flow and the US2 host flow. It runs only with the `ready-for-e2e` label (quickstart.md Automated checks; `testing-coverage-requirements`).
- [ ] T110 Walk through `specs/001-booking-attachments/quickstart.md` sections 1 to 10 on a local instance with the flag on, and record the results.
- [ ] T111 Run `yarn type-check:ci --force`, `yarn biome check --write .`, and `TZ=UTC yarn vitest run packages/features/booking-attachments apps/web/app/api/booking-attachments apps/web/app/api/cron/bookingAttachmentsCleanup`. Compare the type errors with the T004 baseline.
- [X] T112 [P] Search the new code for `as any`, `include:`, selects of `credential.key`, barrel imports, and `TRPCError` used outside `packages/trpc`. Fix any hits (CLAUDE.md "Don't"; `quality-error-handling`).
- [ ] T113 Check that each PR in the plan's split stays under 500 changed lines and 10 code files. Split any PR that goes over (CLAUDE.md "PR Size Guidelines"; plan.md Structure Decision).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 and T002 need schema approval.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS every user story.
- **User Stories (Phases 3 to 10)**: All depend on Foundational. Stories US1 and US2 are the MVP (both P1). US3 to US8 can then run in parallel if staffed.
- **Polish (Phase 11)**: Depends on the stories it covers. T104 can start once Foundational is done.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Nothing else needed.
- **US2 (P1)**: Starts after Foundational. Its tests use bookings made in US1, but the code does not depend on US1.
- **US3 (P2)**: Uses the claim from US1 (T032). Starts after US1's claim is merged.
- **US4 (P2)**: Uses the booking creation hook from US1 (T035). Starts after US1.
- **US5 (P2)**: Uses `accessPolicy` and the copy path. Starts after US1 and US2.
- **US6 (P2)**: Depends on US1 and US2, per the spec.
- **US7 (P2)**: Depends on US1 (email wait T042) and on the audit writes from US2 and US5 (T057, T078).
- **US8 (P3)**: Depends on US7's audit (T091) and US2's host procedures.

### Within Each User Story

- Tests are written first and must fail before implementation.
- Services come before routers and routes.
- Routers come before UI.
- Strings (T049, T060, T068, T076, T081, T098, T103) go in the same PR as the code that uses them.

### Parallel Opportunities

- Phase 2: T005 to T012 touch different files and can run in parallel. T017 to T020 can run in parallel.
- Phase 3: T021 to T025 (tests) can run in parallel. T027, T028, T045 and T046 can run in parallel.
- Phase 4: T050 to T052 can run in parallel. T058 and T059 can run in parallel.
- Phase 11: T104, T105, T107, T109, T112 can run in parallel.

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "Route test for POST stage in apps/web/app/api/booking-attachments/stage/route.test.ts"
Task: "Service test in packages/features/booking-attachments/tests/BookingAttachmentService.stage.test.ts"
Task: "Claim integration test in packages/features/booking-attachments/tests/claimStaged.integration-test.ts"
Task: "Share-link tests in packages/features/booking-attachments/tests/shareLinks.test.ts"
Task: "Link import tests in packages/features/booking-attachments/tests/LinkImportService.test.ts"

# UI pieces together, once the procedures exist:
Task: "AttachmentsField in apps/web/modules/booking-attachments/components/AttachmentsField.tsx"
Task: "useStageUpload in apps/web/modules/booking-attachments/hooks/useStageUpload.ts"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational). This is plan PR 1.
2. Complete Phase 3 (US1): attendee upload and link paste. This covers plan PR 2 and PR 3.
3. Complete Phase 4 (US2): host access, open, download and remove. This is plan PR 4.
4. **STOP and VALIDATE**: run quickstart.md sections 1 to 3.

### Incremental Delivery

1. Foundation, then US1 and US2 (MVP).
2. Add US3 (attendee edit) and US4 (resources): plan PR 5 and PR 6.
3. Add US6 (seated events): plan PR 7.
4. Add US7 (outputs): plan PR 8. Needs enum approval.
5. Add US5 (reuse): plan PR 9.
6. Add US8 and the Polish retention work: plan PR 10. Turn the flag on for design partners after this PR.

Each PR stays behind the `booking-attachments` flag until PR 10 is merged (plan.md Structure Decision).

---

## Decisions made without a reviewer

These are the choices I made while generating this file. Nobody was available to confirm them.

1. **Test tasks included.** The spec does not ask for TDD, but plan.md's Constitution Check requires them for each PR. They are included, but they are not written as a TDD-first gate.
2. **Enum additions stay in US7 (T088).** plan.md and data-model.md put them in PR 8. research.md Decision 1 says PR 1. I followed plan and data-model. As a result, the audit writes for remove (T057) and reuse (T078) are wired up in T091, not when those features land.
3. **`add` procedure added to the contract (T065).** `contracts/trpc-procedures.md` has no endpoint for adding a file after booking, but FR-013 needs one. I added it to the contract in that task.
4. **Admin page path (T102).** The plan says `admin/users/[id]/`. The real page is `admin/users/[id]/edit/page.tsx`, so I used that.
5. **Some file locations are marked "confirm at implementation"** (T035, T059, T097, and the event type editor in T028). I did not verify them against the code.

Plan.md's PR numbering is used only in the Incremental Delivery section. Tasks are ordered by user story, so each PR has to be cut from these phases and checked against the size limit (T113).
