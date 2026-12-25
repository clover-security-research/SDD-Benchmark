# Contract: Feeds and Add from Link API (signed-in users)

**Feature**: `001-add-link-feeds` | **Covers**: FR-001 to FR-021, FR-030 to FR-033, FR-040 to FR-043, FR-045 | **Plan**: [../plan.md](../plan.md)

Used by the Files app frontend for signed-in users. Base path: `/ocs/v2.php/apps/files_feeds/api/v1`. Requests and responses are JSON. Every request needs the standard OCS headers (`OCS-APIRequest: true`).

## Common rules

- Every endpoint that takes a folder or feed checks the caller's upload permission on the folder **before** the operation (AGENTS.md; FR-040). There is no UI-only check.
- Public share sessions are not authorised here: the controller does not carry `#[PublicPage]`, and requests from public share sessions get `403` (FR-045).
- Responses never include `auth_secret`, `signing_secret`, or the saved username (FR-031). They return `has_sign_in: bool` and `has_signing_secret: bool`.
- Feed objects expose the trigger address only when the caller can manage feeds (FR-029). Since every folder member with upload permission can manage feeds, the trigger address is visible to them.

## Feed object

```json
{
  "id": 12,
  "folderId": 345,
  "fileId": 9001,
  "name": "Nightly report.pdf",
  "sourceHost": "builds.example.com",
  "schedule": { "type": "daily", "time": "02:30", "weekday": null },
  "paused": false,
  "pausedReason": null,
  "creator": { "uid": "jakob", "displayName": "Jakob" },
  "auth": { "type": "basic", "hasSavedSignIn": true },
  "hasSigningSecret": false,
  "triggerAddress": "https://cloud.example.com/index.php/apps/files_feeds/trigger/12",
  "nextRunAt": 1767229800,
  "lastRun": { "at": 1767143400, "result": "updated", "bytes": 1048576, "reason": null },
  "consecutiveFailures": 0
}
```

`triggerAddress` is `null` for scheduled-only feeds.

## Endpoints

| Method | Path | Purpose | Requirements |
|--------|------|---------|--------------|
| `POST` | `/folders/{folderId}/links/check` | Check an address as the user types (FR-006). Body: `{ "url": "..." }`. Returns `{ "ok": true, "suggestedName": "report.pdf", "size": 2048, "internal": false }` or `{ "ok": false, "reason": "..." }`. Performs a HEAD-style check; no file is written. | Upload permission on folder. |
| `POST` | `/folders/{folderId}/links` | Add from link (FR-001 to FR-005). Body: `{ "url", "name", "signIn"? }`. Returns `202` with a run ID; the download runs in the background. | Upload permission. Feature and add switch enabled. |
| `GET` | `/folders/{folderId}/feeds` | List feeds of the folder (FR-019). | Upload permission. |
| `POST` | `/folders/{folderId}/feeds` | Create feed (FR-007, FR-011). Body: `{ "url", "name", "schedule", "signIn"?, "signingSecret"? }`. Starts the first run. | Upload permission. Folder is not a Team folder or external mount (FR-007). Feed switch on. |
| `GET` | `/feeds/{id}` | One feed, plus the last 20 runs. | Upload permission on the feed's folder. |
| `PUT` | `/feeds/{id}` | Edit name, URL, schedule, sign-in, signing secret (FR-012, FR-032). Sign-in fields: omitted keeps the saved value, `{ "type": "none" }` removes it, a new object replaces it. | Upload permission on the feed's folder. |
| `POST` | `/feeds/{id}/run` | Run now (FR-020: queued if a run is active). | Upload permission. Feed not paused (FR-048). |
| `POST` | `/feeds/{id}/pause` | Pause. | Upload permission. |
| `POST` | `/feeds/{id}/resume` | Resume; the caller becomes creator (FR-041). | Upload permission. |
| `DELETE` | `/feeds/{id}` | Delete the feed and its schedule; the kept file stays (FR-042). | Upload permission. |

All write endpoints record an Activity entry and an audit event (FR-055, FR-056). Sign-in changes are recorded as "sign-in changed" with no values.

## Errors

| Status | When |
|--------|------|
| `400` | Invalid body, unsupported scheme (only `http`/`https` allowed, FR-001), schedule more frequent than the minimum (FR-010). |
| `403` | No upload permission on the folder; caller is a public share session; feature off. |
| `404` | Folder or feed not found, or not visible to the caller. |
| `409` | Feed paused and a run was requested; or a name collision that cannot be resolved (should not happen, FR-003 resolves it). |
| `422` | Address refused by the rules (FR-035), with the reason "This address can't be reached from Nextcloud" for private hosts. |

## Address check response reasons (fixed strings)

- `Only http and https addresses can be used.`
- `This address can't be reached from Nextcloud` (private host not on the internal hosts list, FR-035)
- `This file is larger than the administrator's limit of {limit}.` (FR-004)
- `The daily download budget is used up. It resets at midnight UTC.` (FR-049)

## Administration settings

Settings are managed through the declarative admin form (research §9). The administration settings page is the only write path; the form uses the platform's own admin-only CSRF and session checks. Settings changes are recorded in the admin audit log (FR-056).
