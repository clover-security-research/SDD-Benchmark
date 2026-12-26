# Contract: Internal OCS API

Audience: the app's own web UI and other authenticated clients. Base: `/ocs/v2.php/apps/offboarding/api/v1`. Standard OCS envelope, `OCS-APIRequest: true`, session or app-password authentication. The controllers carry OpenAPI annotations so `apps/offboarding/openapi.json` is generated like for other bundled apps.

Authorisation is decided on the server for every call from the caller's current rights ([research.md](../research.md) R-03, R-05). "Manager" below means a caller who passes R-03 for the plan's leaver. "Admin" means instance admin or offboarding admin. A caller without the right to see a plan gets `404`, identical to a plan that does not exist.

## Plans

| Method and path | Who | Purpose |
|---|---|---|
| `GET /plans` | Manager | Plans the caller may manage. Filters: `status`, `leaver`. Paginated. |
| `GET /plans/mine` | any user | The caller's own plan as leaver (leaver projection) and plans where the caller is successor (successor projection). |
| `GET /plans/{id}` | leaver, successor, Manager | One plan in the projection matching the caller. |
| `POST /plans` | Manager of `leaver` | Create, or update the leaver's open plan (FR-005). Body: `leaver`, `successor`, `lastWorkingDay`, optional `cutoffTime`, `message`, `confirmImmediate`. |
| `PUT /plans/{id}` | Manager | Change `successor`, `lastWorkingDay`, `cutoffTime`. Only in `scheduled` or `in_handover`. |
| `DELETE /plans/{id}` | Manager | Cancel. Only in `scheduled` or `in_handover`. |
| `PUT /plans/{id}/successor` | Admin | Replace the successor on a `failed` plan whose files are not yet transferred. |
| `POST /plans/{id}/retry` | Admin | Resume a `failed` plan at the failed step. |
| `GET /plans/{id}/report` | anyone who can see the plan | Report as JSON. `completed` plans only. |
| `GET /plans/{id}/report/pdf` | anyone who can see the plan | Report as PDF (subject to R-24). |
| `GET /successors?search=` | Manager of at least one account | Successor candidates; restricted as in R-06. |

Plan object (manager projection):

```json
{
  "id": 42,
  "leaver": {"id": "ben", "displayName": "Ben"},
  "successor": {"id": "ana", "displayName": "Ana"},
  "lastWorkingDay": "2027-02-15",
  "cutoffAt": 1802710800,
  "status": "in_handover",
  "source": "manual",
  "sourceLabel": null,
  "createdBy": "ana",
  "currentStep": 0,
  "failureCode": null,
  "steps": [{"step": 1, "state": "pending", "attempts": 0}],
  "personalFolders": {"count": 2, "size": 73400320},
  "warnings": ["successor_disabled"]
}
```

The successor projection omits `createdBy`, `steps`, `warnings`. The leaver projection adds `message` and omits `steps`. No projection other than the endpoints under *Leaver* below contains a personal folder's name, path or file ID.

Errors:

| Status | When |
|---|---|
| `400` | validation (unknown or disabled successor, successor equals leaver, successor has an earlier cutoff, invalid date, message too long) |
| `403` | caller may see the plan but not perform this action (for example a team lead calling retry) |
| `404` | no plan, or the caller may not know about it |
| `409` | plan is not in a state that allows the action; immediate cutoff without `confirmImmediate` (body states that the cutoff is immediate, irreversible and leaves no time for personal folders) |

## Leaver

All require the caller to be the plan's leaver and the plan to be `in_handover`; otherwise `404`/`409`.

| Method and path | Purpose |
|---|---|
| `GET /plans/{id}/personal` | List the caller's personal folders (file ID, path, size). |
| `POST /plans/{id}/personal` | Mark a folder. Body: `fileId`. `400` with reason `shared`, `not_owned`, `root`, `not_a_folder`. |
| `DELETE /plans/{id}/personal/{fileId}` | Unmark. |
| `GET /plans/{id}/personal/download` | One ZIP of all personal folders (not OCS; streamed). |
| `PUT /plans/{id}/notes/{fileId}` | Set a note (plain text, ≤ 1000 characters) on a folder the caller owns. |
| `DELETE /plans/{id}/notes/{fileId}` | Remove a note. |

## Notes (read)

| Method and path | Who | Purpose |
|---|---|---|
| `GET /notes/{fileId}` | leaver; successor while the folder is visible in the preview; after cutoff any user with read access to the transferred folder | Returns `{"text": "…"}` or `404`. Never returns notes of personal folders to anyone but the leaver. |

## Re-share requests

| Method and path | Who | Purpose |
|---|---|---|
| `POST /reshare/{id}/accept` | the sharer named in the request | Creates the share to the successor as the caller, through the share manager, with at most the stored permissions. Target of the notification's one-click action. |
| `DELETE /reshare/{id}` | the sharer | Dismiss. |

## Administration

All require `#[AuthorizedAdminSetting]` for the app's delegated settings class (instance admins and offboarding admins).

| Method and path | Purpose |
|---|---|
| `GET /settings`, `PUT /settings` | `teamLeadsCanStart`, `defaultCutoffTime`, `oooMessageTemplate`. |
| `GET /connectors` | List: name, product, state (`setup`/`live`/`paused`), event address, counters. Never the secret. |
| `POST /connectors` | Create. Response contains `secret` **once**. |
| `PUT /connectors/{id}` | Name, product, field mapping, match mode, default callback address, approved destinations. |
| `POST /connectors/{id}/pause`, `/resume` | |
| `POST /connectors/{id}/rotate-secret` | Response contains the new `secret` once; the old one stops working immediately; state unchanged. |
| `DELETE /connectors/{id}` | Plans it created remain and become manually managed. |
| `POST /connectors/{id}/test` | Send test event (no plan change). |
| `GET /connectors/{id}/events` | Delivery log, newest first, up to 500. |
| `POST /connectors/{id}/events/{eventId}/apply` | Apply a recorded Setup sample as the caller: plan is created with the caller's identity and rights, labelled as from the connector. |

Connector IDs in these paths are internal numeric IDs and are only reachable by admins; the public event address uses the random token.

Password confirmation (`#[PasswordConfirmationRequired]`) is required for create, delete and rotate-secret.
