# Contract: Deal-team, folder-owner and admin API

OCS API, `OCSController` with `#[ApiRoute]`, base `/ocs/v2.php/apps/dataroom/api/v1`. Responses are described in `ResponseDefinitions.php`; `openapi.json` is generated. Roles and common errors: [authorization.md](./authorization.md).

Internal ids are used here. Times are ISO 8601 in UTC. *A* = admin, *E* = editor, *V* = viewer (each includes the roles before it), *O* = room owner, *F* = folder owner.

## Rooms

| Method | Path | Role | Notes |
|---|---|---|---|
| GET | `/rooms` | account | rooms where the caller has a role |
| POST | `/rooms` | account | `{fileId, name, deadline?, deadlineTz?}` → `201 Room` |
| GET | `/folders/{fileId}/eligibility` | account | `{allowed, reason?, downloadsAllowed, latestDeadline?, room?}` for the Files dialog |
| GET | `/folders/{fileId}/room` | F, V | `{id, name, state, openedBy, role?}` |
| GET | `/rooms/{id}` | V | |
| PATCH | `/rooms/{id}` | A | `{name?, opensAt?, deadline?, deadlineTz?, watermark?}` |
| POST | `/rooms/{id}/open` | A | `409 nda_missing` |
| POST | `/rooms/{id}/close` | A, F | |
| POST | `/rooms/{id}/reopen` | A | `{deadline: string\|null}` |
| PUT | `/rooms/{id}/owner` | O | `{uid}`, must be a room admin |
| DELETE | `/rooms/{id}` | A, F | files unchanged |

`POST /rooms` refusals: `403` with `creation_not_allowed`, `sharing_disabled`, `not_shareable`, `unsupported_folder` or `owner_unknown`; `409 overlaps_room`, without naming a room the caller has no role in. `400 deadline_too_late` carries `latestDeadline`. `400 watermark_without_email`.

`GET /folders/{fileId}/…` first checks that the caller can see the folder; otherwise `404`.

## Deal team

| Method | Path | Role |
|---|---|---|
| GET | `/rooms/{id}/members` | V |
| POST | `/rooms/{id}/members` `{uid, role}` | A |
| PATCH | `/rooms/{id}/members/{uid}` `{role}` | A |
| DELETE | `/rooms/{id}/members/{uid}` | A, or oneself |

`409 last_admin`; `409 is_owner` when the owner's role would change.

## NDA

| Method | Path | Role |
|---|---|---|
| GET | `/rooms/{id}/nda` | V |
| POST | `/rooms/{id}/nda` (`text`, or `file` as PDF) | A |
| GET | `/rooms/{id}/nda/acceptances` | V |

## Bidder groups, participants, grants

| Method | Path | Role |
|---|---|---|
| GET, POST | `/rooms/{id}/groups` | A |
| PATCH, DELETE | `/rooms/{id}/groups/{groupId}` `{name?, maxParticipants?}` | A |
| GET, POST | `/rooms/{id}/groups/{groupId}/participants` | A |
| PATCH, DELETE | `/rooms/{id}/groups/{groupId}/participants/{participantId}` | A |
| GET | `/rooms/{id}/grants` | A |
| PUT | `/rooms/{id}/grants` | A |

`PUT /rooms/{id}/grants` saves a set of changes in one transaction:

```json
{
  "revision": 41,
  "grants": [{"groupId": 7, "fileId": 1200, "access": "view"},
             {"groupId": 7, "fileId": 1300, "access": null}],
  "numbering": [{"fileId": 1100, "mode": "bidder_specific"}]
}
```

`access: null` removes the row (inherit); `"none"` is an explicit *No access*. Answers:
- `409 {"error":"gaps_need_decision","folders":[{fileId, path, groupIds}]}`: nothing saved, see R7;
- `409 {"error":"changed"}`: `revision` is outdated;
- `400 downloads_not_allowed`.

Every id in a path or body (`groupId`, `participantId`, `fileId`) is loaded together with the room id; ids of other rooms are `404`.

## Content and index

| Method | Path | Role |
|---|---|---|
| GET | `/rooms/{id}/tree`, `/rooms/{id}/index`, `/rooms/{id}/search?q=` | V |
| GET | `/rooms/{id}/index/download?format=pdf\|xlsx` | V |
| PUT | `/rooms/{id}/folders/{fileId}/order` `{fileIds:[…]}` | E |
| GET | `/rooms/{id}/lookup?groupId=&number=` | V |
| GET | `/rooms/{id}/documents/{fileId}` and `…/pages/{page}?v=&w=` | V |
| GET | `/rooms/{id}/documents/{fileId}/download` | V, only if downloads are allowed; original file |
| GET | `/rooms/{id}/preview/{groupId}/…` | A; same paths and shapes as [Room content](./visitor-api.md#room-content) |

`order` must list exactly the folder's current children, else `409 changed`.

`GET /lookup` needs group ids and names, which *V* may see through Activity. It returns the document or `404`.

Image and file responses use regular controllers under `/index.php/apps/dataroom/rooms/{id}/…` with the same role checks, since OCS cannot stream files.

## Activity

| Method | Path | Role |
|---|---|---|
| GET | `/rooms/{id}/activity?groupId=&participantId=&type=&before=&limit=` | V |
| GET | `/rooms/{id}/activity/summary` | V |
| GET | `/rooms/{id}/activity/export` | V, CSV |

## Webhook

| Method | Path | Role |
|---|---|---|
| GET | `/rooms/{id}/webhook` | A; `{url, hasSecret, mapping, insecure}` |
| PUT | `/rooms/{id}/webhook` `{url, secret?, mapping?}` | A; secret omitted = unchanged, `""` = removed |
| DELETE | `/rooms/{id}/webhook` | A |
| POST | `/rooms/{id}/webhook/test` | A; 5 per minute per account, 20 per hour per room |
| GET | `/rooms/{id}/webhook/deliveries` | A |

Test result: `{"delivered":bool,"status":int|null,"body":string|null,"error":"refused_or_unreachable"|null}`. `body` is at most 2,000 characters, control characters removed, shown as text. A refused destination and an unreachable one are the same answer. Saving a refused URL: `400 {"error":"destination_not_allowed"}` with a hint to ask the instance admin, the same for every kind of internal address.

## Administration

| Method | Path | Access |
|---|---|---|
| GET, PUT | `/admin/settings` | admin, delegated admin |
| GET, PUT | `/admin/webhook-destinations` | full admin, password confirmation |
| GET | `/admin/statistics` | admin, delegated admin; figures only |

`GET /admin/settings` does not return webhook destinations to delegated admins.

## Command line

`occ dataroom:stats [--output=json]` prints the figures of FR-065.

## Audit operations

`dataroom.room.{created,deleted,opened,closed,reopened,changed}`, `dataroom.owner.changed`, `dataroom.member.{added,changed,removed}`, `dataroom.nda.published`, `dataroom.watermark.changed`, `dataroom.group.{created,renamed,deleted}`, `dataroom.grant.changed`, `dataroom.participant.{invited,changed,removed}`, `dataroom.webhook.{set,removed}`, `dataroom.settings.changed`.

Actions by a lead name the lead's address and group as the person responsible.
