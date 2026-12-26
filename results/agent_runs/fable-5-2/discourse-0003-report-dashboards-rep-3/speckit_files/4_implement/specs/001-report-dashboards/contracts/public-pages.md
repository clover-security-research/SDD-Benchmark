# Contract: Public pages

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md) (R6, R7, R8, R13)

Pages reachable without signing in. They are server-rendered HTML without JavaScript, outside the forum application, and work the same on login-required sites.

## Rules common to every page

- **Credential**: the `:code` path segment — 256 random bits, URL-safe base64. No numeric id appears in any public address.
- **Authorization never uses the session**, the `Referer` header or any other request header.
- **Never runs a report** (FR-020).
- **Response headers**: `Cache-Control: no-store`, `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`.
- **Rate limits per IP address**: 30 GET requests per minute across these pages, 10 POST requests per minute; exceeded → `429`. Valid and invalid codes count the same.
- **The neutral page**: every failure — unknown code, malformed code, expired, revoked, suspended, tile deleted or unavailable, creator no longer a manager, feature off — returns the **same** status (`404`), body and headers. The share and embed neutral page says "not available"; the manage and confirm neutral page says "not found". Nothing in the response distinguishes the causes.
- **Output**: every value from a result, a tile title or an import file is HTML-escaped. Columns the forum would render as HTML are shown as text. Link-typed columns become links only for `http` and `https` addresses, with `rel="noopener nofollow ugc"`.
- **Detail cards**: only for content an anonymous visitor could see on this site; none at all on login-required sites. Otherwise the plain value.

---

## Share link

### `GET /reports/share/:code`

`200` when the link is active and the tile's stored result may be shown to an outside viewer. The page contains only:

- the tile's title;
- the stored result as a table (first 100 rows), a number, or a static chart, according to the tile's visualization;
- "Refreshed N min ago";
- a **Download CSV** link.

It does not contain the report's name, SQL or parameters, the group, the dashboard, other tiles, or who created the link. A successful view increments the link's view count and last-viewed time.

A tile whose last refresh failed shows its last good result (if under 24 hours old) with its true refresh time and no error text; otherwise the neutral page.

### `GET /reports/share/:code.csv`

Same conditions. `200`, `text/csv`, `Content-Disposition: attachment; filename="<tile-title-slug>-<date>.csv"`: the whole stored result. Does not count as a view.

---

## Embedded tile

### `GET /reports/embed/:code`

Query parameter `scheme` = `light` | `dark` (anything else ignored).

`200` when embedding is on for the tile, not suspended, the stored result may be shown to an outside viewer, and the site lists at least one embedding host. Same content as the share page **without** Download CSV.

Additional headers:

- `X-Frame-Options` removed;
- `Content-Security-Policy: frame-ancestors <the site's embedding hosts>` — set by this endpoint from the Embedding host list, whatever the site-wide framing settings are. Browsers therefore refuse to display the tile inside a page of any other host (FR-047).

"Open in Discourse" (a link to the group's dashboard, opening in a new tab) is rendered only when the request carries a forum session belonging to a current member of the group. No other part of the response depends on the session.

The snippet given to managers:

```html
<iframe src="https://<site>/reports/embed/<code>?scheme=light"
        title="<tile title>" loading="lazy" referrerpolicy="no-referrer"
        width="100%" height="360" style="border:0"></iframe>
```

The host restriction controls where a browser will display the tile. It does not make the address private: anyone who has the address can request it directly. The acknowledgement shown to managers says this.

---

## Manage a subscription

### `GET /reports/subscriptions/manage/:code`

`200` when the code belongs to a confirmed recipient of an existing subscription whose account (if any) is still a member of the group. **Changes nothing** (FR-034). The page shows:

- the subscription's title (tile or dashboard title) and schedule;
- this recipient's format, delivery time and paused state;
- forms for the actions below.

It shows no result data, no other recipient, no address other than the recipient's own, and no manager controls — even if the visitor is signed in as a manager.

### Actions

Each is a `POST` from a form on the manage page, carries the page's CSRF token, and answers `303` back to the manage page with a confirmation message (or to the neutral page after unsubscribe).

| Path | Fields | Effect |
|---|---|---|
| `POST /reports/subscriptions/manage/:code/pause` | — | Pauses this recipient |
| `POST /reports/subscriptions/manage/:code/resume` | — | Resumes; also clears a bounce pause |
| `POST /reports/subscriptions/manage/:code/settings` | `format`, `time` (`HH:MM`) | Changes this recipient's format and own delivery time only |
| `POST /reports/subscriptions/manage/:code/unsubscribe` | — | Removes the recipient; the code stops working |
| `POST /reports/subscriptions/manage/:code/colleagues` | `email` | Invites one colleague (see below) |

Invalid input re-renders the page with `422` and a message.

**Add a colleague**

- Available only on subscriptions with external recipients enabled (team subscriptions) and at least one tile eligible for outside delivery.
- Limits: the subscription's external-recipient limit (pending invitations count) and 3 invitations per manage link per day.
- Result message: "If the address can receive this subscription, we've sent a confirmation email." — identical for a new address, an address already on the subscription, a blocked address and an address with a forum account. The only distinct message is "This subscription has reached its limit for outside recipients."
- The invitation email contains the site title, the subscription title, and the confirmation link — no report data, and not the inviter's address.
- The addition is listed for the group's managers with who added it, and recorded in the group's activity log.

---

## Confirm a colleague invitation

### `GET /reports/subscriptions/confirm/:code`

`200` with the subscription title, the schedule and a **Confirm** button while the invitation is pending and under 7 days old. Changes nothing.

### `POST /reports/subscriptions/confirm/:code`

Confirms the recipient, schedules their first delivery, invalidates the confirmation code and redirects (`303`) to the recipient's own manage page.

---

## Addresses in outgoing mail

- Every delivery ends with the recipient's manage address, identical in every delivery (FR-032).
- External emails also carry it in a `List-Unsubscribe` header. Because the address only displays a page, automated fetching by mail-security services changes nothing.
