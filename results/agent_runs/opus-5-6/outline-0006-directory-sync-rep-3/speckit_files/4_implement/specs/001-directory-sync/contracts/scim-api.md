# Contract: SCIM service

Base URL: `<URL>/scim/v2`. RFC 7643/7644 apply except where stated. Requests may use `application/scim+json` or `application/json`; responses use `application/scim+json`.

## Request handling order

1. Authenticate (`Authorization: Bearer ol_scim_…` only).
2. Limit to 50 requests per second per token.
3. Read the body, at most 1 MB, counted while reading.
4. Parse, normalize ([IdP behavior](../research.md#r21-idp-behavior)), validate, apply.
5. Respond, then record the log entry.

`Authorization` in any other form, cookies, query tokens, API keys and OAuth tokens are never accepted.

## Endpoints

| Method and path                                                        | Success | Notes                                                                                                   |
| ---------------------------------------------------------------------- | ------- | ------------------------------------------------------------------------------------------------------- |
| `GET /ServiceProviderConfig`, `/ResourceTypes[/:id]`, `/Schemas[/:id]` | 200     | Patch and filter supported; bulk, sort, ETag and change password not supported                          |
| `GET /Users`, `GET /Groups`                                            | 200     | `filter`, `startIndex` (from 1), `count` (default 100, maximum 200), `attributes`, `excludedAttributes` |
| `POST /Users`, `POST /Groups`                                          | 201     | Also 201 when an existing account is matched                                                            |
| `GET /Users/:id`, `GET /Groups/:id`                                    | 200     | Always current                                                                                          |
| `PUT`, `PATCH`                                                         | 200     | Full final resource                                                                                     |
| `DELETE /Users/:id`                                                    | 204     | Suspends; a later `GET` returns `active: false`                                                         |
| `DELETE /Groups/:id`                                                   | 204     | Removes the group                                                                                       |

### Filters

`<attribute> eq "<value>"`, attribute and operator case-insensitive:

- Users: `id`, `userName`, `externalId`, `emails[type eq "work"].value`. Email comparisons ignore case.
- Groups: `id`, `displayName`, `externalId`.

Anything else, including `and`/`or`, is `400 invalidFilter`. Lists are ordered by creation time, then ID.

**Scope**: unfiltered lists cover the connected workspace only. `userName` and work-email filters check the connected workspace first, then effective links by approval time, and return the first match. `id` also resolves in linked workspaces. `externalId` never does.

## User

```json
{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:User",
    "urn:ietf:params:scim:schemas:extension:outline:2.0:User"
  ],
  "id": "3f0c…",
  "externalId": "00u1abc",
  "userName": "ada@example.com",
  "name": { "formatted": "Ada Lovelace" },
  "displayName": "Ada Lovelace",
  "title": "Engineer",
  "emails": [{ "value": "ada@example.com", "type": "work", "primary": true }],
  "active": true,
  "groups": [{ "value": "b1d2…", "display": "Engineering" }],
  "urn:ietf:params:scim:schemas:extension:outline:2.0:User": {
    "role": "member"
  },
  "meta": {
    "resourceType": "User",
    "created": "…",
    "lastModified": "…",
    "location": "…/Users/3f0c…"
  }
}
```

| Attribute                 | Rule                                                                                      |
| ------------------------- | ----------------------------------------------------------------------------------------- |
| `userName`, primary email | Both required on `POST`/`PUT`; must be the same address                                   |
| Name                      | `name.formatted`, else `givenName` + `familyName`, else `displayName`; required on create |
| `active`                  | Boolean or text; omitted on create means true, omitted on update means unchanged          |
| `photos`                  | Primary or first `http(s)` URL; fetched later, failures ignored; not returned             |
| `role`                    | `admin`, `member`, `viewer`, `guest`; other values rejected                               |
| `groups`                  | Read-only                                                                                 |
| `password`                | Dropped, never stored                                                                     |
| Unknown attributes        | Ignored, kept in the log                                                                  |

For an account in a linked workspace: `role` and `groups` are omitted, `externalId` is the connected account's or omitted, and `id` and `meta.location` keep the requested ID. A write follows [R13](../research.md#r13-ids-from-linked-workspaces).

## Group

Attributes: `id`, `externalId`, `displayName` (required on create), `members[]` with `value`, `display`, `type: "User"`, and `meta`. `members` accepts IDs of accounts in linked workspaces and returns IDs in the connected workspace. An unknown member, or one with no connected account, fails the whole request. A group name is shortened to 255 characters.

## PATCH

Operations `add`, `replace`, `remove`, case-insensitive, applied in order to one in-memory state and saved once. Group `members` supports add, replace, remove all, `members[value eq "<id>"]`, and remove with a `value` array. Removing someone who is not a member succeeds.

## Errors

```json
{
  "schemas": ["urn:ietf:params:scim:api:messages:2.0:Error"],
  "status": "409",
  "scimType": "uniqueness",
  "detail": "Another account in this workspace already uses this email address."
}
```

| Case                                                                                                | Status                    | `scimType`      |
| --------------------------------------------------------------------------------------------------- | ------------------------- | --------------- |
| Missing, wrong, expired or revoked token; workspace suspended, deleted or not eligible; feature off | 401, always the same body |                 |
| Unsupported filter                                                                                  | 400                       | `invalidFilter` |
| Invalid JSON                                                                                        | 400                       | `invalidSyntax` |
| Invalid value, unknown role or member, emails that differ                                           | 400                       | `invalidValue`  |
| Invalid path                                                                                        | 400                       | `invalidPath`   |
| Would leave no active admin                                                                         | 400                       | `mutability`    |
| Grants or removes Admin, or changes an Admin's email, while admin control is off                    | 403                       |                 |
| Outside the connected and linked workspaces, or not a valid ID                                      | 404                       |                 |
| Email, external ID or group identity in use; person already directory-managed on create             | 409                       | `uniqueness`    |
| Body over 1 MB                                                                                      | 413                       |                 |
| Rate exceeded                                                                                       | 429 with `Retry-After`    |                 |
| Database temporarily unavailable                                                                    | 503                       |                 |

`detail` never repeats a value from the request. `SCIM_ENABLED=false` returns 404 for all of `/scim`.

Failed authentication is limited to 30 per minute per IP address. Only failures are counted and refused: a valid token from the same address still works, because IdPs share addresses between customers.
