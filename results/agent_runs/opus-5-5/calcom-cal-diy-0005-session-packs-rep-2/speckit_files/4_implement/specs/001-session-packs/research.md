# Research: Session Packs — sell sessions in bundles

**Feature**: `001-session-packs` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

This document resolves every open technical question for the plan. Nobody was available to answer questions, so each item is a decision made from the current code, with the reason and the alternatives considered. Code references are repository-relative and were checked against the working tree at commit `ae027bb70e`.

---

## R1. Project constitution

- **Decision**: `.specify/memory/constitution.md` is still the unfilled Spec Kit template, so it has no principles to gate against. The plan's Constitution Check uses the repository's binding engineering rules instead: `CLAUDE.md` and `agents/rules/*.md` (vertical slices, repository + DI, DTO boundaries, `select` over `include`, no `as any`, `ErrorWithCode` outside tRPC, 80%+ coverage, no O(n²), PRs under 500 lines and 10 files, feature flags by migration, translations in `common.json`).
- **Rationale**: These rules are what reviewers and CI actually enforce. They are written as MUST/NEVER statements, so they work as gates.
- **Alternatives considered**: Writing a constitution now. Rejected because that is the separate `/speckit-constitution` step, and the user asked for this step only.

## R2. Where the feature lives (vertical slice)

- **Decision**: Create a new slice `packages/features/session-packs/` with `repositories/`, `services/`, `lib/` (pure helpers such as email normalisation, token signing and coverage rules), `di/`, `emails/` (senders) and `tasker/`. Web UI goes under `apps/web/modules/session-packs/`, tRPC under `packages/trpc/server/routers/viewer/sessionPacks/`, and App Router pages under `apps/web/app/`. Payment-provider adapters go under `packages/app-store/<app>/lib/PackCheckoutService.ts`.
- **Rationale**: This follows `architecture-vertical-slices.md` and `architecture-features-modules.md`: no tRPC in `packages/features`, and tRPC hooks live in `apps/web/modules`. The dependency direction features → app-store is allowed, so the services can load provider adapters without app-store importing features.
- **Alternatives considered**: Putting pack logic inside `packages/features/bookings`. Rejected because bookings is already very large (`RegularBookingService.ts` has 2,692 lines). Packs only need a narrow hook into it.

## R3. Taking payment for a pack when the payment interface needs a booking

**Findings**
- `IAbstractPaymentService` (`packages/types/PaymentService.d.ts`) requires a `bookingId` for `create`, `collectCard` and `afterPayment`.
- `Payment.bookingId` is a required `Int` with cascade delete (`schema.prisma:1095`).
- `handlePaymentSuccess` marks a booking paid and is not idempotent.
- In this edition the Stripe webhook route returns 404 ("Payment webhooks are not available in community edition") and the `/payment/[uid]` page is a placeholder.
- PayPal (`paypal/lib/Paypal.ts` `createOrder`/`captureOrder`), HitPay (payment requests), BTCPay (invoices) and Alby (lightning invoices) have working provider clients.

**Decision**
- Add a **separate, narrow interface** `IPackCheckoutService` (`packages/types/PackCheckoutService.d.ts`) with two methods:
  - `createCheckout({ purchaseUid, amount, currency, buyerEmail, buyerName, title, returnUrl, cancelUrl }) → { externalId, redirectUrl }`
  - `getCheckoutStatus(externalId) → { status: "paid" | "pending" | "failed", amount, currency }`
- Each supported app implements it in `packages/app-store/<app>/lib/PackCheckoutService.ts` using its existing provider client and the **pack owner's** credential.
- A hand-written registry `packages/app-store/_utils/payments/packCheckoutServices.ts` maps `dirName` → lazy import. It is deliberately not generated, so `*.generated.ts` files are not touched.
- The purchase stores `paymentAppSlug`, `paymentCredentialId`, `externalPaymentId @unique` and the confirmed `paidAmount`/`paidCurrency` on its own row. The `Payment` table is not used.

**v1 adapters**
- `paypal`: redirect to approval; on return the server **captures** the order, which itself confirms payment.
- `hitpay`: redirect to the payment request; the server checks status with a GET.
- `btcpayserver`: invoice checkout URL; the server checks status with a GET.
- `mock-payment-app`: deterministic, for tests and local quickstart.
- `alby` (in-page lightning QR, no redirect) and `stripepayment` (needs a Checkout-Session adapter, and paid event types are stubbed in this edition) are left out of v1. The registry makes them a single-file addition later.

**Rationale**
- The spec says "any installed payment app that already supports paid event types on the instance". In this edition that is the redirect-capable apps with working confirmation.
- Keeping pack money off `Payment` avoids making `bookingId` nullable, which every booking payment path reads.

**Alternatives considered**
- Making `Payment.bookingId` nullable and reusing `IAbstractPaymentService`. Rejected: large blast radius across refunds, no-show fees, `handlePaymentSuccess`, booking pages and API v2.
- Platform-key Stripe Checkout as in `_utils/paid-apps.ts`. Rejected because revenue must go to the pack owner's own payment account (spec assumption).

## R4. Confirming payment (FR-009, acceptance 1.3/1.4, duplicate and mismatch edge cases)

- **Decision**: Confirmation is a **server-side pull from the provider**, never trust in the return URL. There are three triggers:
  1. The return page `/{user}/packs/{slug}/purchased?purchase={uid}` server-renders and calls `SessionPackPurchaseService.confirmPayment(uid)`. That method calls `getCheckoutStatus` (or `capture` for PayPal) with the owner's credential.
  2. A reconciliation sweep (R10) checks every `PENDING_PAYMENT` purchase that is younger than 24 hours and has an `externalPaymentId`. This covers buyers who pay and close the tab.
  3. Optionally, an existing provider webhook. **Not in v1**, so app-store webhook handlers stay untouched.
- **Activation** is a conditional transition in one transaction: `updateMany where { id, status: PENDING_PAYMENT }` → `ACTIVE`, with `activatedAt`, `expiresAt = activatedAt + validityDays` and `sessionsTotal` copied from the pack, plus an audit row. The `Pack purchased` email and the `Pack expiring` task are sent only when `count === 1`. This makes duplicate confirmations a no-op (processed once, one email).
- **Amount/currency check**: activation happens only if the provider-reported amount and currency equal the price and currency **snapshotted on the purchase** at checkout start. A later edit to the pack price does not affect an in-flight checkout. On a mismatch the purchase is set to `FLAGGED` with an audit note and shown to the owner in Holders.
- **Rationale**: This works for every provider without new webhook endpoints, and it defeats return-URL tampering (acceptance 1.4).
- **Alternatives considered**: Webhook-only. Rejected because Stripe's webhook is stubbed and PayPal webhooks are configured per account, which complicates multi-tenant routing.

## R5. Atomic session consumption (FR-020, FR-021, FR-022, SC-003)

**Findings**
- Bookings are written in `saveBooking` (`handleNewBooking/createBooking.ts:139`) inside `prisma.$transaction`.
- Recurring occurrences each run a full `RegularBookingService.createBooking` with no outer transaction (`RecurringBookingService.ts:74–106`).
- Extra seats are written in a separate transaction (`handleSeats/create/createNewSeat.ts:44`), and the first seat is written outside `saveBooking`.
- The only existing row-lock precedent is `SELECT … FOR UPDATE` in `createNewSeat.ts`.

**Decision**: Use a **reserve → attach → release** protocol on `SessionPackRedemption` rows, guarded by a row lock on the purchase.

1. **Reserve** happens before any booking write, in `SessionPackRedemptionService.reserve({ purchaseUid, count, email, eventTypeId, accessProof })`.
   - It opens one transaction and runs `SELECT … FROM "SessionPackPurchase" WHERE id = $1 FOR UPDATE`.
   - It re-validates FR-018: status `ACTIVE`, not expired, approved coverage of `eventTypeId`, the email belongs to the buyer or a current member, and the proof is valid.
   - It checks `sessionsUsed + count <= sessionsTotal`.
   - It increments `sessionsUsed` by `count` and inserts `count` redemptions with `status = RESERVED`, a `reservationToken` and `reservedUntil = now + 15 min`.
   - It returns the token.
   - The raw SQL lives only in `PrismaSessionPackPurchaseRepository`.
2. **Attach** happens inside the booking's own write transaction.
   - In `saveBooking`, an optional `packReservation` parameter makes it run `tx.sessionPackRedemption.updateMany({ where: { reservationToken, status: RESERVED, bookingId: null }, take one … })`, which sets `status = USED`, `bookingId` and `bookingSeatId` (if any).
   - Seat paths call the same repository method inside `createNewSeat`'s transaction. The first seat is attached right after its seat row is created.
   - If attach finds no reserved row (for example the reservation expired), the transaction throws, so no booking is created without a session.
3. **Release** happens in a `finally`/`catch` around booking creation (single, recurring and seat).
   - Any redemptions still `RESERVED` under the token are set to `RELEASED`, and `sessionsUsed` is decremented in the same locked transaction.
   - A sweep (R10) releases reservations past `reservedUntil` in case the process crashed.

**Recurring bookings (FR-021)**
- `RecurringBookingService` reserves **N = number of occurrences** once, up front, and refuses the whole series if the reserve fails.
- It passes the same token to each occurrence, and each occurrence attaches exactly one row.
- If an occurrence throws, the remaining unattached reservations are released.
- Occurrences that were already created keep their sessions, because they are real bookings. This matches how recurring bookings already behave on failure today.

**Rationale**
- The row lock serialises concurrent redemptions, so `sessionsUsed` can never exceed `sessionsTotal` (acceptance 2.8).
- Reservation rows make "released if the booking is not created" explicit and auditable.
- One protocol covers single, recurring and seated bookings.

**Alternatives considered**
- Prisma field-reference conditional update (`sessionsUsed < sessionsTotal`). It cannot express `+ N <= total` for a series, and it cannot atomically create redemption rows.
- Doing the whole thing inside `saveBooking`. It does not cover seats or recurring series, which write outside that transaction.
- Post-booking best-effort counting, as in the PRD. Rejected by the spec (G4).

## R6. Skipping payment when a pack pays (FR-019, FR-023)

**Decision**
- In `RegularBookingService.handler`, right after `paymentAppData` is computed (around `:664`), call `SessionPackBookingService.prepare(...)` when `reqBody.sessionPack` is present.
  - It checks the feature flag (refuse if off) and the access proof (R7), then calls `reserve` (R5).
  - On success it returns a `PackBookingContext { purchaseUid, reservationToken, title, sessionsLeftAfter }`.
- With a context present, the handler overrides the price only on the handler's local copy:
  - The price passed to `getRequiresConfirmationFlags` becomes 0, so the event type's own `requiresConfirmation` still applies (acceptance 2.4) and `price > 0` no longer blocks confirmation-by-default.
  - `bookingRequiresPayment` is false.
  - `buildNewBookingData` sets `paid: true`.
- A pre-flight error throws `ErrorWithCode(ErrorCode.SessionPackNotUsable)`, which maps to HTTP 400 with the message key `session_pack_cannot_be_used` ("This pack can't be used for this booking.").
- All other validation (limits, minimum notice, booker email verification, seats) runs unchanged.

**Rationale**: This is a minimal, local change to the booking service. Price add-ons from booking fields (`handlePayment.ts:71–160`) are skipped too, because `handlePayment` is never called. That matches FR-023 ("the pack price is the only charge").

**Alternatives considered**: Adding a "pack" payment app. Rejected because payment apps are per event type and per credential, while packs span hosts.

## R7. Proving control of the email (FR-015, acceptance 2.7/2.9, SC-004)

**Findings**
- Booker email verification is stateless TOTP: `sendEmailVerificationByCode` in `packages/features/auth/lib/verifyEmail.ts` with a 900 s step, and `verifyCodeUnAuthenticated` in `packages/features/auth/lib/verifyCodeUnAuthenticated.ts`.
- There is a public tRPC `viewer.auth.sendVerifyEmailCode` (rate limited) and a `VerifyCodeDialog` component.

**Decision**: Introduce a short-lived **pack access token**.

- **Format**: `base64url(JSON{ email, scope, exp, purchaseUid? }) + "." + HMAC-SHA256(payload, key)`.
  - The key is derived from `CALENDSO_ENCRYPTION_KEY` with a fixed `"session-packs:v1"` context.
  - It is signed with Node `crypto`, with no new dependency.
  - It lives in `packages/features/session-packs/lib/packAccessToken.ts` and compares with `timingSafeEqual`.
- **Ways to obtain one**:
  - **Email code**: the Booker reuses `sendVerifyEmailCode` to send the code. The new public procedure `sessionPacks.public.verifyEmail({ email, code })` checks it with `verifyCodeUnAuthenticated` and returns `{ token (scope "email", 2 h TTL), packs }`.
  - **Manage pack link**: the Manage page, having validated the manage code, generates **Book with this pack** links. Each link carries a token with scope `"purchase"` bound to the buyer's email and `purchaseUid`, with a 2 h TTL.
  - **Signed-in session**: when the request session's verified email equals the booking email, no token is needed.
- **Server enforcement**:
  - The panel list endpoint requires a valid token or a matching session.
  - The booking submission also requires one (`reqBody.sessionPack.accessToken`). Its email, normalised, must equal the booking's attendee email.
  - A `"purchase"`-scoped token also has to match `purchaseUid`.
- **Non-disclosure**: before proof, the Booker only calls `sessionPacks.public.isEventTypeCovered({ eventTypeId })`. It reveals whether the *event type* accepts packs, which is public information already shown on sales pages, and nothing about any email. It drives a "Have a session pack? Use it" link. Wrong or expired codes return the same generic error as today's verification.
- **Rationale**: Using a token rather than resending the TOTP at submit keeps "one confirmation per device session" (SC-002, stored in `sessionStorage`). TOTP windows expire after 15 minutes, which would otherwise force re-entry on slow bookings.
- **Alternatives considered**: Requiring a code on every booking. Rejected by SC-002. Persisting verification server-side in a new table. Unnecessary when stateless HMAC tokens are enough.

## R8. Moving sessions on reschedule and returning them on cancel (FR-024–FR-027, User Story 3)

**Findings**
- A reschedule writes the new booking and sets the old one to `CANCELLED, rescheduled: true` inside the same `saveBooking` transaction (`createBooking.ts:253–263`). The new booking inherits `paid` (`:233`).
- Cancellation paths that write `CANCELLED`/`REJECTED`:
  - `handleCancelBooking.ts:367–402` (single and recurring)
  - `handleSeats/cancel/cancelAttendeeSeat.ts:62–70` (deletes the seat and attendee)
  - `confirm.handler.ts:396–427` (reject)
  - `requestReschedule.handler.ts:80–85`
  - `handleDeleteCredential.ts:285–299`
  - `BookingRepository.cancelBookingForManagedEventReassignment`
  - `lastAttendeeDeleteBooking.ts`, `combineTwoSeatedBookings.ts`
  - app-store `hitpay`, `vital`, `wipemycalother`

**Decision**
- **Carry-over**: inside the same `saveBooking` transaction, when `originalRescheduledBooking` has a `USED` redemption, the repository moves it: `bookingId` becomes the new booking and `carriedOverFromBookingUid` becomes the old uid. An audit row records `CARRIED_OVER`. `sessionsUsed` does not change, and validity and expiry are **not** checked (FR-025).
  - Seated reschedules: attendee moves (`attendeeRescheduleSeatedBooking.ts`) and owner merges (`combineTwoSeatedBookings.ts`) update the seat linkage.
  - The client cannot switch packs on a reschedule. `reqBody.sessionPack` is ignored when `rescheduleUid` is set.
- **Return rule**: a redemption is returnable when its status is `USED` and any of these hold:
  - its booking's status is `CANCELLED` or `REJECTED`
  - its booking was deleted (`bookingId` became null)
  - it is a seat redemption whose seat was deleted (`bookingSeatId` became null)

  Carried-over redemptions already point at the live new booking, so the old booking's reschedule-cancellation can never match. That removes double counting by construction. **Request reschedule** leaves the redemption on the cancelled booking, so it is returned (acceptance 3.5).
- **Executing returns**: `SessionPackRedemptionService.returnForBookings(bookingIds, actor)` locks the purchase, flips `USED → RETURNED` with a conditional update, decrements `sessionsUsed` by the number of rows actually flipped, and writes audit rows. Because the conditional update can flip a row only once, a session is returned at most once.
  - It is **called directly** from the main paths for immediacy: `handleCancelBooking` (single, recurring and seat), `confirm.handler` (reject) and `requestReschedule.handler`.
  - The **reconciliation sweep** (R10) applies the same rule every 5 minutes, which covers every other system path (credential deletion, managed reassignment, integrations, account clean-up) without editing each one.
- **Rationale**: The rule depends on durable state rather than on which code path ran, so a missed hook only delays a return. It never double counts.
- **Alternatives considered**: Patching every status write. Too many sites, and new ones would silently break the invariant. A Postgres trigger. No precedent in the repo, and it hides business logic in the database.

## R9. Feature flag (FR-035)

- **Decision**:
  - Add `"session-packs": boolean` to `AppFlags` in `packages/features/flags/config.ts`.
  - Seed it through a migration with `enabled = false` and type `RELEASE`, following `20260226000000_seed_sink_shortener_feature`. GA flips it by data change or a follow-up migration.
  - Check it with `FeaturesRepository.checkIfFeatureIsEnabledGlobally("session-packs")`.
  - Naming the navigation item `"session-packs"` makes `useShouldDisplayNavigationItem` hide it automatically.
- **When the flag is off**:
  - Pages return `notFound()`.
  - The public procedures return empty or not-found.
  - A booking with `sessionPack` is refused.
  - Carry-over and return logic **still run**, because they depend only on existing redemptions (FR-035).

## R10. Scheduled work

**Findings**: There are cron routes at `apps/web/app/api/cron/*/route.ts`, authorised with `CRON_API_KEY` and scheduled by `.github/workflows/cron-*.yml`. A database-backed tasker (`packages/features/tasker`) supports `scheduledAt` and `referenceUid`, and is processed every minute by `/api/tasks/cron`.

**Decision**
- **Tasker tasks**, registered in `tasker/tasks/index.ts`:
  - `sessionPackExpiringNotice`: scheduled at activation for `expiresAt − 7 days` with `referenceUid = purchaseUid`. The handler re-checks that the purchase is active and has sessions left, and that `expiringNotifiedAt` is null, then sends the email and stamps the purchase.
  - `sessionPackPendingLapse`: scheduled at `createdAt + 24 h`. It makes one last provider check, then sets the purchase to `LAPSED`.
- **Cron route** `apps/web/app/api/cron/session-packs/route.ts`, plus `.github/workflows/cron-session-packs.yml` every 5 minutes. It runs three idempotent sweeps:
  - release expired reservations
  - return sessions for cancelled, rejected or deleted bookings (R8)
  - reconcile pending payments (R4)

  Each sweep is batched (≤ 500 rows per run) and uses indexed queries.
- **Rationale**: These reuse existing infrastructure. trigger.dev is optional in this edition, and the tasker works without it.
- **Alternatives considered**: trigger.dev `schedules.task`. Possible later. The DB tasker keeps self-hosters working without extra services.

## R11. Emails (FR-032–FR-034, User Story 8)

**Decision**

New templates follow the `BaseEmail` and `renderEmail` pattern:

| Email | Class | React template | Recipient | Send |
|---|---|---|---|---|
| Pack purchased | `packages/emails/templates/session-pack-purchased-email.ts` | `src/templates/SessionPackPurchasedEmail.tsx` | Buyer | |
| Pack running low | `session-pack-running-low-email.ts` | `SessionPackRunningLowEmail.tsx` | Buyer | Once, guarded by `runningLowNotifiedAt` |
| Pack expiring | `session-pack-expiring-email.ts` | `SessionPackExpiringEmail.tsx` | Buyer | Once, guarded by `expiringNotifiedAt` |
| Coverage approval request | `session-pack-coverage-request-email.ts` | `SessionPackCoverageRequestEmail.tsx` | Covered host | |

- The senders live in a split file, `packages/emails/session-pack-email-service.ts`, like `billing-email-service.ts`.
- **Booking emails**:
  - Add an optional `sessionPack?: { title: string; sessionsLeft: number; buyerEmail: string; manageUrl: string }` to `CalendarEvent` (`packages/types/Calendar.d.ts`).
  - `BaseScheduledEmail.tsx` (`:138–148`) renders a "Paid with {title} · {n} left" `Info` row **instead of** the price row.
  - The Manage link is rendered only when the email's recipient address, normalised, equals `buyerEmail`. Attendee emails are built per recipient, so a guest or member never gets it. Organizer emails get the paid-with block without the link.
  - `CalEventParser` (calendar descriptions) is **not** changed (spec: no pack info in calendar events).
- **Running-low trigger**: after the booking flow's attach succeeds, the post-booking step checks whether `sessionsTotal − sessionsUsed === 1` and `runningLowNotifiedAt` is null. If so, it sets the timestamp with a conditional update and sends. This gives once per purchase (acceptance 8.1).

## R12. In-app notification for coverage approvals (User Story 4, acceptance 4.2)

- **Decision**: There is no in-app inbox in this codebase; only web-push subscriptions exist. "Notified in-app" is implemented as:
  - an **Approvals** tab under **Packs**
  - a count badge on the **Packs** navigation item, using `NavigationItem.badge`
  - the email above

  The **Packs** item shows when the flag is on **and** the user either has a pack-capable payment app installed or has at least one coverage request. A user with requests but no payment app sees only the Approvals tab.
- **Alternatives considered**: Building a notification inbox. Rejected as out of scope. Web push only. Rejected because it is not configured on most instances (VAPID keys optional).

## R13. Teams and team event types (FR-005, acceptance 4.5)

- **Finding**: Cal.diy has no teams UI or router (`bookings/[status]/page.tsx:42`: "No teams in cal.diy"). The `Team` and `Membership` models and `EventType.teamId` still exist, and legacy data may contain them.
- **Decision**:
  - The approval rule is still implemented generically: for an event type with a `teamId`, the approvers are accepted memberships with role `ADMIN` or `OWNER`. Approval is automatic when the pack owner is one of them.
  - **Valid for** search includes team event types only if they are not hidden.
  - No team UI is built.
  - This costs one membership query in `SessionPackCoverageService` and keeps the spec requirement satisfied for instances that carry team data.

## R14. Routes and URL collisions (FR-007, FR-013)

**Decision**

| Purpose | URL | App Router file |
|---|---|---|
| Host list | `/packs` | `apps/web/app/(use-page-wrapper)/(main-nav)/packs/page.tsx` |
| Host pack detail and editor | `/packs/[id]` | `(main-nav)/packs/[id]/page.tsx` |
| Host holders | `/packs/[id]/holders` | `(main-nav)/packs/[id]/holders/page.tsx` |
| Host approvals | `/packs/approvals` | `(main-nav)/packs/approvals/page.tsx` |
| Public sales page | `/{user}/packs/{slug}` | `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx` |
| Payment return | `/{user}/packs/{slug}/purchased?purchase={uid}` | `[user]/packs/[slug]/purchased/page.tsx` |
| Manage pack | `/pack-manage/{code}` | `apps/web/app/(booking-page-wrapper)/pack-manage/[code]/page.tsx` |
| Profile Packs tab | `/{user}?tab=packs` | Query parameter on the existing profile page; no new route |

- **Why `/pack-manage/{code}`**: putting manage under `/packs/...` in a different route group from the host `/packs` area risks layout and segment clashes in the App Router. A distinct top-level segment avoids that. It is automatically excluded from org rewrites by `pagesAndRewritePaths.ts`.
- **Event type with slug `packs`**: its booking URL `/{user}/packs` still resolves to `[user]/[type]`, but its embed URL `/{user}/packs/embed` would now hit the static `packs` segment. Mitigations:
  - (a) Add `"packs"` to a reserved list in event-type slug validation for **new or changed** slugs (`eventTypeSlug` in `packages/lib/zod/eventType.ts`, re-exported by `packages/prisma/zod-utils.ts`).
  - (b) Add a static `[user]/packs/embed/page.tsx` that renders the existing event-type embed page with `type = "packs"`, so existing embeds keep working.
  - (c) Pack slugs cannot be `embed` or `purchased`.
- **Permission checks** go in `page.tsx`, never `layout.tsx` (CLAUDE.md): session check, flag check, and the owner check through the service.

## R15. Booker integration (FR-015–FR-017, FR-021)

**Decision**
- Add `sessionPack: { purchaseUid: string | null; accessToken: string | null; email: string | null; packs: PackForBookerDto[] }` to the Booker store (`packages/features/bookings/Booker/store.ts`), with setters.
- New component `apps/web/modules/bookings/components/SessionPackPanel.tsx`, rendered by `BookEventForm.tsx` above the submit button when:
  - the flag is on (passed from server props)
  - `isEventTypeCovered` is true
  - the Booker is not rendered by the platform atom (`isPlatform` false). Atoms and API v2 are out of scope.
- **Before proof**: a "Have a session pack? Use it" link. Clicking it sends the code (existing `sendVerifyEmailCode`) and opens the existing `VerifyCodeDialog`. If the event type already requires booker verification, the same code is reused.
- **After proof**: list the packs and pre-select the earliest `expiresAt` (nulls last) among those covering the event type. When one is selected:
  - hide price (`event-meta/Details.tsx`) and payment
  - label the button `book_with_pack`
  - cap the recurring count (`event-meta/Occurences.tsx`) at `sessionsLeft`
- The token and selection are passed through `mapBookingToMutationInput` / `mapRecurringBookingToMutationInput` (`booking-to-mutation-input-mapper.tsx`) as `sessionPack: { purchaseUid, accessToken }`.
- The **Book with this pack** link opens `/{owner}/{eventSlug}?packPurchase={uid}&packToken={token}&email={buyer}`. The wrapper reads these once into the store, then removes them from the URL with `history.replaceState`.
- **Embeds** use the same `Booker.tsx`, so the panel works in embeds with no extra code.

## R16. Booking input schema (FR-018) and webhooks (FR-019)

**Decision**
- **Booking input**:
  - Add `sessionPack: z.object({ purchaseUid: z.string().min(1).max(64), accessToken: z.string().max(2048).optional() }).optional()` to `bookingCreateBodySchema` (`packages/features/bookings/lib/bookingCreateBodySchema.ts`).
  - Omit it from `bookingCreateBodySchemaForApi`, so API v1/v2 cannot redeem packs (out of scope).
- **Webhooks**: add an optional `sessionPackPurchaseUid?: string` to `EventPayloadType` (`packages/features/webhooks/lib/sendPayload.ts:81–104`) and set it in `webhookData` (`RegularBookingService.ts` around `:2236`). It is additive and non-breaking (`api-no-breaking-changes.md`).
  - The versioned builder (`BaseBookingPayloadBuilder.ts`) gets the same optional field so API-v2-originated events stay consistent. API v2 cannot create pack bookings, but host reschedules and cancels through API v2 still emit events for existing pack bookings.

## R17. Audit trail (FR-036)

- **Decision**: Use a dedicated append-only `SessionPackAuditLog` table, written inside the same transaction as every state change. The existing `BookingAudit` system is not used.
- **Rationale**:
  - `BookingAudit` is keyed by `bookingUid`, but many pack events have no booking (activation, adjustment, closure, coverage approval).
  - `BookingAudit` is written asynchronously through the tasker and is not yet wired into booking flows, while FR-036 needs before/after counts to be consistent with the change.
  - Pack events that involve a booking still record `bookingUid`.
- **Alternatives considered**: Extending the `BookingAuditAction` enum. Rejected because it would mix non-booking events into a booking-keyed log.

## R18. Rate limiting (FR-037)

- **Decision**: Use `checkRateLimitAndThrowError({ rateLimitingType: "core", identifier })` inside each public handler, matching `sendVerifyEmailCode.handler.ts:15–30`. Identifiers:
  - `sessionPacks.verifyEmail:${piiHasher.hash(ip)}`
  - `sessionPacks.isCovered:${hash(ip)}`
  - `sessionPacks.checkout:${hash(ip)}` and `…:${hash(email)}`
  - `sessionPacks.manage:${hash(ip)}`, applied on every manage-code page load and member mutation
- Manage codes are 32 random bytes encoded base64url (`crypto.randomBytes`). Lookup uses a SHA-256 hash (`manageCodeHash @unique`). The code is also stored encrypted (`manageCodeEncrypted`, using the existing `symmetricEncrypt`, the same scheme as credential keys) so the Manage link can be rebuilt for the buyer's booking emails (acceptance 8.3). A database read alone does not reveal working links.

## R19. Email normalisation (FR-038)

- **Decision**:
  - A single helper `normalizePackEmail(email) = email.trim().toLowerCase()` lives in `packages/features/session-packs/lib/normalizePackEmail.ts`.
  - Every write of `buyerEmail` or member `email` and every comparison goes through it. This includes token emails and booking attendee emails at redemption.
  - Columns hold the normalised value, so unique constraints (`@@unique([purchaseId, email])`) are effectively case-insensitive. This follows the existing `toLowerCase()` pattern in `UserRepository`. There is no `citext` in the schema.

## R20. Account deletion (edge case)

- **Decision**:
  - `SessionPack.ownerId` uses `onDelete: Cascade`, so packs, purchases, members, coverage and audit rows are removed with the owner.
  - `SessionPackRedemption` cascades from its purchase. `bookingId` is `SetNull`, so bookings are never deleted by pack removal.
  - The delete-account dialog (`apps/web/modules/settings/my-account/profile-view.tsx:321–365`) shows a warning when `sessionPacks.activePurchaseCount > 0`.
  - Coverage rows for event types owned by the deleted user cascade from `EventType`.

## R21. Testing strategy (`testing-coverage-requirements.md`, SC-003, SC-004)

- **Unit (Vitest)**: services with in-memory fake repositories cover eligibility rules, earliest-expiry selection, token signing and verification, normalisation, the return rule, the adjustment bounds and the amount/currency check. Target ≥ 80% coverage of new code.
- **Integration (`*.integration-test.ts`, `VITEST_MODE=integration`)**:
  - repository row-locking under concurrency: 20 parallel reserves for 1 remaining session give exactly one success
  - reserve → attach → release
  - carry-over on reschedule
  - return idempotency (calling it twice returns once)
  - sweep correctness
  - activation idempotency
- **Booking flow tests**: extend the existing `handleNewBooking` test harness (`packages/features/bookings/lib/handleNewBooking/test/`) for:
  - booking with a pack (no payment, `paid: true`)
  - requires-confirmation followed by reject returns the session
  - a recurring series that exceeds the balance is refused
  - seat booking and seat cancel
- **E2E (Playwright, `apps/web/playwright/session-packs.e2e.ts`)**: uses `mock-payment-app`. Creates a pack, buys it, books with it, reschedules, cancels, and checks the balances.
- **Security tests**: booking with a forged, expired or other-email token; manage-code brute force hitting the rate limit; a holder list requested by a non-owner (FORBIDDEN).
