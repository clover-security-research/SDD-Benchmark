# Contract: Chat Delivery

## Destination rules

Applied when saving, sending a sample, sending a notification and following each redirect.

1. The address must be `https`. `http` is allowed only for approved internal destinations. User names and passwords in the address are refused.
2. Resolve all addresses for the host. If any address is refused, refuse the destination. A DNS failure is a refusal.
3. Connect only to an address that passed. The original host name is still used for TLS and the `Host` header.
4. IPv4 addresses embedded in IPv6 forms are extracted and checked.

| Destination | Result |
|---|---|
| Loopback, unspecified, link-local, multicast, broadcast | Always refused |
| Cloud metadata: `169.254.0.0/16`, `fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`, `metadata.google.internal`, `metadata.google.com` | Always refused |
| Public unicast address | Allowed |
| Any other address | Allowed only if the host name or address is approved |

Approval never overrides the first two rows. `NEXT_PUBLIC_IS_E2E` gives no exemption; tests inject a resolver and transport instead.

## Request rules

- `POST` with a JSON body, 10-second total time limit, no proxy from environment variables, no cookies.
- At most 3 redirects. `301`, `302`, `303`, `307` and `308` all resend the same `POST` and body.
- Read at most 64 KB of the response. Notifications discard it. Samples show the first 500 characters as plain text.
- A blocked destination reports only that it is not allowed and that an instance admin can approve it. DNS results, addresses and timing are not reported.

## Delivery

| Step | Rule |
|---|---|
| Trigger | After the booking is saved: a new request needing confirmation, a cancellation or a reschedule |
| Fan-out | One delivery for each active delegation with a channel and that event switched on |
| First attempt | Immediate, outside the booking response. A task one minute later is the backup |
| Retries | 3 attempts in total, about 5 minutes apart |
| Success | Any 2xx response |
| Before each attempt | Re-check feature, delegation, channel version, event choice and booking state. If any changed, cancel the delivery |
| After an unanswered request is handled | Cancel its unsent new-request deliveries |

Request reschedule counts as a reschedule, not a cancellation. Events are sent whoever caused them, including the assistant being notified, because the channel may be shared.

Two senders cannot claim the same delivery. A process that stops between sending and recording can cause one repeated message, which is preferred to a lost one.

## Message content

`principalName`, `assistantName`, `eventTypeTitle`, date and time with the principal's time zone, attendee name and email, and answers to questions with `showInNotifications`. New requests add Accept and Decline links. All messages add the booking's Reschedule and Cancel links, without `cancelledBy` or `rescheduledBy` parameters.

## Plain-text safety

| Product | Format | Handling of user text |
|---|---|---|
| Slack | Block Kit | `plain_text` elements only |
| Google Chat | Cards v2 | HTML-escaped text |
| Microsoft Teams | Adaptive Card | `RichTextBlock` text runs, which do not read Markdown |
| Mattermost, Rocket.Chat, Zulip | Markdown | Markdown escaped and mentions broken |
| Generic | JSON | Separate string fields, unformatted |

For chat products, user text also has control and direction-changing characters removed, line breaks collapsed, length limited to 300 characters, and a zero-width character inserted into `@`, `://` and `www.` so clients do not create mentions or links. Only the system's own links are clickable. The attendee's email goes through the same treatment.

## Generic JSON

```json
{
  "version": 1,
  "event": "new_request",
  "principal": { "name": "Dr. Erik Lund" },
  "assistant": { "name": "Maria Costa" },
  "booking": {
    "eventType": "First consultation",
    "start": "2027-02-15T09:00:00+01:00",
    "end": "2027-02-15T09:30:00+01:00",
    "timeZone": "Europe/Oslo",
    "attendee": { "name": "Sample Person", "email": "sample@example.com" },
    "answers": [{ "label": "Reason for visit", "value": "Check-up" }]
  },
  "links": { "accept": "…", "decline": "…", "reschedule": "…", "cancel": "…" }
}
```

`event` is `new_request`, `cancellation`, `reschedule` or `sample`. `accept` and `decline` appear only for `new_request`. Fields may be added later without changing `version`.

## Logging

Log delivery ID, delegation ID, product, status, attempt and duration. Never log the address, host, body, links or booking answers. Network errors are mapped to fixed codes because their messages can contain the address.
