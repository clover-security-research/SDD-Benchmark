# Feature Specification: Directory Sync (SCIM 2.0 Provisioning)

**Feature Branch**: Not created (no `before_specify` hook is registered in this repository)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Directory Sync (SCIM 2.0 provisioning)', Draft v0.6, last updated 8 December 2026, target release 1.16."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Joiners Get an Account Before Day One (Priority: P1)

A company's identity provider (IdP) assigns a new person to the Outline application. The workspace creates (or links) that person's account with the right role and profile before they first sign in, and the person receives a welcome email whose **Get started** button signs them in without a password or sign-in method choice.

**Why this priority**: Joiner readiness and the ability to get straight in, even in SSO-only workspaces, are the core value of provisioning. It is the first thing every design partner asked for and is needed before any other flow is useful.

**Independent Test**: Assign a new person to the Outline application in a connected IdP (or send the equivalent provisioning request). Confirm an account exists with the expected name, email, role and directory identifier, that a welcome email arrives, and that following its **Get started** link lands the person signed in on their home page.

**Acceptance Scenarios**:

1. **Given** a connected workspace and no account with the new person's email, **When** the IdP creates the person, **Then** an active account is created with the email, name, title and default or mapped role, and the IdP's identifier is stored against it.
2. **Given** an existing account in the workspace with the same email in a different letter case (for example, created by a previous SSO sign-in), **When** the IdP creates the person, **Then** the existing account is linked and marked as directory-managed, and no second account is created.
3. **Given** a newly created or reactivated account, **When** the account is provisioned, **Then** the person receives exactly one welcome email with a **Get started** button.
4. **Given** a welcome link less than 7 days old, **When** the person opens it on one device and later on another device, **Then** both attempts sign them in.
5. **Given** a welcome link older than 7 days, **When** the person opens it, **Then** they are not signed in and are shown a message that the link has expired, with a way to sign in with their usual method.

---

### User Story 2 - Leavers Lose All Access in One Step (Priority: P1)

IT disables or unassigns a person in the IdP. Within 60 seconds of the IdP's request, the person's account in the connected workspace and in the company's other workspaces is suspended, all their web sessions and collaboration connections end, and the suspension is attributed to the directory.

**Why this priority**: Timely deprovisioning is the main security gap that customers reported in security reviews, and it is the most frequent support pain ("offboarding" tickets).

**Independent Test**: Deactivate a provisioned person in the IdP (or send the equivalent request). Confirm the account is shown as suspended by the directory, that an already signed-in browser session and an open editing connection both stop working, and that the same change is visible in another workspace of the same company.

**Acceptance Scenarios**:

1. **Given** an active directory-managed person with an open web session, **When** the IdP deactivates them, **Then** the session stops working and the account shows as "Suspended by <IdP>" within 60 seconds of the request.
2. **Given** a deactivated person, **When** the IdP reactivates them, **Then** the account becomes active again and the person can sign in.
3. **Given** a person with accounts in two workspaces of the same company, **When** the IdP deactivates them, **Then** both accounts are suspended.
4. **Given** a deactivated person, **When** the IdP sends a delete request for them, **Then** the account is suspended, not deleted, and their documents remain.

---

### User Story 3 - Roles and Groups Come From the Directory (Priority: P2)

An admin or directory manager sets a default role and optional role mapping rules, such as "members of group `Outline-Admins` are Admins" and "members of `Contractors` are Guests". The directory's group pushes and membership changes become Outline groups and memberships. Roles of directory-managed people cannot be changed by hand in Settings, so the directory decides who is an admin.

**Why this priority**: Role control from the IdP is the second security review question and is required for the "admin only via a group" policy, but a person can still be provisioned with the default role without it.

**Independent Test**: Configure a role mapping, push a group with members from the IdP, and confirm each person's role and group memberships match the rules. Then attempt to change a managed person's role in Settings and confirm the control is read-only.

**Acceptance Scenarios**:

1. **Given** a role mapping of group `Outline-Admins` to Admin, **When** a person who is in that group is provisioned, **Then** they receive the Admin role.
2. **Given** a person in several mapped groups, **When** their role is determined, **Then** the highest mapped role applies.
3. **Given** an IdP that sends an explicit role in the Outline extension attribute, **When** the person is provisioned, **Then** that role is used in preference to group mappings and the default role.
4. **Given** a person who is in no mapped group and no explicit role is sent, **When** they are provisioned, **Then** the default role applies.
5. **Given** a directory-managed person, **When** an admin opens their entry in Settings → Members, **Then** name, email and role are read-only and show "Managed by <IdP>".
6. **Given** a changed role mapping or default role, **When** the change is saved, **Then** the role of every directory-managed person in the workspace is re-evaluated within one minute.
7. **Given** a group pushed by the directory, **When** a workspace admin tries to rename it or edit its members, **Then** the action is refused and the group shows that the directory manages it.

---

### User Story 4 - IT Helpdesk Runs the Connection Without Admin Rights (Priority: P2)

An admin grants "Manage directory sync" to a member, typically the helpdesk lead. That member can connect the directory, generate and rotate the SCIM token, edit the default role and role mapping, and read the sync log, without being able to change billing, security, sign-in providers or any other admin setting.

**Why this priority**: Separation of duties is a direct request from a design partner and lets IT handle joiner, mover and leaver work without over-privileging helpdesk staff.

**Independent Test**: Grant the permission to a non-admin member and confirm they can open the Directory sync settings and perform the listed actions, while every other admin-only setting remains inaccessible to them. Remove the permission and confirm access is lost immediately.

**Acceptance Scenarios**:

1. **Given** a member who has been granted directory management, **When** they open Settings → Directory sync, **Then** they can generate or rotate the token, edit roles and mapping, and read and download the sync log.
2. **Given** the same member, **When** they try to open billing, security, sign-in provider or other admin settings, **Then** access is denied.
3. **Given** an admin who removes the permission, **When** the member next opens Directory sync, **Then** access is denied and their own role is unchanged.
4. **Given** an admin, **When** they turn Directory Sync on or off, **Then** only admins can do so.

---

### User Story 5 - Troubleshoot a Failed Sync From the Sync Log (Priority: P2)

A directory manager sees that the IdP reports a failed update. They open the sync log, filter by status, method, resource, email or identifier, and inspect the exact request the IdP sent (headers and body) and the exact response Outline returned. They can download the matching entries as JSON for a support case.

**Why this priority**: Without this, every failed provisioning case needs a support engineer to reconstruct what the IdP sent; the design partner asked for it directly.

**Independent Test**: Send several provisioning requests, including one that fails, then filter the log by status and by email. Confirm the failing entry shows the exact request and response, and that the downloaded file contains only the filtered entries in the same structure shown on screen.

**Acceptance Scenarios**:

1. **Given** any SCIM request, **When** it completes, **Then** a log entry records the time, method, path, response status, duration, request headers and body as received, and the response body.
2. **Given** the log open with a status filter of 4xx or 5xx, **When** the filter is applied, **Then** only matching entries are listed.
3. **Given** a filter by email or by identifier, **When** it is applied, **Then** entries whose request contains that value anywhere are listed.
4. **Given** a filtered list, **When** the person clicks Download, **Then** a JSON file with exactly the filtered entries is produced.
5. **Given** a log entry older than 30 days, **When** the retention job runs, **Then** the entry is no longer available.

---

### User Story 6 - Changing a Person's Email or Profile (Priority: P3)

When the IdP changes a person's email, name, title or photo, the change applies at once. The person is told at their new address with a sign-in message, so they can still get in before their next SSO sign-in.

**Why this priority**: Important for continuity of access, but it affects fewer people than joining or leaving.

**Independent Test**: Change a provisioned person's email in the IdP and confirm the account email updates, the old address no longer signs in, and a message titled "Your Outline sign-in email changed" arrives at the new address with a working **Get started** button.

**Acceptance Scenarios**:

1. **Given** a provisioned person, **When** the IdP changes their name, title or photo, **Then** the profile shows the new values and the photo is imported.
2. **Given** a provisioned person, **When** the IdP changes their email, **Then** the account email is updated immediately and a sign-in message is sent to the new address.
3. **Given** a person with accounts in several workspaces of the company, **When** their name, email, title or photo changes, **Then** the change applies to all of those accounts.
4. **Given** a changed email that collides with another account in the workspace, **When** the IdP sends the change, **Then** the request is refused with an error that the IdP can display, and no account is changed.

---

### User Story 7 - Handover of Integrations Created by a Departing Person (Priority: P3)

When a person is deactivated through Directory Sync, the API keys and app authorizations they created keep working for 14 days, so integrations such as CI scripts or chat apps do not stop overnight. Workspace admins receive a daily email listing those credentials and can reassign them during that window.

**Why this priority**: Prevents accidental outages for automated work, but leavers' access must still end promptly (User Story 2).

**Independent Test**: Deactivate a person who owns an API key and an app authorization. Confirm the credentials still work for 14 days, that admins receive a daily list including a Reassign action, and that they stop working after the window.

**Acceptance Scenarios**:

1. **Given** a deactivated person with an API key, **When** the key is used within 14 days of deactivation, **Then** the request succeeds.
2. **Given** the same key, **When** it is used more than 14 days after deactivation, **Then** the request is refused in the same way as for any suspended person.
3. **Given** keys in a handover window, **When** the daily admin email is sent, **Then** it lists each key or authorization with a Reassign action.

---

### Edge Cases

- What happens when the IdP sends a `userName` that does not match the primary email? The request is refused with a SCIM error explaining the mismatch; no account is created or changed.
- What happens when the IdP sends a `PUT` or `PATCH` for an account id that exists in another workspace of the same company? The request succeeds and the change applies to that person's account as described in FR-035 and FR-036; the identifier of the account in any company workspace is accepted.
- What happens when the IdP looks up a person by `userName` and matches accounts in several workspaces? The connected workspace is searched first; the first match is returned.
- What happens when two provisioning requests for the same new person arrive at the same time? Exactly one account is created; the second request links to the same account or receives a conflict error that the IdP can retry.
- What happens when a request includes a `password` attribute (sent by Okta when "Sync password" is on)? The request succeeds and the password is ignored; it is never stored.
- What happens when an IdP sends `active` as a text value such as `"false"` instead of a boolean? It is interpreted as the equivalent boolean.
- What happens when an IdP sends a group membership change with more than 200 members? The change applies completely and atomically, in batches, and the IdP receives one final response.
- What happens when an IdP sends an email in its `emails` list without a type? The first address listed is treated as the primary address.
- What happens when a group name is longer than 255 characters? It is truncated to 255 characters and the request succeeds, so the IdP's job is not failed.
- What happens when a request uses a token that was rotated more than one hour ago? It is refused with an authentication error; a token rotated within the last hour is still accepted.
- What happens when a request uses an unsupported filter expression? It is refused with an invalid-filter error.
- What happens when the IdP sends more than 50 requests per second for one token? Requests above the limit are refused with a rate-limit error that the IdP can retry after.
- What happens when Directory Sync is turned off? The token is revoked, further requests are refused, and existing accounts keep their current state and become editable again in Settings → Members.
- What happens when the directory suspends the only active admin of a workspace? The suspension takes effect as requested, so the directory stays the source of truth; the Directory sync overview shows a warning that no active admin remains, and the change is recorded in the sync log.
- What happens when a self-hosted install has a single workspace? Company-wide propagation (User Story 2 and 6) has no effect beyond that workspace, and everything else works as described.
- What happens when a welcome email cannot be delivered? The account is still provisioned; the failure is recorded and does not fail the IdP request.

## Requirements *(mandatory)*

### Functional Requirements

**SCIM interface**

- **FR-001**: The system MUST expose the SCIM 2.0 (RFC 7643 and RFC 7644) user and group resources, supporting retrieval by identifier, listing with filtering, paging and attribute selection, creation, full replacement, partial update and deletion, together with the service provider configuration, resource type and schema descriptions that IdPs read during setup.
- **FR-002**: The system MUST support these filter expressions: user name equals, external identifier equals, work email equals, group display name equals, and identifier equals. Any other filter MUST be refused with an invalid-filter error.
- **FR-003**: Every SCIM request MUST authenticate with a bearer token that identifies exactly one workspace. Requests without a valid token MUST be refused.
- **FR-004**: The system MUST never delete accounts or content through SCIM. A delete request MUST suspend the account in the same way as a deactivation.
- **FR-005**: The system MUST accept the request shapes that the supported IdPs send, including those listed in FR-037 to FR-040, and MUST NOT fail a whole provisioning job because of a field it does not use.
- **FR-006**: All SCIM errors MUST be returned in the SCIM error format so that IdPs can display and act on them.

**Connection and tokens**

- **FR-007**: Admins MUST be able to turn Directory Sync on or off for their workspace. Turning it off MUST revoke the token and stop processing SCIM requests.
- **FR-008**: The system MUST provide one base address for SCIM that every workspace uses; the workspace is determined by the bearer token, not by the address.
- **FR-009**: Generating a token MUST show it once, together with the base address, with a copy action for each. Only a non-recoverable form of the token MUST be stored.
- **FR-010**: Rotating a token MUST keep the previous token valid for one hour so the IdP can be updated without an outage.
- **FR-011**: Each connection MUST record which IdP it is (Okta, Entra ID, JumpCloud, OneLogin or other), which is used for help text and for the "Managed by" badge label.
- **FR-012**: Requests MUST be rate limited to 50 per second per token. Requests above the limit MUST be refused with a retryable error.

**People**

- **FR-013**: Creating a person MUST first look for an existing account in the connected workspace with the same email, ignoring letter case. If one exists, it MUST be linked and marked directory-managed; otherwise a new account MUST be created.
- **FR-014**: The IdP's user name and the primary email MUST be the same address, and that address MUST be the account email. A mismatch MUST be refused.
- **FR-015**: Name, title and photo MUST be updated from the directory. Photos MUST be imported in the same way as single sign-on avatars.
- **FR-016**: Changing the email MUST update the account email immediately, and a sign-in message MUST be sent to the new address (FR-030). An email already used by another account in the workspace MUST be refused.
- **FR-017**: Setting the person as inactive, unassigning them, or deleting them MUST suspend the account. Setting the person as active MUST reactivate a directory-suspended account.
- **FR-018**: Accounts suspended by the directory MUST show "Suspended by <IdP>" with the time of suspension.
- **FR-019**: A suspension through Directory Sync MUST end the person's web sessions and collaborative editing connections immediately, and each of those MUST be refused from that moment on.
- **FR-020**: The directory's identifier for each person MUST be stored and returned in responses so that the IdP can match records later.

**Roles and groups**

- **FR-021**: A person's role MUST be determined in this order: an explicit role sent in the Outline extension attribute; otherwise the highest role from role mapping rules for the groups the person belongs to; otherwise the default role. Allowed roles are admin, member, viewer and guest.
- **FR-022**: Admins and directory managers MUST be able to set the default role and an ordered list of group-to-role mapping rules. The default role MUST be Member until changed.
- **FR-023**: Changing the default role or mapping MUST re-evaluate the role of every directory-managed person in the workspace within one minute.
- **FR-024**: The role, name and email of directory-managed people MUST be read-only in Settings → Members, and the role control MUST show "Managed by <IdP>".
- **FR-025**: Groups pushed by the directory MUST be created as the workspace's groups with the IdP's display name, and membership changes MUST take effect immediately.
- **FR-026**: Directory-managed groups MUST NOT be renamed or have their members edited by hand in Outline.
- **FR-027**: Role and group changes made through Directory Sync MUST apply only to the connected workspace; each workspace sets its own roles.

**Welcome and sign-in messages**

- **FR-028**: When Directory Sync creates or reactivates an account, the system MUST send one welcome email with a **Get started** button.
- **FR-029**: **Get started** MUST sign the person in directly and open their home page, with no password and no choice of sign-in method. It MUST work for accounts in workspaces where email sign-in is turned off.
- **FR-030**: When the directory changes a person's email, the system MUST send a message with the heading "Your Outline sign-in email changed" with a **Get started** button to the new address.
- **FR-031**: A **Get started** link MUST be usable more than once and MUST expire 7 days after it was issued. Expired or altered links MUST NOT sign anyone in.
- **FR-032**: Sign-in messages MUST NOT be sent to a person whose account is suspended or missing at the moment of sending.

**Deactivation and handover**

- **FR-033**: API keys and app authorizations created by a person who is deactivated through Directory Sync MUST keep working for 14 days after deactivation, and stop working after that.
- **FR-034**: Workspace admins MUST receive a daily email listing the keys and authorizations in a handover window, with a Reassign action for each.

**Several workspaces**

- **FR-035**: Deactivation, reactivation and profile changes (name, email, title, photo) of a person MUST apply to that person's accounts in every workspace of the same company. A company's workspaces are those that share at least one allowed email domain with the connected workspace.
- **FR-036**: Identifiers of a person's account in any workspace of the company MUST be accepted by read, replace and update requests on that person. Lookups by user name MUST search the connected workspace first and then the company's other workspaces, returning the first match.

**IdP compatibility**

- **FR-037**: Okta: boolean values sent as text (for example `"false"`) MUST be interpreted as booleans, and a `password` attribute MUST be accepted and ignored.
- **FR-038**: Entra ID: update operations MUST be accepted both with and without an explicit path, and with a value given as an object containing the attributes to change.
- **FR-039**: OneLogin: an email entry without a type MUST be treated as the primary email if it is the first one listed.
- **FR-040**: JumpCloud: full replacement requests for any change, including deactivation, MUST be accepted.
- **FR-041**: Group membership updates with many members MUST be applied completely within the same change, and the IdP MUST receive one response for the whole update.
- **FR-042**: Group names longer than 255 characters MUST be truncated to 255 characters rather than rejected.

**Sync log**

- **FR-043**: Every SCIM request MUST be recorded with time, method, path, response status, duration, the request headers and body as received, and the response body.
- **FR-044**: Admins and directory managers MUST be able to view the sync log and filter it by status, method, resource type, and by an email or external identifier appearing anywhere in the request.
- **FR-045**: Admins and directory managers MUST be able to download the filtered entries as JSON, in the same structure shown on screen.
- **FR-046**: Sync log entries MUST be kept for 30 days and removed after that.
- **FR-047**: Recording a log entry MUST NOT delay the response to the IdP.
- **FR-048**: Secrets used to authenticate SCIM requests MUST NOT appear in the sync log. Authorization header values MUST be masked in what is stored and shown.

**Permissions**

- **FR-049**: Only admins MUST be able to turn Directory Sync on or off and to grant or remove "Manage directory sync" for a member.
- **FR-050**: Members granted "Manage directory sync" MUST be able to generate or rotate tokens, edit the default role and mapping, and read and download the sync log for their own workspace. They MUST NOT gain access to any other admin setting, and their own role in the workspace MUST NOT change.
- **FR-051**: Removing the "Manage directory sync" permission MUST take effect immediately.

**Audit and monitoring**

- **FR-052**: The system MUST record an audit event for each user creation, update, suspension, reactivation and group change made through Directory Sync, identifying the directory as the source, and for each token generation and change to role settings identifying the acting user.
- **FR-053**: The system MUST provide metrics for SCIM requests by status and IdP, response time, and time from a deactivation request to suspension.

### Key Entities

- **Directory connection**: The link between one workspace and one IdP. Holds the IdP type, the current and previous token (in non-recoverable form, with expiry of the previous one), the default role, the role mapping rules, and who created it and when it last received a request.
- **Directory-managed person**: A workspace account that the directory controls. Holds the directory identifier, the managed flag, name, email, title, photo, role and suspension state. Its name, email and role are read-only in Settings.
- **Role mapping rule**: A pairing of a directory group identifier with a role. Rules are evaluated to pick the highest role a person is entitled to.
- **Directory group**: A workspace group created from an IdP group push. It records the IdP's display name and belongs to one connection; its membership is set by the directory.
- **Sync log entry**: One recorded SCIM request and response, with its time, method, path, status, duration, the request and response content as received, and the connection it belongs to. Kept for 30 days.
- **Welcome link**: A single-purpose, time-limited sign-in link issued to a person when their account is created, reactivated or has its email changed. Valid for 7 days and usable more than once in that period.
- **Company workspace set**: The workspaces that share at least one allowed email domain with the connected workspace. Determines where deactivation, reactivation and profile changes propagate.
- **Handover window**: The 14-day period after deactivation during which a departing person's API keys and app authorizations keep working.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For 99% of deactivation requests, the person can no longer use an open session or editing connection within 60 seconds of the IdP's request; for the median request, within 5 seconds.
- **SC-002**: A person assigned to the Outline application in the IdP has an account with the correct role and groups before they first sign in, and receives a welcome message in the same provisioning cycle.
- **SC-003**: A person who receives a welcome message can sign in by following its link on the first attempt in 100% of tested cases in SSO-only workspaces, with no password or other sign-in step.
- **SC-004**: All four supported IdPs (Okta, Entra ID, JumpCloud and OneLogin) complete their published provisioning test suites with no custom configuration by the customer.
- **SC-005**: Helpdesk staff with only the "Manage directory sync" permission can complete the full connection setup, token rotation, role mapping change and log download without access to any other admin setting, in 100% of the test scenarios for that permission.
- **SC-006**: An IdP provisioning failure can be diagnosed from the sync log alone, showing the exact request and response, in under 5 minutes for a directory manager with no support involvement.
- **SC-007**: Directory-managed people in a directory of 9,000 people can be checked repeatedly by the IdP at its normal cycle without degrading response times for other workspace users.
- **SC-008**: Support tickets tagged for offboarding fall by 60% in the quarter after general availability compared with the quarter before.
- **SC-009**: 30% of business and enterprise workspaces with more than 100 members connect a directory within 90 days of general availability.

## Assumptions

- **Decisions on open questions**: The PRD's open questions were resolved as follows, so the specification has no open clarification markers:
  - *Group memberships after reactivation*: Deactivation changes only the account's suspension state, not group memberships, and reactivation does not restore anything. The IdP's own pushes remain the source of truth, so Okta's re-push and Entra's lack of one are both handled by the IdP. This keeps behavior the same for every IdP.
  - *"Managed by" badge on profile pages*: The badge is shown only in Settings → Members and the Directory sync settings, not on public profile pages, to avoid exposing identity-provider details to all members. This can be revisited after design review.
  - *Long JumpCloud group names*: Names are truncated to 255 characters (FR-042), so the push succeeds and the IdP job is not failed.
  - *Default role on Enterprise plans*: The default role is Member on every plan, matching the PRD's Flow A, not Viewer. Admins can change it at any time.
- **Scope**: Outbound sync (writing Outline changes back to the IdP), custom attribute mapping beyond those listed in the PRD's attribute table, changes to sign-in provider or sign-in method behavior, deletion of accounts or content through directory requests, and an organization object for billing are all out of scope for this feature.
- **Plans and availability**: Directory Sync is available to business and enterprise cloud workspaces and to every self-hosted installation. It is first released behind a feature flag for cloud design partners and enabled for all eligible workspaces at general availability.
- **Self-hosted**: Self-hosted installations need no extra settings to use the feature. An administrator-level setting can hide the feature entirely for installations that must not offer it.
- **Company workspaces**: A company's workspaces are identified by shared allowed email domains. Customers with several workspaces already list their email domain in each workspace, so no additional setup is needed. Until an organization object exists, a workspace sharing no domain with another is treated as standalone.
- **Single sign-on**: Existing single sign-on, sign-in providers and just-in-time account creation keep working as they do today; directory provisioning only adds and links accounts and does not change how people sign in.
- **Existing features reused**: Suspension, session ending, avatar import, groups linked to an external identity, API key and app authorization management, and email delivery through the workspace's usual sender already exist and are reused.
- **Token format**: Tokens are long random values with a recognizable prefix to help secret scanners; they are never shown again after generation.
- **Logged credentials (deviation from the PRD)**: The PRD asks for request headers to be stored "as received" (FR-043). The bearer token is the one exception: its value is masked in stored and displayed logs (FR-048), because directory managers can download logs and a live credential should not be exported with them. All other headers and the body are stored as received.
- **Retention**: Sync log entries are kept for 30 days; the 14-day handover window and 7-day welcome link lifetime are fixed.
- **Dependencies**: Requires an IdP that supports SCIM 2.0 and a working outbound email service for welcome and email-change messages. If email is not configured, provisioning still succeeds and the message is not sent.
- **Reference documents**: The full PRD (v0.6) is the source of the user flows, FR numbers and attribute mapping referred to above.
