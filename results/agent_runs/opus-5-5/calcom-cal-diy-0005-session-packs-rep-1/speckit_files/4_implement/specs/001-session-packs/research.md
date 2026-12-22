# Research: Session Packs

**Feature**: `001-session-packs` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This document resolves every unknown in the plan's Technical Context. Each entry records the decision, why it was chosen, and the alternatives that were rejected. Nobody was available to answer questions, so every choice below is an informed decision taken by the planner (see the user instruction in the plan). Findings about the current codebase are cited with repo-relative paths so implementers can check them.

---

## R-0 Governing rules (constitution)

- **Decision**: `.specify/memory/constitution.md` is still an unfilled template. The project's binding engineering rules are `CLAUDE.md` and `agents/rules/*.md`, so the plan's Constitution Check uses those as gates.
- **Rationale**: These are the rules reviewers actually enforce (repository/DI pattern, `select` over `include`, no `as any`, `ErrorWithCode` outside tRPC, feature boundaries, translations, PR size, tests).
- **Alternatives considered**: Ratifying a constitution first via `/speckit-constitution`. Rejected because the user asked for this step only.

---

## R-1 Where the feature lives (vertical slice)

- **Decision**: Create a new slice `packages/features/session-packs/` with `repositories/`, `services/`, `di/`, `lib/` (pure helpers), `emails/` glue and tests. tRPC routers go in `packages/trpc/server/routers/viewer/sessionPacks/` (authed) and `packages/trpc/server/routers/publicViewer/sessionPacks/` (public). Web UI goes in `apps/web/modules/session-packs/` and routes in `apps/web/app/...`. Payment-provider adapters go in each payment app under `packages/app-store/<app>/lib/PackCheckoutService.ts`.
- **Rationale**: This follows `architecture-vertical-slices`, `architecture-features-modules` (no tRPC in `packages/features`) and `architecture-circular-dependencies`: features → app-store is allowed, app-store → features is not.
- **Alternatives considered**:
  - Putting packs under `packages/features/bookings`. Rejected: that slice is already very large, and packs are their own domain with their own lifecycle.
  - Putting the logic in `packages/app-store/_utils/payments`. Rejected: app-store must not depend on features.

---

## R-2 Atomic session reservation (FR-023, FR-024, FR-030, FR-032, SC-003)

**Finding.** In the regular booking flow, the only transaction is inside `packages/features/bookings/lib/handleNewBooking/createBooking.ts` (`saveBooking`), and callers can't reach it. Other writes run in their own transactions or outside one:

- The first seat's `BookingSeat` row is written at `RegularBookingService.ts:~1776`, outside any transaction.
- New seats are written in their own transaction (`handleSeats/create/createNewSeat.ts`).
- Recurring bookings call the regular handler once per occurrence (`RecurringBookingService.ts:73`) and have no rollback.

- **Decision**: Use **reserve → attach → (release on failure)**, enforced by the database.
  1. **Reserve.** Run one conditional UPDATE on the purchase. It increments `sessionsUsed` by `n` only while `status = 'ACTIVE'`, `expiresAt` is null or in the future, and `sessionsUsed + n <= sessionsTotal`. In the same transaction it creates `n` `SessionPackRedemption` rows with `status = RESERVED` and a `reservationId`. `n` is 1 for a booking or seat, and N for a recurring series.
  2. Run the existing booking flow.
  3. **Attach.** Once the booking or seat row exists, set the redemption to `USED`, set `bookingId` and `attendeeId`, and clear the reservation expiry.
  4. **Release on failure.** If the booking flow throws, a `finally`-style guard releases unattached reservations: they become `RELEASED` and `sessionsUsed` is decremented by the released count.
  5. **Crash safety net.** A reconciliation job releases `RESERVED` redemptions older than 15 minutes.

  A Postgres `CHECK ("sessionsUsed" >= 0 AND "sessionsUsed" <= "sessionsTotal")` constraint gives defence in depth.
- **Rationale**:
  - A single-statement conditional update is atomic under PostgreSQL row locking. Two concurrent bookings for the last session serialise on the row, and the second sees `0 rows updated`, so the booking is refused with the FR-023 message.
  - It works the same way across the regular, seat and recurring paths without restructuring `createBooking`'s private transaction.
  - It matches A-2: the reservation is part of accepting the booking and happens before the booking is confirmed to anyone, not a best-effort step afterwards.
- **Alternatives considered**:
  - **Adding an in-transaction callback to `createBooking.saveBooking`.** That is atomic for the regular path only. Seats (first seat outside the transaction, new seats in their own) and recurring series would still need a second mechanism. Rejected as two mechanisms for one invariant.
  - **`SELECT … FOR UPDATE` then check then update in app code.** Correct, but more code and a longer lock than the single conditional UPDATE. Rejected.
  - **Recording usage after booking (the PRD's FR-14).** Rejected by spec A-2.
  - **Serialisable isolation.** Retry storms under contention and not used elsewhere in the codebase. Rejected.

---

## R-3 Recurring series all-or-nothing (FR-030, A-7)

- **Decision**: For a recurring series, reserve `N = number of occurrences` in one conditional UPDATE before the per-occurrence loop in `RecurringBookingService`. Each occurrence's handler call receives a server-only `packReservation` and attaches exactly one RESERVED redemption.
  - If the reserve fails, the whole series is refused with the pack before any booking is created. Nothing is created and no session is used.
  - If the loop fails part-way for an unrelated reason (for example a slot that is no longer available), existing behaviour is kept: occurrences already created stand. The remaining reservations are released in the guard.
- **Rationale**: Satisfies "a series that does not fit in the remaining balance MUST be refused as a whole" without inventing booking rollback, which the current recurring flow does not have. The occurrence cap shown in the Booker (FR-030) is cosmetic; the server reserve is authoritative.
- **Alternatives considered**: Adding full series rollback. Out of scope, and it changes non-pack behaviour.

---

## R-4 Applying a pack inside the booking flow without breaking existing rules (FR-025, FR-026)

**Finding.** In `RegularBookingService.ts`:

- `getPaymentAppData` (~:664) provides the price.
- `getRequiresConfirmationFlags` sets `isConfirmedByDefault = !requiresConfirmation && price === 0`.
- `bookingRequiresPayment` (~:2185) then gates `handlePayment` (~:2293).

- **Decision**: Add a `SessionPackBookingService` that is injected into `RegularBookingService` through DI. The handler calls it at three points:
  1. **After input parsing, before the availability work.** `resolvePackForBooking({ sessionPackPurchaseUid, packAccessToken, bookerEmail, eventTypeId })` validates FR-023: flag on, token valid for the email, purchase active and unexpired, coverage approved, email is the buyer or a current member, balance > 0. On any failure it throws `ErrorWithCode` with the single i18n message `session_pack_cannot_be_used` (FR-023, Edge "reveals nothing").
  2. **After every existing check (availability, limits, minimum notice, seats capacity), right before `handleSeats`/`createBooking`.** Reserve one session, or attach the series reservation passed by the recurring service.
  3. **After the booking or seat row is created.** Attach the reservation.

  When a pack is applied, the handler treats the payment app price as `0`, sets `paid = true` on the created booking and never calls `handlePayment`. No `Payment` row is created (FR-025). `requiresConfirmation` still applies because the flag is evaluated with `price = 0` (FR-026). The PENDING booking holds a USED redemption, and rejection returns it (US2-5).
- **Rationale**: This is the minimal set of touch points in the existing handler, and the pack-specific branching lives in one injected service. That follows `patterns-factory-pattern` and `patterns-dependency-injection`.
- **Alternatives considered**:
  - **A separate `PackBookingService` subclassing `RegularBookingService`.** The handler is one large function, so subclassing would duplicate it. Rejected.
  - **Passing the pack via `reqBody.metadata`.** It is a string record that is persisted onto the booking and merged on reschedule, which pollutes booking metadata and is attendee-controlled. Rejected in favour of explicit body fields (see contracts).

---

## R-5 Proof of email control and the 24-hour browser session (FR-020, A-1, SC-005)

**Finding.** The existing booker email verification is a stateless 15-minute TOTP (`packages/features/auth/lib/verifyEmail.ts`, `verifyCodeUnAuthenticated.ts`). No token is issued after verification. The booking handler re-verifies the raw code.

- **Decision**: Introduce a **pack access token**: a compact JWS (HS256) signed with `jose` (already a dependency of `apps/web` and `packages/features/auth`). The key is derived from `NEXTAUTH_SECRET` with a `session-packs` context label.
  - **Claims**: `sub` = normalised email, `scope` = `"session-packs"`, `exp` = 24 h. Tokens minted from a Manage pack link also carry `pid` (the purchase uid).
  - **Minting**:
    - **`viewer.public.sessionPacks.verifyEmail({ email, code })`.** It reuses `verifyCodeUnAuthenticated`, so the existing code, rate limit and blocklist all apply, then returns a token. The Booker sends the code with the existing `sendVerifyEmailCode`.
    - **Manage pack page.** Opening the page mints a buyer token server-side, which counts as proof of control (FR-016).
  - **Storage and use**: The Booker keeps the token in `sessionStorage`, so it lasts for the browser session and works inside third-party embed iframes where cookies may be blocked. It is sent as `packAccessToken` with the booking request and with lookups.
  - **Single verification for event types that require it (US2-10)**: The Booker sends the same 6-digit code both as today's `verificationCode` and to `verifyEmail`, so one code entry satisfies both.
- **Rationale**: The token is stateless, needs no new table, and expires on its own. The server never trusts a typed email for pack access. Signing with an existing server secret avoids new environment variables.
- **Alternatives considered**:
  - **HttpOnly cookie.** Blocked in third-party embed iframes (Safari ITP, Chrome third-party-cookie phase-out). Rejected.
  - **A stored `PackVerificationSession` table.** Revocable, but adds writes and cleanup for little benefit given the 24 h lifetime. Rejected.
  - **Trusting the typed email, as the PRD did.** Rejected by spec A-1.

---

## R-6 Selling a pack through installed payment apps (FR-010, FR-011, A-19)

Findings from the codebase:

- **The payment service interface is booking-bound.** In `packages/types/PaymentService.d.ts`, `create`, `collectCard` and `afterPayment` all take a booking.
- **`Payment.bookingId` is required.** `schema.prisma` `model Payment`: `bookingId Int`.
- **Success handling needs a booking.** `handlePaymentSuccess` requires a booking, has no idempotency guard and does not check the amount.
- **The Stripe webhook is a 404 stub in this edition.** See `apps/web/pages/api/integrations/stripepayment/webhook.ts`. There is also no Stripe client-side payment form (`PaymentPage.tsx`: "StripePaymentComponent removed").
- **Other webhooks vary.** PayPal, HitPay, Alby and BTCPay have webhooks, but only some check the amount (Alby) or are idempotent (BTCPay).

- **Decision**: Add a **separate, optional provider capability** for packs and leave the booking payment path untouched.
  - **The interface.** `IPackCheckoutService` (new file `packages/types/PackCheckoutService.d.ts`) has three members:
    - `createCheckout({ amount, currency, purchaseUid, buyerEmail, buyerName, packTitle, successUrl, cancelUrl })` returns `{ externalId, redirectUrl }`.
    - `getCheckoutStatus(externalId)` returns `{ state: "paid" | "pending" | "failed", amount, currency }`.
    - `minimumAmount(currency)` returns a number.
  - **Implementations.** Each app implements `BuildPackCheckoutService(credential)` in `packages/app-store/<app>/lib/PackCheckoutService.ts`. A hand-written registry, `packages/app-store/_utils/payments/packCheckoutServices.ts`, maps app `dirName` to a lazy import. It does not touch `*.generated.ts` or the app-store CLI.
  - **Confirm by pulling, not trusting push.** A purchase is activated only after the server calls `getCheckoutStatus` on the provider API and gets `paid` with the exact `amount` and `currency` stored on the purchase (FR-011). There are three triggers, and all go through the same idempotent `SessionPackPurchaseService.confirmPayment(purchaseUid)`:
    - **Return URL.** The buyer is redirected back to `/api/session-packs/checkout/return?purchase=…`.
    - **Webhook nudge.** Where the app already has a webhook route, a pack-prefixed reference (`calpack_<purchaseUid>`) causes a call to `confirmPayment`. The webhook body is never trusted for amounts.
    - **Reconciliation cron.** Every 10 minutes it polls purchases in `AWAITING_PAYMENT` that are less than 24 h old.
  - **Idempotent activation.** `UPDATE … SET status='ACTIVE', activatedAt=now(), expiresAt=… WHERE uid=? AND status='AWAITING_PAYMENT'`. Only the call that changes a row sends the "Pack purchased" email and writes the audit entry (US1-5).
  - **Mismatch.** If the provider reports a paid amount or currency different from the purchase, the purchase is not activated, a `PAYMENT_MISMATCH` audit entry is written and the event is logged (Edge "Payment amount mismatch").
  - **Supported apps in v1.**
    - `stripepayment`: Stripe Checkout Session on the connected account (`stripe_user_id`), `mode: "payment"`, retrieved via `checkout.sessions.retrieve`. It works without the disabled webhook.
    - `paypal`: create an order, then capture it server-side on return and read the capture amount.
    - `hitpay`: payment request with a per-request redirect, then status via the API.
    - `mock-payment-app`: for development, unit/integration tests and E2E.
  - **Apps without the capability yet** (`alby`, `btcpayserver`) are not offered in the pack's payment-app picker. If a user's only payment apps lack the capability, **Packs** stays visible (the spec's rollout rule) but shows an empty state explaining which apps support packs.
  - **Minimum charge (FR-002).** Validated at save time against `minimumAmount(currency)`. Stripe uses its published per-currency minimums (USD 50, EUR 50, GBP 30, …); others use 1.
- **Rationale**:
  - Booking payments are used everywhere and have known gaps. Coupling packs to them would mean making `Payment.bookingId` nullable and changing every consumer.
  - Pull-confirmation is the only way to meet "exact amount and currency" and "idempotent" across providers whose webhooks are disabled, unsigned or don't carry amounts.
- **Alternatives considered**:
  - **Making `Payment.bookingId` nullable and reusing `handlePaymentSuccess`.** Large blast radius over booking code and API v1/v2 types, and it inherits the missing amount check. Rejected.
  - **Re-enabling the Stripe webhook.** Explicitly removed in this edition; out of scope.
  - **Supporting all six apps in v1.** Alby and BTCPay invoice flows need provider-specific invoice polling; they are deferred to a follow-up so v1 stays reviewable.
- **Spec impact**: This refines A-17/A-19 without contradicting them. Revenue still goes to the pack owner's own payment account (connected Stripe account, PayPal/HitPay credentials of the owner).

---

## R-7 Returning sessions on every cancellation path (FR-028, FR-029, SC-004)

**Finding.** There is no shared cancellation function. About ten paths write `CANCELLED`/`REJECTED` or delete rows:

- `handleCancelBooking` (single, seat, and recurring `updateMany`)
- `requestReschedule.handler.ts`
- `confirm.handler.ts` reject (single and recurring `updateMany`)
- `handleDeleteCredential.ts`
- user deletion (cascade)
- HitPay callback and payment-creation failure
- seat internals (`lastAttendeeDeleteBooking`, `combineTwoSeatedBookings`, `cancelAttendeeSeat`)
- app reschedule helpers (vital, wipemycalother)
- managed event reassignment

- **Decision**: Use two layers.
  1. **Explicit, idempotent return calls.** `SessionPackRedemptionService.returnForBookings({ bookingIds?, attendeeIds?, reason, actor })` runs one transaction:
     - `UPDATE "SessionPackRedemption" SET status='RETURNED', returnedAt=now() WHERE status='USED' AND (bookingId IN … OR attendeeId IN …) RETURNING purchaseId`
     - then decrements each purchase's `sessionsUsed` by its returned count and writes audit entries.

     A repeated call matches zero rows, so the balance changes only once (US3-6). This is called from:
     - `handleCancelBooking` (single, recurring series, seat)
     - `requestReschedule.handler.ts`
     - `confirm.handler.ts` reject (single and recurring)
     - `handleDeleteCredential.ts` bulk cancel
     - `cancelAttendeeSeat`
     - `lastAttendeeDeleteBooking`
     - HitPay cancel paths
     - managed event reassignment

     For bulk `updateMany` paths, booking ids are selected first using the same `where`.
  2. **Reconciliation sweep (safety net).** Every 10 minutes, the cron returns `USED` redemptions whose booking is `CANCELLED`/`REJECTED`, or whose booking row no longer exists (`bookingId` set to null by `onDelete: SetNull`), **and** that were not superseded by a reschedule. "Not superseded" means there is no booking with `fromReschedule = booking.uid` that holds a carried-over redemption. This catches paths added later and the app-store reschedule helpers (vital, wipemycalother) without modifying them.
- **Rationale**: Explicit calls give an immediate balance for the client (a cancelled session shows up at once). The sweep guarantees SC-004 even for paths nobody remembered. The conditional UPDATE makes both layers safe to run together.
- **Alternatives considered**:
  - **Hooking the Prisma extension that already observes all CANCELLED/REJECTED writes** (`packages/prisma/extensions/booking-idempotency-key.ts`). `updateMany` does not return ids, and it would hide business logic in the ORM layer, against `data-repository-pattern`. Rejected.
  - **Sweep only.** Up to a 10-minute delay before a cancelled session is spendable again, which is confusing. Kept only as the safety net.
  - **A DB trigger.** Business logic in SQL, untestable in Vitest/prismock. Rejected.

---

## R-8 Reschedule carry-over (FR-028, FR-031, A-4)

**Finding.** For non-seated events, `createBooking.saveBooking` cancels the original (`rescheduled: true, status: CANCELLED`) and creates the new booking in one transaction, copying `paid` and setting `fromReschedule = original.uid`. Seat reschedules move or delete attendees (`attendeeRescheduleSeatedBooking.ts`, `combineTwoSeatedBookings.ts`, `moveSeatedBookingToNewTimeSlot.ts`).

- **Decision**:
  - **Regular reschedule.** If the original booking holds a `USED` redemption, the pack service runs `carryOver(originalBookingId, newBookingId)` after the new booking is created. In one transaction it marks the old redemption `CARRIED_OVER` and creates a new `USED` redemption on the new booking with `carriedOverFromId`. `sessionsUsed` is unchanged.
    - Carry-over ignores purchase status and expiry (FR-031) and the feature flag (FR-039, A-20).
    - No new reservation is made, and `bookingRequiresPayment` is already false because the original was paid.
  - **Same-booking time moves** (`moveSeatedBookingToNewTimeSlot`): the redemption stays as is.
  - **Attendee moved to another seated booking**: `attendeeId` is preserved, and `bookingId` is updated in the same transaction as the move.
  - **Attendee re-created on an empty slot**: carry over by attendee before deletion.
  - **Merged bookings** (`combineTwoSeatedBookings`): `bookingId` is updated for moved attendees.
- **Rationale**: Each session is held by at most one active booking or seat (FR-028), and the reschedule cancellation is never treated as a return (A-4). The sweep's "superseded by reschedule" rule (R-7) prevents a race between the cancellation and the carry-over.
- **Alternatives considered**: Re-pointing the same redemption row to the new booking. That loses the history required by FR-040 and the spec's "carried over" flag. Rejected.

---

## R-9 Pack coverage of other users' event types and approvals (FR-005–FR-009, A-3)

**Finding.** The codebase has no in-app notification inbox. `packages/features/notifications/sendNotification.ts` is web-push only.

- **Decision**:
  - **Coverage rows.** `SessionPackCoverage` has a `status` enum `APPROVED | PENDING | DECLINED`.
    - The pack owner's own event types are inserted `APPROVED`.
    - Other users' event types are inserted `PENDING`.
    - Declining sets `DECLINED`.
    - Withdrawing later sets `DECLINED` with `withdrawnAt`.
  - **"Notified in-app (and by email)".** It has two parts:
    - **In-app.** A **Requests** tab in the **Packs** area lists coverage requests for event types the viewer owns, with Approve/Decline actions. A badge count comes from `viewer.sessionPacks.coverageRequests.count`.
    - **Email.** A `PackCoverageRequestEmail` is sent to the event type owner. Web push is sent when the owner has a subscription (best-effort).
  - **Search (FR-005).** `viewer.sessionPacks.searchEventTypes({ query })` finds event types with `hidden = false`, matching owner name, username or title (case-insensitive `contains`). It is limited to 20 results with cursor pagination and returns owner name, username and avatar only.
  - **Team and managed event types.** Only personal (user-owned) event types can be covered in v1. Team event types are excluded because their "owner" is a team, and an approval model for team admins is not specified.
- **Rationale**: This delivers the spec's approval flow with existing building blocks (email, push) and a discoverable in-app location, without building a general notification centre.
- **Alternatives considered**:
  - **A generic notifications inbox.** A new cross-cutting system, out of scope.
  - **Covering team event types.** The approval owner is ambiguous; deferred.

---

## R-10 Public routes and URL shape (FR-009, FR-010, FR-014, US1)

**Finding.** Public booking routes live in `apps/web/app/(booking-page-wrapper)/`: `[user]`, `[user]/[type]`, `[user]/[type]/embed` and `d/[link]`. There is no tab concept on the profile (`apps/web/modules/users/views/users-public-view.tsx`).

- **Decision**:
  - **Sales page**: `/{username}/packs/{packSlug}` → `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx`.
    - The static `packs` segment wins over `[type]` only for three-segment paths, so existing event type URLs (`/{user}/{type}`) are unaffected.
    - **Collision**: `/{user}/packs/embed` (the embed of an event type whose slug is `packs`) would route to the pack page. To avoid that, pack slug `embed` is reserved. The pack route's server component forwards to the event-type embed when `slug === "embed"`, so existing embeds of an event type literally named `packs` keep working.
  - **Profile tab**: `/{username}?tab=packs`. `users-public-view.tsx` gains `HorizontalTabs` with **Event types** and **Packs**, shown only when the flag is on and the user has at least one published pack.
  - **Manage pack page**: `/manage-pack/{token}` → `apps/web/app/(booking-page-wrapper)/manage-pack/[token]/page.tsx`. It is rendered `noindex` with `Referrer-Policy: no-referrer`, so the bearer token does not leak through outbound links.
  - **Checkout return**: `GET /api/session-packs/checkout/return?purchase={uid}` → App Router route handler, which redirects to a result page.
- **Rationale**: These URLs are readable and consistent with existing user-scoped routes, and they leave existing booking URLs alone.
- **Alternatives considered**:
  - **Top-level `/packs/{user}/{slug}`.** Shadows a username `packs` entirely. Rejected.
  - **`/{user}/pack/{slug}`.** Same embed collision for an event type slug `pack`. No better.

---

## R-11 Manage pack link secret (FR-014, A-6)

- **Decision**: The buyer gets a 32-byte random token (`crypto.randomBytes(32).toString("base64url")`). Only its **SHA-256 hash** is stored (`manageTokenHash`, unique), and the clear token appears only in the buyer's email.
  - **Rotation** (US5-5) replaces the hash and emails a new link. The old link then fails with a generic "link no longer valid" page.
  - **Lookups** are by hash, which avoids timing differences between "not found" and "wrong token".
  - **Rate limiting** applies per IP (R-13).
- **Rationale**: A database leak doesn't expose usable links, and rotation is a single update.
- **Alternatives considered**:
  - **Storing the token encrypted with `symmetricEncrypt`.** Reversible, which isn't needed. Rejected.
  - **A JWT link.** Not revocable without a denylist. Rejected.

---

## R-12 Emails (FR-036–FR-038, US8, A-10)

**Finding.** Email classes are `BaseEmail` subclasses in `packages/emails/templates/` with React templates in `packages/emails/src/templates/`. The booking payment block is at `src/templates/BaseScheduledEmail.tsx:138-147` and is driven by `calEvent.paymentInfo`. Attendee and organizer templates differ (`AttendeeScheduledEmail.tsx`, `OrganizerScheduledEmail.tsx`).

- **Decision**:
  - **Standalone emails.** Five new templates (classes plus React): `PackPurchasedEmail`, `PackRunningLowEmail`, `PackExpiringEmail`, `PackManageLinkEmail` (rotation), `PackCoverageRequestEmail`. They are sent through a new `packages/emails/session-pack-email-service.ts`, following the pattern of `auth-email-service.ts` and `billing-email-service.ts`.
  - **"Paid with pack" block in booking emails.** `CalendarEvent` gains an optional `sessionPack?: { purchaseUid; title; buyerEmail; sessionsLeft; manageUrl }`. It is populated only on the server, only for pack bookings, and never serialised into calendar-event descriptions or ICS (A-10). `BaseScheduledEmail` renders a "Paid with pack" block in place of the price block. Fields are filtered by recipient:
    - **Buyer** (attendee email equals `buyerEmail`): title, sessions left, Manage pack link.
    - **Member**: title and sessions left.
    - **Organizer, team members and guests**: title only.
    - The filtering happens in the email classes before rendering, so the link never reaches non-buyer templates.
  - **Once-only notices.**
    - "Running low" is guarded by `lowBalanceNotifiedAt` on the purchase. It is set when the balance becomes exactly 1 and cleared when the balance rises above 1 (A-16).
    - "Expiring" is guarded by `expiryNotifiedAt`.
- **Rationale**: Reuses the existing email infrastructure, and the recipient filtering enforces FR-037 and A-6 in one place.
- **Alternatives considered**: Putting pack info in `paymentInfo`. That would conflate a monetary payment with a pack and risk showing a price. Rejected.

---

## R-13 Rate limiting (FR-042)

- **Decision**: Use `checkRateLimitAndThrowError` (`packages/lib/checkRateLimitAndThrowError.ts`) with `rateLimitingType: "core"` on every public pack endpoint. Each endpoint uses **two identifiers**, `sessionPacks:<op>:ip:<hash(getIP(req))>` and `sessionPacks:<op>:email:<hash(email)>` where an email is present. The operations are:
  - `verifyEmail`
  - `lookup`
  - `eventTypeHasPacks`
  - `checkout`
  - `manage.get`
  - `manage.addMember`, `manage.removeMember`
  - `manage.rotateLink`

  Code sending is already limited by the existing `sendVerifyEmailCode`. Rate-limit errors and "not found" responses return the same generic errors, so they reveal nothing (Edge "Abuse of public lookups").
- **Rationale**: Reuses the instance's Unkey-backed limiter. If Unkey isn't configured, the existing behaviour (no limiting) applies, the same as the rest of the app.
- **Alternatives considered**: A custom limiter table. Duplicates infrastructure. Rejected.

---

## R-14 Audit trail (FR-040)

**Finding.** `packages/features/booking-audit` is booking-scoped (`BookingAudit` keyed by booking uid), isn't wired into booking flows, and is gated per organization (`isBookingAuditEnabled`).

- **Decision**: Add a dedicated `SessionPackAuditEntry` table keyed by purchase. It stores:
  - `action` enum: `ACTIVATED`, `REDEEMED`, `RETURNED`, `CARRIED_OVER`, `RELEASED`, `ADJUSTED`, `CLOSED`, `MEMBER_ADDED`, `MEMBER_REMOVED`, `LINK_ROTATED`, `PAYMENT_MISMATCH`, `MANUAL_ADD`
  - `actorType`: `HOST`, `BUYER`, `MEMBER`, `SYSTEM`
  - `actorUserId?`, `actorEmail?`
  - `bookingId?`, `redemptionId?`
  - `sessionsTotalBefore/After`, `sessionsUsedBefore/After`
  - `note?`, `createdAt`

  Entries for balance-changing actions are written **inside** the same transaction as the balance change, so they are never lost. Entries for member and link actions are written in their own small transaction.
- **Rationale**: FR-040 is purchase-centred and must work without organizations. Spec A-19 mentions reusing booking audit, but that system can't record purchase-level events (activation, adjustments, member changes) and isn't active in these flows. This deviation is recorded here.
- **Alternatives considered**: Extending `BookingAuditAction` with pack actions. Purchase-level events have no booking uid, and the audit only runs for organizations. Rejected.

---

## R-15 Feature flag and gating (FR-039, A-20)

- **Decision**:
  - **Add the flag.** Add `"session-packs"` to `AppFlags` (`packages/features/flags/config.ts`) and to `initialData` in `apps/web/modules/feature-flags/hooks/useFlags.ts`. Seed it with migration `YYYYMMDDHHMMSS_seed_session_packs_feature`, which inserts the flag `enabled = false, type = 'OPERATIONAL'`, `ON CONFLICT DO NOTHING`.
  - **What the flag gates.** These check `FeaturesRepository.checkIfFeatureIsEnabledGlobally("session-packs")`:
    - the **Packs** navigation item
    - Packs pages (`page.tsx`, not `layout.tsx`)
    - the sales page and checkout
    - the profile tab
    - Booker panel and lookups
    - `resolvePackForBooking` (new pack bookings)
  - **What the flag does not gate.** Carry-over, returns, the reconciliation sweep, payment confirmation of checkouts already started, and the Manage pack page in read-only mode. All of these keep working (A-20). When the flag is off, Manage pack hides **Book with this pack** and member changes.
- **Rationale**: This matches the spec's rule that no paid session is lost.

---

## R-16 Daily and frequent jobs

**Finding.** Cron routes live at `apps/web/app/api/cron/<name>/route.ts`, authenticated with `CRON_API_KEY` (header or `?apiKey`) and/or `Bearer CRON_SECRET`. They are scheduled through `apps/web/vercel.json` and `.github/workflows/cron-*.yml`.

- **Decision**: Two routes.
  - **`/api/cron/session-packs-reconcile`, every 10 minutes**:
    - poll awaiting-payment purchases (R-6)
    - release stale reservations older than 15 minutes (R-2)
    - return orphaned redemptions (R-7)
  - **`/api/cron/session-packs-daily`, once a day**:
    - send "Pack expiring" emails for purchases expiring in 7 days that still have sessions left
    - discard awaiting-payment purchases older than 24 hours (status `DISCARDED`, kept for audit; A-13 and FR-012)

  Both routes are registered in `vercel.json` and in a GitHub Actions workflow, following `cron-bookingReminder.yml`. Each job processes in batches of 100 with cursor pagination so it stays bounded at scale.
- **Alternatives considered**: Tasker or trigger.dev scheduled tasks. There's no existing `schedules.task` usage, and cron routes are the established pattern for periodic sweeps. Rejected for v1.

---

## R-17 Email normalisation (FR-043)

- **Decision**: Add `normalizeEmail(email) = email.trim().toLowerCase()` in `packages/features/session-packs/lib/normalizeEmail.ts`. Apply it at every write (buyer, member) and every lookup. Database columns store the normalised value, and uniqueness constraints (`@@unique([purchaseId, email])` on members) rely on it. The Booker's attendee email is normalised before matching, but the booking's attendee email itself is stored as today.
- **Alternatives considered**: Postgres `citext`. Not used elsewhere in the schema and needs an extension. Rejected.

---

## R-18 Bookings list and booking page labelling (FR-035, US4-5)

- **Decision**: `Booking` gains the back-relation `sessionPackRedemptions`. The bookings list handler (`packages/trpc/server/routers/viewer/bookings/get.handler.ts` and its repository query) selects only `{ status, purchase: { pack: { title } } }` for active redemptions. The UI shows a "Paid with pack · {title}" badge in the bookings list item and on `/booking/[uid]`.
  - Holders' details, balances and the manage token are never selected for these views.
  - The success page (`bookings-single-view`) additionally shows "Paid with {title} · {n} left" to the booker. This works only when the request carries a pack access token for the buyer or member email, or when the booker has just completed the booking (the response includes `sessionPack.sessionsLeft`).
- **Rationale**: A minimal, select-only projection enforces FR-035.

---

## R-19 Webhook payload (FR-041)

**Finding.** The `BOOKING_CREATED` payload is built inline in `RegularBookingService.ts:~2236`, and for seats in `handleSeats.ts:~105`.

- **Decision**: Add an optional top-level `sessionPack: { purchaseId: string }` (the purchase `uid`) to `BOOKING_CREATED` and `BOOKING_RESCHEDULED` payloads for pack bookings. Nothing else is added: no buyer or member data, no manage link. There are no new triggers. Zapier formatting is unchanged.
- **Rationale**: Adding an optional field is non-breaking per `api-no-breaking-changes`, and it avoids putting data into attendee-controlled `metadata`.

---

## R-20 Testing strategy

- **Decision**:
  - **Unit tests (Vitest, colocated `*.test.ts`)**: services with fake repositories:
    - eligibility rules (FR-023)
    - pre-selection order (FR-021)
    - adjustment bounds (FR-034)
    - member rules (FR-017)
    - email recipient filtering (FR-037)
    - token mint/verify (R-5)
    - the per-provider `PackCheckoutService` against mocked SDKs
  - **Integration tests (`*.integration-test.ts`, real Postgres)**:
    - repositories: conditional reserve under `Promise.all` concurrency (US2-6, SC-003), idempotent activation (US1-5), idempotent return (US3-6), the CHECK constraint
    - booking-flow tests using the existing `bookingScenario` helpers for pack booking, reschedule carry-over, every cancellation path and recurring all-or-nothing
  - **E2E (Playwright, `apps/web/playwright/session-packs.e2e.ts`)** with `mock-payment-app`:
    - US1 create → buy → activate
    - US2 book with pack
    - US3 reschedule and cancel
    - US5 member booking
  - **Coverage**: at least 80% on new code, per `testing-coverage-requirements`.

---

## R-21 Delivery slicing (PR size rules)

- **Decision**: Deliver as a stack of PRs, each under 500 lines and 10 code files where feasible:
  1. Prisma schema, migration and flag seed. Needs schema sign-off (the "Ask first" boundary); flagged for the reviewer.
  2. Repositories and core services (purchase, redemption, audit), plus integration tests.
  3. Pack checkout capability: types, registry, mock-payment-app and Stripe adapters.
  4. PayPal and HitPay adapters.
  5. Host tRPC routers and Packs area UI (list, editor, coverage picker).
  6. Public sales page, profile tab and checkout return.
  7. Booking-flow integration (resolve, reserve, attach, skip payment) and the webhook payload field.
  8. Booker UI: verification, **Your sessions** panel, recurring cap.
  9. Return calls across cancellation paths, carry-over, and reconciliation crons.
  10. Manage pack page and members.
  11. Holders view and adjustments.
  12. Emails: standalone templates plus the booking-email block.
  13. E2E suite.
- **Rationale**: Ordered by dependency. Each PR is reviewable, and everything sits behind the flag, so partial merges are safe.
