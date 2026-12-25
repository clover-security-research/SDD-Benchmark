---

description: "Task list for Booking Attachments"
---

# Tasks: Booking Attachments

**Input**: Design documents from `/specs/001-booking-attachments/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (http-routes, trpc-procedures, webhook-payload, booking-field), quickstart.md

**Tests**: Included. The plan's constitution check requires ≥ 80% coverage on new code and a unit test per service (`agents/rules/testing-coverage-requirements.md`), and the spec defines security success criteria (SC-007, SC-008, SC-009) that need automated tests. Run with `TZ=UTC yarn vitest run <path>`.

**Organization**: Tasks are grouped by user story. Phases 1–2 are the shared foundation; each later phase is an independently testable increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1–US10)
- Paths are relative to the repository root

## Repository rules that apply to every task

- Prisma only inside repositories; services receive repositories by DI (`@evyweb/ioctopus` moduleLoader pattern, see `agents/rules/patterns-dependency-injection.md`). Use `select`, never `include`.
- `ErrorWithCode` outside tRPC; nothing under `packages/features/**` imports `@calcom/trpc`. tRPC hooks live in `apps/web/modules/**`.
- `import type` for types; direct imports, no barrel files; no `as any`; DTOs live in `packages/lib/dto/` as zod schemas with string-literal unions.
- Every user-visible string goes to `packages/i18n/locales/en/common.json` (prefix `attachments_*` / `booking_files_*`).
- Delivery is split into the plan's 13 slices (≤ 500 lines / ≤ 10 code files each); the **Slice** note in each phase says where to cut PRs.
- Schema changes and the new `@aws-sdk/client-s3` dependency need reviewer approval (CLAUDE.md "ask first"); they are isolated in T001–T003 and T091–T093 for that reason.

---

## Phase 1: Setup (Schema, flag, configuration) — Slice 1

**Purpose**: Database objects, feature flag and operator configuration. Needs schema approval before dependent code merges.

- [X] T001 Add enums `BookingAttachmentKind`, `BookingAttachmentOrigin`, `BookingAttachmentState`, models `BookingAttachment` and `BookingAttachmentContent`, relations on `Booking`, `BookingSeat`, `EventType`, plus enum values `WebhookTriggerEvents.BOOKING_ATTACHMENTS_CHANGED` and `BookingAuditAction.FILE_ADDED|FILE_REPLACED|FILE_REMOVED|FILE_REUSED` in `packages/prisma/schema.prisma`; fields and indexes per data-model.md `BookingAttachment.fileNumber`, `BookingAttachment.kind`, `BookingAttachment.origin`, `BookingAttachment.state`, `BookingAttachment.failureReason`, `BookingAttachment.stagedHandle`, `BookingAttachment.stagedVisitorKey`, `BookingAttachment.stagedExpiresAt`, `BookingAttachment.bookingId`, `BookingAttachment.bookingSeatId`, `BookingAttachment.eventTypeId`, `BookingAttachment.addedByUserId`, `BookingAttachment.addedByName`, `BookingAttachment.addedByEmail`, `BookingAttachment.name`, `BookingAttachment.contentType`, `BookingAttachment.size`, `BookingAttachment.sourceUrl`, `BookingAttachment.storageKey`, `BookingAttachment.storageKind` and `BookingAttachmentContent.attachmentId`, `BookingAttachmentContent.data`
- [X] T002 Create migration `packages/prisma/migrations/<timestamp>_booking_attachments/migration.sql` (tables, sequence-backed `BookingAttachment.fileNumber`, indexes, enum additions, and the raw-SQL CHECK constraints mirroring the kind rules in data-model.md "Constraints"); run `yarn prisma generate` afterwards (depends on T001)
- [X] T003 [P] Create feature-flag seed migration `packages/prisma/migrations/<timestamp>_seed_booking_attachments_feature/migration.sql` inserting slug `booking-attachments` (`OPERATIONAL`, `enabled=false`, `ON CONFLICT DO NOTHING`) per `agents/rules/data-prisma-feature-flags.md`
- [X] T004 [P] Create operator config reader `packages/lib/bookingAttachmentsConfig.ts` exposing max file bytes (`BOOKING_ATTACHMENTS_MAX_FILE_BYTES`, default 25 MB), store kind (`BOOKING_ATTACHMENTS_STORAGE`, default `database`), allowed internal link hosts (`BOOKING_ATTACHMENTS_ALLOWED_LINK_HOSTS`), pending-cap bytes (default 100 MB); add the variables to `.env.example`
- [X] T005 [P] Add the `BookingAttachmentKind`/`Origin`/`State` string-literal unions and DTO zod schemas `BookingAttachmentDto` (with `addedByRole`) and `BookingAttachmentForAdminDto` (no content URL) in `packages/lib/dto/BookingAttachmentDto.ts`, following contracts/trpc-procedures.md "DTOs"; field constraints cite data-model.md `BookingAttachment.name`, `BookingAttachment.size`, `BookingAttachment.state`, `BookingAttachment.failureReason`

**Checkpoint**: `yarn prisma generate` succeeds and types compile.

---

## Phase 2: Foundational (Blocking prerequisites) — Slices 2 and 4 (access/serving part)

**Purpose**: Storage, repository, DI, validation helpers and the access/serving path that every story uses.

**⚠️ CRITICAL**: No user story can start until this phase is complete.

- [X] T006 [P] Implement accepted-extension list (FR-003), final-extension decision, and the fixed extension→serve-type map with per-extension header policy (R5, including the PDF fallback) in `packages/features/booking-attachments/lib/fileTypes.ts`
- [X] T007 [P] Implement name sanitiser (strip control chars, path separators, bidi controls; collapse whitespace; ≤ 255 chars) in `packages/features/booking-attachments/lib/sanitize.ts`, enforcing data-model.md `BookingAttachment.name`; also helpers to strip query strings from URLs before logging (data-model.md `BookingAttachment.sourceUrl`)
- [X] T008 [P] Define `AttachmentStorage` interface (`put`, `getStream`, `delete`, `copy`) in `packages/features/booking-attachments/storage/AttachmentStorage.ts`
- [X] T009 Implement `DatabaseAttachmentStorage` (writes the unmodified buffer to `BookingAttachmentContent`, byte-for-byte per FR-004) in `packages/features/booking-attachments/storage/DatabaseAttachmentStorage.ts`; the Prisma access goes through a content repository `packages/features/booking-attachments/repositories/PrismaBookingAttachmentContentRepository.ts` citing data-model.md `BookingAttachmentContent.data` and `BookingAttachmentContent.attachmentId` (depends on T008)
- [X] T010 Implement `PrismaBookingAttachmentRepository` in `packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts` (`select` only; methods: create staged, atomic claim `UPDATE … WHERE kind='STAGED' AND bookingId IS NULL` returning count, findById, findByBooking, findBySeat, countByBookingAndSeat, update state/name/size, delete, sum pending bytes by `stagedVisitorKey`, resource count by event type); cite data-model.md `BookingAttachment.kind`, `BookingAttachment.stagedHandle`, `BookingAttachment.stagedExpiresAt`, `BookingAttachment.stagedVisitorKey`, `BookingAttachment.storageKind`, `BookingAttachment.storageKey`
- [X] T011 Create DI tokens and modules/containers for the repositories, storage and (later) services in `packages/features/booking-attachments/di/tokens.ts`, `…/di/BookingAttachmentRepository.module.ts`, `…/di/AttachmentStorage.module.ts`; register tokens in `packages/features/di/tokens.ts`
- [X] T012 [P] Add feature-flag check helper `isBookingAttachmentsEnabled` using the existing `FeaturesRepository` in `packages/features/booking-attachments/lib/featureFlag.ts` (mutation routes 404 when off; reads keep working, R17)
- [X] T013 Implement `AttachmentAccessService.authorise({ attachmentId, session?, bookingUid?, seatUid? })` returning role and capabilities (host = organizer or host on that booking, not merely `EventType.hosts`; booking uid for non-seated; seat reference uid for seated; admins get nothing; one indistinguishable "not found" result; attendee mutation window `now < startTime`, not cancelled, own file only, never `origin=RESOURCE`) in `packages/features/booking-attachments/services/AttachmentAccessService.ts` with DI module/container; cite data-model.md `BookingAttachment.bookingId`, `BookingAttachment.bookingSeatId`, `BookingAttachment.addedByEmail`, `BookingAttachment.origin`
- [X] T014 Implement content-serving route `GET /api/booking-attachments/[id]/content` (extension-derived `Content-Type`, `nosniff`, sandbox CSP per extension policy, RFC 5987 `Content-Disposition` inline/attachment, `Cache-Control: private, no-store`, `Cross-Origin-Resource-Policy: same-origin`, identical 404 body for not found and not allowed) in `apps/web/app/api/booking-attachments/[id]/content/route.ts`, using `defaultResponderForAppDir` per contracts/http-routes.md (depends on T006, T013)
- [X] T015 [P] Unit tests for `fileTypes.ts` (accepted/rejected extensions, double extensions, no extension, header policy per type) in `packages/features/booking-attachments/lib/fileTypes.test.ts`
- [X] T016 [P] Unit tests for `sanitize.ts` (control chars, bidi, path separators, 255 cap, markup and CRLF cases from quickstart scenario 10, query-string stripping) in `packages/features/booking-attachments/lib/sanitize.test.ts`
- [X] T017 [P] Unit tests for `AttachmentAccessService` covering the full access matrix: organizer, booking host, team host not on booking, instance admin, anonymous with bare number, booking-uid holder, seat A vs seat B, post-start mutation, resource file mutation, cancelled booking (SC-007) in `packages/features/booking-attachments/services/AttachmentAccessService.test.ts`
- [X] T018 [P] Unit tests for the content route headers and 404 uniformity (hostile SVG, `.pdf` declared `text/html`; SC-009) in `apps/web/app/api/booking-attachments/[id]/content/route.test.ts`
- [X] T019 [P] Integration test for repository claim atomicity and `fileNumber` uniqueness under parallel inserts in `packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.integration-test.ts`

**Checkpoint**: Foundation ready; user stories can begin.

---

## Phase 3: User Story 1 - Attendee attaches files while booking (Priority: P1) 🎯 MVP — Slices 4 (upload) and 5

**Goal**: Attachments question on the event type; attendee uploads immediately, booking claims the files, host sees identical bytes.

**Independent Test**: Event type with an Attachments question, anonymous booking with one PDF, host opens the booking and the PDF's sha256 matches (quickstart 1–2).

### Tests for User Story 1

- [X] T020 [P] [US1] Unit tests for `AttachmentUploadService` (type, empty, over-limit abort at limit+1 with nothing partial, rate limit, pending cap, question lookup, storage failure → retryable) in `packages/features/booking-attachments/services/AttachmentUploadService.test.ts`
- [X] T021 [P] [US1] Unit tests for `BookingAttachmentService.claim` (max files per attendee, required, atomic double-claim, unknown/claimed id same error, byte-identical storage) in `packages/features/booking-attachments/services/BookingAttachmentService.test.ts`
- [X] T022 [P] [US1] Unit tests for the `attachments` response validation (required message naming the label, `maxFiles`, `allowLinks`, item shapes) in `packages/features/bookings/lib/getBookingResponsesSchema.attachments.test.ts`

### Implementation for User Story 1

- [X] T023 [US1] Implement `AttachmentUploadService` (validate, stream with size cap, stage with 128-bit handle and 24 h expiry, visitor-key HMAC of IP + cookie, `checkRateLimitAndThrowError`, pending-cap sum) in `packages/features/booking-attachments/services/AttachmentUploadService.ts` with DI module; cite data-model.md `BookingAttachment.stagedHandle`, `BookingAttachment.stagedExpiresAt`, `BookingAttachment.stagedVisitorKey`, `BookingAttachment.size`, `BookingAttachment.contentType`, `BookingAttachment.name`, `BookingAttachment.origin`
- [X] T024 [US1] Implement `POST /api/booking-attachments/upload` and `DELETE /api/booking-attachments/staged/[stagedId]` per contracts/http-routes.md (400/429/503 codes, flag check) in `apps/web/app/api/booking-attachments/upload/route.ts` and `apps/web/app/api/booking-attachments/staged/[stagedId]/route.ts` (depends on T012, T023)
- [X] T025 [US1] Implement `BookingAttachmentService.claim` (atomic claim in a transaction with per-attendee/seat count check, create `BOOKING` rows, record uploader name/email lower-cased, clear `stagedHandle`) in `packages/features/booking-attachments/services/BookingAttachmentService.ts` with DI module/container; cite data-model.md `BookingAttachment.bookingId`, `BookingAttachment.kind`, `BookingAttachment.addedByName`, `BookingAttachment.addedByEmail`, `BookingAttachment.stagedHandle`
- [X] T026 [US1] Register field type `attachments` (config `maxFiles` 1–5 default 3, `allowLinks` default true, `label`, `required`) in `packages/features/form-builder/fieldTypes.ts`, `packages/features/form-builder/schema.ts`, and the shared enum in `packages/prisma/zod-utils.ts`; hide it from routing-form type pickers and from the editor when the flag is off (contracts/booking-field.md; R9)
- [X] T027 [US1] Add server-side validation of `responses.attachments` (length ≤ `maxFiles`, required ⇒ error naming the label, link items rejected when `allowLinks` is false, item shapes `upload|link|reuse`) in `packages/features/bookings/lib/getBookingResponsesSchema.ts`
- [X] T028 [US1] Build the attendee `AttachmentsField` widget (select files, per-file immediate upload with progress and remove, limit message, hidden link UI when `allowLinks` false, never blocks Confirm for in-progress uploads) in `apps/web/modules/booking-attachments/components/AttachmentsField.tsx` and wire it in `packages/features/form-builder/widgets.tsx`; add strings to `packages/i18n/locales/en/common.json`
- [X] T029 [US1] Build the host-side question editor controls (label, required, max files, allow links) in `packages/features/form-builder/FormBuilder.tsx` (field-type specific section) with strings in `packages/i18n/locales/en/common.json`
- [X] T030 [US1] Claim staged uploads during booking creation (non-seated, non-recurring first) and store the read-only `responses.attachments` summary `[{ fileNumber, name }]` in place of raw ids, inside `packages/features/bookings/lib/handleNewBooking/` (new helper file `claimBookingAttachments.ts` plus a single call site)
- [X] T031 [US1] Handle payment, requires-confirmation, round-robin, collective and instant flows identically by invoking the claim at booking-row creation time (before payment/approval) and add recurring support: first occurrence claims, other occurrences get independent copies via `storage.copy` (R11) in `packages/features/booking-attachments/services/BookingAttachmentService.ts` and `packages/features/bookings/lib/handleNewBooking/claimBookingAttachments.ts`
- [X] T032 [P] [US1] Unit tests for recurring copy behaviour and payment/confirmation timing in `packages/features/bookings/lib/handleNewBooking/claimBookingAttachments.test.ts`

**Checkpoint**: US1 is fully functional; MVP can be validated with quickstart 1–2.

---

## Phase 4: User Story 2 - Attendee adds a file from a share link (Priority: P1) — Slices 3 and 6

**Goal**: Links are fetched after booking creation, stored as copies, failures never fail the booking, first emails wait up to 90 s.

**Independent Test**: Book with a public file URL → stored copy; book with a 404 URL → booking exists and entry shows "Couldn't fetch"; internal addresses never fetched (quickstart 3–4, 14).

### Tests for User Story 2

- [X] T033 [P] [US2] Unit tests for `ssrfSafeFetch` (loopback, link-local/metadata, private ranges, IPv4-mapped IPv6, redirect to private host, DNS rebinding via injected resolver, credentials in URL, 5-hop cap, 60 s timeout, size cap, partial cleanup, allow-list that never admits metadata addresses; SC-008) in `packages/lib/ssrfSafeFetch.test.ts`
- [X] T034 [P] [US2] Unit tests for share-link rewriting (Drive, Dropbox, OneDrive, Box, passthrough) in `packages/features/booking-attachments/lib/shareLinks.test.ts`
- [X] T035 [P] [US2] Unit tests for `AttachmentLinkImportService` (header filename vs last path segment, type rules, each failure reason code, import after the entry was removed is discarded, cancelled booking abandoned, logs contain host/outcome/duration only) in `packages/features/booking-attachments/services/AttachmentLinkImportService.test.ts`
- [X] T036 [P] [US2] Unit tests for the email gate (all settled → release once, 90 s timer → release once, idempotent marker) in `packages/features/booking-attachments/services/AttachmentEmailGate.test.ts`

### Implementation for User Story 2

- [X] T037 [P] [US2] Implement DNS-pinned SSRF-safe fetch using `node:http/https` with a custom `lookup` (no new dependency unless `undici` already resolves; R7), manual redirects with per-hop re-validation, deadline and size streaming, reusing `isPrivateIP`/`isBlockedHostname` from `packages/lib/ssrfProtection.ts` and the allow-list from T004, in `packages/lib/ssrfSafeFetch.ts`
- [X] T038 [P] [US2] Implement share-link rewriting in `packages/features/booking-attachments/lib/shareLinks.ts`
- [X] T039 [US2] Implement `AttachmentLinkImportService` (rewrite → fetch → sanitize name from `Content-Disposition` else last segment → store → set `READY` or `FAILED` with a fixed reason code `HTTP_404|TIMEOUT|TOO_LARGE|BLOCKED_DESTINATION|UNSUPPORTED_TYPE|NOT_A_FILE`; never relay remote bodies/headers) in `packages/features/booking-attachments/services/AttachmentLinkImportService.ts` with DI module; cite data-model.md `BookingAttachment.state`, `BookingAttachment.failureReason`, `BookingAttachment.sourceUrl`, `BookingAttachment.name`, `BookingAttachment.contentType`, `BookingAttachment.size`, `BookingAttachment.origin` (depends on T037, T038)
- [X] T040 [US2] Extend `BookingAttachmentService` with `addLinkEntries` creating `IMPORTING` rows (`origin=LINK`, per-attendee limit counted, links rejected when not allowed) and call it from the booking-creation claim helper in `packages/features/booking-attachments/services/BookingAttachmentService.ts` and `packages/features/bookings/lib/handleNewBooking/claimBookingAttachments.ts`
- [X] T041 [P] [US2] Create tasker types, `BookingAttachmentTasker`, `BookingAttachmentTriggerTasker`, `BookingAttachmentSyncTasker`, `BookingAttachmentTaskService` in `packages/features/booking-attachments/lib/tasker/` mirroring `packages/features/calendars/lib/tasker/`, and DI wiring
- [X] T042 [P] [US2] Create Trigger.dev task `config.ts` (queue, retry with `outOfMemory`, machine), `schema.ts` (zod payload) and `import-link.ts` (`schemaTask`, dynamic import of the service) in `packages/features/booking-attachments/lib/tasker/trigger/`
- [X] T043 [US2] Implement `AttachmentEmailGate` (`releaseIfAllSettled(bookingId)` after each import; delayed `release(bookingId)` at +90 s; idempotent via update-where-null on `Booking.metadata.attachmentsEmailsReleasedAt`, data-model.md "Batch marker") in `packages/features/booking-attachments/services/AttachmentEmailGate.ts`
- [X] T044 [US2] Defer first booking emails while imports are pending (immediate when none) by changing dispatch in `packages/features/bookings/lib/BookingEmailSmsHandler.ts` and its call site under `packages/features/bookings/lib/handleNewBooking/`, covering the requires-confirmation and payment variants (R8; depends on T043)
- [X] T045 [US2] Implement `POST /api/booking-attachments/link` (add a link-sourced file to an existing booking before start; 202/400/404 per contract) in `apps/web/app/api/booking-attachments/link/route.ts`
- [X] T046 [US2] Add link input to the widget (`Add from a link`, hidden when disallowed) and "Couldn't fetch" entry state with retry-by-replace in `apps/web/modules/booking-attachments/components/AttachmentsField.tsx`; strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: US1 and US2 both work; P1 scope complete.

---

## Phase 5: User Story 3 - Attendee reviews and changes files after booking (Priority: P2) — Slices 4 (replace/remove) and 7 (card)

**Goal**: Files card on the booking page with Add/Replace/Remove until start, Open/Download always, seat isolation.

**Independent Test**: Open the booking via its link, replace a file (number unchanged), see controls disappear after start; seat B cannot see seat A (quickstart 5, 7).

### Tests for User Story 3

- [X] T047 [P] [US3] Unit tests for `BookingAttachmentService` add/replace/remove (number kept on replace, replace of a failed link, post-start refusal, own-files-only, resource files immutable for attendees) in `packages/features/booking-attachments/services/BookingAttachmentService.mutations.test.ts`
- [X] T048 [P] [US3] Unit tests for the Files-card query (non-seated lists all + resources; seat caller gets own + resources only, no other names/emails) in `packages/features/booking-attachments/services/BookingAttachmentQueryService.test.ts`

### Implementation for User Story 3

- [X] T049 [US3] Extend `BookingAttachmentService` with `replace` (same `BookingAttachment.fileNumber`, new bytes or new link → `IMPORTING`) and `remove` (record then content, storage first) in `packages/features/booking-attachments/services/BookingAttachmentService.ts`
- [X] T050 [US3] Implement `PUT /api/booking-attachments/[id]` and `DELETE /api/booking-attachments/[id]` per contracts/http-routes.md in `apps/web/app/api/booking-attachments/[id]/route.ts`, authorising through `AttachmentAccessService` (depends on T049)
- [X] T051 [US3] Implement `BookingAttachmentQueryService` for the Files card (attendee view, seat-scoped view, resources included) in `packages/features/booking-attachments/services/BookingAttachmentQueryService.ts` with DI; and route `GET /api/booking-attachments/booking/[bookingUid]` (`?seatUid=`) in `apps/web/app/api/booking-attachments/booking/[bookingUid]/route.ts`
- [X] T052 [P] [US3] Build `FilesCard` component (name, size, `F-n`, who added, Open in new tab, Download, Add/Replace/Remove only when allowed, plain-text names) in `apps/web/modules/booking-attachments/components/FilesCard.tsx` and data hook in `apps/web/modules/booking-attachments/hooks/useBookingFiles.ts`; strings in `packages/i18n/locales/en/common.json`
- [X] T053 [US3] Mount `FilesCard` on the booking page (pass booking uid or seat uid; honour `?file=F-n` highlighting) in `apps/web/modules/bookings/views/bookings-single-view.tsx`

**Checkpoint**: US1–US3 work together.

---

## Phase 6: User Story 4 - Host sees and manages files on bookings (Priority: P2) — Slice 7

**Goal**: Paperclip and count in the bookings list; details sheet lists, opens, downloads and removes.

**Independent Test**: As organizer open a booking with a PDF and image, view both, download one, remove one; a team host not on the booking is denied (quickstart 5).

### Tests for User Story 4

- [X] T054 [P] [US4] Unit tests for tRPC `list`, `remove`, `counts` (host-on-booking only, no N+1 single batched query, actor audited) in `packages/trpc/server/routers/viewer/bookingAttachments/bookingAttachments.handlers.test.ts`

### Implementation for User Story 4

- [X] T055 [US4] Add `listForHost`, `removeAsHost`, and batched `countByBookingIds` methods to `BookingAttachmentService`/repository in `packages/features/booking-attachments/services/BookingAttachmentService.ts` and `…/repositories/PrismaBookingAttachmentRepository.ts`
- [X] T056 [US4] Create tRPC router `viewer.bookingAttachments` with `list`, `remove`, `counts` and zod schemas in `packages/trpc/server/routers/viewer/bookingAttachments/` (`_router.ts`, `list.handler.ts`, `remove.handler.ts`, `counts.handler.ts`, `*.schema.ts`) and register it in `packages/trpc/server/routers/viewer/_router.ts`; errors via `ErrorWithCode`
- [X] T057 [P] [US4] Add paperclip + count to the bookings list rows using `counts` in `apps/web/modules/bookings/views/bookings-view.tsx` (and the list item component it renders)
- [X] T058 [P] [US4] Add file list with Open, Download, Remove (and uploader name/email on seated bookings, FR-021) to `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`; strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: Hosts can consume attachments end to end.

---

## Phase 7: User Story 5 - Host provides pre-read resources on an event type (Priority: P2) — Slice 8

**Goal**: Resources tab (≤ 5 files) copied onto each new booking; unreachable by non-bookers.

**Independent Test**: Upload a workbook resource, book, confirm a copy with its own number; non-booker cannot reach it (quickstart 9).

### Tests for User Story 5

- [X] T059 [P] [US5] Unit tests for `EventTypeResourceService` (owner only, 5-file cap in a transaction, remove leaves earlier copies, copy-on-booking with owner as adder) in `packages/features/booking-attachments/services/EventTypeResourceService.test.ts`

### Implementation for User Story 5

- [X] T060 [US5] Implement `EventTypeResourceService` (`attach` from staged upload, `list`, `remove`, `copyToBooking`) in `packages/features/booking-attachments/services/EventTypeResourceService.ts` with DI; cite data-model.md `BookingAttachment.eventTypeId`, `BookingAttachment.kind`, `BookingAttachment.addedByUserId`, `BookingAttachment.origin`
- [X] T061 [US5] Extend `POST /upload` to accept `kind=resource` for the event-type owner (authenticated) in `apps/web/app/api/booking-attachments/upload/route.ts`
- [X] T062 [US5] Add tRPC procedures `resources.list`, `resources.attach`, `resources.remove` (owner only) in `packages/trpc/server/routers/viewer/bookingAttachments/resources*.handler.ts` and schemas, registered in the router from T056
- [X] T063 [US5] Copy resources onto every new booking (each recurring occurrence too, at creation time before payment/approval) from `packages/features/bookings/lib/handleNewBooking/claimBookingAttachments.ts`
- [X] T064 [P] [US5] Build the Resources tab (upload up to 5, list, remove, owner-only) in `apps/web/modules/event-types/components/tabs/resources/EventResourcesTab.tsx` and register the tab in the event-type tabs map; strings in `packages/i18n/locales/en/common.json`
- [X] T065 [US5] Ensure resource rows are excluded from the public booking page and unauthenticated queries (verify through `AttachmentAccessService` and the Files-card query; add a regression test) in `packages/features/booking-attachments/services/AttachmentAccessService.test.ts`

**Checkpoint**: Resources work and are private to bookers.

---

## Phase 8: User Story 8 - Files in emails, calendar descriptions and webhooks (Priority: P2) — Slice 9

**Goal**: Every surface lists the same files as plain text; attachments-changed webhook and audit trail.

**Independent Test**: Booking with two files → email, calendar description and webhook list the same two; removing one fires `BOOKING_ATTACHMENTS_CHANGED` (quickstart 10).

### Tests for User Story 8

- [X] T066 [P] [US8] Unit tests for email Files-list rendering and calendar description lines (number, name, size, link; hostile name `<b>x</b>\nBcc: a@b.c` stays plain text) in `packages/emails/templates/booking-attachments-list.test.ts` and `packages/lib/CalEventParser.attachments.test.ts`
- [X] T067 [P] [US8] Unit tests for webhook payload factory (`attachments` on created/rescheduled, new trigger payload, signing unchanged) in `packages/features/webhooks/lib/factory/versioned/attachments.test.ts`
- [X] T068 [P] [US8] Unit tests for the four audit action services (data holds number/name/size; link imports record host/outcome/duration only, no query strings) in `packages/features/booking-audit/lib/actions/FileAuditActionServices.test.ts`

### Implementation for User Story 8

- [X] T069 [US8] Add optional `attachments?: { number; name; size; url }[]` to `CalendarEvent` and populate it from the booking's current files in `packages/types/Calendar.d.ts` and the builder used by `packages/features/bookings/lib/handleNewBooking/`; no breaking change
- [X] T070 [P] [US8] Add a Files list block (number, name, size, Open link) to booking email templates, including reschedule variants, in `packages/emails/src/templates/` (shared component) and the templates that render it; text-escaped
- [X] T071 [P] [US8] Add number + name lines to calendar descriptions (all calendar integrations share this) in `packages/lib/CalEventParser.ts`
- [X] T072 [US8] Add `BOOKING_ATTACHMENTS_CHANGED` to webhook constants, trigger picker UI and versioned payload factory, and an optional `attachments` array on created/rescheduled payloads, in `packages/features/webhooks/lib/constants.ts`, `packages/features/webhooks/lib/dto/`, `packages/features/webhooks/lib/factory/versioned/`, and `packages/features/bookings/lib/getWebhookPayloadForBooking.ts`
- [X] T073 [P] [US8] Add `FileAddedAuditActionService`, `FileReplacedAuditActionService`, `FileRemovedAuditActionService`, `FileReusedAuditActionService` following `AttendeeAddedAuditActionService` in `packages/features/booking-audit/lib/actions/`, and register them
- [X] T074 [US8] Emit audit entries (actor email, admin as actor for admin deletes) and fire the attachments-changed webhook from `BookingAttachmentService` add/replace/remove/reuse paths in `packages/features/booking-attachments/services/BookingAttachmentService.ts`; link imports log host/outcome/duration without query strings (FR-030) in `AttachmentLinkImportService.ts`

**Checkpoint**: All notification surfaces agree.

---

## Phase 9: User Story 6 - Attendee reuses a file sent before (Priority: P3) — Slice 10

**Goal**: Reuse by number with proof of access to the earlier booking; generic failure otherwise.

**Independent Test**: Booking A has a file; booking B (same email) reuses it with A's link → new number, A unchanged; number alone fails identically to a missing number (quickstart 11).

### Tests for User Story 6

- [X] T075 [P] [US6] Unit tests for reuse (success, number-only, email mismatch, wrong earlier booking, seat variants, limit exceeded → `limit_reached`, all other failures the same `cannot_reuse`, same response shape for unknown number) in `packages/features/booking-attachments/services/BookingAttachmentService.reuse.test.ts`

### Implementation for User Story 6

- [X] T076 [US6] Implement `BookingAttachmentService.reuse` (requires earlier booking uid, seat uid if seated, earlier file `kind=BOOKING` belonging to that booking, `addedByEmail` equal to the current attendee email, before start, limit counted, storage copy, `origin=REUSE`) in `packages/features/booking-attachments/services/BookingAttachmentService.ts`; cite data-model.md `BookingAttachment.addedByEmail`, `BookingAttachment.origin`, `BookingAttachment.fileNumber`
- [X] T077 [US6] Implement `POST /api/booking-attachments/reuse` per contracts/http-routes.md in `apps/web/app/api/booking-attachments/reuse/route.ts`
- [X] T078 [US6] Handle `reuse` items in booking creation claim helper in `packages/features/bookings/lib/handleNewBooking/claimBookingAttachments.ts`, and add a "Use a file sent before" control (file number + earlier booking link) to `apps/web/modules/booking-attachments/components/AttachmentsField.tsx` and `FilesCard.tsx`; strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: Reuse works without weakening access rules.

---

## Phase 10: User Story 7 - Seated events (Priority: P3) — Slice 5 (seats)

**Goal**: Per-seat limit and isolation on the shared booking; seat cancellation removes only that seat's files.

**Independent Test**: Two seats each attach a resume; host sees both, each attendee sees only own; cancel one seat → only its files vanish (quickstart 8).

### Tests for User Story 7

- [X] T079 [P] [US7] Unit tests for per-seat limit counting, seat-link-only mutation, and `removeForSeat` (storage content removed before rows; other seats untouched) in `packages/features/booking-attachments/services/BookingAttachmentService.seats.test.ts`

### Implementation for User Story 7

- [X] T080 [US7] Set `BookingAttachment.bookingSeatId` on claim/link/reuse for seat attendees and enforce `COUNT WHERE bookingId AND bookingSeatId` in the same transaction in `packages/features/booking-attachments/services/BookingAttachmentService.ts` and the seats flow `packages/features/bookings/lib/handleSeats/` (new-seat and existing-booking-add-seat paths)
- [X] T081 [US7] Implement `BookingAttachmentService.removeForSeat` and call it from the seat-cancel path (`packages/features/bookings/lib/handleSeats/cancel/` or the seat cancellation handler where the seat row is deleted)
- [X] T082 [US7] Ensure the host views (details sheet, tRPC `list`, webhooks) show every seat's files with uploader name/email, while attendee views stay seat-scoped, by adding seat-aware mapping in `packages/features/booking-attachments/services/BookingAttachmentQueryService.ts` and DTO mapping in `packages/trpc/server/routers/viewer/bookingAttachments/list.handler.ts`

**Checkpoint**: Seated events behave per spec.

---

## Phase 11: User Story 9 - Administrator views storage and cleans up (Priority: P3) — Slice 11

**Goal**: Admin storage totals/list/delete only, no content access.

**Independent Test**: Admin sees total and file list for a user, deletes one, total drops; no open/download is possible (quickstart 12).

### Tests for User Story 9

- [X] T083 [P] [US9] Unit tests for `AttachmentAdminService` and admin handlers (non-admin FORBIDDEN, totals by organizer, list DTO has no content URL, delete audited with admin actor) in `packages/features/booking-attachments/services/AttachmentAdminService.test.ts` and `packages/trpc/server/routers/viewer/admin/attachmentStorage/attachmentStorage.handlers.test.ts`

### Implementation for User Story 9

- [X] T084 [US9] Add repository aggregations (`SUM(size)`, count, cursor-paged list joined on `Booking.userId`) in `packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts`, and implement `AttachmentAdminService` in `packages/features/booking-attachments/services/AttachmentAdminService.ts` with DI
- [X] T085 [US9] Create tRPC procedures `viewer.admin.attachmentStorage.summary|list|delete` behind the existing admin procedure pattern in `packages/trpc/server/routers/viewer/admin/attachmentStorage/` and register in the admin router
- [X] T086 [US9] Add the Storage section (total, list with number/name/size/booking date, Delete only) to `apps/web/modules/users/views/users-edit-view.tsx` using a hook in `apps/web/modules/booking-attachments/hooks/useAdminAttachmentStorage.ts`; strings in `packages/i18n/locales/en/common.json`

**Checkpoint**: Admins manage capacity, not content.

---

## Phase 12: User Story 10 - Retention and cleanup (Priority: P3) — Slice 12

**Goal**: Unattended deletion: staged 24 h, bookings 90 days after end / 30 days after cancel or reject, resources exempt.

**Independent Test**: With fake timers, files are deleted at 91 days and not at 89; cancelled at 31; staged at 24 h (quickstart 13).

### Tests for User Story 10

- [X] T087 [P] [US10] Unit tests for `AttachmentRetentionService` thresholds (89/91 days, 29/31 days cancel/reject, rescheduled uses new end time, resources exempt, bytes removed before rows, a per-file failure is logged and retried next run) in `packages/features/booking-attachments/services/AttachmentRetentionService.test.ts`

### Implementation for User Story 10

- [X] T088 [US10] Implement `AttachmentRetentionService` (`deleteExpiredStaged`, `deleteExpiredBookingFiles` in batches; use a dedicated cancellation timestamp if one exists on `Booking`, else `updatedAt`, R16) and the repository queries in `packages/features/booking-attachments/services/AttachmentRetentionService.ts` and `…/repositories/PrismaBookingAttachmentRepository.ts`, with DI
- [X] T089 [US10] Add secret-protected cron routes `apps/web/app/api/cron/booking-attachments-staged-cleanup/route.ts` (hourly) and `apps/web/app/api/cron/booking-attachments-cleanup/route.ts` (daily) following sibling cron routes, and register both in `apps/web/vercel.json`
- [X] T090 [US10] Call `BookingAttachmentService` bulk removal before booking delete, user delete and event-type delete so stored content is removed before cascade (data-model.md "Relationships"); update the call sites that delete bookings, users and event types (locate with `rg "booking.delete|user.delete|eventType.delete" packages/features packages/trpc`) and add a regression test in `packages/features/booking-attachments/services/BookingAttachmentService.deletion.test.ts`

**Checkpoint**: All user stories complete.

---

## Phase 13: Polish & Cross-Cutting Concerns — Slice 13 and wrap-up

**Purpose**: Optional S3 store and release hardening.

- [ ] T091 [P] Implement `S3AttachmentStorage` (streaming `getStream`, `put`, `delete`, `copy`) with a dynamic import of `@aws-sdk/client-s3` in `packages/features/booking-attachments/storage/S3AttachmentStorage.ts`; **blocked on dependency approval** for adding `@aws-sdk/client-s3` to `packages/features/package.json`; skip this task and T092–T093 if not approved, the DB store keeps working
- [ ] T092 Select the store by `BOOKING_ATTACHMENTS_STORAGE` and route each row by `BookingAttachment.storageKind` (so switching stores does not orphan old files) in `packages/features/booking-attachments/di/AttachmentStorage.module.ts`; ensure every deletion path calls storage delete before row delete (depends on T091)
- [ ] T093 [P] Unit tests for `S3AttachmentStorage` with a mocked client and for per-row store routing in `packages/features/booking-attachments/storage/S3AttachmentStorage.test.ts`
- [ ] T094 Verify the PDF inline-viewing risk from research R5 manually (Chromium and Firefox), adjust the per-extension header policy in `packages/features/booking-attachments/lib/fileTypes.ts` if needed, and update its tests
- [X] T095 [P] Audit all new code for rules: no `include`, no barrel imports, no `as any`, no `@calcom/trpc` imports under `packages/features`, no circular imports (`packages/lib` imports nothing from features); fix findings in the files touched
- [X] T096 [P] Verify every new UI string exists in `packages/i18n/locales/en/common.json` and no hard-coded text remains in `apps/web/modules/booking-attachments/`
- [ ] T097 Run `yarn prisma generate`, `yarn type-check:ci --force`, `yarn biome check --write .`, `TZ=UTC yarn vitest run packages/features/booking-attachments packages/lib/ssrfSafeFetch.test.ts`, confirm ≥ 80% coverage on new code, and fix failures (types first)
- [ ] T098 Walk through every manual scenario in `specs/001-booking-attachments/quickstart.md` (1–14) and record any deviation as a follow-up note at the bottom of that file

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none; T002 depends on T001; schema approval gates all later code merges
- **Foundational (Phase 2)**: depends on Phase 1; blocks every story
- **US1 (Phase 3, P1)**: after Phase 2; MVP
- **US2 (Phase 4, P1)**: after Phase 2; extends US1's claim helper and widget (T040, T046 touch US1 files), so schedule after US1 or coordinate on those files
- **US3, US4, US5, US8 (P2)**: after Phase 2. US3 needs US1 data to exercise but is testable by seeding rows. US4 reuses US3's service methods only for remove (T055 is independent). US5 reuses T030 helper (T063). US8 reads files produced by US1/US5
- **US6, US7, US9, US10 (P3)**: after Phase 2; US6 and US7 extend the claim helper and widget; US9 and US10 are independent of the others
- **Polish (Phase 13)**: after the desired stories; T091–T093 are independent of stories and optional

### Within Each Story

- Tests first (they must fail), then repository/service, then routes/tRPC, then UI
- Tasks touching the same file are sequential: `BookingAttachmentService.ts` (T025, T031, T040, T049, T055, T074, T076, T080), `claimBookingAttachments.ts` (T030, T031, T040, T063, T078), `AttachmentsField.tsx` (T028, T046, T078), `PrismaBookingAttachmentRepository.ts` (T010, T055, T084, T088)

## Parallel Opportunities

- Phase 1: T003, T004, T005 together after T001
- Phase 2: T006, T007, T008, T012 together; then T015–T019 tests together
- US1: T020, T021, T022 together; T026 with T023
- US2: T033–T036 together; T037 with T038; T041 with T042
- US5 T064, US4 T057/T058, US8 T070/T071/T073 are independent files
- After Phase 2, different developers can take US1, US5, US8, US9, US10 in parallel

### Parallel Example: User Story 2

```bash
Task: "Unit tests for ssrfSafeFetch in packages/lib/ssrfSafeFetch.test.ts"
Task: "Unit tests for share-link rewriting in packages/features/booking-attachments/lib/shareLinks.test.ts"
Task: "Implement ssrfSafeFetch in packages/lib/ssrfSafeFetch.ts"
Task: "Implement share-link rewriting in packages/features/booking-attachments/lib/shareLinks.ts"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 (schema approval) → Phase 2 → Phase 3
2. Stop and validate quickstart 1–2 (byte-identical PDF seen by the host)
3. Link imports (US2) complete the P1 scope before any release, since linking is half of the attach flow

### Incremental Delivery

1. Setup + Foundational → US1 → US2 (P1 release candidate, flag still off by default)
2. Add US3, US4, US5, US8 (P2) one at a time, each validated independently
3. Add US6, US7, US9, US10 (P3); US10 must ship before the flag is enabled for real data, to honour the privacy retention promise
4. Polish; S3 store only if the dependency is approved

## Notes

- [P] tasks touch different files with no incomplete dependency
- Access is never by file number; every file-addressed route goes through `AttachmentAccessService` and returns an identical 404
- Commit after each task or logical group; stop at any checkpoint to validate

## Implementation Notes

- T091–T093 (S3 store) not implemented: `@aws-sdk/client-s3` needs dependency approval; the database store is the only store and works on its own.
- T094, T098 are manual browser/quickstart checks and were not run. The PDF header policy (no `sandbox` for PDFs) is implemented per research R5 and awaits manual verification.
- T097: dependencies are not installed in this environment, so `yarn prisma generate`, type-check, Biome and the Vitest runs were not executed. Run them before merging.
- Decisions: email gate polls up to 90 s inside the send step instead of a delayed task; a failed claim during booking creation is logged and skipped rather than failing an already-created booking; the form-builder field editor and booker widgets live under `apps/web/modules/**`.
