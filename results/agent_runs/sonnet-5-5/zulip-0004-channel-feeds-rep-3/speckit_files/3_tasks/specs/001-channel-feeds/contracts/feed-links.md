# Contract: Feed Links

- Signed: `GET {realm_url}/feeds/{user_id}/{signature}/{narrow_path}.atom` or `.json` (JSON Feed 1.1).
- Public: `GET {realm_url}/feeds/public/{narrow_path}.atom|.json`.
- `narrow_path` is the web-app hash form: `channel/{id}-{slug}`, `channel/{id}-{slug}/topic/{topic}`,
  `dm/{ids}-…`, `is/mentioned`, `is/starred`, `search/{query}`. Slugs are cosmetic and ignored.
- `signature` = urlsafe-base64(HMAC-SHA256(user.feed_link_secret, canonical_view_key)) using stable IDs only.
- Response: 50 newest messages, newest first; per entry: rendered HTML content, sender name and avatar,
  timestamp (updated on edit), permalink. Headers: `ETag`, `Last-Modified`, `Cache-Control: private, max-age=300`
  (signed) / `public, max-age=300` (public); 304 on matching validators.
- Any invalid link, wrong signature, deactivated user, malformed/unsupported narrow, disabled feature, or
  unsigned non-public view: identical `404` body.
- Lost access: `200` with a valid feed lacking inaccessible messages.
