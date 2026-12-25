# Contract: Feed links ("feeds out")

**Feature**: `001-channel-feeds` | **Covers**: FR-31 to FR-38, FR-46, FR-47; US2

## Endpoint

```text
GET https://<organization>/feed/<narrow path>.atom
GET https://<organization>/feed/<narrow path>.json
```

- `<narrow path>` is the view's address after the narrow prefix, as in the web app's `#narrow/...` hash (FR-32). Example: `#narrow/stream/7-general/topic/lunch` becomes `/feed/stream/7-general/topic/lunch.atom`.
- `.atom` returns Atom 1.0. `.json` returns JSON Feed 1.1.
- No Django session or API key is used. Authentication is the signature in the query string (below).

## Query parameters

| Name | Required | Meaning |
|------|----------|---------|
| `user` | yes, unless the view is web-public | Numeric id of the user the link was copied for. |
| `sig` | yes, unless the view is web-public | URL-safe base64 HMAC-SHA256 over the canonical string (below), computed with the user's `FeedLinkSecret`. |

**Canonical string**: `<format>\n<realm_id>\n<narrow path>\n<user_id>`, where `format` is `atom` or `json`. The narrow path is the canonical form produced by the server, not the raw URL text.

## Responses

| Case | Status | Body |
|------|--------|------|
| Valid signature (or web-public view without signature) | 200 | Feed document, newest first, up to 50 messages (FR-36) |
| `If-None-Match` matches current ETag | 304 | Empty |
| Signature missing or wrong, or secret reset | 403 | Plain text reason, no details of the secret |
| User deactivated | 403 | Plain text |
| Signature absent for a non-web-public view | 403 | Plain text |
| Feed-link routes disabled by server switch, or feeds switched off for the realm | 404 | Plain text |
| View the user cannot access, or narrow not a valid view | 404 | Plain text |
| Valid but no messages | 200 | Feed document with zero entries (spec edge case) |

Signature comparison uses `hmac.compare_digest` (FR-33).

## Response headers

- `Content-Type`: `application/atom+xml; charset=utf-8` or `application/feed+json; charset=utf-8`.
- `ETag`: derived from the newest message id and the newest `last_edit_time` among returned messages, plus the format.
- `Cache-Control: max-age=0` for clients, while the server-side cache holds the rendered body for 300 seconds (FR-46).

## Document content (per item)

- Title: the message's topic and channel name, as shown in the web app's recent-conversations view.
- Author: sender full name and avatar URL (FR-36).
- Timestamp: message date.
- Link: the message URL in Zulip (`#narrow/.../near/<id>`).
- Body: rendered message content (HTML from Zulip's Markdown renderer). Edits update the entry; deleted messages are absent (FR-36).

## Reset

`POST /json/users/me/feed_links/reset` (user settings), defined in the feeds API contract. After reset, the old links return 403 and the response contains one new link for the current view.

## Examples

```text
GET /feed/stream/7-general/topic/lunch.atom?user=42&sig=q2w8...        -> 200 Atom
GET /feed/stream/7-general/topic/lunch.atom?user=42&sig=wrong          -> 403
GET /feed/stream/7-general.atom                                        -> 403 (not web-public, no signature)
GET /feed/web-public/stream/9-announcements.json                       -> 200 JSON Feed (no signature)
```

## Out of contract

- Writes through the feed link: none.
- Feeds for views spanning organizations: none (spec non-goals).
