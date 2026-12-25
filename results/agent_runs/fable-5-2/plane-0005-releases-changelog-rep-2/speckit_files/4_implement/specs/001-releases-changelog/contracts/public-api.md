# Contract: Public changelog API, pages and feed

Base: `/api/public/workspaces/{slug}/changelog/` · Format: JSON unless stated.

## Rules that hold for every endpoint in this file

1. **One "not found".** When the feature is off, the workspace does not exist, the changelog is off, the release does not exist, is not published, is archived, or has no public content, the response is `404 {"error": "Not found"}` — same status, body and headers in every case.
2. **Public endpoints ignore who is asking.** They declare no authentication, do not read cookies, and ignore any token. Their payload is built only from the public part of published snapshots. They may be cached and shared: `Cache-Control: public, max-age=30`.
3. **Personalised endpoints are never cached.** They send `Cache-Control: private, no-store` and are never read from or written to the server-side cache.
4. **All text is safe to insert.** `*_html` fields are sanitised fragments; every other string is plain text that the client must escape (the Space app and widget do).
5. **Throttled.** Per client address on every endpoint; additional limits are listed where they apply. Over the limit → `429`.

## Public, shareable

| Method & path | Returns |
|---|---|
| `GET /` | Changelog settings for display and the published releases, newest first. Query: `cursor`. Page size 20. |
| `GET /releases/{version_slug}/` | One published release. An old address returns `301` with `Location` set to the current one. |
| `GET /feed.xml` | Atom 1.0, `application/atom+xml`. The 50 most recently published releases with full public notes. |
| `GET /assets/{asset_id}/` | `302` to a 60-second storage URL that can only display as an image. See "Images". |

**Changelog payload**

```json
{
  "changelog": { "title": "Acme changelog", "logo_url": "/api/public/…/assets/<id>/",
                 "accent_color": "#3f76ff", "back_link": {"url": "https://acme.example", "label": "Back to Acme"},
                 "can_subscribe": true },
  "releases": [
    { "id": "uuid", "name": "Web", "version": "3.8.0", "slug": "3-8-0",
      "published_at": "2027-01-20T08:00:00Z", "intro_html": "<p>…</p>",
      "sections": [
        { "id": "uuid", "name": "New", "intro_html": "",
          "entries": [ { "id": "uuid", "title": "…", "note_html": "<p>…</p>",
                         "reactions": {"👍": 4, "🎉": 1} } ] } ] }
  ],
  "next_cursor": null
}
```

The payload has no field for status, audiences, scheduled time, work-item identifiers of private projects, owner, or anything else from inside the workspace. Work-item identifiers are not published.

## Preview (signed-in workspace members, on the changelog page only)

| Method & path | Authentication | Returns |
|---|---|---|
| `GET /preview/` | Plane session cookie | `{ "releases": [ …same release shape plus "preview_status": "draft\|in_review\|approved\|scheduled" ] }` |
| `GET /preview/releases/{version_slug}/` | Plane session cookie | One unpublished release, or `404` |

- Unpublished releases are returned only to an active workspace **Member or Admin**. Guests, non-members and signed-out callers get `{ "releases": [] }` / `404`, identical to a workspace that has none.
- Called from the browser after the page has loaded; the server-rendered page never contains preview content.
- Cross-site use is limited to the instance's own origins by the existing CORS settings.

## Widget

Path prefix `/widget/`. These endpoints accept cross-site requests from any origin **without credentials**: responses carry `Access-Control-Allow-Origin: *` and never `Access-Control-Allow-Credentials`. They do not use cookies for anything.

| Method & path | Kind | Body / query | Returns |
|---|---|---|---|
| `GET /widget/entries/?key={widget_key}` | public, shareable | | The 20 most recent public entries, with release name, version, address and reaction counts |
| `POST /widget/session/` | personalised | `{key, identity_token?, preview_token?, anonymous_id?}` | The 20 most recent entries this reader may see, `unread_count`, `reader: {identified: bool}`, `can_send_feedback`, and for preview readers `preview: true` on unpublished entries |
| `POST /widget/seen/` | personalised | `{key, identity_token}` | `204`. Marks everything as read for an identified reader |
| `POST /widget/reactions/` | personalised | `{key, entry_id, emoji\|null, identity_token?, anonymous_id?}` | `{reactions: {...}}` for that entry |
| `POST /widget/feedback/` | personalised | `{key, entry_id, text, identity_token}` | `201 {}` |

**Key check.** `key` must be the current widget key of the changelog of the workspace in the path, and the changelog must be on. Otherwise: `GET /widget/entries/` → `404`; `POST` endpoints → the same `404`. A regenerated key fails immediately.

**The widget key grants nothing by itself.** It returns public entries only. No endpoint returns targeted or unpublished content because of the key.

**Identity token** (see [widget-embed.md](./widget-embed.md)). Verified on every request. If it is missing or fails verification for any reason, the reader is anonymous; the response does not say why.

- Identified reader: sees public entries plus entries whose targeting they satisfy at item, section and release level; has a stored unread count; may react and send feedback.
- Anonymous reader: public entries only; unread count kept by the widget; may react (one per `anonymous_id` per entry); feedback → `403 {"code": "IDENTITY_REQUIRED"}`.

**Preview token.** Issued to a signed-in Member by the app API, valid 15 minutes. On every use the server re-checks that the user is still an active Member or Admin of the workspace. Adds unpublished releases to `POST /widget/session/` only. Invalid or expired → ignored.

**Reactions.** `emoji` must be one of the fixed set; `null` removes the reaction. The entry must be visible to this reader, otherwise `404`. Limits: 30 per minute per client address, 10 per minute per reader.

**Feedback.** `text` 1–2,000 characters, treated as plain text. The entry must be visible to the reader. If no feedback project is configured, or it no longer has Intake, `can_send_feedback` is false and the endpoint returns `404`. Limits: 5 per hour per reader, 20 per hour per client address.

**Images in personalised responses.** Image addresses for targeted or preview entries include a short-lived token (`?t=…`, 10 minutes, bound to the asset). Public images need none.

## Images

`GET /assets/{asset_id}/` answers `302` only when one of these is true, and `404` otherwise:

| Condition | Used by |
|---|---|
| The asset is referenced by the public content of the current snapshot of a published release, and the changelog is on | Page, feed, email, widget |
| A valid image token `t` for this asset is supplied | Widget, for targeted and preview entries |
| The caller has a Plane session as an active Member or Admin of the workspace | Preview on the changelog page |

The redirect is `Cache-Control: no-store`. The storage URL expires after 60 seconds and pins an image content type. Images of unpublished or archived releases are therefore not retrievable by the public (FR-041).

## Subscriptions

| Method & path | Body | Returns |
|---|---|---|
| `POST /subscribe/` | `{email}` | Always `202 {"status": "ok"}` for a well-formed address, whether it is new, pending, confirmed or unsubscribed. `400` only for a malformed address. Limits: 5 per hour per client address, 3 per day per address. |
| `POST /subscribe/confirm/` | `{token}` | `200` on success. `410 {"code": "LINK_EXPIRED_OR_USED"}` for an expired, used or unknown token (one answer for all three). |
| `POST /unsubscribe/` | `{token}` or form field per RFC 8058 | `200`, also when already unsubscribed or the token is unknown. No sign-in. |
| `GET /email/open/{open_token}.gif` | | A 1×1 image; records the open. Unknown tokens get the same image. |

Release emails contain only public content and carry `List-Unsubscribe` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click` headers pointing at `/unsubscribe/`.

## Pages on the Space host

Under the Space base path (default `/spaces`):

| Address | Content |
|---|---|
| `/{slug}/changelog` | Changelog page. Server-rendered from `GET /` only. |
| `/{slug}/changelog/{version_slug}` | Release page. Server-rendered from `GET /releases/{version_slug}/`; follows the `301` for old addresses. |
| `/{slug}/changelog/feed.xml` | Relays `GET /feed.xml` with its status and cache headers. |
| `/{slug}/changelog/subscribe/confirm?token=` | Submits the token with `POST`. |
| `/{slug}/changelog/unsubscribe?token=` | Submits the token with `POST`. |
| `/changelog-widget.js` | The widget script. |

The server render forwards no cookies to the API, so its output is the same for every visitor. A `404` from the API renders the standard not-found page with status `404`.
