# Contract: Calendar check (SSRF-safe ICS fetch)

**Feature**: `001-meeting-polls` | Requirements: FR-042 – FR-046, SC-007, SC-009 | Research: [../research.md](../research.md) R12

## Module interfaces

### `packages/lib/webcal.ts`

```ts
export function normalizeCalendarUrl(input: string): URL; // webcal:// → https://, trims, rejects other schemes
```

### `packages/lib/safeFetch/fetchPublicUrl.ts`

```ts
type FetchPublicUrlOptions = {
  allowedInternalHosts: string[]; // lower-case exact hostnames from PollInstanceSettings
  timeoutMs: number;              // 10_000 (whole redirect chain)
  maxBytes: number;               // 5 * 1024 * 1024
  maxRedirects: number;           // 5
  accept?: string;                // "text/calendar, text/plain;q=0.9, */*;q=0.1"
};

type FetchPublicUrlResult =
  | { ok: true; status: number; contentType: string | null; body: string; finalHost: string; bytes: number; durationMs: number }
  | { ok: false; reason: "BLOCKED_DESTINATION" | "TIMEOUT" | "TOO_LARGE" | "HTTP_ERROR" | "NETWORK_ERROR"; status?: number; host: string; durationMs: number };

export async function fetchPublicUrl(url: URL, opts: FetchPublicUrlOptions): Promise<FetchPublicUrlResult>;
```

### `packages/app-store/ics-feedcalendar/lib/parseIcsBusyTimes.ts` (extracted from `CalendarService.ts`)

```ts
export function parseIcsBusyTimes(ics: string, range: { start: Date; end: Date }, fallbackTimeZone: string):
  { ok: true; busy: { start: Date; end: Date }[] } | { ok: false };
```

## Destination policy (must hold for the first URL, every redirect `Location`, and every resolved IP)

| Check | Rule |
|-------|------|
| Scheme | `http`, `https` only (after `webcal` → `https`). Anything else → `BLOCKED_DESTINATION`. |
| Credentials in URL | `user:pass@` → `BLOCKED_DESTINATION` |
| Hostname literal | `localhost`, `*.localhost`, `metadata.google.internal`, `metadata.goog`, IP literals → evaluated as addresses below |
| Resolution | `dns.lookup(host, { all: true })`; **all** returned addresses must pass; connection is made to the validated address (custom `lookup` on `http(s).request`), so a second resolution cannot change the target |
| Blocked ranges | everything `isPrivateIP` (`packages/lib/ssrfProtection.ts`) blocks: unspecified, loopback, RFC1918, link-local (169.254/16, fe80::/10), unique-local, CGNAT 100.64/10, reserved, benchmarking, IPv4-mapped IPv6 of these |
| Cloud metadata | `169.254.169.254`, `169.254.170.2`, `fd00:ec2::254`, `100.100.100.200` — **always blocked**, even for allowlisted hosts |
| Allowlist | If hostname ∈ `allowedInternalHosts` (exact match), private ranges (not metadata) are permitted for that hop only |
| Redirects | `redirect: manual`; 301/302/303/307/308 with `Location` resolved relative to current URL; re-check every hop; > 5 → `NETWORK_ERROR` |
| Ports | any port allowed (ICS hosts on 8443 exist); policy is address-based |
| Instance type | Policy is identical on SaaS and self-hosted (does **not** inherit the self-hosted webhook relaxation) |

## Response handling

| Condition | Result to client |
|-----------|------------------|
| `BLOCKED_DESTINATION` (any hop) | `{ ok: false, reason: "UNREACHABLE" }` → "This calendar address can't be reached from this server". No body, status or host echoed. |
| DNS failure / connection error / HTTP ≥ 400 | `{ ok: false, reason: "UNREADABLE" }` → "We couldn't read this as a calendar" (no preview) |
| Timeout / > 5 MB | `{ ok: false, reason: "UNREADABLE" }` (no preview) |
| 2xx but `parseIcsBusyTimes` fails (e.g. login page) | `{ ok: false, reason: "UNREADABLE", preview: first 300 chars }` — control characters stripped, rendered as React text only |
| Parsed OK | `{ ok: true, prefill }`: for each poll time, `NO` if it overlaps any busy interval (half-open `[start, end)`; all-day = whole day in feed/fallback TZ; recurring expanded within poll range), else `YES`. Nothing saved. |

Overlap computation: sort busy intervals and times once, sweep — O((n + m) log(n + m)).

## Preconditions and limits

- `PollInstanceSettings.calendarCheckEnabled = false` → option hidden in UI; procedure returns `NOT_FOUND`.
- Poll must accept writes (open, before deadline).
- Rate limits: per hashed IP and per poll (research R13).

## Logging contract (FR-043)

Allowed log fields: `{ event: "poll.calendar_check", pollId, host, status, durationMs, bytes, outcome }`. Forbidden: full URL, path, query, fragment, response body, participant email. Blocked attempts call `logBlockedSSRFAttempt` with host only. tRPC error logging for `polls.calendarCheck` must redact the `calendarUrl` input.

## ICS Feed app compatibility (FR-042 "both ways")

- ICS Feed app accepts `webcal://` via `normalizeCalendarUrl` when adding feeds.
- Both use `parseIcsBusyTimes`; a regression test runs the same fixture set (Google, iCloud, Outlook, Nextcloud, Fastmail, Proton exports; recurring; all-day; floating time) through both callers.
