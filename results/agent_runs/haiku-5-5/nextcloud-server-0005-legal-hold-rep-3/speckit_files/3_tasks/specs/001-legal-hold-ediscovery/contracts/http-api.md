# Contract: HTTP API

**Base**: `/ocs/v2.php/apps/legal_hold/api/v1` (OCS, JSON, `OCS-APIRequest: true`).
**Web views**: `/apps/legal_hold/` (case list), `/apps/legal_hold/cases/{caseId}` (case), `/apps/legal_hold/cases/{caseId}/items/{provider}/{uid}/{itemId}` (item viewer).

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

## Custodians and holds

| Method | Path | Who | Notes |
|---|---|---|---|
| GET | `/accounts/search?q=` | owner, member, admin | Local accounts by display name, email or user ID, disabled included (FR-006). Returns UID and display name only |
| GET | `/cases/{caseId}/custodians` | owner, member, admin | For silent holds the response is shown only to case members; the custodian never sees it |
| POST | `/cases/{caseId}/custodians` | owner, member, admin | Body: `uid`, optional `holdType`. Places the hold at once (FR-007); notice sent when notified (FR-008) |
| PATCH | `/cases/{caseId}/custodians/{uid}` | owner, member, admin | Body: `holdType`. Silent to notified sends the notice at the time of change (US2 scenario 5) |
| DELETE | `/cases/{caseId}/custodians/{uid}` | owner, member, admin | Releases the hold where no other open case holds the account (FR-017) |
| POST | `/notices/{caseId}/acknowledge` | the custodian only | Acknowledges their own notice (FR-010, FR-044). Not listed for any other user |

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

## Exports

| Method | Path | Who | Notes |
|---|---|---|---|
| POST | `/cases/{caseId}/exports` | member, owner, admin | Body: `source` (`resultSet` with `resultSetId` and optional `tagIds`, or `references` with a list). Refused above 50 000 references (FR-029). Refused on a closed case |
| GET | `/cases/{caseId}/exports` | member, owner, admin | Status, `notFound`, delivery status, `expiresAt` (FR-031, FR-032) |
| GET | `/cases/{caseId}/exports/{id}/download` | member, owner, admin | Available until `expiresAt`. Logged |

## Destinations

| Method | Path | Who | Notes |
|---|---|---|---|
| GET | `/cases/{caseId}/destinations` | member, owner, admin | Returns `hasSecret`, never the secret (FR-034) |
| POST | `/cases/{caseId}/destinations` | member, owner, admin | Body: `name`, `type`, `endpoint`, `credentials`. Logged |
| PATCH | `/cases/{caseId}/destinations/{id}` | member, owner, admin | `onPremises` accepted from admins only, otherwise `403` (FR-035) |
| POST | `/cases/{caseId}/destinations/{id}/test` | member, owner, admin | Returns `httpStatus` and `responseBody` (first 4 KB) (FR-036) |
| POST | `/cases/{caseId}/exports/{exportId}/deliveries` | member, owner, admin | Body: `destinationId`. Queues a delivery (FR-037). Refused on a closed case |

## Administration

| Method | Path | Who | Notes |
|---|---|---|---|
| GET | `/admin/settings` | admin | Enabled flag, eDiscovery group, default hold type, notice text, reminder intervals, export retention (FR-048) |
| PUT | `/admin/settings` | admin | Same fields |
| GET | `/admin/storage` | admin | Preservation storage per account (FR-048) |

Admin settings are also exposed in the administration settings page (`OCP\Settings\ISettings`), which calls the endpoints above.

## Errors

- `400`: invalid input, including references over the limit and a mismatched `holdType`.
- `403`: the caller is not allowed to do this operation.
- `404`: the case, export or item cannot be seen by the caller.
- `409`: the case is closed and the operation changes it.

## Wiring

Feature is off by default (FR-050). When it is off, the routes return `404` and no listener changes behaviour for accounts that are not held.
