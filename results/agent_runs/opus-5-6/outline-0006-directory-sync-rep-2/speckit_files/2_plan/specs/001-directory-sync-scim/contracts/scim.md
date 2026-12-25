# Contract: SCIM 2.0 interface

Base address: `<URL>/scim/v2`, the same for every workspace. RFC 7643/7644. Responses use `application/scim+json`; requests may use that or `application/json`.

## Authentication

`Authorization: Bearer ol_scim_…` on every request, including discovery. A missing, unknown, expired or revoked token, or a connection that is off or unavailable, gives an identical `401` with `WWW-Authenticate: Bearer`. Session cookies, API keys and OAuth tokens are not accepted. With `SCIM_ENABLED=false` every path is `404`.

## Resources

| Method and path | Result |
|---|---|
| `GET /ServiceProviderConfig`, `/ResourceTypes`, `/Schemas` (and by id) | 200. `patch` and `filter` supported (max 200); `bulk`, `sort`, `etag`, `changePassword` not. |
| `GET /Users`, `GET /Groups` | 200 list |
| `POST /Users` | 201 when an account is created, linked or reactivated |
| `POST /Groups` | 201 |
| `GET`, `PUT`, `PATCH` `/{resource}/{id}` | 200 with the resulting state |
| `DELETE /Users/{id}` | 204; suspends. Repeating it also gives 204, and `GET` still returns the person with `active: false`. |
| `DELETE /Groups/{id}` | 204; removes the group |

`/Me`, `/Bulk` and `/.search` return `501`.

**Lists**: `startIndex` (from 1), `count` (default 100, maximum 200, 0 allowed), `attributes`, `excludedAttributes`. Order is stable. `/Users` includes unmanaged and suspended people. `/Groups` includes only groups created by the directory.

**Filters**: `attribute eq "value"` with `userName`, `externalId`, `emails[type eq "work"].value`, `displayName` (groups) or `id`. Emails ignore case. Anything else, including `and`/`or`, is `400 invalidFilter`.

## User

```json
{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:User",
    "urn:ietf:params:scim:schemas:extension:outline:2.0:User"
  ],
  "id": "8f0c…", "externalId": "00u1…",
  "userName": "ana@example.com",
  "name": { "formatted": "Ana Ruiz" }, "displayName": "Ana Ruiz",
  "emails": [{ "value": "ana@example.com", "type": "work", "primary": true }],
  "title": "Engineer",
  "photos": [{ "value": "https://…", "type": "photo" }],
  "active": true,
  "groups": [{ "value": "a1b2…", "display": "Engineering" }],
  "urn:ietf:params:scim:schemas:extension:outline:2.0:User": { "role": "member" },
  "meta": { "resourceType": "User", "created": "…", "lastModified": "…", "location": "…" }
}
```

- `role` accepts `admin`, `member`, `viewer`, `guest`, ignoring case. Responses return the role in effect.
- Name is `displayName`, else `name.formatted`, else given plus family name.
- The primary email is the one marked `primary`, else type `work`, else the first. It must equal `userName`.
- `active` accepts booleans and the text `"true"`/`"false"` in any case. Responses report the real state, so an admin's suspension shows as `false`.
- `password` is accepted and ignored. It is never stored, returned or logged.
- An id from an effectively linked workspace resolves to the person with the same email here, and the response has the id from here. Otherwise `404`.

## Group

`displayName`, `externalId` and `members[{ value, display, type: "User" }]`. Members must be ids of people in the connected workspace; one invalid id refuses the whole request. `excludedAttributes=members` is supported.

## PATCH

`add`, `replace` and `remove`, with the operation name in any case. Supported forms include a missing `path` with an object value, `emails[type eq "work"].value`, URN-prefixed paths, `members[value eq "<id>"]`, and `remove` on `members` with a value array. All operations apply or none do. At most 1,000 member changes per request.

## Errors

```json
{ "schemas": ["urn:ietf:params:scim:api:messages:2.0:Error"], "status": "409", "scimType": "uniqueness", "detail": "…what to correct…" }
```

| Status | `scimType` | When |
|---|---|---|
| 400 | `invalidFilter`, `invalidSyntax`, `invalidPath`, `invalidValue`, `noTarget` | Bad input; `userName` and email differ; unknown role or member |
| 401 | | Any authentication failure |
| 403 | | Change needs an admin-approved token |
| 404 | | Unknown id, or an id from any workspace that is not linked |
| 409 | `uniqueness` | Email or identifier already managed; more than one match |
| 409 | | Would suspend or demote the last active admin |
| 413 | | Over 1 MB or 1,000 member changes |
| 429 | | Over 50 requests per second, or repeated failed authentication. Includes `Retry-After`. |
| 503 | | Temporary failure. Includes `Retry-After`. |

`detail` never contains internal errors or information about another workspace.
