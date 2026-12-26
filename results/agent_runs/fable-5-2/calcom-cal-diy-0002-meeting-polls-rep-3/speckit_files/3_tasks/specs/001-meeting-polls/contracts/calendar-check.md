# Contract: `polls.calendarCheck`

Implements FR-041–FR-046, SC-008, US8. Design rationale: research R9.

## Request (mutation, POST body only)

```text
{ publicId, url: string (≤ 2048 chars) }
{ publicId, useConnectedCalendars: true }      // signed-in users only; uses the caller's own credentials
```

Preconditions, checked in this order: feature on → calendar check enabled by the admin
(`CALENDAR_CHECK_DISABLED`) → poll Open and before deadline → per-visitor and per-poll limits
(`RATE_LIMITED`, with retry-after seconds).

## Response

```text
{ outcome: "ok", times: [{ pollTimeId, busy: boolean }] }
{ outcome: "blocked" }                                   // "This address can't be checked"
{ outcome: "unreadable", preview?: string (≤ 300 chars) } // "We couldn't read this as a calendar"
{ outcome: "too_large_or_slow" }
```

Nothing is saved by this call. The page pre-fills No for busy and Yes for free; the participant saves
through `saveAnswers` (with `usedCalendarCheck: true` for the metric).

## Destination rules (applied to the first URL and to every redirect hop)

| # | Rule | On violation |
|---|------|--------------|
| 1 | Scheme is `https`, or `webcal` (rewritten to `https`). | `blocked` |
| 2 | No username/password in the URL. | `blocked` |
| 3 | Port is 443, unless `host:port` is on the admin allow-list. | `blocked` |
| 4 | Host is not an IP literal, unless on the allow-list. | `blocked` |
| 5 | Host is not one of the instance's own hostnames. | `blocked` |
| 6 | Host is never a cloud metadata name/address or link-local, allow-list or not. | `blocked` |
| 7 | DNS is resolved by the fetcher; **every** returned address must be public unicast (not loopback, private, link-local, unique-local, CGNAT, reserved, benchmarking, unspecified, nor IPv4-mapped / NAT64 / 6to4 forms of them) — unless the host is exactly on the allow-list. DNS failure counts as a violation. | `blocked` |
| 8 | The TCP connection is made to the address validated in rule 7 (pinned lookup); TLS certificate is verified for the hostname. | `blocked` / `unreadable` |
| 9 | At most 3 redirects; each hop restarts at rule 1; no credentials, cookies or custom headers are sent. | `blocked` (hop) / `unreadable` (too many) |
| 10 | Total time ≤ 10 s across DNS, all hops and body; body ≤ 5 MB counted while streaming; identity encoding requested. | `too_large_or_slow` |

For rules 1–7 nothing is requested from the refused destination.

## What the caller can learn

| Destination class | Calendar read | Not a calendar | Unreachable / error |
|-------------------|---------------|----------------|---------------------|
| Public internet (all hops public) | `ok` | `unreadable` + first 300 characters as plain text | `unreadable`, no preview |
| Admin-allowed internal host (any hop) | `ok` | `unreadable`, **no preview** | `unreadable`, no preview — identical to the previous cell |
| Anything else non-public, or the instance itself | — | `blocked` | `blocked` — returned before any connection, so existence/response cannot be inferred |

The preview has control characters removed and is rendered as text (never HTML).

## Parsing

- Content is parsed as iCalendar; busy = events that are not transparent and not cancelled, with recurrences
  expanded only within [earliest proposed start, latest proposed end] under an iteration cap.
- A proposed time is `busy` when it overlaps any busy interval.

## Storage and logging

- The URL and the fetched content are held in memory for the duration of the call only.
- Log line: `{ pollPublicId, host (first hop), destinationClass, outcome, durationMs, bytes, redirects }`.
- The URL is never placed in a query string, an activity entry, an error message, or an error report.

## Limits (initial values, research R11)

Per visitor: 5 / minute and 30 / hour. Per poll: 120 / hour.
