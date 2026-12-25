# Contract: "Check against my calendar"

Covers `publicViewer.polls.checkCalendarLink` and the fetcher behind it
(`packages/lib/safeFetch`). Design reasoning is in [research.md](../research.md) R7.

## Procedure

**Input**: `{ pollUid: string, url: string (≤ 2,048 chars) }`

**Preconditions** (otherwise `NOT_FOUND` / `BAD_REQUEST`, nothing fetched): feature flag on,
calendar-check flag on, poll exists and is accepting answers, rate limits not exceeded (per visitor and
per poll).

**Success**

```ts
{ ok: true, times: { timeKey: string; busy: boolean }[] }
```

Only busy/free per proposed time. No event titles, times, attendees, calendar names or counts.

**Failure**

```ts
{
  ok: false,
  reason: "looks_like_web_page" | "not_a_calendar" | "too_large" | "too_slow" | "could_not_reach",
  preview?: string   // ≤ 300 characters, only under the rule below
}
```

The UI shows the fixed sentence "We couldn't read this as a calendar", the translated reason, and —
if present — the preview as inert plain text.

Nothing is saved by this procedure in any case; the URL and the fetched content are not stored and not
logged.

## Destination rules

| # | Rule |
|---|------|
| D1 | Scheme must be `https`, `webcal` or `webcals`; the latter two are fetched as `https`. Anything else, including `http`, is refused. |
| D2 | URLs containing a username or password are refused. |
| D3 | A destination is **public** when every address its hostname resolves to is ordinary global unicast (after unwrapping IPv4-mapped IPv6) and the port is 443. Loopback, private, link-local, unique-local, carrier-grade NAT, unspecified, multicast, reserved, benchmarking, 6to4, Teredo and NAT64-embedded addresses are not public. An IP-literal hostname is judged the same way. |
| D4 | A destination is **permitted-internal** when its lower-cased `host[:port]` exactly matches an entry in the admin's permitted-hosts list. |
| D5 | Always refused, even if listed by the admin: cloud metadata names and addresses; the instance's own hostnames. |
| D6 | A request is made only to a destination that is public or permitted-internal, and the connection goes to the exact address that was checked (no second name lookup). |
| D7 | Redirects are not followed automatically. Up to 3 redirects are followed by hand; each new location goes through D1–D6 again. No cookies or credentials are forwarded. |
| D8 | A name that cannot be resolved is refused. |

## Limits

| Limit | Value | Result when exceeded |
|-------|-------|----------------------|
| Total time (lookup + all hops + body) | 10 s | `too_slow` |
| Body size (decoded) | 5 MB | `too_large` |
| Redirect hops | 3 | `could_not_reach` |

## What the caller may learn

| Situation | `reason` | `preview` |
|-----------|----------|-----------|
| Valid calendar | — (success) | — |
| Every hop public; body is HTML | `looks_like_web_page` | first 300 chars |
| Every hop public; body is neither HTML nor a calendar | `not_a_calendar` | first 300 chars |
| Any hop permitted-internal; body is not a calendar | `looks_like_web_page` / `not_a_calendar` | **none** |
| Destination refused by D1–D5/D8 at any hop | `could_not_reach` | none |
| Connection refused, reset, TLS failure, timeout to connect | `could_not_reach` (or `too_slow` on the overall deadline) | none |
| Non-success HTTP status, public hop | `could_not_reach` | none |
| Non-success HTTP status, permitted-internal hop | `could_not_reach` | none |

"Refused", "unreachable" and "does not exist" are indistinguishable to the caller: same reason, no
preview, no status code, no resolved address, and refused/unresolvable requests are answered no faster
than a fixed minimum delay.

The preview has control characters removed, is truncated to 300 characters, is returned as a JSON
string and is rendered as a text node.

## Operational log entry (one per check)

`{ event: "poll.calendar_check", pollUid, host, outcome, durationMs, bytes, hops }` — `host` is the
hostname only. No path, query string, content, or visitor address.

## Connected calendars (`viewer.polls.checkMyConnectedCalendars`)

Signed-in only. Input is `{ pollUid }`; the user is taken from the session and only that user's
connected calendars are consulted. Same success shape; same gating by flag and poll state.

## Required tests

- Each address class in D3 (IPv4 and IPv6 forms, IPv4-mapped IPv6, decimal/hex/octal host spellings as
  parsed by the URL parser) is refused when it is the direct target and when it is a redirect target.
- A hostname that resolves to one public and one private address is refused.
- A hostname whose answer would differ on a second lookup still connects only to the checked address.
- The instance's own hostname and metadata hosts are refused, including when listed as permitted.
- A permitted-internal host works; a non-calendar response from it yields no preview; a public URL that
  redirects to it yields no preview.
- Slow and oversized responses stop at the limits.
- Refused, unresolvable and connection-refused targets produce byte-identical responses.
- Log output contains the host and never the path or query of the submitted URL.
- The same ICS fixtures used for the ICS-feed calendar app produce the same busy intervals here.
