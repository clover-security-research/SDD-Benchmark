# Contract: Public Pages

Pages that work without an account, including when `login_required` is on. Server-rendered, no JavaScript.

| Method and path | Purpose |
|---|---|
| GET `/pub/reports/tile?token=` | Share page |
| GET `/pub/reports/tile.csv?token=` | CSV download |
| GET `/pub/reports/embed?token=&scheme=` | Embedded tile |
| GET `/pub/reports/delivery?token=` | Manage page |
| POST `/pub/reports/delivery` | Change a delivery; `token` in the body |

## Rules for all of them

- **One failure response**: unknown, malformed, expired, revoked, withdrawn, wrong type of token, feature off, or an embed opened directly. All return **404** with the same body and headers for that path.
- **Rate limited**: 429, decided before the token is looked up. Limits are in [research R19](../research.md#r19-rate-limits-on-public-pages).
- **Never cached** and never counted by page-view tracking.
- Links on the page use `rel="noreferrer noopener"`.

| Header | Share and manage | Embed |
|---|---|---|
| `Content-Security-Policy` | `default-src 'none'`, own styles, images and fonts, `form-action 'self'`, `frame-ancestors 'none'` | same, with `form-action 'none'` and `frame-ancestors` listing only the embedding hosts, or `'none'` |
| `X-Frame-Options` | `DENY` | removed |
| `Referrer-Policy` | `no-referrer` | `no-referrer` |
| `X-Robots-Tag` | `noindex, nofollow` | `noindex, nofollow` |
| `Cache-Control` | `no-store, private` | `no-store, private` |

`embed_any_origin`, `allow_embedding_site_in_an_iframe` and `content_security_policy_frame_ancestors` have no effect here.

## Share page

Shows the tile title, result, "Refreshed N min ago" and **Download CSV**. Nothing about the group, dashboard, report name, parameters or creator.

- Each page view adds one to the link's count. CSV downloads do not.
- Before the first result: "Preparing first result". After a failed refresh: the last result with a neutral notice and no error detail.

## Embed

- `scheme=dark` or `scheme=light` picks the theme's scheme. Anything else follows the browser's preference.
- Refused if `Sec-Fetch-Dest` is present and is not `iframe` or `frame`.
- **Open in Discourse** appears only if the request carries a session for someone who can open the dashboard. With the default `same_site_cookies: Lax`, that means intranets on the same site as the forum.

Snippet:

```html
<iframe src="https://forum.example.com/pub/reports/embed?token=…" title="Community health"
        width="100%" height="400" loading="lazy" referrerpolicy="no-referrer"></iframe>
```

## Manage page

**GET** changes nothing, however often it is opened. It shows the schedule, format, time and paused state for this recipient only. No results, and no other addresses.

**POST** fields: `token`, `operation`, and:

| `operation` | Fields | Notes |
|---|---|---|
| `pause`, `resume` | | |
| `update` | `format`, `local_time`, `timezone` | this recipient only |
| `unsubscribe` | | final for the recipient |
| `add_colleague` | `email` | only when offered, see below |

Success: 303 back to the page. Invalid input: 422 with the form and a message. An `operation` that is not offered: 422 with no change.

- **Add a colleague** is offered only under the rules in [data-model.md](../data-model.md#subscriptionrecipient-data_explorer_subscription_recipients). At the limit, the page explains the limit. Every other refusal says only "This address can't be added", whatever the reason.
- **Lost access**: the page shows "You no longer receive this report" and **Unsubscribe**. No schedule, and no tile or dashboard title.
- **Unsubscribed**: a confirmation with no further actions.
- **Removed by a manager**: the 404 response.
