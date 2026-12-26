# Contract: App Manifest

The PRD's field list (section 7.2) was not available; names follow GitHub (**PRD-check**).

## Submit

`POST /-/apps/manifest`, or `POST /-/apps/manifest?organization=<name>`, `application/x-www-form-urlencoded`, at most 64 KiB. Fields: `manifest` (JSON) and optional `state` (returned unchanged). No cookie is needed. Nothing is created or stored by this request.

| Key | Required | Rules |
|---|---|---|
| `name` | yes | at most 100 characters |
| `slug` | no | derived from the name when missing |
| `url` | yes | homepage |
| `redirect_url` | yes | receives the code |
| `callback_urls` | no | up to 10 |
| `description` | no | |
| `logo_url` | no | |
| `public` | no | default false |
| `hook_attributes.url`, `hook_attributes.active` | no | active defaults to true; URL required when active |
| `default_permissions` | no | category to `read` or `write` |
| `default_events` | no | subscription names from [webhooks](webhooks.md) |

URLs must be http or https, without credentials. Unknown top-level keys, permissions, levels and events are shown as problems. Problems appear next to their field with the received value as escaped text, and **Create app** is disabled until the manifest is corrected and submitted again. A logo problem does not block creation.

## Confirm

The user sees owner, permissions, events, webhook, callback and redirect addresses. **Create app** submits only the draft id, then redirects (303) to:

```text
<redirect_url>?<existing query>&code=<code>&state=<state>
```

## Exchange

`POST /api/v1/app-manifests/{code}/conversions` within 10 minutes, once. Unknown, used, concurrent and late requests all give 404. See the [REST contract](rest-api.md#apps-and-manifests).
