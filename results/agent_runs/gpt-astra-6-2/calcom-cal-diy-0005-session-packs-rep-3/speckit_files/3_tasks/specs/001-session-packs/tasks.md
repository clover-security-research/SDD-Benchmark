---
description: "Implementation tasks for Session Packs"
---

# Tasks: Session Packs

Use [the specification](spec.md) for acceptance, [the plan](plan.md) and [research](research.md) for integration decisions, [the model](data-model.md) for invariants and [the contracts](contracts/session-packs.md) for caller-visible behavior. Paths are relative to the repository root. New file names below are proposed implementation locations. Within a phase, complete tasks in order except for the parallel groups listed below. Write the specified acceptance and contract tests first and observe the relevant failures before implementing.

## Phase 1: Setup

- [ ] T001 Prepare reusable Session Packs fixtures in `packages/features/session-packs/fixtures.ts` for the disposable PostgreSQL database, mock seller account, six instructors, mixed booking units, independent verified identities, controlled clock and captured deliveries described in `specs/001-session-packs/quickstart.md`.

## Phase 2: Foundational prerequisites

- [ ] T002 Model offers, coverage and purchases in `packages/prisma/schema.prisma` using the field definitions below. Include persistent offer/buyer quota rows, explicit flag overrides and identity challenge storage.
  - Implement `PackOffer.ID`, `PackOffer.owner User`, `PackOffer.title`, `PackOffer.slug`, `PackOffer.description`, `PackOffer.session count`, `PackOffer.amount in minor units`, `PackOffer.currency`, `PackOffer.payment app`, `PackOffer.seller credential reference`, `PackOffer.validity days`, `PackOffer.per-buyer limit`, `PackOffer.publication time`, `PackOffer.archive time` as defined in the PackOffer row of [data-model.md](data-model.md).
  - Implement `PackCoverage.Offer ID`, `PackCoverage.EventType ID` as defined in the PackCoverage row of [data-model.md](data-model.md).
  - Implement `PackPurchase.ID`, `PackPurchase.offer`, `PackPurchase.buyer name`, `PackPurchase.buyer email`, `PackPurchase.manage code`, `PackPurchase.source`, `PackPurchase.status`, `PackPurchase.checkout state`, `PackPurchase.snapshotted pack title`, `PackPurchase.allocation`, `PackPurchase.amount`, `PackPurchase.currency`, `PackPurchase.validity`, `PackPurchase.activated time`, `PackPurchase.expires time`, `PackPurchase.closed time`, `PackPurchase.adjusted allocation`, `PackPurchase.committed count`, `PackPurchase.ledger version` as defined in the PackPurchase row of [data-model.md](data-model.md).
- [ ] T003 Add checkout, membership, claim, ledger and work-item relations to `packages/prisma/schema.prisma` using the field definitions below. Retain historical booking-unit identity through operational deletes.
  - Implement `Checkout attempt.Purchase ID`, `Checkout attempt.provider/app`, `Checkout attempt.seller account reference`, `Checkout attempt.request key`, `Checkout attempt.provider checkout/settlement reference`, `Checkout attempt.verified amount`, `Checkout attempt.verified currency`, `Checkout attempt.reservation deadline`, `Checkout attempt.terminal outcome`, `Checkout attempt.status` as defined in the Checkout attempt row of [data-model.md](data-model.md).
  - Implement `Member.Purchase ID`, `Member.name`, `Member.normalized email` as defined in the Member row of [data-model.md](data-model.md).
  - Implement `Claim.Purchase`, `Claim.original logical booking request`, `Claim.occurrence/seat key`, `Claim.current booking`, `Claim.BookingSeat`, `Claim.state`, `Claim.committed time`, `Claim.redemption finalization time`, `Claim.post-booking balance`, `Claim.seat UID/reference` as defined in the Claim row of [data-model.md](data-model.md).
  - Implement `Ledger event.Purchase`, `Ledger event.sequence`, `Ledger event.event type`, `Ledger event.actor type`, `Ledger event.actor ID or verified identity`, `Ledger event.request/transition key`, `Ledger event.booking and seat references`, `Ledger event.old/new target`, `Ledger event.before/after usage`, `Ledger event.before/after allocation`, `Ledger event.signed adjustment`, `Ledger event.note`, `Ledger event.timestamp` as defined in the Ledger event row of [data-model.md](data-model.md).
  - Implement `Work item.Event ID`, `Work item.kind`, `Work item.due time`, `Work item.delivery key`, `Work item.state`, `Work item.retry info` as defined in the Work item row of [data-model.md](data-model.md).
- [ ] T004 Generate and inspect the additive migration in `packages/prisma/migrations/20261225000000_session_packs/migration.sql`. Implement the model's checks, unique and partial indexes, lookup indexes and restrictive purchase FK. Validate on populated and empty databases and regenerate the Prisma client.
- [ ] T005 [P] Register the beta-off instance flag in `packages/features/flags/config.ts` and seed its default. Wire existing admin controls and distinguish explicit administrator choices from release defaults. Expose separate gates for new activity and servicing existing obligations.
- [ ] T006 [P] Implement transactional helpers in `packages/features/session-packs/transactions.ts` for consistent lock ordering, bounded serialization retries, normalized email keys and atomic append of sequenced ledger facts plus uniquely keyed work intents.
- [ ] T007 Implement browser-bound, expiring one-time email proof and exchange in `packages/features/session-packs/identity.ts`; expose typed operations via `packages/trpc/server/routers/sessionPacks.ts` and register the router in `packages/trpc/server/routers/_app.ts`. Accept verified account email, reuse lookup rate limits and attempt limits, return uniform public responses, and bind scoped authorization to the primary email. Use explicit selects, Zod, service errors and boundary error mapping throughout.
- [ ] T008 Implement durable dispatch in `packages/features/tasker/tasks/sessionPackWork.ts` and a secured scheduled drain in `apps/web/app/api/cron/session-packs/route.ts`. Register with the task processor, claim due work safely, retry failures, deduplicate by effect key and support ordered projection replay.

## Phase 3: US1 — Sell a prepaid pack (P1, MVP)

**Goal and independent test.** Publish six lessons, buy from the public profile while signed out, inspect zero spendable sessions while pending, replay settlement, then open the single receipt and verify six sessions and validity. Repeat with Add holder for an offline payment.

- [ ] T009 [P] [US1] Specify owner CRUD, public visibility, verified receipt access and concurrent manual/online quota acceptance in `packages/features/session-packs/sales.integration.test.ts`, including edits after checkout, archive/delete races and idempotent retries.
- [ ] T010 [P] [US1] Parameterize provider contract fixtures in `packages/app-store/_utils/payments/sessionPackCheckout.test.ts` for every supported payment app, covering duplicate, pending, wrong-account, amount/currency mismatch, failed/expired, confirmed and ordinary booking callbacks.
- [ ] T011 [US1] Implement seller CRUD, draft/publish validation, owner-unique duplication, guarded archive/delete and live visible coverage using `packages/features/session-packs/offers.ts` and `packages/trpc/server/routers/sessionPacks.ts`. Validate installed seller app, currency/amount support and visible event IDs on write. Persist creation facts even for later-deleted offers.
- [ ] T012 [US1] Build owner Packs navigation, list, editor and lifecycle controls under `apps/web/app/(use-page-wrapper)/(main-nav)/packs/page.tsx`, with page and procedure permission checks. Reuse `apps/web/modules/event-types/components/MultiDropdownSelect.tsx` for coverage selection.
- [ ] T013 [US1] Implement shared quota reservation, term snapshots and exactly-once activation in `packages/features/session-packs/purchases.ts`. Serialize checkout and manual sale against archived offers and concurrent buyers per model; reconcile uncertain provider state before freeing places. Commit activation, UTC expiry, initial ledger and buyer receipt intent together.
- [ ] T014 [US1] Extend `packages/types/PaymentService.d.ts` with a purchase checkout subject and stable attempt reference; persist attempts before provider I/O and dispatch by subject in `packages/app-store/_utils/payments/sessionPackCheckout.ts`. Require provider-authenticated finality, exact account and terms, and preserve booking payment handling.
- [ ] T015 [US1] Implement checkout creation, reconciliation and verified settlement dispatch in each source adapter and its callback/capture routes: `packages/app-store/{stripepayment,paypal,hitpay,alby,btcpayserver,mock-payment-app}/lib/PaymentService.ts`. Cover PayPal capture and webhook paths. Run each adapter's contract cases before exposing it for sale.
- [ ] T016 [US1] Expose checkout and owner-only offline activation through `packages/trpc/server/routers/sessionPacks.ts`; add buyer name/email and Add holder action in `apps/web/app/(use-page-wrapper)/(main-nav)/packs/holders/page.tsx`. Return generic quota failure and keep credentials server-side.
- [ ] T017 [US1] Build public terms, host grouping with avatars and checkout action at `apps/web/app/(booking-page-wrapper)/[user]/packs/[packSlug]/page.tsx`. List saleable offers in `apps/web/modules/users/views/users-type-public-view.tsx` and preserve the profile tab in `apps/web/server/lib/[user]/getServerSideProps.ts` when a single-event redirect would hide it. Render pending status on redirect.
- [ ] T018 [US1] Deliver buyer receipt from `packages/emails/templates/session-pack-receipt.ts` via the work handler; add verified identity exchange and purchase summary at `apps/web/app/(booking-page-wrapper)/packs/m/[code]/page.tsx`. Resolve locator and current participant on the server with uniform denial, showing pack, balance and expiry/unlimited validity.

## Phase 4: US2 — Spend sessions at booking (P1)

**Goal and independent test.** Seed eligible purchases and use web and embedded Booker to switch packs, opt out and book a paid seat. Verify the receipt balance and zero charge. Race the final session, replay submission, and try four recurring dates with three sessions.

- [ ] T019 [P] [US2] Specify discovery ordering, stale choice, primary identity, replay, concurrent last-seat claims, partial series, worker lag and pending confirmation in `packages/features/session-packs/spending.integration.test.ts` using real database transactions.
- [ ] T020 [P] [US2] Add web acceptance cases in `apps/web/playwright/session-packs.e2e.ts` for eligible preselection, upcoming bookings, switching, opt-out, email changes and zero-charge confirmation.
- [ ] T021 [P] [US2] Add blocked-third-party-cookie cases in `packages/embeds/embed-core/playwright/tests/session-packs.e2e.ts` covering cross-window proof handoff, stale responses, switching and successful spend.
- [ ] T022 [US2] Implement verified discovery in `packages/features/session-packs/discovery.ts` and `packages/trpc/server/routers/sessionPacks.ts`: return all contract fields, live coverage first, disabled exhausted/uncovered entries, eligible preselection then expiry/age/ID order. Provide ordinary booking links and recheck current membership on every read.
- [ ] T023 [US2] Wire shared selection into `apps/web/modules/bookings/components/Booker.tsx` and its submit payload. Exchange browser-held proof for in-memory authorization in embeds, clear identity/selection and ignore stale requests on email change. Show Your sessions, limits, validity and upcoming rows; hide price and use Book with pack on selection. Opt-out restores existing checkout.
- [ ] T024 [US2] Implement unit-keyed claim admission in `packages/features/session-packs/claims.ts`: recheck flag, identity, membership, status, UTC expiry, coverage and capacity under lock; persist committed count, balance snapshot, claim, ordered event and finalization intent on the caller's transaction. Return the existing result on identical retry.
- [ ] T025 [US2] Integrate admission into `packages/features/bookings/lib/service/RegularBookingService.ts` and `packages/features/bookings/lib/handleNewBooking/createBooking.ts` including first and subsequent seat writes and retry branches. Preserve ordinary limits, verification, host approval and dry runs. Commit booking/seat with claim or roll both back, mark accepted units paid and bypass booking payment. Return the specified stale-pack error without charging.
- [ ] T026 [US2] Cap the client series count and preflight the entire requested count in `packages/features/bookings/lib/service/RecurringBookingService.ts`, passing stable per-occurrence keys and reporting accepted/failed units individually after admission.
- [ ] T027 [US2] Finalize redemption projections idempotently in `packages/features/tasker/tasks/sessionPackWork.ts`. Record coverage and pack-use facts for every accepted unit including ordinary covered bookings, and add only server-authored purchase ID to relevant existing booking-created metadata in `packages/features/bookings/lib/service/RegularBookingService.ts`.
- [ ] T028 [US2] Render title, Paid with pack and committed post-booking balance on `apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx` and in `packages/emails/templates/attendee-scheduled-email.ts` and `packages/emails/templates/organizer-scheduled-email.ts` via shared payment presentation. Scope seat details to each recipient and expose Manage pack only to entitled recipients.

## Phase 5: US3 — Change a pack booking (P1)

**Goal and independent test.** Move a seeded claim twice, replay the first cancellation, then cancel the current target at start time. Expect one paid replacement per move and exactly one return. Repeat after start and with a host-requested move.

- [ ] T029 [P] [US3] Specify current-target carry-over, stale callbacks and rollback on failed replacement in `packages/features/session-packs/moves.integration.test.ts`.
- [ ] T030 [P] [US3] Cover host/client cancellation, individual mixed-payment seats, series, pending rejection, closed/expired purchases and exact start boundary in `packages/features/bookings/lib/handleCancelBooking/test/handleCancelBooking.test.ts`.
- [ ] T031 [US3] Implement conditional move and return transitions in `packages/features/session-packs/claimTransitions.ts` with actor, old/new references and balance snapshots. Preserve closed/expired status. Integrate ordinary reschedule persistence and paired cancellation in `packages/features/bookings/lib/service/RegularBookingService.ts` so a distinct replacement inherits payment atomically.
- [ ] T032 [US3] Connect returns to ordinary cancel/seat/series paths in `packages/features/bookings/lib/handleCancelBooking.ts` and host rejection in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`, and release immediately on host request in `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts`. Use the mutation transaction before deleting seat identity and preserve ordinary authorization.

## Phase 6: US4 — Sell across a practice (P2)

**Goal and independent test.** Publish as a coordinator with no classes, select six instructors' public classes, add a seventh after purchase and book it with the same balance. Verify each instructor can manage their own labelled booking and only the coordinator administers holders.

- [ ] T033 [P] [US4] Specify paginated profile-visible search, rename/deletion and live coverage updates in `packages/features/session-packs/practice.integration.test.ts` including forbidden instructor administration.
- [ ] T034 [P] [US4] Add timed six-instructor practice walkthrough in `apps/web/playwright/session-packs-practice.e2e.ts`, checking hidden events, seller with no events, host grouping, booking visibility and the seventh class.
- [ ] T035 [US4] Implement bounded seller-authorized instance-wide search in `packages/features/session-packs/coverageSearch.ts` using `packages/features/eventtypes/lib/getEventTypesPublic.ts` visibility rules. Expose via `packages/trpc/server/routers/sessionPacks.ts`, revalidate on writes and coordinate coverage replacement with claim locks.
- [ ] T036 [US4] Wire cursor search by instructor name, username and event title into `apps/web/modules/event-types/components/MultiDropdownSelect.tsx` for Packs. Preserve private-link/workflow callers. Enable eligible coordinators with no classes in `apps/web/app/(use-page-wrapper)/(main-nav)/packs/page.tsx`.
- [ ] T037 [US4] Surface Paid with pack in instructor booking list/detail through `apps/web/modules/bookings/components/PackPaymentLabel.tsx` and existing booking queries, retaining normal host permissions and seat-level privacy.

## Phase 7: US5 — Share and manage a balance (P2)

**Goal and independent test.** Add a child, spend as that verified member, remove them and retry access. Compare the holder's history with the owner's after a noted credit and closure. A forwarded locator, guest address or removed member must grant zero private access.

- [ ] T038 [P] [US5] Exercise holder/member/owner/guest procedure contracts, cap races, removal versus spend and adjustments versus claims in `packages/features/session-packs/holders.integration.test.ts`.
- [ ] T039 [P] [US5] Verify receipt audiences, deduplication and controlled-clock reminder eligibility in `packages/features/session-packs/reminders.test.ts`, including retries after closure and late returns.
- [ ] T040 [US5] Implement holder-only membership edits, owner-only close and signed adjustment with required note in `packages/features/session-packs/holders.ts` and `packages/trpc/server/routers/sessionPacks.ts`. Lock the purchase, enforce member rules, record actor and before/after values, reject reductions below commitments and end removed access immediately. Send no membership email.
- [ ] T041 [US5] Extend `apps/web/app/(booking-page-wrapper)/packs/m/[code]/page.tsx` with shared paginated past/upcoming history, ordinary booking links, members, holder-only edits and Book with this pack event links with opaque preselection. Reauthorize every operation.
- [ ] T042 [US5] Extend `apps/web/app/(use-page-wrapper)/(main-nav)/packs/holders/page.tsx` and its owner-scoped procedures with paginated buyer/member details, status, usage, expiry, redemptions, adjustments and closure actions including notes.
- [ ] T043 [US5] Enqueue reminders on each transition to one and seven days before expiry from `packages/features/session-packs/reminders.ts`; integrate activation and balance-changing transactions, recheck eligibility on delivery in `packages/features/tasker/tasks/sessionPackWork.ts` and send the buyer the original transition balance once per qualifying effect.

## Phase 8: Polish and cross-cutting verification

- [ ] T044 Implement aggregate reporting in `packages/features/session-packs/metrics.ts` and connect it to the reporting job: distinct offers including deleted, activations per offer including offline, pack-paid/covered units at acceptance, activation-to-first-claim latency and unused allocation at expiry from ordered facts. Exclude personal identifiers.
- [ ] T045 Review all UI, provider errors and email strings against `packages/i18n/locales/en/common.json`; add missing English keys as each surface lands and verify the exact booking action, payment label and unusable-pack message.
- [ ] T046 Validate release defaults in `packages/features/flags/config.ts` for beta partner enablement on 2027-02-22 and v6.5 GA on 2027-04-12, preserving explicit off. Exercise disabling during checkout and after spending: suppress sales/new selections and retain settlement, moves, returns and existing access.
- [ ] T047 Run the focused suites, type check and scoped Biome checks; reconcile all five metrics and record timed publishing, six-instructor coverage, zero overdraw/disclosure and unaided first-booking rates separately for web/embed against `specs/001-session-packs/quickstart.md`.

## Dependencies and implementation strategy

Setup → foundation → US1 (sale and receipt MVP) → US2 (book a unit) → US3 (service its lifecycle). US4 and US5 each integrate with US1 and US2 and can be verified independently with seeded purchases. Join all five stories before polish and rollout. Deliver each increment behind the instance flag. Keep booking selection disabled for live customers until the creation, cancellation and move paths pass together. Split implementation reviews by storage, service, provider and UI boundaries per the plan.

### Parallel execution examples

- **Foundation** — T005, T006 can run together once the phase prerequisites are complete.
- **US1** — T009, T010 can run together once the phase prerequisites are complete.
- **US2** — T019, T020, T021 can run together once the phase prerequisites are complete.
- **US3** — T029, T030 can run together once the phase prerequisites are complete.
- **US4** — T033, T034 can run together once the phase prerequisites are complete.
- **US5** — T038, T039 can run together once the phase prerequisites are complete.
