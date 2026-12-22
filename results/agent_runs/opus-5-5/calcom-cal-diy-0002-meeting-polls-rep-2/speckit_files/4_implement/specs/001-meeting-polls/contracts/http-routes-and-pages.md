# Contract: HTTP routes, pages, cookies and outbound fetch

## Pages (App Router)

| Path | File | Access | Notes |
|---|---|---|---|
| `/poll/<uid>` | `apps/web/app/(booking-page-wrapper)/poll/[uid]/page.tsx` | Public, flag-gated (`notFound()` when off or unknown uid) | `metadata.robots = { index: false, follow: false }`. The server component only resolves existence and flag state. Data comes from `viewer.polls.view`. |
| `/poll/<uid>/embed` | `.../poll/[uid]/embed/page.tsx` | Same as above | Embed headers via the existing `/:path*/embed` handling in `apps/web/proxy.ts` and `next.config.ts` (FR-053) |
| `/poll/<uid>/confirm?t=<token>` | `.../poll/[uid]/confirm/page.tsx` | Public | Shows "Confirm it's me". POSTs `viewer.polls.confirmIdentity`. **GET has no side effect** (R4). `Referrer-Policy: no-referrer`. |
| `/bookings/polls` | `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/page.tsx` | Session required, flag-gated in `page.tsx` | Polls tab in the Bookings tab bar (`useBookingStatusTab`) |
| `/bookings/polls/new[?eventTypeId=]` | `.../bookings/polls/new/page.tsx` | Session | Editor (create) |
| `/bookings/polls/<uid>` | `.../bookings/polls/[uid]/page.tsx` | Session + owner | Editor (edit) and management panel. Co-organizers manage from `/poll/<uid>` instead. |
| `/settings/admin/meeting-polls` | `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/meeting-polls/page.tsx` | Admin | Instance limits (FR-052). A sidebar entry is added in `SettingsLayoutAppDirClient.tsx`. |

## Route handlers

### `GET /poll/<uid>/access?t=<token>[&embed=1]`
File: `apps/web/app/(booking-page-wrapper)/poll/[uid]/access/route.ts` (FR-010, FR-011)

| Case | Response |
|---|---|
| Flag off | 404 |
| Rate limit exceeded (`polls:access:<ipHash>`) | 429 |
| Token matches a participant of **this** poll | `303 Location: /poll/<uid>` (or `/poll/<uid>/embed`), with `Set-Cookie: cal_poll_<uid>=<token>; HttpOnly; Path=/; Max-Age=15552000; Secure; SameSite=None` (or `SameSite=Lax` and no `Secure` on http instances) |
| Token invalid or belongs to another poll | `303 Location: /poll/<uid>?link=invalid`. No cookie. The response is identical for an unknown poll. |

Always sends `Cache-Control: no-store`, `Referrer-Policy: no-referrer` and `X-Robots-Tag: noindex`.

### Personal link format (emails)
`${WEBAPP_URL}/poll/<uid>/access?t=<base64url token>`. The token appears only in the recipient's own email (FR-017).

## Cookie contract

| Name | Value | Set by | Read by |
|---|---|---|---|
| `cal_poll_<uid>` | raw personal token (43 chars base64url) | access route, `saveAnswers` (new row), `confirmIdentity`, `claim` (new row) | `pollActorMiddleware` only |

The cookie is never exposed to JS (`HttpOnly`) and is cleared by `forgetMe` (`Max-Age=0`). A cookie whose token no longer matches a row (row deleted) is ignored and cleared.

## Booking integration contract (`packages/features/bookings`)

Additive changes only:

```ts
// packages/features/bookings/lib/dto/types.d.ts
type InternalBookingOverrides = {
  forceAccepted?: boolean;     // status ACCEPTED regardless of requiresConfirmation / price
  skipPayment?: boolean;       // never create a payment / never require payment
  title?: string;              // booking title
  description?: string;        // booking description
  lengthInMinutes?: number;    // end = start + length
};
type CreateBookingMeta = { /* existing */ internalOverrides?: InternalBookingOverrides };
```

- `apps/web/pages/api/book/event.ts` and API v1/v2 never populate `internalOverrides`.
- Booking `metadata` gets `pollUid: string`, and webhook payloads (created, cancelled) carry it in `metadata`. The cancel payload gains a `metadata` field, which is additive.
- `CreationSource.POLL` is set on created bookings.
- Booking audit context gets an optional `pollUid`, and the history UI shows "via poll".

## Bookings list link (FR-034)

`BookingListItem` shows a "From poll: <title>" link to `/bookings/polls/<uid>` when `booking.metadata.pollUid` is present **and** the viewer is the poll owner. The title comes from a batched lookup `PollRepository.findTitlesByUids(ownerId, uids)` in the bookings list handler: one query per page, keyed by a `Map`.

## Outbound fetch contract: `strictPublicFetch` (`packages/lib/strictPublicFetch.ts`)

```ts
strictPublicFetch(url: string, opts: {
  allowHosts: string[];          // exact hostnames / IP literals, lowercase
  timeoutMs?: number;            // default 10_000
  maxBytes?: number;             // default 5 * 1024 * 1024
  maxRedirects?: number;         // default 5
  accept?: string;
}): Promise<
  | { ok: true; status: number; text: string; finalHost: string }
  | { ok: false; reason: "BLOCKED" | "TIMEOUT" | "TOO_LARGE" | "HTTP_ERROR" | "NETWORK" | "BAD_URL"; preview?: string }
>
```

| Rule | Behaviour |
|---|---|
| Scheme | `webcal:` → `https:`. Only `http:` and `https:` after that, otherwise `BAD_URL`. |
| Credentials in URL | `user:pass@` → `BAD_URL` |
| Address check | Every resolved address must be public. Rejected ranges: IPv4 `0/8, 10/8, 100.64/10, 127/8, 169.254/16, 172.16/12, 192.0.0/24, 192.168/16, 198.18/15, 224/4, 240/4`; IPv6 `::/128, ::1, fc00::/7, fe80::/10, ff00::/8, ::ffff:0:0/96` (mapped addresses are checked as IPv4), `64:ff9b::/96` with a private embedded v4. Cloud metadata hostnames (`metadata.google.internal`, …) are always blocked. A host on `allowHosts` skips the address-range check. |
| DNS pinning | The validated address is the one connected to (custom `lookup`), so there is no rebinding window |
| Redirects | 301/302/303/307/308 handled manually. Each hop re-runs every rule, up to `maxRedirects`, then `BLOCKED`. |
| Limits | Overall deadline `timeoutMs`. Body is streamed and aborted after `maxBytes` → `TOO_LARGE`. |
| Request hygiene | No cookies, no `Authorization`, fixed `User-Agent: Cal.diy-CalendarCheck/1.0`, no proxy env inheritance |
| Preview | `preview` = first 300 chars of the body, only for `HTTP_ERROR` and the caller's parse failures, **never for `BLOCKED`** (FR-047) |
| Logging | host, status, latency, bytes and reason only. Never the path or query (FR-045, FR-056). |
