# Contract: Share links

## Create (authenticated)

`POST /api/support-bundles/:uid/shares`, action `support.bundles:share`, plus the per-bundle check.

Request: `{"label": "Grafana Labs ticket 418223"}` (optional, ≤ 190 chars, trimmed).

`201` response, the **only** time the token is returned:

```json
{
  "uid": "sh_9f2c…",
  "label": "Grafana Labs ticket 418223",
  "url": "https://grafana.example.com/support-share#gsb_Q2x1c3Rlci1zaGFyZS10b2tlbi1leGFtcGxlLTMyYnl0ZXM",
  "createdAt": "2026-12-13T10:00:00Z",
  "expiresAt": "2026-12-20T10:00:00Z",
  "encrypted": false
}
```

Errors:

| Status | messageId | When |
|---|---|---|
| 404 | `support-bundles.not-found` | missing or unreachable bundle |
| 409 | `support-bundles.share-not-complete` | bundle is not `complete` (US4-9) |
| 409 | `support-bundles.share-limit` | 3 active links already: "Revoke a link first" (US4-3) |
| 403 | `support-bundles.share-disabled` | `share_links_enabled=false` (FR-028) |

## List and revoke (authenticated)

- `GET /api/support-bundles/:uid/shares` → `[]ShareLinkDTO`:
  `{uid, label, createdBy, createdAt, expiresAt, revokedAt, downloadCount, lastDownloadAt, status: active|revoked|expired}`.
  There is no token and no URL.
- `DELETE /api/support-bundles/:uid/shares/:shareUid` → `200`. Takes effect at once. Every replica reads the database
  on each lookup, and there is no cache (SC-006).

## Anonymous access

Token transport: header **`X-Grafana-Support-Share-Token: gsb_…`** only. A token in the path or query is not accepted.
The page `GET /support-share` (no auth, `hs.Index`) reads the token from `location.hash`.

| Method & path | Response |
|---|---|
| `GET /api/support-share` | `200 {bundleUid, createdAt, size, encrypted, label, expiresAt, collectors, files?: FileListDTO.files}`. `files` is omitted when encrypted. |
| `GET /api/support-share/files/*` | File content, same rules as the authenticated files route. `404` if encrypted. |
| `GET /api/support-share/download` | Archive bytes. `Content-Disposition: attachment; filename=<uid>.tar.gz[.age]`. Increments `download_count`, sets `last_download_at`, increments the metric, and writes the audit line `downloaded` with `actor="share link"`, `shareUID` and `shareLabel`. |

Headers on all anonymous responses: `Referrer-Policy: no-referrer`, `Cache-Control: no-store, private`,
`X-Content-Type-Options: nosniff`, `X-Robots-Tag: noindex`. File content also gets
`Content-Security-Policy: sandbox; default-src 'none'`.

Failure (missing header, unknown hash, revoked, expired, bundle gone or not complete, shares disabled, toggle off): `404
{"messageId":"support-share.unavailable","message":"This link is no longer available"}`. Responses do not differ by
cause.

Rate limit: per client IP, failed lookups at 10/min with burst 20. When exceeded → `429
{"messageId":"support-share.rate-limited"}` before any database lookup.

A share link grants access to nothing else. The anonymous handlers do not create a session, do not set a signed-in
user, and only read the one bundle the hash resolves to.
