# Feature Specification: Directory Sync (SCIM 2.0 Provisioning)

**Feature Branch**: `not-created`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Create Directory Sync (SCIM 2.0 provisioning) as described in the supplied PRD."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Provision and offboard people (Priority: P1)

An identity provider (IdP) administrator assigns people to Outline and manages their active status. People have an Outline account and the appropriate access before their first sign-in. When a person is offboarded, their interactive access is suspended across the company's workspaces, while their content remains available to the workspace.

**Why this priority**: Day-one access for joiners and reliable offboarding are the central security and operational outcomes of Directory Sync.

**Independent Test**: Create, update, deactivate, and reactivate a person through a supported IdP connection, and verify the account state, sign-in experience, profile, and content from the person's and workspace's perspectives.

**Acceptance Scenarios**:

1. **Given** a valid directory connection and an assigned person not yet in the workspace, **When** the IdP provisions the person, **Then** Outline creates an account with the directory identifier, mapped profile, and applicable role and sends a welcome message.
2. **Given** an account with the same email already exists in the workspace, **When** the IdP provisions that person, **Then** Outline links the existing account instead of creating a duplicate.
3. **Given** a directory-managed person is active, **When** the IdP deactivates or deletes the person, **Then** Outline suspends the account, ends active web sessions and collaboration access, and preserves the person's content.
4. **Given** a directory-managed person is suspended, **When** the IdP reactivates them, **Then** Outline restores account access and sends the welcome message; group memberships are applied as the IdP sends them.
5. **Given** the person's email changes in the IdP, **When** the change is applied, **Then** the Outline account uses the new email and a sign-in email-change message is sent to that address.
6. **Given** a deactivated person has API keys or OAuth app authorizations, **When** the 14-day handover period is active, **Then** workspace admins receive daily notice and can reassign them; any credentials not reassigned stop working after the period.

---

### User Story 2 - Connect and manage a directory (Priority: P1)

Workspace admins enable Directory Sync and grant a trusted member permission to manage the connection. Admins and directory managers can configure the supported IdP, issue or rotate its access token, and set the role used for newly provisioned people. A directory manager can do this without gaining access to unrelated administrative settings.

**Why this priority**: Customers need a secure, self-service connection, and helpdesk staff need to maintain it without broad workspace privileges.

**Independent Test**: An admin enables the feature, grants and revokes directory-management permission, and a directory manager configures a connection and tests it while verifying that unrelated admin settings remain inaccessible.

**Acceptance Scenarios**:

1. **Given** a Business or Enterprise cloud workspace has Directory Sync enabled for rollout, or a self-hosted installation has not disabled the feature, **When** an admin enables it and a manager selects an IdP, **Then** the manager can generate a token and copy it with the workspace's SCIM service address.
2. **Given** a current token, **When** a manager rotates it, **Then** the new token is shown once and the prior token works for one hour before becoming invalid.
3. **Given** a directory manager has permission, **When** they manage Directory Sync, **Then** they can configure the connection, mappings, and sync log but cannot access unrelated admin settings; removing the permission ends that access.
4. **Given** the IdP sends a connection test, **When** Outline receives it, **Then** the result appears in the sync log within one second.
5. **Given** an admin turns Directory Sync off, **When** the change takes effect, **Then** the connection token is revoked, further provisioning stops, existing accounts keep their current state, and their directory-managed fields become editable in member settings.
6. **Given** provisioning activity has occurred, **When** a manager views the connection overview, **Then** it shows the number of provisioned people and groups, the last request time, and errors from the last 24 hours.

---

### User Story 3 - Apply directory groups and roles (Priority: P1)

Workspace administrators or directory managers map IdP group membership to Outline roles. Groups and their membership are synchronized from the IdP, and directory-managed profile fields and roles are clearly identified as centrally managed.

**Why this priority**: Role control through the company's identity system is a core security requirement, and group synchronization makes that control manageable at scale.

**Independent Test**: Push groups and membership, configure overlapping role mappings and a default role, then verify each person's effective role and the edit controls shown in member settings.

**Acceptance Scenarios**:

1. **Given** an IdP group is pushed to Outline, **When** the IdP changes its members, **Then** Outline reflects the group name and membership and does not allow the group to be renamed or edited in Outline.
2. **Given** a person has an explicit directory role, **When** role assignment is evaluated, **Then** that role takes precedence over group mappings and the default role.
3. **Given** no explicit role is sent, **When** a person belongs to groups with role mappings, **Then** the highest mapped role applies; if no group has a mapping, the configured default role applies.
4. **Given** a directory-managed person is listed in member settings, **When** a user views that list, **Then** their managed profile and role are marked read-only with an IdP-specific “Managed by” badge.
5. **Given** the default role or a role mapping changes, **When** the change is saved, **Then** roles for all directory-managed people in the connected workspace reflect the new mapping within one minute.
6. **Given** the directory sends a role value outside Admin, Member, Viewer, or Guest, **When** Outline evaluates the change, **Then** it rejects the invalid value and does not grant an unintended role.

---

### User Story 4 - Welcome new people and support sign-in (Priority: P2)

Provisioned people can use a welcome link to access Outline before they have linked their single sign-on identity. The link supports opening Outline from more than one device during its validity period.

**Why this priority**: Provisioning an account is not enough if a new person cannot enter the workspace on their first day.

**Independent Test**: Provision a new person in an SSO-only workspace, use the welcome link on multiple devices within seven days, and verify the person reaches their home page without choosing a sign-in method.

**Acceptance Scenarios**:

1. **Given** a person is created or reactivated through Directory Sync, **When** the welcome message arrives, **Then** its Get started link signs them in and opens their home page without requiring a password or sign-in-method selection.
2. **Given** a welcome link is less than seven days old, **When** the person opens it on multiple devices, **Then** each use signs them in successfully.
3. **Given** a welcome link is seven days old or older, **When** the person opens it, **Then** it no longer grants access.
4. **Given** a person signs in with the workspace's existing SSO provider, **When** that identity is not yet linked, **Then** it is linked to the provisioned Outline account.

---

### User Story 5 - Diagnose provisioning problems (Priority: P2)

Workspace admins and directory managers can inspect and download a searchable history of IdP requests and Outline responses to diagnose failed synchronization.

**Why this priority**: Clear request-level evidence lets helpdesk teams resolve provisioning failures without requiring full administrators or repeated support escalation.

**Independent Test**: Send successful and failing provisioning requests, locate them using the available filters, inspect the request and response, and download the matching entries.

**Acceptance Scenarios**:

1. **Given** a SCIM request has completed, **When** an authorized manager opens the log, **Then** they can see its time, method, path, result, duration, request details, and response details.
2. **Given** log entries exist, **When** a manager filters by status, method, resource, email, or external identifier, **Then** only matching entries are shown.
3. **Given** a filter is active, **When** the manager downloads the log, **Then** the downloaded JSON contains the entries matching that filter in the same shape as the screen.
4. **Given** a log entry is older than 30 days, **When** log retention is applied, **Then** that entry is no longer available.
5. **Given** request details include the bearer credential, **When** the request is recorded or displayed, **Then** the credential is redacted while other supported troubleshooting details remain available.

---

### User Story 6 - Keep company workspaces in sync (Priority: P2)

For a company that uses several Outline workspaces, lifecycle and profile changes made by the connected directory apply to that person's account in all company workspaces. Role and group assignments remain specific to each workspace.

**Why this priority**: A single offboarding action should not leave a person active in another workspace, while each workspace still needs control over its own access roles.

**Independent Test**: Connect one workspace, create matching accounts in another workspace that shares an allowed email domain, then change the person's profile and active state and verify account behavior in both workspaces.

**Acceptance Scenarios**:

1. **Given** workspaces share at least one allowed email domain with the connected workspace, **When** the directory changes a person's name, email, title, photo, or active state, **Then** matching accounts in those workspaces receive the change.
2. **Given** an IdP performs a user lookup or update using an account identifier from one of the company's workspaces, **When** the request is evaluated, **Then** the person can be found and updated across the company's workspaces.
3. **Given** the directory changes a person's role or group membership, **When** the change is applied, **Then** only the connected workspace's role and groups change.

---

### Edge Cases

- A request uses an unsupported filter or malformed field value; Outline returns a clear client error and does not partially apply the change.
- A request repeats an email address already linked to a different account or an external identifier already used in the workspace; Outline rejects the conflicting change without creating a duplicate or changing the wrong person.
- An IdP sends a boolean as a string, omits the email type, omits the PATCH path, sends a password field, or uses a full replacement request for an update; supported IdPs' documented request variants are accepted, and password values are ignored.
- A pushed group name exceeds the supported 255-character limit; the request is rejected with a clear error rather than silently changing the name.
- A person has no role mapping, has multiple mapped groups, or receives an unsupported role value; the documented role precedence applies and invalid role values do not silently grant a higher role.
- A person is reactivated before the IdP has sent current group memberships; prior memberships are not automatically restored, and memberships take effect when the IdP sends them.
- A rotated token is used before and after its one-hour overlap expires; it is accepted during the overlap and rejected afterward.
- An administrator's handover window is active for the deactivated person's integrations; interactive access ends immediately, while the person's API keys and OAuth app authorizations continue only for the 14-day handover period.
- A person has no corresponding account in another workspace or the workspace does not share an allowed email domain; no unrelated account is changed.
- The workspace is self-hosted with a single workspace; cross-workspace propagation has no effect beyond that workspace.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The service MUST support SCIM 2.0 user and group provisioning, including resource and schema discovery and the standard create, read, list, replace, patch, and delete operations required by supported IdPs. List reads MUST support filtering, paging, and selecting returned attributes.
- **FR-002**: The service MUST accept authenticated requests only for the workspace associated with the presented current token or its valid one-hour predecessor.
- **FR-003**: The service MUST support `userName eq`, `externalId eq`, `emails[type eq "work"].value eq`, and `id eq` filters for users and `displayName eq` and `id eq` filters for groups; unsupported filters MUST return an invalid-filter error.
- **FR-004**: The service MUST match a provisioned person to an existing account in the workspace by case-insensitive email before creating a new account, and MUST prevent duplicate account creation.
- **FR-005**: The service MUST require the user name and primary email to identify the same email address and use that address for the Outline account.
- **FR-006**: The service MUST apply directory-supplied name, email, title, and photo changes to the person's profile and MUST ignore supplied password values.
- **FR-007**: The service MUST suspend a person when the directory deactivates or deletes them and reactivate a suspended directory-managed person when the directory marks them active.
- **FR-008**: The service MUST retain suspended people's accounts and content; deactivation MUST NOT delete content.
- **FR-009**: The service MUST determine a directory-managed person's role from an explicit directory role first, otherwise the highest role mapped from their groups, otherwise the workspace's configured default role. Supported roles are Admin, Member, Viewer, and Guest, ordered from highest to lowest privilege for resolving multiple group mappings.
- **FR-010**: The service MUST allow an authorized directory manager to edit the default role and group-to-role mappings; mapping changes MUST be reflected for directory-managed people within one minute.
- **FR-011**: The service MUST make directory-managed profile fields and roles read-only in member settings and identify the managing IdP.
- **FR-012**: The service MUST synchronize IdP groups and membership changes into the connected workspace and MUST prevent directory-created groups from being renamed or manually edited there.
- **FR-013**: The service MUST send a welcome message when Directory Sync creates or reactivates an account. Its Get started link MUST allow the person to sign in directly, work across multiple devices for seven days, and expire after that period.
- **FR-014**: The service MUST send an email-change message to the person's new address when the directory changes their account email.
- **FR-015**: Deactivation MUST end the person's interactive web and collaboration access immediately. Their API keys and OAuth app authorizations MUST remain usable for a 14-day handover period and stop working afterward unless reassigned.
- **FR-016**: The service MUST notify workspace admins daily about credentials and authorizations in their handover period and provide a way to reassign them.
- **FR-017**: For workspaces sharing an allowed email domain with the connected workspace, the service MUST apply a person's deactivation, reactivation, and profile changes to matching accounts with the same email. It MUST keep role and group changes local to the connected workspace.
- **FR-018**: User lookups and updates MUST accept account identifiers associated with any of the company's workspaces; email lookups MUST search the connected workspace first and then the other matching workspaces.
- **FR-019**: The service MUST record each provisioning request's time, method, path, result, duration, request and response details, with authentication credentials redacted from log access.
- **FR-020**: Authorized admins and directory managers MUST be able to filter synchronization history by result, method, resource, email, or external identifier and download the matching entries as JSON.
- **FR-021**: Synchronization history MUST be retained for 30 days.
- **FR-022**: Workspace admins MUST be able to enable or disable Directory Sync and grant or remove directory-management permission for individual members.
- **FR-023**: Admins and directory managers MUST be able to select an IdP, generate and rotate its token, copy the service address, configure roles, and inspect connection status without giving directory managers access to unrelated administrative settings.
- **FR-024**: The service MUST accept the documented request variations used by Okta, Microsoft Entra ID, JumpCloud, and OneLogin, including string booleans, omitted PATCH paths, omitted email types, password attributes, and replacement updates.
- **FR-025**: The service MUST support provisioning at the scale of a directory with 9,000 assigned people and recurring identity checks without capacity-related provisioning failures.
- **FR-026**: Turning Directory Sync off MUST revoke its token and stop future provisioning while preserving current account state and restoring editability of directory-managed fields in member settings.
- **FR-027**: The connection overview MUST show provisioned-person and group counts, the time of the most recent request, and errors from the last 24 hours.
- **FR-028**: Cloud Directory Sync MUST be available to Business and Enterprise workspaces when enabled for rollout; self-hosted installations MUST be able to use it unless the installation disables the feature.

### Key Entities *(include if feature involves data)*

- **Directory connection**: A workspace's link to one IdP, including its selected provider, access credential state, default role, role mappings, and recent synchronization activity.
- **Directory-managed person**: An Outline account linked to a directory identity, with an external identifier, managed profile attributes, role, active state, and group memberships.
- **Directory group**: A group supplied by an IdP, including its display name and membership as synchronized into one workspace.
- **Directory manager**: A workspace member granted permission by an admin to configure and troubleshoot Directory Sync without receiving broader admin rights.
- **Synchronization log entry**: A record of one provisioning request and its outcome, with sensitive authentication credentials redacted and a 30-day retention period.
- **Integration credential handover**: The 14-day period after deactivation during which the person's API keys and OAuth app authorizations remain available for reassignment.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: After an IdP deactivation request, a person's interactive Outline access is blocked in a median of under 5 seconds and in 99% of cases within 60 seconds.
- **SC-002**: 30% of Business and Enterprise workspaces with more than 100 members connect a directory within 90 days of general availability.
- **SC-003**: Okta, Microsoft Entra ID, JumpCloud, and OneLogin each pass their published SCIM provisioning validation before general availability.
- **SC-004**: Support tickets tagged for offboarding decrease by 60% quarter over quarter after general availability.
- **SC-005**: At least 90% of directory managers in task-based validation can complete connection setup, inspect a failed request, and download matching diagnostic entries without help from an administrator.
- **SC-006**: A company provisioning up to 9,000 assigned people can complete recurring directory checks without capacity-related failed provisioning requests.

## Assumptions

- The product uses SCIM 2.0 as the standard directory provisioning contract and supports Okta, Microsoft Entra ID, JumpCloud, and OneLogin at launch.
- The default role is Member across plans unless an authorized manager changes it; the PRD's Enterprise Viewer default question is resolved in favor of the existing stated default.
- When group mappings assign multiple roles, privilege order is Admin, Member, Viewer, then Guest.
- Reactivation restores the account but does not automatically restore group memberships removed or made stale during deactivation. Memberships follow the next group updates sent by the IdP.
- The “Managed by” badge and read-only managed fields appear in member settings; profile-page badges for other members are not included in this release.
- IdP group names over 255 characters are rejected with an actionable error rather than truncated.
- The service uses matching allowed email domains to identify the company's workspaces. Accounts in those workspaces are matched by the same email; unmatched accounts are left unchanged.
- Directory managers retain their existing workspace role and gain only Directory Sync management access. Admins control the Directory Sync feature toggle and directory-manager grants.
- The directory-manager usability outcome is measured in task-based validation, with 90% unaided completion as the success threshold.
- Deactivation immediately blocks interactive use. API keys and OAuth authorizations are the explicit exception and remain available only for the stated 14-day handover window.
- Troubleshooting logs preserve request and response details needed to diagnose provisioning, but redact bearer credentials and other authentication secrets.
- The feature does not delete user content, synchronize changes back to an IdP, introduce custom attribute mappings beyond the listed profile and role fields, change existing SSO methods, or create an organization object.
- Cloud availability is limited to Business and Enterprise plans and follows the Directory Sync rollout flag; self-hosted installations can use the feature unless it is disabled by configuration.
