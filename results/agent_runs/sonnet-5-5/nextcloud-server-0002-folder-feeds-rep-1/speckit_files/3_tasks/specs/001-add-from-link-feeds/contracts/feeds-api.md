# Contract: Feeds management API (OCS)

Base: `/ocs/v2.php/apps/files/api/v1/feeds`, authenticated, `OCS-APIRequest: true`, CSRF per OCS rules. Every call first verifies the caller can add files to the folder (current shares); failure → 403 (404 if folder not visible), revealing nothing about feeds or trigger URLs. Public-link/guest sessions are always refused.

| Method & path | Purpose | Success |
|---|---|---|
| `POST /validate` `{url}` | Check address and suggest file name | 200 `{valid, suggestedName, classification}`; invalid → 400 with generic message only |
| `POST /links` `{folderId, url, name?, auth?}` | One-off Add from link | 202 `{id}` |
| `GET ?folderId=` | List feeds of folder | 200 `[Feed]` |
| `POST` `{folderId, url, name?, auth?, schedule, signingSecret?}` | Create feed, first run queued | 201 `Feed` |
| `GET /{id}` | Feed and last run state | 200 `Feed` |
| `PUT /{id}` | Edit (url, name, schedule, auth, signingSecret) | 200 `Feed` |
| `DELETE /{id}` | Delete | 200 |
| `POST /{id}/run` | Run now (active feeds only) | 202; 409 if paused/running-queued |
| `POST /{id}/pause` / `POST /{id}/resume` | Pause / resume (resumer becomes creator) | 200 `Feed` |

Create/link requests for team folders, external storage, encrypted folders → 400 `unsupported_folder`.

`Feed` JSON: `id, folderId, name, host, urlDisplay (no userinfo), schedule{type,time,weekday}, fileName, fileId, classification, auth{type} | null, hasSigningSecret, triggerUrl (triggered only), paused, pauseReason, creator{id,displayName}, lastRun{time,result,size}, nextRun, versioningAvailable`. Credentials and secrets are never returned. Edit rules: auth omitted = keep (only if origin unchanged), `auth: {type: "none"}` removes, new details replace.

Admin: `PUT /ocs/v2.php/apps/files/api/v1/feeds/settings` (admin only) with the six settings; out-of-range → 400; each change emits an audit event. Capability `files.feeds` = `{addFromLink, feeds}` booleans.
