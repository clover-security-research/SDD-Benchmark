# Contract: HTTP Routes

Route handlers in `apps/web/app/api/`. With the feature switched off, all return 404 except the cron route, which then only cleans up.

## `GET /api/account-move/bundle/{token}`

No session. Streams the bundle.

- 200: `Content-Type: application/zip`, `Content-Disposition: attachment`, `Content-Length`
- 404: identical status, headers and body for wrong, expired, replaced and deleted links, locked owners and the feature being off
- 429: decided before the token is looked up, or by a limit on a valid token
- Always: `Cache-Control: private, no-store`, `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`

The token is never logged. Each completed or started download is audited once per request.

## `PUT /api/account-move/imports/{importId}/chunks/{index}`

Body `application/octet-stream`, one 4 MiB chunk (the last may be smaller). The caller is the signed-in starter, or holds the draft cookie. Status must be `DRAFT` with source `UPLOAD`.

- 204 stored; the same index again replaces it until completion
- 403 wrong `Origin`; 404 not the caller's import; 409 already complete; 413 chunk or total too large, checked while reading; 415 other content type

## `POST /api/account-move/imports/{importId}/complete`

Checks that all chunks are present, calculates the SHA-256, fixes the file and starts the preview. Returns 202 with `{ status }`.

## Sign-up by import

All anonymous. All require a same-origin `Origin`, JSON or octet-stream content, and open sign-up, checked on **every** call (FR-043).

| Route | Body | Result |
|-------|------|--------|
| `POST /api/account-move/signup/drafts` | `{ source: "upload", sizeBytes }` or `{ source: "link", url }`; Turnstile token in the `cf-access-token` header | 201 `{ importId, chunkBytes }` and the draft cookie |
| `GET /api/account-move/signup/drafts/{importId}` | – | Status and summary. The email in it is the bundle's own |
| `POST /api/account-move/signup/drafts/{importId}/move-code` | `{ moveCode }` | `{ unlocked, total }` |
| `POST /api/account-move/signup/drafts/{importId}/account` | `{ username, password, previewHash, language? }`; Turnstile token | See below |

The last call runs `processSignup` with the stored bundle's email. An `email` or `token` in the request is rejected as an unknown field.

| Result | Response |
|--------|----------|
| Created | 201; the import is queued and the browser signs in as after normal sign-up |
| Created, under review | 201 with `accountUnderReview`; no import, draft deleted |
| Email has an account | 409 `sign_in_and_import`; nothing changed |
| Username taken or not allowed | 409/422 `choose_username`; the draft stays |
| Bundle marked locked | 403 `contact_admin` |
| Sign-up closed | 403 |

The import row is attached to the new user only if this call created that user. An existing user is never attached.

## `GET /api/cron/account-move`

`Authorization: Bearer {CRON_SECRET}` or the `CRON_API_KEY` value; 403 if neither variable is set. Claims waiting jobs, runs retention, records reconnection metrics. Scheduled every minute in `apps/web/vercel.json`; self-hosters schedule it like the existing cron routes.
