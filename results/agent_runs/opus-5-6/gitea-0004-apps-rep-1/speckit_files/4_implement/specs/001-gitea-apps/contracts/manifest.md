# Contract: App manifest

## Flow

1. Another site submits a browser form: POST `/-/apps/new`, or `/-/apps/new?owner=<organization>`, with form field `manifest` (JSON, at most 64 KB) and optional `state`.
2. Gitea answers 303 to `/-/apps/manifest/<opaque value>`. A signed-out user signs in and returns there.
3. The page shows owner, name, permissions, events, addresses, logo and the redirect target. Nothing has been created yet.
4. **Create app** creates the app and redirects to `redirect_url` with `code`, and `state` if given.
5. The site exchanges the code within 10 minutes: see [rest-api.md](rest-api.md#manifest-exchange).

The submission needs no sign-in, also under `REQUIRE_SIGNIN_VIEW`. It gets 429 when too many unclaimed manifests are waiting.

The owner must be the user or an organization they own. A manifest opened by one user is unavailable to others.

## Fields

| Field | Type | Required | Notes |
|---|---|---|---|
| `name` | string | no | Editable on the page |
| `url` | string | yes | Homepage |
| `redirect_url` | string | yes | Receives the code |
| `description` | string | no | |
| `logo_url` | string | no | Not in GitHub's format |
| `callback_urls` | string array | no | At most 10; defaults to `redirect_url` |
| `hook_attributes` | object | no | `url`, `active` (default true) |
| `public` | boolean | no | Default false |
| `default_permissions` | object | no | See [permissions.md](permissions.md) |
| `default_events` | string array | no | See [webhooks.md](webhooks.md) |

Other fields are ignored and listed on the page as not used, so GitHub manifests can be tried unchanged.

## Problems

Each unusable field shows the problem and received value beside it, as text, cut to 200 characters. The app cannot be created while a field other than the logo is invalid, or while the slug or name is taken. Content that is not JSON shows one error for the whole manifest.

## Logo messages

| Case | Shown |
|---|---|
| Destination or a redirect not allowed | "This address is not allowed." and nothing else |
| Reached but unusable | Reason, HTTP status and content type |
| Not reached | "The server could not be reached." or a timeout message |
| Too many redirects, too large, unsupported or broken image | That reason |

Response content is never shown. The app can still be created with the default logo.
