# Contract: SCIM 2.0 API

Base URL: `{URL}/scim/v2`. One base URL for all workspaces. The workspace is selected by the bearer token only (FR-006).

Auth: `Authorization: Bearer <token>`. Content type: `application/scim+json` (also accepts `application/json`).

Rate limit: 50 requests per second per token, otherwise `429` with `Retry-After`.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/ServiceProviderConfig` | Capabilities: patch supported, filter supported (maxResults 100), bulk, sort and changePassword not supported, `authenticationSchemes` bearer. |
| GET | `/ResourceTypes`, `/ResourceTypes/{User\|Group}` | Discovery. |
| GET | `/Schemas`, `/Schemas/{id}` | Core User, Group and the Outline extension schema. |
| GET | `/Users` | List. `filter`, `startIndex` (1-based), `count` (max 100), `attributes`. |
| GET | `/Users/{id}` | Read. Accepts ids of the person's account in an effective linked workspace (FR-029). |
| POST | `/Users` | Create or link by case-insensitive email (FR-008). Returns `201`, or `200` with the existing resource when idempotent. |
| PUT | `/Users/{id}` | Replace. |
| PATCH | `/Users/{id}` | `PatchOp` with `add`, `replace` or `remove`, with or without `path`. |
| DELETE | `/Users/{id}` | Suspends (never deletes), returns `204` (FR-004). |
| GET/POST/PUT/PATCH/DELETE | `/Groups`, `/Groups/{id}` | Groups. DELETE removes the directory-created group link. Membership changes of up to 1,000 are atomic. |

## User resource (mapped attributes)

| SCIM attribute | Outline |
|---|---|
| `id` | user id |
| `externalId` | `users.externalId` |
| `userName` | email, must equal the primary email (FR-009), else `400 invalidValue` |
| `name.formatted` / `name.givenName` + `name.familyName` | `name` |
| `emails[]` | primary email. First one is primary when `type` and `primary` are absent. |
| `title` | `jobTitle` |
| `photos[type=photo].value` or `photos[0].value` | avatar import |
| `active` | boolean or string `"true"/"false"` |
| `password` | accepted and discarded |
| `groups[]` | read-only, derived |
| `urn:ietf:params:scim:schemas:extension:outline:2.0:User` → `role` | `admin`, `member`, `viewer`, `guest` |
| `meta` | `resourceType`, `created`, `lastModified`, `location` |

## Group resource

`id`, `externalId`, `displayName` (truncated to 255, FR-019), `members[]` (`value` = user id), `meta`.

## Filters (FR-002)

`userName eq "x"`, `externalId eq "x"`, `emails[type eq "work"].value eq "x"`, `displayName eq "x"` (Groups only), `id eq "x"`. Anything else returns `400` with `scimType: invalidFilter`. `userName` and email comparisons are case-insensitive and search only the connected workspace.

## Error format

```json
{
  "schemas": ["urn:ietf:params:scim:api:messages:2.0:Error"],
  "status": "409",
  "scimType": "uniqueness",
  "detail": "Email belongs to another account."
}
```

| Case | Status | scimType |
|---|---|---|
| Missing, wrong, expired or revoked token; sync disabled | 401 | none (generic detail, no workspace data) |
| Malformed body or unknown attribute shape | 400 | `invalidSyntax` / `invalidValue` |
| `userName` and primary email differ | 400 | `invalidValue` |
| Unsupported filter | 400 | `invalidFilter` |
| Unknown id | 404 | none |
| Email belongs to another account | 409 | `uniqueness` |
| Only active admin would be deactivated | 400 | `invalidValue` ("cannot remove the last active admin") |
| Rate limit | 429 | none, with `Retry-After` |
| Unexpected error | 500 | none, generic detail |

## Behavior guarantees

- Each write is one transaction, and the response shows the final stored state (FR-014).
- Repeating an identical request has no extra effect and sends no extra email.
- Deactivation reaches web sessions and realtime connections at once, and API keys and app authorizations within 60 seconds.
- Workspaces not effectively linked are never read or modified (FR-030).
