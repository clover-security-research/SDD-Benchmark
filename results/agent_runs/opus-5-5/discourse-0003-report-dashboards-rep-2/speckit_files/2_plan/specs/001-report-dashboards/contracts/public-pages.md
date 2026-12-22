# Contract: Public Surfaces (no sign-in)

These surfaces are server-rendered HTML (or CSV) served by `DiscourseDataExplorer::Public::*Controller`. They skip `check_xhr` and `redirect_to_login_if_required` and do not boot the Ember app (research R-15).

**Common response headers**: `Cache-Control: no-store`, `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer`.

**Common failure**: one generic **unavailable** page ("This link is no longer available"), returned with HTTP 404. It is used for every failure reason: unknown key, expired, revoked, tile deleted, tile authority not `ok`, link or embed owner not a manager, feature off, or public sharing off. It contains no tile title, group name or reason (FR-031).

**Rate limits** (per client IP; 429 renders a plain page): 60 per minute and 600 per hour across these routes, 10 per minute for manage-page POSTs, and 20 per minute for failed key lookups.

**Escaping**: every title, column name and cell is output with ERB `<%= %>`. SVG text uses escaped `<text>` nodes. There is no `html_safe` on user or report data (FR-045).

---

## Share link

| Method | Path | Behaviour |
|---|---|---|
| GET | `/data-explorer/s/:key` | 200 HTML: tile title, visualization (Number, Table, or static SVG for Bar/Line with a `<details>` data table), "Refreshed N min ago", and a **Download CSV** link. Related-object cards are rendered with an anonymous guardian. Increments `views_count` at most once per IP per hour |
| GET | `/data-explorer/s/:key.csv` | 200 `text/csv` attachment `<tile-slug>-<date>.csv` holding all stored rows. Same checks |

`:key` is 64 lowercase hex characters. Any other shape returns 404 without a database lookup.

## Embed

| Method | Path | Behaviour |
|---|---|---|
| GET | `/data-explorer/embed/:key?scheme=light\|dark` | 200 minimal HTML tile (title, visualization, refresh age). `X-Frame-Options` is removed, and the response sets `Content-Security-Policy: default-src 'none'; style-src 'nonce-<n>'; img-src 'self' data:; frame-ancestors <https://approved-host …>`. If `Referer` is present and its host is not an approved embeddable host, the unavailable page is returned with `frame-ancestors 'none'`. "Open in Discourse" (link to `/g/:group/reports/dashboard`, `target="_top"`) is shown only when the request carries a session for a member of the group. The data is identical either way |

Snippet shape given to managers:

```html
<iframe src="https://forum.example.com/data-explorer/embed/<key>?scheme=light"
        width="600" height="400" style="border:0" loading="lazy"
        referrerpolicy="strict-origin" title="<escaped tile title>"></iframe>
```

## Manage link

| Method | Path | Behaviour |
|---|---|---|
| GET | `/data-explorer/subscriptions/manage/:key` | 200 HTML. Shows the subscription title, schedule, and **this recipient's** format, pause state, time and timezone override and confirmation state. It never lists other recipients (FR-025). **Changes no state** (FR-024) |
| POST | `…/:key/confirm` | Sets `confirmed_at` and computes `next_delivery_at`. Redirects (303) to GET with a flash message |
| POST | `…/:key/pause` / `…/:key/resume` | Toggles `paused_at` (resume clears `paused_reason`) |
| POST | `…/:key/preferences` `{ format, time_of_day, timezone }` | Updates the recipient's format and overrides, then recomputes `next_delivery_at`. A blank time or timezone clears the override |
| POST | `…/:key/unsubscribe` | Deletes the recipient row and renders the "You've been unsubscribed" page. The key then shows the unavailable page |
| POST | `…/:key/colleagues` `{ email }` | Adds a `colleague` email recipient when public sharing is on and the per-subscription and daily caps allow it. Sends the confirmation, notifies the creator by PM and logs to GroupHistory "via manage link" |

- Every POST is a standard Rails form with an authenticity token (CSRF) and redirects with 303.
- An account recipient's manage link works without a session. A session for a different user does not change the page.
- Recipients that are currently ineligible (for example, no longer a member) still see the manage page so they can unsubscribe, but receive nothing.
