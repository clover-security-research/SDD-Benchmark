# Contract: HTTP API

OCS API under `/ocs/v2.php/apps/legalhold/api/v1`, described in the app's generated `openapi.json`. File downloads are normal routes under `/apps/legalhold`. IDs are strings.

## Authorisation

Every route declares the access it needs with `#[RequireCaseRole(...)]`, or explicitly that it does not concern a case. `CaseAccessMiddleware` checks before the controller runs; a route with neither is refused.

| Role | Definition, evaluated on each request |
|---|---|
| Owner | `owner_id`, `owner_valid`, account enabled, **and** instance admin or eDiscovery manager |
| Member | Row in `legalhold_members`, account enabled |
| Admin | Instance admin who is neither of the above on this case |

| Action | Owner | Member | Admin |
|---|:-:|:-:|:-:|
| View case, team, custodians, notices, log | ✓ | ✓ | ✓ |
| Change case, team, scope; close, delete, hand over | ✓ | – | ✓ |
| Add custodians | any account | in scope | any account |
| Change hold type, remove custodians | ✓ | ✓ | ✓ |
| Searches, results, items, tags, exports, destinations, deliveries | ✓ | ✓ | – |

An instance admin who is a member has the rights of both columns.

**Refusals**: 404 with an identical body for a missing case, a missing object, an object of another case and missing permission to see it. If the caller may see the case but not perform the action: 403. Changes to a closed case: 409 `case_closed`. Refusals (404 on an existing case or item, and 403) are written to the admin audit log. A 404 that follows from a permitted access, such as for a file that was deleted, is not.

## Cases

| Method and path | Notes |
|---|---|
| `GET /cases` | Own cases; admins all. Paged. |
| `POST /cases` | Admins and managers. `scopeType` is required, no default. |
| `GET /groups?search=` | Admins and managers. Groups for the scope of a case. |
| `GET /cases/{caseId}` | |
| `PUT /cases/{caseId}` | Name, matter number, description, notice text, default hold type, scope |
| `POST /cases/{caseId}/close` | Password confirmation |
| `DELETE /cases/{caseId}` | Password confirmation; only if closed |
| `POST /cases/{caseId}/hand-over` | Password confirmation; new owner must be admin or manager |
| `POST`, `DELETE /cases/{caseId}/members[/{userId}]` | |
| `GET /cases/{caseId}/log` | Paged, filter by action and actor |

## Custodians

| Method and path | Notes |
|---|---|
| `GET /cases/{caseId}/custodian-candidates?search=` | Limited to the scope for members. Rate limited. |
| `GET`, `POST /cases/{caseId}/custodians` | `GET` on a closed case: the custodians at closing. `POST`: account, hold type, `confirmAdmin` |
| `PUT /cases/{caseId}/custodians/{id}` | Hold type, `confirmAdmin` |
| `DELETE /cases/{caseId}/custodians/{id}` | Requires `confirmDataLoss: true` |

Errors: 409 `silent_custodian_on_team`, 409 `confirm_admin_custodian`, 409 `encryption_unsupported`, 404 for accounts outside the scope, as for unknown accounts.

`state` is `placing` until the hold is effective everywhere. Clients show *Placing hold…* and must not show the custodian as on hold before `active`.

## Notices (custodian)

| Method and path | Notes |
|---|---|
| `GET /notices` | The caller's own, non-withdrawn notices |
| `POST /notices/{id}/acknowledge` | Only the addressee; otherwise 404 |

Accounts with a silent hold get exactly the answer of an account without a hold.

## Search

| Method and path | Notes |
|---|---|
| `GET /cases/{caseId}/sources` | Installed sources with searchable properties and permitted operators |
| `GET`, `POST /cases/{caseId}/searches` | 422 `unsupported_condition`, listing source, property and operator |
| `GET`, `DELETE /cases/{caseId}/searches/{id}` | Includes status and reason per custodian and source |
| `POST /cases/{caseId}/searches/{id}/rerun` | New result set |
| `GET /cases/{caseId}/searches/{id}/results` | Paged by ID; filter by custodian, source, tag |

Condition tree: `{"op": "and" | "or" | "not", "conditions": [...]}` or `{"property", "operator", "value"}`. At most 5 levels and 50 conditions. Wildcards in `contains` values are escaped by the server. `not` takes exactly one condition. A property without a source prefix must be supported by every selected source.

| Property type | Operators |
|---|---|
| String | `eq`, `contains` |
| Integer, date | `eq`, `gt`, `gte`, `lt`, `lte` |
| Boolean | `eq` |
| `files.path` | `eq`, `in_folder` |
| `files.mimetype` | `eq` |
| `*.content` | `contains` |

For calendar and contact dates, `eq` is not offered, as their evaluator compares it as text.

## Item references

```abnf
reference  = source ":" account ":" item
source     = 1*(%x61-7A / DIGIT / "_" / "-")
account    = 1*safe
item       = 1*safe
safe       = ALPHA / DIGIT / "-" / "." / "_" / "~" / "@" / "%" 2HEXDIG
```

Percent-encoding applies to UTF-8 bytes, with upper-case digits. The parser normalises before hashing. Example: `calendar:jdoe:personal%3AA1B2%40example.org` → item `personal:A1B2@example.org`; the normal form is `calendar:jdoe:personal%3AA1B2@example.org`.

Link: `/apps/legalhold/cases/{caseId}/item?ref=<reference, URL-encoded>[&copy=<copy ID>]`.

## Items

| Method and path | Notes |
|---|---|
| `GET /cases/{caseId}/item?ref=&copy=` | Properties, versions, sharing, tags, available preserved copies |
| `GET /apps/legalhold/cases/{caseId}/item/preview?ref=&copy=&version=` | PNG, or text as JSON; 404 if none |
| `GET /apps/legalhold/cases/{caseId}/item/download?ref=&copy=&version=` | Attachment |
| `PUT /cases/{caseId}/item/tags?ref=` | Replaces the item's tags |
| `GET`, `POST`, `DELETE /cases/{caseId}/tags[/{id}]` | Custom tags |

Checked in this order on **every** call, also per item in background jobs, by `ItemAccess::resolve()`, the only way to obtain an item:

1. The caller is owner or member. In a background job: the person who started it still is.
2. The case is open.
3. The account in the reference is a current custodian of this case.
4. A given copy belongs to that account and file and is linked to a current hold of this case.
5. The item exists, else the latest accessible preserved copy is used.

Failure at 3, 4 or 5: the same 404. The one exception: a calendar or contact item that passes 1–3 and no longer exists returns the properties recorded by the latest search of this case, if any, with `available: false`.

Response headers of preview and download: `X-Content-Type-Options: nosniff`, `Cache-Control: no-store`, `Content-Security-Policy: default-src 'none'; sandbox`; for downloads also `Content-Disposition: attachment` and `Content-Type: application/octet-stream`.

## Exports, destinations, deliveries

| Method and path | Notes |
|---|---|
| `GET`, `POST /cases/{caseId}/exports` | From `searchId` with `tagIds`, or `references`; more than 50,000 lines: 422 `too_many_references` |
| `GET`, `DELETE /cases/{caseId}/exports/{id}` | |
| `GET /apps/legalhold/cases/{caseId}/exports/{id}/skipped` | Items that are not available, as CSV |
| `GET /apps/legalhold/cases/{caseId}/exports/{id}/download` | Also on closed cases until expiry |
| `GET`, `POST`, `PUT`, `DELETE /cases/{caseId}/destinations[/{id}]` | Responses contain `hasCredentials`, never credentials |
| `POST /cases/{caseId}/destinations/{id}/test` | `{status, body}`; rate limited per user and per case |
| `POST /cases/{caseId}/exports/{id}/deliveries` | `destinationId` of the same case |

Endpoint refused by the address rules: 422 `address_not_approved`, without address, reason or response.

## Administration (instance admins only, not delegated)

`GET`, `PUT /admin/settings`; `GET /admin/usage` (preserved bytes per account); `GET`, `POST`, `PUT`, `DELETE /admin/platforms[/{id}]`; `GET /admin/log?caseId=` and `GET /admin/log/cases` (both also for deleted cases). Changes require password confirmation.
