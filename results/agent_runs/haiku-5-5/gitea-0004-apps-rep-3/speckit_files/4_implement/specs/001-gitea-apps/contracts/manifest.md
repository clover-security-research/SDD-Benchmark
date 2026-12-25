# Contract: app manifest flow

**Feature**: `001-gitea-apps` | Covers FR-022 to FR-025, US6

A developer's site sends an app definition to the instance. The developer reviews it, confirms,
and the site exchanges a one-time code for the credentials.

## 1. Submit (from the developer's site)

- A `POST` form to the instance's manifest page, with a `manifest` field holding JSON, and a
  `redirect` target. The developer's browser must be signed in to the instance (FR-022).
- Manifest fields: `name`, `url` (homepage), `description`, `logo` (link), `hook_attributes`
  (`url`, `active`), `redirect_url`, `callback_urls`, `public`, `default_permissions`,
  `default_events`.
- The logo is downloaded at this point (FR-025). Problems are reported with the page (step 2).
- Missing or malformed JSON returns an error page, not a confirmation (no app is created).

## 2. Confirm page

- Shows the app exactly as it will be created: name, homepage, description, logo preview,
  webhook settings, callback links, visibility, permissions and events (FR-022, US6 scenario 1).
- A field that cannot be used is shown next to that field with the problem (FR-024). For the
  logo this includes the HTTP status, the content type and the first 2 KB of the response
  (FR-024, US6 scenario 5).
- A logo that cannot be fetched, or exceeds 1 MB, or redirects more than five times blocks the
  confirmation. No app is created (edge case "Logo host unreachable or too large").
- Confirming is a `POST` from this page. It creates the app, its bot account and its first key
  (FR-023), and redirects to `redirect_url` with `code=<one-time code>` valid for 10 minutes.

## 3. Exchange (from the developer's site, server to server)

- `POST /api/v1/app-manifests/{code}/conversions` with no credentials. The code is the only
  credential (US6 scenario 3).
- Success (201): `id`, `slug`, `name`, `client_id`, `client_secret`, `webhook_secret`, `pem`
  (the private key, returned only here).
- A code that is used, expired or unknown is refused with 404 and returns no credentials
  (FR-023, US6 scenario 4). The refusal is the same for used and expired codes.

## Logo fetch rules

- Up to five redirects, 10-second timeout, 1 MB limit (FR-025).
- The target host must pass the same allowlist as webhook targets (`setting.Webhook.AllowedHostList`).
  The allowlist blocks requests to internal addresses unless an operator allowed them.
- The image is resized to 256×256 and stored on the instance (FR-025). The app directory serves
  the stored copy, not the third-party URL (US6 scenario 6).
- When an owner later changes the logo URL and the fetch fails, the previously stored logo is kept
  (edge case "Logo host unreachable or too large").
