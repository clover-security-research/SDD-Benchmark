# Contract: Share links

## Authenticated (perm `support.bundles:share`, bundle in caller's scope)
- `POST /api/support-bundles/:uid/shares` body `{"label":"Grafana Labs"}` → `201 {"id","label","expiresAt","url":"<root_url>/support/shared/<token>"}`. The URL appears only in this response. Errors: `409` when the bundle is encrypted or not complete, `409 {"message":"limit of 3 active links reached"}` for a 4th link, `403` when share links are disabled.
- `GET /api/support-bundles/:uid/shares` → link metadata only (id, label, creator, createdAt, expiresAt, downloadCount, lastDownloadAt, status).
- `DELETE /api/support-bundles/:uid/shares/:id` → revoke, effective immediately.

## Unauthenticated (read-only, GET only)
Mounted outside the session middleware. No cookies are read or set.
- `GET /api/support/shared/:token` → `{"files":[{"name","size","type"}]}`
- `GET /api/support/shared/:token/files/*path` → file content, `text/plain` or `application/json`
- `GET /api/support/shared/:token/archive` → `application/gzip` download; increments `download_count` and `last_download_at`
- Frontend page: `/support/shared/:token` (chromeless, no navigation to other Grafana pages).

### Uniform failure
Unknown, malformed, expired, revoked, deleted-bundle, encrypted-bundle and disabled-feature all return the same `404` with body `{"message":"link unavailable"}` and the same headers. Timing is kept comparable by always hashing before lookup.

### Protections
Per-source token-bucket rate limit with extra penalty after failures (`429` once exceeded; the body is also generic). Headers: `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`, restrictive CSP. Tokens and full URLs are never logged.
