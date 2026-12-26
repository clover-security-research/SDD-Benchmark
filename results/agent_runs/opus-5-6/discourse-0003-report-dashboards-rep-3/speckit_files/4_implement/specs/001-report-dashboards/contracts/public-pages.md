# Contract: Pages without sign-in

Base: `/report-dashboards`. Rendered on the server, no scripts. Available on sign-in-only forums. 404 when either setting is off.

| Method and path | Token | Purpose |
|---|---|---|
| `GET /shared?token=` | share | Title, latest result, age, Download CSV |
| `GET /shared.csv?token=` | share | All stored rows |
| `GET /embed?token=&scheme=` | embed | The tile, for an iframe |
| `GET /delivery?token=` | manage | Manage page. Changes nothing |
| `POST /delivery` | manage | `token`, `operation`: `pause`, `resume`, `update`, `unsubscribe` |
| `POST /delivery/colleagues` | manage | `token`, `email` |
| `GET /confirm?token=` | invite | Shows a Confirm button. Changes nothing |
| `POST /confirm` | invite | Confirms |
| `GET /deliveries/:recipient_id/open` | none; requires sign-in as that recipient | Redirects to their manage page. Anyone else: 404 |

## Headers on every response, including errors

```text
Cache-Control: no-store
X-Robots-Tag: noindex, nofollow
Referrer-Policy: no-referrer
Content-Security-Policy: default-src 'none'; style-src 'self' <asset host>; form-action 'self'; base-uri 'none'; frame-ancestors 'none'
```

For `/embed`, `frame-ancestors` lists each embeddable host with `http://` and `https://`, or `'none'` if there are none, and `X-Frame-Options` is absent. No response sets a cookie.

## Rules

1. **One failure.** Unknown, malformed, expired, revoked, ended or withdrawn tokens give the same 404 status and body on `GET`, `POST` and `.csv`. Nothing says which it was. The confirm page behaves the same for lapsed invitations.
2. **`GET` and `HEAD` are safe**, apart from the share link's view counter.
3. **Anonymous access only.** Related objects are resolved as for a signed-out visitor, whoever is signed in.
4. **Contents.** Share and embed pages do not name the group, dashboard, report, creator or other tiles. The manage page shows the title of the subscribed tile or dashboard, and the schedule, format and status. It shows no results, group name or other recipients. The title is left out if the recipient may no longer see that tile.
5. **States.** A tile that needs attention or awaits its first refresh shows only that status. A failed refresh shows the last result, its true age and "Could not be refreshed", never an error message.
6. **Limits** per IP and minute: 60 `GET`, 20 `POST`, 20 CSV. Colleagues: 5 per recipient and day, and 10 per IP and day. Over the limit gives 429.
7. **Embed** additionally requires a `Referer` that matches a listed host and its path limits. A request that fails gets the same neutral page as an unknown code.

## Manage form

`update` accepts `delivery_format`, `delivery_time` (`HH:MM`) and `timezone`. Frequency and day are read-only. After a change, `303` back to the manage page.

"Add a colleague" appears only when [the data model](../data-model.md) allows it. The response is the same whether or not the address belongs to an account. An address already on the subscription is reported as "already invited or receiving this" only if this recipient added it; otherwise the page gives the normal response and no second message is sent.

## Embed snippet

```html
<iframe src="https://forum.example/report-dashboards/embed?token=…"
        title="Community health" width="100%" height="400" style="border:0"
        loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>
```

Add `&scheme=dark` or `&scheme=light` to choose the scheme; without it, the visitor's preference applies. The title attribute is HTML-escaped.
