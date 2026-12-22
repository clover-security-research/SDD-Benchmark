# Directory Sync contracts

## SCIM transport

Base path `/scim/v2`. Authenticate discovery and resource endpoints with the connected workspace bearer token. JSON response media type is `application/scim+json`. Accept SCIM JSON and provider JSON requests with bounded bodies. Rate limit all accepted token versions together at 50 requests per second; respond with 429 and Retry-After.

| Resource | Methods | Result |
|---|---|---|
| /Users and /Groups | GET, POST | 200 ListResponse or 201 resource and Location. An identical create replay returns the existing representation without duplicate effects. |
| /Users/{id} and /Groups/{id} | GET, PUT, PATCH, DELETE | 200 committed representation on read/update, 204 on deletion. User deletion suspends. Group deletion removes synced memberships. |
| /ServiceProviderConfig, /ResourceTypes, /Schemas | GET | 200 discovery; expose named type and schema discovery by ID as well. |

Lists use one-based startIndex, count including zero for totals only, and a deterministic ID order. ListResponse contains schemas, totalResults, startIndex, itemsPerPage and Resources. Apply attributes projection to supported resource representations while preserving required attributes. Use a default page size of 100 and cap returned count at 200. Equality filters allow Users `userName`, `externalId`, `emails[type eq "work"].value` (including the standard email value-path form), and `id`; Groups `displayName`, `externalId` and `id`. Unsupported filters return 400 invalidFilter. Only the userName lookup may fall back to a unique approved match when local lookup finds none. By-ID GET, PUT and PATCH accept a live linked alias. Always return its usable ID in the representation. DELETE and group writes use local IDs.

User fields follow the core User schema, with `userName` equal to the primary work email, read-only `groups`, supported name, title and photo, plus `urn:ietf:params:scim:schemas:extension:outline:2.0:User` containing optional `role` (Admin, Member, Viewer, Guest). Group members are local User IDs. Support add/replace/remove in order and atomically, including filtered member removal by value. Normalize Okta string booleans and discard passwords, accept Entra pathless object PATCH, use OneLogin’s first untyped email as fallback primary, and apply JumpCloud PUT lifecycle state. PUT replaces mutable SCIM values and preserves immutable identifiers and read-only membership. Omitted active preserves existing state on update and defaults true on create.

Errors use the SCIM Error schema with string status, safe detail and scimType where applicable: 400 invalidSyntax/invalidValue/invalidPath/invalidFilter, 401 for invalid or revoked credentials, 404 for unknown or out-of-scope resources, 409 uniqueness for identity/email conflicts and 409 for a last-admin role conflict. Unattributed attempts contribute operational telemetry only. [SCIM schema](https://www.rfc-editor.org/rfc/rfc7643.html) · [SCIM protocol](https://www.rfc-editor.org/rfc/rfc7644.html)

## Outline management and sign-in

Use APP-authenticated POST RPCs under /api. Resolve workspace from authentication. Errors use Outline RPC conventions.

| Proposed RPC | Authorized callers and exchange |
|---|---|
| directorySync.info | Admin or active delegate. Returns eligibility, configuration, counts, last request, 24-hour errors and mapping errors. Token metadata contains slot status and expiry only. |
| directorySync.configure, directorySync.delegate, directorySync.participation | Admin only. Toggle enabled, grant/revoke by local user ID, or start/verify/revoke a domain-scoped peer approval. |
| directorySync.updateProvider, directorySync.rotateToken, directorySync.updateMappings | Admin or active delegate. Accept preset, rotation action or default role and list of stable group ID/role pairs. Rotation returns token and overlap deadline once. Mapping response indicates pending reevaluation revision. |
| directorySync.logs, directorySync.exportLogs | Admin or active delegate. Share status, method, resource, email and external ID filters and the retention cutoff. List uses stable cursor pagination. Export streams the matching sanitized JSON array as a download. |

Directory Sync settings show provider setup steps, copyable URL and newly issued token, overview, mappings, log and export. Admin controls appear for feature toggle, delegation and participation. Member administration shows provider and directory suspension time. Managed field and group edits are blocked by server policy while ownership is active.

The dedicated /auth/directory endpoint displays a Get started confirmation on GET and consumes the grant on a CSRF-protected POST, avoiding automatic consumption by email scanners. Successful redemption establishes the normal workspace app session and redirects to workspace home, including in SSO-only mode. Replacement requests accept the workspace and email with a uniform response, are rate limited and send only to the current active managed account. Expired, consumed, changed, disabled or suspended grants fail without creating a session.
