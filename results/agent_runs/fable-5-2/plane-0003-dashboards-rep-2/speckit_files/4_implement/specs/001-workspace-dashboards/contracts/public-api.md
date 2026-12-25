# Contract: Public API and public pages

Served by `apps/api/plane/space` under `/api/public/…` and rendered by `apps/space`. These are the only parts of the feature reachable without signing in.

## Rules that apply to every endpoint

1. `permission_classes = [AllowAny]` and **no** session authentication: a signed-in visitor receives exactly what a signed-out one does.
2. No request parameter changes which data is returned. Query strings and bodies other than those listed are ignored. Widget ids are never taken from the request for the public page; for embeds they come only from inside the signed code.
3. Before anything is returned the **public state** is checked: the link exists with type `dashboard` and is enabled; dashboards are enabled for the workspace; the workspace allows public dashboards; the instance allows public dashboards; the owner is an active workspace admin or member. The answer may be cached for at most 30 seconds and is cleared on every change.
4. Any failure of rule 3, an unknown link, or a code whose signature does not verify returns the same response: `404 {"code": "unavailable"}`. The response does not say which condition failed.
5. Data is the dashboard as its owner sees it with the saved filters (owner's scope, research.md §4).
6. Throttled per client address (`dashboard_public`, 60/minute; unsubscribe 10/minute) → `429`.
7. Existing project endpoints under `/api/public/anchor/<anchor>/…` answer `404` for a dashboard link, and the endpoints below answer `404` for a project link.

## `GET /api/public/dashboards/<anchor>/`

Public page payload.

```json
{
  "name": "Ops overview",
  "logo_props": {},
  "widgets": [
    {
      "id": "…", "type": "bar", "title": "Open by state",
      "layout": {"x": 0, "y": 0, "w": 6, "h": 4},
      "display": {"palette": "modern", "legend": true},
      "state": "ok",
      "series": [{"label": "In progress", "value": 12}],
      "totals": {"value": 31},
      "computed_at": "2027-01-04T08:00:00Z"
    },
    {"id": "…", "type": "table", "title": "Overdue", "layout": {}, "state": "ok", "row_count": 17},
    {"id": "…", "type": "external", "title": "Uptime", "layout": {}, "state": "ok",
     "value": 99.95, "unit": "%", "history": [99.9, 99.95], "is_stale": false}
  ]
}
```

**Allow-list**: the fields shown above are the complete set. The payload never contains work-item titles, descriptions, comments or rows; email addresses; project ids, identifiers or names; widget or dashboard filter definitions; measure/group-by configuration beyond the labels already in `series`; external addresses, header names or values, value paths, failure details; owner, editors, viewers; digests or recipients. Series labels for people are display names; a display name that looks like an email address is replaced by a generic label.

`state` ∈ `ok`, `no_data`, `disabled` (external widgets switched off for the instance), with `is_stale: true` meaning "may be out of date" and nothing more.

## `GET /api/public/dashboard-embeds/<token>/`

Same payload restricted to the widgets named in the code, plus `"theme"`.

| Condition | Response |
|---|---|
| Signature valid, age ≤ 365 days, code's link is the dashboard's current enabled link, rule 3 passes | `200` payload |
| Signature valid, link current, age > 365 days | `410 {"code": "expired"}` |
| Anything else (forged, altered, rotated, turned off, deleted, paused, disabled) | `404 {"code": "unavailable"}` |

Widget ids in the code that are no longer on the dashboard are skipped.

## `POST /api/public/dashboard-digests/unsubscribe/`

Body `{"token": "<from email link>"}`.

- Marks exactly the one recipient of the one digest the token belongs to as unsubscribed. Idempotent.
- Always answers `200 {"status": "ok"}` for a well-formed token, whether or not it matched, so tokens cannot be probed.
- `GET` on the page route performs no change; the page shows a confirm button that issues the `POST`. Digest emails also carry `List-Unsubscribe` / `List-Unsubscribe-Post` headers pointing at this endpoint.
- Works even when dashboards are disabled for the workspace (a person must always be able to opt out).

## Pages in `apps/space`

| Route | Purpose | Framing headers |
|---|---|---|
| `/spaces/dashboards/:anchor` | Public page: read-only widgets in the same frame as the app; widget menu has only *View as table* (series/totals already delivered) and *Download PNG* (made in the browser) | `X-Frame-Options: SAMEORIGIN` (unchanged default) |
| `/spaces/dashboards/embed/:token` | Embed view of the widgets in the code | No `X-Frame-Options`; `Content-Security-Policy: frame-ancestors *`. This is the only route displayable inside other sites |
| `/spaces/dashboard-digests/unsubscribe/:token` | Confirmation page | `X-Frame-Options: DENY` |

Unavailable → neutral "This dashboard is no longer available" message; expired → "This embed has expired". Neither page offers filters, drill-in, editing or work-item downloads, and no API route exists that would provide them. Pages refresh their data at most every 5 minutes.

## Digest email (outbound contract)

- From: instance sending address; display name = workspace digest sender name (or the instance default).
- Same subject, body, images and attachments for every recipient of a send; only the `To` address and the unsubscribe link differ.
- Body: dashboard name, one image per widget, key numbers as text, a note when attachments were omitted for size or the report is narrowed.
- Attachments: one CSV per table widget with spreadsheet-safe cells.
- All user-entered text is escaped.
