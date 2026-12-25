# Contract: Chat notifications (outbound)

Cal.diy only sends. There is no inbound endpoint for chat products; every control in a message is a link to a Cal.diy page.

Implementation: `packages/features/assistant-access/lib/notifications/` (destination policy, safe HTTP client, formatters) and two internal-tasker tasks.

## Destination rules

Applied in three places with the same function: when the address is saved, immediately before every delivery (including sample messages), and to the target of every redirect.

1. The URL must parse, have no username or password, and use `https`. `http` is accepted only when rule 4 applies.
2. The host name is checked against the always-refused names: `localhost`, and the cloud metadata names already listed in `packages/lib/ssrfProtection.ts`.
3. The host is resolved (all A and AAAA records; an IP literal is used as is). Resolution failure is a refusal. Each address is classified:

   | Class | Ranges | Outcome |
   |-------|--------|---------|
   | Never | loopback, unspecified, link-local (includes `169.254.169.254`), multicast, broadcast, reserved and documentation ranges, benchmarking, and IPv4-mapped IPv6 forms of all of these | Refuse |
   | Internal | `10/8`, `172.16/12`, `192.168/16`, `100.64/10`, `fc00::/7` | Rule 4 |
   | Public | everything else | Allow |

4. If any resolved address is Internal, the URL's host (or `host:port`) must be on the admin's allowed list. Matching is exact and case-insensitive; there are no wildcards.
5. If any resolved address is Never, the destination is refused even when the host is on the allowed list.
6. The connection is opened to an address that passed these checks, with the original host name used for TLS and the `Host` header. The name is not resolved a second time.

Refusal reasons returned to the assistant (and translated): `invalid_url`, `https_required`, `host_never_allowed`, `internal_host_not_allowed`, `dns_failed`. They describe the assistant's own input only.

These rules do not depend on `IS_SELF_HOSTED` and have no end-to-end-test exemption for `localhost`; tests inject a resolver and transport.

## Delivery

| Property | Value |
|----------|-------|
| Method | `POST`, `Content-Type: application/json`, `User-Agent: Cal.diy-AssistantAccess` |
| Redirects | Followed manually, at most 3, each target re-checked by the destination rules; a refused or fourth redirect fails the delivery |
| Timeout | 5 seconds per hop, 10 seconds overall |
| Response body | Read up to 64 KB, then discarded |
| Success | Final status 2xx |
| Retries | Attempts at about 0, +3 and +10 minutes from the event; after the third failure the delivery is dropped |
| Recording | One `AssistantAccessEvent` (`NOTIFICATION_DELIVERY`) per attempt: status (`delivered`, `failed`, `refused`, `dropped`), HTTP status if any, latency in ms. Never the address. |
| Isolation | The booking flow only enqueues a task inside a try/catch. Nothing in delivery can delay or fail a booking action. |

Before each attempt the task re-reads the delegation and preferences. It sends nothing when the feature is off, the delegation is not `ACTIVE`, the event type of notification is switched off, the channel was removed, or the booking is no longer organised by the principal.

## Events and content

| Event | Sent when | Controls |
|-------|-----------|----------|
| New request | A booking for the principal is created awaiting confirmation | Accept, Decline (action links, channel `CHAT`, issued for this delegation and booking), Reschedule, Cancel (links to the booking's existing reschedule and cancel pages) |
| Cancellation | A booking the principal organises is cancelled | Link to the booking |
| Reschedule | A booking the principal organises is rescheduled | Reschedule, Cancel |
| Sample | Assistant presses "Send a sample message" | None; clearly marked as a sample, uses made-up attendee data |

Every message contains: principal's name, event type, date and time in the principal's time zone (with the zone name), attendee name and email. Booking-question answers are not included in v1.

Text from bookings (names, titles) is escaped for the target format so that it cannot add links, mentions or markup.

## Formats

| Product | Body |
|---------|------|
| Slack | `{ text, blocks }` with a section block and an actions block of URL buttons |
| Google Chat | `{ text, cardsV2 }` with `buttonList` of `openLink` buttons |
| Microsoft Teams | Adaptive Card message (`type: "message"`, one `application/vnd.microsoft.card.adaptive` attachment) with `Action.OpenUrl` |
| Mattermost, Rocket.Chat | Slack-compatible `{ text, attachments }` with Markdown links for the controls |
| Zulip | Slack-compatible `{ text }` with Markdown links |
| Generic | The JSON below |

Generic body (stable; additions only):

```json
{
  "version": 1,
  "event": "booking.requested | booking.cancelled | booking.rescheduled | sample",
  "principal": { "name": "string" },
  "booking": {
    "uid": "string",
    "eventType": "string",
    "start": "ISO 8601 with offset",
    "end": "ISO 8601 with offset",
    "timeZone": "IANA zone of the principal",
    "attendee": { "name": "string", "email": "string" }
  },
  "links": {
    "accept": "https://… (requests only)",
    "decline": "https://… (requests only)",
    "reschedule": "https://…",
    "cancel": "https://…"
  }
}
```

## Sample message result

`preferences.sendSample` returns `{ delivered, httpStatus?, excerpt?, reason? }`.

- `excerpt`: at most 300 characters of the reply. Produced only when the reply's content type is textual (`text/*`, `application/json`); otherwise omitted. Markup tags and control characters are removed and whitespace is collapsed.
- A destination refusal returns `delivered: false` with the `reason` code and makes no request.
- Limit: 5 per assistant per 10 minutes.

## Storage and exposure of the address

| Viewer | Sees |
|--------|------|
| The assistant who set it | Product, host, masked form (`host/…` + last 4 characters). Never the full address after saving. |
| The principal | That a channel is configured, product, host |
| Other assistants, admins, logs, events, error reports | Nothing |

Stored encrypted with `CALENDSO_ENCRYPTION_KEY`; decrypted only inside the delivery task and `sendSample`.
