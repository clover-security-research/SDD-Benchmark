# Research: Session Packs

No `NEEDS CLARIFICATION` markers remained in the spec. The items below are the technical unknowns the plan had to settle. Findings come from reading the repository at commit `ae027bb70e`.

## R1 — Where to put the feature
- **Decision**: New vertical slice `packages/features/packs` with repositories, services and DI. Web-only code goes in `apps/web/modules/packs`; tRPC routers go in `packages/trpc/server/routers/viewer/packs`.
- **Rationale**: Matches `architecture-vertical-slices.md`, `architecture-features-modules.md` and the existing `packages/features/bookings/di` layout.
- **Alternatives**: Put it in `packages/features/bookings` (rejected: couples the pack domain to bookings); put it in an app-store app (rejected: packs are not a third-party integration).

## R2 — Taking payment outside a booking
- **Finding**: `Payment.bookingId` is required (`schema.prisma`, `model Payment`), and `IAbstractPaymentService.create(...)` takes a `bookingId`. The Stripe webhook lives in `apps/web/pages/api/stripe/webhook.ts`.
- **Decision**: Packs keep their own payment reference on `PackPurchase` (`paymentAppSlug`, `externalPaymentId`, `amount`, `currency`). Stripe gets a new `createPackCheckout()` in `packages/app-store/stripepayment` that creates a Checkout Session carrying `metadata.packPurchaseUid`. The existing webhook gains a branch that routes events with that metadata to `PackPurchaseService.activate()`. The `packs` slice depends only on a small `PackPaymentGateway` interface, so app-store never imports features.
- **Rationale**: Avoids making `Payment.bookingId` nullable, which would affect refund, no-show fee and booking-paid flows. Only apps that implement the gateway are selectable in the pack form (spec Assumption "Payment apps"). Stripe is first. Other payment apps are added as they implement the interface.
- **Alternatives**: Nullable `Payment.bookingId` (rejected, blast radius); a placeholder booking per purchase (rejected, pollutes bookings and emails).

## R3 — Atomic claim of a session (FR-015)
- **Finding**: `createBooking.ts` already wraps work in `prisma.$transaction`.
- **Decision**: Inside that transaction: (1) conditional update `UPDATE "PackPurchase" SET sessionsUsed = sessionsUsed + 1 WHERE id = $1 AND status = 'ACTIVE' AND sessionsUsed < sessionsTotal AND (expiresAt IS NULL OR expiresAt > now())` and require affected rows = 1; (2) insert `PackRedemption(bookingId, seatKey)` which has a unique key. If either fails, the transaction rolls back and the booking is refused with the generic pack error. `Booking.paid = true` is set in the same transaction.
- **Rationale**: Row-level atomic increment gives zero overspend under concurrency without advisory locks. Claim and booking commit or fail together, which satisfies "no pack booking without a consumed session and the reverse".
- **Alternatives**: Record usage after the booking (PRD; rejected, allows overspend); `SELECT … FOR UPDATE` (works, but the conditional update is simpler and cheaper).
- **Open point for implementation**: confirm that email, calendar and payment side effects in `RegularBookingService` run after the transaction commits. The claim must not run inside any path that retries side effects.

## R4 — Returning sessions on every cancel route (FR-020, SC-004)
- **Finding**: Status is set to `CANCELLED` or `REJECTED` in many places: `handleCancelBooking.ts`, `cancelAttendeeSeat.ts`, `lastAttendeeDeleteBooking.ts`, `combineTwoSeatedBookings.ts`, `requestReschedule.handler.ts`, `handleConfirmation.ts` (decline), `BookingRepository` (including the `updateMany` helper), `handleDeleteCredential.ts` and others.
- **Decision**: One idempotent `PackRedemptionService.releaseForBookings(bookingIds, reason)`. It runs `UPDATE PackRedemption SET returnedAt = now() WHERE bookingId IN (...) AND returnedAt IS NULL` and decrements `sessionsUsed` by the rows actually changed, in one transaction. It is called from the shared cancel, decline and request-reschedule paths. A cron (`/api/cron/packs`) also runs a reconciliation query: redemptions whose booking is `CANCELLED` or `REJECTED` and `returnedAt IS NULL` are released. This guarantees the invariant even if a route was missed or a later route is added.
- **Rationale**: Exactly-once comes from the guarded update, not from caller discipline. Second cancel signals change nothing (spec Story 3, scenario 6).
- **Alternatives**: Prisma client extension or DB trigger on `Booking.status` (rejected: triggers are not used in this repo and would hide logic; a client extension misses raw `updateMany`).

## R5 — Reschedule carry-over (FR-021)
- **Decision**: When a booking with an active redemption is rescheduled, `createBooking` re-points the redemption (`bookingId` → new booking, `carriedOverFromBookingId` = old). No increment or decrement happens. The old booking's later cancellation finds no redemption and returns nothing.
- **Rationale**: Net balance change is exactly zero in a single step, with no window in which the session is returned and could be claimed by another booking.
- **Edge**: Expiry and closure are not checked on carry-over (FR-023). A session returned onto an expired or closed purchase is stored but does not make it usable (the claim checks status and expiry).

## R6 — Proof of email control (FR-014)
- **Finding**: Booker email verification exists (`packages/features/auth/lib/verifyEmail.ts`, `Booker/components/hooks/useBookingForm.ts`), but it is per event type and not reusable as a general proof.
- **Decision**: New `PackEmailProof` flow. The client requests a code for an email. The server always answers `{ sent: true }` and mails a 6-digit code (hashed in DB, 10-minute expiry, 5 attempts) only when the email has an eligible purchase. On success it returns a signed device token (HMAC with `NEXTAUTH_SECRET`, bound to the lowercase email, 30-day expiry) kept in `localStorage` and sent as a header. Lookup and pack booking require a valid token for the entered email.
- **Rationale**: Gives SC-005 (same response shape and similar timing with or without packs), keeps returning clients code-free (SC-002), and avoids accounts.
- **Rate limiting**: `checkRateLimitAndThrowError` per IP and per email hash for code requests, verification attempts and lookups.
- **Timing**: The code-request path does the same DB work and a deferred send in both cases.
- **Alternatives**: Magic-link email (rejected: breaks the booking form state); reusing event-type email verification (rejected, per-event).

## R7 — Manage pack link (FR-009, SC-006)
- **Decision**: A random 32-byte code per purchase. Only its SHA-256 hash is stored. The code appears only in the buyer's Pack purchased email and the buyer's own booking emails. The route is `/pack/manage/[code]`; it sets `Referrer-Policy: no-referrer` and `noindex`. Constant-time compare through the hash lookup, rate limited per IP.
- **Rationale**: A stolen database does not expose usable links. Since the plaintext cannot be re-derived, the buyer's later emails need it, so it is stored encrypted with `CALENDSO_ENCRYPTION_KEY` (existing `packages/lib/crypto`) in addition to the lookup hash.
- **Alternatives**: Signed stateless token (rejected: cannot be revoked when a link leaks).

## R8 — Host consent for shared event types (spec Assumption)
- **Decision**: `User.metadata.packSharing = { allowedOwnerIds: number[] }` (zod-extended `userMetadata`). Default empty, which means own packs only. Validated on pack save, and re-validated at lookup and claim time (consent can be withdrawn). The picker queries only event types that pass all rules.
- **Rationale**: No new column. A schema change to `User` is avoided.
- **Alternatives**: A `PackSharingConsent` table (better for audit and for a "whole practice" option; deferred. Revisit if "allow my whole team" is needed in v1).

## R9 — Async work and emails
- **Decision**: Pack purchased, running-low, expiring and the proof email go through a `PackTasker` following `patterns-trigger-dev.md` (Trigger task plus sync fallback when `ENABLE_ASYNC_TASKER` is off). Failures never affect booking (FR-019): dispatch happens after commit and errors are logged. Running-low is deduplicated with `PackPurchase.lowNoticeSentAt`, reset when the balance returns above 1. The expiring reminder runs from a daily cron and is deduplicated with `expiryNoticeSentAt`.
- **Booking email block**: the existing templates get an optional `packInfo` on the calendar event payload. The "Paid with pack" block replaces the payment block. `manageUrl` is set only in the buyer's own attendee email.

## R10 — Feature flag
- **Decision**: Add `session-packs` to `AppFlags` in `packages/features/flags/config.ts` and seed it with a migration (`type OPERATIONAL`, `enabled false`), per `data-prisma-feature-flags.md`. Host tools and sales routes check it. Booking, manage, cancel and reschedule for existing purchases do not (spec Edge Cases).
- **GA default-on**: flip the seed value in a later migration at GA.

## R11 — Booker integration
- **Finding**: `packages/features/bookings/Booker/` holds the form and `useBookingForm.ts`. Payment UI hides based on event-type price.
- **Decision**: New `YourSessions` panel, shown after a valid email is typed (debounced), using the lookup. When a pack is selected the form posts `packId` and the payment step is hidden. Recurring occurrences are capped by `sessionsLeft`. Works in embed because it uses only the public tRPC endpoints.

## R12 — Audit and metrics
- **Finding**: `packages/features/booking-audit` audits bookings, not purchases.
- **Decision**: A separate `PackAuditEntry` table, because purchase events have no booking. Booking-created audit for pack bookings gets the purchase id in its data. Metrics (FR-031) are SQL views or queries over `Pack`, `PackPurchase` and `PackRedemption`, with no new event pipeline.

## R13 — Deletion safety
- **Decision**: Relations from `PackPurchase` and `PackRedemption` to `Booking`, `EventType` and `User` use `onDelete: Restrict`. Hosts get an error asking them to close the purchase first. Account deletion checks for open purchases.
- **Risk**: `Booking` deletion paths that cascade today must be checked in slice 7.
