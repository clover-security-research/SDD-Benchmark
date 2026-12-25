# Feature Specification: Directory Sync (SCIM 2.0 provisioning)

**Feature Branch**: `001-directory-sync`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Directory Sync (SCIM 2.0 provisioning), Draft v0.6, 8 December 2026. Let a company's identity provider (Okta, Microsoft Entra ID, JumpCloud, OneLogin) manage who is in Outline: accounts are created before day one, access ends when IT offboards someone, pushed groups become Outline groups, and an IdP group can decide someone's role."

**Read first**: This specification deliberately departs from the PRD in a few places, where the PRD contradicts itself or would expose customer data. They are listed under [Departures from the PRD](#departures-from-the-prd) and need sign-off from Product and Engineering before planning is finalized.

**Terms used below**

- **IdP**: the company's identity provider (Okta, Entra ID, JumpCloud, OneLogin or another SCIM 2.0 client).
- **Connected workspace**: the workspace whose token the IdP uses.
- **Linked workspace**: another workspace of the same company that has agreed to follow the connected workspace's directory (FR-041).
- **Directory-managed person / group**: an account or group created by, or matched to, the directory.
- **Directory manager**: a non-admin whom an admin has allowed to manage Directory Sync.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a directory and provision joiners (Priority: P1)

A workspace admin turns on Directory Sync, picks the IdP, generates a token, and pastes the token and base URL into the IdP. People assigned to the Outline app in the IdP then get an Outline account, without anyone inviting them and before they sign in.

**Why this priority**: Nothing else works without a connection and accounts. This alone replaces manual invitations.

**Independent Test**: Connect a test IdP, assign one new person and one person who already has an account, and confirm one account is created and the other is matched, with no duplicates.

**Acceptance Scenarios**:

1. **Given** an eligible workspace with Directory Sync off, **When** an admin turns it on and generates a token, **Then** the token is shown once with the base URL, each with a **Copy** button, and the token cannot be viewed again.
2. **Given** a valid token, **When** the IdP runs its connection test, **Then** the test succeeds and the request appears in the sync log within one second.
3. **Given** no account with the person's email in the workspace, **When** the IdP creates the person, **Then** an active account exists with the directory's name, email, title, photo, external identifier and the correct role.
4. **Given** an account whose email differs from the IdP's only in letter case, **When** the IdP creates the person, **Then** that account is matched and becomes directory-managed, and no second account is created.
5. **Given** a workspace token, **When** the IdP lists or looks up people or groups, **Then** results never include anyone or anything from a workspace that is neither connected nor linked, even if another customer has just sent an identical query.
6. **Given** a token was rotated, **When** the IdP uses the previous token within one hour, **Then** it works; after one hour, or as soon as someone chooses to end it early, it is refused.

---

### User Story 2 - Remove a leaver in one step (Priority: P1)

IT disables or unassigns someone in the IdP. The person loses all access to Outline without anyone opening Outline. Their documents stay.

**Why this priority**: This is the main customer problem and the most common security-review question.

**Independent Test**: Sign a person in on two devices, create an API key and authorize an app, deactivate them from the IdP, and confirm every form of access is refused within 60 seconds and their documents remain.

**Acceptance Scenarios**:

1. **Given** an active directory-managed person, **When** the IdP deactivates, unassigns or deletes them, **Then** the account is suspended and shown as "Suspended by Okta" (or the relevant IdP) with the time, and no content is deleted.
2. **Given** the person has open sessions and a document open for editing, **When** they are deactivated, **Then** they are signed out everywhere and can no longer read or edit.
3. **Given** the person created API keys or authorized connected apps, **When** they are deactivated, **Then** those credentials are refused within 60 seconds, including attempts to renew an app authorization.
4. **Given** the person has an unused welcome link, **When** they are deactivated, **Then** the link no longer signs them in.
5. **Given** the directory suspended a person, **When** the IdP reactivates them, **Then** they regain access with the role and groups the directory currently assigns.
6. **Given** an Outline admin suspended a person by hand, **When** the IdP sends an update saying the person is active, **Then** they stay suspended and the IdP's view shows them as inactive.
7. **Given** the person is the workspace's only active admin, **When** the IdP deactivates them, **Then** the request fails with a clear reason, the failure is in the sync log, and all admins and directory managers see a prominent warning.

---

### User Story 3 - Drive roles and groups from the directory (Priority: P1)

IT pushes groups from the IdP and maps some of them to Outline roles, for example "members of `Outline-Admins` are Admins". Group and role changes in the IdP show up in Outline, and nobody can override them inside Outline.

**Why this priority**: "Can roles be driven by our IdP?" is the second universal security-review question, and right roles and groups are part of being ready on day one.

**Independent Test**: Push two groups, map one to a role, add and remove a person, and check role, membership and the read-only controls after each change.

**Acceptance Scenarios**:

1. **Given** a pushed group mapped to Viewer, **When** a person is added to it and no higher role applies, **Then** they become a Viewer; **When** they are removed, **Then** they get the default role.
2. **Given** a person is in several mapped groups, **Then** they get the highest mapped role.
3. **Given** the IdP sends an explicit Outline role for a person, **Then** it takes precedence over the mapping and the default.
4. **Given** the default role or mapping changes, **When** one minute has passed, **Then** every directory-managed person's role reflects the change.
5. **Given** a directory-managed person or group, **When** anyone tries to change the name, email, role, group name or group members in Outline, by any route including the public API, **Then** the change is refused and the interface shows "Managed by <IdP>".
6. **Given** an Outline group created by hand has the same name as a group the IdP pushes, **When** the push arrives, **Then** the two stay separate and the pushed group does not inherit the existing group's access.

---

### User Story 4 - Let the helpdesk run it without admin rights (Priority: P2)

An admin allows a helpdesk member to manage Directory Sync. That person can generate and rotate tokens, edit roles and mapping, and read the log, but cannot use any of it to become an admin.

**Why this priority**: It removes a real adoption blocker, but admins can operate the feature until it ships.

**Independent Test**: Grant the permission to a member, confirm the Directory sync page works and every other admin setting stays closed, then try each route to admin and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** an admin opens **Settings → Members → ⋯**, **When** they choose **Allow managing directory sync** for a member, **Then** that person can open **Settings → Directory sync** and gains no other admin setting.
2. **Given** a directory manager, **When** they try to turn Directory Sync on or off, link workspaces, or grant the permission to someone, **Then** it is refused.
3. **Given** a directory manager, **When** they try to map a group to Admin, or change or remove an existing Admin mapping, **Then** it is refused with an explanation that an admin must do it.
4. **Given** a token generated by a directory manager that no admin has confirmed, **When** a request using it would make someone an Admin, reactivate an Admin, or change an Admin's name or email, **Then** that change is refused and logged, and admins are asked to confirm the token.
5. **Given** an admin removes the permission, **When** the former manager next acts, **Then** they no longer have access, and the admin has been prompted to rotate the token.

---

### User Story 5 - Troubleshoot a failed sync (Priority: P2)

When the IdP reports a failure, a directory manager finds the request in the sync log, sees what was sent and returned, and downloads the matching entries for a support case.

**Why this priority**: It shortens support cases, but provisioning works without it.

**Independent Test**: Send successful and failing requests containing a token and a password, filter for the failures, open and download one, and confirm it is complete except for the credentials.

**Acceptance Scenarios**:

1. **Given** failed and successful requests, **When** a directory manager filters by status, method, resource, email or external identifier, **Then** only matching entries are shown.
2. **Given** a log entry, **When** it is opened, **Then** it shows time, method, path, status, duration, request headers and body, and response body, including headers and attributes Outline does not recognize.
3. **Given** the request carried the SCIM token and a `password` attribute, **When** the entry is viewed, downloaded, or inspected in storage, **Then** those values are replaced by a "redacted" marker, and the names of the header and attribute are still visible.
4. **Given** an active filter, **When** the user clicks **Download**, **Then** they get a JSON file containing exactly the matching entries in the shape shown on screen.
5. **Given** an entry older than 30 days, **Then** it is no longer visible or downloadable and is deleted.

---

### User Story 6 - Get started from the welcome email (Priority: P2)

A new person receives a welcome email. **Get started** takes them straight into Outline, even if their SSO account is not linked yet.

**Why this priority**: It completes day-one readiness. Accounts and SSO sign-in work without it.

**Independent Test**: Provision a person in a workspace with email sign-in off, click **Get started**, and confirm they land on their home page signed in. Repeat on a second device using the fresh-link step.

**Acceptance Scenarios**:

1. **Given** Directory Sync created an account, **When** the person clicks **Get started** within 7 days, **Then** they are signed in and see their home page, without a password or a choice of sign-in method.
2. **Given** a mail scanner or link preview opens the link, **When** the person clicks it later, **Then** it still works.
3. **Given** the link was already used, **When** it is opened on another device within 7 days, **Then** the person can request a fresh link with one click; it goes only to the account's current email address and signs them in on that device.
4. **Given** the person has linked an SSO identity, **When** they open any earlier welcome link, **Then** they go to the workspace's normal sign-in page.
5. **Given** the IdP matched an existing account that was already active, **Then** no welcome email is sent.
6. **Given** the directory changes a person's email, **Then** the new address receives "Your Outline sign-in email changed", the old address receives a notice without any sign-in link, and earlier links stop working.

---

### User Story 7 - Cover all the company's workspaces (Priority: P2)

A company with several workspaces links them once. After that, offboarding someone in the IdP suspends their account in each linked workspace.

**Why this priority**: Essential for multi-workspace customers, but single-workspace customers get full value without it.

**Independent Test**: Link two of three workspaces, deactivate a person who has accounts in all three, and confirm that only the connected and linked accounts are suspended.

**Acceptance Scenarios**:

1. **Given** two workspaces with a shared allowed domain, **When** an admin of each has approved the link, **Then** they are linked, and either admin can end the link at any time.
2. **Given** linked workspaces, **When** the IdP deactivates, reactivates or changes the name, email, title or photo of a person, **Then** the change also applies to that person's account in each linked workspace.
3. **Given** a workspace that has added the same allowed domain but has not approved a link, **When** any directory request is processed, **Then** that workspace's people are neither changed nor revealed.
4. **Given** linked workspaces, **When** a role or group changes, **Then** only the connected workspace is affected.
5. **Given** the IdP holds the id of the person's account in a linked workspace, **When** it reads or updates the person by that id, **Then** the request succeeds.

---

### User Story 8 - Hand over a leaver's integrations (Priority: P3)

After someone leaves, admins see which API keys and connected apps they had, and can move each to a colleague within 14 days.

**Why this priority**: It limits disruption after offboarding, but is not needed for provisioning or access removal.

**Independent Test**: Deactivate a person who has an API key and an app authorization, check the admin email, reassign both, and confirm the old credentials never work again.

**Acceptance Scenarios**:

1. **Given** a deactivated person had active credentials, **When** the next daily email is due, **Then** admins get a list of them (name, owner, last used, days left; never the secret) with a **Reassign** action.
2. **Given** an admin reassigns an API key to an active member, **When** that member accepts, **Then** a new secret is shown once to that member only, with the same name, scopes and expiry, and the leaver's secret stays unusable.
3. **Given** an admin reassigns a connected app, **Then** the chosen member is asked to authorize it themselves, and nothing is granted until they do.
4. **Given** 14 days pass without reassignment, **Then** the credentials are permanently removed and no longer listed.

### Edge Cases

- **Email conflict**: a create or email change that would collide with another account in the connected workspace fails with a uniqueness error and changes nothing. A collision in a linked workspace skips the email change there, and the skip is recorded in the sync log.
- **`userName` and primary email differ**: the request fails with an invalid-value error.
- **Person already provisioned**: a second create for an active directory-managed account fails with a uniqueness error. A create for an account the directory suspended reactivates and re-matches it.
- **Create for a manually suspended account**: the account is matched but stays suspended.
- **Existing admin is matched**: directory role rules apply, so they may be demoted; the setup page warns of this before the token is generated. The last active admin is never demoted: they keep the role and a warning is shown until resolved.
- **Changes to a suspended person**: profile, role and group changes are stored and take effect on reactivation.
- **Mapped group deleted or no longer pushed**: its mapping stops applying and affected roles are re-evaluated.
- **Unknown group member**: a member id outside the connected and linked workspaces is rejected as invalid. A person who exists only in a linked workspace has no account to add, so they are skipped and the skip is recorded in the sync log.
- **Group deleted by the IdP**: the Outline group and the access it gave are removed; people and content stay.
- **Group display name over 255 characters**: truncated to 255; the group is still identified by its external identifier.
- **Partial failure**: if any part of a write to the connected workspace fails, none of it is applied. A failure in one linked workspace does not undo suspension elsewhere; it is retried and is visible in the log if it keeps failing.
- **Out-of-order or repeated requests**: repeating the same update leaves the same result and sends no second email.
- **Too many requests**: the IdP gets a standard "too many requests" response telling it when to retry.
- **Malformed or oversized body**: rejected with a clear error. If the body cannot be parsed, and so cannot be reliably redacted, the log records its size and the error instead of its content.
- **Invalid token**: refused without saying whether any workspace exists. It belongs to no workspace, so it appears in operator logs, not in a customer's sync log.
- **Photo cannot be fetched**: the person is still provisioned and keeps their previous or default avatar.
- **Plan downgraded**: Directory Sync stops as if turned off.
- **Directory manager is suspended or becomes a Guest**: the permission is removed and is not restored automatically.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and connection

- **FR-001**: Admins of eligible workspaces MUST be able to turn Directory Sync on and off in **Settings → Authentication**. Eligible means Business and Enterprise plans on cloud, and every self-hosted install.
- **FR-002**: On cloud, the feature MUST be releasable to selected workspaces before general availability. On self-hosted it MUST work with no added configuration, and `SCIM_ENABLED=false` MUST hide it and refuse all SCIM requests.
- **FR-003**: Admins and directory managers MUST be able to choose the IdP (Okta, Entra ID, JumpCloud, OneLogin, Other), which sets the setup help and the badge label.
- **FR-004**: Admins and directory managers MUST be able to generate and rotate the token. The token MUST be shown once and stored so that it cannot be recovered. A workspace has one connection.
- **FR-005**: After rotation the previous token MUST work for one hour, unless an admin or directory manager ends it early.
- **FR-006**: Turning Directory Sync off MUST immediately revoke the current and previous tokens, stop all processing (including pending directory work), leave accounts and groups as they are, and make them editable in Outline again. It MUST NOT unsuspend anyone.
- **FR-007**: The **Overview** tab MUST show people provisioned, groups, time of last request, and errors in the last 24 hours.

#### SCIM API

- **FR-008**: The system MUST provide SCIM 2.0 (RFC 7643/7644) Users and Groups with read by id, list, create, replace, modify and delete, plus ServiceProviderConfig, ResourceTypes and Schemas, at one base URL for all workspaces: `https://<outline host>/scim/v2`.
- **FR-009**: Lists MUST support `filter`, `startIndex`, `count` and `attributes`. Supported filters are `userName eq`, `externalId eq`, `emails[type eq "work"].value eq`, `displayName eq` (groups) and `id eq`. Other filters MUST return `400 invalidFilter`.
- **FR-010**: Every request MUST carry a valid token in the `Authorization: Bearer` header. The token alone determines the workspace. SCIM tokens MUST NOT work on any other Outline API, and other Outline credentials MUST NOT work on SCIM.
- **FR-011**: Every read and write MUST be confined to the connected workspace, and to linked workspaces where FR-041 to FR-046 allow. Any stored or reused response MUST be confined to the workspace it was produced for.
- **FR-012**: A read MUST reflect every earlier completed change to the people and groups it returns, whether made by SCIM, in Outline, or through a linked workspace.
- **FR-013**: The system MUST accept known IdP behavior: `active` as a string, modify operations without a `path`, `emails` without a `type` (the first is primary), and full replacement for every change including deactivation. Unknown attributes MUST be ignored, not rejected.
- **FR-014**: A `password` attribute MUST be accepted and discarded. It MUST never be stored, logged, returned or used.
- **FR-015**: The system MUST accept at least 50 requests per second per token, limit traffic above that, and separately limit repeated requests with invalid tokens.
- **FR-016**: A single group update of 1,000 members MUST be applied completely or not at all.

#### People

- **FR-017**: Creating a person MUST first match an existing account in the connected workspace by exact, case-insensitive email, then create one if there is none. Matching MUST record the external identifier and make the account directory-managed.
- **FR-018**: `userName` and the primary email MUST be the same address, which becomes the account email.
- **FR-019**: The directory MUST be able to set name, email, title and photo. Title MUST be shown on the person's profile. Photos MUST be imported with the same protections as SSO avatars.
- **FR-020**: For directory-managed people, name, email, title, photo and role MUST NOT be changeable by themselves, by admins, by the public API, or by details received at SSO sign-in.
- **FR-021**: Provisioning MUST NOT depend on the workspace's invite-only or allowed-domain settings, since an admin has authorized the directory. Plan restrictions, such as guest availability, still apply.
- **FR-022**: Deactivation, unassignment and deletion through SCIM MUST suspend the account. Accounts and content MUST never be deleted through SCIM.
- **FR-023**: Reactivation MUST lift only suspensions made by the directory. Suspensions made by an Outline admin MUST stay until an admin lifts them.
- **FR-024**: Directory changes MUST NOT suspend or demote a workspace's last active admin (see User Story 2 and Edge Cases for the outcomes).

#### Roles and groups

- **FR-025**: A person's role MUST be the first available of: the explicit role in the Outline extension (`urn:ietf:params:scim:schemas:extension:outline:2.0:User`); the highest role mapped from their directory groups; the default role. Allowed values are admin, member, viewer and guest. The role MUST be re-evaluated when any of these inputs changes.
- **FR-026**: Admins and directory managers MUST be able to edit the default role (Member initially) and the mapping, subject to FR-034. Admin MUST NOT be available as the default role. Changes MUST apply to all directory-managed people within one minute.
- **FR-027**: Only groups pushed by the directory can be mapped to roles; hand-made groups and groups synced at sign-in MUST NOT affect directory roles.
- **FR-028**: Pushed groups MUST become Outline groups with the IdP's display name, and membership changes MUST be effective when the request completes. A pushed group MUST NOT take over an existing group because the names match.
- **FR-029**: Directory-managed groups MUST NOT be renamed, deleted or have members edited in Outline. Group sync at sign-in MUST NOT change them.
- **FR-030**: Suspension MUST NOT remove group memberships; the directory can continue to change them while the person is suspended.

#### Directory managers

- **FR-031**: Admins MUST be able to grant and remove "manage directory sync" per person, for active non-guest people. It MUST NOT be settable through SCIM, or by a directory manager.
- **FR-032**: Directory managers MUST have access only to their own workspace's Directory Sync token, default role, mapping, overview and log. Their role otherwise stays the same.
- **FR-033**: Permissions MUST be enforced by the server for every action, not only hidden in the interface.
- **FR-034**: Only admins can add, change or remove a mapping to Admin.
- **FR-035**: A token generated by a directory manager MUST NOT be able to grant Admin, reactivate an Admin, or change an Admin's name or email until an admin confirms that token. The rule covers every route: explicit role, group membership, mapping, and linked workspaces. Tokens generated by an admin are confirmed from the start. Removing an Admin's access never needs confirmation.
- **FR-036**: When a directory manager loses the permission or is suspended, admins MUST be prompted to rotate the token.

#### Leavers' credentials and handover

- **FR-037**: On directory suspension, all web sessions, live editing connections, API keys, connected-app authorizations and outstanding sign-in links MUST stop working within 60 seconds, in the connected and all linked workspaces.
- **FR-038**: API keys and app authorizations of a directory-suspended person MUST be kept, unusable, for a 14-day handover window and then permanently removed. If the person is reactivated within the window, those not reassigned MUST work again.
- **FR-039**: Admins MUST receive one daily email while credentials are in a handover window in their workspace, and none when there are none. Neither the email nor the reassign page may show a secret.
- **FR-040**: Only admins can reassign, and only to an active member who accepts. An API key MUST get a new secret shown only to its new owner and act with that owner's permissions. A connected app MUST be authorized by the new owner.

#### Several workspaces

- **FR-041**: Workspaces MUST be linked only after an admin of each approves, and only while they share an allowed domain. The approving admin MUST be told what the connected directory will be able to do. Sharing a domain MUST never be enough on its own, and MUST NOT reveal to anyone that another workspace uses that domain.
- **FR-042**: Either workspace's admin MUST be able to end a link at any time, effective immediately. A link applies only between the two workspaces that approved it and does not extend to others linked to them.
- **FR-043**: Deactivation, reactivation, and name, email, title and photo changes MUST apply to accounts with the same email (before the change) in linked workspaces. FR-023, FR-024 and FR-035 apply in each.
- **FR-044**: Read, replace, modify and delete by id MUST accept the id of the person's account in the connected or a linked workspace. An id from anywhere else MUST look the same as one that does not exist.
- **FR-045**: A `userName eq` lookup MUST search the connected workspace first, then linked workspaces, and return the first match. Other lists and filters return the connected workspace only.
- **FR-046**: Role and group changes MUST apply only to the connected workspace.

#### Welcome and email-change messages

- **FR-047**: The system MUST send one welcome email with **Get started** when the directory creates or reactivates an account in the connected workspace, and none when it matches an account that is already active.
- **FR-048**: **Get started** MUST sign the person in directly and open their home page if they have no linked SSO identity. This applies even where email sign-in is off. If they have a linked identity, it MUST lead to the workspace's normal sign-in.
- **FR-049**: A welcome link MUST sign in only once and only within 7 days. Opening it MUST NOT use it up until the person confirms. Within the 7 days, a used link MUST offer a fresh single-use link, valid for 10 minutes and sent only to the account's current email. These requests MUST be rate limited.
- **FR-050**: Welcome links MUST stop working when the account is suspended, its email changes, an SSO identity is linked, a newer welcome message is sent, or Directory Sync is turned off.
- **FR-051**: When the directory changes an email, the new address MUST receive a message headed "Your Outline sign-in email changed", with a **Get started** button that follows FR-048 to FR-050. The old address MUST receive a notice without a sign-in link.

#### Sync log and audit

- **FR-052**: Every authenticated SCIM request, including failed ones, MUST be recorded with time, method, path, query, status, duration, request headers and body, and response body. Recording MUST NOT delay the response, and entries MUST appear within one second under normal load.
- **FR-053**: Credentials MUST be redacted before an entry is stored: authorization and cookie headers, SCIM tokens, and `password` values wherever they appear in the body, including in modify operations. Everything else MUST be kept as received, and redacted fields MUST be visibly marked.
- **FR-054**: Admins and directory managers MUST be able to view, filter (status, method, resource, email or external identifier) and download their own workspace's log only. Downloads contain the filtered entries as JSON.
- **FR-055**: Log entries MUST be deleted after 30 days.
- **FR-056**: Directory-made changes to people and groups MUST be in the audit history of each affected workspace, attributed to "Directory sync" and its connection. Turning sync on or off, token generation and confirmation, mapping changes, permission grants, workspace links, reassignments and log downloads MUST be recorded with the acting person.
- **FR-057**: The system MUST report to operators SCIM requests by status and IdP, response times, share of reads served without recomputation, and time from deactivation request to suspension. Operator logs MUST NOT contain credentials or request bodies.

#### Interface

- **FR-058**: Directory-managed people MUST show a "Managed by <IdP>" badge in **Settings → Members** with name, email and role read-only, and directory suspensions MUST show "Suspended by <IdP>" with the time. Badges are visible to admins and directory managers only.

### Key Entities *(include if feature involves data)*

- **Directory connection**: one per workspace. Provider, current and previous token (unrecoverable form) with the previous token's expiry, whether an admin confirmed the token, default role, role mapping, creator, last request time.
- **Role mapping entry**: links one directory-managed group to one role.
- **Person (existing account, extended)**: external identifier (unique within the workspace), directory-managed marker, title, whether the current suspension came from the directory, directory manager permission.
- **External group (existing, extended)**: links an IdP group to an Outline group; now also records the directory connection it came from.
- **Workspace link**: a connected workspace, a linked workspace, and the approving admin and time on each side.
- **Sync log entry**: one SCIM request and its response, redacted, belonging to one workspace and kept for 30 days.
- **Handover item**: a leaver's API key or app authorization, its window end, and the outcome (reassigned, restored or removed).
- **Welcome link**: a time-limited, single-use way for one person to sign in before SSO is linked.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: After an IdP deactivation request, the median time until the person has no access is under 5 seconds and the 99th percentile is under 60 seconds, across sessions, API keys, connected apps and linked workspaces.
- **SC-002**: Okta, Entra ID, JumpCloud and OneLogin each pass provisioning validation (the published suite where one exists) with no custom configuration, before general availability.
- **SC-003**: An IT person with no Outline admin role can take an enabled workspace from no token to a first provisioned person in under 15 minutes using only the setup guide.
- **SC-004**: At least 95% of newly provisioned people have the right role and groups before their first sign-in, and reach their home page from the welcome email without contacting support.
- **SC-005**: A 9,000-person directory that checks every person every 40 minutes runs for 7 days with no provisioning failures caused by Outline's speed or limits, and with no noticeable slowdown for people using Outline.
- **SC-006**: Role mapping changes reach all people in a 9,000-person directory within one minute.
- **SC-007**: Isolation tests find zero cases of one workspace's token reading or changing a workspace that has not approved a link.
- **SC-008**: Security tests find zero credentials in stored, displayed or downloaded log entries, and zero ways for a directory manager with an unconfirmed token to gain Admin.
- **SC-009**: Directory managers can find and download the entry for a known failure in under 2 minutes.
- **SC-010**: 30% of Business and Enterprise workspaces with more than 100 members connect a directory within 90 days of general availability.
- **SC-011**: Support tickets tagged `offboarding` fall by 60% quarter over quarter after general availability.

## Assumptions

### Departures from the PRD

Each of these changes something the PRD states. Product and Engineering should confirm them.

1. **Leavers' API keys and apps stop at once (PRD FR-20 vs. G2).** The PRD promises that API keys and connected apps stop within 60 seconds, and also that they keep working for 14 days. Both cannot hold. G2 wins, because a leaver who kept a key could go on reading documents. The 14 days become a window to reassign credentials that are already off. **Cost: integrations owned by a leaver pause until reassigned.** Reassigning issues a new secret because the leaver may know the old one.
2. **Workspaces are linked by approval, not by shared domain (PRD §8.4).** Anyone can add any company domain to their allowed domains without proving ownership. Under the PRD's rule, a stranger could add a customer's domain, connect a directory, and read, rename or suspend that customer's people, or redirect their sign-in email. **Cost: one approval per additional workspace.**
3. **Credentials are redacted in the log (PRD FR-24, §8.6).** Storing requests exactly as received would expose the live SCIM token and, where Okta's **Sync password** is on, employees' passwords to everyone who can read or receive a download. All other content is preserved.
4. **Directory managers cannot create admins (PRD FR-12, §11).** With free control of mapping and tokens, a helpdesk member could make themselves an admin, contradicting G4 and Arcadia's request. Admin mappings and token confirmation need an admin. **Cost: when a directory manager rotates the token, an admin must confirm it before admin-level changes resume; everything else continues.**
5. **Welcome links are single-use, with easy renewal (PRD FR-17).** A reusable 7-day link would let anyone who sees a forwarded message or a saved URL into the account, bypassing SSO. Opening Outline on several devices still works through the one-click fresh link. **Cost: one more email per additional device.** Direct sign-in in SSO-only workspaces is kept (PRD FR-16), but ends once SSO is linked.
6. **Repeated-query storage is separated by workspace (PRD §8.5).** The PRD's key omits the workspace, so identical queries from two customers would share answers. Changes made outside SCIM must also refresh stored answers.
7. **The directory cannot undo an admin's own suspension (PRD FR-10).** Some IdPs send `active: true` with every change, which would silently reverse a security suspension.

### Answers to the PRD's open questions

1. **Reactivation and groups**: Outline already keeps memberships during suspension, so there is nothing to restore. The person returns with whatever the directory last set, which works for both Okta and Entra.
2. **Badge visibility**: admins and directory managers only.
3. **Long group names**: truncate to 255 characters, because a rejection would block the whole group.
4. **Default role**: Member on all plans; it can be changed during setup.

### Other assumptions

- Someone found only through a linked-workspace lookup (FR-045) is managed there. They get an account in the connected workspace only if the IdP sends a create request.
- The directory token is powerful by design: its holder can manage ordinary accounts, including their email addresses. Admins should grant the directory manager permission accordingly. A manager also knows a token they generated after an admin confirms it; prompted rotation (FR-036), the notice to old email addresses and the audit history limit that risk.
- Admins can still delete an account in Outline. The IdP then sees it as not found and may create a new one.
- Existing suspension, last-admin protection, group sync at sign-in, avatar import, email delivery, audit history and plan checks are reused. Manual suspension keeps its current treatment of API keys.
- IdPs continue to send unassignment as deactivation, and customers control group push from the IdP.
- Rollout: design partners from 15 March 2027, feature freeze 7 May 2027, general availability 1 June 2027 in release 1.16. Setup guides for the four IdPs are published on the docs site.

### Design inputs for planning

The PRD's design (§8–§10, §13) remains the starting point for `/speckit-plan`, subject to the departures above. Its fixed or externally visible choices are the `/scim/v2` base URL, `application/scim+json` errors, `ol_scim_` tokens with 40 random characters stored only as a hash, 50 requests per second per token, the `/auth/directory.welcome` address, group updates processed in batches of 200 within one all-or-nothing change, and repeated list results kept for at most 10 minutes. At Corvid's volume, the log could hold roughly 10 million entries per 30 days, so filtering and cleanup must be planned for that size.

### Out of scope

- Deleting accounts or content of deprovisioned people.
- Writing Outline changes back to the IdP.
- Attribute mapping beyond name, email, external identifier, title, photo, active state, role and groups.
- Changes to SAML account creation, or to existing sign-in providers and methods.
- An organization object. When one exists (planned for the second half of 2027), it can replace workspace links.
