# Contract: Public changelog and widget API

Base: `/api/public/`. Views are in `plane/space/views/changelog.py` and `changelog_widget.py`.

## Rules for every endpoint

1. **One "not found"**: unknown workspace, changelog off, Releases off, and unpublished, archived, fully targeted or unknown releases all return `404 {"error": "Not found"}` with the same headers.
2. Responses never contain internal ids (work item, project, release, user), internal revisions, or totals that include hidden content.
3. Except for `preview/`, views set `authentication_classes = []`. A Plane session has no effect.
4. Reads are not throttled by address. Writes are throttled as in research R19.
5. Caching follows research R10. All 404 and error responses are `no-store`.

## Hosted changelog

| Method and path | Response |
|---|---|
| `GET changelog/{workspace_slug}/` | Branding, `email_updates_enabled`, releases newest first, 20 per page, opaque `next_cursor` |
| `GET changelog/{workspace_slug}/releases/{public_slug}/` | One release. For an old slug: `{"moved_to": "<current slug>"}` |
| `GET changelog/{workspace_slug}/feed.xml` | RSS 2.0, last 50 releases with public content |
| `GET changelog/{workspace_slug}/images/{public_id}/` | `302` to a 30-second presigned URL, `no-store` |
| `GET changelog/{workspace_slug}/logo/` | As above |
| `GET changelog/{workspace_slug}/preview/` | Session. Active Member or Admin only, otherwise the standard 404. `private, no-store` |
| `GET changelog/{workspace_slug}/preview/{public_slug}/` | As above, one release |

```json
{ "changelog": { "title": "Acme updates", "accent_color": "#3F76FF", "logo_url": "…", "back_link": "https://acme.test" },
  "email_updates_enabled": true,
  "releases": [{
    "slug": "web-3-8-0-k7m2q9xd", "name": "Web", "version": "3.8.0",
    "version_badge": { "major": 3, "minor": 8, "patch": 0 },
    "published_at": "2027-03-22T08:00:00Z",
    "sections": [{ "name": "New", "intro_html": "…",
      "entries": [{ "id": "…", "note_html": "…", "reactions": { "🎉": 12 } }] }] }],
  "next_cursor": null }
```

## Email updates

| Method and path | Body | Response |
|---|---|---|
| `POST changelog/{workspace_slug}/subscriptions/` | `email` | Always `202 {"message": "Check your inbox to confirm."}` for a well-formed address |
| `POST changelog/{workspace_slug}/subscriptions/confirm/` | `token` | `200`, or `400 invalid_or_expired` |
| `POST changelog/unsubscribe/{token}/` | none, or `List-Unsubscribe=One-Click` | Always `200`, also for unknown tokens |

## Widget

`{key}` is the widget key. An unknown or replaced key gives the standard 404.

| Method and path | Reader | Response |
|---|---|---|
| `GET widget/{key}/entries/` | Anonymous | Latest 20 public entries. `public, no-cache`, `ETag` |
| `POST widget/{key}/reader/entries/` | `identity` in the body | Latest 20 entries the reader may see, `unread_count`, `can_send_feedback`, `identified`. `private, no-store` |
| `POST widget/{key}/reader/seen/` | `identity` | `204` |
| `POST widget/{key}/preview/entries/` | `preview_token` | Unpublished and published entries, marked. `private, no-store` |
| `POST widget/{key}/entries/{entry_id}/reaction/` | `identity` or `browser_id`; `emoji` or `null` | New counts for the entry |
| `POST widget/{key}/entries/{entry_id}/feedback/` | `identity`, `text` (1 to 5,000 characters) | `201`. Anonymous or invalid identity: `403` |
| `GET widget/{key}/images/{public_id}/?grant=` | Signed grant for targeted images | `302` to a 30-second presigned URL |

- An invalid identity on `reader/entries/` gives the anonymous content with `"identified": false`, still `no-store`.
- Reactions and feedback on an entry the reader may not see return the standard 404.
- Name, email and user id sent outside the identity are ignored.
- `can_send_feedback` is false when the feedback project is missing, deleted, archived or has Intake off.
- `browser_id` is a random UUID made by the frame. Only its hash is stored.
- Anonymous unread counts are computed in the frame from the last-seen time in its own storage.

## Space routes (`apps/space/app/routes.ts`)

Below `SPACE_BASE_PATH`. All are declared before the existing catch-all.

| Route | Purpose |
|---|---|
| `:workspaceSlug/changelog` | Page. Server-rendered, anonymous content. `s-maxage=15`, `frame-ancestors 'none'` |
| `:workspaceSlug/changelog/feed.xml` | Resource route, passes the API feed through as `application/rss+xml` |
| `:workspaceSlug/changelog/:releaseSlug` | One release. Old slugs: `302`, `no-store` |
| `:workspaceSlug/changelog/subscription/confirm` | Reads the token from the fragment. Button sends the `POST` |
| `:workspaceSlug/changelog/subscription/unsubscribe` | As above |
| `changelog-widget/v1/loader.js` | Loader script. `public, max-age=300` |
| `changelog-widget/frame/:widgetKey` | Iframe document. May be framed by any site. Reads no session |

`changelog-widget` is added to `RESTRICTED_WORKSPACE_SLUGS`. `:workspaceSlug/changelog` is a static match and ranks above the existing `:workspaceSlug/:projectId`.
