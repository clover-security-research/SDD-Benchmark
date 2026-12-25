# Contract: Conversation procedures

| Procedure | Auth | Input | Output |
|-----------|------|-------|--------|
| `viewer.bookings.getConversation` | session; caller must pass `BookingAccessService` check for the booking | `{ bookingUid }` | `ConversationDto` for the host view |
| `viewer.bookings.postConversationMessage` | session; booking host only | `{ bookingUid, body: string (1..10000) }` | `{ messageId }`; relays under the same rules as email (FR-022) |
| `publicViewer.bookingConversation` | public; requires `bookingUid` and, for seated events, `seatReferenceUid` that belongs to that booking (same credentials as the booking page) | `{ bookingUid, seatReferenceUid? }` | `ConversationDto` for an attendee view |

```ts
type ConversationDto = {
  canPost: boolean;                      // host panel only
  messages: {
    id: string;
    createdAt: string;
    senderLabel: string;                 // name, "Host", "You", or "Another attendee" (FR-027)
    senderEmail: string | null;          // non-null only for host viewers (FR-029)
    senderRole: "host" | "attendee" | "guest" | "outside" | "system";
    body: string;                        // plain text; clients must render as text
    truncated: boolean;
    attachmentsDropped: number;
    commandNote: string | null;          // e.g. "Cancelled by reply"; actor address only for host
  }[];
};
```

Server-side filtering guarantees: attendee views exclude `visibility=HOST_ONLY`, other slots, and unredacted identities. Errors: `NOT_FOUND` for unknown/forbidden booking (no existence leak), via `ErrorWithCode` converted by middleware.
