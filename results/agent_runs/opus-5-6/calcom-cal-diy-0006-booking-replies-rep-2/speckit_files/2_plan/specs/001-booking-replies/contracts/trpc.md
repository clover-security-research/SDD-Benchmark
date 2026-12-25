# Contract: tRPC and booking page

Each procedure has a `.schema.ts` and `.handler.ts` and calls a service. No stored model is returned directly.

## `viewer.bookings.getConversation`

Signed-in query. Input: `{ bookingUid: string }`.

```ts
type ConversationDto = {
  active: boolean;
  canSend: boolean;
  recipientSummary: { count: number; names: string[] } | null; // host only
  messages: ConversationMessageDto[]; // oldest first
};

type ConversationMessageDto = {
  id: string;
  createdAt: string;
  sender: {
    kind: "HOST" | "ATTENDEE" | "GUEST" | "SEAT_ATTENDEE" | "OUTSIDE";
    label: string;        // "An attendee" when hidden
    email: string | null; // only if this viewer may see it
    isViewer: boolean;
    verified: boolean;
  };
  text: string;
  truncated: boolean;
  droppedAttachments: number;
  hostOnly: boolean;
  notEmailed: boolean;
  command: { type: "CANCEL" | "CONFIRM" | "DECLINE"; outcome: string; failureCode: string | null } | null;
};
```

| Viewer | Result |
|---|---|
| Booking owner | Everything |
| Signed-in user whose account or verified secondary email is an attendee on the booking | That participant's view |
| Anyone else | `NOT_FOUND` |

## `viewer.bookings.sendConversationMessage`

Signed-in mutation, booking owner only.

- Input: `{ bookingUid: string; text: string; clientMessageId: string }`; `text` is 1–10,000 characters after trimming, `clientMessageId` is a UUID.
- Output: `{ message: ConversationMessageDto }`.
- The text is always a message: commands are not read from the panel. It is sanitised like an email and relayed by a `relayBookingMessage` task.
- Repeating a `clientMessageId` returns the first message.
- Errors: `NOT_FOUND`, `BAD_REQUEST` (empty, too long, or feature inactive).

## `viewer.admin.bookingReplies.getSetup` and `.listInboundEmails`

`authedAdminProcedure`; anyone else is refused.

- `getSetup`: domain, selected provider, flag state, endpoint URL and `configured: boolean` for each method, warnings, last 30 days of counters. No credential, or part of one, is ever returned.
- `listInboundEmails`: the last 50 entries with time, provider, sender, masked recipients, subject, status, match method, booking id, authentication results and error code. `content` is excluded in the repository's `select`.

## Booking page

`getServerSideProps` adds `conversation: ConversationDto | null`.

| Page | Viewer | `conversation` |
|---|---|---|
| Not seated | Signed-in owner | Everything |
| Not seated | Anyone with the booking link | `EVERYONE` messages |
| Seated | Signed-in owner | Everything |
| Seated | Seat link whose seat belongs to **this** booking | That seat attendee's view |
| Seated | Anyone else | `null` |

"Owner" means `session.user.id === booking.userId`, not the page's `isLoggedInUserHost`. The Conversation is hidden when there are no messages, and stays readable after the feature is switched off.
