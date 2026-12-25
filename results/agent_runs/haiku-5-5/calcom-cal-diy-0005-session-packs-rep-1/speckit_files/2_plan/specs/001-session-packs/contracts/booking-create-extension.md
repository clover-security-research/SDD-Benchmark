# Contract: Booking request and response extensions

**Feature**: 001-session-packs | **Touches**: `packages/features/bookings/lib/bookingCreateBodySchema.ts`, `RegularBookingService.ts`, `RecurringBookingService.ts`, `handleSeats`, booking-created webhook payload (`getWebhookPayloadForBooking.ts`), booking emails.

## Request (web booking form)

The existing create-booking body gains **optional** fields only (api-no-breaking-changes):

```ts
{
  // ...existing fields
  sessionPackPurchaseId?: string;   // opaque public id from panelForEmail; absent = normal payment rules
  verificationCode?: string;        // existing field, reused for pack verification (R-3)
}
```

Rules when `sessionPackPurchaseId` is present:
1. Feature flag `session-packs` must be enabled, otherwise the field is ignored with a refusal (FR-040). Refusal message: "This pack can't be used for this booking."
2. The verification code must verify the booker email (R-3). Without a valid code the request is refused.
3. Purchase must be `ACTIVE`, unexpired, covering the event type, and the booker email must be the buyer's or a member's (FR-017).
4. Payment step is skipped; `paid` is set to `true` (FR-018). No `Payment` row is created.
5. Claim happens in the booking transaction (R-1). Recurring: one claim per occurrence, all in one transaction, count capped at balance (FR-021). Seated: one claim per seat (FR-022).
6. Existing rules still apply: requires confirmation, booking limits, minimum notice, booker email verification, seating (FR-018).

Caller that omits `sessionPackPurchaseId` sees identical behaviour to today (FR-042).

## Response

No new required response fields. Pack bookings return the existing booking payload plus:

```ts
{
  paymentDisplay?: { kind: "PACK"; packTitle: string; sessionsLeftAfter: number; manageUrl: string };
}
```

The confirmation screen shows "Paid with [pack title] · [N] left" with a link to the manage page (FR-020). Booking emails show the same block in place of the payment block (FR-037).

## Webhook payload

`BOOKING_CREATED` payloads gain an optional `sessionPack` object for pack bookings:

```ts
{
  sessionPack?: { purchaseId: string; packId: string; packTitle: string; sessionsLeftAfter: number };
}
```

Spec Assumptions: no new webhook triggers; the reference is added to the existing payload only. Absent for non-pack bookings.

## Failure behaviour

- Refused claim, expired purchase, or non-covered event type: the booking is not created and the client receives the refusal (FR-017, FR-019).
- Claim succeeded but notification or audit write fails: the booking stands, the failure is logged, the client is not told (FR-039).

## Out of scope for this release

- Public API v2 and Platform atoms (FR-041). `apps/api/v2` does not accept `sessionPackPurchaseId`.
