# Contract: SCIM 2.0 Service (`/scim/v2`)

External interface consumed by identity providers (Okta, Microsoft Entra ID, JumpCloud, OneLogin). Conforms to RFC 7643 / RFC 7644 within the limits below.

## Common

- **Base URL**: `${URL}/scim/v2`. The same for every workspace.
- **Auth**: `Authorization: Bearer ol_scim_…`. The token alone selects the workspace.
- **Content type**: requests `application/scim+json` or `application/json`. Responses `application/scim+json; charset=utf-8`.
- **Rate limit**: 50 requests/second per token → `429` + `Retry-After: <seconds>`.
- **Body limit**: 1 MB → `413` (SCIM error, `scimType` omitted).
- **Schemas**:
  - `urn:ietf:params:scim:schemas:core:2.0:User`
  - `urn:ietf:params:scim:schemas:core:2.0:Group`
  - `urn:ietf:params:scim:schemas:extension:outline:2.0:User` (attribute `role`: `admin` | `member` | `viewer` | `guest`)
  - `urn:ietf:params:scim:api:messages:2.0:ListResponse`, `…:PatchOp`, `…:Error`

### Error format (FR-004)

```json
{
  "schemas": ["urn:ietf:params:scim:api:messages:2.0:Error"],
  "status": "409",
  "scimType": "uniqueness",
  "detail": "A user with this email already exists in the workspace."
}
```

| Condition | Status | scimType |
|---|---|---|
| Unsupported filter | 400 | `invalidFilter` |
| Malformed JSON / unknown schema / bad PatchOp | 400 | `invalidSyntax` |
| `userName` ≠ primary email; bad role value; unknown member id in group request | 400 | `invalidValue` |
| Unsupported PATCH path | 400 | `invalidPath` |
| Last active admin would be suspended or demoted | 400 | `mutability` |
| Missing / unknown / expired / revoked token | 401 | – |
| Directory Sync disabled, plan not entitled, team suspended | 403 | – |
| Admin protection ("Allow the directory to manage admins" is off) | 403 | – (detail explains the setting) |
| Seat / plan refusal from existing hooks | 403 | – |
| Resource id not found in this workspace (including other workspaces' ids) | 404 | – |
| Duplicate `externalId` or email in the workspace | 409 | `uniqueness` |
| Body too large | 413 | – |
| Rate limit | 429 | – |
| Unexpected | 500 | – (generic detail, no internals) |

## Discovery

| Method & path | Response |
|---|---|
| `GET /ServiceProviderConfig` | `patch.supported: true`, `bulk.supported: false`, `filter.supported: true, maxResults: 200`, `changePassword.supported: false`, `sort.supported: false`, `etag.supported: false`, `authenticationSchemes: [oauthbearertoken]` |
| `GET /ResourceTypes`, `GET /ResourceTypes/{User\|Group}` | `User` (`/Users`, with the Outline extension, `required: false`), `Group` (`/Groups`) |
| `GET /Schemas`, `GET /Schemas/{urn}` | Definitions of the supported attributes only |

Discovery endpoints still require a valid token (some IdPs call them in **Test connection**).

## Users

### Resource representation

```json
{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:User",
    "urn:ietf:params:scim:schemas:extension:outline:2.0:User"
  ],
  "id": "<outline user uuid>",
  "externalId": "00u1abcd",
  "userName": "ada@example.com",
  "name": { "formatted": "Ada Lovelace", "givenName": "Ada", "familyName": "Lovelace" },
  "displayName": "Ada Lovelace",
  "title": "Engineer",
  "active": true,
  "emails": [{ "value": "ada@example.com", "type": "work", "primary": true }],
  "photos": [{ "value": "https://…/avatar.png", "type": "photo" }],
  "groups": [{ "value": "<external_group id>", "display": "Engineering" }],
  "urn:ietf:params:scim:schemas:extension:outline:2.0:User": { "role": "member" },
  "meta": {
    "resourceType": "User",
    "created": "2026-12-12T10:00:00.000Z",
    "lastModified": "2026-12-12T10:00:00.000Z",
    "location": "https://app.example.com/scim/v2/Users/<id>"
  }
}
```

- `active` = `suspendedAt IS NULL`.
- `groups` is read-only and lists directory-linked groups only.
- The extension `role` returns the account's **effective** role.
- `password` is never returned.

### Endpoints

| Method & path | Behavior | Success |
|---|---|---|
| `GET /Users` | List all workspace users (`startIndex` 1-based default 1, `count` default 100, max 200; `attributes`/`excludedAttributes` honored for top-level attributes). Ordered by `createdAt, id`. | 200 ListResponse |
| `GET /Users?filter=…` | Supported: `userName eq "x"`, `externalId eq "x"`, `emails[type eq "work"].value eq "x"`, `id eq "x"`. Otherwise `400 invalidFilter`. Always current (no cache). | 200 ListResponse |
| `GET /Users/{id}` | 404 if not in the workspace. | 200 |
| `POST /Users` | Match by case-insensitive email in the workspace → link; else create. Resolve role. Admin protection. Welcome email for new accounts. Avatar async. Duplicate `externalId` → 409. Creating with `active:false` creates a suspended (`directory`) account and sends no email. | 201 (created) / 201 (linked, returns the existing id) |
| `PUT /Users/{id}` | Full replace of mutable attributes (`userName`/email, name, title, photo, externalId, active, extension role). Omitted extension role clears `directoryRole`. Links if not managed. | 200 |
| `PATCH /Users/{id}` | PatchOp with `add`/`replace`/`remove`, case-insensitive op. `path` optional (Entra: `value` object). `active` accepts booleans and `"True"`/`"False"`. Unsupported path → `400 invalidPath`. | 200 (full resource) |
| `DELETE /Users/{id}` | Suspend (source=directory) exactly like `active:false`. Never deletes. | 204 |

Write semantics:
- `active:false` → suspend, rotate the session secret, revoke access (see research R13), and notify admins of affected integrations.
- `active:true` → lift only directory suspensions. Admin suspensions stay and the response shows `active:false`.
- Email change → `409` if taken. Otherwise update, notify the new address ("Your Outline sign-in email changed") and the old address.
- Any write to a not-yet-managed user links it (sets `externalId` if given, `directoryConnectionId`), subject to admin protection.

## Groups

### Resource representation

```json
{
  "schemas": ["urn:ietf:params:scim:schemas:core:2.0:Group"],
  "id": "<external_group uuid>",
  "externalId": "00g1abcd",
  "displayName": "Engineering",
  "members": [{ "value": "<user id>", "display": "ada@example.com", "$ref": "…/Users/<user id>" }],
  "meta": { "resourceType": "Group", "created": "…", "lastModified": "…", "location": "…/Groups/<id>" }
}
```

`displayName` returns the full IdP name (`external_groups.displayName`). The Outline group name may be truncated to 255 characters. `members` is omitted when `excludedAttributes=members` (Entra, Okta).

### Endpoints

| Method & path | Behavior | Success |
|---|---|---|
| `GET /Groups` | List directory-linked groups of the workspace (paginated as for users). | 200 |
| `GET /Groups?filter=…` | `displayName eq "x"` (case-insensitive, full name), `externalId eq "x"`, `id eq "x"`. Otherwise `400 invalidFilter`. | 200 |
| `GET /Groups/{id}` | 404 if not a directory group of this workspace. | 200 |
| `POST /Groups` | Create Outline group + link. Members validated all-or-nothing (unknown id → `400 invalidValue`, no writes). Re-resolve members' roles. Duplicate `externalId` → 409. | 201 |
| `PUT /Groups/{id}` | Replace `displayName` and the full member set atomically. | 200 |
| `PATCH /Groups/{id}` | `add`/`remove`/`replace` on `members`, `members[value eq "id"]`, `displayName`, `externalId`; path-less `value` objects (Entra). Up to 1,000 members per request, all-or-nothing. | 200 (or 204 when the request had `excludedAttributes=members`; Entra accepts both) |
| `DELETE /Groups/{id}` | Destroy the Outline group (existing deletion behavior and events) and the link. Re-resolve former members' roles. | 204 |

Role effects: every membership change re-resolves the role of each affected directory-managed member in the same transaction. Admin protection and last-admin rules apply, and a violation fails the whole request.

## Logging side-effect

Every request whose token resolves to a connection produces one `directory_sync_logs` row after the response is sent (see [data-model.md](../data-model.md) §5). Other requests produce only the structured server log line.
