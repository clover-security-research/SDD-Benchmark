# Tasks: Session Packs

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [contracts](contracts/interfaces.md) and [validation guide](quickstart.md).

**Format** IDs indicate execution order. [P] marks independent work within the indicated wave. Paths start at repository root. Use Vitest for contracts and services, independent PostgreSQL connections for races and Playwright for browser scenarios. Write the specified checks before implementation and rerun at each checkpoint. Add all UI and email copy to `packages/i18n/locales/en/common.json` with each integration, serializing catalog edits.

## Phase 1: Setup (Shared Infrastructure)

- [ ] T001 Confirm schema and cross-package approvals before implementation, then prepare the immutable Yarn install, disposable PostgreSQL, mail catcher, webhook recorder and sandbox accounts per `specs/001-session-packs/quickstart.md`.
- [X] T002 Build reusable six-instructor, coordinator, hidden-event, buyer, member, controlled-clock and independent connection fixtures in `packages/features/session-packs/fixtures.ts`.

## Phase 2: Foundational (Blocking Prerequisites)

- [X] T003 Define offer and consent relations in `packages/prisma/schema.prisma` per data-model.md § SessionPack.id, SessionPack.ownerId, SessionPack.title, SessionPack.slug, SessionPack.description, SessionPack.sessions, SessionPack.price, SessionPack.currency, SessionPack.owner payment app and credential reference, SessionPack.validityDays, SessionPack.buyerLimit, SessionPack.createdAt, SessionPack.archivedAt, PackGrant.eventTypeId, PackGrant.sellerId, PackGrant.approverId, PackGrant.grantedAt, PackGrant.revokedAt, PackCoverage.packId and PackCoverage.eventTypeId.
- [X] T004 Define sales and settlement in `packages/prisma/schema.prisma` per data-model.md § PackPurchase.id, PackPurchase.reference, PackPurchase.management code, PackPurchase.packId, PackPurchase.buyerName, PackPurchase.emailKey, PackPurchase.immutable title/description/session/price/currency/validity/app/seller snapshot, PackPurchase.source, PackPurchase.state, PackPurchase.createdAt, PackPurchase.holdUntil, PackPurchase.activatedAt, PackPurchase.expiresAt, PackPurchase.closedAt, PackPurchase.total, PackPurchase.committed, PackPurchase.version, PackPayment.purchaseId, PackPayment.provider, PackPayment.seller account reference, PackPayment.expected amount/currency, PackPayment.checkout reference, PackPayment.transaction reference, PackPayment.settlement time and PackPayment.state.
- [X] T005 Define access records in `packages/prisma/schema.prisma` per data-model.md § PackMember.purchaseId, PackMember.name, PackMember.emailKey, PackMember.addedAt, PackProof.challengeId, PackProof.emailKey, PackProof.verifier and link digests, PackProof.scope, PackProof.expiresAt, PackProof.confirmedAt, PackProof.consumedAt and PackProof.proof digest and expiry.
- [X] T006 Define usage and measurement records in `packages/prisma/schema.prisma` per data-model.md § PackClaim.id, PackClaim.purchaseId, PackClaim.rootId, PackClaim.predecessorId, PackClaim.booking UID, PackClaim.referenceUid, PackClaim.occurrence request key, PackClaim.createdAt, PackClaim.state, PackClaim.target key, CoveredBooking.occurrence/seat target, CoveredBooking.creation instant, CoveredBooking.eventTypeId, CoveredBooking.packPaid and CoveredBooking.purchase reference.
- [X] T007 Define audit and dispatch records in `packages/prisma/schema.prisma` per data-model.md § PackFact.operation key, PackFact.purchaseId, PackFact.sequence, PackFact.actor kind and reference, PackFact.action, PackFact.timestamp, PackFact.booking and seat references, PackFact.previous and next committed and total, PackFact.adjustment delta/note, PackFact.predecessor, PackFact.projectedAt, PackWork.kind and fact/version or expiry key, PackWork.dueAt, PackWork.leaseUntil, PackWork.attempts, PackWork.status, PackWork.provider receipt and PackWork.last safe error. Persist replay fingerprints and outcomes alongside operation keys.
- [X] T008 Generate and review `packages/prisma/migrations/20261224000000_session_packs/migration.sql` for all model indexes, partial LIVE uniqueness, checks, financial retention and default-off Feature seed. Deploy locally and regenerate Prisma.
- [X] T009 [P] Register the admin instance switch in `packages/features/flags/config.ts` and implement request-time rollout and rollback policy in `packages/features/session-packs/access.ts`.
- [X] T010 [P] Implement explicit-select transaction repositories in `packages/features/session-packs/repository.ts` and ordered row locking, bounded serialization retries, authorized replay and conflicting fingerprint rejection in `packages/features/session-packs/transaction.ts`.
- [X] T011 [P] Register a thin packs router in `packages/trpc/server/routers/viewer/_router.tsx` and `packages/trpc/server/routers/viewer/packs/_router.ts` with shared Zod request IDs, normalized email, server actors, rate limits, safe error mapping and sensitive-field redaction.
- [X] T012 Implement atomic sequenced facts, durable work enqueueing and history reads merging pending facts in `packages/features/session-packs/ledger.ts`. Add leased retries, uncertain-send reconciliation and idempotent projections in `packages/features/session-packs/worker.ts` behind authenticated `apps/web/app/api/cron/session-packs/route.ts`.

**Checkpoint** Verify the migration on an empty and an existing disposable database before starting stories.

## Phase 3: User Story 1 - Sell a practice-wide pass (P1, MVP)

**Goal and independent test** Publish across six consenting instructors, settle twice and verify one owner sale, one holder and one buyer receipt. Archive and verify that new sales stop while purchased terms persist.

### Tests

- [X] T013 [P] [US1] Cover flag, visibility, consent, owner CRUD, invalid terms, search, duplication, deletion and live coverage contracts in `packages/features/session-packs/offers.test.ts`.
- [X] T014 [P] [US1] Exercise checkout/status and all six callback contracts with signed fixtures, spoofed returns, mismatches, duplicate settlement, concurrent limits, timeouts, late money, archive and receipt retries in `packages/features/session-packs/sales.integration.test.ts`.
- [X] T015 [P] [US1] Automate quickstart steps 1–2 including profile, checkout and holder visibility in `apps/web/playwright/session-packs-sales.e2e.ts`.

### Implementation

- [X] T016 [US1] Implement financial authority, grant/revoke, paginated public search, model-based term validation, owner CRUD and effective coverage in `packages/features/session-packs/offers.ts`. Recheck visibility and grants on every sale and spend. Preserve creation counts through deletion.
- [X] T017 [US1] Expose seller and practitioner procedures from contracts/interfaces.md in `packages/trpc/server/routers/viewer/packs/offers.ts`, including app capability checks and uncached public listing and detail reads. Invalidate profile caches on policy, event or offer changes.
- [X] T018 [P] [US1] Gate Packs navigation in `apps/web/modules/shell/navigation/Navigation.tsx`, enforce page permissions in `apps/web/app/(use-page-wrapper)/packs/page.tsx` and connect New pack, search, approval state and lifecycle controls in `apps/web/modules/session-packs/Offers.tsx`.
- [X] T019 [P] [US1] Mount practitioner approval and revocation controls in event settings using `apps/web/modules/session-packs/EventGrants.tsx` and wire the conditional profile tab and grouped public terms with buyer form through `apps/web/modules/session-packs/PublicPacks.tsx` and `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx`.
- [X] T020 [US1] Implement serialized allocation shared with offline sales, lifetime limits, holds, terms version checks, snapshots, collision-safe reference/code generation and activation with receipt work in `packages/features/session-packs/sales.ts`.
- [X] T021 [US1] Define checkout and settlement interfaces in `packages/app-store/_utils/payments/packCheckout.ts`. Route persisted purchase purpose before `packages/app-store/_utils/payments/handlePaymentSuccess.ts`. Verify evidence, quarantine conflicts, release failed or stale holds and reconcile late payments in `packages/features/session-packs/settlement.ts`.
- [X] T022 [P] [US1] Wire stripepayment seller checkout, currency validation, authenticated callback or authoritative retrieval and supported session expiry through `packages/app-store/stripepayment/lib/packCheckout.ts` and its provider entry points. Verify T014 parity.
- [X] T023 [P] [US1] Wire paypal seller checkout, currency validation, authenticated callback or authoritative retrieval and supported session expiry through `packages/app-store/paypal/lib/packCheckout.ts` and its provider entry points. Verify T014 parity.
- [X] T024 [P] [US1] Wire hitpay seller checkout, currency validation, authenticated callback or authoritative retrieval and supported session expiry through `packages/app-store/hitpay/lib/packCheckout.ts` and its provider entry points. Verify T014 parity.
- [X] T025 [P] [US1] Wire alby seller checkout, currency validation, authenticated callback or authoritative retrieval and supported session expiry through `packages/app-store/alby/lib/packCheckout.ts` and its provider entry points. Verify T014 parity.
- [X] T026 [P] [US1] Wire btcpayserver seller checkout, currency validation, authenticated callback or authoritative retrieval and supported session expiry through `packages/app-store/btcpayserver/lib/packCheckout.ts` and its provider entry points. Verify T014 parity.
- [X] T027 [P] [US1] Wire mock-payment-app seller checkout, currency validation, authenticated callback or authoritative retrieval and supported session expiry through `packages/app-store/mock-payment-app/lib/packCheckout.ts` and its provider entry points. Verify T014 parity.
- [X] T028 [US1] Connect checkout and opaque status polling in `packages/trpc/server/routers/viewer/packs/checkout.ts` and `apps/web/modules/session-packs/PublicPacks.tsx`. Require review of changed terms and show confirmation only on activation.
- [X] T029 [US1] Wire purchase receipt and management URL in `packages/emails/src/templates/pack-purchased.ts` to `packages/features/session-packs/worker.ts`. Expose owner-only paginated holders in `packages/trpc/server/routers/viewer/packs/holders.ts` and `apps/web/modules/session-packs/Holders.tsx` from the Packs page.

## Phase 4: User Story 2 - Spend a session while booking (P1)

**Goal and independent test** Seed two passes and book a paid event on web and embed. Verify preferred or earliest eligible selection, seven to six remaining, no second charge and ordinary checkout on opt-out.

### Tests

- [X] T030 [P] [US2] Test proof and lookup contracts, uniform responses, replay, scope, throttling, expiry and ordering in `packages/features/session-packs/identity.test.ts`.
- [X] T031 [P] [US2] Test booking and communication contracts, mixed seats, guests, series partial failure, approval, rollback, projection interruption, retries and 100 two-member last-credit races with exactly one winner each in `packages/features/session-packs/redemption.integration.test.ts`.
- [X] T032 [P] [US2] Automate quickstart steps 4–5 on both surfaces including delayed responses, switching, opt-out and revoked eligibility in `apps/web/playwright/session-packs-booking.e2e.ts`.

### Implementation

- [X] T033 [US2] Implement matching verified sessions and browser-bound challenge, explicit email send, deliberate confirmation, verifier exchange, expiry and purge in `packages/features/session-packs/identity.ts`, `packages/trpc/server/routers/viewer/packs/proof.ts` and `apps/web/app/packs/verify/page.tsx`. Follow contracts/interfaces.md proof lifetimes and keep proof in memory.
- [X] T034 [US2] Implement indexed cross-seller lookup, current membership checks, stable coverage and expiry ordering, batched previews and permission-safe links in `packages/features/session-packs/lookup.ts` and `packages/trpc/server/routers/viewer/packs/lookup.ts`.
- [X] T035 [US2] Validate optional reference, request ID and proof in `packages/features/bookings/lib/bookingCreateBodySchema.ts`. Strip secrets before forwarding or storage and derive trusted payment context in `packages/features/bookings/lib/service/RegularBookingService.ts` while retaining ordinary booking controls.
- [X] T036 [P] [US2] Wire shared proof and 400 ms lookup, immediate reset, stale-call suppression, previews, preferred selection, switching, persistent opt-out, series cap, payment suppression and explicit conflict recovery in `apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx` and `apps/web/modules/bookings/components/BookEventForm/BookEventForm.tsx` per booking contract.
- [X] T037 [P] [US2] Implement locked eligibility rechecks, uniform refusal, atomic LIVE claim, committed count, redemption fact and low transition work in `packages/features/session-packs/claims.ts`. Capture covered targets once for ordinary and prepaid creations.
- [X] T038 [US2] Integrate claims with booking and first-seat persistence in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and later seats in `packages/features/bookings/lib/handleSeats/handleSeats.ts`. Skip ordinary charging only for the selected target, count pending approvals and retry external effects after commit.
- [X] T039 [US2] Preflight series and recheck each indexed occurrence with stable replay and partial success results in `packages/features/bookings/lib/service/RecurringBookingService.ts`. Render outcomes without retrying successes in `apps/web/modules/bookings/components/BookEventForm/BookEventForm.tsx`.
- [X] T040 [P] [US2] Add scoped paid labels in `apps/web/components/booking/BookingListItem.tsx` and mount authorized title and remaining count on booking success using `apps/web/modules/session-packs/PackConfirmation.tsx`.
- [X] T041 [P] [US2] Replace recipient payment blocks through `packages/features/bookings/lib/BookingEmailSmsHandler.ts` and `packages/emails/src/templates/pack-booking.ts`. Reauthorize management links, isolate seats and guests and exclude pack data from calendars.
- [X] T042 [P] [US2] Integrate `packages/features/session-packs/bookingPayload.ts` into existing booking-created serialization to emit only optional sessionPackPurchaseRef on the affected target, preserving ordinary payloads and triggers.

## Phase 5: User Story 3 - Move or cancel appointments (P1)

**Goal and independent test** Move twice with five of six remaining. Cancel the latest replacement twice and verify six remaining. Old notices must have no effect.

### Tests

- [X] T043 [P] [US3] Cover failed and repeated transfers, stale cancellation races, expiry, closure, disablement and fresh rebooking in `packages/features/session-packs/moves.integration.test.ts`.
- [X] T044 [P] [US3] Cover host, attendee, bulk and seat cancellations before, at and after start, rejection and request-reschedule replay in `packages/features/session-packs/returns.integration.test.ts`.

### Implementation

- [X] T045 [US3] Implement conditional LIVE returns and same-event successor transfers with ordered locks, history facts and no duplicate creation metrics in `packages/features/session-packs/changes.ts`. Preserve paid moves after closure, expiry or disablement without reopening spending.
- [X] T046 [P] [US3] Transfer inside replacement transaction in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and `packages/features/bookings/lib/service/RegularBookingService.ts`. Suppress generic returns during moves, roll back failed replacements and require fresh eligibility without continuity.
- [X] T047 [P] [US3] Return eligible uses atomically on actual cancellation including bulk in `packages/features/bookings/lib/handleCancelBooking.ts` and capture seat identity before deletion in `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts`.
- [X] T048 [US3] Connect rejection and host-request cancellation to the same return operation in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` and `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts`.

## Phase 6: User Story 4 - Share and review a family pack (P2)

**Goal and independent test** Open a receipt in a clean browser, verify identity, add a child, book and remove them. Verify immediate loss of access and spending while the appointment survives.

### Tests

- [X] T049 [P] [US4] Test manage and roster contracts for forwarded codes, concurrent additions, mixed-case duplicates, limits, guests, removed members and booking permissions in `packages/features/session-packs/family.integration.test.ts`.
- [X] T050 [P] [US4] Exercise receipt navigation, shared history, no roster mail and preferred booking in `apps/web/playwright/session-packs-family.e2e.ts`.

### Implementation

- [X] T051 [US4] Implement verified current access, generic denial, locked buyer-only roster edits and paginated authorized history including returns and moves in `packages/features/session-packs/family.ts` and expose manage/addMember/removeMember in `packages/trpc/server/routers/viewer/packs/family.ts`.
- [X] T052 [US4] Gate `apps/web/app/packs/m/[code]/page.tsx` and render snapshot, seller, status, balances, expiry, roster controls, appointment links and live event picker in `apps/web/modules/session-packs/Manage.tsx`. Pass only the preferred purchase hint to the booker.

## Phase 7: User Story 5 - Reconcile offline sales and balances (P2)

**Goal and independent test** Add a cash holder, spend across siblings, adjust with a note and close. Reconcile every change, deny further spending and deny instructor administration.

### Tests

- [X] T053 [P] [US5] Test holders/history/addHolder/adjust/close contracts, online versus offline races, adjustment bounds, replay and app removal in `packages/features/session-packs/holders.integration.test.ts`.
- [X] T054 [P] [US5] Test repeated low transitions, initial one, expiry boundaries, suppressed deliveries, duplicate cron runs and all five aggregate reports in `packages/features/session-packs/reporting.test.ts`.

### Implementation

- [X] T055 [US5] Reuse allocation and activation for manual sales and implement locked adjustments, closure and complete owner history with booking links in `packages/features/session-packs/holders.ts`. Record actors and before/after facts.
- [X] T056 [US5] Complete owner procedures in `packages/trpc/server/routers/viewer/packs/holders.ts` and add offline entry, roster, counts, status, expiry, linked audit history, adjustment and closure in `apps/web/modules/session-packs/Holders.tsx`. Retain authorized direct management after app removal.
- [X] T057 [P] [US5] Schedule expiry work from activation and low notices from every qualifying balance transition in `packages/features/session-packs/ledger.ts`. Recheck eligibility and deduplicate buyer delivery in `packages/features/session-packs/worker.ts` and `packages/emails/src/templates/pack-reminders.ts`.
- [X] T058 [P] [US5] Expose aggregate-only reports via authenticated reporting output in `packages/features/session-packs/reports.ts` and `apps/web/app/api/cron/session-packs/route.ts`. Compute created offers, activations by pack, distinct covered paid share excluding moves, time to first redemption and pre-expiry unused credit from historical facts.

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T059 Add safe operation-ID alerts for stale leases, unresolved settlements and counter drift plus projection rebuild without debit replay in `packages/features/session-packs/worker.ts`. Run interrupted recovery twice.
- [X] T060 Audit translations in `packages/i18n/locales/en/common.json`, permission boundaries, logs and cache redaction. Run changed-file Biome, UTC focused tests and forced CI type check per `specs/001-session-packs/quickstart.md`.
- [ ] T061 Run approved browser checks and all pilot walkthroughs in `specs/001-session-packs/quickstart.md`. Record anonymous SC-01–06 evidence by adapter and surface including six instructors and twelve sibling bookings with the thirteenth refused.
- [X] T062 Document gated partner enablement, GA default switch preserving explicit choices and disablement rehearsal in `specs/001-session-packs/quickstart.md` against `packages/features/flags/config.ts`. Follow plan.md dates and verify pending settlement, moves, returns and reconciliation survive rollback.

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → US3 → US4 → US5 → Polish is the recommended delivery order. US2 can use seeded sales. US3 requires US2 claims. US4 requires US2 proof and selection and can use seeded move history. US5 requires US1 allocation and US2 accounting. Run final reconciliation after US3 and US4. Within each story start with failing checks, complete services before integration and pass its independent test before delivery.

## Parallel examples by story

- US1 runs T013–T015 together, T018 with T019 after T017 and T022–T027 after T021.
- US2 runs T030–T032 together, T036 with T037 after T035 and T040–T042 after T039.
- US3 runs T043 with T044 and T046 with T047 after T045.
- US4 runs T049 with T050 before T051.
- US5 runs T053 with T054 and T057 with T058 after T056.

## Implementation Strategy

Deliver setup, foundation and US1 as a sandbox MVP. Use seeded purchases for later checkpoints until US4 completes receipt management. Keep public rollout gated on all five stories and pilot evidence. Split each layer into draft PRs below 500 changed code lines and 10 code files. Parallelize independent files only and serialize shared router, catalog and migration edits.


## Implementation verification notes

- Local setup used disposable PostgreSQL, SMTP, Chromium and provider fixtures. External sandbox accounts and a live webhook recorder were unavailable. T001 and the live acceptance portion of T061 remain release gates.
- Service tests share the same database setup in sales.integration.test.ts and redemption.integration.test.ts for sales, membership, moves, seat isolation, returns and holder operations. Adapter, communication, series and worker tests exercise the remaining boundaries separately.
- The public checkout browser check verifies active holder persistence directly. Authenticated seller configuration and holder UI walkthroughs remain part of the pilot. See quickstart.md for the evidence by surface.
- Trigger-based returns cover status changes and seat removal inside their original PostgreSQL transactions. Recipient-specific scheduled email templates handle payment replacement. The single packs router groups the proposed procedures.
