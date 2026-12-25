# Research: Session Packs

All decisions below resolve open design questions from the spec. No `NEEDS CLARIFICATION` remains. Decisions were made without a reviewer present and are listed so a human can overturn them.

## D-1 Guaranteeing "never over-redeem" (FR-016, FR-019, FR-020)

- **Decision**: Claim sessions with one conditional `UPDATE "PackPurchase" SET "sessionsUsed" = "sessionsUsed" + :n WHERE id = :id AND status = 'ACTIVE' AND ("expiresAt" IS NULL OR "expiresAt" > now()) AND "sessionsUsed" + :n <= "sessionsTotal"`. Zero rows updated means refuse. The `UPDATE` and the `PackRedemption` insert(s) run in one transaction. Add `CHECK ("sessionsUsed" >= 0 AND "sessionsUsed" <= "sessionsTotal")`. The claim runs **before** the booking is created, with `n` = occurrences or seats in the request.
- **Rationale**: Postgres row-level locking serialises concurrent `UPDATE`s on the same row, so the predicate is re-evaluated against the latest value. Concurrent claimers cannot both pass. A single `UPDATE` with `n` handles recurring and multi-seat requests atomically, which avoids the "each occurrence sees 1 left" trap. The `CHECK` constraint is a last line of defence against bugs.
- **Alternatives**: (a) Count `COUNT(*)` of redemptions then insert: racy under read committed. (b) `SELECT … FOR UPDATE` then update: correct but two round trips. (c) Recording after booking, as the PRD proposed: leaves the race window the spec forbids. (d) Serializable isolation with retries: heavier than a single-row conditional update.

## D-2 Failure between claim and booking creation (FR-016, FR-018)

- **Decision**: Redemptions start as `HELD` and become `USED` once the booking row exists and is linked (`bookingId` set). On any exception after the claim and before linking, `PackRedemptionService.compensate` returns the held sessions (decrement and mark `RETURNED`, audit entry). If compensation itself fails, the error is logged with the purchase id and a cron (`reconcile`) releases `HELD` redemptions older than 15 minutes that have no booking. If a booking exists but its redemption is still `HELD`, the cron promotes it to `USED`.
- **Rationale**: This keeps the invariant "a free booking is always counted" (the claim precedes the booking) and makes the reverse failure (counted but no booking) self-healing and visible.
- **Alternatives**: Distributed two-phase commit (unneeded, same database). Putting the claim inside the booking-creation DB transaction: `createBooking` is not one transaction today and the surrounding flow calls calendars and payments, so a long transaction would be unsafe.

## D-3 Return on every cancellation path (FR-023, FR-025, SC-004)

- **Decision**: One idempotent `PackRedemptionService.returnForBooking(bookingId | bookingUid, { seatReferenceUid? })`. It runs `UPDATE "PackRedemption" SET status='RETURNED' … WHERE status='USED' AND …` first. Only if a row changed does it decrement `sessionsUsed` (floor at 0) and write the audit entry. It is called after the status change from: `handleCancelBooking`, `requestReschedule.handler`, `confirm.handler` (reject/decline), seat cancellation and `lastAttendeeDeleteBooking`, `handleDeleteCredential`, the app-store reschedule helpers, and any other place that sets `CANCELLED` or `REJECTED`. A scheduled sweep (`/api/cron/session-packs/reconcile`) returns any `USED` redemption whose booking is `CANCELLED` or `REJECTED`, so unknown or future paths cannot lose a session. The call sites are found by `rg "BookingStatus.(CANCELLED|REJECTED)"` and are listed as tasks.
- **Rationale**: Idempotency by conditional status transition makes double cancel and simultaneous cancel return exactly once. The sweep makes the invariant eventually true even if a path is missed (G6, "no cancellation path may lose a session").
- **Alternatives**: A Prisma client extension on `booking.update/updateMany` (like `booking-idempotency-key`): central, but it cannot see raw SQL or `$transaction` internals reliably and hides side effects. A Postgres trigger on `Booking.status`: guarantees coverage but moves domain logic into SQL and complicates tests. Rejected in favour of explicit calls plus the sweep.

## D-4 Reschedule carry-over (FR-024)

- **Decision**: When a pack-paid booking is rescheduled, the new booking request carries the pack. In `RegularBookingService`, before the original booking is cancelled, one transaction sets the original redemption `USED → CARRIED_OVER` and inserts a new `USED` redemption with `carriedOver = true` and `carriedOverFromId`. `sessionsUsed` is not touched, so there is no extra claim. The later cancellation of the original finds no `USED` redemption and returns nothing. Cancelling the new booking later returns exactly one session.
- **Rationale**: Satisfies "net balance unchanged, history shows carry-over" and avoids the double-apply conflict the spec calls out. It also works when the pack has expired or been closed since, because carry-over claims no capacity.
- **Alternatives**: Return then re-claim (fails when 0 left or expired; racy). Skip redemption bookkeeping for reschedules (loses history).

## D-5 Proving control of an email without accounts (FR-013, SC-005)

- **Decision**: Reuse the booker email-verification flow: `sendVerifyEmailCode` and `verifyCodeUnAuthenticated` (TOTP, 15-minute step, existing rate limiting). A new public procedure `verifyPackEmail` verifies a code and sets an HMAC-signed (key derived from `NEXTAUTH_SECRET`), HttpOnly, SameSite=Lax session cookie `cal-pack-proof` that holds hashed emails and an issue time (max age 24 h, session scoped). `lookupForBooker` returns details only for emails present in a valid proof. For an unverified email it returns the same `{ verified: false }` shape whether or not packs exist. The "a pack may be available" hint is shown whenever the event type is covered by an active pack, and depends on the event type, not on the email. The booking request also accepts a fresh `verificationCode` for the pack email as an alternative to the cookie, and the server re-checks one or the other on every pack booking. Event types that already require booker email verification do not need a second prompt: the same successful verification feeds both.
- **Rationale**: Reuses an audited mechanism and adds no accounts. Stateless signed cookie means no new table. The identical unverified response prevents enumeration.
- **Alternatives**: Magic link to the Manage URL only (no booking-time lookup, defeats "no code"). Server-side proof table (extra storage, no benefit). Showing packs on email entry alone (violates G3).

## D-6 Selling through existing payment apps (FR-007, FR-008)

- **Decision**: Payment apps create charges via `IAbstractPaymentService.create(payment, bookingId, …)` and all webhooks key on `Payment.bookingId`. Add a non-breaking `createPackPayment(...)` capability, advertised by a `supportsPacks` flag. `Payment.bookingId` becomes nullable and `Payment.packPurchaseId` (nullable, indexed) is added. In each app's success path, if the located payment has a `packPurchaseId`, it calls the pack port instead of `handlePaymentSuccess(bookingId)`. v1 ships Stripe and `mock-payment-app` (needed for tests). PayPal, Alby, HitPay and BTCPay are enabled when they implement the capability; apps that do not are not offered in the pack's payment-app select (matches the spec assumption "only apps that can charge a one-off amount").
- **Rationale**: Reuses credentials and webhook plumbing, so revenue goes to the owner (FR-008). Idempotent activation (`UPDATE … WHERE status='PENDING_PAYMENT'`, check rows) gives "activated at most once" and "single email".
- **Risk**: Making `bookingId` nullable widens a type used in many places. Mitigation: keep `Payment.bookingId` required for the booking code paths through a narrowed repository return type, and migrate call sites with `type-check:ci`. Recorded as a risk in tasks. The fallback, if the type fallout is too large, is a separate `PackPayment` table plus a lookup at the head of each webhook, with identical behaviour.
- **Alternatives**: A placeholder booking per purchase (pollutes bookings, calendars, webhooks). A pack-specific Stripe-only integration (ignores "payment app they already have installed").

## D-7 Calling pack logic from app-store without inverting dependencies

- **Decision**: `packages/app-store` may not import `packages/features`. Define a tiny port in `packages/lib/payments/packPaymentPort.ts` (`handlePackPaymentSuccess(paymentId, packPurchaseId)` and a registration function). `packages/features/session-packs` registers the implementation, and webhook entry points import the registration module at startup (web app bootstrap). If no implementation is registered the port logs an operator-visible error rather than silently dropping (spec edge case: "payment succeeds but purchase cannot be found").
- **Rationale**: Keeps the `lib → app-store → features` direction acyclic (`architecture-circular-dependencies`).
- **Alternatives**: Importing features from app-store (forbidden). Polling pending purchases (slow, spec wants confirmation within 2 minutes).

## D-8 Cross-host "Valid for" picker and consent (FR-003, FR-006)

- **Decision**: New procedure `searchPackEventTypes({ query, cursor })` returning public, non-hidden event types by host name, username or title, paginated, using `select`. Selecting an event type owned by the same team or organisation as the pack owner (or by the owner) creates a coverage row with consent `APPROVED`. Otherwise the row is `PENDING`. Only `APPROVED` rows count for lookup and booking. Event type owners see and decide on pending requests, and can opt out of already approved coverage, in a "Packs covering this event type" section and a Packs → Requests list. Opt-out sets `DECLINED`.
- **Rationale**: Implements the spec decision without a blank cheque on others' time. The UI reuses the existing event-type picker components.
- **Alternatives**: Allow any public event type (rejected by the spec). Restrict to own and team event types (drops the multi-practitioner partner need that the spec keeps through approval).

## D-9 Where the booking-form integration lives

- **Decision**: The booker adds an optional `sessionPack: { purchaseId }` in the booking request body (web booking route only). `RegularBookingService` gets one narrow branch, `if (packContext)`, in three places: (1) after validation and availability and before `createBooking`, perform claim or carry-over; (2) force `paid = true`, skip `handlePayment`, and drop price from the payment app data; (3) in the existing error path, compensate. All other booking rules (confirmation, limits, notice, seats, email verification) run before or independently, so FR-017 holds. The server never trusts the client for who the booker is: eligibility uses the validated `bookerEmail` from the request. The booking identifier of every redemption is attached to the redemption row, and the "Paid with pack" display derives from the redemption.
- **Rationale**: Minimal diff in a very large service, easy to review, and shared API v2 callers are unaffected because the field is optional and absent.
- **Alternatives**: A separate "book with pack" endpoint (duplicates booking logic). A decorator around `RegularBookingService` (cannot intervene between validation and creation).

## D-10 Recurring and seated bookings (FR-019, FR-020)

- **Decision**: `RecurringBookingService` computes `n` = number of occurrences and performs a single claim for `n` before creating any occurrence, creating one `HELD` redemption per occurrence uid. The booker caps the occurrence selector to `sessionsLeft`, and the server refuses a request above the balance with a clear message rather than truncating silently. For seats, `n` = seats requested in the request, one redemption per seat (`seatReferenceUid`), and cancelling a seat returns only that seat's redemption.
- **Rationale**: Atomic whole-request claim removes partial-failure states. A refusal is clearer for the client than truncation (spec allows either).

## D-11 Pack-paid booking identification and payload (FR-022, FR-031)

- **Decision**: Bookings stay unchanged in schema. `PackRedemption.bookingId` is the link. The bookings list, booking page and email builders look up a booking's redemption by `bookingId` (batched per page to avoid N+1) to render "Paid with pack". The webhook payload builder adds optional `packPurchaseId`. Organisers and instructors never receive holder lists or price. Their DTO carries only pack title and purchase id.
- **Rationale**: Avoids touching the hot `Booking` table. The optional payload field is additive for webhook consumers.

## D-12 Emails and schedules (FR-030, FR-031)

- **Decision**: Three new React email templates in `packages/emails`. Purchased: sent on activation, deduplicated by the atomic activation. Low balance: sent when a claim, return or adjustment results in `sessionsTotal - sessionsUsed = 1`, deduplicated by a `lowBalanceNotifiedAt` timestamp that is cleared when the balance rises above 1. Expiring: daily cron `/api/cron/session-packs/expiry` selects active purchases with `expiresAt` between now+7d and now+8d, sessions left, and `expiringNotifiedAt IS NULL`, then sends and stamps. Sends use the existing tasker so they never block booking. Booking emails get a "Paid with pack" block in place of the payment block (attendee and organizer templates).
- **Rationale**: Mirrors existing cron and tasker patterns (`apps/web/app/api/cron/*`).

## D-13 Feature switch (FR-033)

- **Decision**: Add `session-packs` to `AppFlags` and seed a `Feature` row (`enabled=false`, `type=RELEASE`) via migration, per `data-prisma-feature-flags`. The flag is evaluated through `FeaturesRepository` in `page.tsx` (never layout), in tRPC middleware for new routers, and in the booking-service guard. When off: no new sales and no new pack bookings. Cancellation returns and data remain. Flipping to default-on at GA is a data change.
- **Alternatives**: Per-user or team flags (spec forbids per-user settings).

## D-14 Reuse of the existing email-verification step on pack bookings

- **Decision**: If an event type requires booker email verification, the single verification covers both. `verifyCodeUnAuthenticated` is not re-run for the pack separately when the same email and code were just validated. The cookie path covers repeat bookings.
- **Rationale**: Keeps "as easy as a free event" (SC-002).

## D-15 Rate limiting

- **Decision**: Use `checkRateLimitAndThrowError` (type `core`) with identifiers: `packLookup:<ip hash>` and `packLookup:<email hash>` for lookup, `packManage:<ip hash>` plus `packManage:<code prefix hash>` for manage-code failures (counted on misses), and the existing `emailVerifyCode.<hash>` for code checks.

## D-16 Money and expiry arithmetic

- **Decision**: Store `price` as an integer in the smallest currency unit like `Payment.amount`, using the same currency options as paid event types. `expiresAt = activatedAt + validityDays` in UTC, computed in a service with `date-fns` `addDays`, not Day.js.

## D-17 Metrics (FR-035)

- **Decision**: Provide read-only SQL/Prisma aggregate methods on repositories (packs created, purchases per pack, pack share of bookings on covered event types, purchase-to-first-booking time, sessions expired unused) and an admin-only tRPC query. No new analytics pipeline.
