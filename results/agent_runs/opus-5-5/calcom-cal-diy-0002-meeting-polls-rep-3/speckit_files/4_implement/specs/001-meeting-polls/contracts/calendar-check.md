# Contract: Check against my calendar

**Procedure**: `viewer.polls.checkCalendar` (see [trpc-polls-router.md](./trpc-polls-router.md)). **Service**: `packages/features/polls/services/PollCalendarCheckService.ts`. **Fetcher**: `packages/lib/safeFetch/fetchUntrustedUrl.ts`. **Parser**: `packages/app-store/ics-feedcalendar/lib/parseIcsBusyTimes.ts` (shared with the ICS Feed app).

## Input

`{ pollUid: string, url: string (1..2048) }`

## Output: `CalendarCheckResult`

```ts
type CalendarCheckResult =
  | { status: "OK"; results: { timeId: number; busy: boolean }[]; eventsRead: number }
  | { status: "NOT_A_CALENDAR"; diagnosis: "EMPTY" | "HTML_PAGE" | "SIGN_IN_PAGE" | "NOT_A_CALENDAR";
      preview?: string }                // first 300 chars, ONLY for public destinations
  | { status: "BLOCKED" }               // "This link can't be checked" (scheme or address not allowed)
  | { status: "UNREADABLE"; reason: "TIMEOUT" | "TOO_LARGE" | "HTTP_ERROR" | "TOO_MANY_REDIRECTS" | "NETWORK" };
```

The client turns `busy` into answer pre-fills: `busy → NO`, `free → YES`. Nothing is saved (FR-024).

## Pre-conditions (in order)

1. `PollInstanceSettings.calendarCheckEnabled` is true, otherwise `NOT_FOUND` (`PollCalendarCheckDisabled`, US6-6).
2. The poll is answerable (status and deadline).
3. Rate limit `cal:<pollId>:<ipHmac>` ≤ 10 per hour, otherwise `PollRateLimited`.

## Fetch rules (`fetchUntrustedUrl(url, { allowlist, maxRedirects: 5, timeoutMs: 10_000, maxBytes: 5 * 1024 * 1024 })`)

| Rule | Behaviour |
|------|-----------|
| Scheme | `https:` and `http:` as given; `webcal:` becomes `https:`. Everything else (`file:`, `ftp:`, `data:`, `javascript:`, …) → `BLOCKED` |
| Userinfo | Allowed for the request (some exports need it); never included in logs, errors or previews |
| Address check | Done in the socket `lookup` hook on the **resolved** address used for the connection, for the first request and every redirect hop. Blocked: loopback, unspecified, private, link-local, unique-local, carrier-grade NAT, reserved, benchmarking, IPv4-mapped forms of those, and cloud-metadata names and IPs (`isPrivateIP`, `isBlockedHostname` from `packages/lib/ssrfProtection.ts`) |
| Allowlist | If the hostname matches an allowlist entry (exact or `*.suffix`) or the resolved IP is inside an allowlisted CIDR, private addresses are allowed for that hop. Metadata endpoints are **never** allowed. The response is marked `internal = true` if any hop was internal-allowed |
| Redirects | 301/302/303/307/308 are followed manually, at most 5. Each `Location` is resolved against the current URL and fully re-validated |
| Limits | 10 s overall deadline → `TIMEOUT`; body > 5 MB → `TOO_LARGE` (stop reading and destroy the socket) |
| Request | `GET`, `Accept: text/calendar, text/plain;q=0.5, */*;q=0.1`, `User-Agent: Cal.diy-Poll-Calendar-Check`, no cookies or auth headers from the visitor |
| Non-2xx | `HTTP_ERROR` (status code only, in logs) |

## Parsing and diagnosis

- Parse with `parseIcsBusyTimes(text, { rangeStart, rangeEnd, fallbackTimeZone })`. This is the same code path the ICS Feed app uses after the refactor (FR-025). Recurring events are expanded only within the poll's time range.
- A time is busy if any busy interval overlaps it: `busy.start < time.end && busy.end > time.start`. Both lists are sorted and swept in O((n+m) log).
- If parsing fails or yields no `VCALENDAR`, `classifyNonCalendar(body, contentType)` decides the diagnosis:
  - empty or whitespace → `EMPTY`
  - HTML with a password input, or `login`/`sign in`/`anmelden` markers → `SIGN_IN_PAGE`
  - other HTML → `HTML_PAGE`
  - anything else → `NOT_A_CALENDAR`
- `preview` (public destinations only): the first 300 characters of the decoded body, with C0/C1 controls removed except newline. The UI renders it as plain text, never HTML (US6-3, FR-028). For internal destinations `preview` is absent (US6-5).

## Logging (FR-047)

One structured log line per check: `{ event: "poll.calendar_check", pollUid, host, status, httpStatus?, latencyMs, bytes, hops, internal }`. Never the full URL, path, query, userinfo or body. Blocked attempts are logged at `warn` with `{ host, reason }` (FR-027).

## Connected-calendar variant

`checkConnectedCalendars` returns the same `results` shape, computed with `getBusyCalendarTimes` over the **viewer's** credentials in `"slots"` mode (no titles leave the server).
