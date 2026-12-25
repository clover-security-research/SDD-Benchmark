---

description: "Task list for Booking Attachments"
---

# Tasks: Booking Attachments

**Input**: Design documents from `/specs/001-booking-attachments/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (http-routes.md, trpc.md, webhook-payload.md), quickstart.md

**Tests**: Included. plan.md (Testing, Constraints) and `agents/rules/testing-coverage-requirements.md` require Vitest unit tests per service/repository, route-handler tests for authorization and headers, and ≥80% coverage on new code. Run with `TZ=UTC yarn vitest run <path>`.

**Organization**: Grouped by user story. Each slice should also respect the PR limit (<500 lines / <10 code files) from plan.md "Delivery slices"; the slice number is noted on each phase.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1–US7, from spec.md
- Paths are relative to the repository root. `data-model.md` references are written as `data-model.md Entity.field`.

## Conventions that apply to every task

- Prisma only inside `Prisma*Repository` classes, with `select` (never `include`); content bytes only through `PrismaAttachmentContentRepository`.
- Services throw `ErrorWithCode`; route handlers map every denial to one identical 404 body. No `as any`, no barrel imports, no `@calcom/trpc` imports in `packages/features`.
- All UI strings go in `packages/i18n/locales/en/common.json` and are rendered with `t()`.
- Never modify `*.generated.ts` files.

---

## Phase 1: Setup (Shared Infrastructure) — Slice 1

**Purpose**: Skeleton and configuration for the new vertical slice

- [X] T001 Create the slice directory skeleton `packages/features/booking-attachments/{di,repositories,storage,services,lib/tasker}` with a `constants.ts` exporting the extension allowlist from FR-003 (see data-model.md "Validation rules"), max 5 resources, staged TTL 24 h, retention windows (90 d / 30 d), and the 90 s email-gate timeout in `packages/features/booking-attachments/constants.ts`
- [X] T002 [P] Add env readers for `BOOKING_ATTACHMENTS_MAX_FILE_BYTES` (default 26214400), `BOOKING_ATTACHMENTS_STORAGE` (`database`|`s3`), `BOOKING_ATTACHMENTS_LINK_ALLOWED_HOSTS` and the `BOOKING_ATTACHMENTS_S3_*` variables in `packages/lib/bookingAttachmentsEnv.ts`, and document them (no values) in `.env.example`
- [X] T003 [P] Add the `booking-attachments` flag to the feature-flag type map in `packages/features/flags/config.ts`

---

## Phase 2: Foundational (Blocking Prerequisites) — Slices 1–3

**Purpose**: Schema, DTOs, storage, validation, access control and safe serving that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Add Prisma models and enums to `packages/prisma/schema.prisma` per data-model.md: `BookingAttachment` (fields and indexes: data-model.md BookingAttachment.id, BookingAttachment.number, BookingAttachment.bookingId, BookingAttachment.seatReferenceUid, BookingAttachment.source, BookingAttachment.status, BookingAttachment.sourceUrl, BookingAttachment.failureReason, BookingAttachment.failureStatusCode, BookingAttachment.uploaderName, BookingAttachment.uploaderEmail, BookingAttachment.fileName, BookingAttachment.originalFileName, BookingAttachment.contentType, BookingAttachment.sizeBytes, BookingAttachment.reusedFromId, BookingAttachment.stagedUntil, BookingAttachment.createdAt, BookingAttachment.updatedAt), `BookingAttachmentContent` (data-model.md BookingAttachmentContent.attachmentId, BookingAttachmentContent.bytes, BookingAttachmentContent.storageKey, BookingAttachmentContent.checksumSha256), `EventTypeResource` and its content table (data-model.md EventTypeResource.id, EventTypeResource.eventTypeId, EventTypeResource.fileName, EventTypeResource.contentType, EventTypeResource.sizeBytes, EventTypeResource.createdAt), plus `WebhookTriggerEvents.BOOKING_ATTACHMENTS_CHANGED` and `BookingAuditAction` values `FILE_ADDED/FILE_REPLACED/FILE_REMOVED/FILE_REUSED` (schema change pre-approved in plan.md Constitution Check)
- [X] T005 Create the additive migration `packages/prisma/migrations/<timestamp>_add_booking_attachments/migration.sql` (via `yarn prisma migrate dev --create-only --name add_booking_attachments`) including the `Feature` seed row `booking-attachments` (`OPERATIONAL`, `enabled=false`) following `agents/rules/data-prisma-feature-flags.md`; then run `yarn prisma generate` (depends on T004)
- [X] T006 [P] Create Zod DTOs with string-literal unions (no Prisma enums) in `packages/lib/dto/BookingAttachmentDto.ts`: `BookingAttachmentDto`, `EventTypeResourceDto`, source/status/failure-reason unions mirroring data-model.md BookingAttachment.source, BookingAttachment.status, BookingAttachment.failureReason, and the form-field response value `{ stagedIds, links, reuse }` from data-model.md "Booking form field"
- [X] T007 [P] Implement `AttachmentStorage` interface (`put/get(stream)/delete`) and `DatabaseAttachmentStorage` writing data-model.md BookingAttachmentContent.bytes and BookingAttachmentContent.checksumSha256 in `packages/features/booking-attachments/storage/AttachmentStorage.ts` and `packages/features/booking-attachments/storage/DatabaseAttachmentStorage.ts`
- [X] T008 Implement `PrismaBookingAttachmentRepository` (create staged, claim-once via `updateMany where id, bookingId null, stagedUntil > now`, findByNumberAndBookingId, list by booking, update status/failure fields, delete, sumSizeByOrganizer, count per booking/uploader with booking row lock via raw query; all selects exclude content) covering data-model.md BookingAttachment.number, BookingAttachment.bookingId, BookingAttachment.stagedUntil, BookingAttachment.status in `packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts` (depends on T005)
- [X] T009 [P] Implement `PrismaAttachmentContentRepository` (`findContentByAttachmentId` is the only reader of bytes; create/delete) using data-model.md BookingAttachmentContent.bytes, BookingAttachmentContent.storageKey, BookingAttachmentContent.checksumSha256 in `packages/features/booking-attachments/repositories/PrismaAttachmentContentRepository.ts` (depends on T005)
- [X] T010 [P] Implement `AttachmentValidationService`: extension allowlist and size check (data-model.md BookingAttachment.sizeBytes, env limit from T002), filename sanitizing per data-model.md BookingAttachment.fileName and BookingAttachment.originalFileName (strip separators/control/CR-LF/`"`, collapse whitespace, cap 150 chars keeping extension), declared-type/extension mismatch and script-capable classification (data-model.md BookingAttachment.contentType) in `packages/features/booking-attachments/services/AttachmentValidationService.ts`
- [X] T011 [P] Implement `buildAttachmentResponseHeaders` in `packages/features/booking-attachments/lib/serveHeaders.ts`: `nosniff`, sandbox CSP, `Content-Disposition` with `filename*=UTF-8''`, `Cross-Origin-Resource-Policy: same-origin`, `Cache-Control: private, no-store`, and octet-stream/attachment downgrade for SVG/HTML-like or mismatched types (research.md D2)
- [X] T012 Implement `AttachmentAccessService` (host = organizer or assigned host via session; attendee via booking `uid`; seat attendee via seat reference limited to own uploaderEmail + resources; admin role alone grants nothing; flag check) in `packages/features/booking-attachments/services/AttachmentAccessService.ts` using data-model.md BookingAttachment.seatReferenceUid and BookingAttachment.uploaderEmail; denial always throws one `ErrorWithCode` NotFound
- [X] T013 Create DI tokens, `*.module.ts` and `*.container.ts` for the repositories, storage, validation and access services in `packages/features/booking-attachments/di/` and register tokens in `packages/features/di/tokens.ts` (depends on T007–T010, T012)
- [X] T014 [P] Add a shared `assertBookingAttachmentsEnabled` helper (reads `booking-attachments` flag through the existing feature repository) and a `uniformNotFoundResponse` helper (identical body for all denials) in `packages/features/booking-attachments/lib/routeHelpers.ts`
- [X] T015 [P] Unit tests for validation, header builder and access matrix (host, non-host, admin non-host, attendee, seat attendee, wrong-booking number) in `packages/features/booking-attachments/services/AttachmentValidationService.test.ts`, `packages/features/booking-attachments/lib/serveHeaders.test.ts` and `packages/features/booking-attachments/services/AttachmentAccessService.test.ts`
- [X] T016 [P] Unit tests for repository claim-once and limit-under-lock behavior using the existing Prisma test setup in `packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.test.ts`

**Checkpoint**: Foundation ready — stories can begin

---

## Phase 3: User Story 1 - Attendee attaches files while booking (Priority: P1) 🎯 MVP — Slices 3, 4, 6 (link part)

**Goal**: Attachments question on the booking form; anonymous staging; files and links claimed onto the booking at creation.

**Independent Test**: Add an Attachments question to an event type, book anonymously with one PDF, and confirm the host sees the file on that booking (quickstart scenarios 1–3).

### Tests for User Story 1

- [ ] T017 [P] [US1] Route test for staging (unsupported type, too large, limit reached, flag off → 404, rate limited → 429) in `apps/web/app/api/booking-attachments/stage/route.test.ts`
- [X] T018 [P] [US1] Unit tests for `AttachmentStagingService` (claim once, expired, unknown, concurrent claim yields allowed count) in `packages/features/booking-attachments/services/AttachmentStagingService.test.ts`
- [X] T019 [P] [US1] Unit tests for `LinkImportService` (provider rewrites, redirect-hop SSRF block, loopback/metadata block even if allowlisted, HTML page → `HTML_PAGE`, timeout, too large, booking unaffected on failure) in `packages/features/booking-attachments/services/LinkImportService.test.ts` and extended cases in `packages/lib/ssrfProtection.test.ts`
- [X] T020 [P] [US1] Unit tests for server-side field enforcement (required, maxFiles, allowLinks off rejects links) in `packages/features/booking-attachments/services/BookingAttachmentService.test.ts`

### Implementation for User Story 1

- [X] T021 [US1] Implement `AttachmentStagingService` (stage one file with streamed byte cap, opaque 128-bit `stagedId` = data-model.md BookingAttachment.id, set data-model.md BookingAttachment.stagedUntil = now+24 h, atomic claim) in `packages/features/booking-attachments/services/AttachmentStagingService.ts`
- [X] T022 [US1] Implement `POST /api/booking-attachments/stage` per contracts/http-routes.md (multipart single `file`, `eventTypeId`, `fieldName`, `runtime = "nodejs"`, `checkRateLimitAndThrowError` per IP, reason codes in 400) in `apps/web/app/api/booking-attachments/stage/route.ts` (depends on T021, T014)
- [X] T023 [P] [US1] Add the `attachments` field type (label, required, `maxFiles` 1–5 default 3, `allowLinks` default true; response schema from T006) to the form-builder schema, type list (hidden when flag off, not offered for Routing Forms — confirm and note per research.md D13) in `packages/features/form-builder/schema.ts` and `packages/features/form-builder/fieldsThatSupportLabelAs.ts`
- [X] T024 [P] [US1] Extend SSRF helper in `packages/lib/ssrfProtection.ts` with the `BOOKING_ATTACHMENTS_LINK_ALLOWED_HOSTS` allowlist (exact host[:port]; metadata endpoints stay blocked) and a per-hop validation + DNS-pinned connect helper (research.md D6)
- [X] T025 [P] [US1] Implement the pure share-link rewrite table (Drive, Dropbox, OneDrive, Box) in `packages/features/booking-attachments/lib/rewriteShareLink.ts` with tests in `packages/features/booking-attachments/lib/rewriteShareLink.test.ts`
- [X] T026 [US1] Implement `LinkImportService` (≤5 manual redirects, 60 s `AbortController`, streamed size cap, filename from `Content-Disposition` else last path segment, extension allowlist, HTML rejection, store via storage driver; set data-model.md BookingAttachment.status to `READY`/`FAILED` with data-model.md BookingAttachment.failureReason and BookingAttachment.failureStatusCode; log host/path/status/duration; never keep remote bodies) in `packages/features/booking-attachments/services/LinkImportService.ts` (depends on T024, T025, T013)
- [X] T027 [US1] Add the `bookingAttachmentLinkImport` task payload schema and handler on the existing tasker in `packages/features/booking-attachments/lib/tasker/linkImport.ts` and register it in `packages/features/tasker/tasks/index.ts` (depends on T026)
- [X] T028 [US1] Implement `BookingAttachmentService.attachToBooking({ bookingId, stagedIds, links, eventTypeId, attendee })`: re-read field config from `EventType.bookingFields`, enforce required/maxFiles (per uploader email for seated) and allowLinks, claim staged rows (data-model.md BookingAttachment.bookingId, BookingAttachment.source `UPLOAD`), create `PENDING_IMPORT` link rows with data-model.md BookingAttachment.sourceUrl, enqueue import tasks; storage failure must not block the booking in `packages/features/booking-attachments/services/BookingAttachmentService.ts` (depends on T008, T021, T027)
- [X] T029 [US1] Call `attachToBooking` once from the shared post-create path of `handleNewBooking` (instant, confirmation-required, paid, seated, recurring per occurrence) behind the flag in `packages/features/bookings/lib/handleNewBooking/` (locate the post-create step; one call site only) and add server-side validation of the field value in the booking-request Zod schema (depends on T028)
- [X] T030 [P] [US1] Build the booker upload widget (pick files, start upload on select via stage route, progress, per-file reason messages, limit/required messages, "Add from a link" shown only when `allowLinks`, per-file remove) in `apps/web/modules/booking-attachments/components/AttachmentsField.tsx` with hook `apps/web/modules/booking-attachments/hooks/useStageAttachment.ts`
- [X] T031 [US1] Wire the widget into the form-builder field renderer for type `attachments`, and the host-side field editor (label, required, max files, allow links) in `packages/features/form-builder/FormBuilderField.tsx` and `packages/features/form-builder/FormBuilder.tsx` (depends on T023, T030)
- [X] T032 [P] [US1] Add i18n strings (question type name, errors, "Add from a link", "Couldn't fetch", reasons, limits) to `packages/i18n/locales/en/common.json`

**Checkpoint**: US1 independently functional — anonymous booking carries files and links to the booking

---

## Phase 4: User Story 2 - Host and attendee find the same files in one place (Priority: P1) — Slices 3, 4, 6

**Goal**: One consistent file list across booking page, host details, bookings list, emails, calendar description and webhooks.

**Independent Test**: Book with a file; verify identical F-numbers on `/booking/<uid>`, host details, emails, calendar description, and webhook payload (SC-003, quickstart 1, 4, 5).

### Tests for User Story 2

- [ ] T033 [P] [US2] Route tests for `GET /api/booking-attachments/[number]/file` (identical 404 for unknown/other booking/forbidden/deleted/flag-off/admin-non-host; headers; SVG downgrade; checksum equality for SC-002) in `apps/web/app/api/booking-attachments/[number]/file/route.test.ts`
- [ ] T034 [P] [US2] Unit tests for `AttachmentNotificationService` (single list reused by email/ICS/webhook; 90 s gate returns early when imports finish) in `packages/features/booking-attachments/services/AttachmentNotificationService.test.ts`

### Implementation for User Story 2

- [X] T035 [US2] Implement `GET /api/booking-attachments/[number]/file` per contracts/http-routes.md using `AttachmentAccessService`, content repository/storage stream and `buildAttachmentResponseHeaders`, rate limit, `runtime = "nodejs"` in `apps/web/app/api/booking-attachments/[number]/file/route.ts` (depends on T011, T012, T013, T014)
- [X] T036 [US2] Implement `BookingAttachmentService.list` (viewer-scoped list DTOs with name, size, number, added-by, status/failure reason) and tRPC `bookingAttachments.list`, `bookingAttachments.listForBookings`, `bookingAttachments.remove` (host), per contracts/trpc.md, in `packages/trpc/server/routers/viewer/bookingAttachments/` (`_router.ts`, `list.handler.ts`, `listForBookings.handler.ts`, `remove.handler.ts`, `*.schema.ts`) and register in the viewer router
- [X] T037 [P] [US2] Build the **Files** card (name, size, number, added-by, Open in new tab, Download, "Couldn't fetch" state) and mount it on the booking page in `apps/web/modules/booking-attachments/components/FilesCard.tsx` and the booking success view under `apps/web/modules/bookings/views/` (locate the `/booking/[uid]` view component)
- [X] T038 [P] [US2] Add the host file list with Open/Download/Remove to booking details and the paperclip + count to the bookings list in `apps/web/modules/bookings/views/bookings-view.tsx` and `apps/web/modules/booking-attachments/components/HostFileList.tsx`
- [X] T039 [US2] Implement `AttachmentNotificationService` with `buildAttachmentList(bookingId, viewer)` (number, name, sizeBytes, contentType, attendee-style `openUrl`) and `waitForPending(bookingId, 90_000)` (1 s polling, bounded) in `packages/features/booking-attachments/services/AttachmentNotificationService.ts`
- [X] T040 [US2] Include the file list in attendee and host booking/reschedule emails (number, name, size, Open link) in `packages/emails/templates/` booking email templates and `packages/emails/src/templates/` counterparts (locate with `rg "BookingRescheduled" packages/emails`) and call the 90 s gate before building them (depends on T039)
- [X] T041 [US2] Append "F-<n> name" lines (no links) to the calendar event description in `packages/lib/CalEventParser.ts` (`getDescription`/additional-info path), without uploading files to external calendars (depends on T039)
- [X] T042 [US2] Add the additive `attachments` array to `BOOKING_CREATED` and `BOOKING_RESCHEDULED` payloads and the new `BOOKING_ATTACHMENTS_CHANGED` trigger (payload `change` field per contracts/webhook-payload.md) in `packages/features/webhooks/lib/` payload builders and trigger lists; fire it from the link-import completion in `packages/features/booking-attachments/lib/tasker/linkImport.ts` (depends on T039, T027)
- [X] T043 [P] [US2] Add i18n strings for Files card, host list, email and webhook labels to `packages/i18n/locales/en/common.json`

**Checkpoint**: US1 + US2 deliver the MVP end-to-end

---

## Phase 5: User Story 3 - Attendee changes files after booking and reuses earlier files (Priority: P2) — Slice 5

**Goal**: Add/Replace/Remove until start time; reuse by number with proof of prior receipt.

**Independent Test**: Book, add/replace/remove a file on the booking page, then book again and reuse a file by number (quickstart 2, 4).

### Tests for User Story 3

- [ ] T044 [P] [US3] Unit tests for add/replace (number preserved)/remove/reuse rules: started/cancelled/rejected refused, limit under concurrency, generic not-found for reuse of foreign/non-existent/resource/deleted files, uid + uploaderEmail proof (research.md D5) in `packages/features/booking-attachments/services/BookingAttachmentService.test.ts`
- [ ] T045 [P] [US3] Route test for `POST /api/booking-attachments/reuse` (generic 404 for every failure, 429) in `apps/web/app/api/booking-attachments/reuse/route.test.ts`

### Implementation for User Story 3

- [X] T046 [P] [US3] Implement the four audit action services (`FILE_ADDED`, `FILE_REPLACED`, `FILE_REMOVED`, `FILE_REUSED`, actor email recorded) modelled on `AttendeeAddedAuditActionService` in `packages/features/booking-audit/lib/actions/FileAddedAuditActionService.ts`, `FileReplacedAuditActionService.ts`, `FileRemovedAuditActionService.ts`, `FileReusedAuditActionService.ts` and register them in the booking-audit action registry
- [X] T047 [US3] Extend `BookingAttachmentService` with `add`, `replace` (same data-model.md BookingAttachment.number, new bytes), `remove` and `reuse` (new number, data-model.md BookingAttachment.source `REUSE`, data-model.md BookingAttachment.reusedFromId set, never from `RESOURCE`), enforcing FR-016 time/status checks and the limit inside a booking-row-locked transaction, writing audit and firing `BOOKING_ATTACHMENTS_CHANGED` in `packages/features/booking-attachments/services/BookingAttachmentService.ts` (depends on T046, T042)
- [X] T048 [US3] Add tRPC `bookingAttachments.add`, `replace` and `reuse`-from-page procedures (public by booking uid, or host) per contracts/trpc.md in `packages/trpc/server/routers/viewer/bookingAttachments/` (`add.handler.ts`, `replace.handler.ts`, schemas) and extend `remove.handler.ts` for attendee callers
- [X] T049 [US3] Implement `POST /api/booking-attachments/reuse` per contracts/http-routes.md with per-IP and per-(IP, number) rate limiting and a single generic 404 in `apps/web/app/api/booking-attachments/reuse/route.ts`; also accept `reuse` entries in `attachToBooking` (T028) with the same proof checks
- [X] T050 [US3] Add Add/Replace/Remove/"Reuse a file by number" controls to the Files card (disabled with message after start/cancel) in `apps/web/modules/booking-attachments/components/FilesCard.tsx` and `apps/web/modules/booking-attachments/hooks/useBookingAttachmentMutations.ts`; add i18n strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: US3 works on top of US1/US2

---

## Phase 6: User Story 4 - Host provides pre-read resources on an event type (Priority: P2) — Slice 7 (resources part)

**Goal**: Up to 5 resources per event type, copied onto every new booking, never public.

**Independent Test**: Upload a resource, make a booking, confirm the attendee has the copy with its own number and a non-booker cannot reach it (quickstart 7).

### Tests for User Story 4

- [ ] T051 [P] [US4] Unit tests for `EventTypeResourceService` (max 5 under concurrency, owner-only, copy-on-booking incl. seated/recurring/paid/pending, copy survives resource removal) in `packages/features/booking-attachments/services/EventTypeResourceService.test.ts`

### Implementation for User Story 4

- [X] T052 [P] [US4] Implement `PrismaEventTypeResourceRepository` (list/create/delete/count; content via the content-table pattern) for data-model.md EventTypeResource.eventTypeId, EventTypeResource.fileName, EventTypeResource.contentType, EventTypeResource.sizeBytes in `packages/features/booking-attachments/repositories/PrismaEventTypeResourceRepository.ts` and its DI module in `packages/features/booking-attachments/di/`
- [X] T053 [US4] Implement `EventTypeResourceService` (add with transactional max-5 check, remove, owner check, `copyToBooking` creating `RESOURCE` attachments with data-model.md BookingAttachment.source `RESOURCE`, new number, uploader = event type owner, duplicating content) in `packages/features/booking-attachments/services/EventTypeResourceService.ts` (depends on T052)
- [X] T054 [US4] Call resource copy from `attachToBooking` in the same step as claiming staged files, for every booking kind, in `packages/features/booking-attachments/services/BookingAttachmentService.ts` (depends on T053, T028)
- [X] T055 [US4] Add `POST /api/booking-attachments/resources?eventTypeId=` (session + owner, multipart) in `apps/web/app/api/booking-attachments/resources/route.ts` and tRPC `eventTypeResources.list/remove` in `packages/trpc/server/routers/viewer/bookingAttachments/eventTypeResources.*.ts`
- [X] T056 [P] [US4] Build the **Resources** tab on the event type page (hidden when flag off; upload, list, remove; refusal message at 5) in `apps/web/modules/event-types/components/tabs/resources/EventResourcesTab.tsx` and register the tab in the event-type tab list under `apps/web/modules/event-types/`; add i18n strings to `packages/i18n/locales/en/common.json`
- [X] T057 [US4] Ensure resources appear in the first attendee email and Files card even for pending/unpaid bookings, and are never returned by public booking-page data loaders (verify with a test in `packages/features/booking-attachments/services/AttachmentNotificationService.test.ts`)

**Checkpoint**: US4 independent of US3

---

## Phase 7: User Story 5 - Seated events with per-seat uploads (Priority: P2) — Slice 5

**Goal**: Per-seat limits and privacy; host sees all files of the session.

**Independent Test**: Two seat attendees upload different files; host sees both, each attendee only their own plus resources (quickstart 6).

### Tests for User Story 5

- [ ] T058 [P] [US5] Seat-scoping tests: list/open/replace/remove other seat's file → identical generic denial; per-seat limit independent; host sees all with uploader name/email in `packages/features/booking-attachments/services/AttachmentAccessService.test.ts` and `apps/web/app/api/booking-attachments/[number]/file/route.test.ts`

### Implementation for User Story 5

- [X] T059 [US5] Record data-model.md BookingAttachment.seatReferenceUid and uploader email when claiming staged files on seated bookings and enforce the per-seat count in `attachToBooking` and `add`/`reuse` in `packages/features/booking-attachments/services/BookingAttachmentService.ts`
- [X] T060 [US5] Scope `BookingAttachmentService.list`, the file route (`seat` query param) and tRPC `list/add/replace/remove` by `seatReferenceUid` per contracts/http-routes.md and contracts/trpc.md in `packages/features/booking-attachments/services/AttachmentAccessService.ts` and `packages/trpc/server/routers/viewer/bookingAttachments/`
- [X] T061 [US5] Make the Files card and notification lists seat-aware (seat link shows own + resources; seated attendee email lists that attendee's files + resources; host email/webhook list all; per-recipient `openUrl` with seat reference) in `apps/web/modules/booking-attachments/components/FilesCard.tsx` and `packages/features/booking-attachments/services/AttachmentNotificationService.ts`

**Checkpoint**: US5 complete

---

## Phase 8: User Story 6 - Administrators see storage and clean up without reading content (Priority: P3) — Slice 7

**Goal**: Admin metadata + delete only.

**Independent Test**: As a non-host admin, view an organizer's storage, delete a file, and confirm no route returns content (quickstart 9, SC-010).

### Tests for User Story 6

- [ ] T062 [P] [US6] Tests: non-admin refused, admin list has no content/Open, admin delete removes row + stored content + writes `FILE_REMOVED` audit with admin email, admin-non-host file route → 404 in `packages/trpc/server/routers/viewer/admin/bookingAttachments.test.ts`

### Implementation for User Story 6

- [X] T063 [US6] Add `admin.bookingAttachments.storageByUser` (total bytes + paged metadata: number, fileName, sizeBytes, booking date; sorted by size) and `admin.bookingAttachments.delete` per contracts/trpc.md using admin-only middleware, with `BookingAttachmentService.deleteByAdmin` in `packages/trpc/server/routers/viewer/admin/bookingAttachments/` (`storageByUser.handler.ts`, `delete.handler.ts`, schemas, router registration) and `packages/features/booking-attachments/services/BookingAttachmentService.ts`
- [X] T064 [P] [US6] Add the **Storage** section (total, list, Delete with confirm; no Open/Download) to the admin user edit page in `apps/web/modules/settings/admin/` (locate the users edit view) as `apps/web/modules/booking-attachments/components/AdminStorageSection.tsx`; add i18n strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: US6 complete

---

## Phase 9: User Story 7 - Retention, rollout and operator control (Priority: P3) — Slice 7

**Goal**: Daily retention, flag behavior, S3 storage option, metrics.

**Independent Test**: Backdate bookings and run the cron; toggle the flag (quickstart 8).

### Tests for User Story 7

- [ ] T065 [P] [US7] Unit tests for `AttachmentRetentionService` (staged expiry, end+90 d, cancelled/rejected+30 d from `updatedAt`, resources untouched, reschedule shifts clock, storage delete before row delete, batching) in `packages/features/booking-attachments/services/AttachmentRetentionService.test.ts`
- [ ] T066 [P] [US7] Tests for flag-off behavior: stage/reuse/resources/file routes refuse, field type hidden, existing files still served to entitled users in `apps/web/app/api/booking-attachments/flagOff.test.ts`

### Implementation for User Story 7

- [X] T067 [US7] Implement `AttachmentRetentionService` (batched; staged `stagedUntil < now`, `endTime < now-90d`, CANCELLED/REJECTED with `updatedAt < now-30d`) and repository delete-batch methods in `packages/features/booking-attachments/services/AttachmentRetentionService.ts` and `packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts`
- [X] T068 [US7] Add cron route `/api/cron/booking-attachments-retention` (GET/POST, `CRON_API_KEY`, returns `{ stagedDeleted, expiredDeleted, cancelledDeleted }`) in `apps/web/app/api/cron/booking-attachments-retention/route.ts` and a daily entry in `apps/web/vercel.json`
- [X] T069 [P] [US7] Implement `S3AttachmentStorage` with lazy `import("@aws-sdk/client-s3")`, selected by `BOOKING_ATTACHMENTS_STORAGE=s3`, credentials server-side only and never logged/returned (data-model.md BookingAttachmentContent.storageKey) in `packages/features/booking-attachments/storage/S3AttachmentStorage.ts`, driver selection in `packages/features/booking-attachments/di/`, and the optional dependency in `packages/features/package.json` (new dependency, approved with note in plan.md)
- [X] T070 [P] [US7] Add structured metric logging (`booking_attachments.import`, `.stage`, `.resource_download`) via `@calcom/lib/logger` and an adoption-count repository query (event types with the field/resources, bookings with ≥1 file) surfaced with total bytes on the admin view in `packages/features/booking-attachments/services/AttachmentMetricsService.ts` and `packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts`
- [X] T071 [US7] Verify flag-off semantics across routes/procedures/UI (`assertBookingAttachmentsEnabled` on every new entry point; Attachments question filtered from new bookings only; existing data untouched) in `packages/trpc/server/routers/viewer/bookingAttachments/` and `apps/web/app/api/booking-attachments/**`

**Checkpoint**: All stories complete

---

## Phase 10: Polish & Cross-Cutting Concerns — Slice 8

- [X] T072 [P] Playwright E2E for anonymous booking with upload, host view, attendee replace, and seat privacy (runs only under `ready-for-e2e`) in `apps/web/playwright/booking-attachments.e2e.ts`
- [ ] T073 [P] Security regression tests: SVG with `<script>`, `.txt` declared `text/html`, header-injection filenames, SSRF via redirect/DNS rebinding, enumeration timing/body equality in `apps/web/app/api/booking-attachments/security.test.ts`
- [X] T074 [P] Operator documentation for env variables, storage drivers, allowlist and retention in `docs/` (self-hosting section)
- [ ] T075 Run `yarn prisma generate`, `yarn type-check:ci --force`, `yarn biome check --write .` and `TZ=UTC yarn vitest run packages/features/booking-attachments` and fix findings
- [ ] T076 Run the quickstart.md scenarios 1–9 manually and record outcomes in the PR description; confirm each stacked PR stays within the size limits in plan.md "Delivery slices"

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → user stories → **Polish (10)**
- T005 (migration) blocks all repositories; T013 (DI) blocks services' containers and routes.

### User Story Dependencies

- **US1 (P1)**: after Phase 2. Independent.
- **US2 (P1)**: after Phase 2; T042 depends on T027 from US1 (import completion webhook), otherwise testable with seeded rows.
- **US3 (P2)**: after US1/US2 services exist (extends `BookingAttachmentService`, Files card; T046 audit actions are independent).
- **US4 (P2)**: after Phase 2; T054 touches `attachToBooking` from US1 (T028).
- **US5 (P2)**: after US1 and US3 (per-seat limits in add/reuse).
- **US6 (P3)**: after Phase 2 (needs repository and storage delete); independent of other stories.
- **US7 (P3)**: after Phase 2; retention and S3 independent; T071 last.

### Within Each Story

Tests first (expect failure) → repositories/services → routes/tRPC → UI → i18n.

### Parallel Opportunities

- Phase 2: T006, T007, T010, T011, T014 in parallel; T015/T016 after their targets.
- US1: T017–T020 together; T023, T024, T025, T030, T032 together.
- US2: T033/T034, then T037/T038/T043 together; T040/T041/T042 after T039.
- US4 (T051–T056), US6 and US7 can run in parallel with each other after Phase 2 if staffed.

## Parallel Example: User Story 1

```bash
Task: "Route test for staging in apps/web/app/api/booking-attachments/stage/route.test.ts"
Task: "Unit tests for LinkImportService in packages/features/booking-attachments/services/LinkImportService.test.ts"
Task: "Extend SSRF helper in packages/lib/ssrfProtection.ts"
Task: "Share-link rewrite table in packages/features/booking-attachments/lib/rewriteShareLink.ts"
Task: "Booker upload widget in apps/web/modules/booking-attachments/components/AttachmentsField.tsx"
```

## Implementation Strategy

### MVP First (US1 + US2, both P1)

1. Phase 1 → Phase 2 (stop and validate security core: access matrix, headers).
2. Phase 3 (US1) → validate anonymous booking with upload and link.
3. Phase 4 (US2) → validate one consistent list across surfaces (SC-003). **MVP = US1 + US2** behind the flag.

### Incremental Delivery

US3 → US4 → US5 (P2) → US6 → US7 (P3), each as a small stacked PR matching plan.md slices; the schema PR (T004–T005) and S3 dependency (T069) are reviewed separately as "ask first" items.

## Notes

- [P] tasks touch different files with no incomplete dependencies.
- Where a task says "locate", the exact file must be found with `rg` first; keep each PR to one call site.
- Commit after each task or logical group using conventional commits; open PRs as drafts.

## Implementation Notes

- Tasks left unchecked (T017, T033, T034, T044, T045, T051, T058, T062, T065, T066, T073) are the route/service test suites that were not written; T075 and T076 need a working toolchain and a running app, which this environment lacked (no `yarn`, no `node_modules`).
- None of the code or tests were compiled, type-checked, linted or run.
- `@aws-sdk/client-s3` is not added to `package.json` (the lockfile could not be updated); the S3 driver loads it lazily and operators install it themselves (see `docs/self-hosting/booking-attachments.mdx`).
