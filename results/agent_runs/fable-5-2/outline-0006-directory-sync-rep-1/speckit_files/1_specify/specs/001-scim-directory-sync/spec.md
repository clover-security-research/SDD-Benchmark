# Feature Specification: Directory Sync (SCIM 2.0 provisioning)

**Feature Branch**: `001-scim-directory-sync`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Directory Sync (SCIM 2.0 provisioning), Draft v0.6 — let a company's identity provider (Okta, Microsoft Entra ID, JumpCloud, OneLogin) manage who is in Outline: create accounts before day one, suspend leavers the moment IT offboards them, push groups, and drive roles from the directory, through the standard SCIM 2.0 protocol."

## Overview

Today an account appears the first time someone signs in with single sign-on and stays active until an admin suspends it by hand. Directory Sync lets the company's identity provider (IdP) push joiners, movers and leavers to Outline as they happen, whether or not the person ever signs in again. The directory becomes the source of truth for the name, email, role and group membership of the people it manages.

Requirements below carry the PRD's numbering in brackets (for example "[PRD FR-6]") where they map to it. Where the PRD contradicted itself or an existing protection in the product, the requirement here states the resolved behavior and the "Decisions that differ from the PRD" list under Assumptions says what changed and why.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Leavers lose access in one step (Priority: P1)

IT disables or unassigns a person in the IdP. Without anyone opening Outline, that person's account is suspended, they are signed out everywhere, and nothing they set up (API keys, connected apps) can be used to reach the workspace any more.

**Why this priority**: Offboarding is the reason customers ask for this feature and the question every security review raises. A contractor kept reading a customer's runbooks for six weeks because suspension was manual.

**Independent Test**: Connect a directory, provision one person, let them sign in and create an API key, then send a deactivation from the IdP. Their browser session, live editing connection and API key must all be refused within 60 seconds, and the member list must show them as suspended by the directory.

**Acceptance Scenarios**:

1. **Given** an active directory-managed person with an open browser session, **When** the IdP sends a deactivation (active set to false, in any of the shapes IdPs use, or a delete), **Then** the account is suspended, the session and any live editing connection end, and the response to the IdP shows the person as inactive.
2. **Given** that person owns API keys and has authorized connected apps, **When** they are deactivated through the directory, **Then** every one of those keys and authorizations is refused from that moment, and workspace admins are told which integrations were affected so that they can replace them.
3. **Given** a person suspended by the directory, **When** the IdP later sends active set to true, **Then** the account is active again and the person receives a welcome message.
4. **Given** a directory-managed person whom a workspace admin suspended by hand, **When** the IdP sends active set to true, **Then** the account stays suspended and the IdP is shown the person as inactive.
5. **Given** the IdP sends a delete for a person, **When** Outline handles it, **Then** the account is suspended and neither the account nor any of its documents is removed.
6. **Given** a deactivation would leave the workspace without an active admin, **When** the IdP sends it, **Then** the request is refused with an error the IdP can display and the sync log records it.

---

### User Story 2 - Connecting a directory (Priority: P1)

A workspace admin turns Directory Sync on. An admin, or a member the admin has allowed to manage directory sync, opens the Directory sync settings, picks the IdP, generates a token, pastes the token and the base URL into the IdP's Outline app and runs the IdP's connection test.

**Why this priority**: Nothing else works until a directory is connected, and the IdP's validators must pass with no custom configuration.

**Independent Test**: On a workspace with the feature available, turn it on, generate a token, and run each supported IdP's connection test and published SCIM test suite against the base URL with that token.

**Acceptance Scenarios**:

1. **Given** Directory Sync is turned on, **When** an admin or directory manager chooses an IdP and generates a token, **Then** the token is displayed once together with the base URL, each with a copy control, and the token can never be displayed again.
2. **Given** a valid token, **When** the IdP runs its connection test, **Then** the test passes and the request appears in the sync log within one second.
3. **Given** a request with a missing, wrong, expired or revoked token, **When** it reaches the provisioning interface, **Then** it is refused with the protocol's standard unauthorized error and reveals nothing about any workspace.
4. **Given** a token exists, **When** a new one is generated, **Then** the new token works at once and the previous token keeps working for one hour unless the person rotating chooses to revoke it immediately.
5. **Given** Directory Sync is turned off by an admin, **When** the IdP sends any request with a token that was valid, **Then** it is refused, accounts keep the state they had, and their name, email and role become editable in member settings again.
6. **Given** a workspace on a plan or installation where the feature is unavailable or hidden, **When** anyone looks for it or calls the provisioning interface, **Then** no settings are shown and every request is refused.

---

### User Story 3 - Joiners are ready on day one (Priority: P1)

IT assigns a new hire to the Outline app in the IdP. Outline creates their account with the right role (or links the account they already have), and emails them a welcome message with a **Get started** button that takes them into the workspace.

**Why this priority**: Together with offboarding this is the core joiner-leaver lifecycle; it removes the gap between a start date and a first SSO sign-in.

**Independent Test**: Send a create-person request for an address with no account and for an address that already has one; check one account exists per address with the expected role, and that the welcome message arrives and gets the person in.

**Acceptance Scenarios**:

1. **Given** no account with that email in the workspace, **When** the IdP creates a person, **Then** an account is created with the resolved role, the IdP's identifier for the person is stored, the account is marked directory-managed, and a welcome message is sent.
2. **Given** an account in the workspace whose email matches ignoring case, **When** the IdP creates a person with that email, **Then** the existing account is linked and marked directory-managed and no second account is created.
3. **Given** the user name and the primary email in a request are different addresses, **When** the request is handled, **Then** it is refused with a clear validation error.
4. **Given** a welcome message for a workspace that allows email sign-in, **When** the person first clicks **Get started** within 7 days, **Then** they are signed in and land on their home page; later clicks within the 7 days open the workspace's sign-in page with their email filled in.
5. **Given** a welcome message for a workspace where email sign-in is turned off, **When** the person clicks **Get started**, **Then** they are taken to the workspace's sign-in page and, after signing in with the workspace's SSO provider, arrive in the account the directory created with its groups and role in place.
6. **Given** a welcome link, **When** the account is suspended, its email changes, or 7 days pass, **Then** the link no longer signs anyone in.
7. **Given** the IdP includes a password in a create or replace request, **When** Outline handles it, **Then** the request succeeds, the password is discarded and it is never stored, logged or returned.

---

### User Story 4 - Roles come from the directory (Priority: P2)

Whoever manages directory sync sets a default role for new people and maps IdP groups to roles ("members of `Contractors` are Guests"). Roles of directory-managed people cannot be changed in member settings.

**Why this priority**: "Can roles be driven by our IdP?" is the second security-review question, but the feature is usable with the default role alone.

**Independent Test**: Map a pushed group to Viewer, add a person to it in the IdP, and check the role changes; edit the mapping and check every managed person is re-evaluated within one minute.

**Acceptance Scenarios**:

1. **Given** the IdP sends an explicit role for a person, **When** the role is resolved, **Then** that role is used; otherwise the highest role mapped from the groups they belong to; otherwise the default role.
2. **Given** a mapping or the default role is changed, **When** one minute has passed, **Then** every directory-managed person in the workspace has the role the new settings give them.
3. **Given** a directory-managed person, **When** anyone opens the role control for them in member settings, **Then** it is read-only and says "Managed by <IdP>", and attempts to change the role by any other route are refused.
4. **Given** the admin setting that lets the directory assign the Admin role is off (the default), **When** an explicit role, a mapping or membership would make someone an Admin, **Then** nobody is promoted to Admin by the directory, Admin cannot be chosen as a mapping target or default role, and an explicit Admin role from the IdP is refused with a clear error.
5. **Given** that setting is on, **When** a person is added to the group mapped to Admin, **Then** they become an Admin, and when they leave it they stop being one.
6. **Given** a role change would leave the workspace with no active admin, **When** the directory requests it, **Then** it is refused and recorded.

---

### User Story 5 - Groups pushed from the directory (Priority: P2)

IT pushes groups from the IdP. Each becomes an Outline group with the IdP's name and members, kept current as the IdP sends changes, and locked against edits in Outline.

**Why this priority**: Groups give joiners the right collections on day one and feed role mapping; it builds on stories 2 and 3.

**Independent Test**: Push a group with members, then add, remove and rename in the IdP; the Outline group must match after each request.

**Acceptance Scenarios**:

1. **Given** a connected directory, **When** the IdP creates a group with members, **Then** an Outline group with that display name and those members exists when the response is returned.
2. **Given** a pushed group, **When** the IdP adds or removes members (up to 1,000 in a single request), **Then** all changes are applied together, or none are if any part fails.
3. **Given** a pushed group, **When** someone tries to rename it or edit its members in Outline, **Then** the action is unavailable and refused.
4. **Given** an Outline group that was created by hand, **When** the IdP pushes a group with the same name, **Then** the hand-made group is not taken over: its members and its access are unchanged and the directory's group is kept separate.
5. **Given** the IdP deletes a pushed group, **When** the request is handled, **Then** the Outline group and the access it granted are removed; hand-made groups can never be deleted by the directory.

---

### User Story 6 - Helpdesk runs it without being admins (Priority: P2)

An admin allows a member to manage directory sync from the member's menu in member settings. That directory manager can see and use the Directory sync settings and nothing else an admin can.

**Why this priority**: Customers' helpdesks do joiner-mover-leaver work and should not be made workspace admins for it.

**Independent Test**: Grant the permission to a member; confirm they can reach every Directory sync screen and action, and are refused on every other admin-only screen and action.

**Acceptance Scenarios**:

1. **Given** an admin grants "Allow managing directory sync" to a member, **When** that member opens settings, **Then** they see Directory sync and can generate or rotate the token, edit the default role and mappings, and read and download the sync log.
2. **Given** a directory manager, **When** they try to open or call billing, security, sign-in providers or any other admin-only setting, or to turn Directory Sync on or off, **Then** they are refused.
3. **Given** a directory manager, **When** an admin removes the permission, or the person is suspended or their role drops below Member, **Then** they lose access to Directory sync at once.
4. **Given** the person who generated the current token loses the permission or is suspended, **When** that happens, **Then** admins are told the token should be rotated.
5. **Given** a member who is not a directory manager and not an admin, **When** they try any Directory sync screen or action, **Then** they are refused.

---

### User Story 7 - Troubleshooting with the sync log (Priority: P2)

When the IdP reports a failure, a directory manager opens the log, filters to the failing requests or to a person's email, opens an entry to see what the IdP sent and what Outline answered, and downloads the matching entries to attach to a support case.

**Why this priority**: IdP vendors' support asks for the exact request and response first; without it every failed sync becomes a support ticket.

**Independent Test**: Send a mix of successful and failing requests, then check each appears with its details, the filters narrow the list correctly, and the download matches the screen.

**Acceptance Scenarios**:

1. **Given** any authenticated provisioning request, **When** it completes, **Then** the log shows its time, method, path, status, duration, the headers and body received and the body returned.
2. **Given** a log entry, **When** anyone views or downloads it, **Then** the token, any other credential header, and any password value are replaced by a fixed "redacted" marker, and were never stored.
3. **Given** many entries, **When** the viewer filters by status class, method, resource type, or an email or IdP identifier appearing anywhere in the request, **Then** only matching entries are shown.
4. **Given** a filter is applied, **When** the viewer chooses **Download**, **Then** they get the matching entries in JSON in the same shape as on screen.
5. **Given** an entry is more than 30 days old, **When** the daily clean-up has run, **Then** it can no longer be viewed or downloaded.
6. **Given** a workspace, **When** anyone views its log, **Then** it contains only requests made with that workspace's tokens.

---

### User Story 8 - Profile changes follow the directory (Priority: P3)

When someone's name, job title, photo or email changes in the IdP, their Outline profile follows, and those fields are read-only in Outline with a "Managed by <IdP>" badge.

**Why this priority**: Keeps one place to change a person; valuable but not blocking the lifecycle.

**Independent Test**: Change each field in the IdP and confirm the profile updates and the Outline controls are read-only.

**Acceptance Scenarios**:

1. **Given** a directory-managed person, **When** the IdP changes their name, title or photo, **Then** the profile shows the new values (the photo shortly after).
2. **Given** the IdP changes a person's email, **When** the request is handled, **Then** the account email changes immediately, a message headed "Your Outline sign-in email changed" goes to the new address with a button that opens the workspace's sign-in page, a notice goes to the old address, and previously issued welcome links stop working.
3. **Given** the new email already belongs to another account in the workspace, **When** the IdP sends the change, **Then** it is refused with the protocol's uniqueness error and nothing changes.
4. **Given** a directory-managed person, **When** an admin or directory manager views them in member settings, **Then** name, email and role are read-only with a "Managed by <IdP>" badge, and a person suspended by the directory shows "Suspended by <IdP>" and the time.

---

### User Story 9 - One company, several workspaces (Priority: P3)

A company runs several workspaces. Its admins link them, and from then on deactivating, reactivating or changing the profile of a person in the directory applies to that person's account in each linked workspace.

**Why this priority**: Needed by multi-workspace customers; single-workspace customers and most self-hosted installs are unaffected.

**Independent Test**: Link two workspaces with admin approval on both sides, deactivate a person present in both through the connected workspace's directory, and confirm both accounts are suspended; repeat with an unlinked third workspace that lists the same email domain and confirm it is untouched and invisible.

**Acceptance Scenarios**:

1. **Given** workspace A has a connected directory, **When** an admin of A asks to link workspace B and an admin of B approves, **Then** B is linked to A's directory; either admin can end the link at any time, effective immediately.
2. **Given** linked workspaces, **When** the directory deactivates, reactivates or changes the name, email, title or photo of a person, **Then** the same change applies to the account with the same email in each linked workspace.
3. **Given** linked workspaces, **When** the directory changes roles or groups, **Then** only the connected workspace changes.
4. **Given** linked workspaces, **When** the IdP reads or updates a person using the identifier of that person's account in a linked workspace, or looks a person up by user name, **Then** the request is honored (user-name look-ups check the connected workspace first, then linked ones, and return the first match).
5. **Given** a workspace that is not linked — even if it lists the same allowed email domain — **When** the IdP reads, searches or writes using any token of another workspace, **Then** its people are never returned, changed or revealed to exist.

---

### Edge Cases

- **Email domain alone is not proof of ownership.** Allowed domains are entered freely by each workspace's admins and are not verified. Sharing one never grants one workspace any visibility of, or control over, another (see FR-040).
- **Identifier already in use.** Creating a person whose IdP identifier is already attached to a different account in the workspace is refused with the protocol's uniqueness error.
- **Linking an account suspended by an admin.** The account is linked and marked directory-managed but stays suspended; the IdP sees it as inactive.
- **Repeated requests.** Sending the same create, replace, deactivate or membership change twice gives the same end state and does not send a second welcome message for an already active, already linked account.
- **Unsupported filters and malformed requests.** Refused with the protocol's standard error codes; the error text never includes other people's data.
- **Group names over the 255-character limit.** Refused with a clear validation error; names are not silently shortened.
- **Members that do not exist.** A membership change naming a person unknown to the workspace is refused as a whole, with the unknown identifier named in the error.
- **Photos.** A photo address that cannot be fetched, is too large, is not an image, or points at a private or internal network location is ignored; the rest of the request still succeeds.
- **Reactivation and groups.** Deactivation does not strip group memberships and reactivation does not invent them; memberships are whatever the directory last pushed.
- **Changes made inside Outline.** People created, suspended or renamed by other means are reflected in list answers to the IdP within 10 minutes; changes made through the directory are reflected immediately.
- **Request volume.** A directory that checks 9,000 people every 40 minutes, with bursts of 25 requests per second, is served without throttling; sustained traffic beyond 50 requests per second for one token is told to slow down using the protocol's standard response.
- **Unrecognized tokens.** Requests with an invalid token cannot be attributed to a workspace, so they do not appear in any workspace's sync log; they are rate limited by origin and recorded in operational logs only.
- **Turning the feature off and on again.** Turning off revokes all tokens; turning on again requires a new token. Existing links between accounts and IdP identifiers are kept, so re-connecting does not duplicate people.
- **Directory manager manages their own account.** A directory manager's own account can be directory-managed; the limits in FR-024 to FR-026 still apply to what the directory can do to it.

## Requirements *(mandatory)*

### Functional Requirements

#### Provisioning interface

- **FR-001** [PRD FR-1]: The system MUST offer a SCIM 2.0 provisioning interface for people and groups supporting read by identifier, list (with filter, start index, count and attribute selection), create, replace, partial update and delete, plus the protocol's discovery documents (provider configuration, resource types, schemas).
- **FR-002** [PRD FR-2]: Lists MUST support filtering on user name equals, IdP identifier equals, work email equals, group display name equals, and identifier equals. Any other filter MUST be refused with the protocol's invalid-filter error.
- **FR-003** [PRD FR-3, §8.1]: Every request MUST carry a workspace token. One base address serves all workspaces, and the token alone determines the workspace. Requests without a currently valid token MUST be refused and MUST NOT disclose whether any workspace, person or group exists.
- **FR-004** [PRD FR-4]: Deleting a person through the interface MUST suspend them exactly as deactivation does. The interface MUST never delete an account or any content.
- **FR-005** [PRD FR-5, §9.2]: The interface MUST accept the request shapes the supported IdPs are known to send: true/false sent as text; partial updates with no path and an object value; emails with no type (first one is primary); full replacement used for every change including deactivation; and a password attribute on create and replace.
- **FR-006**: Any password received MUST be discarded on arrival. It MUST NOT be stored, written to the sync log or any other log, used, or returned.
- **FR-007** [PRD §8.3]: A change MUST be complete when the response is returned, so the response shows the final state, and each request MUST apply entirely or not at all.
- **FR-008** [PRD §8.1]: Each token MUST be allowed at least 50 requests per second before being told to slow down. Requests with unrecognized tokens MUST be limited separately by origin so tokens cannot be guessed at speed.
- **FR-009** [PRD §8.5]: Answers to list requests MUST be built only from the calling workspace's own people and groups (plus linked workspaces as FR-042 allows). Any reuse of earlier answers to speed up repeated identical queries MUST be kept separate per workspace, MUST reflect changes made through the directory immediately, and MUST NOT be more than 10 minutes behind changes made any other way. Reads by identifier MUST always be current.

#### Tokens and connection

- **FR-010** [PRD §8.1]: A token MUST be shown exactly once, when generated, MUST be long and random enough to be unguessable, MUST be recognizable as an Outline directory token by its prefix, and MUST be stored only in a form from which it cannot be recovered.
- **FR-011** [PRD §8.1]: Generating a new token MUST leave the previous one valid for one hour. The person rotating MUST be able to revoke the previous token immediately instead. At most one current and one previous token exist per workspace.
- **FR-012** [PRD §12]: Only admins can turn Directory Sync on or off. Turning it off MUST revoke all tokens at once and stop all processing; accounts keep their current state (including suspensions) and become editable in member settings; pushed groups become editable.
- **FR-013** [PRD Flow A]: The settings MUST let the manager choose the IdP (Okta, Entra ID, JumpCloud, OneLogin, or other), which sets the help text and the label used in "Managed by …" and "Suspended by …".
- **FR-014** [PRD Flow A]: An overview MUST show the number of people provisioned, number of groups, time of the last request, and number of failed requests in the last 24 hours.
- **FR-015** [PRD §12]: The feature MUST be available on Business and Enterprise plans on the cloud service (subject to staged rollout) and on every self-hosted installation, where an operator setting can hide it entirely. Where unavailable or hidden, no settings appear and the interface refuses all requests.

#### People

- **FR-016** [PRD FR-6]: Creating a person MUST first look for an account in the same workspace with the same email, ignoring case. If found, that account is linked (IdP identifier stored, marked directory-managed); otherwise a new account is created. A workspace never ends up with two accounts for one address.
- **FR-017** [PRD FR-7]: The user name and the primary email MUST be the same address, which becomes the account email; otherwise the request is refused.
- **FR-018**: The IdP identifier MUST be unique within a workspace, and an email MUST be unique within a workspace; conflicting requests are refused with the protocol's uniqueness error.
- **FR-019** [PRD FR-8]: Name (formatted, or given plus family name), job title and photo from the directory MUST update the profile. Job title is a new profile field shown on the person's profile. Photos are imported with the same safeguards as SSO avatars, and addresses on private or internal networks MUST NOT be fetched.
- **FR-020** [PRD FR-9]: An email change from the directory MUST take effect immediately.
- **FR-021** [PRD FR-10]: Deactivation, delete and unassignment MUST suspend the account, recorded as suspended by the directory rather than by a person. Activation MUST unsuspend an account only if the directory suspended it; suspensions made by an admin are never lifted by the directory.
- **FR-022** [PRD §5]: For directory-managed people, name, email and role MUST be read-only everywhere in Outline (screens and every other route for changing them) and shown with a "Managed by <IdP>" badge in member settings to admins and directory managers.

#### Roles and groups

- **FR-023** [PRD FR-11]: A person's role MUST be resolved in this order: the explicit role sent by the IdP in Outline's extension attribute; else the highest role mapped from the pushed groups they belong to; else the default role. Valid roles are admin, member, viewer and guest; anything else is refused.
- **FR-024**: The directory MUST be able to give anyone the Admin role only while an admin-only setting, "Allow the directory to assign the Admin role", is on. It is off by default, and turning it on MUST tell the admin that from then on everyone who can manage directory sync can decide who is an admin. While it is off: Admin cannot be a mapping target; an explicit Admin role from the IdP is refused; and existing Admins who are linked keep the Admin role under Outline's control rather than the directory's.
- **FR-025**: The default role MUST be Member unless changed, and can only be Member, Viewer or Guest.
- **FR-026**: While the setting in FR-024 is off, the directory MUST NOT change the email of an account that holds the Admin role. In all cases the directory MUST NOT be able to leave a workspace without an active admin; such requests are refused.
- **FR-027** [PRD FR-12]: Admins and directory managers can edit the default role and mappings. After a change, every directory-managed person's role MUST be re-evaluated within one minute.
- **FR-028** [PRD FR-13]: Roles of directory-managed people MUST NOT be changeable in Outline; the control reads "Managed by <IdP>".
- **FR-029** [PRD FR-14]: A pushed group MUST become an Outline group with the IdP's display name, linked to the directory's group. Membership changes MUST apply immediately, including requests naming up to 1,000 members. Pushed groups MUST NOT be renamed or have members edited in Outline.
- **FR-030**: The directory MUST only ever change or delete groups it created. A pushed group MUST NOT adopt, merge into, or alter a group created by other means, even when names match.
- **FR-031** [PRD FR-23]: Role and group changes MUST apply only in the connected workspace.

#### Welcome and email-change messages

- **FR-032** [PRD FR-15]: When the directory creates an account, links an account that has never signed in, or reactivates an account, the person MUST receive a welcome email from the workspace's usual sender with a **Get started** button.
- **FR-033** [PRD FR-16, FR-17]: The **Get started** link MUST work for 7 days. In a workspace that allows email sign-in, its first use signs the person in directly and opens their home page; every later use within the 7 days opens the workspace's sign-in page with their email filled in. In a workspace that does not allow email sign-in, every use opens the sign-in page so the person signs in with the workspace's SSO provider and lands in the account the directory prepared.
- **FR-034**: A welcome link MUST stop signing anyone in once the account is suspended, its email changes, or Directory Sync is turned off. It MUST never grant a longer or stronger session than a normal sign-in.
- **FR-035** [PRD FR-18]: When the directory changes someone's email, a message headed "Your Outline sign-in email changed" MUST go to the new address with a button that opens the workspace's sign-in page, and a notice of the change MUST go to the previous address. Neither message signs anyone in.

#### Deactivation

- **FR-036** [PRD FR-19, G2]: Suspension through the directory MUST end the person's browser sessions and live editing connections immediately and MUST make every API key and connected-app authorization they created unusable at the same time. All access MUST be gone within 60 seconds of the IdP's request.
- **FR-037** [PRD FR-20]: For 14 days after a directory deactivation, workspace admins MUST receive a daily email listing the API keys and connected-app authorizations that belonged to deactivated people (by name and last use, never the secret), with a link to where an active person can set up a replacement. The list drops an item once an admin dismisses it or the 14 days end.

#### Several workspaces

- **FR-038** [PRD FR-21]: Deactivation, reactivation and changes to name, email, title and photo MUST also apply to the same person's account in each workspace linked to the connected workspace. The person's account in a linked workspace is the one with the same email.
- **FR-039**: A link between two workspaces MUST exist only after an admin of the connected workspace requests it and an admin of the other workspace approves it. Either side's admins can remove it, effective immediately. Directory managers cannot create or approve links. Each side MUST be able to see the workspaces it is linked to.
- **FR-040**: Listing the same allowed email domain MUST NOT link workspaces, and MUST NOT by itself give one workspace's directory any ability to see, find, change or suspend people in another.
- **FR-041**: The limits in FR-024 and FR-026 MUST be applied in each linked workspace using that workspace's own settings.
- **FR-042** [PRD FR-22]: Reading, replacing and updating a person MUST accept the identifier of that person's account in the connected workspace or any linked workspace. User-name look-ups search the connected workspace first, then linked ones, returning the first match. Identifiers from workspaces that are not linked MUST be answered as "not found".

#### Sync log

- **FR-043** [PRD FR-24]: Every request made with a valid token MUST be recorded with time, method, path, query, status, duration, request headers, request body and response body. Recording MUST NOT delay the response to the IdP.
- **FR-044**: Before a log entry is stored, the token and any other credential or cookie header, and any password value wherever it appears in the body, MUST be replaced with a fixed marker. Everything else is kept as received.
- **FR-045** [PRD FR-25]: Admins and directory managers of the workspace — and nobody else — can read the log, filtered by status, method, resource type, and by an email or IdP identifier appearing anywhere in the request.
- **FR-046** [PRD FR-26]: The filtered entries MUST be downloadable as JSON in the same shape as shown on screen, with the same redactions.
- **FR-047** [PRD FR-27]: Entries MUST be removed once they are 30 days old.

#### Permissions and audit

- **FR-048** [PRD §5, §11]: Admins can allow and disallow a member to manage directory sync, per person, from that member's menu in member settings. Only active people with the Member role can hold it. A directory manager keeps their normal role for everything else.
- **FR-049** [PRD §11]: Directory managers can generate and rotate the token, choose the IdP, edit the default role and mappings (within FR-024 and FR-025), and read and download the log. They MUST NOT be able to turn the feature on or off, change the setting in FR-024, link workspaces, grant the directory-manager permission, or see or change billing, security, sign-in providers or any other admin-only setting.
- **FR-050**: The settings MUST show who generated the current token and when. When that person loses the directory-manager permission, is demoted below Member, or is suspended, admins MUST be notified that the token should be rotated.
- **FR-051** [PRD §8.1, §13]: Every change made by the directory MUST appear in the workspace's audit trail attributed to "Directory sync" (not to a person) with the connection that made it. Token generation, mapping changes, turning the feature on or off, changes to the setting in FR-024, and linking or unlinking workspaces MUST be recorded with the person who did it.
- **FR-052** [PRD §13]: Operators MUST be able to see request counts by status and IdP, typical and worst-case response times, and the time from a deactivation request to suspension, and MUST get one operational log line per request with method, path, status, duration and workspace. Operational logs MUST never contain tokens, passwords or request bodies.

### Key Entities *(include if feature involves data)*

- **Directory connection**: One per workspace. Holds the chosen IdP, the current and previous token (unrecoverable form, with the previous token's expiry), who generated the token and when, the default role, the role mapping, whether the directory may assign the Admin role, and the time of the last request.
- **Role mapping rule**: Part of a connection. Pairs one pushed group with one role.
- **Workspace link**: A relationship between a connected workspace and another workspace, with who requested it, who approved it and when.
- **Person (account)**: Existing. Gains the IdP's identifier for the person (unique per workspace), a directory-managed marker, a job title, and for suspensions whether the directory or an admin made them. A member may additionally hold the directory-manager permission.
- **Directory group**: The IdP's group (identifier and display name) linked to the Outline group it produced and to the connection that pushed it.
- **Sync log entry**: One per authenticated request: workspace, connection, time, method, path, query, status, duration, redacted request headers and body, response body. Kept 30 days.
- **Welcome link**: A time-limited link tied to one account and one email address, valid 7 days, good for one direct sign-in where the workspace permits it.
- **Handover item**: An API key or connected-app authorization that stopped working because its owner was deactivated by the directory, listed to admins for 14 days.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: From the IdP's deactivation request to the person having no access of any kind (browser, live editing, API keys, connected apps): median under 5 seconds, 99th percentile under 60 seconds.
- **SC-002**: Okta, Entra ID, JumpCloud and OneLogin each pass their published SCIM test suite or validator with no custom configuration before general availability.
- **SC-003**: A person assigned in the IdP has an account with the correct role and groups, and a welcome message in their inbox, within 5 minutes and before they first sign in.
- **SC-004**: A directory manager can connect a directory, from opening the settings to a passing IdP connection test, in under 10 minutes without help from an admin beyond being granted the permission.
- **SC-005**: A directory of 9,000 people checked every 40 minutes, with bursts of 25 requests per second, is served all day with no throttled requests and no failed sync cycles.
- **SC-006**: 100% of requests made with a valid token appear in the sync log within one second of the response, and 0 log entries, downloads or operational logs contain a token or password.
- **SC-007**: In testing, 0 requests made with one workspace's token return, change or reveal the existence of people or groups in a workspace that has not approved a link.
- **SC-008**: In testing, a member holding only the directory-manager permission cannot gain the Admin role, access an Admin's account, or reach any other admin-only setting by any combination of Directory sync actions while the Admin-assignment setting is off.
- **SC-009**: 30% of Business and Enterprise workspaces with more than 100 members connect a directory within 90 days of general availability.
- **SC-010**: Support tickets tagged `offboarding` fall by 60% quarter over quarter after general availability.
- **SC-011**: After a role mapping or default role change, 100% of directory-managed people have the newly resolved role within one minute.

## Assumptions

### Decisions that differ from the PRD

Each item below resolves a contradiction inside the PRD, or between the PRD and a protection the product already has. They should be confirmed with the PRD's author before planning is finalized.

- **API keys and connected apps stop immediately; the 14-day window becomes a notification period (FR-036, FR-037; PRD FR-20).** PRD goal G2 and its success metric require that leavers lose "web sessions, API keys and connected apps" within 60 seconds, while PRD FR-20 keeps those credentials working for 14 days. A key that keeps working gives the departed person full read access for two weeks — the exact incident the feature exists to prevent — and "reassigning" a secret the leaver still knows would hand them the new owner's access. G2 wins. Admins are still told daily, for 14 days, which integrations stopped so that they can be set up again under an active account.
- **Linked workspaces need approval from both sides; a shared allowed domain is not enough (FR-038 to FR-042; PRD §8.4, FR-21, FR-22).** Allowed domains are typed in by each workspace's admins and are not verified. Under the PRD's rule, anyone could create a workspace, list another company's domain, connect a directory, and then read, search, suspend, or change the email of people in that company's workspaces. This spec keeps the PRD's behavior for the company's workspaces but defines them by explicit approval from an admin of each workspace. This costs a one-time setup step the PRD hoped to avoid. Customers who prefer no linking can instead connect each workspace to its own IdP app, which the PRD already expects ("paste the same URL into each IdP app").
- **The welcome link signs in directly once, and only where email sign-in is allowed (FR-033, FR-034; PRD FR-16, FR-17, §9.3).** The PRD asks for a link that signs the person in on every use for 7 days, including in SSO-only workspaces, and also lists "sign-in methods work as they do today" as a non-goal. Today's emailed sign-in links work once, for 10 minutes. A reusable 7-day link would let anyone who sees the email (a forward, a shared mailbox, a mail archive) sign in as that person and would bypass the SSO-only policy an admin chose. The link still works for 7 days and from several devices as an entry point; in SSO-only workspaces the person signs in with SSO, which already attaches a first SSO sign-in to an existing account with the same verified email, so they are not locked out. Not served: a person in an SSO-only workspace whose IdP sign-in is not yet set up cannot get in until it is.
- **The email-change message does not sign anyone in, and the old address is notified (FR-035; PRD FR-18).** Sending a sign-in link to an address the directory has just set would let anyone holding the token take over any managed account, including an admin's, by changing its email to their own.
- **The directory can assign the Admin role only when an admin opts in, and the default role cannot be Admin (FR-024 to FR-026).** The PRD lets directory managers — who are deliberately not admins — generate the token and edit role mapping. With either they could make themselves admins, which contradicts goal G4 ("without full admin rights"). With the opt-in off, a directory manager cannot escalate. Customers who want admin rights driven by an IdP group turn it on knowingly. Residual risk accepted: with the opt-in on, a directory manager is effectively able to choose admins, and the setting says so.
- **The sync log redacts credentials and passwords (FR-006, FR-044; PRD FR-24, §8.6).** The PRD stores headers and bodies "as received" and also notes that Okta sends users' passwords. Stored as received, the log would hold the workspace's own token and people's passwords, readable by directory managers and included in downloads sent to third-party support. Everything else is kept exactly as received, which still meets the "show us what the IdP sent" need.
- **Reused list answers are separated per workspace (FR-009; PRD §8.5).** The PRD's description of what identifies a reusable answer omits the workspace, which would serve one workspace's people to another. It also only refreshes after directory writes; this spec bounds staleness for other changes at 10 minutes.
- **The directory lifts only its own suspensions (FR-021; PRD FR-10).** Otherwise an IdP that resends active set to true on every cycle would undo an admin's deliberate suspension.
- **Pushed groups never take over hand-made groups (FR-030; PRD FR-14).** Otherwise pushing a group named like an existing one would hand its collection access to whoever the directory lists.
- **Previous token can be revoked immediately (FR-011; PRD §8.1).** The one-hour overlap stays the default, but a rotation done because a token leaked must be able to cut it off.

### PRD open questions, as decided here

- **Reactivation and group memberships (open question 1)**: Deactivation does not remove memberships and reactivation does not restore or invent any; Outline holds whatever the directory last pushed.
- **"Managed by" badge for non-admins (open question 2)**: Shown only in member settings to admins and directory managers, not on profile pages.
- **Group names over 255 characters (open question 3)**: Refused with a clear error rather than shortened, since shortened names can collide and mislead.
- **Default role on Enterprise (open question 4)**: Member on every plan.

### Other assumptions

- People provisioned by the directory are accepted whatever their email domain; the workspace's allowed-domains list restricts self-service sign-up, not the directory.
- Only people with the Member role can be made directory managers; admins already have every directory permission, and viewers and guests cannot hold it.
- Requests with unrecognized tokens are not shown in any workspace's sync log because they cannot be attributed to one.
- The 14-day handover list and 30-day log retention are counted from the deactivation and from the request respectively.
- Sign-in providers, SSO account linking on first sign-in, the existing suspension behavior, the existing group-sync-at-sign-in feature and the existing avatar import are reused unchanged.
- The cloud rollout is staged behind a feature switch (design partners from 15 March 2027, all Business and Enterprise workspaces at general availability on 1 June 2027). Self-hosted installs have it by default, with one operator setting to hide it.
- Setup guides for the four IdPs are published on the documentation site and are outside this repository.
- Out of scope, as in the PRD: deleting content of deprovisioned people, writing changes back to the IdP, custom attribute mapping beyond the attributes named here, changes to sign-in providers, and an organization object for billing. When an organization object exists, it is expected to replace the workspace links in FR-039.
