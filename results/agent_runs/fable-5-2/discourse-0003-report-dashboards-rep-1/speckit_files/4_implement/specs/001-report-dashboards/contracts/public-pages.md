# Contract: Pages that need no forum account

Share links, embeds, subscription manage pages and colleague confirmations. Server-rendered HTML with no JavaScript (research R12). The secret in the path is the only credential.

## Common rules

- **Token**: 64 lowercase hexadecimal characters in the path. Upper-case input is lower-cased before lookup. Anything of another shape is treated as unknown.
- **Generic page**: every failure below returns the same page: status `404`, a neutral title, the text "This link is no longer available", no tile title, no group or site details beyond the site name, and the same headers. The causes are indistinguishable to the visitor:
  - feature off, or (for share links, embeds, outside recipients) outside sharing off;
  - unknown token;
  - revoked, expired or suspended;
  - the tile's report is hidden, deleted or no longer shared with the dashboard's group;
  - the responsible manager is no longer a report manager;
  - (manage pages of members) the user is no longer an active member of the group.
- **Headers on every response, including the generic page**

  | Header | Value |
  |---|---|
  | `Cache-Control` | `no-store` |
  | `X-Robots-Tag` | `noindex, nofollow` |
  | `Referrer-Policy` | `no-referrer` |
  | `Content-Security-Policy` | `default-src 'none'; img-src <site and CDN origins> data:; style-src 'nonce-…'; form-action 'self'; base-uri 'none'; frame-ancestors …` (see each page) |
  | `X-Content-Type-Options` | `nosniff` |

- **Login-required sites**: these routes do not redirect to login.
- **No report is ever run** by these routes; they read the stored result only.
- **Rate limits** per IP as in research R19; exceeding them returns `429` with the generic layout.
- **Content**: the tile's title, its stored result, its refresh age; nothing else about the dashboard, the group, the report's definition or the forum (FR-034). All values are escaped text. Related-object cards are those an anonymous visitor could see (research R7).

## Share link

| Method and path | Result |
|---|---|
| `GET /data-explorer/s/:token` | The tile page. `frame-ancestors 'none'`. Increments the link's view count. |
| `GET /data-explorer/s/:token.csv` | The same stored result as CSV (`Content-Disposition: attachment; filename="<title-slug>.csv"`). Same checks; not counted as a view. |

Page content, in order: title; the result (table / number / chart with its data table); "Refreshed N min ago" (or "Waiting for first refresh", or "No results"); a "Download CSV" link (hidden while there is no result).

A failed refresh shows the last good result and its real age, never the failure reason.

## Embed

| Method and path | Result |
|---|---|
| `GET /data-explorer/embed/:token` | The tile, sized to its frame. |

- Query parameter `scheme`: `light` or `dark`; any other value or none → default scheme.
- `X-Frame-Options` is removed; `frame-ancestors` lists exactly the origins of the site's embedding hosts. With no host configured the generic page is returned.
- The page reloads itself every 5 minutes (`<meta http-equiv="refresh">`).
- "Open in Discourse" (a link to the group's dashboard, `target="_blank" rel="noopener"`) is included only when the request carries a session of a user who may see the tile.
- No CSV download.

## Subscription manage page

| Method and path | Result |
|---|---|
| `GET /data-explorer/subscriptions/manage/:token` | Shows the page. **Changes nothing** (FR-029). |
| `POST /data-explorer/subscriptions/manage/:token` | Form fields: `intent` = `pause` \| `resume` \| `update` \| `unsubscribe`; for `update`: `format` (`table`\|`csv`\|`table_and_csv`), `time_of_day` (`HH:MM`). CSRF token required. Redirects (`303`) back to the `GET`, which shows a confirmation line. |
| `POST /data-explorer/subscriptions/manage/:token/unsubscribe` | RFC 8058 one-click target (`List-Unsubscribe=One-Click` body). No CSRF token. `200`, empty page. |
| `POST /data-explorer/subscriptions/manage/:token/colleagues` | Form field `email`. Offered and accepted only for an outside recipient added by a manager, on a subscription that allows it. CSRF token required. |

- `frame-ancestors 'none'`.
- The page shows: the subscription's name; its schedule in words (frequency, time, timezone); this recipient's format, delivery time and paused state; the buttons above. It never shows results, other recipients, their number or their addresses.
- After `unsubscribe` the recipient is deleted and the address becomes generic.
- **Add a colleague**: the response is the same sentence ("If the address can receive this subscription, we have sent it a confirmation email") for a new address, an existing recipient and a screened address. Only the outside-address limit produces a different message, stating the limit. The subscription's managers are notified of each new invitation.

## Colleague confirmation

| Method and path | Result |
|---|---|
| `GET /data-explorer/subscriptions/confirm/:token` | Shows the subscription's name and a "Confirm" button. Changes nothing. |
| `POST /data-explorer/subscriptions/confirm/:token` | Confirms the recipient, schedules their first delivery, and redirects to their manage page. CSRF token required. |

Confirmation tokens are single-use and lapse 7 days after the invitation.

## Guarantees to test (SC-007)

- Incrementing, decrementing or otherwise altering a valid token never yields another tile, subscription or recipient.
- No route in this contract accepts a numeric id.
- Responses for "never existed" and "no longer available" are byte-identical apart from the CSP nonce.
