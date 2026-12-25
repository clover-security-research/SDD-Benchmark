# Contract: signed-out endpoints (share, embed, manage)

All public endpoints return the **same** neutral `404` body for every unavailable reason (unknown, malformed, expired, revoked, entitlement lapsed, feature off, embedding off, host not allowed). Timing is not made constant, but no branch returns different content. Every response sets `Cache-Control: private, no-store`.

## Share link

| Method & path | Notes |
|---|---|
| `GET /dashboard-tiles/share/:token` | Ember route shell. Response headers: `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer`. Document and the JSON below are the only places the token appears. |
| `GET /data-explorer/dashboard-share/:token.json` | `200` `{title, visualization, columns, rows (≤100), cards (public details only), refreshed_at, truncated, csv_url}`. Increments `view_count` once per successful call. |
| `GET /data-explorer/dashboard-share/:token.csv` | Full stored result (cap D-04). Counts as a view only on the JSON call. |

Rate limit: 60 requests/minute/IP for the three paths combined; exceeding returns `429` with Discourse's rate-limit body.

Activity log and server logs: the token never goes to `GroupHistory`, `StaffActionLogger` or request-parameter logging (add `:token` to the plugin's filtered parameters).

## Embed

| Method & path | Notes |
|---|---|
| `GET /dashboard-tiles/embed/:tile_id` | Ember route shell, response `Content-Security-Policy` `frame-ancestors 'self' <EmbeddableHost urls>`, no `X-Frame-Options`, `X-Robots-Tag: noindex`. |
| `GET /data-explorer/dashboard-embed/:tile_id.json` | Served only when `embed_enabled`, tile live (public audience), `EmbeddableHost.record_for_url(request.referer)` present. Missing `Referer` → neutral 404. Same body shape as share JSON, no `csv_url`. |

Query `?scheme=light|dark` selects the color scheme client-side (anything else ignored). **Open in Discourse** is shown only when a signed-in session exists.

Snippet shown to managers (no secret):

```html
<iframe src="https://forum.example.com/dashboard-tiles/embed/42" width="600" height="400" loading="lazy" title="Tile title" style="border:0"></iframe>
```

Rate limit: 120 requests/minute/IP.

## Subscription manage page

| Method & path | State change? | Notes |
|---|---|---|
| `GET /dashboard-subscriptions/manage/:token` | no | Ember route shell, `noindex`, `Referrer-Policy: no-referrer` |
| `GET /dashboard-subscriptions/manage/:token.json` | **no** | `{subscription_title, schedule, my: {format, paused, local_time, timezone}, can_add_colleague, remaining_slots}`. Mail-scanner prefetch is safe. |
| `PUT /dashboard-subscriptions/manage/:token` | yes | `{paused?, format?, local_time?, timezone?}` affecting only this recipient |
| `DELETE /dashboard-subscriptions/manage/:token` | yes | Unsubscribe this recipient; `204` |
| `POST /dashboard-subscriptions/manage/:token/colleagues` | yes | `{email}`; `201` generic success; refusals use one generic message for: over limit, invalid, duplicate, account-exists-but-not-entitled |

Mutations need the anonymous session's CSRF token. Rate limits: 30 requests/minute/IP for reads; 10 colleague additions/hour/token; 20 mutations/hour/token.

Token format: 64 lowercase hex characters (research D-08). Any other shape → neutral 404 without a database lookup.
