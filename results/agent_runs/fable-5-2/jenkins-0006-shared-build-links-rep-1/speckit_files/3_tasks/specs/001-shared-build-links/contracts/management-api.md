# Contract: Creating and managing links (authenticated)

All addresses here are ordinary Jenkins URLs on the main root URL. They require a signed-in user or API token. Requests from the anonymous user are refused with `403` even when anonymous holds Job/Read or Run/Share (FR-005). State-changing requests are `POST` and subject to the usual crumb rules. Links are identified by `ref` (16 hex characters), never by id.

## Build: `<build URL>/share/`

| Method | Path | Permission | Result |
|---|---|---|---|
| GET | `<build URL>/share/` | Run/Share | Page: Share dialog trigger and the build's live links |
| GET | `<build URL>/share/api/json` | Run/Share | The build's live links (list item schema below) |
| GET | `<build URL>/share/options` | Run/Share | Dialog data: per-section `{available, reasonUnavailable, explanation}`, lifetime presets, maximum expiry, whether the build is kept, whether email is available, the caller's own recent webhook URLs |
| POST | `<build URL>/share/create` | Run/Share + section rules | Create a link (FR-008) |
| POST | `<build URL>/share/testWebhook` | as for create | Send a sample card; body `{"webhook": url}`; returns `{"allowed": bool, "status": int|null, "body": string}` with `body` at most 2,000 characters |
| POST | `<build URL>/share/links/<ref>/extend` | the link's sharer + Run/Share + section rules | Body `{"days": int}` or `{"expires": date-or-instant}` |
| POST | `<build URL>/share/links/<ref>/revoke` | the link's sharer + Run/Share, or Job/Configure, or Overall/Administer | Revoke |
| POST | `<build URL>/share/links/<ref>/duplicate` | the link's sharer + Run/Share + section rules | Share again. Body `{"label": string}`; new link, same build and sections, own id, expiry and download count |

### `POST <build URL>/share/create`

Request (`application/json`):

```text
{
  "label": string,                       // required
  "sections": ["console","tests","artifacts","related","rerun"],   // optional, default []
  "days": 1|7|14|30,                     // one of days / expires; neither allowed only on a kept build
  "expires": "YYYY-MM-DD" | ISO-8601 instant,
  "downloadLimit": 1|3|5|10,             // optional
  "delivery": {                          // optional
    "emails": [string],
    "webhook": string,
    "whenFinished": boolean
  }
}
```

Response `201`:

```text
{ "url": string, "ref": string, "label": string, "sections": [string],
  "expires": instant|null, "keptBuild": boolean, "downloadLimit": int|null }
```

`url` is returned to the creator only, here and in list responses.

Errors (`application/json`, `{"error": code, "message": localised text}`); the same messages appear in the dialog and CLI:

| Status | Code | When |
|---|---|---|
| 400 | `label-required` | Label missing or blank |
| 400 | `lifetime-exceeds-maximum` | Expiry beyond the administrator's maximum, or in the past |
| 400 | `invalid-section` / `invalid-download-limit` / `invalid-email` | Unknown or malformed value |
| 403 | `section-not-permitted` | Artifacts without download permission; Re-run without Job/Build |
| 403 | `section-disabled` | Section switched off controller-wide |
| 403 | `destination-not-allowed` | Webhook not HTTPS, host not recognised or allow-listed, or an internal address |
| 403 | `sharing-disallowed` | Feature off, or sharing disallowed for the job or a folder |
| 403 | `not-authenticated` | Anonymous caller |
| 409 | `mail-not-configured` | Email requested with no configured mail sender |

### Link list item

```text
{ "ref": string, "label": string, "sections": [string], "sharer": user id,
  "created": instant, "expires": instant|null, "keptBuild": boolean,
  "views": long, "downloadsUsed": int, "downloadLimit": int|null,
  "deliveries": [ { "type": "email"|"webhook", "target": string, "status": "pending"|"sent"|"failed", "error": string|null } ],
  "url": string        // present only when the caller is this link's sharer
}
```

`target` is a recipient count for email, and the service name and host for a webhook. The full webhook URL is returned only to the user who entered it.

## Job: `<job URL>/sharedLinks/`

| Method | Path | Permission | Result |
|---|---|---|---|
| GET | `<job URL>/sharedLinks/` | Job/Configure | "Shared links" tab: every live link of the job with sharer, expiry and Revoke |
| POST | `<job URL>/sharedLinks/revoke` | Job/Configure | Body: `ref` (repeatable) |

Per-job switch: job configuration, "Don't allow sharing builds of this job". Per-folder switch: `<folder URL>/sharedBuildLinks/` (GET page, POST `configSubmit`), Item/Configure.

## Administrator: `manage/sharedBuildLinks/`

| Method | Path | Permission | Result |
|---|---|---|---|
| GET | `manage/sharedBuildLinks/` | Overall/Administer | Settings and the table of all links. Query filters: `job`, `sharer`, `expiresBefore`, `expiresAfter` |
| POST | `manage/sharedBuildLinks/configSubmit` | Overall/Administer | Save: enabled, maximum lifetime (1–180), sections available, allowed webhook hosts |
| POST | `manage/sharedBuildLinks/revoke` | Overall/Administer | Bulk revoke; body: `ref` (repeatable) |
