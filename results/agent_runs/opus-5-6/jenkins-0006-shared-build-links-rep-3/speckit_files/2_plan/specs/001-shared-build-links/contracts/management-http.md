# Contract: Management HTTP

For signed-in users. Every state change is `POST` and needs a crumb, or an API token, as elsewhere in Jenkins. Responses never contain a link's URL except the response to creating it, and never a full webhook address.

## Build: `<build URL>/share/`

Everything here requires that the user may share the build (research R7). Otherwise 403; anonymous users are treated as not permitted.

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Live links of this build, and the user's own ended links |
| GET | `/dialog` | Dialog content, loaded when opened |
| GET | `/api/json` | The build's links |
| POST | `/create` | Create a link |
| POST | `/again` | Share again |
| POST | `/extend` | Extend own live link |
| POST | `/revoke` | Revoke own link |
| POST | `/test` | Send a sample card |

### `POST /create`

| Parameter | Rules |
|---|---|
| `label` | Required, 1–100 characters |
| `section` | Repeatable: `console`, `tests`, `artifacts`, `related`, `rerun` |
| `days` | Whole number, 1 to the maximum |
| `expires` | `YYYY-MM-DD`, instead of `days`. Exactly one is required |
| `downloads` | 1, 3, 5 or 10. Only with `artifacts` |
| `email` | Repeatable, up to 20 |
| `webhookType`, `webhookUrl` | Both or neither |
| `recentWebhook` | Id of a recent entry, instead of `webhookUrl` |
| `sendWhen` | `now` (default) or `finished`. `finished` only for a running build |

Response 201:

```json
{ "reference": "SL-9f2c4b7a1d3e5f60", "url": "https://ci.example.com/share/…/", "expiresAt": "2027-01-02T10:15:00Z", "sections": ["summary", "console"] }
```

Errors create nothing: 400 `{ "errors": [{ "field": "days", "message": "…" }] }` for invalid input, 403 for a section the user may not grant, 409 when sharing is off or no Jenkins URL is configured.

### Others

| Path | Parameters | Notes |
|---|---|---|
| `/again` | `reference`, plus those of `/create` except `section` and `downloads`, which are copied | All copied sections are checked again |
| `/extend` | `reference`, and `days` or `expires` | Counted from now. 409 if not live. 403 if not the sharer or a section may no longer be granted |
| `/revoke` | `reference` | Idempotent |
| `/test` | `webhookType`, and `webhookUrl` or `recentWebhook` | Returns `{ "status": 200, "body": "…", "truncated": false }`, body up to 4 KB, displayed as text. 429 after 10 per minute. 400 if the destination is not approved; no request is made |

A `reference` that belongs to another build is 404.

## Job and folder: `<item URL>/shared-links/`

Requires Item/Configure. Shown as a tab in the new job page and a sidebar item otherwise.

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Live links in the job, or in all jobs under the folder |
| POST | `/revoke` | `reference`, repeatable |
| POST | `/setting` | Folders only: `disabled=true` or `false` |

A folder list includes only jobs on which the user also has Item/Configure.

## Controller: `<root URL>/manage/shared-build-links/`

Requires Overall/Administer.

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | All links. Filters: `job`, `sharer`, `expiresBefore`, `expiresAfter`, `state` |
| POST | `/revoke` | `reference`, repeatable |

## Listed fields

`reference`, `label`, `sections`, `sharer`, `createdAt`, `expiresAt`, `views`, `downloadsUsed`, `downloadLimit`, `deliveries` (`type`, `status`, `attempts`), and in job and controller lists `job` and `build`.

## Configuration as Code

```yaml
security:
  sharedBuildLinks:
    enabled: true
    maxLifetimeDays: 14
    sharers: EXPLICIT_PERMISSION
    enabledSections: [CONSOLE, TESTS, ARTIFACTS]
    approvedWebhookHosts: ["chat.example.com:8443"]
```
