# Contract: SCIM 2.0 API

**Base URL**: `{URL}/scim/v2`, the same for every workspace | **Audience**: identity providers

Based on RFC 7643 and RFC 7644. Only choices and differences are listed. Rationale: [research.md](../research.md) R3 to R7 and R13.

## Every request

- `Authorization: Bearer ol_scim_<40 characters>`. No other transport is accepted.
- Request body: `application/scim+json` or `application/json`, up to 5 MB.
- Responses: `application/scim+json`.
- `SCIM_ENABLED=false`: every path returns 404.

## Endpoints

| Method and path | Success | Notes |
|---|---|---|
| `GET /ServiceProviderConfig`, `/ResourceTypes`, `/Schemas` | 200 | Also `/ResourceTypes/{id}` and `/Schemas/{id}`. Token required |
| `GET /Users`, `GET /Groups` | 200 | `filter`, `startIndex`, `count`, `attributes`, `excludedAttributes` |
| `GET /Users/{id}`, `GET /Groups/{id}` | 200 | |
| `POST /Users`, `POST /Groups` | 201 | `Location` header |
| `PUT /Users/{id}`, `PUT /Groups/{id}` | 200 | |
| `PATCH /Users/{id}` | 200 | Returns the person |
| `PATCH /Groups/{id}` | 204 | |
| `DELETE /Users/{id}` | 204 | Suspends. Later reads return 404 until created again |
| `DELETE /Groups/{id}` | 204 | Removes the group and the access it gave |

## User

```json
{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:User",
    "urn:ietf:params:scim:schemas:extension:outline:2.0:User"
  ],
  "id": "8c0f6c1e-…",
  "externalId": "00u1abcd",
  "userName": "ada@example.com",
  "displayName": "Ada Lovelace",
  "name": { "formatted": "Ada Lovelace" },
  "title": "Engineer",
  "emails": [{ "value": "ada@example.com", "type": "work", "primary": true }],
  "photos": [{ "value": "https://idp.example/ada.png", "type": "photo" }],
  "active": true,
  "groups": [{ "value": "f2b1…", "display": "Engineering" }],
  "urn:ietf:params:scim:schemas:extension:outline:2.0:User": { "role": "member" },
  "meta": {
    "resourceType": "User",
    "created": "2027-03-15T09:00:00.000Z",
    "lastModified": "2027-03-15T09:00:00.000Z",
    "location": "https://app.example.com/scim/v2/Users/8c0f6c1e-…"
  }
}
```

- `role` in responses is the current role. In requests it sets the explicit role; `null` or removal clears it.
- `groups` is read-only. `password` is accepted and discarded, and never returned.

### Create

| Existing account with this email | Result |
|---|---|
| None | Created, 201 |
| Active, not directory-managed | Matched, 201, no welcome email. Never signed in: welcome email |
| Suspended by the directory, or removed through SCIM | Reactivated and matched, 201, welcome email |
| Suspended by an admin | Matched, stays suspended, 201 with `active: false` |
| Active and directory-managed | 409 `uniqueness` |

An `externalId` used by another person returns 409 `uniqueness`.

## Group

Attributes: `id`, `externalId`, `displayName`, `members[].value`, `members[].display`, `meta`.

- `displayName` is truncated to 255 characters.
- Members who exist only in a linked workspace are skipped and noted in the sync log.
- Any other unknown member id: 400 `invalidValue`, and nothing is applied.

## Filters

| Resource | Supported |
|---|---|
| Users | `userName eq`, `externalId eq`, `emails[type eq "work"].value eq`, `id eq` |
| Groups | `displayName eq`, `externalId eq`, `id eq` |

One comparison only. `userName`, email and `displayName` ignore case; `externalId` and `id` do not. Everything else: 400 `invalidFilter`.

## PATCH

`op`: `add`, `replace`, `remove`, in any case. Up to 1,000 operations, applied together or not at all.

| Resource | Paths |
|---|---|
| User | No path; `active`, `userName`, `externalId`, `displayName`, `name`, `name.*`, `title`, `emails`, `emails[type eq "work"].value`, `photos`, `photos[type eq "photo"].value`, the extension's `role` |
| Group | No path; `displayName`, `externalId`, `members`, `members[value eq "<id>"]` |

A well-formed path to an unknown attribute is ignored. A malformed path returns `invalidPath`.

## Linked workspaces

| Request | Scope |
|---|---|
| By id: read, replace, modify, delete | Connected, then linked |
| `userName eq` | Connected first, then linked, oldest link first; first match only |
| All other lists and filters; creates; groups | Connected only |

An id from any other workspace gives exactly the response of an id that does not exist.

## Errors

```json
{
  "schemas": ["urn:ietf:params:scim:api:messages:2.0:Error"],
  "status": "409",
  "scimType": "uniqueness",
  "detail": "Another account in this workspace already uses this email address."
}
```

| Status | `scimType` | When |
|---|---|---|
| 400 | `invalidSyntax` | Body is not valid JSON or not an object |
| 400 | `invalidFilter`, `invalidPath`, `invalidValue`, `noTarget` | As in the RFC. `invalidValue` includes `userName` differing from the primary email |
| 400 | `mutability` | Would suspend the last active admin |
| 401 | – | Missing, malformed, unknown, expired or revoked token. Always the same body |
| 403 | – | The change needs a token confirmed by an admin |
| 404 | – | Not found or not visible |
| 409 | `uniqueness` | Email or external id in use |
| 413, 415 | – | Too large; wrong content type |
| 429 | – | `Retry-After` in seconds. Over 300 requests in 5 seconds, or 20 invalid tokens per minute from one IP |
| 500, 503 | – | No internal details |

## Guarantees

1. A write to the connected workspace is applied fully or not at all.
2. After a write returns, every later read shows it.
3. Repeating a PUT or PATCH gives the same result and sends no second email.
4. Every request with a valid token is logged, including 4xx, 429 and 5xx.
