# Feature Specification: Directory Sync (SCIM 2.0 Provisioning)

**Feature Branch**: `001-directory-sync-scim`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Directory Sync (SCIM 2.0 provisioning) PRD v0.6 — let a company's identity provider (Okta, Microsoft Entra ID, JumpCloud, OneLogin) create, update, suspend and reactivate people and push groups into Outline through the standard SCIM 2.0 protocol, with IdP-driven roles, a delegated 'directory manager' permission, a welcome email that signs new people in, and a searchable sync log."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Leavers lose access in one step (Priority: P1)

When IT disables or unassigns a person in the identity provider, that person immediately loses all access to the workspace: web sessions, the real-time collaboration connection, API keys and connected-app authorizations. Their content stays.

**Why this priority**: The top enterprise security-review question ("how do you deprovision?") and the main driver of the feature (a contractor kept reading runbooks for six weeks). It is the smallest slice that delivers value on its own.

**Independent Test**: Connect a directory, provision a person who has an active session, an API key and an authorized connected app, then send a deactivation. Verify every credential stops working and the person's documents remain.

**Acceptance Scenarios**:

1. **Given** an active directory-managed person with open sessions, **When** the IdP sends `active: false` (as a boolean or as a string such as "False"), **Then** the account is suspended, labelled "Suspended by <IdP>", all sessions and live collaboration connections end, and their API keys and connected-app authorizations stop working, all within 60 seconds of the request (median under 5 seconds).
2. **Given** an active directory-managed person, **When** the IdP sends a delete request for them, **Then** the person is suspended exactly as for deactivation and no account or content is deleted.
3. **Given** a suspended directory-managed person, **When** the IdP sends `active: true`, **Then** the account is reactivated and a welcome email is sent.
4. **Given** the only remaining active admin, **When** the IdP tries to suspend them or lower their role, **Then** the request is refused with a clear error and the account is unchanged, so the workspace cannot be locked out.
5. **Given** a person was suspended through directory sync, **When** workspace admins are notified, **Then** the notification lists the API keys and connected-app authorizations that were revoked so integrations can be replaced.

---

### User Story 2 - Joiners are ready on day one (Priority: P1)

When the IdP assigns a person to the Outline app, they get an account with the correct role, profile and groups, receive a welcome email, and can get in with one click even before their single sign-on identity has been linked.

**Why this priority**: Core provisioning value (G1) and the prerequisite for every other story.

**Independent Test**: Send a create request for a new person and for a person who already has an account; check account state, the welcome email, and that the **Get started** link signs the person in.

**Acceptance Scenarios**:

1. **Given** a workspace with a directory connection, **When** the IdP creates a person that has no account, **Then** an account is created with the mapped role (or default role), the IdP's external identifier, name, title and photo, and the person is returned in the final state in the same response.
2. **Given** an existing account with the same email (compared case-insensitively), **When** the IdP creates that person, **Then** the existing account is linked (not duplicated) and marked directory-managed; no welcome email is sent for an already-active account.
3. **Given** a newly created or reactivated person, **When** the welcome email's **Get started** button is opened, **Then** the person is signed in and lands on their home page with no password prompt and no sign-in-method choice, including in workspaces where only SSO sign-in is enabled.
4. **Given** a welcome link, **When** it is opened again on another device within 7 days, **Then** it signs the person in again; **When** it is opened after 7 days, **Then** it is rejected with guidance to use the normal sign-in page.
5. **Given** a welcome link was issued, **When** the person is suspended, their email is changed, or they have completed their first sign-in through the workspace's SSO provider, **Then** the link no longer works.
6. **Given** the person later signs in through the workspace's SSO provider for the first time, **Then** their SSO identity is linked to the account as it is today.
7. **Given** the IdP sends a password attribute (as Okta does with "Sync password" on), **When** the person is created or updated, **Then** the request succeeds and the password is ignored and never stored.

---

### User Story 3 - Connect a directory and delegate its management (Priority: P1)

A workspace admin turns on Directory sync and optionally allows specific non-admin members (for example the IT helpdesk lead) to manage it. Admins and directory managers generate and rotate the access token, copy the SCIM base URL, pick the IdP, and set the default role and role mapping, without directory managers gaining any other admin power.

**Why this priority**: Nothing else works until a connection exists, and delegation is a design-partner requirement (G4).

**Independent Test**: As an admin, enable the feature, grant a member the directory-manager permission, then as that member generate a token and run a connection test; verify the member cannot open any other admin setting.

**Acceptance Scenarios**:

1. **Given** a workspace on an eligible plan (or any self-hosted install where the feature is not disabled), **When** an admin turns on Directory sync, **Then** a **Directory sync** settings area becomes available.
2. **Given** the settings area, **When** an admin or directory manager picks an IdP and generates a token, **Then** the token is shown once next to the SCIM base URL with a **Copy** control for each, and is never retrievable afterwards.
3. **Given** a token was generated, **When** the IdP's connection test runs, **Then** the request appears in the sync log within one second.
4. **Given** a new token is generated while an older one exists, **Then** the older token keeps working for exactly one hour and then stops.
5. **Given** a directory manager who is a Member, **When** they use the product, **Then** they can open Directory sync (token, roles, log, overview) and cannot open billing, security, sign-in provider or other admin settings, and their own role is unchanged.
6. **Given** an admin removes the directory-manager permission from a member, **Then** that member immediately loses access to Directory sync.
7. **Given** a directory manager (non-admin), **When** they try to map a group to, or set the default role to, Admin, or to change who is a directory manager or turn Directory sync on or off, **Then** this is refused; only admins can do these.
8. **Given** Directory sync is turned off, **Then** the token stops working immediately, SCIM requests are rejected, accounts keep their current state, and previously managed fields become editable in the Members settings again.
9. **Given** the **Overview** tab, **Then** it shows the count of provisioned people, count of groups, time of last request and number of errors in the last 24 hours.

---

### User Story 4 - Roles and groups come from the directory (Priority: P2)

IdP groups pushed to Outline become Outline groups. A person's role is derived from an explicit role value sent by the IdP, otherwise from group-to-role mapping, otherwise from the default role. Roles of directory-managed people cannot be edited by hand.

**Why this priority**: Answers the second security-review question ("can roles be driven by our IdP?"); depends on provisioning (P1).

**Independent Test**: Map `Outline-Admins` to Admin, push the group with one member, and verify the member is an Admin, a non-member is not, and the Members screen refuses manual role changes.

**Acceptance Scenarios**:

1. **Given** an explicit role value in the person's data, **Then** it wins over mapping and default. Allowed values: admin, member, viewer, guest; any other value is rejected with a SCIM error.
2. **Given** a person belongs to several mapped groups, **Then** they receive the highest-privilege role among them (admin > member > viewer > guest); with no mapped group they receive the default role.
3. **Given** a change to the role mapping or default role, **Then** every directory-managed person's role is re-evaluated within one minute.
4. **Given** a directory-managed person, **When** anyone opens the Members settings, **Then** name, email and role are read-only with a "Managed by <IdP>" badge; the same fields cannot be changed through other product surfaces.
5. **Given** a group pushed by the directory, **Then** it appears with the IdP's display name, membership changes apply immediately, and it cannot be renamed or have members added or removed inside Outline.
6. **Given** a large membership change (up to 1,000 members in one request), **Then** it is applied completely or not at all and the response reflects the final state.
7. **Given** a group display name longer than 255 characters, **Then** it is truncated to 255 characters rather than rejecting the push.

---

### User Story 5 - Troubleshoot a failed sync with the sync log (Priority: P2)

Admins and directory managers can see every SCIM request and its response, filter and open entries, and download the filtered entries to attach to a support case.

**Why this priority**: Operability and supportability for self-hosted and enterprise customers; not needed for basic provisioning.

**Independent Test**: Make a successful and a failing request, open the log, filter by status class and by email, open an entry, and download the filtered set.

**Acceptance Scenarios**:

1. **Given** SCIM requests were made, **Then** each is listed with time, method, path, response status, duration, request headers and body as received, and the response body.
2. **Given** the log, **When** a user filters by status (for example 4xx/5xx), method, resource, or an email or external identifier appearing anywhere in the request, **Then** only matching entries are shown.
3. **Given** a filter, **When** the user clicks **Download**, **Then** a JSON file with exactly the filtered entries in the same shape as on screen is produced.
4. **Given** entries older than 30 days, **Then** they are no longer shown or downloadable.
5. **Given** a request carrying credentials (the bearer token, any password attribute, any cookies), **Then** those values are replaced by a redaction marker in the stored and displayed log; the log is never a way to recover the token or a password.
6. **Given** a very large request or response, **Then** the stored copy is capped at a fixed size and clearly marked as truncated.

---

### User Story 6 - IdP compatibility and load (Priority: P2)

Okta, Entra ID, JumpCloud and OneLogin work without custom configuration, and a 9,000-person directory polling continuously does not degrade the workspace.

**Why this priority**: Required for GA (G5) but verifiable only once the core flows exist.

**Independent Test**: Run each IdP's published SCIM validation suite; replay a representative polling workload.

**Acceptance Scenarios**:

1. **Given** Entra-style updates (operations without a path and with an object value), Okta-style string booleans, OneLogin emails without a type (first email treated as primary), and JumpCloud full-replacement updates for every change including deactivation, **Then** each is accepted and produces the correct result.
2. **Given** an unsupported filter, **Then** a SCIM `invalidFilter` error (400) is returned; supported filters are exact-match on user name, external identifier, work email, group display name and identifier.
3. **Given** the service-description endpoints, **Then** they describe exactly the supported capabilities.
4. **Given** repeated identical list or lookup queries, **Then** they are answered quickly, and results never show state older than the latest change made by *any* means (directory request or in-app action) beyond a few seconds; one workspace's data is never served to another.
5. **Given** requests exceeding 50 per second for one token, **Then** excess requests receive a SCIM rate-limit error that IdPs retry.
6. **Given** an invalid, revoked, expired previous-token or missing credential, **Then** the request gets a SCIM-format 401 and no data.

---

### User Story 7 - Profile and email changes (Priority: P3)

Name, title, photo and email changes in the IdP flow into Outline. An email change signs the person in at the new address via a notification.

**Why this priority**: Keeps data accurate; lower urgency than access control.

**Independent Test**: Change each attribute in the IdP and verify the account and notifications.

**Acceptance Scenarios**:

1. **Given** a profile change, **Then** name (formatted or given + family), title and photo are updated; photos are imported as SSO avatars are today.
2. **Given** an email change, **Then** the account email updates immediately, the person receives the "Your Outline sign-in email changed" message with a **Get started** button at the new address, and an informational notice without a sign-in button goes to the old address.
3. **Given** a new email already used by another account in the workspace, **Then** the request is refused with a SCIM uniqueness error and nothing changes.
4. **Given** user name and primary email differ, **Then** the request is rejected.

---

### Edge Cases

- Email matching is case-insensitive; the external identifier is unique within a workspace.
- Matching a pre-existing admin account whose role would be lowered by mapping: allowed, except lowering/suspending the last active admin is refused.
- Directory sync is the authority for provisioned people: workspace allowed-domain restrictions do not block provisioning.
- IdP requests a deactivation for someone already suspended, or reactivation for someone already active: succeeds without side effects and without a second welcome email.
- Reactivation of a person who was manually suspended by an admin (not by the directory): not changed by `active: true` unless the account is directory-managed.
- Delete followed by a lookup: the person still exists (suspended) and is returned as inactive.
- Duplicate create requests (retry): second returns a SCIM conflict or the existing person, never a duplicate.
- Email sending is not configured: provisioning succeeds, the missing email is logged, nothing fails.
- Writes that fail leave no partial state for that resource.
- Malformed SCIM body or unknown attribute: SCIM-format error with the correct status; unknown attributes are ignored unless they conflict with mapped ones.
- Request logging failure must never change the response the IdP receives.
- A token is presented for a workspace where Directory sync was turned off: rejected.

## Requirements *(mandatory)*

### Functional Requirements

**SCIM service**

- **FR-001**: The system MUST expose a SCIM 2.0 service (RFC 7643/7644) at one base URL shared by all workspaces, supporting Users and Groups with get-by-id, list (filter, start index, count, attribute selection), create, full replace, partial update and delete, plus service-provider configuration, resource-type and schema discovery.
- **FR-002**: Supported filters MUST be exact match on user name, external identifier, work email, group display name, and identifier. Any other filter MUST return a 400 `invalidFilter` SCIM error.
- **FR-003**: Requests MUST authenticate with a bearer token; the token alone determines the workspace. Unauthenticated or invalid requests MUST get a SCIM-format 401 with no data.
- **FR-004**: Deleting a user MUST suspend them (same effect as deactivation); the system MUST NOT delete accounts or content through SCIM.
- **FR-005**: The service MUST accept known IdP behaviors: Entra's path-less PATCH operations with object values, Okta's string booleans and ignored password attribute, OneLogin's untyped emails (first is primary), and JumpCloud's full-replacement updates.
- **FR-006**: Requests MUST be limited to 50 per second per token, returning a SCIM-format rate-limit error beyond that.
- **FR-007**: Errors MUST use the SCIM error format and media type.

**People**

- **FR-008**: Creating a person MUST first match an existing account in the connected workspace by email (case-insensitive); a match sets the external identifier and marks it directory-managed, otherwise a new account is created.
- **FR-009**: User name and primary email MUST be the same address; it becomes the account email.
- **FR-010**: Name, title and photo MUST update the profile; photos are imported like SSO avatars.
- **FR-011**: An email change MUST take effect immediately and trigger the notifications in FR-018/FR-019.
- **FR-012**: Deactivation, delete and unassignment MUST suspend the account (shown as "Suspended by <IdP>"); `active: true` MUST unsuspend a directory-managed account.
- **FR-013**: The system MUST refuse any directory change that would suspend or demote the last active admin.
- **FR-014**: Passwords sent by IdPs MUST be ignored and never persisted or logged.

**Roles and groups**

- **FR-015**: A person's role MUST be determined, in order, by the explicit role value in the Outline extension schema, then the highest-privilege role mapped from their groups, then the default role (Member unless changed).
- **FR-016**: Role mapping and default role MUST be editable by admins and directory managers, except that mapping to, or defaulting to, Admin MUST require an admin. Changes MUST re-evaluate all directory-managed roles within one minute.
- **FR-017**: Name, email and role of directory-managed people, and name and membership of directory-created groups, MUST be read-only everywhere in Outline. Role and group changes apply only to the connected workspace.

**Messages**

- **FR-018**: Creating or reactivating a person MUST send a welcome email with a **Get started** button. Changing a person's email MUST send the same message, headed "Your Outline sign-in email changed", to the new address, and an informational notice (no sign-in button) to the old address.
- **FR-019**: **Get started** MUST sign the person in directly and open their home page, regardless of which sign-in methods the workspace enables. It MUST be valid for 7 days and multiple uses, and MUST stop working when the person is suspended, their email changes, or they complete a first SSO sign-in. It MUST grant a standard session only.

**Deactivation**

- **FR-020**: Suspension MUST end web sessions and live collaboration connections immediately and revoke API keys and connected-app authorizations of that person at the same moment, so no access remains after 60 seconds. (This replaces the PRD's 14-day handover window; see Assumptions.)
- **FR-021**: On suspension through the directory, workspace admins MUST be notified of the revoked API keys and authorizations (once per suspension, not daily) so owners can replace them.

**Scope of effect**

- **FR-022**: Every SCIM request MUST read and change only the workspace the token belongs to. The system MUST NOT read, return, or modify accounts in any other workspace, and ids from other workspaces MUST be treated as not found.

**Sync log**

- **FR-023**: Every authenticated SCIM request MUST be recorded with time, method, path, query, status, duration, request headers and body, and response body, written so that it never delays or alters the response.
- **FR-024**: Credentials (bearer token, cookies, password attributes) MUST be redacted before storage; stored bodies MUST be size-capped with a truncation marker.
- **FR-025**: Admins and directory managers MUST be able to view the log, filter by status, method, resource, and email or external identifier anywhere in the request, open entries, and download the filtered entries as JSON in the on-screen shape. Entries MUST be kept 30 days then removed.

**Access and rollout**

- **FR-026**: Only admins can turn Directory sync on or off and grant or remove directory-manager permission; admins and directory managers can generate/rotate tokens, edit roles and read the log. A new token MUST keep the previous token valid for exactly one hour. Tokens MUST be stored only in non-recoverable form.
- **FR-027**: The feature MUST be available on Business and Enterprise plans on cloud (initially behind a flag for design partners) and on every self-hosted install, and be fully hidden when the operator disables it by configuration.
- **FR-028**: Directory-managed people MUST be shown with a "Managed by <IdP>" badge in the Members settings only (not on profile pages).
- **FR-029**: The system MUST record events for person and group changes (marked as originating from directory sync, with no human actor) and for token generation and mapping updates (with the acting user), and emit one structured server log line and metrics per request.
- **FR-030**: List responses MAY be cached for performance but MUST reflect any change to the underlying people and groups, however made, within a few seconds, and MUST be isolated per workspace.

### Key Entities

- **Directory connection**: One per workspace; IdP type, token (current and short-lived previous), default role, role mapping, last request time, who created it, enabled state.
- **Directory-managed person**: A user with an external identifier, a managed flag, and a title; suspended-by-directory state shows the IdP.
- **Directory manager**: A member with the permission to manage directory sync only.
- **Directory-created group**: An Outline group linked to an IdP group and connection, with display name and members from the IdP.
- **Role mapping**: A list of IdP group → role entries.
- **Sync log entry**: Redacted record of one SCIM request/response, kept 30 days.
- **Welcome link**: Time-limited sign-in credential tied to one person.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: After an IdP deactivation request, 99% of people lose all access (sessions, API keys, connected apps) within 60 seconds; the median is under 5 seconds.
- **SC-002**: A newly provisioned person receives a working welcome email and reaches their home page in under 1 minute from clicking **Get started**, in SSO-only workspaces.
- **SC-003**: All four IdPs (Okta, Entra ID, JumpCloud, OneLogin) pass their published SCIM validation suites with no custom configuration before GA.
- **SC-004**: A directory of 9,000 people being polled in 40-minute cycles causes no user-visible slowdown in the workspace, and 95% of repeated lookups return in under 1 second.
- **SC-005**: A helpdesk member holding only the directory-manager permission can complete setup (token, mapping, first successful sync) without access to any other admin setting, in 100% of tested cases.
- **SC-006**: A support engineer can find and download the exact request and response for a failed sync in under 2 minutes.
- **SC-007**: No credential (token, password, cookie) is recoverable from the sync log, verified across all stored entries.
- **SC-008**: Zero cross-workspace reads or writes occur through the SCIM service in security testing.
- **SC-009**: 30% of Business and Enterprise workspaces with over 100 members connect a directory within 90 days of GA, and `offboarding` support tickets fall 60% quarter over quarter.

## Assumptions

- **Cross-workspace propagation dropped (PRD §7.6/§8.4)**: The PRD links workspaces by shared allowed domains. Any admin can add any domain, so a token holder could read or suspend people in workspaces they do not control. It is also unnecessary: each workspace has its own connection and IdP app (same base URL), so the IdP already sends a separate deactivation to each. All requests are scoped to the token's workspace; "one action in the IdP" is achieved by the IdP's own fan-out. A real organization object may revisit this later.
- **Handover window dropped (PRD FR-20)**: The 14-day grace for API keys contradicts goal G2 (all access lost within 60 seconds) and the leaver story. Immediate revocation wins; admins are notified once with a list instead of a daily email. A "reassign" action is out of scope for this release.
- **Sync log redaction (PRD §8.6)**: "As received" is applied to everything except credentials, which are redacted, because the log is visible to non-admin directory managers and would otherwise expose working tokens.
- **Directory manager limits**: Because a manager can mint tokens, admin-level role mapping and default role stay admin-only to prevent privilege escalation through role mapping.
- **Open question 1 (reactivation)**: Deactivation does not remove group memberships, so reactivation restores them; IdP pushes still override.
- **Open question 2 (badge)**: Shown in Members settings only.
- **Open question 3 (long group names)**: Truncated to 255 characters.
- **Open question 4 (default role)**: Default stays Member on all plans; admins can change it.
- **Last-admin protection** and **old-address notice on email change** are added safeguards not in the PRD.
- **Welcome link revocation** on suspension, email change or first SSO sign-in is added to bound the risk of a multi-use link.
- **Domain restrictions**: Directory provisioning is not blocked by allowed-domain rules.
- **Unauthenticated requests** cannot be tied to a workspace and are not in the sync log (only in server logs).
- Existing behaviors reused: group sync at sign-in, suspension, SSO avatar import, email infrastructure, events.
- Out of scope: deleting content, outbound sync, custom attribute mapping, SAML JIT changes, organization object, docs-site setup guides (delivered separately).
- Rollout dates (design-partner flag 15 March 2027, feature freeze 7 May 2027, GA 1 June 2027) are planning context, not requirements.
