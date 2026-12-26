# Provider contract

Base URL `https://<outline host>/scim/v2`. Accept JSON and application/scim+json, emit application/scim+json. Require Authorization Bearer on all routes including discovery. Only opaque ol_scim_ plus 40 cryptographically random alphanumeric characters are valid. Resolve by indexed SHA-256 digest. Check slot expiry, enabled state and availability every request. No cookie fallback. Uniform 401 for missing or invalid credentials. Use atomic Redis sliding windows per token ID, 50 requests per second, then 429 with Retry-After. Fail closed with 503 on unavailable limiter.

| Route | Behavior |
| --- | --- |
| GET /ServiceProviderConfig | Advertise bearer, PATCH and filtering. Disable bulk, sort, password changes and ETags. |
| GET /Schemas and /ResourceTypes | ListResponse and individual GET by ID. Describe core User, Group and Outline role extension. |
| GET /Users and /Groups | ListResponse with schemas, totalResults before pagination, startIndex, itemsPerPage and Resources ordered by UUID. Default startIndex 1 and count 100. Count 0 gives totals only. Apply comma-separated attributes projection after filtering, preserving always-returned attributes. |
| POST /Users or /Groups | 201 with Location and committed resource on creation. Return 200 for a compatible existing link or replay. |
| GET, PUT, PATCH /Users/{id} or /Groups/{id} | 200 with final representation including schemas, id and meta.resourceType/location/timestamps. PUT replaces mutable optional attributes, PATCH applies ordered PatchOp Operations atomically. |
| DELETE /Users/{id} or /Groups/{id} | 204 empty. Suspend user or remove group and grants. Local identifiers only. |

Parse quoted equality with escapes and case-insensitive operators. Allow id and externalId on both, userName and emails[type eq "work"].value on Users, displayName on Groups. Reject unsupported expressions with 400 invalidFilter. Use bound parameters. Only userName equality falls back to one directly related account in ascending team UUID order. Individual User GET/PUT/PATCH also accept related IDs. Omit remote role, group and external identity details. Reject remote-local assignment mutations. Use 404 for absent and out-of-scope IDs alike.

User input requires matching userName and primary email on creation and replacement. For PATCH validate the merged identity and mirror a single changed address to its counterpart. Select primary or sole work address, falling back to first untyped OneLogin address. Use name.formatted then joined givenName and familyName, title, photos[type eq "photo"].value and active (default true on create). Ignore create/replace password. Normalize Okta "true"/"false". Accept JumpCloud inactive PUT. Read groups from membership. Accept role under `urn:ietf:params:scim:schemas:extension:outline:2.0:User` or its qualified role path. Removing the override restores computed role.

PATCH accepts add, replace and remove including Entra pathless object updates. Group requires displayName. Support members arrays of local user value IDs, whole-set replacement, remove all and members[value eq "uuid"] removal. Deduplicate and validate the entire change including 1,000 members before applying. Replay adds/removes safely.

Use urn:ietf:params:scim:api:messages:2.0:Error with string status, safe field-specific detail and applicable scimType. Use 400 invalidValue/invalidPath/mutability for validation, 409 uniqueness for identity collisions, 413 for oversized input and 500 for unexpected failures. Never echo secrets.
