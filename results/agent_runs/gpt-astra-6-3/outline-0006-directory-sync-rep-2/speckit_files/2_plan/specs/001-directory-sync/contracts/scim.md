# Provisioning interface

Base URL https://<outline host>/scim/v2. Require Authorization bearer on every route including discovery. Accept application/scim+json and application/json. Respond application/scim+json using RFC 7643 schemas and RFC 7644 envelopes. Limit each recognized token independently to 50 requests in a rolling second via atomic Redis operation. Excess returns 429 with Retry-After in seconds. Missing, disabled, expired and unknown credentials return identical 401 responses.

| Relative route | Methods and result |
| --- | --- |
| /ServiceProviderConfig | GET 200 advertises bearer, PATCH and filtering. Disable bulk, sorting, ETags and password change. |
| /Schemas, /ResourceTypes | GET ListResponse or GET /:id for a single definition. Include Outline extension. |
| /Users, /Groups | GET 200 ListResponse. POST 201 resource with Location for new link, 200 existing equivalent assignment. |
| /Users/:id, /Groups/:id | GET 200, PUT full replacement and PATCH ordered PatchOp operations return 200 resource. DELETE 204 empty. User deletion suspends. Group deletion removes local pushed group, edges, grants and mapping. |

Resources include schemas, canonical Outline UUID id, optional externalId and meta with resourceType, location, created and lastModified. Lists use urn:ietf:params:scim:api:messages:2.0:ListResponse with Resources, totalResults before paging, startIndex (minimum 1), itemsPerPage. Default count 100, cap 1000, zero returns totals only. Order by UUID. Apply comma-separated attributes or excludedAttributes after authorization, preserving always-returned fields.

Accept one eq expression with quoted value on id or externalId, Users userName or emails.value (including work-qualified emails[type eq "work"].value), Groups displayName. Parse escaped values, bind SQL parameters and reject other expressions with 400 invalidFilter. Compare email case-insensitively. Only userName falls back to one direct company match after a local miss. Users GET by ID, PUT and PATCH accept direct company IDs. DELETE and Groups remain local. Project sibling identity/profile and activity only. Ignore sibling role changes unless a local email counterpart exists, then target only that counterpart.

Users require matching userName and primary email on create/replace. Normalize formatted name or givenName plus familyName, title, photos[type=photo], active, emails and read-only groups. Proposed extension urn:ietf:params:scim:schemas:extension:outline:2.0:User exposes role using lowercase UserRole. Removal clears override. PUT clears omitted optional profile fields and override, preserves stable identity and requires explicit active=true to reinstate. Default new users active. Ignore passwords on POST/PUT. Accept Okta true/false strings and OneLogin first untyped email. JumpCloud PUT active=false suspends.

Groups accept displayName and members with value equal to local user UUID. Validate all references including suspended members before applying a set difference. PATCH uses urn:ietf:params:scim:api:messages:2.0:PatchOp and Operations with add, replace or remove, including members[value eq "UUID"], extension role and Entra pathless object updates. Validate resulting state once. Support 1,000 changes atomically.

Errors use urn:ietf:params:scim:api:messages:2.0:Error, string status, safe detail and applicable scimType. Use 400 invalidValue, invalidPath or mutability for bad input, 404 for absent or unrelated IDs and 409 uniqueness for identity conflicts. Never echo secrets.
