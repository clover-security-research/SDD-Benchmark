# Scan to me API

Conventions: [README.md](README.md).

## For devices

Every request is checked for: service token with `files:files:read` and `files:files:write` (or full scope), account enabled, Scan to me switched on, recipient still allowed. Otherwise `403 scan_not_available`. A token without the file scopes is already refused by the scope check of the server, with `403` and no error code.

### Deliver: `POST /scan/files`

`multipart/form-data`:

| Field | Notes |
|---|---|
| `recipient` | Username or badge number |
| `recipientType` | `username`, `badge` or `any` (default) |
| `visitId` | Empty for the first scan after a person was entered. Then the value from the answer |
| `fileName` | Suggested name. Must not contain path separators |
| `file` | The document |

`201`:

```json
{
  "visitId": "f3c1…", "visitExpiresAt": 1798244100, "recipientDisplayName": "Dr. Leyla Aydin",
  "scan": {"id": "9ab0…", "name": "Scan 2026-12-26 (2).pdf", "size": 184320, "mimetype": "application/pdf", "createdAt": 1798243200, "hasPreview": true}
}
```

| Status | Meaning |
|---|---|
| `404 recipient_unknown` | Unknown, ambiguous, not allowed, disabled, never signed in, or a service account. Always the same answer |
| `409 visit_ended` | The visit is over or belongs to another token or person. Ask for the person again |
| `400 invalid_file_name`, `400 file_missing` | |
| `422 not_stored` | The scan could not be stored, for example because of quota or an upload rule. No reason, and nothing is left behind |
| `429 rate_limited` | Too many unknown recipients with this token |

### Current visit

| Method and path | Answer |
|---|---|
| `GET /scan/visits/{visitId}/files` | At most the 5 most recent scans, as `scan` above |
| `GET /scan/visits/{visitId}/files/{scanId}/preview` | Image, at most 512 × 512 pixels |
| `GET /scan/visits/{visitId}/files/{scanId}/content` | The file, for *Print again* |
| `DELETE /scan/visits/{visitId}` | End the visit. Also `200` if it was already over |

`404 not_found` for an unknown, ended or foreign visit and for a scan that was changed, moved out of the person's files or deleted. Folder names, file IDs and counts are never returned.

Devices must end the visit when the person leaves, or before asking for another person.

## For people

| Method and path | Caller | Purpose |
|---|---|---|
| `GET /scans-folder` | the person | `path`, `isDefault`, `isShared` |
| `PUT /scans-folder` `{"path"}` | the person | `400 folder_not_owned` for received, external or team folders |
| `DELETE /scans-folder` | the person | Back to `/Scans` |
| `GET /badge` | the person | Own number |
| `DELETE /badge` | the person | Remove own number |
| `GET /users/{userId}/badge` | IA, delegated *Users* admin | Read |
| `PUT /users/{userId}/badge` `{"number"}` | IA, delegated *Users* admin, confirm | `409 badge_taken`, without naming the other person |
| `DELETE /users/{userId}/badge` | IA, delegated *Users* admin | Remove |

Delegated *Users* admins get `403 forbidden` for the badge of an instance admin.
