# Contract: Booking metadata and booking-created webhook (additive)

**Scope**: FR-048. Only an additive change to existing booking metadata and to the booking-created webhook payload. No new webhook triggers in v1.

## Booking metadata

Pack bookings set one key in `Booking.metadata` (existing `Json?`):

```json
{
  "sessionPackPurchaseUuid": "2b6f0c1e-9a4d-4b7e-8f3a-6c2d1e0b9a11"
}
```

- Present only on pack bookings. Normal bookings do not gain the key (FR-047).
- Carries the purchase uuid only. It does not carry the manage code, the buyer email or any balance.
- For a reschedule that carries the session over, the new booking gets the same key, and the redemption row carries `carriedOver = true` (data-model.md).

## Booking-created webhook payload

The existing `BOOKING_CREATED` payload (built by `packages/lib/server/service/BookingWebhookFactory.ts` and `packages/features/bookings/lib/getWebhookPayloadForBooking.ts`) gains an optional field under `payload.metadata`, which already passes booking metadata through:

- `metadata.sessionPackPurchaseUuid` appears because it is in booking metadata (no factory change is needed if metadata is passed through unchanged; **VERIFY** this in `BookingWebhookFactory.ts` during PR 5).
- No new trigger, no new event name, no removal or rename of any field. Subscribers that ignore unknown keys are unaffected.

**VERIFY**: if the webhook factory filters metadata by an allow-list, add the key to the allow-list and nothing else.

## Versioning note

Per `api-no-breaking-changes`, this is an added optional key only. No version bump is needed for the webhook. The API v2 surface is not changed (FR-046).
