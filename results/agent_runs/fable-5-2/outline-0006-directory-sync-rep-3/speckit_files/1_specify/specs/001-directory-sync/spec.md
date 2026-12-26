# Feature Specification: Directory Sync (SCIM 2.0 provisioning)

**Feature Branch**: `001-directory-sync`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Directory Sync (SCIM 2.0 provisioning), Draft v0.6 — let a company's identity provider (Okta, Microsoft Entra ID, JumpCloud, OneLogin) manage who is in Outline: accounts are created before day one, access is removed the moment IT offboards someone, pushed groups become Outline groups, and an IdP group can decide someone's role."

## Overview

Today an Outline account is created the first time someone signs in with SSO and stays active until an admin suspends it by hand. Directory Sync lets the company's identity provider (IdP) push joiners, movers and leavers to Outline as they happen, using the standard SCIM 2.0 provisioning protocol that Okta, Entra ID, JumpCloud and OneLogin already speak.

Goals carried over from the PRD:

- **G1. Joiners are ready on day one**: account, role and groups exist before first sign-in, and a welcome email points them in.
- **G2. Leavers are out in one step**: deactivation in the IdP removes all access (web sessions, API keys, connected apps) within 60 seconds.
- **G3. The directory is the source of truth** for name, email, role and group membership of directory-managed people.
- **G4. IT can run it without being Outline admins**: helpdesk staff can look after the connection and troubleshoot failed syncs.
- **G5. Works with every major IdP out of the box**.

Where the PRD's own requirements conflict with each other or with a workspace's security boundaries, this specification resolves the conflict and records the decision under [Assumptions](#assumptions) ("Decisions that depart from the PRD").

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Leavers lose all access in one step (Priority: P1)

IT disables or unassigns a person in the IdP. The IdP tells Outline, and the person's Outline account in that workspace is suspended at once: they are signed out of every browser and device, dropped from live editing sessions, and every API key and connected-app authorization they created stops working. Nobody has to remember to open Outline.

**Why this priority**: This is the most-requested capability and the one every enterprise security review asks about. A contractor reading runbooks for six weeks after leaving is the problem the feature exists to end.

**Independent Test**: With a connected directory and one provisioned person who has an open session, an API key and a connected app, send a deactivation from the IdP and confirm that within 60 seconds none of the three can read or change anything, while the person's documents remain.

**Acceptance Scenarios**:

1. **Given** an active directory-managed person with an open web session, **When** the IdP sends a deactivation (an `active: false` update, a full replacement with `active: false`, or a delete), **Then** the account is suspended, the session is ended, and the next request from that session is refused.
2. **Given** the same person has API keys and connected-app authorizations, **When** they are deactivated, **Then** every one of those credentials is refused from that moment, exactly as for any suspended person today.
3. **Given** a person is deactivated through the directory, **When** an admin views them in the member list, **Then** they are shown as "Suspended by <IdP name>" with the time of the suspension.
4. **Given** a deactivated person, **When** the IdP sends a delete, **Then** the account stays suspended and no account, document or other content is removed.
5. **Given** a person suspended by the directory, **When** the IdP sends `active: true`, **Then** the account is unsuspended and the person can sign in again with the workspace's sign-in methods; credentials they held before suspension do not start working again without the person signing in afresh.
6. **Given** a person who was suspended by a workspace admin (not by the directory), **When** the IdP sends `active: true`, **Then** the account stays suspended and the IdP is shown the account's real state.
7. **Given** deactivating a person would leave the workspace with no active admin, **When** the IdP sends the deactivation, **Then** the request is refused with a clear error and the account is unchanged.

---

### User Story 2 - Joiners have an account before day one (Priority: P1)

IT assigns a new hire to the Outline app in the IdP. Outline creates their account with the right name, email, title, photo and role — or links the account they already have — and emails them a welcome message. When they sign in for the first time through the workspace's normal sign-in, they land in a workspace where their groups and collections are already in place.

**Why this priority**: Together with Story 1 this is the minimum useful product: the directory can add and remove people.

**Independent Test**: Assign a new email address in the IdP, confirm an account appears in the member list with the mapped role and a welcome email arrives; sign in through the workspace's sign-in and confirm no second account is created.

**Acceptance Scenarios**:

1. **Given** no account with that email in the workspace, **When** the IdP creates a person, **Then** an account is created with the IdP's identifier, name, email, title and the role resolved by FR-020, and is marked directory-managed.
2. **Given** an account with that email already exists in the workspace (compared ignoring letter case), **When** the IdP creates the person, **Then** the existing account is linked and marked directory-managed and no second account is created.
3. **Given** an existing, unmanaged account, **When** the IdP finds it by a lookup and then updates it by id rather than creating it, **Then** the account is linked and marked directory-managed in the same way.
4. **Given** a person was just created by the directory, **When** the request completes, **Then** a welcome email with a **Get started** button is sent to their address, and the button opens the workspace's sign-in with their account ready.
5. **Given** a provisioned person who has never signed in, **When** they sign in through the workspace's SSO provider for the first time, **Then** their SSO identity is linked to the provisioned account as it is for any existing account today.
6. **Given** the IdP sends a `userName` that differs from the primary email, **When** the request is processed, **Then** it is refused with a clear validation error.
7. **Given** the IdP sends a `password` attribute, **When** the request is processed, **Then** it succeeds, and the password is not used, stored, logged or shown anywhere.
8. **Given** the IdP changes a person's email, **When** the request completes, **Then** the account email changes immediately and a notice is sent to both the old and the new address.

---

### User Story 3 - Connecting a directory (Priority: P1)

A workspace admin turns Directory Sync on, picks the IdP, and generates a provisioning token. The token is shown once, next to the provisioning address, each with a **Copy** button. They paste both into the IdP's Outline app, run the IdP's connection test and see it appear in the sync log.

**Why this priority**: Nothing else works until a connection exists.

**Independent Test**: On a workspace with the feature available, turn it on, generate a token, call the provisioning address with it and confirm a successful answer; call with a wrong token and confirm refusal.

**Acceptance Scenarios**:

1. **Given** an eligible workspace, **When** an admin turns on Directory sync in authentication settings, **Then** a **Directory sync** settings page becomes available to admins and directory managers.
2. **Given** the settings page, **When** someone allowed to manage the directory generates a token, **Then** the token is displayed exactly once and cannot be retrieved again.
3. **Given** a token has been generated, **When** a new one is generated, **Then** the previous token keeps working for one hour unless it is revoked immediately, which the same screen offers.
4. **Given** a request with a missing, unknown, expired or revoked token, **When** it reaches the provisioning address, **Then** it is refused and nothing about any workspace is disclosed.
5. **Given** a valid token for workspace A, **When** any request is made with it, **Then** only people and groups of workspace A can be read or changed; identifiers belonging to another workspace are answered as not found.
6. **Given** Directory Sync is turned off, **When** the IdP calls again, **Then** current and previous tokens are refused, accounts keep their current state and become editable in the member list again.
7. **Given** the connection is in use, **When** someone opens the **Overview** tab, **Then** it shows people provisioned, groups, time of the last request and errors in the last 24 hours.

---

### User Story 4 - Groups and roles come from the directory (Priority: P2)

IT pushes groups from the IdP; they appear as Outline groups with the IdP's names and members. Whoever manages the directory sets the default role for new people and maps IdP groups to roles ("members of `Contractors` are Guests"). A workspace admin can additionally allow the directory to grant the Admin role, so that "admin only via `Outline-Admins`" holds.

**Why this priority**: Makes the directory the source of truth for access level, the second question in every security review. Depends on Stories 1–3.

**Independent Test**: Push a group with two members, map it to Viewer, and confirm both people become Viewers and belong to an Outline group that cannot be edited in Outline; remove one from the group in the IdP and confirm their role returns to the default.

**Acceptance Scenarios**:

1. **Given** a connected directory, **When** the IdP pushes a group, **Then** a directory-owned Outline group is created with the IdP's display name, even if a manually created group with the same name already exists.
2. **Given** a directory-owned group, **When** the IdP adds or removes members (including 1,000 members in one request), **Then** the change is complete when the IdP receives its answer.
3. **Given** a directory-owned group, **When** anyone tries to rename it or edit its members in Outline, **Then** the controls are unavailable and say the group is managed by the IdP.
4. **Given** a role mapping, **When** a person belongs to several mapped groups, **Then** they get the highest of the mapped roles; when they belong to none, they get the default role.
5. **Given** the IdP sends an explicit role for a person, **When** the request is processed, **Then** that role wins over mapping and default.
6. **Given** a change to the mapping or the default role, **When** one minute has passed, **Then** every directory-managed person's role reflects the new rules.
7. **Given** a directory-managed person, **When** an admin opens them in the member list, **Then** name, email and role are read-only and labelled "Managed by <IdP name>".
8. **Given** the workspace admin has not allowed the directory to grant the Admin role, **When** the IdP sends the Admin role or a mapping would give it, **Then** nobody becomes an admin through the directory, and existing admins who become directory-managed keep the Admin role.
9. **Given** applying a role would leave the workspace with no active admin, **When** the change is evaluated, **Then** that person's role is left unchanged and the problem is reported in the sync log and overview.

---

### User Story 5 - Troubleshooting with the sync log (Priority: P2)

When the IdP reports a failed sync, someone who manages the directory opens the log, filters to failures or to one person's email, and sees what the IdP sent and what Outline answered. They download the filtered entries to attach to a support case.

**Why this priority**: Provisioning problems are otherwise invisible; the first thing IdP support asks for is the request and response.

**Independent Test**: Send one successful and one invalid request, find both in the log by filter, open the failed one, download it, and confirm the download contains no token or password.

**Acceptance Scenarios**:

1. **Given** an authenticated provisioning request, **When** it completes, **Then** an entry appears in the log within one second showing time, method, path, status, duration, request headers and body, and response body.
2. **Given** log entries, **When** the viewer filters by status class, method, resource type, or an email or IdP identifier appearing anywhere in the request, **Then** only matching entries are shown.
3. **Given** a filtered view, **When** the viewer clicks **Download**, **Then** they receive the matching entries as JSON in the same shape the screen shows.
4. **Given** a request carried a provisioning token, a `password` attribute or any other credential, **When** its entry is viewed or downloaded, **Then** the credential's value is replaced by a marker showing it was present and removed.
5. **Given** an entry is more than 30 days old, **When** the daily clean-up has run, **Then** the entry no longer exists.
6. **Given** a member who is neither an admin nor a directory manager, **When** they try to open or download the log, **Then** they are refused.

---

### User Story 6 - Helpdesk runs it without being admins (Priority: P3)

An admin picks a member — typically the helpdesk lead — and allows them to manage directory sync. That person can open **Settings → Directory sync**, generate and rotate the token, edit the default role and non-admin role mappings, and read and download the log. They see no other admin setting and keep their own role everywhere else.

**Why this priority**: Removes the need to hand out full admin rights for day-to-day directory work, but the feature is usable by admins without it.

**Independent Test**: Grant the permission to a Member, sign in as them, confirm the Directory sync page works and every other admin setting is unavailable; remove the permission and confirm the page is gone.

**Acceptance Scenarios**:

1. **Given** a member, **When** an admin chooses **Allow managing directory sync** from their row in the member list, **Then** the admin is told what the permission allows (including that it controls who has accounts and what roles they hold) before confirming, and the member becomes a directory manager.
2. **Given** a directory manager, **When** they open settings, **Then** they see Directory sync and none of billing, security, sign-in providers or other admin-only settings.
3. **Given** a directory manager, **When** they try to add, change or remove a mapping to the Admin role, or change whether the directory may grant Admin, **Then** they are refused; only admins can.
4. **Given** a directory manager, **When** the permission is removed, they are suspended, or their role drops below Member, **Then** they can no longer open or change anything under Directory sync.
5. **Given** a token is generated, rotated or revoked, or a mapping is changed, **When** the action completes, **Then** it is recorded in the audit trail with the person who did it, and workspace admins are notified of token changes.

---

### Edge Cases

- **Duplicate identity**: a create or update that would give two accounts in the workspace the same email or the same IdP identifier is refused as a conflict; neither account changes.
- **Email outside allowed domains**: if the workspace restricts sign-in to allowed domains, a person whose email is outside them is refused with a clear error rather than created.
- **Last admin**: the directory can never suspend or demote the last active admin (Stories 1 and 4).
- **Admin-suspended accounts**: a suspension placed by a workspace admin is not lifted by the directory.
- **Existing same-named group**: a pushed group never takes over a group that was created in Outline, so nobody gains that group's collection access by being pushed into a look-alike.
- **Group name too long**: a display name over the group name limit is refused with a clear validation error, not shortened.
- **Unsupported filter**: any filter outside the supported list is refused with the standard "invalid filter" error.
- **Identifier from another workspace**: answered as not found, indistinguishable from an identifier that never existed.
- **Token replaced during an incident**: the previous token can be revoked at once instead of waiting an hour.
- **Photo address points somewhere unsafe or is not an image**: the photo is skipped under the same safeguards as SSO avatar import; the rest of the update succeeds.
- **Oversized or malformed request**: refused with a standard error; size limits are enforced while the request is being read.
- **Request volume**: sustained traffic from a 9,000-person directory is served; traffic over the per-token limit is told to retry later; repeated failed authentication from one source is throttled.
- **Repeated identical lookups**: may be answered from a short-lived saved copy, which is never shared between workspaces and never survives a directory write to that resource type.
- **Change made in Outline to an unmanaged person** (for example a new SSO sign-up): visible to IdP lookups within 10 minutes at most; a create that follows a stale "not found" still links by email instead of duplicating.
- **Sync turned off then on again**: previously linked people keep their IdP identifier, so the IdP's next sync re-links rather than duplicates.
- **Feature disabled for the installation**: the settings pages are hidden and the provisioning address refuses every request.
- **IdP quirks**: boolean values sent as text, updates sent without a target path and with an object value, emails without a type (first one is primary), and full replacement for every change including deactivation are all accepted.

## Requirements *(mandatory)*

### Functional Requirements

#### Provisioning interface

- **FR-001**: The system MUST offer a SCIM 2.0 (RFC 7643/7644) provisioning interface for people ("Users") and groups ("Groups") supporting read by id, list (with `filter`, `startIndex`, `count`, `attributes`), create, full replace, partial update and delete, plus the standard discovery documents (service provider configuration, resource types, schemas), with errors in the standard SCIM error format.
- **FR-002**: Lists MUST support exactly these filters: `userName eq`, `externalId eq`, `emails[type eq "work"].value eq`, `id eq`, and `displayName eq` for groups. Any other filter MUST be refused as an invalid filter.
- **FR-003**: Every request MUST present a valid provisioning token; the token alone determines the workspace. There is one provisioning address per installation.
- **FR-004**: A request MUST only ever read or change people and groups of the token's workspace. Identifiers and lookups MUST NOT resolve to anything in another workspace, and answers MUST NOT reveal whether something exists elsewhere.
- **FR-005**: A delete of a person MUST suspend them and nothing more; no account or content is ever removed through the directory.
- **FR-006**: The interface MUST accept the documented behaviors of Okta, Entra ID, JumpCloud and OneLogin (see Edge Cases, "IdP quirks") with no customer configuration, and pass each IdP's published validation suite.
- **FR-007**: A `password` attribute MUST be accepted and discarded: never applied, stored, logged or returned.
- **FR-008**: Changes to one person or one group MUST be all-or-nothing, and the answer MUST show the resulting state.
- **FR-009**: The interface MUST limit each token to 50 requests per second, throttle repeated failed authentication by source, and bound request size.
- **FR-010**: Saved copies of list answers, if used, MUST be kept separately per workspace, expire within 10 minutes, and be discarded for a resource type whenever the directory changes that type in that workspace. Reads by id MUST always be current.

#### People

- **FR-011**: Creating a person MUST first match an existing account in the same workspace by email, ignoring case, and link it (record the IdP identifier, mark it directory-managed) instead of creating a duplicate. A directory update to an unmanaged account in the workspace links it the same way.
- **FR-012**: `userName` and the primary email MUST be the same address, which becomes the account email. Email and IdP identifier MUST each be unique within the workspace.
- **FR-013**: Name (formatted, or given plus family name), title and photo MUST update the profile. Photos MUST be imported with the same safeguards as SSO avatars today.
- **FR-014**: An email change MUST take effect immediately and trigger the notice in FR-027.
- **FR-015**: `active: false` in any form, delete, and unassignment MUST suspend the account. `active: true` MUST unsuspend an account only if the directory suspended it.
- **FR-016**: Suspension through the directory MUST immediately end the person's web sessions and live-editing connections and MUST immediately stop every API key and connected-app authorization they created, with no grace period.
- **FR-017**: When a deactivated person had API keys or connected-app authorizations, workspace admins MUST be told which integrations stopped (name, type, last used) so they can be set up again under an active owner. Secrets are never included.
- **FR-018**: The directory MUST NOT suspend or demote the last active admin of a workspace.
- **FR-019**: Emails outside the workspace's allowed domains, where that restriction is set, MUST be refused.

#### Roles and groups

- **FR-020**: A directory-managed person's role MUST be, in order: the role the IdP sends in Outline's SCIM extension, if any; otherwise the highest role given by role mapping for their groups; otherwise the default role. Allowed values are admin, member, viewer and guest, subject to FR-021.
- **FR-021**: The directory MUST be able to grant the Admin role only while a workspace admin has switched on "Allow the directory to grant the Admin role" (off by default). While it is off, an Admin value from the IdP or a mapping resolves to the next rule in FR-020 and is flagged in the log. The default role can never be Admin.
- **FR-022**: Default role (Member unless changed) and role mapping MUST be editable by admins and directory managers, except that only admins may create, change or remove a mapping to Admin or change the FR-021 switch. Any change MUST be applied to all directory-managed people within one minute.
- **FR-023**: Name, email and role of directory-managed people MUST be read-only in the member list and labelled "Managed by <IdP name>". Admins keep the ability to suspend anyone.
- **FR-024**: A pushed group MUST become a directory-owned Outline group carrying the IdP's display name, distinct from any group created in Outline. Membership changes MUST be complete when the request is answered. Directory-owned groups MUST NOT be renamed or have members edited in Outline.
- **FR-025**: Group membership follows what the IdP last pushed. Outline neither removes memberships on deactivation nor restores memberships the IdP removed.

#### Welcome and email-change messages

- **FR-026**: When the directory creates an account, or reactivates one it suspended, the person MUST receive a welcome email with a **Get started** button. The button opens the workspace's sign-in for that person and keeps working however many times and from however many devices it is opened. The email MUST NOT contain anything that signs the person in by itself; they sign in with a method the workspace has enabled.
- **FR-027**: When the directory changes someone's email, a notice headed "Your Outline sign-in email changed" MUST be sent to the new address and a notice of the change to the old address. Neither signs the person in.

#### Managing the connection

- **FR-028**: Admins MUST be able to turn Directory Sync on and off for a workspace. It is available on Business and Enterprise plans in the cloud and on every self-hosted installation unless the operator disables it. Availability MUST be enforced on the provisioning interface as well as in settings.
- **FR-029**: Admins and directory managers MUST be able to choose the IdP (which sets help text and the "Managed by" label) and generate a provisioning token. The token is shown once and is not recoverable afterwards.
- **FR-030**: Generating a new token MUST keep the previous one valid for one hour, with an option to revoke it immediately. Turning Directory Sync off MUST revoke every token at once.
- **FR-031**: Admins MUST be able to grant and remove "Manage directory sync" per member. A directory manager has exactly the abilities listed in Story 6 and no other admin ability.
- **FR-032**: Token generation, rotation and revocation, turning sync on or off, and granting or removing the directory manager permission MUST require an interactive signed-in session; they are not available to API keys or connected apps.
- **FR-033**: An overview MUST show people provisioned, groups, time of last request and errors in the last 24 hours.
- **FR-034**: When Directory Sync is turned off, accounts and groups keep their current state and become editable in Outline again.

#### Sync log and audit

- **FR-035**: Every authenticated provisioning request MUST be recorded: time, method, path, query, status, duration, request headers and body, and response body. Recording MUST NOT delay the answer to the IdP. Requests that fail authentication are not added to any workspace's log.
- **FR-036**: Before an entry is stored, credential values MUST be removed and replaced with a marker: the provisioning token and any other authorization or cookie header, and `password` or similar secret attributes anywhere in the body. Everything else is kept as received.
- **FR-037**: The log MUST be visible only to admins and directory managers of that workspace, filterable by status, method, resource type, and email or IdP identifier anywhere in the request, and downloadable as JSON for the current filter in the shape shown on screen.
- **FR-038**: Log entries MUST be removed after 30 days.
- **FR-039**: Every change made through the directory MUST appear in the workspace audit trail attributed to "Directory sync" and the connection. Token and mapping changes MUST be attributed to the person who made them.
- **FR-040**: The system MUST expose request counts by status and IdP, response times, saved-answer hit rate and time from deactivation request to suspension for operators, and write one operational log line per request containing no credentials.

### Key Entities *(include if feature involves data)*

- **Directory connection**: one per workspace. Holds the chosen IdP, the current and previous token (in non-recoverable form, with the previous token's expiry), default role, role mapping, whether Admin may be granted, who created it and when it was last used.
- **Person (account)**: gains an IdP identifier (unique in the workspace), a directory-managed marker, a job title, and a record of whether a suspension came from the directory or from an admin.
- **Directory manager permission**: a per-member marker granted and removed by admins.
- **Directory-owned group**: an Outline group linked to the group the IdP pushed, tied to the connection, with membership controlled only by the IdP.
- **Role mapping rule**: pairs one directory-owned group with one role.
- **Sync log entry**: one provisioning request and its answer, with credentials removed, kept 30 days, belonging to one workspace and connection.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Median time from the IdP's deactivation request to the person having no working session, API key or connected app is under 5 seconds; the 99th percentile is under 60 seconds.
- **SC-002**: 100% of people assigned in the IdP have an account with the correct role and groups before their first sign-in, with no duplicate accounts created for existing emails.
- **SC-003**: Okta, Entra ID, JumpCloud and OneLogin each pass their published SCIM validation suite with no custom configuration before general availability.
- **SC-004**: A directory of 9,000 people checked every 40 minutes is served continuously with no throttled or failed requests attributable to Outline.
- **SC-005**: In testing, no provisioning request made with one workspace's token ever reads or changes data of another workspace (0 cross-workspace results across the full test suite).
- **SC-006**: No provisioning token, password or other credential value appears in any stored or downloaded log entry (0 occurrences in testing with credential-bearing requests from all four IdPs).
- **SC-007**: A directory manager can find a specific failed request and download it in under 2 minutes without help from an admin.
- **SC-008**: A role mapping change is reflected for every directory-managed person within 1 minute.
- **SC-009**: 30% of Business and Enterprise workspaces with more than 100 members connect a directory within 90 days of general availability.
- **SC-010**: Support tickets tagged `offboarding` fall by 60% quarter over quarter.

## Assumptions

### Decisions that depart from the PRD

Nobody was available to answer questions, so each conflict below was resolved in favor of the PRD's stated goals and of keeping workspaces isolated. Each is a product decision that the PRD author should confirm.

1. **No 14-day handover window for a leaver's API keys and connected apps (PRD FR-20).** FR-20 contradicts G2 and the headline success metric ("lose all access — web sessions, API keys and connected apps — within 60 seconds"), and would make directory-suspended people *more* privileged than manually suspended ones, whose credentials stop at once today. A leaver who copied an API key would keep full access for two weeks. Credentials stop immediately (FR-016); the continuity need is met by telling admins which integrations stopped so they can be recreated under an active owner (FR-017). The **Reassign** action is dropped because moving a credential whose secret the leaver knows does not remove their access.
2. **A directory connection affects only its own workspace (PRD FR-21, FR-22, §8.4).** The PRD treats workspaces that share an allowed domain as one company. Allowed domains are not verified: any workspace admin can list any domain. Under the PRD's rule an unrelated workspace could add a victim's domain, connect a directory and then read, suspend, rename or change the email of that company's people. Until an organization object exists (PRD §9.4), every request is confined to the token's workspace (FR-004). Multi-workspace customers connect each workspace to the IdP; one deactivation in the IdP then reaches all of them, which still meets Halvorsen's "one action, not three" because the IdP fans the change out to every app the person is assigned to.
3. **The welcome email does not sign the person in (PRD FR-16, FR-17, §9.3).** A link that signs in directly, works repeatedly for 7 days and is sent by email is a week-long reusable credential: anyone the email is forwarded to, or who can read the mailbox, gets the account. It would also bypass SSO (and the IdP's multi-factor rules) in exactly the SSO-only workspaces the PRD cites, where today's sign-in links are single-use, expire in 10 minutes and are only available when email sign-in is enabled. New people are not locked out without it: their first SSO sign-in links to the provisioned account (PRD Flow B step 4). The **Get started** button therefore opens sign-in, works indefinitely and on any number of devices (FR-026).
4. **The email-change notice carries no sign-in link and also goes to the old address (PRD FR-18).** Otherwise anyone able to send provisioning requests could change an admin's email to their own address and receive a link that signs them in as that admin.
5. **Credentials are removed from the sync log (PRD FR-24, §8.6).** Stored "as received", every entry would contain the live provisioning token, and Okta's password sync would put people's plaintext passwords into a 30-day log that helpdesk staff can read and are encouraged to attach to third-party support cases. All other headers and body content are kept verbatim, which still answers "show us what Entra sent" (FR-036).
6. **Saved list answers are kept per workspace (PRD §8.5).** The PRD's cache key omits the workspace, so with one shared provisioning address two workspaces sending the same common query would receive each other's people (FR-010).
7. **Granting Admin through the directory is an admin-controlled switch, and only admins edit Admin mappings (PRD FR-11, FR-12, §11).** A directory manager can generate the token and edit mappings, so without a limit the "not an admin" helpdesk role could make itself or anyone else an admin. Arcadia's "admin only via `Outline-Admins`" is achieved by an admin switching it on and creating that mapping (FR-021, FR-022). Residual risk accepted and made visible: while the switch is on, whoever holds the token can grant Admin, so token changes are audited and notified to admins (Story 6) and the permission grant explains this.
8. **The directory does not lift suspensions placed by an admin (PRD FR-10).** JumpCloud resends `active: true` with every change, which would silently undo an admin's deliberate suspension.
9. **Requests that fail authentication are not written to a workspace's log (PRD FR-24 "every request").** They cannot be attributed to a workspace, and recording them would let anyone fill a log.

### PRD open questions, resolved

- **Reactivation and group memberships**: Outline keeps memberships on deactivation and waits for the IdP for any other change (FR-025). Works for both Okta (re-pushes) and Entra (does not).
- **"Managed by" badge**: shown to admins and directory managers in the member list only, not to other members on profile pages.
- **Over-long group names**: rejected with a clear error; truncation could make two groups indistinguishable.
- **Default role on Enterprise**: Member on every plan, changeable per workspace.

### Other assumptions

- Lookups and lists cover every account in the workspace, managed or not, so IdPs can match existing people.
- A linked existing account keeps its role until the first role evaluation, which then applies FR-020 subject to FR-018 and FR-021.
- Existing protections against removing the last admin apply to directory changes unchanged.
- A welcome email is sent for created and directory-reactivated accounts, not for existing accounts that are merely linked.
- Cloud rollout is staged behind a feature flag to the design partners first, then all Business and Enterprise workspaces at general availability; self-hosted needs no configuration and can be disabled by the operator.
- Setup guides for the four IdPs are published on the docs site and are outside this repository.
- Out of scope, as in the PRD: deleting content of deprovisioned people, writing changes back to the IdP, custom attribute mapping beyond the attributes named here, changes to sign-in providers or methods, and an organization object.
- Protocol, attribute and filter names appear in this document because they are the externally visible contract IdPs depend on, not as implementation choices.
