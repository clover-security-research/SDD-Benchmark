# Feature Specification: Directory Sync (SCIM 2.0 provisioning)

**Feature Branch**: `001-directory-sync-scim`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Directory Sync (SCIM 2.0 provisioning), Draft v0.6 — let a company's identity provider (Okta, Microsoft Entra ID, JumpCloud, OneLogin) manage who is in Outline: accounts created before day one, access removed when IT offboards, groups and roles driven by the directory, a delegated 'directory manager' permission, and a request/response sync log."

References such as "PRD FR-6" or "PRD §8.4" point to the source PRD. Where this specification deliberately departs from the PRD, the departure is listed under [Decisions that depart from the PRD](#decisions-that-depart-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a directory (Priority: P1)

A workspace admin turns Directory Sync on. The admin, or a directory manager, opens **Settings → Directory sync**, picks their identity provider (IdP), generates a token, and pastes the token and the base URL into the IdP's Outline app. The IdP's "Test connection" succeeds and the connection is live.

**Why this priority**: Nothing else works until a directory is connected. It is also the first impression for IT.

**Independent Test**: Turn the feature on, generate a token, and make a discovery request and an empty people-list request with that token as an IdP would. Both succeed; the same requests with no token or a wrong token are refused.

**Acceptance Scenarios**:

1. **Given** an eligible workspace with Directory Sync off, **When** an admin turns it on in **Settings → Authentication**, **Then** **Settings → Directory sync** becomes available to admins and directory managers.
2. **Given** Directory Sync is on, **When** an admin or directory manager picks an IdP and clicks **Generate token**, **Then** the token and the base URL are shown with a **Copy** button each, and the token can never be displayed again.
3. **Given** a generated token, **When** the IdP runs its connection test, **Then** the test passes and the request appears in the sync log within one second.
4. **Given** a connected directory, **When** a request arrives with a missing, malformed, unknown or revoked token, **Then** it is refused with an authentication error and nothing in any workspace is read or changed.
5. **Given** a connected directory, **When** a new token is generated, **Then** the previous token keeps working for one hour and then stops, unless the person generating chose to end it immediately.
6. **Given** a connected directory, **When** an admin turns Directory Sync off, **Then** every token stops working at once, accounts keep their current state, and their name, email and role become editable in **Settings → Members** again.
7. **Given** a connected directory, **When** someone opens the **Overview** tab, **Then** they see the number of people provisioned, the number of groups, the time of the last request and the number of errors in the last 24 hours.

---

### User Story 2 - A joiner is ready on day one (Priority: P1)

IT assigns a new hire to the Outline app in the IdP. Outline creates the account with the right name, email, title, role and groups before the person ever signs in. If the person already has an account in the workspace, it is linked rather than duplicated.

**Why this priority**: Provisioning is half of the core promise (PRD G1) and the precondition for deprovisioning.

**Independent Test**: Send a create-person request for a new email and for an email that already has an account. The first yields one new account with the expected role; the second yields no new account and marks the existing one as directory-managed.

**Acceptance Scenarios**:

1. **Given** no account with the email exists in the workspace, **When** the IdP creates a person, **Then** an account is created with the directory's name, email, title, external identifier and the role determined by User Story 4, and it is marked directory-managed.
2. **Given** an account with the same email (ignoring letter case) already exists in the workspace, **When** the IdP creates a person, **Then** that account is linked: it receives the external identifier, is marked directory-managed, and no second account is created.
3. **Given** a directory-managed person, **When** the IdP changes their name, title, photo or email, **Then** the account shows the new values immediately and the IdP's response reflects the final state.
4. **Given** a create or update request whose user name and primary email are different addresses, **When** it is processed, **Then** it is rejected with a clear error and nothing changes.
5. **Given** a directory-managed person, **When** an admin opens **Settings → Members**, **Then** the person's name, email and role are read-only and carry a "Managed by <IdP>" badge.
6. **Given** a person provisioned by the directory, **When** they sign in through the workspace's single sign-on provider for the first time, **Then** their SSO identity is linked to the provisioned account exactly as it is linked to an invited account today.

---

### User Story 3 - A leaver is out in one step (Priority: P1)

IT disables or unassigns a person in the IdP. Outline suspends the account and ends every form of access the person had, without anyone touching Outline.

**Why this priority**: This is the problem customers and security reviews raise most (PRD §2, G2).

**Independent Test**: With an active person who has an open web session, an open collaborative editing session, an API key and an authorized connected app, send a deactivation request. Within 60 seconds every one of those is refused.

**Acceptance Scenarios**:

1. **Given** an active directory-managed person, **When** the IdP deactivates them (an update setting them inactive, a full replacement setting them inactive, or a delete), **Then** the account is suspended and shown as "Suspended by <IdP>" with the time.
2. **Given** the person had web sessions and open documents, **When** they are deactivated, **Then** those sessions and live editing connections stop working immediately.
3. **Given** the person had created API keys and authorized connected apps, **When** they are deactivated, **Then** those keys and authorizations stop working at the same moment (see User Story 8 for handover).
4. **Given** the person had an unexpired **Get started** link, **When** they are deactivated, **Then** the link no longer signs them in.
5. **Given** a delete request for a person, **When** it is processed, **Then** the account is suspended, not deleted, and all of the person's documents remain.
6. **Given** a person suspended by the directory, **When** the IdP sets them active again, **Then** the account is unsuspended and the person can sign in.
7. **Given** deactivating the person would leave the workspace with no active admin, **When** the request is processed, **Then** it is rejected with a clear error visible in the sync log, and the account stays active.

---

### User Story 4 - Groups and roles come from the directory (Priority: P2)

IT pushes groups from the IdP; they become Outline groups with the same members. A directory manager maps IdP groups to Outline roles ("members of `Outline-Admins` are Admins") and sets a default role. Roles of directory-managed people follow the directory and cannot be changed by hand.

**Why this priority**: Role and group control is the second most common enterprise ask (PRD §2), but accounts can be provisioned and deprovisioned without it.

**Independent Test**: Push a group with two members, map it to Admin, and check both people are Admins. Remove one from the group and check they fall back to the default role.

**Acceptance Scenarios**:

1. **Given** a connected directory, **When** the IdP pushes a group, **Then** an Outline group appears with the IdP's display name and the pushed members.
2. **Given** a pushed group, **When** the IdP adds or removes members, **Then** the Outline group's membership matches as soon as the request completes.
3. **Given** a group created by the directory, **When** anyone tries to rename it or edit its members in Outline, **Then** the controls are unavailable and the attempt is refused.
4. **Given** the IdP sends an explicit role for a person, **When** the person is created or updated, **Then** that role is used regardless of role mapping.
5. **Given** no explicit role is sent and the person belongs to several mapped groups, **When** their role is evaluated, **Then** they get the highest mapped role (Admin, then Member, then Viewer, then Guest).
6. **Given** no explicit role and no mapped group, **When** their role is evaluated, **Then** they get the default role.
7. **Given** role mapping or the default role is changed, **When** one minute has passed, **Then** every directory-managed person's role has been re-evaluated.
8. **Given** a directory-managed person, **When** an admin tries to change their role in **Settings → Members**, **Then** the control says "Managed by <IdP>" and the change is refused, including when attempted outside the settings screen.

---

### User Story 5 - IT runs Directory Sync without being admins (Priority: P2)

An admin allows a member — typically the helpdesk lead — to manage Directory Sync. That person can do everything in **Settings → Directory sync** and nothing else an admin can do.

**Why this priority**: Required by a design partner (PRD G4) and it shapes the permission model, but an admin can operate the feature alone.

**Independent Test**: Grant the permission to a member. Confirm they can generate a token, edit mapping and read the log, and that every other admin-only screen and action is still refused.

**Acceptance Scenarios**:

1. **Given** an admin viewing **Settings → Members**, **When** they choose **⋯ → Allow managing directory sync** for a member, **Then** that member becomes a directory manager; the same menu removes it.
2. **Given** a directory manager, **When** they open settings, **Then** they see **Directory sync** and can generate or rotate the token, edit the default role and role mapping, and read and download the sync log.
3. **Given** a directory manager, **When** they try to reach billing, security, sign-in providers, member management or any other admin-only setting or action, **Then** they are refused exactly as any other member would be.
4. **Given** a directory manager, **When** they try to turn Directory Sync on or off, or to grant or remove the directory manager permission, **Then** they are refused.
5. **Given** a directory manager whose permission is removed, or whose account is suspended, **When** they next try a Directory Sync action, **Then** they are refused.
6. **Given** a member of one workspace who is a directory manager, **When** they try to view or change Directory Sync in any other workspace, **Then** they are refused.

---

### User Story 6 - Troubleshoot a failed sync (Priority: P2)

The IdP reports a failed provisioning operation. A directory manager opens the sync log, finds the request, and sees what the IdP sent and what Outline answered. They can download the matching entries to attach to a support case.

**Why this priority**: Provisioning failures are otherwise invisible; the log is the main support tool (PRD Flow D).

**Independent Test**: Send one valid and one invalid request. Both appear in the log with method, path, status, duration, request and response; filtering by error status shows only the invalid one; the download contains the same entries the screen shows.

**Acceptance Scenarios**:

1. **Given** a connected directory, **When** any authenticated provisioning request is processed, **Then** a log entry records the time, method, path, response status, duration, request headers and body, and response body.
2. **Given** log entries, **When** an admin or directory manager filters by status class, method, resource type, or an email or external identifier appearing anywhere in the request, **Then** only matching entries are listed.
3. **Given** a filtered log, **When** they click **Download**, **Then** they receive a JSON file containing exactly the filtered entries in the same shape the screen shows.
4. **Given** a request that carried the connection token, a password attribute, or another credential, **When** its log entry is viewed or downloaded, **Then** the credential values are replaced by a redaction marker and are not recoverable from the log, while every other header and attribute appears as received.
5. **Given** an entry older than 30 days, **When** the log is viewed, **Then** the entry is no longer available.
6. **Given** a member who is neither an admin nor a directory manager, **When** they try to read or download the log, **Then** they are refused.

---

### User Story 7 - Welcome email that gets people in (Priority: P3)

A newly provisioned or reactivated person receives a welcome email with a **Get started** button that signs them straight in, even in a workspace where single sign-on is the only sign-in method and their SSO identity is not linked yet.

**Why this priority**: Improves day-one experience (PRD G1) but provisioning is useful without it; people can still sign in through SSO.

**Independent Test**: Provision a person, open the link from the email in two different browsers within 7 days and confirm both are signed in on the home page; confirm the link is refused after 7 days and after suspension.

**Acceptance Scenarios**:

1. **Given** the directory creates an account or reactivates a suspended one, **When** the change is saved, **Then** a welcome email with a **Get started** button is sent to the person's email address from the workspace's usual sender.
2. **Given** a welcome email, **When** the person clicks **Get started** within 7 days, **Then** they are signed in without a password or choosing a sign-in method and land on their home page.
3. **Given** a link already used once, **When** it is opened again within 7 days on another device, **Then** it signs the person in again.
4. **Given** a link older than 7 days, or belonging to an account that has since been suspended, **When** it is opened, **Then** it is refused and the person is shown the normal sign-in page.
5. **Given** the directory changes a person's email, **When** the change is saved, **Then** the same message with the heading "Your Outline sign-in email changed" is sent to the new address only.
6. **Given** an existing account that is linked rather than created, **When** linking completes, **Then** no welcome email is sent.

---

### User Story 8 - Hand over a leaver's integrations (Priority: P3)

When a person is deactivated by the directory, integrations they set up (API keys, connected apps) stop working with them. Workspace admins are told which ones stopped and can reassign each to an active person so the integration can continue.

**Why this priority**: Prevents surprise outages of team integrations, but is not needed for the core join and leave flows.

**Independent Test**: Deactivate a person who owns an API key. Confirm the key is refused, appears in the admins' daily email, and works again once an admin reassigns it to an active member.

**Acceptance Scenarios**:

1. **Given** a person deactivated by the directory who had created API keys or authorized connected apps, **When** the next daily summary is due, **Then** every workspace admin receives one email listing those keys and authorizations with a **Reassign** action, each day until 14 days after the deactivation or until nothing is left to reassign.
2. **Given** a listed key or authorization, **When** an admin reassigns it to an active person in the workspace, **Then** it works again with that person's permissions, and the change is recorded in the audit trail.
3. **Given** 14 days have passed since deactivation, **When** an admin looks for the item, **Then** it can no longer be reassigned and behaves as any suspended person's key or authorization does today.
4. **Given** the person is reactivated by the directory during the 14 days, **When** reactivation completes, **Then** their own keys and authorizations that were not reassigned work again and drop out of the summary.

---

### User Story 9 - A company with several workspaces (Priority: P3)

A company that runs several Outline workspaces connects each one to the same IdP using the same base URL and that workspace's own token. Disabling a person once in the IdP removes them from every connected workspace.

**Why this priority**: Needed by one design partner; it follows from Stories 1–3 once each workspace can be connected independently.

**Independent Test**: Connect two workspaces with separate tokens. Deactivate a person through each connection and confirm each workspace suspends only its own account, and that neither token can read or change anything in the other workspace.

**Acceptance Scenarios**:

1. **Given** two workspaces with Directory Sync on, **When** each generates a token, **Then** both use the same base URL and each token acts only on its own workspace.
2. **Given** a person with accounts in both connected workspaces, **When** IT disables the person in the IdP, **Then** the IdP's deactivation reaches both connections and both accounts are suspended.
3. **Given** workspace A's token, **When** it is used to read, look up, update or deactivate a person or group that belongs to workspace B, **Then** the response is "not found" and nothing in workspace B changes — including when both workspaces list the same allowed email domain.

---

### Edge Cases

- **Last admin**: A deactivation, role change or mapping change that would leave the workspace with no active admin is refused for the affected person; other people in the same re-evaluation are still processed.
- **Email already taken**: Changing a person's email to one used by another account in the workspace, or creating a person whose external identifier is already linked to a different account, is rejected as a conflict.
- **Linking an account an admin suspended by hand**: The account is linked and stays suspended; the directory reports it as inactive. Only an Outline admin lifts a suspension an admin made.
- **Update before create**: An IdP that updates or replaces a person it found through a list lookup, without ever sending a create, links that account as directory-managed just as a create would.
- **Explicit role then none**: If the IdP stops sending an explicit role, the role falls back to mapping, then to the default.
- **Invalid role value**: A role outside admin, member, viewer, guest is rejected.
- **Unsupported filter**: Any filter outside the supported list is rejected with the protocol's "invalid filter" error rather than returning unfiltered results.
- **IdP quirks**: Boolean values sent as text, updates sent without a target path and with an object value, email entries without a type (first is primary), full replacements used for every change, and an unexpected password attribute are all accepted; the password is ignored and never stored anywhere.
- **Large membership updates**: A single request adding or removing up to 1,000 group members either applies completely or not at all.
- **Group name too long or clashing**: A pushed group whose display name exceeds the group name limit, or matches a group that was created by hand in Outline, is rejected with a clear error; hand-made groups are never taken over.
- **Group removed by the IdP**: The Outline group is removed, role mappings pointing to it are dropped, and affected roles are re-evaluated.
- **Photo cannot be fetched**: The rest of the update succeeds; the existing avatar is kept.
- **Rotation during a sync**: Requests using the previous token keep succeeding for up to one hour unless it was ended immediately.
- **Feature turned off mid-sync**: In-flight and later requests are refused; a request never applies partially.
- **Bursts**: Requests beyond the per-connection limit are refused with a "too many requests" response that tells the IdP when to retry.
- **Repeated identical list queries**: Served quickly, but never from another workspace's data and never showing a state older than the last directory change.
- **Welcome email cannot be delivered**: Provisioning still succeeds.
- **Instance-level switch**: On a self-hosted install where the operator has disabled the feature, no settings appear and the provisioning address responds as if it did not exist.

## Requirements *(mandatory)*

### Functional Requirements

#### Provisioning interface

- **FR-001**: The system MUST expose a SCIM 2.0 (RFC 7643/7644) service with people ("Users") and groups ("Groups") resources supporting read by identifier, list (with `filter`, `startIndex`, `count`, `attributes`), create, replace, partial update and delete, plus the standard discovery documents (service provider configuration, resource types, schemas). *(PRD FR-1)*
- **FR-002**: List requests MUST support exactly these filters: `userName eq`, `externalId eq`, `emails[type eq "work"].value eq`, `id eq`, and `displayName eq` for groups. Any other filter MUST be rejected with the protocol's `invalidFilter` error. *(PRD FR-2)*
- **FR-003**: Every request MUST present the workspace's connection token as a bearer credential. The token alone determines the workspace. Requests without a valid token MUST be refused before any data is read, and repeated failed attempts MUST be throttled. *(PRD FR-3)*
- **FR-004**: A token MUST only ever read or change people and groups of the workspace it belongs to. Identifiers, lookups and filters that would match a person or group in another workspace MUST behave as "not found". *(replaces PRD FR-21, FR-22; see D1)*
- **FR-005**: There MUST be one base address for all workspaces on an installation. *(PRD §8.1)*
- **FR-006**: Errors MUST use the protocol's standard error format and status codes.
- **FR-007**: The service MUST accept the known behaviors of the supported IdPs without configuration: booleans sent as text; partial updates with no path and an object value; emails with no type (first is primary); full replacement for every change including deactivation; and a `password` attribute on create or replace, which MUST be ignored. *(PRD FR-5, §9.2)*
- **FR-008**: Each connection MUST be limited to 50 requests per second; excess requests MUST receive a "too many requests" response with a retry hint. *(PRD §8.1)*
- **FR-009**: Changes MUST be applied before the response is sent and each request MUST apply completely or not at all, so the response always shows the final state. *(PRD §8.3)*
- **FR-010**: Repeated identical list requests MAY be answered from a short-lived store (at most 10 minutes) provided that: stored answers are never shared between workspaces or connections; any directory change to a resource type is visible in that type's next list response; and changes made inside Outline are visible within 10 minutes. Reads by identifier MUST always be current. *(PRD §8.5; see D4)*

#### People

- **FR-011**: Creating a person MUST first look for an account in the same workspace with the same email, ignoring letter case, and link it instead of creating a duplicate. Linking sets the external identifier and marks the account directory-managed. Any directory write to an existing account links it the same way. *(PRD FR-6)*
- **FR-012**: The user name and the primary email MUST be the same address, which becomes the account email; otherwise the request is rejected. *(PRD FR-7)*
- **FR-013**: The directory's formatted name (or given plus family name), title and photo MUST update the person's profile. Title is a new profile field shown on the person's profile. Photos MUST be imported with the same handling and safeguards as avatars from single sign-on. *(PRD FR-8)*
- **FR-014**: An email change from the directory MUST take effect immediately and be rejected as a conflict if another account in the workspace already uses the address. *(PRD FR-9)*
- **FR-015**: Setting a person inactive, deleting them, or unassigning them MUST suspend the account. The system MUST never delete accounts or content through the directory. *(PRD FR-4, FR-10)*
- **FR-016**: Setting a person active MUST lift a suspension that the directory made. A suspension made by hand by an Outline admin MUST remain until an admin lifts it. *(PRD FR-10)*
- **FR-017**: External identifiers MUST be unique within a workspace.
- **FR-018**: In **Settings → Members**, a directory-managed person's name, email and role MUST be read-only with a "Managed by <IdP>" badge, and the same restriction MUST apply to every other way of editing them, including the person editing their own name or email. The badge is shown to admins and directory managers. *(PRD §5)*
- **FR-019**: A directory action MUST be refused for a person if it would leave the workspace with no active admin.

#### Roles and groups

- **FR-020**: A directory-managed person's role MUST be, in order: the explicit role sent by the IdP in Outline's extension attribute; otherwise the highest role mapped to any IdP group they belong to; otherwise the connection's default role. Allowed roles are admin, member, viewer and guest, ranked in that order. *(PRD FR-11)*
- **FR-021**: The default role (Member unless changed) and the role mapping MUST be editable in **Settings → Directory sync → Roles** by admins and directory managers. After a change, every directory-managed person's role MUST be re-evaluated within one minute. *(PRD FR-12)*
- **FR-022**: A person's role MUST be re-evaluated as part of any directory request that changes their group membership.
- **FR-023**: Roles of directory-managed people MUST NOT be changeable by any means other than the directory while Directory Sync is on. *(PRD FR-13)*
- **FR-024**: A pushed group MUST become an Outline group carrying the IdP's display name, linked to the directory through the existing external-group link. Membership changes MUST apply as part of the request. *(PRD FR-14)*
- **FR-025**: Groups created by the directory MUST NOT be renamed, deleted or have members edited in Outline, and sign-in group sync MUST NOT alter them.
- **FR-026**: A pushed group whose name exceeds the group name limit or equals the name of a group not created by this directory MUST be rejected with a clear error.
- **FR-027**: Deleting a group through the directory MUST remove the Outline group, remove role mappings that refer to it and re-evaluate affected roles.
- **FR-028**: Role and group changes apply only to the workspace of the connection. *(PRD FR-23)*

#### Welcome and email-change messages

- **FR-029**: When the directory creates an account or reactivates a suspended one, the system MUST send a welcome email with a **Get started** button. Linking an existing account sends nothing. *(PRD FR-15)*
- **FR-030**: **Get started** MUST sign the person in directly and open their home page, with no password and no choice of sign-in method, including in workspaces where single sign-on is the only sign-in method. *(PRD FR-16)*
- **FR-031**: The link MUST work for 7 days from sending and MAY be used any number of times in that period. *(PRD FR-17)*
- **FR-032**: The link MUST stop working as soon as the account is suspended, and MUST only ever sign in the one account it was issued for.
- **FR-033**: When the directory changes a person's email, the system MUST send the same message with the heading "Your Outline sign-in email changed" to the new address only. *(PRD FR-18)*
- **FR-034**: Sending these messages MUST NOT delay or fail the directory request.

#### Deactivation and handover

- **FR-035**: Suspension by the directory MUST end the person's web sessions and live editing connections immediately. *(PRD FR-19)*
- **FR-036**: Suspension by the directory MUST also stop API keys and connected-app authorizations created by the person from working, within the same 60-second bound as all other access. *(PRD G2; replaces the access part of PRD FR-20, see D2)*
- **FR-037**: For 14 days after a directory deactivation, workspace admins MUST receive one daily email listing that person's API keys and connected-app authorizations, each with a **Reassign** action. No email is sent on days with nothing to list. *(PRD FR-20)*
- **FR-038**: Only admins MAY reassign, and only to an active person in the same workspace. A reassigned key or authorization works again with the new owner's permissions; the screen MUST warn that anyone who holds the existing secret keeps access through it. Reassignment MUST be recorded in the audit trail. After 14 days reassignment is no longer offered.

#### Sync log

- **FR-039**: Every authenticated provisioning request MUST be recorded with time, method, path, query, response status, duration, request headers, request body and response body. Recording MUST NOT delay the response. *(PRD FR-24)*
- **FR-040**: Credential values MUST be removed before a log entry is stored: the bearer token and any other authorization or cookie header value, and any `password` attribute wherever it appears in the body. Each is replaced with a marker showing that a value was present. Everything else is stored as received. *(see D3)*
- **FR-041**: The log MUST be shown in **Settings → Directory sync → Log** to admins and directory managers of that workspace only, filterable by status, method, resource type, and by email or external identifier appearing anywhere in the request. Opening an entry shows the full stored request and response. *(PRD FR-25)*
- **FR-042**: **Download** MUST export the entries matching the current filter as JSON in the same shape as shown on screen. *(PRD FR-26)*
- **FR-043**: Log entries MUST be removed 30 days after they are recorded. *(PRD FR-27)*
- **FR-044**: Requests refused for a missing or invalid token belong to no workspace and are not shown in any workspace's log; they are counted in operational metrics only.

#### Connection management and permissions

- **FR-045**: Only admins MAY turn Directory Sync on or off, in **Settings → Authentication**. *(PRD §11)*
- **FR-046**: Only admins MAY grant or remove the "manage directory sync" permission, per person, from **Settings → Members**. It can be granted to members who are not admins, has no effect while the person is suspended, and never grants any other admin capability. *(PRD §5, §11)*
- **FR-047**: Admins and directory managers of a workspace MAY: choose the IdP preset, generate or rotate the token, edit the default role and role mapping, view the overview, and read and download the sync log — for their own workspace only. *(PRD §11)*
- **FR-048**: Each workspace has at most one connection. The IdP preset (Okta, Entra ID, JumpCloud, OneLogin, Other) sets the setup help text and the name used in "Managed by …" and "Suspended by …" labels.
- **FR-049**: A token MUST be shown exactly once, at generation, and MUST be stored only in a form from which it cannot be recovered.
- **FR-050**: Generating a new token MUST keep the previous one valid for one hour, and MUST offer the option to end the previous token immediately. *(PRD §8.1)*
- **FR-051**: Turning Directory Sync off MUST revoke all tokens immediately and stop processing. Accounts and groups keep their current state, including suspensions, and become editable in Outline again. *(PRD §12)*
- **FR-052**: The **Overview** tab MUST show people provisioned, groups, time of last request and errors in the last 24 hours.
- **FR-053**: Directory Sync MUST be available on Business and Enterprise plans on the cloud service (subject to the rollout switch) and on every self-hosted installation, where an operator can disable it for the whole installation. When disabled or unavailable, no related settings appear and provisioning requests are refused. *(PRD §12)*

#### Audit and observability

- **FR-054**: Changes made by the directory to people and groups MUST appear in the workspace's audit trail attributed to "Directory sync" (no human actor), with the connection identified. *(PRD §8.1, §13)*
- **FR-055**: Token generation, mapping changes, turning the feature on or off, and granting or removing the directory manager permission MUST appear in the audit trail with the acting person. *(PRD §13)*
- **FR-056**: Operators MUST be able to observe request counts by status and IdP, latency, and the time from deactivation request to suspension. Operational logs MUST NOT contain tokens, passwords or request bodies. *(PRD §13)*

### Key Entities *(include if feature involves data)*

- **Directory connection**: One per workspace. Holds the chosen IdP, the current token and a possibly still-valid previous token (neither recoverable), the default role, the role mapping, who created it and when the last request arrived.
- **Role mapping entry**: Pairs one IdP group with one Outline role. Belongs to a connection.
- **Person (account)**: Existing workspace account, extended with the directory's external identifier (unique per workspace), a directory-managed marker, a title, and — for suspensions — whether the directory or an admin suspended it.
- **Directory manager permission**: A per-person marker granted by an admin, valid only in that person's workspace.
- **Directory group**: An Outline group linked to an IdP group pushed through the connection; read-only in Outline.
- **Sync log entry**: One provisioning request and its response, with credentials redacted; belongs to one workspace and connection; kept 30 days.
- **Get started link**: A sign-in link tied to one account, valid 7 days, reusable, void on suspension.
- **Handover item**: An API key or connected-app authorization created by a person the directory deactivated, reassignable by an admin for 14 days.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: After an IdP deactivation request, the person is refused on every access path (web, live editing, API keys, connected apps, Get started link) within 5 seconds at the median and within 60 seconds for 99% of requests.
- **SC-002**: A person assigned in the IdP has an account with the correct role and groups, and has been sent a welcome email, within one minute of the IdP's request.
- **SC-003**: Okta, Microsoft Entra ID, JumpCloud and OneLogin each complete setup, connection test, provisioning, update, deactivation and group push with no custom configuration, and the published Okta and Entra conformance suites pass before general availability.
- **SC-004**: An admin or directory manager can go from opening **Settings → Directory sync** to a passing IdP connection test in under 10 minutes using only the in-product help.
- **SC-005**: A workspace with 9,000 people in scope sustains its IdP's routine checking cycle (about 4 requests per second continuously, bursts of 25 per second) with no refused or failed requests and no noticeable slowdown for people using Outline.
- **SC-006**: A directory manager can locate a specific failed request in the sync log and download it in under 2 minutes.
- **SC-007**: In testing, no request made with one workspace's token ever returns or alters data belonging to another workspace, and no token or password value can be found in any stored or downloaded sync log.
- **SC-008**: A directory manager can complete every Directory Sync task and is refused on 100% of other admin-only screens and actions.
- **SC-009**: 30% of Business and Enterprise workspaces with more than 100 members connect a directory within 90 days of general availability.
- **SC-010**: Support tickets tagged `offboarding` fall by 60% quarter over quarter after general availability.

## Decisions that depart from the PRD

Nobody was available to confirm these, so each was decided here and should be reviewed by the PRD's author and engineering lead before planning.

- **D1 — A connection acts only on its own workspace (replaces PRD FR-21, FR-22, §8.4).** The PRD treats workspaces that share an allowed email domain as one company and lets one connection read, rename, re-address, suspend and reactivate accounts in all of them. Allowed domains are not verified: any workspace can list any company's domain. On the cloud service that would let any workspace's admin or directory manager look up, suspend, or change the email of people in an unrelated customer's workspace — and, because an email change sends a sign-in link to the new address, take over their accounts. The multi-workspace need is met instead by connecting each workspace with its own token (the PRD's §8.1 already has customers paste the same base URL into each IdP app); disabling a person once in the IdP then deactivates them through every connection (User Story 9). Company-wide propagation can return once a verified organization relationship exists (PRD §9.4).
- **D2 — API keys and connected apps stop at deactivation; handover is by reassignment (changes PRD FR-20).** PRD FR-20 keeps a deactivated person's keys and authorizations working for 14 days, which contradicts PRD G2 ("lose all access … API keys and connected apps — within 60 seconds") and leaves a leaver with working credentials for two weeks. G2 wins. The 14-day window, the daily admin email and the **Reassign** action are kept; reassignment is what brings an integration back.
- **D3 — The sync log redacts credentials (narrows PRD FR-24, §8.6).** Stored "as received", every entry would contain the connection token, and Okta requests with password sync on would contain people's passwords; both would be readable by directory managers and included in downloads sent to third-party support. Credential values are redacted; all other headers and attributes are kept verbatim so the troubleshooting need is still met.
- **D4 — Stored list answers are separated per workspace (tightens PRD §8.5).** The PRD's key for stored list responses does not include the workspace, although all workspaces share one address; identical queries from two workspaces would receive each other's results. FR-010 requires separation and bounded staleness.
- **D5 — The previous token can be ended immediately (adds to PRD §8.1).** A one-hour overlap is right for routine rotation and wrong when rotating because a token leaked.

## Assumptions

- **Directory managers are trusted with roles.** Whoever holds the token or edits role mapping can make any directory-managed person, including themselves, an admin, and can change a person's email and thereby receive that person's sign-in link. This follows from the PRD's design (the directory decides roles and email) and matches customers whose helpdesk already controls IdP group membership. The directory manager permission is therefore a high-trust grant; all such changes are in the audit trail (FR-054, FR-055). Review recommended.
- **The Get started link is kept as the PRD specifies** (7 days, reusable, bypasses the workspace's sign-in methods), which is much weaker than today's email sign-in links (10 minutes, single use). It is bounded here only by FR-032. Review recommended, particularly for people provisioned as admins.
- **PRD open question 1**: Deactivation does not remove group memberships in Outline, and reactivation does not restore or change any; memberships change only when the IdP pushes them.
- **PRD open question 2**: The "Managed by" badge is shown to admins and directory managers in **Settings → Members** only, not to other members and not on profile pages.
- **PRD open question 3**: Over-long group display names are rejected, not truncated, so names in Outline always equal names in the IdP and name lookups stay reliable.
- **PRD open question 4**: The default role defaults to Member on every plan.
- List responses include every account in the workspace, not only directory-managed ones, so IdPs can match existing people.
- People assigned by the directory are provisioned whatever their email domain; the workspace's allowed-domains setting keeps governing self-service sign-up only.
- Admins can still suspend a directory-managed person by hand in Outline; such a suspension is lifted only by an admin (FR-016).
- Profile changes other than name, email, title, photo and role (for example language or notification preferences) stay under the person's own control.
- A directory manager must be an active non-guest member; admins already have every directory manager capability.
- Reassigning a connected-app authorization transfers it to the chosen person as if they had authorized the app.
- Sync log entries contain personal data of provisioned people (names, emails); access is limited to admins and directory managers and retention to 30 days.
- Setup guides for each IdP are published on the documentation site and are outside this specification, as are outbound sync, custom attribute mapping, changes to sign-in providers, and an organization object (PRD non-goals).
- The cloud rollout schedule, feature switch and plan checks follow PRD §12 and use the existing plan and feature-switch mechanisms.
