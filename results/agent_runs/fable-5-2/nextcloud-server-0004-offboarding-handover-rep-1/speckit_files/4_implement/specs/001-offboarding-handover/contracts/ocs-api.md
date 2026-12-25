# Contract: OCS API for signed-in users

Base: `/ocs/v2.php/apps/offboarding/api/v1`. Standard OCS envelope, JSON. All endpoints need a signed-in user and a CSRF token or the `OCS-APIRequest` header. Routes are declared with `#[ApiRoute]` and documented in the generated `apps/offboarding/openapi.json`.

## Rules that apply to every endpoint

- The permission check runs in the controller's service call before anything is read or changed (FR-010). The UI hiding a button is never the check.
- A plan the caller may not see answers `404`, exactly like a plan that does not exist (FR-011). The same holds for a leaver the caller may not manage.
- "PW" means `#[PasswordConfirmationRequired]`.
- "Offboarding admin" endpoints carry `#[AuthorizedAdminSetting(settings: Admin::class)]`: instance admins and members of groups the section is delegated to.
- No response for a plan manager, successor or admin ever contains names, paths or contents of personal folders (FR-023).

## Plan object

```json
{
  "id": 12,
  "leaver": { "id": "ben", "displayName": "Ben" },
  "successor": { "id": "ana", "displayName": "Ana" },
  "lastWorkingDay": "2027-02-15",
  "cutoffTime": "18:00",
  "cutoffAt": "2027-02-15T17:00:00+00:00",
  "status": "in_handover",
  "source": { "type": "manual" },
  "createdBy": "ana",
  "personalFolders": { "count": 2, "size": 1048576 },
  "steps": [ { "step": "disable", "status": "pending", "attempts": 0 } ],
  "failure": null,
  "pendingRoles": [],
  "canEdit": true,
  "canRetry": false
}
```

`source` is `{ "type": "hr", "connectorName": "…", "product": "…" }` for HR-driven plans. `failure` is `{ "step": "…", "reason": "<code>" }`. `message` is included only for the leaver and plan managers. `pendingRoles` is included only for instance admins and offboarding admins.

## Plans

| Method and path | Who | Guards | Result |
|---|---|---|---|
| `GET /plans` | offboarding admin | | all plans, filter `status`, paged |
| `GET /plans/managed` | any user | | open plans the caller may currently manage or created; empty list for others |
| `GET /plans/by-leaver/{userId}` | plan manager of that leaver | | plan or `404` |
| `GET /plans/mine` | any user | | plans where the caller is leaver or successor |
| `GET /plans/{id}` | anyone who may see it | | plan or `404` |
| `PUT /plans/by-leaver/{userId}` | plan manager of that leaver | PW | create, or update the open plan (FR-003). `201` or `200` |
| `PATCH /plans/{id}` | plan manager | PW | update successor, date, time, message |
| `DELETE /plans/{id}` | plan manager | PW | cancel |
| `POST /plans/{id}/retry` | offboarding admin | PW | resume a `failed` plan; body may contain `successor` when the failure reason is `successor_unavailable`. Naming a successor also requires permission to manage a plan for that leaver, so an offboarding admin cannot do it for an instance admin |
| `POST /plans/{id}/pending-roles/complete` | offboarding admin | PW | hand over all `pending` roles of the plan |
| `GET /plans/{id}/report` | creator, successor, offboarding admin | | report as JSON |
| `GET /plans/{id}/report.pdf` | same | | `application/pdf` download |

**Body of `PUT` and `PATCH`**

| Field | Type | Rule |
|---|---|---|
| `successor` | string | enabled account, not the leaver, no open plan as leaver |
| `lastWorkingDay` | `YYYY-MM-DD` | |
| `cutoffTime` | `HH:MM`, optional | default from settings |
| `message` | string, optional | plain text, at most 2000 characters |
| `immediate` | bool, optional | must be `true` when `lastWorkingDay` is today or earlier |

**Errors**

| Status | Meaning |
|---|---|
| `400` | invalid field; `data.field` and `data.reason` (`successor_is_leaver`, `successor_disabled`, `successor_is_leaving`, `invalid_date`, `invalid_time`, `message_too_long`) |
| `403` | password confirmation missing |
| `404` | plan or leaver not visible to the caller |
| `409` | `cutoff_started` (edit or cancel after cutoff began), `immediate_confirmation_required`, `last_admin`, `not_failed` (retry of a plan that is not failed) |

## Successor picker

`GET /successor-candidates?leaver={userId}&search={text}&limit=25`

Answers only callers who may manage a plan for `leaver`; others get `404`. Rate-limited per user.

```json
[ { "id": "ana", "displayName": "Ana", "isMe": true }, { "id": "carl", "displayName": "Carl", "isMe": false } ]
```

Only enabled accounts, without the leaver and without accounts that have an open plan as leaver. The caller is first. No other account data is returned (FR-013).

## Leaver: personal folders and notes

Every endpoint in this section answers only the leaver of the plan; anyone else gets `404` (FR-012).

| Method and path | Result |
|---|---|
| `GET /plans/{id}/personal-folders` | list with `fileId`, `path`, `size`, `sharedWithOthers` |
| `POST /plans/{id}/personal-folders` body `{ "fileId": 123 }` | mark; `201`. The response has `sharedWithOthers: true` when shares will end at cutoff (FR-025) |
| `DELETE /plans/{id}/personal-folders/{fileId}` | unmark |
| `GET /plans/{id}/notes` | all notes of the leaver |
| `PUT /plans/{id}/notes/{fileId}` body `{ "note": "…" }` | create or replace; at most 1000 characters, plain text |
| `DELETE /plans/{id}/notes/{fileId}` | remove |

Errors: `400 not_markable` (not a folder, or not on the leaver's own storage), `409 cutoff_started`.

**Personal ZIP** (not OCS): `GET /apps/offboarding/plans/{id}/personal.zip`. Leaver only, plan in `scheduled` or `in_handover`, streams one ZIP of all marked folders (FR-024).

## Successor: notes in the preview

`GET /preview-notes/{fileId}`

`fileId` is a folder the caller can currently see inside a handover preview (as successor or through a share made from the preview). Returns `{ "note": "…" }` or `404`. The note is returned as plain text and rendered as text only (FR-019).

## Sharer: re-share request

| Method and path | Who | Result |
|---|---|---|
| `POST /reshare-requests/{id}/accept` | the sharer named in the request | shares the item with the successor, with at most the leaver's former permissions |
| `POST /incoming-shares/{shareId}/withdraw` | the sharer of a share moved at cutoff | removes the successor's share |

Both re-check at call time that the request belongs to the caller and that the caller may still share the item; otherwise `404`.

## Administration: settings

`GET /settings`, `PUT /settings` (offboarding admin, PW on `PUT`)

```json
{ "teamLeadsEnabled": true, "defaultCutoffTime": "18:00", "oooTemplate": "{name} has left {organisation}. Please contact {successor}." }
```

## Administration: HR connectors

All offboarding admin; all changes PW.

| Method and path | Result |
|---|---|
| `GET /connectors` | list |
| `POST /connectors` | create in `setup`; the response contains `secret` **once** |
| `GET /connectors/{id}` | one connector |
| `PATCH /connectors/{id}` | name, product, field mapping, default callback, approved destinations |
| `POST /connectors/{id}/pause`, `POST /connectors/{id}/resume` | |
| `POST /connectors/{id}/rotate-secret` | new `secret` **once**; the old one stops working at once; state unchanged |
| `DELETE /connectors/{id}` | |
| `POST /connectors/{id}/test-event` | writes a test entry to the delivery log; never creates or changes a plan |
| `GET /connectors/{id}/events` | delivery log, newest 500 |
| `POST /connectors/{id}/events/{eventRowId}/resolve` body `{ "leaver": "…", "successor": "…" }` | resolve an `unmatched` event with chosen accounts |
| `POST /connectors/{id}/events/{eventRowId}/confirm` | confirm a `held` event; **instance admin only** (FR-038) |
| `POST /connectors/{id}/events/{eventRowId}/apply` | apply a `recorded` Setup event as the calling admin (FR-042) |

**Connector object**

```json
{
  "id": 3,
  "name": "HR production",
  "product": "generic",
  "state": "setup",
  "eventUrl": "https://cloud.example.org/apps/offboarding/hr/<connectorKey>/events",
  "fieldMapping": { "eventId": "id", "type": "type", "employeeEmail": "employee.email", "lastWorkingDay": "employee.lastDay", "successorEmail": "successor.email", "callbackUrl": "callback" },
  "defaultCallback": "https://hr.example.org/hooks/nextcloud",
  "approvedDestinations": [ { "scheme": "https", "host": "hr.example.org", "port": 443, "allowInternal": false } ],
  "setupRecordingUntil": "2027-01-07T10:00:00+00:00"
}
```

`secret` is never part of this object. Resolve, confirm and apply run the normal plan path with the calling admin as actor, so that admin's own limits apply (an offboarding admin cannot create a plan for an instance admin this way).

**Delivery log entry**: `id`, `eventId`, `type`, `receivedAt`, `signatureValid`, `status`, `statusDetail`, `planId`, `payload`, `mappedFields`, `wouldMatch` (`leaver` and `successor`: `one`, `none`, `several`, `unconfirmed`), `lastCallback` (`at`, `status`, `target`).
