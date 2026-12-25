# Contract: Public Changelog (page, release pages, feed, subscriptions)

**Feature**: `001-releases-changelog` | **Surface**: `apps/space` routes (readers) backed by `plane/space` API under `/api/public/` | **Research**: D2, D9, D12, D13

**Cache rules (all anonymous responses)**: `Cache-Control: public, s-maxage=300, stale-while-revalidate=60`; `ETag` from `(workspace, snapshot_version, changelog_settings.updated_at)` (D9). Preview responses (signed-in Member or Admin only): `Cache-Control: private, no-store`.

**Visibility**: Every response is built from `Release.snapshot` only (FR-033). Anonymous readers and signed-in non-members never receive draft, in-review, approved or scheduled releases (FR-034, US4 AC6).

When the changelog is off or the `releases` flag is off, every route below returns `404` (FR-030, US4 AC3).

---

## Reader routes in `apps/space`

| Route | Renders | Notes |
|---|---|---|
| `/{workspace_slug}/changelog` | branded list of published, non-archived releases, newest first (FR-031) | Shows sections, images and reaction counts. Audience-targeted sections and items are omitted for anonymous readers (FR-031). |
| `/{workspace_slug}/changelog/{version-slug}` | one release (US4 AC2) | `404` for unpublished, archived or unknown slugs (US4 AC6, AC8) |
| `/{workspace_slug}/changelog/feed.xml` | RSS 2.0 (or Atom) feed (FR-032) | see below |

**Preview ribbon**: a signed-in workspace Member or Admin who can open the release in Plane sees unpublished releases in place, with a "Preview" ribbon (FR-034, US4 AC5). Preview content is rendered from the live release through the same builder as the snapshot and is never cached publicly (D9).

---

## Feed

`GET /{workspace_slug}/changelog/feed.xml`

- Valid RSS 2.0 (or Atom) document (US4 AC4).
- The last 50 releases (FR-032, spec Assumption open question 5).
- Each `<item>` carries the full notes as HTML in `content:encoded` (or the Atom `content`), with audience-restricted content removed (FR-031, SC-008).
- Scheduled releases appear with their scheduled `publish_at` as `pubDate` (FR-032), so readers pick them up at publish time. Their notes are **not** visible before `publish_at` (FR-023); the feed item for a scheduled release shows the title and an empty body until publish, so no content leaks early.
- Built from snapshots; a feed read sees each release wholly before or wholly after a publish, because the publish writes its snapshot in one transaction (D4, edge case).

**Example item** (RSS 2.0, abbreviated):
```xml
<item>
  <title>Web 3.8.0</title>
  <link>https://{space-host}/acme/changelog/3-8-0</link>
  <guid isPermaLink="false">{release-uuid}:{snapshot_version}</guid>
  <pubDate>Thu, 15 Jan 2027 09:00:00 +0000</pubDate>
  <content:encoded><![CDATA[ …sanitised HTML… ]]></content:encoded>
</item>
```

---

## Public API (`/api/public/`)

### `GET /api/public/changelog/{workspace_slug}/`

Page data: branding (`title`, `logo_url`, `accent_color`, `back_link_url`) and releases (summary plus sections). Filtered by the reader's audience keys when identified (empty for anonymous readers).

**Response (abbreviated)**:
```json
{
  "branding": { "title": "Acme Changelog", "logo_url": "…", "accent_color": "#3b82f6", "back_link_url": "https://acme.example" },
  "releases": [
    {
      "id": "uuid",
      "name": "Web",
      "version": "3.8.0",
      "slug": "3-8-0",
      "published_at": "2026-12-24T10:00:00Z",
      "preview": false,
      "sections": [
        { "key": "new", "title": "New", "intro_html": "…", "items": [
          { "entry_key": "uuid", "title": "Add dark mode", "note_html": "…",
            "reactions": [{ "emoji": "🎉", "count": 12 }] }
        ] }
      ]
    }
  ]
}
```

- `preview: true` only for signed-in members (D9).
- Reaction counts are public (spec open question 2).

### `GET /api/public/changelog/{workspace_slug}/releases/{slug}/`

One release, same shape. `404` for unpublished, archived or unknown.

### `POST /api/public/changelog/{workspace_slug}/subscribers/`

Subscribe with an email (FR-036).

**Request**: `{ "email": "reader@example.com" }`

**Response**: always `202 { "message": "check_your_email" }`, whether or not the address exists (D12). A confirmation email is sent (US5 AC1). The address is not subscribed until confirmed.

**Errors**: `422 invalid_email`, `429 rate_limited`.

### `POST /api/public/changelog/{workspace_slug}/subscribers/confirm/`

**Request**: `{ "token": "…" }`

- Valid and within 48 h: sets `confirmed_at`, clears the token (US5 AC2).
- Older than 48 h: `410 expired` with `{ "resend": true }`; the reader is offered a new confirmation email (US5 AC3).
- Unknown or already used: `404 invalid_token`.

### `GET /api/public/changelog/unsubscribe/?token=…` and `POST …/unsubscribe/`

One click, no sign-in (FR-038, US5 AC6). Idempotent: a second use returns `200` (edge case). The `GET` form is for the link in the email; the `POST` form is for mail clients that send one-click unsubscribe (RFC 8058).

---

## Images

`GET /api/public/changelog/{workspace_slug}/images/{image_id}/`

Serves images copied at publish (D5, FR-051). Public and cacheable (`s-maxage=86400`, immutable content). Returns the stored `Content-Type` (US9 AC2). Images are never served for URLs outside the snapshot.

---

## Errors

| Status | Meaning |
|---|---|
| 404 | changelog off, flag off, unknown or unpublished release |
| 410 | confirmation expired |
| 422 | validation error (`error`, `message`) |
| 429 | rate limit on subscribe and confirm |
