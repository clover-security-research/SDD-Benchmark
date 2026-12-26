# Phase 0 Research: Session Packs

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available to answer questions. Every item below is a decision taken from reading the repository; the ones marked **CONFIRM** change scope or behaviour that a product owner should look at before or during the 2027-01-14 design-partner review. No `NEEDS CLARIFICATION` item is left open.

Findings are stated against the code as it is at commit `ae027bb70e`.

---

## R1. Where the feature lives

**Decision**: A new vertical slice `packages/features/session-packs/` (repositories, services, DI modules, DTO mappers, tests). tRPC routers under `packages/trpc/server/routers/viewer/sessionPacks/` (signed-in) and `packages/trpc/server/routers/publicViewer/sessionPacks/` (public). React code that uses tRPC under `apps/web/modules/session-packs/` and `apps/web/modules/bookings/`. Pages under `apps/web/app/`. DTOs in `packages/lib/dto/`.

**Rationale**: This is what `agents/rules/architecture-vertical-slices.md`, `architecture-features-modules.md`, `data-dto-boundaries.md` and `patterns-dependency-injection.md` require. `packages/features/**` may not import `@calcom/trpc`; `packages/app-store/**` may not import `@calcom/features`.

**Alternatives considered**: Building it as an app-store app (rejected: it needs to sit inside booking creation and cancellation, which app-store code cannot import). Putting the logic in tRPC handlers (rejected: forbidden by the repository rules, and the booking API routes do not go through tRPC).

---

## R2. Counting sessions safely (FR-025, FR-026, SC-003)

**Findings**: Booking rows are created in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` inside `prisma.$transaction` (the same transaction cancels the original booking on reschedule). New seats on an existing seated booking are created in `handleSeats/create/createNewSeat.ts`, also in a transaction. Prisma is 6.16 on PostgreSQL.

**Decision**:

1. `PackPurchase` carries `sessionsTotal` and `sessionsUsed`. One `PackRedemption` row exists per session taken.
2. A session is taken with one atomic statement, run **inside the booking transaction**:
   `UPDATE "PackPurchase" SET "sessionsUsed" = "sessionsUsed" + $n WHERE id = $id AND status = 'ACTIVE' AND ("expiresAt" IS NULL OR "expiresAt" > now()) AND "sessionsUsed" + $n <= "sessionsTotal" RETURNING "sessionsUsed"`.
   Zero rows returned means refusal; the transaction is rolled back, so no booking exists. The redemption row is inserted in the same transaction.
3. The database enforces the invariant independently of application code: `CHECK ("sessionsUsed" >= 0 AND "sessionsUsed" <= "sessionsTotal")`, plus a partial unique index so a booking (or a seat) can hold at most one live redemption.
4. A session is returned with a conditional state change, `UPDATE "PackRedemption" SET status = 'RETURNED' … WHERE id = $id AND status = 'IN_USE'`; the counter is decremented only when that statement changed a row. This is what makes "returned at most once" (FR-035) true under retries and races.
5. The raw statement lives only in `PrismaPackPurchaseRepository` (repositories already use `$queryRaw`/`$executeRaw`, e.g. `BookingRepository`).

**Rationale**: A conditional single-row update needs no explicit lock, cannot oversell, and holds its row lock only for the remainder of the booking transaction. Putting it in the booking transaction is the only way to make "taking a session and accepting the booking succeed or fail together" literally true.

**Alternatives considered**:
- *Record the session after the booking, best effort* (the PRD's shape): rejected by the spec; allows free bookings and overselling.
- *Derive the balance by counting redemption rows, no counter*: needs `SELECT … FOR UPDATE` or serializable isolation to be race-free; more lock time and retry handling for no gain.
- *Prisma `updateMany` with a field reference* (`sessionsUsed: { lt: fields.sessionsTotal }`): works for one session but cannot express `sessionsUsed + n <= sessionsTotal` for recurring series.
- *Redis or advisory locks*: Redis is optional in this deployment; a lock is not needed when the update itself is conditional.

**Latency (SC-007, FR-029)**: the pack path adds two indexed statements to the existing transaction. Everything else (emails, audit entries, low-balance check, metrics) runs after commit through the tasker and cannot fail the booking.

---

## R3. Recurring series (FR-030)

**Findings**: `RecurringBookingService` loops over occurrences and calls `RegularBookingService.createBooking` once per occurrence, sequentially, each with its own transaction. There is no surrounding transaction and a failure midway leaves earlier occurrences booked.

**Decision**: Before the loop, reserve all N sessions in one atomic statement (R2 with `$n = N`), creating N redemption rows in state `HELD` under one `reservationId`. Each occurrence's booking transaction then *claims* one held row (`HELD → IN_USE`, sets the booking). In a `finally` block, unclaimed rows are released. `HELD` rows older than 15 minutes are released by the reconciler (R6) in case the process died.

**Rationale**: "The whole series is refused and no session is used" needs an all-or-nothing check before the first booking is created; the Booker's cap is only a convenience.

**Alternatives considered**: Wrapping the whole series in one transaction (rejected: occurrence creation performs calendar and video calls and would hold the purchase row lock for seconds). Checking the balance first and then taking sessions one by one (rejected: races with other bookings; a series could be half-booked).

---

## R4. Seats (FR-031)

**Findings**: A seated event is one `Booking` with one `Attendee` + `BookingSeat` (`referenceUid`) per seat. `Booking.paid` is a single flag for the whole booking. `BookingSeat` rows are deleted when a seat is cancelled.

**Decision**: `PackRedemption` identifies what it paid for by `bookingId` plus an optional `seatReferenceUid` (plain string, no foreign key, because the seat row disappears on cancellation). Pack-paid status of a seat is read from its redemption row, never from `Booking.paid`. `Booking.paid` is set by a pack only when the pack booking creates the booking row.

**Alternatives considered**: One redemption per booking with a seat count (rejected: cannot return one seat to the right pack when several packs paid for seats on the same booking).

---

## R5. Where a pack booking is authorised, and what the client may say (FR-024, FR-027, FR-028)

**Findings**:
- The web Booker posts to `apps/web/pages/api/book/event.ts` and `recurring-event.ts`, which call the booking services with a `bookingMeta` object built on the server.
- `createBooking` stores `reqBody.metadata` from the client into `Booking.metadata`. Anything in booking metadata is therefore client-controlled.
- `getRequiresConfirmationFlags` treats any event type with a price as *not confirmed by default* (the booking waits for payment), and `bookingRequiresPayment` is skipped when `originalRescheduledBooking.paid` is true.

**Decision**:
1. The request carries one new optional field, `packPurchaseUid` — a *request* to use that purchase, nothing more.
2. Proof of email control (R7) is resolved by the API route from the session and the proof cookie and passed in `bookingMeta.provenEmails`. The services never read proof from the request body. API v1/v2 and Platform do not pass it, so pack bookings are refused there (out of scope for v1 per the spec).
3. `RegularBookingService` calls `PackBookingAuthorizer.authorize(...)` early (after the event type and booker email are known). It checks the feature switch, purchase state, expiry, approved coverage of this event type, and that the booker email is both proven and a holder email. Failure → `ErrorWithCode` with the single message "This pack can't be used for this booking." (mapped to HTTP 400), whatever the cause, so the response does not reveal which check failed.
4. On success the service treats the event type as free for this booking (`paymentAppData.price = 0`), so confirmation rules, the payment step and payment webhooks behave exactly as for a free event type; the booking row is written with `paid = true` and the session is taken in the same transaction (R2).
5. Pack linkage is read only from `PackRedemption`. Nothing is written to, or read from, `Booking.metadata`.

**Rationale**: Reusing the "free event type" path means requires-confirmation, booker email verification, limits, minimum notice and seats keep working without new branches (FR-028), and the conditional sits at one entry point as `patterns-factory-pattern.md` asks.

**Alternatives considered**: A `packPurchaseId` in booking metadata (rejected: client-writable). A separate "pack booking" endpoint (rejected: duplicates the Booker submit path and embed support).

---

## R6. Returning sessions on every route that ends a booking (FR-033, FR-035)

**Findings**: Booking status is set to `CANCELLED`/`REJECTED` in many places with no shared service:

| Route | File |
|---|---|
| Cancel (single, recurring bulk `updateMany`) | `packages/features/bookings/lib/handleCancelBooking.ts` |
| Cancel one seat / last seat | `handleSeats/cancel/cancelAttendeeSeat.ts`, `handleSeats/lib/lastAttendeeDeleteBooking.ts` |
| Reschedule (original cancelled in the create transaction) | `handleNewBooking/createBooking.ts` |
| Seated reschedules | `handleSeats/reschedule/**` (incl. `combineTwoSeatedBookings.ts`) |
| Host declines (single and recurring) | `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` |
| Request reschedule | `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts` |
| Managed-event reassignment | `BookingRepository.cancelBookingForManagedEventReassignment` |
| Payment credential removed | `packages/features/credentials/handleDeleteCredential.ts` |
| App-initiated reschedule | `packages/app-store/wipemycalother/lib/reschedule.ts`, `packages/app-store/vital/lib/reschedule.ts` |
| Booking row deleted (cascade from user deletion) | database |

There is **no** mechanism that lapses an unconfirmed request; a `PENDING` booking simply stays pending.

**Decision** — two layers:

1. **Explicit**: one idempotent service method, `PackSessionService.releaseForBookings({ bookingIds | seatReferenceUid, reason, actor })`, called at every route above that lives in `packages/features` or `packages/trpc`. It returns the session only if the booking's start time is still in the future (spec: no return after the start time).
2. **Reconciler (safety net)**: `PackSessionService.settle(purchaseId?)` finds live redemptions whose booking is cancelled, rejected, deleted, or still `PENDING` after its start time (the definition of "lapsed" for v1), and returns them using the same conditional update. It also releases stale `HELD` rows (R3). It runs (a) from a cron route every 5 minutes and (b) **before every balance read or session take for a purchase**, so a balance shown to anyone is already settled.

For routes the explicit layer cannot reach (app-store code cannot import `@calcom/features`; cascaded deletes), the reconciler is the mechanism. It decides "ended before start" from `Booking.updatedAt < startTime` (or from the start time snapshot on the redemption when the booking row is gone); if a later unrelated update pushed `updatedAt` past the start, the session stays used and the owner can restore it manually — the conservative side.

**Rationale**: "Any other route that ends the booking" cannot be guaranteed by call sites alone in a codebase with ten write sites and no shared cancel service; a single idempotent settle function that both layers share gives exactly-once semantics regardless of who gets there first.

**Alternatives considered**: A database trigger on `Booking.status` (rejected: the repository has no trigger convention, and the "before start time" rule and audit actor are awkward in SQL). A Prisma client extension (rejected: invisible coupling on the hottest table). Refactoring all cancel paths into one service first (rejected: far outside this feature's size; worth a separate proposal).

---

## R7. Reschedule accounting (FR-034 – FR-037)

**Decision**:
- **Carry-over**: in the reschedule transaction, the live redemption is re-pointed from the original booking to the new one (`UPDATE … SET bookingId = $new, carriedOver = true WHERE bookingId = $orig AND status = 'IN_USE'`). No counter change. Purchase status and expiry are deliberately **not** checked (FR-036); approved coverage of the *new* event type is.
- If zero rows were moved because another request already moved or returned the session, the transaction fails with the pack error. A reschedule never produces an unpaid "paid" booking.
- **New event type not covered**: the session is returned and the new booking is created with `paid = false` and the event type's real price, so the normal payment step applies.
- **Paid-inheritance guard** (bug class found while reading the code): today a rescheduled booking inherits `paid` from the original and skips payment. After **Request reschedule** the original's session has been returned, but the original still says `paid = true`. Without a guard the client's new booking would be free *and* the session back on the pack. Rule: if the original booking ever had a pack redemption and no longer holds a live one, `paid` is not inherited — the new booking either takes a session through the full FR-024 checks or pays normally.
- Seated reschedules move the redemption with the seat (`seatReferenceUid`) or with the booking, by the same conditional update.

---

## R8. Proving control of an email (FR-018 – FR-020, SC-004)

**Findings**:
- The existing booker confirmation (`sendVerifyEmailCode` → `verifyCodeUnAuthenticated`) is a stateless TOTP derived from `md5(email + CALENDSO_ENCRYPTION_KEY)` with a 15-minute step. A code is reusable within its window and is the same for everyone who requests it in that window. Its only guessing protection is `checkRateLimitAndThrowError`.
- `packages/lib/rateLimit.ts` returns "allowed" for every call when `UNKEY_ROOT_KEY` is not set, which is the default for self-hosted instances. On such an instance a 6-digit code can simply be enumerated.
- Nothing remembers a confirmed email across page loads; the Booker keeps it in memory.

**Decision**:
1. **Challenge**: a pack-specific, database-backed one-time code (`PackEmailChallenge`): 6 digits, stored hashed, 10-minute lifetime, single use, at most 5 wrong attempts, at most 3 open challenges per email. The existing "verify your email" code email template is reused for delivery. Limits are enforced in the database, so they hold without Unkey.
2. **Remembered proof**: on success the server creates `PackEmailProof` rows (hashed random browser token, email, 90-day expiry) and sets the token in an `HttpOnly; Secure; SameSite=None; Partitioned` cookie (`SameSite=Lax` and not `Secure` only on plain-http development). One browser token can hold proofs for several emails (a parent booking for two children under two addresses). Proofs are revocable server-side.
3. **Signed-in users**: a session whose user has that address as a verified primary or verified secondary email counts as proof, with no code.
4. **Manage link**: "Book with this pack" on the manage page is a POST that grants the browser a proof for the **buyer** email only, then redirects to the event type.
5. **Uniform behaviour**: on every event type covered by at least one approved, sellable pack (public information — the sales page lists it), the Booker offers "Have a pack? Confirm your email to use it" to any unproven email. Requesting a code always returns the same response and always sends a code, whether or not the email holds a pack. The panel query returns an identical empty result for "not proven" and "proven but holds nothing here"; it only ever returns purchases for emails in the server-resolved proven set. Emails are compared after `trim().toLowerCase()` only.

**Embed risk from the spec, resolved**: third-party iframes may refuse or partition cookies. `Partitioned` (CHIPS) makes the cookie work per embedding site in Chromium and Firefox. Where a browser still refuses it (Safari with cross-site tracking prevention), the confirm response also returns the proof token and the Booker keeps it **in memory only** and sends it in an `x-cal-pack-proof` header for the rest of that page session; the holder re-confirms on the next visit. Outcome: first-party pages meet SC-002 fully; embeds meet it per embedding site in most browsers, and degrade to "confirm once per visit" in the strictest ones. **CONFIRM** this degradation is acceptable for Kinetic's embedded weekly flow.

**Alternatives considered**: Reusing the TOTP flow unchanged (rejected: replayable and enumerable without Unkey — fails SC-004 on a default self-hosted instance). A signed stateless cookie/JWT (rejected: cannot be revoked, and adds key handling; a table row is cheap). `localStorage` for the token (rejected: readable by any script on the page).

---

## R9. Manage link (FR-038 – FR-042)

**Decision**: 32 random bytes, base64url, as the path segment of `/pack/[token]`. The database stores a SHA-256 hash (unique, used for lookup) and the token encrypted with `symmetricEncrypt` (`packages/lib/crypto.ts`, `CALENDSO_ENCRYPTION_KEY`) because the system must be able to put the same link into later emails to the buyer. Replacing the link writes a new pair; the old hash stops resolving immediately. The page sends `X-Robots-Tag: noindex, nofollow`, a `robots` meta tag and `Referrer-Policy: no-referrer`; unknown tokens return the same 404 as any missing page; lookups are rate limited per IP.

"Send me my manage link" takes an email and optionally a pack, always answers "If that address has a pack, we've sent the link", and sends only to buyer emails on record.

**Rationale**: 256 bits make guessing and enumeration infeasible even where rate limiting is disabled (R8 finding). Hash-for-lookup plus encrypted-at-rest means a read-only database leak does not hand out working links.

**Alternatives considered**: Storing the token in plain text like `HashedLink.link` (rejected: the link is a bearer credential for adding members and reading a person's appointment history). Hash only (rejected: the link could not be re-sent or included in later booking emails, which FR-041 and FR-047 require).

---

## R10. Selling a pack through a payment app (FR-010 – FR-014)

**Findings** — these constrain scope more than anything else in this plan:

1. `Payment.bookingId` is required, and `IAbstractPaymentService.create(payment, bookingId, …)` takes a booking. Every provider implementation loads the booking and builds return/webhook URLs from it. A pack purchase has no booking.
2. Confirmation paths that exist today: PayPal (`paypal/api/webhook.ts`, plus `capture.ts` on return), HitPay (HMAC webhook), Alby and BTCPay Server (webhooks), mock payment app (tests only).
3. **Stripe**: `apps/web/pages/api/integrations/stripepayment/webhook.ts` is a stub that returns 404 "Payment webhooks are not available in community edition". No code handles `payment_intent.succeeded`. In this repository a Stripe payment for a paid event type is never confirmed by the provider.
4. `paypal/api/capture.ts` marks a booking paid on the return URL when not in production, and its webhook acts on `CHECKOUT.ORDER.APPROVED` without comparing amounts. `handlePaymentSuccess` compares neither amount nor currency. Good enough is not the bar here: FR-012 requires provider confirmation of the exact amount.

**Decision**:
- A separate `PackPayment` table (same shape as `Payment`, bound to a purchase). `Payment` and its non-null `bookingId` are untouched (FR-054).
- An **optional** capability on payment services, `IPackPaymentCapable`, in `packages/types/PaymentService.d.ts`: `createPackPayment(...)` and `verifyPackPayment(externalId)` which asks the provider's API for status, amount and currency. A payment app is offered for packs only if its service implements it. See [contracts/payment-provider.md](./contracts/payment-provider.md).
- Activation is one function, `PackPurchaseService.activateFromProvider(packPaymentId)`. It is called by the provider's webhook handler after signature verification. It calls `verifyPackPayment`, requires `status = paid`, exact amount and currency equal to the purchase snapshot, and flips `AWAITING_PAYMENT → ACTIVE` with a conditional update, so a repeated webhook changes nothing and sends nothing. A mismatch leaves the purchase inactive and records `PAYMENT_MISMATCH` for the owner.
- The return page never activates. It shows "confirming your payment…" and polls a status query. (For PayPal the return handler still has to *capture* the order — that is a provider call, after which activation goes through the same `verifyPackPayment` check; nothing is taken from the URL.)
- Provider webhooks look the external id up in `Payment` first (existing behaviour, unchanged) and in `PackPayment` only if not found.
- **v1 provider scope**: mock payment app (tests and E2E), PayPal, HitPay for beta; Alby and BTCPay Server before GA. **Stripe is not offered for packs in v1**, because this edition has no Stripe payment confirmation path and restoring one is new payment-provider work the spec rules out. **CONFIRM** — this is likely the most-installed payment app; if packs via Stripe are required for beta, restoring a Stripe payment webhook must be scheduled as its own work item first.
- "Has an installed payment app" (FR-050, the **Packs** nav item) therefore means "has a connected, pack-capable payment app". Hosts with only Stripe see an explanatory empty state instead of the create form.
- Only the owner's **own user-level** credential may be selected; the server re-checks `credential.userId === pack.ownerId` and app capability on save and at checkout (FR-004), never trusting a credential id from the client.

**Alternatives considered**: Making `Payment.bookingId` nullable and reusing `create()` (rejected: changes the type of a column read by every webhook and refund path; violates FR-054's spirit and ripples through unrelated code). Creating a hidden placeholder booking per purchase so existing `create()` works (rejected: pollutes bookings, calendars, webhooks and insights). Activating on return when the provider API says paid (rejected for v1: the spec asks for a confirmation *received from* the provider; a pull on return is kept out to keep one activation trigger per provider).

---

## R11. Purchase lifecycle details

- **Terms snapshot** (FR-005, FR-011): sessions, price, currency, validity days and payment app are copied onto the purchase when checkout starts. Later pack edits never touch it. Coverage is *not* snapshotted (FR-005: **Valid for** changes apply immediately).
- **Lapse** (FR-011): a purchase `AWAITING_PAYMENT` for more than 24 hours is treated as lapsed wherever it is read and is marked `LAPSED` by the cron. `LAPSED` is an internal fourth status next to the spec's three. A provider confirmation arriving after lapse does **not** activate; it is recorded (`PAYMENT_AFTER_LAPSE`) and shown to the owner in Holders, who can add the holder manually or refund at the provider. **CONFIRM** (alternative: activate late payments, since the terms were fixed at checkout).
- **Per-email limit** (FR-014): checked when checkout starts, counting purchases ever activated plus that email's non-lapsed purchases awaiting payment. It is a convenience limit; two checkouts completed in the same instant are not additionally serialised.
- **Checkout flood** (FR-016): Turnstile when configured (same switch as the Booker), per-IP rate limit, and re-use of an existing non-lapsed awaiting-payment purchase for the same pack + email instead of creating another.
- **Manual holder** (FR-015): created `ACTIVE` with the pack's current terms, no `PackPayment`, audit actor = owner.
- **Owner account deleted**: pack rows cascade from the user; `PackRedemption.bookingId` is `SET NULL`, so no booking is deleted or cancelled through a pack. Audit entries use soft references and survive.

---

## R12. Coverage and consent (FR-006 – FR-009, SC-005)

**Decision**:
- **Searchable set**: personal event types (`userId` set, `teamId` null, not a managed-event template), `hidden = false`, owner not locked. Team event types are **not** selectable in v1. **CONFIRM** — design partners described individual practitioners; team/round-robin coverage raises "which host consents" questions better answered with them.
- Search requires sign-in, a 2-character minimum, pagination and rate limiting, and returns only host name, username, avatar, event type title, slug and length.
- **States**: `OWN` (event type owned by the pack owner; no approval), `PENDING`, `APPROVED`, `DECLINED`, `WITHDRAWN`. Only `OWN` and `APPROVED` count as covered. Approval, decline and withdrawal are allowed only to the event type's owner; the check is made on the server against the event type row at the time of the action.
- If an event type changes owner, is hidden or is deleted, coverage is re-evaluated at use: hidden or deleted → not bookable with the pack and not listed; owner changed → falls back to `PENDING`.
- Host notification: an email ("X wants to include your event type in a pack") plus a **Requests** tab in Packs.
- Dynamic group links (no `eventTypeId`) can never use a pack.

---

## R13. Emails, webhooks and what travels on `CalendarEvent` (FR-046 – FR-048, FR-052)

**Findings**: Booking emails are rendered per recipient from one shared `CalendarEvent`, and the same object is spread into webhook payloads (`{ ...evt, … }`).

**Decision**: `CalendarEvent` gains only `packPayment?: { purchaseUid: string; packTitle: string }` — safe for every recipient and exactly the webhook reference FR-052 asks for. `purchaseUid` is a public identifier that opens nothing: booking with it still needs proven holder email, and the manage page is keyed by the secret token, not the uid. Balance and manage link are **never** placed on the event. They are resolved per recipient at render time by `PackEmailContextService.forRecipient(purchaseUid, recipientEmail, role)`:

| Recipient | Sees |
|---|---|
| Booker who is the buyer | title, sessions left, manage link |
| Booker who is a member | title, sessions left |
| Host, guests, other attendees | "Paid with pack" and title |

The payment block in `BaseScheduledEmail` is replaced by the pack block when `packPayment` is present. New templates: Pack purchased, Pack running low, Pack expiring, Manage link (re-send / replaced), Coverage request to host.

Once-only sending uses claim columns (`lowBalanceEmailSentAt`, `expiringEmailSentAt`) set with a conditional update before the email is queued. No new webhook triggers.

---

## R14. Background work

**Decision**: Post-commit side effects go through the existing internal tasker (`packages/features/tasker`, new task types `packAudit`, `sendPackEmail`). Time-based work runs from one cron route, `apps/web/app/api/cron/session-packs/route.ts` (same pattern and `CRON_API_KEY` check as `bookingReminder`), every 5 minutes: reconcile redemptions (R6), mark lapsed purchases (R11), send expiring emails (R13), delete expired challenges and proofs.

**Rationale**: Trigger.dev is optional in this deployment (`ENABLE_ASYNC_TASKER`); the internal tasker and cron routes work everywhere. Correctness never depends on the cron because balances are settled on read (R6).

---

## R15. Rollout switch, audit, metrics

- **Switch** (FR-049): `session-packs` added to `AppFlags` (`packages/features/flags/config.ts`) and seeded disabled by a migration following `agents/rules/data-prisma-feature-flags.md`. Checked globally with `FeaturesRepository.checkIfFeatureIsEnabledGlobally`. Off: no navigation item, pages 404, pack tRPC procedures refuse, bookings carrying `packPurchaseUid` are refused — but `releaseForBookings` and the reconciler keep running.
- **Audit** (FR-051): a `PackAuditLog` table that reuses `AuditActor` (the booking-audit actor table), because `BookingAudit` requires a booking and most pack events have none. Booking-path entries are written after commit by the tasker from values returned by the transaction (FR-029); owner actions (adjust, close, replace link, manual holder) and activation write the entry in the same transaction as the change. Pack bookings additionally appear in the existing booking audit as normal bookings.
- **Metrics** (FR-053): computed by queries over the pack tables in `PackMetricsService`, exposed to instance admins through an admin tRPC query. No new analytics infrastructure.

---

## R16. Routes and naming collisions

**Findings**: Public pages live at `/[user]` and `/[user]/[type]`. A `/[user]/packs` page would collide with an event type whose slug is `packs`.

**Decision**:

| Surface | Route |
|---|---|
| Host: list / edit / holders / requests | `/packs`, `/packs/[id]`, `/packs/[id]/holders`, `/packs/requests` |
| Public sales page | `/[user]/packs/[slug]` (three segments; pack slug `embed` is reserved) |
| Public profile tab | `/[user]?tab=packs` on the existing profile page |
| Checkout / confirmation | `/pack-checkout/[paymentUid]` |
| Manage | `/pack/[token]` |

`packs`, `pack` and `pack-checkout` become top-level routes and are thereby excluded from username/org-slug rewrites by the existing glob in `apps/web/pagesAndRewritePaths.ts`. A migration check is needed for existing users named `pack`/`packs` (their profile would be shadowed) — handled as a task with a pre-flight query, not by silent renaming.

---

## R17. Process constraints from the repository

- `.specify/memory/constitution.md` is the unfilled template. Gates are taken from `CLAUDE.md` and `agents/rules/` instead (see plan.md).
- `CLAUDE.md` lists schema changes, changes across packages and new dependencies under **Ask first**. This feature cannot exist without a schema change and touches several packages. Nobody was available; the plan proceeds on the basis that the feature request itself implies both, adds **no new dependency**, and flags the schema for explicit review in the first PR.
- PRs must stay under 500 lines / 10 code files. The plan therefore defines delivery slices (plan.md) rather than one change.
- Tests: Vitest unit tests beside the code, `*.integration-test.ts` against PostgreSQL for the concurrency invariants, Playwright for end-to-end flows using the mock payment app. `TZ=UTC` always.
