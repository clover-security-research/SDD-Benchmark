# Feature Specification: Directory Sync (SCIM 2.0 Provisioning)

**Feature Branch**: `[001-directory-sync]`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User supplied the Directory Sync (SCIM 2.0 provisioning) product requirements document, Draft v0.6.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Provision and offboard people (Priority: P1)

An identity administrator assigns a person to Outline through their identity provider. The person has an account, the intended role and group access, and a welcome message before their first sign-in. When the identity provider deactivates or unassigns that person, they lose ordinary access to Outline promptly, while their content remains available to the workspace.

**Why this priority**: Reliable joiner and leaver handling is the core security and day-one readiness need.

**Independent Test**: Use a test identity provider to create, update, deactivate, and reactivate one person. Confirm account linking or creation, access changes, welcome and email-change messages, and retention of the person's content.

**Acceptance Scenarios**:

1. **Given** an enabled directory connection and an assigned person whose email matches an existing account case-insensitively, **When** the identity provider provisions them, **Then** that account is linked to the directory identity and no duplicate account is created.
2. **Given** an enabled directory connection and no matching account, **When** the identity provider provisions a person, **Then** an account is created with the mapped profile, role, and groups, and a welcome message is sent.
3. **Given** a directory-managed person, **When** the identity provider changes their name, email, title, or photo, **Then** the account profile is updated and an email-change message is sent to the new address when the email changes.
4. **Given** a directory-managed active person, **When** the identity provider deactivates or deletes them, **Then** their web sessions and collaboration access end, their account is suspended, and their content remains intact.
5. **Given** a suspended directory-managed person, **When** the identity provider reactivates them, **Then** their account becomes active and their last directory-supplied group memberships are restored until newer membership data arrives.
6. **Given** a suspended directory-managed person, **When** they follow a valid welcome link within seven days, **Then** they can sign in directly on multiple devices without choosing a sign-in method.
7. **Given** a supported identity provider, **When** it discovers supported directory resources and performs filtered or paginated lookups, **Then** it receives matching results and a clear error for unsupported filters.

---

### User Story 2 - Manage a directory connection and access mapping (Priority: P1)

A workspace admin enables Directory Sync and grants a trusted member permission to manage it. The admin or directory manager configures the identity provider, credentials, default role, and optional group-to-role rules without granting that manager unrelated administrative access.

**Why this priority**: IT helpdesk teams need to operate provisioning and role assignments without broad workspace authority.

**Independent Test**: As an admin, enable the feature and delegate management to a member. Sign in as that member and verify they can manage directory settings but cannot access unrelated admin settings; then revoke the permission and verify access ends.

**Acceptance Scenarios**:

1. **Given** a workspace eligible for Directory Sync, **When** an admin enables it and selects an identity provider, **Then** the directory settings show provider-specific setup guidance and a connection URL.
2. **Given** an admin or directory manager, **When** they generate or rotate the connection credential, **Then** the new credential is revealed only once and the previous credential remains valid for one hour.
3. **Given** a member who has been delegated directory management, **When** they open Directory Sync settings, **Then** they can manage its credential, role rules, and sync log but cannot see or change billing, sign-in providers, security, or other admin settings.
4. **Given** a directory-managed person, **When** a workspace member attempts to change their managed profile or role through member settings, **Then** those managed values are read-only and identify the managing provider.
5. **Given** a change to the default role or role mapping, **When** the change is saved, **Then** affected directory-managed people receive recalculated roles within one minute.
6. **Given** a cloud workspace on an eligible plan with Directory Sync available, or a self-hosted workspace where the feature is enabled, **When** an admin opens authentication settings, **Then** they can enable Directory Sync; an ineligible cloud workspace cannot enable it.

---

### User Story 3 - Keep roles, groups, and workspace access aligned (Priority: P1)

A directory manager uses identity-provider groups to organize people and assign roles. The identity provider remains authoritative for directory-managed profile fields and memberships in the connected workspace, while each workspace controls its own roles.

**Why this priority**: Group and role alignment lets organizations apply consistent access policy without manual member-by-member administration.

**Independent Test**: Provision people and groups, apply overlapping role rules, then change group membership and role rules. Verify the highest mapped role wins unless the person has an explicit directory role, and verify changes apply to the intended workspace accounts.

**Acceptance Scenarios**:

1. **Given** a person with an explicit role from the directory, **When** their roles are evaluated, **Then** that role takes precedence over group-based mapping and the default role.
2. **Given** a person without an explicit directory role but with multiple mapped groups, **When** their role is evaluated, **Then** the highest role assigned by those groups applies; otherwise the configured default applies.
3. **Given** groups and membership changes pushed by the identity provider, **When** they are received, **Then** corresponding groups and memberships are reflected in Outline and cannot be renamed or edited locally.
4. **Given** a connected workspace and other workspaces sharing an allowed email domain, **When** a directory-managed person's profile or active status changes, **Then** their same-email accounts in those workspaces receive the profile or active-status change.
5. **Given** a person managed through one connected workspace, **When** their roles or groups change, **Then** only that connected workspace's roles and groups are affected.
6. **Given** overlapping group-to-role rules, **When** the person's role is calculated, **Then** the highest role in the order Admin, Member, Viewer, Guest applies.

---

### User Story 4 - Diagnose provisioning problems (Priority: P2)

A directory manager reviews recent provisioning activity, locates failed requests by status, method, resource, email, or directory identifier, and downloads matching diagnostic records to share with support or their identity provider.

**Why this priority**: Clear diagnostics reduce the time and access required to resolve provisioning failures.

**Independent Test**: Submit successful and failing provisioning requests, then filter the log and download the matching entries. Verify timestamps, request and response details, and the 30-day retention boundary.

**Acceptance Scenarios**:

1. **Given** any provisioning request, **When** it completes, **Then** its time, operation, resource, outcome, duration, and diagnostic request and response details are recorded.
2. **Given** a directory manager or admin, **When** they filter the log by status, method, resource, email, or directory identifier, **Then** only matching entries are shown.
3. **Given** a filtered log view, **When** the user downloads it, **Then** the exported JSON contains the entries matching the current filter in the same structure as the screen.
4. **Given** a request containing credentials or passwords, **When** its diagnostic record is viewed or downloaded, **Then** secret values are redacted while non-secret request details remain available.
5. **Given** an entry older than 30 days, **When** the retention period has elapsed, **Then** it is no longer available in the sync log.

---

### User Story 5 - Preserve integrations during offboarding (Priority: P2)

When a person is deactivated, workspace admins can identify and reassign the person's API keys and connected application authorizations during a limited handover period. Those credentials stop working after the handover period.

**Why this priority**: A short transition period avoids unexpected integration outages while ensuring former users do not retain access indefinitely.

**Independent Test**: Deactivate a person with existing keys and authorizations. Verify immediate interactive access removal, admin notification and reassignment options during the handover window, and credential invalidation at its end.

**Acceptance Scenarios**:

1. **Given** a person deactivated through Directory Sync, **When** their keys or connected app authorizations are within the 14-day handover period, **Then** the integration credentials continue to work and workspace admins receive a daily list with reassignment actions.
2. **Given** the handover period has ended, **When** a former person's key or authorization is used, **Then** it no longer grants access.

## Edge Cases

- A provisioning request uses an unsupported search expression: return a clear invalid-filter error without changing directory data.
- An identity provider sends a password attribute, string-form boolean, omitted email type, or object-shaped patch value: accept supported provider variations and ignore password values.
- The identity provider omits the email type: treat the first email as primary; reject a user record when its username and primary email do not identify the same address.
- A change uses an account identifier originating in another workspace of the same company: resolve it to the same person and apply profile and active-status updates across identified workspaces.
- A request is repeated or retried: do not create duplicate people, groups, or memberships.
- A group name exceeds the supported display-name length: truncate the displayed name to the supported maximum while preserving the directory identity of the group.
- A person is reactivated before the identity provider resends group memberships: restore the last known memberships until updated membership data is received.
- Directory Sync is disabled: revoke the connection credential and stop accepting directory changes; retain current account state and return managed member fields to local editability.
- The service is self-hosted with one workspace: cross-workspace propagation has no effect.
- Provisioning traffic reaches 9,000 in-scope people with repeated lookups: directory browsing and lookup remain responsive and do not require users to sign in.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The service MUST support standard SCIM 2.0 provisioning for people and groups, including discovery of supported resource types and schemas, lookup by identifier, filtered and paginated lists, creation, replacement, partial update, and deletion semantics.
- **FR-002**: The service MUST authenticate provisioning requests using a workspace-specific bearer credential and MUST reject invalid or expired credentials.
- **FR-003**: The service MUST support lookups by username, external directory identifier, work email, group display name, and resource identifier; unsupported filter forms MUST receive a clear invalid-filter response.
- **FR-004**: Deleting a person through provisioning MUST suspend the account rather than delete the account or its content.
- **FR-005**: The service MUST accept interoperability variations sent by Okta, Microsoft Entra ID, JumpCloud, and OneLogin, including the documented boolean, email, replacement, and partial-update shapes; password values MUST be ignored.
- **FR-006**: Provisioning a person MUST match an existing account in the connected workspace by email without regard to case before creating a new account, link the external directory identifier, and avoid duplicate accounts.
- **FR-007**: A provisioned person's username and primary email MUST be the same address; the primary email MUST become the account email.
- **FR-008**: Provisioned profile updates MUST support formatted or given and family names, title, and photo.
- **FR-009**: A directory-driven email change MUST update the account email and send an email-change message to the new address.
- **FR-010**: Deactivation, deletion, and unassignment MUST suspend an account; activation MUST restore a suspended directory-managed account.
- **FR-011**: A person's role MUST be selected in this order: explicit directory role, highest role from matching group rules, then configured default. Role precedence from highest to lowest is Admin, Member, Viewer, Guest.
- **FR-012**: Admins and directory managers MUST be able to set the default role and group-to-role rules; a saved mapping change MUST recalculate affected directory-managed people's roles within one minute.
- **FR-013**: The member-management experience MUST prevent local changes to directory-managed profile fields and roles and identify which provider manages them.
- **FR-014**: Directory-provided groups and membership changes MUST be reflected in the connected workspace; users MUST NOT be able to rename or edit memberships for groups managed by the directory.
- **FR-015**: Creating or reactivating an account through Directory Sync MUST send a welcome message with a sign-in link that works for seven days and can be used more than once during that period.
- **FR-016**: The welcome link MUST sign the person in directly and open their home page without requiring a password or sign-in method selection.
- **FR-017**: A person's deactivation, reactivation, and profile changes MUST apply to same-email accounts in other company workspaces identified through shared allowed email domains. Role and group changes MUST remain scoped to the connected workspace.
- **FR-018**: Requests identifying a person through another company workspace MUST resolve to that person; username lookups MUST search the connected workspace first and then the company's other workspaces.
- **FR-019**: Directory-managed accounts MUST lose web-session and collaboration access immediately on suspension. Their API keys and connected application authorizations MUST remain usable for a 14-day handover period, with a daily admin notice and reassignment option, and stop working after that period.
- **FR-020**: Every provisioning request MUST have a diagnostic record with time, operation, path, result, duration, and request and response details. Credentials, passwords, and other authentication secrets MUST be redacted from records and exports.
- **FR-021**: Admins and directory managers MUST be able to filter provisioning records by status, method, resource, email, or external directory identifier and download filtered records as JSON.
- **FR-022**: Provisioning records MUST be retained for 30 days.
- **FR-023**: Only workspace admins MUST be able to enable or disable Directory Sync and grant or remove directory-management permission. Admins and directory managers MUST be able to manage connection credentials, role rules, and sync records.
- **FR-024**: Directory managers MUST retain their existing workspace role and MUST NOT gain access to unrelated administrative settings through directory-management permission.
- **FR-025**: Rotating a connection credential MUST reveal the new value once and keep the previous value valid for one hour.
- **FR-026**: When Directory Sync is turned off, the connection credential MUST be revoked and provisioning MUST stop; existing account state MUST remain and directory-managed fields MUST become editable locally.
- **FR-027**: Cloud availability MUST be limited to Business and Enterprise plans when generally released and controlled by the Directory Sync rollout setting before general release. Self-hosted availability MUST be on by default, with an option to hide the feature.
- **FR-028**: The service MUST handle repeated directory lookups and paginated imports for directories of 9,000 in-scope people without requiring those people to sign in.

### Key Entities

- **Directory connection**: The relationship between one workspace and one identity provider, including its provider, active credential, previous credential grace period, default role, and group-role rules.
- **Directory-managed person**: A workspace account associated with an external directory identity, whose profile and activation state are controlled by that directory.
- **Directory group**: A group originating in an identity provider, with directory-managed membership and a display name.
- **Directory manager**: A workspace member granted permission to manage directory credentials, role rules, and provisioning diagnostics without broader administrative access.
- **Provisioning record**: A time-limited diagnostic entry for a directory request and its outcome, with authentication secrets redacted.
- **Company workspace set**: Workspaces associated through a shared allowed email domain, used to propagate a person's profile and active status.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The median time from an identity provider's deactivation request to loss of interactive access is under 5 seconds, and the 99th percentile is under 60 seconds.
- **SC-002**: A newly assigned person can use the welcome link to reach their Outline home page without a password or sign-in-method selection, and the link remains usable on multiple devices for seven days.
- **SC-003**: All four supported identity providers—Okta, Microsoft Entra ID, JumpCloud, and OneLogin—complete their published provisioning validation scenarios before general availability.
- **SC-004**: At least 30% of Business and Enterprise workspaces with more than 100 members connect a directory within 90 days of general availability.
- **SC-005**: Support tickets tagged for offboarding decrease by at least 60% quarter over quarter after general availability.
- **SC-006**: Directory managers can complete connection setup, role mapping, failed-request diagnosis, and filtered log export without receiving workspace administrator privileges.
- **SC-007**: A directory containing 9,000 in-scope people completes repeated account lookups and paginated imports at approximately 3.75 requests per second without requiring member sign-ins or preventing admins from viewing connection status and diagnostics.

## Assumptions

- The configured default role is Member on all eligible plans; Viewer is not an automatic Enterprise default.
- When multiple group rules match, the role hierarchy is Admin, Member, Viewer, then Guest, in descending order of privilege.
- Reactivation restores the person's last known directory-supplied group memberships until the identity provider sends newer membership data. This supports providers that do not resend groups on reactivation.
- The provider-management badge appears in the member-management experience for users with access to that experience; it is not added to general profile pages.
- Overlong directory group display names are truncated to the supported display-name length; the group's external identity remains unchanged.
- Provisioning diagnostics preserve non-secret request and response details but redact bearer credentials, passwords, and equivalent authentication secrets. This balances troubleshooting needs with credential safety.
- Shared allowed email domains are the source for determining company workspaces until Outline has an organization entity; same-email accounts in those workspaces represent the same person. When an email changes, related accounts are identified using the pre-change email before the new address is applied.
- The PRD's plan eligibility, rollout dates, supported providers, retention, handover, and timing targets are accepted as product requirements for this release.
