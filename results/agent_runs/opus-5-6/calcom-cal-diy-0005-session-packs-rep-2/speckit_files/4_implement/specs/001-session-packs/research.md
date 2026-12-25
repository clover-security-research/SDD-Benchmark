# Research: Session Packs

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

All findings come from reading this checkout. `node_modules` is not installed here, so third-party library behaviour is stated from their public APIs and marked where it must be confirmed.

## Findings that shape the design

| # | Finding | Where | Consequence |
|---|---|---|---|
| F1 | The Stripe payment webhook always returns 404 in this edition | `apps/web/pages/api/integrations/stripepayment/webhook.ts` | Packs cannot rely on webhooks to activate purchases (R1) |
| F2 | The PayPal webhook acts on `CHECKOUT.ORDER.APPROVED` (approved, not captured); BTCPay's also accepts `InvoiceProcessing` (unconfirmed); HitPay's does not compare the amount | `packages/app-store/{paypal,btcpayserver,hitpay}/api/webhook.ts` | None of these proves full payment as FR-011 requires (R1) |
| F3 | Payment services need a `bookingId` and create the `Payment` row themselves; `Payment.bookingId` is required | `packages/types/PaymentService.d.ts`, `schema.prisma` | Packs need a checkout operation that does not involve bookings (R2) |
| F4 | A reschedule copies `paid` and `metadata` from the original, and a booking cancelled through "request reschedule" (`rescheduled: true`) can still be rescheduled | `handleNewBooking/createBooking.ts`, `originalRescheduledBookingUtils.ts` | Without a change, a returned session would still give a free booking (R6) |
| F5 | `metadata` in the booking body is client-controlled and is saved and sent to webhooks | `RegularBookingService.ts`, `handleSeats.ts` | `packPurchaseId` must be stripped from input and added only by the server (R7) |
| F6 | `checkRateLimitAndThrowError` allows everything unless `UNKEY_ROOT_KEY` is set | `packages/lib/rateLimit.ts` | Limits on one-time codes must be enforced in the database (R4) |
| F7 | The existing email code is derived from the email and a 15-minute step, has no attempt counter, and leaves no lasting proof | `features/auth/lib/verifyCodeUnAuthenticated.ts` | It is not sufficient for FR-017 and FR-019 (R4) |
| F8 | `isConfirmedByDefault` is false whenever the event type price is above 0 | `getRequiresConfirmationFlags.ts` | Pack bookings must be evaluated with an effective price of 0 |
| F9 | With confirmation required or round robin, a repeat booking for the same attendee and slot returns the existing booking, possibly an unpaid one | `RegularBookingService.ts` | A pack request must not be answered with a payment page (R5) |
| F10 | Bookings are cancelled or rejected from many places, some in `app-store`, and cancellation is allowed until the *end* time | see R6 | Explicit returns plus a reconciler; the start-time rule is checked by packs |
| F11 | Seat cancellation deletes `BookingSeat`; an attendee moving to an empty slot deletes the seat and gets a new one | `handleSeats/**` | Redemptions must not depend on a foreign key to the seat |
| F12 | `CalendarEvent` is spread into webhook payloads and passed to calendar apps | `RegularBookingService.ts`, `handleCancelBooking.ts` | Balance and personal links must never be put on it (R9) |
| F13 | A profile with exactly one public event type redirects to it | `apps/web/server/lib/[user]/getServerSideProps.ts` | The redirect must be skipped when published packs exist |
| F14 | `/[user]/[type]/embed` exists | `apps/web/app/(booking-page-wrapper)` | `/[user]/packs/[slug]` would capture the embed of an event type whose slug is `packs` (R10) |
| F15 | Public profiles list only event types with `teamId` null and `hidden` false | `getEventTypesPublic.ts` | This is the visibility rule for FR-004 |
| F16 | There is no "disabled" flag on event types | `schema.prisma` | "Disabled" means any state in which the normal booking flow refuses the event type |
| F17 | API v2 constructs `RegularBookingService` and `RecurringBookingService` with its own NestJS providers | `apps/api/v2/src/lib/services/` | The pack service must be exported through `platform-libraries` and provided there, or API v2 reschedules lose the session |

## R1. Confirming a pack payment

**Decision**: Verify by asking the provider. `settlePurchase(purchaseId)` calls `verifyCheckout` with the pack owner's credential and activates the purchase only if the provider reports it fully paid, with the amount, currency and reference stored at checkout. Three things trigger it: the buyer returning to our page, that page polling, and a scheduled task (every minute for 30 minutes, then with backoff for 7 days). Webhooks are not used.

**Rationale**: One path works for every provider, including Stripe (F1), and avoids the gaps in F2. The answer comes over an authenticated server-to-server call, so nothing a client sends can activate a purchase. `/api/tasks/cron` runs every minute, so buyers who close the tab are still covered within SC-008.

**Alternatives considered**: Extending each webhook: it would inherit F1 and F2 and make `app-store` import more from `features`. Restoring the Stripe webhook: it changes ordinary bookings, which is out of scope; it can be added later as an extra trigger.

**Limit**: If the owner's credential is deleted while a purchase is pending, we can no longer verify it. `handleDeleteCredential` therefore makes one last settlement attempt first. A purchase that is still unresolved stays pending and visible to the owner, who can add the holder manually.

## R2. Checkout with existing payment apps

**Decision**: Add two optional methods to `IAbstractPaymentService`: `createCheckout` and `verifyCheckout` ([contract](./contracts/payment-provider.md)). They call only the provider and never touch the database. An app supports packs when it implements both.

| App | Checkout | Counts as paid when |
|---|---|---|
| Stripe | Checkout Session on the connected account | `payment_status = paid` |
| PayPal | Order, then capture on settlement | Order and capture are both `COMPLETED` |
| HitPay | Payment request | `completed` |
| BTCPay | Invoice | `Settled` (not `Processing`) |
| Alby | Lightning invoice shown on our page | The invoice's LNURL-verify address reports it settled |
| Mock | Returns straight to our page | Only when `MOCK_PAYMENT_APP_ENABLED` is set |

**Rationale**: Reuses installed apps and credentials without new dependencies. Hosted checkout avoids adding card fields.

**Alternatives considered**: Making `Payment.bookingId` nullable would affect every reader of `Payment`. A hidden placeholder booking would pollute calendars, limits and reports.

**To confirm**: Whether the pinned `@getalby/lightning-tools` 5.1.2 exposes LNURL-verify. If it does not, or an address does not offer it, Alby is not offered for packs, because payment could not be confirmed.

**Confirmed (T003, 2026-12-25)**: 5.1.2 exposes LNURL-verify. `Invoice.verify` holds the address, or null when the Lightning address does not offer it, and `Invoice.verifyPayment()` queries it. Alby is therefore supported. `createCheckout` refuses a Lightning address without `verify`, and stores the verify address in `externalId` so that `verifyCheckout` can query it later. `verifyPayment()` turns network errors into "not paid", so `verifyCheckout` queries the address itself and throws on errors, as the provider contract requires.

**Baseline (T002, 2026-12-25)**: on the unchanged code the type check passed, `packages/features/bookings` had 570 passing unit tests, and its integration tests passed except `createNewSeat.integration-test.ts`, which needs the seeded user `member0-acme@example.com`.

## R3. Keeping the balance correct

**Decision**: `sessionsUsed` lives on the purchase, with a database `CHECK (0 <= sessionsUsed <= sessionsTotal)`, plus one redemption row per session. Every booking follows the same steps:

1. **Reserve** *n* sessions in one short transaction that locks the purchase row, runs all FR-023 checks and increases `sessionsUsed`.
2. **Attach** each reservation to its booking or seat inside the transaction that creates that booking or seat.
3. **Release** whatever was not attached, in a `finally` block. Reservations also expire after 15 minutes and are reclaimed the next time the purchase is used.

**Rationale**: The row lock makes the last-session race safe (SC-003). Reserving *n* up front refuses an oversized series as a whole (FR-028), and releasing the rest handles a series that fails partway. If a reservation expires before attach, attach fails and the booking rolls back, so a booking is never paid without a session.

**Alternatives considered**: Counting redemptions on read has a race without extra locking. Redeeming after the booking is the PRD approach that the spec rejects. One long transaction around the whole flow would hold locks during calendar calls.

## R4. Proving control of an email

**Decision**:

- **Codes**: a random 6-digit code per request, stored only as an HMAC, valid for 15 minutes, 5 attempts. Verification needs the `challengeId` given to the requesting browser. Database limits: 5 requests per hour and 20 per day for an email; 20 per hour for a requester. The existing limiter is applied as well.
- **Proof**: an opaque random browser token, stored hashed, pointing to `SessionPackEmailProof` rows. Valid 90 days from last use. The token is replaced whenever a proof is added, which prevents session fixation.
- **Transport**: an `HttpOnly`, `Secure`, `SameSite=Lax` cookie on our own site. In an embed, where third-party cookies are unreliable, the token is returned to the iframe, kept in its own storage and sent in the `x-cal-pack-proof` header.
- **Personal link**: gives proof limited to one access row, so to one person and one purchase.
- **Account**: a signed-in user whose verified primary or secondary email matches.

**One code for both needs (FR-020)**: on covered event types the Booker uses this code. A code-based proof also satisfies `requiresBookerEmailVerification`, whether or not the pack is then used. A personal link does not, because a forwarded link does not prove control of the email; those event types still ask for a code, as they do for free bookings.

**Rationale**: F6 and F7 rule out the existing code: on an instance without Unkey, six digits could be guessed. `SameSite=Lax` and a custom header both prevent cross-site requests from spending sessions.

**Alternatives considered**: A signed stateless cookie cannot be cleared or revoked by the server. A `SameSite=None` cookie needs separate CSRF protection and is blocked by some browsers in embeds.

**Limit**: Browsers that clear third-party storage will ask for a code again in embeds.

## R5. Fitting into the booking flow

**Decision**: The web booking routes take `sessionPackPurchaseUid` out of the body, resolve the proof, and pass both through `bookingMeta`, which clients cannot set. `RegularBookingService` receives an injected `SessionPackBookingService` and calls it once to get the *coverage*. With coverage, the flow continues with an effective price of 0 and `paid: true`.

If an existing booking is found (F9), it is returned only when it holds a session of the same purchase. Otherwise the pack request continues as a new booking.

**Rationale**: One decision point, and existing confirmation, limit, notice and seat rules still run (FR-026). API v2 never sets the field, so it cannot book with packs, as the spec requires. It does share this service for rescheduling and cancelling, and builds it with its own NestJS providers, so the new dependency must be wired there too.

**Alternatives considered**: Putting the purchase in `bookingData` or `metadata` would make it client-controlled on every route (F5).

## R6. Returning and carrying over sessions

**Decision**: Explicit calls at each place, all idempotent because they only change a redemption that is still `HELD`.

| Route | Action |
|---|---|
| `handleCancelBooking` (single, series, whole seated booking) | Return by booking ids |
| `cancelAttendeeSeat` | Return by seat reference |
| `confirm.handler` rejection (single, series) | Return |
| `requestReschedule.handler` | Return |
| `deleteUser` | Return upcoming sessions hosted by that user, before deletion |
| `createBooking` (reschedule) | Carry over in the same transaction, before the original is cancelled |
| Attendee moves seat | Carry over |
| Owner moves a seated booking | Update the stored start time if the old start is in the future |
| `combineTwoSeatedBookings` | Carry over moved seats; return duplicates that are removed |
| `app-store` routes (`vital`, `wipemycalother`, `hitpay`), managed reassignment, anything new | Reconciler |

- **Start time rule**: each redemption stores `sessionStartsAt`. Return and carry-over require it to be in the future.
- **Paid flag (F4)**: if the original booking ever used a pack and its session cannot be carried over, the new booking is treated as unpaid. It needs a pack with full checks, or normal payment.
- **Double reschedule**: the session is claimed before work starts, and only one request can claim it. A unique `previousRedemptionId` backs this up.
- **Different email**: only the organizer may reschedule a pack booking under another attendee email. Otherwise the session could be given to someone else.
- **Reconciler**: finds `HELD` redemptions whose booking is cancelled, rejected or gone, or whose seat no longer exists, and returns them if the change happened before the start. It skips active claims and bookings changed in the last 2 minutes. It runs every 5 minutes and also whenever a purchase is read or reserved. If the timing is unclear, it logs instead of returning.

**Alternatives considered**: A Postgres trigger on `Booking.status` would cover every writer (the repository has precedents) but would hide business rules in SQL, have no actor for the audit record, and need to know about reschedules and seats.

## R7. Purchase identifiers and webhooks

**Decision**: `packPurchaseId` is the purchase's random `uid`. Any value supplied by a client is removed. The server adds it to the payload for `BOOKING_CREATED`, including after confirmation and for seats, by looking up the redemption. It is not stored in `Booking.metadata`, so it cannot be copied to another booking by a reschedule. No page or procedure accepts it as proof. The checkout return page uses a separate secret token.

## R8. Personal links

**Decision**: `code = base64url(HMAC-SHA256(CALENDSO_ENCRYPTION_KEY, "session-pack-link:v1:" + linkNonce))`. The database stores the nonce and a SHA-256 hash of the code.

**Rationale**: Later emails need the same link again, so a one-way hash alone is not enough. A database leak alone does not reveal links. Removing a person disables the link; adding them again creates a new nonce.

**Alternatives considered**: Storing the code in plain text, or a signed token with no database row (cannot be revoked).

## R9. Emails

**Decision**: Pack details are passed to the email functions as a separate, optional `sessionPackContext`, never on `CalendarEvent` (F12). It lists what each recipient may see: the booker gets title, balance and their own link; the organizer gets "Paid with pack"; other seat holders get nothing. Sessions are returned before cancellation emails are built, so the balance shown is current.

Pack emails use an outbox: `SessionPackNotification` rows are written in the same transaction as the event, with a unique key per occurrence, and sent by the tasker with retries.

## R10. Pages

**Decision**: As fixed by the spec: `/<username>/packs/<slug>` and `/packs/m/<code>`. Host pages go under `/packs`; the checkout return page is `/packs/purchase/<token>`.

- A static `/[user]/packs/embed` page re-exports the event type embed, and `embed` is not allowed as a pack slug (F14).
- `/packs` hides the profile of a user whose username is `packs`. Check for one before rollout.
- `/packs/m/*` and `/packs/purchase/*` send `Referrer-Policy: no-referrer` and `noindex`, and load no third-party scripts. Codes and link codes are sent only in POST bodies, because tRPC queries put their input in the URL.

## R11. Purchase limits without revealing buyers

**Decision**: When a pack has a limit per email, checkout asks every buyer to confirm the email before the limit is evaluated.

**Rationale**: Otherwise "limit reached" would tell anyone that an email holds a purchase, contradicting FR-018 and SC-005. Packs without a limit keep the simple form.

## R12. Audit and measurement

**Decision**: A dedicated append-only `SessionPackAuditEntry`, written in the same transaction as each change. FR-049 is answered from existing tables ([queries](./data-model.md#measurement-fr-049)).

**Alternatives considered**: `booking-audit` is tied to bookings, is behind its own flag and is written asynchronously, so it cannot guarantee a record.

## Project rules used as gates

`.specify/memory/constitution.md` is still the unfilled template. The gates in plan.md therefore come from `CLAUDE.md` and `agents/rules/`.
