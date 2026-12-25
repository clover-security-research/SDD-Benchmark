# Contract: Sign-in-free endpoints (share, embed, manage, confirm)

**Feature**: `001-report-dashboards` | Related: [data-model.md](../data-model.md), [research.md](../research.md) R11–R13, R15

Server-rendered pages. They work on sites that require sign-in. They never run a report and never render the forum application shell.

## Rules that apply to every endpoint here

- `:token` is 43 URL-safe characters (32 random bytes). Anything else is treated as unknown.
- **One generic response** — status `404`, one shared "not available" page, no detail — for: feature or plugin off, malformed or unknown token, expired, revoked, tile removed, report no longer shared with the group, publisher no longer a report manager, tile needing attention or awaiting approval, embedding off. The body and headers are identical across these cases.
- Rate limits (per IP, and for unknown tokens a stricter per-IP limit): exceeding → `429` with the same page for every cause.
- Headers on every response: `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store`.
- No JavaScript. All result values, titles and names are HTML-escaped text; result cells are never interpreted as markup or links.
- Related-object detail never exceeds what an anonymous visitor may see; on sign-in-required sites cells show raw values.
- `GET` requests never change state other than the share-link view counter.

## Share link

| Method & path | Response |
|---------------|----------|
| `GET /data-explorer/share/:token` | HTML page |
| `GET /data-explorer/share/:token.csv` | CSV download |

HTML page contains only: tile title, the stored result rendered per the tile's visualization (table; number; bar or line chart as inline SVG with an accessible data table), "Refreshed N min ago", a Download CSV link, and a row-count note when rows are cut at 200.

- Valid token, tile has no stored result yet → `200` page with title and a "result not ready yet" notice; CSV → `404` generic.
- A successful HTML view increments the link's view count once. CSV downloads do not count as views.
- CSV: all stored rows, UTF-8 with BOM, header row, formula-leading cells neutralised (R16), `Content-Disposition: attachment; filename="<tile-slug>-<date>.csv"`.
- Additional header: `Content-Security-Policy: frame-ancestors 'none'` (a share page is not an embed).

## Embed

| Method & path | Response |
|---------------|----------|
| `GET /data-explorer/embed/:token?scheme=light|dark` | HTML fragment page for an iframe |

Snippet shown in the Sharing panel:

```html
<iframe src="https://forum.example.com/data-explorer/embed/TOKEN?scheme=light"
        title="TILE TITLE" loading="lazy" referrerpolicy="strict-origin-when-cross-origin"
        style="border:0;width:100%;height:360px"></iframe>
```

- Page contains only: tile title, rendered stored result, "Refreshed N min ago", and — only when the request carries a session of a current member of the group — an "Open in Discourse" link to the dashboard (`target="_top"`, `rel="noopener"`). Result data is identical for every viewer.
- `scheme` other than `light` / `dark` → site default light.
- Headers: `Content-Security-Policy: frame-ancestors https://<host> ...` for each host on the site's allowed-embedding list (never `*`); `X-Frame-Options` removed.
- Refused with the generic response when `Sec-Fetch-Dest` is present and not `iframe`, or when `Referer` is present and its host is not on the allowed list. Absence of both headers is not treated as proof of anything: the token is the authorisation.
- No CSV download from an embed.
- Turning embedding off, or off and on, makes the previous token unknown.

## Manage subscription

| Method & path | Effect |
|---------------|--------|
| `GET /data-explorer/subscriptions/manage/:token` | Shows the page; changes nothing |
| `POST /data-explorer/subscriptions/manage/:token/pause` | Pause this recipient |
| `POST /data-explorer/subscriptions/manage/:token/resume` | Resume this recipient (not available when paused by a manager or by the publisher rule) |
| `POST /data-explorer/subscriptions/manage/:token/preferences` | `format`, `time_of_day` for this recipient only |
| `POST /data-explorer/subscriptions/manage/:token/unsubscribe` | Remove this recipient |
| `POST /data-explorer/subscriptions/manage/:token/colleague` | `email` → request a colleague |

- The page shows: subscription title (dashboard or tile title), frequency, time and timezone, this recipient's format and paused state, and the forms above. It shows **no report data** and **no other recipient's name or address** (including colleagues this recipient added).
- The token identifies exactly one recipient of one subscription. No other identifier is accepted in the path, query or body.
- Every `POST` requires the page's CSRF token and redirects back to the `GET` with a neutral confirmation. After unsubscribe the token is unknown.
- Add a colleague:
  - always answers with the same message ("If this address can be added, it will receive a confirmation message"), whether the address was accepted, invalid, blocked, already a recipient, over the limit, or belongs to an account;
  - is absent from the page and refused (`404` generic) for recipients who were themselves added as a colleague;
  - limited to 3 requests per recipient per day, plus the per-IP limit;
  - sends nothing but one confirmation email; notifies the subscription's managers; writes a group-log entry.
- The page is the same whether the recipient has an account or not; being signed in is neither required nor used.

## Colleague confirmation

| Method & path | Effect |
|---------------|--------|
| `GET /data-explorer/subscriptions/confirm/:token` | Shows subscription title, schedule and a Confirm button; changes nothing |
| `POST /data-explorer/subscriptions/confirm/:token` | Confirms; deliveries start at the next scheduled slot; token becomes unknown |

- Token is single use and expires after 7 days; afterwards → generic response.
- The confirmation email and page contain no report data and no other recipient's identity. The email states who the forum is and that the address was proposed by an existing recipient, without naming them.

## Emails to email-only recipients

- Subject: `[<site title>] <dashboard or tile title> — <date>`.
- Body: per tile, in dashboard order: title, HTML table of the first 100 rows (escaped text), "Refreshed N min ago"; then the Manage this subscription link (`/data-explorer/subscriptions/manage/:token`). Only tiles whose report is shared with the dashboard's group are included.
- CSV, when chosen, is a file attachment (one per tile) written with the safe CSV writer.
- Sent through the site's normal outgoing mail path, so it appears in the email log and honours blocked addresses and bounce processing.
- Nothing is sent when no tile is included, or when Skip when empty is on and every included tile has no rows.
