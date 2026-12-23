# Research: Directory Sync

## Decisions

### SCIM protocol surface

- **Decision**: Implement a constrained SCIM 2.0 service at `/scim/v2` with `ServiceProviderConfig`, `Schemas`, and `ResourceTypes` discovery, plus the standard `/Users` and `/Groups` collection and resource operations. Return SCIM schema URIs, server-generated Outline UUIDs as SCIM `id`, and SCIM error documents.
- **Rationale**: RFC 7644 defines HTTP operations, filtering, paging, PATCH, and error behavior; RFC 7643 defines core User, Group, and discovery schemas. A narrow supported contract matches the feature’s explicitly listed identity filters while avoiding arbitrary expression evaluation.
- **Alternatives considered**: Reuse Outline `/api/` RPC operations directly (not a SCIM wire contract); accept the full RFC filter grammar (unnecessary and increases parser risk); add a general-purpose SCIM package (no suitable dependency is present and provider-specific behavior still needs validation).
- **References**: [RFC 7644](https://www.rfc-editor.org/rfc/rfc7644/), [RFC 7643](https://www.rfc-editor.org/rfc/rfc7643/).

### Provider compatibility and atomic changes

- **Decision**: Support transactional POST, GET, list, PUT replacement, PATCH, and DELETE semantics for both resources. Treat DELETE of a user as deactivation, not content deletion. Accept the documented provider variations in the feature spec, including string booleans, missing email types, path-less PATCH operations, ignored password attributes, and PUT-style updates. A PATCH containing an invalid operation fails as a whole.
- **Rationale**: Okta and Microsoft Entra validation exercises use filtered reads and PATCH; Okta also documents PUT update behavior for some integrations and soft-deactivation. RFC 7644 requires an unsuccessful PATCH request to leave the resource unchanged. The feature explicitly includes JumpCloud and OneLogin variations that must be captured in contract tests.
- **Alternatives considered**: Treat PUT as unsupported (breaks supported clients); apply PATCH operations incrementally (can leave partially modified identity state); hard-delete users on DELETE (contradicts retention and content-preservation requirements).
- **References**: [RFC 7644 PATCH](https://www.rfc-editor.org/rfc/rfc7644/#section-3.5.2), [Okta SCIM 2.0 guide](https://developer.okta.com/docs/api/openapi/okta-scim/guides/scim-20), [Microsoft Entra SCIM implementation guidance](https://learn.microsoft.com/en-us/azure/active-directory/app-provisioning/use-scim-to-provision-users-and-groups).

### Filtering and pagination

- **Decision**: Parse only the exact filters in FR-003, return the SCIM `invalidFilter` error for unsupported or malformed expressions, implement 1-based `startIndex`/`count`, include `totalResults`, `startIndex`, and `itemsPerPage`, and sort results deterministically by SCIM `id` before slicing each page. Honor requested `attributes` and `excludedAttributes` against supported schema fields.
- **Rationale**: The four supported IdPs depend on filtered lookups to correlate previously provisioned users and groups. Stable ordering prevents duplicate or skipped entries across offset pages. Bounded pages and indexes support the 9,000-person target.
- **Alternatives considered**: Return all resources in one response (unbounded memory and payload); implement a permissive SQL-like filter translator (unsafe and exceeds the declared contract); use cursor paging (not required by launch IdPs or this specification).
- **References**: [RFC 7644 query operations](https://www.rfc-editor.org/rfc/rfc7644/#section-3.4.2), [Okta SCIM 2.0 guide](https://developer.okta.com/docs/api/openapi/okta-scim/guides/scim-20), [Microsoft Entra SCIM tutorial](https://learn.microsoft.com/en-us/azure/active-directory/app-provisioning/use-scim-to-provision-users-and-groups).

### Authentication and token rotation

- **Decision**: Use a random high-entropy bearer token with only a SHA-256 hash persisted, following the repository’s API-key hashing convention. Keep current and previous token hashes plus previous-token expiry on `DirectoryConnection`; show the new raw token once. Rotate in one transaction, and accept the predecessor only until its one-hour deadline. Require the token for all SCIM resources including discovery, and resolve its connection before any tenant-scoped lookup.
- **Rationale**: Tokens are workspace credentials and must not be recoverable from the database. Explicit predecessor state makes the overlap auditable and prevents token rotation from requiring a provisioning outage. The API-key model already provides a local hashing pattern.
- **Alternatives considered**: Store a reversible token (exposes the credential at rest); immediately invalidate on rotation (violates the one-hour overlap requirement); use a workspace-wide API key (does not isolate the SCIM surface or its lifecycle).
- **References**: Repository pattern in `server/models/ApiKey.ts` and `server/utils/crypto.ts`; token requirements in FR-002 and the rotation acceptance scenario.

### User matching, roles, and group ownership

- **Decision**: Resolve users in this order: connection-scoped `externalId`, SCIM `id` among accounts in the connected company workspaces, then case-insensitive email (connected workspace first, then eligible same-domain workspaces). Enforce username/primary-email equivalence. Use a transaction and a lock/unique constraints to avoid duplicate account creation. Persist the SCIM identity separately from `User`; persist directory-group provenance separately from `Group`; manage membership through existing `GroupUser` rows. Resolve role as explicit valid role, highest mapped group role, then default role.
- **Rationale**: Outline already has account lifecycle methods, `Group.externalId`, group membership models, and role enums, but external identity ownership and editability must be distinguishable from existing group integrations. Account creation is race-sensitive and must not create duplicates under retry or concurrent requests.
- **Alternatives considered**: Use email as the external identity (email can change); use group display name as identity (not unique or stable); overload an unrelated SSO mapping or group-integration record (mixes lifecycle and permission semantics).
- **References**: Repository patterns in `server/models/User.ts`, `server/models/Group.ts`, `server/models/GroupUser.ts`, `server/commands/groupsSyncer.ts`, and `server/commands/userProvisioner.ts`; role precedence and matching requirements FR-004, FR-005, FR-009, FR-017, and FR-018.

The explicit role is represented by SCIM User `roles[].value` and validated before any account write. The existing User model has `name`, `email`, and `avatarUrl` but no job-title field, so implementation adds a nullable `User.title` column and updates user presentation/member settings to show it. Avatar changes use the existing user-avatar update flow.

When an assigned person signs in through an existing SSO provider before that provider identity has been linked, use the existing `accountProvisioner` verified-email matching/linking path to attach the authentication to the already provisioned account rather than creating a second user. Directory email changes use Outline's existing email-change notification flow and send the notice to the new address.

### Suspension, collaboration invalidation, and related work

- **Decision**: Change account access through existing user update/context paths so the normal user event is emitted. Reuse `User.suspendedAt` for immediate interactive suspension and the existing collaboration authorization processor for websocket invalidation. Preserve account rows and content. Keep role recalculation, log pruning, daily handover notices, and the 14-day credential cutoff in idempotent Bull tasks; schedule transaction-dependent work after commit.
- **Rationale**: Existing model hooks handle remaining-admin checks, group-count/cache invalidation, and account lifecycle events. Direct database writes would bypass those safety and revocation flows. Queue tasks provide retryable and bounded work for retention and deadlines.
- **Alternatives considered**: Hard-delete suspended users (loses references/content); only reject future HTTP sign-ins (leaves active sessions and collaboration connections); run large mapping recalculations in the settings request (risks timeouts and lock duration).
- **References**: Repository patterns in `server/models/User.ts`, `server/queues/processors/CollaborationAuthorizationProcessor.ts`, `server/queues/tasks/base/CronTask.ts`, and `server/storage/transaction.ts`.

The handover exception must be enforced in both API-key and OAuth access-token authentication: suspended users cannot use interactive sessions, while existing API keys and OAuth authorizations remain accepted through the stored handover deadline and are rejected or revoked afterward unless reassigned. Preserve the model's existing last-active-admin invariant; an operation that would remove the workspace's final active admin must fail as a conflict without changing directory identity or user state.

### Admin permissions and plan access

- **Decision**: Add a dedicated directory-manager grant and policy action rather than elevating the member’s workspace role. Keep enable/disable and manager grants admin-only. Apply cloud entitlement and rollout checks before exposing or authorizing the feature; permit self-hosted use unless disabled by installation configuration.
- **Rationale**: CanCan policies and `Team.entitlements` are existing access controls. Directory managers need access to this configuration and logs without access to unrelated admin actions. Feature availability differs between cloud and self-hosted deployments.
- **Alternatives considered**: Make all directory managers workspace admins (too broad); gate only in the UI (not authorization); store permission as a general admin role (does not support narrow revocation).
- **References**: Repository patterns in `server/policies/team.ts`, `server/policies/utils.ts`, `server/models/Team.ts`, and `shared/utils/PlanHelper.ts`; FR-022, FR-023, and FR-028.

### Logging, retention, and workload sizing

- **Decision**: Persist one result record per completed SCIM request with method, path, status, duration, selected request/response details, searchable email/external ID fields, and sanitized JSON bodies. Remove Authorization headers and redact bearer tokens, password values, and other authentication secrets before persistence. Add indexes for connection/time, status, method/resource, normalized email, and external ID; prune entries older than 30 days with a scheduled task. Use bounded body/page sizes and measure 9,000-user and 25-request/second scenarios.
- **Rationale**: Diagnostics must be searchable and available quickly, while log records contain personal data and may contain credentials. Indexed queries and bounded pages keep a 30-day retention window practical under repeated full syncs.
- **Alternatives considered**: Log only server errors (insufficient support diagnostics); keep logs indefinitely (violates retention); send logs to a new external service (not needed for the requested feature and expands data exposure).
- **References**: [Microsoft Entra app gallery provisioning requirements](https://learn.microsoft.com/en-us/entra/identity/enterprise-apps/app-gallery-user-provisioning-requirements); FR-019 through FR-021 and SC-006.

### Welcome access and email changes

- **Decision**: Reuse Outline user creation/reactivation and email-change command flows for messages. Add a purpose-bound, hashed welcome-link record with a seven-day expiry and multi-use semantics; each successful use creates a regular Outline session, and suspended accounts remain blocked by the normal authorization check.
- **Rationale**: The stated welcome link must work across devices and must not be consumed by its first use. Keeping its purpose, expiry, and account association explicit avoids changing ordinary SSO or sign-in behavior.
- **Alternatives considered**: Single-use invite code (fails multi-device use); extend a general session token (conflates welcome access with long-lived sessions); change existing SSO flow (outside the feature scope).
- **References**: User welcome and email-change requirements FR-013 and FR-014; repository email and session flows in `server/emails/` and `server/models/User.ts`.

## Decisions Resolving Specification Assumptions

- Use `Member` as the default role across plans.
- Rank group-mapped roles `Admin > Member > Viewer > Guest`.
- Do not restore stale group membership on reactivation; accept the next directory group update as source of truth.
- Reject group display names over 255 characters.
- Keep `Managed by` badges and read-only managed fields in member settings only.
- Keep secondary workspace account matching scoped to shared allowed email domains and case-insensitive email; do not change unmatched accounts.
- Keep role and group changes scoped to the connected workspace.
- Keep API keys and OAuth app authorizations available during the 14-day handover period, then expire or revoke them unless reassigned.
- When Directory Sync is disabled, stop provisioning and unlock managed fields without modifying the current profile, role, membership, or suspension state.

## Repository Integration Notes

- Existing `User.suspendedAt` and `User.isSuspended` provide the account state; update through normal model/context operations so authorization and collaboration events run.
- Existing `Group` and `GroupUser` models provide local group display and membership. Add a provenance mapping rather than changing unrelated external-group sync behavior.
- Existing `ApiKey` uses a SHA-256 token hash and one-time displayed secret; apply the same storage pattern to SCIM credentials.
- Existing `Team.entitlements`, CanCan policies, settings routes, and Bull tasks provide the feature gates, permission boundary, management API structure, and scheduled work model.
- Keep migrations in `server/migrations/`, server tests collocated with implementation, and frontend UI under `app/scenes/Settings/`.
