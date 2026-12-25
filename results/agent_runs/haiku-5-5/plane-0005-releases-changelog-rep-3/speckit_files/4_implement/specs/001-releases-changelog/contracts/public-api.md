# Contract: Public Changelog API and Pages

**Used by**: anonymous readers on the space host, and signed-in Members or Admins for preview (FR-044).
**Implementation**: `apps/api/plane/space/views/changelog.py` and `apps/api/plane/space/urls/changelog.py` (`AllowAny`); pages and feed in `apps/space/app/[workspaceSlug]/changelog/`.
**Base path (API)**: `/api/public/workspaces/{slug}/changelog/`
**Pages (space host)**: `https://<space-host>/{workspace_slug}/changelog`, `/{workspace_slug}/changelog/{version_slug}`, `/{workspace_slug}/changelog/feed.xml` (FR-038, FR-041)

## Visibility rules (apply to every response)

| Reader | Published | Scheduled, approved, in review, draft | Targeted content (audience) |
|--------|-----------|---------------------------------------|-----------------------------|
| Anonymous | Yes, untargeted parts only | Never (FR-043, FR-031) | Never (FR-040, FR-061) |
| Signed-in Member or Admin | Yes | Yes, only releases they can open in Plane, with `preview: true` and a Preview ribbon (FR-044) | Never (FR-061) |
| Signed-in Guest | Yes, untargeted parts only | Never (FR-043) | Never |

- Archived releases return 404 on the release page and are absent from list and feed (FR-012).
- Changelog off or Releases off returns 404 for every route (US4 AS5, FR-067).
- A scheduled release that has not reached `publish_at` is absent entirely, with no title, version or date (US4 AS6).

## Caching headers (FR-070, FR-071, R-10)

| Response | `Cache-Control` | `Vary` |
|----------|-----------------|--------|
| Anonymous published content | `public, s-maxage=60` | none |
| Any response to a signed-in reader (Member, Admin or Guest), with or without preview content. Implemented by `_set_cache_headers(signed_in=True)` | `private, no-store` | `Cookie` |
| Feed (anonymous) | `public, s-maxage=60` | none |
| Subscribe, confirm, unsubscribe (`PRIVATE_CACHE_CONTROL` in `plane/space/views/changelog.py`; the 429 and "unknown token" 404 responses also set it) | `private, no-store` | none |

## Endpoints

### `GET /api/public/workspaces/{slug}/changelog/`

Query: `cursor`, `limit` (default 20, max 50).

Returns published releases newest first (FR-039). Each entry includes its sections, notes, images and reaction counts (FR-039, Key Entities).

200:
```json
{
  "workspace": { "slug": "acme", "title": "Acme Changelog", "logo_url": "...", "accent_color": "#3366FF", "back_link_url": "https://..." },
  "results": [
    {
      "id": "uuid",
      "name": "Web 3.8.0",
      "version": "3.8.0",
      "version_slug": "3-8-0",
      "published_at": "2027-03-22T08:00:00Z",
      "preview": false,
      "sections": [
        {
          "key": "new",
          "display_name": "New",
          "intro": "",
          "items": [
            {
              "identifier": "WEB-1412",
              "title": "Bulk paste for releases",
              "note_html": "<p>...</p>",
              "images": ["https://<storage>/..."]
            }
          ]
        }
      ],
      "reactions": { "total": 12, "by_emoji": { "🎉": 9, "👍": 3 } }
    }
  ],
  "next_cursor": null
}
```

Rules:
- Items with `is_unavailable` are excluded (Edge Cases).
- Notes come from the latest `ReleasePublication.snapshot`, not live work items (FR-029).
- `preview: true` only for signed-in Member or Admin, and only with `Cache-Control: private, no-store`.
- Targeted sections and items are omitted entirely (US9 AS2, AS4). A release with no remaining content is still listed with empty `sections` (US9 AS5).
- Name and version come from the live `Release` row, so renames show at once (FR-011).

### `GET /api/public/workspaces/{slug}/changelog/releases/{version_slug}/`

200 returns one entry in the same shape as above.
404 when the release is not published, archived, scheduled before its time, targeted to all content for this reader, or the workspace has changelog off.

### `GET /api/public/workspaces/{slug}/changelog/feed.xml`

Pages: `https://<space-host>/{slug}/changelog/feed.xml`. The space app resource route proxies to this endpoint.

Query: `format` = `rss` (default) or `atom`. Also honours `Accept: application/atom+xml`.

Returns the 50 most recent published releases, newest first, each with full untargeted notes (FR-041). `pubDate` or `updated` is the `published_at` of the latest publication (FR-042). Scheduled releases never appear before publish (FR-042).

Feed content types: `application/rss+xml; charset=utf-8` or `application/atom+xml; charset=utf-8`.

Notes HTML is sanitized with nh3 before output; script and unsafe attributes are removed (Edge Cases).

### `POST /api/public/workspaces/{slug}/changelog/subscribe/`

Request: `{ "email": str }`

- Always returns 202 with the same body `{ "status": "check_your_email" }`, whether the address is new, already subscribed or invalid, so the endpoint does not reveal subscriptions (Edge Cases).
- 404 for an unknown workspace or changelog off. 429 `{ "error_code": "rate_limited", "error_message": "Too many requests. Try again later." }` when `SubscribeIPThrottle` or `SubscribeAddressThrottle` trips.
- For a new or unconfirmed address, sends a confirmation email with a single-use token. The token expires after 48 h (FR-046).
- An already-confirmed address gets a "check your email" message and no duplicate row (Edge Cases).
- Rate limited per IP and per address using the repo's existing throttle classes.

### `GET /api/public/workspaces/{slug}/changelog/subscribe/confirm/?token=...`

- On a valid token within 48 h: sets `confirmed_at`, returns 200 `{ "status": "confirmed" }`.
- Expired: 410 `{ "status": "expired", "can_resend": true }`. A new confirmation can be requested (US6 AS2, Edge Cases).
- Unknown or used token: 404.

### `GET|POST /api/public/workspaces/{slug}/changelog/unsubscribe/?token=...`

- Token is the per-subscriber unsubscribe token from every email (FR-048). No sign-in.
- Sets `unsubscribed_at`. Returns 200 whether or not the row was already unsubscribed.
- `POST` is for one-click mail clients (RFC 8058 `List-Unsubscribe-Post`).

---

## Failure behaviour

| Condition | Response |
|-----------|----------|
| Unknown workspace, changelog off, Releases off | 404 with no body detail |
| Anonymous request for a preview release | Not included; no error (FR-045) |
| Malformed `version_slug` | 404 |
| Rate limit exceeded (subscribe) | 429 `{ "error_code": "rate_limited", "error_message": ... }`, `Cache-Control: private, no-store` |
| Unknown confirm or unsubscribe token | 404 (`private, no-store`) |
| Confirm token past 48 h | 410 `{ "status": "expired", "can_resend": true }` |
