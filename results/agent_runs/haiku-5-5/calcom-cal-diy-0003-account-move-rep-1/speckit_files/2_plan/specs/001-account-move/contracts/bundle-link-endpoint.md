# Contract: Bundle Link Endpoint

**Scope**: The HTTP route that serves an export to another instance without a session (US1 scenario 3, FR-003). It is a web-app route. It is not an API v2 endpoint (FR-045).

## Route

`GET /api/account-move/bundles/{exportId}/{token}`

- `exportId`: the public `AccountExport.id`.
- `token`: 32 random bytes, base64url. It is the only credential.
- The route lives in `apps/web/app/api/account-move/bundles/[exportId]/[token]/route.ts`.

The bundle key is carried in the URL fragment (`#k=<base32 bundle key>`) and is never sent to the server. The fragment is read by the importing page in the browser, which then passes it to the fetch step. This keeps the bundle key out of server logs and proxies.

## Responses

| Case | Status | Body |
|------|--------|------|
| Export is `READY`, token digest matches, not expired | `200` | Zip bytes. `Content-Type: application/zip`. `Content-Disposition: attachment; filename="account-move-<exportId>.zip"`. `Cache-Control: no-store` |
| Token does not match any export, or export is `DELETED` | `404` | `{ "code": "BUNDLE_NOT_FOUND" }` |
| Export is past its 7-day window | `410` | `{ "code": "BUNDLE_EXPIRED" }` |
| Export is `PENDING` or `FAILED` | `409` | `{ "code": "BUNDLE_NOT_READY" }` |
| Feature switch off on this instance | `404` | `{ "code": "BUNDLE_NOT_FOUND" }`. Same body as a missing export, so the switch state is not revealed |
| Rate limit exceeded | `429` | `{ "code": "RATE_LIMITED" }`. Uses the existing rate-limit helper |

- The route looks the export up by the SHA-256 digest of the token (`tokenDigest`), then compares the digest in constant time.
- A successful download does not change the export. The link works any number of times until expiry or deletion (FR-003).
- Responses never include the token, the bundle key or the internal storage path.
- Errors never echo the requested token.

## Client-side fetch (the importing instance)

The importing instance fetches the link with `SafeFetcher` (research §5):

- First request and each redirect are checked with `validateUrlForSSRF`.
- Redirects: at most 5 hops, manual handling.
- Timeout: 60 s per request. Maximum response: 200 MB, counted while streaming.
- On non-2xx, the import report records: `{ code: "SOURCE_HTTP_ERROR", httpStatus, bodyPreview }` where `bodyPreview` is the first 1 KB of the body with any occurrence of the token and bundle key replaced by `<redacted>` (FR-031, SC-008).
- A response that is HTML instead of a zip (an SSO page, a proxy error page) is reported as `SOURCE_NOT_A_BUNDLE`, with the same status and preview rule.

## Logging

- The URL is logged only through `redactBundleUrl()`, which replaces the token and fragment with `<redacted>`.
- The route must not log the request URL unredacted. This is checked by a unit test that asserts no log call receives the token.
