# Feature Specification: Directory Sync (SCIM 2.0 provisioning)

**Feature Branch**: `001-directory-sync`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Directory Sync (SCIM 2.0 provisioning), draft v0.6, 8 December 2026. Let a company's identity provider (Okta, Microsoft Entra ID, JumpCloud, OneLogin) manage who is in Outline: accounts are created before day one, removed people lose access when IT offboards them, pushed groups become Outline groups, and an IdP group can decide someone's role."

**Terms used below**

- **IdP**: the company's identity provider.
- **Connection**: a workspace's Directory Sync setup. A workspace has at most one.
- **Connected workspace**: the workspace whose token the IdP is using.
- **Linked workspace**: another workspace whose own admin has agreed to let the connected workspace's directory manage people there (FR-046).
- **Directory manager**: a Member whom an admin has allowed to run Directory Sync.
- **Directory-managed**: said of a person or group that the directory created or was matched to.

Decisions that differ from the PRD are listed under [Departures from the PRD](#departures-from-the-prd) and need product review.

## User Scenarios & Testing _(mandatory)_

### User Story 1 - Connect a directory (Priority: P1)

An admin turns on Directory Sync. They, or a directory manager, choose the IdP, generate a token, paste the token and base URL into the IdP's Outline app, and run its connection test.

**Why this priority**: Nothing else works without a connection.

**Independent Test**: Turn the feature on in an eligible workspace, generate a token, send a connection test and a user lookup, and see both in Overview and Log.

**Acceptance Scenarios**:

1. **Given** an eligible workspace, **When** an admin turns on Directory Sync in Settings → Authentication, **Then** Settings → Directory sync becomes available to admins and directory managers.
2. **Given** the Directory sync page, **When** a token is generated, **Then** the token and base URL are shown with Copy buttons, and the token cannot be displayed again after leaving the page.
3. **Given** a configured IdP, **When** it runs its connection test, **Then** the test succeeds and the request appears in the log within one second.
4. **Given** a working token, **When** a new one is generated, **Then** both work for one hour, after which only the new one works.
5. **Given** a token believed to be leaked, **When** someone who may generate tokens chooses to revoke the previous token now, **Then** it stops working immediately.
6. **Given** a connected directory, **When** an admin turns Directory Sync off, **Then** current and previous tokens stop working immediately, accounts keep their state, and their fields become editable in Outline again.

---

### User Story 2 - A new joiner is ready on day one (Priority: P1)

IT assigns a new hire to the Outline app. Outline creates the account with the right role and groups and emails a welcome message. The person clicks **Get started** and lands in Outline signed in, even if the workspace only allows SSO.

**Why this priority**: This is the main provisioning value (G1).

**Independent Test**: Provision a new person into an SSO-only workspace, open the welcome email on two devices, and confirm both get in with the right role and groups.

**Acceptance Scenarios**:

1. **Given** no account with that email, **When** the IdP creates the person, **Then** one account exists with the IdP's external ID and evaluated role, and one welcome email is sent.
2. **Given** an existing account in the workspace with the same email in different letter case, **When** the IdP creates the person, **Then** that account becomes directory-managed and no second account is created.
3. **Given** a person who has never signed in, **When** they open the link within 7 days and confirm, **Then** they are signed in directly and see their home page.
4. **Given** the link was already used on a phone, **When** the person opens it on a laptop within the 7 days, **Then** a one-time code is sent to their account email and entering it signs them in.
5. **Given** a used link that was forwarded or leaked, **When** someone without access to the person's mailbox opens it, **Then** they cannot sign in.
6. **Given** a mail scanner fetches the link, **When** no one confirms on the page, **Then** no session is created and the link is not used up.
7. **Given** the person later signs in with the workspace's SSO provider using the same verified email, **When** sign-in completes, **Then** their SSO identity is linked to the same account.

---

### User Story 3 - A leaver loses access in one step (Priority: P1)

IT disables a person in the IdP. Outline suspends them, ends every session, and stops their API keys and connected apps.

**Why this priority**: Late offboarding is the main security problem behind this feature (G2).

**Independent Test**: Give a person a browser session, an open document, an API key and an authorized app. Deactivate them through the IdP and confirm that all four stop working within 60 seconds.

**Acceptance Scenarios**:

1. **Given** an active person, **When** the IdP deactivates, unassigns or deletes them, **Then** the account is suspended, shown as "Suspended by <IdP>" with the time, and no content is deleted.
2. **Given** that suspension, **When** the person uses an existing session, collaboration connection, API key, connected app or welcome link, **Then** access is refused.
3. **Given** a person suspended by the directory, **When** the IdP reactivates them, **Then** the suspension is lifted and they are emailed.
4. **Given** a person suspended by an Outline admin, **When** the IdP sends an update marking them active, **Then** they stay suspended and the response reports them as inactive.
5. **Given** the workspace's only active admin, **When** the IdP deactivates or demotes them, **Then** the request fails with a clear reason and nothing changes.

---

### User Story 4 - Roles and groups come from the directory (Priority: P2)

Pushed groups appear in Outline. Role mapping turns membership of IdP groups into Outline roles. An admin can make the directory the only source of admin rights.

**Why this priority**: It delivers "the directory is the source of truth" (G3), but provisioning is useful without it.

**Independent Test**: Push `Contractors` and `Outline-Admins`, map them, move people between them, and check roles and group access.

**Acceptance Scenarios**:

1. **Given** a pushed group, **When** the IdP changes its members, **Then** access through that group changes immediately.
2. **Given** a person in several mapped groups, **When** their role is evaluated, **Then** they get the highest mapped role, unless the IdP sends an explicit role.
3. **Given** a mapping or default role change, **When** it is saved, **Then** every affected person has the right role within one minute.
4. **Given** admin control by the directory is on and `Outline-Admins` is mapped to Admin, **When** a directory-managed admin leaves that group, **Then** they stop being an admin.
5. **Given** a directory-managed person, **When** anyone tries to change their name, email or role through any Outline screen or API, **Then** the change is refused and the directory is named as the place to make it, except as FR-031 allows.
6. **Given** an existing Outline group named "Executives", **When** the IdP pushes a group with that name, **Then** a separate directory group is created and the existing group's members and access do not change.

---

### User Story 5 - Helpdesk runs the connection without admin rights (Priority: P2)

An admin allows a helpdesk member to manage Directory Sync. That person runs the connection day to day, but cannot use it to become an admin.

**Why this priority**: It is a commitment to customers (G4), but admins can run the feature until it exists.

**Independent Test**: Grant the permission to a Member, exercise every Directory Sync action, then try to use the page and the token to gain admin rights.

**Acceptance Scenarios**:

1. **Given** a Member, **When** an admin chooses Allow managing directory sync in Settings → Members, **Then** the Member can open Settings → Directory sync and gains no other admin setting.
2. **Given** a directory manager, **When** they try to map a group to Admin, turn on admin control, link workspaces, or grant the permission to someone, **Then** it is refused.
3. **Given** a token generated by a directory manager, **When** it is used to grant Admin or change an admin's email, **Then** the request is refused.
4. **Given** a directory manager, **When** an admin removes the permission, or they are suspended or stop being a Member, **Then** they lose access on their next action.

---

### User Story 6 - Troubleshoot a failed sync (Priority: P2)

A directory manager finds a failed request, sees what the IdP sent and what Outline returned, and downloads it for a support case. No usable credential appears in what they see or share.

**Why this priority**: Setup problems are common and otherwise turn into support tickets.

**Independent Test**: Send a failing update that includes a password and a bearer token. Find and download the entry, and confirm that everything except the secret values is there.

**Acceptance Scenarios**:

1. **Given** a failed request, **When** the log is filtered by status, method, resource, email or external ID, **Then** the entry is found.
2. **Given** an entry, **When** it is opened, **Then** headers, body and response are shown as sent, including unexpected attributes, with only secret values replaced by a visible "redacted" marker.
3. **Given** a filter, **When** Download is chosen, **Then** the JSON file holds exactly the matching entries, in the same shape and with the same redactions.
4. **Given** an entry older than 30 days, **When** the nightly cleanup has run, **Then** it is gone.

---

### User Story 7 - One change covers all the company's workspaces (Priority: P2)

A company with several workspaces links them once, with an admin's approval in each. After that, one deactivation or profile change in the IdP applies in all of them.

**Why this priority**: It completes one-step offboarding for companies with several workspaces, and it builds on Story 3.

**Independent Test**: Link two of three workspaces that share an allowed domain, deactivate a person who has accounts in all three, and confirm that only the two linked accounts are suspended.

**Acceptance Scenarios**:

1. **Given** workspaces A and B, **When** an admin of A requests a link and an admin of B approves it from B, **Then** the link takes effect and both workspaces show it.
2. **Given** a workspace that lists the same allowed domain but has not approved a link, **When** A's directory looks up, changes or deactivates people, **Then** nothing in that workspace is read, revealed or changed.
3. **Given** a link, **When** the directory deactivates, reactivates or updates a person, **Then** the same change applies to their account in B, while B's roles and groups are untouched.
4. **Given** a link, **When** an admin of either workspace removes it, **Then** cross-workspace reads and changes stop immediately.
5. **Given** the IdP holds the ID of a person's account in B, **When** it uses that ID with A's token, **Then** the request works while the link exists and returns "not found" otherwise.

---

### User Story 8 - Hand over a leaver's integrations (Priority: P3)

When a leaver had API keys or connected apps, workspace admins get a list and 14 days to arrange replacements. The leaver's own credentials have already stopped working.

**Why this priority**: It limits disruption after offboarding, but offboarding is safe without it.

**Independent Test**: Deactivate a person who has a key and an authorized app. Confirm both fail at once, the admin email lists them, and Reassign lets a colleague create a replacement.

**Acceptance Scenarios**:

1. **Given** a leaver with keys or app authorizations, **When** the daily email is sent, **Then** admins see each item's name, type, scope, last use and days left, with no secret values.
2. **Given** a listed item, **When** an admin reassigns it to an active person, **Then** that person is asked to create a new key or authorize the app themselves, and the old credential still does not work.
3. **Given** 14 days have passed or every item is dealt with, **When** the next daily email is due, **Then** those items are no longer listed.

### Edge Cases

**People**

- The IdP creates someone who is already directory-managed, or uses an external ID or email that belongs to a different account in the workspace: the request fails as a uniqueness conflict and nothing changes.
- The user name and primary email differ, or the email is missing or invalid: the request is rejected with a reason.
- The IdP creates someone as inactive: the account is created suspended and no email is sent.
- An update leaves out the active state: the state does not change.
- A person is assigned who has an account only in a linked workspace: an account is also created in the connected workspace.
- A photo cannot be fetched or points to a private network address: the rest of the update succeeds and the photo is skipped.
- Email delivery is not configured (some self-hosted installs): provisioning works, and Overview warns that messages are not being sent.

**Roles and groups**

- An unknown role value is sent: the request is rejected.
- A mapped group is deleted in the IdP: the mapping stops applying and roles are re-evaluated.
- A role re-evaluation would remove the last admin: that person keeps Admin, others are processed, and Overview shows a warning.
- A group change includes someone unknown: the whole request fails and no members change.
- A group change refers to a person by their linked-workspace ID: it applies to their account in the connected workspace.
- A pushed group name is longer than 255 characters: it is shortened, and later pushes still match by the group's ID.
- Sign-in group sync is also enabled: it never changes a directory-managed group's name or members.

**Security and operations**

- A token is missing, wrong, expired or revoked, or its workspace is suspended, deleted or no longer eligible: every such request gets the same "unauthorized" response.
- A SCIM token is used on Outline's normal API, or an API key, app token or session is used on the SCIM API: it is refused.
- Two workspaces send identical list queries: each only sees its own results.
- A change succeeds in the connected workspace but cannot be applied in a linked one, for example because the person is its last admin: the other workspaces are still updated, and the failure is shown in both workspaces and sent to the linked workspace's admins.
- The log cannot be written: the IdP's request still succeeds, and operators are alerted.
- A request body is not valid JSON: it is rejected, and the log entry records the failure without storing the unreadable body.

## Requirements _(mandatory)_

### Functional Requirements

#### Availability and connection

- **FR-001**: Directory Sync MUST be available to cloud workspaces on Business and Enterprise plans, behind a `directorySync` feature flag until general availability, and to every self-hosted install with no required configuration. `SCIM_ENABLED=false` MUST hide it and disable its endpoints.
- **FR-002**: Only admins MUST be able to turn Directory Sync on or off. Turning it off, or losing eligibility, MUST stop all tokens immediately and leave accounts in their current state. Turning it off MUST make directory-managed fields and groups editable again.
- **FR-003**: Admins and directory managers MUST be able to choose the provider (Okta, Entra ID, JumpCloud, OneLogin or Other), which sets the help text and badge label.
- **FR-004**: Authorized people MUST be able to generate a token, subject to FR-032. It MUST be unguessable, start with `ol_scim_`, be shown only once, and be stored so that it cannot be recovered.
- **FR-005**: Generating a new token MUST keep only the immediately previous one valid, for one hour. It MUST also be possible to revoke the previous token at once.
- **FR-006**: Overview MUST show the number of people provisioned, the number of groups, the last request time, errors in the last 24 hours, and outstanding warnings.

#### SCIM service

- **FR-007**: Outline MUST provide SCIM 2.0 (RFC 7643/7644) at one base URL for all workspaces, `/scim/v2`. It MUST support create, read, list, replace, partial update and delete for Users and Groups, plus ServiceProviderConfig, ResourceTypes and Schemas, using SCIM's own response and error formats.
- **FR-008**: Lists MUST support `filter`, `startIndex`, `count` and `attributes`. Supported filters are equality on `userName`, `externalId`, `emails[type eq "work"].value`, `displayName` (groups) and `id`. Any other filter MUST return `400 invalidFilter`.
- **FR-009**: Every SCIM request MUST be authenticated by a connection's token in the `Authorization: Bearer` header, and the workspace MUST be determined only from that token. SCIM tokens MUST NOT work anywhere else in Outline, and no other credential may work on the SCIM service.
- **FR-010**: Every read and write, including those by ID and group member references, MUST be confined to the connected workspace and, only where FR-045 to FR-050 allow, its linked workspaces. Anything outside that MUST be reported as not found.
- **FR-011**: Requests MUST be limited to 50 per second per token, with a standard "try again later" response above that. Repeated failed authentication from one source MUST also be limited.
- **FR-012**: The service MUST accept these known IdP behaviors without custom configuration: Okta's active state sent as text; Okta's `password` attribute, which is ignored and never stored; Entra's partial updates with no path and an object value; OneLogin's emails with no type, where the first is primary; and JumpCloud's full replacement for every change.
- **FR-013**: Each write to the connected workspace MUST be applied completely or not at all, and the response MUST show the final state. A group change with 1,000 members MUST be supported. Request bodies above 1 MB MUST be rejected.
- **FR-014**: If list results are reused to handle load, reuse MUST be separate for each connected workspace. A change made through SCIM MUST show in the next list request, including in linked workspaces and in resources that embed the changed one. A change made elsewhere in Outline MUST show within 10 minutes. Removing a link MUST take effect at once. Reads by ID MUST always be current.

#### People

- **FR-015**: Creating a person MUST first match an existing account in the connected workspace by exact, case-insensitive email. A match MUST record the external ID and make the account directory-managed. External IDs MUST be unique within a workspace.
- **FR-016**: The user name and primary email MUST be the same address, which becomes the account email.
- **FR-017**: The directory MUST be able to set name (formatted, or given plus family name), job title and photo. Job title is new and MUST be shown on the person's profile. Photos MUST follow the same rules and safeguards as photos imported from SSO, including never fetching from private network addresses.
- **FR-018**: Name, email and role of directory-managed people MUST be read-only in every Outline interface and API, including for the person themselves, and MUST NOT be overwritten by SSO sign-in. The only exception is FR-031. Settings → Members MUST show a "Managed by <IdP>" badge.
- **FR-019**: An email change through SCIM MUST take effect immediately, invalidate outstanding sign-in links and codes for that person, and be refused if another account in the workspace has the address.
- **FR-020**: Marking a person inactive or deleting them through SCIM MUST suspend them. SCIM MUST never delete accounts or content.
- **FR-021**: Marking a person active MUST lift a suspension only if the directory applied it. A suspension by an Outline admin MUST remain until an admin lifts it.
- **FR-022**: Workspaces MUST always keep at least one active admin. A SCIM request that would break this MUST fail with a clear reason.

#### Roles and groups

- **FR-023**: A directory-managed person's role MUST come from, in order: the `role` attribute of `urn:ietf:params:scim:schemas:extension:outline:2.0:User`; the highest role mapped to their groups; the default role. Allowed values are admin, member, viewer and guest, subject to FR-029 to FR-031.
- **FR-024**: The default role MUST be Member unless changed, and MUST NOT be settable to Admin.
- **FR-025**: A change to the mapping or default role MUST be applied to every directory-managed person within one minute. A change to a person's groups MUST update their role as part of the same request.
- **FR-026**: Pushed groups MUST become Outline groups with the IdP's display name, matched by the IdP's group identity and never by name alone. Their name and members MUST NOT be editable in Outline by anyone, including group admins, or changed by sign-in group sync.
- **FR-027**: Only groups pushed through the workspace's own connection may be used in role mapping.
- **FR-028**: Deleting a group through SCIM MUST remove the directory group and the access it gave, and re-evaluate its members' roles. It MUST NOT delete people or content.

#### Protecting admin rights

- **FR-029**: A connection MUST have a setting, **Let the directory manage admins**, that is off by default and that only admins can change.
- **FR-030**: While the setting is off, SCIM MUST NOT grant Admin, remove Admin, or change an Admin account's email. Requests that explicitly ask for this MUST be refused with a clear reason. Role mapping and the default role MUST leave existing Admins unchanged, so matching or updating an Admin account otherwise succeeds, and any existing mapping to Admin MUST have no effect. Directory deactivation of admins MUST still work, subject to FR-022.
- **FR-031**: While the setting is off, admins MUST still be able to grant or remove the Admin role of directory-managed people in Outline. When Admin is removed, the role returns to the one the directory gives.
- **FR-032**: While the setting is on, FR-023 MUST apply to admins as to everyone else, and only admins may generate tokens or add, change or remove a mapping to Admin. Turning the setting on MUST invalidate all existing tokens, so that an admin has to generate a new one.

#### Directory managers

- **FR-033**: Admins MUST be able to allow or stop a Member managing Directory Sync from Settings → Members. It MUST end automatically when the person is suspended or stops being a Member, and MUST NOT return by itself.
- **FR-034**: Directory managers MUST be able to open Settings → Directory sync, choose the provider, generate and revoke tokens (subject to FR-032), edit the default role and non-Admin mappings, and read and download the log, in their own workspace only. They MUST gain nothing else.
- **FR-035**: Permission checks MUST be enforced by the server on every action. Managing the connection, granting the permission, and managing links MUST require a signed-in session and MUST NOT be possible with an API key or connected app.
- **FR-036**: When a directory manager loses the permission, admins MUST be prompted to replace the token, because that person may still have a copy.

#### Welcome and email-change messages

- **FR-037**: Outline MUST send a welcome email with a **Get started** button when the directory creates or reactivates an account, or matches one that has never been signed in to. Messages MUST only be sent once the change is final, and a delivery failure MUST NOT fail the IdP's request.
- **FR-038**: For a person who has never signed in, **Get started** MUST sign them in directly and open their home page, even when the workspace only allows SSO. For anyone who has signed in before, it MUST open the workspace's normal sign-in page.
- **FR-039**: A direct sign-in link MUST remain usable for 7 days. Its first confirmed use signs the person in. Every later use MUST also require a short-lived, single-use code sent to the account's email address. Attempts and code requests MUST be limited.
- **FR-040**: Opening a direct sign-in link MUST show which account and workspace it is for, and require confirmation before a session is created.
- **FR-041**: A direct sign-in link MUST stop working when it expires, the person is suspended, their email changes, a newer link is sent, Directory Sync is turned off, or the person signs in with SSO or another normal method. It MUST only give access to the one account and workspace it was issued for.
- **FR-042**: When the directory changes an email, Outline MUST send the new address a message headed "Your Outline sign-in email changed", with a button that follows FR-038. It MUST also notify the old address, without any sign-in link.

#### Deactivation and handover

- **FR-043**: Suspension by the directory MUST end web sessions, collaboration connections, API keys, app authorizations and outstanding sign-in links within 60 seconds. None of these may start working again on reactivation, except that API keys follow Outline's existing behavior for unsuspended people.
- **FR-044**: For 14 days after a directory deactivation, that workspace's admins MUST get a daily email listing the person's API keys and app authorizations, with a **Reassign** action. Reassigning MUST ask an active person in the same workspace to create their own replacement, limited to what that person may do. It MUST permanently revoke the old credential, even if the leaver is later reactivated, and MUST NOT reveal or transfer it. Only admins may reassign, and no email is sent when nothing is outstanding.

#### Several workspaces

- **FR-045**: Deactivation, reactivation and profile changes (name, email, title and photo) MUST apply to the person's account with the same email in each linked workspace. Email matching MUST use the address held before the change. FR-021 and FR-022 apply in each workspace.
- **FR-046**: A link MUST exist only after an admin of the connected workspace requests it and an admin of the other workspace approves it while signed in there. The approval screen MUST explain what the connected directory will be able to see and change. Sharing an allowed domain MUST NOT create a link or count as proof of common ownership.
- **FR-047**: A link request MUST NOT reveal whether a workspace exists or who is in it. Links apply in one direction, do not extend to a linked workspace's own links, and can be removed at any time by an admin on either side.
- **FR-048**: The email of an Admin account in a linked workspace MUST NOT be changed unless that workspace's admin explicitly allowed it when approving, and FR-029's setting is on in the connected workspace.
- **FR-049**: Reading and updating a person by ID MUST accept the ID of their account in a linked workspace, and the response MUST keep the ID that was used. Lookups by user name MUST search the connected workspace first, then linked ones, and return the first match. Unfiltered lists MUST contain only the connected workspace.
- **FR-050**: Role and group changes MUST affect only the connected workspace. When the IdP assigns a person who has an account only in a linked workspace, one MUST also be created in the connected workspace.
- **FR-051**: A failure in one linked workspace MUST NOT undo or block the change elsewhere. It MUST be retried where that can help, and otherwise reported to admins of both workspaces.

#### Sync log

- **FR-052**: Every request authenticated by a connection's token MUST be logged with time, method, path, query, status, duration, request headers, request body and response body. Logging MUST NOT delay or fail the response.
- **FR-053**: Before an entry is stored, the values of credentials MUST be replaced with a visible marker wherever they appear, including nested values and partial updates. This covers the authorization header, cookies, passwords, and any header or attribute whose name indicates a secret, token or key. Everything else MUST be kept as received. Original secret values MUST NOT be recoverable from the log, the download, events, server logs or error reports.
- **FR-054**: Only the workspace's own admins and directory managers may read or download its log. It MUST be filterable by status, method, resource, and email or external ID anywhere in the request. Downloads MUST match the current filter and the on-screen shape.
- **FR-055**: Log entries MUST be deleted after 30 days.

#### Audit and monitoring

- **FR-056**: Changes made by the directory MUST appear in the audit trail of the workspace they affect (`users.create`, `users.update`, `users.suspend`, `users.activate`, `groups.*`), attributed to "Directory sync" with source `scim` and the connection, not to a person.
- **FR-057**: Turning the feature on or off, generating or revoking tokens, mapping and default role changes, the admin-control setting, directory manager grants, link requests, approvals and removals, log downloads and reassignments MUST be recorded with the person who did them.
- **FR-058**: Operators MUST be able to see requests by status and IdP, response times, list-result reuse, and the time from deactivation request to suspension. Each request MUST produce one server log line with method, path, status, duration and workspace, and no credentials, query values or bodies.

### Key Entities _(include if feature involves data)_

- **Directory connection**: a workspace's single setup: provider, current and previous token (not recoverable), default role, role mapping, the admin-control setting, who created it, and last request time.
- **Role mapping entry**: pairs one directory-managed group with one role.
- **Person (existing account, extended)**: gains an external ID unique in the workspace, whether they are directory-managed, a job title, whether the directory applied their suspension, and whether they may manage Directory Sync.
- **Directory group (existing external group link, extended)**: ties an Outline group to the IdP group and the connection that pushed it.
- **Workspace link**: a one-way, approved relationship from a connected workspace to another: requester, approver, whether Admin emails are included, and status.
- **Sync log entry**: one redacted request and response, belonging to one workspace and connection, kept 30 days.
- **Handover item**: a record of a leaver's API key or app authorization (name, type, scope, last use, deadline, new owner), never including the credential.
- **Welcome link**: a time-limited way in for one account, with its first use and expiry tracked.

## Success Criteria _(mandatory)_

### Measurable Outcomes

- **SC-001**: Half of deactivations take effect within 5 seconds of the IdP's request and 99% within 60 seconds, across sessions, collaboration, API keys and connected apps.
- **SC-002**: Okta, Entra ID, JumpCloud and OneLogin each complete setup and provisioning with no custom configuration, and all four pass their published SCIM test suites before general availability.
- **SC-003**: 30% of Business and Enterprise workspaces with more than 100 members connect a directory within 90 days of general availability.
- **SC-004**: Support tickets tagged `offboarding` fall 60% quarter over quarter.
- **SC-005**: A directory of 9,000 people, each checked every 40 minutes, syncs continuously with no rate-limit rejections and no noticeable slowdown for people using Outline.
- **SC-006**: In testing, 100% of new people can get into an SSO-only workspace from the welcome email on three devices within 7 days.
- **SC-007**: A helpdesk member can connect a directory and find the cause of a failed sync without help from an admin, once allowed to manage Directory Sync.
- **SC-008**: In security testing, no directory manager or token they generated can obtain admin rights, and no workspace's data can be read or changed through another workspace's connection without an approved link.
- **SC-009**: In security testing, no usable credential is found in sync log entries, downloads, server logs or handover emails.
- **SC-010**: For directories of up to 9,000 people, every role mapping or default role change reaches everyone affected within one minute.

## Assumptions

### Departures from the PRD

These are deliberate. Each resolves a contradiction or a security problem in the PRD while keeping the need behind it. **Product and security owners should confirm them before planning is finalized.**

| PRD                                                                             | This specification                                                                          | Reason                                                                                                                                                                                                                                                       |
| ------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| §8.4: workspaces sharing an allowed domain are treated as one company           | Each workspace's admin must approve a link (FR-046)                                         | Allowed domains are not verified and any workspace can list any domain. An outsider could otherwise list a customer's domain and suspend its people, or change their email and sign in as them. Halvorsen needs a one-time approval in each extra workspace. |
| FR-20: a leaver's keys and app authorizations work for 14 more days             | They stop at once; the 14 days are for arranging replacements (FR-043, FR-044)              | It contradicts goal G2, and Outline already blocks suspended people's keys. Moving the same key to someone else would leave the leaver holding a working copy. Integrations will pause until replaced.                                                       |
| FR-24, §8.6: headers and body stored exactly as received                        | Stored as received except for credential values (FR-053)                                    | Every request carries the live SCIM token, and Okta may send people's passwords. The log is readable by helpdesk staff and is meant to be sent to third parties.                                                                                             |
| FR-17: the link can be reused freely for 7 days                                 | Reuse needs a code sent to the person's mailbox (FR-039)                                    | A freely reusable link is a week-long password that also bypasses SSO. People can still use several devices.                                                                                                                                                 |
| FR-16, FR-18: every message signs the person in directly                        | Direct sign-in only for people who have never signed in; others use normal sign-in (FR-038) | Otherwise anyone holding the token could redirect an existing person's email to themselves and open their account. SSO still finds the account, by linked identity or new email.                                                                             |
| FR-12, §11: directory managers can edit all mappings and always generate tokens | Admin-level control is reserved for admins (FR-029 to FR-032)                               | Otherwise a directory manager could make themselves an admin, contradicting goal G4. Arcadia turns the setting on, an admin generates the token, and helpdesk does the rest.                                                                                 |
| FR-10: marking someone active always lifts a suspension                         | Only lifts suspensions the directory applied (FR-021)                                       | IdPs resend the active state routinely, which would silently undo an admin's security action.                                                                                                                                                                |
| §8.5: reused list results are identified by resource and query only             | Kept separate for each workspace (FR-014)                                                   | All workspaces share one URL, so identical queries would otherwise return another company's people.                                                                                                                                                          |

### PRD open questions, resolved

1. **Group memberships on reactivation**: suspending does not remove memberships; they simply give no access. The IdP can keep changing them meanwhile, and the current ones apply on reactivation. This works for both Okta and Entra ID.
2. **"Managed by" badge**: shown to admins and directory managers, and to people on their own profile settings to explain read-only fields. Not shown to other members.
3. **Long group names**: shortened to 255 characters, not rejected.
4. **Default role**: Member on all plans.

### Other assumptions

- Holding a SCIM token is inherently powerful: it can provision, suspend and change the email of non-admin people. Redirecting an email could still let the token holder in where email sign-in is enabled. Notifying the old address, audit events and token replacement reduce this risk but do not remove it, so admins should grant the permission only to trusted staff.
- Assignment in the IdP is sufficient authorization to join. Invite-only and allowed-domain sign-up rules do not block provisioning.
- Accounts already in the workspace but never sent by the IdP are left unmanaged and unchanged. Making the directory the only source of admins therefore requires assigning existing admins in the IdP as well.
- Directory-managed profile changes in a linked workspace are read-only there too. Its admins keep control of role and groups, unless it has its own connection.
- One change produces one message to the person, from the connected workspace, even when several workspaces are linked.
- Requests with an invalid token cannot be tied to a workspace, so they appear only in operator logs and not in a sync log.
- Existing log entries stay readable by admins after Directory Sync is turned off, until they reach 30 days.
- Self-hosted installs with one workspace have nothing to link, and the linking controls are hidden.

### Dependencies

- Existing sign-in, suspension, group, email, audit, plan eligibility and background work capabilities are reused.
- IdP setup guides on the docs site, and access to each IdP's validation suite, are needed before general availability.
- Target is release 1.16: design partners from 15 March 2027, feature freeze 7 May 2027, general availability 1 June 2027. Design partners need to hear about the changes to handover and workspace linking on the 11 March 2027 call at the latest.

### Out of scope

- Deleting deprovisioned people's content, writing changes back to the IdP, and attribute mapping beyond those listed here.
- Changes to SSO providers or sign-in methods other than the welcome link.
- An organization object. When one exists (planned for the second half of 2027), it may replace workspace links.
