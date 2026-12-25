# Contract: Public Pages (share, embed, manage)

**Feature**: [spec.md](../spec.md) | **Research**: [R5, R6, R11, R12](../research.md)

These are server-rendered HTML pages and one CSV download. They do not load the Ember application and need no sign-in. They are plain Rails routes in the plugin, not JSON:API Kit resources (research R2). Every value is HTML-escaped by ERB. No page uses `innerHTML`, `raw` or `html_safe` on user data.

## Common rules

- `Cache-Control: no-store` on all three page types, because results change and a cached page could outlive revocation.
- `X-Robots-Tag: noindex, nofollow`.
- The share and manage pages send a restrictive CSP inherited from the site. The embed page relies on the site-wide `frame-ancestors` policy (research R6).
- Pages do not set cookies. Signed-in state is read only to show the **Open in Discourse** link, and no user data is rendered for signed-out visitors.
- Strings are translatable. Dates are rendered in the viewer's time zone when known, otherwise UTC.

## 1. Share page

### `GET /reports/share/:token`

Public. Read-only. Counts one view (FR-033).

| Condition | Response |
|---|---|
| Token unknown | **404**, generic "not found" page with no tile information |
| Link revoked | **410**, "This link has been revoked" (FR-030, US5 AC4). No result. |
| Link expired | **410**, "This link has expired" (FR-030, US5 AC3). No result. |
| Tile not visible under `TileAccess` with `:share` (suspended, report removed, creator lost access) | **200** with "This report is no longer available" and no result (US5 AC7, FR-014) |
| Otherwise | **200** with the content below |

**200 content**

- Tile title (escaped).
- The tile's stored result as a table (first 100 rows), or as a number or inline SVG chart when the visualization is `number`, `bar` or `line`.
- "Refreshed N min ago" computed on the server from `refreshed_at`. If the result is failed, the page also shows "Refresh failed" with the time of the last success (edge case).
- A **Download CSV** link to `/reports/share/:token/csv`.
- Site name and a link to the site's home page. No links into the forum's private areas.

Share pages always show the tile's current title, visualization and stored result. Renames, resizes and rearrangements do not break the link (FR-032).

### `GET /reports/share/:token/csv`

Public. Same visibility rules as the page. Does not count as a view.

- **200** `text/csv`, `Content-Disposition: attachment; filename="<safe-title>.csv"`, containing the stored columns and all stored rows (up to the stored maximum of 1,000).
- **404 / 410 / no-result** with the same rules as the page. A revoked or expired link never returns CSV.

## 2. Embed page

### `GET /reports/embed/tiles/:tile_id?scheme=light|dark`

Public. Designed for an `<iframe>`.

**Snippet** shown to the manager in the Sharing panel (FR-034). It contains no secret:

```html
<iframe src="https://<site>/reports/embed/tiles/<tile id>" width="600" height="400"></iframe>
```

| Condition | Response |
|---|---|
| `allow_embedding` is off for the tile (US7 6) | **404** (no content, no hint that the tile exists) |
| No `Referer`, or referer host not listed under Admin > Customize > Embedding (FR-035, US7 3 and 4) | **404** |
| `Sec-Fetch-Dest` is present and is not `iframe` (direct navigation) | **404** |
| Tile not visible under `TileAccess` with `:embed` | **404** |
| Otherwise | **200** with the content below |

The 404 for every failure case means a direct visit, an unlisted host and a missing tile all look the same (research R6).

**200 content**

- Tile title and the same result rendering as the share page.
- `scheme` selects the light or dark palette through a class on the root element. Any other value falls back to light (FR-036, US7 5). The palette uses the site's CSS custom properties, not a separate colour set.
- **Open in Discourse** link to the tile's page on the forum, shown to all visitors (research C4). It leads to a sign-in prompt for signed-out visitors, so no data is exposed.
- No sign-in is required, and no forum scripts load (FR-036).

## 3. Manage page

### `GET /reports/subscriptions/manage/:manage_token`

Public, token-based. **GET never changes state** (research R11), so mail scanners that prefetch links cannot unsubscribe or pause anyone.

| Condition | Response |
|---|---|
| Token unknown | **404** |
| Recipient removed from the group, or sponsor no longer a manager | **200** with "This subscription is no longer available" and no change controls (edge case, US4 AC5 variant) |
| Recipient unsubscribed | **200** with "You have unsubscribed" and a **Resubscribe** note that asks the sender to re-add the address |
| Otherwise | **200** with the controls below |

**200 content**

- Subscription scope: the tile title, or "Whole dashboard: <group name>".
- The recipient's schedule in their time zone: frequency, time, next delivery and format.
- Controls, each a form posting to the actions below: **Pause** or **Resume**; change **Format** (Table, CSV, Table + CSV); change **Time** and time zone; **Unsubscribe**; **Add a colleague** (email field). The colleague field shows how many addresses remain under the limit (FR-020, FR-025).
- The page displays the same link the user received, so it can be bookmarked (US4 AC7).

### `PATCH /data-explorer/manage/:manage_token`

Token-bearing. Body: one of `{ "paused": true }`, `{ "paused": false }`, `{ "format": "csv" }`, `{ "deliver_time": "07:30", "time_zone": "America/New_York" }`, `{ "unsubscribed": true }`. A change affects only this recipient's delivery (FR-025).

- **200** with the updated recipient.
- **404** for unknown tokens. **410** for recipients that are ineligible (removed or sponsor lost role) with the message above. No change is applied.
- **429** when the per-IP limit is exceeded.

### `POST /data-explorer/manage/:manage_token/colleagues`

Token-bearing. Body: `{ "email": "colleague@example.org" }`. Adds a new email-only recipient to the same subscription with `added_via: colleague` and `sponsor_user_id` set to the original sponsor (FR-025, US4 AC6). The colleague receives their own manage link in their own delivery.

- **201** with a confirmation. The colleague's token is never returned to the requester.
- **422** `recipient_limit_reached` when the limit is reached (US4 AC2, FR-025). The message names the configured limit (10 by default).
- **422** `parameter_invalid` for a malformed address or an address already on the subscription. The response does not reveal whether a given address is a user on the site.

Rate limit: per IP, with core `RateLimiter`, for all manage-token writes (research R7).

## Delivery content (for reference)

The delivery body is built by `DeliveryRenderer` and uses the same escaping rules. Each delivery:

- Contains one table per tile, up to 100 rows, in dashboard order for dashboard subscriptions (FR-022, FR-023).
- Includes the refresh time for each tile and notes "Refresh failed" where applicable.
- Attaches a CSV when the format includes it (FR-022).
- Ends with **Manage this subscription** linking to `/reports/subscriptions/manage/<manage_token>`. The same link appears in every delivery (FR-026).
- Private messages come from the system user (FR-021). Emails use the same body, with the link in the footer.

## Failure modes shared by all pages

- Unknown and inaccessible resources return the same response shape, so existence is not leaked.
- Errors show sentence-case messages with no stack or SQL.
- When `data_explorer_dashboards_enabled` is off, every public page returns **404**, the same as the JSON API (FR-043). Share links and embeds stop serving and start again when the setting is turned back on. Their stored state is unchanged.
