# Contract: Public changelog (anonymous)

Base: `/api/public/workspaces/{slug}/changelog/`. Unknown workspace, disabled changelog, or Releases switched off → identical `404 {}` body. Only `published` releases appear, read from `ReleaseSnapshot`; audience-targeted release/section/entry content is omitted (including keys of deleted audiences).

| Method & path | Response |
|---|---|
| `GET /` | Branding + paged list newest first (parsed version desc, then published_at): sections, sanitised HTML, images, reaction counts. Empty state = `200` with `results: []` |
| `GET /{version_slug}/` | One release; unpublished/archived/unknown → `404` |
| `GET /feed.xml` | Atom 1.0, last 50 published releases, full notes, `application/atom+xml`; empty feed is valid XML |
| `POST /subscribe/` | `{email}` → always `202 {"detail":"check your inbox"}`; throttled per IP and per address |
| `GET /confirm/?token=` | Valid ≤ 48 h → confirmed; else generic expired page (`410`) |
| `GET/POST /unsubscribe/?token=` | One click (POST honours RFC 8058 one-click), no sign-in |

Headers (neutral responses only): `Cache-Control: public, max-age=0, s-maxage=30`, `ETag` including `content_version`; purge keyed on version bump. Any request carrying cookies/Authorization/preview is routed to the private preview endpoint, never here.
Feed/page are exposed to browsers at `/{slug}/changelog`, `/{slug}/changelog/{version_slug}`, `/{slug}/changelog/feed.xml` (Space routes + proxy rewrite for the feed).
