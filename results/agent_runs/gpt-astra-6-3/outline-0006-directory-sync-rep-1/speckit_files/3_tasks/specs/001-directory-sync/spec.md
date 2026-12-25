# Feature Specification: Directory Sync (SCIM 2.0 provisioning)

**Feature Branch**: Detached checkout, feature identifier `001-directory-sync`  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Directory Sync PRD v0.6, 8 December 2026, targeting Outline 1.16

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate setup (Priority: P1)

An admin enables provisioning and gives a helpdesk member responsibility for the connection.

**Why this priority**: Every subsequent directory action depends on authorized setup.

**Independent Test**: Connect a test directory as a delegated member, rotate its token and withdraw delegation.

**Acceptance Scenarios**:

1. **Given** an eligible workspace, **when** an admin enables sync in Authentication and grants management in Members, **then** the member can choose a provider, copy the URL and one-time token separately and see Test connection in Log within one second.
2. **Given** a manager, **when** they try to grant management, change authentication or access billing or security settings, **then** delegation gives no such access. Revocation immediately blocks further management requests.
3. **Given** a rotated token, **when** an hour elapses, **then** only the replacement works. Disabling sync during overlap invalidates both immediately.

### User Story 2 - Start work on day one (Priority: P1)

A joiner receives an account and can open assigned collections before their first single sign-on (SSO).

**Why this priority**: Assignment must deliver usable access without manual invitations.

**Independent Test**: Assign a new person and an existing SSO member in a workspace with ordinary email sign-in disabled.

**Acceptance Scenarios**:

1. **Given** a new active assignment, **when** the joiner clicks Get started on two devices within seven days, **then** each opens their home signed in with current permissions. After expiry the link fails.
2. **Given** an existing email differing only in case, **when** assigned, **then** the original account, content and identity remain together. Subsequent SSO uses that same account.
3. **Given** a managed person, **when** their address changes, **then** the new address takes effect immediately and receives the change notice. The old welcome link fails.

### User Story 3 - Offboard across workspaces (Priority: P1)

IT disables one identity and admins take over integrations without deleting documents.

**Why this priority**: A missed workspace leaves company information exposed.

**Independent Test**: Suspend a person with two authorized workspaces, a separate unrelated account, open sessions and two integrations.

**Acceptance Scenarios**:

1. **Given** those accounts, **when** IT unassigns the person, **then** both authorized accounts lose web and live editing access within 60 seconds, retain documents and show suspension source and time. The unrelated account remains unchanged.
2. **Given** two existing integrations, **when** an admin reassigns one from the daily notice, **then** it continues under the new owner’s permissions and the other stops at day 14.
3. **Given** a suspended person, **when** IT reactivates them, **then** affected accounts regain current entitlements and receive fresh welcome messages.

### User Story 4 - Keep access aligned (Priority: P1)

IT manages roles and groups without waiting for another sign-in.

**Why this priority**: Membership determines access to collections and administrative powers.

**Independent Test**: Push two groups mapped to different roles and change their membership and rules.

**Acceptance Scenarios**:

1. **Given** Guest and Admin mappings, **when** a person belongs to both, **then** Admin wins unless an explicit directory role overrides it. Removing both memberships and the override restores the default.
2. **Given** managed groups, **when** IT removes a member, **then** access derived solely from that group ends immediately in that workspace. Local edits and sign-in sync cannot undo the change.
3. **Given** a changed default or mapping, **when** one minute has elapsed, **then** every managed account reflects the new rules and unmanaged roles remain unchanged.

### User Story 5 - Diagnose a failed change (Priority: P2)

A helpdesk member finds a failed update and shares evidence with provider support.

**Why this priority**: Independent diagnosis reduces escalation and time spent with stale access.

**Independent Test**: Submit successful and failing changes from two workspaces and compare filtered results with a download.

**Acceptance Scenarios**:

1. **Given** an Entra failure, **when** the manager combines error class and email filters, **then** the matching exchange opens with unexpected non-secret fields intact.
2. **Given** those filters, **when** the manager downloads JSON, **then** all matching entries across pages have the same fields and masking as the screen, with no other workspace’s entries.

### Edge Cases

- Conflicting email, ambiguous identity or reused external identifier fails without linking, merging or partially updating accounts. Repeated identical assignments create no duplicate accounts or notices.
- A failed operation among 1,000 membership changes leaves the whole group unchanged. Repeated additions or removals have no additional effect.
- A matching domain alone, a foreign account identifier or an identical recent search cannot disclose another tenant’s records. Missing authorization gives the same result as an absent resource.
- Repeated deactivation cannot restart handover. A delayed welcome message cannot restore suspended access.
- Reject a group name over 255 characters with an actionable validation error and preserve the prior name.

## Requirements *(mandatory)*

### Functional Requirements

#### Connection and availability

- **FR-01** Offer cloud access behind the directorySync rollout flag to Halvorsen, Arcadia and Pinecrest from 15 March 2027, then all Business and Enterprise workspaces at general availability on 1 June 2027. Self-hosted 1.16 requires no setup to expose the feature. SCIM_ENABLED=false hides it and blocks provisioning.
- **FR-02** Only admins may enable or disable sync and grant or revoke “Allow managing directory sync” per member. Admins and current workspace managers alone may manage the connection, provider, tokens, default role, group mappings, overview and log exports. Preserve all other role restrictions.
- **FR-03** Provide one connection per workspace, setup guides and presets for Okta, Microsoft Entra ID, JumpCloud and OneLogin plus Other. Selection determines help and provider labels. Show provisioned people and group counts, last request and errors over the past 24 hours.
- **FR-04** Provide the shared HTTPS host address ending in /scim/v2 and a bearer token with ol_scim_ followed by 40 random characters. Reveal only at generation, retain no recoverable copy and accept only the current and immediately preceding token for its one-hour overlap. Reject missing or invalid credentials. Limit each token to 50 requests per second and signal throttling above that.
- **FR-05** Disabling stops processing, revokes all tokens and releases local edit restrictions without changing existing roles, memberships or suspension. Re-enabling requires a fresh token.

#### Provider compatibility

- **FR-06** Support SCIM 2.0 under RFC 7643 and 7644 for Users and Groups, including discovery of service configuration, resource types and schemas, individual retrieval, listing, creation, replacement, partial updates and deletion. Return standard SCIM results and errors, one-based startIndex, count, total matches and requested attributes.
- **FR-07** Accept equality filters on id and externalId, userName and work email (emails[type eq "work"].value) for people, and displayName for groups. Return 400 invalidFilter for unsupported filters. Repeated searches must respect workspace, projection and paging and reflect successful changes immediately.
- **FR-08** Accept Okta string booleans and ignore passwords on creation and replacement, Entra object changes without a path, OneLogin untyped emails with the first as primary, and JumpCloud full replacements including deactivation.
- **FR-09** Apply each resource change in full or leave it unchanged, including group changes of up to 1,000 members. Report the committed outcome. Only successful changes may trigger notifications, photo imports or rule recalculation. Delivery failures must not reverse successful changes.

#### People and workspace boundaries

- **FR-10** Match creation by exact case-insensitive email within the connected workspace before creating a person. Require userName and primary email to agree. Mark the matched or created account managed and associate the supplied externalId, unique within that workspace.
- **FR-11** Prefer formatted name, otherwise combine given and family names. Show title on the profile, import the photo designated “photo” like an SSO avatar and report current groups as read-only. Apply email changes immediately. In Members, show “Managed by <provider>” and prevent local changes to managed names, emails and roles across all editing paths.
- **FR-12** For directly related workspaces sharing an allowed domain and authorized as described below, propagate name, email, title, photo, deactivation and reactivation to existing same-email accounts using the pre-change address. Never create sibling accounts implicitly or copy roles, memberships or external identifiers across workspaces.
- **FR-13** Accept an authorized sibling account ID for individual user retrieval, replacement and partial update. Search userName locally first, then return the first authorized sibling match in stable workspace order. Keep other searches and deletions local, with suspension propagated per FR-12. Reject local role changes without a corresponding connected account.
- **FR-14** Send a welcome from the usual workspace sender on active creation or reactivation. Send “Your Outline sign-in email changed” to the new address on change. Both messages provide reusable direct sign-in to that account’s home for seven days, including SSO-only workspaces. Invalidate on suspension or address change. Preserve normal first SSO linking and all other sign-in flows.

#### Entitlements and departure

- **FR-15** Use the Outline User extension role (urn:ietf:params:scim:schemas:extension:outline:2.0:User), otherwise the highest mapped group role, otherwise the workspace default. Rank admin above member above viewer above guest. Reject unsupported roles. Recompute on membership or override changes immediately and for all managed people within 60 seconds of saving Roles settings.
- **FR-16** Link pushed groups by stable external identity using existing external group associations. Mirror display names and membership immediately. Prevent local renames and membership edits. Directory deletion removes only the linked group and its grants, preserving people and unrelated groups.
- **FR-17** Inactive status, unassignment and user deletion suspend without deleting content or accounts. End all web sessions and collaboration connections immediately, block new personal access and show “Suspended by <provider>” with time. Explicit active status restores directory-suspended accounts.
- **FR-18** Existing API keys and OAuth authorizations remain usable for 14 days from directory suspension unless revoked. Send admins a daily list of pending items with Reassign. Only admins may transfer to an active local owner, subject to that owner’s permissions and original scope. Expire outstanding items at the deadline. Never issue new credentials for a suspended person.

#### Support and accountability

- **FR-19** Record every exchange with time, method, path, query, status, duration, request headers and body and response body. Preserve received values except protected data below. Keep entries for 30 days, then purge. Logging failures must not change provisioning results.
- **FR-20** Filter workspace history by status or class, method, resource and email or externalId anywhere in the request. Export the complete filtered view as JSON. Mask credentials, cookies, passwords and sign-in links before retention, display or export, including nested and unexpected fields.
- **FR-21** Attribute person and group changes to Directory sync with source and connection, and token generation and mapping changes to the acting member. Give operators per-request method, path, status, duration and workspace when known, provider and status counts, median and 99th percentile latency, cache hit rate and time to suspension.

### Key Entities

- **Directory connection** belongs to one workspace and holds provider choice, credential validity, role defaults, mappings and last activity.
- **Directory manager** is a member with a revocable workspace permission independent of role.
- **Managed person** links a workspace account to directory identity, profile, status and optional role override.
- **External group and role mapping** associate a provider group with local membership and an optional role grant.
- **Handover item** tracks an existing integration, owner, deadline and transfer or revocation.
- **Sync entry** represents one exchange, its outcome and its retention deadline.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** Within 90 days of general availability, 30% or more of Business and Enterprise workspaces with over 100 members have connected a directory.
- **SC-02** From receipt to suspension across affected accounts, median time is under five seconds and the 99th percentile is under 60 seconds. All personal sessions and live editing access end within 60 seconds.
- **SC-03** Offboarding support tickets decline at least 60% in the first full quarter after launch compared with the preceding quarter.
- **SC-04** All four providers pass their published provisioning validation suites before launch using documented presets without custom workarounds.
- **SC-05** A 9,000-person directory completes each lookup cycle within 40 minutes, including bursts of 25 requests per second. Imports in pages of 100 omit or duplicate zero people in an unchanged directory.
- **SC-06** In acceptance trials, a delegated helpdesk member completes setup, mapping and filtered failure export without admin intervention after delegation. A new hire reaches assigned content on two devices without help or prior SSO linking.

## Assumptions

- Retain group assignments during suspension with no effective access. Honor intervening removals and restore only current memberships on reactivation because some providers never resend them.
- Show management badges in Members only. Ordinary profile viewers see title without provider affiliation.
- Reject overlong names to avoid collisions from truncation. Member is the initial default on every plan, including Enterprise.
- The specific 14-day integration exception takes precedence over the broader immediate cutoff goal. Credential holders may still use existing integrations during that period. Reactivation ends pending handover without reviving expired or revoked credentials.
- Shared allowed domains identify candidate sibling workspaces only. Assume reciprocal admin approval before cross-workspace reads or changes because a domain alone cannot establish common ownership. No transitive matches. Single-workspace installations remain local.
- Diagnostic fidelity excludes secrets under repository security rules. Requests without an identifiable workspace remain visible only to operators. Linking an already active account sends no duplicate welcome.
- Delegation includes control over privileged role mappings and provisioning tokens. Admins must be told that managers can indirectly grant Admin when delegating.
- Depend on existing workspace roles, allowed domains, suspension, external groups, mail delivery and SSO linking. Exclude outbound sync, account or content deletion, arbitrary attribute mapping, changes to SAML sign-in provisioning and billing organizations.
