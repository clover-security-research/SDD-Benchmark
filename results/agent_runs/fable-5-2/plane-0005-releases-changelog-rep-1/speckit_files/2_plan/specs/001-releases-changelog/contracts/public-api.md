# Contract: Public API — `/api/public/workspaces/{slug}/changelog/`

Used by the Space app (changelog page, release pages, widget frame, subscribe/unsubscribe pages), by feed readers and by links in email. Everything here is reachable without signing in.

## Ground rules

1. **Identity-blind.** These views declare no authentication classes. A Plane session cookie, API key or `Authorization` header on the request has no effect on any response in this file. Preview content is **not** served here (see `changelog-preview/` in [app-api.md](./app-api.md)).
2. **Snapshot only.** Responses are projections of `ReleaseSnapshot.content`. No view in this file queries work items.
3. **One refusal.** Unknown workspace, `releases` switch off, changelog off, unknown / unpublished / scheduled / archived release, wrong or outdated widget key, unknown image: all return

   ```text
   404  {"error": "Not found."}
   ```

   with identical headers. A rejected identity token is not an error: the reader is treated as unidentified.
4. **Throttled requests** → `429 {"error": "Too many requests."}`.

## Caching rules

| Responses | Headers | Server cache |
|---|---|---|
| `GET` page, release, feed, settings, anonymous widget entries | `Cache-Control: public, max-age=30` | Redis, keyed by workspace + `cache_generation`, TTL 60 s |
| `POST widget/identified/`, `widget/seen/`, reactions, feedback, subscribe, confirm, unsubscribe | `Cache-Control: private, no-store` | never |
| `GET images/{id}/` (redirect) | `Cache-Control: public, max-age=30` for public images; `private, no-store` for signed ones | never |
| the `404` above | `Cache-Control: no-store` | never |

No response in this file sets `Vary: Cookie`, because none depends on a cookie.

## Page and releases

### `GET settings/`

```text
{ "title", "logo_url", "accent_color", "back_link_url",
  "feed_url", "subscriptions_available": bool }
```

### `GET releases/?cursor=`

Published, non-targeted releases, newest first by `published_at`, 10 per page.

```text
{ "results": [ Release… ], "next_cursor": string | null }

Release = {
  "slug", "name", "version", "published_at",
  "intro_html",
  "sections": [ { "key", "title", "intro_html",
                  "entries": [ { "entry_id", "html", "reactions": {"👍": 12, …} } ] } ]
}
```

Only these fields exist on customer-facing surfaces (FR-020). `html` is already sanitised; image `src` values point at `images/{id}/` below.

### `GET releases/{release_slug}/`

One `Release`, or the refusal.

### `GET feed.xml`

Atom 1.0, `Content-Type: application/atom+xml; charset=utf-8`. The 50 most recently published non-targeted releases; each entry has a stable `id`, `title` (name + version), `updated`/`published` = actual publish time, `link` to the release page, and `content type="html"` with the full anonymous notes. Scheduled releases never appear. The Space address `/{slug}/changelog/feed.xml` redirects here.

## Images

### `GET images/{image_id}/` [`?exp=&sig=`]

`302` to a presigned storage address (60-second lifetime, `inline`, verified image type pinned) when all of these hold: the image belongs to a release of this workspace, that release is `published`, the image is in its current snapshot, and — if the image is referenced only by targeted content — `exp` is in the future and `sig` is a valid signature for `(image_id, exp)`. Otherwise the refusal. Before publication and after archiving, every image of the release is refused (FR-063).

## Subscriptions

| Method | Path | Body | Response |
|---|---|---|---|
| POST | `subscribe/` | `email` | Always `202 {"status": "ok"}` for a syntactically valid address, whatever its current state. Limits: 5/hour per client address, 3/day per target address. |
| POST | `subscribe/confirm/` | `token` | `200 {"status": "confirmed"}`; `400 {"error": "This link is no longer valid."}` for unknown, used or expired (> 48 h) tokens — one message for all three. |
| POST | `unsubscribe/` | `token` | `200 {"status": "unsubscribed"}`; idempotent. Also accepts the RFC 8058 one-click form post from mail clients. |
| GET | `email/open/{token}.gif` | — | 1×1 image; records an open. Always `200`. |

## Widget

Every widget call carries the widget key: as the `key` query parameter on `GET`, and as `key` in the JSON body on `POST`. No custom request header is used, so the existing CORS configuration is unchanged and the cacheable anonymous response is keyed by its full address. A missing or non-current key gets the refusal.

### `GET widget/entries/?key=`

Anonymous. The 20 most recent entries visible to an unidentified reader.

```text
{ "entries": [ { "entry_id", "html", "published_at",
                 "release": {"slug", "name", "version"},
                 "section": {"title"},
                 "reactions": {…} } ],
  "latest_published_at": timestamp | null,
  "feedback_available": false }
```

The loader computes the anonymous unread count on the host page from `latest_published_at` and its own last-seen value.

### `POST widget/identified/`

Body: `{"key", "token": "<identity token>"}`.

- Valid token → the 20 most recent entries visible to a reader with the token's audiences (public entries plus entries whose targeting they satisfy at every targeted level), plus `"unread": n`, `"my_reactions": {entry_id: emoji}`, `"feedback_available": bool` (true only when a feedback project is configured), and signed image addresses for targeted images.
- Invalid, expired, unsigned, over-long-lived or wrong-secret token → `200` with exactly the anonymous payload and `"identified": false`. No reason is given.

### `POST widget/seen/`

Body: `{"key", "token"}`. Sets the reader's `last_seen_at` to now. `204`. Without a valid token: `204`, no effect.

### `POST widget/reactions/`

Body: `{"key", "entry_id", "emoji", "token"?, "anonymous_id"?}`.

- `emoji` must be in the allow-list; `entry_id` must be visible to this reader (otherwise the refusal).
- One reaction per reader per entry; a new one replaces the old.
- Anonymous limit: 30/hour per client address. Identified limit: 60/hour per reader.
- Response: `200 {"reactions": {…}, "mine": "🎉"}`.

### `POST widget/feedback/`

Body: `{"key", "entry_id", "token", "message"}`.

- Requires a valid token and a configured feedback project; otherwise `403 {"error": "Feedback is not available."}`.
- `message`: plain text, 1–2,000 characters; stored escaped.
- Requester name and email come from the token. Any `name` / `email` in the body is ignored.
- Limits: 5/hour per reader, 30/hour per client address.
- Response: `201 {"status": "received"}` — no Intake identifier is returned.

## Not exposed here

Work-item identifiers, assignees, states, labels, member names, internal links, subscriber addresses, the identity secret, schedule times, counts or any other trace of unpublished or targeted content.
