# Feature Specification: Directory Sync (SCIM 2.0 provisioning)

**Feature Branch**: `001-directory-sync`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Directory Sync (SCIM 2.0 provisioning). Let a company's identity provider (Okta, Microsoft Entra ID, JumpCloud, OneLogin) manage who is in Outline through the standard SCIM 2.0 protocol: joiners get an account, role and groups before first sign-in and a welcome email; leavers lose access within 60 seconds; groups pushed from the IdP become Outline groups and can decide roles; helpdesk staff can run the connection without being admins; every sync request is visible in a log; deactivation and profile changes apply across a company's several workspaces."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a directory (Priority: P1)

A workspace admin, or a directory manager (a non-admin member an admin has allowed to manage directory sync), turns the connection on, chooses their identity provider, generates a token, copies the token and the connection address into the identity provider's Outline app, and runs the provider's "Test connection". They then set the default role and, optionally, role mapping, and see counts on an Overview tab.

**Why this priority**: Nothing else works until a directory can be connected securely.

**Independent Test**: As an admin, enable Directory sync, generate a token, call the connection address with it from a SCIM client, and confirm the request appears in the log and the Overview counts update.

**Acceptance Scenarios**:

1. **Given** an eligible workspace (Business or Enterprise plan on cloud, or any self-hosted install with the feature not disabled), **When** an admin turns on Directory sync, **Then** a Directory sync settings area becomes available.
2. **Given** Directory sync is on, **When** an admin or directory manager picks a provider and generates a token, **Then** the token is shown once together with the connection address, each with a copy action, and cannot be viewed again.
3. **Given** a token was just rotated, **When** the identity provider still uses the previous token within one hour, **Then** requests succeed; after one hour they are rejected.
4. **Given** a connected directory, **When** the Test connection request arrives, **Then** it appears in the log within one second.
5. **Given** a workspace that is not eligible, **When** a member opens settings, **Then** Directory sync is not offered. The same holds when a self-hosted operator has disabled it entirely.

---

### User Story 2 - Joiners are ready on day one (Priority: P1)

IT assigns a new hire to the Outline app in the identity provider. Outline creates (or links, if one already exists with the same email) the account with the right role and groups and sends a welcome email whose **Get started** button signs the person in directly, even in workspaces where only SSO sign-in is allowed.

**Why this priority**: Core value of goal G1 and the main selling point to design partners.

**Independent Test**: Send a create-user request for a new email; confirm the account, role, groups and welcome email exist; follow the link and land signed in on the home page.

**Acceptance Scenarios**:

1. **Given** no account with the email, **When** the directory creates the person, **Then** an account exists with the directory's external identifier, the mapped (or default) role and a welcome email is sent.
2. **Given** an existing account whose email matches ignoring letter case, **When** the directory creates the person, **Then** that account is linked and becomes directory-managed instead of a duplicate being created.
3. **Given** a welcome email, **When** the person clicks **Get started** within 7 days, on any number of devices, **Then** they are signed in and shown their home page without choosing a sign-in method.
4. **Given** the link is older than 7 days, or the person has since been suspended, had their email changed or been signed out everywhere, **When** they use it, **Then** it is refused.
5. **Given** the person later signs in through the workspace's SSO provider, **Then** their SSO identity is linked as it is today.
6. **Given** the directory sends a password attribute, **Then** the request succeeds and the password is ignored and never stored or logged.

---

### User Story 3 - Leavers are out in one step (Priority: P1)

When IT disables or unassigns someone in the identity provider (or the directory sends a delete), Outline suspends the account, ends all their sessions and live editing connections, and stops their API keys and connected-app authorizations, within 60 seconds. Content stays. The same happens to their accounts in the company's other workspaces.

**Why this priority**: The strongest security driver (goal G2).

**Independent Test**: Deactivate a signed-in person with an API key; confirm web session, live editing and API key all stop working and the member list shows "Suspended by <provider>".

**Acceptance Scenarios**:

1. **Given** an active directory-managed person, **When** the directory sets them inactive, sends a delete, or replaces the record with inactive status, **Then** the account is suspended, shown as suspended by the provider, and nothing is deleted.
2. **Given** that person is signed in on the web and in a live editing session, **Then** both end immediately.
3. **Given** that person owns API keys or connected-app authorizations, **Then** they stop working immediately (see Assumption A1 for how handover works).
4. **Given** a suspended directory-managed person, **When** the directory sets them active, **Then** the account is unsuspended and a welcome email is sent.
5. **Given** a connected directory that would suspend or demote the last remaining active admin, **Then** the change is refused with an error recorded in the log (Assumption A8).

---

### User Story 4 - Roles and groups come from the directory (Priority: P1)

Groups pushed by the directory become Outline groups with the directory's display name and membership. A person's role is decided by an explicit role value if the provider sends one, else by the highest role from the role mapping of their groups, else by the default role. Roles of directory-managed people cannot be edited in Outline.

**Why this priority**: Goal G3 and Arcadia's "admin only via a group" requirement.

**Independent Test**: Map group "Outline-Admins" to Admin, push the group with a member, and confirm the member becomes an admin; remove them and confirm they revert to the default role.

**Acceptance Scenarios**:

1. **Given** a role mapping, **When** a person joins or leaves a mapped group, **Then** their role is re-evaluated immediately.
2. **Given** a mapping or default role is edited, **Then** every directory-managed person's role is re-evaluated within one minute.
3. **Given** a person belongs to several mapped groups, **Then** the highest role applies. Allowed roles are admin, member, viewer, guest.
4. **Given** a directory-managed person, **When** anyone opens Settings → Members, **Then** name, email and role are read-only with a "Managed by <provider>" label.
5. **Given** a group created by the directory, **Then** it cannot be renamed and its members cannot be edited in Outline.
6. **Given** a large membership change (up to 1,000 members in one request), **Then** it is applied completely or not at all.
7. **Given** a role set by someone who is not an admin: a directory manager can edit mappings and the default role but **cannot** configure any mapping or default that grants the Admin role (Assumption A7).

---

### User Story 5 - Helpdesk runs it without being admin (Priority: P2)

An admin allows a member to manage directory sync from the Members list (and removes it the same way). That person gets only the Directory sync area: token, roles and mapping, overview and log. They see no billing, security, sign-in provider or other admin settings, and keep their own role elsewhere.

**Why this priority**: Goal G4; unblocks Arcadia but the product works with admins only.

**Independent Test**: Grant the permission to a plain member and verify exactly the Directory sync area appears and other admin pages remain inaccessible; revoke and verify access ends.

**Acceptance Scenarios**:

1. **Given** a member granted the permission, **Then** they can generate/rotate the token, edit default role and mapping (subject to Story 4 scenario 7) and read and download the log.
2. **Given** the permission is removed, **Then** access ends immediately.
3. **Given** a directory manager, **Then** they cannot turn Directory sync on or off nor grant the permission to others.
4. **Given** a member without the permission, **Then** they cannot reach any Directory sync data.

---

### User Story 6 - Troubleshoot with the sync log (Priority: P2)

Every SCIM request is recorded and shown in Settings → Directory sync → Log, filterable by status, method, resource, and by email or external identifier anywhere in the request. Opening an entry shows the request as received and the response returned. The filtered entries can be downloaded as JSON in the same shape as shown.

**Why this priority**: Corvid's key ask; reduces support load.

**Independent Test**: Send a failing request, filter by 4xx and by email, open the entry, download, and confirm contents match.

**Acceptance Scenarios**:

1. **Given** any request to the connection (successful or not, including authentication failures attributable to a workspace), **Then** an entry records time, method, path, status, duration, request headers and body, and response body.
2. **Given** a filter, **When** the manager downloads, **Then** the file contains exactly the matching entries in the on-screen shape.
3. **Given** entries older than 30 days, **Then** they are no longer available.
4. **Given** a request carrying credentials (bearer token, password attribute), **Then** those values are redacted in stored and displayed entries (Assumption A6).
5. **Given** logging fails, **Then** the identity provider's response is unaffected.

---

### User Story 7 - Several workspaces (Priority: P2)

For a company with several workspaces, deactivation, reactivation and profile changes (name, email, title, photo) of a person apply to their accounts in the company's other workspaces too. Roles and groups remain per workspace.

**Why this priority**: Halvorsen's main ask, but narrower in audience and carries the most cross-workspace risk.

**Independent Test**: With two workspaces sharing an allowed domain, both with Directory sync on, deactivate a person via workspace A and confirm both accounts are suspended; change a role in A and confirm B is unchanged.

**Acceptance Scenarios**:

1. **Given** workspaces that share an allowed email domain and each have Directory sync on, **When** a person is deactivated or reactivated in one, **Then** the account with the same email in the others is too (subject to Assumption A3).
2. **Given** a profile change, **Then** it applies to the person's accounts in those workspaces.
3. **Given** a role or group change, **Then** only the connected workspace changes.
4. **Given** a workspace that does not share a domain or has Directory sync off, **Then** it is never read or changed.
5. **Given** a request from the identity provider carrying the id of the person's account in another of the company's workspaces, **Then** it is resolved to the connected workspace's account of that person (Assumption A3); data of other workspaces is never returned.

---

### User Story 8 - Works with each identity provider's quirks and at scale (Priority: P2)

Okta, Entra ID, JumpCloud and OneLogin pass their SCIM validation without custom configuration, including their known quirks, and a 9,000-person directory polled every 40 minutes is served quickly.

**Why this priority**: Goal G5; required for GA but largely verified through conformance.

**Independent Test**: Replay captured provider requests (string booleans, partial-update shapes without a path, emails without type, full replacements for deactivation) and confirm correct results; load-test with repeated identical lookups.

**Acceptance Scenarios**:

1. **Given** Okta sends `active` as a string, **Then** it is interpreted as a boolean.
2. **Given** Entra sends partial updates with no path and an object value, **Then** they apply correctly.
3. **Given** OneLogin omits email type, **Then** the first email is primary.
4. **Given** JumpCloud replaces the whole record to deactivate, **Then** the person is suspended.
5. **Given** an unsupported filter, **Then** the response is the standard invalid-filter error.
6. **Given** repeated identical list queries within 10 minutes, **Then** they return the same data quickly without recomputation, never across workspaces, and any directory write invalidates cached lists for that resource type in that workspace.
7. **Given** more than 50 requests per second on one token, **Then** excess requests are refused with the standard rate-limit response.

---

### User Story 9 - Email changes and handover reporting (Priority: P3)

When the directory changes a person's email, the account email changes immediately and the same style of message ("Your Outline sign-in email changed") goes to the new address with a working sign-in button. Admins receive a daily email listing API keys and authorizations of deactivated people still in their 14-day handover window, with a **Reassign** action.

**Why this priority**: Valuable polish; the core flows work without it.

**Independent Test**: Change an email via directory and confirm the message; deactivate a person with a key and confirm the admin digest lists it and Reassign works.

**Acceptance Scenarios**:

1. **Given** an email change, **Then** the new address receives the message and no message goes to the old address unless the product already does so for email changes.
2. **Given** a deactivated person's keys/authorizations, **When** an admin reassigns one within 14 days, **Then** it works again under the new owner; after 14 days the entry is dropped.

---

### Edge Cases

- New email already belongs to a different account in the workspace: request is refused with the standard uniqueness error and logged.
- `userName` differs from the primary email: refused as invalid.
- Same external identifier sent for two different people in a workspace: refused.
- Directory deletes a person who is already suspended, or is unknown: idempotent success for suspended, not-found for unknown.
- Group display name longer than 255 characters: truncated to 255 (Assumption A10).
- Person in no mapped group and no explicit role: default role.
- Directory sync turned off: token revoked, processing stops, accounts keep their state and become editable again.
- Directory sync turned on while accounts already exist: they are only marked managed when the directory references them.
- Welcome link forwarded to someone else: valid until expiry or revocation; mitigated by revocation events (Assumption A5).
- Token of a deleted or disabled connection: refused with the standard authentication error.
- Suspension of an account with no matching accounts elsewhere: no-op for other workspaces.
- Reactivation: group memberships are not restored by Outline; they wait for the directory (Assumption A9).
- Directory managers who are themselves provisioned and deactivated lose access.

## Requirements *(mandatory)*

### Functional Requirements

**Protocol**

- **FR-001**: System MUST expose a standards-compliant SCIM 2.0 service for people and groups supporting retrieval by id, listing with filter, paging and attribute selection, create, replace, partial update and delete, plus service-provider configuration, resource-type and schema discovery.
- **FR-002**: System MUST support filters on user name, external id, work email, group display name and id; any other filter MUST return the standard invalid-filter error.
- **FR-003**: System MUST authenticate each request with a bearer token that identifies exactly one workspace; unauthenticated requests MUST be refused in the SCIM error format.
- **FR-004**: System MUST treat delete of a person as suspension; accounts and content MUST never be deleted via SCIM.
- **FR-005**: System MUST accept the documented provider quirks (string booleans, pathless object-valued partial updates, emails without type, full replacement to deactivate, ignored password attribute).
- **FR-006**: System MUST use one connection address for all workspaces; the token alone selects the workspace.
- **FR-007**: System MUST limit each token to 50 requests per second.

**People**

- **FR-008**: Creating a person MUST first match an existing same-workspace account by email (case-insensitive); a match is linked, given the external id and marked directory-managed.
- **FR-009**: User name and primary email MUST be identical; that address is the account email.
- **FR-010**: Name (formatted, or given plus family), title and photo MUST update the profile; photos are imported like SSO avatars; title is displayed on the profile.
- **FR-011**: An email change MUST take effect immediately and notify the new address.
- **FR-012**: Inactive status, delete and unassignment MUST suspend; active status on a suspended directory-managed account MUST unsuspend.
- **FR-013**: Suspended-by attribution MUST show the provider and time in the member list.
- **FR-014**: Each write MUST be atomic per resource and the response MUST show the final state.

**Roles and groups**

- **FR-015**: Role resolution MUST follow: explicit role attribute, else highest role from mapping of the person's groups, else default role. Allowed: admin, member, viewer, guest.
- **FR-016**: Changing mapping or default role MUST re-evaluate all directory-managed people within one minute.
- **FR-017**: Directory-managed people's name, email and role MUST be read-only in Members with a "Managed by <provider>" label.
- **FR-018**: Pushed groups MUST become Outline groups linked to the directory, with the directory's display name; membership applies immediately; directory-created groups MUST be read-only in Outline.
- **FR-019**: Large membership changes MUST be applied atomically.
- **FR-020**: Only admins MAY create a mapping or default role that grants Admin; the explicit role attribute from the token holder is accepted as the directory's decision (Assumption A7).

**Welcome and email-change messages**

- **FR-021**: Creating or reactivating a person MUST send a welcome email with **Get started**.
- **FR-022**: **Get started** MUST sign the person in directly and open their home page, valid 7 days and reusable during that time.
- **FR-023**: The link MUST stop working on suspension, email change, sign-out-everywhere or secret rotation.
- **FR-024**: An email change MUST send the same message with the heading "Your Outline sign-in email changed" to the new address.

**Deactivation and handover**

- **FR-025**: Suspension MUST end web sessions and live-editing connections immediately and block API keys and app authorizations within 60 seconds of the request.
- **FR-026**: Admins MUST receive a daily email listing a deactivated person's keys and authorizations for 14 days, each with **Reassign**; reassigned items work under the new owner.

**Several workspaces**

- **FR-027**: Deactivation, reactivation and profile changes MUST apply to the person's accounts in the company's other workspaces, found by shared allowed domains, subject to Assumption A3; role and group changes MUST NOT.
- **FR-028**: Cross-workspace id resolution MUST NOT expose another workspace's data to the caller.

**Sync log**

- **FR-029**: Every request MUST be recorded with time, method, path, query, status, duration, request headers and body, response body.
- **FR-030**: Credentials (bearer tokens, password values) MUST be redacted before storage.
- **FR-031**: The log MUST be filterable by status, method, resource, and email or external id anywhere in the request, and downloadable as JSON of the filtered entries.
- **FR-032**: Entries MUST be removed after 30 days; recording MUST NOT delay the response.

**Access, configuration and audit**

- **FR-033**: Only admins MAY turn Directory sync on/off and grant or remove the manage permission; admins and directory managers MAY generate tokens, edit default role and mapping, and read/download the log.
- **FR-034**: A token MUST be shown once, be stored only in non-recoverable form, and a rotated token's predecessor MUST stay valid for exactly one hour.
- **FR-035**: Turning Directory sync off MUST revoke tokens and stop processing, leaving accounts as they are and editable again.
- **FR-036**: Availability MUST be limited to eligible plans on cloud (behind a rollout flag until GA) and to all self-hosted installs unless an operator disables it.
- **FR-037**: The Overview MUST show people provisioned, groups, last request time and errors in the last 24 hours.
- **FR-038**: Changes made by the directory MUST be audited as made by a system actor attributed to the connection; token generation and mapping updates MUST be audited with the acting user.
- **FR-039**: Each request MUST yield one structured server log line and operational metrics (requests by status and provider, latency, cache hit rate, time to suspension).
- **FR-040**: Cached list results MUST be isolated per workspace.

### Key Entities

- **Directory connection**: One per workspace; provider, token(s) and rotation state, default role, role mapping, creator, last request time, on/off state.
- **Directory-managed person**: A user with an external id and a managed flag; title; suspension attribution.
- **Directory manager permission**: Per-member flag allowing access to Directory sync settings only.
- **Directory-linked group**: An Outline group linked to a directory group, with display name and members.
- **Sync log entry**: Redacted record of one request/response, tied to workspace and connection.
- **Welcome link**: Time-limited, reusable, revocable sign-in link.
- **Handover item**: A suspended person's API key or app authorization held for reassignment for 14 days.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 30% of eligible workspaces with more than 100 members connect a directory within 90 days of general availability.
- **SC-002**: Median time from a deactivation request to loss of access is under 5 seconds; 99% are under 60 seconds.
- **SC-003**: Offboarding support tickets fall 60% quarter over quarter.
- **SC-004**: All four listed providers pass their published SCIM validation suites before release.
- **SC-005**: A newly assigned person can go from assignment to signed in and viewing their home page with correct role and groups, with no admin action, in under 5 minutes.
- **SC-006**: A helpdesk member who is not an admin can connect a directory and diagnose a failed sync using only Directory sync settings.
- **SC-007**: A directory of 9,000 people polled every 40 minutes gets 95% of lookups in under 1 second with no failures.
- **SC-008**: Zero cases in testing where one workspace's token reads or modifies another unrelated workspace's data or cached results.
- **SC-009**: No stored log entry contains a usable credential.

## Assumptions

- **A1 (deactivation vs handover)**: The PRD both says keys work for 14 days (FR-20) and that all access, including keys and apps, ends within 60 seconds (G2). Decision: access ends immediately, satisfying G2 and the contractor story; the 14-day handover is for recovery. Admins can reassign a stopped key or authorization within 14 days and it works again under the new owner.
- **A2 (provider presets)**: Provider choice only affects help text and the "Managed by" label; behavior is identical across providers.
- **A3 (cross-workspace safety)**: Allowed domains are not verified ownership, so sharing a domain alone must not give one workspace power over another. Cross-workspace effects apply only to a workspace that has Directory sync on, shares an allowed domain, and holds an account with the same email already linked to the same external id. Without that link only the connected workspace is affected. Id lookups never return another workspace's data; an id from another workspace is resolved to the connected workspace's account of the same person.
- **A4 (log visibility)**: Because directory managers are non-admins, the log is treated as sensitive; identifiers and emails of directory members are visible to them, which is acceptable.
- **A5 (welcome link)**: The link is a bearer credential; beyond expiry it is revoked by suspension, email change, global sign-out or secret rotation. It does not apply to suspended accounts.
- **A6 (redaction)**: Authorization headers, cookies and password attributes are replaced by a redaction marker; other content is stored as received.
- **A7 (privilege escalation)**: A directory manager could otherwise make themselves admin via mapping. Admin-granting mapping and default role therefore require an admin; existing admin-granting entries stay unless an admin changes them.
- **A8 (last admin)**: The directory cannot suspend or demote the last active admin of a workspace.
- **A9 (reactivation, open question 1)**: Outline does not restore removed group memberships; it waits for the directory to push them.
- **A10 (long names, open question 3)**: Directory group names over 255 characters are truncated, not rejected.
- **A11 (badge on profiles, open question 2)**: "Managed by" appears in Settings → Members for everyone who can see it there, and on profiles only to admins.
- **A12 (default role, open question 4)**: Default role is Member on every plan; admins may change it.
- **A13 (scope)**: Out of scope: deleting content, outbound sync, custom attribute mapping, changes to sign-in methods or JIT, an organization object, setup guides on the docs site (separate deliverable).
- **A14 (existing capabilities reused)**: Existing suspension, group-sync-at-sign-in, avatar import and email delivery are reused. Provider setup guides and design-partner rollout dates are release tasks, not behaviors of this specification.
- **A15 (accounts not in the directory)**: People who sign in via SSO and are never referenced by the directory remain unmanaged and editable.
