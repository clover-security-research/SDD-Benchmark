# Contract: Manifest flow ("Create on Gitea")

**Feature**: [spec.md](../spec.md) | **Research**: [R10](../research.md), [R11](../research.md)

## Steps

1. **Submit.** The developer's site sends the signed-in user's browser to the instance
   with a manifest. The manifest is a JSON document in a form field named `manifest`.
   The instance validates it and stores it in the user's web session. Nothing is
   created (FR-028).
2. **Confirm page.** The instance shows the app as it will be created: name, slug,
   homepage, description, logo, webhook URL, callback URLs, permissions and events, with
   visibility. Problems are shown next to the field that caused them (FR-032). The logo
   is fetched and checked here, not at submit time (R11).
3. **Confirm.** The user posts the confirmation. The instance creates the app, its bot
   account and its first key, and then issues a single-use code. The browser is
   redirected to the manifest's `redirect_url` with `code=<code>` (FR-029).
4. **Exchange.** The developer's server posts the code to the exchange endpoint. The
   response carries the App ID, client ID and secret, webhook secret and the private key
   (PEM). The private key is returned only here (FR-030).

## Manifest fields

| Field | Required | Rule |
|---|---|---|
| `name` | yes | 1 to 64 characters after trimming |
| `url` | yes | absolute http(s) URL, the app's homepage |
| `description` | no | bounded length |
| `logo` | no | absolute http(s) URL; fetched and resized to 256×256 (FR-031) |
| `hook_attributes.url` | no | absolute http(s) URL; empty disables deliveries |
| `hook_attributes.secret` | no | becomes the webhook secret |
| `redirect_url` | yes | absolute http(s) URL; the code is sent here |
| `callback_urls` | no | absolute http(s) URLs for the authorization flow |
| `public` | no | default false (private) |
| `default_permissions` | no | map of category → level (FR-035) |
| `default_events` | no | subset of the subscribable events (FR-023) |

The slug is derived from the name and must be unique across the instance (FR-005). If
the derived slug is taken, the confirmation page asks for another one and does not pick
one silently.

## Logo rules

- Up to five redirects, a 10-second timeout and a 1 MB limit (FR-031).
- Must be an image. A non-image, an oversize response, a timeout or too many redirects
  is a field error.
- Field errors include what the instance received: HTTP status, content type and the
  first 2 KB of the response (FR-032).
- There is no fallback logo. The app is not created until the developer fixes the
  manifest or the user removes the logo (edge case).
- Refused addresses are reported with the `[security] ALLOWED_HOST_LIST` setting named,
  so the administrator knows what to change (R11).

## Code exchange

- The code is 10 minutes old at most and single-use (FR-030).
- A used, expired or unknown code is refused with the same message, so the response does
  not reveal which case applies.
- Two concurrent exchanges of one code: exactly one succeeds (edge case). The second
  gets the refusal above.
- The exchange is audited (FR-036).

## Failure states

- Session expired before confirmation: the user is sent back to the manifest page with
  the same message as a refused manifest. Nothing has been created.
- Logo problem found after confirmation is not possible by design: the logo is fetched
  on the confirmation page, so a valid confirmation has a valid logo.
