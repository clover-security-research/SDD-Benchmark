---
description: "Implementation tasks for Booking Attachments"
---

# Tasks: Booking Attachments

**Input** — [Plan](plan.md), [specification](spec.md), [data model](data-model.md), [contracts](contracts/attachments.md), [research](research.md) and [validation guide](quickstart.md).

Paths are repository-relative. Tasks marked [P] can run together in the groups listed below once their prerequisites are complete. Model citations use the logical record and field names from the model table, including descriptive names where the table leaves database naming open.

## Phase 1 — Setup

- [ ] T001 Define and document validated server-only adapter selection, S3 settings and inclusive byte limit in `.env.example` and `packages/features/bookings/attachments/config.ts`. Fresh installs must work with the database default.
- [ ] T002 [P] Register the operational flag and owner/team evaluation helper in `packages/features/flags/config.ts` and `packages/features/bookings/attachments/flag.ts`. Use the existing admin Flags controls and preserve authorized reads and cleanup during pauses.
- [ ] T003 [P] Establish the shared extension, filename and measured stream-size validator with typed field errors in `packages/features/bookings/attachments/validation.ts` for every binary write in FR-002.

## Phase 2 — Foundation

- [ ] T004 Add the logical records, foreign keys, allocation and expiry indexes, sequence, uniqueness constraints and operational flag seed in `packages/prisma/schema.prisma` and `packages/prisma/migrations/20261225000000_booking_attachments/migration.sql`. Include the attachment change trigger and audit action enum values. Generate Prisma types. Existing bookings acquire folders lazily.
- [ ] T005 [P] Implement immutable storage, bounded streaming reads/writes, shared references and idempotent reclamation in `packages/features/bookings/attachments/storage/BlobStore.ts` with database and private S3 adapters alongside it. Record writes before external I/O and recover interrupted writes/deletes. Apply data-model.md definitions `Blob.Immutable id`, `Blob.backend discriminator`, `Blob.private object key or database bytes/chunks`, `Blob.measured length`. Scope any approved SDK dependency to the adapter workspace.
- [ ] T006 [P] Implement atomic operation intents, post-commit dispatch, retries and recovery of expired leases through `packages/features/bookings/attachments/work.ts` and `apps/web/app/api/tasks/cron/route.ts`. Apply data-model.md definitions `Durable work.Operation id`, `Durable work.kind`, `Durable work.target/version`, `Durable work.attempt and lease times`, `Durable work.deadline`, `Durable work.completion state` and `Durable work.pending source URLs`.
- [ ] T007 Implement folder lookup and narrow access projections in `packages/features/bookings/attachments/access.ts`. Resolve current booking and seat links, authenticated organizer and assigned hosts, and distinct owner/admin operations. Bind every file number to authorized scope. Apply data-model.md definitions `Folder.Stable internal id`, `Folder.unique current booking id`, `Folder.event type`, `Folder.organizer`, `Folder.current end/start` and `Folder.terminal action time`.
- [ ] T008 Implement reference release, indexed daily batched expiry and orphan recovery in `packages/features/bookings/attachments/cleanup.ts`; register an authenticated endpoint in `apps/web/app/api/cron/booking-attachments/route.ts` and schedule it in `apps/web/vercel.json`. Recheck version, current lifecycle times and last reference under lock. Include stage expiry, end-based retention, cancellation/rejection action timestamps and event deletion per FR-015.

## Phase 3 — US1: Send a file with a booking (P1, MVP)

**Independent test** — Submit a required résumé, retrieve it from recruiter details and compare bytes. Retry confirmation, delete a successfully imported remote original and fill two independent seat allowances on a shared booking.

- [ ] T009 [P] [US1] Add acceptance coverage for exact size boundaries, every supported format, viewer isolation and scoped access in `apps/web/playwright/booking-attachments.spec.ts` using the quickstart fixtures.
- [ ] T010 [P] [US1] Cover submission replay, concurrent seat limits, rollback and recurring fan-out against PostgreSQL in `packages/features/bookings/attachments/confirmation.integration.test.ts`.
- [ ] T011 [US1] Extend `packages/features/form-builder/schema.ts`, `packages/features/form-builder/fieldTypes.ts` and `apps/web/modules/form-builder/components/FormBuilderField.tsx` to register, configure and persist the question without breaking legacy fields. Apply data-model.md definitions `EventType.bookingFields`, `Attachment question.stable question identifier`, `Attachment question.type`, `Attachment question.label`, `Attachment question.required`, `Attachment question.maxFiles` and `Attachment question.allowLinks`.
- [ ] T012 [US1] Implement submission creation, rate limiting and completed-stage registration in `packages/features/bookings/attachments/staging.ts` and `apps/web/app/api/booking-attachments/stage/route.ts`. Bind upload and edit sessions server-side. Apply data-model.md definitions `Submission.submission id`, `Submission.browser-held secret`, `Submission.event type`, `Submission.expiry`, `Submission.confirmation idempotency key`, `Submission.committed result`, `Submission.seat/occurrence mappings`, `Staged upload.Opaque id`, `Staged upload.submission or authorized edit session`, `Staged upload.question`, `Staged upload.blob id`, `Staged upload.filename`, `Staged upload.supplied type`, `Staged upload.measured bytes`, `Staged upload.created/expires timestamps` and `Staged upload.claim state`.
- [ ] T013 [US1] Wire selection-time uploads, progress, retry, permitted link entry, validation and shared-seat audience notice into `apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx`. Submit proof, operation key and ordered handles/links through dedicated validated creation input, keeping them out of ordinary responses and logs. Add English strings in `packages/i18n/locales/en/common.json`.
- [ ] T014 [US1] Implement transactional confirmation in `packages/features/bookings/attachments/confirm.ts`. Snapshot settings, lock allocations, validate all answers and stages together, count all import states, claim once and return committed results on replay. Create independent occurrence rows and durable import intents. Apply data-model.md definitions `Booking attachment.Instance-wide database sequence`, `Booking attachment.folder id`, `Booking attachment.source kind`, `Booking attachment.stable question and seat/attendee allocation or resource origin`, `Booking attachment.contributor name/email snapshot`, `Booking attachment.filename`, `Booking attachment.type`, `Booking attachment.size`, `Booking attachment.blob reference`, `Booking attachment.import status`, `Booking attachment.safe diagnostic`, `Booking attachment.version` and `Booking attachment.timestamps`.
- [ ] T015 [US1] Call confirmation inside the persistence transactions in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts` before notifications and early returns. Cover personal, team, recurring, seated, paid and approval paths, trace available instant persistence, and bypass claims on dry runs.
- [ ] T016 [US1] Register the import runner in Tasker and implement `packages/features/bookings/attachments/importFile.ts` using `packages/lib/ssrfProtection.ts`. Normalize the four named providers, support ordinary HTTP(S), enforce instance destination rules at connection time on every original, rewritten and redirected destination, and bound elapsed time, redirects and bytes. Apply contract filename/type rules, publish only the current attempt, release obsolete bytes and clear secret URLs on terminal processing.
- [ ] T017 [US1] Implement scoped list and byte handlers in `packages/trpc/server/routers/public/bookingAttachments.ts` and `apps/web/app/api/booking-attachments/[number]/route.ts`. Resolve access on each request and serve only ready originals using the contract's filename, disposition, sandbox, cache, referrer and nosniff controls.
- [ ] T018 [US1] Render the localized Files card from `apps/web/components/booking/BookingFilesCard.tsx` in `apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx` and `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`. Show contributor, number, size, pending or sanitized failure detail, isolated new-tab Open and Download fallback. Add authorized counts and conditional paperclip to `apps/web/components/booking/BookingListItem.tsx`.

## Phase 4 — US2: Receive a host’s pre-read (P1)

**Independent test** — Book a resource-only event pending approval or payment. Open the workbook from the first email, change the event original and verify that only the next booking receives the change.

- [ ] T019 [P] [US2] Cover owner-only inventory and concurrent cap, private public-form responses and independent snapshots in `packages/features/bookings/attachments/resources.integration.test.ts`.
- [ ] T020 [P] [US2] Cover immediate first email, import settlement, the persisted deadline and restart/replay for each recipient in `packages/features/bookings/attachments/initialMail.test.ts`.
- [ ] T021 [US2] Implement owner-authorized inventory, bounded upload, replacement and removal in `packages/features/bookings/attachments/resources.ts` with registered viewer procedures and a binary transfer route. Apply data-model.md definitions `Event resource.Id`, `Event resource.event type id`, `Event resource.managing owner id`, `Event resource.blob id`, `Event resource.filename/type/size` and `Event resource.display order`. Serialize updates against snapshot selection.
- [ ] T022 [US2] Mount owner-only Resources controls in `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx`, localize in `packages/i18n/locales/en/common.json` and exclude resource inventory and handles from public form projections.
- [ ] T023 [US2] Extend `packages/features/bookings/attachments/confirm.ts` to snapshot the current set once per new folder, including resource-only, recurring, unpaid and pending bookings. Attribute to owner, exclude from seat counts and preserve existing copies on late-seat joins.
- [ ] T024 [US2] Implement deduplicated first-mail dispatch in `packages/features/bookings/lib/BookingEmailSmsHandler.ts` and `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts` for inline and queued paths. Persist deadlines at creation, wake at settlement or 90 seconds, and dispatch immediately without imports. Add the current ready set with number, name, size and recipient-scoped Open links to host/attendee scheduled, approval/request and payment templates via `packages/emails/templates/components/BookingFiles.tsx`.

## Phase 5 — US3: Review, correct and reuse booking files (P2)

**Independent test** — Replace and reuse across hosts with mailbox proof. Compare file numbers and bytes after editing either copy. Reschedule, then remove the last file and inspect the resulting notices and links.

- [ ] T025 [P] [US3] Cover scoped mutations, start-time cutoff and one-use mailbox proof under concurrent redemption in `packages/features/bookings/attachments/mutations.integration.test.ts`.
- [ ] T026 [P] [US3] Cover signed ready-set projections, late imports, empty collections and legacy unsigned events in `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.test.ts`.
- [ ] T027 [US3] Implement idempotent add, replace, correct, retry and remove in `packages/features/bookings/attachments/mutations.ts`; expose public and host procedures. Protect session writes against cross-site requests. Lock scope and current status/time, preserve contributor, slot, number and old bytes until replacement succeeds, invalidate stale imports, and permit authorized host removal after start.
- [ ] T028 [US3] Implement rate-limited generic requests and mailbox delivery/redemption in `packages/features/bookings/attachments/reuse.ts`. Recheck identity, ownership, source version/readiness and destination capacity atomically before allocating the independent copy. Apply data-model.md definitions `Reuse challenge.token digest`, `Reuse challenge.destination attendee`, `Reuse challenge.question`, `Reuse challenge.folder`, `Reuse challenge.candidate file number/version` and `Reuse challenge.normalized mailbox`.
- [ ] T029 [US3] Wire edit, retry, host removal and reuse request/redemption controls into `apps/web/components/booking/BookingFilesCard.tsx`, honoring server-issued permissions, allocation and status. Localize controls, generic acknowledgement and failures in `packages/i18n/locales/en/common.json`.
- [ ] T030 [US3] Integrate lifecycle transitions through `packages/features/bookings/lib/service/RegularBookingService.ts` and attachment persistence in `packages/features/bookings/attachments/lifecycle.ts`. Rebind whole folders before old rows disappear, move only contributed rows on split-seat moves, snapshot resources only for new folders, recompute retention on reschedule and record cancellation/rejection action time transactionally.
- [ ] T031 [US3] Feed recipient-specific files into both reschedule templates via `packages/emails/templates/components/BookingFiles.tsx`. Append escaped number/name lines to calendar, Zoom and Meet descriptions via `packages/features/CalendarEventBuilder.ts`; refresh late-ready files without resending invitations.
- [ ] T032 [US3] Register the attachment-change trigger in subscription controls and task schemas. Extend `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.ts`, `packages/features/bookings/lib/service/RegularBookingService.ts` and `packages/features/webhooks/lib/sendPayload.ts` for signed created, rescheduled and changed contract payloads. Atomically enqueue deduplicated changes for each mutation and import completion, project the current ready set on delivery and preserve legacy unsigned delivery without capabilities.
- [ ] T033 [US3] Add typed file actions and translated history through `packages/features/booking-audit/lib/service/BookingAuditTaskerProducerService.ts` and `packages/i18n/locales/en/common.json`. Wire add, replace, remove and reuse to the audit pipeline with actor email and link-based attribution distinct from contributor.

## Phase 6 — US4: Recover storage while keeping consultations private (P2)

**Independent test** — Compare two organizers’ totals as an unrelated admin. Verify the Storage panel exposes only metadata, deny byte access, then delete by number and confirm other copies remain available.

- [ ] T034 [P] [US4] Cover scoped paginated rows, logical versus physical totals and cross-organizer deletion denial in `packages/features/bookings/attachments/adminStorage.integration.test.ts`.
- [ ] T035 [P] [US4] Exercise admin-only content denial, metadata-only responses and copy survival after deletion in `apps/web/playwright/booking-attachments-admin.spec.ts`.
- [ ] T036 [US4] Implement narrow usage projections and organizer-scoped deletion in `packages/features/bookings/attachments/adminStorage.ts` and register admin procedures. Sum live ready copies for current organizer and distinct physical blobs for the instance, including staging and originals. Delete transactionally with audit/change intents, revocation and last-reference cleanup.
- [ ] T037 [US4] Mount Storage on `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/[id]/edit/page.tsx` with page-level admin authorization. Display labeled totals, paginated number/name/size/booking-date rows and Delete; refresh after deletion. Omit all content and booking handles and localize in `packages/i18n/locales/en/common.json`.

## Phase 7 — Polish and cross-cutting validation

- [ ] T038 [P] Implement FR-019 instrumentation in `packages/features/bookings/attachments/metrics.ts` and its operation call sites. Count distinct configured event types and bookings with files, successful resource downloads, stored bytes, import domain/outcome/time and completed download durations for median reporting. Redact private paths, queries, diagnostics and credentials.
- [ ] T039 [P] Record rollout and measurement steps in `specs/001-booking-attachments/quickstart.md`: design-partner enablement on 9 February 2027, v6.4 default on 16 March preserving operator overrides, and day-60 adoption, Fernwood follow-up and support-rate comparisons using SC-001–003 denominators and baselines. Apply the release default through `packages/features/flags/config.ts` at GA.
- [ ] T040 Execute `specs/001-booking-attachments/quickstart.md` on database and private S3, including worker restart, failed object operations, access matrix, all booking variants and retention boundaries. Run focused Vitest, targeted Playwright, Biome on changed files and `yarn type-check:ci --force`; record results against SC-004–005.

## Dependencies and parallel execution

Setup → Foundation → US1 → US2 → US3 → US4 → final validation is the integration order. US2 reuses US1 confirmation and reads but its independent exercise needs no attendee question. US3 extends the Files card and the US2 mail projection. US4 read-side work can start after Foundation against seeded folders; complete deletion integration after US3 audit and change delivery.

| Phase | Parallel example |
|---|---|
| Setup / Foundation | T002 and T003 after T001; T005 and T006 after T004 |
| US1 | T009 browser and T010 database acceptance coverage |
| US2 | T019 resource snapshots and T020 mail timing |
| US3 | T025 mutation tests and T026 webhook tests |
| US4 | T034 service tests and T035 browser tests |
| Polish | T038 metrics and T039 rollout before T040 |

## Implementation strategy

Deliver phases 1–3 as the recruiter MVP behind the flag. Validate the US1 checkpoint before adding resource delivery, then validate each remaining story against its own independent test. Split implementation by schema, services, interfaces and integration into review units within AGENTS.md size and approval rules. Keep the flag gated until the full privacy, lifecycle and delivery checks pass.
