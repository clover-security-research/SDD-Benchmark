# Contract: SCIM 2.0 provisioning interface

The interface identity providers call. Implements RFC 7643 / RFC 7644 to the extent listed here. See [data-model.md](../data-model.md) for storage and [research.md](../research.md) for the reasoning.

## Conventions

| Item | Value |
|------|-------|
| Base address | `{instance URL}/scim/v2` — the same for every workspace (FR-005) |
| Authentication | `Authorization: Bearer ol_scim_…` on **every** request, including discovery (FR-003) |
| Workspace | Determined only by the token. No workspace identifier is accepted in the path, query, headers or body. |
| Request content type | `application/scim+json` or `application/json`; body ≤ 1 MB |
| Response content type | `application/scim+json; charset=utf-8` |
| Resource `id` | Outline UUID of the user or group |
| Rate limit | 50 requests per second per connection; excess → `429` with `Retry-After` (FR-008) |
| Atomicity | Each request applies completely or not at all; the response shows the final state (FR-009) |

## Errors (FR-006)

```json
{
  "schemas": ["urn:ietf:params:scim:api:messages:2.0:Error"],
  "status": "409",
  "scimType": "uniqueness",
  "detail": "Another account in this workspace already uses this email address."
}
```

| Status | `scimType` | When |
|--------|-----------|------|
| 400 | `invalidFilter` | Filter outside the supported list (FR-002) |
| 400 | `invalidPath` | PATCH path outside the supported list |
| 400 | `invalidValue` | `userName` ≠ primary email (FR-012); role outside admin/member/viewer/guest; name or group name invalid or too long; explicit Guest not permitted |
| 400 | `invalidSyntax` | Malformed JSON or schema violation |
| 400 | `tooMany` | More than 1,000 member values in one request |
| 401 | — | Missing, malformed, unknown, expired or revoked token; feature off for the workspace. Nothing is read or changed. |
| 404 | — | Unknown identifier, non-UUID identifier, or a resource belonging to another workspace (FR-004); also every path when the instance switch is off |
| 409 | `uniqueness` | Email or `externalId` already used by another account (FR-014, FR-017); group name clashes with a group not created by this connection (FR-026) |
| 409 | — | Change would leave the workspace without an active admin (FR-019) |
| 429 | — | Per-connection limit, or repeated failed authentication from the address; `Retry-After` in seconds |
| 500 | — | Unexpected error; no internal detail is exposed |

`detail` never contains tokens, passwords, SQL, or data from another workspace.

## Discovery

| Method and path | Result |
|-----------------|--------|
| `GET /ServiceProviderConfig` | `patch.supported: true`; `bulk.supported: false`; `filter.supported: true`, `maxResults: 200`; `changePassword.supported: false`; `sort.supported: false`; `etag.supported: false`; `authenticationSchemes`: OAuth bearer token |
| `GET /ResourceTypes`, `GET /ResourceTypes/User`, `GET /ResourceTypes/Group` | `User` (with the Outline extension, not required) and `Group` |
| `GET /Schemas`, `GET /Schemas/{urn}` | Core User, Core Group, and `urn:ietf:params:scim:schemas:extension:outline:2.0:User` |

## Users

### Resource

```json
{
  "schemas": [
    "urn:ietf:params:scim:schemas:core:2.0:User",
    "urn:ietf:params:scim:schemas:extension:outline:2.0:User"
  ],
  "id": "0b9a…",
  "externalId": "00u1abc",
  "userName": "ada@example.com",
  "name": { "formatted": "Ada Lovelace" },
  "displayName": "Ada Lovelace",
  "title": "Engineer",
  "emails": [{ "value": "ada@example.com", "type": "work", "primary": true }],
  "photos": [{ "value": "https://…", "type": "photo" }],
  "active": true,
  "groups": [{ "value": "7c1e…", "display": "Outline-Admins" }],
  "urn:ietf:params:scim:schemas:extension:outline:2.0:User": { "role": "admin" },
  "meta": {
    "resourceType": "User",
    "created": "2026-12-25T10:00:00.000Z",
    "lastModified": "2026-12-25T10:00:00.000Z",
    "location": "{base}/Users/0b9a…"
  }
}
```

| Attribute | Mapping | Mutability |
|-----------|---------|------------|
| `userName` | Account email. Must equal the primary email, ignoring case (FR-012). | read-write |
| `emails` | One entry is used: `primary: true`, else `type: "work"`, else the first (FR-007). | read-write |
| `name.formatted`, or `name.givenName` + `name.familyName`, else `displayName` | Account name (FR-013). | read-write |
| `title` | Profile title. | read-write |
| `photos[0].value` | Imported asynchronously like SSO avatars; failure keeps the old avatar. The response returns the stored avatar. | read-write |
| `active` | `false` suspends; `true` lifts a directory-made suspension only. Accepts booleans or the strings `"true"` / `"false"` in any letter case. Always reports the real state. | read-write |
| `externalId` | IdP identifier, unique per workspace. | read-write |
| extension `role` | The effective Outline role is returned. Writing it sets the explicit role; removing it or sending null falls back to mapping, then default (FR-020). | read-write |
| `groups` | Directory groups the person was pushed into. | read-only |
| `password` | Accepted and ignored; never stored, logged or returned (FR-007). | write-only, discarded |

Unknown attributes are ignored.

### Operations

| Method and path | Behavior |
|-----------------|----------|
| `GET /Users/{id}` | Always current (FR-010). `404` if not in this workspace. |
| `GET /Users?filter=&startIndex=&count=&attributes=` | `ListResponse` with `totalResults`, `startIndex`, `itemsPerPage`, `Resources`. Lists every non-deleted account of the workspace. `startIndex` ≥ 1 (default 1); `count` default 100, maximum 200; `count=0` returns only `totalResults`. |
| `POST /Users` | Create, or link the account with the same email in this workspace (FR-011). `201` with `Location` in both cases. New accounts get the evaluated role, are marked directory-managed and are sent the welcome email; linked accounts are not emailed (FR-029). |
| `PUT /Users/{id}` | Full replacement. Links an unmanaged account. An absent `active` is treated as `true`. An absent extension `role` clears the explicit role. |
| `PATCH /Users/{id}` | `PatchOp` message; see below. Links an unmanaged account. Returns `200` with the resource. |
| `DELETE /Users/{id}` | Suspends; never deletes (FR-015). `204`. A later `GET` returns the person with `active: false`. |

Supported filters (FR-002), attribute names and operator case-insensitive, value a double-quoted string:

- `userName eq "ada@example.com"` (case-insensitive match)
- `externalId eq "00u1abc"`
- `emails[type eq "work"].value eq "ada@example.com"`
- `id eq "0b9a…"`

Supported PATCH operations (`op` case-insensitive: `add`, `replace`, `remove`):

| Path | Notes |
|------|-------|
| *(none)*, value is an object | Keys are any of the paths below, including the extension URN as a key or as a `urn:…:User:role` key (FR-007). |
| `active` | |
| `userName` | Must stay equal to the primary email after the whole request is applied. |
| `emails`, `emails[type eq "work"].value`, `emails[primary eq true].value` | |
| `name`, `name.formatted`, `name.givenName`, `name.familyName`, `displayName` | |
| `title` | `remove` clears it. |
| `photos`, `photos[type eq "photo"].value` | |
| `externalId` | |
| `urn:ietf:params:scim:schemas:extension:outline:2.0:User:role` | `remove` clears the explicit role. |
| `password` | Ignored. |

All operations in one request are applied to an in-memory copy and validated together, then saved in one transaction.

## Groups

### Resource

```json
{
  "schemas": ["urn:ietf:params:scim:schemas:core:2.0:Group"],
  "id": "7c1e…",
  "externalId": "00g9xyz",
  "displayName": "Outline-Admins",
  "members": [{ "value": "0b9a…", "display": "Ada Lovelace", "type": "User" }],
  "meta": { "resourceType": "Group", "location": "{base}/Groups/7c1e…" }
}
```

Only groups created through this connection are visible. Hand-made groups and groups synced from sign-in providers are never listed, read, changed or taken over (FR-025, FR-026).

### Operations

| Method and path | Behavior |
|-----------------|----------|
| `GET /Groups/{id}` | `members` reflects what the IdP pushed. `excludedAttributes=members` is honored. |
| `GET /Groups?filter=&startIndex=&count=&attributes=` | Same paging as Users. |
| `POST /Groups` | Creates the Outline group and its external-group link, with any `members`. `201`. |
| `PUT /Groups/{id}` | Replaces `displayName` and the full member set. |
| `PATCH /Groups/{id}` | See below. `200` with the resource; `excludedAttributes=members` is honored so IdPs can avoid large responses. |
| `DELETE /Groups/{id}` | Removes the Outline group, its mappings, and re-evaluates affected roles (FR-027). `204`. |

Supported filters: `displayName eq "…"`, `externalId eq "…"`, `id eq "…"`.

Supported PATCH paths:

| Path | Ops | Notes |
|------|-----|-------|
| *(none)*, value is an object | `add`, `replace` | Keys `displayName`, `externalId`, `members`. |
| `displayName` | `replace` | Subject to FR-026. |
| `externalId` | `add`, `replace` | |
| `members` | `add`, `replace`, `remove` | Value is a list of `{ "value": "<user id>" }`. `remove` with no value removes everyone. |
| `members[value eq "<user id>"]` | `remove` | |

Member rules:

- Every member `value` must be a user of this workspace; otherwise the whole request is rejected with `400 invalidValue` naming no other workspace's data.
- Up to 1,000 values per request, applied all-or-nothing.
- Adding an existing member or removing a non-member is a no-op.
- Each affected person's role is re-evaluated in the same request (FR-022). If a re-evaluation would remove the last active admin, the whole request is rejected with `409`.

## Side effects visible outside the protocol

| Trigger | Effect |
|---------|--------|
| Any authenticated request | One sync log entry after the response is sent (FR-039). |
| Any write | Audit events with no human actor, attributed to "Directory sync" with the connection id (FR-054). |
| Create, or directory reactivation | Welcome email with **Get started** (FR-029). |
| Email change | "Your Outline sign-in email changed" message to the new address only (FR-033). |
| Deactivation | Sessions, live editing, API keys, connected apps and Get started links stop (FR-035, FR-036). |

## Contract test checklist

- Discovery, empty list and "connection test" sequences for Okta and Entra succeed with a fresh token.
- Each unsupported filter and path returns the documented error and changes nothing.
- With two workspaces sharing an allowed domain, every operation with workspace A's token against workspace B's user or group id, email or `externalId` returns `404` or an empty list, and B's rows are unchanged after reload.
- Previous token works until its expiry and not after; ended-immediately tokens fail at once; all tokens fail after the feature is turned off.
- `password` never appears in the database, the sync log, the response or application logs.
