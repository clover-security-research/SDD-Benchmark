# Research: Directory Sync (SCIM 2.0 Provisioning)

## Decisions

### SCIM protocol boundary

**Decision**: Add a dedicated Koa router at `/api/scim/v2` for `Users`, `Groups`, `ServiceProviderConfig`, `ResourceTypes`, and `Schemas`. Accept bearer authentication only, bind each token to one enabled workspace connection, and return `application/scim+json` responses. Keep Outline settings operations on the existing RPC-style API under `directorySync.*`.

**Rationale**: Outline’s current API is organized as POST-based RPC routes with Zod validation. SCIM defines resource paths, HTTP verbs, standard response envelopes, discovery resources, and error formats. A separate router keeps those contracts and tenant authentication explicit. The existing CSRF middleware does not require a token for non-cookie authentication; the SCIM middleware will reject cookie-only authentication.

**Alternatives considered**: Put SCIM verbs into the existing RPC route modules; rejected because the route shapes, response contracts, and authentication model differ. Use a generic OAuth token; rejected because the feature requires a connection-scoped, once-shown provisioning token with overlapping rotation.

### SCIM standard and filtering

**Decision**: Implement the required SCIM 2.0 User and Group resource operations, `/.search` POST searches, discovery endpoints, `startIndex`/`count` pagination, and standard SCIM error payloads. Parse only the equality filter expressions declared in `contracts/scim-openapi.yaml`, including provider-required nested work-email equality, into an allowlisted internal filter representation before building Sequelize conditions. Reject unsupported syntax with `invalidFilter`. Cap page size at 200 and default it to 100. Use SCIM’s 204 response for DELETE; user deletion is represented internally as suspension with content retained, and deleted SCIM resources follow the protocol’s subsequent-read behavior. `active=false` deactivation remains a readable User resource. Do not implement bulk operations or cursor pagination in this scope.

**Rationale**: RFC 7644 defines SCIM operations, offset pagination, filtering, discovery, errors, and atomic PATCH behavior. The spec calls for paged reads and a 9,000-person population; indexed offset queries with bounded pages cover that scope and match the named providers’ common configuration. A constrained parser avoids arbitrary filter-to-SQL translation. RFC 9865 adds cursor pagination, but no acceptance criterion or named provider requirement depends on it.

**Alternatives considered**: Accept the full SCIM filter grammar; rejected for this initial attribute set because the spec explicitly identifies supported filters and syntax outside it must be rejected. Adopt cursor pagination now; deferred because offset pagination is sufficient for the stated directory size and broadly interoperable.

**Sources**: [RFC 7644, SCIM Protocol](https://www.rfc-editor.org/rfc/rfc7644.html), [RFC 7643, SCIM Core Schema](https://www.rfc-editor.org/rfc/rfc7643.html), and [RFC 9865, Cursor-Based Pagination](https://www.rfc-editor.org/rfc/rfc9865.html).

### Persistence and account identity

**Decision**: Keep a one-per-workspace `DirectoryConnection` and separate connection-scoped `DirectoryPerson` and `DirectoryGroup` records. Store external IDs and ownership outside `User` and `Group`; link these records to their Outline counterparts. Add role mappings and manager assignments as separate workspace-scoped records. Use `GroupUser` for Outline membership and preserve `ExternalGroup`, which is tied to authentication providers. Add `title` to `User` because the current account model has no title field.

**Rationale**: `User` records belong to one workspace (`teamId`), `Group` and `GroupUser` already represent workspace content and membership, and `ExternalGroup` models OIDC/SAML provider groups rather than SCIM connections. Separate mapping rows allow connection disable to unlock editing while retaining directory identity and current account state.

**Alternatives considered**: Reuse `ExternalGroup` directly; rejected because it requires an `AuthenticationProvider` and has different lifecycle ownership. Store all SCIM fields in `User` or `Team` JSON; rejected because uniqueness, ownership, role mapping, and audit queries need relational constraints and indexes.

### SCIM users, roles, and provider variations

**Decision**: Use Outline’s user UUID as SCIM `id`, `DirectoryPerson.externalId` as the connection-scoped provider identifier, and email as `userName` and the primary work email. Enforce that `userName` and primary email normalize to the same address. Define an Outline User schema extension at `urn:ietf:params:scim:schemas:extension:outline:2.0:User` with a role attribute (`Admin`, `Member`, `Viewer`, `Guest`). Apply role precedence in a provisioning command: explicit extension role, highest mapped group role, then connection default. Normalize documented provider variations at the SCIM boundary: string booleans for `active`, omitted work-email type, object-shaped patch values, omitted patch path, ignored `password`, and full-resource PUT.

**Rationale**: The core SCIM User schema has no Outline role attribute. A discoverable extension expresses the supported role input without overloading unrelated standard fields. Keeping input normalization at the boundary leaves internal commands strongly typed.

**Alternatives considered**: Interpret `userType` or another standard field as Outline role; rejected because its standard meaning is not an Outline role. Store provider-specific branching in the provisioning command; rejected because it mixes wire-format compatibility with domain state transitions.

### Workspace eligibility, permissions, and role updates

**Decision**: Add a `DirectorySync` plan entitlement for Business and Enterprise cloud workspaces and an installation-level self-hosted setting. Add a cancan ability for Directory Sync management and a `DirectoryManager` relation. Only workspace admins can grant/revoke that permission; managers can operate the connection, role settings, and logs. Every settings endpoint and screen checks the ability. A queue task reevaluates users after default role or mapping changes and completes within one minute.

**Rationale**: Existing plan gating uses `PlanFeature` entitlements; self-hosted settings are managed through installation configuration. cancan policies already represent narrow workspace operations, while roles such as Admin carry broad unrelated authority. Separate assignments preserve least privilege.

**Alternatives considered**: Promote directory managers to Admin; rejected because it violates FR-005. Use a global configuration flag for cloud eligibility; rejected because cloud entitlements are workspace-specific.

### Linked workspace matching

**Decision**: For cross-workspace profile and activation propagation, use `TeamDomain` allowed-domain records to find linked workspaces, then match users by case-insensitive email within each workspace. For an email change, collect linked accounts by the existing email before changing any account. Resolve a resource identifier from another linked workspace through that user’s email to the corresponding user and directory mapping in the connected workspace. Keep role and group updates within the connection’s workspace. Apply all affected account changes in a database transaction.

**Rationale**: `Team.isTeamDomain()` and `TeamDomain` are the existing allowed-domain authority, and users have workspace-specific UUIDs. Matching on email alone without the shared-domain relationship would cross tenant boundaries.

**Alternatives considered**: Treat all equal emails as one company identity; rejected because it bypasses the explicit allowed-domain linkage. Make role/group changes global; rejected by FR-018.

### Suspension, sessions, and 14-day handover

**Decision**: Add a directory deactivation lifecycle separate from manual suspension. Set workspace account suspension state and rotate its session signing secret immediately; emit an event that invalidates web sessions and collaboration sockets but does not invoke the current processor that deletes OAuth authorizations. Track the 14-day handover deadline on handover records. Permit API-key and OAuth requests during the window only through an explicit authentication check for directory-deactivated owners; reject browser/session and collaboration access immediately. After the deadline, revoke credentials in a scheduled task and enforce expiry at authentication time even if the task is delayed. Provide an audited reassignment action to transfer a listed credential or authorization to another active workspace member.

**Rationale**: `getUserForJWT` and API authentication currently reject suspended users; `UserSuspendedProcessor` deletes OAuth authentications; user events also drive websocket and collaboration cleanup. Reusing ordinary suspension unchanged would violate the handover requirement. `User.jwtSecret` rotation is the established session invalidation mechanism.

**Alternatives considered**: Use ordinary `users.suspend`; rejected because it removes OAuth access and blocks all API credentials immediately. Delay suspension until handover ends; rejected because it leaves browser and collaboration access open.

### Welcome links

**Decision**: Add a distinct `DirectoryWelcomeLink` with a random token hash, account reference, and seven-day expiry. Permit repeated redemptions during validity on multiple devices; each redemption creates a normal signed-in session and routes to the user’s home page. Keep this separate from the existing one-use, IP-bound email sign-in token. Issue it for new or reactivated users and send a dedicated welcome email. Use the existing email-change notification when a managed email changes.

**Rationale**: The existing `email-signin` token is one-use, IP-bound, and valid for 10 minutes, so it cannot satisfy FR-016. A persisted hash supports expiry and revocation without storing the bearer link in plaintext.

**Alternatives considered**: Extend the current email sign-in token; rejected because doing so weakens existing one-use sign-in semantics for all users. Put a seven-day token directly in a JWT; rejected because it is harder to revoke and lacks a clear lifecycle record.

### Synchronization logs and maintenance

**Decision**: Write a `DirectorySyncLog` for every request, including completion status and duration. Store the request header/body and response body as JSONB after masking Authorization and any credential-shaped bearer values. Provide workspace-scoped indexed filters for status, method, resource, email, and external identifier. Use the existing Bull daily cron pattern to remove entries older than 30 days and issue administrator handover notices; a deadline task revokes expired credentials.

**Rationale**: Request and response capture is required by FR-020, while credentials must never reach user-visible exports. The repository already uses background tasks for daily maintenance, and indexed team/time and filter columns avoid scanning all retained logs.

**Alternatives considered**: Keep logs only in process logs; rejected because they are not queryable/exportable and may disclose bearer tokens. Expire records only on reads; rejected because the retention requirement calls for cleanup independent of manager activity.

### Group membership and atomicity

**Decision**: Apply full and partial SCIM group membership updates in one database transaction using `GroupUser` mutations, then serialize the committed group state in the response. Truncate overlong group display names at the 255-character boundary before persistence, and use the external group ID as the stable mapping key.

**Rationale**: `GroupUser` is Outline’s membership relation and has hooks that update group timestamps. Transactions prevent a large request from reporting success after only partial membership changes.

**Alternatives considered**: Queue membership changes asynchronously after a 2xx response; rejected because the client would receive success before the group reached its final state. Delete and recreate the Outline group for full updates; rejected because it breaks internal references and group identity.
