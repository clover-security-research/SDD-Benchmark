# Contract: Public changelog, widget & subscriber API (Space)

Base: `/api/public/workspaces/{slug}/changelog/` · Files: `apps/api/plane/space/urls/changelog.py`, `apps/api/plane/space/views/changelog.py`.

## Shared rules

- **The same 404 everywhere**: a disabled feature, a disabled changelog, an unknown workspace, and an unpublished, scheduled, archived or missing release all return byte-identical `404 {"error": "Not found"}` with the same headers (FR-042, FR-010, US4-4).
- **Anonymous endpoints** (marked 🌐) set `authentication_classes = []` and never read `Cookie` or `Authorization`. Headers: `Cache-Control: public, max-age=0, s-maxage=50, stale-while-revalidate=10`, `ETag`. The response is the same for every reader (FR-045, research R-13).
- **Reader endpoints** (marked 🔒) send `Cache-Control: private, no-store` and `Vary: Cookie, Authorization`.
- HTML fields are sanitized by `sanitize_public_html` (FR-019). Image `src` points only to `/api/public/changelog-assets/{id}/`.

## Page & release

| | Method & path | Response |
|---|---|---|
| 🌐 | `GET /` | `{settings: {title, logo_url, accent_color, back_link_url}, releases: PublicRelease[], next_cursor}`, newest first by `published_at` |
| 🌐 | `GET releases/{release_slug}/` | `PublicRelease`. An alias of a public release → `301` to the current slug. Anything else → generic 404 |
| 🌐 | `GET feed.xml` | RSS 2.0 (`application/rss+xml; charset=utf-8`). With `?format=atom` or `Accept: application/atom+xml` → Atom 1.0. It holds the last 50 published releases, full sanitized HTML in `content:encoded` / `<content type="html">`, `pubDate` = `published_at`. It never lists unpublished releases (FR-043) |
| 🔒 | `GET preview/` | Session required. Workspace Member or Admin → `{releases: PreviewRelease[]}` (draft, in_review, approved, scheduled; each `preview: true`). Anyone else → generic 404 (FR-046) |

`PublicRelease = {id, name, version, version_parts: [maj, min, patch] | null, slug, published_at, intro_html, reaction_count, sections: [{key, name, intro_html, entries: [{key, title, html}]}]}`. The reaction count is per release and never shows who reacted (FR-044).

## Widget (FR-050–FR-056)

The widget key goes in a query param, `?key=pcw_…`. A key that doesn't match the workspace's *current* key → `404` (FR-052).

| | Method & path | Body / headers | Response |
|---|---|---|---|
| 🌐 | `GET widget/entries/?key=` | — | `{entries: WidgetEntry[20], latest_published_at, accent_color}` with public content only |
| 🔒 | `GET widget/identified/entries/?key=` | `Authorization: Bearer <identify JWT>` | `{entries: WidgetEntry[20], unread_count, my_reactions: {entry_key: emoji}}`. Bad token → `401 {"identified": false}`, and the client falls back to 🌐 |
| 🔒 | `POST widget/identified/seen/?key=` | Bearer | `204`. Sets `last_seen_at = now` |
| 🔒 | `POST widget/reactions/?key=` | Bearer optional; `{release_id, entry_key, emoji}` | `200 {count}`. Identified: an upsert that replaces the old reaction. Anonymous: rate-limited by IP (`429`) |
| 🔒 | `POST widget/identified/feedback/?key=` | Bearer required; `{release_id, entry_key, message (≤ 5,000)}` | `201 {"status":"received"}`. Anonymous → `401`. No usable feedback project → `409 {"error":"feedback_unavailable"}`. Rate limit → `429` |

`WidgetEntry = {release_id, release_name, version, release_slug, published_at, entry_key, section_name, title, html, reaction_count}`.

### Identify token (customer backend → widget), FR-053

- JWS compact, header `{"alg":"HS256","typ":"JWT"}`, signed with the workspace **identify secret** (never the widget key).
- Claims: `sub` (required, string), `exp` (required, NumericDate), `iat` (optional), `email` (optional), `name` (optional), `audiences` (optional, string[] ≤ 50).
- Rejected (treated as anonymous) when any of these hold: `alg ≠ HS256` (including `none`, `RS256`, `HS512`), bad signature, missing `sub` or `exp`, `exp < now - 30s`, `exp - iat > 86400`, or `exp - now > 86430`. Unknown audience keys are ignored.

Examples shown in Settings (FR-053):

```js
// Node (jsonwebtoken)
jwt.sign({ sub: user.id, email: user.email, name: user.name, audiences: ["enterprise"] },
         process.env.PLANE_CHANGELOG_IDENTIFY_SECRET, { algorithm: "HS256", expiresIn: "1h" });
```
```python
# Python (PyJWT)
jwt.encode({"sub": user.id, "email": user.email, "name": user.name, "audiences": ["enterprise"],
            "iat": now, "exp": now + 3600}, IDENTIFY_SECRET, algorithm="HS256")
```

## Subscribers (FR-047–FR-049)

| | Method & path | Body | Response |
|---|---|---|---|
| 🔒 | `POST subscribe/` | `{email}` | Always `202 {"status":"check_your_inbox"}`, whether or not the address is already subscribed. Rate limits per address and per IP → still `202`, but no email is sent once the limit is hit |
| 🔒 | `POST subscribe/confirm/` | `{token}` | `200 {"status":"confirmed"}`. Expired (> 48 h), already used or unknown → `400 {"error":"invalid_or_expired"}` |
| 🔒 | `POST unsubscribe/` | `{token}` or the RFC 8058 form `List-Unsubscribe=One-Click` with the token in the path variant `unsubscribe/{token}/` | `200 {"status":"unsubscribed"}`. Repeating it gives the same answer |

## Public changelog image

| | Method & path | Response |
|---|---|---|
| 🌐 | `GET /api/public/changelog-assets/{asset_id}/` | The image bytes are streamed. `Content-Type` = the verified raster type, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'none'; sandbox`, `Cache-Control: public, max-age=31536000, immutable`. 404 unless the asset is referenced by the current snapshot of a public release (FR-036/FR-037) |
