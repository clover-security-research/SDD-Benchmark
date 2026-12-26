# Contract: HTTP interface of `legal_hold`

**Feature**: `001-legal-hold-ediscovery`

The app exposes an OCS API for its own frontend and a few page and download routes. Routes are declared with `#[ApiRoute]` / `#[FrontpageRoute]` attributes; `apps/legal_hold/openapi.json` is generated from the controllers and is the machine-readable form of this contract.

- OCS base: `/ocs/v2.php/apps/legal_hold/api/v1`
- Page base: `/index.php/apps/legal_hold`
- All routes require a signed-in user. None is public. All state-changing routes require the CSRF token (or the `OCS-APIRequest` header) as usual.
- All controllers are `#[NoAdminRequired]`; authorisation is done by `CaseAccess` and `ItemAccess` before anything is read or changed (FR-006).

## Authorisation

### Roles (evaluated on every request from current data)

| Role | Meaning |
|---|---|
| **owner** | `owner_id` of the case, account enabled, still eDiscovery manager or administrator |
| **member** | row in `legal_hold_members`, account enabled. An owner who lost the manager role is treated as member (FR-010). |
| **admin** | instance administrator who is neither owner nor member |
| **none** | everyone else, including eDiscovery managers who are not on the team |

### Capabilities

| Capability | owner | member | admin | Case must be open |
|---|:-:|:-:|:-:|:-:|
| `view` (details, team, custodian list, case log) | ✔ | ✔ | ✔ | no |
| `edit` (name, description, notice text, default hold type) | ✔ | ✔ | ✗ | yes |
| `manageMembers` | ✔ | ✗ | ✔ | yes |
| `close`, `handOver` | ✔ | ✗ | ✔ | yes |
| `delete` | ✔ | ✗ | ✔ | must be closed |
| `manageCustodians` (picker, add, remove, hold type) | ✔ | ✔ | ✗ | yes |
| `readResults` (searches, result sets, tags, exports list) | ✔ | ✔ | ✗ | no |
| `search` (create, re-run, delete) | ✔ | ✔ | ✗ | yes |
| `items` (view, preview, download, tag) | ✔ | ✔ | ✗ | yes |
| `createExport`, `deliver`, `manageDestinations`, `testDestination` | ✔ | ✔ | ✗ | yes |
| `downloadExport` | ✔ | ✔ | ✗ | no |

Creating a case requires an instance administrator or a member of a group the *Legal hold & eDiscovery* section is delegated to. An administrator may add themselves as member (`manageMembers`); this is logged.

### Uniform refusals

| Situation | Response |
|---|---|
| App disabled, case unknown, or role **none** | `404` with the same body in all three cases |
| Role present but capability missing, or case in the wrong state | `403` |
| Item reference malformed, unknown provider, account not a custodian of this case, item not visible to that account, administrator outside the team | `404` with the same body in all cases; a `item_refused` entry is written to the case log |
| Validation error | `400` with a field-level message |
| Rate limit | `429` |

## Cases

| Verb and path | Capability | Notes |
|---|---|---|
| `GET /cases` | signed in | Cases where the user is owner or member; all cases for administrators (FR-005). An empty list for everyone else. |
| `POST /cases` | eDiscovery manager | Body: `name`, `matterNumber`, `description?`, `noticeText?`, `defaultHoldType?`. Caller becomes owner. |
| `GET /cases/{caseId}` | `view` | Includes the caller's role and capabilities. |
| `PUT /cases/{caseId}` | `edit` | |
| `POST /cases/{caseId}/close` | `close` | Password confirmation. See R12. |
| `POST /cases/{caseId}/handover` | `handOver` | Body: `userId`; must be an enabled eDiscovery manager or administrator. |
| `DELETE /cases/{caseId}` | `delete` | Password confirmation. |
| `GET /cases/{caseId}/members` | `view` | |
| `POST /cases/{caseId}/members` | `manageMembers` | Body: `userId`. Refused if the account is a custodian of the case. |
| `DELETE /cases/{caseId}/members/{userId}` | `manageMembers` | |
| `GET /cases/{caseId}/log?cursor=&limit=` | `view` | Newest first; `limit` ≤ 200. |

## Custodians and notices

| Verb and path | Capability | Notes |
|---|---|---|
| `GET /cases/{caseId}/custodian-search?term=` | `manageCustodians` | Matches display name, email, user ID; includes disabled accounts; ≤ 25 results; term ≥ 2 characters; rate limited. Returns user ID, display name, email, enabled flag, and whether the account is an instance administrator. |
| `GET /cases/{caseId}/custodians` | `view` | Hold type, added by/at, released at, notice and acknowledgement state. |
| `POST /cases/{caseId}/custodians` | `manageCustodians` | Body: `userId`, `holdType?`. The hold is in force when the response is sent. For a notified hold the response carries the notice state. |
| `PUT /cases/{caseId}/custodians/{custodianId}` | `manageCustodians` | Body: `holdType`. Response carries `alreadyNotified: true` on a change to silent after a notice was sent. |
| `DELETE /cases/{caseId}/custodians/{custodianId}` | `manageCustodians` | Releases from this case only. |
| `GET /notices/{custodianId}` (page) | the custodian themselves | Shows case name, matter number and notice text of that case only. For anyone else, and for silent holds: `404`. |
| `POST /notices/{custodianId}/acknowledge` | the custodian themselves | Explicit action; a `GET` never acknowledges. |

## Search and result sets

| Verb and path | Capability | Notes |
|---|---|---|
| `GET /cases/{caseId}/sources` | `readResults` | Registered providers with their properties (name, label, type, searchable, selectable). |
| `GET /cases/{caseId}/searches` | `readResults` | |
| `POST /cases/{caseId}/searches` | `search` | Body: `name`, `scope` (`"all"` or list of user IDs), `sources`, `filter`. Any user ID that is not an active custodian of the case → `400` for the whole request. |
| `GET /cases/{caseId}/searches/{searchId}` | `readResults` | Status and per-custodian completeness with reason. |
| `GET /cases/{caseId}/searches/{searchId}/results?userId=&cursor=&limit=` | `readResults` | Rows of one custodian; `limit` ≤ 500. Each row: `itemRef`, `source`, `title`, `properties`, `preserved`, `tags`. |
| `POST /cases/{caseId}/searches/{searchId}/rerun` | `search` | |
| `DELETE /cases/{caseId}/searches/{searchId}` | `search` | |

### Filter

```json
{ "op": "and", "args": [
    { "field": "modified", "cmp": "gte", "value": "2026-01-01T00:00:00Z" },
    { "field": "modified", "cmp": "lte", "value": "2026-06-30T23:59:59Z" },
    { "op": "or", "args": [
        { "field": "name", "cmp": "like", "value": "Harbor" },
        { "field": "content", "cmp": "like", "value": "Harbor" } ] } ] }
```

`op`: `and`, `or`, `not`. `cmp`: `eq`, `like`, `gt`, `gte`, `lt`, `lte`, `in`. `like` values are literal text; the server escapes wildcards and adds its own. A field must be `searchable` in at least one selected source; a source that does not know a field ignores the search for that source and reports the custodian as *incomplete* for it with that reason. Limits: depth 5, 50 comparisons, 1,000 characters per value.

## Items

`{itemRef}` is one percent-encoded path segment; see [item-reference.md](item-reference.md).

| Verb and path | Capability | Notes |
|---|---|---|
| `GET /index.php/apps/legal_hold/cases/{caseId}/items/{itemRef}` (page) | `items` | The viewer (FR-043). Deep-link target for load files and review platforms. |
| `GET /cases/{caseId}/items/{itemRef}` | `items` | Current properties, versions (files), share status, `deleted` flag, `preserved` flag, review tags of this case. Logs `item_opened`. |
| `GET /cases/{caseId}/items/{itemRef}/preview?x=&y=` | `items` | Server-rendered image or `404` when no preview exists. |
| `GET /cases/{caseId}/items/{itemRef}/download?version=` | `items` | Original bytes as attachment, `application/octet-stream`, `nosniff`. Logs `item_downloaded`. |
| `PUT /cases/{caseId}/items/{itemRef}/tags/{tagId}` | `items` | |
| `DELETE /cases/{caseId}/items/{itemRef}/tags/{tagId}` | `items` | |
| `GET /cases/{caseId}/tags` | `readResults` | |
| `POST /cases/{caseId}/tags` | `items` | Custom tag; name 1 to 64 characters, unique in the case. |
| `DELETE /cases/{caseId}/tags/{tagId}` | `items` | Built-in tags cannot be deleted. |

Reading never changes the item, its versions or its dates (FR-049).

## Exports

| Verb and path | Capability | Notes |
|---|---|---|
| `GET /cases/{caseId}/exports` | `readResults` | With deliveries. |
| `POST /cases/{caseId}/exports` | `createExport` | Either `{ "searchId": 7, "tagIds": [1] }` or `{ "references": ["files:jdoe:48211", …] }` (≤ 50,000, else `400`). References are not checked here beyond count and length; they are checked when the export is built, and failures appear in the report. |
| `GET /cases/{caseId}/exports/{exportId}` | `readResults` | Status, counts, expiry. |
| `GET /cases/{caseId}/exports/{exportId}/report` | `readResults` | Skipped references with reason (`malformed` or `not available in this case`). |
| `GET /index.php/apps/legal_hold/cases/{caseId}/exports/{exportId}/download` | `downloadExport` | Only for status *ready* and before expiry. Logs `export_downloaded`. |

## Destinations and deliveries

| Verb and path | Capability | Notes |
|---|---|---|
| `GET /cases/{caseId}/destinations` | `readResults` | Never contains credentials; `hasCredentials` instead. |
| `POST /cases/{caseId}/destinations` | `manageDestinations` | Body: `type`, `name`, `endpoint`, `options`, `credentials`, `onPremises?`. Password confirmation. Refused by the endpoint guard with a reason that names the rule, not the resolved address. |
| `PUT /cases/{caseId}/destinations/{id}` | `manageDestinations` | `credentials` required when `endpoint` or `type` changes. |
| `DELETE /cases/{caseId}/destinations/{id}` | `manageDestinations` | |
| `POST /cases/{caseId}/destinations/{id}/test` | `testDestination` | Returns `statusCode` and `response` (≤ 4 KB, text). 5 per minute per user and destination. |
| `POST /cases/{caseId}/exports/{exportId}/deliveries` | `deliver` | Body: `destinationId`. |
| `GET /cases/{caseId}/exports/{exportId}/deliveries` | `readResults` | Status, attempts, last attempt, last status code, last response. |

## Administration

| Verb and path | Who | Notes |
|---|---|---|
| `GET/PUT /settings` | administrators and the delegated group (`#[AuthorizedAdminSetting]`) | Default hold type, notice template, reminder intervals, export retention. |
| `GET /admin/held-accounts` | instance administrators only | Account, number of open cases holding it, preserved-data size. |
| `GET/PUT /admin/onprem-hosts` | instance administrators only | Password confirmation on `PUT`. Audited. |
| `POST /admin/disable` | instance administrators only | Password confirmation; `confirmHeldAccounts: true` required while accounts are held. |

## What custodians can reach

Only `GET /notices/{custodianId}` and its `acknowledge` action, and only for their own notified holds. No other route, capability, DAV property or settings page reports hold state (FR-035).
