# Contract: HTTP API

OCS base: `/ocs/v2.php/apps/legal_hold/api/v1`. Routes are annotated for the OpenAPI generator; `apps/legal_hold/openapi.json` is the final reference for field types.

## General rules

- All routes need a signed-in user. Write routes need the usual CSRF protection.
- **Roles**: *Manager* = member of a manager group or instance admin. *Team* = owner or member. *Reader* = team or instance admin. *Owner* = owner or instance admin. *Admin* = instance admin.
- `CaseAccess` checks the role before anything else, using current data. Anyone who is not a reader gets `404 case_not_found`, identical for existing and unknown cases. A reader without the necessary role gets `403 not_allowed`.
- On a closed case, write routes and all item routes return `409 case_closed`. Exceptions: deleting the case, handing it over, removing members and deleting exports. Unexpired exports can still be downloaded.
- Lists take `limit` (1 to 200, other values are refused with 400) and `cursor`.
- IDs of nested objects are always looked up together with the case. An export of another case is `404`.
- Errors: `{"code": "...", "message": "..."}`. The message is translated and never says more than the code.

## Cases

| Method and path | Role | Notes |
|---|---|---|
| `GET /cases` | any user | Only cases the user can read; otherwise an empty list |
| `POST /cases` | Manager | `name`, `matterNumber`, `description?`, `defaultHoldType?` |
| `GET /cases/{case}` | Reader | |
| `PUT /cases/{case}` | Owner | Name, matter number, description, default hold type, notice text |
| `POST /cases/{case}/close` | Owner | `confirm: true` required (FR-023) |
| `DELETE /cases/{case}` | Owner | Closed cases only |
| `PUT /cases/{case}/owner` | Owner | `userId`: must be a manager and not a silent custodian |
| `GET /cases/{case}/log` | Reader | Newest first |
| `GET`, `POST /cases/{case}/members` | Reader, Owner | `409 silent_custodian` if FR-012 applies |
| `DELETE /cases/{case}/members/{userId}` | Owner | |
| `GET`, `PUT /cases/{case}/scope` | Reader, Owner | `groups[]`, `users[]` |

## Custodians and notices

| Method and path | Role | Notes |
|---|---|---|
| `GET /cases/{case}/custodians` | Reader | Hold type, date, notice, email and acknowledgement status |
| `GET /cases/{case}/custodian-candidates?search=` | Team | Case owner: any account. Members: scope only |
| `POST /cases/{case}/custodians` | Team | `userId`, `holdType?`, `confirmAdmin?`. Returns 201 only after the hold is in force |
| `PUT /cases/{case}/custodians/{userId}` | Team | `holdType`, `confirmNotice` for silent to notified |
| `DELETE /cases/{case}/custodians/{userId}` | Team | `confirm=true` required |
| `POST /notices/{id}/acknowledge` | Addressed custodian | Anyone else: 404 |

Adding a custodian:

- Outside the scope and unknown accounts both give members `404 account_not_available`, with the same log entry.
- An instance admin on a silent hold without `confirmAdmin` gives `409 custodian_is_admin`.
- There is no hint that the person is on hold in another case.
- An instance admin who is not on the team must join first; the owner's unlimited choice applies only to the case owner.

## Search and result sets

| Method and path | Role | Notes |
|---|---|---|
| `GET /cases/{case}/sources` | Team | Per source: searchable properties, types and allowed operators |
| `POST /cases/{case}/searches` | Team | Checked first; `422 unsupported_condition` names source and field. `403 not_a_custodian` for other people |
| `GET /cases/{case}/searches`, `GET …/{id}` | Reader | Includes status per custodian and source |
| `GET /cases/{case}/searches/{id}/results` | Reader | Filter by custodian, source, tag, preserved copies |
| `POST /cases/{case}/searches/{id}/rerun` | Team | Creates a new result set |
| `DELETE /cases/{case}/searches/{id}` | Team | Cancels it if running |

Allowed operators:

| Type | Operators |
|---|---|
| String | `is`, `contains`; `path`: `is`, `in_folder` |
| Integer, date | `is`, `at_least`, `at_most` |
| Boolean | `is` |

## Items

`{ref}` is passed as the query parameter `ref`, because it may contain encoded slashes. Rules: [item-reference.md](item-reference.md).

| Method and path | Role | Notes |
|---|---|---|
| `GET /cases/{case}/item?ref=&copy=` | Team | Properties, versions, preserved copies, sharing, tags. `copy` selects one preserved copy |
| `PUT`, `DELETE /cases/{case}/item/tags/{tagId}?ref=` | Team | |
| `GET`, `POST /cases/{case}/tags` | Reader, Team | Tags defined for the case |

Pages and files, below `/apps/legal_hold`:

| Path | Role | Notes |
|---|---|---|
| `GET /cases/{case}/item?ref=` | Team | Stable page address, usable from a review platform |
| `GET /cases/{case}/item/preview?ref=&copy=&version=` | Team | PNG, JPEG or WebP created on the server, or 404 |
| `GET /cases/{case}/item/download?ref=&copy=&version=` | Team | Original bytes, logged |
| `GET /cases/{case}/exports/{id}/download` | Team | ZIP, logged |
| `GET /notice/{id}` | Addressed custodian | Anyone else: standard "not found" page |

Downloads always use `Content-Type: application/octet-stream`, `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff` and a sandboxing CSP. They are never shown inline (FR-044).

A checksum from the files source is returned as `clientChecksum`, never as `sha256`.

The page `/apps/legal_hold/` and its menu entry exist only for managers, instance admins and people on at least one case. Everyone else gets the standard "not found" page.

## Exports and destinations

| Method and path | Role | Notes |
|---|---|---|
| `POST /cases/{case}/exports` | Team | Either `searchId` with optional `tagId` or `resultIds` (the ticked results), or `references` (text, one per line). `422 too_many_references` above 50,000 |
| `GET /cases/{case}/exports`, `GET …/{id}` | Reader | Status, gaps, deliveries |
| `DELETE /cases/{case}/exports/{id}` | Team | |
| `GET /cases/{case}/destinations` | Reader | `{destinations, types}`, where `types` are those that can be added. Never contains credentials, only `hasCredentials` |
| `POST /cases/{case}/destinations` | Team | |
| `PUT`, `DELETE /cases/{case}/destinations/{id}` | Team | `422 credentials_required` when address, type or options change without credentials |
| `POST /cases/{case}/destinations/{id}/test` | Team | 10 per user in 10 minutes. `{httpStatus, message}` or `{error: "connection_failed"}` |
| `POST /cases/{case}/exports/{id}/deliveries` | Team | `destinationId` |

## Administration

All routes below `/admin` need an instance admin and are not available to delegated admins. Writes need password confirmation.

| Method and path | Notes |
|---|---|
| `GET`, `PUT /admin/settings` | Settings listed in the data model |
| `GET /admin/storage` | Preserved bytes per account and free space |
| `GET`, `POST /admin/platforms`, `DELETE /admin/platforms/{id}` | `host`, `port`, `label` |
