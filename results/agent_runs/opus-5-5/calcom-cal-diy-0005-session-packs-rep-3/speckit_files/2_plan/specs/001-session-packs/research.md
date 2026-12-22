# Research: Session Packs — sell sessions in bundles

**Feature**: `001-session-packs` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question raised while filling the plan's Technical Context. No question could be put to a person, so each item is a decision made from reading the codebase. Each one gives the decision, the rationale and the alternatives considered.

---

## R1. Project constitution

- **Decision**: `.specify/memory/constitution.md` is still the unfilled template (all placeholders, no version). The plan's gates use the rules the repository already enforces: `CLAUDE.md` and `agents/rules/*.md`. The gates are vertical slices, repository/DTO boundaries, DI, select-over-include, no `as any`, ErrorWithCode vs TRPCError, i18n, tests, PR size, and asking before schema changes or new dependencies.
- **Rationale**: These rules are the project's real, checked-in constitution. Running `/speckit-constitution` is a separate step and outside this command.
- **Alternatives considered**: Skip the Constitution Check. Rejected, because the gate would then be empty and meaningless.

## R2. Where the feature code lives

- **Decision**: The new vertical slice is `packages/features/session-packs/`, with `repositories/`, `services/`, `lib/`, `di/` and `emails` glue. The tRPC routers are `packages/trpc/server/routers/viewer/sessionPacks/` (authed) and `packages/trpc/server/routers/publicViewer/sessionPacks/` (public). Web UI goes in `apps/web/modules/session-packs/`. Pages go in `apps/web/app/...`. Payment-provider checkout adapters go in the matching `packages/app-store/<app>/lib/`. DTOs go in `packages/lib/dto/SessionPack*.ts`.
- **Rationale**: This matches `architecture-vertical-slices`, `architecture-features-modules`, `data-dto-boundaries` (DTOs in `packages/lib/dto/`) and `architecture-circular-dependencies`: app-store must not import features, so provider code stays in app-store behind an interface that features consumes. `ooo` is the closest existing router to copy (handler/schema pairs). `hashedLink` is the closest DI example.
- **Alternatives considered**: Putting everything under `packages/features/bookings`. Rejected, because packs are their own domain. Bookings only call a narrow redemption interface.

## R3. Taking payment for a pack (no booking exists yet)

- **Findings**: `IAbstractPaymentService` (`packages/types/PaymentService.d.ts`) and every implementation take a `bookingId`. `Payment.bookingId` is a required `Int`. `handlePaymentSuccess` is entirely booking-centric. In this community edition `apps/web/pages/api/integrations/stripepayment/webhook.ts` returns 404, so there is no Stripe push notification at all. PayPal has a capture endpoint and a webhook.
- **Decision**: Do not reuse `Payment`, `IAbstractPaymentService` or `handlePaymentSuccess`. Add a small, separate interface instead, `IPackCheckoutService`, with `createCheckout({ amount, currency, purchaseUid, buyerEmail, title, successUrl, cancelUrl })` → `{ externalId, redirectUrl }` and `retrieveCheckout(externalId)` → `{ status: "paid" | "pending" | "failed", amount, currency, refunded }`. Implement it in:
  - `packages/app-store/stripepayment/lib/PackCheckoutService.ts`. This uses a Stripe Checkout Session in `payment` mode on the host's connected account (`stripeAccount: credentials.stripe_user_id`, the same keys `StripePaymentService` uses).
  - `packages/app-store/paypal/lib/PackCheckoutService.ts`. This uses a PayPal order created with the host's credential, then `captureOrder` on return.
  - `packages/app-store/mock-payment-app/lib/PackCheckoutService.ts`. This is for local development and tests.

  A hand-written map `packages/app-store/_utils/payments/packCheckoutServices.ts` is keyed by `app.dirName`. It is not a `*.generated.ts` file, so it does not depend on app-store-cli. The pack form's payment-app picker only lists installed payment apps that have an entry in this map.
- **Activation is pull-based and verified on the server**: the provider redirects the buyer to `GET /api/session-packs/checkout/return?purchase=<uid>`. The server calls `retrieveCheckout` with the owner's credential. It activates the purchase only if the status is `paid` and the amount and currency equal the snapshot stored on the purchase (FR-008). The activation is a conditional `PENDING → ACTIVE` update, so duplicate returns, reloads and a later webhook are idempotent, and the email is sent only by whichever call wins the transition. The sales-page success view polls `publicViewer.sessionPacks.purchaseStatus`, which retries `retrieveCheckout` (rate limited) for buyers who close the tab before the redirect. The PayPal webhook handler gains a branch for orders tagged `custom_id = "pack:<uid>"` that calls the same activation service.
- **Rationale**: Changing `Payment.bookingId` to nullable would ripple through every payment app, `handlePaymentSuccess`, the payment page and all their types, which is far beyond this feature's PR budget. Pull verification works without the missing Stripe webhook and makes amount/currency verification a single code path.
- **Alternatives considered**:
  - (a) A nullable `Payment.bookingId`. Rejected for the blast radius above.
  - (b) A placeholder booking to hang the payment on. Rejected: it pollutes booking lists, webhooks and availability.
  - (c) Supporting every payment app (alby, hitpay, btcpayserver). Deferred: each needs its own adapter, and they are not used by the design partners. The picker shows only supported apps, so the behaviour is explicit.

## R4. Refunds and chargebacks (edge case "flagged for the host")

- **Decision**: The purchase has a `refundFlaggedAt` timestamp. It is set when (a) the PayPal webhook delivers `PAYMENT.CAPTURE.REFUNDED` / `PAYMENT.CAPTURE.REVERSED` for a pack order, or (b) the host opens a purchase in **Holders** and `retrieveCheckout` reports `refunded: true`. The latter is a rate-limited refresh, because Stripe has no webhook in this edition. Flagging never changes the status. Closing stays manual, per the spec.
- **Alternatives considered**: A nightly sweep over all active purchases. Rejected for v1: it costs provider API calls for every purchase, for a rare event.

## R5. Proving control of the email (FR-013 to FR-015)

- **Findings**: Booker codes are stateless TOTP: `sendEmailVerificationByCode` in `packages/features/auth/lib/verifyEmail.ts` generates them and `verifyCodeUnAuthenticated` in `packages/features/auth/lib/verifyCodeUnAuthenticated.ts` checks them (15-minute step, already rate limited). Sending goes through the public tRPC `viewer.auth.sendVerifyEmailCode`. The Booker UI is `VerifyCodeDialog` plus `useVerifyEmail` / `useVerifyCode` in `apps/web/modules/bookings/`. A 15-minute code may expire before the booking is submitted.
- **Decision**: Reuse the existing send-code endpoint and the existing code check unchanged. Add one public procedure, `publicViewer.sessionPacks.verifyEmail({ email, code })`. It calls `verifyCodeUnAuthenticated` and, on success, returns a **pack access token**: an HMAC-SHA256 signed payload `{ email (lower-cased), purpose: "session-pack", iat, exp = iat + 60 min }`, signed with `CALENDSO_ENCRYPTION_KEY` using `node:crypto`. The token is held in the Booker store, in memory only, for the rest of that booking flow (FR-013). Every pack lookup and every booking that names a pack must present it. The server re-verifies the signature and expiry, and that the token's email equals the booking's `responses.email` after lower-casing (FR-015). The token is required on every pack booking even when the event type does not require booker email verification.
- **Uniform responses (FR-014)**: `verifyEmail` returns the same error for a wrong code whether or not the email holds packs. The `listForBooker` lookup is only reachable with a valid token, so before verification there is no response that could differ. Rate limits use the existing `checkRateLimitAndThrowError`:
  - `sessionPacks.verify:${hashEmail(email)}` and `sessionPacks.verify.ip:${hash(ip)}` (core: 10/60s)
  - `sessionPacks.lookup:${hash(ip)}`
- **Rationale**: No new dependency. `jose` exists only in apps/web, and packages/features must not depend on it. The token only proves possession of the email, so a stolen token is worth as much as the code it replaced, and it is short-lived.
- **Alternatives considered**:
  - (a) Re-sending the raw code with the booking. Rejected: the code can expire mid-flow and would be checked twice.
  - (b) A server-side session table. Rejected as unnecessary state.

## R6. Atomic session use (FR-019, SC-003)

- **Findings**: Booking rows are written in `saveBooking` (`packages/features/bookings/lib/handleNewBooking/createBooking.ts`) inside `prisma.$transaction`. On reschedule, the same transaction also cancels the original booking. New seats are written in `handleSeats/create/createNewSeat.ts` inside a `$transaction`.
- **Decision**: Session use happens inside those same transactions, through `SessionPackRedemptionService.redeemInTransaction(tx, { purchaseId, bookingId, attendeeId?, count })`. That method:
  1. Runs a conditional `tx.packPurchase.updateMany({ where: { id, status: "ACTIVE", OR: [{ expiresAt: null }, { expiresAt: { gt: now } }], sessionsUsed: { lte: sessionsTotal - count } }, data: { sessionsUsed: { increment: count } } })`. `sessionsTotal` is read beforehand; it is immutable after purchase (FR-009), and manual adjustments only change `sessionsUsed`, so reading it first is safe.
  2. Throws `ErrorWithCode(ErrorCode.SessionPackNotUsable, "session_pack_not_usable")` when `count !== 1`. That rolls back the booking too.
  3. Inserts the `PackRedemption` row(s).

  Postgres re-evaluates the `WHERE` of a row-locking `UPDATE` under READ COMMITTED, so two concurrent last-session bookings cannot both pass. The audit entry and any running-low email are enqueued **after commit**, so side effects never hold up or roll back a booking. The balance itself is never best-effort.
- **Defence in depth**: the migration adds `CHECK ("sessionsUsed" >= 0 AND "sessionsUsed" <= "sessionsTotal")` and a partial unique index on `PackRedemption(bookingId, COALESCE(attendeeId, 0)) WHERE status = 'USED'`. One booking or seat can never hold two sessions.
- **Eligibility pre-check**: before slot and calendar work, `SessionPackEligibilityService.assertUsable(...)` runs the read-only checks: token email is the buyer or a current member, the pack covers the event type with approval, the purchase is active and unexpired, a session is left. This gives the user a fast, clear error. The conditional update above remains the authoritative check.
- **Alternatives considered**:
  - (a) `SELECT … FOR UPDATE` then update. Equivalent, but needs raw SQL.
  - (b) A Prisma field reference (`lte: fields.sessionsTotal`). It cannot express `total − count`.
  - (c) Best-effort after booking, as in the PRD. Rejected by the spec.

## R7. Recurring bookings (FR-022)

- **Findings**: `RecurringBookingService.handleNewRecurringBooking` calls `createBooking` once per occurrence, each in its own transaction. A series is not atomic today.
- **Decision**: Reserve, then convert.
  1. Before the first occurrence, `reserveInTransaction` takes `count = occurrences` in one conditional update and writes that many `PackRedemption` rows in status `RESERVED` with the series' `recurringEventId`. If there are not enough sessions, the whole series is refused before any booking exists.
  2. Each occurrence's `saveBooking` transaction converts one `RESERVED` row to `USED` with its `bookingId`; no increment happens.
  3. If any occurrence fails, a `finally` block calls `releaseReservations(recurringEventId)`. It returns the remaining `RESERVED` rows and decrements the balance, then cancels any occurrences already created through the normal cancel path, which also returns their sessions. This keeps the existing "series fails as a whole" behaviour.
  4. To survive a crash between steps, any `RESERVED` row older than 15 minutes is released lazily at the start of the next redeem, reserve or lookup on that purchase, inside the same transaction.

  The Booker caps the occurrence count at `sessionsLeft` on the client.
- **Alternatives considered**: One transaction around the whole series. Rejected: it would need a deep refactor of `RegularBookingService` (calendar calls inside a long DB transaction).

## R8. Seats (FR-023)

- **Decision**: Redemptions are keyed by `(bookingId, attendeeId)`; for seated events `attendeeId` is the seat attendee. Redemption happens inside `createNewSeat`'s transaction. `cancelAttendeeSeat` deletes the attendee and seat rows, so the return call is made just before that delete in the same flow. The FK is `onDelete: SetNull`, so the history is kept even if the attendee row disappears first. For seated reschedules (`attendeeRescheduleSeatedBooking`, `combineTwoSeatedBookings`), the redemption's `bookingId` is moved with the attendee as a carry-over, so the internal cancellation of the emptied booking (`lastAttendeeDeleteBooking`) finds no `USED` row to return.
- **Alternatives considered**: One redemption per booking (the PRD). Rejected by the spec (Assumptions → Seats).

## R9. Reschedule vs cancel (FR-025 to FR-027)

- **Findings**: The original booking is cancelled as part of a reschedule in `createBooking.ts` (same transaction), `combineTwoSeatedBookings.ts`, `lastAttendeeDeleteBooking.ts` (seat reschedule) and `BookingRepository.cancelBookingForManagedEventReassignment`. Real cancel or reject paths:
  - `handleCancelBooking.ts`, single and series
  - `cancelAttendeeSeat.ts`
  - `confirm.handler.ts`, REJECTED, single and series
  - `requestReschedule.handler.ts`
  - `hitpay/api/callback.ts`, `hitpay/lib/PaymentService.ts`
  - `handleDeleteCredential.ts` (unpaid only)
  - `vital/lib/reschedule.ts`, `wipemycalother/lib/reschedule.ts`, which are request-reschedule style
  - API v2 paths, which reuse `handleCancelBooking` / `confirmHandler`
- **Decision**: Sessions are returned through **status transitions on the redemption**, not booking status events:
  - **Carry-over** (reschedule): inside the reschedule's transaction, mark the original's `USED` redemption `CARRIED_OVER` and insert a new `USED` redemption for the new booking with `carriedOverFromId`. The balance does not change. Any later cancellation of the original finds no `USED` row, so nothing is returned (FR-025).
  - **Return** (cancel, reject, request reschedule, provider-driven cancel): `SessionPackRedemptionService.returnForBooking({ bookingId, attendeeId?, reason, actor })` runs `updateMany USED → RETURNED` and then decrements the balance by the number of rows changed, in one transaction. Calling it twice changes nothing the second time, so "exactly once" holds structurally (FR-026, SC-004). This includes multiple cancel paths racing each other.
  - **Call sites**: every real cancel/reject path listed above calls `returnForBooking` after its status write. For series cancellations it is called for every affected booking id. Managed-event reassignment is treated as a carry-over.
  - **Inherited `paid` flag**: `createBooking.ts` copies `paid` from the original booking, and `RegularBookingService` skips payment when `originalRescheduledBooking.paid`. A pack booking has `paid = true`. After **Request reschedule** the session has been returned, so the client's re-booking must not inherit `paid`. Rule: when the original has a `PackRedemption` that is not `USED`, the new booking does **not** inherit `paid`. The client either selects a pack again, which redeems a new session, or pays normally. This closes a free-booking hole the spec did not call out.
  - **Expired packs (FR-028)**: carry-over and return skip the expiry and status checks; only new redemptions check them.
- **Safety net**: a test helper and an admin-only check, `SessionPackReconciliationService.verify(purchaseId)`, assert `sessionsUsed = count(USED) + count(RESERVED) + Σ adjustments`. Integration tests run it after every scenario (SC-003, SC-004).
- **Alternatives considered**: Hooking a single "booking cancelled" event. Rejected: there is no central status-write method (`BookingRepository.updateBookingStatus` is used only by requestReschedule), and most paths write through Prisma directly.

## R10. Manual adjustments vs FR-027

- **Decision**: Adjustments change `sessionsUsed` by a signed `delta`, bounded to `0 ≤ sessionsUsed + delta ≤ sessionsTotal`. "Remove N sessions" is `+N used`; "add N sessions" is `−N used`. A `PackAdjustment` row stores the delta, a mandatory note and the actor. The audit entry records before and after values. Granting more than the purchased total is out of scope for v1; the host can add a new manual holder instead.
- **Rationale**: This follows FR-009 (total fixed at purchase) and FR-027 (used = holdings + net adjustments, never negative, never above total) exactly.
- **Alternatives considered**: Making the total editable. Rejected: it contradicts FR-009 and the R6 premise that the total is immutable.

## R11. Cross-host coverage and approval (FR-003 to FR-005)

- **Decision**: `PackCoverage(packId, eventTypeId, approvalStatus, decidedByUserId, decidedAt)` with `approvalStatus ∈ {APPROVED, PENDING, DECLINED, REVOKED}`. When the event type's `userId` equals the pack's `ownerId`, the row is created `APPROVED`. For anyone else it is created `PENDING`.
  - Approvals are made by the event type owner in the authed **Packs → Included in other packs** tab (`viewer.sessionPacks.coverageRequests`, `decideCoverage`). The owner sees which packs include their event types.
  - Usability is evaluated at booking time: `approvalStatus = APPROVED AND eventType.hidden = false`, and the event type still exists. Deletion cascades the coverage row. Changes therefore apply immediately to existing purchases for new bookings and never touch existing bookings (FR-005).
  - Team and managed event types (`userId` null) cannot be covered in v1. The search excludes them.
- **Search**: `viewer.sessionPacks.searchEventTypes({ query })` returns event types with `hidden = false` whose title, owner name or username matches (case-insensitive `contains`). It is limited to 20 results and uses a `select` of public fields only. It excludes event types that require a seat-less managed parent, and excludes team event types.

## R12. Public routes and route collisions

- **Findings**: `/[user]/[type]` lives in `apps/web/app/(booking-page-wrapper)/[user]/[type]`. Org rewrites (`apps/web/pagesAndRewritePaths.ts`) match only one or two segments. Top-level folder names are automatically excluded from username rewrites.
- **Decision**:
  - Sales page: `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx`. The static `packs` segment wins over `[type]` for `/x/packs`. A user whose event type slug is `packs` keeps working at `/x/packs`, because there the static segment has no page, only children. **Verify in implementation**: if Next resolves `/x/packs` to the folder without a page, add `[user]/packs/page.tsx`, which redirects to `/x?tab=packs` when the user has no event type called `packs` and renders that event type otherwise.
  - Manage page: `apps/web/app/(booking-page-wrapper)/packs/m/[code]/page.tsx`.
  - Host pages: `apps/web/app/(use-page-wrapper)/(main-nav)/packs/page.tsx` (list, with tabs for Packs, Holders and Included in other packs) and `apps/web/app/(use-page-wrapper)/packs/[id]/page.tsx` (edit).

  A top-level `packs` segment shadows a username `packs`, the same way the existing top-level routes (`/availability`, `/apps`, …) already shadow theirs. The repository has no reserved-usernames list, so this is accepted as is. Org subdomains are out of scope (spec: web app and embed only).
- **Profile tab**: `apps/web/modules/users/views/users-public-view.tsx` gains a "Packs" tab, rendered when `getServerSideProps` reports at least one non-archived pack whose payment app is still installed.

## R13. Booking request contract

- **Decision**: Add two optional fields to `bookingCreateBodySchema` (`packages/features/bookings/lib/bookingCreateBodySchema.ts`): `sessionPackPurchaseUid?: string` and `sessionPackToken?: string`. Both are optional, so the change is non-breaking for API v1/v2 and embeds. API v2 does not forward them, as packs are out of scope there.
  - When `sessionPackPurchaseUid` is present, `RegularBookingService` checks eligibility (R6) early, skips `handlePayment`, sets `paid = true`, and passes the redemption into `saveBooking` / `createNewSeat`.
  - All other event-type checks still run unchanged: requires confirmation, limits, minimum notice, booker email verification.
- **Pending confirmation**: the session is used at creation (status `USED`). Rejection returns it (R9).

## R14. Emails

- **Decision**: Four new templates in `packages/emails`, following `no-show-fee-charged-email.ts` and `src/templates/*Email.tsx`, with sender functions in a new `packages/emails/session-pack-email-service.ts`:
  - `PackPurchasedEmail`
  - `PackManageLinkEmail` (link replaced)
  - `PackRunningLowEmail`
  - `PackExpiringEmail`

  Booking emails: add an optional `sessionPack?: { title: string; sessionsLeft: number; manageUrl?: string }` to `CalendarEvent` (`packages/types/Calendar.d.ts`). `BaseScheduledEmail.tsx` renders a "Paid with pack" `<Info>` row instead of the price row when it is set. `manageUrl` is set only on the copy built for the booker's own email (FR-034). Organizer and other-attendee copies get the title only. Per the spec the pack does not go into the calendar event description, so `CalEventParser` is untouched.
- **Once-only reminders (FR-035)**: `runningLowEmailSentAt` and `expiringEmailSentAt` on the purchase are claimed with a conditional `updateMany(... sentAt: null)` before sending.
  - Running-low fires after commit when a redemption leaves `sessionsTotal − sessionsUsed = 1`.
  - Expiring is a new cron route, `apps/web/app/api/cron/sessionPackReminders/route.ts`, guarded by `CRON_API_KEY` exactly like `bookingReminder`. It is scheduled daily by `.github/workflows/cron-sessionPackReminders.yml`.

## R15. Audit trail (FR-036)

- **Findings**: `BookingAudit` (`packages/features/booking-audit`) is keyed by booking uid and has a closed set of booking actions. Pack events such as activation, member changes and link replacement have no booking.
- **Decision**: A dedicated append-only `PackAuditEntry` table, written by `SessionPackAuditService`. Fields: `purchaseId`, `action`, `actorType` (`OWNER | HOLDER | BOOKER | SYSTEM`), `actorUserId?`, `bookingId?`, `sessionsUsedBefore`, `sessionsUsedAfter`, `note?`, `createdAt`. Balance-changing entries are written **inside** the same transaction as the balance change, so they are consistent by construction. Non-balance entries (member change, link replacement) are written with their own change. The repository exposes no update or delete methods.
- **Alternatives considered**: Extending `BookingAuditAction`. Rejected: most pack events have no booking, and that system's producer is not yet wired into the booking flows.

## R16. Feature flag and navigation (FR-037)

- **Decision**: Add `"session-packs": boolean` to `AppFlags` (`packages/features/flags/config.ts`) and to the `initialData` in `apps/web/modules/feature-flags/hooks/useFlags.ts`. Seed it with migration `YYYYMMDDHHMMSS_seed_session_packs_feature` (`enabled = false`, `type = 'OPERATIONAL'`, `ON CONFLICT DO NOTHING`).
  - Navigation item `{ name: "session-packs", href: "/packs", icon: "package" }` in `apps/web/modules/shell/navigation/Navigation.tsx`. `useShouldDisplayNavigationItem` already hides items whose name matches a disabled flag. The item is additionally shown only when the user has an installed payment app, using the existing connected-apps data.
  - Server side, every pack router, page, cron route and the booking integration check `FeaturesRepository.checkIfFeatureIsEnabledGlobally("session-packs")`. When the flag is off, the booking flow rejects any `sessionPackPurchaseUid`.

## R17. Webhooks (FR-038)

- **Decision**: Add an optional top-level field `sessionPackPurchaseUid?: string` to `EventPayloadType` (`packages/features/webhooks/lib/sendPayload.ts`). Set it in the booking-created `webhookData` built in `RegularBookingService`. The field is additive, so the change is non-breaking (`api-no-breaking-changes`). No new triggers. The purchase `uid` is a public identifier, never the manage code.

## R18. Embed (FR-039)

- **Decision**: The Your sessions panel is part of the Booker form (`apps/web/modules/bookings/components/BookEventForm`), and the verification uses the existing `VerifyCodeDialog`. Both already render inside `/[user]/[type]/embed`. The token is held in the Booker zustand store (`packages/features/bookings/Booker/store.ts`), so no cookies are needed, which avoids third-party cookie issues in embeds. The sales and manage pages are not embedded in v1.

## R19. Manage code (FR-012)

- **Decision**: `randomBytes(16)` from `node:crypto`, encoded as base64url (128 bits, more than the required 80). Only `sha256(code)` is stored, in `manageCodeHash` (unique), so a database leak does not leak live links. The raw code exists only in the email and URL. Replacing it rewrites the hash in one update, emails the new link to the buyer, and writes an audit entry. The manage page and its mutations are rate limited per IP.

## R20. PR slicing (CLAUDE.md size limits)

- **Decision**: The feature is delivered as a chain of PRs, each under 500 lines and 10 code files. See plan.md → "Delivery slices". Schema plus migration comes first, behind the flag; it is an "ask first" item, and this plan records the request.
