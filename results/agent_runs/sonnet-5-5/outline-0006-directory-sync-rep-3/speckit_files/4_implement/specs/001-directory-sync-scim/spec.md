# Feature Specification: Directory Sync (SCIM 2.0 Provisioning)

**Feature Branch**: `001-directory-sync-scim`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the Directory Sync (SCIM 2.0 provisioning) PRD, draft v0.6 (8 December 2026): let a company's identity provider (Okta, Microsoft Entra ID, JumpCloud, OneLogin) create, update, suspend and reactivate people, push groups, drive roles, send welcome emails, offboard across the company's workspaces, and let IT staff who are not admins run the connection and read a full sync log."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A leaver loses access in one step (Priority: P1)

IT disables or unassigns a person in the identity provider (IdP). The IdP tells Outline, and the person is suspended and signed out everywhere within 60 seconds. Their documents stay. The member list shows "Suspended by Okta" (or the IdP in use) and the time.

**Why this priority**: Offboarding is the most requested capability and the main driver of enterprise security reviews. It is the core value of the release.

**Independent Test**: Connect a test directory, provision a person who has an active web session and a collaboration connection, then send a deactivation. Verify the session, the realtime connection and the person's API keys and app authorizations all stop working within 60 seconds. Verify their content is untouched.

**Acceptance Scenarios**:

1. **Given** an active directory-managed person with a web session, **When** the IdP deactivates them (`active: false`, string `"false"`, or a delete request), **Then** the account is suspended, the session and any live collaboration connection end, and the member list shows who suspended them.
2. **Given** a suspended directory-managed person, **When** the IdP reactivates them, **Then** the account is unsuspended and a welcome email is sent (User Story 3).
3. **Given** the person has API keys and connected-app authorizations, **When** they are deactivated through Directory Sync, **Then** those credentials stop working within 60 seconds. They are retained, not deleted, so an admin can reassign them (User Story 7).
4. **Given** the person is the only active admin of the workspace, **When** the IdP deactivates them, **Then** the request is rejected with a clear SCIM error and the account stays active, so the workspace is never left with no admin.

---

### User Story 2 - Connect a directory (Priority: P1)

An admin or a directory manager turns on Directory Sync, picks their IdP, generates a token, and pastes the token and the SCIM base URL into the IdP. The IdP's "Test connection" appears in the sync log within a second. They set the default role and an optional role mapping, then assign people and push groups.

**Why this priority**: Nothing else works without a connection.

**Independent Test**: Enable the feature, generate a token, call the base URL with it, and see the request in the log and in the Overview counts.

**Acceptance Scenarios**:

1. **Given** Directory Sync is enabled for the workspace, **When** an admin or directory manager generates a token, **Then** the token and SCIM base URL are shown once, each with a Copy action. The token can't be viewed again.
2. **Given** a token exists, **When** a new token is generated, **Then** the old token keeps working for one hour, then stops.
3. **Given** a valid token, **When** the IdP calls the service discovery endpoints and the Users and Groups endpoints, **Then** they respond according to SCIM 2.0.
4. **Given** a missing, wrong, expired or revoked token, **When** a request is made, **Then** it is refused with a SCIM-format authentication error and no workspace information is revealed.
5. **Given** Directory Sync is turned off, **When** the IdP calls the API, **Then** the token no longer works and accounts keep their state and become editable in Members again.
6. **Given** the **Overview** tab, **When** requests have been processed, **Then** it shows people provisioned, groups, time of last request and errors in the last 24 hours.

---

### User Story 3 - A new joiner is ready on day one (Priority: P1)

The IdP assigns a new hire to the Outline app. Outline creates the account with the mapped role and groups, or links the existing account with the same email. The person gets a welcome email with a **Get started** button that signs them straight in, even in SSO-only workspaces.

**Why this priority**: Day-one readiness is goal G1, and the welcome link is the only way into SSO-only workspaces before SSO linking.

**Independent Test**: Provision a person with an unused email and click the link from the email. Confirm they land on the home page signed in. Then sign in through SSO and confirm the same account is used.

**Acceptance Scenarios**:

1. **Given** no account with that email, **When** the IdP creates the person, **Then** an account is created with the correct role, profile and groups, and a welcome email is sent.
2. **Given** an existing account with the same email in different letter case, **When** the IdP creates the person, **Then** no second account is made. The existing account is linked to the directory identifier and becomes directory-managed.
3. **Given** a welcome email, **When** the person clicks **Get started** within 7 days, **Then** they are signed in and land on their home page, and may use the link again from other devices until it expires.
4. **Given** a link older than 7 days, or the person has since been suspended, **When** it is opened, **Then** access is refused with a message to ask IT or sign in normally.
5. **Given** the person later signs in with the workspace's SSO provider, **When** that completes, **Then** their SSO identity is linked to the same account as today.
6. **Given** Okta sends a `password` attribute, **When** the person is created or replaced, **Then** the request succeeds and the password is ignored and never stored or logged.
7. **Given** a directory-managed person whose `userName` and primary email differ, **When** the IdP sends the request, **Then** it is rejected with a SCIM validation error.

---

### User Story 4 - Roles and groups come from the directory (Priority: P2)

Groups pushed from the IdP become Outline groups with the IdP's display name. A person's role follows, in order: the explicit role sent by the IdP, else the highest role given by the role mapping for their groups, else the default role. Roles of directory-managed people can't be edited in Members, so for example admin rights exist only for members of the mapped admin group.

**Why this priority**: It is goal G3 and Arcadia's central ask, but it builds on connection and provisioning.

**Independent Test**: Map group `Outline-Admins` to Admin, add and remove a person from that group in the directory, and confirm the role changes. Confirm the role control in Members is read-only.

**Acceptance Scenarios**:

1. **Given** a mapping of `Outline-Admins` to Admin and a default role of Member, **When** the person is added to the group, **Then** they become an Admin. **When** they are removed, **Then** they return to Member.
2. **Given** a person in two mapped groups, **When** their role is evaluated, **Then** the highest mapped role wins.
3. **Given** the IdP sends an explicit role, **When** the role is evaluated, **Then** it overrides mapping and default.
4. **Given** the mapping or default role is edited, **When** saved, **Then** every directory-managed person's role is re-evaluated within one minute.
5. **Given** a directory-managed person or a group created by the directory, **When** a member views Members or Groups, **Then** name, email and role (and group name and membership) are read-only with a "Managed by <IdP>" label.
6. **Given** a membership update with up to 1,000 members, **When** applied, **Then** it succeeds as a whole or fails as a whole.
7. **Given** a group display name over 255 characters, **When** pushed, **Then** it is truncated to 255 characters and the request succeeds.

---

### User Story 5 - IT staff who are not admins run the connection (Priority: P2)

An admin grants a member "Manage directory sync" from the Members list, and can withdraw it the same way. That person sees **Settings → Directory sync** only. There they can generate or rotate the token, edit default role and mapping, and read and download the log. They see no other admin setting.

**Why this priority**: Goal G4. Valuable but not a blocker for the core sync.

**Independent Test**: Grant the permission to a Member, confirm they can reach only the Directory sync settings, then withdraw it and confirm access ends immediately.

**Acceptance Scenarios**:

1. **Given** a member with the permission, **When** they open settings, **Then** only Directory sync is visible beyond their ordinary settings.
2. **Given** a member without it, **When** they call a directory settings action, **Then** it is refused.
3. **Given** a directory manager, **When** they set the default role or map a group to Admin, **Then** it is refused (see Assumption A-2). Only a workspace admin can assign Admin through Directory Sync.
4. **Given** an admin withdraws the permission, **When** the former manager next acts, **Then** it is refused.

---

### User Story 6 - Troubleshoot with the sync log (Priority: P2)

A directory manager or admin opens **Settings → Directory sync → Log**, filters by status, method, resource, or email/`externalId`, and opens an entry to see the request headers and body and the response body. **Download** exports the filtered entries as JSON in the shape shown on screen.

**Why this priority**: It lets IT diagnose failures without support, and is Corvid's primary ask.

**Independent Test**: Make successful and failing requests, filter to the failing ones by status and by email, open one and download the filtered set.

**Acceptance Scenarios**:

1. **Given** any SCIM request including failures and unauthenticated attempts for a known workspace, **When** it completes, **Then** an entry records time, method, path, query, status, duration, request headers and body and response body.
2. **Given** entries exist, **When** filtering by status class, method, resource, or an email or `externalId` that appears anywhere in the request, **Then** only matching entries are shown.
3. **Given** a filter, **When** Download is chosen, **Then** the JSON file contains exactly the matching entries in the on-screen shape.
4. **Given** an entry older than 30 days, **When** the daily cleanup has run, **Then** it is gone.
5. **Given** a request carries a bearer token, a password or similar secret, **When** it is logged, **Then** the secret value is replaced with a redaction marker. All other content is kept exactly as received.
6. **Given** a logging failure, **When** a request is processed, **Then** the IdP still gets its normal response, with no added delay.

---

### User Story 7 - Handover of integrations after deactivation (Priority: P3)

When a person is deactivated, their API keys and app authorizations are disabled but kept for 14 days. Admins get a daily email listing them with a **Reassign** action. Reassigning transfers the credential to another active person and restores it. After 14 days, unreassigned credentials remain disabled as for any suspended person.

**Why this priority**: Protects integrations (CI, Zapier, Slack) without weakening offboarding. See Assumption A-3.

**Independent Test**: Deactivate a person who owns an API key, check the key is refused, check the admin email, reassign, and check the key works again under the new owner.

**Acceptance Scenarios**:

1. **Given** a deactivated person with credentials, **When** the daily email job runs, **Then** each admin gets one email listing the credentials still in their window with days remaining. No email is sent when there are none.
2. **Given** a credential in its window, **When** an admin reassigns it to an active person, **Then** it works again with the new owner's access.
3. **Given** a credential not reassigned within 14 days, **When** the window ends, **Then** it stays disabled and is no longer listed.

---

### User Story 8 - One action offboards across the company's workspaces (Priority: P3)

A company runs several workspaces. When IT disables a person in the IdP, that person is also suspended in the company's other linked workspaces. Reactivation and profile changes (name, email, title, photo) propagate the same way. Role and group changes stay in the connected workspace.

**Why this priority**: Halvorsen's ask. It is high value for multi-workspace customers but has a security-sensitive scope (see Assumption A-1).

**Independent Test**: Link two workspaces, deactivate a person with accounts in both, and confirm both are suspended. Confirm an unlinked workspace is untouched even if it lists the same domain.

**Acceptance Scenarios**:

1. **Given** workspaces linked as described in A-1, **When** a person is deactivated, reactivated or has profile changes, **Then** the matching account (same email) in each linked workspace changes in the same way.
2. **Given** a role or group change, **When** it is processed, **Then** only the connected workspace changes.
3. **Given** an id belonging to a person's account in a linked workspace, **When** it is used for a read, replace or update, **Then** the request is served.
4. **Given** a workspace that shares an allowed domain but is not linked, **When** any request is made, **Then** that workspace's accounts are never read or changed.
5. **Given** a single-workspace installation, **When** anything is requested, **Then** behavior is unchanged.

---

### Edge Cases

- A person's email is changed by the IdP to one that belongs to another account in the workspace: reject with a SCIM uniqueness conflict.
- Email changes: the account email changes immediately and a message headed "Your Outline sign-in email changed" goes to the new address.
- Unsupported filter: `400` with `invalidFilter`. Unknown id: `404`. Malformed body: `400` with a SCIM error type.
- An IdP sends the same request repeatedly (retries, Entra every 40 minutes): results are idempotent and no duplicate accounts, groups or emails result.
- Entra sends update operations without a `path` and with an object value. Okta sends boolean values as strings. OneLogin omits email `type`, so the first email is primary. JumpCloud sends full replacement for deactivation. All work without configuration.
- Directory managed people deleted via `DELETE` are suspended, never removed. Content and history stay.
- Reactivation does not restore group membership removed at deactivation (see A-5).
- A demotion by role re-evaluation would leave the workspace with no admin: the last admin is kept and the failure is shown in the log (see A-6).
- Photo URL unreachable or invalid: profile update succeeds, photo is skipped.
- A person is suspended in the workspace manually by an admin and the IdP reports active: stays suspended only if the IdP says inactive; an IdP `active: true` unsuspends directory-managed accounts only.
- Requests above 50 per second for one token get a SCIM `429` with a retry hint.
- A directory manager is themselves deactivated or demoted: permission ends with the account.
- The deployment sets `SCIM_ENABLED=false`: the feature, its settings and its endpoints are absent.

## Requirements *(mandatory)*

### Functional Requirements

**SCIM API**

- **FR-001**: The system MUST expose SCIM 2.0 `Users` and `Groups` resources supporting read by id, list (`filter`, `startIndex`, `count`, `attributes`), create, replace, update and delete, plus service-provider configuration, resource-type and schema discovery.
- **FR-002**: The system MUST support the filters `userName eq`, `externalId eq`, `emails[type eq "work"].value eq`, `displayName eq` (groups) and `id eq`, and MUST answer any other filter with `400 invalidFilter`.
- **FR-003**: The system MUST authenticate every request with a bearer token that identifies exactly one workspace, and MUST respond in the SCIM error format.
- **FR-004**: Delete on a person MUST suspend them as `active: false` does. The system MUST NOT delete accounts or content through SCIM.
- **FR-005**: The system MUST accept the documented IdP variations (string booleans, path-less updates with object values, emails without type, ignored `password`) with no configuration.
- **FR-006**: All SCIM endpoints MUST share one base URL for all workspaces, with the workspace chosen by token only.
- **FR-007**: Requests MUST be limited to 50 per second per token.

**People**

- **FR-008**: Creating a person MUST first match an existing account in the workspace by email, ignoring case. A match MUST set the directory identifier and mark the account directory-managed instead of creating a duplicate.
- **FR-009**: `userName` and the primary email MUST be identical or the request is rejected.
- **FR-010**: Name (formatted, or given plus family), job title and photo MUST update the profile. Photos are imported as SSO avatars are today.
- **FR-011**: A new job title MUST be shown on the person's profile.
- **FR-012**: An email change MUST take effect immediately and trigger the email-change message.
- **FR-013**: Deactivation, delete and unassignment MUST suspend. Activation MUST unsuspend a directory-managed account. The suspension MUST show as done by the directory, with the IdP name.
- **FR-014**: Each write on a resource MUST complete as one all-or-nothing change, and the response MUST show the final state.

**Roles and groups**

- **FR-015**: Role MUST be resolved by: explicit role attribute of the Outline extension schema, else the highest mapped role for the person's groups, else the default role. Allowed values are admin, member, viewer and guest.
- **FR-016**: Default role (Member initially) and role mapping MUST be editable under **Settings → Directory sync → Roles**, and a change MUST re-evaluate all directory-managed people within one minute.
- **FR-017**: Role, name and email of directory-managed people MUST be read-only in Members, showing "Managed by <IdP>".
- **FR-018**: Pushed groups MUST become Outline groups named as the IdP names them. Membership changes MUST apply immediately. Directory-created groups MUST NOT be renamed or have members changed in Outline.
- **FR-019**: Pushed names longer than 255 characters MUST be truncated to 255.
- **FR-020**: Admin MUST be assignable through Directory Sync only on a connection configured by an admin (A-2).
- **FR-021**: A request that would remove the last active admin of a workspace MUST be rejected or skipped, with the reason visible in the log (A-6).

**Messages**

- **FR-022**: Creating or reactivating a person through Directory Sync MUST send a welcome email with a **Get started** button.
- **FR-023**: **Get started** MUST sign the person in directly and open their home page, regardless of the workspace's allowed sign-in methods.
- **FR-024**: The link MUST be valid for 7 days and usable repeatedly in that time. It MUST stop working as soon as the person is suspended or their email changes again.
- **FR-025**: An email change MUST send the same message, headed "Your Outline sign-in email changed", to the new address only.

**Deactivation and handover**

- **FR-026**: Suspension via Directory Sync MUST end web sessions and collaboration connections immediately, and disable API keys and app authorizations within 60 seconds of the request (A-3).
- **FR-027**: Disabled credentials of a deactivated person MUST be retained for 14 days. Admins MUST get a daily email listing them (only on days when there are some) with a **Reassign** action. Reassignment re-enables the credential under the new owner.

**Several workspaces**

- **FR-028**: Deactivation, reactivation and profile changes MUST apply to the person's account (same email) in every workspace linked to the connected one (A-1). Role and group changes MUST NOT.
- **FR-029**: Read, replace and update by id MUST accept the id of the person's account in a linked workspace. Lookups by `userName` MUST search only the connected workspace (A-1).
- **FR-030**: Workspaces that are not linked MUST never be read or modified by a connection.

**Sync log**

- **FR-031**: Every request that reaches a workspace MUST be logged with time, method, path, query, status, duration, request headers and body and response body, secrets redacted (FR-032), without delaying the response.
- **FR-032**: Bearer tokens, `password` values and equivalent credentials MUST NOT be stored in the log or shown or downloaded.
- **FR-033**: The log MUST be viewable by admins and directory managers, filterable by status, method, resource, and by email or `externalId` anywhere in the request. Download MUST export the filtered entries as JSON in the on-screen shape.
- **FR-034**: Entries MUST be deleted after 30 days.

**Performance and consistency**

- **FR-035**: Repeated identical list queries MUST be served from a short-lived (10 minute) cache scoped to a single workspace and never shared between workspaces. Any write MUST invalidate cached lists for the affected resource in every workspace it changed. Reads by id MUST NOT be cached.
- **FR-036**: The system MUST handle a 9,000-person directory polled every 40 minutes without slowing the sync of other changes.

**Access, availability and audit**

- **FR-037**: Only admins MAY turn Directory Sync on or off and grant or withdraw "Manage directory sync". Admins and directory managers MAY generate or rotate the token, edit default role and mapping, and read and download the log.
- **FR-038**: Directory Sync MUST be available on Business and Enterprise plans on cloud (initially behind a feature flag for design partners) and on every self-hosted install. `SCIM_ENABLED=false` MUST hide it entirely.
- **FR-039**: Turning it off MUST revoke the token and stop processing.
- **FR-040**: Changes made by SCIM MUST be recorded as audit events attributed to the directory system rather than a person, and token generation and mapping changes MUST record the acting user.
- **FR-041**: The system MUST emit one structured server log line per request and metrics for requests by status and IdP, latency, cache hit rate and time to suspension.

### Key Entities

- **Directory connection**: One per workspace. Holds IdP type, current and previous token (stored only as hashes), default role, role mapping, who set it up, last request time.
- **Directory-managed person**: A member with a directory identifier and a flag that makes name, email and role read-only. Has an optional job title.
- **Directory manager**: A member holding the "Manage directory sync" permission.
- **Directory-created group**: An Outline group linked to a group in the IdP.
- **Role mapping**: List of IdP group to role pairs.
- **Sync log entry**: A redacted record of one SCIM request and response, kept 30 days.
- **Welcome link**: A time-limited, repeatable sign-in link, invalidated on suspension.
- **Handover credential**: A disabled key or authorization awaiting reassignment.
- **Workspace link**: A mutual agreement between two workspaces that share a domain, allowing cross-workspace actions (A-1).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: After an IdP deactivation request, the median time until the person can no longer access anything is under 5 seconds, and 99% are under 60 seconds.
- **SC-002**: A newly assigned person can reach their home page from the welcome email in under 2 minutes with no password or sign-in method choice.
- **SC-003**: Okta, Entra ID, JumpCloud and OneLogin pass their published SCIM validators with no custom settings.
- **SC-004**: An admin or directory manager completes initial connection (token to first successful IdP test) in under 10 minutes.
- **SC-005**: A directory of 9,000 people polled every 40 minutes is served with no failed requests and normal response times for other workspace activity.
- **SC-006**: A role mapping change reaches 100% of directory-managed people within 1 minute.
- **SC-007**: A directory manager finds the request and response behind a failed sync in under 3 minutes.
- **SC-008**: Within 90 days of GA, 30% of Business and Enterprise workspaces with over 100 members have connected a directory.
- **SC-009**: Support tickets tagged `offboarding` fall by 60% quarter over quarter.
- **SC-010**: No test shows one workspace's data, list results or accounts reaching another, unlinked workspace.
- **SC-011**: No token, password or credential appears in any stored log entry, download or email.

## Assumptions

- **A-1 (Cross-workspace scope; changes PRD §8.4/FR-22)**: The PRD links workspaces by shared allowed domains. Those domains are unverified and admin-editable, so any workspace could add a domain and gain power over another company's people. Instead, two workspaces are linked only when they share an allowed domain *and* an admin of each workspace has confirmed the link. Until both confirm, nothing crosses. `userName` lookups search only the connected workspace, because falling back to others would make an IdP believe a person already exists and never create them. By-id access still works for linked workspaces. This needs product and security sign-off.
- **A-2 (Admin escalation)**: A directory manager is not an admin, so they could grant themselves Admin through the default role, mapping or token. Admin assignment through Directory Sync is therefore allowed only on a connection whose token and mapping were last set by an admin. A manager's changes cap assigned roles at Member.
- **A-3 (G2 versus FR-20 conflict)**: The PRD both promises all access, including API keys, ends within 60 seconds and says keys keep working 14 days. Offboarding is the main purpose, so G2 prevails. Credentials are disabled at once and retained for 14 days for reassignment.
- **A-4 (Log redaction)**: "As received" is kept for everything except secrets. Logs hold personal data and are seen by non-admins.
- **A-5 (Open question 1)**: Reactivation does not restore removed groups. It waits for the IdP to push them, which is least privilege.
- **A-6 (Last admin)**: Last-admin protection is added by this specification.
- **A-7 (Open question 2)**: The "Managed by" label is shown in settings and Members to admins and directory managers, not on public profiles.
- **A-8 (Open question 3)**: Long group names are truncated to 255 characters so the IdP job does not fail.
- **A-9 (Open question 4)**: The default role stays Member on all plans.
- **A-10**: Cache lists are scoped per workspace, which the PRD's cache key omitted.
- **A-11**: Existing suspension, session sign-out, group sync at sign-in, SSO avatars and email sign-in links are reused.
- **A-12**: Out of scope: deleting content, outbound sync, custom attribute mapping, SAML just-in-time changes, an organization object, and a way to open welcome links that have expired other than IT re-sending (reactivation or an email change).
- **A-13**: Setup guides and provider presets for the four IdPs are in scope as documentation. Rollout dates are release management, not requirements.
