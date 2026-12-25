# Contract: Management Addresses

These need a signed-in user. All changes are `POST` with the standard crumb; API tokens are exempt from the crumb as elsewhere in Jenkins. `<ref>` is the link's non-secret reference. If the feature is off, the build and job addresses return 404.

## Build: `<build URL>/share/`

| Request | Needs | Result |
|---|---|---|
| `GET /` | Run/Share | Share form and the build's live links |
| `POST /create` | Run/Share plus section permissions | `201`, see below |
| `POST /testWebhook` | Run/Share | `{"status": 404, "body": "..."}`, body up to 4 KB, displayed as text |
| `POST /links/<ref>/revoke` | Sharer with Run/Share, job owner or administrator | `204` |
| `POST /links/<ref>/extend` | The link's sharer with Run/Share and every section's permission | `200` with the new `expires` |
| `POST /links/<ref>/shareAgain` | Run/Share plus section permissions | As `create`; body as `create`, with missing `sections` and `downloadLimit` taken from the link. Never copies delivery |

### `POST /create`

```json
{
  "label": "Firmware 4.2 for Contoso",
  "sections": ["console", "artifacts"],
  "days": 7,
  "downloadLimit": 3,
  "delivery": [
    {"type": "email", "recipients": ["qa@example.com"], "when": "now"},
    {"type": "slack", "webhook": "https://hooks.slack.com/services/...", "when": "finished"},
    {"type": "mattermost", "recentWebhook": "<entry id>", "when": "now"}
  ]
}
```

- `sections` values: `console`, `tests`, `artifacts`, `related`, `rerun`. Unknown properties and values are rejected.
- Give either `days` or `expires` (ISO 8601 date-time), not both. If neither is given, 7 days or the maximum, whichever is shorter.
- `extend` accepts `days` or `expires`. `testWebhook` accepts `type` and either `webhook` or `recentWebhook`.

Response, `201` with `Cache-Control: no-store`:

```json
{"url": "https://ci.example.com/share/<id>/", "reference": "<ref>", "expires": "2027-02-01T12:00:00Z"}
```

This is the only response that contains the address.

### Errors

`{"error": "<code>", "message": "<localized text>", "field": "<name or null>"}`

| Status | Codes |
|---|---|
| 400 | `invalid_label`, `invalid_sections`, `invalid_expiry`, `invalid_limit`, `invalid_delivery`, `host_not_approved` |
| 403 | `not_allowed`, `section_not_allowed` |
| 404 | Build or link not found, or not visible to the user |
| 409 | `sharing_disabled`, `root_url_missing`, `section_unavailable`, `link_not_live` |
| 429 | `too_many_tests` |

## Job: `<job URL>/shared-links/`

Job/Configure. `GET /` lists the job's live links. `POST /links/<ref>/revoke` revokes one. The job switch is on the job's configuration page.

## Folder: `<folder URL>/sharing/`

Job/Configure on the folder. `GET /` shows the switch, and states when a parent folder has already turned sharing off. `POST /configure` changes it.

## Administration: `<root URL>/manage/shared-build-links/`

Overall/Administer.

| Request | Result |
|---|---|
| `GET /?job=&sharer=&expiresBefore=&state=` | Settings and all links; live ones by default |
| `POST /configure` | Saves settings |
| `POST /revoke` with repeated `ref` | Revokes the selection and reports the number revoked |

Lists contain references, never addresses, webhook addresses or email recipients.
