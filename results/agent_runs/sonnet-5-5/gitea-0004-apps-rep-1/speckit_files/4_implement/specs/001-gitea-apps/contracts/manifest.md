# Contract: App manifest

**Submit**: `POST /apps/new/manifest` (user) or `POST /org/{org}/settings/apps/new/manifest`. Form field `manifest` holds JSON. Requires a signed-in user, otherwise a sign-in prompt returns to the confirmation page. The response is a confirmation page, nothing is created.

```json
{
  "name": "ReleaseDesk", "url": "https://…", "description": "…", "logo_url": "https://…/logo.png",
  "hook_attributes": {"url": "https://…/hook", "active": true},
  "redirect_url": "https://…/after", "callback_urls": ["https://…/cb"],
  "public": false,
  "default_permissions": {"contents": "read", "issues": "write"},
  "default_events": ["push", "pull_request"]
}
```

Required: `name`, `url`, `redirect_url`. The confirmation page names the owner account, shows the stored logo copy and lists problems next to each field with the received value. A failed logo shows HTTP status, content type and first 2 KB as plain text, only for permitted hosts, and the app can still be created without a logo.

**Confirm**: `POST /apps/new/manifest/confirm` with CSRF token creates the app and first key, then redirects to `redirect_url?code=<code>`.

**Exchange**: `POST /api/v1/app/manifests/{code}/conversions` returns `{id, slug, client_id, client_secret, webhook_secret, pem}`. The code works once and for 10 minutes. A second use or an expired code returns 404.

**Logo limits**: 10 s, 5 redirects, 1 MB (`[apps] LOGO_MAX_SIZE`), every hop checked against `[security] ALLOWED_HOST_LIST`, resized to 256×256.
