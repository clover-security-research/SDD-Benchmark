---
description: "Implementation tasks for Booking Attachments"
---

# Tasks: Booking Attachments

**Input** — [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [research](research.md), [interface contracts](contracts/attachments.md) and [validation guide](quickstart.md).

Paths are repository-relative. New service and route filenames below are implementation targets. Field citations use the logical record and field names in the data-model table. Run marked parallel tasks only after their prerequisites. Use the English locale for every new UI string.

## Phase 1 — Setup

- [ ] T001 Register the operator-controlled design-partner flag in `packages/features/flags/config.ts` and its Admin → Flags registration. Start opt-in and preserve operator overrides. Gate new submissions and resource management while keeping existing reads, removal and cleanup available.
- [ ] T002 Define and document server-only backend, byte ceiling and S3 settings in `.env.example` and `packages/features/bookings/attachments/storageConfig.ts`. Fresh installations use database storage and the research document’s decimal byte limit.

## Phase 2 — Foundational prerequisites

- [ ] T003 Add the shared storage, staging and master relations in `packages/prisma/schema.prisma` following [data-model.md](data-model.md) definitions for `Blob.Internal ID`, `Blob.storage backend`, `Blob.private object key or database bytes`, `Blob.exact byte length`, `Blob.creation time`, `Stage.Random ID`, `Stage.expiring form session`, `Stage.event type`, `Stage.field key`, `Stage.blob`, `Stage.filename`, `Stage.supplied media type`, `Stage.creation/expiry`, `Stage.claim operation`, `Resource.ID`, `Resource.event type`, `Resource.owner`, `Resource.blob`, `Resource.filename`, `Resource.media type` and `Resource.owner attribution`.
- [ ] T004 Add the inventory and import relations to `packages/prisma/schema.prisma` per [data-model.md](data-model.md): `Booking file.Sequence-backed bigint reference`, `Booking file.booking ID`, `Booking file.question key`, `Booking file.contributing attendee and optional seat`, `Booking file.origin`, `Booking file.uploader name/email snapshot`, `Booking file.current blob`, `Booking file.filename`, `Booking file.media type`, `Booking file.state`, `Booking file.revision`, `Booking file.retention deadline`, `Import attempt.Booking file`, `Import attempt.expected revision`, `Import attempt.protected source URL`, `Import attempt.enqueue time`, `Import attempt.start time`, `Import attempt.state`, `Import attempt.safe remote status`, `Import attempt.elapsed time` and `Import attempt.candidate blob`.
- [ ] T005 Persist replay and delivery records per [data-model.md](data-model.md): `Mutation/delivery journal.Booking`, `Mutation/delivery journal.scope`, `Mutation/delivery journal.idempotency key`, `Mutation/delivery journal.request fingerprint`, `Mutation/delivery journal.result/version`, `Mutation/delivery journal.event kind and durable delivery state`. Generate the additive migration from `packages/prisma/schema.prisma`, including uniqueness, inventory, allowance and deadline indexes, and regenerate Prisma client. Verify legacy bookings read as empty without backfill.
- [ ] T006 [P] Implement immutable private database storage and a common bounded streaming interface in `packages/features/bookings/attachments/blobStore.ts`. Check sanitized case-insensitive FR-002 extensions and actual byte count at ingress and persistence, preserve supplied MIME and bytes, and handle interrupted writes and locked reference acquisition/release.
- [ ] T007 [P] Implement scoped replay and versioned durable intents in `packages/features/bookings/attachments/mutationJournal.ts`. Return the committed result on identical retry, reject fingerprint conflicts, and register post-commit dispatch and crash recovery using `packages/features/tasker/internal-tasker.ts`.
- [ ] T008 Implement the private S3 adapter in `packages/features/bookings/attachments/s3BlobStore.ts` using the approved client dependency, random keys, temporary writes and retryable deletion. Dispatch reads and deletion by persisted backend.
- [ ] T009 Implement participant/organizer/assigned-host authorization, live membership, removal and UTC expiry checks, and paginated metadata-only projections in `packages/features/bookings/attachments/inventory.ts`. Resolve seat links to the shared booking. Format sequence values as F-number strings and exclude secrets and bytes.

## Phase 3 — US1 · Send a document to the meeting host (P1, MVP)

**Independent test** — Submit a required resume, compare downloaded bytes as organizer, then withdraw a successfully imported source and reopen the saved copy. Fill two seats independently and check combined attribution. Empty required answers must block confirmation.

- [ ] T010 [P] [US1] Implement the booking-field schema and defaults in `packages/features/form-builder/fieldTypes.ts` per [data-model.md](data-model.md): `Question.attachment type`, `Question.stable field key`, `Question.label`, `Question.required`, `Question.maxItems`, `Question.allowLinks` and the extended `EventType.bookingFields`. Enable the configuration controls in `apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx`.
- [ ] T011 [P] [US1] Implement scoped Open/Download streaming in `apps/web/app/api/bookings/[uid]/files/[number]/[disposition]/route.ts`. Reauthorize every request, use safe named dispositions and all byte-response headers specified in the contract, with download fallback for unsafe inline viewing.
- [ ] T012 [US1] Implement rate-limited stage creation in `apps/web/app/api/bookings/attachments/stage/route.ts`. Validate enabled event/question, origin and opaque secure form session, expose only a completed stage ID and display metadata.
- [ ] T013 [US1] Extend `apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx` and its submit mapping to disclose the shared audience before selection, stage immediately, show progress/errors, collect allowed links and submit typed field answers with a stable attempt key. Support team, regular and instant flows.
- [ ] T014 [US1] Implement transactional validation and claim in `packages/features/bookings/attachments/claimBookingFiles.ts`. Snapshot question rules, lock scopes and stages in order, enforce session/event/field, completion, TTL, duplicates, required answers and per-contributor limits across item kinds. Reserve slots for links and enqueue imports on commit. Reject submissions to disabled questions.
- [ ] T015 [US1] Wire claims into the booking and subsequent-seat transactions in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`. Preserve rollback, replay and dry-run behavior. Freeze one authorized submission in `packages/features/bookings/lib/service/RecurringBookingService.ts` and allocate independent numbered copies per occurrence.
- [ ] T016 [P] [US1] Implement direct and provider download resolution in `packages/features/bookings/attachments/resolveImport.ts` for all four share providers and ordinary URLs including Nextcloud. Apply `packages/lib/ssrfProtection.ts` webhook policy to every requested hop, pin approved addresses, retain host verification, bound redirects and send no application credentials.
- [ ] T017 [P] [US1] Mount a paginated Files card in `apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx` and `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`. Reuse `apps/web/modules/bookings/components/BookingFilesCard.tsx` for seat, booking and host views with attributed metadata, pending/ready/failed status, safe error/status and new-tab Open with noopener and Download.
- [ ] T018 [US1] Register the bounded import worker in `packages/features/tasker/tasks/importBookingAttachment.ts`. Dispatch immediately after commit, share one deadline across all hops and streaming, reject permission HTML, select filename per contract and validate bytes. Publish conditionally by revision, scrub terminal URLs and persist safe status, domain and duration. Release temporary data on stale completion.
- [ ] T019 [US1] Wire correct-link/retry from the Files card through `packages/trpc/server/routers/viewer/bookings/_router.tsx` and its booking-link counterpart to `packages/features/bookings/attachments/retryImport.ts`. Apply origin/rate, authority, start-time and revision checks, reserving the same slot and number.

## Phase 4 — US2 · Receive the workbook at booking (P1)

**Independent test** — With only a resource configured, book paid and confirmation-required sessions. Compare the workbook opened from the first host and attendee messages before payment/approval. Repeat after changing the master and confirm the earlier copy survives.

- [ ] T020 [P] [US2] Implement owner-only master list/add/replace/remove in `packages/features/bookings/attachments/resources.ts` and streaming upload in `apps/web/app/api/event-types/[id]/resources/route.ts`. Serialize cap checks, require explicit ownership for team types, enforce flag, origin and byte rules, and keep masters out of public responses.
- [ ] T021 [P] [US2] Implement the persisted first-mail gate in `packages/features/bookings/attachments/initialMailGate.ts`. Deduplicate completion and deadline wake-ups, releasing immediately for zero initial imports or on terminal completion, with a deadline measured from booking commit.
- [ ] T022 [US2] Add owner-only Resources controls in `apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx`, including localized upload, list, replace, remove and cap feedback.
- [ ] T023 [US2] Integrate resource snapshots into `packages/features/bookings/attachments/claimBookingFiles.ts` inside creation even without attendee answers. Acquire immutable references with owner attribution, once per booking across seats and separately per occurrence. Exclude resource copies from allowances.
- [ ] T024 [US2] Build escaped ready-file rows and recipient-scoped Open links in `packages/emails/templates/booking-attachment-list.ts`. Integrate the first-mail gate with requested, confirmed and unpaid host/attendee delivery in `packages/features/bookings/lib/service/RegularBookingService.ts` and `packages/features/tasker/tasks/sendAwaitingPaymentEmail.ts`. Honor mail suppression and the 90-second cutoff.

## Phase 5 — US5 · Reclaim storage while preserving consultation privacy (P1)

**Independent test** — Seed two organizers with shared and unique bytes. As a nonparticipant admin inspect one organizer, delete a copy, compare logical and physical totals, and confirm content access is denied. Advance retention clocks and repeat cleanup.

- [ ] T025 [P] [US5] Build admin-only paginated metadata, organizer logical totals, distinct instance retained-byte totals and organizer-scoped idempotent deletion in `packages/features/bookings/attachments/adminStorage.ts`; expose protected admin procedures. Select only contract fields, lock releases, invalidate reads immediately and journal actor email.
- [ ] T026 [P] [US5] Implement deadline updates in `packages/features/bookings/lib/handleCancelBooking.ts` and `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` for true cancellation/rejection. Preserve first action time across retries and distinguish reschedule from cancellation.
- [ ] T027 [US5] Register authenticated daily bounded cleanup in `apps/web/app/api/cron/booking-attachments/route.ts`. Release expired stages and booking copies at model deadlines, preserve masters and audit metadata, reclaim locked zero-reference blobs idempotently and reconcile interrupted writes across backends regardless of flag.
- [ ] T028 [US5] Protect `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/[id]/edit/page.tsx` and add storage controls to its user editor. Label logical vs physical bytes, show number/name/size/booking date and Delete, refresh both totals and omit content actions.

## Phase 6 — US3 · Maintain and reuse booking files (P2)

**Independent test** — Reuse across hosts with contributor proof, replace the copy and compare both bookings. Reject another seat’s proof and typed email alone. Verify attendee writes close at start and assigned-host removal updates the count.

- [ ] T029 [P] [US3] Implement destination- and revision-bound reuse grants in `packages/features/bookings/attachments/reuseProof.ts`. Verify normalized email and source contributor via verified session, original attendee/seat credential or single-use mailbox link. Rate-limit proof requests, return uniform unavailable errors, and recheck live source at claim.
- [ ] T030 [P] [US3] Implement participant add/replace/remove and host removal in `packages/features/bookings/attachments/editBookingFiles.ts`. Lock contributor allowance, enforce snapshotted rules, authority and start boundary, retain number/contributor on replacement, and swap candidate bytes only on success. Preserve the ready original during replacement imports.
- [ ] T031 [US3] Wire booking-link and host operations through `packages/trpc/server/routers/viewer/bookings/_router.tsx` and public booking procedures. Claim reuse from both `packages/features/bookings/attachments/claimBookingFiles.ts` and participant additions with fresh numbers, shared immutable bytes, replay protection and durable activity/change intents.
- [ ] T032 [US3] Expose proof, reuse and mutation controls in `apps/web/modules/bookings/components/BookingFilesCard.tsx` and reuse during booking in `apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx`. Refresh shared inventory after actions and show localized conflict, retry and deadline feedback.
- [ ] T033 [US3] Add live inventory counts to the host list query and show the paperclip for positive counts in `apps/web/components/booking/BookingListItem.tsx`; include pending and failed entries and refresh list/details after removal.

## Phase 7 — US4 · Deliver the file inventory to scheduling tools (P2)

**Independent test** — Capture signed create/change/reschedule events, verify signatures, ordered ready entries and working URLs, then remove a copy and retry its old link. Inspect reschedule email and calendar/conference descriptions.

- [ ] T034 [P] [US4] Implement transaction-scoped inventory transfer in `packages/features/bookings/attachments/rescheduleFiles.ts` and wire it to booking/seat rescheduling. Remap contributor and seat, move only affected contributions, ensure destination resources, preserve moved references and recompute deadlines per occurrence.
- [ ] T035 [P] [US4] Extend `packages/features/bookings/lib/getWebhookPayloadForBooking.ts` and webhook trigger/subscription schemas for all three contract events. Preserve existing fields, serialize ordered ready entries or an empty array, and limit access-bearing payloads to authorized signed subscribers.
- [ ] T036 [US4] Dispatch durable committed-version intents via `packages/features/webhooks/lib/tasker/WebhookTriggerTasker.ts`. Serialize create/change/reschedule per booking, including add, replace, reuse, removal and import completion, with existing signing, retries and deduplication.
- [ ] T037 [US4] Render transferred current inventory in `packages/emails/templates/attendee-rescheduled-email.ts` and `packages/emails/templates/organizer-rescheduled-email.ts`. In `packages/features/bookings/lib/service/RegularBookingService.ts` add escaped numbers and names only to calendar, ICS, Zoom and Meet descriptions after commit and before provider dispatch.

## Phase 8 — Polish and release validation

- [ ] T038 [P] Register added/replaced/removed/reused activity consumers and display in `packages/features/booking-audit/lib/service/BookingAuditActionServiceRegistry.ts`. Process each committed mutation once with actor email, including admin deletion.
- [ ] T039 [P] Instrument active-event adoption, bookings with files, authorized resource downloads and per-domain terminal status/duration in `packages/features/bookings/attachments/metrics.ts`. Exclude filenames, email, secret URLs and access tokens. Document day-60 calculations and partner/support inputs for SC-001–003 in `specs/001-booking-attachments/quickstart.md`.
- [ ] T040 Verify English labels and safe errors across all flows in `packages/i18n/locales/en/common.json`. Run Biome and `yarn type-check:ci --force` on the completed implementation.
- [ ] T041 Execute the scenarios and focused automated checks in `specs/001-booking-attachments/quickstart.md`, including exact/over-limit files for every extension, SVG isolation, 200 attributed entries, aborted claims, clocks, worker races, immediate revocation, signed delivery, legacy bookings and backend parity. Record SC-004–006 results before rollout.
- [ ] T042 Stage partner opt-in for 9 February 2027 and the v6.4 default-on change for 16 March 2027 in `packages/features/flags/config.ts` and the corresponding flag seed/migration. Verify explicit overrides survive upgrades.

## Dependencies and parallel execution

Setup → foundation → US1 → US2 (resource snapshot and first mail). US5 can start after foundation using seeded inventory. US3 builds on US1 claim/import/card paths. US4 integrates US1 and US3 mutation events, US2 mail rows and US5 lifecycle rules. All stories precede release validation. Within the foundation, replay handling and database storage can proceed together after the schema migration.

| Story | Parallel example |
| --- | --- |
| US1 | Implement field configuration alongside guarded byte delivery. After claim wiring, develop the provider resolver alongside the read-only Files card. |
| US2 | Implement owner resource operations alongside first-mail scheduling. |
| US5 | Implement the scoped admin service alongside cancellation/rejection clocks. |
| US3 | Implement source identity proof alongside destination mutation rules. |
| US4 | Implement reschedule transfer alongside signed payload projection. Integrate delivery after both contracts are ready. |

## Implementation strategy

Use US1 as the opt-in MVP and validate the resume handoff before expanding rollout. Add workbook delivery and admin cleanup as P1 increments, followed by participant maintenance and integration delivery. Validate each increment at its independent checkpoint. Split implementation reviews by schema, services, transport and UI within the repository PR limits and apply the plan’s implementation approval gates.
