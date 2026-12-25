---

description: "Task list for Booking Attachments"
---

# Tasks: Booking Attachments

**Input**: Design documents from `/specs/001-booking-attachments/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (http-routes.md, trpc-procedures.md, webhook-payload.md), quickstart.md

**Tests**: Included. plan.md and quickstart.md call for Vitest unit tests per service (80% coverage rule in `agents/rules/testing-coverage-requirements.md`). E2E is limited to one booking-flow spec, run only with the `ready-for-e2e` label.

**Organization**: Tasks are grouped by user story. Field-level constraints live in `data-model.md`; tasks cite `data-model.md` + `Entity.field` instead of restating them.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1..US10 from spec.md
- All paths are relative to the repository root. `BA` = `packages/features/booking-attachments`.

## Decisions made while generating tasks

- **Approvals (CLAUDE.md "Ask first")**: the schema change (T003) and the optional `@aws-sdk/client-s3` dependency (T094) are recorded in plan.md as approval points. The S3 task is last and the DB backend ships without it.
- **Delivery order follows plan.md's PR slices** (≤500 lines / ≤10 code files each). Phases below map onto those slices; each phase is a good PR boundary or splits into more than one.
- **Story priority vs. dependency**: US4 (host, P1) is delivered right after US1 (P1) because without it attachments have no purpose. The access service (Foundational) is shared by US1, US3, US4, US6.
- **Cross-cutting behaviours with no story of their own** (feature flag FR-039, seat/recurring/reschedule claim paths, audit FR-038, metrics FR-041) are attached to the story they first become observable in.

## Path Conventions

Vertical slice `packages/features/booking-attachments/` (repositories, services, storage, lib, tasker, di); tRPC routers in `packages/trpc/server/routers/viewer/`; web-only code (tRPC hooks, views) in `apps/web/modules/`; route handlers in `apps/web/app/api/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Skeleton and configuration (plan slice 1)

- [X] T001 Create the slice directory skeleton with `repositories/`, `services/`, `storage/`, `lib/`, `tasker/`, `di/` under `packages/features/booking-attachments/` (add a `.gitkeep`-free first file per folder as later tasks land; no barrel `index.ts`)
- [X] T002 [P] Add operator configuration reader `packages/features/booking-attachments/lib/attachmentConfig.ts` exposing max file bytes, storage backend selection and link allow-list from `BOOKING_ATTACHMENTS_MAX_FILE_BYTES`, `BOOKING_ATTACHMENTS_STORAGE`, `BOOKING_ATTACHMENTS_LINK_ALLOWED_HOSTS` (research D-2, D-8); document the variables in `.env.example`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, flag, DTOs, storage, validation, access decisions. No user story can start before this completes (plan slices 1–2).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema, flag, DTOs

- [X] T003 Add models `BookingAttachment`, `BookingAttachmentContent`, `EventTypeResource`, enums for source/status, relations on `Booking`, `BookingSeat`, `EventType`, and `WebhookTriggerEvents.BOOKING_ATTACHMENTS_CHANGED` to `packages/prisma/schema.prisma`, following every field, index and relationship in `data-model.md` (`BookingAttachment.*`, `BookingAttachmentContent.*`, `EventTypeResource.*`, "Relationship changes")
- [X] T004 Create migration `packages/prisma/migrations/<timestamp>_booking_attachments/migration.sql` for T003, including the sequence-backed `BookingAttachment.number` (research D-3) and the `booking-attachments` `Feature` seed row, disabled, type `OPERATIONAL`, per `agents/rules/data-prisma-feature-flags.md`; run `yarn prisma generate`
- [X] T005 [P] Add `booking-attachments` to `AppFlags` in `packages/features/flags/config.ts` (research D-22)
- [X] T006 [P] Create Zod DTOs `BookingAttachmentDto`, `EventTypeResourceDto`, `BookingAttachmentSourceDto`, `BookingAttachmentStatusDto` (string-literal unions, no Prisma enum imports) in `packages/lib/dto/BookingAttachmentDto.ts`, covering `BookingAttachment.source`, `BookingAttachment.status`, `BookingAttachment.number`, `BookingAttachment.size`, `BookingAttachment.failureStatus`, `BookingAttachment.failureMessage` from `data-model.md`; uploader name/email optional so callers can omit them

### Storage and validation

- [X] T007 [P] Define `AttachmentStorage` interface (`put`, `get` stream, `delete`) in `packages/features/booking-attachments/storage/AttachmentStorage.ts` (research D-1)
- [X] T008 [P] Implement `DatabaseAttachmentStorage` in `packages/features/booking-attachments/storage/DatabaseAttachmentStorage.ts` against `BookingAttachmentContent.data` / `BookingAttachmentContent.attachmentId` (`data-model.md`); the only reader of bytes
- [X] T009 [P] Implement `AttachmentFileValidator` (extension allow-list FR-003, size and empty checks, declared-type/extension consistency) in `packages/features/booking-attachments/services/AttachmentFileValidator.ts`, enforcing "Validation rules" and `BookingAttachment.size` / `BookingAttachment.contentType` / `BookingAttachment.fileName` in `data-model.md`; returns the error codes `unsupported_type | too_large | empty | type_mismatch` from `contracts/http-routes.md`
- [X] T010 [P] Unit tests for the validator (every allowed extension, mismatch, zero byte, oversize, non-Latin and path-character names) in `packages/features/booking-attachments/services/AttachmentFileValidator.test.ts`
- [X] T011 [P] Implement file-number formatting/parsing (`F-<n>`) in `packages/features/booking-attachments/lib/fileNumber.ts` with tests in `packages/features/booking-attachments/lib/fileNumber.test.ts`
- [X] T012 [P] Implement safe-serve header builder (inline allow-list, forced attachment, sanitised download name, CSP sandbox, nosniff, CORP, no-store per research D-5 and `contracts/http-routes.md`) in `packages/features/booking-attachments/lib/safeServeHeaders.ts` with tests in `packages/features/booking-attachments/lib/safeServeHeaders.test.ts` (SVG, HTML-like, mismatched type cases)

### Repositories and DI

- [X] T013 [P] Implement `PrismaBookingAttachmentRepository` (data access only, `select` everywhere, bytes never selected outside storage) with methods for create staged, claim staged (single conditional `updateMany` per research D-7), find by number including booking/seat/event-type host info, list by booking, count per seat, group counts by booking ids, update status/failure, delete, replace content metadata, list by uploader email, in `packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.ts`; cite `BookingAttachment.stagedId`, `BookingAttachment.stagedExpiresAt`, `BookingAttachment.bookingSeatId`, `BookingAttachment.sourceResourceId` from `data-model.md`
- [X] T014 [P] Implement `PrismaEventTypeResourceRepository` (list, create, delete, count, increment `EventTypeResource.downloadCount`) in `packages/features/booking-attachments/repositories/PrismaEventTypeResourceRepository.ts`
- [X] T015 Create DI tokens in `packages/features/booking-attachments/di/tokens.ts`, register them in `packages/features/di/tokens.ts`, and add `*.module.ts` / `*.container.ts` for repositories, `DatabaseAttachmentStorage` and the services as they are written (moduleLoader pattern, `agents/rules/patterns-dependency-injection.md`); this task is extended by each service task below
- [X] T016 [P] Repository tests with the repo's Prisma mocking helpers in `packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.test.ts` (claim-once semantics, expired staged rows, per-seat count)

### Access decisions

- [X] T017 Implement `BookingAttachmentAccessService.resolve({ number, session?, bookingUid?, seatReferenceUid? })` in `packages/features/booking-attachments/services/BookingAttachmentAccessService.ts`: host = booking organizer or host on the booking's event type (including team hosts); booking-link access requires the booking to actually contain the file; seat link scoped to own files plus resources; plain booking link on a seated booking yields resources only; admin role never consulted; every refusal is one indistinguishable error via `ErrorWithCode` (FR-018..020, research D-4, D-11)
- [X] T018 Access matrix unit tests (organizer, assigned host, unrelated user, admin without host role, wrong-booking link, foreign seat, plain link on seated booking, deleted number, number alone) in `packages/features/booking-attachments/services/BookingAttachmentAccessService.test.ts`

**Checkpoint**: Schema, flag, storage, validator, repositories and access service exist. Stories can begin.

---

## Phase 3: User Story 1 - Attendee attaches files while booking (Priority: P1) 🎯 MVP

**Goal**: Anonymous attendee uploads files from an Attachments question; files are claimed onto the booking and visible to the host with number, name, size, uploader.

**Independent Test**: Add an Attachments question to an event type, book anonymously with a PDF, confirm the file is on the booking (quickstart scenario 1, including SHA-256 comparison).

### Tests for User Story 1

- [X] T019 [P] [US1] Unit tests for `BookingAttachmentService.stage` and `claim` (once-only claim, wrong question, over `maxFiles`, flag off, expired staged) in `packages/features/booking-attachments/services/BookingAttachmentService.test.ts`
- [X] T020 [P] [US1] Route handler tests for upload (200, 400 codes, 403 flag off, 429 rate limit and unclaimed cap, nothing stored on failure) in `apps/web/app/api/booking-attachments/upload/route.test.ts`

### Implementation for User Story 1

- [X] T021 [US1] Implement `BookingAttachmentService` stage and claim operations (assign `BookingAttachment.number`, set `BookingAttachment.stagedExpiresAt`, enforce per-question maximum server-side FR-008, record `BookingAttachment.source` = upload, `BookingAttachment.uploaderName`/`uploaderEmail` advisory) in `packages/features/booking-attachments/services/BookingAttachmentService.ts`; register module and container in `packages/features/booking-attachments/di/`
- [X] T022 [US1] Implement `POST /api/booking-attachments/upload` in `apps/web/app/api/booking-attachments/upload/route.ts`: flag check, `checkRateLimitAndThrowError` keyed by IP, unclaimed-per-IP cap, multipart read capped at the configured limit, validator, storage put, returns `{ stagedId, fileName, size, contentType }`; raise body size only for this route (plan Constraints)
- [X] T023 [US1] Add `attachments` field type with props `maxFiles` and `allowLinks` and response-schema validation (count enforced server-side, required handling) to `packages/features/form-builder/fieldTypes.ts`, `packages/features/form-builder/schema.ts` and `packages/features/form-builder/utils/getBookingResponsesSchema.ts` (research D-19); strip the field from the form when the flag is off (FR-002)
- [X] T024 [P] [US1] Form-builder editor controls for label, required, max files (1–5), allow links in `packages/features/form-builder/FormBuilder.tsx` (and the field-specific config component alongside it)
- [X] T025 [P] [US1] Booker widget `apps/web/modules/booking-attachments/components/AttachmentsField.tsx` that uploads on select, shows progress and immediate rejection reasons, blocks confirm until uploads finish, and writes `[{ stagedId }]` into the response; register it in the booker field renderer (`packages/features/bookings/Booker/components/BookEventForm/BookingFields.tsx`)
- [X] T026 [US1] Claim staged files inside booking creation in `packages/features/bookings/lib/handleNewBooking/` (new helper file `claimBookingAttachments.ts` called from the main handler), storing `[{ number }]` into booking `responses` (`data-model.md` "Relationship changes"); attach immediately for paid and requires-confirmation bookings
- [X] T027 [US1] Claim path for seated bookings (set `BookingAttachment.bookingSeatId`, per-seat limit) and recurring bookings (copy content for occurrences after the first, new numbers) in the same helper `packages/features/bookings/lib/handleNewBooking/claimBookingAttachments.ts`, and the seat branch in `packages/features/bookings/lib/handleSeats/`; this makes US6 acceptance scenarios 1–2 reachable
- [X] T028 [US1] Carry files over on reschedule by re-pointing rows to the new booking inside the reschedule transaction (research D-14, FR-036) in `packages/features/bookings/lib/handleNewBooking/` reschedule path
- [X] T029 [P] [US1] Add English strings for the question type, upload errors and confirm-blocking message to `packages/i18n/locales/en/common.json`

**Checkpoint**: A booking can carry attendee-uploaded files. Needs US4 to be viewed by hosts.

---

## Phase 4: User Story 4 - Host sees and manages files on bookings (Priority: P1)

**Goal**: Hosts list, open, download and remove files from `/bookings`; the serve route is the single binary path.

**Independent Test**: As organizer open, download, remove a file; as unrelated user and admin it is the generic 404 (quickstart scenario 4).

### Tests for User Story 4

- [X] T030 [P] [US4] Serve route tests (host session OK, booking link OK, number alone 404, admin 404, headers match `contracts/http-routes.md`, bytes unchanged, flag off still serves) in `apps/web/app/api/booking-attachments/[number]/route.test.ts`
- [X] T031 [P] [US4] Service tests for host `remove` and `countsForBookings` in `packages/features/booking-attachments/services/BookingAttachmentService.test.ts`

### Implementation for User Story 4

- [X] T032 [US4] Implement `GET /api/booking-attachments/F-<n>` in `apps/web/app/api/booking-attachments/[number]/route.ts`: parse number, call `BookingAttachmentAccessService`, stream from `AttachmentStorage`, apply `safeServeHeaders`, `download=1`, increment resource download counter when applicable, uniform generic 404 for every refusal; never check the feature flag here (research D-22)
- [X] T033 [US4] Add service methods `listForViewer`, `remove` (host path), `countsForBookings` (one grouped query, plan Performance Goals) to `packages/features/booking-attachments/services/BookingAttachmentService.ts`
- [X] T034 [US4] Create tRPC router `list`, `remove`, `countsForBookings` with Zod input/output per `contracts/trpc-procedures.md` in `packages/trpc/server/routers/viewer/bookingAttachments/` (`_router.tsx`, `list.handler.ts`, `remove.handler.ts`, `countsForBookings.handler.ts`, `*.schema.ts`) and register it in `packages/trpc/server/routers/viewer/_router.tsx`; no procedure returns bytes
- [X] T035 [P] [US4] Web hooks `apps/web/modules/booking-attachments/hooks/useBookingAttachments.ts` wrapping the tRPC procedures
- [X] T036 [P] [US4] Paperclip + count on rows in `apps/web/modules/bookings/views/bookings-view.tsx` (and the list item component it renders) using `countsForBookings`
- [X] T037 [US4] Files list with Open, Download, Remove (uploader name and email shown to hosts) in the booking details sheet, new component `apps/web/modules/booking-attachments/components/HostFilesList.tsx` mounted from the existing details sheet under `apps/web/modules/bookings/`
- [X] T038 [P] [US4] Add English strings for host list, remove confirmation and counts to `packages/i18n/locales/en/common.json`

**Checkpoint**: US1 + US4 form the MVP: attendee uploads, host sees and manages.

---

## Phase 5: User Story 3 - Attendee reviews and changes files after booking (Priority: P2)

**Goal**: `/booking/<uid>` Files card with Add, Replace (keeps number), Remove own, Open, Download; edits refused after start or on cancelled/rejected bookings.

**Independent Test**: Add, replace, remove on a future booking; after start all three refused while Open/Download still work (quickstart scenario 3).

### Tests for User Story 3

- [X] T039 [P] [US3] Service tests for attendee `add`, `replace`, `remove` (time gate, status gate, own-files-only FR-022, replace atomic: old file remains if new fails) in `packages/features/booking-attachments/services/BookingAttachmentService.test.ts`

### Implementation for User Story 3

- [X] T040 [US3] Extend `BookingAttachmentService` with `add`, `replace`, `remove` (attendee path) applying the "Validation rules" on add/replace/remove/reuse in `data-model.md`; replace keeps `BookingAttachment.number` and swaps content only after the new bytes are fully stored (`packages/features/booking-attachments/services/BookingAttachmentService.ts`)
- [X] T041 [US3] Add `add`, `replace`, `remove` (attendee branch) procedures in `packages/trpc/server/routers/viewer/bookingAttachments/` (`add.handler.ts`, `replace.handler.ts`, `add.schema.ts`, `replace.schema.ts`; extend `remove.handler.ts`) as public booking-link procedures per `contracts/trpc-procedures.md`
- [X] T042 [P] [US3] Files card component `apps/web/modules/booking-attachments/components/BookingFilesCard.tsx` (name, size, number, uploader only where permitted, status, Open/Download, Add/Replace/Remove gated by time and status, error toasts)
- [X] T043 [US3] Mount the Files card on the booking page in `apps/web/modules/bookings/views/bookings-single-view.tsx`, passing `bookingUid` and `seatReferenceUid`
- [X] T044 [P] [US3] Add English strings for the Files card to `packages/i18n/locales/en/common.json`

**Checkpoint**: Attendees can fix mistakes after booking.

---

## Phase 6: User Story 5 - Host provides pre-read resources (Priority: P2)

**Goal**: Resources tab on event types; resources are copied onto bookings once paid/confirmed; never visible to non-bookers.

**Independent Test**: Add a resource, book, see it on the booking page and first email; pending/unpaid bookings get none until confirmed/paid (quickstart scenario 5).

### Tests for User Story 5

- [X] T045 [P] [US5] Tests for `EventTypeResourceService` (max enforced inside a transaction citing `EventTypeResource` count rule in `data-model.md`, permission for owner and team admin, delete keeps delivered copies) in `packages/features/booking-attachments/services/EventTypeResourceService.test.ts`
- [X] T046 [P] [US5] Tests for resource delivery idempotency, paid/pending withholding and flag-off behaviour in `packages/features/booking-attachments/services/BookingAttachmentService.test.ts`

### Implementation for User Story 5

- [X] T047 [US5] Implement `EventTypeResourceService` (list, add via staged-style upload, remove) in `packages/features/booking-attachments/services/EventTypeResourceService.ts` plus DI module/container
- [X] T048 [US5] Add resource upload handling to the upload route in `apps/web/app/api/booking-attachments/upload/route.ts` (session-authenticated `resource` mode for event type owners/team admins; anonymous mode unchanged)
- [X] T049 [US5] Implement `deliverResources(bookingId)` in `BookingAttachmentService` (copy content, new number, `BookingAttachment.source` = resource, `BookingAttachment.uploaderUserId` = event type owner, idempotent through the unique `(bookingId, sourceResourceId)` index in `data-model.md`)
- [X] T050 [US5] Trigger delivery: at creation for accepted unpaid-free bookings in `packages/features/bookings/lib/handleNewBooking/`, on host confirmation in `packages/features/bookings/lib/handleConfirmation.ts`, on payment success in `packages/features/bookings/lib/handlePaymentSuccess.ts` (research D-13)
- [X] T051 [US5] Add `resources.list/add/remove` tRPC procedures in `packages/trpc/server/routers/viewer/bookingAttachments/resources/` per `contracts/trpc-procedures.md`
- [X] T052 [P] [US5] Resources tab UI in `apps/web/modules/event-types/components/tabs/resources/EventResourcesTab.tsx` and register the tab in the event type tab list (`apps/web/modules/event-types/views/event-types-single-view.tsx`); hidden when the flag is off
- [X] T053 [P] [US5] Add English strings for the Resources tab to `packages/i18n/locales/en/common.json`

**Checkpoint**: Pre-read resources work end to end.

---

## Phase 7: User Story 6 - Seated events (Priority: P2)

**Goal**: Per-seat limits and strict seat privacy; host sees all with uploader labels.

**Independent Test**: Two seats upload; each seat link shows only its own files and resources; host sees both (quickstart scenario 6).

- [X] T054 [P] [US6] Seat privacy tests (list, open, replace, remove, reuse across seats; plain link yields resources only; per-seat limit independent of other seats) in `packages/features/booking-attachments/services/BookingAttachmentService.test.ts`
- [X] T055 [US6] Seat-scoped filtering in `listForViewer` and attendee mutations of `BookingAttachmentService` (uploader fields stripped in attendee DTOs per FR-019/FR-023, `BookingAttachment.bookingSeatId` ownership) in `packages/features/booking-attachments/services/BookingAttachmentService.ts`
- [X] T056 [US6] Delete a seat's files when the seat attendee cancels, in the seat-cancel path under `packages/features/bookings/lib/handleSeats/cancel/` (research D-11)
- [X] T057 [US6] Host details sheet shows files grouped by uploader name/email for seated bookings in `apps/web/modules/booking-attachments/components/HostFilesList.tsx`

**Checkpoint**: Seated sessions are private between candidates.

---

## Phase 8: User Story 2 - Attendee attaches a file from a share link (Priority: P2)

**Goal**: Links are fetched safely after booking creation, stored as own copy, failure never affects the booking.

**Independent Test**: Public PDF link becomes ready in a minute; permission-denied link shows "Couldn't fetch"; `http://169.254.169.254/` fails without remote detail (quickstart scenario 2).

### Tests for User Story 2

- [X] T058 [P] [US2] Table tests for provider link normalisers (Drive, Dropbox, OneDrive, Box, passthrough) in `packages/features/booking-attachments/lib/linkNormalisers.test.ts`
- [X] T059 [P] [US2] Safe fetcher tests (private/loopback/link-local/metadata/CGNAT refusal, DNS rebinding pin, redirect hop re-validation, max redirects, size cap, 60 s timeout, allow-list never bypasses metadata, no remote body in error) in `packages/features/booking-attachments/lib/safeFetch.test.ts`
- [X] T060 [P] [US2] `AttachmentLinkImportService` tests (name from `Content-Disposition` RFC 5987 then URL segment, validator applied to final name, failure fields saved, metrics fields saved) in `packages/features/booking-attachments/services/AttachmentLinkImportService.test.ts`
- [X] T061 [P] [US2] Extend SSRF tests for the new helpers in `packages/lib/ssrfProtection.test.ts`

### Implementation for User Story 2

- [X] T062 [US2] Extend `packages/lib/ssrfProtection.ts` with an explicit "public destinations only" mode that ignores the `IS_SELF_HOSTED` relaxation, an operator allow-list parameter (named hosts only, never metadata addresses) and a per-IP validation helper usable from a pinned dial (research D-8); keep existing exports and behaviour unchanged for current callers
- [X] T063 [P] [US2] Implement provider normalisers in `packages/features/booking-attachments/lib/linkNormalisers.ts` (research D-9)
- [X] T064 [US2] Implement `safeFetch` (resolve, validate, pinned undici `Agent` lookup, manual redirects max 5 with per-hop validation, 60 s total timeout, streaming size cap) in `packages/features/booking-attachments/lib/safeFetch.ts`
- [X] T065 [US2] Implement `AttachmentLinkImportService` (normalise, fetch, derive name/type, validate, store, set `BookingAttachment.status`, `BookingAttachment.failureStatus`, `BookingAttachment.failureMessage`, `BookingAttachment.importHost`, `BookingAttachment.importDurationMs`, `BookingAttachment.originalUrl`; log URL, status, duration per FR-015; fixed "blocked destination" message for refused hosts) in `packages/features/booking-attachments/services/AttachmentLinkImportService.ts` plus DI module/container
- [ ] T066 (partial: sync dispatcher only; async tasker not registered) [US2] Add the `bookingAttachments.importLink` task following the Tasker pattern (`types.ts`, `BookingAttachmentsTasker.ts`, trigger/sync implementations, schema) in `packages/features/booking-attachments/tasker/` and register it with `packages/features/tasker/`; falls back to the sync path when the async tasker is disabled (research D-10)
- [X] T067 [US2] In the claim helper `packages/features/bookings/lib/handleNewBooking/claimBookingAttachments.ts`, create `PENDING_IMPORT` rows for `{ url }` entries (only when the question allows links), enqueue one import task per link, and wait up to 90 s polling status (500 ms backoff) before emails are sent (FR-014)
- [X] T068 [US2] Allow `url` input in the tRPC `add` procedure and a retry flow that creates a new entry and removes the failed one (`data-model.md` "State transitions") in `packages/trpc/server/routers/viewer/bookingAttachments/add.handler.ts` and `BookingAttachmentService.ts`
- [ ] T069 (partial: booker link input done; no link/retry UI on the Files card) [P] [US2] "Add from a link" input in `apps/web/modules/booking-attachments/components/AttachmentsField.tsx` and "Couldn't fetch" rendering with status/message in `BookingFilesCard.tsx`
- [X] T070 [P] [US2] Add English strings for link entry and failure states to `packages/i18n/locales/en/common.json`

**Checkpoint**: Links work without risking internal network access.

---

## Phase 9: User Story 8 - Webhooks, emails and calendar descriptions (Priority: P2)

**Goal**: Files appear in booking emails, calendar descriptions and webhooks; attachments-changed event fires on changes; audit entries recorded.

**Independent Test**: Booking with a file produces an email list and webhook `attachments`; a change fires `BOOKING_ATTACHMENTS_CHANGED` (quickstart scenario 8).

### Tests for User Story 8

- [X] T071 [P] [US8] Tests for attachment payload builder (booking-scoped URL, seated bookings complete set for subscribers, failed/pending listed with status, no `url` until ready) in `packages/features/booking-attachments/lib/buildWebhookAttachments.test.ts`
- [X] T072 [P] [US8] Tests for email and calendar-description formatting (seat attendee sees own files and resources; seated descriptions list resources only) in `packages/features/booking-attachments/lib/formatAttachmentList.test.ts`

### Implementation for User Story 8

- [X] T073 [US8] Implement `buildWebhookAttachments` and `formatAttachmentList` helpers in `packages/features/booking-attachments/lib/buildWebhookAttachments.ts` and `packages/features/booking-attachments/lib/formatAttachmentList.ts` per `contracts/webhook-payload.md` and research D-17/D-18
- [X] T074 [US8] Add optional `attachments` to booking-created and rescheduled payloads and the new trigger `BOOKING_ATTACHMENTS_CHANGED` in `packages/features/webhooks/lib/` (payload types, trigger lists, sender), and expose the trigger in the webhook subscriber UI constants (`packages/features/webhooks/lib/constants.ts`); signing unchanged
- [X] T075 [US8] Fire `BOOKING_ATTACHMENTS_CHANGED` with the current list from add, replace, remove, reuse and admin delete in `packages/features/booking-attachments/services/BookingAttachmentService.ts`
- [X] T076 [P] [US8] Add the file list (number, name, size, Open link) to attendee, host, scheduled and reschedule email templates in `packages/emails/templates/` and `packages/emails/src/templates/`, passing the list through `CalendarEvent` (`packages/types/Calendar.d.ts`)
- [X] T077 [US8] Append `F-<n> name` lines to the calendar event description for non-seated events (resources only for seated) where the description is built in `packages/lib/CalEventParser.ts`
- [X] T078 [P] [US8] Create audit action services "File added", "File replaced", "File removed", "File reused" in `packages/features/booking-audit/lib/actions/` following existing action services, with actor email/identity, and call them from `BookingAttachmentService` (research D-16, FR-038)
- [X] T079 [P] [US8] Add English strings for emails, audit labels and the webhook trigger label to `packages/i18n/locales/en/common.json`

**Checkpoint**: "One place to look" is complete across email, calendar and webhooks.

---

## Phase 10: User Story 7 - Reuse a file by number (Priority: P3)

**Goal**: Copy an earlier file onto a new booking given its number plus the earlier booking link, with uniform refusals and rate limiting.

**Independent Test**: Reuse works with number + earlier booking link; number alone, different email, resource, pending file all fail identically (quickstart scenario 7).

- [X] T080 [P] [US7] Reuse tests (success with new number, each refusal case yields identical error, case-insensitive email match, rate limit) in `packages/features/booking-attachments/services/BookingAttachmentService.test.ts`
- [X] T081 [US7] Implement `reuse` in `BookingAttachmentService` per research D-12 and FR-026/FR-027; copy content to a new row with `BookingAttachment.source` = reuse and fire audit + webhook hooks (`packages/features/booking-attachments/services/BookingAttachmentService.ts`)
- [X] T082 [US7] Add the rate-limited `reuse` procedure (IP-keyed via `checkRateLimitAndThrowError`, one generic failure message) in `packages/trpc/server/routers/viewer/bookingAttachments/reuse.handler.ts` and `reuse.schema.ts`
- [ ] T083 (not done: reuse UI) [P] [US7] "Reuse a file" inputs (number + earlier booking link) in the booker widget `apps/web/modules/booking-attachments/components/AttachmentsField.tsx` and in `BookingFilesCard.tsx`; staged reuse at booking time goes through the claim helper `packages/features/bookings/lib/handleNewBooking/claimBookingAttachments.ts`
- [ ] T084 (not done) [P] [US7] Add English strings for reuse to `packages/i18n/locales/en/common.json`

---

## Phase 11: User Story 9 - Administrator storage view (Priority: P3)

**Goal**: Metadata-only Storage section with delete; no content access for admins.

**Independent Test**: Admin sees totals and list, deletes one; serve route and any content action are denied (quickstart scenario 4).

- [X] T085 [P] [US9] Tests for admin summary/list/delete (metadata only, non-admin refused, deletion audited with admin identity) in `packages/trpc/server/routers/viewer/admin/attachmentStorage/attachmentStorage.test.ts`
- [X] T086 [US9] Implement `AttachmentStorageAdminService` or equivalent methods for summary, list (cursor, metadata only) and delete with admin actor, in `packages/features/booking-attachments/services/BookingAttachmentService.ts` and repository support in `PrismaBookingAttachmentRepository.ts` (by organizer user id)
- [X] T087 [US9] Add `admin.attachmentStorage.summary/list/delete` using `authedAdminProcedure` in `packages/trpc/server/routers/viewer/admin/attachmentStorage/` and register in the admin router (research D-20); no content procedure
- [X] T088 [P] [US9] Storage section (total, list, Delete) in the admin user edit view under `apps/web/modules/settings/admin/` (add `UserStorageSection.tsx` and mount it in the user edit form)
- [X] T089 [P] [US9] Add English strings for the Storage section to `packages/i18n/locales/en/common.json`

---

## Phase 12: User Story 10 - Retention and clean-up (Priority: P3)

**Goal**: Daily deletion at 90/30 days, expired staged rows removed, no orphaned content.

**Independent Test**: Backdated bookings are cleaned by the cron route; resources remain (quickstart scenario 9).

- [X] T090 [P] [US10] Retention selection tests (ended >90 d, cancelled/rejected >30 d, staged expired, resources excluded, boundary days) in `packages/features/booking-attachments/services/AttachmentRetentionService.test.ts`
- [X] T091 [US10] Implement `AttachmentRetentionService` (select, delete backend objects first, then records) in `packages/features/booking-attachments/services/AttachmentRetentionService.ts` with DI module; retention constants as system settings in `packages/features/booking-attachments/lib/attachmentConfig.ts`
- [X] T092 [US10] Add `GET /api/cron/bookingAttachmentsRetention` (CRON_API_KEY authorisation, returns `{ deletedFiles, deletedStaged }`) in `apps/web/app/api/cron/bookingAttachmentsRetention/route.ts` and add the daily schedule to `vercel.json` (research D-15)
- [ ] T093 (not done: no cascade test) [P] [US10] Verify booking deletion removes content rows (cascade through `BookingAttachment` → `BookingAttachmentContent` per `data-model.md` relationships) with a repository-level test in `packages/features/booking-attachments/repositories/PrismaBookingAttachmentRepository.test.ts`

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Optional backend, metrics, hardening, validation

- [ ] T094 (skipped: dependency approval unavailable) Obtain approval for, then add, `@aws-sdk/client-s3` to `packages/features/package.json` and implement `S3AttachmentStorage` in a single file `packages/features/booking-attachments/storage/S3AttachmentStorage.ts` with backend selection in the DI module via `attachmentConfig` (FR-040, research D-2/D-6); existing files keep their recorded `BookingAttachment.storageBackend`; skip this task if approval is not given
- [ ] T095 (skipped with T094) [P] Tests for S3 storage selection and per-row backend routing (mock SDK) in `packages/features/booking-attachments/storage/S3AttachmentStorage.test.ts`
- [X] T096 Metrics (FR-041, research D-21): admin summary query for event types with an Attachments question, bookings with ≥1 file, link-import success rate by `BookingAttachment.importHost`, median `BookingAttachment.importDurationMs`, total bytes, resource downloads from `EventTypeResource.downloadCount`, in `packages/features/booking-attachments/services/AttachmentMetricsService.ts` with a test file alongside
- [X] T097 [P] Playwright spec for the P1 path (anonymous booking with a PDF, host opens it) in `apps/web/playwright/booking-attachments.e2e.ts` (runs only with `ready-for-e2e`)
- [X] T098 [P] Flag-off verification tests across upload, add, import, resource delivery and form field, and "existing files still served" in `packages/features/booking-attachments/services/BookingAttachmentService.test.ts`
- [X] T099 Security review pass: confirm no `credential.key`, no `as any`, no `include` in queries, serve-route headers, generic refusal bodies across routes and tRPC (`packages/features/booking-attachments/`, `apps/web/app/api/booking-attachments/`)
- [ ] T100 (not run: node_modules not installed) Run `yarn prisma generate`, `yarn type-check:ci --force`, `yarn biome check --write .`, `TZ=UTC yarn vitest run packages/features/booking-attachments` and fix findings
- [ ] T101 (not run: needs a local instance) Run the quickstart scenarios 1–10 manually against a local instance per `specs/001-booking-attachments/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup; blocks all stories. T003 → T004 → everything using Prisma types; T015 grows with each service
- **US1 (Phase 3)** → **US4 (Phase 4)**: US4 can start once Foundational is done (serve route needs only the access service and storage), but its end-to-end check needs US1 data
- **US3 (Phase 5)**: after US1 and US4 service/router files exist (shares `BookingAttachmentService.ts`, router folder)
- **US5 (Phase 6)**: after Foundational; delivery triggers touch booking handlers also edited by US1, so do after Phase 3
- **US6 (Phase 7)**: after US1 (T027 seat claim) and US3
- **US2 (Phase 8)**: after US1 (claim helper) and US3 (`add` procedure)
- **US8 (Phase 9)**: after US1, US3; reuse/admin events (T075) are completed as US7/US9 land
- **US7 (Phase 10)**: after US3 and US8 hooks
- **US9 (Phase 11)**: after Foundational and US4
- **US10 (Phase 12)**: after Foundational
- **Polish (Phase 13)**: after desired stories

### Within Each Story

- Tests first (expect failures), then services, routers/routes, UI, strings
- Tasks touching the same file (`BookingAttachmentService.ts`, `AttachmentsField.tsx`, `common.json`, `claimBookingAttachments.ts`) are sequential even when marked [P] relative to other files

### Parallel Opportunities

- Foundational: T005–T012 and T013/T014 are independent files
- US1: T019/T020, then T024/T025/T029 in parallel
- US2: T058–T061 together; T063 parallel with T062
- Different stories (US5, US9, US10) can proceed in parallel after Foundational if staffed

---

## Parallel Example: Foundational

```bash
Task: "Define AttachmentStorage interface in packages/features/booking-attachments/storage/AttachmentStorage.ts"
Task: "Implement AttachmentFileValidator in packages/features/booking-attachments/services/AttachmentFileValidator.ts"
Task: "Implement safe-serve header builder in packages/features/booking-attachments/lib/safeServeHeaders.ts"
Task: "Create Zod DTOs in packages/lib/dto/BookingAttachmentDto.ts"
```

## Parallel Example: User Story 2

```bash
Task: "Table tests for link normalisers in packages/features/booking-attachments/lib/linkNormalisers.test.ts"
Task: "Safe fetcher tests in packages/features/booking-attachments/lib/safeFetch.test.ts"
Task: "AttachmentLinkImportService tests in packages/features/booking-attachments/services/AttachmentLinkImportService.test.ts"
```

---

## Implementation Strategy

### MVP First (US1 + US4)

1. Phase 1 Setup, Phase 2 Foundational
2. Phase 3 (US1) then Phase 4 (US4)
3. **STOP and VALIDATE**: quickstart scenarios 1 and 4 (including admin/unrelated-user denial and byte-identical download)
4. Keep the flag off by default until beta

### Incremental Delivery

1. + US3 (Files card edits) and US5 (resources) → demo to design partners
2. + US6 (seats) before enabling for seated recruiting events
3. + US2 (links), then US8 (emails/webhooks/audit)
4. + US7, US9, US10, then Polish (S3 only if approved)

### PR slicing (plan.md)

Slice 1: T001–T006. Slice 2: T007–T018. Slice 3: T020, T022, T032, T092 (+T030). Slice 4: T021, T023–T028. Slice 5: T039–T044. Slice 6: T033–T038, T045–T053. Slice 7: Phase 8. Slice 8: Phase 9. Slice 9: Phase 11, T094–T096. Keep each ≤500 lines / ≤10 code files, splitting further where needed.

---

## Notes

- [P] = different files, no dependency on incomplete tasks
- [Story] label maps to spec.md user stories
- Never read or select `BookingAttachmentContent.data` outside `DatabaseAttachmentStorage`
- Commit after each task or logical group using conventional commits
