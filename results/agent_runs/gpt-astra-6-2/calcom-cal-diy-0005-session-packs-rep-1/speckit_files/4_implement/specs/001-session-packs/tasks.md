---
description: "Implementation tasks for Session Packs"
---

# Tasks: Session Packs

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/interfaces.md) and [validation guide](quickstart.md).

Paths are repository-relative and include proposed new files. Implement the interface contracts with Zod, server-derived identities, selective Prisma reads and uncached private responses. Add every new UI string to `packages/i18n/locales/en/common.json` in its owning slice. Coordinate edits to that shared catalog when working in parallel. For story checks, establish the failing case before wiring the implementation.

## Phase 1 — Setup

- [X] T001 Prepare reusable coordinator, six public instructors, hidden class, buyer/member and controllable clock fixtures in `packages/features/session-packs/testing/fixtures.ts` using the existing mock payment app and disposable PostgreSQL setup from `specs/001-session-packs/quickstart.md`.

## Phase 2 — Foundation

Complete the shared persistence, access and delivery primitives before starting a story. Field citations below use the record and field descriptions in the data-model table.

- [X] T002 Model offers and owner relations in `packages/prisma/schema.prisma` following [data-model.md](data-model.md) — `Pack.ID`, `Pack.owner User ID`, `Pack.title`, `Pack.description`, `Pack.slug`, `Pack.sessions`, `Pack.price`, `Pack.currency`, `Pack.seller payment app`, `Pack.credential reference`, `Pack.validity`, `Pack.buyer limit`, `Pack.state`, `Pack.timestamps`.
- [X] T003 Model indexed event coverage in `packages/prisma/schema.prisma` following [data-model.md](data-model.md) — `Coverage.pack ID`, `Coverage.EventType ID`.
- [X] T004 Model immutable purchased terms, entitlement and private locator in `packages/prisma/schema.prisma` following [data-model.md](data-model.md) — `Purchase.ID`, `Purchase.pack ID`, `Purchase.buyer name`, `Purchase.normalized email`, `Purchase.terms snapshot`, `Purchase.title`, `Purchase.quantity`, `Purchase.validity`, `Purchase.currency`, `Purchase.price`, `Purchase.seller account`, `Purchase.sale method`, `Purchase.status`, `Purchase.activation instant`, `Purchase.expiry instant`, `Purchase.closure instant`, `Purchase.net session adjustments`, `Purchase.used`, `Purchase.reserved`, `Purchase.management code digest`, `Purchase.encrypted recoverable copy`.
- [X] T005 Model checkout attempts and the persistent pack/buyer quota key in `packages/prisma/schema.prisma` following [data-model.md](data-model.md) — `Checkout attempt.Purchase`, `Checkout attempt.stable request ID`, `Checkout attempt.provider/account`, `Checkout attempt.merchant reference`, `Checkout attempt.provider transaction reference`, `Checkout attempt.settlement state`, `Checkout attempt.timestamps`.
- [X] T006 Model named members in `packages/prisma/schema.prisma` following [data-model.md](data-model.md) — `Member.Purchase`, `Member.normalized email`, `Member.name`, `Member.added timestamp`.
- [X] T007 Model idempotent requests and durable per-unit claims, including successor uniqueness in `packages/prisma/schema.prisma` following [data-model.md](data-model.md) — `Funding request and claim.Principal`, `Funding request and claim.client submission key`, `Funding request and claim.request fingerprint`, `Funding request and claim.outcome`, `Funding request and claim.ordinal`, `Funding request and claim.purchase`, `Funding request and claim.state`, `Funding request and claim.timestamps`, `Funding request and claim.booking ID/UID`, `Funding request and claim.seat UID`, `Funding request and claim.event/host/time snapshots`, `Funding request and claim.predecessor claim`.
- [X] T008 Model append-only history in `packages/prisma/schema.prisma` following [data-model.md](data-model.md) — `Audit.operation ID`, `Audit.purchase`, `Audit.action`, `Audit.actor or system identity`, `Audit.booking`, `Audit.seat`, `Audit.before/after used`, `Audit.before/after capacity`, `Audit.note`, `Audit.timestamp`.
- [X] T009 Model transactional notification intents in `packages/prisma/schema.prisma` following [data-model.md](data-model.md) — `Delivery/outbox.event key`, `Delivery/outbox.recipient/purpose`, `Delivery/outbox.purchase/claim reference`, `Delivery/outbox.balance snapshot`, `Delivery/outbox.due time`, `Delivery/outbox.attempt state`.
- [X] T010 Model email verification challenges in `packages/prisma/schema.prisma` following [data-model.md](data-model.md) — `Email proof.digest`, `Email proof.verified normalized email`, `Email proof.purpose`, `Email proof.initiating challenge`, `Email proof.expiry`.
- [X] T011 Generate and inspect `packages/prisma/migrations/20261224000000_session_packs/migration.sql`, enforce the model’s composite uniqueness, indexes, referential and balance checks, deploy against existing bookings without backfill and regenerate Prisma types.
- [X] T012 [P] Wire the instance switch into Settings → Admin → Features via `packages/features/flags/config.ts` and resolve rollout defaults in `packages/features/session-packs/rollout.ts` (beta off, partner list on 2027-02-22, GA on 2027-04-12, explicit admin choice wins). Expose policy for gating new sales, discovery and funding while servicing existing obligations.
- [X] T013 [P] Implement transaction-scoped reads, pack-before-purchase locks, operation-key serialization retries and atomic audit/outbox writes in `packages/features/session-packs/repositories/PackRepository.ts`. Keep policy decisions in services.
- [X] T014 [P] Build rate-limited uniform email challenge issuance and atomic exchange in `packages/features/session-packs/EmailProofService.ts` and `packages/trpc/server/routers/public/packIdentity.ts`. Reuse matching verified sessions, bind embed exchange to first-party window, origin and initiating client, and authorize live buyer/member rights on every private request.
- [ ] T015 Connect the outbox dispatcher in `packages/features/session-packs/PackDeliveryService.ts` to `apps/web/app/api/tasks/cron/route.ts` with stable transport idempotency keys and retryable intent processing. Exclude credentials, codes, addresses and private URLs from telemetry.

## Phase 3 — US1 · Sell a practice-wide pass (P1, MVP)

**Independent check** — Publish from a coordinator with no events, find all six visible instructors on the profile, purchase ten sessions, return early and replay settlement. Expect one active purchase and one management email.

- [ ] T016 [P] [US1] Cover offer permissions, picker visibility, publication and scoped receipt responses in `packages/features/session-packs/offers.test.ts`.
- [ ] T017 [P] [US1] Cover quota races on separate PostgreSQL connections, early return, replay, abandonment and archive/settlement ordering in `packages/features/session-packs/purchase.integration-test.ts`.
- [ ] T018 [US1] Implement seller offer CRUD, fresh-slug draft duplication, guarded deletion, live public-event search and serialized coverage edits in `packages/features/session-packs/OfferService.ts`. Validate commercial terms against data-model.md and seller-owned installed app. Expose protected procedures via `packages/trpc/server/routers/viewer/packs.ts` and register in `packages/trpc/server/routers/viewer/_router.tsx`.
- [ ] T019 [US1] Create gated Packs navigation and `apps/web/app/(use-page-wrapper)/packs/page.tsx` editor with page permissions, publication controls and workflow-style multi-select searchable by host name, username and event title.
- [ ] T020 [US1] Implement sale orchestration in `packages/features/session-packs/PurchaseService.ts`: normalize email, snapshot terms, reserve quota with a stable checkout key, reconcile payable attempts before releasing slots, stop unpaid sales on archive and honor pre-archive settlement. Atomically activate, audit and enqueue buyer confirmation once on verified seller, amount, currency and final settlement.
- [ ] T021 [US1] Extend `packages/types/PaymentService.d.ts` and `packages/app-store/mock-payment-app/lib/PaymentService.ts` with standalone pack checkout, cancellation and reconciliation using stable references and no booking payment.
- [ ] T022 [P] [US1] Implement seller-scoped checkout, archive cancellation and authoritative reconciliation in `packages/app-store/stripepayment/lib/PaymentService.ts`; dispatch authenticated stripepayment callbacks by persisted purpose before booking handling and validate replay with provider fixtures or sandbox.
- [ ] T023 [P] [US1] Implement seller-scoped checkout, archive cancellation and authoritative reconciliation in `packages/app-store/paypal/lib/PaymentService.ts`; dispatch authenticated paypal callbacks by persisted purpose before booking handling and validate replay with provider fixtures or sandbox.
- [ ] T024 [P] [US1] Implement seller-scoped checkout, archive cancellation and authoritative reconciliation in `packages/app-store/btcpayserver/lib/PaymentService.ts`; dispatch authenticated btcpayserver callbacks by persisted purpose before booking handling and validate replay with provider fixtures or sandbox.
- [ ] T025 [P] [US1] Implement seller-scoped checkout, archive cancellation and authoritative reconciliation in `packages/app-store/alby/lib/PaymentService.ts`; dispatch authenticated alby callbacks by persisted purpose before booking handling and validate replay with provider fixtures or sandbox.
- [ ] T026 [P] [US1] Implement seller-scoped checkout, archive cancellation and authoritative reconciliation in `packages/app-store/hitpay/lib/PaymentService.ts`; dispatch authenticated hitpay callbacks by persisted purpose before booking handling and validate replay with provider fixtures or sandbox.
- [ ] T027 [US1] Expose public listing, checkout and scoped receipt polling in `packages/trpc/server/routers/public/packSales.ts`; wire the public router and enforce flag, current visibility and sale state at checkout.
- [ ] T028 [US1] Add Packs tab in `apps/web/modules/users/views/users-public-view.tsx`, preserve zero/one-event profiles in `apps/web/app/(booking-page-wrapper)/[user]/page.tsx`, and render grouped hosts, avatars, terms, name/email checkout and pending receipt in `apps/web/app/(booking-page-wrapper)/[user]/packs/[packSlug]/page.tsx`.
- [ ] T029 [US1] Send buyer title, quantity, expiry and private link via `packages/emails/templates/session-pack-purchase-email.ts`; implement verified buyer/member balance, members, paginated past/upcoming usage and permission-aware booking links at `apps/web/app/(booking-page-wrapper)/packs/m/[code]/page.tsx` backed by `packages/trpc/server/routers/public/packManagement.ts`. Show currently covered events with explicit purchase selection.

## Phase 4 — US2 · Book a prepaid session (P1)

**Independent check** — Seed two eligible passes and use both web and cross-site embed. Verify the earliest expiry wins, deselection restores checkout and two simultaneous last-session requests produce one funded booking.

- [ ] T030 [P] [US2] Cover discovery, forwarded links, embed verification without third-party cookies, explicit selection and deselection on both surfaces in `apps/web/playwright/session-packs.e2e.ts` and `packages/embeds/embed-core/playwright/tests/session-packs.e2e.ts`.
- [ ] T031 [P] [US2] Exercise simultaneous last-session attempts, key reuse, stale eligibility, rollback, first/existing seats and delayed projections in `packages/features/session-packs/funding.integration-test.ts` using distinct database connections.
- [ ] T032 [US2] Implement verified instance-wide discovery in `packages/features/session-packs/DiscoveryService.ts` and expose it via `packages/trpc/server/routers/public/packDiscovery.ts`. Return contract fields and batched upcoming sessions, order covered first and spendable by expiry then activation/ID, and honor an explicit eligible selection.
- [ ] T033 [US2] Integrate debounced verification, address-change reset, “Your sessions”, upcoming list, selection and “Book with pack” in `apps/web/modules/bookings/components/Booker.tsx` for web and embed. Hide price/payment while selected and send optional purchase ID and stable submission key through the booking input.
- [ ] T034 [US2] Implement locked eligibility at database time, atomic acceptance, replay/fingerprint conflict and the typed localized refusal in `packages/features/session-packs/FundingService.ts`. Check live coverage, identity, status, expiry and unreserved funds. Persist the outcome, balance snapshot, audit and delivery intent alongside the funded unit.
- [ ] T035 [US2] Thread resolved funding through `packages/features/bookings/lib/service/RegularBookingService.ts` and `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, including first and existing seat writers. Preserve verification, limits, notice, availability and confirmation rules. Suppress charge/no-show collection per funded unit, reject without fallback and dispatch side effects after commit.
- [ ] T036 [US2] Render paid status per unit in `apps/web/components/booking/BookingListItem.tsx` and title/balance in `apps/web/modules/bookings/components/BookingSuccessCard.tsx`. Replace payment blocks in `packages/emails/templates/attendee-scheduled-email.ts` and `packages/emails/templates/organizer-scheduled-email.ts`, including confirmation-required flows. Authorize management links per recipient and preserve ordinary booking actions.

## Phase 5 — US3 · Move or cancel an appointment (P1)

**Independent check** — Seed one funded appointment, move twice including after expiry, then cancel at start. Expect one return. Repeat after start for zero returns and exercise host-requested rebooking with fresh eligibility.

- [ ] T037 [P] [US3] Exercise duplicate cancellations, series/seat returns, closure, expiry and host requests at both sides of the start boundary in `packages/features/session-packs/returns.integration-test.ts`.
- [ ] T038 [P] [US3] Exercise replacement chains, seat merges, retries and failed replacement rollback in `packages/features/session-packs/moves.integration-test.ts`.
- [ ] T039 [US3] Implement eligible return of only the live funded unit and atomic zero-delta transfer to a distinct successor in `packages/features/session-packs/LifecycleService.ts`. Preserve durable identifiers, immutable audit and snapshots after seat deletion, expiry or closure.
- [ ] T040 [US3] Integrate client, host, individual seat and bulk/series cancellation with the original write in `packages/features/bookings/lib/handleCancelBooking.ts`; integrate `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts` before invitation delivery. Rebooking follows current eligibility.
- [ ] T041 [US3] Integrate ordinary move/seat merge into the replacement write in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, preserving the funded entitlement and existing actor and confirmation rules with no second debit or superseded return.

## Phase 6 — US4 · Share a block of lessons (P2)

**Independent check** — A verified buyer adds a member who books three weekly occurrences in the embed. Inspect three claims and zero available sessions. Remove the member with their form open and verify view/spend denial, including for a guest.

- [ ] T042 [P] [US4] Cover membership authority, limits and immediate revocation in `packages/features/session-packs/membership.test.ts`.
- [ ] T043 [P] [US4] Cover over-limit series rejection, partial failures, ambiguous writes, retries and shared-seat/guest accounting in `packages/features/session-packs/series.integration-test.ts`.
- [ ] T044 [US4] Implement locked, buyer-only named member changes in `packages/features/session-packs/MembershipService.ts` per data-model.md Member rules; expose in `packages/trpc/server/routers/public/packManagement.ts` and add controls at `apps/web/app/(booking-page-wrapper)/packs/m/[code]/page.tsx`. Send no membership mail.
- [ ] T045 [US4] Cap recurring selection to available units in `apps/web/modules/bookings/components/Booker.tsx` and reserve the entire bounded series before fan-out in `packages/features/bookings/lib/service/RecurringBookingService.ts`. Key each occurrence and separate booked seat, exclude accompanying guests and return recorded results on retry.
- [ ] T046 [US4] Convert reservations per accepted unit in `packages/features/session-packs/FundingService.ts`; recheck eligibility and release only definitive failures. Implement recovery in `packages/features/session-packs/SeriesReconciliationService.ts` on the existing task runner, checking committed keys before release and preserving capacity across lease expiry or delayed history projection.

## Phase 7 — US5 · Support pack holders (P2)

**Independent check** — Record a cash sale, adjust with a note, archive and redeem, then close and verify refusal. Reconcile history with the holder view and verify a covered instructor can manage only their own booking.

- [ ] T047 [P] [US5] Cover cash/transfer activation racing checkout, adjustment versus reservation, repeated closure and authorization in `packages/features/session-packs/holders.integration-test.ts`.
- [ ] T048 [P] [US5] Cover seller list/detail and instructor access boundaries in `apps/web/playwright/session-pack-holders.e2e.ts`.
- [ ] T049 [US5] Implement owner-scoped manual sales, noted adjustments and terminal closure in `packages/features/session-packs/HolderService.ts`. Reuse sale quota, activation, snapshot and mail logic, lock committed capacity and write idempotent actor/booking/count audits. Preserve existing balances on archive.
- [ ] T050 [US5] Expose paginated holder summaries, detail, membership, linked uses, audit, add/adjust/close procedures in `packages/trpc/server/routers/viewer/packs.ts`. Enforce owner authorization on every read and mutation.
- [ ] T051 [US5] Build Packs → Holders → Add holder and support actions in `apps/web/app/(use-page-wrapper)/packs/[packId]/holders/page.tsx`, checking seller permissions on the page and showing status, expiry, members, usage, balance and noted history.

## Phase 8 — Polish and cross-cutting verification

- [ ] T052 [P] Dispatch one low-balance notice per transition to one and one seven-day reminder per purchase/expiry instant in `packages/features/session-packs/PackNoticeService.ts`; recheck current eligibility and remaining balance, schedule through `apps/web/app/api/tasks/cron/route.ts` and verify duplicate delivery suppression.
- [ ] T053 [P] Add only the opaque funded purchase ID to existing booking-created subscription metadata in `packages/features/webhooks/lib/packMetadata.ts` and wire its call into booking dispatch. Verify ordinary payloads and external calendar descriptions remain free of private pack details.
- [ ] T054 [P] Project deduplicated creations, activations by pack, funded share of covered units at acceptance (deduplicate overlapping offers), activation-to-first-use and unused balance at expiry in `packages/features/session-packs/PackMetrics.ts`; feed existing reporting from timestamped events without private identifiers or links.
- [ ] T055 Execute `specs/001-session-packs/quickstart.md` including provider callbacks, PostgreSQL races, email capture, all acceptance scenarios, timed five-minute publication, twelve lessons across authorized users and rollout overrides. Run focused web/embed and ordinary booking/payment regressions, changed-file Biome checks and `yarn type-check:ci --force`.

## Dependencies and parallel execution

Setup → Foundation → US1 → US2 → US3 and US4 → Polish. US5 can start after US1 using seeded claims and reservations. Validate its integrated booking and closure journey after US2. US3 and US4 can each use seeded series or seats to check their own behavior. Integrate shared writer changes sequentially.

| Phase | Parallel example |
|---|---|
| Foundation | After migration, implement rollout, transactional repository and identity proof in separate files. |
| US1 | Run offer and settlement test work together. Once the payment contract and sale service are ready, work on the five provider adapters independently. |
| US2 | Develop web/embed journeys alongside database race tests. |
| US3 | Develop return boundary tests alongside replacement-chain tests. |
| US4 | Develop member authorization tests alongside series recovery tests. |
| US5 | Develop transactional support tests alongside seller/instructor browser checks. |

## Implementation strategy

Deliver foundation and US1 behind the instance flag for the first partner demo. The purchase-only MVP checkpoint is publication, verified settlement and private management access. Add ordinary redemption next, then lifecycle changes, sharing/series and seller support. Run each story’s independent check before integrating the next increment. Keep rollout gated until the combined lifecycle and reconciliation checks pass. Split review by schema, service, provider, booking path and UI as needed to stay below 500 changed code lines and 10 code files per PR.


## Implementation validation

- T011 applied the full migration history to a disposable PostgreSQL 16 database and regenerated the Prisma client. The database fixture test verifies that an oversubscribed purchase fails the capacity constraint.
- T012 uses the comma-separated deployment URLs in `SESSION_PACK_BETA_PARTNERS` for the partner list. A global flag update carrying an admin user ID overrides the calendar default.
- T014 passed the PostgreSQL proof-exchange race, wrong-origin, wrong-client and wrong-address checks. Web and embed acceptance remains in T030.
- T015 remains open. A local SMTP receiver accepted the same message twice when its first acknowledgment was lost, despite a stable Message-ID. The dispatcher leaves SMTP-only intents pending and supplies a stable idempotency key on the Resend API path. Transport tests verify reuse of the same Resend request after an ambiguous response and pending status with SMTP only. End-to-end mail delivery and the dependent stories remain unverified.
