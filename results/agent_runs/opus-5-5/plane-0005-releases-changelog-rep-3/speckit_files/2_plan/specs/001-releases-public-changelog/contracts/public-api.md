# Contract: Public changelog API, feed and Space pages

These endpoints are served under `/api/public/` (the `plane/space` URLconf) and need no authentication.

## Rules that apply to every endpoint here

- **Not found**: a disabled changelog, a disabled instance feature, an unknown workspace, or an unpublished or archived release all return the same `404 {"error":"Not found"}` (FR-029, US4-8).
- **Caching**: responses marked *Public-cacheable* send
  `Cache-Control: public, max-age=30, s-maxage=60` and `ETag: "<generation>-<hash>"`, with no `Set-Cookie` and no `Vary: Cookie`. Responses marked *Personal* send `Cache-Control: private, no-store` and `Vary: Cookie, Authorization, X-Plane-Changelog-Reader` (FR-031, FR-032).
- **Session-free**: the server never reads the session cookie on public-cacheable endpoints.
- **Sanitized HTML**: all HTML fields are sanitized snapshot HTML (FR-016).

## JSON endpoints

| Method & path | Cache | Request | Response |
|---|---|---|---|
| `GET changelog/{slug}/` | Public | `?page=1` (20 per page) | `{changelog: {title, logo_url, accent_color, back_link_url, feed_urls}, releases: PublicRelease[], next_page}`. Published only, newest `published_at` first, audience-targeted nodes removed. |
| `GET changelog/{slug}/releases/{version_slug}/` | Public | — | `PublicRelease`; an old slug returns `200 {"redirect_to": "<current slug>"}`, which Space turns into a 301 |
| `GET changelog/{slug}/assets/{image_id}/` | Public (60 s) | — | `302` to a presigned URL (≤ 5 min) with `ResponseContentType` set to the detected type. Headers: `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'none'; sandbox`. 404 unless the owning release is published and visible. |
| `GET changelog/{slug}/preview/` | Personal | session cookie of an active workspace Member/Admin | `{releases: PreviewRelease[]}` (draft, in review, approved and scheduled releases rendered live, each with `preview: true`). Anyone else gets `200 {releases: []}`, not 401, so no information leaks. |
| `POST changelog/{slug}/reactions/` | Personal | header `X-Plane-Changelog-Reader: <uuid>`; `{release_slug, entry_key, emoji}` | `200 {counts}`; throttled |
| `POST changelog/{slug}/subscribe/` | Personal | `{email}` | always `202 {"status":"check_email"}` (FR-030); throttled per IP and per email |
| `POST changelog/{slug}/subscribe/confirm/` | Personal | `{token}` | `200 {"status":"confirmed"}`; an expired (> 48 h) or invalid token returns `400 {"code":"TOKEN_INVALID"}` |
| `POST changelog/{slug}/unsubscribe/` | Personal | `?t=<token>` or form body `List-Unsubscribe=One-Click` | `200` (idempotent; an unknown token also returns 200) |

### `PublicRelease`

```json
{
  "name": "Web",
  "version": "3.8.0",
  "version_badge": "3.8.0",
  "slug": "3.8.0",
  "published_at": "2027-03-22T08:00:00Z",
  "url": "https://plane.example.com/spaces/acme/changelog/3.8.0",
  "sections": [
    {"name": "New", "intro_html": "<p>…</p>",
     "items": [{"id": "<release_item_id>", "note_html": "<p>…</p>", "reactions": {"🎉": 4}}]}
  ],
  "reactions": {"👍": 12}
}
```

- **Excluded**: no audience ids, work-item identifiers or internal ids are exposed, apart from opaque `release_item` ids, which serve as reaction keys.

## Feeds

| Path | Format | Cache |
|---|---|---|
| `GET /api/public/changelog/{slug}/feed.rss` | RSS 2.0 (`application/rss+xml`), built with `django.contrib.syndication` `Rss201rev2Feed` | Public |
| `GET /api/public/changelog/{slug}/feed.atom` | Atom 1.0 (`application/atom+xml`), `Atom1Feed` | Public |

- **Feed contents**: at most 50 items, ordered by `published_at` descending, and only published releases, never scheduled ones (FR-028).
- **Each feed item**:
  - `title`: `"{name} {version}"`
  - `link` and `guid`: the release page URL (guid uses `isPermaLink=false` plus the release UUID, so renames do not duplicate entries)
  - `pubDate`/`updated`: `published_at`
  - `description`/`content`: the full public notes HTML

## Space pages (`apps/space`, under `SPACE_BASE_PATH`)

| Route | Loader (server, anonymous) | Headers | Notes |
|---|---|---|---|
| `/:workspaceSlug/changelog` | `GET changelog/{slug}/?page` | public cache; overrides robots so the page is indexable | client effect: when `/api/users/me/` succeeds, calls `preview/` and merges releases with a "Preview" ribbon (FR-033) |
| `/:workspaceSlug/changelog/:versionSlug` | `GET changelog/{slug}/releases/{versionSlug}/` | same | 301 on `redirect_to`; 404 page identical for every not-found reason |
| `/:workspaceSlug/changelog/subscribe/confirm?token=` | — | `no-store` | POSTs confirm on load |
| `/:workspaceSlug/changelog/unsubscribe?t=` | — | `no-store` | POSTs unsubscribe on load; shows a "You're unsubscribed" message |

- **Page head**: each page includes `<link rel="alternate" type="application/rss+xml">` and an Atom equivalent.
