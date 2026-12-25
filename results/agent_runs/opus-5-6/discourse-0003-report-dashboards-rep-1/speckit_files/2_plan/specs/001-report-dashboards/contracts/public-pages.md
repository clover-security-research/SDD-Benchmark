# Contract: Public pages

Server-rendered HTML with no JavaScript. They work signed out, including on sites that require login.

| Method and path | Purpose |
|---|---|
| `GET /report-shares/:token` | Share page |
| `GET /report-shares/:token/result.csv` | CSV download |
| `GET /report-embeds/:token` | Embedded tile |
| `GET /report-subscriptions/:token` | Manage page |
| `POST /report-subscriptions/:token/confirm` | Colleague accepts the invitation |
| `POST /report-subscriptions/:token/pause`, `/resume`, `/unsubscribe` | Act on this recipient |
| `POST /report-subscriptions/:token/preferences` | `format`, `time`, `timezone` |
| `POST /report-subscriptions/:token/colleagues` | `email` |

`:token` is 64 lowercase hex characters; upper case is accepted. Unknown query parameters are ignored.

## Every response

```text
Cache-Control: no-store, private
X-Robots-Tag: noindex, nofollow
Referrer-Policy: same-origin
Discourse-No-Onebox: 1
Content-Security-Policy: default-src 'none'; style-src 'self' <cdn>; img-src 'self' <cdn>; font-src 'self' <cdn>; base-uri 'none'; form-action 'self'; frame-ancestors …
```

`frame-ancestors` is `'none'` for share and manage pages and the listed embedding hosts for embeds. The layout loads only the site's own stylesheets, and no theme HTML, plugin HTML or pageview script.

**Unavailable**: a malformed, unknown, expired, revoked, removed or no longer permitted token gives `404` with one fixed page per route family. Status, body and headers do not depend on the cause.

**Rate limits** per IP and minute: 60 for share and embed pages, 20 for CSV, 30 for manage pages, 10 for manage actions. Exceeding them gives `429`. Embeds from one office share an address, so the embed limit is also counted per token (600 per minute) and applies only when both are exceeded.

## Share page

Shows the tile title, result, "Refreshed N min ago" (or "Not refreshed yet") and **Download CSV**. After a failed refresh it shows the last result and "couldn't refresh". Tables show up to 100 rows and say when the CSV has more.

It never shows the report name, SQL, parameter values, group, creator, expiry, other tiles or error details.

## Embed

- Shown only when `embed_works?` holds and the referring page is on a listed host; see [research R16](../research.md#r16-embeds).
- `?scheme=dark` or `?scheme=light`; other values use the browser's preference.
- **Open in Discourse** appears, in a new tab, when the request carries a session of a current group member. The content is the same for everybody.
- Every refusal shows: "This tile can't be shown here. The page may not be allowed to display it, or the browser may be hiding the page's address." The status is `404`.

Snippet:

```html
<iframe src="https://forum.example/report-embeds/<identifier>?scheme=light" title="Report tile" width="100%" height="360" referrerpolicy="no-referrer-when-downgrade" style="border:0"></iframe>
```

The title is generic so that the snippet itself reveals nothing.

## Manage page

| Recipient | `GET` shows | Actions |
|---|---|---|
| `invited`, not expired | That a recipient of this report suggested them, schedule, title if eligible | Confirm, unsubscribe |
| `active` or `paused`, eligible | Title, schedule, own format and time | All |
| Not eligible | "You currently have no access to this report" | Unsubscribe only |
| `unsubscribed` | "You are unsubscribed" | None |

- `GET` changes nothing. `POST` needs the CSRF token from the form and redirects back to the page.
- **Add a colleague** is offered only for team subscriptions, to recipients who are active or paused.
- Reply to adding a colleague:
  - Badly formed address, or limit reached: an error saying so.
  - Any other address: "If this address can be added, we've asked them to confirm." An address that is already a recipient, was removed, or unsubscribed is refused without saying so, because that would reveal other recipients.
- Invitation limits: 3 per recipient per day, 10 per subscription per day, and 1 per address per day across the site.
- Results and other recipients' names or addresses are never shown, including the address of the person who made an invitation (FR-030). Managers see who added each address.
