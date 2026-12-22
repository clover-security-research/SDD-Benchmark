# Contract: Public (signed-out) pages

**Feature**: `001-report-dashboards` | [plan.md](../plan.md) | research R10–R12

## Common behaviour

All pages are server-rendered with no Ember app. They skip `check_xhr`, `preload_json`, `redirect_to_login_if_required` and `redirect_to_profile_if_required`, so they work on login-required sites.

| Aspect | Behaviour |
|---|---|
| Feature off | 404 page (FR-001) |
| Unknown or altered token | The "This link is no longer available" page, status **404**, with no data (US3-AS6, US4-AS4). Counts toward the `de-token-miss-<ip>` limiter: 20 per minute, then 429. |
| Indexing | `X-Robots-Tag: noindex, nofollow` and `<meta name="robots" content="noindex, nofollow">` (FR-035) |
| Caching | `Cache-Control: private, no-store` |
| Output encoding | Every result cell is ERB-escaped text. `colrender` of `html` or `url` is **not** honoured on public pages; values are shown as text (FR-013). |
| Relations | Not shown. Columns ending in `_id` show the raw value (research R6). |
| Disclosure | No group name, report name, report SQL, query ID, tile ID, parameter names, or site navigation (US4-AS2) |

## Share link page

### `GET /data-explorer/s/:token`

- **200** when `ShareLink#usable?`.
- **Body**:
  - The site logo and title, which are already public.
  - The tile title.
  - The visualisation: number, SVG chart with data table, or table limited to 100 rows.
  - "Refreshed N min ago" (server-rendered, with an absolute time in the `title` attribute).
  - A **Download CSV** link.
- **Side effect**: `view_count += 1` and `last_viewed_at = now` (FR-035). This is the only GET side effect in the feature. It does not change any user-facing setting.
- **Not usable** (expired, revoked, tile removed, report un-shared, hidden or deleted, creator no longer a manager, feature off): **404** "This link is no longer available" (US4-AS4, FR-034).

### `GET /data-explorer/s/:token.csv`

- `Content-Disposition: attachment; filename=<tile-title-slug>-<date>.csv`.
- The full stored result, with formula escaping.
- Follows the same usability rules as the page. Downloads do not increment `view_count`.

## Embed page

### `GET /data-explorer/embed/:embed_key?scheme=light|dark`

Checks run in this order:

1. If the tile is not found or not `embeddable?`, return **404** with a minimal "not available" body and no data (FR-038, US5-AS5).
2. If `EmbeddableHost.url_allowed?(request.referer)` is false, return **403** with no data (FR-038).
3. Otherwise return **200**:
   - The `X-Frame-Options` header is removed.
   - `Content-Security-Policy: default-src 'none'; style-src <base>; img-src <base> data:; frame-ancestors <allowed hosts>; base-uri 'none'; form-action 'none'`.

**Body**: The tile title, the visualisation, "Refreshed N min ago", and **Open in Discourse**, which links to `/g/<group>/reports`. That page itself requires sign-in and membership (FR-039).

**Schema rules**:

- `scheme` is allowlisted to `light` or `dark`. Anything else is treated as `light`.
- The page is not personalised: no session data is read and no cookies are set.

## Subscription manage page

### `GET /data-explorer/subscriptions/manage/:token`

- **200** when the recipient exists and the feature is on.
- **No side effects** (FR-029, US3-AS4).
- **Shows**:
  - The subscription title.
  - What it covers (a tile or the dashboard).
  - The schedule in plain language, in the recipient's effective timezone.
  - The recipient's own format, paused state and pause reason.
  - Their personal time and timezone.
- **Forms**: Each form is a `POST` with an authenticity token:
  - Pause or resume.
  - Change format.
  - Change time and timezone.
  - Unsubscribe.
  - Add a colleague (an email field). This is shown with the remaining capacity, or disabled with the limit message.
- **Never shows**: other recipients, the owner, the group name, or the SQL (FR-028).

### `POST /data-explorer/subscriptions/manage/:token`

Body: `action` = `pause` | `resume` | `format` | `schedule` | `unsubscribe` | `add_colleague`, plus the fields for that action (`format`, `time`, `timezone`, `email`).

- **Success**: redirects (303) back to the manage page with a flash message. After `unsubscribe`, it renders a confirmation page instead, because the token is gone.
- **`add_colleague`**: Creates a recipient with `added_via: colleague` and a new token, and sends that recipient a one-off welcome email containing their own manage link. Audit: `dashboard_subscription_recipient_added`, with the email address as the value (FR-046).
  - It is refused when the limit is reached (US3-AS2).
  - It is refused when the address is invalid or screened.
  - Adding an address that is already a recipient is a silent no-op, so the page does not reveal membership.
- **Rate limit**: 10 POSTs per minute per token and IP.

### `POST /data-explorer/subscriptions/unsubscribe/:token` (RFC 8058 one-click)

- Only honoured when the body contains `List-Unsubscribe=One-Click`.
- CSRF is skipped for this exact case only (`EmailController` precedent).
- Deletes the recipient and returns `200` with an empty body.
