# Contract: Bundle Link (public HTTP)

**Feature**: `001-account-move` | **Data model**: [../data-model.md](../data-model.md) | **Decisions**: [../research.md](../research.md) (D3, D4, D15)

## Endpoint

`GET https://<instance>/api/account-move/bundle/{exportId}?t={token}`

- No session. Works from a browser or from another instance's importer.
- Route file: `apps/web/app/api/account-move/bundle/[exportId]/route.ts`
- Feature-gated by `account-move` (D21). When the flag is off the response is the same `404` as an unknown export.

## Request

| Part | Rule |
|---|---|
| `exportId` | UUID. Anything else is a `404`. |
| `t` | Base64url token, 43 characters for 32 bytes. Missing or malformed is a `404`. |

## Responses

| Case | Status | Body | Side effect |
|---|---|---|---|
| Export `READY`, token matches, not expired | `200` | Bundle file | None |
| Wrong token, missing token, unknown export, `PENDING`, `FAILED`, `DELETED` | `404` | Same body as "not found" (`{"error":"not_found"}`) | None |
| Export `READY` but `expiresAt` passed | `404` | Same not-found body | Deletes the file and sets `DELETED` (spec US1 AC4) |

## Response headers (on `200`)

| Header | Value |
|---|---|
| `Content-Type` | `application/gzip` |
| `Content-Disposition` | `attachment; filename="cal-account-move-{yyyymmdd}.calmove"` |
| `Content-Length` | Stored `sizeBytes` |
| `Cache-Control` | `no-store` |
| `Referrer-Policy` | `no-referrer` (the token is in the query string) |
| `X-Content-Type-Options` | `nosniff` |

## Rules

- The token is compared with `crypto.timingSafeEqual` after decryption (D3). The not-found path does the same work so timing does not reveal whether an export exists.
- Any number of downloads within 7 days (FR-006).
- The response must not contain the token, the file path or any internal ID beyond `exportId`.
- Rate limiting: the route uses the existing rate-limit helper used by other public `app/api` routes, if one applies. Confirmed in `tasks.md`.

## Errors that are not part of this contract

- `5xx` for storage read failure. The body is generic and the error is logged with IDs only (D22).
