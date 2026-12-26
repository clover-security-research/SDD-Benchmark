# Feature Specification: Directory Sync (SCIM 2.0 provisioning)

**Feature Branch**: Detached checkout, feature directory `001-directory-sync`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Directory Sync PRD v0.6, December 8, 2026, targeting Outline 1.16.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate setup to IT (Priority: P1)

An admin enables provisioning and gives a helpdesk member responsibility for connecting the identity provider (IdP).

**Why this priority**: Every directory operation depends on a working connection with clear ownership.

**Independent Test**: Use an eligible workspace, an admin and a member to connect a provider, rotate its token and remove delegation.

**Acceptance Scenarios**:

1. **Given** an enabled workspace, **when** the admin grants management from Members, **then** the member can configure Directory sync and test the connection without gaining access to billing, security or authentication settings.
2. **Given** a successful connection test, **when** IT rotates the token, **then** both tokens work for one hour and only the replacement works afterward.
3. **Given** an open settings page, **when** delegation is revoked, **then** subsequent management actions and downloads are denied. Disabling sync also stops provisioning with either token and releases managed fields for editing.

### User Story 2 - Prepare a joiner before first sign-in (Priority: P1)

IT assigns a person to Outline so they can start work without waiting for their first single sign-on (SSO).

**Why this priority**: Assignment should produce one usable account with the right access.

**Independent Test**: Assign a new hire and an existing SSO user in an SSO-only workspace and inspect their accounts and messages.

**Acceptance Scenarios**:

1. **Given** a new hire with no SSO link, **when** they use Get started on two devices during the first seven days, **then** each opens their signed-in home with assigned collections available. First SSO sign-in links the same account.
2. **Given** a local email differing only in case, **when** assignment arrives, **then** the existing account retains its identity and documents and displays the provider badge.
3. **Given** a managed account, **when** IT changes its email, **then** the new address takes effect immediately and receives the sign-in email change message. The previous link no longer works.

### User Story 3 - Offboard and restore a person (Priority: P1)

IT disables one assignment across company workspaces while admins transfer integrations.

**Why this priority**: A missed workspace leaves former staff with access to company documents.

**Independent Test**: Seed three linked workspaces and an unrelated workspace, open live sessions and suspend a matching person once.

**Acceptance Scenarios**:

1. **Given** matching accounts, **when** IT deactivates the person, **then** all linked sessions and live editing connections end, Members shows the provider and suspension time, documents remain and the unrelated account is unchanged.
2. **Given** two eligible integrations, **when** an admin reassigns one during handover, **then** only the transferred integration continues after day 14.
3. **Given** a directory suspension, **when** IT reactivates the person, **then** matching managed accounts regain access using current memberships and receive fresh welcome messages.

### User Story 4 - Manage access through groups (Priority: P1)

IT pushes groups and assigns roles so movers gain and lose permissions without signing in.

**Why this priority**: Stale group access and administrative rights undermine offboarding.

**Independent Test**: Push two mapped groups to a connected workspace and vary membership and explicit roles.

**Acceptance Scenarios**:

1. **Given** Guest and Admin mappings, **when** a person joins both, **then** Admin wins unless an explicit role overrides it. Removing the Admin membership immediately leaves Guest when no override exists.
2. **Given** a changed mapping, **when** one minute passes, **then** every managed account reflects the new rules and other workspaces retain their own roles.
3. **Given** a pushed group, **when** a local editor attempts a rename or membership change, **then** the group remains unchanged.

### User Story 5 - Diagnose a failed update (Priority: P2)

A directory manager locates a failed provisioning exchange and shares its details with support.

**Why this priority**: Helpdesk staff need evidence to resolve failures independently.

**Independent Test**: Submit successful and failing updates for different people and compare filtered log details with the download.

**Acceptance Scenarios**:

1. **Given** a rejected update, **when** IT filters by error class and email, **then** the matching exchange shows the failed field and provider response with credentials concealed.
2. **Given** combined filters, **when** IT downloads JSON, **then** every matching entry across pages appears in the displayed shape and no unrelated entry appears.

### Edge Cases

- Simultaneous assignments of the same email yield one account and one creation message. Conflicting external identities or email changes fail without merging accounts.
- An invalid member in a 1,000-person change rejects the entire change. Replaying an addition or removal leaves membership unchanged after the first success.
- Repeated suspension never restarts handover. Expired links and links issued before suspension remain unusable after reactivation.
- Identical searches in unrelated workspaces never share results. A write must be visible on the next affected lookup, including group-derived user information.
- A single-workspace installation performs all lifecycle operations locally. A shared domain through an intermediary alone establishes no relationship.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Cloud availability MUST follow the directorySync rollout for Halvorsen, Arcadia and Pinecrest from March 15, 2027 and all Business and Enterprise workspaces at GA on June 1, 2027. Self-hosted 1.16 MUST require no setup flag and hide and disable the feature when `SCIM_ENABLED=false`.
- **FR-002** Only admins MUST be able to toggle sync in Settings → Authentication or grant and revoke Allow managing directory sync per member in Settings → Members. Admins and delegated managers alone may operate their workspace’s connection, mappings, overview and logs. Delegation preserves the member’s other permissions.
- **FR-003** Settings → Directory sync MUST offer one connection per workspace, provider-specific guidance and badges for Okta, Microsoft Entra ID, JumpCloud and OneLogin, plus Other. Each named provider MUST have a setup guide and preset. Overview MUST show provisioned people, group count, last request and errors over the previous 24 hours.
- **FR-004** Generation MUST show a new secret once with separate copy actions for it and `https://<outline host>/scim/v2`. Tokens MUST use `ol_scim_` followed by 40 random characters and remain unrecoverable from stored connection records. Only the current bearer token and its immediate predecessor for one hour after rotation authorize provisioning. Reject missing, expired or invalid credentials before revealing workspace data.
- **FR-005** Disabling MUST revoke both credentials immediately, stop pending directory changes, retain current account states and release local editing. Re-enabling requires fresh credentials.
- **FR-006** Providers MUST be able to discover ServiceProviderConfig, ResourceTypes and Schemas and read individual, list, create, replace, partially update and delete Users and Groups under SCIM 2.0 (RFC 7643/7644). Return SCIM-formatted errors and final committed resource state where a response body applies. Each write succeeds or fails as a whole, including membership changes of up to 1,000 people.
- **FR-007** Lists MUST support one-based startIndex, count, attributes and equality filters on id, externalId, userName, work email (`emails[type eq "work"].value`) and group displayName where applicable. Unsupported filters return 400 invalidFilter. Enforce 50 requests per second per token, returning 429 for excess requests.
- **FR-008** Accept Okta string booleans and ignore passwords on creation or replacement, Entra pathless object-valued updates, OneLogin untyped email lists using the first address as primary, and JumpCloud full replacements including deactivation.
- **FR-009** Creation MUST first match exact case-insensitive email within the connected workspace, link or create one account, mark it managed and retain the supplied externalId, unique within that workspace. Require userName and primary email to agree. Reject conflicts without partial changes.
- **FR-010** Sync MUST apply formatted name or combined given and family names, profile title, photo of type photo through the usual avatar import, email and active status. Show title on the profile and derive read-only groups from actual memberships. Members MUST show managed name, email and role as read-only with “Managed by <IdP>”. Local changes and sign-in sync cannot overwrite directory-owned values.
- **FR-011** Resolve roles using the role in `urn:ietf:params:scim:schemas:extension:outline:2.0:User` first, then highest mapped membership (admin, member, viewer, guest in descending order), then default. Reject other roles. Settings → Directory sync → Roles MUST allow managers and admins to edit default and external group mappings and apply changes to all managed people within one minute.
- **FR-012** Pushed groups MUST retain a stable external link and mirror directory names and memberships immediately, including role recalculation. Prohibit local renaming and membership edits. Directory deletion removes the linked group and its grants without deleting people or documents.
- **FR-013** After successful creation or reactivation, send a welcome message from the usual workspace sender. An email change takes effect immediately and sends “Your Outline sign-in email changed” to the new address. Both messages MUST provide a reusable seven-day Get started link directly to signed-in home, including SSO-only workspaces. Require an active account and unchanged recipient identity on every use. Preserve existing SSO linking.
- **FR-014** Deletion, unassignment and inactive status MUST suspend without deleting accounts or content, show “Suspended by <IdP>” and time, and immediately terminate web and collaboration access. Active status restores directory-suspended managed accounts. No failed change may trigger a message or avatar import.
- **FR-015** Existing API keys and OAuth authorizations MUST continue for up to 14 days after directory suspension, subject to earlier revocation. Email admins daily with outstanding items and a Reassign action. Transfer to an eligible active owner without expanding permissions. At expiry reject every untransferred credential.
- **FR-016** For profile changes and suspension or reactivation, match accounts by exact case-insensitive pre-change email across the connected workspace and those directly sharing an allowed domain. Apply name, email, title, photo and lifecycle changes together. Never propagate role, group or external identifier assignments.
- **FR-017** Individual user reads, replacements and partial updates MUST accept an account ID from that company scope. A userName equality search returns the local match first, otherwise the first related match. Other lists and group operations remain local. Out-of-scope identifiers reveal no account information.
- **FR-018** Record every attributable request after responding, including time, method, path, query, status, duration, received headers and body and returned body. Preserve unexpected fields and original values except secrets. Conceal credentials, cookies, passwords and sign-in links before retention and export. Keep entries accessible for 30 days and purge expired entries nightly.
- **FR-019** Log MUST show connection tests within one second and combine status or status class, method, resource and request-wide email or externalId filters. Download MUST export the same filtered details as JSON.
- **FR-020** Audit user creation, updates, suspension, activation and group changes as Directory sync with SCIM source and connection identity. Attribute token generation and mapping edits to the acting person. Record method, path, status, duration and available workspace identity per request, including unattributed failures outside customer logs. Measure volume by provider and status, median and 99th percentile latency, cache hit rate and time to suspension.

### Key Entities *(include if feature involves data)*

- **Directory connection** — One workspace’s provider, credential validity periods, creator, role rules and last activity.
- **Managed person** — A workspace account with directory identity, profile, lifecycle status and effective role. Management permission is a separate per-person grant.
- **Directory group** — A provider-linked workspace group whose membership determines grants and can determine roles.
- **Handover item** — An existing integration credential or authorization with an owner, deadline and transfer status.
- **Sync log entry** — A time-limited record of one exchange belonging to a connection.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Within 90 days of GA, at least 30% of Business and Enterprise workspaces with more than 100 members have connected a directory.
- **SC-002** From receipt of deactivation to suspension across affected accounts, median time is under five seconds and the 99th percentile is under 60 seconds. All personal interactive access ends within 60 seconds.
- **SC-003** Offboarding support tickets fall at least 60% in the first full quarter after GA compared with the preceding quarter.
- **SC-004** All four named providers pass their published provisioning validations before GA using standard presets without custom configuration, including Okta Runscope and Entra SCIM validation.
- **SC-005** A 9,000-person directory completes each 40-minute lookup cycle and a 100-person-per-page import without missing or duplicating people, including bursts of 25 requests per second.
- **SC-006** In acceptance trials a delegated manager can connect, rotate, map roles and export a failed exchange without admin intervention after delegation. A new hire can reach assigned content on two devices before SSO linking.

## Assumptions

- Preserve memberships during suspension, honor removals received while suspended and restore only current grants. This supports providers that do not resend memberships.
- Show management badges in Members only. Ordinary profile viewers see the title without provider details. Reject names over 255 characters with a validation error to prevent ambiguous group names. Default to Member on every plan, including Enterprise.
- The specific 14-day integration rule qualifies the broader 60-second goal. Existing personal keys may still be usable by their holders during handover. Admins can revoke them immediately. Independent administrative suspensions remain in force.
- Credential confidentiality takes precedence over verbatim diagnostics. Preserve nonsecret details for support. Rotating a connection token is necessary when a former manager may retain a copy.
- The PRD treats direct shared allowed domains as company boundaries. This depends on domain ownership being trustworthy across workspaces. For multiple remote matches use ascending workspace ID as a stable tie-breaker. Reject conflicting cross-workspace updates atomically.
- Delegating token and role control entrusts managers with the ability to provision admins. Delegation itself grants no other settings access.
- Delivery depends on existing workspace roles, allowed domains, SSO identity linking, email delivery and provider provisioning support. Scope excludes outbound sync, custom attributes, changes to SAML just-in-time provisioning, new general sign-in methods, content deletion and billing organizations.
