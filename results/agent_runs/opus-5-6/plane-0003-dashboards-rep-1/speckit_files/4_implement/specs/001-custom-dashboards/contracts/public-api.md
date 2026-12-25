# Contract: Public Pages, Embeds and Unsubscribe

No sign-in. All views set `authentication_classes = []`, `permission_classes = [AllowAny]` and a dedicated throttle, and live in `plane/space/views/dashboard.py`.

## API

| Method and path | Purpose |
|---|---|
| `GET /api/public/dashboards/{token}/` | Bundle for the public page |
| `GET /api/public/dashboards/{token}/widgets/{position_id}/` | One widget that was `pending` |
| `GET /api/public/dashboard-embeds/{code}/` | Same bundle for an embed |
| `GET /api/public/dashboard-embeds/{code}/widgets/{position_id}/` | One widget |
| `GET /api/public/digest-subscriptions/{token}/` | Current state; changes nothing |
| `POST /api/public/digest-subscriptions/{token}/` | `{"subscribed": false}` or `true` |

There are no other public dashboard routes. Export, drill-in, tests and edits do not exist here, so they return `404`; other methods return `405`.

### Every dashboard request

1. Resolve the token or verify the embed signature and expiry.
2. Apply the [servable conditions](../data-model.md#dashboardpublicshare-dashboard_public_shares) against the primary database.
3. On any failure: `404 {"code": "unavailable"}`, identical in all cases.
4. Compute with the owner's current scope and saved filters.

Any query parameter is refused with `400`, so visitors cannot influence what is computed.

### Bundle: complete list of fields

```json
{
  "widgets": [
    {
      "position_id": 0,
      "type": "bar",
      "title": "Work by state",
      "x": 0, "y": 0, "w": 6, "h": 4,
      "status": "ok",
      "unit": null,
      "value": null,
      "groups": [{"name": "In Progress", "value": 12}],
      "trend": null,
      "row_count": null,
      "notes": [],
      "computed_at": "2026-12-25T09:00:00Z"
    }
  ]
}
```

- `type` includes `donut` as a variant of `pie`.
- `status`: `ok`, `pending`, `stale`, `unavailable`. No reason is given.
- `trend` is a list of numbers.
- Tables carry only `row_count`; their rows are never loaded.
- `position_id` is an index. No database ids, colours tied to ids, dashboard name, owner or settings.
- Email-like text in `title`, `unit` and `groups[].name` is masked. An assignee whose display name is an email becomes "Member".

A test compares the exact key set, so adding a field requires a deliberate change here.

### Unsubscribe

`GET` returns `{"subscribed": true}` only: no address, dashboard name or workspace. Unknown tokens return `404`. Both calls work even when the dashboard's digests are paused or the feature is off.

### Rate limits

Valid links: 1,200 per minute per link and client address. Invalid tokens: 30 per minute per address. Unsubscribe: 30 per minute per address.

### Logging

`RequestLoggerMiddleware` replaces the token segment of `/api/public/dashboards/`, `/api/public/dashboard-embeds/` and `/api/public/digest-subscriptions/` with `[redacted]` in both message and `path`. The access log of the space server replaces the same tokens in `/dashboards/`, `/embed/dashboards/` and `/digests/unsubscribe/`.

## Pages in `apps/space`

| Route | `frame-ancestors` | Other |
|---|---|---|
| `dashboards/:token` | `'none'`, with `X-Frame-Options: DENY` | |
| `embed/dashboards/:code` | `*`, no `X-Frame-Options` | No navigation, no sign-in state |
| `digests/unsubscribe/:token` | `'none'`, with `X-Frame-Options: DENY` | Button sends the `POST` |

All three:

- send `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer` and `Cache-Control: no-store`, while keeping the root security headers;
- sit outside `InstanceProvider` and never request the current user or instance;
- fetch in the browser with `credentials: "omit"`;
- use generic titles and social metadata;
- show "This dashboard is no longer available" for `404`.

Widget menu: *View as table* and *Download PNG*, both from data already in the bundle.

## Embed code

```html
<iframe src="{space}/embed/dashboards/{code}" loading="lazy" referrerpolicy="no-referrer"
        style="width:100%;height:600px;border:0" title="Dashboard"></iframe>
```

`code` is `signing.dumps({"s": share_id, "e": expiry}, salt="plane.dashboard.embed")`.
