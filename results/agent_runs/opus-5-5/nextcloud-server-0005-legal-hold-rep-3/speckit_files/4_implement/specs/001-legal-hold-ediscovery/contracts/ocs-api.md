# Contract: OCS API (`legal_hold`)

Base path: `/ocs/v2.php/apps/legal_hold/api/v1`. Every request needs `OCS-APIRequest: true` and a logged-in session or app password. Responses use the standard OCS envelope (`ocs.meta`, `ocs.data`). The machine-readable contract is `apps/legal_hold/openapi.json`, generated from the controllers. This document is the source it must match.

## Roles and error semantics

| Role | Who |
|---|---|
| `admin` | Instance admin |
| `manager` | Member of a group delegated `OCA\LegalHold\Settings\Admin` ("eDiscovery manager") |
| `owner` | `lh_cases.owner_uid` |
| `member` | Row in `lh_case_members` |
| `team` | `owner` ∪ `member` ∪ `admin` |
| `custodian-self` | The custodian named in the path, acting on their own notice |

Authorisation is resolved **before** any case data is read (FR-005):

| Situation | HTTP | Body |
|---|---|---|
| Case does not exist **or** caller has no role on it | 404 | `{"message": "Case not found"}`. The two cases cannot be told apart. |
| Caller has a role, but not the one the action needs (e.g. member closes a case) | 403 | `{"message": "Not allowed"}` |
| Write on a closed case | 409 | `{"message": "Case is closed"}` |
| Item reference whose user is not a current custodian, unknown source, or other account's item | 404 | `{"message": "Item not found"}` (logged as `item.access_refused`) |
| Validation error | 400 | `{"message": "...", "field": "..."}` |
| Opening a case as a non-manager, non-admin | 403 | |

## Cases

| Method & path | Role | Request | Response `data` | Logged (case log / admin audit) |
|---|---|---|---|---|
| `GET /cases` | any user | `?status=open\|closed` | `Case[]`, own cases only; admins get all (FR-004) | – |
| `POST /cases` | admin, manager | `{name, matterNumber, description?, defaultHoldType?}` | `Case` (status `open`, owner = caller) | `case.opened` / audit |
| `GET /cases/{caseId}` | team | | `Case` + `role` of caller | – |
| `PUT /cases/{caseId}` | team (open) | `{name?, matterNumber?, description?, defaultHoldType?, noticeText?}` | `Case` | `case.updated` |
| `POST /cases/{caseId}/close` | owner, admin | | `Case` (status `closed`, `closedAt`) | `case.closed` / audit |
| `DELETE /cases/{caseId}` | owner, admin; case must be closed | | `{}` | archived to audit as `legal_hold.caselog.archived`, plus `legal_hold.case.deleted` |
| `POST /cases/{caseId}/handover` | owner, admin | `{newOwner}` (must be manager or admin) | `Case` | `case.handed_over` / audit |

`Case` = `{id, name, matterNumber, description, owner: {uid, displayName}, status, defaultHoldType, noticeText, createdAt, closedAt, role}`.

## Members

| Method & path | Role | Request | Response | Logged |
|---|---|---|---|---|
| `GET /cases/{caseId}/members` | team | | `Member[]` (`{uid, displayName, isGuest, addedBy, addedAt, isCustodian}`) | – |
| `POST /cases/{caseId}/members` | owner, admin (open) | `{uid}` | `Member`. `warning: "is_custodian"` if the account is also a custodian. | `member.added` |
| `DELETE /cases/{caseId}/members/{uid}` | owner, admin (open) | | `{}` | `member.removed` |

## Custodians and holds

| Method & path | Role | Request | Response | Logged |
|---|---|---|---|---|
| `GET /cases/{caseId}/users?search=` | team (open) | `search` ≥ 1 char; matches display name, email and user ID, **including disabled accounts** (FR-008); max 25 | `{uid, displayName, email, enabled}[]` | – |
| `GET /cases/{caseId}/custodians` | team | | `Custodian[]` | – |
| `POST /cases/{caseId}/custodians` | team (open) | `{uids: string[], holdType?}` (max 100 per call) | `{added: Custodian[], alreadyPresent: uid[], warnings: [{uid, code: "is_team_member"}]}` | per uid: `custodian.added` / audit; `notice.sent` or `notice.not_deliverable`; audit `hold.placed` on account transition |
| `PUT /cases/{caseId}/custodians/{uid}` | team (open) | `{holdType}` | `Custodian` | `custodian.hold_type_changed` (+ `notice.sent` for silent→notified) |
| `DELETE /cases/{caseId}/custodians/{uid}` | team (open) | | `{}` | `custodian.removed` / audit; audit `hold.released` if no other open case holds the account |

`Custodian` = `{uid, displayName, enabled, holdType, addedBy, addedAt, noticeStatus, noticeSentAt, lastReminderAt, acknowledgedAt}`.

A hold is effective when the `POST` returns, since the DB transaction has committed (FR-010).

## Notices (custodian side)

| Method & path | Role | Request | Response | Logged |
|---|---|---|---|---|
| `POST /notices/{custodianId}/acknowledge` | custodian-self, and only for a notified hold on an open case; anyone else gets 404 | | `{acknowledgedAt}` | `notice.acknowledged` |

This is the target of the notification's **Acknowledge** action. The email links to the notification centre (`/apps/legal_hold/notice/{custodianId}`, a small page that only renders for custodian-self).

## Searches and result sets

| Method & path | Role | Request | Response | Logged |
|---|---|---|---|---|
| `GET /sources` | admin, manager, or member of any case | | `[{id, name, properties: [{name, title, type, searchable, selectable, detailOnly, indexed}]}]` from the registry | – |
| `GET /cases/{caseId}/searches` | team | | `Search[]` | – |
| `POST /cases/{caseId}/searches` | team (open) | `{name, scope: {all: true} \| {uids: string[]}, sources: string[], filter?: FilterTree}` | `Search` (status `queued`) | `search.created` |
| `POST /cases/{caseId}/searches/{searchId}/rerun` | team (open) | | `Search` (status `queued`) | `search.rerun` |
| `DELETE /cases/{caseId}/searches/{searchId}` | team (open) | | `{}` | `search.deleted` |
| `GET /cases/{caseId}/searches/{searchId}` | team | | `Search` + `custodians: [{uid, source, status, reason, resultCount}]` | – |
| `GET /cases/{caseId}/searches/{searchId}/results` | team | `?uid=&source=&tag=&limit=100&offset=` | `{total, rows: [{itemRef, uid, source, itemId, title, metadata, tags: string[], accessible: bool}]}` | – |

`Search` = `{id, name, scope, sources, filter, status, createdBy, createdAt, startedAt, finishedAt, resultCount, incompleteCustodians: uid[]}`.

`accessible = false` marks rows whose user is no longer a custodian. They are shown but cannot be opened (spec edge case).

### Filter tree

```json
{ "op": "and", "args": [
  { "field": "modified", "cmp": "gte", "value": 1772323200 },
  { "field": "modified", "cmp": "lte", "value": 1782777599 },
  { "op": "or", "args": [
    { "field": "name", "cmp": "like", "value": "%Harbor%" },
    { "field": "content", "cmp": "like", "value": "%Harbor%" }
  ]}
]}
```

- `op` ∈ `and`, `or` (≥ 1 arg) and `not` (exactly 1 arg). The maximum depth is 5 and the maximum number of leaves is 50.
- `cmp` ∈ `eq`, `like`, `gt`, `gte`, `lt`, `lte`, `in`. These map to `ISearchComparison::COMPARE_*`.
- `field` must be `searchable` in **every** selected source. The value must match the field's `SearchPropertyType`: `datetime` is a Unix timestamp, `integer` an int, `boolean` a bool, `string` a string, and `in` takes an array of up to 1,000 values.
- Validation errors are returned as 400 with `field`.

## Item viewer, download, tags

`{itemRef}` is URL-encoded ([item-reference.md](./item-reference.md)).

| Method & path | Role | Response | Logged |
|---|---|---|---|
| `GET /cases/{caseId}/items/{itemRef}` | team + custodian rule | `{itemRef, source, uid, itemId, state: "live"\|"preserved"\|"unavailable", title, properties: {...all incl. detail-only}, propertyErrors: {...}, preserved?: {reason, preservedAt, sha256, originalPath}, versions?: [{versionId, mtime, size}], sharing?: {...}, tags: Tag[]}` | `item.opened` (or `item.unavailable`) |
| `GET /cases/{caseId}/items/{itemRef}/preview?x=&y=` | team + custodian rule | image (live files only); 404 otherwise | – |
| `GET /cases/{caseId}/items/{itemRef}/download` | team + custodian rule | `StreamResponse` of the original bytes, `Content-Disposition: attachment` | `item.downloaded` |
| `GET /cases/{caseId}/tags` | team | `Tag[]` (`{id, name, builtin}`) | – |
| `POST /cases/{caseId}/tags` | team (open) | `{name}` → `Tag` | `tag.created` |
| `DELETE /cases/{caseId}/tags/{tagId}` | team (open), non-builtin | `{}` | `tag.deleted` |
| `PUT /cases/{caseId}/items/{itemRef}/tags` | team (open) + custodian rule | `{tagIds: int[]}` → `Tag[]` | `item.tagged` / `item.untagged` per change |

Download routes are also exposed as non-OCS controller routes (`/apps/legal_hold/cases/{caseId}/items/{itemRef}/download`), so browsers can download directly. They require the same session and CSRF rules as other `index.php` routes, and are GET-only and side-effect free apart from the log entry.

## Exports

| Method & path | Role | Request | Response | Logged |
|---|---|---|---|---|
| `GET /cases/{caseId}/exports` | team | | `Export[]` | – |
| `POST /cases/{caseId}/exports` | team (open) | `{origin: "result_set", searchId, tagIds?: int[]}` **or** `{origin: "references", references: string[] \| string}` | `Export` (status `queued`) + `malformed: [{line, text}]`. Over 50,000 distinct references gives **400**, with nothing created. | `export.created` / audit |
| `GET /cases/{caseId}/exports/{exportId}` | team | | `Export` + `rejected: [{line, itemRef, reason}]` (paged) | – |
| `GET /cases/{caseId}/exports/{exportId}/download` | team | ZIP stream; **410** if expired | | `export.downloaded` |

`Export` = `{id, origin, searchId, status, itemCount, rejectedCount, size, sha256, createdBy, createdAt, expiresAt, error, deliveries: Delivery[]}`.

Exports and downloads of a **closed** case: create gives 409, while download still works until expiry (FR-006).

## Destinations and delivery

| Method & path | Role | Request | Response | Logged |
|---|---|---|---|---|
| `GET /cases/{caseId}/destinations` | team | | `Destination[]` | – |
| `GET /onprem-hosts` | team of any open case, admin | | `string[]` (approved hosts, for the *On-premises platform* picker) | – |
| `POST /cases/{caseId}/destinations` | team (open) | `{type, name, endpoint, onprem: bool, credentials: {...}}` | `Destination` | `destination.added` |
| `PUT /cases/{caseId}/destinations/{id}` | team (open) | same; omitted or empty credential fields keep stored values | `Destination` | `destination.changed` |
| `DELETE /cases/{caseId}/destinations/{id}` | team (open) | | `{}` | `destination.removed` |
| `POST /cases/{caseId}/destinations/{id}/test` | team (open) | | `{httpStatus: int\|null, message: string (≤ 4096 bytes, plain text), refused: bool}` | `destination.tested` |
| `POST /cases/{caseId}/exports/{exportId}/deliveries` | team (open) | `{destinationId}` | `Delivery` (status `queued`) | `delivery.requested` |

- `Destination` = `{id, type, name, endpoint, onprem, hasCredentials: true, credentialHint, lastTestStatus, lastTestMessage, createdBy, updatedAt}`. Secrets are **never** returned (FR-037).
- `Delivery` = `{id, destinationId, status, attempts, firstAttemptAt, lastAttemptAt, nextAttemptAt, lastHttpStatus, lastMessage}`.
- Credential shapes: `webdav` `{username, password}`, `s3` `{accessKey, secret, region, bucket}`, `relativity` `{token, workspaceId}`.
- `onprem: true` with an endpoint host not in the approved list gives 400 `field: endpoint`.
- An outbound refusal gives `refused: true` and the message from [outbound-delivery.md](./outbound-delivery.md).

## Case log

| Method & path | Role | Response |
|---|---|---|
| `GET /cases/{caseId}/log?limit=100&offset=&action=` | team | `{total, entries: [{id, actor, actorDisplayName, action, subjectType, subject, details, createdAt}]}` |

There is no write endpoint. The log is append-only (FR-042).

## Admin settings

| Method & path | Role | Request / Response |
|---|---|---|
| `GET /settings` | admin, manager (`#[AuthorizedAdminSetting(Admin::class)]`) | `{defaultHoldType, noticeTemplate, reminderIntervalUnackDays, reminderIntervalAckDays, exportRetentionDays, encryptionWarning: bool, auditAppEnabled: bool}` |
| `PUT /settings` | admin, manager | same fields (validated: intervals 1–365 days, retention 1–3650 days) |
| `GET /settings/held-accounts` | **admin only** | `[{uid, displayName, heldSince, preservedBytes, caseCount}]` (US8-3). This is admin-only because the list would reveal holds, including silent ones, from cases a delegated manager is not on (FR-004). |
| `GET /settings/onprem-hosts` | **admin only** | `string[]` |
| `PUT /settings/onprem-hosts` | **admin only** | `{hosts: string[]}`. Each entry must be a valid hostname, lowercased, with no scheme, port or path. Audited as `legal_hold.onprem_hosts.changed` with old and new lists. |
