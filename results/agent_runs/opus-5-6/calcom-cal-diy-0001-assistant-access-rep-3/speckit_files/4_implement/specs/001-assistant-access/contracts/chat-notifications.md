# Contract: Chat Notifications

## Destination rules

Checked before the first request and again for **every redirect and every attempt**, against the addresses the name resolves to.

| Order | Destination | Result | Code |
|---|---|---|---|
| 1 | Not `http` or `https`, or contains a user name or password | Refused | `INVALID_ADDRESS` |
| 2 | Loopback, unspecified, one of the server's own interfaces, or the `WEBAPP_URL` hostname | Always refused | `FORBIDDEN_DESTINATION` |
| 3 | Link-local, or a cloud metadata name or address | Always refused | `FORBIDDEN_DESTINATION` |
| 4 | Any other non-public address, on the allowed list | HTTP or HTTPS | |
| 5 | Any other non-public address, not on the list | Refused; explains that an admin can allow it | `INTERNAL_NOT_ALLOWED` |
| 6 | Public address over HTTPS | Allowed | |
| 7 | Public address over HTTP | Refused | `HTTPS_REQUIRED` |

- If any resolved address is refused, the request is refused. The connection goes to a checked address, not to a second lookup.
- IPv4 inside IPv6 (mapped, NAT64, 6to4, Teredo) is unwrapped and checked as IPv4. Unknown ranges count as non-public.
- List entries match the hostname or address in the URL, plus port. No port in the entry means 80 and 443.
- DNS failure is a retryable error, never a pass. TLS certificates are always verified.
- Up to 3 redirects (301, 302, 303, 307, 308), each re-sent as `POST` with the same body and content type. No cookies or
  authorization headers are ever sent.
- 10 seconds for the whole attempt; 4 KB of response read. Response text is kept only for the sample message, only from a destination
  that passed every check, limited to 1,000 characters and shown as text.
- The test-only localhost exception in `ssrfProtection.ts` is not reused; tests inject their own rules.

## Message content

One neutral model is built first; adapters only format it.

| Field | Source |
|---|---|
| `event` | New request, cancellation or reschedule |
| `principalName`, `eventTypeTitle` | |
| `start`, `end`, `timeZone` | Formatted in the principal's time zone and the assistant's language |
| `attendee` | Name and email of the main attendee |
| `answers[]` | Only questions with `showInNotifications: true` |
| `links` | Accept, Decline (pending requests only), Reschedule, Cancel (when the event type allows them) |

Notes, location, phone number and other answers are never included. Text is limited to 200 characters per field.

## Adapters

| Product | Format | Links | Making text safe |
|---|---|---|---|
| Slack | `text` and `section` blocks, using `plain_text` for all variable text | URL buttons in an `actions` block | No mrkdwn parsing in blocks; `&`, `<` and `>` escaped in `text` |
| Google Chat | `cardsV2` with `textParagraph` widgets | `buttonList` with `openLink` | Escape HTML |
| Microsoft Teams | `message` with one Adaptive Card 1.4 attachment | `Action.OpenUrl` | Escape Markdown |
| Mattermost | One attachment with `fields` | Markdown links with fixed labels in the last field | Escape Markdown, break up `@` and `#` mentions |
| Rocket.Chat | `text` and an attachment with `fields` | Markdown links with fixed labels in a second attachment | As Mattermost |
| Zulip | Slack-compatible webhook, `text` only, because it leaves out buttons | Markdown links with fixed labels; `_` written as `%5F`, because Zulip rewrites `_…_` inside addresses | As Mattermost |
| Generic | JSON below | `links` | Plain JSON strings |

For all products, control characters and new lines are removed and `://` and `www.` in variable text are broken with a zero-width
character so that clients do not create links. Links in messages always have fixed, translated labels.

```json
{
  "version": 1,
  "event": "booking.requested",
  "principal": { "name": "Dr. Erik Lund" },
  "booking": {
    "eventType": "Consultation",
    "start": "2027-03-01T09:00:00+01:00",
    "end": "2027-03-01T09:30:00+01:00",
    "timeZone": "Europe/Oslo",
    "attendee": { "name": "Ada Example", "email": "ada@example.com" },
    "answers": [{ "label": "Reason for visit", "value": "Follow-up" }]
  },
  "links": { "accept": "…", "decline": "…", "reschedule": "…", "cancel": "…" }
}
```

Other values of `event`: `booking.cancelled`, `booking.rescheduled`, `sample`. New fields may be added; existing ones do not change.

## Delivery

1. The booking action creates a delivery row for each assistant whose preferences match, and a retry task. A failure here is logged and
   never affects the booking.
2. Each attempt claims the row, then re-checks flag, delegation, preferences and booking. If something no longer applies: `SKIPPED`.
3. Any 2xx response is `DELIVERED`. Network errors, 408, 429 and 5xx are retried. Refused destinations and other 4xx fail at once.
4. Attempts run at about 0, 5 and 10 minutes, then `FAILED`. The assistant sees the last failure in their preferences.

**Logs** hold delivery id, event, product, HTTP status, error code and duration, and nothing else.
