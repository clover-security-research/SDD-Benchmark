# Contract: public (signed-out capable) pages

All are server-rendered, `Cache-Control: no-store` (embed: `private, max-age=60`), `X-Robots-Tag: noindex`,
`Referrer-Policy: no-referrer` (except embed, which needs the incoming referer only), rate-limited by IP.
All failure modes for a given page return the **same** status (404), body and headers.

## Share link — `GET /data-explorer/shared/:secret`
- Success: title, viewer-anonymous result, "Refreshed N min ago", **Download CSV**; increments view count.
- `GET /data-explorer/shared/:secret.csv`: full stored result as CSV (same gate).
- 404 (identical) for: unknown, revoked, expired, feature off, report unshared, link creator no longer a
  manager, tile needs attention.
- Never frameable (`frame-ancestors 'none'`).

## Embed — `GET /data-explorer/embed/:public_id?scheme=light|dark`
- Success only when: embedding on for the tile, referer present and `EmbeddableHost.url_allowed?`, access
  valid. Response includes `Content-Security-Policy: frame-ancestors <allowed hosts>`.
- "Open in Discourse" link only for a signed-in member who can open the dashboard.
- 404 (identical, not frameable) for every other case including missing referer.
- The Sharing panel copy states: anyone who can reach the address from an allowed host can read the tile.

## Manage page — `GET|POST /data-explorer/subscriptions/manage/:secret`
- GET renders the recipient's own schedule (format, time, timezone, paused) and actions.
- POST actions: `pause`, `resume`, `update {format, time_of_day, timezone}`, `unsubscribe`,
  `add_colleague {email}` (only when the subscription is manager-created; counts toward the shared email limit;
  rate-limited).
- Never shows other recipients, addresses or report data. Unknown or withdrawn secret → generic "not
  available" page. Not frameable.
- The same URL appears at the end of every delivery to that recipient and survives link rewriting because
  the secret is a path segment.
