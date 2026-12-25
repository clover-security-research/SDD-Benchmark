# Contract: Public pages, feed and API

Nothing here requires a Plane sign-in. Cache rules are in [research R9](../research.md#r9-shared-copies-and-freshness), limits in [R21](../research.md#r21-rate-limits).

## Pages on the Space host

| Path (after Space's base path, such as `/spaces`) | Response |
|---|---|
| `/<slug>/changelog` | Published releases, newest first, 20 per page (`?page=`) |
| `/<slug>/changelog/<release-slug>` | One release. An earlier address returns `301` to the current one |
| `/<slug>/changelog/feed.xml` | Atom, latest 50 releases, full notes |
| `/<slug>/changelog/subscription#token=…` | Confirm or unsubscribe with one button |
| `/changelog/widget.js` | Widget script |

- "Not found" is one identical `404` for: unknown workspace, changelog off, Releases off, unknown release, unpublished release, archived release, and a release with no untargeted content.
- `changelog` routes are declared before `/:workspaceSlug/:projectId` and `/issues/:anchor`.
- **Feed**: each entry's `id` is `urn:uuid:<publication id>` and `published` and `updated` are both the first publication time. A correction therefore changes the entry in place. Image addresses are absolute.

## API

Base path `/api/public/changelogs/<slug>/`. Views in `apps/api/plane/space/views/changelog/`.

| Method and path | Purpose |
|---|---|
| `GET ` | Changelog title, logo, color, web link and a page of releases |
| `GET releases/<release-slug>/` | One release, or `{"redirect_to": "<slug>"}` with `301` |
| `GET feed/` | The Atom document |
| `GET images/<image_id>/[?token=]` | `302` to a 60-second storage address, or `404` |
| `POST subscriptions/` | `{email}` → always `202` with the same body |
| `POST subscriptions/confirm/` | `{token}` → `200`, or `410` if expired |
| `POST subscriptions/unsubscribe/` | `{token}` → `200`, also when repeated |
| `POST subscriptions/unsubscribe/<token>/` | For `List-Unsubscribe-Post` in mail apps. `GET` changes nothing |
| `PUT, DELETE entries/<entry_id>/reaction/` | `{emoji, reader_token}` |

**Release object**

```json
{
  "slug": "web-3-8-0",
  "name": "Web 3.8.0",
  "version": "3.8.0",
  "version_badge": "minor",
  "published_at": "2027-03-08T08:00:00Z",
  "sections": [
    {
      "name": "New",
      "intro_html": "",
      "entries": [{ "id": "…", "html": "<p>…</p>", "reactions": { "🎉": 4 } }]
    }
  ]
}
```

This is the complete list of fields. A contract test compares the keys with an allow-list, so a new field cannot appear by accident. In particular, there is no audience name, work-item id, author or targeting flag.

**Allowed HTML**: `p br strong em u s code pre blockquote h3 h4 ul ol li a img`. Links keep only `href` (`http`, `https`, `mailto`) and get `rel="noopener nofollow ugc"`. Images keep only `src`, `alt`, `width`, `height`.

## Page previews

`GET /api/workspaces/<slug>/changelog/preview/` and `…/preview/<release-slug>/`. Session sign-in, `private, no-store`, on the normal (not wildcard) origin list.

- Members and Admins get unpublished, unarchived releases in the format above plus `"is_preview": true` and `status`. Targeted parts are left out, because readers never see them on the page.
- Guests, members of other workspaces and anonymous callers get the same `404` as an unknown changelog.
