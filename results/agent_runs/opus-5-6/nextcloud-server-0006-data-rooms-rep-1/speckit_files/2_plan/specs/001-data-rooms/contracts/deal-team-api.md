# Contract: Deal-Team API

For Nextcloud accounts. OCS base: `/ocs/v2.php/apps/data_rooms/api/v1`. Controllers follow the repository's `#[ApiRoute]` and OpenAPI conventions; `openapi.json` is generated.

## Rules for all endpoints

- An account that is not on the room's deal team gets 404, also for rooms that exist.
- A member without the needed role gets 403.
- Roles: **V** viewer, **E** editor, **A** admin; higher roles include lower ones. **O** is the room owner, **F** the folder owner.
- Validation errors are 400 with a translated `message`; conflicts are 409 with `error`.

## Rooms

| Method and path | Role | Request | Notes |
|---|---|---|---|
| `GET /rooms` | any account | | Own rooms; rooms on own folders appear with `relation: "folder_owner"` and only name, state, room owner and hold |
| `POST /rooms` | any account | `folderId`, `name`, `deadline?`, `timezone?` | 201 Draft room. 403 `not_allowed` or `not_shareable`; 409 `overlaps_room`, with room name only if the caller is on its deal team; 422 `unsupported_folder` |
| `GET /rooms/{uid}` | V | | Settings; visitor link only for A |
| `PUT /rooms/{uid}` | A | `name?`, `opensAt?`, `deadline?`, `timezone?`, `watermarkTemplate?` | 400 `email_placeholder_missing` |
| `GET /rooms/{uid}/opening-check` | A | | `{ndaMissing, mailWarning, rendererWarnings, gaps: [{group, parentNumber, missing}], gapsHash}` |
| `POST /rooms/{uid}/open` | A | `gapsHash`, `deadline?` | 409 `nda_missing`, `gaps_unconfirmed`, `deadline_required`, `folder_owner_hold`; also used to reopen |
| `POST /rooms/{uid}/close` | A | | |
| `POST /rooms/{uid}/end` | F | | Closes and sets the hold; `DELETE` on the same path lifts it |
| `DELETE /rooms/{uid}` | A | | Password confirmation; folder and files stay |

`deadline` is `YYYY-MM-DD` (18:00 in `timezone`) or `YYYY-MM-DDTHH:MM` in `timezone`. Setting `opensAt` runs the opening check and needs `gapsHash` as well; if the condition has changed by then, the room stays closed and the admins are notified.

## Deal team

| Method and path | Role | Request |
|---|---|---|
| `GET /rooms/{uid}/members` | V | |
| `POST /rooms/{uid}/members` | A | `userId`, `role` |
| `PUT /rooms/{uid}/members/{userId}` | A | `role` |
| `DELETE /rooms/{uid}/members/{userId}` | A; any member for themselves | |
| `POST /rooms/{uid}/owner` | O | `userId` of another admin |

409 `is_owner`, `last_folder_access` (team folders, research R4). Accounts are searched with the existing sharee autocomplete, so its enumeration limits apply.

## Bidder groups, grants, participants

| Method and path | Role | Request |
|---|---|---|
| `GET`, `POST /rooms/{uid}/groups` | A | `name`; 409 `limit_reached` |
| `PUT`, `DELETE /rooms/{uid}/groups/{groupUid}` | A | `name` |
| `GET /rooms/{uid}/grants` | A | Matrix of folders and groups with own and effective level, and `downloadAllowed` |
| `PUT /rooms/{uid}/groups/{groupUid}/grants/{folderId}` | A | `level`: `none`, `view`, `download`; 409 `download_not_allowed` |
| `DELETE /rooms/{uid}/groups/{groupUid}/grants/{folderId}` | A | Inherit again |
| `GET /rooms/{uid}/participants` | A | With inviter, invitation status and `alsoIn` (names of other groups) |
| `POST /rooms/{uid}/participants` | A | `groupUid`, `email`, `role`; 409 `first_must_lead`, `limit_reached` |
| `PUT`, `DELETE /rooms/{uid}/participants/{participantUid}` | A | `role`; 409 `last_lead` |
| `POST /rooms/{uid}/participants/{participantUid}/invitation` | A | Send again |

`groupUid` and `participantUid` are always looked up together with the room; those of another room give 404.

## NDA

| Method and path | Role | Notes |
|---|---|---|
| `GET /rooms/{uid}/ndas` | V | All versions |
| `POST /rooms/{uid}/ndas` | A | `content`; takes effect for all visitors at once |
| `GET /rooms/{uid}/ndas/{ndaUid}/acceptances` | V | Email, group, time |

## Content

| Method and path | Role | Notes |
|---|---|---|
| `GET /rooms/{uid}/tree` | V | Complete tree; `asGroup={groupUid}` needs A and returns exactly the visitor tree |
| `GET /rooms/{uid}/documents/{fileId}` | V | Same shape as for visitors |
| `PUT /rooms/{uid}/order/{folderId}` | E | `fileIds` in the new order; 409 `out_of_date` if the set differs |
| `GET /index.php/apps/data_rooms/rooms/{uid}/documents/{fileId}/pages/{page}` | V | Watermark: account email or name, "Deal team" |
| `GET /index.php/apps/data_rooms/rooms/{uid}/documents/{fileId}/download` | V | PDF and Office only as watermarked PDF; 403 if the room's download ceiling forbids it |
| `GET /index.php/apps/data_rooms/rooms/{uid}/index.pdf`, `/index.xlsx` | V | Complete |

All three kinds of request accept `asGroup` with role A. The group's grants then apply, nothing is written to Activity, and it works in every room state.

## Activity

| Method and path | Role | Notes |
|---|---|---|
| `GET /rooms/{uid}/activity` | V | Filters `groupUid`, `participantUid`, `type`, `from`, `to`; pages with `cursor`, `limit` up to 200 |
| `GET /rooms/{uid}/activity/summary` | V | Per group and participant: documents, pages, seconds, downloads, last visit |
| `GET /index.php/apps/data_rooms/rooms/{uid}/activity.csv` | V | Same filters, streamed |

## Webhook

| Method and path | Role | Notes |
|---|---|---|
| `GET /rooms/{uid}/webhook` | A | `{url, hasSecret, failures}`; never the secret |
| `PUT /rooms/{uid}/webhook` | A | `url`, `secret?` (absent: keep; empty: remove). 409 `approval_required` |
| `DELETE /rooms/{uid}/webhook` | A | |
| `POST /rooms/{uid}/webhook/test` | A | `{status, body}`, at most 4096 bytes, or `{error}`; 10 per 10 minutes per account |

If the URL's host changes and a secret is stored, the request must state the secret again or remove it, so that it is not used for a new receiver unnoticed.
