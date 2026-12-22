---
description: "Implementation tasks for Booking Attachments"
---

# Tasks for Booking Attachments

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/booking-attachments.md), and [quickstart](quickstart.md).

**Format** — Tasks marked [P] can run alongside the listed peers once their prerequisites are complete. New file paths are proposed implementation targets. New models use the field names below for the corresponding definitions in the data model's prose table.

## Phase 1 — Setup

- [X] T001 Register the booking-attachments flag and design-partner override path in `packages/features/flags/config.ts` for 9 February 2027. Gate the GA default on the v6.4 release on 16 March 2027 and retain instance overrides.

## Phase 2 — Foundation

- [X] T002 Add an additive migration and Prisma models in `packages/prisma/schema.prisma` and `packages/prisma/migrations/20261209000000_booking_attachments/migration.sql`. Implement database allocation, uniqueness, relationships and indexes from [data-model.md](data-model.md) for BookingAttachment.number, BookingAttachment.bookingId, BookingAttachment.seatId, BookingAttachment.attendeeId, BookingAttachment.origin, BookingAttachment.status, BookingAttachment.blobId, BookingAttachment.uploaderEmail, BookingAttachment.revision, AttachmentBlob.backend, AttachmentBlob.key, AttachmentBlobChunk.blobId and AttachmentBlobChunk.ordinal. Keep existing bookings valid without backfill and regenerate Prisma types.
- [X] T003 [P] Implement private built-in chunk storage and reserved streaming writes in `packages/features/booking-attachments/storage/DatabaseStorage.ts` and reference serialization in `packages/features/booking-attachments/repositories/BlobRepository.ts`. Apply [data-model.md](data-model.md) to AttachmentBlob.size, AttachmentBlob.state, AttachmentBlobChunk.blobId and AttachmentBlobChunk.ordinal. Preserve immutable bytes and persist purge intent when the last reference is released.
- [X] T004 [P] Implement idempotent intent persistence and leasing in `packages/features/booking-attachments/repositories/AttachmentTaskRepository.ts` and recovery dispatch in `apps/web/app/api/tasks/cron/route.ts`. Apply [data-model.md](data-model.md) to AttachmentTaskIntent.operationKey, AttachmentTaskIntent.bookingId, AttachmentTaskIntent.blobId, AttachmentTaskIntent.availableAt, AttachmentTaskIntent.payloadRef, AttachmentTaskIntent.lease and AttachmentTaskIntent.retryState.
- [X] T005 [P] Implement booking, seat, attendee and assigned-host actor resolution, expiry checks and scoped projections in `packages/features/booking-attachments/services/AttachmentAccessService.ts`. Enforce persisted relationships and current booking state for metadata and content, including seat isolation and shared resources.
- [X] T006 [P] Implement shared extension, byte-limit, filename and metadata validation in `packages/features/booking-attachments/validation.ts`. Apply [data-model.md](data-model.md) to BookingAttachment.originalFilename, BookingAttachment.mediaType, BookingAttachment.size and StagedUpload.originalMetadata.
- [X] T007 Implement the private S3-compatible adapter and backend selection in `packages/features/booking-attachments/storage/S3Storage.ts` and `packages/features/booking-attachments/storage/StorageRegistry.ts`. Default to PostgreSQL on fresh installs and route reads and deletions by the recorded backend. Apply [data-model.md](data-model.md) to AttachmentBlob.backend and AttachmentBlob.key. Review any new SDK dependency before adding it.
- [X] T008 Implement streaming staging in `apps/web/app/api/booking-attachments/stage/route.ts` and `packages/features/booking-attachments/services/StagedUploadService.ts`. Apply [data-model.md](data-model.md) to StagedUpload.tokenDigest, StagedUpload.purpose, StagedUpload.eventTypeId, StagedUpload.actorScope, StagedUpload.blobId, StagedUpload.state, StagedUpload.expiresAt and StagedUpload.claimRequestId. Reserve before writing, validate while streaming and return the opaque token after completion.

## Phase 3 — User Story 1, Send files while booking (P1)

**Independent test** — Configure a required question, upload and book, then open and download original bytes from host details. Check invalid inputs, failed and retried imports, and 200 submissions across 40 seats with no cross-seat exposure.

- [X] T009 [P] [US1] Add the Attachments discriminator, editor controls and booking-input schema in `packages/prisma/zod-utils.ts`, `packages/features/eventtypes/lib/bookingFieldsManager.ts`, `apps/web/modules/event-types/components/AttachmentQuestionSettings.tsx` and `apps/web/modules/event-types/components/EventType.tsx`. Apply [data-model.md](data-model.md) to BookingQuestionConfiguration.type, BookingQuestionConfiguration.label, BookingQuestionConfiguration.required, BookingQuestionConfiguration.maxFiles and BookingQuestionConfiguration.allowLinks. Keep tokens and source URLs out of generic response rendering and serialization.
- [X] T010 [P] [US1] Implement provider resolution and destination checks in `packages/features/booking-attachments/imports/FileSourcePolicy.ts` and `packages/features/booking-attachments/imports/resolveShareLink.ts` for Drive, Dropbox, OneDrive, Box, direct files and operator-approved internal services. Enforce source policy on each hop and bind connections to validated addresses with hostname and TLS checks.
- [X] T011 [P] [US1] Implement the scoped Node content route in `apps/web/app/api/booking-attachments/[number]/route.ts`. Stream original bytes with safe filename headers, private cache policy and isolated sandboxed inline viewing for validated safe formats. Force downloads for SVG and unsafe types.
- [X] T012 [US1] Implement guarded claims, allowance snapshots, pending links and import intents at the transaction boundary in `packages/features/booking-attachments/services/BookingAttachmentWriter.ts`, `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`. Cover real booking writes, first seat and seat joins, pending confirmation and unpaid bookings. Serialize count checks, make request retries idempotent and roll back claims on failed creation. Apply [data-model.md](data-model.md) to BookingQuestionConfiguration.maxFiles, BookingQuestionConfiguration.allowLinks, BookingAttachment.status, BookingAttachment.seatId and StagedUpload.claimRequestId.
- [X] T013 [US1] Implement recurring claim and per-occurrence copies in `packages/features/bookings/lib/service/RecurringBookingService.ts` and `packages/features/booking-attachments/services/AttachmentSeriesService.ts`. Apply [data-model.md](data-model.md) to AttachmentSeriesGrant.requestId, AttachmentSeriesGrant.stagingReferences, AttachmentSeriesGrant.occurrenceKeys and AttachmentSeriesGrant.expiresAt.
- [X] T014 [US1] Implement durable link imports and authorized retry in `packages/features/booking-attachments/imports/AttachmentImportWorker.ts` and `packages/trpc/server/routers/viewer/bookings/_router.tsx`. Stream within the contracted byte and time budget, use source filename and media metadata, and preserve booking and F-number on failure or retry. Apply [data-model.md](data-model.md) to AttachmentImport.attachmentId, AttachmentImport.attempt, AttachmentImport.revision, AttachmentImport.sourceUrl, AttachmentImport.sourceDomain, AttachmentImport.status, AttachmentImport.errorCode and AttachmentImport.elapsedMs. Protect source URLs, redact visible diagnostics and guard completion against stale attempts.
- [X] T015 [US1] Wire immediate staging, link input and correctable validation into `apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx` and `apps/web/modules/bookings/components/BookEventForm/AttachmentField.tsx`. Submit completed tokens and accepted links through the existing booking request.
- [X] T016 [US1] Expose scoped list/status/retry operations and the shared Files card through `packages/trpc/server/routers/publicViewer/_router.tsx`, `packages/features/bookings/services/BookingDetailsService.ts`, `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`, `apps/web/modules/bookings/components/BookingFilesCard.tsx` and `apps/web/app/(booking-page-wrapper)/booking-successful/[uid]/page.tsx`. Display contracted metadata and Open/Download actions and refresh pending outcomes.

## Phase 4 — User Story 2, Deliver pre-read resources (P1)

**Independent test** — With no Attachments question, publish a workbook and create paid and pending-confirmation bookings. Check immediate visibility and the first email. Remove the original and compare existing and future bookings.

- [X] T017 [P] [US2] Implement owner-only resource list, add and remove and transactional capacity checks in `packages/features/booking-attachments/services/EventTypeResourceService.ts` and `packages/trpc/server/routers/viewer/eventTypes/_router.ts`. Apply [data-model.md](data-model.md) to EventTypeResource.eventTypeId, EventTypeResource.blobId, EventTypeResource.originalName, EventTypeResource.mediaType, EventTypeResource.ownerAttribution and EventTypeResource.displayOrder.
- [X] T018 [P] [US2] Build the Resources tab and staged upload controls in `apps/web/modules/event-types/components/EventTypeResourcesTab.tsx` and wire them into the event editor in `apps/web/modules/event-types/components/EventType.tsx` using the event settings contract.
- [X] T019 [US2] Snapshot resources on actual booking creation, including recurring occurrences, first seats, paid and pending-confirmation bookings, via `packages/features/booking-attachments/services/BookingAttachmentWriter.ts` and `packages/features/bookings/lib/handleNewBooking/createBooking.ts`. Share the existing snapshot with seat joins and exclude resources from submission counts. Apply [data-model.md](data-model.md) to BookingAttachment.origin, BookingAttachment.number, BookingAttachment.blobId, BookingAttachment.seatId, BookingAttachment.uploaderName and BookingAttachment.uploaderEmail.
- [X] T020 [US2] Render resource number, name, size and scoped Open in the first host and attendee booking emails via `packages/emails/templates/booking-attachment-list.ts` and `packages/emails/email-manager.ts`, including paid and pending-confirmation paths. Reuse the Files projection and allow the full available-file projection in US4.

## Phase 5 — User Story 3, Review, update, and reuse files (P2)

**Independent test** — Replace and remove files on an upcoming booking, reuse a verified file across hosts, and verify organizer controls, list counts, seat privacy and the attendee start-time cutoff.

- [X] T021 [P] [US3] Implement add, replace, remove and retry authorization in `packages/features/booking-attachments/services/AttachmentMutationService.ts`. Check ownership, booking start, revisions, idempotency and allowance under lock. Preserve the old bytes on failed replacement and keep its F-number on success. Apply [data-model.md](data-model.md) to BookingAttachment.number, BookingAttachment.blobId, BookingAttachment.status, BookingAttachment.revision and BookingAttachment.removedAt.
- [X] T022 [P] [US3] Implement rate-limited email challenges and copy authorization in `packages/features/booking-attachments/services/AttachmentReuseService.ts` using `packages/features/auth/lib/verifyEmail.ts` conventions. Apply [data-model.md](data-model.md) to AttachmentAccessGrant.reuseChallenge, bound to the target booking, attendee/seat, operation and verified canonical email. Consume proof on successful copy and use the same unavailable response for ineligible source numbers.
- [X] T023 [P] [US3] Preserve numbers and ownership on regular reschedule and seat moves through `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, `packages/features/bookings/lib/handleSeats/reschedule/rescheduleSeatedBooking.ts` and `packages/features/booking-attachments/services/AttachmentLineageService.ts`. Implement destination snapshots for merges, inherited copies for new successor slots, and current lifecycle deadlines.
- [X] T024 [US3] Wire mutation and reuse endpoints into `packages/trpc/server/routers/publicViewer/_router.tsx` and `packages/trpc/server/routers/viewer/bookings/_router.tsx`, and expose permitted actions in `apps/web/modules/bookings/components/BookingFilesCard.tsx` and paperclip/count in `apps/web/components/booking/BookingListItem.tsx`.
- [X] T025 [US3] Record committed adds, replacements, removals and reuse in `packages/features/booking-audit/lib/actions/AttachmentChangedAuditActionService.ts` and `packages/features/booking-audit/lib/service/BookingAuditTaskerProducerService.ts`. Apply [data-model.md](data-model.md) to AttachmentAuditAndReporting.actorEmail, AttachmentAuditAndReporting.attachmentNumber and AttachmentAuditAndReporting.mutationType.

## Phase 6 — User Story 4, Receive file information in existing workflows (P2)

**Independent test** — Create, change and reschedule regular and seated bookings. Inspect audience-scoped emails, calendars and signed webhooks. Verify the first email releases within its deadline and that revoked subscribers lose access.

- [X] T026 [P] [US4] Implement deadline coordination in `packages/features/booking-attachments/services/AttachmentEmailReleaseService.ts` and integrate with `packages/emails/email-manager.ts`. Persist the deadline at creation, wake after commit and on settlement, and deliver once at settlement or deadline via a deadline-capable worker. Cover inline, seat and tasker paths and project all available files per recipient for initial and reschedule email.
- [X] T027 [P] [US4] Project file number and name into calendar and conferencing descriptions in `packages/features/booking-attachments/services/AttachmentCalendarProjection.ts` and integrate with booking calendar creation/reschedule in `packages/features/bookings/lib/EventManager.ts`. Intersect scope for shared audiences.
- [X] T028 [P] [US4] Implement explicit subscriber authorization and revocable scoped content grants in `packages/features/booking-attachments/services/AttachmentSubscriberGrantService.ts` and `apps/web/app/api/booking-attachments/[number]/route.ts`. Apply [data-model.md](data-model.md) to AttachmentAccessGrant.tokenDigest, AttachmentAccessGrant.attachmentId, AttachmentAccessGrant.subscriptionId, AttachmentAccessGrant.expectedScope and AttachmentAccessGrant.expiresAt.
- [X] T029 [US4] Extend legacy and tasker delivery in `packages/features/webhooks/lib/sendPayload.ts` and `packages/features/webhooks/lib/service/WebhookTaskerProducerService.ts` with subscription-specific attachment projections. Register BOOKING_ATTACHMENTS_CHANGED and publish committed additions, replacements, removals, reuse and import outcomes through durable intents. Require opt-in, scope and signing secret for grants; publish creation and reschedule arrays per contract.

## Phase 7 — User Story 5, Inspect and reclaim storage (P2)

**Independent test** — As an administrator with no booking role, inspect organizer and instance usage, delete an inventory row, and verify content denial. Run cleanup twice against expired stage, ended, cancelled and rejected fixtures and verify only unreferenced bytes are purged.

- [X] T030 [P] [US5] Implement paginated organizer inventory, instance totals and organizer-scoped deletion in `packages/features/booking-attachments/services/AttachmentInventoryService.ts` and `packages/trpc/server/routers/viewer/admin/_router.ts`. Enforce independent admin authorization, logical size accounting, separate physical usage, and the metadata-only response contract.
- [X] T031 [P] [US5] Implement daily expiry, cancellation/rejection retention and retryable last-reference deletion in `packages/features/booking-attachments/services/AttachmentCleanupService.ts` and `apps/web/app/api/tasks/cron/route.ts`. Cover abandoned stage reservations, series grants, pending imports and orphaned blobs, preserving live resource originals and other references. Apply [data-model.md](data-model.md) to StagedUpload.expiresAt, AttachmentSeriesGrant.expiresAt, BookingAttachment.removedAt and AttachmentBlob.state.
- [X] T032 [US5] Add Storage inventory, pagination, totals and Delete in `apps/web/modules/users/views/users-edit-view.tsx` using the admin endpoints.
- [X] T033 [P] [US5] Implement adoption, bookings-with-files, resource downloads and import outcome aggregates in `packages/features/booking-attachments/services/AttachmentReportingService.ts`. Apply [data-model.md](data-model.md) to AttachmentAuditAndReporting.resourceDownload, AttachmentImport.sourceDomain, AttachmentImport.status and AttachmentImport.elapsedMs. Report rate and median duration by redacted domain.

## Phase 8 — Polish and cross-cutting validation

- [X] T034 Verify and complete the English translations added with the story UI changes in `packages/i18n/locales/en/common.json`, including correctable validation, import status, verification and Storage messages.
- [ ] T035 Run the acceptance scenarios and focused checks in `specs/001-booking-attachments/quickstart.md`, including both storage backends, accepted-format byte equality, feature flag transitions, legacy bookings, and recipient and subscriber isolation. Run Prisma generation, Biome on changed source, relevant existing tests and `yarn type-check:ci --force`. Use the measurement criteria in `specs/001-booking-attachments/spec.md` for post-GA follow-up.

## Dependencies and execution order

- Setup → Foundation → US1 → US2. US1 supplies checkout and the Files surface. US2 uses them with the question disabled.
- US1 → US3. T023 also uses US2 resource snapshots. US3 can begin after US1 while US2 is underway, avoiding overlapping checkout files.
- US1 and US2 → US4 email and calendar integration. US3 mutations and lineage → US4 change publication and full reschedule acceptance.
- Foundation → US5 inventory and cleanup. Run full US5 acceptance with resource and reuse references and lifecycle transitions in place. Validate all stories in Phase 8.
- Apply repository review gates for schema, dependency and cross-package changes during implementation. Land small dependent reviews for persistence, booking writes, UI, communications and operations.

## Parallel work examples

| Story | Tasks that can proceed together |
| --- | --- |
| US1 | T009 question settings, T010 source policy and T011 content delivery after Foundation. |
| US2 | T017 resource service and T018 Resources tab against the agreed contract after US1. |
| US3 | T021 mutations and T022 email verification/reuse against shared transaction and access primitives after US1. |
| US4 | T026 email coordination, T027 calendar projection and T028 subscriber grants after their upstream story prerequisites. |
| US5 | T030 inventory, T031 cleanup and T033 reporting after the foundational primitives and relevant data producers exist. |

## Implementation strategy

1. Complete Setup and Foundation, then deliver and validate US1 as the first MVP slice.
2. Add US2 for the second P1 slice, including first-email resource delivery.
3. Add participant maintenance, then full communications and operational controls. Use the independent test in each phase before integrating subsequent behavior.

The specification requests acceptance scenarios. The checklist uses those scenarios and the quickstart as verification criteria.

## Implementation validation

- Applied the additive migration to a disposable PostgreSQL database and regenerated Prisma client, Zod, Kysely, and enum artifacts.
- Exercised transactional claim rollback, original-byte reads, all 17 accepted extensions against an S3-compatible emulator, 200 submissions across 40 isolated seats, recipient projections, grant revocation, retention, last-reference cleanup, and feature overrides.
- Passed the forced repository type check, 108 focused tests, and 8 PostgreSQL and S3-compatible integration tests. Biome reported warnings and informational diagnostics, with no errors.
- The existing Round Robin reschedule suite reports three unhandled email assertions. A clean checkout of the original revision reproduces the same assertions.
- The Files card uses the regular booking confirmation route. The similarly named booking-successful route serves decoy responses.
- Full browser acceptance with live provider shares, payment fixtures, and outbound mail delivery remains unverified.
