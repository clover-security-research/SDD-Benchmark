# Contract: App manifest flow

## Manifest (JSON)

`name`, `url`, `description`, `logo_url`, `hook_attributes{url, active}`, `redirect_url`, `callback_urls[]`, `public`, `default_permissions{category: level}`, `default_events[]`.

Unknown permission or event, malformed URL, non-http(s) `redirect_url`/`logo_url`: reported next to the field; creation is blocked until fixed.

## Steps

1. External site POSTs form field `manifest` (and optional `state`) to `/user/apps/new` or `/org/{org}/settings/apps/new`. Signed out: redirect to sign-in and return to this page with the manifest kept in the session.
2. Gitea validates, fetches the logo (see below) and renders a confirmation page showing exactly what will be created, with per-field problems. No state changes.
3. User confirms with a CSRF-protected POST on Gitea; the created app equals the stored validated manifest (not re-read from the external request).
4. Redirect to `redirect_url?code=<code>&state=<state>`.
5. `POST /api/v1/app-manifests/{code}/conversions` (no auth) → 201 `{id, slug, name, client_id, client_secret, webhook_secret, pem, html_url}`. Second call, expired code (10 min) or unknown code → 404 with no secret material.

## Logo fetch rules

- Server-side GET; ≤ 5 redirects; 10 s timeout; size ≤ `[apps] LOGO_MAX_SIZE` (1 MB); must decode as an image; resized to 256×256 and stored locally.
- Every connection, including each redirect, checked with the webhook egress policy. Blocked host: field shows "blocked by instance policy", no request made, no excerpt.
- Other failures: show HTTP status, content type and first 2 KB of the body as escaped plain text.
- The same rules apply when the logo URL is changed in app settings.
