# Feature Specification: Directory Sync (SCIM 2.0 Provisioning)

**Feature Branch**: `001-directory-sync-scim` (directory name only; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Directory Sync (SCIM 2.0 provisioning), PRD Draft v0.6 dated 8 December 2026, target release 1.16"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Joiners Are Ready on Day One (Priority: P1)

An IT administrator assigns a new person to the Outline app in the company's identity provider (IdP). Outline creates the account, or links it to an existing account with the same email, with the right role, profile fields and groups before the person first signs in. The person receives a welcome email with a **Get started** button that signs them in directly, without a password and without first linking their single sign-on (SSO) identity.

**Why this priority**: Joiner readiness is the first goal of the feature (G1) and the main reason the Pinecrest University and the most-voted admin request exist. Without it, new people cannot get in on their first day.

**Independent Test**: Assign a test person to the Outline app in a test IdP, then confirm the account exists with the expected role, profile and groups, and that the welcome link signs the person in without a password.

**Acceptance Scenarios**:

1. **Given** a workspace with Directory Sync turned on, **When** the IdP creates a person with an email address that has no account in the workspace, **Then** an account is created with that email, the IdP's external identifier, the default role (or the role given by the IdP or role mapping), and the person is sent a welcome email.
2. **Given** an existing account in the workspace with the same email address, differing only in letter case, that was created by an earlier SSO sign-in, **When** the IdP creates the person, **Then** the existing account is linked to the IdP identity and marked as directory-managed, and no second account is created.
3. **Given** a person who has received a welcome email, **When** they select **Get started** within 7 days of the email being sent, **Then** they are signed in and land on their home page with their groups and collections available.
4. **Given** a person who has already used a welcome link, **When** they select the same link again from another device within 7 days, **Then** they are signed in again.
5. **Given** a welcome link older than 7 days, **When** the person selects it, **Then** the link is refused with a clear message that it has expired, and the person can still sign in through the workspace's normal sign-in methods.
6. **Given** a person whose primary email is changed by the IdP, **When** the change is applied, **Then** the account email is updated immediately and the person receives a message with the heading "Your Outline sign-in email changed" at the new address.

---

### User Story 2 - Leavers Are Out in One Step (Priority: P1)

When IT deactivates or unassigns a person in the IdP, that person loses access to every workspace of the company and to all web sessions and live collaboration connections within 60 seconds. Their content stays in place. Their API keys and app authorizations keep working for a 14-day handover window so that the integrations they set up do not stop overnight.

**Why this priority**: Leaver deprovisioning is the most frequent security-review question and the main cause of the `offboarding` support tickets (G2). A contractor who keeps access for six weeks is the failure this story removes.

**Independent Test**: Deactivate a test person in the IdP while they are signed in on two devices and have an API key, then confirm that both sessions end, the account shows as suspended by the IdP, and the API key stops working after 14 days.

**Acceptance Scenarios**:

1. **Given** an active directory-managed person signed in on a web browser and a live editing session, **When** the IdP deactivates them, **Then** the web sessions and live editing connections end within 60 seconds of the IdP request, and the account is shown as "Suspended by" the IdP name.
2. **Given** a directory-managed person who has accounts in other workspaces of the same company, **When** the IdP deactivates them, **Then** the accounts in all of those workspaces are suspended.
3. **Given** a person who has been deactivated and has API keys or app authorizations created before deactivation, **When** 14 days have not passed, **Then** those keys and authorizations keep working.
4. **Given** a person deactivated through Directory Sync, **When** a workspace admin opens the daily handover email, **Then** it lists the keys and authorizations still in the handover window and offers a **Reassign** action for each.
5. **Given** a deactivated person whose 14-day handover window has passed, **When** an API key or app authorization is used, **Then** it is refused in the same way as for any suspended person.
6. **Given** the IdP sends a delete request for a person, **When** the request is processed, **Then** the account is suspended, not removed, and no documents or other content are deleted.
7. **Given** a deactivated person, **When** the IdP reactivates them, **Then** the suspension is lifted, the person is sent a welcome email, and they can sign in again.

---

### User Story 3 - Roles and Groups Come From the Directory (Priority: P2)

The company's IdP decides who is an admin, member, viewer or guest, and which groups people belong to. Roles are resolved from an explicit role attribute, then from the highest role mapped to one of the person's IdP groups, then from the default role. Roles of directory-managed people cannot be changed by hand in the member list, so an admin role can be granted only through the IdP group that the company chooses.

**Why this priority**: This is the answer to the "can roles be driven by our IdP?" question and the Arcadia Games requirement. It depends on the account and group basics in the first two stories.

**Independent Test**: Map a test IdP group to the admin role, add a test person to that group, and confirm that the person becomes an admin, and that the member list refuses a manual role change for them.

**Acceptance Scenarios**:

1. **Given** a person whose IdP sends an explicit role value, **When** the account is provisioned, **Then** that role is used, regardless of group mappings and the default role.
2. **Given** a person with no explicit role value who belongs to IdP groups mapped to "member" and "guest", **When** the account is provisioned, **Then** the role is "member", the highest mapped role.
3. **Given** a person with no explicit role value and no mapped groups, **When** the account is provisioned, **Then** the role is the workspace's default role.
4. **Given** a role mapping change in the directory settings, **When** the change is saved, **Then** the role of every directory-managed person is re-evaluated within one minute.
5. **Given** a directory-managed person, **When** an admin or directory manager opens their entry in the member list, **Then** the name, email and role are read-only and the control states "Managed by" the IdP name.
6. **Given** IdP groups pushed to Outline, **When** a group is pushed, **Then** it appears as an Outline group with the IdP's display name, and membership changes apply immediately.
7. **Given** a group created by Directory Sync, **When** a user tries to rename it or edit its members in Outline, **Then** the change is refused.
8. **Given** a role change made in one workspace of the company, **When** the same person is viewed in another workspace, **Then** that workspace's role is unchanged, because each workspace sets its own roles.

---

### User Story 4 - Helpdesk Runs the Connection Without Being an Admin (Priority: P2)

A workspace admin turns Directory Sync on and chooses which members are directory managers. A directory manager, for example the IT helpdesk lead, can then set up the connection, generate and rotate the token, edit the default role and role mapping, and read the sync log, without being able to change billing, security, sign-in providers or any other admin setting.

**Why this priority**: This is the Arcadia Games requirement (G4) and it keeps admin rights off helpdesk staff, but it depends on the connection and role behavior in the earlier stories.

**Independent Test**: As an admin, grant "Manage directory sync" to a test member, then sign in as that member and confirm they can generate a token and edit the mapping, but cannot open billing, security or sign-in provider settings.

**Acceptance Scenarios**:

1. **Given** a workspace admin, **When** they turn Directory Sync on, **Then** the directory settings become available for the workspace, and turning it off is possible only by an admin.
2. **Given** a member who is not an admin, **When** an admin grants them "Manage directory sync", **Then** they can open the directory settings, and when the admin removes the permission, they lose access immediately.
3. **Given** a directory manager, **When** they generate the token, **Then** the token and the SCIM base URL are shown with a copy action for each, and the token is displayed only once.
4. **Given** a token that is rotated, **When** the old token is used within one hour of rotation, **Then** the request is accepted; after one hour, the old token is refused.
5. **Given** a directory manager, **When** they open the settings, **Then** they see the directory settings, the sync log and the overview counts, and no billing, security, sign-in provider or other admin settings.
6. **Given** Directory Sync is turned off, **When** the IdP sends a request, **Then** the request is refused, the token is revoked, and existing accounts keep their current state and become editable again in the member list.

---

### User Story 5 - Failed Syncs Can Be Diagnosed From the Log (Priority: P3)

A directory manager or admin can see every request the IdP sent to Outline, with the request and response as they were sent and returned. They can filter the list to find a failed request by status, method, resource, email or external identifier, and download the matching entries to attach to a support case.

**Why this priority**: The sync log is the main request from the Corvid Health administrator and cuts support investigation time, but the feature works without it.

**Independent Test**: Send a deliberately malformed request from a test IdP, then find it in the log by filtering on its status and on the person's email, and download the filtered entries.

**Acceptance Scenarios**:

1. **Given** any SCIM request, **When** it is received, **Then** a log entry records the time, method, path, response status, duration, the request headers and body as received, and the response body.
2. **Given** the log screen, **When** the user filters by status (for example 4xx or 5xx), method, resource type, or an email or external identifier appearing anywhere in the request, **Then** only the matching entries are listed.
3. **Given** a filtered list, **When** the user selects **Download**, **Then** the file contains exactly the matching entries in the same structure shown on screen.
4. **Given** a log entry older than 30 days, **When** the retention period passes, **Then** the entry is no longer shown or downloadable.
5. **Given** a member who is not an admin and not a directory manager, **When** they open the directory settings, **Then** the log is not available to them.

---

### Edge Cases

- **Non-standard IdP payloads**: Requests where `active` is sent as a string ("true" or "false"), PATCH operations have no path and a value object, and emails have no type, are accepted and processed as their meaning intends. The first email is treated as primary when no primary is marked.
- **Password attribute**: When an IdP sends a `password` attribute on create or update, the request is accepted, the attribute is ignored and no password is stored. Rejecting it would fail the whole provisioning job.
- **PUT for every change**: A PUT that carries a deactivation is treated as a deactivation.
- **Email collision on change**: If the IdP changes a person's email to an address already used by a different account in the same workspace, the change is refused with a conflict error and the existing accounts are left unchanged.
- **Email collision on create**: If the IdP creates a person whose email matches an existing account in the workspace, the existing account is linked rather than duplicated (User Story 1, scenario 2).
- **Unknown identifier across workspaces**: A request for an identifier that matches no account in the connected workspace or the company's other workspaces returns "not found".
- **Identifier in another workspace**: A request for an identifier that belongs to a person's account in another workspace of the company is accepted and applied to that person.
- **Unsupported filters**: A filter the service does not support returns an invalid-filter error.
- **Large group membership changes**: A single request that adds or removes up to 1,000 members is applied in full, atomically from the IdP's point of view.
- **Long group names**: A pushed group name longer than the 255-character limit is shortened to 255 characters, and the sync log records that it was shortened.
- **Revoked or disabled connection**: A request using a token from a turned-off connection, or a revoked token, is refused and logged.
- **Rate limit**: A token that sends more than 50 requests per second is refused with a retry signal, and requests within the limit are not affected.
- **Deactivated person signs in through SSO**: A suspended person cannot sign in through SSO, and their SSO identity is not linked during that attempt.
- **Welcome link opened after suspension**: A welcome link does not sign in a suspended person; the person sees the same message as any suspended account.
- **Multi-workspace person with mixed roles**: The same person may be an admin in one workspace and a guest in another; each workspace keeps its own role.
- **Directory outage or slow IdP**: Outline does not require the IdP to be reachable for people to use Outline; access changes made by the IdP take effect when the request arrives.

## Requirements *(mandatory)*

### Functional Requirements

**Provisioning protocol**

- **FR-001**: The system MUST implement the SCIM 2.0 user and group resources (RFC 7643 and RFC 7644), supporting read by identifier, list with filtering, paging and attribute selection, create, replace, partial update and delete, plus the service provider configuration, resource type and schema discovery documents.
- **FR-002**: The system MUST support these filters: user name equals, external identifier equals, work email equals, group display name equals, and identifier equals. Any other filter MUST return an invalid-filter error.
- **FR-003**: Every SCIM request MUST be authenticated with a bearer token, and the token MUST identify the workspace the request applies to.
- **FR-004**: A delete request for a person MUST suspend the account, and MUST NOT delete the account or any of its content.
- **FR-005**: The system MUST accept the request shapes that each supported IdP sends, as described in the Edge Cases, without rejecting the whole request.
- **FR-006**: The rate of SCIM requests per token MUST be limited to 50 requests per second, and requests above that rate MUST receive a retry signal.
- **FR-007**: Error responses from the SCIM interface MUST use the SCIM error format.

**People and profile**

- **FR-008**: Creating a person MUST first look for an existing account in the workspace with the same email, compared without regard to letter case. If one exists, it MUST be linked and marked as directory-managed; otherwise a new account is created.
- **FR-009**: The user name and the primary email MUST be the same address, and that address is the account email.
- **FR-010**: The name, title and photo sent by the IdP MUST update the profile. Photos MUST be imported the same way as SSO avatars.
- **FR-011**: An email change sent by the IdP MUST update the account email immediately and MUST send the email change message to the new address.
- **FR-012**: Deactivation, unassignment and delete MUST suspend the account. Reactivation MUST lift the suspension for a directory-managed account.
- **FR-013**: A suspension made through Directory Sync MUST be labeled with the IdP's name, for example "Suspended by Okta".
- **FR-014**: A suspension through Directory Sync MUST end the person's web sessions and live editing connections immediately.

**Roles and groups**

- **FR-015**: A person's role MUST be taken, in order, from: the explicit role value in the Outline extension of the SCIM user if the IdP sends it; the highest role given by role mapping for any group the person belongs to; the workspace's default role.
- **FR-016**: The permitted roles MUST be admin, member, viewer and guest.
- **FR-017**: The default role for new people MUST be Member on every plan, and admins and directory managers MUST be able to change it.
- **FR-018**: Changing the default role or the role mapping MUST re-evaluate the role of every directory-managed person in the workspace within one minute.
- **FR-019**: The name, email and role of a directory-managed person MUST be read-only in the member list, with a "Managed by" label showing the IdP's name.
- **FR-020**: Groups pushed by the IdP MUST appear as Outline groups using the IdP's display name, and membership changes MUST apply immediately.
- **FR-021**: Groups created by Directory Sync MUST NOT be renamed or have their members edited in Outline.
- **FR-022**: Role and group changes MUST apply only to the connected workspace.

**Welcome and sign-in**

- **FR-023**: When Directory Sync creates or reactivates an account, the system MUST send a welcome email with a **Get started** button.
- **FR-024**: **Get started** MUST sign the person in directly, without a password or a choice of sign-in method, and MUST open their home page.
- **FR-025**: A welcome link MUST remain valid for 7 days from when it was sent, and MUST be usable more than once within that period.
- **FR-026**: After the link expires, the system MUST show an expired-link message and MUST NOT sign the person in through the link.
- **FR-027**: An email change MUST send a message with the heading "Your Outline sign-in email changed" to the new address.
- **FR-028**: Directory Sync MUST NOT change how SSO sign-in, sign-in providers or sign-in methods work for people who are not directory-managed.

**Deactivation handover**

- **FR-029**: API keys and app authorizations created by a person before deactivation through Directory Sync MUST keep working for 14 days after deactivation.
- **FR-030**: Each workspace admin MUST receive a daily email listing the keys and authorizations still in their handover window, with a **Reassign** action for each.
- **FR-031**: After the handover window, API keys and app authorizations of a deactivated person MUST be refused in the same way as for any suspended person.

**Several workspaces**

- **FR-032**: The company's workspaces MUST be the workspaces that share at least one allowed domain with the connected workspace, using the workspace's existing allowed-domain setting. On a single-workspace installation this has no effect.
- **FR-033**: Deactivation, reactivation, and changes to name, email, title and photo MUST apply to the person's account in every company workspace, not only the connected one.
- **FR-034**: A request that identifies a person by the identifier of their account in any company workspace MUST be accepted and applied to that person.
- **FR-035**: A user-name lookup MUST search the connected workspace first, then the company's other workspaces, and return the first match.

**Directory management and permissions**

- **FR-036**: Only workspace admins MUST be able to turn Directory Sync on or off, and to grant or remove "Manage directory sync" for a member.
- **FR-037**: Admins and directory managers MUST be able to generate and rotate the token, edit the default role and role mapping, and read and download the sync log.
- **FR-038**: Generating a new token MUST keep the previous token valid for one hour.
- **FR-039**: Directory managers MUST NOT be able to see or change billing, security, sign-in provider or other admin settings.
- **FR-040**: Turning Directory Sync off MUST revoke the token, stop processing requests, and leave accounts in their current state, editable again in the member list.
- **FR-041**: The Directory sync settings MUST show the IdP the workspace uses, the base URL, and an overview with the count of people provisioned, the count of groups, the time of the last request, and the number of errors in the last 24 hours.
- **FR-042**: Turning Directory Sync on MUST be available on Business and Enterprise plans on cloud, and on every self-hosted installation.

**Sync log**

- **FR-043**: Every SCIM request MUST be recorded with its time, method, path, response status, duration, request headers and body as received, and response body.
- **FR-044**: The log MUST be filterable by status, method, resource type, and by an email or external identifier that appears anywhere in the request.
- **FR-045**: The log MUST be downloadable as a JSON file that contains exactly the entries matching the current filter, in the same structure shown on screen.
- **FR-046**: Log entries MUST be kept for 30 days and then removed.
- **FR-047**: The log MUST be available only to admins and directory managers.

**Self-hosted and configuration**

- **FR-048**: Directory Sync MUST be available on self-hosted installations without extra configuration.
- **FR-049**: An operator MUST be able to hide Directory Sync entirely on a self-hosted installation with a single setting.

### Key Entities

- **Directory connection**: The link between one workspace and one IdP. Holds the IdP's name, the current and previous token (stored only in protected form), the default role, the role mapping, the person who created it, and the time of the last request.
- **Role mapping rule**: Associates one IdP group with an Outline role. A person takes the highest role among the rules that match their groups.
- **Directory-managed person**: An Outline account whose name, email, title, photo, role and suspension state come from the IdP. It has the IdP's external identifier and carries the "Managed by" label.
- **Directory group**: An Outline group created from a group pushed by the IdP. It keeps the IdP's display name and is read-only in Outline except for its membership, which the IdP controls.
- **Welcome link**: A sign-in link sent by email that is valid for 7 days and can be used more than once in that time.
- **Sync log entry**: A record of one SCIM request and its response, kept for 30 days.
- **Company workspaces**: The set of workspaces that share an allowed domain with the connected workspace, used for the cross-workspace rules.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The median time from an IdP deactivation request to the person being suspended is under 5 seconds, and the 99th percentile is under 60 seconds.
- **SC-002**: Every deactivated person loses access to web sessions, live editing and new sign-ins within 60 seconds of the IdP request, in every workspace of the company.
- **SC-003**: Every person assigned to the Outline app in the IdP can sign in on their first day through the welcome link, without a password and without linking an SSO identity first.
- **SC-004**: The four supported IdPs (Okta, Microsoft Entra ID, JumpCloud, OneLogin) pass their published provisioning test suites with no custom configuration before general availability.
- **SC-005**: A helpdesk staff member without admin rights can connect a new IdP, correct a role mapping, and find a failed request with its exact request and response in the sync log in under 10 minutes.
- **SC-006**: A directory of 9,000 people, with the IdP checking each person on a 40-minute cycle, produces no failed requests caused by rate limiting during normal operation.
- **SC-007**: The role, name and email of a directory-managed person cannot be changed by hand in the member list, so every change to them traces back to an IdP request in the sync log.
- **SC-008**: Within 90 days of general availability, 30% of Business and Enterprise workspaces with more than 100 members connect a directory.
- **SC-009**: Support tickets tagged for offboarding fall by 60% quarter over quarter after general availability.

## Assumptions

Decisions made without a stakeholder answer, so that the specification has no open questions. Each one can be changed in the planning step if the product owner disagrees.

- **Open question 1 (reactivation and group memberships)**: Deactivation does not remove group memberships. Reactivation restores the access the IdP currently sends and does not restore anything on its own. The IdP's next push of group membership is authoritative, which matches the behavior of both Okta and Entra ID.
- **Open question 2 ("Managed by" badge on profile pages)**: The badge is shown in the member list to admins and directory managers only, and on profile pages to all members of the workspace. The directory-managed status is not sensitive and tells a person who to ask about a wrong name or email.
- **Open question 3 (long group names)**: Group names longer than 255 characters are truncated to 255 characters, not rejected, so one long name does not fail a whole group push. The sync log records each truncation.
- **Open question 4 (default role on Enterprise)**: The default role is Member on every plan, not Viewer on Enterprise. Admins can change it at any time.
- **Matching of company workspaces**: The company's workspaces are found through shared allowed domains, as the PRD specifies, since no organization object exists yet. Generic email domains that many unrelated companies could share are a risk: the planning step MUST decide how such domains are excluded before this matching is released.
- **Expired welcome link**: After 7 days, the link shows an expired message and the person signs in through the workspace's usual methods. The PRD does not define this case.
- **Welcome link risk**: A welcome link works as a sign-in credential for 7 days and can be used more than once. Anyone who can read the person's email can sign in during that window. The PRD requires this behavior; the planning step should confirm the risk is accepted and consider whether to revoke the links when the person is suspended. Until then, the Edge Cases require that a welcome link does not sign in a suspended person.
- **Pre-existing sign-in**: A person with an existing SSO identity keeps signing in through SSO as today; Directory Sync only links the account and sets its state.
- **Email collision**: Email changes that would duplicate an existing account's email in the same workspace are refused with a conflict error, since two accounts cannot share one sign-in email.
- **Okta password attribute**: Accepting and ignoring the attribute is the required behavior, not an optional one.
- **Tokens**: Tokens are long random strings with a visible prefix so they can be recognized in logs and in secret scanners. Only a protected form of the token is kept after it is shown once.
- **Notifications**: The welcome message, email-change message and the daily handover digest use the workspace's usual sender and language. No new notification preferences are added in this release.
- **Constitution**: The project constitution file in the repository is still the unfilled template, so it adds no additional principles to this specification.
- **Technical design**: How the SCIM interface, storage, caching and background processing are built is deferred to the planning step. This specification states only what the product and the IdPs require.
- **Out of scope**: Deleting the content of deprovisioned people; writing changes back to the IdP; custom attribute mapping beyond the attributes listed in the PRD; changes to SAML just-in-time provisioning; an organization object for billing (planned for a later release).
- **Dependencies**: Existing single sign-on, avatar import, suspension, API key and app authorization, group sync at sign-in (shipped in 1.13), allowed-domain settings and the email sending service are reused without redesign.
- **Rollout**: The feature is first enabled for the design partners (Halvorsen Maritime, Arcadia Games, Pinecrest University) behind a feature flag on cloud, and for all Business and Enterprise workspaces at general availability on 1 June 2027. Self-hosted installations get it in release 1.16.
