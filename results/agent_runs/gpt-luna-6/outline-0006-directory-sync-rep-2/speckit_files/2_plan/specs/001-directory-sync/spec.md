# Feature Specification: Directory Sync (SCIM 2.0 Provisioning)

**Feature Branch**: `001-directory-sync`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: PRD “Directory Sync (SCIM 2.0 provisioning)”

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Remove access when someone leaves (Priority: P1)

When an identity provider deactivates or unassigns a person, the person loses access to the connected Outline workspace and any other company workspaces without an administrator having to find and suspend them manually. Their content remains available to the workspace.

**Why this priority**: Delayed offboarding is the highest security and support risk described in the PRD.

**Independent Test**: Deactivate a directory-managed person and verify that they can no longer use active sessions or collaborate, their account is suspended in every linked company workspace, and their existing content remains.

**Acceptance Scenarios**:

1. **Given** an active directory-managed person, **When** the identity provider marks them inactive or deletes them, **Then** Outline suspends their accounts in the connected workspace and the company’s other linked workspaces and ends their active web and collaboration sessions.
2. **Given** a person deactivated through Directory Sync, **When** their account is suspended, **Then** their documents remain and their API keys and connected app authorizations continue to work for the 14-day handover period before being disabled.
3. **Given** an inactive directory-managed person, **When** the identity provider reactivates them, **Then** their accounts become active again and their existing group memberships remain until the identity provider sends updated membership information.
4. **Given** a deactivated person has API keys or connected app authorizations in the handover period, **When** a workspace administrator reviews the daily handover notice, **Then** the affected credentials and authorizations are listed with a way to reassign them.

---

### User Story 2 - Prepare new people before their first sign-in (Priority: P1)

When IT assigns a person to Outline in its identity provider, Outline creates or links the account, applies the correct profile, role, and groups, and sends a welcome message that lets the person get started before their first single sign-on session.

**Why this priority**: Day-one access depends on provisioning completing before a person’s first sign-in.

**Independent Test**: Provision a new email address and an existing Outline account through an identity provider; verify there is one correctly managed account in either case and that the welcome link provides access.

**Acceptance Scenarios**:

1. **Given** no Outline account exists for the provisioned email, **When** the identity provider creates the person, **Then** Outline creates an account with the supplied profile, default or mapped role, group memberships, and external identifier, and sends a welcome message.
2. **Given** an Outline account already exists with the same email ignoring letter case, **When** the identity provider creates the person, **Then** Outline links and manages the existing account instead of creating a duplicate.
3. **Given** a person has received a welcome message, **When** they open its Get started link within seven days, **Then** they are signed in and taken to their home page without entering a password or choosing a sign-in method.
4. **Given** a valid Get started link, **When** the person opens it on multiple devices during its seven-day validity, **Then** each use can sign them in.
5. **Given** a directory-managed person’s email changes, **When** Outline applies the change, **Then** the person receives a sign-in email change message at the new address.

---

### User Story 3 - Let helpdesk staff manage Directory Sync (Priority: P2)

An administrator can grant a member permission to manage Directory Sync. That directory manager can connect and configure the directory, rotate its credential, and troubleshoot synchronization without gaining access to other administrator settings.

**Why this priority**: Helpdesk staff need to operate provisioning without receiving broad workspace administration rights.

**Independent Test**: Grant the permission to a regular member and verify the member can manage Directory Sync but cannot access unrelated administrator settings; then revoke the permission and verify access is removed.

**Acceptance Scenarios**:

1. **Given** an administrator or permitted directory manager, **When** they open Directory Sync settings, **Then** they can choose an identity provider, generate or rotate its token, set the default role, configure role mappings, and view synchronization status.
2. **Given** a newly generated token, **When** it is displayed, **Then** it is shown only once alongside the SCIM service address and can be copied; when it is rotated, the previous token remains valid for one hour.
3. **Given** a member without directory management permission, **When** they try to access Directory Sync management, **Then** access is denied; they do not gain access to the feature by being a directory-managed person.
4. **Given** a directory manager, **When** they use Outline, **Then** their existing workspace role and access to unrelated administrator settings remain unchanged.
5. **Given** Directory Sync is turned off by an administrator, **When** provisioning requests arrive, **Then** they are no longer processed, the connection token is revoked, and directory-managed accounts become editable in member settings while retaining their current state.

---

### User Story 4 - Keep people, roles, and groups aligned (Priority: P2)

The identity provider is the source of truth for directory-managed people’s names, email addresses, titles, profile photos, roles, and group membership in the connected workspace. Each workspace can make its own role and group decisions.

**Why this priority**: Accurate profile and access changes let IT manage people from its existing directory and prevent local changes from conflicting with that source of truth.

**Independent Test**: Change a directory-managed person’s profile, role, and group memberships in the identity provider and verify the connected workspace reflects those changes, while another linked workspace receives only the profile changes.

**Acceptance Scenarios**:

1. **Given** a directory-managed person, **When** the identity provider changes their name, email, title, or photo, **Then** Outline updates the profile and propagates those profile changes to the same person’s accounts in other company workspaces.
2. **Given** an identity provider assigns a role explicitly, **When** the person is provisioned or updated, **Then** that role takes precedence over group-based role mappings and the default role.
3. **Given** no explicit role is supplied, **When** the person belongs to groups with role mappings, **Then** the highest mapped role applies; if no mapping applies, the configured default role applies.
4. **Given** an administrator or directory manager changes the default role or role mappings, **When** the change is saved, **Then** directory-managed people’s roles are reevaluated within one minute.
5. **Given** a directory-managed person, **When** a workspace member list is viewed by an administrator or directory manager, **Then** the person’s managed profile fields and role are marked as managed and cannot be edited there.
6. **Given** a group or membership change from the identity provider, **When** it is applied, **Then** the corresponding Outline group and membership are updated in the connected workspace and cannot be renamed or manually edited there.
7. **Given** a company has multiple workspaces sharing an allowed email domain, **When** a profile or deactivation change is received in one connected workspace, **Then** Outline locates the person by email and applies those profile or activation changes across the company’s linked workspaces; role and group changes remain local to the connected workspace.

---

### User Story 5 - Diagnose directory synchronization (Priority: P3)

A directory manager or administrator can review and export synchronization activity to identify why the identity provider’s provisioning attempt did not succeed.

**Why this priority**: Useful diagnostics reduce the time IT and support spend resolving failed provisioning, especially for large directories.

**Independent Test**: Send successful and failing provisioning requests, then filter, inspect, and download the corresponding records and verify their content and retention.

**Acceptance Scenarios**:

1. **Given** a provisioning request, **When** it completes, **Then** its time, method, resource, status, duration, request details, and response details are available in the synchronization log.
2. **Given** a directory manager or administrator viewing the log, **When** they filter by status, method, resource, email, or external identifier, **Then** only matching entries are shown.
3. **Given** active log filters, **When** the user downloads the log, **Then** the JSON export contains the matching entries in the same shape as the screen.
4. **Given** log entries older than 30 days, **When** retention is applied, **Then** those entries are removed.
5. **Given** request details containing the directory bearer credential, **When** an entry is viewed or downloaded, **Then** the credential is masked while the remaining request and response details are retained.

---

### Edge Cases

- A request that uses an unsupported filter is rejected with a clear SCIM invalid-filter response; supported searches include username, external identifier, work email, group display name, and resource identifier.
- The username and primary email must identify the same address. A mismatch is rejected without changing the account.
- Email matching is case-insensitive within a workspace. Cross-workspace profile matching uses the same email address and only applies to workspaces linked through a shared allowed domain.
- A request that identifies a person by an account identifier from another linked workspace is resolved to that person for supported read and profile-update operations.
- The identity provider may send active values as strings, omit the email type, use object-shaped patch values, omit a patch path, include an ignored password attribute, or replace a resource with a full update. These supported provider variations must not prevent valid synchronization.
- A group name longer than Outline’s 255-character limit is truncated to 255 characters; its identity and membership continue to synchronize.
- If multiple groups map to different roles, the highest role wins. An explicit role always takes precedence.
- Repeated welcome-link use is allowed only during the seven-day validity period. An expired link does not sign the person in.
- If a directory manager loses permission or a connection is disabled, their next management action is denied; disabling the connection also rejects future provisioning requests.
- A large group membership change is applied completely before its successful result is reported; a failed change does not leave only part of that membership update applied.
- The supported directory list and lookup requests must remain usable for large directories, including an in-scope population of 9,000 people and repeated periodic identity-provider lookups.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The service MUST provide SCIM 2.0 user and group provisioning, including individual and paged or filtered reads, creation, full updates, partial updates, and deactivation or deletion behavior, plus the standard service configuration, resource type, and schema descriptions.
- **FR-002**: The service MUST support user searches by username, external identifier, and work email, group searches by display name, and resource searches by identifier; it MUST reject unsupported filters as invalid filters.
- **FR-003**: Each provisioning connection MUST be scoped to one workspace and authenticated with its bearer token. A token MUST be shown only when generated, and its replaced token MUST remain valid for one hour after rotation.
- **FR-004**: Administrators MUST be able to enable or disable Directory Sync. Cloud availability MUST be limited to Business and Enterprise plans, and self-hosted availability MUST be controlled by the installation’s Directory Sync setting.
- **FR-005**: Administrators MUST be able to grant and revoke Directory Sync management permission per member. Directory managers MUST be able to manage the connection, role settings, and synchronization log without receiving unrelated administrator privileges.
- **FR-006**: Authorized managers MUST be able to select the identity-provider label, generate or rotate a token, view the service address, and configure the default role and group-to-role mappings.
- **FR-007**: Creating a provisioned person MUST match an existing account by case-insensitive email in the connected workspace before creating a new account. A match MUST be linked to the directory rather than duplicated.
- **FR-008**: The provisioned username and primary email MUST be the same address. A mismatch MUST be rejected without changing account data.
- **FR-009**: The service MUST create or update a directory-managed person’s name, email, title, photo, and external identifier from supported directory attributes. A changed email MUST take effect immediately and trigger a notification to the new address.
- **FR-010**: Deactivation, unassignment, and deletion through provisioning MUST suspend the person and preserve their content. Reactivation MUST restore access for a suspended directory-managed person.
- **FR-011**: A provisioned person’s role MUST be selected in this order: explicit directory role, highest role mapped from their groups, then the configured default role. Supported roles MUST be Admin, Member, Viewer, and Guest.
- **FR-012**: Administrators and directory managers MUST be able to edit role settings. A change to the default role or mappings MUST be reflected for all affected directory-managed people within one minute.
- **FR-013**: Directory-managed profile fields and roles MUST be read-only in member settings for administrators and directory managers and MUST identify the managing provider.
- **FR-014**: Groups pushed from the directory MUST appear as directory-managed Outline groups with synchronized membership. Their names and membership MUST not be editable in Outline. Names over 255 characters MUST be truncated to 255 characters.
- **FR-015**: Creating or reactivating an account through Directory Sync MUST send a welcome email with a Get started link. The link MUST sign the person in and open their home page without requiring a password or sign-in-method selection.
- **FR-016**: A Get started link MUST be usable repeatedly across devices for seven days and MUST stop working after that period.
- **FR-017**: Deactivation MUST end active web and collaboration access immediately. API keys and connected app authorizations MUST remain usable for a 14-day handover period and stop working after it. Workspace administrators MUST receive a daily notice identifying affected credentials and authorizations with a reassignment action.
- **FR-018**: For workspaces linked by at least one shared allowed email domain, profile and activation changes MUST apply to the person’s accounts across those workspaces. Username searches MUST search the connected workspace first, then linked workspaces. Supported person reads and updates MUST resolve identifiers from any linked workspace. Role and group changes MUST remain scoped to the connected workspace.
- **FR-019**: The service MUST support the request and attribute variations required by Okta, Microsoft Entra ID, JumpCloud, and OneLogin, including ignored password attributes and provider-specific active, email, patch, and full-update formats.
- **FR-020**: Every provisioning request MUST produce a synchronization record containing its time, method, path, response status, duration, request headers and body, and response body. Bearer credentials MUST be masked in records shown to or downloaded by users.
- **FR-021**: Administrators and directory managers MUST be able to filter synchronization records by status, method, resource, email, or external identifier and download the filtered entries as JSON.
- **FR-022**: Synchronization records MUST be retained for 30 days and then removed.
- **FR-023**: Successful provisioning requests MUST report the final state of the resource. Large group membership changes MUST be applied as a complete change before success is reported.
- **FR-024**: Turning Directory Sync off MUST revoke the connection token, stop processing provisioning requests, preserve people’s current state, and allow administrators to edit those people in member settings again.

### Key Entities *(include if feature involves data)*

- **Directory connection**: The association between one workspace and an identity provider, including its provider label, token lifecycle, default role, role mappings, and last request status.
- **Directory-managed person**: An Outline account linked to an external directory identity, with directory-sourced profile information, activation status, role, and group memberships.
- **Directory group**: An identity-provider group represented in Outline, with an external identifier, display name, and synchronized membership.
- **Role mapping**: A rule assigning an Outline role to people who belong to a specified external group.
- **Synchronization record**: A time-limited record of a provisioning request and its outcome, searchable and downloadable by authorized managers.
- **Welcome link**: A time-limited sign-in link issued when an account is created or reactivated through Directory Sync.
- **Handover credential or authorization**: An API key or connected app authorization that remains usable for a limited period after its owner is deactivated.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The median time from an identity-provider deactivation request to suspension is under 5 seconds, and the 99th percentile is under 60 seconds.
- **SC-002**: At least 30% of Business and Enterprise workspaces with more than 100 members connect a directory within 90 days of general availability.
- **SC-003**: Support tickets tagged for offboarding decrease by at least 60% quarter over quarter after general availability.
- **SC-004**: Okta, Microsoft Entra ID, JumpCloud, and OneLogin each pass their published SCIM provisioning validation before general availability.
- **SC-005**: A newly assigned person can receive a working Outline account, assigned role, and group memberships before their first single sign-on session.
- **SC-006**: Administrators and directory managers can find and export the records for a failed provisioning attempt using the available filters, while exported records do not disclose bearer credentials.

## Assumptions

- Directory Sync uses the SCIM 2.0 standard and supports the four identity providers named in the PRD, while accepting a generic provider label where needed.
- A newly provisioned person receives the Member role by default on all eligible plans unless an explicit role or group mapping determines another role.
- On reactivation, existing group memberships remain in place until the identity provider sends updated group membership information.
- A pushed group name longer than 255 characters is truncated to the supported maximum instead of causing provisioning to fail.
- Managed badges appear in member settings for administrators and directory managers. They are not shown to other members or on general profile pages.
- Synchronization logs retain request and response details for troubleshooting, but bearer credentials are masked in all user-visible and downloadable records.
- For this release, company workspaces are those sharing at least one allowed email domain. Profile and activation changes are shared across those workspaces; roles and groups remain workspace-specific.
- Directory deactivation suspends accounts but does not delete people’s content. API keys and connected app authorizations receive the defined 14-day handover period.
- Directory Sync is available on Business and Enterprise cloud plans and on self-hosted installations where it is enabled by the installation.
