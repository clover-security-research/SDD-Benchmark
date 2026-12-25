# Contract: App manifest

A developer's website posts a manifest to start the **Create on Gitea** flow (FR-033 to FR-038). The flow is browser-based, so the manifest is submitted as a form POST, and the code exchange is a server-to-server call.

## 1. Submit manifest (browser form POST)

`POST /apps/new` from the developer's website, form field `manifest` containing JSON, plus `redirect` (the page to return to after creation, which must match the manifest's `redirect_url`).

The developer must be signed in. Without a session they are sent to sign-in first, and the manifest is kept for that flow only (no app is created until confirmation).

### Manifest fields

| Field | Required | Rules |
|-------|----------|-------|
| `name` | yes | Name of the app; also suggests the slug |
| `url` | yes | Homepage, absolute `https` or `http` URL |
| `description` | no | Shown in the directory |
| `redirect_url` | yes | Absolute URL; receives the one-time code (FR-034) |
| `callback_urls` | no | Absolute URLs for OAuth2 authorization |
| `hook_attributes` | no | `{ "url": absolute URL, "active": bool }` for the app webhook |
| `public` | no | Boolean, default `false` (private) |
| `default_permissions` | no | Same keys as the app permissions |
| `default_events` | no | Subset of the subscribable events |
| `logo_url` | no | Image URL; fetched and stored when the confirmation page is prepared (FR-037) |

### Confirmation page

Before anything is created, the confirmation page shows the app as it will be created, with the logo. Each unusable field is shown next to the field with the value Gitea received (FR-036). A bad logo is shown next to the logo field with the HTTP status, the content type and the first 2 KB of the response (FR-038). The app can still be created without a logo when the logo is the only problem (spec edge case).

Closing the page without confirming creates nothing and issues no code (spec edge case).

## 2. Confirm (browser)

On confirmation, Gitea creates the app, its bot account and its first key, and redirects the browser to `redirect_url` with `?code=<one-time-code>` (FR-034). The code expires 10 minutes later.

## 3. Exchange code (server-to-server)

`POST /api/v1/app-manifests/{code}/conversions`, no authentication.

**201** with:

```json
{
  "id": 42,
  "slug": "releasedesk",
  "name": "ReleaseDesk",
  "client_id": "...",
  "client_secret": "...",
  "webhook_secret": "...",
  "pem": "-----BEGIN PRIVATE KEY-----..."
}
```

The private key (`pem`) is returned here and nowhere else (FR-004, FR-035). The exchange succeeds once.

Errors:

- **404** for an unknown code
- **410** for a code already used or older than 10 minutes (spec User Story 6 scenario 4)

Exchange by a different client than the one that received the code is accepted, as the spec states.
