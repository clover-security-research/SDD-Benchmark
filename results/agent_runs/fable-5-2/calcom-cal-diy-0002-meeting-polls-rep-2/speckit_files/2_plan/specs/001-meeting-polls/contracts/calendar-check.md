# Contract: `polls.checkCalendar`

Pre-fills answers from a calendar. It writes nothing to the poll.

## Request

`POST` (tRPC mutation). One of:

| Input | Notes |
|---|---|
| `{ publicId, url }` | `url` up to 2,048 characters. Used once, never stored, never logged. |
| `{ publicId, useConnected: true }` | Requires a Cal.diy session. Uses that user's own connected calendars. |

**Preconditions** (otherwise refused): feature on; calendar check enabled by the
admin; poll open; viewer may answer the poll (on invited-only polls, a recognised
participant); throttles not exceeded.

## Response

```text
{ outcome: "OK", prefill: [{ timeOptionId, value: "YES" | "NO" }] }
{ outcome: "FAILED", reason: "WEB_PAGE" | "NOT_FOUND" | "ACCESS_DENIED" | "TOO_LARGE" | "TIMED_OUT" | "UNREADABLE" }
```

- A time is `NO` when any busy event overlaps it, otherwise `YES`.
- No event titles, times or counts are returned, including for the caller's own
  calendar.
- No part of what the remote server sent (body, headers, status text, redirect
  target) is returned.
- The page shows "We couldn't read this as a calendar" plus a fixed hint per reason.

| Reason | When |
|---|---|
| `WEB_PAGE` | A permitted destination answered 2xx with HTML or other non-calendar content. |
| `NOT_FOUND` | A permitted destination answered 404 or 410. |
| `ACCESS_DENIED` | A permitted destination answered 401 or 403. |
| `TOO_LARGE` | More than 5 MB. |
| `TIMED_OUT` | The 10-second deadline passed. |
| `UNREADABLE` | Everything else: destination not permitted, unsupported scheme or port, name does not resolve, connection or TLS failure, more than 3 redirects, redirect to a destination that is not permitted, content that fails to parse, parsing budget exceeded. |

Specific reasons are only ever produced for destinations that passed the destination
check. A destination that is not permitted is never contacted and is reported as
`UNREADABLE` after a short randomised delay.

## Destination rules

Applied to the first URL and again to every redirect target:

1. Scheme `https` (`webcal` is rewritten to `https`). No credentials in the URL.
   Port 443 unless the exact `host:port` is on the allow-list.
2. Not one of the instance's own host names.
3. Host on the admin allow-list (`PollSettings.allowedCalendarHosts`, exact match) →
   permitted.
4. Otherwise: resolve the name; **every** address must be public unicast. Loopback,
   private, link-local, carrier-grade NAT, unique-local, multicast, unspecified,
   reserved, documentation, IPv4-mapped forms of any of these, NAT64, 6to4 and Teredo
   are not permitted.
5. The connection is made to the address that was checked.

## Limits

| Limit | Value |
|---|---|
| Total time (DNS, all redirects, download) | 10 seconds |
| Body size | 5 MB, enforced while reading; compression not accepted |
| Redirects | 3 |
| Events considered | 5,000 |
| Recurrence expansions | 1,000 per event, 20,000 per calendar, only within the span of the poll's times |
| Parse time | 2 seconds |
| Concurrent checks per server process | 2 |
| Per poll | Rolling window stored on the poll row |
| Per requester | Rate limiter, keyed by hashed IP and poll, when configured |

## Logging

One line per check: destination host, outcome, duration, bytes read, poll id. Never
the path, query string or any content.

## Tests that define this contract

- Address table: public, each non-public family, IPv4-mapped, bracketed IPv6, numeric
  host forms that the URL parser normalises.
- A name that resolves to a public and a private address → refused.
- A resolver that answers differently on a second lookup → only one lookup happens.
- A public server that redirects to a private address, to the instance, to `http:`,
  and four times in a row → `UNREADABLE`, and the private target receives no
  connection.
- Allow-listed internal host → works.
- Slow server, endless body, oversized `Content-Length`, compressed response.
- HTML sign-in page → `WEB_PAGE`, with the response body absent from the result and
  from logs.
- Calendar with an unbounded high-frequency recurrence → bounded and answered.
- Admin switch off → refused.
- Parity with the ICS Feed app's busy-time interpretation on shared fixtures.
