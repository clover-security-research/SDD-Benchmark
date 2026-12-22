# SCIM Provider Contract

## Transport and operations

Base URL `/scim/v2`. Require HTTPS in production and `Authorization: Bearer <token>` for every route. Consume bounded JSON and accept `application/scim+json` and `application/json`; return SCIM JSON for success with a body and for errors. Authenticate by credential digest and current connection state. Limit each connection to 50 requests per second across current and previous credentials, returning 429 with Retry-After.

| Routes | Methods and result |
| --- | --- |
| `/ServiceProviderConfig` | GET returns supported PATCH, filters, bearer authentication and page limit. Advertise SCIM Bulk, sorting, password changes and ETags as unsupported. |
| `/ResourceTypes`, `/Schemas` and their `/:id` routes | GET discovery for core User/Group and Outline User extension. |
| `/Users`, `/Groups` | GET returns ListResponse. POST creates and returns 201 with Location. A compatible User create replay returns the existing representation with the same ID and no repeated side effects. |
| `/Users/:id`, `/Groups/:id` | GET returns 200. PUT/PATCH return 200 with committed state. DELETE returns 204. A repeated local User DELETE is idempotent against its retained tombstone. |

SCIM resources carry standard schema URNs and metadata. Users expose canonical ID, userName, externalId when supplied, name, emails, title, permitted photo, activity and read-only groups. Publish proposed extension `urn:ietf:params:scim:schemas:extension:outline:2.0:User` with writable `role` (Admin, Member, Viewer or Guest), where the response shows the effective role. Groups expose ID, displayName, optional externalId and local member references. Never echo passwords. [RFC 7643](https://www.rfc-editor.org/rfc/rfc7643.html) · [RFC 7644](https://www.rfc-editor.org/rfc/rfc7644.html)

## Query and boundary rules

- `startIndex` defaults to 1. `count` defaults to 100, clamps at 100 and supports zero for a count-only query. Use stable ordering by canonical ID and return `totalResults`, `startIndex`, `itemsPerPage` and `Resources`. Apply `attributes` or `excludedAttributes` with SCIM return rules and preserve always-returned attributes.
- Accept a single equality predicate for User `userName`, `externalId`, `id` or work email (for example `emails[type eq "work"].value eq "person@example.com"`). Group accepts `displayName`, `id`. Parse quoted literals and escapes using the bounded grammar. Return 400 `invalidFilter` for unsupported expressions.
- User GET/PUT/PATCH by ID may resolve approved associated accounts. Username equality finds local first, then eligible associated accounts in stable workspace/account order. Ordinary lists, other filters, the DELETE target and every Group route are connection-local. Linked user representations take profile/activity from the resolved account and role/groups from its connected-workspace account association. Treat missing authorization to an unrelated ID as 404.
- User writes require username and primary email to resolve to the same address. Prefer designated primary, then typed work email, then the first email for the OneLogin untyped form, and use userName when emails are omitted. Full PUT can deactivate and replaces mutable fields according to schema. PATCH add, replace and remove apply in order and commit together. Use provider fixtures for Okta string booleans and discarded passwords, Entra pathless objects, OneLogin untyped emails and JumpCloud PUT replacements.
- Group PATCH supports whole membership replacement and member additions and removals, including member-value paths. Validate the entire proposed membership change of up to 1,000 changes before writing. Reject invalid or foreign member references atomically.

Errors use `urn:ietf:params:scim:api:messages:2.0:Error`, string `status`, redacted `detail` and `scimType` where applicable. Use 400 for invalid schema, value, path or filter, 401 for invalid/expired tokens, 403 for prohibited changes within scope, 404 for missing resources, 409 `uniqueness` for ID or email collision, and SCIM envelopes for request limits and unexpected errors. Reject a last-admin violation before any mutation and record the attributed failure.
