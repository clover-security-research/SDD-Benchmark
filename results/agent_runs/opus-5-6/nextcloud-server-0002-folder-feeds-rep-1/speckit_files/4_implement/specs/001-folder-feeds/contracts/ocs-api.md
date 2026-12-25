# Contract: Authenticated API

Base: `/ocs/v2.php/apps/files/api/v1`. OCS format, `OCS-APIRequest: true`. Implemented by `FeedsController`, `LinksController` and `FeedSettingsController`. After implementation `apps/files/openapi.json` is generated from the controllers and becomes the reference.

## Rules for all operations

1. Feature switched off → `403`, before anything is looked up.
2. Not logged in → `401`. Public share access gives no rights here.
3. **Membership is checked next, before input is validated.** A feed or folder the person is not a member for gives the same `404` as one that does not exist, with an identical body.
4. Errors carry `{"error": "<code>", "message": "<translated text>"}`.
5. Token scope `files:files:write` for writing, as for the app's other controllers.
6. `POST /feeds` and `POST /links`: `UserRateLimit` of 120 per hour.

## Feed object

```json
{
  "id": 12, "folderId": 345, "name": "Nightly report",
  "url": "https://files.example.com/reports/latest.pdf", "sourceHost": "files.example.com",
  "fileId": 678, "fileName": "report.pdf",
  "schedule": {"type": "daily", "time": "06:00", "day": null, "timezone": "Europe/Berlin"},
  "auth": {"type": "basic", "saved": true},
  "triggerUrl": null, "hasSigningSecret": false,
  "state": "active", "pauseReason": null, "failures": 0,
  "creator": {"id": "jakob", "displayName": "Jakob", "active": true},
  "lastRun": {"time": 1798092000, "result": "updated", "reason": null, "message": null, "size": 1048576},
  "nextRun": 1798178400, "currentRun": null,
  "revision": 3
}
```

- `url` is visible to members, who can edit it. Sign-in details and signing secret are never returned, including the user name.
- `triggerUrl` is set only for *When triggered* feeds.
- `currentRun`: `null`, `"waiting"` or `"running"`.

## Feeds

| Operation | Body | Success | Errors |
|-----------|------|---------|--------|
| `GET /feeds?folderId=345` | | `200` `{"supported": true, "feeds": [Feed], "timezone": "Europe/Berlin"}` | `404` |
| `POST /feeds` | below | `201` Feed; first run queued | `400`, `404`, `422 feeds_not_supported` |
| `PUT /feeds/{id}` | below, plus `revision` | `200` Feed | `400`, `404`, `409`, `422`, `423` |
| `DELETE /feeds/{id}` | | `200`; the file stays | `404` |
| `POST /feeds/{id}/run` | | `202` Feed | `404`, `409 paused` |
| `POST /feeds/{id}/pause` | | `200` Feed | `404` |
| `POST /feeds/{id}/resume` | | `200` Feed, perhaps with a new creator | `404`, `422 feeds_not_supported` |
| `POST /feeds/{id}/trigger-url` | | `200` Feed with a new `triggerUrl`; the old one stops working at once | `404`, `409 not_triggered` |

In a folder without feed support, `GET` answers `{"supported": false, "feeds": [], "timezone": …}`. `timezone` is the zone that schedules set by the current person will have; the dialog shows it.

**Create and edit**

| Field | Create | Edit |
|-------|--------|------|
| `folderId` | required | not accepted |
| `url` | required | omitted = keep |
| `name` | optional; default from the file name | omitted = keep |
| `fileName` | send only if the user changed the suggestion | omitted = keep; renames the file |
| `schedule` | required: `type`, `time`, `day`. The zone is taken from the person's settings | omitted = keep, including the zone |
| `auth` | `{"type":"none"}`, `{"type":"basic","user":…,"password":…}` or `{"type":"token","token":…}` | omitted = keep |
| `signingSecret` | optional, only when triggered | omitted = keep, `null` = remove |

| Code | Status | When |
|------|--------|------|
| `address_not_allowed` | 400 | "This address can't be reached from Nextcloud"; the same for refused and unknown hosts |
| `credentials_in_url` | 400 | URL contains a user name or password; points to the sign-in fields |
| `invalid_url`, `invalid_file_name`, `invalid_schedule`, `invalid_signing_secret` | 400 | |
| `credentials_required` | 422 | URL now at a different source, details are saved, and `auth` is missing |
| `name_taken` | 409 | Another file has the new file name |
| `conflict` | 409 | `revision` is outdated; reload and try again |
| `file_locked` | 423 | File cannot be renamed now |

## Links

| Operation | Body | Success | Errors |
|-----------|------|---------|--------|
| `POST /links` | `folderId`, `url`, optional `fileName` and `auth` as above | `202` Link | `400`, `403 no_upload_permission` if the folder is visible but read-only, else `404` |
| `GET /links?folderId=345` | | `200` `[Link]`, only the person's own | `404` |

Link: `{"id": 5, "folderId": 345, "fileName": "plan.pdf", "sourceHost": "files.example.com", "state": "running", "received": 1048576, "expected": 4194304}`. `expected` is `null` when the source gives no size. A finished link disappears from the list; the result arrives as a notification.

## Settings (admins only)

| Operation | Body | Success | Errors |
|-----------|------|---------|--------|
| `PUT /feeds-settings` | any of `linksEnabled`, `feedsEnabled`, `internalHosts` (list), `maxFileSize`, `dailyBudget` (bytes), `minInterval` (seconds) | `200` all settings | `400` with `field` and, for hosts, the invalid `entry`; nothing is saved |

Requires password confirmation. Current values reach the form as initial state.

## Capabilities

`files.links` (bool) and `files.feeds` (bool), for logged-in users. The interface shows the features only when true.
