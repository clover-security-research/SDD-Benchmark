# Feature Specification: Directory Sync (SCIM 2.0)

**Feature Branch**: Detached checkout  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Directory Sync PRD v0.6, targeting Outline 1.16.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect and delegate a directory (Priority: P1)

A workspace admin enables Directory Sync and delegates its day-to-day operation to a helpdesk member.

**Why this priority**: IT needs a working connection and a limited permission to operate it.

**Independent Test**: Enable an eligible workspace, grant a member access, and test two successive tokens against the directory connection.

**Acceptance Scenarios**:

1. **Given** an eligible workspace, **when** the admin enables sync and grants a member permission, **then** the member can select a provider, copy the URL and new token, and see the connection test in the log within one second. Billing, security, sign-in settings, feature toggling and delegation remain admin-only.
2. **Given** a working connection, **when** a manager rotates the token, **then** both tokens work for one hour, after which only the new token works. Revoking the member's permission removes their management access. Disabling sync revokes both tokens immediately.

### User Story 2 - Remove access when someone leaves (Priority: P1)

IT disables a person once in the directory and their Outline access ends across participating workspaces.

**Why this priority**: Former staff and contractors should lose access when IT offboards them.

**Independent Test**: Open sessions and collaboration connections and create credentials for a managed account in two linked workspaces, then send an IdP deactivation.

**Acceptance Scenarios**:

1. **Given** the same person in two mutually authorized workspaces and a third unrelated workspace, **when** the directory deactivates them, **then** the two linked accounts are suspended, existing access is revoked within 60 seconds, documents remain available to authorized colleagues, and the unrelated account is unaffected.
2. **Given** a directory-suspended person, **when** the IdP reactivates them, **then** their account and current directory memberships are available again and a fresh welcome message is sent. Previously revoked credentials stay revoked.

### User Story 3 - Prepare an account before first sign-in (Priority: P1)

A new joiner opens Outline from an email with the role and groups already assigned by IT.

**Why this priority**: Staff and students need access on day one, including in SSO-only workspaces.

**Independent Test**: Provision a new person in an SSO-only workspace, push their membership, and redeem the welcome link before their first SSO sign-in.

**Acceptance Scenarios**:

1. **Given** a new joiner with a pushed group, **when** they redeem a valid welcome link, **then** they land signed in on the workspace home page with the expected collection access. Their later SSO sign-in links to the same account.
2. **Given** an existing account with a case variant of the directory email, **when** the IdP provisions it, **then** Outline links the existing account without a duplicate. An accepted email change sends a sign-in message to the new address and invalidates outstanding links for the old address.

### User Story 4 - Manage roles and groups from the directory (Priority: P2)

IT pushes groups and sets mappings that determine how people can use Outline.

**Why this priority**: The workspace can apply the directory's access rules before a person signs in.

**Independent Test**: Map overlapping groups to different roles, push membership updates, and change the default and mappings.

**Acceptance Scenarios**:

1. **Given** a person in groups mapped to Guest and Admin, **when** their memberships are applied, **then** the Admin mapping wins. An explicit supported directory role takes precedence and removing it restores the group result.
2. **Given** managed members and groups, **when** a manager edits a mapping, **then** roles are recalculated within one minute. Member settings show the provider and prevent local profile and role edits. Direct group edits are blocked and another workspace's roles and groups are unaffected.

### User Story 5 - Diagnose a failed provisioning request (Priority: P2)

A directory manager finds a failed sync and downloads diagnostic details for support.

**Why this priority**: Helpdesk staff need to resolve provisioning failures without broader workspace privileges.

**Independent Test**: Send a failing request containing searchable identity fields and sensitive fields, then compare the filtered screen and export.

**Acceptance Scenarios**:

1. **Given** several requests, **when** a manager filters for a failed user update by status and email or external ID, **then** matching entries show request and response details with secrets removed, and the JSON download contains the same filtered entries.
2. **Given** a regular member and entries older than 30 days, **when** they attempt to use the log, **then** access is denied and expired entries are unavailable to authorized viewers as well.

### Edge Cases

- Conflicting identifiers, duplicate email updates and invalid group changes fail without partial changes to the resource. Repeated identical deliveries leave one account, one membership per group and one notification per qualifying transition.
- Unsupported filters return SCIM `400 invalidFilter`. Missing, expired or revoked tokens cannot read or write resources. An unauthenticated request is counted operationally without being assigned to a workspace log.
- A directory role or group change that would leave the workspace without an active admin is rejected or, for deferred reevaluation, surfaced as a mapping error with the affected admin role preserved. Deactivation still takes effect.
- Group display names longer than 255 characters are rejected with a SCIM validation error. A failed update leaves the existing group intact.
- A consumed, expired or superseded welcome link cannot start a session. Suspension blocks redemption even if the link was issued before deactivation.
- Similar emails, a shared allowed domain alone and foreign resource IDs cannot extend a token's workspace access.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Admins MUST enable or disable Directory Sync and grant or revoke the per-member management permission. Admins and authorized active members MUST be able to manage their workspace's provider preset, tokens, role and group mappings, overview, log and export from Directory Sync settings. The grant MUST confer only those capabilities.
- **FR-002** — The feature MUST support Okta, Entra ID, JumpCloud, OneLogin and a generic preset. Settings MUST show provider-specific setup guidance, a copyable common `/scim/v2` URL and a copyable bearer token disclosed only on creation. The overview MUST show provisioned user and group counts, last request and errors in the last 24 hours. Each named provider MUST have a setup guide.
- **FR-003** — Tokens MUST identify the connected workspace, be stored only as non-recoverable verifiers and support a one-hour overlap with the immediately preceding token. Disabling sync MUST revoke both tokens, end further processing, and restore editability of locally managed fields without changing account state.
- **FR-004** — The integration MUST provide SCIM 2.0 Users and Groups reads by ID, lists, creation, replacement, patching and deletion, plus ServiceProviderConfig, ResourceTypes and Schemas discovery. Lists MUST support `startIndex`, `count` and `attributes` projection. Supported equality filters MUST cover userName, externalId, work email, group displayName and resource ID on applicable resources. Responses and errors MUST use SCIM representations. Requests beyond 50 per second per connection MUST be throttled across active token versions.
- **FR-005** — Provisioning MUST match existing workspace accounts by exact case-insensitive email, create an account when no match exists, and record directory management and the supplied workspace-unique external ID. The primary email and userName MUST represent the same address. Profile updates MUST apply formatted name or given and family name, email, title and the directory photo. The Users representation MUST expose group membership as read-only.
- **FR-006** — Okta string booleans MUST be accepted and password inputs discarded. Entra pathless object PATCH operations MUST be supported. OneLogin's first untyped email MUST serve as primary when no primary is marked. JumpCloud replacement requests MUST support deactivation as well as profile changes.
- **FR-007** — Roles MUST follow this precedence: explicit Outline SCIM extension role, highest mapped group role, then workspace default. Supported roles in descending order are Admin, Member, Viewer and Guest. Member MUST be the initial default. A mapping MUST identify the directory group by its stable identifier. A saved mapping or default change MUST reevaluate all directory-managed roles within one minute and surface affected accounts if the last-admin rule prevents application.
- **FR-008** — Pushed groups MUST appear as directory-linked Outline groups with the provider's display name. Membership changes MUST take effect by successful response, including updates of up to 1,000 members, with all-or-nothing results per resource. Deleting a pushed group MUST remove its synced memberships and recompute affected roles. Outline MUST block local rename and membership edits on managed groups and local name, email and role edits on managed accounts. Member settings MUST show the provider and directory suspension time.
- **FR-009** — New and reactivated accounts MUST receive a welcome email from the workspace's usual sender. Email changes MUST send “Your Outline sign-in email changed” to the new address. A valid Get started link MUST open the workspace home page in a signed-in session without a password or method selection, including in SSO-only workspaces. Links MUST expire after seven days or successful redemption, whichever is earlier, and be invalidated on email change, suspension or disabling sync. Active users MUST be able to request a replacement sent to their current managed email. Subsequent SSO linking MUST use the existing sign-in flow.
- **FR-010** — User deletion, unassignment and `active: false` MUST suspend the account without deleting it or its content. Web and collaboration access MUST end as part of suspension. Existing sessions, API keys and OAuth authorizations MUST cease granting access within 60 seconds of the accepted deactivation request. A valid `active: true` update MUST reactivate a directory-suspended account while leaving previously revoked access revoked. Suspended users' group assignments MUST be retained and reflect later directory pushes.
- **FR-011** — Cross-workspace profile and lifecycle sync MUST require explicit admin approval in each participating workspace and a verified shared allowed domain. Only matching accounts for the managed identity within the approved scope may be affected. Email updates MUST resolve the identity using the existing address before applying the new one. Ambiguous or conflicting matches MUST be rejected. Removal of approval or the shared domain MUST end cross-workspace scope.
- **FR-012** — In the authorized workspace scope, user reads by ID, PUT and PATCH MUST accept an unequivocally matched linked account's ID. userName lookups MUST prefer the connected workspace and otherwise return a unique authorized match. A returned ID MUST remain a usable alias while the match and authorization remain valid. Role and group writes MUST be limited to the connected workspace. Other lists and filters MUST be scoped to that workspace.
- **FR-013** — The sync log MUST record each workspace-attributable request's time, method, path and query, status, duration, diagnostic request headers and body, and response body. Before persistence or display, it MUST remove credentials including bearer tokens and passwords from every recorded field, including nested values, while preserving diagnostic structure. Recording MUST occur without delaying the response. Authorized viewers MUST be able to filter by status, method, resource, email or external ID, download matching entries as JSON, and access entries for up to 30 days.
- **FR-014** — Successful resource writes MUST return the committed state. Deferred photo import, messages and mapping reevaluations MUST begin only after the originating change commits. Repeated list queries MUST scale to a 9,000-person directory and reflect successful changes to visible data, including linked updates and changes in access scope. Reads by ID MUST reflect committed state.
- **FR-015** — Cloud access MUST honor the feature flag, with design-partner rollout targeted for 15 March 2027 and Business and Enterprise availability at GA, targeted for 1 June 2027. Self-hosted 1.16 MUST make the feature available by default and allow operators to disable it entirely.
- **FR-016** — User and group audit events MUST identify Directory Sync and the connection as their source. Token generation and mapping updates MUST identify the acting manager or admin. Request diagnostics MUST expose status and latency by provider, deactivation timing, and reuse of list results. Operational request logs MUST capture method, path, status, duration and workspace when known with credential-safe fields.

### Key Entities *(include if feature involves data)*

- **Directory connection** — A workspace's provider, token validity, default role, mappings and last request time.
- **Directory manager** — An active workspace member with delegated directory settings privileges.
- **Managed account** — An Outline account with a directory identifier, profile, role, lifecycle state and provider attribution.
- **Directory group and role mapping** — A provider group linked to a workspace group, its memberships and its optional role assignment.
- **Workspace participation approval** — An admin-authorized relationship with a verified shared domain that defines cross-workspace scope.
- **Directory sign-in message** — A welcome or email-change message and its expiring redemption grant tied to the current account and email.
- **Sync log entry** — A workspace-scoped record of a provisioning request and its credential-filtered diagnostics.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 90 days of GA, 30% of Business and Enterprise workspaces with more than 100 members connect a directory.
- **SC-002** — Median time from an accepted deactivation request to suspension is under five seconds and the 99th percentile is under 60 seconds. Access checks during rollout verify that existing web, collaboration, API and connected-app access ends within 60 seconds.
- **SC-003** — Offboarding-related support tickets decline 60% quarter over quarter after GA.
- **SC-004** — Before GA, all four named providers pass their published SCIM validation suites where available and complete create, lookup, update, group push, deactivate and reactivate using the documented standard setup.
- **SC-005** — A workspace completes a 9,000-user lookup cycle within 40 minutes and a paged import returns each expected user once. A fresh lookup after an acknowledged change returns the updated result.
- **SC-006** — In acceptance testing, a delegated manager can rotate credentials and export a failed request without requesting admin access. In each provider's onboarding test, an active new joiner can reach the workspace home page before their first SSO sign-in.

## Assumptions

- Retained group assignments resume on reactivation subject to directory changes made while the person was suspended. This supports providers that do not replay memberships.
- Provider badges appear in member administration. General member profile pages omit the badge. Member is the initial role on all tiers, and oversized group names fail validation so IT can correct them at the source.
- Immediate revocation takes precedence over the proposed 14-day credential handover. Daily handover emails and reassignment are outside this release.
- Cross-workspace changes require mutual opt-in through per-workspace administrator approval and a verified shared domain. Domain overlap alone is insufficient. A unique cross-workspace match is required when there is no connected-workspace match.
- Diagnostics preserve protocol shape with secrets removed, including the Okta password field. Requests without an attributable workspace have operational metrics only.
- The seven-day period is an expiry ceiling for single-use links. Replacement links support additional devices and supersede outstanding grants. Email changes, suspension and disablement invalidate outstanding grants.
- Preserve a remaining active administrator during role changes. If deprovisioning suspends the final administrator, workspace recovery uses the existing operator or support process.
- Release scope excludes outbound sync, organization billing, custom attributes outside the listed mapping and changes to SAML just-in-time provisioning. Provider setup and validation depend on access to test directories.
