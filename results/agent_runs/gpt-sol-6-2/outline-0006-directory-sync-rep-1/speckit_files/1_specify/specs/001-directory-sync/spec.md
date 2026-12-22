# Feature Specification: Directory Sync (SCIM 2.0)

**Feature Branch** — Current checkout (detached HEAD)  
**Created** — 2026-12-09  
**Status** — Draft  
**Input** — Directory Sync PRD v0.6, dated 8 December 2026, targeting Outline 1.16.

## User Scenarios & Testing

### User Story 1 - Offboard a person across workspaces (Priority P1)

IT disables a departing person in the directory. Outline suspends the person's linked accounts and ends access, while their documents remain available to the workspace.

**Why this priority** — Offboarding is time-sensitive and currently depends on someone acting in every workspace.

**Independent Test** — Give a directory-managed person access in two connected workspaces and an unrelated workspace. Deactivate the person and try each access channel.

**Acceptance Scenarios**

1. **Given** active linked accounts and established browser and collaboration sessions, personal API keys, and OAuth grants, **when** the provider deactivates the person, **then** all four access channels stop working in the linked workspaces within 60 seconds and documents remain intact.
2. **Given** another workspace shares an allowed email domain but has no approved link, **when** the same operation runs, **then** the account and access there are unaffected.
3. **Given** a directory-suspended account, **when** the provider reactivates it, **then** current directory memberships are available on sign-in and previously revoked credentials stay revoked.

### User Story 2 - Connect a directory and delegate operations (Priority P1)

An admin enables Directory Sync and delegates routine provisioning operations to a workspace member.

**Why this priority** — IT needs to operate provisioning without access to unrelated workspace settings.

**Independent Test** — Enable the feature, grant access to a member, connect a provider, rotate the token, and revoke the member's delegation.

**Acceptance Scenarios**

1. **Given** an eligible workspace and a delegated member, **when** the member generates a token, **then** the settings show the token once with the base URL, and the provider's successful connection test appears within one second.
2. **Given** a rotated credential, **when** the provider tests both tokens during the hour after rotation, **then** both authenticate, and only the new token authenticates after the hour.
3. **Given** the delegated member has Directory Sync access, **when** they open billing or change a privileged role mapping, **then** those actions are denied. Revoking delegation immediately ends their access to directory management.

### User Story 3 - Prepare a new joiner and maintain their profile (Priority P1)

IT assigns someone to Outline. The person can open their workspace before their first SSO sign-in.

**Why this priority** — New joiners need the correct access on day one, including in SSO-only workspaces.

**Independent Test** — Provision one new user and one existing user in an SSO-only test workspace, then change the new user's email.

**Acceptance Scenarios**

1. **Given** a new address and pushed group membership, **when** the directory provisions the person, **then** the account, effective role, and group access are available before first sign-in and the person receives a welcome message.
2. **Given** an existing account with an exact case-insensitive email match, **when** the same address is provisioned, **then** the existing account becomes directory-managed and retains its identity and content.
3. **Given** a previously issued welcome link, **when** the directory changes the email, **then** the new address receives a sign-in link and the old link is invalid. The new link works once within seven days while the account is active.

### User Story 4 - Manage group membership and roles from the directory (Priority P2)

IT pushes groups and maps selected groups to workspace roles. Workspace members can see which values the directory controls.

**Why this priority** — Applying access rules before sign-in and updating them on directory changes keeps memberships current.

**Independent Test** — Push overlapping groups to a test workspace and change membership, the fallback role, and a role mapping.

**Acceptance Scenarios**

1. **Given** overlapping Guest and Admin mappings approved by an admin, **when** a person joins both groups, **then** their effective role is Admin in that workspace alone.
2. **Given** an eligible explicit role from the directory, **when** both an explicit role and group mapping apply, **then** the explicit role wins.
3. **Given** a changed mapping, **when** one minute has elapsed, **then** all affected directory-managed users have the recalculated role and the Members screen prevents manual role edits.

### User Story 5 - Diagnose a failed provisioning request (Priority P2)

A directory manager finds a failed request and exports the relevant diagnostic entries for support.

**Why this priority** — IT can diagnose provider-specific errors without access to server infrastructure.

**Independent Test** — Send successful and failing requests with distinct filters and credential fields, then compare the filtered screen and export.

**Acceptance Scenarios**

1. **Given** a failed update, **when** a manager filters by error status and affected email, **then** the matching entry shows request and response details with credentials redacted, and the JSON export contains the same filtered entries.
2. **Given** expired entries or another workspace's entries, **when** a manager searches or downloads the log, **then** those entries are unavailable.

### Edge Cases

- Conflicting IDs, mismatched primary email and username, or an email change to an occupied address produce a SCIM error and leave accounts unchanged.
- An unauthenticated request has no workspace attribution. A token from another workspace cannot retrieve or mutate an unrelated account, group, or diagnostic record by guessing an ID.
- Repeated deactivation preserves the original suspension and content. An identical provisioning retry produces no duplicate account or welcome email. An independently imposed suspension survives directory reactivation.
- Invalid, expired, consumed, or superseded sign-in links fail. Concurrent redemption creates at most one session. A successful sign-in method cannot bypass directory suspension.
- A group name longer than 255 characters is rejected with a SCIM validation error. An invalid member in a bulk update leaves the whole update unapplied.
- A directory change that would leave a workspace without an active admin fails atomically and produces a diagnostic entry. Cross-workspace link removal ends propagation to that workspace.
- When Directory Sync is disabled, directory suspension remains in effect and past tokens fail even if the feature is enabled again.

## Requirements

### Functional Requirements

- **FR-001** — Outline MUST support SCIM 2.0 Users and Groups read, list, create, replace, patch, and delete operations, plus ServiceProviderConfig, ResourceTypes, and Schemas discovery. List operations MUST support one-based paging and attribute projection. Supported equality filters are userName, externalId, work email, and ID for users and display name and ID for groups. Unsupported filters MUST return SCIM 400 invalidFilter.
- **FR-002** — Providers MUST use a shared /scim/v2 base URL and a workspace-scoped bearer credential. Errors MUST follow the SCIM JSON format. Each connection MUST permit up to 50 requests per second across its valid credentials and return a rate-limit response above that limit. Read results MUST honor workspace and connection boundaries and reflect committed changes, including changes propagated from a linked workspace.
- **FR-003** — Admins MUST be able to enable or disable Directory Sync in Authentication settings and grant or revoke the Directory Manager permission from Members. On cloud, eligibility is Business and Enterprise with staged access for Halvorsen, Arcadia, and Pinecrest before GA. Self-hosted availability starts in 1.16 and can be hidden using SCIM_ENABLED=false. Disabling MUST revoke credentials, stop processing and propagation, preserve existing account state, and restore local editing for directory-controlled users and groups.
- **FR-004** — Admins and directory managers MUST be able to select a provider, see provider-specific setup guidance, generate and rotate a token, copy the base URL and new token, view the overview, configure permitted roles, and view and export their own workspace's log. The token MUST be shown once and kept in non-recoverable form. The immediate predecessor MUST work for one hour unless revoked sooner. Overview MUST show people provisioned, groups, last request, and errors in the past 24 hours.
- **FR-005** — Provisioning MUST link an exact case-insensitive email match within the connected workspace before creating an account. It MUST record the provider's external ID when supplied, enforce uniqueness of supplied external IDs within the workspace, require the username and resolved primary email to represent the same address, and reject requests that conflict with an existing directory identity. A linked existing account retains its content and SSO associations.
- **FR-006** — Directory updates MUST apply the account email, formatted name (falling back to given and family names), title, and supported profile photo. Title appears on the profile. Photo import follows existing SSO avatar safety rules. Managed name, email, and role MUST be read-only in Members and labeled with the selected provider. Read-only user group data reflects the workspace's current memberships.
- **FR-007** — Directory deactivation, unassignment, and SCIM user deletion MUST suspend the account without deleting content. Outline MUST terminate browser and collaboration access and revoke personal API keys and OAuth grants within 60 seconds of receiving the request. An active status from the directory MUST lift a directory suspension without reviving revoked access credentials or overriding an independent suspension.
- **FR-008** — Outline MUST email a Get started link after a new account is created or a directory suspension is lifted, using the workspace's usual sender. The link MUST open the person's home page in the intended workspace without requiring a password or SSO, even in an SSO-only workspace. It MUST expire after seven days, be usable once, and be invalidated by suspension or a later email change. An admin MUST be able to issue a fresh single-use link to the current directory email for an active managed account. An email change MUST take effect immediately and send an equivalent message headed “Your Outline sign-in email changed” to the new address. The existing first-SSO-sign-in linking flow remains in scope as the expected integration behavior.
- **FR-009** — Outline MUST resolve roles by the explicit role in the Outline SCIM User extension, then the highest applicable group mapping, then the workspace default. Roles in descending order are Admin, Member, Viewer, and Guest. The initial default is Member. Admin assignments from the directory MUST require admin-approved configuration. Only admin-controlled connections MAY provision an existing admin, change an admin account’s profile or activity, or grant or remove the Admin role, including through a workspace link. A connection MUST revoke delegated credentials before enabling these operations. Roles MUST reflect directory changes on successful writes and reflect mapping edits within one minute.
- **FR-010** — Pushed groups MUST become directory-linked Outline groups with the provider's display name. Directory-managed groups MUST disallow local renames and membership edits. A successful provider write MUST reflect its complete membership change immediately, including requests with up to 1,000 membership changes. Group deletion MUST remove the directory group and its memberships, preserve member accounts, and update mapped roles.
- **FR-011** — Admins of both workspaces MUST explicitly approve a link for cross-workspace sync. Accounts MUST be explicitly associated with the same directory identity before changes can propagate. Shared allowed domains and email may help find candidates. Deactivation, reactivation, and profile changes MUST apply to all linked accounts covered by those approvals. Email changes MUST use the pre-existing identity association and MUST fail on a collision anywhere in the affected set before any profile is changed. Role and group changes remain workspace-local. Each linked workspace MUST be able to revoke its approval independently.
- **FR-012** — User reads, replacements and patches by ID MUST accept IDs of explicitly linked accounts in approved workspaces. Username lookups MUST prefer the connected workspace, then surface an approved linked match using consistent ordering. Ordinary lists, other filters, user deletion by ID, and group operations MUST stay scoped to the connected workspace. Resource email and activity represent the resolved person, while role and groups reflect the connected workspace.
- **FR-013** — Outline MUST handle Okta string booleans and accept and discard its password attribute, Entra PATCH values supplied as pathless objects, OneLogin emails without type (first email if no primary is designated), and JumpCloud replacements including deactivation. Each supported provider MUST have a setup preset and guide.
- **FR-014** — All workspace-attributable requests MUST have a diagnostic entry containing time, method, path, query, status, duration, and credential-redacted request headers and request and response bodies. Before recording or exporting, Outline MUST remove bearer credentials, cookies, passwords, sign-in links, and other secrets, including nested and case-variant fields and sensitive query values. The log MUST be filterable by status including status class, method, resource, and email or external ID in the retained request. The JSON export MUST match the filtered view. Entries MUST become unavailable after 30 days.
- **FR-015** — The response to a successful provisioning write MUST represent committed state. Notifications and photo imports MUST follow a successful write. Failed writes MUST leave the resource unchanged. Diagnostic recording MUST avoid delaying the provider response.
- **FR-016** — Provisioning audit events MUST identify Directory Sync as the actor and attribute changes to a connection. Token and mapping changes MUST identify the person who made them. Operations telemetry MUST report request volume by status and provider, median and 99th-percentile response latency, and time to suspension. Structured request logs MUST include workspace when known, method, path, status and duration, with credentials excluded.
- **FR-017** — Scope includes inbound user and group provisioning and the listed profile and role attributes. Outbound sync, custom attribute mapping, content deletion, SAML just-in-time changes, and an organization or billing hierarchy are outside this release.

### Key Entities

- **Directory connection** — One workspace's provider, token lifecycle, role settings, approved workspace links, and provisioning activity.
- **Directory-managed account** — An existing or newly provisioned workspace account associated with a directory identity, with profile, active status, and workspace-local access.
- **Directory group and role mapping** — A provider-backed workspace group, its memberships, and an optional role assigned to those memberships.
- **Directory manager** — A workspace member with a revocable permission to operate Directory Sync within the limits of their workspace.
- **Sync log entry** — A time-limited, workspace-scoped diagnostic record containing redacted provisioning request and response data.
- **Sign-in invitation** — A time-limited, single-use invitation for the account, current email, and workspace.

## Success Criteria

### Measurable Outcomes

- **SC-001** — Median time from receipt of a deactivation request to suspension is under five seconds, the 99th percentile is under 60 seconds, and acceptance exercises confirm all access channels are closed within 60 seconds.
- **SC-002** — Okta, Microsoft Entra ID, JumpCloud, and OneLogin pass their published provisioning validation where available and pass equivalent end-to-end create, lookup, update, group, deactivate, and reactivate tests before GA without custom mappings or provider-specific workarounds.
- **SC-003** — A 9,000-person workspace completes 9,000 individual directory lookups within a 40-minute cycle and supports bursts of 25 requests per second and paged imports of 100 records per page without rate limiting or inconsistent committed results.
- **SC-004** — In release acceptance, admins can delegate access and managers can connect a provider and find and export a failed request in each provider setup exercise. A successful connection test appears in the log within one second.
- **SC-005** — Within 90 days of GA, 30% of Business and Enterprise workspaces with more than 100 members connect a directory. Offboarding-tagged support tickets decline by 60% quarter over quarter.

## Assumptions

- The 60-second offboarding goal takes precedence over the proposed 14-day API key and OAuth handover. Integrations that must continue need independent credentials before offboarding. Handover emails and reassignment of a former user's credentials are outside this release.
- Allowed-domain overlap is insufficient proof of common ownership. Both workspace admins approve propagation, and each affected account must be explicitly linked to the directory identity. Local account linking still follows the PRD's exact-email rule.
- A directory connection capable of assigning or removing Admin access uses credentials controlled by workspace admins. Directory managers may manage tokens for connections operating below Admin and may troubleshoot privileged connections, but cannot obtain their credentials or enable privileged role rules. Existing admin lockout protection also applies to directory writes.
- The seven-day welcome window remains. Each link grants one session because it bypasses normal sign-in, with a fresh link available through admin-assisted recovery. The workspace's existing mail delivery and SSO linking must be available.
- Diagnostic fidelity applies after credential redaction. Unauthenticated traffic without a verified workspace is recorded only in operational telemetry and does not appear in customer logs.
- Deactivation retains current directory membership records so Entra users recover access without a fresh push. Changes received while suspended still apply. The Managed by badge is limited to the administrative Members experience. Overlength group names are rejected to avoid ambiguous truncation. All plans start with Member as the default.
- The PRD's cache design, persistence schema, scheduling, batching strategy, and token encoding are planning inputs. This specification defines observable isolation, freshness, performance, and credential handling.
