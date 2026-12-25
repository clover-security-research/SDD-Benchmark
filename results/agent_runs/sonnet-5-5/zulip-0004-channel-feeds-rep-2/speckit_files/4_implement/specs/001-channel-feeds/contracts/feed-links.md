# Contract: Feed link endpoint

`GET /feed/<narrow path>.atom?u=<user_id>&sig=<b64url>` → `application/atom+xml; charset=utf-8`
`GET /feed/<narrow path>.json?u=…&sig=…` → `application/feed+json` (JSON Feed 1.1)

`<narrow path>` is the text after `#narrow/` in the web-app URL (e.g. `channel/42-ward-7/topic/lab`, `is/mentioned`, `is/starred`, `dm/10,11-group`, `search/foo`).

- Signature: `base64url(HMAC-SHA256(feed_link_secret, "feedlink-v1:{u}:{canonical_view}"))`; the channel/user slug after the id is excluded from `canonical_view`.
- Unsigned (no `u`/`sig`): allowed only for `channel/<id>[/topic/<name>]` on web-public channels.
- 200: ≤50 newest messages, newest first; entry = rendered content, sender name+avatar, timestamp (`updated` = last edit), link to the message `#narrow/.../near/<id>`.
- 304 on matching `If-None-Match`/`If-Modified-Since`. `Cache-Control: private, max-age=300` (personalised) or `public, max-age=300` (web-public), `Vary` not on cookies.
- 404 (identical body) for bad/missing signature, unknown/deactivated user, malformed or unsupported path, unsigned non-web-public, or feature disabled.
- Never 4xx/5xx for access loss: valid empty feed.
- No session/CSRF requirements; rate limiting by IP via existing rate-limit rules for unauthenticated endpoints.
