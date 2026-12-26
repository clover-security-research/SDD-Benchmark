# Research: Session Packs

Phase 0 output for [plan.md](./plan.md). All findings were checked against the code at `ae027bb70e`. Each entry gives the decision, why, and what was rejected. No NEEDS CLARIFICATION items remain.

## Findings that shape the design

| # | Finding in the current code | Consequence |
|---|---|---|
| F1 | `Payment.bookingId` is required, and every `PaymentService.create()` reads or writes a `Booking`. `handlePaymentSuccess` marks a booking as paid. | A pack purchase cannot go through the booking payment path (R1). |
| F2 | `apps/web/pages/api/integrations/stripepayment/webhook.ts` always returns 404, `/payment/[uid]/page.tsx` returns empty stub data, and the Stripe payment component has been removed. | Packs need their own checkout page, and Stripe settlement cannot depend on that webhook (R1, R2). |
| F3 | PayPal's `CHECKOUT.ORDER.APPROVED` and BTCPay's `InvoiceProcessing` are accepted today as success. Neither means that the money has been received. | Packs accept only final states: captured, settled, completed or paid (R2). |
| F4 | Rescheduling creates a new booking and cancels the old one in `createBooking.ts`. It copies `original.paid`, and payment is skipped when `originalRescheduledBooking.paid` is true. A cancelled original with `rescheduled = true` can be used as a starting point again. | Setting `Booking.paid = true` for pack bookings would allow free bookings after a session is returned (R5). |
| F5 | A booking can end in at least 13 places, and only some go through `handleCancelBooking` (table in R6). | Returns need one shared operation, called from every path, plus a safety net. |
| F6 | `cancelAttendeeSeat` and the seat reschedule code delete `BookingSeat` and `Attendee` rows. | A redemption must not depend on those rows by cascading foreign key. |
| F7 | `rateLimiter()` allows everything when `UNKEY_ROOT_KEY` is missing, and on Unkey errors and timeouts. | It cannot be the only rate limit for pack endpoints (R4). |
| F8 | The existing email code is a TOTP derived from the address with a 15-minute step. It can be reused within its window and is the same for every requester. | It does not meet FR-020 "work only once" (R3). |
| F9 | `CalendarEvent` (`evt`) is spread into webhook payloads, calendar descriptions, task payloads and every recipient's email. | Pack links and balances must never be put on `evt` (R8). |
| F10 | `/booking/[uid]` can be opened by anyone with the uid, including guests. | Pack details are shown there only to a proven viewer (R8). |
| F11 | `handleSeats` looks up a seated booking by client-supplied `bookingUid` without checking its event type. | Pack bookings must check that the seated booking belongs to the covered event type (R5). |
| F12 | A profile with exactly one public event type redirects straight to it. | The Packs tab would be unreachable; the redirect is skipped when the owner has packs on sale (R9). |
| F13 | tRPC queries are sent as GET with their input in the URL. | Any call carrying an email address or link token is a mutation, so that it is sent in a POST body (FR-023). |

## R1. Checkout: a separate purchase record with one small adapter per payment app

**Decision**: `PackPurchase` holds its own payment reference. A new interface, `PackCheckoutProvider`, has two operations: `createCheckout` and `getSettlement`. Each supported app implements it in `packages/app-store/<app>/lib/PackCheckoutProvider.ts`, and a hand-written map in `packages/app-store/_utils/packs/packCheckoutProviders.ts` selects it. The `Payment` table, `IAbstractPaymentService`, `handlePaymentSuccess` and the existing webhooks are not changed.

| App | Checkout | Final state accepted |
|---|---|---|
| `stripe` | Hosted Checkout Session (`mode: payment`) on the owner's connected account | `payment_status = paid`, using `amount_total` and `currency` |
| `paypal` | Order, then server-side capture of the stored order id | Capture `COMPLETED`, using the captured amount and currency |
| `hitpay` | Payment request | `status = completed` from the payment-request API |
| `btcpayserver` | Invoice | `Settled` (not `Processing`) |
| `alby` | Lightning invoice shown as a QR code | Invoice verified as paid through its stored `verify` URL, with the preimage checked. If the address offers no `verify` URL, checkout is refused. |
| `mock-payment-app` | Local test page | Available only in E2E runs, never in a normal deployment |

**Rationale**: FR-015 requires booking payments to stay unchanged. A hosted Stripe page also avoids restoring the removed card form.

**Alternatives considered**: making `Payment.bookingId` nullable (changes types and queries in every payment app, and each webhook assumes a booking); a hidden "purchase booking" (would show in booking lists, limits, webhooks and calendars).

## R2. Payment is confirmed by asking the provider, not by trusting a message

**Decision**: `PackSettlementService.settle(purchaseId)` fetches the payment state from the provider's API over TLS, with the owner's stored credential and the stored external id. It activates the purchase only if the state is final and the reference, amount and currency match the purchase. Three triggers call it: the buyer's return page, polling while that page is open, and a cron job every minute for open checkouts. Query parameters on the return URL are never used as evidence.

- Activation is a conditional update from `AWAITING_PAYMENT` to `ACTIVE`, so repeated triggers have no effect (FR-011).
- A mismatch, or a payment for a closed purchase, sets `paymentProblem`, writes a history entry and is shown to the pack owner.
- Checkouts expire after 60 minutes for the per-email limit. The cron job keeps checking with increasing intervals for 72 hours. A matching late payment still activates the purchase, because the buyer paid the terms they were shown.
- Settlement runs even when the feature switch is off (FR-048).

**Rationale**: the same method works for all apps, needs no webhook reconfiguration, and works although the Stripe webhook is stubbed (F2). A buyer who closes the tab is picked up by the cron job within about a minute, inside SC-009's two minutes.

**Alternatives considered**: restoring the Stripe webhook and extending the other four (changes existing booking payments and still leaves F3); trusting the redirect (forgeable).

**Operational dependency**: the instance must call the new cron route every minute, like the existing webhook-trigger cron. If it does not, purchases whose buyers close the tab stay unpaid.

## R3. Proving control of an email address

**Decision**: a random device token in an `HttpOnly` cookie, with proofs stored in the database.

1. **One-time code**: a random 6-digit code stored as an HMAC in `PackEmailChallenge`. It expires after 15 minutes, allows 5 attempts, is tied to the device that asked for it, and is consumed by a conditional update. The email uses the existing verification-code template and contains no name or other text entered by the requester.
2. **Signed-in account**: the primary or secondary address, only when its `emailVerified` is set. This is read from the database at the time of use.
3. **Private pack link**: creates a proof limited to that purchase and that person.

- `PackDeviceProof` rows hold the hashed device token, the email, an optional purchase, and an expiry of 90 days from last use. Several emails can be confirmed on one device. "Forget this email" deletes the rows.
- The cookie follows the repository's embed convention (`SameSite=None; Secure` on HTTPS, `Lax` in development), and adds `Partitioned` when set from an embed. If a browser blocks it, the pack link opens the first-party web app, where the cookie works (FR-018).
- Because the cookie is cross-site, every pack mutation, and any booking request naming a pack, must have an `Origin` equal to the web app's origin.
- A proof only shows control of an address. Holder or current-member status is checked again on every use, so removing a member takes effect at once.
- Emails are compared after trimming and lowercasing only. `extractBaseEmail` is **not** used, because `a+x@` and `a@` are different addresses here (FR-021).
- A proof also satisfies the event type's own booker verification (FR-029). Blocklists still apply.

**Neutral responses (FR-019)**: the prompt depends only on whether the event type is covered. Requesting a code does no pack lookup and returns the same result for every address.

**Alternatives considered**: reusing `verifyCodeUnAuthenticated` (F8); a signed JWT cookie (cannot be revoked or forgotten on the server); `localStorage` (readable by scripts).

## R4. Private links and rate limits

**Decision (links)**: `PackAccessLink` has one row per person. The token is `<publicId>.<HMAC-SHA256(key, publicId:version)>`, with a key derived for this purpose from `CALENDSO_ENCRYPTION_KEY`; link creation fails if that key is missing. The token can be rebuilt for later booking emails without being stored. Replacing a link increases `version`, and removing a member revokes the row. Both also delete device proofs that came from that link.

Links have the form `/booking/packs/open#<token>`. The browser does not send the fragment to the server, so it stays out of access logs and referrers. The page posts the token once, clears the fragment and continues to Manage pack.

**Decision (limits)**: a small Postgres limiter (`PackRateLimit`, one atomic upsert per key and window), which refuses requests if it cannot be checked. It covers codes requested, codes tried, lookups, link attempts, checkouts, manual holder emails and approval requests, by hashed IP or user and by hashed email where there is one.

**Alternatives considered**: storing raw or encrypted tokens; relying on Unkey (F7).

## R5. Setting sessions aside

**Decision**: `PackPurchase` keeps `sessionsTotal` and `sessionsUsed`. Reservation is one conditional SQL update inside the **same transaction that creates the booking or seat**:

```sql
UPDATE "PackPurchase" SET "sessionsUsed" = "sessionsUsed" + $n
WHERE id = $id AND status = 'ACTIVE' AND ("expiresAt" IS NULL OR "expiresAt" > now())
  AND "sessionsUsed" + $n <= "sessionsTotal"
RETURNING "sessionsUsed", "sessionsTotal"
```

Zero rows means refusal, and the transaction rolls back with the booking. A `CHECK` constraint enforces `0 <= used <= total` as a last defence. Locks are always taken in the order booking, redemption, purchase (purchases in ascending id) to avoid deadlocks.

- **Series**: all sessions are reserved as `HELD` redemptions before the first booking. Each occurrence turns one hold into `IN_USE` in its own transaction. Remaining holds are released in `finally`, and the cron job releases holds older than 15 minutes after a crash. The server counts the submitted occurrences itself and requires the same event type, email and pack for all of them.
- **Seats**: an added seat is reserved inside `addSeatToBooking`. The first seat's reference is generated before `createBooking`, so the redemption is saved with it. F11 is handled by requiring the seated booking's `eventTypeId` to be the covered one.
- **`Booking.paid` stays `false` for pack bookings.** The redemption is the only evidence that a pack paid. "Treated as paid" is achieved by passing price 0 to the existing price decisions (`getRequiresConfirmationFlags`, `createBooking`, `createNewSeat`, `bookingRequiresPayment`). If anything goes wrong, the result is a request for payment and not a free booking (F4).
- **Existing pending booking**: the shortcut that returns an existing unconfirmed booking is used for a pack request only if that booking is already held by the same purchase. Otherwise an unpaid booking could be reported as successful.
- Dry runs and spam-check decoys never reserve a session.

**Alternatives considered**: counting redemption rows under a lock (slower, same guarantee); serializable transactions (need retries in a very large handler); reserving before the booking transaction (needs compensation on each error).

## R6. Returning sessions exactly once

**Decision**: every path calls `PackRedemptionService.releaseForBookings()` or `releaseSeat()`. Each changes `IN_USE` to `RETURNED` with a conditional update and decrements the counter only for rows it changed, in one transaction. If the booking has already started, the redemption is marked `settledAt` and stays used (FR-034).

| Path | File | Action |
|---|---|---|
| Cancel one booking, or a whole seated booking | `features/bookings/lib/handleCancelBooking.ts` | release all of its redemptions |
| Cancel remaining or subsequent occurrences | same, `updateMany` branch | release each affected booking that has not started |
| Cancel one seat | `handleSeats/cancel/cancelAttendeeSeat.ts` | release that seat |
| Merge two seated bookings | `handleSeats/reschedule/owner/combineTwoSeatedBookings.ts` | move kept seats, release dropped duplicates |
| Last seat leaves | `handleSeats/lib/lastAttendeeDeleteBooking.ts` | **no release**: the seat is being moved |
| Reject one or a series | `trpc/.../bookings/confirm.handler.ts` | release |
| Request reschedule | `trpc/.../bookings/requestReschedule.handler.ts` | release |
| Connected apps | `app-store/vital/lib/reschedule.ts`, `app-store/wipemycalother/lib/reschedule.ts` | release |
| Payment app removed | `features/credentials/handleDeleteCredential.ts` | release (a mixed seated booking can include pack seats) |
| HitPay payment not completed or not created | `app-store/hitpay/api/callback.ts`, `app-store/hitpay/lib/PaymentService.ts` | release (mixed seated booking) |
| Managed-event reassignment | `BookingRepository.cancelBookingForManagedEventReassignment` | release in the supplied transaction |
| Calendar sync, report booking, API v2 cancel | call `handleCancelBooking` | covered by the first rows |
| Host account deleted | `features/users/lib/deleteUser.ts`, `viewer/users/_router.ts`, `me/deleteMeWithoutPassword.handler.ts` | release upcoming bookings before deletion |

**Safety net**: the cron job finds `IN_USE` redemptions whose booking was cancelled or rejected before its start at least 10 minutes ago, or whose booking or seat no longer exists before the start. It returns them and logs an error, so that a missed path is noticed. The 10-minute delay prevents interference with a move in progress.

App-store files must not import from `@calcom/features` under the repository's rules. The `vital` and `wipemycalother` files already do, and the two HitPay files would do so for the first time. This is recorded as an exception in the plan's Complexity Tracking.

**Alternatives considered**: a Postgres trigger (cannot be tested with the repository's mocked Prisma, and hides business logic); a Prisma extension on booking updates, as used for idempotency keys (cannot see who acted or distinguish a move from a cancellation).

## R7. Rescheduling

**Decision**: on reschedule the server chooses in this order:

1. The original was paid with money: existing behaviour, any pack selection is ignored.
2. The original holds an `IN_USE` redemption, has not started, and the event type and main attendee email are the same: **carry over**. The redemption is moved to the new booking in the transaction that creates it. No proof of email, purchase expiry, closure, coverage or feature-switch check applies (FR-037).
3. A pack was selected: a new reservation with all checks (FR-026).
4. Otherwise: the normal price applies.

If a carry-over was expected but the conditional move changes no row, the transaction fails and no booking is created. This covers a simultaneous cancel and two simultaneous reschedules. If the event type or email changed, the old session is released in the same transaction and step 3 or 4 applies.

Seated cases:

| Case | Handling |
|---|---|
| Client moves to a time that already has a booking | Redemption moves in the same transaction as the seat |
| Client moves to an empty time | The seat is deleted before the new booking exists, so the redemption becomes `HELD` in that transaction and is consumed by `createBooking`, or released if it fails |
| Host moves the whole booking | Same booking id, so the redemption stays; its start time is updated |
| Host moves a booking that has already started | Redemptions are marked `settledAt` first, so they can never be returned |
| Seat not eligible for carry-over, moving to an existing booking | Refused unless a valid pack is selected, because this path has no payment step |

## R8. Emails, booking pages, calendars and webhooks

**Decision**: pack data travels in a separate `PackEmailContext` argument and never on `evt` (F9). It holds one block for the main attendee (title, sessions left, their own link), matched by exact email, and a title-only block for hosts. Everyone else gets nothing. Seated bookings have one block per pack seat.

- Webhook payloads get only `packPurchaseUid`, set after client metadata is spread so that it cannot be overridden. That uid is accepted nowhere as proof of access.
- The booking page shows "Paid with ..." and the balance only if the viewer has proof for the redemption's email. Hosts see the label only.
- Pack emails (purchased, running low, expiring) are sent as tasks. Each is claimed with a conditional timestamp update so that it is sent once. A task payload contains ids only; the link is built when the email is sent.
- Titles and names are length-limited and rejected if they contain control characters or URLs. Descriptions are shown as plain text (FR-047).

## R9. Routes

**Decision**:

| Page | Route |
|---|---|
| Owner and approver pages | `/event-types/packs/...` |
| Public sales page | `/[user]/packs/[slug]` |
| Checkout result, open link, manage pack | `/booking/packs/checkout/[token]`, `/booking/packs/open`, `/booking/packs/manage/[purchaseUid]` |

No new top-level route is added, so a user named `packs` keeps their profile, and `/[user]/packs` still opens an event type with that slug. `/[user]/packs/embed` would be captured by the new route, so a wrapper page passes it to the existing event type embed, and `embed` is a reserved pack address.

Pages under `/booking/packs` send `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` and `noindex`.

## R10. Coverage, approval and discovery

**Decision**: only event types that belong to a user (`teamId IS NULL` and `userId` set) can be covered. This matches what `getEventTypesPublic` shows on profiles. `PackCoverage.approvedByUserId` must equal the event type's **current** `userId` whenever coverage is checked, so a change of owner ends the approval without any extra code. Dynamic group bookings have no event type and cannot be covered.

After a decline or withdrawal, the pack owner may ask again once every 24 hours, which limits repeated requests.

Search needs at least 2 characters, returns at most 20 results, and selects only title, slug, length and the host's name, username and avatar.

## R11. Purchase limits must not reveal who bought a pack

**Conflict**: User Story 1, scenario 7 asks for a clear refusal when an email has reached the limit. FR-016 forbids revealing whether an address has a pack.

**Decision**: packs with a per-email limit ask the buyer to confirm their email **before** checkout, using R3. The clear message is then shown only to the owner of the address. This also prevents someone from blocking another person by starting checkouts in their name. Packs without a limit need no confirmation.

The limit counts active and closed purchases and unexpired checkouts, while the pack row is locked. Manual additions by the owner may exceed it but are counted.

**Trade-off**: one extra step for buyers of limited packs. Product should confirm it together with spec decisions 1 to 3.

## R12. Feature switch and metrics

**Decision**: a `session-packs` row in `Feature`, seeded disabled, and checked in services with `checkIfFeatureIsEnabledGlobally`. When off, all pack endpoints and new reservations are refused. Settlement, release and carry-over continue. General availability turns the row on with a later migration.

FR-052 metrics are calculated from the pack tables by an admin-only query. No analytics service is added.

## R13. Decisions on points the spec leaves open

- A pending request rejected **after** its start time does not return the session, as with FR-034. The owner can add it back.
- A pack covers the whole price, including paid booking-form options.
- Validity is counted in 24-hour days from activation.
- "Running low" is sent only if the balance is exactly 1 after a change. A series that goes from 3 to 0 sends nothing.
- When the switch is off, holders and pack owners cannot open pack pages, because FR-048 says lookups are refused.
