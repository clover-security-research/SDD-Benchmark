# Contract: App manifest

## Submission

Third-party page posts a browser form (cross-site allowed, no sign-in needed for this step):

```text
POST /user/settings/apps/manifest          (owner = the signed-in user, resolved on confirmation)
POST /org/{org}/settings/apps/manifest     (owner = organization {org})
Content-Type: application/x-www-form-urlencoded
manifest=<JSON>&state=<opaque, ≤ 1024 bytes>
```

Response: `303 See Other` to `/user/settings/apps/manifest/{uuid}` (or the org equivalent). Manifest larger than 64 * 1024 bytes or not JSON → 400 page.

## Manifest JSON

| Field | Type | Rules |
|---|---|---|
| `name` | string | required, 1–34 chars, unique; slug derived |
| `url` | string | required homepage, http(s) |
| `description` | string | optional |
| `logo_url` | string | optional; fetched per spec FR-040 |
| `hook_attributes` | `{url, active}` | url must pass webhook host policy |
| `redirect_url` | string | required, http(s); the "credentials will be sent to" host |
| `callback_urls` | [string] | ≤ 10, http(s) or custom scheme allowed by OAuth2 rules |
| `public` | bool | default false |
| `default_permissions` | `{category: level}` | known categories/levels only |
| `default_events` | [string] | subscribable events only, each needs its permission |

Unknown top-level fields are ignored. Each invalid field is reported on the confirmation page next to the field with the received value (FR-038); the **Create** button is disabled while any problem exists.

## Confirmation

`GET .../apps/manifest/{uuid}` requires sign-in and, for an org, org ownership. Shows name, homepage, description, logo (served from Gitea), permissions, events, visibility, owning account and the `redirect_url` host. Logo problems show HTTP status, content type and reason only.

`POST .../apps/manifest/{uuid}` (normal cross-origin protection) creates app, bot account and first key, deletes the draft, redirects `302` to `redirect_url?code=<code>&state=<state>`.

## Conversion

`POST /api/v1/app-manifests/{code}/conversions` → `201`:

```json
{ "id": 12, "slug": "releasedesk", "name": "ReleaseDesk", "owner": {...}, "client_id": "...",
  "client_secret": "...", "webhook_secret": "...", "pem": "-----BEGIN RSA PRIVATE KEY-----...",
  "permissions": {...}, "events": [...], "html_url": "..." }
```

Second use or after 10 minutes → `404`.
