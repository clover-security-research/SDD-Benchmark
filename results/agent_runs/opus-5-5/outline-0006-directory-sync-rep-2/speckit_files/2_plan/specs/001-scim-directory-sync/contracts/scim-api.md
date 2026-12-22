# Contract: SCIM 2.0 Service Provider

**Base URL**: `{URL}/scim/v2` (one for all workspaces, FR-004) | **Standards**: RFC 7643, RFC 7644

Implemented in `server/routes/scim/`, mounted in `server/services/web.ts`. See [data-model.md](../data-model.md) for the stored fields and [research.md](../research.md) R1–R4, R15–R18 for the decisions behind this contract.

## Common rules

| Topic | Contract |
|---|---|
| Authentication | `Authorization: Bearer ol_scim_…`. Current token, or previous token within 1 hour of rotation. Any failure (missing, unknown, revoked, expired, disabled connection, workspace not eligible or suspended, `DIRECTORY_SYNC_ENABLED=false`) → `401` with the same body and `WWW-Authenticate: Bearer`. |
| Rate limit | 50 req/s per connection (both tokens together). Over → `429`, `Retry-After: <seconds>`, nothing processed or logged (FR-005). |
| Content types | Accepts `application/scim+json` and `application/json`; responds `application/scim+json; charset=utf-8`. Body limit 2 MB. |
| Errors | `{"schemas":["urn:ietf:params:scim:api:messages:2.0:Error"],"status":"<code>","scimType":"<type>?","detail":"<message>"}`. |
| Atomicity | Every write runs in one transaction; the response shows the final state (FR-010). |
| Unknown attributes | Ignored, including `password` and extension schemas (FR-009). |
| Booleans | `true`/`false` and case-insensitive strings `"true"`/`"false"` accepted. |
| Scope | Every read/list/write only ever returns resources of the connected workspace (FR-037, SC-008). |
| Logging | Every authenticated request is logged after the response is produced (FR-038). |

### Error mapping

| Situation | Status | `scimType` |
|---|---|---|
| Unsupported filter expression | 400 | `invalidFilter` |
| Malformed JSON / schema violation / `userName` ≠ primary email / email outside allowed domains / member not in workspace / >1,000 member ops | 400 | `invalidValue` (`tooMany` for the last) |
| Bad PATCH path | 400 | `invalidPath` |
| Would demote or suspend last active admin | 400 | `mutability` |
| Existing admin matched by email while "Directory may assign Admin" is off | 409 | `uniqueness` (detail explains admin protection) |
| Duplicate `externalId`, email conflict, group name collision | 409 | `uniqueness` |
| Resource not found in connected workspace | 404 | — |
| Group not created by the directory | 404 | — (directory cannot see or change it, FR-027) |
| Auth failure | 401 | — |
| Rate limit | 429 | — |
| Unexpected | 500 | — (no internal details) |

## Discovery endpoints (FR-007)

| Method & path | Response |
|---|---|
| `GET /ServiceProviderConfig` | `patch.supported: true`, `bulk.supported: false`, `filter.supported: true, maxResults: 200`, `changePassword.supported: false`, `sort.supported: false`, `etag.supported: false`, `authenticationSchemes: [{type: "oauthbearertoken", primary: true}]`. |
| `GET /ResourceTypes`, `GET /ResourceTypes/{User\|Group}` | Standard `User` (`/Users`) and `Group` (`/Groups`) types; no extensions required. |
| `GET /Schemas`, `GET /Schemas/{urn}` | Core User and Group schemas listing only supported attributes with their mutability. |

## User resource

```json
{
  "schemas": ["urn:ietf:params:scim:schemas:core:2.0:User"],
  "id": "<Outline user UUID in the connected workspace>",
  "externalId": "00u1abcd",
  "userName": "ada@example.com",
  "name": { "formatted": "Ada Lovelace", "givenName": "Ada", "familyName": "Lovelace" },
  "displayName": "Ada Lovelace",
  "title": "Analyst",
  "active": true,
  "emails": [{ "value": "ada@example.com", "type": "work", "primary": true }],
  "photos": [{ "value": "https://…/avatar.png", "type": "photo" }],
  "roles": [{ "value": "member", "primary": true }],
  "groups": [{ "value": "<group UUID>", "display": "Engineering" }],
  "meta": { "resourceType": "User", "created": "…", "lastModified": "…", "location": "{URL}/scim/v2/Users/<id>" }
}
```

| Attribute | Mutability | Mapping |
|---|---|---|
| `userName` | readWrite | Must equal primary email case-insensitively (FR-013). |
| `externalId` | readWrite | `users.directoryExternalId`, unique in workspace. |
| `name.formatted` / `givenName` + `familyName` / `displayName` | readWrite | `users.name` (formatted, else given + family, else displayName). |
| `title` | readWrite | `users.title`. |
| `emails` | readWrite | Primary = `primary: true`, else `type: "work"`, else first (OneLogin). |
| `photos` | readWrite | Primary/first imported via `UploadUserAvatarTask`; failure does not fail the request. |
| `active` | readWrite | `false` → directory suspension; `true` → lifts directory suspension only. Response reports `false` while any suspension remains (FR-017, FR-018). |
| `roles[].value` | readWrite | Explicit role `admin`/`member`/`viewer`/`guest` (FR-021); other values ignored. Response reports the effective role. |
| `groups` | readOnly | Directory groups the person belongs to. |
| `password` | writeOnly, ignored | Never stored, redacted in logs. |

### Endpoints

| Method & path | Behaviour | Success |
|---|---|---|
| `GET /Users` | Query params `filter`, `startIndex` (1-based), `count` (≤200, default 100), `attributes`, `excludedAttributes`. Supported filters: `userName eq`, `externalId eq`, `emails[type eq "work"].value eq`, `emails.value eq`, `id eq` (FR-008). Lists directory-managed and unmanaged accounts of the connected workspace (so the IdP can match existing accounts by userName). Cached per workspace and version (FR-042). | `200` `ListResponse` with `totalResults`, `startIndex`, `itemsPerPage`, `Resources`. |
| `GET /Users/{id}` | `id` of the connected workspace, or of a linked workspace account resolved by email (FR-037). | `200` User. |
| `POST /Users` | Email match (case-insensitive) in connected workspace → link existing account (FR-012) unless it is an admin and admin assignment is off (409). Same email already linked with same `externalId` → returns existing account (duplicate create). Else creates account, resolves role (FR-021/024), sends welcome email (FR-029). | `201` User (`200` for duplicate create). |
| `PUT /Users/{id}` | Full replace of supported attributes; omitted `active` leaves suspension state unchanged (JumpCloud). | `200` User. |
| `PATCH /Users/{id}` | `PatchOp` with `add`/`replace`/`remove` (case-insensitive `op`), with or without `path`; path-less object values applied key by key (Entra ID). | `200` User. |
| `DELETE /Users/{id}` | Suspends exactly like `active=false`; never deletes (FR-017). | `204`. |

Side effects of user writes: events with `authType: "directory"` (FR-043); email change → welcome email "Your Outline sign-in email changed" to the new address (FR-030); suspension → session and collaboration disconnect, admin notice listing API keys/apps (FR-033, FR-034); after commit, propagation to linked workspaces (FR-036).

## Group resource

```json
{
  "schemas": ["urn:ietf:params:scim:schemas:core:2.0:Group"],
  "id": "<Outline group UUID>",
  "externalId": "00g1abcd",
  "displayName": "Engineering",
  "members": [{ "value": "<user UUID>", "display": "ada@example.com", "$ref": "{URL}/scim/v2/Users/<user UUID>" }],
  "meta": { "resourceType": "Group", "created": "…", "lastModified": "…", "location": "{URL}/scim/v2/Groups/<id>" }
}
```

| Method & path | Behaviour | Success |
|---|---|---|
| `GET /Groups` | Filters `displayName eq`, `externalId eq`, `id eq`; supports `excludedAttributes=members`. Only groups created by this connection. | `200` `ListResponse`. |
| `GET /Groups/{id}` | Only directory-created groups of this connection; others `404`. | `200` Group. |
| `POST /Groups` | Creates a new Outline group named `displayName` truncated to 255 (log note `nameTruncated`); collision → `409 uniqueness`. Optional initial `members`. | `201` Group. |
| `PUT /Groups/{id}` | Replaces `displayName` and full member set. | `200` Group. |
| `PATCH /Groups/{id}` | `replace displayName`; `add members`, `remove members[value eq "…"]`, `remove members` with value array, `replace members`. Up to 1,000 member operations, all or nothing; any member not in the connected workspace fails the whole request with `400 invalidValue` (FR-026). Affected members' roles re-evaluated in the same transaction. | `200` Group with final membership (US5-2); `excludedAttributes=members` honoured. |
| `DELETE /Groups/{id}` | Destroys the Outline group and memberships; documents and collections unaffected. | `204`. |

## Example: Okta deactivation

```http
PATCH /scim/v2/Users/6c3e… HTTP/1.1
Authorization: Bearer ol_scim_…
Content-Type: application/scim+json

{"schemas":["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
 "Operations":[{"op":"replace","value":{"active":"False"}}]}
```

→ `200` with `"active": false`; user suspended with `suspendedByDirectory = true`.
