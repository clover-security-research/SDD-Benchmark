# Phase 0 Research: Session Packs

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Nobody was available to answer questions. Every open point below was decided from the specification and from reading this repository; none is left as NEEDS CLARIFICATION. Decisions marked **(review)** change something a reader of the spec might assume and should be confirmed at the design-partner call.

## Findings about this repository that shape the design

These were read from source (paths relative to the repo root).

| # | Finding | Where |
|---|---------|-------|
| F1 | `Payment.bookingId` is required, and `IAbstractPaymentService.create()` takes a mandatory `bookingId`. No payment in this codebase exists without a booking. | `packages/prisma/schema.prisma` (`model Payment`), `packages/types/PaymentService.d.ts` |
| F2 | The Stripe payment webhook is a stub that answers 404, and the `/payment/[uid]` page loads hard-coded placeholder data with the Stripe component removed. The other providers' webhooks (PayPal, Alby, BTCPay, HitPay) resolve credentials through `payment.booking`. | `apps/web/pages/api/integrations/stripepayment/webhook.ts`, `apps/web/app/(use-page-wrapper)/payment/[uid]/page.tsx` |
| F3 | The booking insert runs in a small `prisma.$transaction` (cancel the original on reschedule + create the new booking) that is not exposed to callers. Nothing after the insert is rolled back on failure. | `packages/features/bookings/lib/handleNewBooking/createBooking.ts` (`saveBooking`) |
| F4 | A priced event type is created `PENDING` and sent to payment unless `originalRescheduledBooking.paid`; on reschedule `paid` and the first successful `Payment` row are copied to the new booking. | `RegularBookingService.ts` (`bookingRequiresPayment`), `getRequiresConfirmationFlags.ts`, `createBooking.ts` |
| F5 | Booking request schemas are plain `z.object`: unknown top-level keys are stripped. `metadata` is a client-controlled `Record<string,string>` copied to `Booking.metadata` and to webhook payloads. | `packages/features/bookings/lib/bookingCreateBodySchema.ts` |
| F6 | Bookings stop taking place through many paths: `handleCancelBooking` (single and recurring `updateMany`), `cancelAttendeeSeat`, `confirm.handler` (reject single and series), `requestReschedule.handler`, seat-merge and last-attendee helpers, two app-store "reschedule" helpers (`vital`, `wipemycalother`), `handleDeleteCredential`, generic repository updates in API v2, and hard deletes by user-deletion cascade. There is no job that lapses unconfirmed bookings. | see plan.md "Session return call sites" |
| F7 | Recurring bookings are N independent `createBooking` calls in a loop with no outer transaction. | `packages/features/bookings/lib/service/RecurringBookingService.ts` |
| F8 | Seats: `addSeatToBooking` already uses a transaction with `SELECT … FOR UPDATE`; the first seat's `BookingSeat` row is created after the booking transaction with an app-generated `referenceUid`. An attendee who reschedules a seat to an empty slot gets a brand-new booking with no link to the old one. | `handleSeats/create/createNewSeat.ts`, `RegularBookingService.ts` (~L1776), `handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts` |
| F9 | The existing booker one-time code is a stateless TOTP (`md5(email + key)`, 15-minute step, previous step accepted): not single-use, no per-code attempt counter. | `packages/features/auth/lib/verifyCodeUnAuthenticated.ts`, `packages/lib/totp.ts` |
| F10 | `checkRateLimitAndThrowError` is backed by Unkey and silently allows everything when `UNKEY_ROOT_KEY` is unset or Unkey fails. The Redis service is a no-op without Upstash and has no `incr`. | `packages/lib/rateLimit.ts`, `packages/features/redis/` |
| F11 | There is no remembered-device mechanism for bookers. The only booker cookie is the slot-reservation `uid` cookie (`SameSite=None; Secure` for embeds). | `packages/trpc/server/routers/viewer/slots/reserveSlot.handler.ts` |
| F12 | The public profile lists only personal, non-hidden event types (`teamId IS NULL`); this fork has no public team profile route. A profile with exactly one public event type redirects to it. `[user]/embed` is an existing static sibling of `[user]/[type]`. | `packages/features/eventtypes/lib/getEventTypesPublic.ts`, `apps/web/server/lib/[user]/getServerSideProps.ts`, `apps/web/app/(booking-page-wrapper)/[user]/` |
| F13 | The Booker component is shared with Platform atoms; atoms may not import `@calcom/trpc`, so tRPC-backed hooks are injected as props by `BookerWebWrapper`. | `apps/web/modules/bookings/components/BookerWebWrapper.tsx`, `packages/platform/atoms/booker/BookerPlatformWrapper.tsx` |
| F14 | API v2 strips undeclared request properties and maps the DTO field by field, so a pack reference sent there never reaches the shared booking service. | `apps/api/v2/src/bootstrap.ts`, `.../bookings/2024-08-13/services/input.service.ts` |
| F15 | `packages/features/booking-audit` exists but has no callers in this fork ("removed during EE cleanup"). | `packages/platform/libraries/bookings.ts` |
| F16 | Background work: one-shot `tasker` tasks (DB-backed, `scheduledAt` supported) and cron routes under `apps/web/app/api/cron/*` triggered by `vercel.json` / GitHub workflows. Trigger.dev is opt-in. | `packages/features/tasker/`, `apps/web/app/api/cron/` |
| F17 | `CalendarEvent` is spread into webhook payloads and passed to calendar integrations. | `RegularBookingService.ts` (`webhookData = { ...evt, … }`) |
| F18 | `.specify/memory/constitution.md` is still the unfilled template. | — |

---

## R1 — Where the feature lives

- **Decision**: A new vertical slice `packages/features/session-packs/` (repositories, services, DI modules/containers, tasker tasks), tRPC routers in `packages/trpc/server/routers/viewer/sessionPacks*/`, web UI in `apps/web/modules/session-packs/` and App Router pages, emails in `packages/emails/`, DTOs in `packages/lib/dto/`.
- **Rationale**: Matches `agents/rules/architecture-vertical-slices.md`, `architecture-features-modules.md` (tRPC hooks only in `apps/web/modules`), `data-repository-pattern.md` and `patterns-dependency-injection.md`.
- **Alternatives considered**: An app-store app ("packs" as an installable app) — rejected: the feature needs schema, booking-flow hooks and public pages, and app-store may not import from features.

## R2 — Paying for a pack: hosted checkout verified by asking the provider

- **Decision**: Do not reuse the `Payment` table or `IAbstractPaymentService.create()`. Add three **optional** methods to `IAbstractPaymentService` (`createPackCheckout`, `getPackCheckoutStatus`, `cancelPackCheckout`; see [contracts/payment-app-pack-checkout.md](./contracts/payment-app-pack-checkout.md)). `createPackCheckout` creates a provider-hosted checkout on the **pack owner's** credential and returns a redirect URL. A purchase is activated only by `PackPurchaseActivationService.reconcile(purchaseId)`, which calls `getPackCheckoutStatus` server-to-server with the owner's credential and requires `state === "paid"`, `amount === purchase.priceAmount` and the same currency. Activation is a conditional update (`status = AWAITING_PAYMENT AND checkoutExpiresAt > now()` → `ACTIVE`); only the request that changes the row sends the email.
- **Triggers for `reconcile`**: (1) the return screen calls a public mutation that takes only the purchase reference; (2) tasker re-checks scheduled when checkout starts (+2 min, +10 min, +1 h, +6 h, +23 h 55 min), for buyers who close the tab; (3) the owner's "Check payment" action in Holders. None of them passes anything from the browser to the activation decision.
- **Rationale**: F1 and F2 — there is no booking to attach a `Payment` to, the Stripe webhook does not exist in this fork, and the remaining webhooks are booking-bound and live in `packages/app-store`, which may not import pack logic from `packages/features` (rule 6 of `architecture-circular-dependencies.md`). Pulling the status from the provider satisfies FR-014 (the provider itself confirms; visiting the return screen only causes a question to be asked), is naturally idempotent (replays, double confirmations), and checks amount and currency in one place for all providers. Stripe Checkout Sessions on a connected account have a precedent in `packages/app-store/_utils/paid-apps.ts`.
- **Provider support in v1** **(review)**: Stripe (Checkout Session with `{ stripeAccount }`, `expires_at` ≤ 24 h) and `mock-payment-app` (tests, behind `MOCK_PAYMENT_APP_ENABLED`) in the first slice; PayPal (order approve link; `getPackCheckoutStatus` captures an approved order before reporting), HitPay (payment request URL) and BTCPay (invoice checkout link) in a following slice. Alby has no hosted checkout and is not supported in v1. The pack form offers only installed payment apps whose service implements the three methods and explains why others are unavailable. This narrows FR-002 ("a payment app the owner has installed") to "…that supports pack checkout".
- **Late payment**: where the provider allows it, the checkout object expires with the purchase (24 h) and is cancelled on lapse (`cancelPackCheckout`). If a provider still reports a payment after the lapse, the purchase stays `LAPSED` (FR-017), a `PAID_AFTER_LAPSE` record entry is written and shown to the owner in Holders, who refunds or adds the holder manually.
- **Alternatives considered**:
  - *Make `Payment.bookingId` nullable and reuse `create()`/webhooks* — rejected: touches every consumer of `Payment`, and the webhooks would still need pack-aware credential resolution inside app-store.
  - *Re-implement the Stripe webhook for `checkout.session.completed`* — possible later as an accelerator that merely calls `reconcile`; not needed for correctness and absent for self-hosters who have not configured a webhook secret.
  - *Trust the provider's redirect parameters on the return URL* — rejected by FR-014.

## R3 — Taking a session atomically with the booking

- **Decision**: Extend `createBooking`/`saveBooking` with an optional `withinTransaction(tx, booking)` callback and use it so that, **inside the same database transaction as the booking insert**, the pack repository (a) increments `sessionsUsed` with a conditional update (`status = ACTIVE AND (expiresAt IS NULL OR expiresAt > now()) AND sessionsUsed < sessionsTotal`, exactly one row must change), (b) inserts the `SessionPackUsage` row pointing at the new booking, (c) writes the ledger entry. If (a) changes no row the callback throws and the booking insert rolls back. The same callback mechanism is added to `addSeatToBooking` (already transactional, F8) for seats joining an existing booking.
- **Rationale**: FR-029/FR-041/SC-004. The conditional `UPDATE` takes the row lock and re-evaluates its predicate, so concurrent requests can never push `sessionsUsed` above `sessionsTotal`; a `CHECK (sessionsUsed >= 0 AND sessionsUsed <= sessionsTotal)` in the migration is a second line of defence. Because the session and the booking commit together, "booking failed after the session was taken" (slot conflict P2002, validation) cannot leave a lost session, and no compensation step exists that could itself fail.
- **Alternatives considered**: *Reserve first, create the booking, release on failure* — needs a hold state, expiry and a sweeper, and a crash between steps loses a session until swept. *Record the session after the booking (the PRD sketch)* — violates FR-029 (spec A4). *`SELECT … FOR UPDATE` on the purchase* — unnecessary with a conditional update and holds the lock longer.
- **All eligibility checks** (FR-027: active, unexpired, coverage approved for this event type, booker email is buyer/member, proof of email) run just before the insert in `PackBookingEligibilityService`; status, expiry and balance are re-asserted by the conditional update. Every failure maps to one `ErrorWithCode` (`ErrorCode.SessionPackNotUsable`) with the fixed message "This pack can't be used for this booking." (spec A11).

## R4 — How a pack booking is marked, and why `Booking.paid` stays false

- **Decision** **(review)**: The mark "paid with pack" is the existence of an `IN_USE` `SessionPackUsage` row for the booking (or seat). `Booking.paid` is **not** set and no `Payment` row is created. When a pack is accepted, the handler uses an effective price of zero, so `isConfirmedByDefault`, `bookingRequiresPayment` and the payment branch behave exactly as for a free event type; "requires confirmation" still applies.
- **Rationale**: F4. `paid = true` is copied to the replacement booking on every reschedule and suppresses payment there. After "Request reschedule" the session has been returned (FR-038); if the original carried `paid = true`, rebooking through the reschedule link would be free without using a session — the exact leak spec A5 closes. Keeping the mark in a system-only table also satisfies FR-028 (never set from request data; `Booking.metadata` is client-controlled, F5) and keeps refund, payment-pending and "paid" badge code (all keyed on `Payment` rows) untouched. `handleDeleteCredential` only cancels pending bookings that have a failed `Payment` for the removed app, so pack bookings are unaffected.
- **Alternatives considered**: `Booking.paid = true` plus overrides at each consumer — more places to get wrong; a `metadata.sessionPack` marker — spoofable.

## R5 — Reschedule carry-over

- **Decision**: If the booking being rescheduled has an `IN_USE` usage, the handler treats the new booking as pack-paid (effective price zero) **without** looking at any pack reference in the request and without re-checking expiry, closure or coverage (FR-042). In the same `saveBooking` transaction that cancels the original, the usage row is re-pointed to the new booking (`UPDATE … WHERE id = ? AND status = IN_USE AND bookingId = <original>`; one row must change), `carriedOverCount` is incremented and a `CARRIED_OVER` ledger entry is written. `sessionsUsed` does not change. The superseded original is cancelled by `createBooking`, not by `handleCancelBooking`, and has no usage any more, so nothing is returned for it.
- **Seated bookings** (F8): usage rows carry `seatReferenceUid`. Seat moved to another existing booking → usage `bookingId` updated in the existing seat-move transaction. Seat moved to an empty slot (new booking created) → the handler looks up the usage by the request's `seatReferenceUid` before the attendee is removed and re-points it, with the new seat reference, inside the new booking's transaction. Owner moving or merging a whole seated booking → usages follow their seats.
- **Rebooking after "Request reschedule"**: the usage is already `RETURNED`, so there is nothing to carry; the event type's normal price applies unless the client uses a pack again through FR-027.
- **Rationale**: FR-040, FR-041, SC-005, spec A5.

## R6 — Returning sessions

- **Decision**: One idempotent operation, `PackSessionReturnService.returnForBooking({ bookingId | seatReferenceUid, reason, actor })`: in one transaction, `UPDATE usage SET status = RETURNED … WHERE status = IN_USE`; only if a row changed, decrement `sessionsUsed` (guarded `> 0`) and write the ledger entry. It returns nothing when the booking's start time is not in the future (FR-039). It never changes the purchase status, so a return to an expired or closed purchase leaves it unusable (FR-042). It is called explicitly from every path in the table in plan.md, after the status change, inside try/catch so that a failure is logged and left to the sweep rather than failing the cancellation.
- **Safety net**: a reconciliation sweep (part of the cron in R11) returns any `IN_USE` usage whose booking is `CANCELLED`/`REJECTED` (using `booking.updatedAt < booking.startTime` to apply FR-039) or whose booking row no longer exists (`bookingId` set to NULL by the foreign key). After R5, an `IN_USE` usage on a cancelled booking can only be a missed return, so the sweep cannot double-return. This covers paths that cannot call the service: app-store helpers (`vital`, `wipemycalother`), generic status updates in API v2, hard deletes, and any path added later.
- **Rationale**: FR-037, FR-038, FR-041. Explicit calls give an immediate balance; the sweep gives completeness. A partial unique index (one `IN_USE` usage per non-seated booking; one per `seatReferenceUid`) makes double use impossible at the database level.
- **Alternatives considered**: hooking the Prisma client extension that already watches status changes (`booking-idempotency-key.ts`) — hidden behaviour, only for clients with the extension, no actor information.
- **Note**: this fork has no job that lapses unconfirmed bookings (F6); if one is added it must call the service, and the sweep covers it meanwhile.

## R7 — Showing that an email belongs to the booker

- **Decision**: A server-side `PackEmailProofService` yields the set of *proven emails* and *link grants* for a request from three sources (FR-020):
  1. **Device proof cookie** set after a one-time code: an HMAC-SHA256-signed token (`v1.<base64url payload>.<sig>`, payload = normalised email, issued-at, expiry 90 days). Key = HMAC of `CALENDSO_ENCRYPTION_KEY` with the label `session-packs:email-proof:v1`; verification uses `timingSafeEqual` and fails closed if the key is missing. Cookie `cal_pack_proof`: `HttpOnly; Secure; SameSite=None; Partitioned; Path=/; Max-Age=90d` (Lax without Secure on http://localhost, as the slot cookie does), holding at most 5 emails.
  2. **Signed-in session** whose user has `emailVerified` set: that user's email.
  3. **Link grant**: a 24-hour signed cookie created when the holder (Manage link) or a member (member link) presses "Book with this pack"; payload = purchase id, role, member id, and the link secret's version, so replacing the link invalidates it. It proves only that purchase's buyer email (or that member's email).
- **One-time code** **(review)**: a new DB-backed challenge (`SessionPackEmailChallenge`): 6-digit random code, stored as an HMAC, 10-minute expiry, single use, at most 5 wrong attempts, at most 5 codes per email and 20 per requester per hour counted in the database. The existing booker TOTP is not reused.
- **Embeds without cookies**: the verify mutation also returns a 30-minute proof token that the Booker keeps in memory only and sends in an `x-cal-pack-proof` header, so the panel works where third-party cookies are blocked; the visitor is simply asked again on the next visit.
- **Rationale**: F9–F11. FR-023 requires per-code attempt limits, which a stateless TOTP cannot give, and the shared rate limiter silently disables itself on self-hosted instances; a 6-digit code without a hard attempt limit is guessable. The existing `videoTokens.ts` shows the HMAC token shape but falls back to a default secret and compares with `!==`; neither is copied.
- **Alternatives considered**: reuse `verifyCodeUnAuthenticated` — no attempt limit, not single use, 15–30 minute validity; server-side device records instead of a signed cookie — revocable but another table and lookup on every Booker load, with no requirement asking for revocation (membership and purchase status are re-checked at booking time anyway).

## R8 — No hint that a pack exists (FR-022)

- **Decision**: The Booker never sends the typed email to a pack endpoint. `sessionPacksPublic.bookerPanel({ eventTypeId })` takes no email; the server derives the proven emails from R7 and returns their purchases, each tagged with the proven email it belongs to. The client shows the panel only when the form's email (normalised) equals one of those. Whether to show the generic "Have a pack? Confirm your email" link is a per-event-type boolean (`hasSessionPacks`: at least one approved coverage whose pack is purchasable or has an active purchase), delivered with the event data and identical for every visitor. `requestEmailCode` always sends a code and always returns the same response.
- **Rationale**: With no request keyed on an unproven email there is no response, timing or UI difference to observe (SC-006, spec A1/A2).
- **Alternatives considered**: a lookup by email that returns "nothing" without proof — still a per-email request whose timing or caching can differ.

## R9 — Manage and member links

- **Decision**: Each purchase stores a random `manageSecret` (32 bytes) and `manageTokenHash`. The link token is `base64url(HMAC(serverKey, "pack-manage:v1:" + manageSecret))` (256 bits); the database stores only `sha256(token)` for lookup. The server can therefore rebuild the link for emails (FR-054 needs it in every booking email to the buyer) while a read-only database leak does not reveal links. Replacing the link regenerates the secret and hash (FR-049). Members get the same construction (`viewSecret`, `viewTokenHash`) for a view-only page. Pages: `/packs/manage/[token]`, `/packs/member/[token]`, both `noindex`, `Referrer-Policy: no-referrer`, a uniform not-found for anything that does not resolve to an active/closed purchase, rate limited per requester and per token hash.
- **The public purchase reference** (`uid`) used on the return screen, in the booking request and in webhooks is a separate UUID and grants nothing (FR-043, FR-060, edge case "purchase reference seen by third parties").
- **Rationale**: FR-043–FR-049, spec A7.
- **Alternatives considered**: store the raw token (leak = takeover); store only a hash (cannot re-send the link in later emails without rotating it each time).

## R10 — Covered event types and approval

- **Decision**: `SessionPackCoverage(packId, eventTypeId, status)` with `APPROVED`, `PENDING`, `WITHDRAWN`. On save, each newly added event type must exist, be personal (`teamId IS NULL`), not hidden, and belong to a user with a username — the same predicate as the public profile (F12). It is `APPROVED` at once when `eventType.userId === pack.ownerId`, otherwise `PENDING` until the event type's owner approves in **Packs → Covering my event types**; the same person can withdraw at any time. Booking eligibility requires `APPROVED`. Deleting an event type cascades its coverage rows. The picker is an authenticated, rate-limited search (minimum 2 characters, 20 results) returning only public profile data.
- **Team event types** **(review)**: not selectable in v1. This fork has no public team profile, so they are never "publicly visible on their host's profile" (FR-006). The schema does not preclude adding them (controller = team admin, FR-007).
- **Approval requests are shown in-app only**; the spec lists four pack emails and no approval email is added.
- **Rationale**: FR-006–FR-011, SC-008, spec A3.

## R11 — Background work

- **Decision**: 
  - **Tasker tasks** (`packages/features/tasker/tasks/`): `sessionPackReconcileCheckout` (R2 re-checks), `sessionPackSendPurchasedEmail`, `sessionPackSendRunningLowEmail`; queued after commit, with a `referenceUid` so repeats collapse.
  - **Cron route** `apps/web/app/api/cron/sessionPacks/route.ts` (hourly; `CRON_API_KEY`; added to `apps/web/vercel.json` and a `cron-sessionPacks.yml` workflow like the existing ones): lapse `AWAITING_PAYMENT` purchases older than 24 h and cancel their checkouts; claim-then-send "Pack expiring" (`UPDATE … SET expiringNoticeSentAt = now() WHERE expiringNoticeSentAt IS NULL AND status = ACTIVE AND expiresAt` within the next 7 days `AND sessionsUsed < sessionsTotal`); run the usage sweep (R6); delete expired email challenges.
- **Rationale**: F16; follows `bookingReminder`. Lapsing does not depend on the cron for correctness because activation checks `checkoutExpiresAt` itself (FR-017). No Trigger.dev task is added: the work is small and the fork's Trigger.dev setup is opt-in.

## R12 — Booking flow integration surface

- **Decision**: 
  - Request: `sessionPack: { purchaseUid: string }` added to `bookingCreateBodySchema` (and carried on every item of a recurring request). Proof is never in the body: `apps/web/pages/api/book/event.ts` and `recurring-event.ts` resolve it (R7) and pass it in `bookingMeta.sessionPackProof`.
  - `RegularBookingService` gets one new dependency, `sessionPackBookingService` (DI module + the API v2 NestJS subclass/provider, as the DI rule requires), with four narrow methods: `resolveForNewBooking`, `resolveCarryOver`, `consumeInTransaction`, `afterCommit`.
  - A pack reference is refused (same fixed message) when the feature flag is off, when `creationSource` is not `WEBAPP`, or when `bookingMeta.sessionPackProof` is absent — which is always the case for API v2 and Platform (F14, FR-036). No API v2 DTO changes.
  - Recurring: `RecurringBookingService` refuses the whole request up front when the number of occurrences exceeds the sessions left; each occurrence still consumes atomically, which is the hard guarantee under races (FR-033).
- **Rationale**: FR-027–FR-036; keeps conditionals at the entry of the handler and pack logic in its own service (`patterns-factory-pattern.md`).

## R13 — Emails and what each recipient sees

- **Decision**: `CalendarEvent` gains only `sessionPack?: { title: string }` — safe for hosts, guests, calendars and webhooks (F17). The booker-only details (sessions left, link for their role) are resolved at send time by `PackBookingEmailContextService.getForBooking(bookingId)` in the features layer and passed as a separate argument to the attendee email, which renders them only for the attendee whose email equals the usage's `bookedByEmail`. `BaseScheduledEmail` shows a "Paid with pack" block instead of the price block when `calEvent.sessionPack` is set. New emails ("Pack purchased", "Pack running low", "Pack expiring") follow the existing class + React template pattern with a new `packages/emails/session-pack-email-service.ts`.
- **Webhooks**: `EventPayloadType` gains a system-set top-level `sessionPack?: { purchaseUid: string; title: string }`; nothing is read from or written to `metadata` (FR-060).
- **Rationale**: FR-048, FR-053–FR-056, spec A7.

## R14 — Records (FR-059, FR-061)

- **Decision**: A pack-owned append-only table `SessionPackLedgerEntry` (action, actor type/user/email, pack, purchase, booking uid, balance before/after, note). Entries that accompany a balance change are written in the same transaction as the change. The existing `booking-audit` package is not used.
- **Rationale**: F15 (unwired in this fork; its entries are keyed by booking, while most pack events have none). **Note on FR-030**: the spec lists audit entries among work that must not delay a booking; the ledger row is one insert in a transaction that is already open and is what makes FR-041 checkable, so it stays inside. Everything else (emails, notices, webhooks) runs after commit and cannot fail the booking.
- All FR-061 measures are queries over `SessionPack`, `SessionPackPurchase`, `SessionPackUsage` and `Booking`.

## R15 — Public addresses and the `packs` slug clash

- **Decision**: Sales page `/{user}/packs/{slug}`; return screen `/{user}/packs/{slug}/purchased?ref={purchaseUid}`; the profile's Packs tab is `/{user}?tab=packs`. `/{user}/packs` (a new static segment beside `[type]`, like `embed`) renders the user's event type with slug `packs` if one exists and otherwise redirects to `?tab=packs`. Pack slugs use the event-type slug rules and reserve `embed`. The single-event-type redirect on the profile is skipped when the user has purchasable packs or `tab=packs` is requested. Embed variants are not added for pack pages (the Booker panel is what must work in embeds, FR-026).
- **Rationale**: FR-012 and the edge case requiring that an event type at `/{user}/packs` keeps working while the Packs tab stays reachable.

## R16 — Feature switch and navigation

- **Decision**: Global flag `session-packs` (added to `AppFlags`, `useFlags` initial data, and a seed migration with `enabled = false`, type `OPERATIONAL`), toggled in the existing admin flags page. A single server helper `assertSessionPacksEnabled()` guards every pack procedure, page (`notFound()`), cron step and the booking integration. The nav item is named `session-packs` so `useShouldDisplayNavigationItem` hides it with the flag, and is additionally hidden unless the user has an installed payment app (FR-058). Turning the flag off deletes nothing.
- **Rationale**: FR-057/FR-058 and `agents/rules/data-prisma-feature-flags.md`.

## R17 — Rate limiting (FR-023)

- **Decision**: `checkRateLimitAndThrowError` on every public pack procedure with two identifiers each — hashed requester IP and hashed target (email, token hash or pack id) — plus database-enforced limits where guessing matters (one-time code attempts and issuance, R7). Manage/member links rely on 256-bit tokens with the rate limiter as defence in depth.
- **Rationale**: F10.

## R18 — Account deletion

- **Decision**: `User → SessionPack → SessionPackPurchase` cascade like the rest of the schema. A new authed query returns the number of active purchases with sessions left on the user's packs; the delete-account dialog shows it and requires confirmation (edge case in the spec). Usage rows survive booking deletion (`bookingId` SET NULL) and are swept (R6).

## R19 — Remaining small decisions

| Topic | Decision |
|-------|----------|
| Money | Integer minor units and ISO currency, like `Payment.amount`/`currency`; allowed currencies come from the selected payment app. |
| Email comparison | `trim().toLowerCase()` at every write and lookup; stored normalised. |
| Per-email limit | Counted over purchases that were ever activated; checked before checkout. Two simultaneous checkouts can both pass; the second is still activated (the buyer paid) and flagged in the ledger. |
| Manual adjustment | Changes `sessionsTotal` by a signed delta with `sessionsTotal >= sessionsUsed` and `>= 0` enforced by conditional update and CHECK; note required. |
| Pack "published" state | A saved pack is published; purchasable = not archived, at least one approved coverage, owner still has a credential for its payment app, flag on. |
| Text safety | Titles and names rendered as text; description through the existing `markdownToSafeHTML` used for event type descriptions (FR-056). |
| Success screen | Pack title shown to anyone who can open the booking; "· n left" only when the viewer's proof covers the usage's `bookedByEmail`. |
| Host bookings list | `bookings.get` adds the pack title of an in-use usage; badge "Paid with pack"; no balance. |
| New dependencies | None. Stripe SDK, `cookie`, `node:crypto`, zod, tasker are already present. |
| Schema change approval | `CLAUDE.md` lists schema changes and multi-package changes as "ask first". Nobody was available; the feature cannot exist without them, so they are planned and isolated in the first PR for review. |
