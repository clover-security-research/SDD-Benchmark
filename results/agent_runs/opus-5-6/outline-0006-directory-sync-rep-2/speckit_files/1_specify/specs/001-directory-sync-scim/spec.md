# Feature Specification: Directory Sync (SCIM 2.0 provisioning)

**Feature Branch**: `001-directory-sync-scim`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Directory Sync (SCIM 2.0 provisioning), Draft v0.6, 8 December 2026. Let a company's identity provider (Okta, Microsoft Entra ID, JumpCloud, OneLogin) manage who is in Outline through the standard SCIM 2.0 protocol: people get an account before their first day, lose access when IT offboards them, and get groups and roles from the directory. IT helpdesk staff can run the connection without being Outline admins."

**Reading note**: Where this specification intentionally differs from the PRD, the difference and its reason are listed under [Assumptions → Decisions that change the PRD](#decisions-that-change-the-prd). PRD requirements are cited as "PRD FR-n"; requirements in this document are "FR-nnn".

**Terms**

- **IdP**: the company's identity provider, such as Okta or Entra ID.
- **Directory**: the people and groups the IdP sends to Outline.
- **Connected workspace**: the workspace a connection token belongs to.
- **Linked workspace**: another workspace of the same company whose own admin has agreed to receive changes from the connected workspace's directory.
- **Directory-managed person**: someone whose account was created by, or matched to, the directory.
- **Directory manager**: a non-admin whom an admin has allowed to manage Directory Sync.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a directory (Priority: P1)

An admin turns on Directory Sync, picks the company's IdP and generates a connection token. They paste the token and the connection address into the IdP and see the IdP's connection test succeed.

**Why this priority**: Nothing else can work until the IdP has a secure connection to the right workspace.

**Independent Test**: Turn on the feature, generate a token, and run a connection test from a supported IdP. The test succeeds, and only that workspace's data is reachable with the token.

**Acceptance Scenarios**:

1. **Given** an eligible workspace with Directory Sync off, **When** an admin turns it on, picks an IdP and generates a token, **Then** the token is shown exactly once, with the connection address and a copy control for each.
2. **Given** a valid token in the IdP, **When** the IdP tests the connection, **Then** the test succeeds and appears in the sync log within one second.
3. **Given** two workspaces with their own connections, **When** each IdP sends the same lookup to the shared address, **Then** each receives only the results for its own workspace, including when the lookups are repeated moments apart.
4. **Given** a token in use, **When** a new one is generated, **Then** the old token keeps working for one hour and then stops.
5. **Given** a token that may have leaked, **When** an authorized person chooses to revoke the old token immediately, **Then** its next request is refused.
6. **Given** a member who is neither an admin nor a directory manager, **When** they try to view or change Directory Sync by any route, **Then** they are refused.

---

### User Story 2 - A leaver loses all access in one step (Priority: P1)

IT disables someone in the IdP. The person's Outline account is suspended and all of their access ends, with no action needed in Outline.

**Why this priority**: Offboarding is the most requested outcome and the largest security exposure: a former contractor kept reading runbooks for six weeks.

**Independent Test**: Sign a directory-managed person in on two devices with an open document, an API key and a connected app. Deactivate them in the IdP and confirm every route stops working within 60 seconds.

**Acceptance Scenarios**:

1. **Given** an active directory-managed person with open sessions, a live editing session, API keys and connected apps, **When** the IdP deactivates them, **Then** all of these stop working within 60 seconds and the account shows "Suspended by <IdP>" and the time.
2. **Given** the same person, **When** the IdP sends a delete request instead, **Then** the result is the same suspension, and no account or content is deleted.
3. **Given** an unused welcome link sent to the person, **When** they are deactivated, **Then** the link no longer signs them in, even if they are later reactivated.
4. **Given** a person whom an admin suspended by hand, **When** the IdP sends a routine update saying they are active, **Then** they stay suspended and the response to the IdP reports them as inactive.
5. **Given** a person suspended by the directory, **When** the IdP reactivates them, **Then** they regain access with their current directory role and groups, but their earlier sessions, API keys and app authorizations stay revoked.
6. **Given** the person is the workspace's only active admin, **When** the IdP deactivates them, **Then** the request is refused with an explanation, recorded in the log, and admins and directory managers are alerted.

---

### User Story 3 - A joiner is ready on day one (Priority: P1)

IT assigns a new hire to Outline in the IdP. The account exists immediately with the right details, and a welcome email gets the person in.

**Why this priority**: Creating and matching people is the core of provisioning, and every other story depends on it.

**Independent Test**: Assign a new person and an existing member in the IdP. One new account is created, the existing account is matched rather than duplicated, and the new person can get in from the welcome email.

**Acceptance Scenarios**:

1. **Given** no account with that email, **When** the IdP sends a new person, **Then** an account is created with the supplied name, email, title, photo and correct role, and a welcome email is sent.
2. **Given** an unmanaged account whose email differs only in letter case, **When** the IdP sends that person, **Then** the existing account becomes directory-managed, no second account is created, and no welcome email is sent.
3. **Given** a workspace that permits sign-in from the welcome email, **When** a new person confirms **Get started** within 7 days, **Then** they are signed in and land on their home page.
4. **Given** the person already used the link on their phone, **When** they open it on their laptop within 7 days, **Then** they can have a fresh one-time sign-in link sent to their account email and get in without contacting IT.
5. **Given** a mail scanner opens the link before the person does, **When** the person then opens it, **Then** it still works.
6. **Given** a workspace with email sign-in off whose admin has not permitted sign-in from the welcome email, **When** the person selects **Get started**, **Then** they are taken to the workspace's SSO sign-in.
7. **Given** a provisioned person who has never signed in, **When** they first use the workspace's SSO, **Then** their SSO identity is linked to the existing account.

---

### User Story 4 - Groups and roles come from the directory (Priority: P2)

IT pushes groups from the IdP. They become Outline groups, and an admin decides which IdP groups give which role. Admin rights are held only by the people the directory says should hold them.

**Why this priority**: It answers the second security-review question ("can roles be driven by our IdP?") but needs provisioned people first.

**Independent Test**: Push `Outline-Admins` and `Contractors`, map them to Admin and Guest, then change memberships in the IdP and observe roles and group access in Outline.

**Acceptance Scenarios**:

1. **Given** a group pushed by the IdP, **When** its members change, **Then** group access in Outline has changed by the time the IdP gets its response.
2. **Given** `Outline-Admins` is mapped to Admin by an admin, **When** a person is removed from that group in the IdP, **Then** they stop being an admin, provided another active admin remains.
3. **Given** a person belongs to groups mapped to Member and Guest, **When** their role is worked out, **Then** they are a Member, the higher of the two.
4. **Given** `Contractors` is mapped to Guest, **When** a person is added to it, **Then** they become a Guest, the IdP still sees them as a member of the group, and the Guest role stays stable on later syncs.
5. **Given** a directory-managed person, **When** anyone tries to change their role, name or email in Outline by any route, **Then** the change is refused and the control shows "Managed by <IdP>".
6. **Given** a mapping change, **When** it is saved, **Then** every directory-managed person has the right role within one minute.
7. **Given** an existing Outline group named "Engineering", **When** the IdP pushes a different group with that name, **Then** the existing group and its access are not taken over by the pushed group.

---

### User Story 5 - The helpdesk runs Directory Sync without admin rights (Priority: P2)

An admin allows a helpdesk lead to manage Directory Sync. The lead can look after the connection, mappings and log, sees no other admin setting, and cannot use the permission to become an admin.

**Why this priority**: It removes the need to hand out admin rights for routine IT work, but admins can operate the feature without it.

**Independent Test**: Grant the permission to a member, complete every Directory Sync task as that member, then try to gain Admin through the default role, mappings, a new token and an admin's email. Every attempt fails.

**Acceptance Scenarios**:

1. **Given** a member, **When** an admin allows them to manage Directory Sync, **Then** they can open its settings, rotate the token, edit non-admin mappings and read and download the log, and see no other admin settings.
2. **Given** a directory manager, **When** they try to add, change or remove a mapping that grants Admin, **Then** they are refused and told an admin must do it.
3. **Given** a token generated by a directory manager and not approved by an admin, **When** a request using it would make someone an admin or change an admin's email, **Then** that change is refused, while joiners, leavers and other changes continue to work.
4. **Given** a directory manager, **When** an admin removes the permission or the person is suspended, **Then** their access to Directory Sync ends immediately and does not return on reactivation.

---

### User Story 6 - Troubleshoot a failed sync (Priority: P2)

A directory manager finds the failed request in the sync log, sees what the IdP sent and what Outline answered, and downloads the entries for a support case.

**Why this priority**: Support cases stall without the request and response, but sync can operate without a log screen.

**Independent Test**: Send a failing request that contains a password and an unexpected attribute. Find it by email and status, download it, and confirm that everything except the secrets is present.

**Acceptance Scenarios**:

1. **Given** a failed request, **When** a directory manager filters by error status or by email, **Then** they find the entry with its time, method, path, status, duration, headers, request body and response body.
2. **Given** a request that carries the connection token and a password, **When** the entry is viewed, downloaded or inspected in storage, **Then** both values are replaced with a visible "redacted" marker and all other fields appear as sent.
3. **Given** a filter is applied, **When** the person selects **Download**, **Then** the file contains exactly the matching entries, in the same shape as on screen.
4. **Given** an entry older than 30 days, **When** the daily clean-up has run, **Then** the entry is gone.

---

### User Story 7 - One change covers all the company's workspaces (Priority: P3)

A company with several workspaces links them once, with an admin of each workspace agreeing. After that, one deactivation or profile change in the IdP applies in every linked workspace.

**Why this priority**: It matters greatly to multi-workspace customers, but the feature is complete for single-workspace customers without it.

**Independent Test**: Link two of three workspaces that share an allowed domain. Deactivate someone who has accounts in all three; only the two linked workspaces change.

**Acceptance Scenarios**:

1. **Given** two linked workspaces, **When** a person is deactivated in the connected one, **Then** their account with the same email in the linked one is also suspended within 60 seconds, and all access there ends.
2. **Given** an unrelated workspace that lists the same email domain but has not agreed to a link, **When** any directory request is processed, **Then** nothing in that workspace is read, changed or revealed.
3. **Given** a person has an account only in a linked workspace, **When** the IdP looks them up by email in the connected workspace, **Then** no match is returned, so the IdP goes on to create their account.
4. **Given** a role or group change in the connected workspace, **When** it is applied, **Then** roles and groups in linked workspaces are unchanged.
5. **Given** a link, **When** an admin of either workspace ends it, **Then** changes stop flowing immediately.

---

### User Story 8 - Hand over a leaver's integrations (Priority: P3)

When a leaver owned API keys or app authorizations, admins get a list of what stopped and can set up a replacement under another person.

**Why this priority**: It limits disruption after offboarding, but must never delay the end of the leaver's access.

**Independent Test**: Deactivate a person who owns an API key and an app authorization. Both stop at once, appear in the admins' handover list, and can be replaced under another owner.

**Acceptance Scenarios**:

1. **Given** a deactivated person who owned API keys and app authorizations, **When** the handover email is sent, **Then** admins see each item's name, type, scope, last use and former owner, but no secret values.
2. **Given** an item in the handover list, **When** an admin reassigns an API key to an active person, **Then** a new key belonging to that person is created with no more access than the old one, and the old key stays unusable.
3. **Given** 14 days have passed since deactivation, **When** the period ends, **Then** the items leave the handover list and the daily email stops.

### Edge Cases

**People**

- The IdP sends a person who is already managed under the same or a different directory identifier: the request is refused as a conflict, without changes. The one exception is a person suspended by the directory who returns with the same identifier; they are reactivated.
- An email address is reused for a different new hire: the new identifier does not match the suspended account, so the leaver's account and content are not handed to the new person. An admin resolves the conflict (FR-019).
- `userName` and the primary email differ, or the email is missing or invalid: the request is refused with an explanation and nothing changes.
- An email change collides with another account in the connected workspace: the whole request is refused as a conflict. If it collides only in a linked workspace, that workspace's email is left unchanged and the problem is reported in the log and overview.
- The IdP provisions someone whose domain is not in the allowed domains list: they are accepted, because the assignment is an explicit invitation. The list continues to govern self-service sign-up.
- The matched account is a pending invitation: it becomes the person's directory-managed account.
- A photo cannot be fetched or is unsafe: the person is still created or updated and keeps their previous photo.
- A person is deactivated while a welcome email is waiting to be sent: it is not sent.

**Roles and groups**

- The initial import arrives before groups have been pushed: admins could be demoted until their groups arrive. The last active admin is always kept, and turning the feature on warns admins to push role groups first.
- The directory supplies an unknown role: the request is refused; the role is not guessed.
- A mapped group is deleted or removed: its mapping stops giving a role and members' roles are worked out again. The mapping is flagged as inactive.
- A member reference points to someone outside the connected workspace: the request is refused and no members change.
- One entry in a 1,000-member change is invalid: the whole request fails and none of it is applied.
- A group name exceeds 255 characters: it is shortened for display; group identity never depends on the name.
- SSO sign-in reports different groups, name or email from the directory: the directory's values are kept.

**Connection and log**

- Requests arrive with a missing, unknown, expired or revoked token: they are refused identically, reveal no workspace, and are not placed in any workspace's log.
- The IdP exceeds the request limit: it gets a "try again later" response with a wait time. Requests for other connections are unaffected.
- A request body is malformed or too large: it is refused. The log records its metadata and why it was refused, but not the unparsed content, which could contain secrets.
- Two requests update the same person or group at once: they are applied one after another, and neither is partly lost.
- Directory Sync is turned off while requests are in flight: no change starts after it is off.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and connection

- **FR-001**: Admins, and only admins, MUST be able to turn Directory Sync on or off in **Settings → Authentication**. It MUST be available on cloud Business and Enterprise plans and on every self-hosted install, subject to staged cloud rollout.
- **FR-002**: Self-hosted installs MUST need no configuration to use the feature, and operators MUST be able to hide and disable it completely, including the directory interface, with `SCIM_ENABLED=false`.
- **FR-003**: Admins and directory managers MUST be able to choose the IdP (Okta, Entra ID, JumpCloud, OneLogin or Other). The choice sets the help text and the name used in badges.
- **FR-004**: Admins and directory managers MUST be able to generate a connection token. It MUST be shown once, be impossible to retrieve afterwards, and be stored only in a form from which it cannot be recovered. Tokens MUST be generated from a signed-in app session, not with an API key or connected app.
- **FR-005**: Generating a new token MUST leave only the immediately previous one valid, for at most one hour. Admins and directory managers MUST also be able to revoke the previous token at once.
- **FR-006**: The workspace a request acts on MUST be determined solely by its token. A token MUST grant access only to the directory interface.
- **FR-007**: Turning Directory Sync off MUST immediately invalidate all its tokens and outstanding welcome links and stop processing. People and groups MUST keep their current state and become editable in Outline. Turning it on again MUST require a new token. Losing plan eligibility MUST have the same effect as turning it off.
- **FR-008**: The **Overview** tab MUST show the number of people provisioned, the number of groups, the time of the last request, errors in the last 24 hours, and unresolved problems that need attention.

#### Directory interface

- **FR-009**: The system MUST provide the SCIM 2.0 (RFC 7643/7644) Users and Groups resources, supporting read, list, create, replace, partial update and delete, plus the ServiceProviderConfig, ResourceTypes and Schemas resources, at one address shared by all workspaces.
- **FR-010**: Lists MUST support paging, attribute selection and these equality filters: `userName`, `externalId`, `emails[type eq "work"].value`, `displayName` (groups) and `id`. Any other filter MUST be refused with `400 invalidFilter`. Email comparisons MUST ignore letter case.
- **FR-011**: The system MUST accept these known IdP behaviors: `active` sent as text; partial updates with no `path` and an object value; emails with no `type`, where the first is primary; full replacement used for every change, including deactivation; and a `password` attribute, which MUST be accepted, ignored and never stored.
- **FR-012**: Each request MUST either apply completely in the connected workspace or change nothing there, and its response MUST show the resulting state. Group changes of up to 1,000 members per request MUST be supported.
- **FR-013**: Errors MUST use the SCIM error format, say what to correct, and reveal no internal details or information about other workspaces.
- **FR-014**: The system MUST sustain at least 25 requests per second per connection and MUST limit each connection to 50 per second. Repeated failed authentication attempts MUST also be limited.
- **FR-015**: Any reuse of earlier lookup answers MUST be confined to the workspace that asked, MUST happen only after the token is checked, and MUST NOT return an answer made out of date by a change to people or groups, whether that change came from the directory, Outline, sign-in or a linked workspace.

#### People

- **FR-016**: Creating a person MUST first look for an account with the same email in the connected workspace, ignoring letter case. An unmanaged match MUST be linked and marked directory-managed; with no match, an account MUST be created.
- **FR-017**: A directory identifier MUST be unique within a workspace. Creating a person whose identifier or email belongs to an already-managed account MUST be refused as a conflict, except as stated in FR-018.
- **FR-018**: Creating a person who matches a directory-suspended account on both email and directory identifier MUST reactivate that account.
- **FR-019**: When a suspended account blocks a new person with the same email but a different identifier, an admin MUST be able either to confirm it is the same person, which clears the old identifier so that the next attempt links the account, or to remove the old account using the existing removal process.
- **FR-020**: `userName` and the primary email MUST be the same address, which becomes the account email. The directory MUST be able to update name, email, title and photo; title MUST be shown on the person's profile. Photos MUST be fetched with the same safeguards as SSO photos.
- **FR-021**: While a person is directory-managed, their name, email, title, photo and role MUST NOT be changeable in Outline by anyone through any route, including their own profile, other interfaces and SSO sign-in. The controls MUST be read-only and show "Managed by <IdP>".
- **FR-022**: The "Managed by <IdP>" badge MUST be visible to admins and directory managers, and to people viewing their own profile settings, but not to other members.

#### Deactivation and reactivation

- **FR-023**: `active: false` and delete requests MUST suspend the person. The directory interface MUST never delete a person's account or content.
- **FR-024**: Suspension MUST end all of the person's access within 60 seconds of the request: web and mobile sessions, live editing, API keys, connected apps, and unused sign-in and welcome links. There MUST be no grace period.
- **FR-025**: The directory MUST only reactivate people whom the directory suspended. A suspension made by an admin MUST remain until an admin lifts it. While Directory Sync is on, admins MUST NOT be able to lift a suspension made by the directory.
- **FR-026**: Reactivation MUST restore access with the role and directory groups the directory currently states, including changes sent while the person was suspended. It MUST NOT restore earlier sessions, API keys, app authorizations or the directory manager permission.
- **FR-027**: The directory MUST NOT suspend or demote the last active admin of any workspace. Such a request MUST be refused for the connected workspace, or skipped for a linked one, and reported in the log and overview and by email to that workspace's admins and directory managers.

#### Roles

- **FR-028**: A person's role MUST be, in order: the role supplied by the IdP in the Outline extension (`urn:ietf:params:scim:schemas:extension:outline:2.0:User`); otherwise the highest role mapped to their directory groups (Admin, then Member, Viewer, Guest); otherwise the default role. Values other than these four MUST be refused.
- **FR-029**: Admins and directory managers MUST be able to edit the default role and mappings in **Settings → Directory sync → Roles**, subject to FR-031. The default role MUST start as Member and MUST NOT be Admin.
- **FR-030**: Mappings MUST refer to the directory group itself, not its name, so that a renamed or same-named group cannot gain a role. A change to mappings or the default role MUST be applied to every directory-managed person within one minute.
- **FR-031**: Only admins MUST be able to add, change or remove a mapping that grants Admin.
- **FR-032**: A connection token MUST be able to grant Admin, reactivate someone as an admin, or change an admin's email only if an admin explicitly approved that token for admin changes, whether when generating it or later. Without approval, those changes MUST be refused, in the connected and linked workspaces alike; all other changes, including removing Admin from someone or deactivating an admin, MUST still work. The settings MUST make a pending approval visible and explain its effect.
- **FR-033**: Admins MUST be notified by email when the directory grants or removes Admin, suspends an admin, or a directory manager generates a token.

#### Groups

- **FR-034**: A pushed group MUST become an Outline group using the IdP's display name and MUST keep its link to the IdP group when renamed. It MUST NOT take over an existing Outline group solely because the names match.
- **FR-035**: Groups created by the directory MUST NOT be renamed, deleted or have their members edited in Outline by any route while Directory Sync is on. Admins MUST still be able to choose which collections and documents they can access.
- **FR-036**: Membership changes MUST take effect before the IdP receives its response. Members MUST be people in the connected workspace.
- **FR-037**: Membership reported by the directory MUST be kept and reported back for everyone, including guests and suspended people, and used to work out roles. In keeping with existing rules, guests MUST NOT gain content access through groups.
- **FR-038**: Group sync at sign-in MUST NOT change a directory-created group or its members.
- **FR-039**: Deleting a group through the directory MUST remove the Outline group and the access it gave, and re-evaluate affected roles, without deleting people or content.

#### Welcome and email-change messages

- **FR-040**: A welcome email with a **Get started** button MUST be sent when the directory creates or reactivates an account. It MUST NOT be sent on linking an active account, nor separately from linked workspaces. The person's status MUST be checked again just before sending.
- **FR-041**: **Get started** MUST sign the person in directly and open their home page, provided the workspace permits it (FR-043), the person is active, and they have not yet signed in by any other method. Otherwise it MUST open the workspace's normal sign-in page.
- **FR-042**: The welcome link MUST be valid for 7 days and give one direct sign-in, which the person confirms on the page so that automated scanners do not use it up. When opened again within the 7 days, it MUST offer to send a fresh, single-use, short-lived sign-in link to the account email, under the same conditions as FR-041. It MUST stop working when the person is suspended, their email changes, or a newer welcome link is sent.
- **FR-043**: Admins, and only admins, MUST control whether people can sign in from the welcome email. The setting MUST default to on where email sign-in is on, and off where it is off, and MUST explain that turning it on lets new people in before SSO. No other sign-in setting may be changed or bypassed by this feature.
- **FR-044**: When the directory changes an email, a message headed "Your Outline sign-in email changed" MUST be sent to the new address, with a **Get started** button that follows FR-041 to FR-043. A notice without any sign-in link MUST be sent to the old address.

#### Handover of integrations

- **FR-045**: For 14 days after a directory deactivation, admins MUST be able to see the API keys and app authorizations that stopped working, with name, type, scope, last use and former owner. They MUST receive one daily email while items are outstanding, and none otherwise. Secrets MUST never be shown.
- **FR-046**: Reassigning an API key MUST create a new key owned by an active person, with no more access than the original and limited by the new owner's permissions; the new value MUST be shown once, only to that owner. Reassigning an app authorization MUST ask the new owner to authorize the app themselves. The leaver's credentials MUST NOT be revived.

#### Several workspaces

- **FR-047**: Workspaces MUST be linked only when they share at least one allowed domain **and** an admin of each has explicitly agreed. The request MUST explain what the link permits. Outline MUST NOT list or suggest other workspaces that share a domain.
- **FR-048**: An admin of either workspace MUST be able to end a link at any time. A link MUST also end when the workspaces no longer share an allowed domain. Accounts then keep their current state.
- **FR-049**: Deactivation, reactivation and changes to name, email, title and photo MUST be applied within 60 seconds to accounts with the same email in linked workspaces, matching on the email held before the change. Roles, groups and account creation MUST NOT cross workspaces. While the link lasts, those profile fields on accounts it covers MUST be read-only in the linked workspace, as in FR-021, but roles MUST stay editable there.
- **FR-050**: A linked workspace with its own active directory connection MUST be governed by that connection and MUST NOT receive changes from another. A directory MUST only reactivate linked accounts that it suspended itself.
- **FR-051**: Email and other list lookups MUST return only people in the connected workspace. Reading, replacing, updating or deleting by id MUST also accept the id of the person's account in a linked workspace, resolving to their account in the connected workspace where there is one. Ids from any other workspace MUST be answered as "not found".
- **FR-052**: A failure in one linked workspace MUST NOT prevent the change in the connected or other linked workspaces. It MUST be retried where that can help, and reported in the log and overview if it is not resolved. Changes MUST appear in the audit history of the workspace where they occurred.

#### Permissions

- **FR-053**: Admins, and only admins, MUST be able to allow or remove "Manage directory sync" for a person from **Settings → Members**. The person MUST be an active Member of that workspace; guests and viewers are not eligible. Losing eligibility, including by suspension, MUST remove the permission. The directory interface MUST NOT be able to grant it.
- **FR-054**: Directory managers MUST be able to manage only their own workspace's connection, mappings (subject to FR-031) and sync log. The permission MUST NOT reveal or change any other admin setting, or otherwise alter their role.

#### Sync log, audit and monitoring

- **FR-055**: Every request with a valid token MUST be logged with its time, method, path, query, status, duration, headers, request body and response body. Logging MUST NOT delay or change the response to the IdP.
- **FR-056**: Before an entry is stored, connection tokens, authorization and cookie headers, passwords and any other credential values MUST be replaced with a visible marker, wherever they appear in the request, including nested values and partial updates. Field names MUST be kept, and all other content MUST appear as sent. The same MUST apply to operational logs and error reports.
- **FR-057**: Admins and directory managers MUST be able to filter the log by status, method and resource, and by an email or directory identifier anywhere in the request. Content sent by the IdP MUST be displayed as plain text.
- **FR-058**: **Download** MUST export the entries matching the current filter as JSON, in the shape shown on screen, and each download MUST be recorded in the audit history.
- **FR-059**: Log entries MUST be deleted after 30 days, with clean-up running at least daily, including after Directory Sync is turned off.
- **FR-060**: Changes made by the directory MUST appear in the audit history as made by "Directory sync", identifying the connection. Turning the feature on or off, token and approval changes, mapping changes, permission changes, workspace links and handovers MUST record who made them.
- **FR-061**: Operators MUST be able to monitor request counts by status and IdP, typical and slowest response times, how often lookup answers are reused, and the time from deactivation request to suspension. Each request MUST produce one operational log line with method, path without personal data, status, duration and workspace.

### Key Entities *(include if feature involves data)*

- **Directory connection**: a workspace's single link to its IdP. Holds the IdP type, current and previous token (non-recoverable) and expiry, whether each token is approved for admin changes, default role, role mappings, welcome sign-in setting, who created it and last request time.
- **Person (existing account, extended)**: gains a directory identifier unique within the workspace, whether they are directory-managed, a title, the origin of any suspension (an admin or a specific directory), and whether they may manage Directory Sync.
- **Directory group**: the link between an IdP group and an Outline group. Holds the directory identifier, full name and originating connection, and the memberships the directory reports.
- **Role mapping**: a rule that members of a directory group receive a role.
- **Workspace link**: an agreement between two workspaces, with the admin who agreed on each side and when.
- **Sync log entry**: a redacted record of one request and its response, kept for 30 days.
- **Handover item**: a record of a leaver's stopped API key or app authorization, its former owner, its 14-day end date, and whether it was replaced. It contains no secret.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Half of all deactivations take full effect within 5 seconds of the IdP's request, and 99% within 60 seconds, across sessions, live editing, API keys and connected apps in the connected and linked workspaces.
- **SC-002**: Okta, Entra ID, JumpCloud and OneLogin all pass their published provisioning test suites before general availability, without custom configuration.
- **SC-003**: 30% of Business and Enterprise workspaces with more than 100 members connect a directory within 90 days of general availability.
- **SC-004**: Support tickets tagged `offboarding` fall by 60% quarter over quarter.
- **SC-005**: A 9,000-person directory completes its full check of every person in each 40-minute cycle, for 24 hours, with no sync errors caused by load.
- **SC-006**: In testing with several workspaces that share an email domain, zero directory requests read, change or reveal anything in a workspace that has not agreed to a link.
- **SC-007**: In testing, a directory manager has no successful way to gain or grant Admin without an admin's approval.
- **SC-008**: Zero usable credentials are found in stored log entries, downloads or operational logs when tested with every supported IdP, including password sync turned on.
- **SC-009**: At least 95% of newly provisioned people who select **Get started** within 7 days reach their home page without help from IT.
- **SC-010**: An admin can connect a supported IdP, from turning the feature on to a successful connection test, in under 10 minutes using the setup guide.
- **SC-011**: A directory manager can find and download a specific failed request in under 2 minutes.
- **SC-012**: After a role mapping change in a 9,000-person workspace, everyone has the correct role within one minute.

## Assumptions

### Decisions that change the PRD

No one was available to confirm these. Each needs sign-off from the product owner, and those marked **(security)** also from the Identity & Access lead.

1. **Workspace linking needs both admins' agreement (security).** PRD §8.4 treats workspaces that share an allowed domain as one company, with no setup. Outline does not verify who owns an allowed domain, so on cloud anyone could list another company's domain and then suspend its people or change their emails. A shared domain is therefore necessary but not sufficient. Cost: a one-time setup step for customers such as Halvorsen.
2. **API keys and connected apps stop immediately (security).** PRD FR-20 keeps them working for 14 days, which contradicts goal G2 and would leave a leaver holding working credentials. Suspension also ends them today. The 14-day window becomes a period for replacing stopped integrations. Cost: a leaver's integrations stop until they are replaced; moving shared integrations to a long-lived owner beforehand avoids this.
3. **Secrets are removed from the sync log (security).** PRD FR-24 and §8.6 store requests exactly as received. That would keep live connection tokens and, with Okta's password sync, employees' passwords, in a log that is downloaded and sent to third parties. Everything else is still shown as sent.
4. **Admin rights need an admin's approval (security).** The PRD lets directory managers edit every mapping and generate tokens, either of which would let them make themselves an admin. FR-029 and FR-031 to FR-033 close this. Cost: after a directory manager rotates the token, admin changes wait for one approval; everything else keeps working. Removing Admin never waits for approval.
5. **The welcome link gives one direct sign-in, then sends fresh links (security).** PRD FR-17 makes one link reusable for 7 days, so anyone who obtained a forwarded or logged email could sign in as that person. Fresh links to the same inbox still support several devices for 7 days.
6. **Admins decide whether the welcome email can bypass SSO-only sign-in (security).** PRD FR-16 always allows it, which would silently override a workspace that turned email sign-in off, and conflicts with the non-goal that sign-in methods work as they do today. SSO already links to a provisioned account on first sign-in, so SSO-only workspaces have a way in by default. Pinecrest can turn the setting on if email sign-in is off there.
7. **Lookup by email covers only the connected workspace.** PRD FR-22 also returns matches from other workspaces. An IdP that gets a match does not create the person, so they would never get an account in the connected workspace, contradicting G1. Ids from linked workspaces are still accepted.
8. **Reused lookup answers are separated by workspace and always current (security).** The reuse key in PRD §8.5 does not include the workspace, so one customer could receive another's people. Its 10-minute reuse also ignored changes made outside the directory interface.
9. **The directory cannot undo an admin's suspension.** PRD FR-10 would reactivate anyone on `active: true`, which some IdPs send with every update, undoing a deliberate security action.
10. **The last active admin is protected.** This keeps today's rule. It means one leaver, the sole admin, is not suspended automatically; the alert makes this visible so that IT can appoint another admin and retry.
11. **A linked workspace with its own directory connection follows that connection.** PRD FR-21 applies changes everywhere, which would make two directories compete: removing someone from one workspace's app would remove them from all.

### Answers to the PRD's open questions

1. **Group memberships after reactivation**: they are restored as last stated by the directory, including changes received during suspension. This works for IdPs that re-push memberships and for those that do not.
2. **Badge visibility**: admins, directory managers and the person themselves only.
3. **Long group names**: shortened to 255 characters for display, with the full name kept and returned to the IdP. Rejecting them would fail the group's sync.
4. **Default role**: Member on every plan; admins can choose Viewer or Guest.

### Other assumptions

- Existing suspension, role, group, email, avatar, audit and SSO linking behavior is reused, except where a requirement says otherwise.
- The IdP is trusted to state who its people are; its ownership of email addresses is not verified again. Whoever holds the token has the directory's authority over non-admin accounts, so admins should grant "Manage directory sync" accordingly.
- Matching an existing member brings their role under directory control. The setup screen warns admins about this before the first sync.
- Lists return all people in the connected workspace, including unmanaged and suspended ones, so that the IdP can match them.
- A deleted (therefore suspended) person can still be read and is reported as inactive.
- Turning Directory Sync on does not stop people from joining through SSO or invitations. Workspaces that want directory-only access use the existing invitation and sign-in settings.
- Setup guides for each IdP are published on the documentation site, outside this repository.

### Dependencies

- Each IdP's provisioning test suite and a test tenant.
- Working outbound email for welcome, change and handover messages. Provisioning itself does not depend on email delivery.
- Cloud rollout: design partners Halvorsen, Arcadia and Pinecrest from 15 March 2027; feature freeze 7 May 2027; general availability in 1.16 on 1 June 2027.

### Out of scope

- Deleting the accounts or content of deprovisioned people.
- Sending Outline changes back to the IdP.
- Mapping attributes other than those listed here.
- Changes to SSO account creation or sign-in methods, other than keeping directory-managed details from being overwritten.
- An organization object. When one is introduced (planned for the second half of 2027), it is expected to replace workspace links.
