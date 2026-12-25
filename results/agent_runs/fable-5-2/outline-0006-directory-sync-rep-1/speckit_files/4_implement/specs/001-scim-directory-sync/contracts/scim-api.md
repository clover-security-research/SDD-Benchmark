# Contract: SCIM 2.0 provisioning interface

**Base URL**: `<installation URL>/scim/v2` — one address for every workspace. The token alone selects the workspace (FR-003).

**Media type**: requests may use `application/scim+json` or `application/json`; responses use `application/scim+json`.

## Authentication

`Authorization: Bearer ol_scim_<40 characters>` on every request, including the discovery documents. No other transport is read.

Every authentication failure returns the same response, whatever the cause (missing, malformed, unknown, expired previous token, revoked, Directory Sync off, feature unavailable, workspace suspended):

```http
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer
Content-Type: application/scim+json

{ "schemas": ["urn:ietf:params:scim:api:messages:2.0:Error"], "status": "401", "detail": "Authentication failed" }
```

When the operator has hidden the feature, the mount does not exist and every path returns the installation's normal 404.

## Rate limits

| Limiter | Key | Limit | Response |
|---|---|---|---|
| Failed authentication | client address | 30 failures per 60 s | 429, `Retry-After` |
| Authenticated | token | 3,000 per 60 s (50 per second sustained) | 429, `Retry-After`, SCIM error body |

## Endpoints

| Method | Path | Notes |
|---|---|---|
| GET | `/ServiceProviderConfig` | `patch.supported: true`; `filter.supported: true`, `maxResults: 200`; `bulk`, `sort`, `etag`, `changePassword` not supported; authentication scheme `oauthbearertoken`. |
| GET | `/ResourceTypes`, `/ResourceTypes/{User\|Group}` | |
| GET | `/Schemas`, `/Schemas/{urn}` | Core User, core Group, Outline User extension. |
| GET | `/Users` | `filter`, `startIndex` (1-based, default 1), `count` (default 100, max 200), `attributes`, `excludedAttributes`. |
| POST | `/Users` | Create or link. 201 with `Location`. |
| GET | `/Users/{id}` | Always current. |
| PUT | `/Users/{id}` | Replace. |
| PATCH | `/Users/{id}` | `add`, `replace`, `remove`. |
| DELETE | `/Users/{id}` | Suspends, exactly as `active: false`. 204. Never deletes an account or content. |
| GET | `/Groups` | Same query parameters. Only groups pushed by this connection. |
| POST | `/Groups` | Always creates a new group. 201. |
| GET | `/Groups/{id}` | |
| PUT | `/Groups/{id}` | Replace display name and members. |
| PATCH | `/Groups/{id}` | Up to 1,000 member values in one request, applied together or not at all. |
| DELETE | `/Groups/{id}` | Removes the pushed group and the access it granted. 204. |

Anything else is 404 (unknown path) or 501 (`/Bulk`, `/Me`, `/.search`).

## Filters (FR-002)

Exactly one comparison, operator `eq`, attribute and operator case-insensitive, value a double-quoted string.

| Resource | Attributes |
|---|---|
| User | `userName`, `externalId`, `emails[type eq "work"].value` (also `emails.value`), `id` |
| Group | `displayName`, `externalId`, `id` |

Any other filter: 400 with `scimType: "invalidFilter"`. Comparisons on `userName`, emails and `displayName` ignore case.

## User resource

```json
{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:User",
    "urn:ietf:params:scim:schemas:extension:outline:2.0:User"
  ],
  "id": "<Outline account id>",
  "externalId": "<IdP identifier>",
  "userName": "ada@example.com",
  "name": { "formatted": "Ada Lovelace", "givenName": "Ada", "familyName": "Lovelace" },
  "displayName": "Ada Lovelace",
  "title": "Engineer",
  "emails": [{ "value": "ada@example.com", "type": "work", "primary": true }],
  "photos": [{ "value": "https://…", "type": "photo" }],
  "active": true,
  "groups": [{ "value": "<group id>", "display": "Engineering" }],
  "urn:ietf:params:scim:schemas:extension:outline:2.0:User": { "role": "member" },
  "meta": { "resourceType": "User", "created": "…", "lastModified": "…", "location": "…/scim/v2/Users/<id>" }
}
```

| Attribute | Write behavior |
|---|---|
| `userName` | Required on POST and PUT. Must equal the primary email ignoring case and surrounding space, otherwise 400 `invalidValue` (FR-017). Becomes the account email. |
| `emails` | Primary is the entry with `primary: true`, else the first entry. `type` optional. |
| `externalId` | Unique per workspace; conflict is 409 `uniqueness`. |
| `name.formatted`, else `givenName` + `familyName`, else `displayName` | Account name. |
| `title` | Job title. Absent on PUT clears it. |
| `photos` | First entry with `type: "photo"` or `primary`, else first. Imported in the background with the avatar safeguards. An address that cannot be used is ignored and the request still succeeds. |
| `active` | Boolean, or the strings `true`/`false` in any case. `false` suspends. `true` unsuspends only a suspension the directory made. Absent on PUT means no change. The response always reports the real state. |
| extension `role` | `admin` \| `member` \| `viewer` \| `guest`. Anything else is 400 `invalidValue`. `admin` is refused with 400 while the workspace does not allow the directory to assign Admin. Absent or null on PUT clears the explicit role. |
| `password` | Accepted on POST and PUT, discarded on arrival, never returned (FR-006). |
| `groups`, `id`, `meta` | Read-only; ignored on write. |

`groups` and the returned `role` are present only for accounts in the connected workspace.

### Create (POST)

1. No account with that email in the workspace: create with the resolved role, store `externalId`, mark directory-managed, send the welcome message. 201.
2. An account with that email exists: link it. 201 with the existing `id`. A welcome message is sent only if the account has never signed in and was not already linked.
3. A linked account suspended by an admin stays suspended and is returned with `active: false`.

Repeating the same request gives the same end state and no second welcome message.

### Linked workspaces (FR-042)

`GET`, `PUT` and `PATCH` on `/Users/{id}` accept the id of the person's account in the connected workspace or in a workspace with an approved link. `filter=userName eq` checks the connected workspace first, then linked workspaces, and returns the first match. Unfiltered lists return the connected workspace only. An id from any other workspace is 404 with the same body as an id that does not exist. `DELETE` on a linked-workspace id behaves as `active: false`.

Changes to `active`, name, email, title and photo apply to the addressed account and to the account with the same email in every workspace in scope. Role and group changes apply only in the connected workspace.

## Group resource

```json
{
  "schemas": ["urn:ietf:params:scim:schemas:core:2.0:Group"],
  "id": "<Outline group id>",
  "externalId": "<IdP identifier>",
  "displayName": "Engineering",
  "members": [{ "value": "<account id>", "display": "Ada Lovelace" }],
  "meta": { "resourceType": "Group", "created": "…", "lastModified": "…", "location": "…" }
}
```

- `displayName`: required, at most 255 characters; longer is 400 `invalidValue`. A second pushed group with the same name is 409 `uniqueness`. A hand-made group with the same name is unaffected and never returned.
- `members[].value` must be the id of an account in the connected workspace. An unknown value refuses the whole request with 400 `invalidValue`, naming the value.
- A member whose role is Guest is a member for the directory and for role mapping but is not added to the Outline group.

## PATCH

```json
{
  "schemas": ["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
  "Operations": [{ "op": "replace", "path": "active", "value": false }]
}
```

Accepted forms:

- `op` in any case.
- No `path` and an object `value`: each key is treated as a path, including extension URNs and dotted names such as `name.givenName`.
- Users: `active`, `userName`, `externalId`, `displayName`, `title`, `name.formatted`, `name.givenName`, `name.familyName`, `emails[type eq "work"].value`, `emails` (array), `photos` (array or value path), `urn:ietf:params:scim:schemas:extension:outline:2.0:User:role`.
- Groups: `displayName`, `externalId`, `members` with `add` (array of `{ value }`), `replace` (array), `remove` (array in `value`, or `members[value eq "<id>"]` in `path`, or no value to remove all).
- At most 1,000 member values per request; more is 413 `tooMany`.

All operations of one request are applied in a single transaction. An unknown path is 400 `invalidPath`; a `remove` without a path is 400 `noTarget`.

## Errors

```json
{ "schemas": ["urn:ietf:params:scim:api:messages:2.0:Error"], "status": "409", "scimType": "uniqueness", "detail": "externalId is already in use" }
```

| Status | `scimType` | When |
|---|---|---|
| 400 | `invalidFilter` | Unsupported or malformed filter. |
| 400 | `invalidSyntax` | Body is not valid JSON or not a SCIM message. |
| 400 | `invalidValue` | Validation failures, including user name and email mismatch, invalid role, Admin not allowed, unknown member, name too long, a change that would leave no active admin, changing the email of an Admin while not allowed. |
| 400 | `invalidPath`, `noTarget` | PATCH problems. |
| 401 | | See Authentication. |
| 404 | | Unknown or out-of-scope id. Identical in both cases. |
| 409 | `uniqueness` | Email or `externalId` belongs to another account; duplicate pushed group name. |
| 413 | `tooMany` | More than 1,000 member values. |
| 429 | | Rate limited. |
| 500 | | Generic detail only. |

`detail` never contains another person's data, a stack trace or a database message.

## Guarantees

- The response reflects the committed state (FR-007).
- Every request with a valid token is written to the sync log after the response is sent, with credentials and passwords replaced by `[REDACTED]` (FR-043, FR-044).
- No request can read, change or reveal a person or group of a workspace that is neither the token's workspace nor linked to it with approval from both sides (FR-040, SC-007).
