# Contract: SCIM 2.0 Interface

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data**: [../data-model.md](../data-model.md)

This is the external interface the IdPs call. It follows RFC 7643 (schemas) and RFC 7644 (protocol). The router is mounted at `/api/scim/v2` (research R1). The base URL shown to admins is `<team URL>/api/scim/v2`.

## Common rules

| Rule | Detail |
|------|--------|
| Authentication | `Authorization: Bearer <token>`. The token identifies the connection and therefore the workspace (FR-003). |
| Content type | Request: `application/scim+json` or `application/json`. Response: `application/scim+json; charset=utf-8`. |
| Errors | SCIM error schema `urn:ietf:params:scim:api:messages:2.0:Error` with `status` as a string and a `scimType` where RFC 7644 defines one (FR-007). |
| Rate limit | 50 requests per second per token. Above that: `429` with `Retry-After` in seconds and a SCIM error (FR-006). |
| Password | Any `password` attribute on create or update is accepted and ignored (spec edge case). |
| Logging | Every request, including refused ones, writes a `directory_sync_logs` row (FR-043). |

## Authentication errors

| Condition | Status | scimType |
|-----------|--------|----------|
| No bearer token, or token not found | 401 | — |
| Token found, connection revoked (turned off or token revoked) | 401 | — |
| Previous token past its 1-hour window | 401 | — |
| Rate limit exceeded | 429 | — |

## Endpoints

### Discovery

| Method | Path | Response |
|--------|------|----------|
| GET | `/ServiceProviderConfig` | Supported: `patch`, `filter` (with `maxResults` 100), `changePassword` false, `sort` false, `etag` false, `bulk` false, auth scheme `oauthbearertoken` |
| GET | `/ResourceTypes` | `User` and `Group` resource types |
| GET | `/ResourceTypes/{id}` | One resource type |
| GET | `/Schemas` | Core User and Group schemas, plus the Outline extension `urn:ietf:params:scim:schemas:extension:outline:2.0:User` with `role` |
| GET | `/Schemas/{id}` | One schema |

### Users

| Method | Path | Behavior | Spec reference |
|--------|------|----------|----------------|
| GET | `/Users/{id}` | Find by identifier: Outline id or the IdP `externalId`, in the connected workspace or a company workspace (FR-034). Not found returns 404. | FR-034 |
| GET | `/Users` | List with `filter`, `startIndex` (1-based), `count`, `attributes`, `excludedAttributes`. Supported filters: `userName eq`, `externalId eq`, `emails[type eq "work" and value eq]` (work email), `id eq`. Anything else returns 400 `invalidFilter`. | FR-001, FR-002 |
| POST | `/Users` | Create or link (see below). Returns 201 with the resource. | FR-008, FR-023 |
| PUT | `/Users/{id}` | Replace. A `active: false` in the body is a deactivation (edge case "PUT for every change"). | FR-012 |
| PATCH | `/Users/{id}` | Partial update. Accepts operations with no `path` and a `value` object, and `active` as a string `"true"` or `"false"`. | FR-005 |
| DELETE | `/Users/{id}` | Suspends the account. Never deletes it or its content. Returns 204. | FR-004 |

**Create rules**

1. Look up an account in the connected workspace with the same email, case-insensitively (FR-008). If found, link it: set `directoryConnectionId` and `directoryExternalId`, and skip the welcome email for an existing active account. A linked suspended account is reactivated only if the request is active.
2. If not found, create an account with `role` from R12 and send the welcome email after commit (FR-023).
3. `userName` and primary email must be the same address (FR-009). The first email is primary when none is marked primary (edge case).

**Email change rules**

- A changed primary email updates `email` immediately and sends `DirectoryEmailChangedEmail` to the new address (FR-011, FR-027).
- If another account in the same workspace already has the new email, return 409 with scimType `uniqueness` and change nothing (edge case "Email collision on change").

**Identifier resolution (FR-034, FR-035)**

- `GET /Users/{id}` and mutating operations resolve `{id}` as the Outline user id first, then as the IdP `externalId`, scoped to the connected workspace first and then to company workspaces.
- A `userName eq` lookup searches the connected workspace first, then company workspaces, and returns the first match (FR-035).

**Response resource (User)**

The response contains `id` (Outline user id), `externalId`, `userName` (the email), `name` (`givenName`, `familyName`, `formatted`), `displayName`, `title`, `emails` (one primary work address), `photos` (avatar URL), `active` (false when suspended), `groups` (read-only membership), `meta` (`resourceType`, `created`, `lastModified`, `location`), and the Outline extension `role`.

### Groups

| Method | Path | Behavior | Spec reference |
|--------|------|----------|----------------|
| GET | `/Groups/{id}` | Find by Outline group id or `externalId`. | FR-020 |
| GET | `/Groups` | List with `filter` on `displayName eq` and `id eq`, plus paging. Other filters return 400 `invalidFilter`. | FR-002 |
| POST | `/Groups` | Create a directory group with the IdP display name, and apply the members in the body. Names over 255 characters are truncated and the log records `truncated`. | FR-020, edge case "Long group names" |
| PUT | `/Groups/{id}` | Replace the group's members with the body's members. | FR-020 |
| PATCH | `/Groups/{id}` | Apply `add`, `remove` and `replace` member operations; up to 1,000 members in one request, in one transaction. | Edge case "Large group membership changes" |
| DELETE | `/Groups/{id}` | Removes the directory group from Outline. Documents and content of its members are not touched. | FR-021 |

**Group rules**

- Renaming a directory group in Outline is refused (FR-021). The SCIM rename comes from the IdP and is accepted.
- A membership change for a suspended user is recorded but does not restore access; membership is authoritative from the IdP (spec Assumptions, open question 1).

### Members for a group

The members list uses `members: [{ value: <userId>, display }]`. Members may be identified by Outline id or `externalId`, under the same resolution rules as Users.

## Examples

These show the wire shape only, not implementation.

Create user request (abbreviated):

```json
{
  "schemas": ["urn:ietf:params:scim:schemas:core:2.0:User"],
  "externalId": "00u1example",
  "userName": "jane.doe@example.com",
  "name": { "givenName": "Jane", "familyName": "Doe" },
  "emails": [{ "value": "jane.doe@example.com", "primary": true }],
  "active": "true",
  "password": "ignored",
  "urn:ietf:params:scim:schemas:extension:outline:2.0:User": { "role": "admin" }
}
```

Error response:

```json
{
  "schemas": ["urn:ietf:params:scim:api:messages:2.0:Error"],
  "status": "409",
  "scimType": "uniqueness",
  "detail": "Another account in this workspace already uses this email address."
}
```

The `detail` text is a user-friendly message without internal data (AGENTS.md error rule).

## Status codes

| Status | Used for |
|--------|----------|
| 200 | Read, list, replace, patch that returns the resource |
| 201 | Create |
| 204 | Delete |
| 400 | Invalid filter, invalid body, unsupported operation (`invalidFilter`, `invalidSyntax`, `invalidValue`) |
| 401 | Authentication |
| 404 | Unknown identifier in the connected and company workspaces |
| 409 | Email collision (`uniqueness`); last admin suspension (see research D6) |
| 413 | Body over the configured limit |
| 429 | Rate limit |
| 500 | Unexpected error; details only in the log, never in the response |
