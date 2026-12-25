# Contract: OCS API

Base: `/ocs/v2.php/apps/offboarding/api/v1`. JSON via `Accept: application/json`, header `OCS-APIRequest: true`. HR endpoints are in [hr-connector-api.md](./hr-connector-api.md). Methods carry OpenAPI attributes; `openapi.json` is generated from them.

**Roles**: IA instance admin, OA offboarding admin, UA delegated user admin, TL team lead, L leaver, S successor. "Manager" means anyone allowed by FR-001 for that leaver. **PC**: recent password confirmation required.

## General rules

- Permissions are checked per plan before anything else happens.
- Missing and forbidden plans or accounts give the same `404` with an identical body.
- `409` = conflict. The body has `code` and, where permitted, the current plan.
- `400` has `code` and `field`. Codes are stable; messages are translated.
- Lists are paged with `limit` (at most 100) and `cursor`.

## Plans

| Method and path | Who | PC | Purpose |
|---|---|---|---|
| `GET /plans?status=&search=` | IA, OA, UA, TL, S, creator | | Plans visible to the caller |
| `POST /plans` | Manager | yes | Create |
| `GET /plans/{id}` | Visible (FR-006) | | One plan |
| `PUT /plans/{id}` | Manager | yes | Change successor, date, time, message |
| `DELETE /plans/{id}` | Manager | | Cancel |
| `POST /plans/{id}/confirm` | IA, not the leaver | yes | Confirm a plan for an instance admin |
| `POST /plans/{id}/retry` | IA, OA | yes | Retry; optional `successor` until files have moved |
| `GET /successors?leaver=&search=` | Manager | | Picker; *Me* first |
| `GET /accounts/{uid}/plan` | Manager | | Open plan of an account, for the Accounts page |

`POST /plans`

```json
{
  "leaver": "ben",
  "successor": "ana",
  "lastDay": "2027-02-15",
  "cutoffTime": "18:00",
  "message": "Thank you!",
  "confirmImmediate": false,
  "replaceRevision": null
}
```

- `201` with the plan.
- `409 open_plan_exists` with the existing plan. Repeat with `replaceRevision` set to its revision to change it instead; this returns `200`.
- `409 immediate_confirmation_required` if the date is today or earlier. Repeat with `confirmImmediate: true`.
- `400 successor_unusable` for unknown and disabled accounts alike.

`PUT /plans/{id}` requires `revision`. `409 outdated` returns the current plan; `409 cutoff_started` once cutoff began.

Plan object:

```json
{
  "id": 12,
  "leaver": {"uid": "ben", "displayName": "Ben"},
  "successor": {"uid": "ana", "displayName": "Ana"},
  "lastDay": "2027-02-15",
  "cutoffTime": "18:00",
  "cutoffAt": 1802710800,
  "status": "scheduled",
  "revision": 3,
  "source": {"type": "hr", "label": "SuccessFactors"},
  "createdBy": null,
  "message": "Thank you!",
  "preview": {"open": false, "opensAt": 1801000000},
  "personal": {"count": 2, "size": 73400320},
  "warnings": ["successor_quota"],
  "steps": [{"step": "disable", "state": "pending", "attempts": 0}],
  "canManage": true
}
```

- `message` is left out unless the caller is the leaver or a manager.
- `personal` never contains names or IDs.
- `warnings`: `successor_quota`, `successor_disabled`, `successor_leaving`, `successor_not_ready`, `encrypted_content`, `admin_confirmation_needed`. `encrypted_content` ignores personal folders.

## The leaver

The plan is always the caller's own open plan, so there is no plan ID to tamper with.

| Method and path | Purpose |
|---|---|
| `GET /me` | Plan, summary, personal folders with names, helpers |
| `GET /me/marks`, `POST /me/marks` `{fileId}` | List, mark |
| `DELETE /me/marks/{fileId}` | Remove a mark |
| `POST /me/review` | Finish the review; opens the preview |
| `GET /me/personal.zip` | Download all personal folders |
| `PUT /me/notes/{fileId}` `{text}`, `DELETE /me/notes/{fileId}` | Note on an owned folder |

- `POST /me/marks` answers `200` with `{sharedWithOthers: n}`. The dialog calls `GET /me/marks/{fileId}/check` first for the warning.
- `400 not_markable` with a reason for the root, mounts and shared folders. `409 cutoff_started` after cutoff began.
- Colliding folder names in the ZIP get a suffix. The path is not used as an entry name without cleaning.

## The successor

| Method and path | Purpose |
|---|---|
| `GET /plans/{id}/notes/{fileId}` | Note on a folder, before and after cutoff |
| `GET /plans/{id}/deleted` | Items deleted since the plan was saved |
| `GET /plans/{id}/deleted/{fileId}/content?path=` | Read one; `path` inside a deleted folder |
| `GET /plans/{id}/files/{fileId}/versions` | Older versions |
| `GET /plans/{id}/files/{fileId}/versions/{revision}` | Read one |
| `GET`, `POST /plans/{id}/helpers` | List, add `{fileId, recipientType, recipient}` |
| `DELETE /plans/{id}/helpers/{helperId}` | Revoke |

Every call re-checks that the preview is open, the caller is the current successor, and the item is not personal; otherwise `404`. Downloads are sent as attachments with a restrictive content security policy. No call here changes the leaver's files.

## After cutoff

| Method and path | Who | Purpose |
|---|---|---|
| `GET /plans/{id}/report` | IA, OA, S, creator with current authority | Report |
| `GET /plans/{id}/report.pdf` | same | PDF |
| `POST /plans/{id}/roles/{itemId}/grant` | Entitled to grant that role by hand (PC) | Complete an outstanding role |
| `GET /reshare-offers/{itemId}` | The person who shared | Offer details |
| `POST /reshare-offers/{itemId}/accept` | The person who shared | Re-share with the successor |

- Both `POST` actions succeed without effect when repeated.
- A role in a privileged group answers `409 privileged_group`.
- An offer can be accepted only if the original share still exists and the caller may still share the item.

## Administration

| Method and path | Who | PC |
|---|---|---|
| `GET /settings` | IA, OA | |
| `PUT /settings` | IA, OA; `reviewWindowHours` IA only | |
| `GET /connectors`, `GET /connectors/{id}` | IA, OA | |
| `POST /connectors` | IA, OA; returns the secret once | yes |
| `PUT /connectors/{id}` | IA, OA | yes |
| `DELETE /connectors/{id}` | IA, OA | yes |
| `POST /connectors/{id}/secret` | IA, OA; rotates, returns once | yes |
| `POST /connectors/{id}/pause`, `/resume` | IA, OA | |
| `POST /connectors/{id}/capture` `{enabled}` | IA, OA; only in Setup | |
| `GET /connectors/{id}/samples` | IA, OA | |
| `POST /connectors/{id}/test` `{payload}` | IA, OA; no effects | |
| `POST /connectors/{id}/destinations` `{url}` | OA public only; IA also internal | yes |
| `DELETE /connectors/{id}/destinations/{destId}` | IA, OA | yes |
| `GET /connectors/{id}/events` | IA, OA; at most 500 | |
| `POST /connectors/{id}/events/{eventRowId}/resolve` `{leaver?, successor?}` | IA, OA within FR-001 and FR-003 | yes |
| `POST /connectors/{id}/events/{eventRowId}/dismiss` | IA, OA | |

- `403 instance_admin_required` when an OA tries to approve an internal destination or change the review window. This reveals nothing about plans.
- `POST /test` signs and checks a sample internally and returns the mapped fields and whether each person matched. It creates nothing and contacts nobody.
- Payloads and samples are returned as text and shown as text.
