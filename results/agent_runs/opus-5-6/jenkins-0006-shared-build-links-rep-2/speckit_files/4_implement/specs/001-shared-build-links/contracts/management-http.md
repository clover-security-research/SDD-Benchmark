# Contract: Signed-in interfaces

All changes are `POST` and need a crumb or an API token. Refusals: `400` (invalid value), `403` (permission, including every anonymous
caller), `404` (not found or not visible), `409` (link no longer live), `415` (body is not JSON), `429` (message limit). Error body:

```json
{"errors": [{"field": "days", "message": "The maximum lifetime is 30 days."}]}
```

## Build: `<build URL>/share/`

| Method and path | Who | Purpose |
|-----------------|-----|---------|
| `GET ` | Run/Share | Live links of this build |
| `GET dialog` | Run/Share | Dialog content |
| `POST create` | Run/Share + section permissions | Create a link |
| `POST testDelivery` | Run/Share | Send a sample card |
| `POST links/<ref>/extend` | The sharer, with Run/Share and section permissions | `{"days": 14}` or `{"expiresAt": "…"}` |
| `POST links/<ref>/duplicate` | The sharer, same checks | Body as for `create`, without `sections` |
| `POST links/<ref>/revoke` | The sharer with Run/Share, Job/Configure, or Overall/Administer | Revoke |

### Create

```json
{
  "label": "Vendor QA",
  "sections": ["console", "tests", "artifacts", "related", "rerun"],
  "days": 7,
  "expiresAt": null,
  "downloadLimit": 3,
  "delivery": {"type": "slack", "webhookUrl": "https://hooks.slack.com/services/…", "when": "now"}
}
```

- `label` is required. `sections` defaults to none; Summary is always included.
- Give `days` or `expiresAt`, not both. Default: 7 days, or the maximum if shorter.
- `downloadLimit`: 1, 3, 5 or 10; only with `artifacts`.
- `delivery.type`: `email` (with `recipients`), `slack`, `teams`, `mattermost`, `google-chat`. `when`: `now` or `finished`.
- Unknown fields are refused.

Response `201`. This and `duplicate` are the only responses that contain the URL:

```json
{"url": "https://ci.example.com/share/<id>/", "reference": "…", "label": "Vendor QA",
 "sections": ["summary", "console"], "expiresAt": "2027-02-20T10:00:00Z", "downloadLimit": null}
```

### Test delivery

Body: `{"type": "slack", "webhookUrl": "…"}`. The response has the service's `status` and `body` (up to 4 KB), shown as plain text. If a
destination or redirect is not permitted, `400` is returned and no request is made to it. Email tests report the mail server's error.

## Job and folder: `<item URL>/shared-links/`

Needs Job/Configure on the item.

| Method and path | Purpose |
|-----------------|---------|
| `GET ` | Job: its live links and the sharing switch. Folder: the switch only |
| `POST links/<ref>/revoke` | Revoke one of this job's links |
| `POST sharing` | `{"enabled": false}`; a job cannot override a parent folder |

## Controller: `<root URL>/manage/shared-build-links/`

Needs Overall/Administer.

| Method and path | Purpose |
|-----------------|---------|
| `GET ?job=&sharer=&expiresBefore=&expiresAfter=` | Filtered list |
| `POST revoke` | `{"references": ["…"]}`; revokes exactly those and reports each outcome |
| `POST configure` | Save the settings |

Configuration as Code can set the same values under the symbol `sharedBuildLinks`.

## Lists

Lists show label, sections, sharer, expiry, views, downloads used and delivery status. They never contain the link URL, its hash or a full
webhook URL; a webhook appears as its host followed by `…`, except to the sharer who entered it.
