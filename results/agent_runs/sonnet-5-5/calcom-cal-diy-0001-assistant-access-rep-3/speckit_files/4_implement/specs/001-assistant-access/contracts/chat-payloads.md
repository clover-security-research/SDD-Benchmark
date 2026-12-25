# Contract: chat notifications

## Provider-agnostic message model (outbox `payload`)

```ts
type AssistantChatMessage = {
  event: "NEW_REQUEST" | "CANCELLATION" | "RESCHEDULE" | "SAMPLE";
  principalName: string;
  eventTypeTitle: string;
  startTime: string; // ISO UTC
  endTime: string; // ISO UTC
  principalTimeZone: string; // IANA, used to render date and time
  attendee: { name: string; email: string };
  answers: { label: string; value: string }[]; // only fields flagged showInNotifications, max 10
  bookingUid: string;
  needsAction: boolean; // true only for NEW_REQUEST on a PENDING booking
  rescheduleUrl: string; // existing /reschedule/<uid>
  cancelUrl: string; // existing /booking/<uid>?cancel=true
};
```

It contains no webhook URL, token or join code. At send time the sender adds `acceptUrl` and `declineUrl` (`/assistant/chat-action?token=…`) when `needsAction`.

## Field limits (applied before escaping)

Event title ≤ 150 chars, attendee name ≤ 100, answer label ≤ 80, answer value ≤ 300 (truncated with `…`), at most 10 answers. The total JSON body is ≤ 8 KB. When it would exceed that, the answers are dropped before anything else.

## Per-product bodies

| Kind | Body shape | Buttons | Escaping |
|---|---|---|---|
| `SLACK` | `{ text, blocks: [section, fields, actions] }` | `actions` block with `button` elements with `url` (Accept `primary`, Decline `danger`), plus Reschedule and Cancel links | `& < >` → entities, and `mrkdwn` control chars neutralised |
| `GOOGLE_CHAT` | `{ cardsV2: [{ cardId, card: { header, sections: [widgets, buttonList] } }] }` | `buttonList` with `onClick.openLink` | Plain text widgets, with HTML entities escaped |
| `TEAMS` | Adaptive Card in a `message` attachment: `{ type: "message", attachments: [{ contentType: "application/vnd.microsoft.card.adaptive", content }] }` | `Action.OpenUrl` | Plain `TextBlock`s (`wrap: true`) |
| `MATTERMOST` | `{ text, attachments: [{ fallback, title, fields, actions? }] }` | Markdown links in `text` (Mattermost integrations require a callback server for native buttons) | Markdown special characters escaped |
| `ROCKETCHAT` | `{ text, attachments: [{ title, text, fields, actions: [{ type: "button", text, url }] }] }` | Link buttons | Markdown escaped |
| `ZULIP` | `{ topic: "<principal> – <event type>", content: "<markdown>" }` (Zulip incoming webhook endpoint) | Markdown links | Markdown escaped, and topic ≤ 60 chars |
| `GENERIC` | `{ version: 1, event, principal, eventType, start, end, timeZone, attendee, answers, links: { accept?, decline?, reschedule, cancel } }` | Plain URLs | JSON-encoded only (no markup) |

Formatters are pure functions (`(AssistantChatMessage, links) => unknown`) with fixture tests per product. A formatter is never allowed to throw on odd input (long strings, markup, emoji, RTL text). It must always produce a valid body.

## Delivery rules

- Method: `POST`, `Content-Type: application/json`, `User-Agent: Cal.diy-Assistant-Notifier`, timeout 5 s. No cookies or credentials.
- Redirects: followed manually, at most 3. Every `Location` re-runs the destination rules (loopback, link-local and metadata always refused, private only if allow-listed), and the connection goes to the validated IP.
- Success: any 2xx. Everything else is a failure, as are timeouts, TLS errors and refused destinations (refusals are not retried, because the outcome will not change within the retry window).
- Retry: attempts at t≈0, +2 min and +8 min after the first failure (about 10 min total), then `FAILED` with a logged error (status code, latency and the outbox id only).
- Logging: `notification_delivered` or `notification_failed` with `status`, `latencyMs`, `attempt`, `delegationId`. **Never** the URL, tokens or the response body.
- One message is sent per interested active assistant (a shared channel may receive duplicates, and the first Accept/Decline wins).

## Sample message (`notificationPrefs.sendSample`)

Builds a `SAMPLE` message with fictitious data, no real Accept/Decline tokens (the buttons point to a "sample" page) and no retry. Response to the UI: `{ delivered: boolean, statusCode: number | null, body: string }`. The body is capped at 1 KB, with control characters stripped and rendered as text (never HTML). Refused destinations return `{ delivered: false, statusCode: null, body: "<reason>" }` with a human explanation, for example "Loopback addresses can't be used", or "This internal address is not allowed by your administrator".

## Chat action token

Encrypted with `symmetricEncrypt(CALENDSO_ENCRYPTION_KEY)`: `{ v: 1, bookingUid, delegationId, action: "accept" | "decline", exp }`. `exp` is the earlier of the booking end and 14 days after minting.

Validation on both GET (display) and POST (act):

1. Decrypts and parses with the Zod schema, `v === 1`, `exp` in the future.
2. Delegation is `ACTIVE`, the flag is on, both accounts are unlocked, and the effective level ≥ `BOOKINGS`.
3. Booking exists, `Booking.userId == delegation.principalId`, and `status == PENDING`.

POST then runs the confirm or decline service with `actor = assistant`, `channel = assistant_chat`. The update is conditional on `PENDING`, so a concurrent handler leaves the loser with "already handled" and no change. Any validation failure shows the same neutral page and logs the reason code (never the token).

## Digest content

Per principal (names, in the principal's time zone): pending requests (with Accept/Decline links, as above) and that day's bookings (time, event type, attendee). Only principals with content are listed. If no principal has content, nothing is sent. Sent with the existing email template style and sender.
