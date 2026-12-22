# Contract: Outbound chat messages and the safe HTTP client

## Safe outbound HTTP (`packages/lib/safeOutboundHttp.ts`)

```ts
export type OutboundDestinationPolicy = {
  allowlist: string[];          // AssistantAccessSettings.internalChatHostAllowlist
};

export type SafePostResult = {
  ok: boolean;                  // 2xx after redirects
  status: number | null;        // null on network / refusal / timeout
  latencyMs: number;
  bodySnippet: string | null;   // ≤ 500 chars, only for text/* or application/json
  error:
    | null
    | "invalid_url" | "scheme_not_allowed" | "userinfo_not_allowed"
    | "address_refused" | "dns_failed" | "timeout" | "too_many_redirects"
    | "network_error";
  refusedAddress?: string;      // for logs only; never shown to non-owners
};

export function safeOutboundPost(args: {
  url: string;
  body: string | URLSearchParams;
  contentType: "application/json" | "application/x-www-form-urlencoded";
  policy: OutboundDestinationPolicy;
  timeoutMs?: number;           // default 10_000 (FR-034), total including redirects
  maxRedirects?: number;        // default 3 (FR-033)
}): Promise<SafePostResult>;

export function validateOutboundUrl(url: string, policy: OutboundDestinationPolicy): Promise<
  { ok: true } | { ok: false; error: SafePostResult["error"]; refusedAddress?: string }
>;
```

### Destination rules (normative; FR-033, SC-006)

1. The scheme must be `http:` or `https:`. URLs with userinfo are refused. Ports are unrestricted.
2. All A and AAAA records are resolved. The connection is refused if **any** resolved address is refused. The socket connects only to an address that passed validation; the custom `lookup` returns that exact address.
3. Always refused, whatever the allowlist says:
   - `0.0.0.0/8`, `::/128`
   - `169.254.0.0/16`, `fe80::/10`
   - `169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`
   - hostnames `metadata.google.internal` and `metadata`
   - IPv4-mapped (`::ffff:a.b.c.d`) forms of all of the above.
4. Refused unless allowlisted: private, loopback, CGNAT (`100.64.0.0/10`), ULA (`fc00::/7`), benchmark, multicast and reserved ranges, as well as `localhost` and `*.local`/`*.internal` hostnames.
5. An address or host counts as allowlisted if the URL hostname equals an entry, matches a `*.suffix` entry, or a resolved address falls within an IP or CIDR entry.
6. Redirects (301, 302, 307, 308) are followed manually up to 3 hops. Each `Location` is resolved against the current URL and re-validated with rules 1–5. The same method and body are re-sent. A 303 or any other 3xx is a non-success result.
7. Response bodies are read up to 2048 bytes and then the socket is destroyed.

## Message content (FR-035, FR-037)

These fields are built by `ChatMessageBuilder` from a `BookingNotificationView`:

| Field | Source | Included |
|-------|--------|----------|
| `principalName` | principal's current name | always |
| `eventTypeTitle` | booking event type | always |
| `when` | start and end formatted in the **principal's** time zone, with the zone abbreviation | always |
| `attendeeName` | first attendee, plus "+N more" | always |
| `attendeeEmail` | first attendee | only if `includeAttendeeContact` |
| `answers` | booking responses whose form field is marked "show in notifications" | only those fields |
| `links.reschedule` | `${WEBAPP_URL}/reschedule/<uid>` | always for requested and rescheduled |
| `links.cancel` | `${WEBAPP_URL}/booking/<uid>?cancel=true` | always for requested and rescheduled |
| `links.accept` / `links.decline` | `${WEBAPP_URL}/assistant/decide/<uid>?action=accept\|decline` | only when `event = requested` and the booking needs confirmation |
| `eventLabel` | "New request", "Cancelled" or "Rescheduled" (translated into the assistant's locale) | always |

Messages **never** contain:

- `oneTimePassword` or `/api/verify-booking-token` links;
- personal calendar event data;
- the chat URL itself.

## Per-kind payloads

All user-provided strings are escaped for the target markup: Slack mrkdwn `&<>`, Markdown special characters for Mattermost, Rocket.Chat and Zulip, and JSON encoding everywhere. The request content type is `application/json` except for Zulip.

### Slack (incoming webhook)

```json
{
  "text": "New request for {principalName}: {eventTypeTitle}, {when}",
  "blocks": [
    { "type": "section", "text": { "type": "mrkdwn", "text": "*New request* for *{principalName}*\n{eventTypeTitle}\n{when}\n{attendeeName} <{attendeeEmail}>" } },
    { "type": "section", "fields": [ { "type": "mrkdwn", "text": "*{answerLabel}*\n{answerValue}" } ] },
    { "type": "actions", "elements": [
      { "type": "button", "text": { "type": "plain_text", "text": "Accept" }, "url": "{links.accept}", "style": "primary" },
      { "type": "button", "text": { "type": "plain_text", "text": "Decline" }, "url": "{links.decline}", "style": "danger" },
      { "type": "button", "text": { "type": "plain_text", "text": "Reschedule" }, "url": "{links.reschedule}" },
      { "type": "button", "text": { "type": "plain_text", "text": "Cancel" }, "url": "{links.cancel}" }
    ] }
  ]
}
```

### Google Chat (incoming webhook)

`{ "text": "<fallback>", "cardsV2": [{ "cardId": "booking-<uid>", "card": { "header": { "title": "New request · {principalName}", "subtitle": "{when}" }, "sections": [{ "widgets": [ { "textParagraph": { "text": "..." } }, { "buttonList": { "buttons": [ { "text": "Accept", "onClick": { "openLink": { "url": "{links.accept}" } } }, ... ] } } ] }] } }] }`

### Microsoft Teams (Workflows / incoming webhook)

`{ "type": "message", "attachments": [{ "contentType": "application/vnd.microsoft.card.adaptive", "content": { "$schema": "http://adaptivecards.io/schemas/adaptive-card.json", "type": "AdaptiveCard", "version": "1.4", "body": [ { "type": "TextBlock", "weight": "Bolder", "text": "New request · {principalName}" }, { "type": "FactSet", "facts": [ {"title": "Event", "value": "{eventTypeTitle}"}, {"title": "When", "value": "{when}"}, {"title": "Attendee", "value": "{attendeeName} ({attendeeEmail})"} ] } ], "actions": [ { "type": "Action.OpenUrl", "title": "Accept", "url": "{links.accept}" }, ... ] } }] }`

### Mattermost and Rocket.Chat (incoming webhook)

`{ "text": "#### New request for {principalName}\n**{eventTypeTitle}** · {when}\n{attendeeName} ({attendeeEmail})\n{answers as \"**label:** value\" lines}\n[Accept]({links.accept}) · [Decline]({links.decline}) · [Reschedule]({links.reschedule}) · [Cancel]({links.cancel})" }`

Rocket.Chat uses the same `text` field. Mattermost additionally sets `"username": "Cal.diy"`.

### Zulip (incoming webhook, "Slack-compatible" not assumed)

`application/x-www-form-urlencoded` with `content=<same Markdown as Mattermost>`. The stream and topic are taken from the URL query string, as Zulip's incoming-webhook URLs carry them.

### Generic JSON

```json
{
  "version": 1,
  "type": "assistant.booking.requested | assistant.booking.cancelled | assistant.booking.rescheduled",
  "principal": { "name": "..." },
  "booking": {
    "uid": "...", "eventType": "...", "start": "ISO", "end": "ISO", "timeZone": "Europe/Oslo",
    "attendee": { "name": "...", "email": "... (omitted if contact off)" },
    "answers": [ { "label": "...", "value": "..." } ]
  },
  "links": { "accept": "...", "decline": "...", "reschedule": "...", "cancel": "..." }
}
```

### Sample message

The sample uses the same formatter with fixed fake data ("Sample: New request for {principalName}"). It is sent synchronously by `assistantAccess.assistant.sendSample`, and its result is the `SafePostResult` subset defined in [trpc-assistant-access.md](./trpc-assistant-access.md).
