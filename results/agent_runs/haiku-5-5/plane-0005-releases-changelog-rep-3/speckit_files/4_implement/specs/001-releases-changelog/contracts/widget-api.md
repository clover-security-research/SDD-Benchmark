# Contract: In-App "What's New" Widget and Identity Tokens

**Used by**: the embedded widget on customer products (US8), signed by the customer's backend for identified readers.
**Widget bundle**: `packages/changelog-widget` builds `changelog-widget.js` into `apps/space/public/` (R-16).
**Implementation**: `apps/api/plane/space/views/widget.py`, `apps/api/plane/utils/release/identity.py` (JWT verification via PyJWT).

## Embed snippet (FR-050, US8 AS1)

```html
<script
  src="https://<space-host>/changelog-widget.js"
  data-workspace="<workspace_slug>"
  data-key="pcw_<32 hex>"
  defer></script>
```

For identified readers, the product sets a token before or after load:

```js
window.PlaneChangelog.identify("<identity token>");   // customer backend mints the token
window.PlaneChangelog.clearIdentity();                // back to anonymous
```

The widget calls the API with the widget key. Identity travels as `Authorization: Bearer <token>` (if present). Only the widget key identifies the workspace; the token is optional.

---

## Identity token (FR-053, R-11)

Format: JWT, `alg = HS256`, signed with `ChangelogSettings.identity_secret`.

| Claim | Required | Rule |
|-------|----------|------|
| `sub` | yes | Customer user id, stored as `reader_external_id`, string ≤255 |
| `email` | yes | Valid email, used on feedback intake |
| `name` | no | Display name, ≤255 |
| `aud_keys` | no | List of audience keys, each must exist in the workspace's `Audience` table. Unknown keys are ignored, not an error |
| `iat` | yes | Issued-at, must not be in the future by more than 60 s |
| `exp` | yes | Must be ≤ `iat + 86400`. Tokens with more than 24 h remaining are refused (Edge Cases) |

Verification (PyJWT):
- `algorithms=["HS256"]` only. `alg: none` and other algorithms are rejected.
- Expired, malformed, wrong signature, or missing required claims: the request is treated as **anonymous** (FR-053). The response does not say why, to avoid an oracle. A structured log line records the reason category.
- The reader's audiences come from the latest valid token only (Edge Cases).
- Regenerating the identity secret makes all old tokens fail on their next request (FR-054).

Example claims (decoded):
```json
{ "sub": "cust-user-8812", "email": "ana@example.com", "name": "Ana", "aud_keys": ["enterprise"], "iat": 1798000000, "exp": 1798003600 }
```

---

## Widget endpoints

Base: `/api/public/widget/{slug}/` where `{slug}` must match the workspace that owns the key. A mismatch returns 404 (FR-052).

Auth for every route: header `X-Changelog-Widget-Key: pcw_...`. Missing or wrong key: 401 `{ "error_code": "invalid_widget_key" }` (FR-052). A regenerated key fails immediately (FR-050).

### `GET /api/public/widget/{slug}/entries/`

Query: `limit` (default 20, max 20, FR-051), `cursor`.

Returns the latest 20 entries visible to the reader (FR-051, US8 AS2).
- Anonymous: untargeted published entries only.
- Identified: untargeted plus entries targeted to any `aud_keys` in the token (FR-055). Also returns `unread_count` for that reader.
- Previews: only when the widget is loaded with a valid Plane session on the same browser profile and the caller is a Member or Admin (FR-044). The widget then shows the Preview ribbon. Preview responses are `Cache-Control: private, no-store`.

200:
```json
{
  "entries": [
    {
      "id": "uuid",
      "version_slug": "3-8-0",
      "name": "Web 3.8.0",
      "published_at": "2027-03-22T08:00:00Z",
      "summary_html": "<p>...</p>",
      "url": "https://<space-host>/acme/changelog/3-8-0",
      "reactions": { "total": 12, "by_emoji": { "🎉": 9 }, "mine": "🎉" },
      "can_react": true,
      "can_feedback": true,
      "preview": false
    }
  ],
  "unread_count": 3,
  "identified": true,
  "next_cursor": null
}
```

Rules:
- Anonymous readers get `can_react: false` and `can_feedback: false` (FR-056, FR-057). The `unread_count` for anonymous readers is omitted.
- Entries whose audiences the reader does not hold are removed, not returned with content stripped (US9 AS3–5).
- Targeted sections inside an entry are removed for readers outside the audience (US9 AS2).
- Responses are served from the changelog version cache (R-10, SC-005).

Cache: anonymous responses `public, s-maxage=60`. Identified responses `private, no-store`.

### `POST /api/public/widget/{slug}/entries/{release_id}/reaction/`

Identified readers only (FR-056). Anonymous requests return 403 `{ "error_code": "identity_required" }`.

Request: `{ "emoji": str }`. Emoji must be one of the allow-list `👍 🎉 ❤️ 🚀 👀` (R-12, `REACTION_EMOJIS` in `plane/utils/release/public_content.py`).
- Creates or replaces the reader's reaction for that entry (FR-056). One reaction per reader per entry.
- 200 returns the entry's reaction summary `{ "total": int, "by_emoji": { emoji: int }, "mine": emoji }`. `mine` is present only when the reader has a reaction on the entry.
- 400 `invalid_reaction` (`"This reaction is not available."`) when the emoji is not on the allow-list.
- 404 if the entry is not visible to this reader (for example, targeted to an audience they lack).
- 429 `rate_limited` when the per-reader reaction throttle trips (`ReactionReaderThrottle`).

### `DELETE /api/public/widget/{slug}/entries/{release_id}/reaction/`

Identified readers only. Removes their reaction. 204.
- 403 `identity_required` for anonymous requests, 404 when the entry is not visible, 429 `rate_limited` when throttled (same rules as POST).

### `POST /api/public/widget/{slug}/entries/{release_id}/feedback/`

Identified readers only (FR-057). Anonymous requests return 403 `{ "error_code": "identity_required" }` (US8 AS8).

Request: `{ "entry_id": str, "message": str (1..2000) }`
- `entry_id` (1 to 64 characters) is the entry the reader commented on. It is one of: the release id itself (the widget sends the release id for the release-level entry), a section key, or an item id. It must be visible to this reader; otherwise 404.
- `message` is trimmed and must be non-empty and at most 2,000 characters. Otherwise 400 `invalid_request`. A missing or malformed `entry_id` is also 400 `invalid_request`.
- Creates an intake item in the feedback project (R-13). Title: `Feedback on <release name> — <entry title>`. Requester name and email come from the token. Links the release (`ReleaseFeedback`).
- If the workspace has no feedback project: 503 `{ "error_code": "feedback_unavailable", "error_message": "Feedback is not available for this changelog." }` (FR-058).
- 201 returns `{ "feedback_id": "uuid" }` with `Cache-Control: private, no-store`.
- 403 `identity_required` for anonymous requests (US8 AS8).
- 429 `rate_limited` when the per-reader throttle (`FeedbackReaderThrottle`) or the per-workspace throttle (`FeedbackWorkspaceThrottle`) trips.

---

## Widget error states

| Condition | Widget shows |
|-----------|--------------|
| 401 invalid or regenerated key | Error state, retries only on a fresh page load (Edge Cases) |
| 404 unknown workspace or changelog off | Hidden |
| 403 identity required | Feedback and reaction controls hidden, entries still shown |
| 429 `rate_limited` | Last good copy, retry later |
| 400 `invalid_reaction` | Reaction not sent. The emoji is not on the allow-list |
| 400 `invalid_request` | Feedback not sent. Message empty or over 2,000 characters |
| 503 `feedback_unavailable` | Feedback control hidden or disabled. Entries still shown |

Every widget error body except the bare 404 uses `{ "error_code", "error_message" }`. Every widget error response, including the 404, sets `Cache-Control: private, no-store` (`_error` and `_not_found` in `plane/space/views/widget.py`).

## Performance targets

- Entries load in under 150 ms at p95 (SC-004). The widget uses the cached response from the same edge node where possible.
- The bundle stays small enough to load without blocking the host page (`defer`, no framework runtime).
