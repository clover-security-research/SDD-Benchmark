# Contract: Public Changelog

## Pages (`apps/space`)

Paths are relative to the public site, which is served under `/spaces` on a default self-managed install.

| Path | Response |
|---|---|
| `/{workspace_slug}/changelog` | Published releases with public content, newest first; `?page=` |
| `/{workspace_slug}/changelog/{version-slug}` | One release; an old address returns 301 to the current one |
| `/{workspace_slug}/changelog/feed.xml` | RSS 2.0, latest 50 releases, full public notes |
| `/{workspace_slug}/changelog/confirm`, `…/unsubscribe` | A page with a button; the token is in the URL fragment, which is never sent to a server |
| `/changelog-widget.js` | Widget script, see [widget.md](./widget.md) |

- Server output is public content only and does not depend on cookies: `Cache-Control: public, max-age=0, s-maxage=30`.
- 404 is the same page and headers for an unknown workspace, a changelog that is off, an unknown address, an unpublished release, an archived release and a fully targeted one.
- Published pages may be indexed. Everything else is `noindex`. Previews exist only in the browser.

## API (`/api/public/changelog/{workspace_slug}/`)

No session is read except where stated.

| Method and path | Cache | Notes |
|---|---|---|
| `GET releases/?page=` | none downstream; shared copy inside the API | `{changelog, results, next_page}` |
| `GET releases/{version_slug}/` | same | `{release}` or `{redirect_to}` |
| `GET feed/` | same | XML |
| `GET images/{release_id}/{image_id}/` | `no-store` | Redirect valid 30 s. Public images need no token; targeted ones need `?token=`. |
| `GET preview/` | `private, no-store` | **Session.** `?slug=` or `?release=` optional. Always 200: `{releases: []}` for anonymous visitors, Guests, other workspaces and unknown workspaces. |
| `GET preview/images/{release_id}/{image_id}/` | `private, no-store` | **Session**, per FR-015 |
| `PUT`, `DELETE entries/{entry_id}/reaction/` | `no-store` | `{reader_id, emoji}`; public entries only |
| `POST subscribe/` | `no-store` | `{email}`; always 202 with the same body. 400 only for a malformed address. |
| `POST subscribe/confirm/` | `no-store` | `{token}`; 200 or 410 |
| `POST unsubscribe/` | `no-store` | `{token}`; always 200 |
| `POST unsubscribe/{token}/` | `no-store` | RFC 8058 one-click target; GET returns 405 |
| `POST events/` | `no-store` | `{metric: "page_view", release_id?}`; 204 |
| `GET opens/{release_id}.gif` | `no-store` | Email open total |

`changelog`: `title`, `logo_url`, `accent_color`, `back_url`, `subscribe_available`.

`release`:

```json
{
  "id": "uuid", "name": "Web", "version": "3.8.0", "slug": "3-8-0",
  "published_at": "2027-03-22T08:00:00Z", "intro_html": "",
  "sections": [{ "id": "uuid", "name": "New", "intro_html": "",
    "entries": [{ "id": "uuid", "title": "…", "html": "…", "reactions": { "🎉": 4 } }] }]
}
```

Preview releases add `is_preview: true`, `status`, `hidden_item_count` and `audiences` on targeted parts.

HTML is sanitized when published (research R10). Clients insert it as is and must not add content from elsewhere.

## Rules every endpoint follows

1. Look up settings; if the feature or changelog is off, return 404.
2. Publish any due release for the workspace (research R3).
3. Read `public_content`. Only the identified widget view and previews read targeted content.
4. Errors for "does not exist" and "not visible to you" are byte-for-byte equal.

## Email

One message per confirmed subscriber at first publication: name, version, public notes, link to the release, images through the image endpoint above. Headers: `List-Unsubscribe: <https://…/unsubscribe/{token}/>` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click`. Confirmation emails contain no text supplied by the person who submitted the form.
