# Contract: Feed links (no session required)

```
GET /feeds/u/{user_id}/{signature}/{view_path}.atom   # Atom 1.0
GET /feeds/u/{user_id}/{signature}/{view_path}.json   # JSON Feed 1.1
GET /feeds/public/{stream_id}[/topic/{topic}].atom|.json   # anonymous, web-public only
```

`view_path` is the ID-based narrow path: `channel/{id}`, `channel/{id}/topic/{topic}`,
`is/mentioned`, `is/starred`, `dm/{ids}`, `search/{query}` (encoded as in web URLs).
`signature = base64url(HMAC-SHA256(user.feed_link_secret, "feedlink-v1|{user_id}|{view_path}")[:16])`.

Behavior:
- 200 with the 50 newest messages visible to the user *now*, newest first; each item: stable id, message permalink, rendered content (absolute URLs), sender name + avatar, timestamp.
- `ETag` + `Last-Modified`; `If-None-Match` / `If-Modified-Since` ⇒ `304`. Signed responses `Cache-Control: private, max-age=300`; anonymous `public, max-age=300`. Server-side cache TTL 300 s.
- Every failure (feature off, unknown/deactivated user, bad/missing signature, unsignable or unknown view, non-web-public unsigned) ⇒ identical `404`. Lost access ⇒ `200` valid (possibly empty) feed.
- Rate-limited per IP; stricter bucket on failed signatures. Constant-time comparison.
- Not under `/api`, not CSRF-protected (GET only), excluded from session middleware side effects.
