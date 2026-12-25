# Contract: SCIM 2.0 service (`/scim/v2`)

Base URL (shared by all workspaces): `https://<host>/scim/v2`. Media type `application/scim+json` (requests with `application/json` also accepted).

## Authentication

`Authorization: Bearer <directory token>`. The token alone selects the workspace. Missing, invalid, revoked, expired previous token, feature disabled for the workspace, or feature disabled by the operator → `401` SCIM error, no data, not written to the sync log (server log only).

## Rate limit

50 requests/second per token. Excess → `429` SCIM error with `Retry-After: 1`.

## Endpoints

| Method | Path | Behavior |
|---|---|---|
| GET | `/ServiceProviderConfig` | patch supported; bulk, sort, etag, changePassword unsupported; filter supported (maxResults 100) |
| GET | `/ResourceTypes`, `/ResourceTypes/{name}` | User, Group |
| GET | `/Schemas`, `/Schemas/{id}` | core User, Group, Outline User extension |
| GET | `/Users` | `filter`, `startIndex` (1-based), `count` (max 100), `attributes`, `excludedAttributes` |
| GET | `/Users/{id}` | 404 when id belongs to another workspace |
| POST | `/Users` | create or link by email; returns 201 in final state; 409 `uniqueness` on duplicate externalId/retry |
| PUT | `/Users/{id}` | full replacement (JumpCloud); `active:false` suspends |
| PATCH | `/Users/{id}` | `PatchOp`; see normalization below |
| DELETE | `/Users/{id}` | suspends (same as deactivation); returns 204; resource remains, returns `active:false` |
| GET | `/Groups`, `/Groups/{id}` | `filter` on `displayName`, `id`; `startIndex`, `count` |
| POST | `/Groups` | create; members applied atomically (≤ 1,000) |
| PUT | `/Groups/{id}` | replace displayName + members atomically |
| PATCH | `/Groups/{id}` | `add`/`remove`/`replace` on `members` and `displayName`; atomic |
| DELETE | `/Groups/{id}` | deletes the directory-created group (never users) |

## Supported filters (anything else → `400 invalidFilter`)

- Users: `userName eq "x"`, `externalId eq "x"`, `emails.value eq "x"` / `emails[type eq "work"].value eq "x"`, `id eq "x"`
- Groups: `displayName eq "x"`, `id eq "x"`

## User resource (subset)

```json
{
  "schemas": ["urn:ietf:params:scim:schemas:core:2.0:User", "urn:outline:params:scim:schemas:extension:1.0:User"],
  "id": "uuid", "externalId": "idp-id", "userName": "jane@acme.com",
  "name": { "formatted": "Jane Doe", "givenName": "Jane", "familyName": "Doe" },
  "displayName": "Jane Doe", "title": "Staff Engineer",
  "emails": [{ "value": "jane@acme.com", "type": "work", "primary": true }],
  "photos": [{ "value": "https://…", "type": "photo" }],
  "active": true,
  "groups": [{ "value": "group-uuid", "display": "Eng" }],
  "urn:outline:params:scim:schemas:extension:1.0:User": { "role": "member" },
  "meta": { "resourceType": "User", "created": "…", "lastModified": "…", "location": "…" }
}
```

Rules: `userName` and primary `emails.value` must match (case-insensitive) else `400 invalidValue`; `password` accepted and discarded; unknown attributes ignored unless they conflict with mapped ones; extension `role` ∈ {admin, member, viewer, guest} else `400 invalidValue`; `active` accepts boolean or string `"True"/"False"` (any case).

## PATCH normalization (all produce identical internal change-sets)

- `{op, path:"active", value:false|"False"}` (Okta)
- `{op:"replace", value:{active:false, "name.givenName":…}}` path-less object value (Entra)
- `{op:"replace", path:"emails[type eq \"work\"].value", value}`
- `emails` entries without `type` → first is primary (OneLogin)
- Group `members`: `add` with array, `remove` with `path:"members[value eq \"id\"]"` or value array, `replace` full list

## Errors

```json
{ "schemas": ["urn:ietf:params:scim:api:messages:2.0:Error"], "status": "409", "scimType": "uniqueness", "detail": "…" }
```

| Condition | status | scimType |
|---|---|---|
| Bad filter | 400 | invalidFilter |
| Malformed body / invalid value | 400 | invalidSyntax / invalidValue |
| Last admin suspend/demote refused | 400 | mutability (detail explains) |
| Not found / other workspace | 404 | — |
| Email/externalId taken | 409 | uniqueness |
| Rate limited | 429 | — |
| Unauthorized | 401 | — |

## Invariants

Every operation reads and writes only the token's workspace; writes are atomic per resource; list responses reflect any change within a few seconds; the log write never alters the response.
