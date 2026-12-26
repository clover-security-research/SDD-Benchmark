# Contract: Public API and Pages

Base path `/api/public/dashboards/`. No sign-in; any session cookie is ignored. Refer to R7 and R8 in [research.md](../research.md).

## View

`GET /api/public/dashboards/view/` with exactly one header:

- `X-Dashboard-Link: <link key>`
- `X-Dashboard-Embed: <embed code>`

Query parameters are ignored. Both headers are added to `CORS_ALLOW_HEADERS` for setups where the space app has its own origin.

**200** — this list is exhaustive:

```jsonc
{
  "name": "EMEA Ops", "description": "", "logo_props": {},
  "expires_in": 412, "recheck_in": 30,
  "widgets": [{
    "key": "w0", "type": "bar", "title": "By state",
    "x": 0, "y": 0, "w": 6, "h": 4, "display": {},
    "status": "ok", "computed_at": "…",
    "categories": [{ "key": "c0", "label": "In Progress", "value": 12 }],
    "total": 40, "truncated": false,                       // charts
    "value": 40,                                           // number, external
    "unit": "%", "history": [{ "at": "…", "value": 1 }], "is_stale": false,  // external; number and charts also have a unit of "%" for cycle progress
    "row_count": 120                                       // table: nothing else
  }]
}
```

- Embed codes return only widgets named in the code that still exist.
- `status` is `ok`, `pending` or `empty`. Errors are reported as `empty`.
- A test compares the complete set of keys, at every level, with this list for every widget type.

**404** for every refusal: unknown, altered, expired, turned off, rotated, paused, deleted, disabled, or the gate could not be checked:

```json
{ "error": "This dashboard is not available." }
```

**429** when limited. There is no public route for work items, CSV, filters or configuration.

All responses send `Cache-Control: no-store` and `X-Robots-Tag: noindex, nofollow`.

## Recheck

`GET /api/public/dashboards/status/` with the same headers: 204 while available, otherwise the same 404.

Clients call it every 30 seconds while visible and when the tab becomes visible again. On 404 they remove the data and stop. Without a successful check for 45 seconds they also remove it, and restore it only after a successful view request.

## Unsubscribe

| Request | Result |
|---|---|
| `POST /api/public/dashboards/unsubscribe/lookup/` `{token}` | `{dashboard_name, is_subscribed}`; changes nothing |
| `POST /api/public/dashboards/unsubscribe/` `{token, subscribed: false\|true}` | 204 |

An invalid token gives a neutral 404. Tokens keep working when the digest is edited or paused.

## Pages in `apps/space`

| Route | Content | `Content-Security-Policy` |
|---|---|---|
| `/spaces/dashboards/:linkKey` | Read-only dashboard | `frame-ancestors 'self'` |
| `/spaces/dashboards/embed/:token` | Same, without page chrome | `frame-ancestors *` |
| `/spaces/dashboards/unsubscribe/:token` | Confirmation button | `frame-ancestors 'none'` |

The widget menu has *View as table* (chart figures) and *Download PNG*. Refused pages respond with HTTP 404. Page metadata uses a generic title until the payload is authorized.

Embed code:

```html
<iframe src="https://<space>/spaces/dashboards/embed/<token>" width="100%" height="600" loading="lazy" title="Dashboard"></iframe>
```
