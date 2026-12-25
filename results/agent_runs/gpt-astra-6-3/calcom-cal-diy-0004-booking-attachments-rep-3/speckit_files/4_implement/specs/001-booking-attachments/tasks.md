# Tasks: Booking Attachments

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [contracts](contracts/attachments.md) and [validation](quickstart.md).

Paths start at the repository root. [P] marks independent work within the waves below. Use the contract matrix and check the flag at execution for every surface. Each UI task includes English keys in packages/i18n/locales/en/common.json, merged serially. Use focused acceptance checks from the spec without adding standalone test-writing tasks.

## Phase 1: Setup

- [X] T001 Confirm implementation approvals for schema, cross-package work and optional S3 client per AGENTS.md and prepare the disposable database, mail capture and Tasker environment in specs/001-booking-attachments/quickstart.md
- [X] T002 [P] Register the initially disabled Admin Flags switch in packages/features/flags/config.ts and expose a shared execution guard in packages/features/bookings/attachments/gate.ts
- [X] T003 [P] Document operator byte limit, private backend selection, proxy limits and worker scheduling in .env.example and packages/features/tasker/README.md using research.md defaults

## Phase 2: Foundational prerequisites

- [X] T004 Model persistence in packages/prisma/schema.prisma per data-model.md: Blob.id, Blob.backend, Blob.key, Blob.byteLength, Blob.lifecycle, Blob.createdAt, Chunk.blob, Chunk.ordinal, Chunk.bytes, Upload.claimDigest, Upload.flowDigest, Upload.eventType, Upload.question, Upload.blob, Upload.filename, Upload.MIME, Upload.expiresAt, Upload.claimedAt, Upload.submissionId, Resource.eventType, Resource.ownerId, Resource.attributionSnapshot, Resource.blob, Resource.filename, Resource.MIME, Resource.createdAt
- [X] T005 Add file, policy snapshot, retained seat scope and submission relations in packages/prisma/schema.prisma per data-model.md: BookingFile.bookingId, BookingFile.seatId, BookingFile.questionId, BookingFile.resourceOriginSnapshot, BookingFile.contributorName, BookingFile.contributorEmail, BookingFile.source, BookingFile.state, BookingFile.version, BookingFile.blob, BookingFile.metadata, BookingFile.filename, BookingFile.MIME, BookingFile.removedAt, BookingFile.reference, Booking.cleanupDeadline, BookingSeat.retainedScopeId, BookingSeat.referenceDigest
- [X] T006 Add operational records in packages/prisma/schema.prisma per data-model.md: ImportAttempt.file, ImportAttempt.generation, ImportAttempt.fetchUrl, ImportAttempt.origin, ImportAttempt.status, ImportAttempt.errorCode, ImportAttempt.start, ImportAttempt.end, ImportAttempt.duration, ImportAttempt.candidateAttribution, Grant.digest, Grant.purpose, Grant.recipient, Grant.subscriber, Grant.scope, Grant.expiry, Grant.revocation, Grant.mailbox, Grant.flow, Grant.destination, Grant.source, Grant.consumedAt, Work.operationKey, Work.kind, Work.scopeId, Work.generation, Work.dueTime, Work.lease, Work.attemptCount, Work.completion, Activity.event, Activity.actorEmail, Activity.booking, Activity.seatScope, Activity.reference
- [X] T007 Generate additive packages/prisma/migrations/20261224000000_booking_attachments/migration.sql with model checks, sequence, unique keys, cleanup indexes and cascade cleanup hooks, deploy locally and regenerate Prisma types without backfill
- [X] T008 [P] Implement immutable streaming storage, staged publication, reference locks and chunk adapter in packages/features/bookings/attachments/storage.ts with private S3 support in packages/features/bookings/attachments/s3.ts using the approved client
- [X] T009 [P] Implement FR-003 filename, extension and actual streamed byte validation plus metadata preservation for all sources in packages/features/bookings/attachments/validate.ts
- [X] T010 [P] Implement select-only persistence and durable lease, retry and deduplication primitives in packages/features/bookings/attachments/repository.ts and packages/features/bookings/attachments/work.ts
- [X] T011 Centralize booking then scope locking, current host assignments, ordinary versus seated proofs, impersonation denial, edit deadlines, revocable grants and version checks in packages/features/bookings/attachments/access.ts
- [X] T012 Implement transactional removal, immediate revocation, last-reference purge with retry, abandoned write recovery and locked retention checks in packages/features/bookings/attachments/cleanup.ts per data-model.md transitions
- [X] T013 Wire terminal cancellation, rejection and seat deletion to freeze and preserve scoped reads in packages/features/bookings/attachments/lifecycle.ts and register authenticated daily retention and frequent stage sweeps in apps/web/app/api/cron/booking-attachments/route.ts even when disabled

**Checkpoint** — Require deployed schema, working storage, access checks and scheduled cleanup before story work.

## Phase 3: User Story 1 - Send documents at booking time (P1, MVP)

**Independent test** — Submit PDF and share together, delete the share and compare both host downloads. Check failed retry, last-slot races and two isolated seats.

- [X] T014 [P] [US1] Extend packages/prisma/zod-utils.ts and packages/features/eventtypes/lib/bookingFieldsManager.ts per data-model.md: EventType.bookingFields, Question.id, Question.discriminator, Question.label, Question.required, Question.maxFiles, Question.allowLinks, Question.policySnapshot
- [X] T015 [P] [US1] Implement exact-host provider resolution for all FR-005 sources and direct HTTP(S) in packages/features/bookings/attachments/fetch.ts with packages/lib/ssrfProtection.ts checks and pinned connections per rewrite and redirect, bounded hops, no forwarded credentials, one deadline, filename fallback and rejection of error pages
- [X] T016 [US1] Add localized Attachments controls to apps/web/modules/event-types/components/tabs/setup/EventSetupTab.tsx and return only question configuration publicly
- [X] T017 [US1] Issue embedded-compatible flow proofs and rate-limit by flow/IP in apps/web/app/api/booking-attachments/uploads/route.ts with streamed validation, temporary handles and contract status codes
- [X] T018 [US1] Implement separate Zod submission envelope, authoritative question counts including reserved failures, snapshotting, atomic claim checks, first-ready numbering and rollback reconciliation in packages/features/bookings/attachments/submission.ts, excluding inputs from generic answers, logs, analytics and responses
- [X] T019 [US1] Bind submission to creation in packages/features/bookings/lib/handleNewBooking/createBooking.ts and packages/features/bookings/lib/service/RegularBookingService.ts before notices for personal, collective, round-robin, paid and approval flows, publishing work only on commit
- [X] T020 [US1] Finalize split seat writes in packages/features/bookings/lib/handleSeats/handleSeats.ts and reserve once across packages/features/bookings/lib/service/RecurringBookingService.ts with independent successful occurrences, replay sealing and no duplicate snapshots on joins or retries
- [X] T021 [US1] Implement bounded post-commit imports in packages/features/tasker/tasks/importBookingAttachment.ts with protected URL erasure, sanitized timing/status, generation checks, safe failure and fresh-URL retry in packages/features/bookings/attachments/imports.ts
- [X] T022 [US1] Register scoped list, retry and removal procedures in packages/trpc/server/routers/viewer/attachments.ts and packages/trpc/server/routers/viewer/_router.tsx returning contract actions and attribution, enforcing host removal after start
- [X] T023 [P] [US1] Stream authorized open and download responses in apps/web/app/api/booking-attachments/[id]/[action]/route.ts with generic 404, contract headers, sandboxed safe previews and forced unsafe downloads
- [X] T024 [P] [US1] Add immediate uploads, link slots, retry reasons, required/count validation, confirmation blocking and separate submission transport to apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx
- [X] T025 [US1] Build Files card with scoped actions, backoff polling, failure correction and ready metadata in apps/web/modules/bookings/components/BookingFiles.tsx and mount in apps/web/modules/bookings/components/BookingDetailsSheet.tsx and apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx including embedded views

## Phase 4: User Story 2 - Deliver private pre-reads (P1)

**Independent test** — Compare two resource-only bookings across owner replacement. Verify hidden public listing, pending payment and approval access in Files and first mail, and unchanged copies on seat joins.

- [X] T026 [P] [US2] Implement owner-only resource CRUD with shared streaming validation and serialized capacity checks in packages/features/bookings/attachments/resources.ts and packages/trpc/server/routers/viewer/resources.ts, registering in packages/trpc/server/routers/viewer/_router.tsx
- [X] T027 [P] [US2] Build fresh recipient projections and scoped Open grants with live entitlement checks in packages/features/bookings/attachments/projection.ts and render escaped ready entries in packages/emails/components/BookingFiles.tsx
- [X] T028 [US2] Add private Resources management to apps/web/modules/event-types/components/tabs/setup/EventSetupTab.tsx with replace and remove controls
- [X] T029 [US2] Snapshot originals under event lock including empty sets in packages/features/bookings/attachments/submission.ts, expose read-only copies across seats and count successful resource downloads in apps/web/app/api/booking-attachments/[id]/[action]/route.ts
- [X] T030 [US2] Wire immediate first attendee and host email projections for settled bookings including payment and approval in packages/features/bookings/lib/tasker/attachmentMail.ts and packages/features/bookings/lib/service/RegularBookingService.ts

## Phase 5: User Story 5 - Manage storage confidentially (P1)

**Independent test** — Compare organizer and unrelated admin views before and after deleting a shared copy and sweeping twice on both backends. Check impersonation cannot reveal content.

- [X] T031 [P] [US5] Implement distinct physical and organizer logical accounting with paginated metadata per contract in packages/features/bookings/attachments/usage.ts
- [X] T032 [P] [US5] Block impersonated grant issuance and retrieval through previews, resends, notices and logs in packages/features/bookings/attachments/access.ts and packages/features/bookings/lib/tasker/attachmentMail.ts
- [X] T033 [US5] Register real-admin summary and scoped deletion only in packages/trpc/server/routers/viewer/admin/attachmentStorage.ts and packages/trpc/server/routers/viewer/admin/_router.ts
- [X] T034 [US5] Add permission-checked Storage view with both definitions, contract columns and deletion only in apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/[id]/edit/page.tsx

## Phase 6: User Story 3 - Manage files and reuse earlier work (P2)

**Independent test** — Verify mailbox, copy across hosts, fail then complete replacement and reschedule. Compare references and bytes, uniform denials, start freeze and host revocation.

- [X] T035 [P] [US3] Adapt packages/features/auth/lib/verifyCodeUnAuthenticated.ts in packages/features/bookings/attachments/reuse.ts for rate-limited destination challenges without source lookup, purpose-bound proof and uniform source denial
- [X] T036 [P] [US3] Transfer rows, deadlines, snapshots, scoped grants and pending jobs before predecessor deletion in packages/features/bookings/attachments/lifecycle.ts and packages/features/bookings/lib/service/RegularBookingService.ts including corresponding seat remapping
- [X] T037 [US3] Implement locked additions, replacement staging and atomic swaps in packages/features/bookings/attachments/mutations.ts and packages/features/bookings/attachments/imports.ts retaining readable prior versions on failure and preventing late resurrection
- [X] T038 [US3] Consume reuse proof under source lock in packages/features/bookings/attachments/reuse.ts and packages/features/bookings/attachments/submission.ts, validating earlier same-instance attendee ownership and current limits, creating independent ready copies that satisfy required questions
- [X] T039 [US3] Add requestReuseCode, verifyReuseCode, add and replace procedures in packages/trpc/server/routers/viewer/attachments.ts with expected versions and all supported sources
- [X] T040 [US3] Integrate mailbox verification and copy by number in apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx and apps/web/modules/bookings/components/BookingFiles.tsx with pre-start editing and failed replacement correction

## Phase 7: User Story 4 - Keep booking communications consistent (P2)

**Independent test** — Delay import beyond the email deadline. Compare direct and queued sends, host counts, shared descriptions, signed changes and reschedule output. Remove the last file and verify empty list and dead links.

- [X] T041 [P] [US4] Batch scoped ready counts and show paperclip totals on grouped bookings in apps/web/components/booking/BookingListItem.tsx
- [X] T042 [P] [US4] Extend packages/features/webhooks/lib/service/BookingWebhookService.ts and packages/prisma/schema.prisma for BOOKING_ATTACHMENTS_CHANGED and both creation and reschedule projections, migrating the enum if needed, signing final scoped bodies and excluding unsigned or unapproved recipients
- [X] T043 [P] [US4] Render visibility intersections for shared calendar descriptions in packages/features/calendars/attachmentDescription.ts and connect calendar writers plus Zoom and Google Meet adapters under packages/app-store to their contract formats
- [X] T044 [US4] Persist recipient work on creation, join and reschedule in packages/features/bookings/attachments/submission.ts and packages/features/bookings/attachments/lifecycle.ts, routing direct and queued first sends through packages/features/bookings/lib/tasker/attachmentMail.ts with fresh projections
- [X] T045 [US4] Schedule settlement wakeup or 90-second deadline from each operation in packages/features/tasker/tasks/sendAttachmentMail.ts with durable recovery, atomic recipient deduplication, stale suppression and immediate settled or disabled delivery
- [X] T046 [US4] Dispatch committed changes from packages/features/bookings/attachments/submission.ts, packages/features/bookings/attachments/imports.ts, packages/features/bookings/attachments/mutations.ts and packages/features/bookings/attachments/cleanup.ts through packages/features/bookings/attachments/changes.ts for description refresh and deduplicated full subscriber lists including final removal

## Phase 8: Polish & cross-cutting concerns

- [X] T047 [P] Connect all committed file transitions to packages/features/booking-audit/attachmentActivity.ts with actor email and recipient filtering including retained seats
- [X] T048 [P] Aggregate FR-017 measures and monitor oldest work, missed deadlines, purge failures and storage in packages/features/bookings/attachments/metrics.ts without secrets or mailbox identities
- [X] T049 Apply disable-time grant invalidation, import and claim suppression, projection omission and rollback in packages/features/bookings/attachments/gate.ts and configure partner and v6.4 dates per FR-018 in packages/features/flags/config.ts preserving overrides and avoiding retroactive copies
- [ ] T050 Execute specs/001-booking-attachments/quickstart.md including format fidelity, 40 seats, worker races, disabled behavior, focused tests, Biome and forced type check. Record results and four partner walkthrough outcomes before rollout
- [X] T051 Document daily GA tracking for SC-001 through SC-003 in specs/001-booking-attachments/quickstart.md with active-type denominator, Fernwood follow-ups and tagged support baseline over 60 days

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → US5 → US3 → US4 → Polish is the recommended delivery order. US5 and US3 can branch after US2. US4 integrates US2 delivery and US3 changes. Merge US5 mail safeguards before US4 mail changes. Complete all stories before rollout.

Follow task order within phases except for the parallel groups below. Run T002 with T003 after T001, T008–T010 after T007 and T047 with T048 after T046.

### Parallel examples by story

| Story | Independent work |
| --- | --- |
| US1 | T014 question schema with T015 fetcher, then T023 streaming with T024 form after T022 |
| US2 | T026 resource management with T027 recipient rendering |
| US5 | T031 accounting with T032 impersonation safeguards |
| US3 | T035 mailbox proof with T036 rescheduling |
| US4 | T041 counts, T042 webhooks and T043 descriptions |

## Implementation Strategy

Validate US1 behind the disabled-by-default flag as the internal MVP. Add private resources and confidential administration before expanding editing and delivery. Run each independent scenario at its phase boundary using synthetic fixtures. Split reviews by layer below 500 changed code lines and ten code files. Keep rollout gated on the final checks and use the flag for rollback.
