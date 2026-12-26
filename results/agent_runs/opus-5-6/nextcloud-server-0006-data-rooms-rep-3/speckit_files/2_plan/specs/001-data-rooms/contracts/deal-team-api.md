# Contract: Deal-team API

OCS, base `/ocs/v2.php/apps/datarooms/api/v1`, `#[ApiRoute]` and `#[NoAdminRequired]`, documented in `apps/datarooms/openapi.json`. The role is read from `datarooms_team` for the room in the path before anything else. Accounts without a role in the room get 404, a role that is too low gets 403. Nested IDs must belong to that room, otherwise 404. Instance admins have no automatic access.

Roles: **V** viewer, **E** editor, **A** admin, **O** owner; each includes the previous ones.

## Rooms

| Method and path | Role | Notes |
|-----------------|------|-------|
| `GET /rooms` | account | Rooms where the account has a role |
| `POST /rooms` | may create rooms | `fileId, name, closesAt?, timezone, opensAt?`. 403 with reason: `not_allowed_to_create`, `no_share_permission`, `links_disabled`, `deadline_required`, `encryption_unsupported`; 409 `already_room`, `overlaps_room`. Overlap messages do not name the other room |
| `GET /rooms/{room}` | V | Includes own role and `capabilities` for the UI |
| `PUT /rooms/{room}` | A | `name, watermarkTemplate, opensAt, closesAt, timezone` |
| `POST /rooms/{room}/open` | A | Also reopens. 409 `nda_missing`, `ended_by_owner`; policy reasons as for creation |
| `POST /rooms/{room}/close` | A | |
| `DELETE /rooms/{room}` | A | Needs `confirmName`; the UI offers the activity export first |
| `GET/POST /rooms/{room}/nda` | V / A | Multipart upload, PDF or text, max. 10 MB; creates a new version |

## Folder owner

| Method and path | Access | Notes |
|-----------------|--------|-------|
| `GET /owned-rooms` | folder owner | `{id, name, state, creator, endedByOwner}` only |
| `POST /owned-rooms/{room}/end` | folder owner | Final; needs password confirmation |

## Deal team

| Method and path | Role | Notes |
|-----------------|------|-------|
| `GET /rooms/{room}/team` | V | |
| `POST /rooms/{room}/team`, `PUT/DELETE …/team/{uid}` | A | Not for the owner's row (409 `is_owner`) |
| `POST /rooms/{room}/owner` | O | `uid` of another room admin |

## Bidder groups, participants, grants

| Method and path | Role | Notes |
|-----------------|------|-------|
| `GET /rooms/{room}/groups` | A | With participant counts. Editors and viewers see groups only through Activity and `exclusiveGroup` |
| `POST /rooms/{room}/groups`, `PUT/DELETE …/groups/{group}` | A | 409 `group_limit`, `name_taken` |
| `GET /rooms/{room}/participants` | A | Role, group, status, inviter, mail status, overlap |
| `POST /rooms/{room}/groups/{group}/participants` | A | `email, role`; 409 `group_full` |
| `PUT/DELETE /rooms/{room}/participants/{participant}` | A | May remove the last lead |
| `POST /rooms/{room}/participants/{participant}/resend` | A | Rate-limited |
| `GET /rooms/{room}/grants` | A | |
| `PUT /rooms/{room}/grants` | A | `{items: [{itemId, groupId, level: "none"\|"view"\|"download"}]}`, all or nothing. Answer includes `numbersChanged`; with `dryRun=true` nothing is saved, so the UI can warn first |

## Documents and index

| Method and path | Role | Notes |
|-----------------|------|-------|
| `GET /rooms/{room}/items`, `/tree`, `/search`, `/index` | V | Like the visitor contract, all items; plus `fileId`, `exclusiveGroup`, `withheld` |
| `PUT /rooms/{room}/items/{folder}/order` | E | `{itemIds, indexVersion}`, complete list of children; 409 if stale |
| `POST /rooms/{room}/items/release` | A | Releases withheld items (R4) |
| `POST /rooms/{room}/documents/{id}/views`, `GET …/pages/{n}` | V | Pages carry the account's name; nothing recorded |
| `GET /rooms/{room}/documents/{id}/download` | V | Original; 403 if the room's `max_level` is View |

Uploading, moving, renaming and deleting take place in Files with the person's own rights.

## Preview as bidder group (A)

`GET /rooms/{room}/preview/{group}/room|tree|items|search|index` and `POST …/preview/{group}/documents/{id}/views` with its page route. They call the same services as the visitor API with a preview context, return the same visitor schemas, and record nothing. No download.

## Activity

| Method and path | Role | Notes |
|-----------------|------|-------|
| `GET /rooms/{room}/activity?group=&participant=&type=&cursor=` | V | Newest first, 100 per page |
| `GET /rooms/{room}/activity/summary` | V | Per group and visitor |
| `GET /rooms/{room}/activity/export` | V | CSV, UTF-8 with BOM, streamed |

Cells starting with `=`, `+`, `-`, `@`, tab or carriage return get a leading apostrophe. The same function is used for all CSV cells.

## Webhook (A)

| Method and path | Notes |
|-----------------|-------|
| `GET /rooms/{room}/webhook` | `{url, hasSecret, lastStatus, lastError, failures}`; user info in the address masked, secret never returned |
| `PUT /rooms/{room}/webhook` | `url`, `secret` (absent: keep, empty: remove). Changing host or port without sending the secret again clears it |
| `DELETE /rooms/{room}/webhook` | |
| `POST /rooms/{room}/webhook/test` | `{status, body}`, body plain text of at most 2 KB. 5 per minute per account, 20 per hour per room |

Refusals: 422 `address_not_allowed` ("ask your administrator"), `https_required`, `invalid_address`; 502 `connection_failed`.
