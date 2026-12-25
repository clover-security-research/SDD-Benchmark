# Contract: OCS API for signed-in accounts

Base: `/ocs/v2.php/apps/offboarding/api/v1` · JSON · standard OCS envelope · documented in `apps/offboarding/openapi.json` (generated from the controllers).

All routes need a signed-in account and the usual request-token or app-password protection. **Every route checks permission on the server before it reads or changes anything**, using the actor's rights at that moment ([research R2](../research.md)).

Common answers:

| Status | Meaning |
|---|---|
| `404` | Plan or account does not exist **or** the actor may not see or act on it. Body is identical in both cases (FR-011). |
| `403` | Password confirmation missing, or the route's administrator gate failed. |
| `409` | The plan's cutoff has started; it can no longer be changed or cancelled (FR-005). |
| `422` | Input refused; `reason` is one of the codes listed per route. |

## Plans

Allowed actors for create, change and cancel: instance administrators (any leaver); offboarding administrators and delegated account administrators (leaver is not an instance administrator); team leads for accounts they may manage, while *Team leads can start offboarding* is on. Never the leaver themselves.

| Method and path | Purpose | Actor |
|---|---|---|
| `GET /plans?status=&limit=&offset=` | Plans the actor may see (FR-012) | any; result is filtered |
| `POST /plans` | Start a plan, or update the leaver's open plan (FR-003) | see above · password confirmation |
| `GET /plans/{id}` | One plan | leaver, successor, creator, current team lead of the leaver, offboarding and instance administrators |
| `PUT /plans/{id}` | Change successor, last working day, cutoff time, message | as create · password confirmation |
| `DELETE /plans/{id}` | Cancel | as create · password confirmation |
| `POST /plans/{id}/confirm` | Confirm a held or scheduled plan | instance administrator; offboarding administrator if the leaver is not an instance administrator · password confirmation |
| `POST /plans/{id}/retry` | Continue a failed cutoff from the failed step | instance or offboarding administrator · password confirmation |
| `POST /plans/{id}/roles` | Hand over memberships or group-admin assignments the cutoff left for an administrator | instance or offboarding administrator · password confirmation |
| `GET /plans/{id}/report` | Report data | anyone who may see the plan |
| `GET /index.php/apps/offboarding/plans/{id}/report.pdf` | Report as PDF | anyone who may see the plan |
| `GET /successors?search=` | Successor picker; acting person first as *Me* | anyone who may start a plan; limited to accounts the actor can look up (FR-014) |

`POST /plans` request:

```json
{ "leaverId": "ben", "successorId": "ana", "lastWorkingDay": "2027-02-15", "cutoffTime": "18:00", "message": "optional plain text" }
```

`cutoffTime` and `message` are optional. `422` reasons: `successor_is_leaver`, `successor_not_eligible` (nonexistent or disabled; one code), `successor_leaves_earlier`, `invalid_date`, `invalid_time`, `message_too_long`.
Answers `201` for a new plan, `200` when the open plan was updated. A last working day of today or earlier starts the cutoff before the answer is sent.

Plan object (what everyone but the leaver gets):

```json
{
  "id": 12,
  "leaver": { "id": "ben", "displayName": "Ben" },
  "successor": { "id": "ana", "displayName": "Ana" },
  "lastWorkingDay": "2027-02-15",
  "cutoffAt": 1802710800,
  "status": "in_handover",
  "source": { "type": "manual", "label": null },
  "creator": { "id": "ana", "displayName": "Ana" },
  "confirmed": false,
  "holdReason": null,
  "previewFrom": 1802020000,
  "progress": { "currentStep": 0, "steps": [ { "step": 1, "status": "pending", "attempts": 0 } ] },
  "personal": { "count": 2, "size": 73400320 },
  "pendingRoles": { "groups": [], "groupAdmin": [] }
}
```

`personal` never contains more than `count` and `size` (FR-027). `message` is included for the leaver and the creator only.

`POST /plans/{id}/roles` request: `{ "groups": ["sales-north"], "groupAdmin": [] }`. Only groups listed in the plan's `pendingRoles` are accepted; the administrators group and groups with delegated administration rights are always refused (`422 group_not_assignable`).

## Leaver: My offboarding

Only the leaver of an open plan. Anyone else, and a leaver without an open plan, gets `404`.

| Method and path | Purpose |
|---|---|
| `GET /me/plan` | Own plan, creator's message, summary of what will be handed over |
| `GET /me/personal` | Own markings (path, size, number of shares that will end) |
| `PUT /me/personal/{fileId}` | Mark a folder personal. `422`: `not_a_folder`, `not_owned` (received share, team folder, external storage). Answer lists shares inside that will end at cutoff (FR-026). |
| `DELETE /me/personal/{fileId}` | Unmark |
| `POST /me/personal/confirm` | Confirm personal folders; the successor's preview may begin (FR-016) |
| `GET /index.php/apps/offboarding/me/personal.zip` | All personal folders as one archive (FR-028) |
| `PUT /me/notes/{fileId}` | `{ "note": "plain text, max 1000 characters" }` on a folder the leaver owns |
| `DELETE /me/notes/{fileId}` | Remove the note |

All writes answer `409` once the cutoff has started.

## Successor

The preview is reached through Files (WebDAV), not through this API. For folders inside the preview, PROPFIND offers the property `{http://nextcloud.org/ns}offboarding-note` (plain text). Write requests inside the preview answer `403`. Share creation inside the preview accepts only a user share with read permission; every other share type or permission answers `403`.

## Sharers of items the leaver had received

Only the account that made the original share to the leaver.

| Method and path | Purpose |
|---|---|
| `POST /incoming-shares/{itemId}/reshare` | Share the item with the successor, with at most the permissions the leaver had (FR-033) |
| `DELETE /incoming-shares/{itemId}` | Undo an automatically passed-on share |

Both are linked from the notification as its action. Rights are checked again when the action is used.

## Administration

Gate: instance administrators and members of groups that were given the *Offboarding* section (`#[AuthorizedAdminSetting]`). Changes need password confirmation.

| Method and path | Purpose |
|---|---|
| `GET /settings`, `PUT /settings` | `teamLeadsCanStart`, `defaultCutoffTime`, `previewHeadStartHours`, `oooTemplate` (FR-061) |
| `GET /connectors` | List with state and event address |
| `POST /connectors` | Create. Answer contains `secret` **once** (FR-043). |
| `GET /connectors/{id}`, `PUT /connectors/{id}` | Read; change name, product, field mapping, default and approved callback destinations |
| `DELETE /connectors/{id}` | Delete |
| `POST /connectors/{id}/pause`, `POST /connectors/{id}/resume` | Pause, resume |
| `POST /connectors/{id}/rotate-secret` | New secret, returned once; the old one stops working at once |
| `POST /connectors/{id}/test-event` | Dry run of a sample event; changes no plan |
| `GET /connectors/{id}/events?limit=&offset=` | Delivery log (FR-059) |
| `POST /connectors/{id}/events/{eventRowId}/apply` | Apply an event recorded in Setup, as the acting administrator and under their permissions (FR-047) |

Connector object: `id`, `name`, `product`, `state`, `eventUrl`, `fieldMapping`, `defaultCallback`, `approvedCallbacks: [{ "url": "https://hr.example.com/hooks/", "internal": false }]`, `createdBy`, `createdAt`. No field ever carries the secret after creation or rotation.

Approved destinations must be `https` URLs unless `internal` is set.
