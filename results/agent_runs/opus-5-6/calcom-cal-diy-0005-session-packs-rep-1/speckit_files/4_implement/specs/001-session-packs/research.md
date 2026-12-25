# Phase 0 Research: Session Packs

All findings below were read from this repository at `ae027bb70e`. Nothing was executed: dependencies are not installed in this checkout. No `NEEDS CLARIFICATION` items remain.

## Findings that shape the design

| # | Finding | Where | Consequence |
|---|---|---|---|
| F1 | The Stripe payment webhook is a stub that always returns 404, and the Stripe component was removed from the payment page. Stripe cannot complete any payment here today. | `apps/web/pages/api/integrations/stripepayment/webhook.ts`, `payment/[uid]/PaymentPage.tsx` | Packs need their own Stripe checkout and confirmation (R5) |
| F2 | `Payment.bookingId` is required, and every payment service loads a booking | `packages/prisma/schema.prisma`, `packages/app-store/*/lib/PaymentService.ts` | Pack payments cannot reuse `Payment` or `IAbstractPaymentService.create` (R5) |
| F3 | Rescheduling copies `paid` from the original booking, including one already cancelled by Request reschedule | `handleNewBooking/createBooking.ts:233`, `RegularBookingService.ts:2188` | Left alone, a returned session would still give a free booking (R3) |
| F4 | A price above 0 forces a booking to `PENDING` | `getRequiresConfirmationFlags.ts` | Pack bookings must be evaluated at price 0 (R3) |
| F5 | Rescheduling sets the original to `CANCELLED` | `createBooking.ts:254-266` | Returning sessions on status change alone is wrong (R4) |
| F6 | The confirm handler rejects only `ACCEPTED` bookings, so a cancelled or rejected booking can be confirmed | `confirm.handler.ts:178` | Needs a guard for pack bookings (R4) |
| F7 | The rate limiter allows everything when `UNKEY_ROOT_KEY` is unset, or when Unkey errors or times out | `packages/lib/rateLimit.ts` | It cannot satisfy FR-017 on its own (R7) |
| F8 | Email codes are stateless TOTP with no attempt counter | `verifyCodeUnAuthenticated.ts` | Cannot satisfy "stop after 5 wrong attempts" (R6) |
| F9 | `CalendarEvent` is spread into webhook payloads and passed to calendars | `RegularBookingService.ts`, `handleSeats.ts` | Personal links and balances must never be placed on it (R8) |
| F10 | A paid booking with no `Payment` shows an "error collecting card" badge | `apps/web/components/booking/BookingListItem.tsx:615` | Must become "Paid with pack" |
| F11 | A profile with exactly one public event type redirects to it | `apps/web/server/lib/[user]/getServerSideProps.ts` | The Packs tab would never be seen (R9) |
| F12 | Seats are deleted on cancellation; an attendee moving to an empty slot loses the old seat and gets a new one | `cancelAttendeeSeat.ts`, `attendeeRescheduleSeatedBooking.ts` | Redemptions cannot use a cascading foreign key to seats (R4) |
| F13 | API v2 builds `RegularBookingService` with its own NestJS wiring | `apps/api/v2/src/lib/services/regular-booking.service.ts` | A new dependency must be added in both places |

## R1. Where the code lives

- **Decision**: A new vertical slice, `packages/features/session-packs/`, with repositories, services and DI modules. tRPC routers are in `packages/trpc`, UI in `apps/web/modules/session-packs`.
- **Rationale**: Matches the repository's vertical slice, repository and DI rules; `packages/features` may not import tRPC.
- **Alternatives**: Extending `packages/features/bookings` (mixes sales with bookings); an app-store app (packs are not an integration).

## R2. Counting sessions without overspending

- **Decision**: Store `sessionsTotal` and `sessionsLeft` on the purchase. Taking *n* sessions is one conditional update: status active, not expired, `sessionsLeft >= n`, decrement by *n*. Zero rows updated means refusal. A database check keeps `0 <= sessionsLeft <= sessionsTotal`. Used sessions are `total - left`.
- **Rationale**: PostgreSQL re-evaluates the condition after waiting for the row lock, so concurrent requests cannot overspend. Prisma can express it with `updateMany`, with no raw SQL. Storing "used" instead would need a comparison of two columns plus *n*, which Prisma cannot express.
- **Alternatives**: Counting redemption rows (races without serializable isolation); advisory or Redis locks (another component that can fail).

## R3. Taking a session when booking

- **Decision**: For a single booking or seat, take the session **inside the same database transaction that creates the booking or seat**. Add an optional `onCreatedInTransaction(tx, created)` callback to `createBooking` and `addSeatToBooking`. If the session cannot be taken, the callback throws and everything rolls back.
- **Decision**: A resolver runs before payment and confirmation logic and returns one *claim*: `none`, `spend`, `held` or `carry`. For any claim other than `none`, the handler uses a copy of `paymentAppData` with `price: 0`. That one substitution makes confirmation, credential checks and both payment blocks behave as for a free event, while Requires confirmation still applies.
- **Decision**: `paid` is set explicitly. If the original booking has any redemption, its `paid` value is never inherited; only a `carry`, `spend` or `held` claim marks the new booking paid. Bookings paid with money behave as today.
- **Decision**: Seated bookings never set `Booking.paid` from a pack, because that flag is shared by all seats. The seat's redemption is the record.
- **Decision**: The pack selection travels in `bookingMeta`, filled only by the two web booking endpoints. It is never read from `metadata` or `responses`, and API v2 never supplies it.
- **Rationale**: One transaction means an interrupted single booking leaves nothing to clean up.
- **Alternatives**: Hold, then confirm, for every booking (more states and a cleanup dependency for no benefit); recording afterwards (rejected in the spec).

**Series**: occurrences are created one at a time, so a series does need holds. All *n* sessions are taken up front as `HELD` rows; each occurrence turns one into `USED` in its own transaction; leftovers are released in a `finally` block. Holds last 10 minutes, renewed after each occurrence, and a 5-minute cleanup job keeps the worst case within 15 minutes. Expired holds for a purchase are also released whenever that purchase is looked up or spent. Every occurrence must have the same event type and email as the hold, because the request body carries them per occurrence.

**Existing-booking shortcut** (`RegularBookingService.ts:680`): it runs before a session is taken. With a pack selected, an existing booking that is still waiting for payment is ignored rather than returned, otherwise the client would be told they are booked when they are not. Any other existing booking is returned as today and uses no session.

## R4. Returning and moving sessions

- **Decision**: Two explicit operations, called at named places (listed in [contracts/booking-lifecycle.md](contracts/booking-lifecycle.md)): `release` for real cancellations and rejections, `carryOver` for reschedules. No database trigger or status listener.
- **Decision**: Both start with a conditional update of the redemption (`USED` to `RETURNED`, or `USED` to `MOVED`). Only the request that changes the row goes on, which makes repeats and races harmless.
- **Decision**: Carry-over leaves the old row as `MOVED` and creates a new `USED` row linked by a unique `carriedFromId`. The old row is needed so that a reused reschedule link is recognised as pack-paid (F3).
- **Decision**: Confirming a booking that has redemptions but no live one is refused (F6).
- **Decision**: Moving a seat after its session has started is refused for pack seats, because that code path has no payment step (FR-029).
- **Decision**: When two seated bookings are merged and the client already has a seat in the target, the duplicate seat's session is returned.
- **Decision**: A reconciliation job, every 5 minutes, returns `USED` sessions whose booking or seat was cancelled or deleted before its start, ignoring anything changed in the last 15 minutes so that it never races a reschedule. It also logs an error for any live pack-paid booking with no live session. It is a safety net; corrections are logged so missing calls are noticed.
- **Alternatives**: Prisma extension on status changes (cannot tell a reschedule from a cancellation, F5).

## R5. Taking payment

- **Decision**: Keep payment details on `PackPurchase` and add a small per-app adapter, `IPackCheckoutService`, with `createCheckout` and app-specific verification that yields a common `PackPaymentConfirmation`. One service, `PackPurchaseService.confirmPayment`, checks amount, currency, app and receiving account, then activates.
- **Decision**: Reuse each app's existing webhook URL, because PayPal, Alby and BTCPay register it when the host installs the app. When a handler finds no booking `Payment`, it looks for a pack purchase with that external id.

| App | Checkout | What counts as confirmation |
|---|---|---|
| Stripe | Hosted Checkout Session on the connected account | Signed `checkout.session.completed` with `payment_status = paid`, or `checkout.session.async_payment_succeeded`; `event.account` must match |
| PayPal | Order approval page | Our own server-side capture returning `COMPLETED`. Runs when the client returns, or on the signed `CHECKOUT.ORDER.APPROVED` webhook. Approval alone is not payment. |
| HitPay | Hosted payment request | HMAC-signed webhook with status `completed` |
| BTCPay Server | Hosted invoice | Signed `InvoiceSettled`, then the invoice is fetched to check amount. `InvoiceProcessing` is not accepted, unlike for bookings. |
| Alby | Lightning invoice shown on our page | Signed webhook with a matching settled invoice |
| Mock app | Not offered | It has no confirmation |

- **Decision (Stripe)**: Replace the stub at the documented URL with a handler for pack checkout events only, using the existing `STRIPE_WEBHOOK_SECRET`. Other verified events are acknowledged with 200 and ignored, because repeated 404s can make Stripe disable the endpoint. Stripe is offered for packs only if `STRIPE_PRIVATE_KEY` and `STRIPE_WEBHOOK_SECRET` are set. **Restoring Stripe for ordinary paid bookings is out of scope and remains broken.**
- **Rationale**: Adapters avoid making `Payment.bookingId` nullable, which would affect every payment consumer. Hosted pages avoid adding a card form or dependency.
- **Alternatives**: Nullable `bookingId`; a hidden booking per purchase (pollutes calendars, limits and reports).

## R6. Proving an email

- **Decision**: On first proof the browser gets a random 256-bit token in an `httpOnly` cookie. The database stores its SHA-256 hash with the proven email, a 90-day expiry and, for proof by link, the link used.
- **Rationale**: Server-side rows can be revoked. This matters: if a leaked link is replaced, browsers that already opened it must lose access too. A signed, self-contained cookie would stay valid for 90 days.
- **Decision**: The cookie follows `packages/lib/default-cookies.ts` (`SameSite=None; Secure` over HTTPS so embeds work) and adds `Partitioned` when set inside an embed. Pack endpoints that change data accept JSON only and check the `Origin` header.
- **Decision**: Codes are six random digits, stored as an HMAC, valid 15 minutes, five attempts, tied to the requesting browser. Tying them to the browser stops a third party from cancelling someone's code. The existing code email is reused.
- **Decision**: A code email is sent whether or not the address has a pack, and the response is always the same (FR-016). Lookup sends the email in a POST body so it does not reach URL logs.
- **Decision**: A signed-in user proves only addresses with a verification date (`User.emailVerified` or `SecondaryEmail.emailVerified`).
- **Decision (links)**: A link token is `<link id>.<HMAC of the id>`, with a key derived from `CALENDSO_ENCRYPTION_KEY`. It can be regenerated for each email without storing a secret. Opening it sets the cookie and redirects to a clean URL, so the token never reaches a page, referrer or analytics. Changing the encryption key invalidates all links.
- **Alternatives**: Existing TOTP (F8); storing encrypted tokens.

## R7. Rate limiting

- **Decision**: A small database-backed fixed-window limiter for pack endpoints, keyed by hashed IP and, where given, hashed email. Limits are in [contracts/trpc.md](contracts/trpc.md).
- **Rationale**: The shared limiter does nothing on instances without Unkey (F7), and FR-017 is a requirement for every instance.
- **Alternatives**: Requiring Unkey for the feature; Redis, which is optional here.

## R8. Emails, webhooks and calendars

- **Decision**: `CalendarEvent` gains only `packInfo: { title }`. Sessions left and the personal link are passed to the email functions as a separate argument and attached only to the copy addressed to the person who booked.
- **Decision**: Webhooks for created bookings gain an optional top-level `packPurchaseUid`, on all three paths that send them (direct, seated, after confirmation).
- **Decision**: Pack emails are sent after commit. A failure is logged and queued through the existing tasker; the queued payload holds ids only.
- **Rationale**: F9. Keeping private data off the shared object is safer than removing it in each consumer.

## R9. Pages and routes

- **Decision**: Sales page at `[user]/packs/[slug]`. Also add `[user]/packs/embed`, which renders the existing event type embed, because otherwise the new route would capture the embed of an event type whose slug is `packs`. `embed` is a reserved pack slug.
- **Decision**: Host and client pages live under `/session-packs`, not `/packs`, since a top-level route hides any user with that username. The interface still says "Packs". Check for a user named `session-packs` before release.
- **Decision**: A profile with one event type and at least one pack to show stops redirecting; without packs, and in embeds, it redirects as today. Embedded profiles do not show the tab.
- **Decision**: Checkout opens in a top-level window, because hosted payment pages refuse to be framed.

## R10. Who manages an event type, and which are visible

- **Decision**: Visible means: not hidden, not a team event type, owned by a user with a username. This matches `getEventTypesPublic`. Managed by means `EventType.userId`.
- **Rationale**: Public profiles list only personal event types, so the owner is the unambiguous approver. An assigned co-host cannot give away another person's paid time.

## R11. Feature switch

- **Decision**: Add `session-packs` to `AppFlags`, seeded disabled by migration, checked with `checkIfFeatureIsEnabledGlobally` in every pack service entry point. `release`, `carryOver`, cleanup and payment confirmation do not check it. A second migration enables it at GA.
- **Rationale**: A payment already in progress when the switch is turned off must still be honoured.

## R12. Testing

- **Decision**: Vitest unit tests for the claim resolver, payment checks and views; integration tests against PostgreSQL for everything about balances and concurrency, since mocks cannot show row locking; Playwright for the main journeys and the embed.
- **Decision**: End-to-end checkout uses Stripe events signed with a test secret, as `apps/web/playwright/fixtures/users.ts` already does.
