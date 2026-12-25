# HTTP Contract

All state-changing endpoints are `POST`, require a crumb except where stated, and accept the passphrase only in the body/header-free form field (never query string). Auth: session or user API token; anonymous refused (403). Errors: 400 invalid, 403 not permitted, 404 unknown, 409 conflicting import, 413 too large.

## Export (item, requires Item/EXTENDED_READ; secrets only with CONFIGURE)
`POST /{item}/promotion/export` form: `passphrase` → `200 application/zip` `.jbundle`; header `X-Promotion-Skipped: <count>`; skipped list in `manifest.json`.

## Import (folder, requires CREATE on folder)
- `POST /{folder}/promotion/preview` multipart `bundle`, `passphrase` → 302 to `/{folder}/promotion/preview/{token}` (or JSON with `Accept: application/json`: rows, warnings, `blocked`).
- `POST /{folder}/promotion/apply` form `token` (crumb required) → applied result, or `202` + request link when folder protected.
- `POST /{folder}/promotion/import` multipart `bundle`, `passphrase`, `apply=true|false` — scripted preview-and-apply (API token auth; crumb not needed with token).

## Browser handoff (target; crumb-exempt)
`POST /promotion/handoff` multipart `bundle`, optional `folder`. Requires an authenticated session with CREATE on the folder; stages and `303` → preview page. Any `apply` field is ignored. Unauthenticated → login redirect, nothing stored.

## Source links (folder, requires CONFIGURE)
`POST /{folder}/promotion/sources/add|edit|remove|test|confirm` — fields `name`, `rootUrl`, `fingerprint`(confirm). Failed identity check returns status + ≤2 KB escaped excerpt.

## Pull-through UI (folder, requires CREATE)
`GET /{folder}/promotion/source/{name}/tree?path=` → JSON tree of exposed items; `POST /{folder}/promotion/source/{name}/pull` form `paths[]` → preview token.

## Source-side signed endpoints (public path `/promotion/pull/`)
Headers: `X-Promotion-Controller` (target fingerprint), `X-Promotion-Timestamp`, `X-Promotion-Nonce`, `X-Promotion-User` (initiating target user), `X-Promotion-Signature` (base64 RSA-SHA256 per research R5).
- `GET /promotion/pull/tree` → exposed items tree.
- `POST /promotion/pull/bundle` body `{paths:[...]}` → `.jbundle` with recipient-wrapped secrets.
Rejections (401/403): unknown controller, bad signature, |now−ts|>5 min, replayed nonce, path outside exposure scope. No item data in error bodies.

## Admin (Manage Jenkins → Controller promotion, ADMINISTER)
`POST /manage/promotion/accept` (`name`, `fingerprint`, `exposedPaths`), `/revoke`, `/configure` (limits).

## Requests (requires READ on folder to list; CONFIGURE to approve)
`GET /{folder}/promotion/requests`, `GET /promotion/requests/api/json`, `POST /promotion/requests/{id}/approve`, `/refresh` (requester), `/cancel`.

## History
`GET /{item}/promotion-history` (READ; diff/manifest need EXTENDED_READ).
