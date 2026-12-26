# Session Packs research

## Checkout ownership and quota

**Decision.** Add a purchase checkout subject to the installed payment app source adapters. Resolve credentials server-side for the offer owner. Reuse payment routing and each provider's settlement verification. The generated registry in `packages/app-store/payment.services.generated.ts` covers Stripe, PayPal, HitPay, Alby, BTCPay Server and the mock app. Validate provider-supported currency and amount at publication and checkout.

**Rationale.** `packages/types/PaymentService.d.ts` expects a booking ID, Prisma Payment belongs to Booking, and `packages/app-store/_utils/payments/handlePaymentSuccess.ts` triggers booking side effects. PayPal capture and provider webhooks that infer a credential from a booking need explicit purchase dispatch. A stable local attempt ID created before external I/O lets adapters reconcile interrupted checkout creation.

**Alternatives considered.** A dummy appointment would consume availability and send incorrect notifications. A Stripe-only integration would exclude existing sellers. A count followed by an insert races. Serialize online and manual allocation on the same offer/buyer key, then verify provider finality before releasing an expired reservation.

## Identity on web and embed

**Decision.** Use a server-verified account email or issue a short-lived scoped session after an account-free, single-use email link. Bind the challenge and exchange to the initiating browser, including a cross-window handoff for embedded Booker. Exchange a browser-held challenge secret over HTTPS for in-memory authorization in embeds where cookies are blocked. Keep the purchase locator separate. Clear results and invalidate the local exchange on email changes.

**Rationale.** The existing verification hook in `apps/web/modules/bookings/hooks/useVerifyEmail.ts` tracks UI state. The server helper in `packages/features/auth/lib/verifyCodeUnAuthenticated.ts` verifies a code for a single call. Neither establishes continuing authority for subsequent private reads. Reuse the core rate-limit facilities and existing event verification independently.

**Alternatives considered.** Email entry, booking guests and possession of a forwarded manage URL are insufficient identity proofs. Requiring a Cal account would exclude eligible buyers.

## Offer visibility and rollout

**Decision.** Extend the existing picker presentation with a paginated seller-authorized search backed by the public profile eligibility rules in `packages/features/eventtypes/lib/getEventTypesPublic.ts`. Keep private-link and workflow queries scoped as today. Follow live event IDs and filter display by current visibility. Suppress the single-event profile redirect in `apps/web/server/lib/[user]/getServerSideProps.ts` when there are saleable packs.

**Rationale.** A coordinator may have no events and an instructor need not administer the pack. Both web and embed enter through `apps/web/modules/users/views/users-type-public-view.tsx`. An instance flag in `packages/features/flags/config.ts` fits the existing admin toggle and cache invalidation workflow.

**Alternatives considered.** Per-user enrollment, copying events into seller accounts and duplicating the Booker in the embed SDK all create divergent behavior.

## Claim lifetime

**Decision.** Commit a claim in the booking or seat persistence transaction. Finalize its reporting history asynchronously from a durable event. Normal moves retarget the claim atomically. Host-requested moves release it. Store the balance at booking for confirmations.

**Rationale.** `packages/features/bookings/lib/service/RegularBookingService.ts` has early returns for retries and seats, a later provider payment branch and a separate first-seat write. Extend `handleNewBooking/createBooking.ts` and seat helpers to share the transaction client. RecurringBookingService invokes regular creation per occurrence. Individual seat cancellation, series cancellation and viewer/bookings/requestReschedule have distinct mutation paths.

**Alternatives considered.** Deducting only in a notification handler permits overselling. A boolean on the parent booking cannot distinguish family members or mixed-payment seats. Recomputing a balance when email is delivered changes an earlier receipt.

## Notifications and measurement

**Decision.** Persist notification and reporting intents with each state transition. Reuse the existing task processor in `packages/features/tasker` and secured cron pattern under `apps/web/app/api/cron`. Aggregate from immutable purchase, claim and coverage-at-booking facts.

**Rationale.** Worker delays must preserve capacity, historical balances and reporting denominators after coverage changes. Use unique transition IDs, retryable delivery records and a stable delivery key where supported.

**Alternatives considered.** A synchronous email dependency could fail an accepted booking. Deriving historical coverage from today's offer would misstate adoption.
