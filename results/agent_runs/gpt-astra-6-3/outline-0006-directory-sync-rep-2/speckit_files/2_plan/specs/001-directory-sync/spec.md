# Feature Specification: Directory Sync

**Feature Branch**: Detached checkout, feature identifier `001-directory-sync`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Directory Sync PRD v0.6, 8 December 2026, targeting Outline 1.16

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a directory and delegate operations (Priority: P1)

An admin enables sync and lets a helpdesk member manage the connection without granting general administration rights.

**Why this priority**: Every provisioning flow depends on a working connection with clear ownership.

**Independent Test**: Use an eligible workspace and an ordinary member to connect a test directory, rotate the token and revoke delegation.

**Acceptance Scenarios**:

1. **Given** sync is enabled and the member has permission, **when** they select Entra ID and generate a token, **then** they can copy the address and one-time token display separately and see the connection test in the log within one second.
2. **Given** a manager, **when** they try to change billing, security, sign-in providers, delegation or enablement, **then** access is denied. **When** the admin removes delegation, **then** subsequent management and export attempts also fail.
3. **Given** rotation, **when** the old token is used after 59 minutes, **then** it works. **When** an hour has elapsed or sync is disabled, **then** it fails.

### User Story 2 - Start work on day one (Priority: P1)

A new hire gets a prepared account and can enter Outline before linking their single sign-on (SSO) identity.

**Why this priority**: Assignment must deliver access before the first sign-in.

**Independent Test**: Assign a new hire and an existing member through OneLogin in an SSO-only workspace.

**Acceptance Scenarios**:

1. **Given** a new assignment and pushed memberships, **when** the person selects Get started on two devices within seven days, **then** each opens their home signed in with the expected collections. The link fails at seven days.
2. **Given** an existing mixed-case email match, **when** assigned and later signed in through SSO, **then** one managed account retains its documents and linked identity.
3. **Given** a managed person, **when** their address changes, **then** the new address takes effect immediately and receives “Your Outline sign-in email changed”. Earlier links fail.

### User Story 3 - Offboard and reinstate across workspaces (Priority: P1)

IT disables one person once. Admins can transfer integrations without keeping interactive access open.

**Why this priority**: Former workers otherwise retain access indefinitely.

**Independent Test**: Use three linked workspaces, an unrelated workspace, active sessions, a publishing key and a connected app.

**Acceptance Scenarios**:

1. **Given** matching accounts, **when** Okta deactivates one, **then** all linked sessions and live editing connections close within 60 seconds, documents remain and the unrelated account is unchanged.
2. **Given** two integrations in handover, **when** an admin transfers one from the daily reminder, **then** only the transferred integration continues at day 14.
3. **Given** a suspended person, **when** reactivated, **then** they receive a fresh welcome and regain only current memberships. Repeating activation sends no duplicate.

### User Story 4 - Keep access aligned with assignments (Priority: P1)

IT manages groups and roles centrally while each workspace decides what a group grants.

**Why this priority**: A move between teams must remove obsolete privileges.

**Independent Test**: Push two mapped groups, change membership and edit the mapping in one workspace.

**Acceptance Scenarios**:

1. **Given** Guest and Admin mappings, **when** both apply, **then** Admin wins unless an explicit role overrides it. Removing both mappings restores the default within one minute for people without overrides.
2. **Given** a pushed group, **when** a member is removed, **then** group access ends immediately in that workspace alone. Local edits to managed membership and roles fail.

### User Story 5 - Diagnose provisioning failures (Priority: P2)

Helpdesk staff isolate a failed change and download evidence for support.

**Why this priority**: Troubleshooting reduces dependence on admins and server operators.

**Independent Test**: Mix successful and failed requests across two workspaces and compare screen and export.

**Acceptance Scenarios**:

1. **Given** mixed traffic, **when** a manager combines error class, method, resource and email filters, **then** the download contains exactly the displayed matching records across all pages, without credentials or foreign records.
2. **Given** a failed update, **when** searched by external ID before expiry, **then** its request and response are inspectable. At 30 days it disappears from search and export.

### Edge Cases

- A conflicting external ID or destination email rejects the entire change without merging people or sending mail.
- A membership update with one invalid reference among 1,000 changes leaves the entire group unchanged.
- Identical list searches in different workspaces return independent results. A successful change is visible on the next lookup.
- A second rotation immediately invalidates the oldest token. Disabling sync during overlap revokes both tokens.
- A domain shared only through an intermediate workspace grants no reach into a third workspace.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and control

- **FR-001** Enable the cloud pilot for Halvorsen, Arcadia and Pinecrest on 15 March 2027 and all Business and Enterprise workspaces at GA on 1 June 2027. Hide controls and deny provisioning elsewhere. Self-hosted 1.16 requires no setup unless explicitly disabled with `SCIM_ENABLED=false`, which hides and disables the feature.
- **FR-002** Only admins may toggle sync in Settings → Authentication or grant and revoke “Allow managing directory sync” per member in Settings → Members. Enforce permissions on every action. Delegation leaves the underlying role unchanged.
- **FR-003** Admins and delegated managers may manage their workspace’s single connection, mappings and logs in Settings → Directory sync. Provide presets, provider-specific help, badges and setup guides for Okta, Microsoft Entra ID, JumpCloud and OneLogin, plus a generic Other option.
- **FR-004** Show provisioned people and group counts, last request time and error count over the preceding 24 hours on Overview. Show the shared address `https://<outline host>/scim/v2` and a separately copyable secret only at generation or rotation. Tokens start with `ol_scim_` followed by 40 random characters and cannot be recovered from stored records.
- **FR-005** Accept only the enabled connection’s current bearer token and its immediate predecessor for one hour after rotation. Reject missing, invalid and expired credentials without revealing workspace data. Limit each token to 50 requests per second and return a retryable rate-limit error above that threshold.
- **FR-006** Turning sync off immediately stops processing, revokes all connection tokens and restores local editing while retaining account state, roles, groups and content. Re-enabling requires a new token.

#### Directory exchange

- **FR-007** Support SCIM 2.0 (RFC 7643 and 7644) discovery of service capabilities, resource types and schemas. For Users and Groups support individual retrieval, listing, creation, full replacement, partial update and deletion with standard SCIM errors and response formats.
- **FR-008** Support attribute selection, one-based start position, count and total results. Accept equality filters on id and externalId, userName and work email value for people, and displayName for groups. Return 400 invalidFilter for unsupported filters.
- **FR-009** Accept Okta string booleans and ignore incoming passwords on creation or replacement. Accept Entra pathless changes with object values, OneLogin untyped emails using the first as primary, and JumpCloud full replacements including deactivation.
- **FR-010** Apply each resource change in full or reject it without side effects. Return the resulting state where the standard calls for a body. Support 1,000 membership changes together. Send mail, import photos and initiate mapping reviews only after successful changes. Repeated equivalent updates must not duplicate people, memberships or messages.
- **FR-011** Scope lists and repeated results to the authorized workspace and selected fields, filters and page. Reuse list results for at most ten minutes and discard affected results immediately on changes across all affected workspaces. Individual reads always reflect current state.

#### People and access

- **FR-012** On creation match by exact case-insensitive email within the connected workspace before creating a person. Mark the account managed and associate its optional externalId, unique within that workspace. Require userName and primary email to agree. Reject conflicting identity claims.
- **FR-013** Use formatted name or combine given and family names. Show title on the profile and import the photo designated “photo” under existing SSO avatar rules. Expose group memberships as read-only on people. Preserve existing first-SSO identity linking.
- **FR-014** In Members show “Managed by <provider>” with name, email and role read-only. Prevent local changes to directory-owned profile fields and roles, including through alternate editing paths.
- **FR-015** In Roles allow admins and managers to set the default and map external group identifiers to roles. Apply the Outline User extension role first, otherwise the highest mapped role (Admin, Member, Viewer, Guest in descending order), otherwise the default. Reject other roles. Recalculate on membership or override changes immediately and for all managed people within one minute of saving configuration.
- **FR-016** Link pushed groups to their directory identity, mirror display names and apply additions and removals immediately. Block local renames and membership edits, including conflicting sign-in sync changes. Deleting a pushed group removes its grants and mappings without deleting people or unrelated local groups.
- **FR-017** Send a welcome from the usual workspace sender on creation or reactivation. On address change update immediately and send the same message headed “Your Outline sign-in email changed” to the new address. Get started must sign the recipient directly into that workspace’s home even with email sign-in disabled, repeatedly for seven days. Reject expired links and links invalidated by suspension or address change.
- **FR-018** Deletion, unassignment and inactive status suspend without deleting people or content. Show “Suspended by <provider>” and time in Members. End all web and live collaboration sessions immediately and prevent new sign-ins. Explicit active status reinstates a directory-suspended person.
- **FR-019** Existing API keys and connected app authorizations continue with their existing permissions for 14 days from suspension unless revoked earlier. Email admins daily with the outstanding list and Reassign action. Only admins may transfer to an active workspace member, bounded by the recipient’s permissions. Stop untransferred access at the deadline. Duplicate suspension cannot extend it.
- **FR-020** Identify company workspaces by at least one allowed domain shared directly with the connected workspace. Match existing accounts by exact case-insensitive pre-change email. Propagate suspension, reactivation, name, email, title and photo across those matches only. Never create sibling accounts or propagate roles, group changes or delegation.
- **FR-021** Accept a company account ID for individual person reads, replacements and partial changes. Search userName in the connected workspace first, then return the first matching company account. Reject unrelated IDs as absent. Apply local role changes only to a connected-workspace match.

#### Troubleshooting and accountability

- **FR-022** Record each attributable request including failures with time, method, path, query, status, duration, original headers, request body and response body. Preserve unexpected fields and value shapes except secrets. Exclude passwords, authorization values, cookies and other credentials before retention, display or export. Keep unattributable failures in operational counts only. Logging failure must not reverse provisioning.
- **FR-023** Let admins and managers inspect their workspace’s log and combine status or status class, method, resource and email or externalId anywhere in the request. Download all matching entries as JSON with the same fields and masking. Retain for 30 days and purge expired records nightly.
- **FR-024** Attribute people and group changes to Directory sync with source and connection identity. Attribute token generation and mapping edits to the acting person. Give operators request counts by provider and status, median and 99th percentile latency, list reuse rate and suspension delay. Record method, path, status, duration and workspace when known for each operational request.

### Key Entities *(include if feature involves data)*

- **Directory connection** belongs to one workspace and tracks provider, creator, token validity, default role, mappings and latest contact.
- **Managed person** links a workspace account to a directory identity and carries profile, activity, suspension attribution and explicit role preference. Delegation is a separate per-member permission.
- **Pushed group** links a provider group to an Outline group, its memberships and any local role mapping.
- **Handover** associates a suspended owner’s integration with a deadline, transfer recipient and disposition.
- **Sync entry** associates one exchange and its diagnostic details with a connection, workspace and retention deadline.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Within 90 days of GA, at least 30% of Business and Enterprise workspaces with more than 100 members have completed a successful directory connection.
- **SC-002** Across valid deactivations, median time from receipt to suspension is under five seconds and the 99th percentile under 60 seconds. All affected interactive access ends within 60 seconds.
- **SC-003** Offboarding support tickets fall at least 60% in the first full quarter after GA versus the preceding quarter.
- **SC-004** All four providers pass their published provisioning checks before GA using standard setup alone, including Okta Runscope and the Entra SCIM validator.
- **SC-005** A 9,000-person directory completes each 40-minute verification cycle with bursts of 25 requests per second and a paged import of 100 people per page without missing or duplicating unchanged accounts.
- **SC-006** In partner acceptance tests, a delegated member completes setup, mapping and filtered failure export without admin intervention after delegation. A new hire reaches the correct collections on two devices without help or prior SSO linking.

## Assumptions

- Retain memberships through suspension because Entra may not resend them. Continue processing removals during suspension and restore only remaining grants. Independent manual suspensions require admin resolution.
- Show management badges in Members only. Ordinary profile viewers see title but no provider badge.
- Reject group names over 255 characters with a clear validation error to avoid collisions from truncation.
- Default to Member on every plan, including Enterprise, until explicitly changed.
- Detailed handover requirement FR-20 in the PRD takes precedence over G2 for existing integrations. Reactivation ends pending handover without reviving expired or revoked credentials. An active recipient may take ownership without gaining extra permissions.
- Diagnostic fidelity excludes secrets under repository confidentiality rules. Direct welcome links are a specific onboarding exception to normal sign-in selection. Linking an already active account alone sends no welcome.
- The PRD treats direct allowed-domain overlap as company authority. This assumes trusted domain administration and can include independently operated workspaces sharing a domain. Use stable workspace ID order for fallback matches. A single workspace needs no propagation.
- Delegation includes powerful indirect control over access through tokens and Admin mappings. Admins should see this scope when granting permission.
- Existing workspace roles, SSO identity linking, suspension, group permissions and email delivery are dependencies. Release 1.16 targets feature freeze on 7 May 2027. Outbound sync, content deletion, custom attributes, changes to SAML account creation and billing organizations are excluded.
