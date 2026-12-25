# Contract: Public API, public page and embed (no sign-in)

Base: `/api/public/` (Django app `plane.space`). URL patterns go in `apps/api/plane/space/urls/dashboard.py`. Pages are served by `apps/space`.

This is the **complete** list of requests a visitor can make about dashboards. Anything else is `404`.

## Rules for every endpoint here

- No authentication is read: `authentication_classes = []`, `permission_classes = [AllowAny]`. Session cookies are ignored and never set.
- Only `GET` (and `POST` for unsubscribe). Query parameters and request bodies do not influence what is computed.
- **Availability gate** on every request: dashboard exists; public access on; instance and workspace allow public dashboards; workspace feature switch on; owner is an active workspace admin or member. A change in any of these takes effect within 1 minute (gate result cached for at most 30 seconds and invalidated on change).
- Unavailable, unknown, rotated, expired, malformed: identical `404 {"error": "This dashboard is not available."}`. No distinction is made between reasons.
- Response headers: `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`.
- Rate limits: 60/minute per client address and 600/minute per dashboard → `429`.

## `GET /api/public/dashboards/anchor/{anchor}/`

Returns the whole public dashboard.

## `GET /api/public/dashboards/embed/`

Header `X-Dashboard-Embed: <embed code>`. Same response as above. The code is valid only when its signature verifies, it is less than 365 days old, it names this dashboard, and it was issued under the dashboard's current public generation.

## Response shape (both endpoints)

```json
{
  "name": "EMEA Ops",
  "logo_props": {},
  "layout": [{ "widget_id": "…", "x": 0, "y": 0, "w": 6, "h": 4 }],
  "generated_at": "2027-01-11T08:00:00Z",
  "widgets": [
    { "id": "…", "type": "bar", "title": "By state", "unit": null,
      "series": [{ "label": "In Progress", "value": 12 }] },
    { "id": "…", "type": "number", "title": "Overdue", "unit": null, "value": 7 },
    { "id": "…", "type": "table", "title": "Oldest open", "row_count": 10 },
    { "id": "…", "type": "external", "title": "On-time delivery", "unit": "%",
      "value": 96.2, "trend": [{ "t": "…", "v": 95.8 }], "is_stale": false }
  ]
}
```

**Allowed content**: dashboard name and icon; layout; per widget its id, type, title, unit, display options (palette, donut); aggregated numbers; series labels (state, state group, priority, label, cycle and module names, date buckets, assignee **display names**); table row counts; external value, trend and a boolean stale flag.

**Never present** in any response, header or page source: work-item ids, titles, descriptions or comments; table rows; CSV; email addresses, avatars or user ids; project ids, names or counts; widget filters, measures' configuration or saved filters; external address, header name or value; error status or response excerpts; the embed code or anchor of any other dashboard.

Values are computed with the dashboard owner's current access and the dashboard's saved filters. Only widgets currently on the dashboard appear.

## Pages (`apps/space`)

| Route | Framing | Behaviour |
|---|---|---|
| `/dashboards/{anchor}` | `X-Frame-Options: SAMEORIGIN` (as existing pages) | Read-only dashboard. Widget menu: *View as table* (aggregated series) and *Download PNG* only |
| `/dashboards/embed#<embed code>` | no `X-Frame-Options`; `Content-Security-Policy: frame-ancestors *` | Same read-only rendering. The code is read from the URL fragment, never placed in a path or query string, and sent only in the `X-Dashboard-Embed` header. No credentialed requests are made |

Both show a neutral "This dashboard is not available" state on `404` and re-request the payload every 5 minutes.

Embed snippet handed to owners/editors:

```html
<iframe src="{SPACE_BASE_URL}/dashboards/embed#{code}" width="100%" height="600"
        frameborder="0" referrerpolicy="no-referrer" sandbox="allow-scripts allow-same-origin allow-downloads"></iframe>
```

## Digest unsubscribe

| Method & path | Request | Response |
|---|---|---|
| `POST /api/public/dashboards/digests/unsubscribe/` | body `{"token": "…"}` | Always `200 {"message": "You will no longer receive this digest."}` for valid, repeated, expired-digest and invalid tokens alike |

The email link opens `/dashboards/unsubscribe#<token>` in `apps/space`, which shows a confirmation button that performs the POST (so link scanners do not unsubscribe people). Emails also carry `List-Unsubscribe` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click` pointing at the same endpoint. Rate limit: 30/minute per client address.

## Existing public endpoints

Existing `/api/public/anchor/{anchor}/…` project endpoints must treat an anchor that belongs to a dashboard as not found, and the dashboard endpoints must treat a project anchor as not found.
