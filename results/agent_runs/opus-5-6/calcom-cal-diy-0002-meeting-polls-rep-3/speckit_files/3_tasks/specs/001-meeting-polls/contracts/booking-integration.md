# Contract: booking, history and webhooks

Reasons are in [research.md](../research.md), R1–R4, R12 and R13.

## Trusted booking

```ts
// packages/features/bookings/lib/dto/types.ts
type TrustedBookingContext = {
  eventType: Awaited<ReturnType<typeof getEventType>>;
  attendees: { name: string; email: string; timeZone: string; locale: string; emailVerified: boolean }[];
  idempotencyKey: `poll:${string}`;
  uidSeed: string;
  beforePersist: (tx: Prisma.TransactionClient) => Promise<void>;
  afterPersist: (tx: Prisma.TransactionClient, booking: PersistedBooking) => Promise<void>;
  onCommitted?: (booking: PersistedBooking) => void;
};

regularBookingService.createTrustedBooking({ bookingData, bookingMeta, trusted });
bookingCancelService.cancelTrustedBooking({ bookingData, bookingMeta });
```

**Guarantees**

- `trusted` is a separate argument. `createBooking`, `/api/book/event`, recurring bookings and API v2 cannot supply it. A test sends every trusted field name in a public request body and expects no effect.
- Without `trusted`, behaviour is identical to today. The existing booking tests must pass unmodified.
- `beforePersist`, the insert and `afterPersist` commit or roll back together. `onCommitted` runs after commit and at most once.
- A blocked booker (`isShortCircuitedBooking`) calls none of the hooks.
- Availability, limits, confirmation and payment are skipped. Email blacklisting is not.

## Values set on poll bookings

| Booking field | Group poll | Claim |
|---|---|---|
| Host | Poll owner | Poll owner |
| Status | `ACCEPTED` | `ACCEPTED` |
| Title | Poll title | Normal event naming with the poll title |
| Attendees | Selected people | The one participant |
| `eventTypeId` | Source event type; null if none, deleted or seated | same |
| `metadata.pollUid` | Yes | Yes |
| `creationSource` | `WEBAPP` | `WEBAPP` |
| `idempotencyKey` | `poll:final:<pollId>` | `poll:claim:<claimId>` |

## History

| Event | Actor | Data |
|---|---|---|
| Finalize by owner | User | Created fields + `pollUid` |
| Finalize by co-organizer, or a claim | Guest: name and email | same |
| Auto-finalize | System | same |
| Unclaim, or claims removed with a row | Whoever did it | Cancelled fields + `pollUid` |

Source is `WEBAPP`. A signed-in co-organizer is recorded as guest, as FR-065 requires.

## Webhooks

No new trigger types. `BOOKING_CREATED` carries `metadata.pollUid`. `BOOKING_CANCELLED` gains `metadata.pollUid` for poll bookings only; the payload for other bookings is unchanged. Neither contains personal links, codes or participant ids.
