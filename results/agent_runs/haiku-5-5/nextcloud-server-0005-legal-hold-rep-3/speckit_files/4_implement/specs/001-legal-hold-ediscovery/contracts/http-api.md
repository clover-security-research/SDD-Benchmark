# Contract: HTTP API

**Base**: `/ocs/v2.php/apps/legal_hold/api/v1` (OCS, JSON, `OCS-APIRequest: true`).
**Web views**: `/apps/legal_hold/` (case list), `/apps/legal_hold/cases/{caseId}` (case), `/apps/legal_hold/notices/{caseId}` (custodian notice, see Notice page), `/apps/legal_hold/cases/{caseId}/items/{provider}/{uid}/{itemId}` (item viewer).

Every endpoint checks the caller's rights in the service layer before the operation runs (FR-042). The UI does not decide access. A caller without rights gets `403`. A case the caller cannot see gets `404`, so its existence is not revealed (FR-043).

## Roles

- **Instance admin**: all operations, including case deletion and on-premises marks.
- **eDiscovery manager**: members of the group set in admin settings. May open cases and become owner.
- **Case owner**: manage members, close, delete, hand over (FR-004).
- **Case member**: everything except member management, close, delete and handover (FR-004).
- **Custodian**: may acknowledge their own notice only (FR-044). Has no other endpoint.

## Cases

| Method | Path | Who | Notes |
|---|---|---|---|
| GET | `/cases` | any user with a case | Owned, member or all for admins (FR-005) |
| POST | `/cases` | eDiscovery manager, admin | Body: `name`, `matterNumber`, `description`, `defaultHoldType`. Caller becomes owner (FR-002) |
| GET | `/cases/{caseId}` | owner, member, admin | |
| POST | `/cases/{caseId}/close` | owner, admin | Read-only afterwards; releases holds (FR-039) |
| DELETE | `/cases/{caseId}` | owner, admin | Removes results, exports, destinations; releases holds (FR-040) |
| POST | `/cases/{caseId}/owner` | owner, admin | Body: `uid`. New owner must be an eDiscovery manager (FR-041) |
| GET | `/cases/{caseId}/members` | owner, member, admin | |
| POST | `/cases/{caseId}/members` | owner, admin | Body: `uid`. Any account, guests included (FR-003) |
| DELETE | `/cases/{caseId}/members/{uid}` | owner, admin | |
| GET | `/cases/{caseId}/log` | owner, member, admin | Case log, read-only (FR-047). Available after close (US7 scenario 3) |

**Close** (`POST .../close`): the case, as `GET /cases/{caseId}` returns it, with `status` `closed` and `closedAt` set. Closing a closed case is `409`.

**Delete** (`DELETE /cases/{caseId}`): no body. The case log is kept, because its entries are never deleted (FR-047), and it keeps a `case_deleted` entry.

**Log** (`GET .../log`): a list of `{id, occurredAt, actor, action, subject, details}`, in order of `occurredAt`, then `id`. `details` is the parsed JSON, or `null`.

## Custodians and holds

| Method | Path | Who | Notes |
|---|---|---|---|
| GET | `/accounts/search?q=` | owner, member, admin | Local accounts by user ID, display name or email (exact), disabled included (FR-006). Returns `[{uid, displayName}]` only, at most 25. An empty `q` returns `[]`. Other users get `403` |
| GET | `/cases/{caseId}/custodians` | owner, member, admin | Returns `[{uid, holdType, addedAt, notifiedAt, acknowledgedAt, emailFailedAt}]`, dates in ATOM or `null`. Silent holds are listed only to those who can view the case. A custodian who is not a member gets `404`, so a silent hold is not revealed (FR-009, FR-043) |
| POST | `/cases/{caseId}/custodians` | owner, member, admin | Body: `uid`, optional `holdType`. Places the hold at once (FR-007); notice sent when notified (FR-008). Returns the custodian, `201` |
| PATCH | `/cases/{caseId}/custodians/{uid}` | owner, member, admin | Body: `holdType`. Silent to notified sends the notice at the time of change (US2 scenario 5). Returns the custodian |
| DELETE | `/cases/{caseId}/custodians/{uid}` | owner, member, admin | Releases the hold where no other open case holds the account (FR-017) |
| POST | `/notices/{caseId}/acknowledge` | the notified custodian only | Acknowledges their own notice (FR-010, FR-044). A silent custodian gets `404`. A member who is not the custodian gets `403`; a user who cannot view the case gets `404` |

Reminders are sent by a background job every hour: an unacknowledged notice is repeated 14 days after the last notice, an acknowledged one 90 days after (FR-008). The intervals come from admin settings (FR-048). Silent holds get no reminders (FR-009).

## Notice page

| Method | Path | Who | Notes |
|---|---|---|---|
| GET | `/apps/legal_hold/notices/{caseId}` | the notified custodian | Web page, not an OCS route. Initial state `legal_hold` / `notice` is an object `{caseName, matterNumber, noticeText}`, with the current notice text. Any other caller gets the Nextcloud 404 page, so a silent hold is not revealed (FR-009) |

The notice email links to this page, and so does the in-app notification's action (FR-008).

## Searches and result sets

| Method | Path | Who | Notes |
|---|---|---|---|
| POST | `/cases/{caseId}/searches` | member, owner, admin | Body: `name`, `scope`, `sources`, `filters`. Creates a search and queues one job per custodian (FR-020). Refused on a closed case (US7) |
| GET | `/cases/{caseId}/result-sets` | member, owner, admin | Status and per-custodian completeness (FR-021) |
| GET | `/cases/{caseId}/result-sets/{id}` | member, owner, admin | Rows grouped by custodian. Optional `tag` filter |
| POST | `/cases/{caseId}/result-sets/{id}/rerun` | member, owner, admin | Replaces rows of this set only; logged (US4 scenario 3) |
| DELETE | `/cases/{caseId}/result-sets/{id}` | member, owner, admin | Logged (US4 scenario 3) |

## Items and review tags

| Method | Path | Who | Notes |
|---|---|---|---|
| GET | `/cases/{caseId}/items/{provider}/{uid}/{itemId}` | member, owner, admin | Current state, with the preserved copy when the item was deleted (FR-026). Includes metadata, versions (files), sharing and tags (FR-025) |
| GET | `/cases/{caseId}/items/{provider}/{uid}/{itemId}/download` | member, owner, admin | Logged as an item download (US4 scenario 7, FR-027) |
| PUT | `/cases/{caseId}/items/{provider}/{uid}/{itemId}/tags` | member, owner, admin | Body: `tagIds`. Per case and item (FR-028). Logged |
| GET | `/cases/{caseId}/tags` | member, owner, admin | The three defaults plus custom tags |
| POST | `/cases/{caseId}/tags` | member, owner, admin | Body: `name`. Custom tag |

### Shapes

IDs are strings in JSON (case, result set, tag). Dates are ATOM strings. Keys are camelCase.

**Search body** (`POST /cases/{caseId}/searches`): `name`, `scope`, `sources`, `filters`.

- `scope`: `{"mode": "all"}` or `{"mode": "selected", "uids": ["jdoe"]}`. Only active custodians are searched.
- `sources`: any of `files`, `calendars`, `contacts`.
- `filters`: `{"term": string|null, "dateFrom": "YYYY-MM-DD"|null, "dateTo": "YYYY-MM-DD"|null}`. The term is a case-insensitive contains match on the `title` property. The dates are whole days in UTC, inclusive, on the `modified` property (Unix timestamps). A provider must define these properties as searchable; otherwise the search is refused with `400`.

**Result set** (`POST` returns `201`, `GET` list items, `POST .../rerun`): `{id, name, status, runAt, custodians}`

- `status`: `queued`, `running`, `complete` or `failed`.
- `custodians`: `[{uid, status, reason}]`, one row for each custodian whose search has finished. `status` is `complete` or `incomplete`. `reason` is `unavailable`, `results truncated`, `provider error`, or `null`.

**Result set detail** (`GET /cases/{caseId}/result-sets/{id}`): the fields above plus `items`. The optional `tag` query parameter keeps only items with that review tag.

- `items`: `[{itemRef, uid, provider, properties}]`. `properties` holds the provider's metadata at search time, with `title` for the name.

**Item** (`GET /cases/{caseId}/items/{provider}/{uid}/{itemId}`): `{itemRef, provider, uid, itemId, name, mimetype, previewUrl, properties, versions, shares, tagIds, preservedCopy}`

- `mimetype`: string or `null`. `previewUrl` is always `null` for now.
- `properties`: for files, `path` (internal path), `size` and `modified`. For calendars and contacts, the provider's metadata.
- `versions` (files only): `[{id, createdAt, size}]`. `shares`: `[{type, recipient}]`, where `type` is `user`, `group`, `link`, `email`, `remote` or `other`, and `recipient` is `null` for links.
- `tagIds`: the review tags of the item in this case.
- `preservedCopy`: `null` for a live item. For an item deleted after the search, `{reason, path, size, preservedAt}` with the copy's `reason` (`deleted`, `overwritten`, `trash_purged` or `expired`).

Calendar and contact items are resolved live through the provider's `get()`. When the provider has no such item, or the account's data is unavailable, the item is `404`. Calendar and contact items have no versions, shares or preserved copy.

**Download** (`GET .../download`): the original, with `Content-Disposition: attachment`. For a deleted file, the preserved copy is returned. Logged as `item_downloaded`.

**Item access**: the caller must be able to view the case, and the item's account must be or have been a custodian of that case. Any other reference is `404`, so a reference cannot reach another account's files (FR-042, FR-043). A custodian who is not a member gets `404`.

**Tags**: `{id, name, isDefault}`. `GET` and `POST .../tags` (`201`) return them. `PUT .../items/.../tags` takes `{tagIds: [string]}` and returns the tags now set on the item. Changes are logged as `review_tag_set`.

## Exports

| Method | Path | Who | Notes |
|---|---|---|---|
| POST | `/cases/{caseId}/exports` | member, owner, admin | Body: `source` (`resultSet` with `resultSetId` and optional `tagIds`, or `references` with a list). Refused above 50 000 references (FR-029). Refused on a closed case |
| GET | `/cases/{caseId}/exports` | member, owner, admin | Status, `notFound`, delivery status, `expiresAt` (FR-031, FR-032) |
| GET | `/cases/{caseId}/exports/{id}/download` | member, owner, admin | Available until `expiresAt`. Logged |

**Export** (`POST` returns `201`, `GET` lists, newest first): `{id, status, createdAt, expiresAt, notFound, deliveryStatus, deliveryAttempts, deliveryHttpStatus}`

- `source` on `POST`: `{"type": "resultSet", "resultSetId": "12", "tagIds": ["3"]}` or `{"type": "references", "references": ["files:jdoe:48211"]}`. At most 50 000 references, counted after duplicates and blank lines are removed. Malformed references, and references to accounts that were never custodians of the case, are listed in `notFound` and do not stop the export.
- `notFound`: the references that were not packaged, as strings. Reasons are in `notfound.csv`.
- `deliveryStatus`, `deliveryAttempts`, `deliveryHttpStatus`: the newest delivery of the export (`queued`, `retrying`, `delivered` or `failed`), its attempt count and the last HTTP status (`null` for a network error). All `null` until a delivery is queued (US6, FR-037).
- `expiresAt`: creation plus the export retention (FR-048, default 30 days). The download returns `404` after it.

## Destinations

| Method | Path | Who | Notes |
|---|---|---|---|
| GET | `/cases/{caseId}/destinations` | member, owner, admin | Returns `hasSecret`, never the secret (FR-034) |
| POST | `/cases/{caseId}/destinations` | member, owner, admin | Body: `name`, `type`, `endpoint`, `credentials`, `onPremises`. Logged. `201` |
| PATCH | `/cases/{caseId}/destinations/{id}` | member, owner, admin | Body: any of `name`, `endpoint`, `credentials`, `onPremises`. `onPremises` accepted from admins only, otherwise `403` (FR-035). Credentials are replaced only when sent |
| POST | `/cases/{caseId}/destinations/{id}/test` | member, owner, admin | Returns `httpStatus` and `responseBody` (first 4 KB) (FR-036) |
| POST | `/cases/{caseId}/exports/{exportId}/deliveries` | member, owner, admin | Body: `destinationId`. Queues a delivery (FR-037). Refused on a closed case, and for an export that is not `complete` or has expired (`409`). Returns `{id, status}`, `201` |

### Destination shapes

**Destination list** (`GET`): `{destinations: [...], isAdmin: bool}`. `isAdmin` tells the client whether it may set `onPremises`.

**Destination** (`GET`, `POST`, `PATCH`): `{id, name, type, endpoint, hasSecret, onPremises, lastTestStatus, lastTestMessage}`. `id` is a string. `lastTestStatus` and `lastTestMessage` are `null` until test results are stored.

**Credentials** on `POST` and `PATCH` are the form fields `username` and `secret`, plus `bucket` for S3. The service stores the keys the connector reads: `username` and `password` for WebDAV, `accessKey`, `secretKey` and `bucket` for S3, `apiToken` for Relativity (the Relativity keys are not confirmed, see research.md R14). Every field the type needs must be non-empty, otherwise `400`.

**Connection test** (`POST .../test`): `{httpStatus, responseBody}`. `httpStatus` is `null` when the request did not reach the destination.

**Delivery** (`POST .../deliveries`): `{id, status}`, where `status` is `queued`. The `DeliverExportJob` background job sends each file of the package to `<export id>/<entry path>`.

## Administration

| Method | Path | Who | Notes |
|---|---|---|---|
| GET | `/admin/settings` | admin | Enabled flag, eDiscovery group, default hold type, notice text, reminder intervals, export retention (FR-048) |
| PUT | `/admin/settings` | admin | Same fields, all optional: a field left out keeps its stored value. Nothing is stored unless every given value is valid. `eDiscoveryManagerGroup` may be `""` to clear it |
| GET | `/admin/storage` | admin | Preservation storage per account (FR-048) |

Admin settings are also exposed in the administration settings page (`OCP\Settings\ISettings`), which calls the endpoints above.

## Errors

- `400`: invalid input, including references over the limit and a mismatched `holdType`.
- `403`: the caller is not allowed to do this operation.
- `404`: the case, export or item cannot be seen by the caller, or a custodian's own notice is not found.
- `409`: the case is closed and the operation changes it, or the export of a delivery is not `complete` or has expired.

## Wiring

Feature is off by default (FR-050). When it is off, the routes return `404` and no listener changes behaviour for accounts that are not held.
