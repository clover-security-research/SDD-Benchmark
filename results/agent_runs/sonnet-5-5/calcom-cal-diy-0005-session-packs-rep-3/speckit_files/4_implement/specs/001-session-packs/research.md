# Research: Session Packs

All items resolved; no NEEDS CLARIFICATION remain. Findings come from reading the repository. The unfilled constitution gave no extra constraints.

## R1. Atomic session spend (FR-017, SC-003)

- **Decision**: Inside the booking-creation transaction, run one conditional update: `UPDATE SessionPackPurchase SET sessionsUsed = sessionsUsed + 1 WHERE id = $1 AND status = 'ACTIVE' AND (expiresAt IS NULL OR expiresAt > now()) AND sessionsUsed < sessionsTotal RETURNING ...`, then insert a `SessionPackRedemption` row in the same transaction. Zero rows updated means refuse with the generic "This pack can't be used for this booking." error. Recurring requests do this for N occurrences in one transaction, all-or-nothing.
- **Rationale**: A single-statement conditional update is race-free under Postgres row locking, with no read-then-write window. The redemption row and the counter commit or roll back together, so a failed booking spends nothing.
- **Alternatives**: Read-check-write (races). Advisory locks (more moving parts). Best-effort post-booking update, as in the PRD (can create free sessions, per spec assumption 2).
- **Dependency**: The booking creation path must run the spend in the same DB transaction as the booking insert. R3 covers how.

## R2. Exactly-once return and carry-over (FR-022–024)

- **Decision**: Redemption rows have state `USED`, `RETURNED`, `CARRIED_OVER`. A partial unique index allows one `USED` row per booking. Return is `UPDATE redemption SET state='RETURNED' WHERE bookingId=$1 AND state='USED'`. Only if one row changed does it decrement `sessionsUsed`, in the same transaction. A second processing finds zero rows and does nothing. Reschedule carries over by moving the original's `USED` row to `CARRIED_OVER` and inserting a new `USED` row for the new booking, with no counter change. Invariant: `remaining = total − count(USED rows) + adjustments`, reconciled by a check query used in tests and a nightly consistency task.
- **Rationale**: Idempotency lives in the data, so repeated cancel events, double clicks and webhook retries are safe. The audit trail comes for free.
- **Alternatives**: Counter-only (not idempotent). Soft flags on `Booking` (would touch a hot table and cannot represent carry-over chains).

## R3. Where to hook booking lifecycle

- **Finding**: Booking creation runs through `RegularBookingService` and `RecurringBookingService` (`packages/features/bookings/lib/service/`), with `handleNewBooking/createBooking.ts`. Cancellation is in `handleCancelBooking`. Confirmation and decline are in `handleConfirmation.ts` and the confirm tRPC handler, and reschedule is detected through `rescheduleUid` in the create path. Booking deletion happens when a user is removed.
- **Decision**: Add a `SessionPackRedemptionService` with `spend`, `returnForBooking`, `carryOver`. Call `spend` inside the create transaction, `carryOver` in the reschedule branch, and `returnForBooking` from each ending path (cancel, reject/decline, request-reschedule, delete). Because paths are many, a **safety net** task finds `USED` redemptions whose booking is `CANCELLED`/`REJECTED` or missing and returns them. The foreign key from redemption to booking is `ON DELETE SET NULL` plus a `bookingUidSnapshot`, so deleting a booking leaves an auditable row to return.
- **Rationale**: Explicit calls match how the codebase already does side effects, and the safety net covers paths missed by future code.
- **Alternatives**: DB triggers (hidden logic, hard to test in this repo). Prisma middleware (the repo avoids it).

## R4. Pack purchase payments (FR-008, FR-009)

- **Finding**: `Payment.bookingId` is required and `IAbstractPaymentService.create` takes a booking. Stripe has no payment-confirmation webhook in this repo (`stripepayment/api` has only add, callback, paymentCallback, portal, subscription). Paypal, alby, hitpay and btcpayserver have webhook endpoints that call `handlePaymentSuccess` (booking-bound).
- **Decision**:
  1. Add an optional capability to the payment service type: `createPackCheckout({ purchaseUid, amount, currency, buyerEmail, buyerName, title, returnUrl }) → { externalId, checkoutUrl }`, plus `supportsPackCheckout` on app metadata. Hosts only see apps that declare it and support the pack's currency (FR-002, assumption 13).
  2. Store the payment reference on `SessionPackPurchase` (`paymentAppSlug`, `paymentExternalId` unique). No `Payment` row, so booking-bound code is untouched.
  3. Each supported app's confirmation endpoint calls `activatePurchase(externalId)` through a callback interface owned by `packages/lib` (app-store cannot import features). The web layer registers the implementation. Activation is idempotent (`WHERE status='PENDING_PAYMENT'`), sets `expiresAt`, writes an audit entry, and enqueues the email once.
  4. Stripe: add `stripepayment/api/webhook.ts` verifying the signature with the app's webhook secret, handling `checkout.session.completed`. As a fallback, the return page and a reconcile task retrieve the Checkout Session server-side. v1 ships Stripe first, and other apps get the capability in follow-up work if time is short, since the capability is optional per app.
- **Rationale**: Keeps payment records out of the booking domain and respects the dependency direction.
- **Alternatives**: Create a placeholder booking per purchase (pollutes bookings, emails, webhooks). Client-side success redirect as proof of payment (spoofable; rejected).

## R5. Email proof (FR-014, SC-005)

- **Decision**: Two endpoints. `request` always returns the same response and delay-independent result, and sends a 6-digit code (hashed, 10 min, 5 attempts) only if a pack exists for that email. `verify` checks the code and sets an HTTP-only, signed cookie, valid 30 days, that holds the proven emails. The lookup endpoint returns packs only for emails in the cookie, and returns an identical empty shape otherwise. Arriving through a manage link proves the buyer address (and the member address for member-specific links is not offered, since members never receive the link, so members use the code flow). The booking create path requires the same proof server-side when a pack is named.
- **Rationale**: Uniform responses satisfy SC-005. Server-side re-checking at booking time prevents bypass through the API.
- **Alternatives**: Magic link only (worse in embeds). Showing packs for any typed email (the PRD's design, rejected by spec assumption 1).
- **Note**: Codes sent only when packs exist could leak existence through timing or email arrival, but the arrival is visible only to the mailbox owner, and the HTTP response is constant. This is accepted.

## R6. Manage link

- **Decision**: 32-byte random token (base64url) in the URL, SHA-256 hash stored, constant-time compare, rate limited. Recovery emails a fresh link and rotates the token, and the response is constant whether or not the email matches.
- **Alternatives**: Signed JWT (cannot be revoked or rotated without state).

## R7. Instance switch (FR-007, FR-031)

- **Decision**: Add `"session-packs"` to `AppFlags` and seed a `Feature` row via migration (`OPERATIONAL`, disabled in beta). Read it through the existing flags repository and cache layer. Every public route, tRPC procedure, the Booker lookup and booking integration checks it first and behaves as if packs do not exist.
- **Alternatives**: Environment variable (the spec says admin-controlled). Per-user setting (spec forbids).

## R8. Event type picker and consent (FR-003, FR-004)

- **Decision**: Search query over `EventType` joined to `User` (hidden = false, not team or managed, owner not locked), case-insensitive prefix/contains on host name, username, and title, with a limit. Add-inclusion of another user's event type creates a `SessionPackEventType` with `approvalStatus = PENDING`, sends a consent email, and shows a request in the owner's settings. Own event types are `APPROVED` at once. Only `APPROVED` rows are bookable.
- **Rationale**: Matches FR-004. Withdrawal is just a status change, and existing bookings are unaffected.

## R9. Recurring and seated bookings (FR-018, FR-019)

- **Decision**: The recurring service pre-computes the occurrence count and calls `spendMany` once, so oversize requests fail before any booking is created. For seats, each seat booking creates its own redemption keyed by `bookingSeatId`, and the unique index becomes `(bookingId, bookingSeatId)`. Cancelling a seat returns that seat's redemption only.
- **Risk**: The seated flow shares a booking row across attendees. Hence the redemption key needs the seat reference, covered in [data-model.md](./data-model.md).

## R10. Emails, reminders and rollout tasks

- **Decision**: Use the existing tasker/Trigger pattern (`agents/rules/patterns-trigger-dev.md`) with sync fallback. Tasks: send pack emails, daily reminder scan (running low flagged by `lowNoticeSentAt`, expiring by `expiringNoticeSentAt`, each set atomically before sending so each goes out once), pending-purchase cleanup after 24h, and the safety-net reconciliation. Booking emails get a "Paid with pack" block replacing the payment block. The manage link is rendered only in buyer-addressed emails.
- **Alternatives**: Cron in route handlers (the repo already moved toward tasker).

## R11. Rate limiting (FR-012)

- **Decision**: Use `packages/lib/rateLimit.ts` (`checkRateLimitAndThrowError`) with identifiers per IP and per email for checkout, proof request, proof verify, lookup, manage lookup and recovery.

## R12. Product measures (FR-036)

- **Decision**: Derive from the ledger and purchases with timestamps (`firstRedeemedAt` on the purchase, `expiredUnusedSessions` computed at expiry by the scan). A host-agnostic admin query exposes the counts, and no new analytics service is introduced.

## R13. Privacy of outbound notifications (FR-033)

- **Decision**: Add an optional `sessionPackPurchaseId` (public uid) to the booking webhook payload builder. Manage link and codes are never in the payload. No new trigger events.
