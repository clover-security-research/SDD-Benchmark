# Contract: Plans, personal folders, notes, report (OCS, session-authenticated)

Base: `/ocs/v2.php/apps/offboarding/api/v1`. All endpoints check permissions through `PlanPermissionService` before acting (see the permissions table in the spec). Failures use OCS status codes `400`, `403`, `404`, `409`.

| Method and path | Who | Purpose |
|---|---|---|
| `POST /plans` `{leaver, successor, lastWorkingDay, cutoffTime?, message?, cutOffNow?}` | Start permission | Create or update the open plan (FR-002). `201` or `200` |
| `GET /plans` | Admins, offboarding admins | List plans with status filters |
| `GET /plans/{id}` | See-a-plan permission | Plan with steps, personal count and size only (never names) |
| `PUT /plans/{id}` `{successor?, lastWorkingDay?, cutoffTime?}` | Start permission | Edit before cutoff; `409` after cutoff starts |
| `DELETE /plans/{id}` | Start permission | Cancel; `409` after cutoff starts |
| `POST /plans/{id}/retry` | Admins, offboarding admins | Resume from the failed step |
| `GET /plans/mine` | Leaver | The plan shown under **My offboarding** |
| `GET /plans/{id}/personal` | Leaver | Marked folders (names visible only to the leaver) |
| `PUT /plans/{id}/personal/{fileId}`, `DELETE /plans/{id}/personal/{fileId}` | Leaver | Mark or unmark; `409` after cutoff starts; `400` for home root or non-owned content |
| `GET /plans/{id}/personal/zip` | Leaver | Streams one ZIP of all personal folders |
| `PUT /plans/{id}/notes/{fileId}` `{body}`, `DELETE ...`, `GET /plans/{id}/notes?fileId=` | Leaver writes; successor reads non-personal | Notes |
| `GET /plans/{id}/report`, `GET /plans/{id}/report/pdf` | Successor, creator, offboarding admins | Report as JSON or PDF; never personal names |
| `GET /settings`, `PUT /settings` | Admins, delegated group | Team-lead toggle, default cutoff time, out-of-office template |
| `POST /reshare/{token}` | The original sharer | One-click *Re-share with successor* from the notification |

**Plan response shape**
```json
{
  "id": 1, "leaver": "ben", "successor": "ana", "lastWorkingDay": "2027-02-15",
  "cutoffAt": 1739642400, "status": "in_handover", "source": "manual",
  "personal": {"count": 2, "totalSize": 10485760},
  "steps": [{"name": "disable", "state": "pending"}],
  "attention": null, "failedStep": null, "failureReason": null
}
```

**Handover preview (WebDAV)**: a read-only collection `Handover from <leaver name>` appears at the root of `/remote.php/dav/files/<successor>/`. Write methods return `403`.
