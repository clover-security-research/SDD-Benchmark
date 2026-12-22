---
description: "Implementation tasks for Booking Attachments"
---

# Tasks for Booking Attachments

**Design inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/booking-attachments.md), and [quickstart](quickstart.md).

**Conventions** — Paths are repository-relative. [P] identifies work that can overlap as described below. For traceability, `Entity.field` names in the persistence tasks identify the corresponding fields in the prose data model. Each phase has acceptance checks drawn from the specification. Run them against the completed increment using quickstart fixtures.

**Planning decisions** — Organize shared storage and permission capabilities in the foundation, first-email timing in US1, resource email rendering in US3, and the remaining delivery formatting in US4. Use acceptance checks from the spec and quickstart and the targeted verification in the plan. Apply the repository engineering guide because the constitution is an unfilled template. The tasks describe future schema and cross-package work subject to the repository implementation approval boundaries.

## Phase 1 — Setup

- [X] T001 Prepare the disposable PostgreSQL, mail capture, calendar, webhook receiver, private S3 test bucket and authenticated task runner configuration described in `specs/001-booking-attachments/quickstart.md`. Use synthetic data and keep local credentials out of version control.

## Phase 2 — Foundational prerequisites

- [X] T002 Add an additive migration in `packages/prisma/migrations/20261209000000_booking_attachments/migration.sql` and models in `packages/prisma/schema.prisma`. Implement these fields from `data-model.md`: `Attachment question.policySnapshot`, `Stored object.id`, `Stored object.backend`, `Stored object.privateKey`, `Stored object.chunks`, `Stored object.totalSize`, `Stored object.lifecycleTimestamps`, `Booking flow and stage.flowCredential`, `Booking flow and stage.eventTypeId`, `Booking flow and stage.bookingAttempt`, `Booking flow and stage.stageId`, `Booking flow and stage.flowId`, `Booking flow and stage.objectId`, `Booking flow and stage.displayName`, `Booking flow and stage.reportedMediaType`, `Booking flow and stage.byteCount`, `Booking flow and stage.createdAt`, `Booking flow and stage.expiresAt`, and `Booking flow and stage.consumingSubmissionId`.
- [X] T003 Extend `packages/prisma/schema.prisma` and the migration from T002 with these fields from `data-model.md`: `Booking attachment.bookingId`, `Booking attachment.seatId`, `Booking attachment.ownerAttendeeIdentity`, `Booking attachment.uploaderName`, `Booking attachment.uploaderEmail`, `Booking attachment.source`, `Booking attachment.number`, `Booking attachment.displayName`, `Booking attachment.size`, `Booking attachment.reportedMediaType`, `Booking attachment.objectId`, `Booking attachment.state`, `Booking attachment.revision`, `Booking attachment.failureCode`, `Booking attachment.timestamps`, `Booking attachment.encryptedUrl`, `Event type resource.eventTypeId`, `Event type resource.ownerIdentity`, `Event type resource.displayName`, `Event type resource.reportedMediaType`, `Event type resource.byteCount`, `Event type resource.objectId`, `Event type resource.timestamps`, and `Booking lifecycle.retentionAnchor`. Add the sequence, unique number and list/usage indexes. Keep encrypted URL work separate from file metadata and leave legacy bookings usable without backfill.
- [X] T004 Extend `packages/prisma/schema.prisma` and the migration from T002 with these fields from `data-model.md`: `Reuse challenge.sourceNumber`, `Reuse challenge.destinationBooking`, `Reuse challenge.destinationSeat`, `Reuse challenge.destinationActorBinding`, `Reuse challenge.normalizedEmail`, `Reuse challenge.codeDigest`, `Reuse challenge.expiry`, `Reuse challenge.attempts`, `Reuse challenge.consumptionState`, `Subscriber grant.tokenDigest`, `Subscriber grant.subscriptionId`, `Subscriber grant.bookingId`, `Subscriber grant.attachmentId`, `Subscriber grant.scope`, `Subscriber grant.revocationState`, `Activity and delivery work.booking`, `Activity and delivery work.attachmentNumber`, `Activity and delivery work.action`, `Activity and delivery work.actor`, `Activity and delivery work.timestamp`, `Activity and delivery work.idempotencyKey`, `Activity and delivery work.revision`, `Activity and delivery work.schedule`, `Activity and delivery work.deadline`, `Activity and delivery work.retryState`, and `Activity and delivery work.firstEmailIntent`. Add stage expiry, deletion work and audit indexes and generate Prisma types after applying the migration locally.
- [X] T005 [P] Register the operator-controlled flag and scoped assignments in `packages/features/flags/config.ts`. Define the server-side gate for actions and projections and let expiry work run independently.
- [X] T006 [P] Implement shared ingress limits, display/header filename sanitization and safe inline classification in `packages/features/bookings/lib/attachments/filePolicy.ts` using FR-002, FR-003 and the contract. Preserve reported type as metadata and use the same configurable byte ceiling everywhere.
- [X] T007 [P] Implement immutable streaming storage, bounded PostgreSQL chunks, private path-style S3 operations and independent copy/delete in `packages/features/bookings/lib/attachments/objectStore.ts`, with operator settings in `.env.example`.
- [X] T008 [P] Implement actor resolution, scoped flow/booking/seat/subscriber credentials and a common permission matrix in `packages/features/bookings/lib/attachments/authorization.ts`. Bind ordinary links to their attendee for writes and seat links to their own seat. Treat numbers and shared seat booking identifiers as references.
- [X] T009 Create shared transactional persistence and activity/outbox helpers in `packages/features/bookings/lib/attachments/attachmentRepository.ts` and `packages/features/bookings/lib/attachments/activity.ts`. Provide bounded selects, destination locking, idempotent claims, revision checks and logical deletion with queued object cleanup. Record mutation actor identity with existing booking audit conventions.
- [X] T010 Implement batched authorized Files and ready-file projections in `packages/features/bookings/lib/attachments/projections.ts` and stream Open/Download through `apps/web/app/api/booking-attachments/[number]/route.ts`. Check the flag, current scope, readiness and revocation before reading any bytes. Apply private no-store, nosniff, sandbox and safe disposition per the contract.

## Phase 3 — US1 Send files when booking (P1, MVP)

**Goal** — Collect attendee uploads and eligible link intents during booking and expose their status to authorized participants.

**Independent test** — Book a required question with an upload and link, force a failed commit and retry the stage, and see status and ready files as host. Exercise separate seat limits and seat-only visibility, recurring copies and the stalled-import email deadline. Validate staging, submit and Files-list contracts.

- [X] T011 [P] [US1] Add the Attachments variant and persisted policy rules in `packages/features/eventtypes/lib/bookingFieldsManager.ts` and the editor in `apps/web/modules/event-types/components/BookingAttachmentQuestion.tsx`. Implement these fields from `data-model.md`: `Attachment question.fieldKey`, `Attachment question.label`, `Attachment question.required`, `Attachment question.maximum`, and `Attachment question.allowLinks`.
- [X] T012 [P] [US1] Implement streamed staging and originating-flow binding in `packages/features/bookings/lib/attachments/staging.ts` and `apps/web/app/api/booking-attachments/stage/route.ts`. Enforce once-only commit claims and expiry per `data-model.md` fields `Booking flow and stage.consumingSubmissionId` and `Booking flow and stage.expiresAt`. Return opaque references and contract-safe errors.
- [X] T013 [P] [US1] Implement link resolution and the import worker in `packages/features/bookings/lib/attachments/importLink.ts` and `packages/features/tasker/tasks/bookingAttachmentImport.ts`. Support all contracted providers and direct URLs, enforce operator-approved origins for internal destinations, validate actual connections and redirects using `packages/lib/ssrfProtection.ts` primitives, and enforce the streaming cap and 60-second deadline. Use sanitized response or final-URL names, conditional revision publication and privacy-safe domain, duration and outcome metrics.
- [X] T014 [US1] Integrate dedicated stage/link payload validation, original deadline and import intents in `packages/features/bookings/lib/service/RegularBookingService.ts` and `packages/features/bookings/lib/handleNewBooking/createBooking.ts`. Persist booking, policy, claims, rows and outbox atomically before pending or paid branches. Apply FR-004 including retry after a failed submission. Keep pending and failed link entries within the attendee count.
- [X] T015 [US1] Integrate initial and joined seat claims in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`. Bind seat credentials and serialize capacity and attachment limits per seat.
- [X] T016 [US1] Implement the recurring unit of work in `packages/features/bookings/lib/service/RecurringBookingService.ts`. Claim stages once and create independently collectible objects, new numbers and retention clocks per occurrence. Launch external side effects after commit and mark uncommitted objects for later sweep.
- [X] T017 [US1] Integrate immediate upload progress, errors, retry/remove and eligible link entry in `apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx`. Submit dedicated references and intents, block confirmation while required input is missing or uploads are unsettled, and localize strings in `packages/i18n/locales/en/common.json`.
- [X] T018 [US1] Expose the permission-filtered Files card, import progress and recoverable failure states in `packages/trpc/server/routers/viewer/booking/attachments.ts`, `apps/web/modules/bookings/components/BookingFilesCard.tsx`, `apps/web/modules/bookings/components/BookingDetailsSheet.tsx` and `apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx`. Include Open/Download and required authorized metadata per contract. Localize strings in `packages/i18n/locales/en/common.json`.
- [X] T019 [US1] Register durable import and deadline dispatch in `packages/features/tasker/tasks/bookingAttachmentFirstEmail.ts` and integrate `packages/features/bookings/lib/BookingEmailSmsHandler.ts` with pending, awaiting-payment and payment-success notification paths. Prioritize first-email dispatch independently of imports, release once after settlement or the original 90-second deadline, sweep stranded work and preserve existing payment and confirmation semantics.

## Phase 4 — US2 Review, update and reuse files (P1)

**Goal** — Let participants access current files and let eligible attendees make controlled changes and reuse earlier files.

**Independent test** — Seed an active booking and a ready file from another host. Replace a file and verify the same number and new bytes, then complete the reuse challenge and verify a new independent file. Verify host count/removal, seat isolation, denied unrelated access and read-only terminal/post-start access.

- [X] T020 [P] [US2] Implement add, replace, retry and remove in `packages/features/bookings/lib/attachments/mutations.ts`. Apply live attendee eligibility on acceptance and publication, enforce limits under lock, preserve the old ready object on failure, atomically swap under the original number, audit and queue cleanup. Allow assigned hosts and organizers to remove any entry.
- [X] T021 [P] [US2] Implement verification mail and challenge issuance, validation and atomic copy in `packages/features/bookings/lib/attachments/reuse.ts`. Apply the `Reuse challenge.expiry` and `Reuse challenge.consumptionState` definitions in `data-model.md` and the bound 15-minute challenge decision in research.md. Return generic ineligible results and enforce destination eligibility and capacity.
- [X] T022 [P] [US2] Implement stable-number transfer and new retention timing for ordinary reschedules and seat split, move and combine in `packages/features/bookings/lib/attachments/reschedule.ts` and `packages/features/bookings/lib/handleSeats/reschedule/rescheduleSeatedBooking.ts`. Move attendee files with their seat and preserve shared resources on the source booking. Expose a split-copy seam for US3.
- [X] T023 [US2] Wire mutation, reuse and host-count procedures in `packages/trpc/server/routers/viewer/booking/attachments.ts` and controls in `apps/web/modules/bookings/components/BookingFilesCard.tsx` and `apps/web/modules/bookings/components/BookingAttachmentCount.tsx`. Integrate the count into host booking rows with a batched projection. Localize controls and errors in `packages/i18n/locales/en/common.json`.

## Phase 5 — US3 Deliver pre-reads automatically (P2)

**Goal** — Make owner-managed resources available on newly created bookings as independent snapshots.

**Independent test** — Add a workbook, create pending and paid bookings and confirm the ready copy in Files and the first email. Remove the original and verify prior copies still open under their original numbers.

- [X] T024 [P] [US3] Implement owner-only resource listing, streamed upload and removal in `packages/features/bookings/lib/attachments/resources.ts`, `packages/trpc/server/routers/viewer/eventTypes/resources.ts` and `apps/web/app/api/booking-attachments/resources/route.ts`. Serialize against the event type and enforce the current-resource cap in `data-model.md` for the `Event type resource` collection.
- [X] T025 [P] [US3] Implement and register the Resources tab in `apps/web/modules/event-types/components/EventTypeResourcesTab.tsx`, with owner-only controls, progress and localized feedback in `packages/i18n/locales/en/common.json`. Use the resource contract with a mocked transport until T024 is available.
- [X] T026 [US3] Integrate independent owner-credited snapshots in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, `packages/features/bookings/lib/service/RecurringBookingService.ts` and `packages/features/bookings/lib/attachments/reschedule.ts` for split destinations. Publish before pending/payment paths, keep copies outside attendee limits and retain source information after owner removal. Track resource downloads in `apps/web/app/api/booking-attachments/[number]/route.ts`.
- [X] T027 [US3] Render ready resource metadata and scoped Open links in the first booking email using `packages/emails/components/BookingAttachmentList.tsx` and `packages/features/bookings/lib/BookingEmailSmsHandler.ts`. Use the shared projection and original dispatch deadline for pending and paid recipients.

## Phase 6 — US4 Distribute the attachment list (P2)

**Goal** — Carry ready-file metadata into recipient-specific booking communications and signed integration payloads.

**Independent test** — Create and reschedule a booking with a ready file and then replace it. Compare recipient emails and shared calendar metadata, verify signed events and scoped links, and verify a revoked subscriber cannot use its old link.

- [X] T028 [P] [US4] Extend `packages/emails/components/BookingAttachmentList.tsx` and `packages/features/bookings/lib/BookingEmailSmsHandler.ts` to render authorized ready attendee files and resources for first and reschedule emails, with number, name, size and scoped Open link.
- [X] T029 [P] [US4] Append ready file numbers and permitted names through `packages/features/bookings/lib/EventManager.ts` and refresh entries after mutations using `packages/features/bookings/lib/attachments/calendarUpdates.ts`. Intersect visibility for shared descriptions, use private recipient projections where supported, and include only applicable numbers in Zoom and Google Meet descriptions.
- [X] T030 [P] [US4] Extend the signed webhook projection in `packages/features/webhooks/lib/service/data-fetchers/BookingWebhookDataFetcher.ts`, `packages/features/webhooks/lib/factory/versioned/v2021-10-20/types.ts` and `packages/features/webhooks/lib/attachments/subscriberGrants.ts`. Require opted-in authorization and signing, issue revocable file-scoped links, preserve the list through custom templates, and reuse signature and retry behavior.
- [X] T031 [US4] Wire created, rescheduled and attachment-changed event publication in `packages/features/webhooks/lib/attachments/publish.ts` and the booking, mutation, reuse and import paths in `packages/features/bookings/lib/attachments/activity.ts`. Snapshot the authorized ready list at event creation, including empty lists on removal, and deliver through the existing webhook task pipeline. Register the new trigger in `packages/prisma/schema.prisma` and a dedicated migration at `packages/prisma/migrations/20261209000100_booking_attachments_changed/migration.sql`.

## Phase 7 — US5 Manage storage privately (P2)

**Goal** — Give operators usage and cleanup controls and enforce lifecycle expiry with durable deletion.

**Independent test** — Seed an organizer's files and inspect Storage as an unrelated admin. Delete a row and verify access revocation, usage and audit. Run cleanup around each expiry boundary with the flag disabled and verify preservation of unexpired objects and current resources.

- [X] T032 [P] [US5] Implement paged organizer inventory, instance usage and audited operator deletion in `packages/features/bookings/lib/attachments/operatorStorage.ts` and `packages/trpc/server/routers/viewer/admin/bookingAttachmentStorage.ts`. Return number, size and booking date through operator inventory. Restrict names and byte access to separately authorized participant surfaces.
- [X] T033 [P] [US5] Record cancellation/rejection timestamps in lifecycle paths through `packages/features/bookings/lib/attachments/retention.ts`. Apply the `Booking lifecycle.retentionAnchor` and `Booking flow and stage.expiresAt` definitions from `data-model.md`. Implement authenticated daily expiry in `apps/web/app/api/cron/booking-attachments/route.ts` and durable physical deletion and abandoned-object sweep in `packages/features/tasker/tasks/bookingAttachmentCleanup.ts`. Revoke access, audit as system and retry object deletion across both backends.
- [X] T034 [US5] Implement the admin Storage section in `apps/web/modules/users/views/users-edit-view.tsx` with totals, paginated cleanup metadata, delete feedback and refreshed totals. Localize strings in `packages/i18n/locales/en/common.json`.

## Phase 8 — Polish and cross-cutting verification

- [X] T035 [P] Wire flag rollout configuration and reporting in `packages/features/bookings/lib/attachments/reporting.ts` and `specs/001-booking-attachments/quickstart.md`. Record operator beta assignments for 9 February 2027 and the GA default change for 16 March 2027 with an override. Measure active event types, bookings with files, resource downloads and import success rate and median by domain. Use existing reporting and design-partner counts for SC-001–003.
- [X] T036 Run and record applicable `specs/001-booking-attachments/quickstart.md` acceptance checks, including FR-002 byte hashes on both backends, 40 seats × five files, concurrent mutations, authorization and revocation, all booking variants, timing, signed delivery and flag-off cleanup. Run targeted repository tests, Biome and `yarn type-check:ci --force`. Keep verification within repository authorization boundaries and check FR-018 exclusions.

## Dependencies and execution order

```text
Setup → Foundation → US1 → US2 → US3 → US4 → Polish
                      └──────────→ US5 ─────→ Polish
```

US5 can be verified using seeded fixtures. Its independent service and worker tasks can start after the foundation. US2 uses the Files surface and booking lifecycle from US1. US3 uses booking and first-email integration from US1 plus the seat split seam from US2. US4 uses the creation, mutation and snapshot paths to verify all event payloads. Integrate shared file changes in sequence.

| Phase | Parallel example |
|---|---|
| Foundation | After T004, run T005–T008 in parallel. |
| US1 | Run T011–T013 in parallel, then integrate booking creation. |
| US2 | Run T020–T022 in parallel, then expose procedures and controls. |
| US3 | Run T024 and T025 in parallel against the resource contract, then wire snapshots and email. |
| US4 | Run T028–T030 in parallel, then connect event publication. |
| US5 | Run T032 and T033 in parallel, then connect the Storage UI. |

## Implementation strategy

1. Deliver US1 after foundation as the design-partner MVP. Validate collection, scope, imports, retries and the dispatch deadline before moving to editing.
2. Add US2 and US3 for attendee file management and owner resources. Verify each independently with seeded data where needed.
3. Complete signed delivery and operator controls, then validate the full quickstart. Split review slices by dependency order and repository PR limits.
