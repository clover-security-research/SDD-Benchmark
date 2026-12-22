# Contract: Public changelog API (Space, widget, preview)

Base: `/api/public/changelog/{workspace_slug}/` — `apps/api/plane/space/urls/changelog.py`, views in `apps/api/plane/space/views/changelog.py`.

Global rules:

- If the `releases` feature is off for the workspace, or `ChangelogSettings.is_enabled` is false, **every** endpoint returns `404 {"error": "Not found"}` (FR-031, US5-AS8).
- Unknown, archived and unpublished releases return the same `404` as non-existent ones.
- Two endpoint classes, never mixed (research R8):

| Class | Auth read | `Cache-Control` | Server cache |
|---|---|---|---|
| **Public** | none (`authentication_classes = []`; cookies and `Authorization` are ignored) | `public, max-age=60, s-maxage=300, stale-while-revalidate=60`, `ETag` | Redis, key includes `content_version` |
| **Reader** | identify token (`Authorization: Bearer`), anonymous id header, or Plane session (preview) | `private, no-store`, `Vary: Authorization, Cookie` | never |

- Public payloads contain only nodes with empty `audience_ids` from `live` snapshots of `published` releases.

## Public endpoints

### `GET /` — changelog page data

Query: `cursor`, `per_page` (≤ 20, default 10). Throttle `changelog_public` 600/min/IP.

```json
{
  "branding": {"title": "Acme changelog", "logo_url": "…", "accent_color": "#3F76FF",
               "back_link_url": "https://acme.example", "show_reaction_counts": true},
  "feed_urls": {"rss": "/{slug}/changelog/feed.xml", "atom": "/{slug}/changelog/atom.xml"},
  "releases": [
    {"id": "uuid", "name": "Web", "version": "3.8.0", "version_slug": "3.8.0",
     "published_at": "2027-03-22T08:00:00Z", "intro_html": "<p>…</p>",
     "sections": [{"name": "New", "intro_html": "",
                   "entries": [{"id": "uuid", "title": "…", "html": "<p>…</p>",
                                "reactions": {"🎉": 12, "❤️": 3}}]}]}
  ],
  "next_cursor": "…"
}
```

Ordering: `published_at DESC` (newest first). `reactions` omitted when `show_reaction_counts` is false.

### `GET /releases/{version_slug}/` — release page

`200` with one release object as above, `301` with `Location: …/releases/{current_slug}/` if `version_slug` matches a `ReleaseSlugRedirect`, otherwise `404`.

### `GET /feed.xml` and `GET /atom.xml`

`Content-Type: application/rss+xml; charset=utf-8` / `application/atom+xml; charset=utf-8`. See [feed.md](./feed.md).

### `GET /widget/entries/?key=pcw_…` — anonymous widget entries

`404` if the key does not match the workspace's current widget key. Returns the latest 20 public entries flattened for the widget:

```json
{
  "theme": "auto", "feedback_enabled": true,
  "entries": [{"id": "<release_item id>", "release": {"name": "Web", "version": "3.8.0", "version_slug": "3.8.0"},
               "section": "New", "title": "…", "html": "<p>…</p>",
               "published_at": "…", "reactions": {"🎉": 12}}]
}
```

Target: p95 < 150 ms at the edge, ≥ 95 % cache-hit ratio (SC-006).

### `GET /assets/{asset_id}/` — copied images

`302` to a short-lived presigned storage URL (existing storage helper) **only if** the asset is `CHANGELOG_IMAGE` and its snapshot is `live` for a published release in an enabled changelog; else `404`. Response headers: `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'none'; sandbox`, `Cache-Control: public, max-age=300`. The presigned object is stored with the detected image `Content-Type` and `Content-Disposition: inline`.

## Subscription endpoints (public, not cached)

| Method & path | Body | Response | Notes |
|---|---|---|---|
| `POST /subscribe/` | `{email}` | always `202 {"status": "check_your_email"}` | throttles `changelog_subscribe`: 5/h per email hash, 20/h per IP; ≤ 1 confirmation email per address per 10 min |
| `POST /subscribe/confirm/` | `{token}` | `200 {"status": "active"}` or `400 {"code": "TOKEN_INVALID_OR_EXPIRED"}` | 48 h validity |
| `POST /unsubscribe/` | `{token}` or form `List-Unsubscribe=One-Click` with `?token=` | `200 {"status": "unsubscribed"}` (idempotent; also `200` for unknown tokens) | RFC 8058, no login |

## Reader endpoints (never cached)

Identified reader: header `Authorization: Bearer <identify token>` (see [widget-embed.md](./widget-embed.md)). Invalid tokens are **not** errors: the reader is treated as anonymous. Anonymous reader: header `X-Changelog-Anon-Id: <uuid v4>` (browser-generated).

| Method & path | Who | Body | Response |
|---|---|---|---|
| `GET /widget/me/entries/?key=…` | identified | — | same shape as public widget entries, plus entries targeted to the reader's active audiences, `unread_count`, and per-entry `my_reaction`. Target p95 < 400 ms. |
| `POST /widget/me/seen/?key=…` | identified | `{seen_at}` | `204` (updates `ChangelogReaderState`) |
| `PUT /widget/entries/{entry_id}/reaction/?key=…` | identified or anonymous | `{emoji}` (allowlist) | `200 {"emoji": "🎉"}`; replaces previous; throttles: 60/h per reader key, 120/h per IP; `404` if the entry is not visible to this reader |
| `DELETE /widget/entries/{entry_id}/reaction/?key=…` | identified or anonymous | — | `204` |
| `POST /widget/entries/{entry_id}/feedback/?key=…` | identified only | `{message}` (1–5,000 chars, plain text) | `201 {"status": "received"}`; anonymous → `401 {"code": "SIGN_IN_REQUIRED"}`; `404` if feedback disabled or entry not visible; throttles 10/h per reader, 200/h per workspace |

## Preview endpoints (Plane session; never cached)

Auth: Plane session cookie (`BaseSessionAuthentication`), CORS credentials allowed only from the Space origin. Caller must be a workspace Member/Admin (Guests and other workspaces → `200 {"releases": []}` so the client simply shows nothing).

| Method & path | Response |
|---|---|
| `GET /preview/` | `{"releases": [<release payload rendered from current content, with "preview": true and "status">]}` for `draft`, `in_review`, `approved`, `scheduled` releases the caller can open in Plane (FR-037) |
| `GET /preview/releases/{version_slug}/` | single preview release or `404` |
| `GET /preview/widget/?key=…` | preview entries for the widget panel |

Preview payloads are rendered with the same sanitizer as snapshots but images point to authenticated in-app asset URLs, never to `/assets/` public URLs. They are not included in feed, email or public endpoints.
