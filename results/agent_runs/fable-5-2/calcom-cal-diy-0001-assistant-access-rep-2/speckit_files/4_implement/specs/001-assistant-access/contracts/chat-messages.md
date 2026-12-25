# Contract: Chat notifications

**Feature**: `001-assistant-access` | Requirements: FR-040–FR-049

Cal.diy posts to an incoming-webhook address supplied by the assistant. This document defines which requests
Cal.diy will make, what they contain, and the payload for the "generic" destination, which third parties may
build against.

## Destination policy

Applied when a destination is saved **and** immediately before every request, to the address actually
contacted (FR-043).

| Rule | Detail |
|---|---|
| Scheme | `https` required. `http` accepted only for a host on the administrator's permitted internal hosts list. |
| URL form | No user-info (`user:pass@`). Maximum length 2048. |
| Always refused | The Cal.diy instance's own hosts, loopback and unspecified addresses, and hosting-platform metadata services — even if listed by the administrator. |
| Public destinations | Accepted when **every** address the host resolves to is public. |
| Non-public destinations | If **any** resolved address is private, link-local, unique-local, carrier-grade NAT or reserved, the hostname (or IP literal) must exactly match an entry in the permitted internal hosts list. |
| Connection | Made to the address that was checked; the name is not resolved a second time. |
| Redirects | Not followed automatically. `307` / `308` are followed up to 3 hops, each new URL passing every rule above. Any other redirect is a failed delivery. |
| Limits | 5 s per hop. At most 64 KB of the reply is read. |
| Refusal message | One message for every refusal: "This destination can't be used. If it is an internal chat server, ask your administrator to permit its host." |

## Request

`POST <destination>` with `Content-Type: application/json`, `User-Agent: Cal.diy-AssistantNotifications`, and
the body for the chosen product. No cookies, no authentication headers, no Cal.diy secrets.

## Events

| Event | Sent when | Opt-in switch |
|---|---|---|
| `booking.requested` | A booking is created awaiting confirmation for the principal | New request |
| `booking.cancelled` | A principal's booking is cancelled | Cancellation |
| `booking.rescheduled` | A principal's booking is rescheduled | Reschedule |

One message per event per distinct destination per principal, however many of that principal's assistants use
the destination (FR-046). Only delegations active at delivery time are considered.

## Content (all products and the digest) — FR-047

| Item | Notes |
|---|---|
| Principal's name | |
| Event type title | |
| Date and time | In the **principal's** time zone, with the zone named |
| Attendee name and e-mail | |
| Booking-question answers | Only questions the principal marked "include in assistant notifications" (default: none). Label and answer; long answers truncated at 300 characters |
| Accept, Decline | `booking.requested` only. Links to `/assistants/booking-action?token=…&action=…`; they open a confirmation page and do nothing when merely fetched |
| Reschedule, Cancel | Links to the booking's existing manage pages |

Nothing else about the booking, the principal's calendar, or other assistants is included.

## Product formats

| Product | Format | Actions rendered as |
|---|---|---|
| Slack | Block Kit `blocks` | Link buttons |
| Google Chat | `cardsV2` | `openLink` buttons |
| Microsoft Teams | Adaptive Card attachment | `Action.OpenUrl` |
| Mattermost | `text` + `attachments` (Slack-compatible) | Markdown links |
| Rocket.Chat | `text` + `attachments` | Markdown links |
| Zulip | Slack-compatible incoming webhook body | Markdown links |
| Generic | JSON below | URLs in `actions` |

All user-supplied text (names, titles, answers) is escaped for the target format so it cannot inject mentions,
links or markup.

## Generic payload (version 1)

```json
{
  "version": 1,
  "event": "booking.requested",
  "sentAt": "2027-02-15T09:30:00Z",
  "sample": false,
  "principal": { "name": "Dr Ada Okafor" },
  "booking": {
    "uid": "bk_9f2c…",
    "eventType": "Initial consultation",
    "start": "2027-02-18T14:00:00+01:00",
    "end": "2027-02-18T14:30:00+01:00",
    "timeZone": "Europe/Berlin",
    "attendee": { "name": "Sam Rivera", "email": "sam@example.com" },
    "answers": [{ "label": "Reason for visit", "value": "Knee pain" }]
  },
  "actions": {
    "accept": "https://cal.example.com/assistants/booking-action?token=…&action=accept",
    "decline": "https://cal.example.com/assistants/booking-action?token=…&action=decline",
    "reschedule": "https://cal.example.com/reschedule/bk_9f2c…",
    "cancel": "https://cal.example.com/booking/bk_9f2c…?cancel=true"
  }
}
```

`accept` and `decline` are present only for `booking.requested`. `sample: true` marks "Send a sample message";
sample payloads contain placeholder booking data and no action links. New fields may be added within version
1; existing fields will not change meaning.

## Delivery, retries and status

- A delivery succeeds on any `2xx` reply.
- On failure it is retried after about 1, 3 and 6 minutes (three retries in roughly ten minutes), each attempt
  re-applying the destination policy and re-checking the delegations (FR-049).
- After the last failure the assistant's notification preferences show the destination as failing, with the
  time of the last attempt. A later success clears it.
- Each attempt is logged with outcome and duration; the destination address is not logged (FR-039).

## "Send a sample message"

Returns to the assistant: whether delivery succeeded, the HTTP status, and a plain-text excerpt of the reply
of at most 300 characters (control characters removed; non-text replies reported as "(non-text reply)").
Limited to 5 per 10 minutes per user (FR-045).
