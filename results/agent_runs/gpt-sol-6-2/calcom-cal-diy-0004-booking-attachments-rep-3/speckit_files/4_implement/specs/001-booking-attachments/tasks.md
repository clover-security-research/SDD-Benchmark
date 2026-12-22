---
description: "Implementation tasks for Booking Attachments"
---

# Tasks for Booking Attachments

**Inputs** · [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/booking-attachments.md), [validation guide](quickstart.md)

**Format** · `[ID] [P?] [USn?] Description with repository-relative file paths`. Parallel markers apply to the groups listed below after their prerequisites are complete.

The field references below use exact entity names from the data model and field names for the properties described there. The schema and cross-package approval rules apply when implementation begins. Keep implementation slices within the repository PR limits.

## Phase 1 — Setup

- [X] T001 [P] Add beta feature registration and explicit operator disable precedence in `packages/features/flags/config.ts`; retain release-controlled GA default handling (FR-014).
- [X] T002 [P] Define typed operator settings in `packages/features/bookings/lib/attachments/config.ts` and document them in `.env.example`, covering the 25 MB default cap, isolated origin, import destination authorization, and built-in or private S3-compatible backend selection and credentials.

## Phase 2 — Foundational

- [X] T003 [P] Add additive Prisma models, indexes, unique submission and mutation keys, F-number sequence and migration in `packages/prisma/schema.prisma` and `packages/prisma/migrations/20261209000000_booking_attachments/migration.sql`. Implement UTC persistence and the canonical fields in [data-model.md](data-model.md) for `Participant scope.bookingId`, `Participant scope.attendeeId`, `Participant scope.seatId`, `Participant scope.allowance`, `Booking attempt.tokenDigest`, `Booking attempt.eventContext`, `Booking attempt.expiry`, `Booking attempt.claimReceipt`, `Staged upload.ref`, `Staged upload.ownerContext`, `Staged upload.blob`, `Staged upload.validationState`, `Staged upload.createdAt`, `Staged upload.expiresAt`, `Staged upload.claimReceipt`, `Event resource.eventTypeId`, `Event resource.ownerId`, `Event resource.order`, `Event resource.blob`, `Event resource.filename`, `Event resource.mediaType`, `Event resource.size`, `Event resource.revision`, `Booking attachment.id`, `Booking attachment.number`, `Booking attachment.bookingId`, `Booking attachment.participantScope`, `Booking attachment.visibility`, `Booking attachment.sourceKind`, `Booking attachment.sourceProvenance`, `Booking attachment.uploaderName`, `Booking attachment.uploaderEmail`, `Booking attachment.blob`, `Booking attachment.filename`, `Booking attachment.mediaType`, `Booking attachment.size`, `Booking attachment.status`, `Booking attachment.revision`, `Booking attachment.createdAt`, and `Booking attachment.removedAt`. Keep existing bookings and event types compatible and regenerate Prisma types.
- [X] T004 [P] Define the attachment question schema and configuration rules in `packages/features/eventtypes/lib/attachmentQuestionSchema.ts` per [data-model.md](data-model.md) for `Attachment question.type`, `Attachment question.id`, `Attachment question.label`, `Attachment question.required`, `Attachment question.maxFiles`, and `Attachment question.allowLinks`; enforce one question per event type.
- [X] T005 Implement bounded streaming storage, independent copies, durable write ownership, and backend-at-write-time resolution in `packages/features/bookings/lib/attachments/storage.ts` for PostgreSQL chunks and private S3. Extend the migration from T003 in a follow-up `packages/prisma/migrations/20261209000100_booking_attachment_storage/migration.sql` and update `packages/prisma/schema.prisma` after T003 and regenerate Prisma types for [data-model.md](data-model.md) fields `Stored object.id`, `Stored object.backend`, `Stored object.location`, `Stored object.byteCount`, `Stored object.storageState`, `Stored object.owner`, `Stored object.deletionStatus`, `Stored object.chunks`, and `Stored object.chunkOrdinal`.
- [X] T006 Implement role and seat authorization, scoped ready-file projections and counts, and current schedule checks in `packages/features/bookings/lib/attachments/access.ts`; allow shared resource visibility and return generic unavailable responses for absent or unauthorized files.
- [X] T007 Implement attempt and mutation-scoped upload issuance, streaming extension/cap validation, and staging receipts in `packages/features/bookings/lib/attachments/staging.ts` and `apps/web/app/api/booking-attachments/upload/route.ts`. Enforce the [data-model.md](data-model.md) ownership and expiry rules for `Booking attempt.claimReceipt`, `Staged upload.ownerContext`, `Staged upload.expiresAt`, and `Staged upload.claimReceipt`.
- [X] T008 Implement app-side Open/Download authorization and isolated-origin ticket redemption in `apps/web/app/api/booking-attachments/[number]/route.ts` and `apps/web/app/api/booking-attachments/delivery/route.ts`. Bind tickets to current scope and revision, preserve bytes and safe original metadata, and apply the contract's disposition, sandbox, cache, referrer and content-sniffing rules.

## Phase 3 — US1 Send files when booking (P1)

**Goal** · Collect uploads and share links during booking and expose the resulting files to the authorized participants.

**Independent test** · Configure a required question, submit a PDF and a share link, and inspect the booking as host. Repeat with an invalid answer and a failed import, then fill a 40-seat session and check per-seat visibility and host totals.

- [X] T009 [P] [US1] Register the attachment question in `packages/features/eventtypes/lib/bookingFieldsManager.ts` and wire its owner configuration in `apps/web/modules/event-types/components/AttachmentQuestionEditor.tsx` with server-side owner and feature checks (FR-001).
- [X] T010 [P] [US1] Implement provider normalization and bounded streaming for Google Drive, Dropbox, OneDrive, Box and ordinary URLs in `packages/features/bookings/lib/attachments/importTransport.ts`, using `packages/lib/ssrfProtection.ts` as a baseline. Apply authorized destination and resolved-address checks on every rewrite and redirect, cap actual bytes and duration, and preserve remote filename/media type with safe failure metadata (FR-004).
- [X] T011 [US1] [US1] Add the import lifecycle and durable worker in `packages/features/bookings/lib/attachments/importWorker.ts`, integrate with `packages/features/tasker/tasker.ts`, and add persistence in `packages/prisma/schema.prisma` and `packages/prisma/migrations/20261209000200_booking_attachment_jobs/migration.sql` for [data-model.md](data-model.md) fields `Import intent.attachmentId`, `Import intent.expectedRevision`, `Import intent.sourceUrl`, `Import intent.status`, `Import intent.lease`, `Import intent.deadline`, `Import intent.safeReason`, `Import intent.remoteStatus`, `Import intent.hostname`, `Import intent.duration`, `Delivery and cleanup intent.id`, `Delivery and cleanup intent.target`, `Delivery and cleanup intent.revision`, `Delivery and cleanup intent.deduplicationKey`, `Delivery and cleanup intent.dueTime`, `Delivery and cleanup intent.lease`, `Delivery and cleanup intent.state`, and `Delivery and cleanup intent.retryMetadata`. Wake on committed work, publish only current revisions, clear terminal encrypted URLs, and emit hostname/outcome/duration metrics with opaque job IDs.
- [X] T012 [US1] [US1] Validate the ordered submission envelope and atomically claim completed stages, persist allowance and pending link intents, and deduplicate booking and occurrence retries in `packages/features/bookings/lib/attachments/finalizeBooking.ts`. Wire regular, seated and recurring creation in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts` and `packages/features/bookings/lib/service/RecurringBookingService.ts`; ensure rollback preserves retryable stages and existing booking responses remain compatible.
- [X] T013 [US1] [US1] Render upload-on-select, share-link rows and item-level corrections in `apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx` and `apps/web/modules/bookings/components/BookEventForm/AttachmentQuestion.tsx`; submit opaque stage refs and stable client IDs through the booking flow.
- [X] T014 [US1] [US1] Implement the read-only Files card with authorized metadata, safe import failure status and ready Open/Download actions in `apps/web/modules/bookings/components/BookingFilesCard.tsx`. Integrate attendee and host detail surfaces through `apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx` and `apps/web/modules/bookings/components/HostBookingFiles.tsx`.
- [X] T015 [US1] [US1] Persist the first notification intent at creation and release it idempotently when relevant imports are terminal or the 90-second deadline arrives in `packages/features/bookings/lib/attachments/initialEmailGate.ts` and `packages/features/bookings/lib/BookingEmailSmsHandler.ts`. Use the deadline-aware worker and durable recovery; implement [data-model.md](data-model.md) field `Delivery and cleanup intent.emailReadinessDeadline`.

## Phase 4 — US2 Deliver event resources (P1)

**Goal** · Publish owner-managed resources and deliver independent numbered copies at booking creation.

**Independent test** · Publish five resources, create paid and pending bookings, and check their Files cards and first emails. Replace a resource and confirm only subsequent bookings receive its new version.

- [X] T016 [P] [US2] Implement serialized owner resource list/add/replace/reorder/remove and event-deletion cleanup handoff in `packages/features/eventtypes/lib/eventResources.ts` and `packages/trpc/server/routers/viewer/eventTypes/attachmentResources.ts`, enforcing [data-model.md](data-model.md) rules for `Event resource.eventTypeId`, `Event resource.order`, `Event resource.blob`, and `Event resource.revision`.
- [X] T017 [P] [US2] Build the owner Resources tab in `apps/web/modules/event-types/components/EventResourcesTab.tsx` against the manage-resources contract and add it to the event-type settings navigation. Keep resource metadata out of public event payloads.
- [X] T018 [US2] Snapshot owner-attributed copies under independent numbers and durable storage ownership in `packages/features/bookings/lib/attachments/snapshotResources.ts`; call it from `packages/features/bookings/lib/attachments/finalizeBooking.ts` for each new booking or recurring occurrence, including paid and pending bookings. Use the existing snapshot when adding seats to an existing booking.
- [X] T019 [US2] Render ready shared copies in first attendee email variants, including requested and awaiting-payment messages, through `packages/features/bookings/lib/BookingEmailSmsHandler.ts` and `packages/emails/src/components/BookingAttachmentList.tsx`; include number, filename, size and scoped Open link.

## Phase 5 — US3 Find and manage booking files (P2)

**Goal** · Allow scoped mutations, verified reuse and host management.

**Independent test** · Seed a booking with ready files. Check attendee add/replace/remove and cross-host verified reuse before start, at-start rejection, host counts and removal, and denial for unrelated credentials or a bare number.

- [X] T020 [P] [US3] Serialize participant mutations, recheck the meeting cutoff and allowance in the write transaction, and apply stable operation keys in `packages/features/bookings/lib/attachments/mutations.ts`. Keep prior files during replacement and preserve their numbers on success; support host removal and late worker invalidation. Produce add/replace/remove/reuse audit records with actor email and number via `packages/features/booking-audit/lib/service/BookingAuditTaskerProducerService.ts`.
- [X] T021 [P] [US3] Implement rate-limited email verification and replay-safe, destination-bound grants in `packages/features/bookings/lib/attachments/reuse.ts`; persist [data-model.md](data-model.md) fields `Reuse challenge and grant.destinationContext`, `Reuse challenge and grant.canonicalVerifiedEmail`, `Reuse challenge and grant.purpose`, `Reuse challenge and grant.secretDigest`, `Reuse challenge and grant.expiry`, `Reuse challenge and grant.attemptCounter`, and `Reuse challenge and grant.consumedTime` in `packages/prisma/schema.prisma` and `packages/prisma/migrations/20261209000300_booking_attachment_reuse/migration.sql`. Copy eligible ready attendee submissions under a new number in the destination scope, including authorized booking submission intents.
- [X] T022 [US3] Expose scoped metadata commands in `packages/trpc/server/routers/viewer/bookings/attachments.ts` and connect edits, verification and reuse to `apps/web/modules/bookings/components/BookingFilesCard.tsx` and `apps/web/modules/bookings/components/BookEventForm/AttachmentQuestion.tsx`. Apply item-level errors and refresh state after each operation.
- [X] T023 [US3] Batch ready counts in `packages/trpc/server/routers/viewer/bookings/get.handler.ts` and add the host-list paperclip count in `apps/web/modules/bookings/components/BookingAttachmentCount.tsx`, wired to the existing host booking row.

## Phase 6 — US4 Keep booking communications consistent (P2)

**Goal** · Deliver authorized file snapshots and notify scoped subscribers about ready-set changes.

**Independent test** · Create and reschedule regular and seated bookings, then change files. Check recipient email links, shared descriptions, and signed webhook payloads for the appropriate current or snapshot scope.

- [X] T024 [US4] Transfer files and rebind scope atomically on regular and seat reschedules, including seat moves and merges, through `packages/features/bookings/lib/attachments/reschedule.ts`, `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and `packages/features/bookings/lib/handleSeats/reschedule/rescheduleSeatedBooking.ts`. Preserve numbers and apply the committed schedule and current bearer checks to moved files.
- [X] T025 [P] [US4] Extend initial and reschedule email projections for all recipient-authorized files in `packages/features/bookings/lib/BookingEmailSmsHandler.ts` and `packages/emails/src/components/BookingAttachmentList.tsx`, using the initial import gate and scoped Open links.
- [X] T026 [P] [US4] Add shared-safe filename and F-number descriptions for calendars, Zoom and Google Meet through `packages/features/bookings/lib/EventManager.ts`; apply the communication contract's recipient-specific visibility condition.
- [X] T027 [P] [US4] Extend signed created and rescheduled payloads and add the attachments-changed event and explicit subscription scopes in `packages/features/webhooks/lib/service/BookingWebhookService.ts` and `packages/features/webhooks/lib/bookingAttachmentProjection.ts`. Reproject ready files on retry, require explicit private-file authorization, and bind Open access to the active subscriber, booking, file and current scope. Apply [data-model.md](data-model.md) field `Delivery and cleanup intent.webhookRecipientProjectionContext`.
- [X] T028 [US4] Wire post-commit ready-set notices for adds, replacements, removals, reuse and completed imports in `packages/features/bookings/lib/attachments/mutations.ts` and `packages/features/bookings/lib/attachments/importWorker.ts`; deduplicate dispatch and keep existing unscoped payloads compatible.

## Phase 7 — US5 Manage storage without reading files (P3)

**Goal** · Reclaim expired or administratively removed bytes and expose accounting with limited metadata.

**Independent test** · As an unaffiliated administrator, inspect organizer and instance totals, delete a booking file, and verify participant link revocation and reclaimed bytes after physical deletion. Verify independent copies survive.

- [X] T029 [P] [US5] Implement authenticated daily cleanup in `apps/web/app/api/cron/booking-attachments/route.ts` and `packages/features/bookings/lib/attachments/cleanup.ts` for abandoned staging, booking retention, removed resource originals and orphan reconciliation. Capture exact cancellation/rejection transition timestamps in booking status writers, revoke atomically, and reconcile physical deletion with retries per [data-model.md](data-model.md) fields `Booking attachment.removedAt`, `Stored object.deletionStatus`, and `Delivery and cleanup intent.objectDeletionWork`.
- [X] T030 [P] [US5] Implement organizer and instance accounting and metadata-limited admin list/delete handlers in `packages/features/bookings/lib/attachments/storageAccounting.ts` and `packages/trpc/server/routers/viewer/admin/_router.ts`. Project only permitted cleanup fields, audit admin removals, and count pending-reclaim bytes until storage confirms deletion.
- [X] T031 [US5] Add the admin user Storage section and instance totals in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/[id]/edit/page.tsx` and `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/page.tsx`, displaying file number, size, booking date and Delete with reclaimed space updated after confirmation.

## Phase 8 — Polish and release validation

- [X] T032 [P] Add English strings for attachment question setup, the booking form, Resources, Files, failure and verification states, email and admin storage in `packages/i18n/locales/en/common.json` and verify all new surfaces use their translation keys.
- [X] T033 [P] Count event types with the question or resources, bookings with files and authorized resource downloads in `packages/features/bookings/lib/attachments/reporting.ts` and `apps/web/app/api/booking-attachments/delivery/route.ts`; aggregate import success by domain and median duration and document external follow-up and support measurements in `specs/001-booking-attachments/quickstart.md`.
- [X] T034 Document the runnable worker and authenticated daily cleanup configuration, and verify designated beta enablement on 9 February 2027, the v6.4 default-on release on 16 March 2027, explicit disable precedence, cleanup while disabled and empty legacy bookings in `packages/features/flags/config.ts` and `specs/001-booking-attachments/quickstart.md`.
- [X] T035 Run the targeted acceptance matrix, booking regression checks and forced type check in `specs/001-booking-attachments/quickstart.md`. Record results for both storage backends, 40-seat isolation, byte-for-byte download, first-email resources, concurrent mutations, deadlines, retries and retention boundaries.

## Dependencies and execution order

```text
Setup → Foundation → US1 → US2
                        └─→ US3
                 US2 + US3 → US4
                  Foundation → US5 cleanup and accounting
                        US4 → US5 reschedule retention validation
               US1–US5 → Release validation
```

US2 builds on US1's booking creation, Files card and initial email gate. US3 can use seeded booking files after the US1 access and staging flow is available. US4 integrates US2 snapshots and US3 changes. US5 can implement cleanup and accounting with fixtures while story work proceeds; verify effective retention after US4 lands.

## Parallel execution examples

| Story | Independent work |
| --- | --- |
| US1 | Implement the question registration and editor (T009) alongside import transport (T010) after the foundation. |
| US2 | Implement resource management (T016) alongside the Resources tab (T017) using the published interface. |
| US3 | Implement mutation rules (T020) alongside reuse verification and persistence (T021); converge in T022. |
| US4 | After reschedule moves (T024), implement email (T025), calendar and conference descriptions (T026), and signed projections (T027) in parallel. |
| US5 | Implement cleanup worker and schedule (T029) alongside admin accounting endpoints (T030); use their common storage lifecycle contract. |

## Implementation strategy

1. Complete setup and foundation, then deliver US1 as the attendee-upload MVP. Validate booking retries, failed imports and seat isolation before expanding scope.
2. Add US2 to complete the P1 release scope and validate five-resource delivery at creation.
3. Add US3 and US4 for file management and authorized communications. Complete US5 before release to verify reclamation and accounting.
4. Run the acceptance matrix and release checks before changing the rollout default.
