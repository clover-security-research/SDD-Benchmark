# Contract: SCIM 2.0 Service Provider API

**Base URL**: `{env.URL}/scim/v2` is the same for every workspace (FR-007). The workspace comes only from the bearer token.

**Standards**: RFC 7643 (core schema) and RFC 7644 (protocol), limited to the subset below.

**Content types**: requests are accepted as `application/scim+json` or `application/json`. Responses are sent as `application/scim+json; charset=utf-8`.

## Authentication

```http
Authorization: Bearer ol_scim_<38 chars>
```

| Condition | Response |
|---|---|
| Header missing or malformed, token unknown, previous token older than 1 hour, connection disabled, team suspended or deleted | `401`, SCIM error, `WWW-Authenticate: Bearer realm="Outline SCIM"` |
| Feature not available for the team (cloud plan downgrade, rollout flag missing) | `403`, SCIM error, detail "Directory sync is not included in this workspace's plan." |
| Self-hosted `DIRECTORY_SYNC_ENABLED=false` | `404` (the route is not mounted) |
| More than 50 requests in one second for this token | `429`, SCIM error, `Retry-After: 1` |

## Error format (all non-2xx responses)

```json
{
  "schemas": ["urn:ietf:params:scim:api:messages:2.0:Error"],
  "status": "409",
  "scimType": "uniqueness",
  "detail": "A person with this email already exists in this workspace."
}
```

| Case | Status | `scimType` |
|---|---|---|
| Unsupported filter | 400 | `invalidFilter` |
| `userName` ≠ primary email; invalid role value; invalid PATCH | 400 | `invalidValue` / `invalidPath` / `invalidSyntax` |
| Change would leave no active Admin | 400 | `invalidValue` ("At least one active Admin is required.") |
| Admin guard: grant Admin, or demote, suspend, rename or change the email of a current Admin while `allowAdminRole` is off | 403 | `mutability` |
| Unknown id, or an id from another workspace | 404 | — |
| Email or `externalId` already used in the workspace | 409 | `uniqueness` |
| Rate limited | 429 | — |
| Unexpected error | 500 | — (no internals in `detail`) |

## Discovery

| Method & path | Response |
|---|---|
| `GET /ServiceProviderConfig` | `patch.supported: true`, `bulk.supported: false`, `filter.supported: true` with `maxResults: 100`, `changePassword.supported: false`, `sort.supported: false`, `etag.supported: false`, `authenticationSchemes: [oauthbearertoken]` |
| `GET /ResourceTypes`, `GET /ResourceTypes/{User\|Group}` | `User` (`/Users`, schema `urn:ietf:params:scim:schemas:core:2.0:User`, extensions: enterprise User (optional), `urn:ietf:params:scim:schemas:extension:outline:2.0:User` (optional)) and `Group` (`/Groups`) |
| `GET /Schemas`, `GET /Schemas/{urn}` | Attribute definitions for the supported attributes below |

Discovery endpoints need a valid token. Okta's connection test calls `GET /Users?filter=userName eq "…"&count=1`.

## Users

### Resource representation

```json
{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:User",
    "urn:ietf:params:scim:schemas:extension:outline:2.0:User"
  ],
  "id": "<Outline user UUID>",
  "externalId": "00u1abcd",
  "userName": "ada@example.com",
  "name": { "formatted": "Ada Lovelace", "givenName": "Ada", "familyName": "Lovelace" },
  "displayName": "Ada Lovelace",
  "title": "Analyst",
  "emails": [{ "value": "ada@example.com", "type": "work", "primary": true }],
  "photos": [{ "value": "https://…", "type": "photo" }],
  "active": true,
  "urn:ietf:params:scim:schemas:extension:outline:2.0:User": { "role": "member" },
  "meta": {
    "resourceType": "User",
    "created": "…",
    "lastModified": "…",
    "location": "{base}/Users/<id>"
  }
}
```

### Accepted input attributes

| Attribute | Mapping and rules |
|---|---|
| `userName` | Required on create. Must equal the primary email, case-insensitively (FR-015). |
| `emails[]` | The primary is the one with `primary: true`. If none is marked, it is the first entry (FR-010). |
| `name.formatted` / `givenName` + `familyName` / `displayName` | `User.name`. Precedence: `formatted`, then `givenName familyName`, then `displayName`, then `userName` (FR-016). |
| `title` | `User.title` |
| `photos[]` | The primary or first `value`, imported asynchronously like SSO avatars. Failures leave the avatar unchanged (edge case). |
| `active` | Boolean or the string `"true"`/`"false"`. `false` suspends, `true` reactivates (FR-018). |
| `externalId` | `User.externalId`. Unique within the workspace. |
| `urn:…:outline:2.0:User.role` | `admin`, `member`, `viewer` or `guest`. Overrides mapping and the default role (FR-022). |
| `password` | Ignored. Never stored. Redacted in the log (FR-010, FR-037). |
| Anything else | Ignored. |

### Endpoints

| Method & path | Behavior |
|---|---|
| `GET /Users` | List. Query: `filter`, `startIndex` (1-based, default 1), `count` (default 100, max 100), `attributes`, `excludedAttributes`. Returns `ListResponse` (`totalResults`, `startIndex`, `itemsPerPage`, `Resources`). Only this workspace's users are listed (FR-013), including suspended users (`active: false`). Deleted users are excluded. Served from the per-workspace cache (FR-042). |
| `GET /Users/{id}` | Read by id. Never cached. Returns 404 when the user is not in this workspace. |
| `POST /Users` | Create. First looks in the workspace for an email match (case-insensitive) and **links** it if found (FR-014). Responds `201` with the resource (or `200` when linking). Sends a welcome email when it creates an account (FR-029). A conflicting `externalId` returns 409. |
| `PUT /Users/{id}` | Full replace. Omitted optional attributes are left unchanged (`title` is cleared when absent). `active: false` suspends (JumpCloud). |
| `PATCH /Users/{id}` | `PatchOp`. Operations: `add`, `replace`, `remove` (case-insensitive), with or without `path`. Path-less `value` objects are accepted (Entra). Supported paths: `active`, `userName`, `externalId`, `title`, `displayName`, `name.*`, `emails[type eq "work"].value`, `emails`, `photos`, and the extension `role`. |
| `DELETE /Users/{id}` | **Suspends** the account. Never deletes it or its content (FR-018). Responds `204`. |

### Supported filters (FR-009)

- `userName eq "…"`
- `externalId eq "…"`
- `emails[type eq "work"].value eq "…"`
- `id eq "…"`

Attribute names are case-insensitive. `userName` and email values are compared case-insensitively. Any other expression, including `and`, `or`, `co`, `sw`, `pr` and unknown attributes, returns `400 invalidFilter`.

## Groups

### Resource representation

```json
{
  "schemas": ["urn:ietf:params:scim:schemas:core:2.0:Group"],
  "id": "<Outline group UUID>",
  "externalId": "grp-123",
  "displayName": "Outline-Admins",
  "members": [{ "value": "<user id>", "display": "Ada Lovelace", "$ref": "{base}/Users/<id>" }],
  "meta": { "resourceType": "Group", "created": "…", "lastModified": "…", "location": "{base}/Groups/<id>" }
}
```

`members` is omitted when `excludedAttributes=members` is passed (Entra, Okta).

### Endpoints

| Method & path | Behavior |
|---|---|
| `GET /Groups` | List with `filter` (`displayName eq`, `externalId eq`, `id eq`), `startIndex`, `count`, `attributes`, `excludedAttributes`. Only directory-linked groups of this workspace are listed. Cached. |
| `GET /Groups/{id}` | Read by id. 404 for non-directory groups and for other workspaces. |
| `POST /Groups` | Creates an Outline group with `displayName` truncated to 255 characters and links it to the connection. Members that are unknown, belong to another workspace, or are guests are skipped. Responds `201` with the final member list. |
| `PUT /Groups/{id}` | Replaces `displayName` and the full membership atomically (FR-026). |
| `PATCH /Groups/{id}` | Supports `add members`, `remove members` (with or without a `members[value eq "id"]` filter path), `replace members`, and `replace displayName` (including path-less `{displayName}` values). Up to 1,000 members per request, applied in one transaction. |
| `DELETE /Groups/{id}` | Removes the Outline group and its memberships. Content is untouched (FR-028). Responds `204`. |

## Cross-cutting guarantees

- **Atomicity (FR-012)**: each write is one transaction. The response body is the state after commit. A failure leaves no partial change.
- **Scope (FR-013)**: every query is constrained by `teamId = connection.teamId`, including ids in paths, filter values and group member references.
- **Logging (FR-036)**: every request that resolves to a connection is recorded after the response is sent. See the [Log contract in rpc-api.md](./rpc-api.md#directorysynclogslist).
- **Audit (FR-040)**: changes are recorded as events with `actorId: null` and `authType: "scim"`.
- **Propagation (FR-034)**: suspend, activate and profile changes are queued for confirmed linked workspaces after commit.
