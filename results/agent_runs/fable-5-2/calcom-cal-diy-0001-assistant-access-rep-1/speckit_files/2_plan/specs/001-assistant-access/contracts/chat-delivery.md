# Contract: Chat Delivery

**Feature**: `001-assistant-access` | Covers FR-043 to FR-055, SC-008, SC-009

Implemented in `packages/features/assistant-access/lib/chat/`. This is the only code in the feature
that makes outbound requests to addresses supplied by users.

## 1. Permitted destinations

The check runs when a destination is saved (without sending), before every send, and before every
redirect hop. It is the same on hosted and self-hosted instances.

**URL rules**

| Rule | Detail |
|------|--------|
| Scheme | `https`. `http` only when the exact `host[:port]` is on the admin's approved list. |
| Port | 443 for hosts that are not approved. Any port that is part of an approved `host:port` entry. |
| User-info | A URL containing `user:password@` is refused. |
| Length | At most 2,048 characters. |

**Address rules**, applied to every address the host name resolves to (IPv4, IPv6, and
IPv4-mapped IPv6):

| Address class | Outcome |
|---------------|---------|
| Public | Permitted. |
| Private (10/8, 172.16/12, 192.168/16), unique-local (fc00::/7), carrier-grade NAT (100.64/10) | Permitted only when the host is on the approved list. |
| Loopback, unspecified, link-local (including 169.254.169.254 and fe80::/10), multicast, broadcast, reserved, documentation and benchmarking ranges | Never permitted. Cannot be approved. |
| Known metadata host names | Never permitted. |
| The instance's own host names (from `WEBAPP_URL` and related settings) and the server's own interface addresses | Never permitted. Cannot be approved. |

- If resolution fails, or returns no address, or **any** returned address is not permitted, the destination is refused.
- A host given as an IP literal goes through the same table.
- The approved list holds exact `host` or `host:port` entries. An approved host still fails if it resolves to a never-permitted address.

**Refusal reasons** returned to the assistant: `INVALID_URL`, `SCHEME_NOT_ALLOWED`,
`PORT_NOT_ALLOWED`, `HOST_NOT_APPROVED` (internal host the admin has not approved), `HOST_BLOCKED`
(never permitted), `HOST_UNRESOLVABLE`. The resolved addresses are not included.

## 2. Sending

| Aspect | Contract |
|--------|----------|
| Connection | Made to an address that was checked for this request. The host name is not resolved a second time. TLS verification uses the original host name. |
| Method and body | `POST`, `Content-Type: application/json` (or the product's required type), body from the formatter. No cookies, no credentials, no headers derived from the user or the instance beyond a fixed `User-Agent`. |
| Redirects | Never followed automatically. 301, 302, 307 and 308 are followed manually, re-sending the POST, at most 3 times. Each target passes §1 in full first. 303 and any other redirect, a missing `Location`, or a fourth redirect is a failure. |
| Timeouts | 5 seconds to connect, 10 seconds in total across all hops. |
| Response | At most 64 KB is read. Success is a 2xx status on the final hop. |
| Proxies | Proxy environment variables are not honoured. |
| Logging | Host name, status, duration and reason code only. Never the path, query, body or response. |

## 3. What the assistant sees

| Surface | Content |
|---------|---------|
| Send a sample message | `{ delivered, statusCode, responseText }` or `{ delivered: false, blockedReason }`. `responseText` is the first 2,000 characters, decoded as UTF-8 with invalid bytes replaced, shown as plain text (never as HTML or Markdown). |
| Preferences | Outcome and time of the latest delivery (`OK`, `FAILED`, `BLOCKED`) with a short reason code. |
| Principal's assistant list | Chat product and host name only. |

The sample message contains fixed placeholder text and no booking data.

## 4. When a notification is sent

For a booking organised by principal P, on `REQUESTED` (needs confirmation), `CANCELLED` or
`RESCHEDULED`:

1. Skip if the flag is off.
2. For each `ACTIVE` delegation of P with a chat destination and that event enabled, queue one task.
3. At send time re-check the flag, the delegation, the preference and §1. A delegation that ended in the meantime sends nothing.
4. On failure retry up to 3 attempts about 5 minutes apart, then record `FAILED`. A destination refused by §1 is recorded as `BLOCKED` and not retried.

Queuing happens after the booking is saved and inside its own error handling. A failure to queue or
to send never changes the booking's outcome or response time.

## 5. Message content

| Field | Source |
|-------|--------|
| Principal name | P's display name. |
| Event type | Title. |
| Date and time | In P's time zone, with the zone named. |
| Attendee | Name and email. |
| Booking answers | Only for fields with `showInNotifications = true`. |
| Accept, Decline | Only for `REQUESTED`. Links to `/assistant/action/{token}`, issued for this delegation (see [http-routes.md](./http-routes.md)). |
| Reschedule, Cancel | The booking's existing manage links. |

Never included: answers to other fields, attendee phone numbers, meeting passwords, the principal's
other bookings, anything from the principal's external calendars.

**Escaping**: every value that originates from an attendee or a user (names, titles, answers) is
escaped for the target format before it is placed in the message, so it cannot create mentions
(`@channel`, `<!here>`), links, or formatting. Values are length-limited (200 characters per field,
10 answers).

## 6. Formats

| Product | Body |
|---------|------|
| Slack | Block Kit: section text plus link buttons. |
| Mattermost, Rocket.Chat | Slack-compatible `text` and `attachments` with action links. |
| Google Chat | `cardsV2` with button links. |
| Microsoft Teams | Adaptive Card in a `message` attachment with `Action.OpenUrl`. |
| Zulip | Slack-compatible incoming webhook body. |
| Generic | `{ "event": "booking.requested", "principal": {...}, "booking": {...}, "attendee": {...}, "answers": [...], "links": { "accept", "decline", "reschedule", "cancel" } }` with a `version` field. |

## 7. Required tests

- Table tests for §1 covering each address class in IPv4, IPv6 and IPv4-mapped form, decimal, octal and hex IP spellings, trailing dots, mixed-case host names, user-info, and non-default ports.
- A host that resolves to one public and one private address is refused.
- A host whose second resolution would differ cannot change the connected address.
- Redirect to a private address, to a metadata address, to the instance itself, to `http`, and a chain of 4 are all refused; a redirect to another permitted public host is followed.
- An approved internal host is delivered to; the same address under an unapproved name is not.
- Loopback and the instance host stay refused when an admin tries to approve them.
- Oversized and slow responses are cut off at the limits.
- Formatter escaping for each product with hostile attendee names and answers.
- No test asserts on, and no log contains, the destination path or query.
