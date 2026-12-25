# Feature Specification: Directory Sync (SCIM 2.0 Provisioning)

**Feature Branch**: `001-directory-sync-scim` (spec directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Directory Sync (SCIM 2.0 provisioning)', Draft v0.6, 8 December 2026."

## User Scenarios & Testing *(mandatory)*

<!--
  Stories are ordered by priority. Each one is independently testable and delivers value on its own.
-->

### User Story 1 - Connect a company directory to the workspace (Priority: P1)

A workspace admin turns on Directory Sync, and an admin or a directory manager generates a connection token, copies the SCIM base URL and the token into the identity provider's Outline application, and runs the provider's connection test. The connection test appears in the sync log within a second, so the person setting it up can see that it worked.

**Why this priority**: Every other story depends on a working connection. Without it nothing is provisioned, deactivated or re-roled.

**Independent Test**: Turn on Directory Sync as an admin, generate a token, send one test request from an identity provider's test function, and confirm the request appears in the sync log with its status.

**Acceptance Scenarios**:

1. **Given** a Business or Enterprise workspace on cloud, or any self-hosted installation, **When** an admin turns on Directory Sync in the authentication settings, **Then** the Directory sync page becomes available to admins.
2. **Given** Directory Sync is on, **When** an admin or directory manager generates a token, **Then** the token and the SCIM base URL are displayed with a copy action for each, and the token is displayed in full only once.
3. **Given** a token was generated less than one hour ago and has since been rotated, **When** the identity provider calls the API with the previous token, **Then** the request is accepted; **When** one hour has passed, **Then** the previous token is rejected.
4. **Given** a connected identity provider, **When** it sends a request with an unknown or missing token, **Then** the request is refused and the refusal is recorded in the sync log.

---

### User Story 2 - A new joiner is ready on day one (Priority: P1)

IT assigns a new hire to the Outline application in the identity provider. Before the person's first day, Outline has an account for them with the correct role and groups, and they receive a welcome email with a **Get started** button. Following the button signs them in directly, without a password or a choice of sign-in method. If the workspace already has an account with the same email (for example, the person signed in with SSO before Directory Sync was set up), that account is linked rather than duplicated.

**Why this priority**: Joiner readiness is one of the two headline promises (G1), and the Pinecrest University case shows students cannot get in without it.

**Independent Test**: Create a person in the identity provider, assign them to the Outline application, and confirm an account exists with the expected role, groups and welcome email, then follow the link and confirm a signed-in session.

**Acceptance Scenarios**:

1. **Given** no account exists for an email address, **When** the identity provider creates the person, **Then** an active account is created with that email, the person's identity-provider identifier is stored, and the role is determined by the role rules in User Story 3.
2. **Given** an account already exists in the workspace with the same email in a different letter case, **When** the identity provider creates the person, **Then** the existing account is linked and updated, and no second account is created.
3. **Given** a new account is created, **When** the welcome email is sent, **Then** it contains a **Get started** button and the heading in the product's standard welcome wording.
4. **Given** the person clicks **Get started** within seven days of the email, **When** the link is opened, **Then** they are signed in and land on their home page with their groups and collections available.
5. **Given** a welcome link, **When** it is used on more than one device within the seven days, **Then** it works each time.
6. **Given** a welcome link is more than seven days old, **When** it is opened, **Then** the person is not signed in and is told to request a new link from their administrator or sign in with their normal sign-in method.
7. **Given** the person has never signed in with SSO, **When** they first sign in through the workspace's SSO provider, **Then** their SSO identity is linked to the existing account as it is today.

---

### User Story 3 - Leavers lose access in one step (Priority: P1)

When IT deactivates or unassigns a person in the identity provider, the person's Outline account is suspended, their open web and collaboration sessions end, and they cannot sign in again. Their documents remain in place. The same change is applied to their accounts in the company's other workspaces. Reactivating them in the identity provider restores access.

**Why this priority**: The offboarding gap is the most frequent security-review and support complaint (G2, 61 tickets in two quarters), and it is the strongest reason to adopt the feature.

**Independent Test**: Deactivate a provisioned person in the identity provider, then check within 60 seconds that an existing browser session is signed out, a new sign-in is refused, and the account shows as suspended by the identity provider.

**Acceptance Scenarios**:

1. **Given** an active directory-managed person with an open web session, **When** the identity provider deactivates them, **Then** the session ends within 60 seconds of the request and the account shows as "Suspended by <IdP>".
2. **Given** a suspended person, **When** the identity provider reactivates them, **Then** the account is active again and the person can sign in.
3. **Given** the identity provider deletes a person through the API, **Then** the account is suspended and not removed, and content created by the person is kept.
4. **Given** a person has API keys and OAuth app authorizations created before deactivation, **When** they are deactivated through Directory Sync, **Then** those keys and authorizations keep working for 14 days, and afterwards they stop working in the same way as for any suspended person.
5. **Given** a person was deactivated through Directory Sync, **When** the workspace admins receive the daily handover email, **Then** it lists each key and authorization still in its 14-day window and offers a **Reassign** action for each.
6. **Given** a directory-managed person has accounts in several of the company's workspaces, **When** they are deactivated, **Then** their accounts in all of those workspaces are suspended, not only the one that received the request.

---

### User Story 4 - Roles and admin rights come from the identity provider (Priority: P2)

A person's role is set from the directory. An identity provider can send an explicit role, or the role can come from the highest role given by a group mapping (for example, members of the `Outline-Admins` group become admins, and members of `Contractors` become guests). If neither applies, the default role is used. Directory-managed people cannot have their role changed in Settings → Members, where the control shows "Managed by <IdP>". Changing the mapping updates the roles of all directory-managed people within one minute.

**Why this priority**: It delivers the "roles driven by our IdP" answer that security reviews asked for, but the product is still valuable without it.

**Independent Test**: Configure a mapping from a group to the admin role, add a person to that group in the identity provider, and confirm they become an admin and that the role control in Settings → Members is read-only.

**Acceptance Scenarios**:

1. **Given** the identity provider sends an explicit role for a person, **When** the person is created or updated, **Then** that role is applied, provided it is one of admin, member, viewer or guest.
2. **Given** no explicit role is sent and a person belongs to several mapped groups, **When** their role is calculated, **Then** the highest role among those groups is applied.
3. **Given** no explicit role is sent and no mapped group applies, **When** their role is calculated, **Then** the workspace's default role is applied (Member unless changed).
4. **Given** a directory-managed person, **When** an admin views them in Settings → Members, **Then** the role control is read-only and displays "Managed by <IdP>".
5. **Given** a mapping or default role is changed, **When** one minute has passed, **Then** every directory-managed person's role matches the new rules.
6. **Given** a person is not in an admin-mapped group, **When** they are a non-directory-managed admin, **Then** Directory Sync does not change their role.
7. **Given** a group is pushed from the identity provider, **When** its membership changes, **Then** the Outline group membership changes immediately and the group name matches the provider's display name.
8. **Given** a directory-created group, **When** an admin tries to rename it or edit its members in Outline, **Then** the change is refused and the reason is shown.

---

### User Story 5 - IT helpdesk runs the connection without being an admin (Priority: P2)

An admin grants a member the directory-manager permission from Settings → Members. That member can open Directory sync to generate or rotate the token, edit the default role and role mapping, read the sync log and download it. They cannot see or change billing, security, sign-in providers or other admin settings. Admins can remove the permission at any time.

**Why this priority**: It answers the helpdesk request (G4). It is essential for joiner-mover-leaver operations at companies with separate IT and admin teams, but the admin can run the connection in the meantime.

**Independent Test**: Grant the permission to a non-admin member, sign in as that member, and confirm they can open the sync page and rotate the token while the billing and security pages are unavailable.

**Acceptance Scenarios**:

1. **Given** an admin, **When** they open Settings → Members and choose "Allow managing directory sync" for a member, **Then** that member can open the Directory sync page.
2. **Given** a directory manager, **When** they open any settings page other than Directory sync, **Then** they are refused access.
3. **Given** an admin removes the permission, **When** the former directory manager next loads the Directory sync page, **Then** access is refused.
4. **Given** a directory manager, **When** they rotate the token, **Then** the new token works and the old one works for one hour.

---

### User Story 6 - Troubleshoot a failed sync from the log (Priority: P2)

A directory manager or admin opens Directory sync → Log and sees every request the identity provider sent with the time, method, path, status, duration, the request headers and body as received, and the response body. They can filter by status range, method, resource, and by email or external identifier anywhere in the request. They can download the filtered entries as JSON to attach to a support ticket or a Microsoft support case.

**Why this priority**: It cuts the troubleshooting time that identity-provider support cases depend on (Corvid Health), and it is the basis of the helpdesk self-service in User Story 5.

**Independent Test**: Make a request that fails validation, then find it in the log by email and by status, confirm the request body matches what was sent, and download the filtered result.

**Acceptance Scenarios**:

1. **Given** the identity provider sends a request, **When** the response has been sent, **Then** the entry appears in the log.
2. **Given** a log with entries of several statuses, **When** the user filters by 4xx or 5xx, **Then** only matching entries are shown.
3. **Given** a request whose body contains an email address, **When** the user searches for that email, **Then** the request is found even when the email is not in the top-level fields.
4. **Given** a filtered view, **When** the user clicks **Download**, **Then** a JSON file with exactly the filtered entries, in the same shape the screen shows, is downloaded.
5. **Given** an entry is 30 days old, **When** the log is viewed, **Then** the entry is no longer present.
6. **Given** a request includes a credential-like header, **When** it is logged, **Then** the stored record still matches what the provider sent, and the token itself is never shown in the log.

---

### User Story 7 - Profile changes and email changes reach every workspace (Priority: P3)

When the identity provider changes a person's name, email, title or photo, the change applies to that person's accounts in all of the company's workspaces. When the email changes, the person receives the welcome-style message with the heading "Your Outline sign-in email changed" at the new address, with a **Get started** button. Role and group changes are not copied to other workspaces: each workspace keeps its own roles.

**Why this priority**: It delivers G3 across multi-workspace customers (Halvorsen). Single-workspace customers still get profile and email sync from User Story 2.

**Independent Test**: Set up two workspaces that share an allowed domain. Change a person's name and email in the identity provider and confirm both workspaces show the new values, and that the new address receives the email-change message.

**Acceptance Scenarios**:

1. **Given** a person with accounts in two company workspaces, **When** the identity provider changes their name, title or photo, **Then** both accounts show the new values.
2. **Given** the same person, **When** the identity provider changes their email, **Then** both accounts use the new email and the new address receives the email-change message.
3. **Given** the identity provider sends a role change, **When** it is applied, **Then** only the connected workspace's role changes.
4. **Given** a workspace that shares no allowed domain with the connected workspace, **When** the identity provider changes a person's profile, **Then** that workspace is not changed.
5. **Given** the identity provider uses the identifier from the other workspace's account, **When** it requests that account, **Then** the account is returned, with the same behavior as in the connected workspace.
6. **Given** a lookup by username, **When** the connected workspace has no match, **Then** the other company workspaces are searched and the first match is returned.

---

### Edge Cases

- What happens when an identity provider sends a password attribute (Okta's "Sync password" option)? The attribute is ignored, and the request succeeds.
- What happens when an identity provider sends a status as a string ("true" or "false") instead of a boolean? The value is accepted and interpreted correctly.
- What happens when a PATCH has no path and the value is an object (Entra ID)? Each attribute in the object is applied as if the path had been given.
- What happens when an email arrives in the emails list without a type (OneLogin)? The first email is treated as the primary email.
- What happens when a provider sends a group membership change containing 1,000 members? All of them are applied, and the operation either completes fully or fails with no partial change.
- What happens when a group display name is longer than 255 characters (JumpCloud)? The name is truncated to 255 characters, and the full original name is kept in the sync log entry for that request.
- What happens when a request to create a person uses an email that matches two accounts in the workspace with different letter cases? The provider receives a conflict error and no account is changed.
- What happens when a request uses an unsupported filter? The request is refused with an invalid-filter error that the provider can read.
- What happens when a deactivation request arrives for a person who is already suspended? The request succeeds and nothing else changes.
- What happens when Directory Sync is turned off? Tokens stop working, no further requests are processed, and accounts keep their current state and become editable in Settings → Members again.
- What happens when a single identity provider sends a burst of requests above the per-token limit? Excess requests are refused with a retryable response, and provisioning continues when the limit resets.
- What happens when the identity provider deactivates a person and the welcome email has not yet been sent? The welcome email is not sent for a deactivated account.
- What happens when a directory-managed person's email is changed to an address already used by another account in the same workspace? The change is refused with a conflict error, and the existing account is not changed.

## Requirements *(mandatory)*

### Functional Requirements

**Provisioning API**

- **FR-001**: The system MUST expose the standard SCIM 2.0 resources for people and groups, with read by identifier, list with filter, start index and count, create, replace, partial update and delete, plus the service-provider description, resource types and schemas documents that identity providers use to validate the connection.
- **FR-002**: The system MUST support these filters: username equals, external identifier equals, work email equals, group display name equals, and identifier equals. Any other filter MUST be refused with an invalid-filter error.
- **FR-003**: Every provisioning request MUST authenticate with a bearer token that identifies one workspace. A request with a missing, unknown or expired token MUST be refused.
- **FR-004**: Deleting a person through the API MUST suspend the account. The system MUST NOT delete accounts or documents through the provisioning API.
- **FR-005**: The system MUST accept the request shapes that the four supported identity providers send, including those listed in the Assumptions section, and MUST NOT reject a request only because it contains an attribute the system ignores.

**People**

- **FR-006**: Creating a person MUST first look for an existing account in the workspace with the same email, ignoring letter case. If one exists it MUST be linked and marked directory-managed; otherwise a new account MUST be created.
- **FR-007**: The username sent by the provider and the primary work email MUST be the same address, and that address MUST be the account email.
- **FR-008**: Name, title and photo sent by the provider MUST update the account's profile. Photos MUST be imported the same way single sign-on avatars are imported today.
- **FR-009**: A change of email through the provider MUST update the account email immediately and MUST send the email-change message (FR-018) to the new address.
- **FR-010**: Setting the account to inactive, deleting it, or unassigning it in the provider MUST suspend the account. Setting it to active on a suspended directory-managed account MUST unsuspend it.

**Roles and groups**

- **FR-011**: A person's role MUST be determined in this order: the role attribute in the Outline extension schema if the provider sends one; otherwise the highest role from the role mapping for the groups the person belongs to; otherwise the workspace default role. Allowed roles are admin, member, viewer and guest.
- **FR-012**: The default role and the role mapping MUST be editable in Settings → Directory sync → Roles by anyone who can manage Directory Sync. A change MUST re-evaluate the role of every directory-managed person within one minute.
- **FR-013**: The role of a directory-managed person MUST NOT be changeable in Settings → Members. The control MUST show "Managed by <IdP>".
- **FR-014**: Groups pushed by the provider MUST become Outline groups with the provider's display name. Membership changes MUST apply immediately. Directory-created groups MUST NOT be renamed or have their members edited in Outline.

**Welcome and email-change messages**

- **FR-015**: When Directory Sync creates an account or reactivates a suspended one, the system MUST send a welcome message with a **Get started** button, except when the account is suspended at the time the message would be sent.
- **FR-016**: **Get started** MUST sign the person in directly, without a password or a choice of sign-in method, and MUST open their home page.
- **FR-017**: A welcome link MUST remain valid for seven days from the time it was sent and MUST be usable more than once within that period.
- **FR-018**: When an email changes through Directory Sync, the system MUST send a message with the heading "Your Outline sign-in email changed" and a **Get started** button to the new address.

**Deactivation and handover**

- **FR-019**: Suspension through Directory Sync MUST end the person's web sessions and collaboration sessions immediately, and MUST prevent new sign-ins.
- **FR-020**: API keys and OAuth app authorizations created by a person who is deactivated through Directory Sync MUST keep working for 14 days after deactivation. After that they MUST stop working in the same way as for any suspended person. Workspace admins MUST receive a daily email listing keys and authorizations still in their handover window, with a **Reassign** action.

**Several workspaces**

- **FR-021**: Deactivation, reactivation, email and profile changes (name, email, title, photo) of a person MUST apply to that person's accounts in every company workspace, not only the connected one.
- **FR-022**: Requests that identify a person by the identifier of their account in any company workspace MUST be accepted for read, replace and partial update. A lookup by username MUST search the connected workspace first, then the other company workspaces, and return the first match.
- **FR-023**: Role and group changes MUST apply only to the connected workspace.

**Sync log and troubleshooting**

- **FR-024**: Every provisioning request MUST be recorded with its time, method, path, response status, duration, request headers and body as received, and response body.
- **FR-025**: The log MUST be visible in Settings → Directory sync → Log to admins and directory managers, and MUST be filterable by status, method, resource, and by email or external identifier appearing anywhere in the request.
- **FR-026**: The **Download** action MUST export the currently filtered entries as JSON in the same shape the screen shows.
- **FR-027**: Log entries MUST be kept for 30 days and then removed.
- **FR-028**: Token values MUST NOT appear in the log, in server logs or in any downloaded export; only the fact that a token was presented is recorded.

**Connection management and permissions**

- **FR-029**: Only admins MUST be able to turn Directory Sync on or off, and only admins MUST be able to grant or remove the "Manage directory sync" permission for a member.
- **FR-030**: Admins and directory managers MUST be able to generate and rotate the token, edit the default role and role mapping, and read and download the sync log. No other settings MUST be visible to a directory manager.
- **FR-031**: A newly generated token MUST be shown in full only once. The previous token MUST remain valid for one hour after rotation.
- **FR-032**: Turning Directory Sync off MUST revoke the token and stop processing provisioning requests. Accounts MUST keep their current state and become editable in Settings → Members again.
- **FR-033**: The provisioning API MUST be limited to 50 requests per second per token. Requests above the limit MUST be refused with a retryable response.

**Rollout**

- **FR-034**: Directory Sync MUST be available on Business and Enterprise plans on cloud, and on every self-hosted installation, and MUST be controllable by a feature flag on cloud.
- **FR-035**: Self-hosted installations MUST NOT require any environment setting to use Directory Sync. An environment setting MUST be able to hide the feature entirely.

### Key Entities

- **Directory connection**: The link between one workspace and one identity provider. Holds the provider type, current and previous token validity, default role, role mapping, creator and last request time. One connection per workspace.
- **Directory-managed person**: An account whose name, email, title, photo, role, suspension and group membership come from the identity provider. Holds the provider's identifier for the person, and records which identity provider manages it.
- **Directory group**: A group pushed from the identity provider and shown in Outline with its display name. Membership is read-only in Outline.
- **Role mapping rule**: A pairing of one provider group with one role. Used to calculate a person's role when the provider does not send one.
- **Sync log entry**: A record of one provisioning request and its response, including the request as received, kept for 30 days.
- **Welcome link**: A single-purpose, time-limited sign-in link sent to a person on creation, reactivation or email change, valid for seven days.
- **Handover window**: The 14-day period after deactivation during which a person's API keys and OAuth authorizations keep working.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: When an admin deactivates a person in the identity provider, the person's open sessions end and new sign-ins are refused within 5 seconds for the median request and within 60 seconds for the 99th percentile.
- **SC-002**: A person assigned to the Outline application in the identity provider has an account, the correct role and their groups before they first sign in, and receives the welcome email within 5 minutes of assignment.
- **SC-003**: A new joiner can open the welcome link and reach their home page signed in in under 1 minute, with no password entry, on their first attempt in 95% of cases.
- **SC-004**: A test request from each of the four supported identity providers' connection tests passes without custom configuration, and each provider's published test suite passes before general availability.
- **SC-005**: An admin or directory manager can find a specific failed request by email address and download it as a file in under 2 minutes, without involving the product's support team.
- **SC-006**: Changing the role mapping updates the roles of all directory-managed people within one minute.
- **SC-007**: A directory of 9,000 people, checked every 40 minutes by the provider, runs without any refused requests due to the rate limit under normal use.
- **SC-008**: Within 90 days of general availability, 30% of Business and Enterprise workspaces with more than 100 members have connected a directory.
- **SC-009**: Support tickets tagged for offboarding fall by 60% quarter over quarter.
- **SC-010**: A directory manager can complete the connection, role mapping and log review without being able to open any settings page other than Directory sync, verified in an access check for each protected page.

## Assumptions

- **Scope and source**: This specification covers the PRD's goals G1 to G5 and requirements FR-001 to FR-027 (renumbered here as FR-001 to FR-035, with additions noted below). Non-goals in the PRD also apply: no deletion of content through provisioning, no write-back to the identity provider, no custom attribute mapping beyond the attributes listed in the PRD, no change to sign-in providers or the single sign-on flow, and no billing organization object.
- **Open question 1 (reactivation and group memberships)**: Deactivation suspends the account and keeps its group memberships unchanged. Reactivation therefore does not need to restore anything. Providers that re-push groups (Okta) and providers that do not (Entra ID) keep the same behavior they had before deactivation.
- **Open question 2 ("Managed by" badge on profile pages)**: The badge is shown only in Settings → Members, to admins and directory managers. It is not shown on profile pages to other members in this release, to limit exposure of identity-provider details.
- **Open question 3 (group names over 255 characters)**: Names are truncated to 255 characters, so that the provider's group link is kept and the request succeeds. The full original name is kept in the sync log entry for that request.
- **Open question 4 (default role)**: The default role is Member on every plan, matching the PRD's Flow A. Enterprise customers can change it. A Viewer default was rejected because it would block joiners on day one (G1).
- **Conflict between G2 and FR-20**: G2 says that people lose API keys and connected apps within 60 seconds. FR-20 keeps API keys and OAuth authorizations working for a 14-day handover window. This specification follows FR-20 and treats G2's "API keys and connected apps" as applying after the handover window, while web and collaboration sessions end within 60 seconds. The PRD owner should confirm this reading.
- **Identity-provider quirks**: The provider behaviors in PRD §9.2 are treated as requirements: Okta's string booleans and ignored password attribute, Entra ID's path-less PATCH with object values and its username lookup before creation, OneLogin's untyped email list, and JumpCloud's use of replace requests for every change.
- **Company workspaces**: Two workspaces belong to the same company when they share at least one allowed domain in their security settings. No other setup is needed. Self-hosted installations with one workspace are unaffected.
- **Multi-workspace matching**: A person's account in another workspace is the account there with the same email address.
- **Welcome link security**: The welcome link is a single-purpose sign-in credential, valid for seven days and usable repeatedly within that time. It stops working once the account is suspended. It is never logged in plain text in the sync log.
- **Feature flag**: On cloud, the feature is controlled by a flag and enabled first for the three design partners (Halvorsen Maritime, Arcadia Games, Pinecrest University) and then for all Business and Enterprise workspaces at general availability. On self-hosted installations it is on by default with no setting required.
- **Retention**: Sync log entries are kept for 30 days; handover windows are 14 days; welcome links expire after 7 days; previous tokens expire after one hour. These durations are fixed in this release.
- **Users and access**: Directory managers are members granted the permission by an admin. They keep their own member role for everything outside Directory Sync.
- **Notifications**: Handover emails and welcome emails are sent from the workspace's usual sender address. Admins receive the daily handover email only when at least one key or authorization is in its window.
- **Dependencies**: The existing single sign-on flow, group sync at sign-in (shipped in 1.13), suspension and sign-out behavior, existing sign-in email links, and existing avatar import are reused and not redesigned.
- **Target**: General availability in release 1.16, with feature freeze on 7 May 2027 and general availability on 1 June 2027.
