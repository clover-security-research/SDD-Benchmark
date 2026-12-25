# Contract: Web routes and manifest

## Pages (signed-in unless noted)
| Route | Purpose |
|---|---|
| `/user/settings/apps`, `/-/org/{org}/settings/apps` | Register and manage apps, keys, webhook, deliveries |
| `/user/settings/apps/authorized` | Authorized apps (revocation) |
| `/apps` | Public directory |
| `/apps/{slug}/installations/new` | Install: choose account, review permissions and events, choose selection |
| `/{owner}/settings/installations/{id}` | Selection, suspend, uninstall, approve **Updated** |
| `/{owner}/{repo}/settings/apps` | Repository Apps tab and request app |
| `/-/admin/apps` | Site admin Apps page |

After install the browser is redirected to a registered callback URL with `installation_id`.

## Manifest
`POST /settings/apps/new` and `POST /organizations/{org}/settings/apps/new`, form field `manifest` (JSON), optional `state`. Creates nothing; renders confirmation.

```json
{
  "name": "string", "url": "https://...", "description": "string",
  "logo_url": "https://...",
  "hook_attributes": {"url": "https://...", "active": true},
  "redirect_url": "https://...", "callback_urls": ["https://..."],
  "public": false,
  "default_permissions": {"issues": "write", "contents": "read"},
  "default_events": ["push", "issues"]
}
```

Confirmation page: problems shown next to the field with the received value (plain text). Logo problems (status, content type, first 2 KB for permitted hosts and text) do not block; other field problems block. **Create app** (CSRF-protected POST) creates the app and first key, then redirects to `redirect_url?code=<code>[&state=<state>]`. The code is single-use and valid for 10 minutes and is exchanged at `POST /api/v1/app-manifests/{code}/conversions`. Organization route requires organization ownership, otherwise 403.
