# Contract: Public and token-authenticated pages

**Feature**: `001-report-dashboards` | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) R7–R10

These pages are server-rendered HTML with plugin CSS and no client JavaScript (research R8). They do not boot the Ember app. None of them runs a report. Each reads the stored tile result only.

Common rules:
- Responses set `Cache-Control: private, no-store` for share, manage and embed pages, so stored results are not cached by shared caches.
- Content shown is limited to what a signed-out visitor may see (FR-039). A tile result with `public_safe = false` renders the unavailable message instead of the result (FR-041).
- All display strings are translatable and sentence case.

## Share link page

`GET /data-explorer/share/:token`

Public, no sign-in.

| Condition | Response |
|---|---|
| Token unknown, revoked, expired, or tile unavailable | 200 page: "This link is no longer available." (US6.3). Does not reveal which condition applied. |
| Active and `public_safe` | 200 page: tile title, result, "Refreshed N min ago", **Download CSV** link (FR-028). Increments `view_count` (FR-031). |
| Active but `public_safe = false` | 200 page: unavailable message for this result (FR-041). |

Rearranging, renaming, resizing the tile or an admin editing the report does not change what the link shows (FR-030): the link is bound to the tile id, not to layout state.

`GET /data-explorer/share/:token/csv`
- Same visibility rules. Returns `text/csv` attachment built from the stored payload. Non-public results return 404.

## Embed page

`GET /data-explorer/embed/tiles/:tile_id?scheme=light|dark`

Not token-based (FR-036). Gated by the tile's `embed_enabled` flag.

| Condition | Response |
|---|---|
| `embed_enabled` false, or tile missing | 404 (FR-038 at next load) |
| Enabled, `public_safe`, available | 200 page rendering the tile for the `scheme` (FR-037), with an **Open in Discourse** link to the dashboard for every viewer (FR-037). |
| Enabled, not `public_safe` | 200 page: unavailable message (FR-041). |

Response headers:
- `Content-Security-Policy: frame-ancestors 'self' <each EmbeddableHost host as https://host>`. Built from `EmbeddableHost.cached_frame_ancestor_urls`, applied **regardless of** `embed_any_origin`, so a copied snippet cannot render on an unlisted host (FR-034 to FR-036).
- No `X-Frame-Options` header. The page must not send `DENY`; see research R9 for the middleware check.
- Scheme: `scheme` selects light or dark styles only; any other value falls back to `light`.

The embed snippet returned by the management API (`POST .../tiles/:id/embed`) is an `<iframe>` whose `src` is this URL. It contains no secret.

## Manage subscription page

`GET /data-explorer/subscriptions/manage/:token`
`POST /data-explorer/subscriptions/manage/:token/…` (actions below)

Token-authenticated (FR-025). Works without sign-in. The token identifies one recipient row.

| Condition | Response |
|---|---|
| Token unknown or recipient removed | 200 page: "This subscription link is no longer available." |
| Valid | 200 page: subscription schedule (frequency, local time, timezone), this recipient's format, paused state, and the list of recipients' display addresses (FR-026). |

Actions (each a POST with a per-page CSRF token tied to the token):

| Action | Body | Effect | Logged as |
|---|---|---|---|
| Pause / resume | `paused` | Sets recipient `paused` (FR-026, US5.4). Other recipients unaffected | recipient source (FR-054) |
| Change format | `format` in table, csv, table_and_csv | Sets recipient `format` | recipient source |
| Change time | `time_of_day`, `timezone` | Applies to the whole subscription only if the recipient is its creator or a manager; otherwise refused with a message | recipient source |
| Unsubscribe | none | Removes recipient; deletes subscription when no recipients remain | recipient source |
| Add colleague | `email` | Adds an email-only recipient with `added_via = colleague`. Counts toward the email limit (FR-026). Refused if already on subscription or a current group member (edge case). | recipient source |

Each action returns the page again with a confirmation message. Every delivery's manage link is identical for the same recipient (US5.5, FR-025).

## Delivery content

Delivered by PM (account holders) or email (email-only recipients). Both carry a **Manage this subscription** link to the manage page (FR-024). Content for each recipient includes only tiles that recipient may see (FR-022).

- Table format: tile title, table of rows (charts rendered as tables, per spec assumption).
- CSV: attached, built from the same visible rows.
- Skip-when-empty: if every included tile has zero rows, nothing is sent (FR-023). A dashboard subscription whose tiles are all unavailable to the recipient sends nothing (edge case).
- Unavailable tiles for a recipient are omitted and do not produce an empty message.
- Email-only recipients receive the same content as an email, logged in the email log (FR-053). Account holders receive a PM (FR-020, FR-053).
