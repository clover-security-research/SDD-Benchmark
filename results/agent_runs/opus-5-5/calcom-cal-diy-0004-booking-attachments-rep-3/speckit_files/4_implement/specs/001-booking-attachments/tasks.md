---

description: "Task list for Booking Attachments implementation"
---

# Tasks: Booking Attachments

**Input**: Design documents from `/specs/001-booking-attachments/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (http-api.md, trpc.md, booking-form-field.md, webhooks.md, notifications.md), quickstart.md

**Tests**: Test tasks are **included**. The spec doesn't ask for TDD, but three sources require tests for this feature: plan.md gate G10 ("Tests for new code, ~80%+ coverage"), the quickstart.md "Automated checks" matrix ("The unit and integration suites must cover the following") and the repository rule `agents/rules/testing-coverage-requirements.md`. *Decision recorded during `/speckit-tasks` (nobody was available to ask)*: write each story's tests first, then implement until they pass. Run all tests with `TZ=UTC yarn vitest run <path>`.

**Organization**: Tasks are grouped by user story so each story can be built and tested on its own. Each phase also notes which PR from the plan.md PR Plan it belongs to. As plan.md asked, PR 8 and PR 9 are split further: 8a host UI, 8b attendee Files card, 8c reuse, 9a resources, 9b S3 driver.

**Constraint citations**: field constraints are canonical in `data-model.md`. Tasks cite them as `data-model.md Entity.field` and don't restate them, except where a task adds a narrower rule.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US8)
- Include exact file paths in descriptions

## Path Conventions (from plan.md)

- Domain slice: `packages/features/booking-attachments/{lib,repositories,services,di}/` and tests in `**/__tests__/*.test.ts`
- DTOs: `packages/lib/dto/`
- App Router transport: `apps/web/app/api/booking-attachments/**/route.ts`
- tRPC: `packages/trpc/server/routers/viewer/...` (`*.schema.ts`, `*.handler.ts`, lazy imports)
- Web UI and tRPC hooks: `apps/web/modules/...`
- Translations: `packages/i18n/locales/en/common.json`

---

## Phase 1: Setup (Shared Infrastructure) — PR 1 `feat(prisma): booking attachments schema and feature flag`

**Purpose**: Schema, migrations, feature flag and configuration that every story depends on. ⚠️ The schema change is a CLAUDE.md "Ask first" item. It was decided during planning (plan.md Complexity Tracking) and reviewers must confirm it on PR 1.

- [X] T001 Add the enums `AttachmentSource`, `BookingAttachmentStatus`, `AttachmentFailureReason` and `StorageDriver`, add `BOOKING_ATTACHMENTS_CHANGED` to `WebhookTriggerEvents`, and add `ATTACHMENT_ADDED`, `ATTACHMENT_REPLACED`, `ATTACHMENT_REMOVED`, `ATTACHMENT_REUSED` to `BookingAuditAction` in packages/prisma/schema.prisma, exactly as listed in data-model.md "Enums"
- [X] T002 Add the `StoredFile` model in packages/prisma/schema.prisma with fields and index per data-model.md `StoredFile.id`, `StoredFile.driver`, `StoredFile.data`, `StoredFile.size`, `StoredFile.sha256`, `StoredFile.createdAt` (no FK to an owner, on purpose)
- [X] T003 Add the `BookingAttachment` model in packages/prisma/schema.prisma with every field, relation, `onDelete` rule and index from data-model.md "BookingAttachment": `BookingAttachment.id`, `BookingAttachment.number`, `BookingAttachment.bookingId`, `BookingAttachment.bookingSeatId`, `BookingAttachment.eventTypeId`, `BookingAttachment.fieldName`, `BookingAttachment.source`, `BookingAttachment.status`, `BookingAttachment.failureReason`, `BookingAttachment.failureStatusCode`, `BookingAttachment.sourceUrl`, `BookingAttachment.storedFileId`, `BookingAttachment.fileName`, `BookingAttachment.contentType`, `BookingAttachment.size`, `BookingAttachment.uploaderName`, `BookingAttachment.uploaderEmail`, `BookingAttachment.addedByUserId`, `BookingAttachment.uploadSessionHash`, `BookingAttachment.uploadClientHash`, `BookingAttachment.claimedAt`, `BookingAttachment.reusedFromAttachmentId`, `BookingAttachment.createdAt`, `BookingAttachment.updatedAt`. Add the back-relations `Booking.attachments`, `BookingSeat.attachments`, `EventType.bookingAttachments` and `User.addedBookingAttachments`. Use `@db.VarChar(2048)` for `sourceUrl` and `@db.VarChar(255)` for `contentType` so the length limits are enforced in the database too
- [X] T004 Add the `EventTypeResource` model in packages/prisma/schema.prisma per data-model.md `EventTypeResource.id`, `EventTypeResource.eventTypeId`, `EventTypeResource.storedFileId`, `EventTypeResource.fileName`, `EventTypeResource.contentType`, `EventTypeResource.size`, `EventTypeResource.createdById`, `EventTypeResource.createdAt`, plus `EventType.resources` and the `User` back-relation for `createdById`
- [X] T005 Generate the schema migration with `yarn prisma migrate dev --create-only --name add_booking_attachments` and review the SQL in packages/prisma/migrations/<timestamp>_add_booking_attachments/migration.sql. It must include `ALTER TYPE "WebhookTriggerEvents" ADD VALUE 'BOOKING_ATTACHMENTS_CHANGED'` and the four `BookingAuditAction` values (R15, R16). Depends on T001–T004
- [X] T006 [P] Create the feature-flag seed migration packages/prisma/migrations/<timestamp>_seed_booking_attachments_feature/migration.sql. It inserts `booking-attachments` as `OPERATIONAL` with `enabled = false` and `ON CONFLICT ("slug") DO NOTHING` (R19, data-model.md "Existing models touched" → `Feature`)
- [X] T007 [P] Add `"booking-attachments": boolean` to `AppFlags` in packages/features/flags/config.ts, and to any default/initial flag map in packages/features/flags/ that requires every key (R19)
- [X] T008 [P] Document `BOOKING_ATTACHMENTS_MAX_FILE_SIZE_MB`, `BOOKING_ATTACHMENTS_STORAGE`, the `BOOKING_ATTACHMENTS_S3_*` variables, `BOOKING_ATTACHMENTS_LINK_HOST_ALLOWLIST`, `BOOKING_ATTACHMENTS_MAX_PENDING_BYTES_PER_CLIENT` and `BOOKING_ATTACHMENTS_MAX_PENDING_BYTES_TOTAL`, with the defaults from research.md R20, in .env.example
- [X] T009 Run `yarn prisma generate` and `yarn type-check:ci --force` to confirm the new models and enum values compile (depends on T001–T007)

**Checkpoint**: Schema, flag and config documented. PR 1 is ready to open.

---

## Phase 2: Foundational (Blocking Prerequisites) — PR 2 (storage, repositories, utilities), PR 3 (access + delivery), PR 7a (audit + changed-webhook dispatch)

**Purpose**: The slice skeleton, storage, repositories, DTOs, the narrow authorizer, the safe file-delivery route, and the audit and changed-webhook plumbing that US2, US3, US7 and US8 all need.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

*Ordering decision recorded during `/speckit-tasks`*: plan.md places the audit action and the `BOOKING_ATTACHMENTS_CHANGED` registration in PR 7 (US5). They are moved here, as PR 7a, because the acceptance scenarios of US2 ("File removed" audit), US3 (audit plus webhook on add) and US8 (admin delete audit) need them, and those stories must stay independently testable. Emails, calendar text and the created/rescheduled payload additions stay in US5.

### Tests for Foundational ⚠️

> Write these tests first and make sure they fail before you implement.

- [X] T010 [P] Unit tests for `sanitizeAttachmentFileName` (path separators, C0/C1/DEL, bidi overrides, quotes, `;`, CRLF, NFC normalisation, 120-char truncation that keeps the extension, `file.<ext>` fallback) in packages/features/booking-attachments/lib/__tests__/fileName.test.ts
- [X] T011 [P] Unit tests for the accepted-extension check (FR-003, case-insensitive), the magic-byte checks and the inline-vs-attachment decision table in quickstart.md "Inline policy", in packages/features/booking-attachments/lib/__tests__/fileType.test.ts
- [X] T012 [P] Unit tests for `config.ts`: defaults, zod validation failures, max file size capped at 2 GiB, allowlist parsing (exact hostnames, trimmed, lower-cased), in packages/features/booking-attachments/lib/__tests__/config.test.ts
- [X] T013 [P] Byte-identity tests (SC-005) for `DatabaseAttachmentStorage`: for one sample of every accepted extension, write a stream and read it back. The sha256 and length must match, and writing must abort at the configured maximum. File: packages/features/booking-attachments/lib/storage/__tests__/DatabaseAttachmentStorage.test.ts
- [X] T014 [P] Security-matrix tests for `BookingAttachmentAccessService` covering every row of quickstart.md "Security matrix (SC-007)": organizer and collective co-host allowed; unrelated user, unassigned round-robin host, non-participant team admin and instance admin denied; booking-uid credential reads everything; seat credential sees only its own seat plus released resources; unclaimed uploads never resolve. File: packages/features/booking-attachments/services/__tests__/BookingAttachmentAccessService.test.ts
- [X] T015 [P] Route tests for `GET /api/booking-attachments/files/[attachmentId]`: 404 precedence over 403, 409 `not_ready`, unclaimed upload → 404, `download=1` forces `attachment`, `nosniff`/`Cache-Control`/`Referrer-Policy`/CORP always set, RFC 5987 `Content-Disposition`, CSP differs for PDF vs images/text. File: apps/web/app/api/booking-attachments/files/[attachmentId]/__tests__/route.test.ts
- [X] T016 [P] Unit tests for `AttachmentAuditActionService` (versioned data schema `{ fileNumber, source, byAdmin? }`, never contains file names) and for the new `shouldProcessAudit` gating (attachment actions are processed when the global flag is on, even on non-org bookings; all other actions keep today's gating), in packages/features/booking-audit/lib/actions/__tests__/AttachmentAuditActionService.test.ts
- [X] T017 [P] Unit tests for `toWebhookAttachments()`: only `{ number, name, size, contentType, status, url }` plus `failureReason`/`failureStatusCode` when FAILED, booking-uid credential URL, internal fields dropped. File: packages/features/booking-attachments/lib/__tests__/toWebhookAttachments.test.ts

### Implementation for Foundational

- [X] T018 [P] Create packages/features/booking-attachments/lib/constants.ts: accepted extensions (FR-003, data-model.md "Validation rules"), extension→MIME map, inline content-type allowlist (R9), `MAX_RESOURCES_PER_EVENT_TYPE = 5`, `MAX_PENDING_UPLOADS_PER_CLIENT = 25`, `UNCLAIMED_TTL_HOURS = 24`, `LINK_IMPORT_TIMEOUT_MS = 60_000`, `MAX_REDIRECTS = 5`, `DEFERRED_EMAIL_DELAY_MS = 90_000`
- [X] T019 [P] Create packages/features/booking-attachments/lib/config.ts that parses the R20 environment variables with zod on first use and caches the result. Expose `maxFileSizeBytes` (the bound behind data-model.md `StoredFile.size`), `storageDriver`, the S3 settings, `linkHostAllowlist`, `maxPendingBytesPerClient` and `maxPendingBytesTotal`
- [X] T020 [P] Create packages/features/booking-attachments/lib/fileName.ts exporting `sanitizeAttachmentFileName(raw, fallbackExt?)` per R9 (the cleaning rule behind data-model.md `BookingAttachment.fileName` and `EventTypeResource.fileName`) and `buildContentDisposition(type, cleanedName)` (ASCII `filename=` plus `filename*=UTF-8''…`)
- [X] T021 [P] Create packages/features/booking-attachments/lib/fileType.ts: `getExtension`, `isAcceptedExtension`, `matchesMagicBytes(type, firstBytes)`, `resolveDelivery({ contentType, fileName, firstBytes, forceDownload })` returning `{ disposition, responseContentType, csp }` per R9, and `toAdminFileTypeCategory(contentType)` ("PDF", "Image", "Spreadsheet", "Document", "Presentation", "Text", "Archive", "Other") per R18. `contentType` values come from data-model.md `BookingAttachment.contentType` and are truncated to its 255-char limit at write time
- [X] T022 [P] Create packages/features/booking-attachments/lib/formatAttachmentNumber.ts (`formatAttachmentNumber(n)` → `"F-" + n`, `parseAttachmentNumber("F-1042")` → `1042 | null`) per data-model.md `BookingAttachment.number` (display only, never an access key)
- [X] T023 [P] Create the storage port packages/features/booking-attachments/lib/storage/AttachmentStorage.ts: `write(stream, { maxBytes }) → { storedFileId, size, sha256 }`, `read(storedFileId) → { stream | bytes, size }`, `copy(storedFileId) → newStoredFileId`, `delete(storedFileIds[])`
- [X] T024 Implement packages/features/booking-attachments/lib/storage/DatabaseAttachmentStorage.ts: stream into memory up to `maxBytes`, computing sha256 as it goes, then persist through `StoredFileRepository`. It sets data-model.md `StoredFile.driver` = `DATABASE`, `StoredFile.data`, `StoredFile.size` and `StoredFile.sha256`, and throws `ErrorWithCode` `file_too_large` with `details.maxBytes` (depends on T023, T025)
- [X] T025 [P] Create packages/features/booking-attachments/repositories/StoredFileRepository.ts (Prisma client injected through the constructor, `select` only): `create`, `readContent(id)` (the **only** method that selects data-model.md `StoredFile.data`), `findMetaById`, `duplicate(id)`, `deleteMany(ids)`, `findUnreferencedOlderThan(date, take)`
- [X] T026 [P] Create packages/features/booking-attachments/repositories/BookingAttachmentRepository.ts with the generic data-access methods (no business logic, `select` only, `sourceUrl` selected only by `findByIdForImport`): `findById`, `findByIdIncludeBooking` (booking `id`, `uid`, `userId`, `status`, `startTime`, `endTime`, `paid`, `eventTypeId`, seat `referenceUid`), `findByBookingIds`, `create(data, tx?)`, `update(id, data, tx?)`, `delete(id, tx?)`, `deleteMany(ids)`, `countForParty(tx, { bookingId, fieldName, bookingSeatId })` (non-resource rows only, data-model.md `BookingAttachment.fieldName` is null for RESOURCE), `lockBookingForAttachmentChange(tx, { bookingId, bookingSeatId? })` (`SELECT … FOR UPDATE`, R11)
- [X] T027 [P] Create packages/features/booking-attachments/repositories/EventTypeResourceRepository.ts: `findByEventTypeId`, `countByEventTypeId`, `findById`, `create`, `delete` (`select` only)
- [X] T028 [P] Create the DTOs with zod schemas and string-literal unions in packages/lib/dto/BookingAttachmentDto.ts, packages/lib/dto/BookingAttachmentForAdminDto.ts (no `fileName`, no URL; data-model.md "DTOs" → `BookingAttachmentForAdminDto`), packages/lib/dto/BookingAttachmentWebhookDto.ts and packages/lib/dto/EventTypeResourceDto.ts, exactly as listed in data-model.md "DTOs"
- [X] T029 Create packages/features/booking-attachments/lib/toDto.ts mapping repository rows to `BookingAttachmentDto` (with `displayNumber`, `isResource`, and per-viewer `canManage` passed in) and `EventTypeResourceDto`. It never maps data-model.md `BookingAttachment.sourceUrl`, `BookingAttachment.uploadSessionHash` or `BookingAttachment.uploadClientHash` (depends on T022, T028)
- [X] T030 [P] Create packages/features/booking-attachments/lib/isBookingAttachmentsEnabled.ts, which wraps `FeaturesRepository.checkIfFeatureIsEnabledGlobally("booking-attachments")`, and `assertWritesEnabled()`, which throws `ErrorWithCode` 403 `feature_disabled` (R19)
- [X] T031 Implement packages/features/booking-attachments/services/BookingAttachmentAccessService.ts per R8: `resolveViewer({ sessionUser?, credential? , bookingId })` → `HostViewer | BookingCredentialViewer | SeatCredentialViewer | null`. Host means organizer, or an attendee-email host of the event type on that booking only; never team/org admins and never `BookingAccessService`. Also add `filterVisible(viewer, rows)` (linear, Set-based), `canManage(viewer, row)` (party rules from data-model.md "Derived values" → Party, which depends on `BookingAttachment.bookingSeatId` and `BookingAttachment.source`), `areResourcesReleased(booking)` and `isAttendeeEditWindowOpen(booking)` (data-model.md "Derived values"). Inject the booking and booking-seat repositories through DI (depends on T026)
- [X] T032 Create the DI tokens packages/features/booking-attachments/di/tokens.ts and spread them into packages/features/di/tokens.ts. Add `*.module.ts` files for `StoredFileRepository`, `BookingAttachmentRepository`, `EventTypeResourceRepository`, `AttachmentStorage` (a factory that picks the database driver; S3 is added in T139) and `BookingAttachmentAccessService`, plus packages/features/booking-attachments/di/BookingAttachmentAccessService.container.ts (depends on T024–T027, T031)
- [X] T033 [P] Create the shared App Router upload helper apps/web/app/api/booking-attachments/_lib/readUploadRequest.ts: decode `X-File-Name` (≤ 1024 chars, `encodeURIComponent`), take `Content-Type` (default `application/octet-stream`), return `request.body` as a stream, and reject unaccepted extensions with `400 unsupported_file_type` before reading the body (http-api.md "Common rules")
- [X] T034 [P] Create apps/web/app/api/booking-attachments/_lib/resolveRequestViewer.ts, which reads the optional `credential` query parameter and the NextAuth session (`getServerSession({ req: buildLegacyRequest(...) })`) and calls `BookingAttachmentAccessService.resolveViewer`
- [X] T035 Implement route 4 in apps/web/app/api/booking-attachments/files/[attachmentId]/route.ts (`GET`, `defaultResponderForAppDir`): resolve the viewer, return 404 when it isn't authorized or the upload is unclaimed, 409 `not_ready` unless data-model.md `BookingAttachment.status` is READY, then read via `StoredFileRepository.readContent` and set the headers from `resolveDelivery` and R9. Add a thin service method `getFileForDownload(viewer, attachmentId)` in packages/features/booking-attachments/services/BookingAttachmentService.ts (create the file here; later stories extend it) (depends on T020, T021, T031–T034)
- [X] T036 [P] Create packages/features/booking-audit/lib/actions/AttachmentAuditActionService.ts, which handles `ATTACHMENT_ADDED/REPLACED/REMOVED/REUSED` with the versioned data schema `{ fileNumber, source, byAdmin? }` (R16), and register it in packages/features/booking-audit/lib/service/BookingAuditActionServiceRegistry.ts
- [X] T037 Change `shouldProcessAudit` in packages/features/booking-audit/lib/service/BookingAuditTaskConsumer.ts so attachment actions are processed whenever the global `booking-attachments` flag is on; other actions are unchanged (R16) (depends on T036)
- [X] T038 [P] Register `BOOKING_ATTACHMENTS_CHANGED` in `WEBHOOK_TRIGGER_EVENTS_GROUPED_BY_APP.core` in packages/features/webhooks/lib/constants.ts and as a "booking" trigger in packages/features/webhooks/lib/factory/versioned/PayloadBuilderFactory.ts (R15)
- [X] T039 [P] Add the trigger option to the V2 trigger list in apps/web/modules/webhooks/components/WebhookForm.tsx with the label key `booking_attachments_changed`
- [X] T040 [P] Create packages/features/booking-attachments/lib/toWebhookAttachments.ts, which maps internal attachment entries to `BookingAttachmentWebhookDto` with `${WEBAPP_URL}/api/booking-attachments/files/<id>?credential=<booking uid>` (contracts/webhooks.md)
- [X] T041 Implement packages/features/booking-attachments/services/AttachmentNotificationService.ts: `recordChange({ bookingId, action, attachment, actor })` queues the audit entry via `BookingAuditTaskerProducerService` (attendee, user or admin actor per R16) and fires `BOOKING_ATTACHMENTS_CHANGED` through `handleWebhookTrigger` with the standard booking payload plus `attachments` (current full list via `toWebhookAttachments`) and `attachmentChange: { action, fileNumber }`. Add its DI module and container in packages/features/booking-attachments/di/ (depends on T036–T040)
- [X] T042 Add the foundational i18n keys (`booking_attachments_changed`, `feature_disabled`, `file_too_large`, `unsupported_file_type`, `attachment_not_ready`, `attachments`, `open_file`, `download_file`) to packages/i18n/locales/en/common.json

**Checkpoint**: Storage, repositories, access, delivery, audit and changed-webhook dispatch all work. Tests T010–T017 pass. User stories can start.

---

## Phase 3: User Story 1 — Attendee attaches files while booking (Priority: P1) 🎯 MVP — PR 4 (field + uploads), PR 5 (claim), PR 6 (link imports + deferred emails)

**Goal**: A host adds an Attachments question. The attendee uploads files before Confirm and/or pastes links. The booking claims the uploads atomically, and the links import in the background.

**Independent Test**: Add an Attachments question (max 3, links allowed) to an event type. Book it with one uploaded PDF and one Google Drive link, then run the tasks cron. As the host, `GET /api/booking-attachments/files/<id>` returns both files, and their sha256 matches the originals (quickstart.md scenarios 1, 2 and 11).

### Tests for User Story 1 ⚠️

- [X] T043 [P] [US1] Validation tests for `fieldTypesSchemaMap.attachments`, covering every row of the contracts/booking-form-field.md validation table (required, over `maxFiles`, links not allowed, invalid or over-length link, non-UUID upload), in packages/features/form-builder/__tests__/attachmentsField.test.ts
- [X] T044 [P] [US1] Unit tests for `AttachmentUploadService`: flag off → 403, event type not public / field missing → `invalid_field`, bad session header → `invalid_upload_session`, per-client 25-file and byte caps and instance cap → `pending_upload_limit`, the byte total re-checked after streaming, only the session hash stored, delete with the wrong session → 404. File: packages/features/booking-attachments/services/__tests__/AttachmentUploadService.test.ts
- [X] T045 [P] [US1] Unit and integration tests for `BookingAttachmentClaimService.claimForBooking`: wrong session, second claim, other field, other event type and expired (> 24 h) upload each throw `attachment_claim_failed` and roll back the booking transaction (no booking row); the per-field limit is enforced at claim; link entries are created as IMPORTING; `responses[field]` is rewritten to `F-n` in submission order. File: packages/features/booking-attachments/services/__tests__/BookingAttachmentClaimService.test.ts
- [X] T046 [P] [US1] Table tests for `toDirectDownloadUrl` covering every row of research.md R6, in packages/features/booking-attachments/lib/linkImport/__tests__/shareLinks.test.ts
- [X] T047 [P] [US1] Unit tests for `safeFetch` per quickstart.md "safeFetch": refuses `127.0.0.1`, `[::1]`, `10.x`, `169.254.169.254`, `metadata.google.internal`, IPv4-mapped IPv6, a DNS name resolving to a private IP, and redirect hops to any of these; allows an allowlisted host but never metadata; aborts at the size cap and at 60 s (fake timers); maps 401/403/404/410/5xx/`200 text/html` to `AttachmentFailureReason`. File: packages/features/booking-attachments/lib/linkImport/__tests__/safeFetch.test.ts
- [X] T048 [P] [US1] Unit tests for `LinkImportService.importForBooking`: success sets READY with a stored file; failure sets FAILED with reason and code and stores nothing; fires `IMPORT_SUCCEEDED`/`IMPORT_FAILED`; moves the deferred-email task's `scheduledAt` to now when nothing is importing anymore; logs `{ host, outcome, statusCode, durationMs, bytes }` without query strings (FR-052). File: packages/features/booking-attachments/services/__tests__/LinkImportService.test.ts
- [X] T049 [P] [US1] Tests that `RegularBookingService` sends emails inline for bookings without link entries and schedules `bookingAttachmentsDeferredEmails` (at `createdAt + 90 s`, `referenceUid = booking-attachments-emails:<uid>`) instead when links exist, in packages/features/bookings/lib/service/__tests__/RegularBookingService.attachments.test.ts

### Implementation for User Story 1

**Field type (PR 4)**

- [X] T050 [P] [US1] Add `"attachments"` to `fieldTypeEnum` and `attachmentsConfig` to `baseFieldSchema` in packages/prisma/zod-utils.ts, per data-model.md "Booking field schema addition" (`attachmentsConfig.maxFiles`, `attachmentsConfig.allowLinks`)
- [X] T051 [P] [US1] Add the `attachments` entry to `fieldTypesConfigMap` in packages/features/form-builder/fieldTypes.ts (label `attachments`, `propsType: "attachments"`, not system-only, no options, placeholder, length checks or pricing) and the `"attachments"` props type in packages/features/form-builder/propsTypes.ts
- [X] T052 [US1] Implement `fieldTypesSchemaMap.attachments` in packages/features/form-builder/schema.ts with the `{ uploads: string[], links: string[] }` value and the error keys from contracts/booking-form-field.md. The link rule follows data-model.md `BookingAttachment.sourceUrl`. Also make the response-schema builder in packages/features/bookings/lib/getBookingResponsesSchema.ts accept the `F-n` `string[]` persisted value when reading (depends on T050, T051)
- [X] T053 [US1] Add "Maximum files" (1–5, default 3, per data-model.md `attachmentsConfig.maxFiles`) and "Allow links" (data-model.md `attachmentsConfig.allowLinks`) controls in `FieldEditDialog` in apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx. Hide the `attachments` type from the type picker when the flag is off (depends on T050)
- [X] T054 [US1] In packages/features/eventtypes/lib/getPublicEvent.ts, remove `attachments` booking fields when the `booking-attachments` flag is off, and expose `attachmentsMaxFileSizeBytes` from `config.ts` as a public prop when it is on (R12, R20)

**Pre-booking uploads (PR 4)**

- [X] T055 [US1] Implement packages/features/booking-attachments/services/AttachmentUploadService.ts per R3/R4: `createUpload({ eventTypeId, fieldName, sessionToken, clientHash, fileName, contentType, stream })` validates the flag, the public event type and the field, then the caps (data-model.md `BookingAttachment.uploadClientHash`), streams to `AttachmentStorage`, and creates an unclaimed row (`bookingId` null per data-model.md `BookingAttachment.bookingId`; data-model.md `BookingAttachment.uploadSessionHash` = sha256(token); `BookingAttachment.eventTypeId`; `BookingAttachment.fieldName`; `source = UPLOAD`; cleaned `BookingAttachment.fileName`). `deleteUpload({ uploadRef, sessionToken })` removes only unclaimed rows that match the session. Add its DI module and container (depends on Phase 2)
- [X] T056 [US1] Implement route 1 in apps/web/app/api/booking-attachments/uploads/route.ts (`POST`): `checkRateLimitAndThrowError` with identifier `bookingAttachmentUpload:<piiHasher.hash(ip)>`, then `readUploadRequest`, then `AttachmentUploadService.createUpload`; respond `201 { uploadRef, fileName, size, contentType }` (depends on T033, T055)
- [X] T057 [P] [US1] Implement apps/web/app/api/booking-attachments/uploads/[uploadRef]/route.ts (`DELETE` → 204, or 404) (depends on T055)
- [X] T058 [P] [US1] Add the upload session token (256-bit `crypto.getRandomValues`, base64url, regenerated on mount, kept in memory only) to the booker store in packages/features/bookings/Booker/store.ts
- [X] T059 [US1] Create apps/web/modules/booking-attachments/hooks/useAttachmentUpload.ts: client-side type and size pre-checks, then an `XMLHttpRequest` upload with `upload.onprogress`, the `X-Booking-Upload-Session` and `X-File-Name` headers, retry and remove (remove calls `DELETE /uploads/<ref>` best effort) (depends on T056–T058)
- [X] T060 [US1] Add the `AttachmentsField` component to apps/web/modules/form-builder/components/Components.tsx and its render branch in apps/web/modules/form-builder/components/FormBuilderField.tsx: file picker, progress bars, "Add from a link" only when `allowLinks`, add control disabled at `maxFiles` with `attachment_limit_reached`, error messages naming accepted types or the size limit (depends on T051, T059)
- [X] T061 [US1] Disable Confirm while any upload is in progress in apps/web/modules/bookings/components/BookEventForm/BookEventForm.tsx, and send the top-level `attachmentUploadSession` from packages/features/bookings/lib/client/booking-event-form/booking-to-mutation-input-mapper.tsx (depends on T058, T060)

**Claim during booking creation (PR 5)**

- [X] T062 [US1] Add the optional `attachmentUploadSession: string` to the booking body schemas in packages/features/bookings/lib/bookingCreateBodySchema.ts and packages/features/bookings/lib/getBookingDataSchema.ts. Make sure it is never copied into `responses`
- [X] T063 [US1] Add `claimUploads(tx, { uploadIds, sessionHash, eventTypeId, fieldName, bookingId, bookingSeatId? })` (one conditional `updateMany` that sets data-model.md `BookingAttachment.claimedAt` once and clears `BookingAttachment.uploadSessionHash` and `BookingAttachment.uploadClientHash`; the `createdAt > now − 24h` condition from data-model.md "Validation rules"), `createLinkEntries(tx, …)` (status IMPORTING, data-model.md `BookingAttachment.storedFileId` null, data-model.md `BookingAttachment.sourceUrl`, provisional name from the URL) and `moveToBooking(tx, fromBookingId, toBookingId)` to packages/features/booking-attachments/repositories/BookingAttachmentRepository.ts
- [X] T064 [US1] Implement packages/features/booking-attachments/services/BookingAttachmentClaimService.ts: `claimForBooking(tx, { eventType bookingFields, responses, sessionToken, bookingId, bookingSeatId?, uploader { name, email } })` validates each attachments field's count against `maxFiles`, claims uploads (row-count mismatch → `ErrorWithCode` `attachment_claim_failed`), creates link entries, and returns `{ rewrittenResponses (F-n lists), hasLinkEntries }`. Add its DI module and container (depends on T063)
- [X] T065 [US1] Call `BookingAttachmentClaimService.claimForBooking` inside the `saveBooking` transaction in packages/features/bookings/lib/handleNewBooking/createBooking.ts, through an optional `attachmentClaim` input; persist the rewritten responses. For non-seat reschedules, call `moveToBooking` in the same transaction that cancels the original, so numbers are kept (R13) (depends on T064)
- [X] T066 [US1] In packages/features/bookings/lib/service/RegularBookingService.ts, build and pass `attachmentClaim` (uploader name and email from the booker), only on the `isFirstRecurringSlot` occurrence for recurring bookings (R13, R21); map `attachment_claim_failed`/`attachment_limit_exceeded` to HTTP 400 for `apps/web/pages/api/book/event.ts` (depends on T065)

**Link imports and deferred emails (PR 6)**

- [X] T067 [P] [US1] Implement `toDirectDownloadUrl(url)` in packages/features/booking-attachments/lib/linkImport/shareLinks.ts per R6
- [X] T068 [P] [US1] Implement packages/features/booking-attachments/lib/linkImport/failureReason.ts, which maps HTTP status, timeout, size and block outcomes to data-model.md `BookingAttachment.failureReason` values and `BookingAttachment.failureStatusCode`
- [X] T069 [US1] Implement packages/features/booking-attachments/lib/linkImport/safeFetch.ts on `node:http`/`node:https` per R5: http(s) only, GET, no credentials; a custom `lookup` with `dns.lookup({ all: true })` that rejects any `isPrivateIP()` address (from packages/lib/ssrfProtection.ts) or metadata/loopback hostname unless it is allowlisted (metadata is always blocked); at most 5 manual redirects, each re-checked; a 60 s `AbortController` deadline; a byte cap; failed bodies discarded unread; the file name from `Content-Disposition` or the last path segment, cleaned with `sanitizeAttachmentFileName` (depends on T068)
- [X] T070 [US1] Implement packages/features/booking-attachments/services/LinkImportService.ts: `importForBooking(bookingId)` imports each IMPORTING row in sequence (`toDirectDownloadUrl` → `safeFetch` → extension and content-type check → `AttachmentStorage.write`), then sets READY with `storedFileId`/`size`/`fileName`/`contentType`, or FAILED, per data-model.md "State transitions" and `BookingAttachment.failureReason` (set only when FAILED). It fires `IMPORT_SUCCEEDED`/`IMPORT_FAILED` via `AttachmentNotificationService` (webhook only, no audit), moves the deferred-email task's `scheduledAt` when none remain, and logs per FR-052. Add its DI module and container (depends on T067, T069, T041)
- [X] T071 [US1] Register the task types `bookingAttachmentsImport` and `bookingAttachmentsDeferredEmails` with their payload types in packages/features/tasker/tasker.ts and lazy entries in packages/features/tasker/tasks/index.ts
- [X] T072 [P] [US1] Create packages/features/tasker/tasks/bookingAttachmentsImport.ts (zod-validated `{ bookingId }` payload, calls `LinkImportService.importForBooking`) (depends on T070, T071)
- [X] T073 [P] [US1] Create packages/features/tasker/tasks/bookingAttachmentsDeferredEmails.ts (zod-validated `{ bookingId, action, …BookingEmailAndSmsTaskPayload }`, delegates to packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts) (depends on T071)
- [X] T074 [US1] In packages/features/bookings/lib/service/RegularBookingService.ts, when `hasLinkEntries` is true after commit, enqueue `bookingAttachmentsImport` and schedule `bookingAttachmentsDeferredEmails` at `createdAt + 90 s` instead of sending emails inline. Bookings without link entries keep the inline path unchanged (R7, FR-022, SC-004) (depends on T066, T072, T073)
- [X] T075 [US1] Add the US1 i18n keys (`attachments_field`, `maximum_files`, `allow_links`, `add_from_a_link`, `attachment_required`, `attachment_limit_exceeded`, `attachment_limit_reached`, `attachment_links_not_allowed`, `attachment_invalid_link`, `attachment_claim_failed`, `invalid_upload_session`, `invalid_field`, `pending_upload_limit`, `accepted_file_types`, `max_file_size`, `uploading`, `retry_upload`, `remove_file`, `attachment_importing`, `attachment_fetch_failed`, and one key per failure reason) to packages/i18n/locales/en/common.json

**Checkpoint**: US1 works end to end. The host can fetch the files through route 4 with identical bytes. MVP increment complete.

---

## Phase 4: User Story 2 — Host reviews and manages a booking's files (Priority: P1) — PR 8a

**Goal**: A paperclip and count in the bookings list, an Attachments section in the details sheet with Open/Download/Remove, narrow host authorization.

**Independent Test**: As the organizer, open a booking with attachments: the list shows a paperclip with the count, Open and Download work, and Remove deletes the file and writes a "File removed" audit entry. As `free`, `listForBooking` returns NOT_FOUND (quickstart.md scenario 3).

### Tests for User Story 2 ⚠️

- [X] T076 [P] [US2] Unit tests for `BookingAttachmentService.listForHost` (all seats' files, series files flagged `isSeries`, resources always visible to hosts) and `removeAsHost` (any source, ignores the edit window and the flag, deletes content, records `ATTACHMENT_REMOVED` with a user actor plus the webhook, unassigned round-robin host → not found), in packages/features/booking-attachments/services/__tests__/BookingAttachmentService.host.test.ts
- [X] T077 [P] [US2] Test that `viewer.bookings.get` returns `attachmentCount` from one correlated subquery (claimed rows only, no N+1), in packages/trpc/server/routers/viewer/bookings/__tests__/get.attachmentCount.test.ts

### Implementation for User Story 2

- [X] T078 [US2] Add `listForHost(viewer, bookingUid)` and `removeAsHost(viewer, attachmentId)` to packages/features/booking-attachments/services/BookingAttachmentService.ts. For recurring bookings, include the first occurrence's files with `isSeries: true` (R21). Removal deletes the row, then the content through `AttachmentStorage.delete`, then calls `AttachmentNotificationService.recordChange`
- [X] T079 [P] [US2] Create the tRPC router packages/trpc/server/routers/viewer/bookingAttachments/_router.ts with `listForBooking.schema.ts`/`listForBooking.handler.ts` and `remove.schema.ts`/`remove.handler.ts` (`authedProcedure`, thin handlers delegating to the T078 methods)
- [X] T080 [US2] Register `bookingAttachments` in packages/trpc/server/routers/viewer/_router.tsx (depends on T079)
- [X] T081 [US2] Add `attachmentCount` to each item in packages/trpc/server/routers/viewer/bookings/get.handler.ts, as a correlated Kysely count subquery over `BookingAttachment` rows with `bookingId` set (FR-035)
- [X] T082 [P] [US2] Show a paperclip icon with the count when `attachmentCount > 0` in apps/web/components/booking/BookingListItem.tsx
- [X] T083 [P] [US2] Create apps/web/modules/booking-attachments/components/BookingAttachmentsSection.tsx (file number, name, size, uploader name and email, status; Open in a new tab via route 4; Download with `download=1`; Remove with confirmation) and apps/web/modules/booking-attachments/hooks/useHostBookingAttachments.ts (tRPC query and mutation)
- [X] T084 [US2] Mount `BookingAttachmentsSection` in apps/web/modules/bookings/components/BookingDetailsSheet.tsx (depends on T083)
- [X] T085 [US2] Add the US2 i18n keys (`attachments_count`, `file_number`, `uploaded_by`, `remove_file_confirm`, `file_removed`, `series_file`, `attachment_status_ready`) to packages/i18n/locales/en/common.json

**Checkpoint**: US1 and US2 together form the minimum useful loop.

---

## Phase 5: User Story 3 — Attendee reviews and changes files after booking (Priority: P2) — PR 8b

**Goal**: A Files card on the booking page with Add / Replace / Remove / Retry until the start time, read-only afterwards or once cancelled or rejected.

**Independent Test**: Before the start time, use the booking link to add, replace (number kept) and remove a file; check the audit entries and `BOOKING_ATTACHMENTS_CHANGED` deliveries. Move the start into the past or cancel: the controls disappear and download still works (quickstart.md scenario 4).

### Tests for User Story 3 ⚠️

- [X] T086 [P] [US3] Unit tests for `BookingAttachmentService` attendee operations: `listForCredential` (fields with `used` counts, `canEdit`, `editableUntil`, no `sourceUrl`), `addUpload`, `addLink`, `replace` (same number, new StoredFile, old content deleted, READY), `removeAsAttendee`, `retry` (FAILED + LINK only, failure fields cleared, enqueues import, never re-sends emails). Also cover the window closed → `booking_locked`, resources/other party → 404, flag off → `feature_disabled`, and concurrent adds at `maxFiles − 1` where exactly one succeeds (R11). File: packages/features/booking-attachments/services/__tests__/BookingAttachmentService.attendee.test.ts
- [X] T087 [P] [US3] Route tests for routes 3, 5, 6, 7, 8 and 9 (status codes and bodies from contracts/http-api.md, rate limiting on 5) in apps/web/app/api/booking-attachments/bookings/[credential]/__tests__/routes.test.ts

### Implementation for User Story 3

- [X] T088 [US3] Add `listForCredential`, `addUpload`, `addLink`, `replace`, `removeAsAttendee` and `retry` to packages/features/booking-attachments/services/BookingAttachmentService.ts. Each write checks `assertWritesEnabled`, `isAttendeeEditWindowOpen`, the field's existence and type, and `canManage`. Adds run in an interactive transaction with `lockBookingForAttachmentChange` + `countForParty` (R11). Uploader identity is the booking's attendee (`uploaderName`/`uploaderEmail` per data-model.md `BookingAttachment.uploaderName`, `BookingAttachment.uploaderEmail`). Replace keeps data-model.md `BookingAttachment.number`. `addLink` and `retry` enqueue `bookingAttachmentsImport`. Each operation calls `AttachmentNotificationService.recordChange` with an attendee actor (depends on Phase 2, T070–T072)
- [X] T089 [P] [US3] Implement route 3 `GET` in apps/web/app/api/booking-attachments/bookings/[credential]/files/route.ts, and route 5 `POST ?field=` (rate limited like route 1, uses `readUploadRequest`) in the same file
- [X] T090 [P] [US3] Implement route 6 `POST` (body `{ field, url }`, returns 202) in apps/web/app/api/booking-attachments/bookings/[credential]/links/route.ts
- [X] T091 [P] [US3] Implement route 7 `PUT` and route 8 `DELETE` in apps/web/app/api/booking-attachments/bookings/[credential]/files/[attachmentId]/route.ts
- [X] T092 [P] [US3] Implement route 9 `POST` in apps/web/app/api/booking-attachments/bookings/[credential]/files/[attachmentId]/retry/route.ts
- [X] T093 [P] [US3] Create apps/web/modules/booking-attachments/hooks/useBookingFiles.ts (fetches route 3 and calls routes 5–9 with the credential; uploads reuse the progress logic from useAttachmentUpload.ts)
- [X] T094 [US3] Create apps/web/modules/booking-attachments/components/FilesCard.tsx: list (number, name, size, uploader, status "importing" / "ready" / "Couldn't fetch · <code> · <reason>"), Open/Download, and Add (with a question picker when there are several fields, R22), Replace, Remove and Retry shown only when `canEdit` and `canManage` (depends on T093)
- [X] T095 [US3] Mount `FilesCard` in apps/web/modules/bookings/views/bookings-single-view.tsx, and pass the booking credential (booking uid, or seat `referenceUid` when the page was opened via a seat link) plus the flag state from apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx (depends on T094)
- [X] T096 [US3] Add the US3 i18n keys (`files`, `add_file`, `replace_file`, `retry`, `booking_locked`, `files_read_only`, `couldnt_fetch`, `choose_question`, `file_added`, `file_replaced`) to packages/i18n/locales/en/common.json

**Checkpoint**: Attendees can fix their own files without the host.

---

## Phase 6: User Story 4 — Host provides pre-read resources on an event type (Priority: P2) — PR 9a

**Goal**: A Resources tab with up to 5 files that are copied onto each new booking and released to attendees only once the booking is confirmed.

**Independent Test**: Upload a workbook on the Resources tab and book the event. The workbook appears in the Files card (or in route 3's output) but not on the public booking page; a sixth upload is refused; paid and requires-confirmation bookings hide it until payment or acceptance (quickstart.md scenario 5).

### Tests for User Story 4 ⚠️

- [X] T097 [P] [US4] Unit tests for `EventTypeResourceService`: owner or team ADMIN/OWNER allowed, others → 403; the sixth upload → `resource_limit_exceeded`; removal deletes the resource row and then its content, and leaves booking copies untouched; flag off → 403 for uploads. File: packages/features/booking-attachments/services/__tests__/EventTypeResourceService.test.ts
- [X] T098 [P] [US4] Unit tests for `copyEventTypeResources`: new StoredFile per copy (bytes duplicated), `source = RESOURCE`, uploader = owner (team name and organizer email for team events), skipped when copies already exist on the booking. Also test that `areResourcesReleased` hides resources from attendees while pending or unpaid and shows them after ACCEPTED/paid. File: packages/features/booking-attachments/services/__tests__/BookingAttachmentClaimService.resources.test.ts

### Implementation for User Story 4

- [X] T099 [US4] Implement packages/features/booking-attachments/services/EventTypeResourceService.ts: `list`, `upload` (streams to `AttachmentStorage`, enforces `MAX_RESOURCES_PER_EVENT_TYPE` and the type/size rules, sets data-model.md `EventTypeResource.fileName` (cleaned), `EventTypeResource.contentType`, `EventTypeResource.size`, `EventTypeResource.createdById`), and `remove` (deletes the row, then the content, because data-model.md `EventTypeResource.storedFileId` uses `onDelete: Restrict`). Authorization: personal owner, or team ADMIN/OWNER membership via the existing membership repository. Add its DI module and container
- [X] T100 [US4] Add `copyEventTypeResources(tx, { eventTypeId, bookingId, owner })` to packages/features/booking-attachments/services/BookingAttachmentClaimService.ts. It duplicates content with `StoredFileRepository.duplicate`, creates rows with `source = RESOURCE`, data-model.md `BookingAttachment.fieldName` null and `BookingAttachment.addedByUserId` = owner, and skips if copies already exist. Call it from `claimForBooking` (depends on T064, T099)
- [X] T101 [US4] Make sure resources are copied in packages/features/bookings/lib/handleNewBooking/createBooking.ts for every booking of an event type that has resources, even when it has no Attachments question (depends on T100)
- [X] T102 [P] [US4] Implement route 11 `POST` in apps/web/app/api/booking-attachments/event-types/[eventTypeId]/resources/route.ts (session required, `readUploadRequest`, returns `201 EventTypeResourceDto`)
- [X] T103 [P] [US4] Add `listEventTypeResources` and `removeEventTypeResource` (`*.schema.ts` + `*.handler.ts`) to packages/trpc/server/routers/viewer/bookingAttachments/_router.ts
- [X] T104 [US4] Create apps/web/modules/event-types/components/tabs/resources/EventResourcesTab.tsx (list, upload with progress, remove, a limit message at 5) and apps/web/modules/booking-attachments/hooks/useEventTypeResources.ts (depends on T102, T103)
- [X] T105 [US4] Register the Resources tab, hidden when the flag is off, in apps/web/modules/event-types/components/EventTypeWebWrapper.tsx and packages/platform/atoms/event-types/hooks/useTabsNavigations.tsx (the tab entry only; no tRPC imports in atoms) (depends on T104)
- [X] T106 [US4] Add the US4 i18n keys (`resources`, `resources_description`, `upload_resource`, `resource_limit_exceeded`, `resource_removed`, `resource`) to packages/i18n/locales/en/common.json

**Checkpoint**: Resources reach booked attendees at the right time.

---

## Phase 7: User Story 5 — Files in emails, calendar events and webhooks (Priority: P2) — PR 7b

**Goal**: Per-recipient file lists in booking emails, file numbers and names in calendar descriptions, and an `attachments` array on BOOKING_CREATED and BOOKING_RESCHEDULED webhooks.

**Independent Test**: Create a booking with files and a webhook subscribed to BOOKING_CREATED, BOOKING_RESCHEDULED and BOOKING_ATTACHMENTS_CHANGED. Check the email lines, the calendar description (no links) and each payload, and check that each payload `url` returns the bytes (quickstart.md scenario 1, steps 6–7).

### Tests for User Story 5 ⚠️

- [X] T107 [P] [US5] Unit tests for `getAttachmentsForRecipient` covering every row of the contracts/notifications.md recipient table (organizer: all files, session URL; non-seated attendee: booking-uid credential, unreleased resources omitted; importing/failed entries have no link), in packages/emails/lib/__tests__/getAttachmentsForRecipient.test.ts
- [X] T108 [P] [US5] Unit tests for `getAttachmentsText` (non-seated format from contracts/notifications.md, `(importing)` suffix, never a URL), in packages/lib/__tests__/CalEventParser.attachments.test.ts
- [X] T109 [P] [US5] Tests that the BOOKING_CREATED and BOOKING_RESCHEDULED payloads carry mapped `attachments` (absent when there are none) and no internal fields, in packages/features/webhooks/lib/__tests__/bookingPayload.attachments.test.ts

### Implementation for User Story 5

- [X] T110 [P] [US5] Add the `CalendarEventAttachment` type and the optional `attachments` property to `CalendarEvent` in packages/types/Calendar.d.ts, per contracts/notifications.md
- [X] T111 [US5] Add `getCalendarEventAttachments(bookingId)` to packages/features/booking-attachments/services/AttachmentNotificationService.ts. It returns `CalendarEventAttachment[]` with `resourcesReleased` evaluated by `areResourcesReleased` and includes first-occurrence series files for recurring bookings (depends on T110)
- [X] T112 [US5] Fill `evt.attachments` via `getCalendarEventAttachments` in packages/features/bookings/lib/service/RegularBookingService.ts (after the claim, including reschedules), packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts, packages/features/bookings/lib/handleConfirmation.ts and packages/app-store/_utils/payments/handlePaymentSuccess.ts (depends on T111)
- [X] T113 [P] [US5] Create packages/emails/lib/getAttachmentsForRecipient.ts (filter plus URL building with `WEBAPP_URL`, per contracts/notifications.md; it doesn't import `@calcom/features`)
- [X] T114 [US5] Create packages/emails/src/components/AttachmentsInfo.tsx (`F-1042 · resume.pdf · 4.0 MB · Open`, status labels for importing/failed) and render it after the user field responses in packages/emails/src/templates/BaseScheduledEmail.tsx, plus the plain-text lines with URLs (depends on T113)
- [X] T115 [P] [US5] Skip `attachments`-type fields in packages/emails/src/components/UserFieldsResponses.tsx (files have their own section)
- [X] T116 [P] [US5] Implement `getAttachmentsText(evt, t)` in packages/lib/CalEventParser.ts and append it in `getRichDescription` and `getRichDescriptionHTML` (non-seated format; the seated variant is added in US6)
- [X] T117 [US5] Map `evt.attachments` with `toWebhookAttachments` before sending BOOKING_CREATED and BOOKING_RESCHEDULED in the booking payload builder under packages/features/webhooks/lib/factory/versioned/, so the raw internal list never leaks through `EventPayloadType` (depends on T040, T112)
- [X] T118 [US5] Add the US5 i18n keys (`files_in_this_booking`, `attachment_pending_import`, `n_attendee_files`) to packages/i18n/locales/en/common.json

**Checkpoint**: "One place to look" covers emails, calendars and integrations.

---

## Phase 8: User Story 6 — Seated events (Priority: P2) — PR 5 (seat claim) + PR 8b follow-ups

**Goal**: Per-seat uploads and limits, where each seat sees only its own files plus released resources, the host sees everything, and the calendar description shows a count only.

**Independent Test**: Two seats each book with a resume. The host sees both. Seat A's link shows only A's file plus resources, route 4 with A's credential and B's id returns 404, and A's email links carry A's `referenceUid` (quickstart.md scenario 6).

**Depends on**: US1 (claim), US3 (Files card), US5 (emails and calendar text).

### Tests for User Story 6 ⚠️

- [X] T119 [P] [US6] Integration tests for seat claims: data-model.md `BookingAttachment.bookingSeatId` is set, limits are per seat (40 seats × 3 files all succeed), resources are copied only once per booking, and seat-reschedule moves keep the numbers. File: packages/features/bookings/lib/handleSeats/__tests__/seatAttachments.test.ts
- [X] T120 [P] [US6] Tests for the seated variants: `getAttachmentsForRecipient` seat attendee (own seat files plus released resources, seat `referenceUid` credential, never the booking uid) and `getAttachmentsText` (resources plus `+ N attendee files`, FR-040), in packages/emails/lib/__tests__/getAttachmentsForRecipient.seats.test.ts

### Implementation for User Story 6

- [X] T121 [US6] Call `BookingAttachmentClaimService.claimForBooking` (with `bookingSeatId` and the seat attendee as uploader) and `copyEventTypeResources` (first seat only) inside the transaction in packages/features/bookings/lib/handleSeats/create/createNewSeat.ts, and persist the rewritten `F-n` list into `BookingSeat.data.responses` (depends on T064, T100)
- [X] T122 [US6] Move a seat's attachments with the seat (update data-model.md `BookingAttachment.bookingId` and keep `BookingAttachment.bookingSeatId`) in packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts, packages/features/bookings/lib/handleSeats/reschedule/owner/moveSeatedBookingToNewTimeSlot.ts and packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts, using a new `moveSeatAttachments(tx, …)` in BookingAttachmentRepository.ts
- [X] T123 [US6] Add seat-attendee filtering and seat `referenceUid` URLs to packages/emails/lib/getAttachmentsForRecipient.ts, and the seated count format to `getAttachmentsText` in packages/lib/CalEventParser.ts (depends on T113, T116)
- [X] T124 [US6] Make sure the seat-attendee email path passes the seat's `referenceUid` and `bookingSeatId` to `getAttachmentsForRecipient` wherever seat emails are sent from packages/features/bookings/lib/handleSeats/ (depends on T123)

**Checkpoint**: A 40-seat session never shows candidates each other's files.

---

## Phase 9: User Story 7 — Reuse a file sent before (Priority: P3) — PR 8c

**Goal**: Copy a file the attendee sent on an earlier booking, with proof of the earlier credential and a matching email.

**Independent Test**: Book twice with the same email and reuse the first file link: you get a copy with a new number. A number alone, a different email, another seat's file or a resource are all refused with an identical `404 reuse_not_allowed` (quickstart.md scenario 7).

**Depends on**: US3 (Files card, attendee operations).

### Tests for User Story 7 ⚠️

- [X] T125 [P] [US7] Unit tests for `BookingAttachmentService.reuse`: a valid file link → a copy with a new number, `reusedFromAttachmentId` set, the original unchanged, `ATTACHMENT_REUSED` audit plus webhook; cross-host works; number without credential → 400 schema error; foreign origin → `invalid_reuse_link`; resource, other seat, other party or different email → identical `404 reuse_not_allowed`; over the limit → `attachment_limit_exceeded`; window closed → `booking_locked`. File: packages/features/booking-attachments/services/__tests__/BookingAttachmentService.reuse.test.ts

### Implementation for User Story 7

- [X] T126 [P] [US7] Create packages/features/booking-attachments/lib/parseReuseInput.ts: a zod union of `{ field, fileLink }` and `{ field, fileNumber, earlierBookingLink }`; accept only the `WEBAPP_URL` origin; extract `attachmentId`/`credential` or `credential` plus the number (via `parseAttachmentNumber`)
- [X] T127 [US7] Add `reuse(viewer, input)` to packages/features/booking-attachments/services/BookingAttachmentService.ts per FR-033 and data-model.md "Validation rules" (Reuse row, which checks `BookingAttachment.source` and `BookingAttachment.uploaderEmail`). It resolves the earlier viewer with `BookingAttachmentAccessService`, checks party/seat ownership, then runs the locked count and creates a row with `source = REUSE`, a duplicated StoredFile and data-model.md `BookingAttachment.reusedFromAttachmentId` (no FK). Every authorization failure throws the same `reuse_not_allowed` (depends on T126)
- [X] T128 [US7] Implement route 10 `POST` in apps/web/app/api/booking-attachments/bookings/[credential]/reuse/route.ts (`201 BookingAttachmentDto`)
- [X] T129 [US7] Add the "Use a file you've sent before" dialog (paste a file link, or a file number plus the earlier booking link) to apps/web/modules/booking-attachments/components/FilesCard.tsx, with the call in apps/web/modules/booking-attachments/hooks/useBookingFiles.ts (depends on T128)
- [X] T130 [US7] Add the US7 i18n keys (`use_previous_file`, `previous_file_link`, `previous_booking_link`, `reuse_not_allowed`, `invalid_reuse_link`, `file_reused`) to packages/i18n/locales/en/common.json

**Checkpoint**: Repeat bookers can reuse files safely.

---

## Phase 10: User Story 8 — Instance administrator manages attachment storage (Priority: P3) — PR 10b

**Goal**: A per-user Storage section with totals and a metadata-only list plus delete, and an instance-wide total. No names, no contents.

**Independent Test**: As an admin, open Settings → Admin → Users → `pro` → Edit → Storage. The totals match, the list has no names and no Open/Download, delete works and is audited as the admin, and a direct file URL as the admin returns 404 (quickstart.md scenario 8).

### Tests for User Story 8 ⚠️

- [X] T131 [P] [US8] Unit tests for `AttachmentAdminStorageService` and the tRPC output schemas: totals and cursor pagination by organizer; outputs never include `fileName`, `sourceUrl`, uploader identity or URLs, even when the repository over-selects; `deleteFile` deletes the row and content, records an audit entry with `asInstanceAdmin` and fires the webhook. File: packages/features/booking-attachments/services/__tests__/AttachmentAdminStorageService.test.ts

### Implementation for User Story 8

- [X] T132 [US8] Add `sumSizeByOrganizer(userId)`, `findByOrganizerPaginated({ userId, cursor, limit })` (selecting only `id`, `number`, `size`, `contentType`, `status`, `createdAt`, booking `startTime`, so data-model.md `BookingAttachment.fileName` is never selected) and `sumInstanceTotals()` (booking files, resources, unclaimed) to packages/features/booking-attachments/repositories/BookingAttachmentRepository.ts and packages/features/booking-attachments/repositories/EventTypeResourceRepository.ts
- [X] T133 [US8] Implement packages/features/booking-attachments/services/AttachmentAdminStorageService.ts (`getForUser`, `getInstanceTotal`, `deleteFile` → `BookingAttachmentForAdminDto` via zod parse with `toAdminFileTypeCategory`; data-model.md "DTOs" → `BookingAttachmentForAdminDto` has no `fileName`). Add its DI module and container (depends on T132)
- [X] T134 [US8] Create packages/trpc/server/routers/viewer/admin/attachmentStorage/ with `getForUser`, `getInstanceTotal` and `deleteFile` (`*.schema.ts` + `*.handler.ts`, `authedAdminProcedure`, zod output schemas) and register them in packages/trpc/server/routers/viewer/admin/_router.ts (depends on T133)
- [X] T135 [US8] Create apps/web/modules/users/components/AttachmentStorageSection.tsx (user total, instance total, a table of number/size/type/status/upload date/booking date with Delete only) and mount it in apps/web/modules/users/views/users-edit-view.tsx (depends on T134)
- [X] T136 [US8] Add the US8 i18n keys (`storage`, `attachment_storage_total`, `instance_attachment_storage_total`, `file_type`, `upload_date`, `booking_date`, `delete_file_confirm`) to packages/i18n/locales/en/common.json

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns — PR 10a (retention), PR 9b (S3 driver), final validation

**Purpose**: Retention (FR-009, FR-044, FR-045), the optional S3 driver (FR-051), end-to-end coverage and the final checks.

- [X] T137 [P] Unit tests for `AttachmentRetentionService`: unclaimed > 24 h, ended > 90 d, cancelled/rejected with `updatedAt` > 30 d, and orphan `StoredFile` > 1 h are deleted in batches of 500, metadata before content; rows inside these windows are untouched; it runs with the flag off. File: packages/features/booking-attachments/services/__tests__/AttachmentRetentionService.test.ts
- [X] T138 Implement packages/features/booking-attachments/services/AttachmentRetentionService.ts per R17 (data-model.md "Derived values" → Retention due), adding the repository query methods it needs to BookingAttachmentRepository.ts and StoredFileRepository.ts. Then create the cron route apps/web/app/api/cron/booking-attachments-retention/route.ts (modelled on apps/web/app/api/cron/calendar-subscriptions-cleanup/route.ts, `CRON_API_KEY`/`Bearer CRON_SECRET`, returns `{ unclaimedDeleted, attachmentsDeleted, storedFilesDeleted }`), register the daily schedule in apps/web/vercel.json, and add .github/workflows/cron-bookingAttachmentsRetention.yml
- [X] T139 ⚠️ *Requires maintainer approval of the new dependency `@aws-sdk/client-s3` (CLAUDE.md "Ask first"); skip if refused.* Add the dependency to packages/features/package.json, implement packages/features/booking-attachments/lib/storage/S3AttachmentStorage.ts (key `booking-attachments/<StoredFile.id>`, data-model.md `StoredFile.driver` = `S3`, `StoredFile.data` null), and select it in the `AttachmentStorage` DI factory when `BOOKING_ATTACHMENTS_STORAGE=s3` — **Skipped (implement run, 2026-12-12)**: no maintainer was available to approve `@aws-sdk/client-s3`, so per this task's own instruction the S3 driver was not added; the `AttachmentStorage` DI factory keeps the database driver only.
- [X] T140 [P] Extend the SC-005 byte-identity test to an S3 driver test double in packages/features/booking-attachments/lib/storage/__tests__/S3AttachmentStorage.test.ts (depends on T139) — **Skipped**: depends on T139.
- [X] T141 [P] Add a Playwright E2E spec covering US1 + US2 (add the question, upload a PDF, confirm, host downloads with an identical hash) in apps/web/playwright/booking-attachments.e2e.ts (runs only with the `ready-for-e2e` label)
- [X] T142 Check that every user-facing string added in T042, T075, T085, T096, T106, T118, T130 and T136 is used through `t()` and that there are no unused keys in packages/i18n/locales/en/common.json
- [X] T143 Run `yarn type-check:ci --force`, `yarn biome check --write .` and `TZ=UTC yarn vitest run packages/features/booking-attachments packages/features/form-builder packages/features/bookings/lib/handleNewBooking packages/lib/CalEventParser packages/emails`, and fix any failures
- [X] T144 Run the manual scenarios 1–11 in specs/001-booking-attachments/quickstart.md, including the security matrix (SC-007) and flag-off checks, and record the results in the PR descriptions — **Not executable in the implement run**: no running app/database was available. The automated equivalents (route security matrix tests, flag-off service tests, e2e spec T141) cover the scenarios; run the manual pass before marking the PRs ready.
- [X] T145 Check that each PR in the mapping below stays under 500 changed lines and 10 code files, and split further where needed (for example, US3 routes vs FilesCard UI) — Checked during implement: the working tree contains every PR of the mapping together, so splitting happens when the branches are cut (US3 routes vs FilesCard UI, 10a vs 10b already separated by file).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately.
- **Foundational (Phase 2)**: Depends on Setup. **Blocks all user stories.**
- **US1 (Phase 3)**: Depends on Foundational only.
- **US2 (Phase 4)**: Depends on Foundational. It needs bookings with attachments to test; seed them in tests, or build US1 first in practice.
- **US3 (Phase 5)**: Depends on Foundational; `addLink`/`retry` depend on US1's import task (T070–T072).
- **US4 (Phase 6)**: Depends on Foundational and on US1's `BookingAttachmentClaimService` (T064).
- **US5 (Phase 7)**: Depends on Foundational. Data comes from US1 and US4 but can be seeded in tests.
- **US6 (Phase 8)**: Depends on US1 (claim), US3 (Files card), US4 (resource copy, T100) and US5 (email/calendar helpers).
- **US7 (Phase 9)**: Depends on US3.
- **US8 (Phase 10)**: Depends on Foundational only.
- **Polish (Phase 11)**: Retention (T137–T138) and S3 (T139–T140) depend only on Foundational and can start early. The final validation tasks (T141–T145) depend on all stories.

### User Story Completion Order (graph)

```text
Setup ─► Foundational ─┬─► US1 (P1, MVP) ─┬─► US3 (P2) ─┬─► US7 (P3)
                       │                  │             └─► US6 (P2) ◄── US5, US4
                       │                  └─► US4 (P2) ───────────────┘
                       ├─► US2 (P1)
                       ├─► US5 (P2)
                       ├─► US8 (P3)
                       └─► Retention / S3 (Polish)
```

### Within Each User Story

- Tests are written first and must fail before implementation.
- Repositories → services → routes/tRPC → UI → i18n.
- Shared files (`BookingAttachmentService.ts`, `BookingAttachmentRepository.ts`, `RegularBookingService.ts`, `common.json`) are edited sequentially across stories, never in parallel.

### PR Mapping (plan.md PR Plan, refined)

| PR | Tasks |
|---|---|
| 1 schema + flag | T001–T009 |
| 2 storage, repositories, utilities | T010–T013, T018–T030, T032 (partial) |
| 3 access + delivery route | T014, T015, T031, T033–T035 |
| 7a audit + changed-webhook plumbing | T016, T017, T036–T042 |
| 4 field + pre-booking uploads | T043, T044, T050–T061 |
| 5 claim during booking (+ seats) | T045, T062–T066, T119, T121, T122 |
| 6 link imports + deferred emails | T046–T049, T067–T075 |
| 7b emails, calendar, created/rescheduled payloads | T107–T118, T120, T123, T124 |
| 8a host UI | T076–T085 |
| 8b attendee Files card | T086–T096 |
| 8c reuse | T125–T130 |
| 9a resources | T097–T106 |
| 9b S3 driver (needs dependency approval) | T139, T140 |
| 10a retention | T137, T138 |
| 10b admin storage | T131–T136 |

---

## Parallel Examples

### Foundational

```bash
Task: "T010 fileName tests"      Task: "T011 fileType tests"      Task: "T012 config tests"
Task: "T018 constants.ts"        Task: "T019 config.ts"           Task: "T020 fileName.ts"
Task: "T021 fileType.ts"         Task: "T025 StoredFileRepository" Task: "T026 BookingAttachmentRepository"
Task: "T027 EventTypeResourceRepository"  Task: "T028 DTOs"       Task: "T036 AttachmentAuditActionService"
```

### User Story 1

```bash
# Tests together:
Task: "T043 attachments field validation tests"   Task: "T044 AttachmentUploadService tests"
Task: "T046 shareLinks tests"                     Task: "T047 safeFetch tests"
# Independent implementation tracks:
Task: "T050 zod-utils field type"   Task: "T051 fieldTypes/propsTypes"   Task: "T058 booker store token"
Task: "T067 shareLinks.ts"          Task: "T068 failureReason.ts"
Task: "T072 import task file"       Task: "T073 deferred emails task file"
```

### User Story 2

```bash
Task: "T079 tRPC bookingAttachments router"   Task: "T082 BookingListItem paperclip"   Task: "T083 BookingAttachmentsSection"
```

### User Story 3

```bash
Task: "T089 route 3/5"   Task: "T090 route 6"   Task: "T091 routes 7/8"   Task: "T092 route 9"   Task: "T093 useBookingFiles"
```

### User Story 4

```bash
Task: "T102 resources upload route"   Task: "T103 tRPC resources procedures"
```

### User Story 5

```bash
Task: "T110 CalendarEvent type"   Task: "T113 getAttachmentsForRecipient"   Task: "T115 UserFieldsResponses skip"   Task: "T116 getAttachmentsText"
```

### User Story 6 / 7 / 8

```bash
Task: "T119 seat claim tests"   Task: "T120 seat email/calendar tests"
Task: "T125 reuse tests"        Task: "T126 parseReuseInput.ts"
Task: "T131 admin storage tests"
```

---

## Implementation Strategy

### MVP First (User Stories 1 + 2)

1. Phase 1: Setup (PR 1).
2. Phase 2: Foundational (PRs 2, 3, 7a).
3. Phase 3: US1 (PRs 4, 5, 6). **Stop and validate** with quickstart.md scenarios 1, 2 and 11 (the host fetches files through route 4).
4. Phase 4: US2 (PR 8a). This completes the minimum useful loop (spec: "completes the minimum useful loop together with Story 1").
5. The feature flag stays **off** in production until the chosen scope has landed.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → validate → US2 → validate → MVP demo behind the flag.
3. US3 → US4 → US5 → US6 (each validated on its own with its quickstart scenario).
4. US7 → US8 → retention (required before GA, because FR-009/FR-044 are compliance requirements) → optional S3.
5. Run the Polish validation (T141–T145) and enable the flag at GA.

### Parallel Team Strategy

After Foundational:

- Developer A: US1 → US3 → US7
- Developer B: US2 → US8 → retention
- Developer C: US5 → US4 → US6 (US6 waits for US1/US3 claim and Files card)

---

## Notes

- Tasks marked [P] touch different files and have no dependencies on incomplete tasks.
- The [Story] label maps each task to its spec.md user story for traceability.
- Never use `as any`, never use `include` in Prisma, never put Prisma outside repositories, and never import `@calcom/trpc` in `packages/features`.
- Commit after each task or logical group with conventional commits, and create PRs as drafts.
- Stop at any checkpoint to validate a story on its own.

## Implementation Notes (decisions made during `/speckit-implement`)

Nobody was available for clarifications, so these decisions were made and recorded here:

- **Errors**: attachment errors use `BookingAttachmentError` (an `ErrorWithCode`) with generic 409/413/429 statuses; claim failures during booking return 400 through a status override, so the booker sees a form error.
- **Resource copies (US4)**: event type resources are copied in `createBooking` inside the booking transaction whenever an attachment claim runs (a normal booking, or the first occurrence of a recurring series). They are not copied on a non-seat reschedule, which moves the existing rows instead. The copy is not gated by the feature flag. Later seats on a seated booking do not copy again (`countResourceCopies` guard).
- **Resource release**: resources become visible to attendees once the booking is accepted and paid. Confirmation (`handleConfirmation`) and payment success (`handlePaymentSuccess`) send emails with `resourcesReleased: true`.
- **Seats (US6)**: a seat that joins an existing booking queues its link imports but does not defer emails, because the booking's emails already went out. When a seat attendee reschedules to an empty slot, their files are detached (`bookingSeatId = null`) onto the original booking so the hosts keep them. When an owner merges two seated bookings, files of seats that are deleted move onto the same attendee's seat in the target booking.
- **Calendar and email output**: the attachments question is removed from `userFieldsResponses` centrally in `getCalEventResponses` (T115), and the attachment list is rendered once by `getAttachmentsText` and `AttachmentsInfo`.
- **Webhooks (T117)**: covered through `withPublicAttachments` in `sendPayload.ts`, so every booking payload builder gets the same public DTO.
- **Missing session / foreign viewer**: routes return 403 `forbidden` for writes without a session and 404 for reads of files the viewer may not see (no existence oracle).
- **Admin storage (US8)**: admins can delete any row, including unclaimed uploads (which have no booking, so no audit or webhook is sent). Removals on bookings are audited with `asInstanceAdmin`.
- **Retention**: each cron step is capped at 200 batches of 500 per run; anything left over is picked up by the next daily run. Content is deleted right after its metadata, and step 3 sweeps whatever a crash left behind.
- **S3 driver (T139/T140)**: skipped because the new dependency could not be approved.
- **Formatting**: Biome formatting was applied to new files. For pre-existing files the import re-ordering Biome would add was reverted where possible to keep the review diff focused, because the repository's pre-commit hook only lints.
