---
description: "Dependency-ordered implementation tasks for Booking Attachments"
---

# Tasks: Booking Attachments

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/booking-attachments.md) and [acceptance runs](quickstart.md).

Paths are repository-relative. New attachment modules below are proposed implementation locations. Field citations use the record and field names from the data-model table, including its descriptive field names. Each story has a standalone acceptance checkpoint.

## Phase 1: Setup

- [X] T001 Register booking-attachments in `packages/features/flags/config.ts` for Admin → Flags. Expose a server-side gate for new configuration, intake and delivery enrichment while preserving existing authorized reads, cleanup and committed work.
- [X] T002 Define validated server-only storage settings and document backend selection, byte limit, bucket, region, endpoint and credentials in `packages/features/bookings/attachments/storage/config.ts` and `.env.example`. Default to PostgreSQL and 25,000,000 bytes.

## Phase 2: Foundational prerequisites

- [X] T003 [P] Add additive Prisma tables, relations, uniqueness and due/scope indexes in `packages/prisma/schema.prisma` and generate the corresponding migration and client. Model [data-model.md](data-model.md) fields `Attempt and staged item.Random attempt ID`, `Attempt and staged item.digest of secret`, `Attempt and staged item.event type`, `Attempt and staged item.created/expires`, `Attempt and staged item.optional committed booking/series key`, `Attempt and staged item.attempt ID`, `Attempt and staged item.question key`, `Attempt and staged item.item ID`, `Attempt and staged item.state`, `Attempt and staged item.blob ID`, `Attempt and staged item.expiry`. Preserve existing bookings without backfill.
- [X] T004 [P] Implement common extension, filename and streamed-byte validation and immutable private storage in `packages/features/bookings/attachments/storage/AttachmentStore.ts`, `packages/features/bookings/attachments/storage/PostgresStore.ts` and `packages/features/bookings/attachments/storage/S3Store.ts`. Follow [data-model.md](data-model.md) for `Blob and chunks.Immutable blob ID`, `Blob and chunks.backend`, `Blob and chunks.opaque object key or ordered database chunks`, `Blob and chunks.exact byte length`, `Blob and chunks.lifecycle state`, `Blob and chunks.original display filename` and `Blob and chunks.supplied media type`. Use the FR-002 allowlist and an established S3 SDK. Track partial writes, retire bytes under lock only after the last reference disappears, and retry deletion.
- [X] T005 Implement numbered logical references in `packages/features/bookings/attachments/BookingFileRepository.ts` against the migration. Map [data-model.md](data-model.md) fields `Booking file.Primary key/instance-wide PostgreSQL bigint sequence`, `Booking file.bookingId`, `Booking file.optional bookingSeatId`, `Booking file.question key or origin resource ID`, `Booking file.source enum`, `Booking file.uploader identity snapshot`, `Booking file.original submission owner email`, `Booking file.state`, `Booking file.generation`, `Booking file.blob/filename/type/size` and `Booking file.timestamps`. Use narrow selects and present numbers in F-<n> format.
- [X] T006 Implement the audience and cutoff service in `packages/features/bookings/attachments/AttachmentAccessService.ts`. Resolve ordinary booking links, seat references, assigned hosts, organizers and signed subscribers per action. Enforce resource read-only access for attendees, revocation and lifecycle deadlines on every read. Return generic unavailable responses outside scope.
- [X] T007 Implement transactional intents, scoped grants and post-commit dispatch with durable reconciliation in `packages/features/bookings/attachments/AttachmentDeliveryService.ts` and `packages/features/tasker/tasks/dispatchBookingAttachments.ts` per [data-model.md](data-model.md) fields `Delivery and cleanup work.due time`, `Delivery and cleanup work.booking revision`, `Delivery and cleanup work.recipient or subscriber ID`, `Delivery and cleanup work.event`, `Delivery and cleanup work.lease`, `Delivery and cleanup work.completion`, and the grant bindings `Delivery and cleanup work.booking`, `Delivery and cleanup work.audience`, `Delivery and cleanup work.action`, `Delivery and cleanup work.file`. Deduplicate logical deliveries and preserve per-booking revision order.

## Phase 3: US1 — Send a document to the host (P1, MVP)

**Goal and independent test** — Book once with a device resume and once with a Nextcloud link. Remove the remote original and compare the recruiter's downloads byte for byte. Correct a permission failure while the booking remains confirmed.

- [X] T008 [P] [US1] Extend `packages/features/form-builder/schema.ts`, `packages/features/eventtypes/lib/bookingFieldsManager.ts` and `apps/web/modules/form-builder/components/FormBuilderField.tsx` with typed Attachments settings from [data-model.md](data-model.md) — `Question.Stable field key`, `Question.type`, `Question.label`, `Question.required`, `Question.maxFiles`, `Question.allowLinks` and `Question.original order`. Support event-editor permissions, defaults and server validation.
- [X] T009 [P] [US1] Issue browser-bound attempts and stream device selections through `apps/web/app/api/booking-files/stage/route.ts` and `packages/features/bookings/attachments/StagingService.ts`. Rate-limit allocations and bytes, return opaque IDs after durable completion, and register expiry of abandoned stages and incomplete writes at 24 hours.
- [X] T010 [P] [US1] Implement provider rewrites and direct imports in `packages/features/bookings/attachments/LinkImportService.ts` using `packages/lib/ssrfProtection.ts`. Apply webhook policy to original, rewritten and redirect destinations and actual connections. Bound the entire stream to 60 seconds and configured bytes, reject permission pages, resolve response filename/final path and preserve supplied media type. Follow [data-model.md](data-model.md) for `Import generation.File ID`, `Import generation.generation`, `Import generation.protected source URL`, `Import generation.deadline`, `Import generation.lease`, `Import generation.attempt count`, `Import generation.safe failure code/status`, `Import generation.start/finish` and `Import generation.redacted destination`.
- [X] T011 [US1] Implement atomic confirmation in `packages/features/bookings/attachments/ClaimBookingFiles.ts` and the creation transactions used by `packages/features/bookings/lib/service/RegularBookingService.ts` and `packages/features/bookings/lib/service/RecurringBookingService.ts`. Validate attempt proof, expiry, current question settings, required answers and capacity under lock. Snapshot rules and claim each stage or accepted link once per authorized occurrence/seat, including existing-slot and instant paths before early returns. Keep private inputs out of generic answers.
- [X] T012 [US1] Wire post-commit import processing, safe failure status and generation-checked correction in `packages/features/tasker/tasks/importBookingFile.ts` and `packages/trpc/server/routers/bookingFiles.ts`. Mount the router, enforce allowLinks and cutoff, keep pending/failed slots and numbers, clear terminal source URLs and release delivery intents on settlement.
- [X] T013 [US1] Render upload progress, accepted links and actionable validation in `apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx`. Start upload on selection and submit only staged references or accepted URLs through the normal booking request. Localize copy in `packages/i18n/locales/en/common.json`.
- [X] T014 [US1] Implement audience-filtered listing and byte retrieval in `packages/trpc/server/routers/bookingFiles.ts` and `apps/web/app/api/booking-files/[number]/route.ts`. Recheck grants and current row state, preserve download bytes and safely encode headers. Apply the contract's sandboxed preview headers and force download when isolation is unavailable.
- [X] T015 [US1] Add the grouped Files card in `apps/web/modules/bookings/components/BookingFilesCard.tsx` to `apps/web/modules/bookings/views/bookings-single-view.tsx` and `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`. Display ready metadata, pending/failed status, before-start link correction, new-tab Open with noopener and Download. Localize labels in `packages/i18n/locales/en/common.json`.

## Phase 4: US2 — Receive a pre-read (P1)

**Goal and independent test** — Configure a workbook without an attachment question. Retrieve it from the first pending-payment or approval email, replace the original, and compare the old and new bookings.

- [X] T016 [P] [US2] Implement locked, owner-only resource CRUD and private upload in `packages/features/bookings/attachments/EventResourceService.ts` and `apps/web/app/api/booking-files/resources/route.ts`. Follow [data-model.md](data-model.md) for `Event resource.ID`, `Event resource.eventTypeId`, `Event resource.resource owner user ID`, `Event resource.owner name/email`, `Event resource.blob ID`, `Event resource.filename`, `Event resource.media type`, `Event resource.size` and `Event resource.order`. Apply the original-count cap and team owner designation from research.md.
- [X] T017 [P] [US2] Implement recipient-specific ready-file rendering in `packages/emails/components/BookingAttachmentList.tsx` with number, escaped name, size and scoped Open link for host and attendee templates.
- [X] T018 [US2] Mount Resources in `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx` with owner-only list/upload/replace/remove, limit errors and translations in `packages/i18n/locales/en/common.json`.
- [X] T019 [US2] Extend `packages/features/bookings/attachments/ClaimBookingFiles.ts` to snapshot each current original once per booking under the resource lock regardless of question, payment or approval. Attribute copies to the owner, include every recurring occurrence and skip duplicate snapshots for additional seats.
- [X] T020 [US2] Integrate initial mail intents in `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts` and first-message payment/approval paths. Render T017 at dispatch. Wake immediately after final import or at creation + 90 seconds, whichever comes first. Reconcile after restart and deduplicate racing sends.

## Phase 5: US3 — Review and maintain booking files (P1)

**Goal and independent test** — Fill two seats independently, replace one file, move its seat and compare host and attendee views. Validate retained number, current reschedule message, removal, revoked links and count.

- [X] T021 [P] [US3] Implement atomic add, replace, remove and retry in `packages/features/bookings/attachments/BookingFileMutationService.ts`. Lock scope and question, enforce snapshot capacity including failed/pending rows, attendee cutoff and terminal status. Check generation and retry key, preserve number and original owner on replacement, revoke removed rows and enqueue change/audit intents.
- [X] T022 [P] [US3] Extend `packages/features/webhooks/lib/service/BookingWebhookService.ts`, `packages/prisma/schema.prisma` and webhook trigger selectors for signed BOOKING_CREATED, BOOKING_RESCHEDULED and BOOKING_ATTACHMENTS_CHANGED. Project the contract's current ready list, including an empty list, with subscriber-bound retrieval URLs. Preserve unsigned delivery without grants.
- [X] T023 [P] [US3] Extend `packages/lib/CalEventParser.ts` and ICS/conference renderers to list only names and numbers visible to every recipient, excluding retrieval URLs.
- [X] T024 [US3] Mount mutation procedures in `packages/trpc/server/routers/bookingFiles.ts`. Wire actor-attributed add/import/replace/remove activity and subscriber delivery to committed changes via `packages/features/bookings/attachments/AttachmentDeliveryService.ts`, including initial claim/import paths. Scope audit visibility to booking/seat and exclude private inputs.
- [X] T025 [US3] Transfer rows and revoke obsolete grants in `packages/features/bookings/lib/handleSeats/reschedule/rescheduleSeatedBooking.ts` and ordinary successor creation in `packages/features/bookings/lib/service/RegularBookingService.ts`. Preserve numbers, move only the affected seat's submissions, maintain resources for both groups and recalculate deadlines. Render current recipient-visible files in reschedule mail via `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts`.
- [X] T026 [US3] Add permitted mutations and host seat groupings to `apps/web/modules/bookings/components/BookingFilesCard.tsx`. Feed the same scoped nonremoved-row count through bookings list queries into `apps/web/components/booking/BookingListItem.tsx`, hiding the paperclip at zero. Refresh list/count after mutations and localize new strings.

## Phase 6: US4 — Reuse a previous submission (P2)

**Goal and independent test** — Reuse across hosts with proof of original ownership, delete the source and retrieve the new copy. Compare responses for unknown numbers, mismatched email and missing proof.

- [X] T027 [P] [US4] Implement proof and copy in `packages/features/bookings/attachments/ReuseBookingFileService.ts`. Require verified control of the matching original submitter email or its attendee-specific link plus email match. Lock retained ready source and destination capacity, check cutoff, create an independent reference/new number, and emit actor-attributed reuse and signed change intents. Return uniform denial without source metadata.
- [X] T028 [P] [US4] Build the accessible number and proof input with generic failure text in `apps/web/modules/bookings/components/ReuseBookingFile.tsx` and translate it in `packages/i18n/locales/en/common.json`.
- [X] T029 [US4] Bind verified reuse selections to the destination attempt in `packages/trpc/server/routers/bookingFiles.ts` and claim them in `packages/features/bookings/attachments/ClaimBookingFiles.ts`. Integrate reuse before confirmation in `apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx` and before start in `apps/web/modules/bookings/components/BookingFilesCard.tsx`.

## Phase 7: US5 — Reclaim storage privately (P2)

**Goal and independent test** — As a nonparticipant admin, compare two organizers' inventories, delete a selected copy, verify totals and physical reclamation after the last reference, and verify content access remains denied.

- [X] T030 [P] [US5] Implement metadata-only cursor inventory and authorized deletion in `packages/trpc/server/routers/viewer/admin/bookingStorage.ts`. Mount under the admin router, select by booking organizer and return instance physical bytes, organizer logical bytes, file number/name/size and booking date. Use the removal lifecycle and retain independent references.
- [X] T031 [P] [US5] Implement daily retention and partial/staged storage reconciliation in `packages/features/bookings/attachments/AttachmentCleanupService.ts` and register `packages/features/tasker/tasks/purgeBookingAttachments.ts`. Persist [data-model.md](data-model.md) fields `Lifecycle.Actual booking end/status`, `Lifecycle.cancellation/rejection instant` and `Lifecycle.scheduled deletion time` on booking transitions. Recheck under lock at end + 90 days or terminal action + 30 days. Preserve live resource originals, revoke expired grants and reclaim orphaned bytes idempotently with the flag off.
- [X] T032 [US5] Add Storage to `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/[id]/edit/page.tsx` and `apps/web/modules/users/components/UserBookingStorage.tsx`. Check admin access in the page and server procedures, paginate metadata, expose delete, refresh totals and translate labels in `packages/i18n/locales/en/common.json`.

## Phase 8: Polish and cross-cutting verification

- [X] T033 [P] Implement daily aggregate measurement in `packages/features/bookings/attachments/AttachmentMetrics.ts` and instrument stage/import/download and inventory services. Count active event types with questions or resources, bookings with live files, successful resource downloads and stored bytes. Record redacted destination, safe status and duration for domain success rate and median import time.
- [X] T034 [P] Configure design-partner beta (9 Feb 2027) and v6.4 default-on GA (16 Mar 2027) in the rollout for `packages/features/flags/config.ts`. Verify explicit overrides and rollback behavior across UI, routes and workers. Use the 60-day adoption, partner follow-up and support comparisons in `specs/001-booking-attachments/plan.md`.
- [X] T035 Execute `specs/001-booking-attachments/quickstart.md` on both storage backends. Exercise all supported formats and booking kinds, 40 simultaneous seats, replay, cleanup/reschedule and mail deadline races, signed receiver, preview isolation and admin privacy. Run focused Vitest/Prisma and targeted Playwright checks, Biome on changed files and the plan's type check. Record results against SC-004/005.

## Dependencies and parallel execution

Setup → foundation → US1. US2 and US3 build on US1's claim, projection and retrieval interfaces. US4 uses US1 intake and US3 mutations. US5 uses the shared removal path from US3 and can finish independently of US4. Complete all five checkpoints before final acceptance. Serialize changes to shared routers, claim code and translation files.

| Story | Parallel example after prerequisites |
|---|---|
| US1 | T008 field settings, T009 staging and T010 importer |
| US2 | T016 resource operations and T017 email component |
| US3 | T021 mutation service, T022 signed payloads and T023 calendar descriptions |
| US4 | T027 proof/copy service and T028 number input |
| US5 | T030 admin procedures and T031 retention worker |

## Implementation strategy

Deliver setup, foundation and US1 as the first demonstrable slice behind the flag. Verify device and link bookings before adding owner resources and first-message delivery. Then validate seat maintenance and rescheduling, followed by reuse and admin storage. Keep the P1 stories together for the initial release. Split schema/storage, services, UI and delivery into review units within the plan's code PR limits.
