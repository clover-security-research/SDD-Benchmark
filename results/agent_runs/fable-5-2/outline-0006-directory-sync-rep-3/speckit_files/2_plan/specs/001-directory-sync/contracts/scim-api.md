# Contract: SCIM 2.0 provisioning interface

**Consumers**: Okta, Microsoft Entra ID, JumpCloud, OneLogin. **Base address**: `{installation URL}/scim/v2` (one per installation). **Standards**: RFC 7643, RFC 7644.

Design background: [research.md](../research.md) R2 to R14 and R20. Stored fields: [data-model.md](../data-model.md).

## Common rules

| Topic | Contract |
|-------|----------|
| Authentication | `Authorization: Bearer <provisioning token>` on every request, including discovery documents. No other transport. The token alone selects the workspace. |
| Content types | Requests: `application/scim+json` or `application/json`. Responses: `application/scim+json`. |
| Body limit | 1 MB, enforced while reading. |
| Rate limits | 50 requests per second per token, then `429` with `Retry-After`. Repeated failed authentication from one address: `429` with `Retry-After`. |
| Isolation | Only people and groups of the token's workspace are visible or changeable. Any other id answers `404` exactly as an unknown id does. |
| Atomicity | A change to one person or one group is applied completely or not at all. The answer shows the resulting state. |
| Feature disabled | Installation-level off: every path answers `404`. Workspace-level off or unavailable: `401`. |
| Not supported | Bulk, sorting, ETags, password change, `/Me`, `.search` POST. |

### Errors

All errors use `urn:ietf:params:scim:api:messages:2.0:Error` with `status`, optional `scimType` and `detail`. Details never name another workspace and never echo credentials.

| Status | `scimType` | When |
|--------|-----------|------|
| 400 | `invalidSyntax` | Malformed JSON or schema. |
| 400 | `invalidFilter` | Any filter outside the supported list. |
| 400 | `invalidValue` | `userName` differs from primary email, email outside allowed domains, group name too long, unknown member, invalid role, deactivation or demotion of the last active admin. |
| 400 | `mutability` | Email change for an Admin while the directory may not grant Admin. |
| 401 | none | Missing, unknown, expired or revoked token, or Directory sync off. One fixed body. |
| 404 | none | Unknown id, id from another workspace, malformed id. |
| 409 | `uniqueness` | Email or `externalId` already used by another account in the workspace, or duplicate directory group name. |
| 413 | none | Body over the limit. |
| 429 | none | Rate limited. |

## Discovery

| Method and path | Answer |
|-----------------|--------|
| `GET /ServiceProviderConfig` | `patch.supported: true`, `filter.supported: true` with `maxResults: 100`, `bulk`, `sort`, `etag`, `changePassword` all `false`, authentication scheme `oauthbearertoken`. |
| `GET /ResourceTypes`, `GET /ResourceTypes/{User\|Group}` | `User` (with the Outline extension) and `Group`. |
| `GET /Schemas`, `GET /Schemas/{id}` | Core User, core Group and `urn:ietf:params:scim:schemas:extension:outline:2.0:User`. |

## Users

### Resource

| SCIM attribute | Direction | Maps to | Notes |
|----------------|-----------|---------|-------|
| `id` | read | Outline account id | |
| `externalId` | read/write | IdP identifier | Unique in the workspace. |
| `userName` | read/write | account email | Must equal the primary email ignoring case. |
| `emails[]` | read/write | account email | Primary entry, else the first. Returned as one entry, `type: "work"`, `primary: true`. |
| `name.formatted`, or `name.givenName` + `name.familyName` | read/write | display name | `displayName` is accepted as a fallback. |
| `displayName` | read/write | display name | |
| `title` | read/write | job title | |
| `photos[].value` | write | profile photo | `https` only, imported in the background with the SSO avatar safeguards. Failure is ignored. |
| `active` | read/write | suspension | Booleans and the strings `true`/`false` in any case. |
| `password` | write-only | nothing | Accepted and discarded. Never stored, logged or returned. |
| `urn:…:outline:2.0:User` `role` | read/write | role | `admin`, `member`, `viewer`, `guest`. Resolution: FR-020 and FR-021. Returned value is the account's current role. |
| `groups` | read | directory groups | Read-only. |
| `meta` | read | | `resourceType`, `created`, `lastModified`, `location`. |

Other attributes, including the enterprise extension, are accepted and ignored.

### Operations

| Method and path | Behavior | Success |
|-----------------|----------|---------|
| `GET /Users/{id}` | Always current. Covers managed and unmanaged accounts of the workspace. | `200` |
| `GET /Users` | `filter`, `startIndex` (default 1), `count` (default and maximum 100), `attributes`, `excludedAttributes`. Answer is a `ListResponse` with `totalResults`, `startIndex`, `itemsPerPage`, `Resources`. | `200` |
| `POST /Users` | Match by email ignoring case and link, else create. Sends the welcome email for newly created accounts. A different existing `externalId` on the matched account is a conflict. | `201` |
| `PUT /Users/{id}` | Full replacement. Links an unmanaged account. `active: false` deactivates. | `200` |
| `PATCH /Users/{id}` | `add`, `replace`, `remove` in any letter case, with a path or with no path and an object value. Links an unmanaged account. | `200` |
| `DELETE /Users/{id}` | Deactivates only. The account and all content remain. A later `GET` returns it with `active: false`. | `204` |

Supported filters (FR-002), all with `eq` and a quoted value, compared ignoring case for email attributes:

```text
userName eq "…"
externalId eq "…"
emails[type eq "work"].value eq "…"
id eq "…"
```

Deactivation and reactivation:

- Deactivation ends sessions and live-editing connections and removes the person's API keys and connected-app authorizations before the answer is sent.
- `active: true` reactivates only an account the directory deactivated. For an account an admin suspended the request succeeds and the answer shows `active: false`.
- Deactivating or demoting the last active admin is refused with `400` and nothing changes.

## Groups

### Resource

| SCIM attribute | Direction | Maps to |
|----------------|-----------|---------|
| `id` | read | Outline group id |
| `externalId` | read/write | IdP identifier, optional |
| `displayName` | read/write | group name, unique among the connection's groups ignoring case, within the group name length limit |
| `members[].value` | read/write | Outline account id of a person in the workspace |
| `members[].display` | read | display name |
| `meta` | read | |

Only directory-owned groups of this connection are visible. Groups created in Outline are never returned, matched or changed.

### Operations

| Method and path | Behavior | Success |
|-----------------|----------|---------|
| `GET /Groups/{id}` | With members unless excluded. | `200` |
| `GET /Groups` | Filter `displayName eq "…"` or `id eq "…"`, same paging. `members` omitted unless requested with `attributes`. | `200` |
| `POST /Groups` | Always creates a new directory-owned group, even when an Outline group has the same name. | `201` |
| `PUT /Groups/{id}` | Replaces name and the full member list. | `200` |
| `PATCH /Groups/{id}` | `replace displayName`, `add members`, `remove members` (list value, or `members[value eq "…"]` path), `replace members`. Up to 1,000 members in one request. | `200` or `204` |
| `DELETE /Groups/{id}` | Deletes the directory-owned group and its role mappings, then re-evaluates the roles of its former members. | `204` |

Membership changes, and any role changes they cause through role mapping, are complete when the answer is sent.

## Recording

Every authenticated request is written to the workspace's sync log after the answer is sent, with credentials replaced by `[REDACTED]`. Unauthenticated requests are not recorded. See [management-api.md](./management-api.md) for reading the log.
