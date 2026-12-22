# Contract: Chat Notification Payloads and Delivery

**Implements**: FR-037–FR-047 | **Research**: R11, R13, R14, R15

## Delivery envelope (all kinds)

| Property | Value |
|----------|-------|
| Method | `POST` |
| Headers | `Content-Type: application/json`, `User-Agent: Cal.diy-AssistantAccess/1.0`. Nothing else: no cookies, no `Authorization`, no `X-Forwarded-*`, no tracing headers (FR-044) |
| Timeouts | Connect 3 s, total 5 s |
| Redirects | Manual, ≤ 5 hops. Each hop is re-checked by the destination policy at connect time. A redirect that would change `POST` to `GET` (`303`, or `301`/`302`) stops delivery with `errorCode = "redirect_method_change"` |
| Response handling | Status recorded. At most the first 2,048 bytes of the body are read, then the socket is closed. Success = `2xx` |
| Retries | Non-`2xx`, timeout or connection error → retry through the tasker (3 attempts in total, ~0/2/6 min). A policy refusal is **not** retried (`outcome = REFUSED`) |

## Destination policy (FR-041, FR-042)

Evaluated by `ChatDestinationPolicy` on **every** resolved address, inside the socket `lookup` (the address checked is the address connected to):

| Address class (`ipaddr.js` range) or hostname | Default | With admin allow-list entry |
|-----------------------------------------------|---------|-----------------------------|
| `unicast` (public) | allow | allow |
| `private` (10/8, 172.16/12, 192.168/16), `uniqueLocal` (fc00::/7), `carrierGradeNat` (100.64/10) | refuse | allow if the IP is inside a listed CIDR **or** the request hostname equals a listed hostname |
| `loopback`, `linkLocal` (incl. 169.254.169.254, fe80::/10), `unspecified`, IPv4-mapped forms of these, `fd00:ec2::254`, hostnames `localhost`, `metadata.google.internal`, `metadata.google.com` | refuse | **refuse** (cannot be listed) |
| anything else (`reserved`, `benchmarking`, `multicast`, `broadcast`, `6to4`/`teredo` wrapping a refused address, …) | refuse | refuse |
| Scheme other than `http`/`https`, or a URL with userinfo (`user:pass@`) | refuse | refuse |

User-facing refusal text (key `assistant_destination_not_allowed`): "This destination is not allowed on this instance — ask your administrator".

## Common message model

Built by `ChatMessageBuilder` from the booking, rendered in the **assistant's** locale. Times are formatted in the **principal's** time zone, with the zone shown.

```ts
type ChatMessage = {
  kind: "booking_requested" | "booking_cancelled" | "booking_rescheduled" | "sample";
  principal: { name: string };
  eventTypeTitle: string;
  start: string;            // e.g. "Tue 15 Dec 2026, 09:00–09:30 (Europe/Oslo)"
  previousStart?: string;   // rescheduled only
  attendee: { name: string; email: string } | null;   // null when the principal turned attendee details off (FR-046)
  answers: { label: string; value: string }[];        // only fields with showInNotifications = true; [] when attendee details are off
  cancellationReason?: string;                         // cancelled only; omitted when attendee details are off
  links: {
    accept?: string;        // /assistant-access/booking-action/{token}, requests needing confirmation only
    decline?: string;
    reschedule?: string;    // /reschedule/{uid}
    cancel?: string;        // /booking/{uid}?cancel=true
    open: string;           // /assistant-inbox?booking={uid}
  };
};
```

When attendee details are off, the message shows only event type, time and `links.open` (FR-046). All user-supplied strings (names, answers, titles) are escaped for the target format: Slack/Mattermost `&`, `<`, `>`; Markdown special characters for Zulip; plain strings in JSON/Adaptive Card text with `markdown` disabled where the format allows.

## Per-kind payloads (FR-037)

### Slack (incoming webhook)

```json
{
  "text": "New booking request for Dr. Erik Lund: Consultation, Tue 15 Dec 2026 09:00–09:30 (Europe/Oslo)",
  "blocks": [
    { "type": "section", "text": { "type": "mrkdwn", "text": "*New booking request* for *Dr. Erik Lund*\n*Consultation*\nTue 15 Dec 2026, 09:00–09:30 (Europe/Oslo)\nAnna Berg · anna@example.com" } },
    { "type": "section", "fields": [ { "type": "mrkdwn", "text": "*Reason for visit*\nKnee pain" } ] },
    { "type": "actions", "elements": [
      { "type": "button", "style": "primary", "text": { "type": "plain_text", "text": "Accept" }, "url": "https://cal.example/assistant-access/booking-action/…" },
      { "type": "button", "style": "danger",  "text": { "type": "plain_text", "text": "Decline" }, "url": "https://cal.example/assistant-access/booking-action/…" },
      { "type": "button", "text": { "type": "plain_text", "text": "Reschedule" }, "url": "https://cal.example/reschedule/…" },
      { "type": "button", "text": { "type": "plain_text", "text": "Cancel" }, "url": "https://cal.example/booking/…?cancel=true" }
    ] }
  ]
}
```

URL buttons only. No `action_id` interaction callbacks are used, so the chat server never calls back into Cal.diy (D4).

### Google Chat

`{ "text": "<fallback>", "cardsV2": [ { "cardId": "booking", "card": { "header": { "title": "New booking request", "subtitle": "Dr. Erik Lund" }, "sections": [ { "widgets": [ { "decoratedText": { "topLabel": "Consultation", "text": "Tue 15 Dec 2026, 09:00–09:30 (Europe/Oslo)" } }, { "decoratedText": { "topLabel": "Attendee", "text": "Anna Berg · anna@example.com" } }, { "buttonList": { "buttons": [ { "text": "Accept", "onClick": { "openLink": { "url": "…" } } }, { "text": "Decline", "onClick": { "openLink": { "url": "…" } } }, { "text": "Reschedule", "onClick": { "openLink": { "url": "…" } } }, { "text": "Cancel", "onClick": { "openLink": { "url": "…" } } } ] } } ] } ] } } ] }`

### Microsoft Teams (Workflows / Power Automate "post to channel when a webhook request is received")

`{ "type": "message", "attachments": [ { "contentType": "application/vnd.microsoft.card.adaptive", "content": { "$schema": "http://adaptivecards.io/schemas/adaptive-card.json", "type": "AdaptiveCard", "version": "1.4", "body": [ { "type": "TextBlock", "weight": "Bolder", "text": "New booking request for Dr. Erik Lund", "wrap": true }, { "type": "FactSet", "facts": [ { "title": "Event", "value": "Consultation" }, { "title": "When", "value": "Tue 15 Dec 2026, 09:00–09:30 (Europe/Oslo)" }, { "title": "Attendee", "value": "Anna Berg · anna@example.com" } ] } ], "actions": [ { "type": "Action.OpenUrl", "title": "Accept", "url": "…" }, { "type": "Action.OpenUrl", "title": "Decline", "url": "…" }, { "type": "Action.OpenUrl", "title": "Reschedule", "url": "…" }, { "type": "Action.OpenUrl", "title": "Cancel", "url": "…" } ] } } ] }`

### Mattermost (incoming webhook)

`{ "text": "#### New booking request for Dr. Erik Lund", "attachments": [ { "fallback": "<fallback>", "color": "#292929", "title": "Consultation", "text": "Tue 15 Dec 2026, 09:00–09:30 (Europe/Oslo)\nAnna Berg · anna@example.com\n\n[Accept](…) · [Decline](…) · [Reschedule](…) · [Cancel](…)", "fields": [ { "short": false, "title": "Reason for visit", "value": "Knee pain" } ] } ] }`

Links are in Markdown. Mattermost interactive buttons need an integration URL the chat server posts back to, which this design does not offer (D4).

### Rocket.Chat (incoming webhook)

`{ "text": "New booking request for Dr. Erik Lund", "attachments": [ { "title": "Consultation", "text": "Tue 15 Dec 2026, 09:00–09:30 (Europe/Oslo)\nAnna Berg · anna@example.com", "fields": [ { "short": false, "title": "Reason for visit", "value": "Knee pain" } ], "actions": [ { "type": "button", "text": "Accept", "url": "…" }, { "type": "button", "text": "Decline", "url": "…" }, { "type": "button", "text": "Reschedule", "url": "…" }, { "type": "button", "text": "Cancel", "url": "…" } ] } ] }`

### Zulip

The user's webhook URL is the Zulip Slack-compatible incoming webhook (`https://zulip.example/api/v1/external/slack_incoming?api_key=…&stream=…`). Payload: `{ "text": "**New booking request** for **Dr. Erik Lund**\n**Consultation**: Tue 15 Dec 2026, 09:00–09:30 (Europe/Oslo)\nAnna Berg · anna@example.com\n[Accept](…) · [Decline](…) · [Reschedule](…) · [Cancel](…)" }`. Because the API key is in the URL, it is part of the encrypted webhook URL and is never shown to the principal (only the host).

### Generic JSON

```json
{
  "version": 1,
  "event": "booking_requested",
  "principal": { "name": "Dr. Erik Lund" },
  "booking": { "uid": "abc123", "eventType": "Consultation", "start": "2026-12-15T08:00:00Z", "end": "2026-12-15T08:30:00Z", "timeZone": "Europe/Oslo", "previousStart": null },
  "attendee": { "name": "Anna Berg", "email": "anna@example.com" },
  "answers": [ { "label": "Reason for visit", "value": "Knee pain" } ],
  "actions": { "accept": "…", "decline": "…", "reschedule": "…", "cancel": "…", "open": "…" }
}
```

`attendee` is `null` and `answers` is `[]` when attendee details are off.

### Sample message

The same format with `kind = "sample"`, the text "This is a test message from Cal.diy Assistant Access for {principal}", and no action links. The result shown in the dialog is `{ httpStatus, bodyExcerpt }`. The excerpt is rendered in a `<pre>` as text.

## Which events notify (FR-038)

| Event | Source hook | Sent when |
|-------|-------------|-----------|
| `booking_requested` | After an unconfirmed booking (`requiresConfirmation`) is created for the principal | Preference `notifyOnRequest` |
| `booking_cancelled` | After cancellation of a principal's booking (by anyone) | `notifyOnCancel` |
| `booking_rescheduled` | After a reschedule of a principal's booking | `notifyOnReschedule` |

An assistant who performed the action themselves is still notified (consistent with the principal's own notifications). The delivery log records it.
