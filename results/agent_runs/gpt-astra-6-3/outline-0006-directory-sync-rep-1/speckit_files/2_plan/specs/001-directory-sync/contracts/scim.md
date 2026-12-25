# Provider contract

Shared HTTPS origin plus /scim/v2. Require Authorization Bearer on discovery and data alike. Generate ol_scim_ plus 40 uniformly random alphanumeric characters using Node crypto. Missing, expired or invalid gives 401 with Bearer challenge. Disabled installation returns 404. Enforce a distributed rolling 50 requests per second per token digest using Redis.ephemeralClient, returning 429 with Retry-After. Never derive tenancy from host, filter or body.

Use application/scim+json, also accept application/json. Follow RFC 7643 core User and Group schemas and RFC 7644 message URNs. Emit schemas, stable local UUID id and meta with resourceType, created, lastModified and canonical location.

| Method and route | Result |
|---|---|
| GET /ServiceProviderConfig, /ResourceTypes, /Schemas | 200 with capabilities, resource definitions or schema list including Outline role. Support detail by ID for types and schemas. Advertise PATCH and equality filters, no bulk, sort, password change or ETags. |
| GET /Users or /Groups | 200 ListResponse with Resources, totalResults before paging, startIndex from 1 and actual itemsPerPage. Default count 100, cap 1000, zero returns count only. Order by id. |
| GET /Users/{id} or /Groups/{id} | 200 resource or 404. |
| POST collection | 201 resource and Location on creation. Identical assignment replay returns existing resource with 200 and no side effects. |
| PUT or PATCH individual | 200 committed representation. PUT replaces writable fields, clears omitted optional overrides and group members. Require explicit active to restore. PATCH applies ordered PatchOp Operations atomically. |
| DELETE individual | 204 empty. User suspends, group is removed. |

Support attributes and excludedAttributes with schema return rules. Parse one quoted eq predicate on id or externalId, Users userName or emails[type eq "work"].value, Groups displayName. Compare email by exact case-folded equality, never wildcard matching. Unsupported expressions give 400 invalidFilter. Users listing covers local accounts for matching, Groups covers directory links. Only userName falls back after a local miss, before paging, to one authorized sibling in ascending team order. Only individual User GET, PUT and PATCH accept sibling IDs. Apply profile/status across approved pre-change matches, role only to corresponding connected user. Hide foreign groups and memberships. Other foreign or unauthorized IDs give the same 404 as missing.

User input requires matching userName and primary email on creation and replacement. For single-field PATCH mirror the changed address, reject inconsistent pairs. Accept first untyped OneLogin email as primary, Okta active strings true/false, JumpCloud full active=false and Entra pathless object updates. Ignore passwords on POST/PUT. Prefer name.formatted then joined givenName and familyName. Accept title and photos type photo. Return groups read-only. The extension urn:ietf:params:scim:schemas:extension:outline:2.0:User accepts role admin, member, viewer or guest. Removing role clears override.

Group displayName is required and at most 255 characters. Members use value equal to a local User UUID. Support add, replace, remove, filtered members[value eq "…"] removal and whole-set clearing. Resolve and validate up to 1,000 changes before saving the final set. Duplicate adds and absent removals succeed unchanged.

Errors use urn:ietf:params:scim:api:messages:2.0:Error, string status, safe detail and applicable scimType. Use 400 invalidSyntax for malformed messages, invalidPath for unsupported paths, invalidValue for role, address or length errors with allowed values or limit, 409 uniqueness for identity conflicts and 409 for last-admin conflicts. Never echo secrets.
