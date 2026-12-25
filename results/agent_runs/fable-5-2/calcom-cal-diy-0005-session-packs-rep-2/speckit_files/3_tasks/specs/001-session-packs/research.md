# Phase 0 Research: Session Packs

**Feature**: `001-session-packs` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions, so every open point below was decided from the spec and from what the repository actually contains. Items that a stakeholder should confirm are collected under [Open points for review](#open-points-for-review). File references are to this checkout.

## Findings in the repository that shape the design

| # | Finding | Where | Consequence |
|---|---------|-------|-------------|
| F1 | The Stripe payment webhook route is a stub that returns 404 ("Payment webhooks are not available in community edition"). PayPal, Alby, BTCPay and HitPay webhooks are live. | `apps/web/pages/api/integrations/stripepayment/webhook.ts`, `apps/web/pages/api/stripe/webhook.ts` | The spec's dependency on "the existing payment apps and their payment confirmation handling" does not hold for Stripe. See R4. |
| F2 | `Payment.bookingId` is a required column and `IAbstractPaymentService.create()` takes a `bookingId`; `handlePaymentSuccess` is written around a booking. | `packages/prisma/schema.prisma` (`model Payment`), `packages/types/PaymentService.d.ts`, `packages/app-store/_utils/payments/handlePaymentSuccess.ts` | A pack purchase has no booking, so it cannot reuse `Payment` or the existing payment service methods. See R3. |
| F3 | A booking is written inside `prisma.$transaction` in `saveBooking`; on reschedule the same transaction sets the original to `CANCELLED` with `rescheduled: true`. An additional seat is written inside `prismaClient.$transaction` in `createNewSeat`. | `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts` | A session can be taken in the same transaction as the booking or seat (FR-027). See R1. |
| F4 | On reschedule the new booking inherits `paid` from the original and the payment step is skipped when `originalRescheduledBooking.paid` is true. `findOriginalRescheduledBooking` accepts originals in status `CANCELLED`. | `createBooking.ts` (`newBookingData.paid = originalRescheduledBooking.paid`), `RegularBookingService.ts` (`bookingRequiresPayment`), `BookingRepository.findOriginalRescheduledBooking` | Without a change, rescheduling a pack booking whose session was already returned would produce a new paid booking with no session. See R2. |
| F5 | Bookings become cancelled or rejected in several separate places, not one. | See the table in R2 | Every one of them needs the same idempotent "return the session" call (FR-034). |
| F6 | No job rejects or expires unconfirmed bookings (only `apps/web/app/api/cron/bookingReminder`). | `apps/web/app/api/cron/` | "Lapses unconfirmed" has no existing event to hook; a sweep is needed. See R2. |
| F7 | The booking request's `metadata` is `z.record(z.string())` and is stored on the booking as sent. | `packages/features/bookings/lib/bookingCreateBodySchema.ts`, `createBooking.ts` | "Paid with a pack" must never be read from `Booking.metadata` (FR-030). See R1. |
| F8 | The one-time code for booker email verification is a stateless TOTP (15-minute step) derived from the email and `CALENDSO_ENCRYPTION_KEY`, sent by `sendEmailVerificationByCode`, checked by `verifyCodeUnAuthenticated` with the `core` limiter (10 per 60 s per email). | `packages/features/auth/lib/verifyCodeUnAuthenticated.ts`, `packages/features/auth/lib/verifyEmail.ts`, `packages/trpc/server/routers/viewer/auth/sendVerifyEmailCode.handler.ts` | Reusable for FR-020(c), with tighter limits. See R5. |
| F9 | Rate limiting goes through `checkRateLimitAndThrowError` (Unkey). Without `UNKEY_ROOT_KEY` the limiter allows everything. | `packages/lib/rateLimit.ts` | Limits required by the spec are only effective on instances that configure Unkey. See R8. |
| F10 | Instance-wide switches are rows in `Feature`, typed in `AppFlags`, seeded by migration, read with `FeaturesRepository.checkIfFeatureIsEnabledGlobally`, and toggled by the admin at `/settings/admin/flags`. | `packages/features/flags/config.ts`, `packages/features/flags/features.repository.ts`, `packages/prisma/migrations/20251201113559_add_booking_audit_feature_flag/` | FR-049 uses this unchanged. |
| F11 | `BookingAudit` is keyed by `bookingUid`, is written asynchronously through a tasker, and is itself behind the `booking-audit` flag. | `packages/prisma/schema.prisma` (`model BookingAudit`), `packages/features/booking-audit/` | It cannot hold purchase-level records or guarantee them. See R9. |
| F12 | Top-level route names are not reserved against usernames; a static top-level route simply wins over `/[user]`. `/[user]/[type]` and `/[user]/[type]/embed` exist. | `apps/web/app/(booking-page-wrapper)/[user]/`, `apps/web/pagesAndRewritePaths.ts` | New top-level or `/[user]/packs` routes would shadow a user or event type called "packs". See R7. |
| F13 | Who may edit an event type is decided inline in `eventOwnerProcedure` (owner, assigned user, or team admin/owner). | `packages/trpc/server/routers/viewer/eventTypes/util.ts` | `packages/features` cannot import from `packages/trpc`; the rule has to be available in `packages/features`. See R6. |
| F14 | A recurring booking is a loop of separate `createBooking` calls, one transaction each. | `packages/features/bookings/lib/service/RecurringBookingService.ts` | A series is not atomic today. See R1. |
| F15 | `.specify/memory/constitution.md` is the unfilled template. | `.specify/memory/constitution.md` | No ratified gates; `CLAUDE.md` and `agents/rules/` are used as the gates. |

## R1. Taking a session atomically with the booking (FR-025 to FR-032)

**Decision**: The booking request gains one optional field, `sessionPackPurchaseUid`. Proof that the booker controls the email is never taken from the request body; the web booking endpoints resolve it server-side (session and cookie) and pass it in `bookingMeta`. In `RegularBookingService`:

1. Right after `getPaymentAppData`, if a pack is named, `SessionPackRedemptionService.assertUsable()` runs every FR-025 check without locking. Any failure throws `ErrorWithCode(ErrorCode.SessionPackNotUsable)`, surfaced as "This pack can't be used for this booking." It gives one message for every cause, including an unknown identifier.
2. If usable, the request's `paymentAppData` is replaced by a zero-price value so every existing price branch (`bookingRequiresPayment`, `getRequiresConfirmationFlags`, seat payment in `createNewSeat`) behaves as for a free event, and the booking is created with `paid: true`. All other event type rules run unchanged (FR-029).
3. `createBooking` and `createNewSeat` accept an optional `inTransaction(tx, created)` callback. The service passes one that calls `SessionPackRedemptionService.take(tx, ...)`: lock the purchase row (`SELECT ... FOR UPDATE`), re-run the FR-025 checks under the lock, increment with a guarded statement (`sessionsUsed = sessionsUsed + 1 WHERE status = 'ACTIVE' AND not expired AND sessionsUsed < sessionsTotal`), insert the `SessionPackUse` row and the audit row. If the guarded update touches no row, it throws and the whole transaction, booking included, rolls back.
4. A database `CHECK (0 <= sessionsUsed AND sessionsUsed <= sessionsTotal)` backs the invariant independently of application code (FR-028).

The record that a booking was paid with a pack is the `SessionPackUse` row and nothing else. `Booking.metadata` is never read for it, so a forged request cannot imitate it (FR-030, F7).

**Rationale**: The existing transactions (F3) are the only place where "booking exists" and "session taken" can be made one fact. A callback keeps the bookings slice unaware of pack internals and keeps Prisma out of the new service (the repository receives `tx`).

**Recurring (FR-031)**: The Booker caps occurrences at sessions left. `RecurringBookingService` refuses the whole request before creating anything if the number of occurrences exceeds sessions left, then each occurrence takes one session in its own transaction as above. If a concurrent booking uses up the pack mid-series, the loop stops, the occurrences already created stay, and the response says how many were booked. No more pack-paid occurrences than sessions left can ever exist.

**Seats (FR-032)**: `SessionPackUse` carries the seat's `referenceUid` as a plain string (seat rows are deleted on cancel), so each seat's session is taken and returned on its own. For seated events `Booking.paid` is not used as the pack signal.

**Alternatives considered**:
- *Record the use after the booking (PRD FR-14)*: rejected by the spec; double-spend and unrecorded uses.
- *Advisory or Redis lock around the booking*: unnecessary once the take is inside the transaction, and Redis is optional on self-hosted instances.
- *Reserve all sessions of a recurring series up front*: makes the series all-or-nothing but adds a reserved state and cleanup for a race that only occurs when two clients spend the same pack at the same instant. Deferred.
- *Proof of email in the request body*: forgeable; rejected.

## R2. Returning and moving sessions (FR-034 to FR-037)

**Decision**: One service, `SessionPackUseService`, with two idempotent operations that take a transaction client.

- `returnForBooking({ bookingId, seatReferenceUid?, reason })`: `UPDATE SessionPackUse SET status = 'RETURNED' WHERE ... AND status = 'IN_USE' RETURNING purchaseId`; for each row returned, `sessionsUsed = sessionsUsed - 1 WHERE sessionsUsed > 0`; audit row. A second call finds no `IN_USE` row and does nothing.
- `moveOnReschedule({ originalBookingId, newBookingId, newEventTypeId })`: allowed only if the original has an `IN_USE` row, the original's start time is in the future, and the pack covers the new event type. It marks the old row `MOVED` and inserts a new `IN_USE` row pointing at it, without touching `sessionsUsed`. Purchase status and expiry are deliberately not checked (FR-037).

One row per booking with a terminal `MOVED` state, instead of re-pointing a single row, keeps a durable mark on every booking that was ever pack-paid. That mark is what closes F4: when the original booking has any `SessionPackUse` row, `paid` is not inherited and the existing "original was paid, skip payment" shortcut is not taken. Either the session moves, or the new booking is an ordinary new booking (new session under FR-025, or normal payment), and the original's session, if still held and not yet started, is returned as for a cancellation.

Call sites (F5), each in the same transaction or immediately next to the status write:

| Route | File | Action |
|-------|------|--------|
| Cancel by client or host, single | `packages/features/bookings/lib/handleCancelBooking.ts` | return if start time is in the future |
| Cancel remaining or subsequent recurring | same (`bookingRepository.updateMany`) | return for each future occurrence |
| Cancel one seat | `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts` | return that seat's session only |
| Last attendee leaves a seated booking | `packages/features/bookings/lib/handleSeats/lib/lastAttendeeDeleteBooking.ts` | return |
| Host declines, single and recurring | `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` | return (no start-time condition) |
| Host requests reschedule | `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts` | return |
| Reschedule, non-seated | `packages/features/bookings/lib/handleNewBooking/createBooking.ts` | move, else return + new booking |
| Reschedule of a seat by the attendee | `packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts` | move by seat |
| Owner merges two seated bookings | `packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts` | move each seat |
| Owner moves a seated booking in place | `.../owner/moveSeatedBookingToNewTimeSlot.ts` | nothing (same booking row) |
| Managed-event cancellation in `BookingRepository` (the method that writes `status: CANCELLED` with `tx`) | `packages/features/bookings/repositories/BookingRepository.ts` | return |
| Unconfirmed booking whose start has passed (F6) | new daily maintenance job | return, reason `LAPSED` |
| Booking row deleted (for example host account deletion) | same job | return orphaned `IN_USE` rows |

`handleDeleteCredential.ts` cancels only unpaid bookings, so pack bookings are not affected; it is listed here so it is not rediscovered later.

To catch a route added in future, the maintenance job also compares `sessionsUsed` with the count of `IN_USE` rows per purchase and logs any difference, and an integration test drives every route in the table.

**Rationale**: A single idempotent primitive called from every route is the only way to satisfy "exactly once, whichever route" without restructuring cancellation.

**Alternatives considered**:
- *Database trigger on `Booking.status`*: cannot tell a reschedule from a cancellation without application context, and cannot see seats.
- *Hook into `BookingEventHandlerService` / booking audit events*: asynchronous and behind a flag (F11); not exactly-once.
- *Re-point one use row on reschedule*: loses the mark on the original booking, reopening F4.

## R3. Payment records for purchases (FR-011, FR-014)

**Decision**: A dedicated `SessionPackPayment` table and a small provider interface for packs, `SessionPackCheckoutProvider`, declared in `packages/types` and implemented per payment app in `packages/app-store/<app>/lib/SessionPackCheckout.ts`:

- `createCheckout({ amount, currency, purchaseUid, buyer, credentialKey, returnUrl })` returns the provider's payment identifier, the receiving account derived from the owner's credential, and what the browser needs to pay.
- `fetchPaymentState({ externalId, credentialKey })` returns the authoritative state from the provider's API: paid or not, amount, currency, receiving account.
- `parseNotification({ rawBody, headers })` verifies a provider notification and returns only the payment identifier it refers to.

The purchase snapshots sessions, price, currency and validity when checkout starts (FR-014; a later edit of the pack does not change a checkout in progress).

**Rationale**: F2. Making `Payment.bookingId` optional would touch every reader of `Payment` (refunds, no-show fees, webhooks, API v2 output) for no benefit to them.

**Alternatives considered**:
- *Nullable `Payment.bookingId`*: wide blast radius across existing payment code.
- *A hidden placeholder booking per purchase*: pollutes bookings lists, availability and webhooks.

**Scope decision**: v1 ships providers for Stripe and PayPal, plus `mock-payment-app` outside production for automated tests. Alby, BTCPay and HitPay are selectable only once their provider is added; each is a small follow-up of the same shape. The payment-app selector lists only installed apps that have a provider and support the pack's currency (FR-003).

## R4. Confirming a payment (FR-012, FR-013)

**Decision**: Activation is done by one function, `SessionPackPurchaseService.activateIfPaid(purchaseId)`, which always asks the provider (`fetchPaymentState`) and activates only when the provider reports the payment as paid and its amount, currency and receiving account equal the values stored on `SessionPackPayment` at checkout. The state change is `UPDATE ... SET status = 'ACTIVE' WHERE status = 'AWAITING_PAYMENT'`; only the call that changes the row sets the expiry and sends the Pack purchased email, so repeats do nothing.

It is triggered by:

1. A new, pack-only notification endpoint per provider, `/api/session-packs/payment/[app]/webhook`. The notification is verified (Stripe signature with `STRIPE_WEBHOOK_SECRET_APPS`, PayPal's verify-webhook call as in `packages/app-store/paypal/api/webhook.ts`) and used only to learn which payment to re-check.
2. A reconciliation task scheduled when checkout starts (a few attempts over the first hour) through the existing tasker (`packages/features/tasker`, run by `/api/tasks/cron`).

The "Pack purchased" screen only reads the purchase's status. Opening it, with or without paying, triggers nothing.

**Rationale**: Because of F1 there is no working Stripe confirmation to extend. The stub is a deliberate edition decision for booking payments, so it is left as it is; packs get their own endpoint that handles only pack payments. Reading the amount, currency and account from the provider rather than from a notification body means a forged or replayed notification cannot activate anything, and the reconciliation task means a purchase still activates on an instance whose admin has not configured the provider webhook.

**Alternatives considered**:
- *Re-enable the stubbed Stripe booking webhook*: changes behaviour of paid bookings for the whole edition; out of scope and not ours to decide.
- *Activate from the return URL*: forbidden by FR-012.
- *Trust the notification payload's amount*: weaker than asking the provider.

## R5. Showing that an email address is the booker's (FR-018 to FR-024, FR-026)

**Decision**:

- **Signed in (a)**: the session user's primary email, when verified, and their verified secondary emails count as confirmed.
- **From Manage pack (b)**: "Book with this pack" posts the Manage token and the chosen buyer or member email to a route that creates a confirmation **scoped to that one purchase**, valid 24 hours, then redirects to the event type with name and email prefilled. Scoping matters: otherwise a holder could add someone else's address as a member of their own pack and use the result to see that person's other packs.
- **One-time code (c)**: the existing code email and check (F8) are reused behind pack-specific limits (R8). Success creates an unscoped confirmation valid 30 days.

Confirmations are rows in `SessionPackEmailConfirmation` keyed by the SHA-256 of a random browser token held in an `httpOnly`, `Secure` cookie (`SameSite=None; Partitioned` so that it can work inside the embed where the browser allows it; when it does not, the client confirms again, FR-024). The cookie is set only by Next route handlers, not by tRPC.

**Uniform Booker (FR-018)**: the public event data says only whether the event type is covered by any pack. If it is, every visitor sees the same "Use a session pack" control. Using it sends a code to the typed address whether or not that address holds a pack. Listing packs for an address returns an empty list both for "not confirmed" and for "no packs"; the only extra bit the client gets is whether *this browser* has confirmed *this address*.

**Rationale**: Reuses an existing, already-translated email and code path, adds no dependency, and server-side rows can be dropped when a buyer email is corrected.

**Alternatives considered**:
- *Stateless signed cookie*: no table, but cannot be revoked and needs a signing helper the repo does not already expose for this purpose.
- *Magic link instead of code*: breaks the embed flow and leaves the Booker.
- *Unscoped confirmation from Manage pack*: the cross-pack leak described above.

## R6. Coverage and consent (FR-006 to FR-009)

**Decision**: `SessionPackEventType` holds one row per pack and event type with a state: `OWNER_MANAGED`, `PENDING`, `APPROVED`, `DECLINED`, `WITHDRAWN`. An event type is covered when the row is `APPROVED`, or `OWNER_MANAGED` **and** the pack's owner can still manage the event type at that moment (checked live, so losing team admin rights ends coverage without a cleanup job).

"Can manage" is the rule in `eventOwnerProcedure` (F13), extracted to `packages/features/eventtypes/lib/canManageEventType.ts` so that both the tRPC procedure and the packs services use one definition.

Search for other hosts' event types returns only non-hidden, user-owned event types, the same set `getEventTypesPublic` shows on a profile, with only title, slug, host name, username and avatar. Coverage is evaluated at booking time, so changes apply to existing purchases immediately (FR-009).

**Alternatives considered**:
- *Per-host blanket consent ("this coordinator may cover any of my event types")*: fewer clicks but broader than the spec's per-event-type approval.

## R7. Addresses (edge case "Address clashes", FR-041)

**Decision**: No new top-level route and nothing new under `/[user]/...` (F12). All new pages live under top-level names that already exist and therefore already cannot be usernames:

| Page | Address |
|------|---------|
| Packs (host) | `/event-types/packs`, `/event-types/packs/new`, `/event-types/packs/[packId]` (Details, Valid for, Holders) |
| Coverage requests (instructor) | `/event-types/packs/requests` |
| Sales page | `/payment/packs/[user]/[pack]` |
| Pack purchased | `/payment/pack-purchased/[purchaseUid]` |
| Manage pack | `/payment/pack/[token]` |
| Packs tab on the profile | `/[user]?tab=packs` (a tab in the existing profile view; no new route) |

Static siblings of `/event-types/[type]` (numeric id) and `/payment/[uid]` (UUID) cannot collide with real values. Manage pack responds with `noindex` and `Referrer-Policy: no-referrer`, and unknown tokens get the same not-found page as any other miss.

This reads the spec's "sales page at the host's public address" as "an address that contains the host's username and is linked from the host's profile"; the literal `/[user]/packs/[pack]` would shadow `/[user]/packs/embed` for an event type called "packs".

**Alternatives considered**:
- *`/packs` and `/[user]/packs/...`*: the clash the spec forbids.
- *Reserve the username "packs"*: cannot be guaranteed for existing users on self-hosted instances.

## R8. Rate limits (FR-006, FR-016, FR-021, FR-041)

**Decision**: Use `checkRateLimitAndThrowError` with pack-specific identifiers:

| Action | Limiter | Identifier |
|--------|---------|------------|
| Send one-time code | `core` | per hashed email, and per hashed IP |
| Check one-time code | `core`, plus 5 failures per 15 minutes | per hashed email, and per hashed IP |
| Start checkout | `core` | per hashed IP, and per pack + hashed email |
| Open Manage pack (misses) | `core` | per hashed IP |
| Event type search | `core` | per user id |
| List packs for Booker | `common` | per hashed IP |

The 5-failures counter is kept on the confirmation attempt in the database so that it also works where Unkey is not configured (F9). The other limits depend on Unkey like every existing limit in the product.

## R9. Records (FR-050)

**Decision**: A dedicated append-only table, `SessionPackAudit`, written in the same transaction as the change it records, with the action, the actor, the purchase, the booking UID where relevant, and the used count before and after. Pack and purchase identifiers are stored as plain values so the trail survives deletions, following the reasoning already documented on `BookingAudit.bookingUid`.

**Rationale**: F11. The spec's success criteria (SC-005, SC-007) are verified from these records, so they cannot be best-effort or depend on another flag.

**Alternatives considered**: *Extend `BookingAudit`*: no booking for most pack actions; async; flag-gated.

## R10. Emails, booking pages and webhooks (FR-040, FR-046 to FR-048, FR-051)

**Decision**:

- `CalendarEvent` gains only `sessionPackPurchaseUid`. Pack title, balance and the Manage link are never put on the calendar event, because that object is handed to calendar integrations, apps and webhook payloads.
- The "Paid with pack" block of booking emails is resolved per recipient when emails are built: main booker gets title and sessions left, plus the Manage link only if the main booker is the buyer; hosts get the title; every other attendee gets the label only.
- The Manage token is stored twice: a SHA-256 hash for lookup, and encrypted with `symmetricEncrypt` (`packages/lib/crypto.ts`) so that it can be placed in the buyer's later emails. Replacing the link overwrites both.
- New emails: Pack purchased, Pack running low, Pack expiring, Pack members changed (to the buyer), Coverage requested (to the event type's managers).
- The booking page shows "Paid with pack"; title and sessions left are added only when the viewer's browser has a confirmation for the main booker's email or the viewer is the signed-in host.
- Webhook payloads for booking-created include `sessionPackPurchaseUid`; no new trigger.
- Emails are sent after the transaction commits; a failed email never undoes a booking or an activation.

## R11. Background work (FR-016, FR-048, R2)

**Decision**: One cron route, `apps/web/app/api/cron/session-packs/route.ts`, guarded by `CRON_API_KEY` like the existing cron routes and registered in `apps/web/vercel.json` to run hourly. It: deletes purchases left `AWAITING_PAYMENT` for more than 24 hours, sends Pack expiring once for purchases within seven days of expiry with sessions left, returns sessions for lapsed unconfirmed and orphaned bookings, deletes expired email confirmations, and logs any drift between `sessionsUsed` and `IN_USE` rows. Pack running low is sent at the moment a take leaves exactly one session, at most once per UTC day per purchase.

**Alternatives considered**: *Trigger.dev scheduled task*: documented in `agents/rules/patterns-trigger-dev.md`, but optional for self-hosted instances; the cron route works everywhere the existing ones do.

## R12. Other decisions

- **Email comparison (FR-052)**: buyer and member emails are stored trimmed and lower-cased; inputs are normalised the same way before any comparison. Plus-addressing is not collapsed.
- **Per-email purchase limit (FR-015)**: checked when checkout starts, counting purchases that were ever activated. Two simultaneous checkouts by the same address can both complete; the spec calls this a sales rule, not a security control.
- **Feature switch (FR-049)**: flag `session-packs`, seeded disabled. Every pack router procedure, page, public endpoint and the redemption service check it; a booking request naming a pack while it is off is refused. Turning it on by default at GA is a one-line migration at that time.
- **Packs in the navigation**: shown when the flag is on and the user has an installed payment app, or has coverage requests or approvals to manage.
- **Payment app removed**: `SessionPack.credentialId` is set to null by the database; a pack without a credential, or without any covered event type, is off sale.
- **Owner account deletion**: follows the existing cascade; the delete-account dialog shows the number of active purchases as a warning.
- **API v2 and atoms**: out of scope. The API booking schemas do not accept `sessionPackPurchaseUid`, and API callers pass no email proof, so a pack can never be spent through them.
- **Money**: smallest currency unit as an integer, as `Payment.amount`.
- **Dates**: `date-fns` and native `Date`; Day.js only where the Booker already uses it.

## Open points for review

1. **Stripe confirmation (R4, F1)**. Packs sold through Stripe need either the new pack webhook endpoint configured in Stripe by the instance admin, or they activate through reconciliation within minutes. Whether paid bookings through Stripe are meant to work at all in this edition is outside this feature but should be raised.
2. **Payment apps in v1 (R3)**: Stripe and PayPal only.
3. **Sales page address (R7)**: `/payment/packs/[user]/[pack]` instead of an address directly under `/[user]`.
4. **Reschedule after coverage was withdrawn (R2)**: follows FR-036 literally; the session does not move, the original's session is returned, and the new booking is paid normally or with a covering pack.
5. **Partial recurring series under contention (R1)**.
6. **Rate limits without Unkey (R8, F9)**.
7. **Schema change and multi-package change**: `CLAUDE.md` lists both under "Ask first". The feature cannot be built without them; they need explicit approval before the first pull request merges.
