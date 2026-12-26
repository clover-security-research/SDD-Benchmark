# Provider contract

Base URL is the installation's canonical shared HTTPS origin plus `/scim/v2`. The bearer credential determines the workspace on every route, including discovery. Use TLS and Authorization: Bearer. Generate `ol_scim_` followed by 40 uniformly random alphanumeric characters. Rotation allows only the immediately previous token for at most one hour. Rate limit every verified token to 50 requests/second across endpoints. Return 429 with Retry-After. Return 401 for expired, disabled or unknown credentials.

| Verb and path (relative to base) | Result |
| --- | --- |
| GET /ServiceProviderConfig | Advertise bearer auth, PATCH, filters, configured page limit. Mark bulk, changePassword, sort and ETags unsupported. |
| GET /ResourceTypes, /Schemas | Discovery ListResponse. GET /ResourceTypes/{id} and /Schemas/{id} return a single definition, including the Outline User role extension. |
| POST /Users, /Groups | Validate and create, or link a matching user. 201 with Location and resource for creation. A repeated identical linked assignment returns the existing resource without issuing mail. Distinct binding collision returns 409 uniqueness. |
| GET /Users/{id}, /Groups/{id} | 200 with fresh projected representation. User ID may identify a directly authorized peer. Groups always belong to the caller's workspace. |
| GET /Users, /Groups | 200 ListResponse with schemas, totalResults before paging, startIndex, itemsPerPage and Resources. Default startIndex 1, count 100, cap 1000, count 0 returns total only. Stable UUID ordering. Unfiltered Users include connected-workspace accounts. Groups expose local pushed groups. |
| PUT /Users/{id}, /Groups/{id} | Full replacement of writable attributes. Require userName or displayName respectively, clear omitted optional directory fields/mappings intrinsic to the resource, preserve server IDs, read-only attributes and operator-owned role mappings. An omitted group members collection is empty. |
| PATCH /Users/{id}, /Groups/{id} | Require PatchOp schema and ordered Operations. Apply add, remove and replace on supported writable paths, including pathless object add/replace and members[value eq "UUID"] removal. Resolve every operation before commit. Return 200 representation for PUT/PATCH. |
| DELETE /Users/{id}, /Groups/{id} | 204 empty body. Suspend an assigned user without deleting content. Delete pushed group, its memberships and mapping. |

Return `application/scim+json` for representations and errors. Accept that media type and application/json for bodies. Include core schema URNs, id and meta.resourceType/location/timestamps on resources. Attribute selectors attributes/excludedAttributes accept comma-separated paths and preserve always-returned attributes. Equality filters accept quoted operands for id/externalId on both types, userName and emails[type eq "work"].value on Users, displayName on Groups. Validate grammar before parameterized lookup. Compare emails by exact case-insensitive equality. userName alone can fall back to the first authorized peer by team UUID. Return an empty Resources array on a miss.

Use the Error URN `urn:ietf:params:scim:api:messages:2.0:Error`, string status, safe detail identifying the field, and scimType where applicable. Unsupported filter → 400 invalidFilter, invalid value/long group name/unknown role → 400 invalidValue, read-only write → 400 mutability, identity collision → 409 uniqueness, missing or out-of-scope ID → 404. Never echo secrets.

| Input | Normalization |
| --- | --- |
| User | userName is account email. Require agreement with a supplied primary email after normalization. Use name.formatted or join givenName/familyName. Store title, import photos[type eq "photo"].value under SSO avatar rules. Return groups read-only. Ignore password on POST/PUT and redact it even for rejected input. |
| Role | Optional role under urn:ietf:params:scim:schemas:extension:outline:2.0:User. Accept admin/member/viewer/guest. Removing explicit role restores highest mapped group role or configured default. |
| Group | displayName up to 255 characters, optional externalId, members with local User IDs. Support at least 1,000 members in a single atomic change. A rename never changes the mapping key. |
| Presets | Okta accepts true/false as strings or booleans. Entra supports pathless object updates. JumpCloud PUT handles active=false. OneLogin accepts untyped emails and treats the first as primary. |

For example, a PATCH body of `{"schemas":["urn:ietf:params:scim:api:messages:2.0:PatchOp"],"Operations":[{"op":"replace","path":"active","value":false}]}` suspends the selected person. Provider-facing discovery schemas and setup presets must describe these same paths.
