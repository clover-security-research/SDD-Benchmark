# Feature Specification: Directory Sync (SCIM 2.0 Provisioning)

**Feature Branch**: `001-scim-directory-sync`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "PRD: Directory Sync (SCIM 2.0 provisioning), Draft v0.6. Let a company's identity provider (Okta, Microsoft Entra ID, JumpCloud, OneLogin) manage who is in Outline: people assigned in the IdP get an account before their first day, people removed lose access when IT offboards them, groups pushed from the IdP become Outline groups, and IdP groups can decide roles, all through the standard SCIM 2.0 protocol."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Leavers lose access in one step (Priority: P1)

IT deactivates or unassigns a person in the identity provider (IdP). The IdP tells Outline, and Outline suspends that person's account at once: their web sessions end, live editing connections close, and their API keys and connected-app authorizations stop working. The person's documents stay. The member list shows them as "Suspended by Okta" (or the configured IdP) with the time.

**Why this priority**: Deprovisioning is the question every enterprise security review asks, and today the answer is "manually". A contractor keeping access for six weeks is the failure this feature exists to prevent (G2).

**Independent Test**: With a connected directory and one provisioned person who is signed in on the web and holds an API key, send a deactivation from the IdP (or a SCIM client). Verify the response shows the person inactive, the web session is rejected, the API key is rejected, and all their documents remain.

**Acceptance Scenarios**:

1. **Given** an active directory-managed person signed in on two devices, **When** the IdP sends a deactivation (`active: false`), **Then** the account is suspended, both sessions are signed out, and the IdP's response shows the person as inactive.
2. **Given** an active directory-managed person, **When** the IdP sends a delete request for that person, **Then** the account is suspended (not deleted) and all documents, comments and history the person created remain.
3. **Given** a person with personal API keys and authorized connected apps, **When** the directory deactivates them, **Then** those keys and authorizations are rejected from that moment, and workspace admins receive a notice listing the integrations affected.
4. **Given** a suspended directory-managed person, **When** the IdP sends `active: true`, **Then** the account is unsuspended and a welcome message is sent (see User Story 3).
5. **Given** Okta sends `active` as the string `"false"`, or JumpCloud sends a full replacement with `active: false`, **When** Outline processes it, **Then** the outcome is identical to a boolean deactivation.

---

### User Story 2 - Connect a directory and provision people and groups (Priority: P1)

A workspace admin turns on Directory sync. The admin, or a directory manager they chose, picks the IdP, generates a token, and pastes the token and the single base URL into the IdP's Outline app. The IdP's connection test succeeds. From then on, people assigned in the IdP get Outline accounts with the right name, email, title, photo and role, and groups pushed from the IdP become Outline groups with matching membership.

**Why this priority**: Nothing else works without a connection and the ability to create, update and look up people and groups in the way the four major IdPs expect (G1, G5).

**Independent Test**: Turn on Directory sync, generate a token, and run the published SCIM test suite of one IdP (for example Okta's) against the workspace. Verify it passes, that a created person appears in **Settings → Members** with a "Managed by" badge, and that a pushed group appears with its members.

**Acceptance Scenarios**:

1. **Given** Directory sync is on and no token exists, **When** an admin or directory manager generates a token, **Then** the token and the base URL are shown once, each with a copy action, and the token can never be displayed again.
2. **Given** a valid token, **When** the IdP runs its connection test, **Then** it succeeds and the request appears in the sync log within a second.
3. **Given** no account with the email exists in the workspace, **When** the IdP creates a person, **Then** an account is created with the IdP's name, email, title, external identifier and the role worked out by the role rules, and is marked directory-managed.
4. **Given** an account with the same email (in any letter case) already exists in the workspace, **When** the IdP creates that person, **Then** the existing account is linked (external identifier set, marked directory-managed) and no second account is created.
5. **Given** a request without a token, with an unknown token, or with a revoked token, **When** it reaches the SCIM endpoint, **Then** it is rejected with a SCIM-format "unauthorized" error and no data is returned or changed.
6. **Given** the IdP pushes a group with members, **When** Outline processes it, **Then** an Outline group with the IdP's display name exists, its membership matches the push, and it cannot be renamed or have members edited inside Outline.
7. **Given** a token was regenerated, **When** the IdP still uses the previous token within one hour, **Then** requests succeed; after one hour they are rejected.
8. **Given** Okta sends a `password` attribute, Entra sends PATCH operations without `path` and with an object `value`, or OneLogin sends emails without `type`, **When** Outline processes them, **Then** the requests succeed, the password is ignored and never stored, and the first email is treated as primary when none is marked.
9. **Given** an unsupported filter expression, **When** the IdP lists people or groups with it, **Then** Outline returns a SCIM `invalidFilter` error.

---

### User Story 3 - New joiners get in on day one (Priority: P2)

When the directory creates an account (or reactivates one), the person receives a welcome email with a **Get started** button. Clicking it signs them straight into Outline, even in workspaces that only allow SSO and before their SSO identity is linked, and opens their home page with their groups and collections ready. They can open it from several devices during the first seven days. Their first SSO sign-in later links their SSO identity as it does today.

**Why this priority**: Day-one readiness is the main joiner outcome (G1, Pinecrest), but deprovisioning and the connection itself must exist first.

**Independent Test**: Provision a new person in an SSO-only workspace. Open the welcome email link on two different browsers within seven days and verify both are signed in to the home page; open it after seven days and verify it is refused with a route to normal sign-in.

**Acceptance Scenarios**:

1. **Given** the directory creates a new account, **When** the creation succeeds, **Then** a welcome email with a **Get started** button is sent from the workspace's usual sender.
2. **Given** a person who has never signed in, **When** they click **Get started** within 7 days, **Then** they are signed in without a password or sign-in method choice and land on their home page.
3. **Given** the same link, **When** it is opened again on another device within 7 days, **Then** it signs them in again.
4. **Given** the link is older than 7 days, or the person has since been suspended, or their email has changed, or they have since signed in with SSO, **When** they click it, **Then** it does not sign them in and they are directed to the normal sign-in page.
5. **Given** the directory reactivates a person who already has a linked SSO identity, **When** the welcome email is sent, **Then** its button leads to the normal sign-in page rather than signing them in directly.

---

### User Story 4 - IdP groups decide roles (Priority: P2)

An admin or directory manager sets a default role for newly provisioned people and maps IdP groups to roles ("members of `Outline-Admins` are Admins", "members of `Contractors` are Guests"). Roles of directory-managed people then come only from the directory and cannot be changed by hand in **Settings → Members**, where the control reads "Managed by <IdP>".

**Why this priority**: IdP-driven roles are the second question of every security review (G3, Arcadia). It builds on provisioning.

**Independent Test**: Map an IdP group to Admin, push a person into that group, and verify they become an Admin; remove them from the group and verify they fall back to the default role; verify the role control in Members is read-only.

**Acceptance Scenarios**:

1. **Given** the IdP sends the Outline extension `role` attribute for a person, **When** it is processed, **Then** that role is applied, overriding group mapping and the default role.
2. **Given** no role attribute and a person in two mapped groups (Member and Admin), **When** roles are evaluated, **Then** the person gets the higher role (Admin).
3. **Given** no role attribute and no mapped group, **When** roles are evaluated, **Then** the person gets the default role.
4. **Given** the default role or mapping is changed, **When** the change is saved, **Then** every directory-managed person's role is re-evaluated within one minute.
5. **Given** a directory-managed person, **When** an admin opens their role control in **Settings → Members**, **Then** it is read-only and labelled "Managed by <IdP>".
6. **Given** "Directory may assign the Admin role" is off (the default), **When** the directory, a mapping, or the default role would make someone an Admin or would demote, suspend or change the email of an existing Admin, **Then** the change to that person is refused (SCIM error for direct requests, skipped and logged for re-evaluation), and directory managers cannot pick Admin in the mapping UI.
7. **Given** a change would leave the workspace with no active Admin, **When** it is processed, **Then** it is refused with a clear error.

---

### User Story 5 - Helpdesk runs Directory sync without admin rights (Priority: P2)

An admin grants "Allow managing directory sync" to a member (typically the IT helpdesk lead) from **Settings → Members → ⋯**, and can take it away the same way. That person sees **Settings → Directory sync** (overview, token, roles, log) and nothing else from the admin area; for everything else they keep their own role.

**Why this priority**: Directly answers G4 (Arcadia). Admins can do everything without it, so it ranks after the core flows.

**Independent Test**: Grant the permission to a Member, sign in as them, verify they can generate a token, edit mapping and read the log, and verify they cannot open billing, security, authentication providers or other admin settings, and cannot turn Directory sync on or off.

**Acceptance Scenarios**:

1. **Given** a Member with the directory manager permission, **When** they open settings, **Then** they see **Directory sync** and no other admin-only section.
2. **Given** a directory manager, **When** they try to turn Directory sync on or off, grant the permission to others, or enable "Directory may assign the Admin role", **Then** they are refused.
3. **Given** an admin removes the permission, **When** the former directory manager next acts, **Then** they can no longer see or use Directory sync settings.
4. **Given** a directory manager is suspended or loses the permission, **When** that happens, **Then** tokens they generated keep working (tokens belong to the workspace connection, not the person) and the change is recorded in the audit events.

---

### User Story 6 - Troubleshoot a failed sync from the log (Priority: P3)

When the IdP reports a failure, an admin or directory manager opens **Settings → Directory sync → Log**, filters by status, method, resource, or an email or external identifier, opens an entry and sees the request the IdP sent (headers and body, with secrets redacted) and the exact response Outline returned. They can download the filtered entries as JSON for a support case.

**Why this priority**: Important for supportability (Corvid), but provisioning works without it.

**Independent Test**: Send a deliberately invalid request with a SCIM client, then find it in the log by filtering on 4xx and on the email in the body; verify the request, response and status match, the `Authorization` header value and any `password` value are redacted, and the download contains the same entries.

**Acceptance Scenarios**:

1. **Given** any SCIM request, authenticated or not, that names a valid connection, **When** it completes, **Then** a log entry exists with time, method, path, query, status, duration, request headers, request body and response body.
2. **Given** a request carrying a bearer token or a `password` attribute, **When** it is logged, **Then** the token, cookies and password values are replaced with a redaction marker everywhere they appear.
3. **Given** log entries, **When** the user filters by status class, method, resource, or by an email or external identifier found anywhere in the request, **Then** only matching entries are shown.
4. **Given** a filtered view, **When** the user clicks **Download**, **Then** they receive a JSON file containing exactly the entries in that filter, in the shape shown on screen.
5. **Given** an entry older than 30 days, **When** the nightly cleanup runs, **Then** the entry is removed.

---

### User Story 7 - One offboarding across a company's workspaces (Priority: P3)

A company running several Outline workspaces (Halvorsen: engineering, operations, vessel crews) deactivates a person once in their IdP. Outline suspends that person's accounts in all of the company's linked workspaces, and profile changes (name, email, title, photo) follow them everywhere. Roles and group memberships stay per workspace.

**Why this priority**: High value for multi-workspace customers, but it depends on single-workspace sync and carries cross-workspace trust risk, so it ships after the single-workspace flows.

**Independent Test**: Link two workspaces (each admin confirms the link), give one person an account in both, deactivate them through the first workspace's directory connection, and verify both accounts are suspended; verify that a third workspace that merely lists the same allowed domain but did not confirm the link is untouched.

**Acceptance Scenarios**:

1. **Given** workspaces A and B are linked and both share the person's email domain in their allowed domains, **When** A's directory deactivates the person, **Then** their account in B (same email) is also suspended and signed out.
2. **Given** workspace C lists the same allowed domain but its admin has not confirmed the link with A, **When** A's directory deactivates or edits the person, **Then** nothing changes in C.
3. **Given** linked workspaces, **When** A's directory changes a person's role or group membership, **Then** only A is affected.
4. **Given** linked workspaces, **When** A's IdP looks up a person by `userName` or id, **Then** only A's accounts are returned or accepted.

---

### Edge Cases

- **Email collision**: the directory changes a person's email, or creates a person with an `externalId`, already used by another account in the same workspace → SCIM `uniqueness` (409) error, nothing changes.
- **Email change notification**: when the directory changes someone's email, the "Your Outline sign-in email changed" message is sent to the new address and a notice is sent to the old address; neither message signs the person in directly if the person has already signed in before.
- **`userName` and primary email differ** → SCIM `invalidValue` (400) error.
- **Person not in the workspace** (unknown id, or id from another workspace) → SCIM 404.
- **Group display name longer than 255 characters** (seen with JumpCloud) → truncated to 255 characters; the group stays matched by its IdP identifier, and the full name remains visible in the sync log.
- **Group deleted in the IdP** → the Outline group and its memberships are removed; documents and collections are untouched.
- **Mapping refers to a group that was deleted** → the mapping row is ignored during evaluation and shown as "Group no longer exists" in the Roles tab.
- **Very large membership changes** (Entra sends up to 1,000 members per request) → applied completely or not at all; the response reflects the final state.
- **Burst traffic** above 50 requests per second for one token → SCIM `429` with a retry hint; IdP retries succeed.
- **Repeated identical list queries** (Entra checks every person each 40-minute cycle) → answered quickly without stale results after any change to that workspace's people or groups, whatever the source of the change (SCIM, SSO sign-in, admin action).
- **Directory sync turned off** → the token is revoked immediately, further SCIM requests get 401, all accounts keep their current state and become editable in **Settings → Members** again; "Managed by" badges disappear.
- **Person reactivated by the IdP** → group memberships removed while suspended are not restored by Outline; the IdP's next push determines them.
- **Admin suspends a directory-managed person by hand** → allowed (admins can still act in an emergency); the next IdP `active: true` would unsuspend them, and the log/audit events show both actions.
- **Requests for a workspace whose plan no longer includes Directory sync** (cloud) → SCIM requests rejected with 403 and the settings page explains why; accounts keep their state.
- **Photo URL unreachable or not an image** → profile update succeeds, the avatar is left unchanged, and the failure is recorded.
- **Unknown attributes or schemas** in requests → ignored, not rejected, unless they are required by the SCIM core schema.

## Requirements *(mandatory)*

### Functional Requirements

**Enabling and access**

- **FR-001**: Workspace admins MUST be able to turn Directory sync on and off in **Settings → Authentication**. It is available on Business and Enterprise plans on cloud (behind a staged-rollout flag until GA) and on every self-hosted install unless the operator disables it with a single configuration switch, in which case it is hidden entirely.
- **FR-002**: Admins MUST be able to grant and revoke a per-person "Allow managing directory sync" permission from **Settings → Members**. A person with it (directory manager) MUST be able to use **Settings → Directory sync** and nothing else beyond their own role.
- **FR-003**: Admins and directory managers MUST be able to choose the IdP (Okta, Entra ID, JumpCloud, OneLogin, Other), which sets the setup help text and the "Managed by" label.
- **FR-004**: Admins and directory managers MUST be able to generate or rotate the connection token. The token MUST be shown only once, together with the base URL, each with a copy action. Only a one-way fingerprint of the token is kept. After rotation, the previous token MUST keep working for one hour and then stop.
- **FR-005**: Turning Directory sync off MUST revoke all tokens immediately, stop all processing, and make directory-managed fields editable again without changing any account.
- **FR-006**: The **Overview** tab MUST show people provisioned, groups, time of the last request, and errors in the last 24 hours.

**SCIM protocol**

- **FR-007**: The system MUST provide one SCIM 2.0 base URL for all workspaces; the workspace is determined only by the bearer token.
- **FR-008**: The system MUST support SCIM 2.0 `Users` and `Groups` resources with read by id, list (with `filter`, `startIndex`, `count`, `attributes`), create, full replace, partial update and delete, plus the service provider configuration, resource types and schemas discovery endpoints. Errors MUST use the SCIM error format.
- **FR-009**: The system MUST support the filters `userName eq`, `externalId eq`, `emails[type eq "work"].value eq`, `id eq` and, for groups, `displayName eq`, and return `invalidFilter` for any other filter.
- **FR-010**: The system MUST accept the documented IdP behaviors: string booleans (`"true"`/`"false"`), PATCH operations with no `path` and an object `value`, emails without `type` (first is primary), full replacements used for every change including deactivation, and a `password` attribute, which MUST be ignored and never stored or logged.
- **FR-011**: Requests MUST be limited to 50 per second per token; excess requests receive SCIM `429`.
- **FR-012**: Every write MUST be applied completely before the response is sent, so the response shows the final state; a failed write MUST leave no partial change.
- **FR-013**: All SCIM reads, lookups and writes MUST be scoped to the connected workspace. Ids, `userName` and other filters MUST NOT return or accept accounts or groups from any other workspace.

**People**

- **FR-014**: Creating a person MUST first look for an account in the workspace with the same email, case-insensitively, and link it (set external identifier, mark directory-managed) instead of creating a second account.
- **FR-015**: `userName` and the primary email MUST be the same address; that address is the account email.
- **FR-016**: Name (`name.formatted`, or given plus family name), title and photo MUST update the person's profile. Photos are imported the way SSO avatars are today. Title MUST be shown on the person's profile.
- **FR-017**: An email change from the directory MUST update the account email immediately, send "Your Outline sign-in email changed" to the new address, and send a notice to the previous address.
- **FR-018**: Deactivation (`active: false`, delete request, or unassignment) MUST suspend the account and never delete the account or its content. `active: true` on a suspended directory-managed account MUST unsuspend it.
- **FR-019**: Suspension through the directory MUST immediately end all web sessions and live editing connections, and MUST make the person's API keys and connected-app authorizations stop working immediately, as for any suspended person.
- **FR-020**: When the directory suspends a person who owns API keys or connected-app authorizations, workspace admins MUST receive a notice listing them so integrations can be recreated under another owner.
- **FR-021**: Directory-managed people's name, email and role MUST be read-only in **Settings → Members** and show a "Managed by <IdP>" badge to admins and directory managers. Other members do not see the badge.

**Roles**

- **FR-022**: A directory-managed person's role MUST be decided in this order: the `role` attribute in the Outline extension schema if sent; otherwise the highest role mapped from the IdP groups they belong to; otherwise the default role. Allowed values are `admin`, `member`, `viewer`, `guest`. The default role starts as Member.
- **FR-023**: Changing the default role or mapping MUST re-evaluate every directory-managed person's role within one minute.
- **FR-024**: A setting "Directory may assign the Admin role", off by default and changeable only by admins, MUST control whether the directory can grant the Admin role or demote, suspend, or change the email or name of an account that is currently an Admin. While it is off, such changes are refused and directory managers cannot choose Admin as a mapped or default role.
- **FR-025**: No directory change may leave the workspace without at least one active Admin.

**Groups**

- **FR-026**: Pushed groups MUST become Outline groups with the IdP's display name (truncated to 255 characters) and stay linked to the IdP's group identifier. Membership changes MUST apply immediately and atomically, including requests with up to 1,000 members.
- **FR-027**: Directory-created groups MUST NOT be renamed or have their membership edited in Outline while the connection is active.
- **FR-028**: Deleting a group through SCIM MUST remove the Outline group and its memberships, but not any content.

**Welcome messages**

- **FR-029**: When the directory creates or reactivates an account, the person MUST receive a welcome email with a **Get started** button from the workspace's usual sender.
- **FR-030**: For a person who has never signed in, **Get started** MUST sign them in directly (no password, no sign-in method choice) and open their home page, including in SSO-only workspaces. It MUST work repeatedly, on any device, for 7 days.
- **FR-031**: A **Get started** link MUST stop signing the person in once any of these happen: 7 days pass, the person is suspended, their email changes, or they complete their first sign-in through a regular sign-in method. A link that no longer signs in MUST lead to the normal sign-in page.
- **FR-032**: For a person who has signed in before (for example on reactivation), the welcome button MUST lead to the normal sign-in page rather than signing them in directly.

**Several workspaces**

- **FR-033**: Admins of two workspaces MUST be able to link them for directory propagation, and the link takes effect only after an admin of each workspace confirms it. Either side can remove it at any time. Directory managers cannot create or confirm links.
- **FR-034**: Deactivation, reactivation and profile changes (name, email, title, photo) made by a workspace's directory MUST also apply to the account with the same email in each linked workspace that also lists the person's email domain in its allowed domains. Admin protection (FR-024, FR-025) of the receiving workspace applies.
- **FR-035**: Role and group changes MUST only affect the connected workspace.

**Sync log**

- **FR-036**: Every SCIM request MUST be recorded with time, method, path, query, response status, duration, request headers, request body and response body, without slowing the response to the IdP.
- **FR-037**: Before storing, the `Authorization` header, cookies, any other credential-like header and any `password` values MUST be redacted. All other content is stored as received.
- **FR-038**: Admins and directory managers MUST be able to view the log in **Settings → Directory sync → Log**, filter it by status, method, resource, and by email or external identifier anywhere in the request, open an entry, and download the filtered entries as JSON in the shape shown on screen.
- **FR-039**: Log entries MUST be deleted after 30 days.

**Audit and observability**

- **FR-040**: Changes made by the directory MUST be recorded in the workspace's audit events as made by "Directory sync" (no human actor), with the source and connection identified. Token generation, mapping changes, permission grants, linking and enabling/disabling MUST be recorded with the acting person.
- **FR-041**: The system MUST make available operational measures of SCIM requests by status and IdP, latency, list-response reuse, and time from deactivation request to suspension.

**Performance**

- **FR-042**: Repeated identical list queries from IdPs MUST be answered from a short-lived per-workspace cache. Any change to people or groups in that workspace, from any source, MUST make cached list results for that resource type stale immediately. Reads by id MUST always reflect current data.

### Key Entities

- **Directory connection**: One per workspace. The chosen IdP, the current token fingerprint, the previous token fingerprint and when it expires, default role, role mapping (IdP group → role), "Directory may assign the Admin role" setting, who created it, time of last request, enabled/disabled state.
- **Directory-managed person**: An existing workspace account with added external identifier (unique within the workspace), directory-managed marker, and title. Suspension fields record "Suspended by <IdP>".
- **Directory manager permission**: A per-person grant that allows managing the workspace's directory connection.
- **Directory group link**: The existing link between an Outline group and an external group, extended to record which directory connection created it.
- **Workspace link**: A mutual, admin-confirmed relationship between two workspaces that allows directory propagation of suspension and profile changes.
- **Sync log entry**: One SCIM request and response for a workspace connection: time, method, path, query, status, duration, redacted headers, redacted request body, response body. Kept 30 days.
- **Welcome sign-in link**: A time-limited (7 days), reusable sign-in link tied to one person and invalidated by suspension, email change or first regular sign-in.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Median time from an IdP deactivation request to the person losing all access (web, editing, API keys, connected apps) is under 5 seconds; 99th percentile under 60 seconds.
- **SC-002**: Okta, Entra ID, JumpCloud and OneLogin each pass their published SCIM test suites against Outline with no custom configuration before GA.
- **SC-003**: A directory of 9,000 people checked by the IdP every 40 minutes (about 3.75 lookups per second all day, with bursts of 25 per second) is served with no failed IdP sync cycles and no visible slowdown for people using Outline.
- **SC-004**: A new person provisioned in an SSO-only workspace can be signed in and on their home page within 1 minute of opening their welcome email, on at least three devices during the first 7 days.
- **SC-005**: A directory manager can find the log entry for a failed IdP request and download it within 2 minutes, without admin rights.
- **SC-006**: 30% of Business and Enterprise workspaces with more than 100 members connect a directory within 90 days of GA.
- **SC-007**: `offboarding` support tickets drop 60% quarter over quarter after GA.
- **SC-008**: Zero cases where a directory change affects a workspace other than the connected one or an admin-confirmed linked workspace, and zero log entries containing a token or password in clear text (verified by audit before GA).
- **SC-009**: Role mapping changes are reflected on every directory-managed person within 1 minute for workspaces of up to 10,000 people.

## Assumptions

Decisions taken where the PRD was open, ambiguous, or in tension with its own goals or with security. No reviewer was available, so each is recorded here for review.

- **Cross-workspace scope requires mutual opt-in (changes PRD §8.4, FR-21, FR-22).** Allowed domains in Outline are not verified, so any workspace admin can list any company's domain. Using shared allowed domains alone would let one workspace's token suspend people, or change their email, in an unrelated workspace, and an email change sends a sign-in message to the new address (account takeover). Propagation therefore also requires an admin-confirmed link on both sides (FR-033, FR-034). The shared-domain condition is kept as an additional filter.
- **SCIM lookups and ids are scoped to the connected workspace (changes FR-22).** Returning another workspace's account to a `userName eq` lookup would make the IdP believe the person already exists and never create them in the connected workspace, and accepting foreign ids lets one token edit another workspace. Okta keeps the id it got when it matched an account, and matching (FR-014) is always in the connected workspace, so that id is always local.
- **API keys and connected apps stop immediately (replaces FR-20's 14-day handover).** FR-20 conflicts with G2 ("lose all access — web sessions, API keys and connected apps — within 60 seconds") and with today's behavior for suspended people. Leavers keeping API access for 14 days is the exact risk this feature exists to remove. Admins get a notice of affected integrations instead (FR-020). A handover window can be reconsidered as an explicit, admin-enabled option later.
- **Directory managers are not admin-equivalent.** A directory manager holds the token and edits mapping, so without a guard they could make themselves Admin. Admin grants and changes to existing Admins via the directory require the admin-only "Directory may assign the Admin role" setting (FR-024), and the last active Admin is protected (FR-025). Arcadia enables the setting once to get "admin only via `Outline-Admins`".
- **The welcome link only signs in people who have never signed in (narrows FR-16–FR-18).** A reusable 7-day direct sign-in link bypasses SSO and its multi-factor checks. It is limited to first access and invalidated by suspension, email change or first regular sign-in. On email change, the message to the new address signs in directly only for people who have never signed in, and the old address is also told, so a directory-side email change cannot silently take over an established account.
- **The sync log redacts credentials (narrows §8.6 "stored as received").** Storing headers as received would store the workspace's bearer token, and Okta's `password` attribute, in plain text, readable by directory managers and attached to support tickets. They are redacted; everything else is stored as received.
- **The list cache is per workspace and invalidated by any change (corrects §8.5).** The PRD's cache key had no workspace, which would serve one workspace's people to another, and it was invalidated only by SCIM writes, which would return stale results after SSO sign-ins or admin changes.
- **Directory sync tokens belong to the workspace connection**, not the person who generated them, so suspending a directory manager does not break provisioning.
- **Open question 1 (restore memberships on reactivation)**: Outline does not restore them; the IdP's next push decides. This keeps the IdP as the source of truth.
- **Open question 2 ("Managed by" badge for members)**: shown only to admins and directory managers in settings, not on profile pages for other members.
- **Open question 3 (group names over 255 characters)**: truncated, because rejecting fails JumpCloud's whole push job; groups are matched by IdP identifier, so truncation cannot cause mismatches.
- **Open question 4 (default role on Enterprise)**: Member everywhere, as in Flow A; admins can change it.
- Admins can still suspend a directory-managed person by hand in an emergency; the IdP may later reverse it.
- Unknown attributes and extension schemas are ignored, as IdPs commonly send extras.
- SAML/OIDC sign-in, existing group sync at sign-in, and authentication providers are unchanged. Content of deprovisioned people is never deleted, there is no outbound sync, and no custom attribute mapping beyond the listed attributes.
- Setup guides for each IdP are published on the docs site, outside this repository.
- Dependencies: existing account suspension (session revocation and live-connection disconnect), existing external group links, existing avatar import, the existing email sending infrastructure, and the existing allowed domains setting.
