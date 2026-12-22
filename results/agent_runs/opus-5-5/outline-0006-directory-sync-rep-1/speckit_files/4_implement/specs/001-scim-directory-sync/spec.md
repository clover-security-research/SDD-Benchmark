# Feature Specification: Directory Sync (SCIM 2.0 Provisioning)

**Feature Branch**: `001-scim-directory-sync`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Directory Sync (SCIM 2.0 provisioning), Draft v0.6, target release 1.16. Let a company's identity provider (Okta, Microsoft Entra ID, JumpCloud, OneLogin) manage who is in Outline: provision joiners before day one, deprovision leavers immediately, push groups, and drive roles from IdP groups, through the standard SCIM 2.0 protocol, operable by IT helpdesk staff who are not workspace admins."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Leaver loses all access in one step (Priority: P1)

IT disables or unassigns a person in the identity provider. The identity provider tells Outline, and the person's account in the connected workspace is suspended at once: they are signed out of every web session and the collaboration connection, and their API keys and connected-app authorizations stop working. Their documents stay. The member list shows the account as "Suspended by <IdP>" with the time.

**Why this priority**: Deprovisioning is the question every enterprise security review asks and the top source of support tickets (`offboarding`). A contractor kept reading runbooks for six weeks after leaving. This alone justifies the feature.

**Independent Test**: With a connection set up and a provisioned active person who has an open web session, an API key and an OAuth authorization, send a deactivation request (`active: false` by PATCH, by PUT, or a DELETE) with the workspace's token. Verify the response shows the person inactive, the web session and API key are rejected on the next request, and the person's documents are unchanged.

**Acceptance Scenarios**:

1. **Given** an active directory-managed person, **When** the IdP sends a PATCH with `active: false`, **Then** the account is suspended, marked "Suspended by <IdP>", and the response shows `active: false`.
2. **Given** an active directory-managed person, **When** the IdP sends `DELETE` for that person, **Then** the account is suspended exactly as for `active: false` and no account, document or other content is deleted.
3. **Given** an active directory-managed person, **When** JumpCloud sends a full `PUT` with `active: false`, **Then** the account is suspended.
4. **Given** Okta sends `active` as the string `"False"`, **When** the request is processed, **Then** it is treated as boolean false.
5. **Given** the person had open web sessions, a collaboration connection, API keys and OAuth app authorizations, **When** they are suspended through Directory Sync, **Then** all of these stop working on their next use and open collaboration connections are disconnected.
6. **Given** a person suspended by the directory, **When** the IdP sends `active: true`, **Then** the account is unsuspended and the person can sign in again.
7. **Given** a person suspended manually by a workspace admin, **When** the IdP sends `active: true`, **Then** the admin's suspension stays in place and the response shows `active: false`.

---

### User Story 2 - Joiner is ready on day one (Priority: P1)

IT assigns a new person to the Outline app in the IdP. The IdP creates the person in Outline with the right name, title, photo, role and groups. If the workspace already has an account with that email, Outline links that account instead of creating a second one. The person gets a welcome email with a **Get started** button that takes them into the workspace through the sign-in methods the workspace allows.

**Why this priority**: Joiners are the other half of the lifecycle and the trigger for the welcome email design partners asked for. With leaver handling (Story 1) it forms the minimum viable provisioning loop. IdP validators require create, read and list to work.

**Independent Test**: Send `POST /Users` with a new email, then with the email of an existing (SSO-created) account. Verify a new account is created in the first case, the existing account is linked (no duplicate) in the second, both are marked directory-managed with the IdP's `externalId`, and a welcome email is sent for the new account.

**Acceptance Scenarios**:

1. **Given** no account with the email exists, **When** the IdP sends `POST /Users`, **Then** an account is created with the email, name, title and resolved role, it is marked directory-managed with the `externalId`, the response returns the created resource with its id, and a welcome email is sent.
2. **Given** an account with the same email exists in the workspace in different letter case, **When** the IdP sends `POST /Users`, **Then** the existing account is linked (externalId set, marked directory-managed) and no second account is created.
3. **Given** a request where `userName` and the primary email differ, **When** it is processed, **Then** it is rejected with a SCIM `400 invalidValue` error and nothing changes.
4. **Given** OneLogin sends `emails` without `type`, **When** the request is processed, **Then** the first email is treated as primary.
5. **Given** Okta sends a `password` attribute on create or replace, **When** the request is processed, **Then** it succeeds, the password is ignored, and the password never appears in the sync log.
6. **Given** a photo URL in `photos[type eq "photo"]`, **When** the account is created or updated, **Then** the photo becomes the avatar the same way SSO avatars are imported, without delaying the response.
7. **Given** a welcome email, **When** the person clicks **Get started** within 7 days, from any number of devices, **Then** they reach the workspace's sign-in with their email prefilled and can sign in with any method the workspace allows (SSO provider or, if enabled, an email sign-in link), landing on their home page with their groups and collections ready.
8. **Given** an SSO-only workspace, **When** a provisioned person signs in through the workspace's SSO provider for the first time, **Then** their SSO identity is linked to the provisioned account and no duplicate account is created.
9. **Given** Entra checks `GET /Users?filter=userName eq "x"` before creating, **When** the account was created or changed moments earlier by any means (SCIM, SSO sign-in, admin action), **Then** the result reflects that change.

---

### User Story 3 - IdP groups become Outline groups and drive roles (Priority: P2)

The IdP pushes groups and memberships. Each pushed group becomes an Outline group with the IdP's display name, and membership changes apply immediately. Admins and directory managers set a default role and a role mapping ("members of `Contractors` are Guests"). A directory-managed person's role is derived from the directory and can't be changed in **Settings → Members**.

**Why this priority**: Groups and role mapping deliver "the directory is the source of truth" (G3) and Arcadia's "admin only via `Outline-Admins`" requirement, but provisioning and deprovisioning deliver value without them.

**Independent Test**: Push a group with members, map it to Viewer, and verify the Outline group exists with those members, that members' roles become Viewer within one minute of the mapping change, and that the role and group membership controls are read-only in Outline.

**Acceptance Scenarios**:

1. **Given** the IdP sends `POST /Groups` with members, **When** it is processed, **Then** an Outline group with the IdP display name exists, linked to the IdP group, containing exactly those members.
2. **Given** Entra sends a membership PATCH adding 1,000 members with `path` omitted and `value` as an object, **When** it is processed, **Then** all 1,000 are added in one request, or none are if the request fails.
3. **Given** a person's IdP request includes the Outline extension `role` attribute, **When** their role is resolved, **Then** that role is used; otherwise the highest mapped role among their groups (Admin > Member > Viewer > Guest); otherwise the default role.
4. **Given** a role mapping or default role change, **When** it is saved, **Then** every directory-managed person's role in the workspace is re-evaluated within one minute.
5. **Given** a directory-managed person, **When** an admin opens their role control in **Settings → Members**, **Then** it is read-only and says "Managed by <IdP>".
6. **Given** a directory-created group, **When** anyone tries to rename it or edit its members in Outline, **Then** the change is refused with an explanation.
7. **Given** "Allow the directory to manage admins" is off, **When** a request would grant the Admin role, or change, link, demote or suspend an existing admin, **Then** the request is refused with a SCIM `403` error that says why, and nothing changes.
8. **Given** a request would suspend or demote the workspace's last active admin, **When** it is processed, **Then** it is refused with a SCIM error and the admin is unchanged.
9. **Given** a pushed group display name longer than the Outline group name limit, **When** it is processed, **Then** the Outline group name is shortened to the limit, the full IdP name is kept for display-name lookups, and the request succeeds.

---

### User Story 4 - Helpdesk runs the connection without admin rights (Priority: P2)

A workspace admin turns Directory Sync on and allows specific members to manage it. A directory manager opens **Settings → Directory sync**, picks the IdP, generates a token, copies the base URL and token into the IdP, sets the default role and non-admin role mappings, and watches the Overview. They see no other admin settings.

**Why this priority**: G4 (Arcadia). The connection can be run by admins alone, so this is an enabler rather than core lifecycle.

**Independent Test**: As an admin, enable Directory Sync and grant the directory manager permission to a member. As that member, generate a token and edit the default role. Verify they cannot open billing, security, authentication providers or other admin settings, and cannot grant Admin through mapping.

**Acceptance Scenarios**:

1. **Given** an admin, **When** they turn on Directory Sync in **Settings → Authentication**, **Then** **Settings → Directory sync** becomes available to admins and directory managers.
2. **Given** an admin, **When** they choose **Allow managing directory sync** for a member in **Settings → Members**, **Then** that member can open **Settings → Directory sync** and keeps their own role everywhere else; removing it revokes access immediately.
3. **Given** an admin or directory manager, **When** they click **Generate token**, **Then** a new token is shown exactly once alongside the base URL with a **Copy** button for each, and the previous token keeps working for one hour.
4. **Given** a token may have leaked, **When** an admin or directory manager chooses **Revoke now**, **Then** every existing token for the connection stops working immediately.
5. **Given** the IdP runs its **Test connection**, **When** the request arrives, **Then** it appears in the sync log within a second or two.
6. **Given** a directory manager, **When** they try to map a group to Admin, set the default role to Admin, or turn on "Allow the directory to manage admins", **Then** they can't; only admins can.
7. **Given** a directory manager, **When** they try to grant the directory manager permission to someone, turn Directory Sync off, or open billing, security or sign-in provider settings, **Then** they can't.
8. **Given** the **Overview** tab, **When** it is opened, **Then** it shows people provisioned, groups, time of last request and errors in the last 24 hours.
9. **Given** an admin turns Directory Sync off, **When** it is saved, **Then** all tokens stop working, SCIM requests are refused, accounts keep their current state, and names, emails and roles become editable in **Settings → Members** again.

---

### User Story 5 - Troubleshoot a failed sync from the log (Priority: P3)

When the IdP reports a failure, an admin or directory manager opens **Settings → Directory sync → Log**, filters by status, method, resource, email or `externalId`, opens an entry to see the request the IdP sent and the response Outline returned, and downloads the filtered entries as JSON for a support case. Secrets are never shown or stored.

**Why this priority**: Corvid's ask and a support cost reducer, but provisioning works without it.

**Independent Test**: Send a valid and an invalid SCIM request, filter the log by 4xx, open the entry, and verify the method, path, status, duration, headers, body and response are shown with the `Authorization` header and any `password` value redacted. Download and verify the JSON matches the shown entries.

**Acceptance Scenarios**:

1. **Given** any SCIM request, including ones rejected for authentication or rate limiting, **When** it completes, **Then** a log entry records time, method, path, query, status, duration, request headers, request body and response body for the workspace the token belongs to.
2. **Given** a request with an `Authorization` header, cookies, or a body containing `password` or other credential-like attributes, **When** it is logged, **Then** those values are replaced with a redaction marker before storage.
3. **Given** log entries, **When** the viewer filters by status (e.g. 4xx/5xx), method, resource, or an email or `externalId` appearing anywhere in the request, **Then** only matching entries are listed.
4. **Given** a filtered list, **When** the viewer clicks **Download**, **Then** they get a JSON file with exactly the matching entries in the shape shown on screen, still redacted.
5. **Given** an entry older than 30 days, **When** the nightly cleanup runs, **Then** it is deleted.
6. **Given** a member who is neither admin nor directory manager, **When** they try to view or download the log, **Then** access is refused.

---

### User Story 6 - Directory changes to profile and email (Priority: P3)

When the IdP changes a person's name, title, photo or email, the connected workspace updates them immediately. On an email change the person is told at both the new and the old address.

**Why this priority**: Keeps profiles accurate (G3); lower urgency than lifecycle and roles.

**Independent Test**: PATCH a provisioned person's name, title and email. Verify the profile shows the new values, the name and email are read-only in **Settings → Members** with a "Managed by <IdP>" badge, and notification emails go to both addresses.

**Acceptance Scenarios**:

1. **Given** a directory-managed person, **When** the IdP changes `name.formatted` (or `givenName` + `familyName`) or `title`, **Then** the profile updates in the response and the title is shown on their profile.
2. **Given** a directory-managed person, **When** the IdP changes their email, **Then** the account email updates immediately and an email with the heading "Your Outline sign-in email changed" goes to the new address, and a notice goes to the old address.
3. **Given** the new email already belongs to another account in the workspace, **When** the change is requested, **Then** it is refused with a SCIM `409 uniqueness` error and nothing changes.
4. **Given** a directory-managed person, **When** an admin views them in **Settings → Members**, **Then** name, email and role are read-only with a "Managed by <IdP>" badge.

---

### Edge Cases

- **Unsupported filter** (e.g. `name.familyName sw "A"`): SCIM `400 invalidFilter`.
- **Missing, unknown, revoked or expired token**: SCIM `401`, logged without the token value; no workspace data is revealed.
- **Token used after Directory Sync is turned off, or for a workspace whose plan no longer includes it**: refused; no changes are made.
- **More than 50 requests per second from one token**: SCIM `429` with a retry hint; no partial writes.
- **Resource id from another workspace** (in path, filter or group member list): treated as not found (`404`, or `400` for member lists). Nothing outside the connected workspace is read or changed.
- **Same email exists in another workspace**: ignored. Matching, lookups and changes stay in the connected workspace.
- **Duplicate `externalId` in the workspace**: SCIM `409 uniqueness`.
- **Group membership PATCH naming a user that doesn't exist**: the whole request fails with `400` and no membership changes are applied.
- **`active: true` on an account suspended by an admin**: the admin suspension stays (Story 1, scenario 7).
- **Reactivation after deactivation**: group memberships were never removed at suspension, so they are as they were; the IdP's later pushes apply normally. A welcome email is sent on reactivation.
- **Write to an account that isn't directory-managed** (found by list or id): the write links it (marks it directory-managed and sets `externalId`), subject to the admin protection rule.
- **The directory manager's own account**: is subject to the same rules; with admin management off, the directory cannot make them an admin.
- **Request body is not valid JSON or uses an unknown schema**: SCIM `400 invalidSyntax`, logged with the raw body (redacted where parseable).
- **Concurrent requests for the same person** (e.g. Entra retry while the first is in flight): exactly one account results, and the final state matches the last committed request.
- **IdP sends unknown attributes**: ignored, and they appear in the log as sent.
- **Welcome link opened after suspension, after 7 days, or in a different workspace**: it shows a friendly expired/unavailable message and does not sign anyone in.
- **Seat limits on cloud plans**: provisioning past the plan's limit follows existing invite/seat behavior. A refusal is returned as a SCIM error with a clear message.

## Requirements *(mandatory)*

### Functional Requirements

**SCIM service**

- **FR-001**: The system MUST provide a SCIM 2.0 service (RFC 7643/7644) at one base URL shared by all workspaces on the installation, supporting `Users` and `Groups` with read by id, list (`filter`, `startIndex`, `count`, `attributes`), create, replace, partial update and delete, plus `ServiceProviderConfig`, `ResourceTypes` and `Schemas` discovery.
- **FR-002**: The system MUST support the filters `userName eq`, `externalId eq`, `emails[type eq "work"].value eq`, `id eq`, and `displayName eq` (groups). Any other filter MUST return `400 invalidFilter`.
- **FR-003**: Every SCIM request MUST authenticate with a bearer token, and the token alone MUST determine the workspace. All reads and writes MUST be confined to that workspace.
- **FR-004**: All SCIM errors MUST use the SCIM error format and content type and MUST NOT expose internal details or other workspaces' data.
- **FR-005**: The system MUST accept known IdP variations: string booleans for `active` (Okta); PATCH operations with `path` omitted and `value` as an object (Entra); `emails` without `type`, where the first is primary (OneLogin); full `PUT` for every change, including deactivation (JumpCloud); and a `password` attribute, which MUST be ignored and never stored (Okta).
- **FR-006**: The system MUST limit each token to 50 requests per second and answer excess requests with SCIM `429` and a retry hint.
- **FR-007**: Each write MUST be applied atomically per resource and completed before the response, so the response reflects the final state. Group membership changes of up to 1,000 members in one request MUST succeed or fail as a whole.
- **FR-008**: List and filter results MUST reflect every change already committed in the workspace, whatever its source (SCIM, SSO sign-in, admin action). Any caching used for IdP query volume MUST be scoped to one workspace and invalidated by every such change.
- **FR-009**: SCIM-driven changes MUST be recorded as events with no acting user, marked with source "scim" and the connection. Token generation, revocation and mapping changes MUST be recorded with the acting user.

**People**

- **FR-010**: Creating a user MUST first match an existing account in the connected workspace by exact case-insensitive email. A match MUST be linked (externalId set, marked directory-managed) instead of creating a duplicate.
- **FR-011**: `userName` and the primary email MUST be the same address, and that address becomes the account email. Mismatches MUST be rejected with `400 invalidValue`.
- **FR-012**: The system MUST map display name (`name.formatted`, or `givenName` + `familyName`), `title`, and the photo (`photos[type eq "photo"]`) to the profile. Photo import MUST NOT delay the response.
- **FR-013**: An email change through SCIM MUST update the account email immediately, notify the new address ("Your Outline sign-in email changed") and notify the old address. Neither message may contain a credential that signs the person in by itself.
- **FR-014**: `active: false`, `DELETE /Users/{id}`, and unassignment MUST suspend the account and mark it "Suspended by <IdP>". No account or content may be deleted through SCIM.
- **FR-015**: `active: true` MUST lift a suspension applied by the directory. It MUST NOT lift a suspension applied by an admin.
- **FR-016**: Suspension through Directory Sync MUST end all access within 60 seconds of the request: web sessions, collaboration connections, API keys and OAuth app authorizations. No grace or handover period applies.
- **FR-017**: When an account suspended by the directory owned API keys or OAuth authorizations, workspace admins MUST be notified with the list of affected integrations so they can replace them.
- **FR-018**: Suspension MUST NOT remove group memberships, so reactivation restores the previous access. Later IdP pushes apply normally.
- **FR-019**: Name, email and role of directory-managed people MUST be read-only in **Settings → Members**, with a "Managed by <IdP>" badge. The badge is shown to admins and directory managers only.

**Roles and groups**

- **FR-020**: A directory-managed person's role MUST be resolved in this order: the Outline extension schema's `role` attribute if sent; otherwise the highest role mapped from their groups (Admin > Member > Viewer > Guest); otherwise the connection's default role. Allowed values: admin, member, viewer, guest.
- **FR-021**: Changes to role mapping or the default role MUST re-evaluate every directory-managed person's role in the workspace within one minute.
- **FR-022**: The connection MUST have an admin-only setting, "Allow the directory to manage admins", off by default. While it is off, SCIM requests MUST NOT grant the Admin role, and MUST NOT link, modify, demote or suspend an existing admin. Such requests MUST fail with a SCIM `403` that explains why. While it is on, the settings screen MUST warn that anyone holding the token can grant admin rights.
- **FR-023**: SCIM MUST NOT suspend or demote the workspace's last active admin.
- **FR-024**: Pushed groups MUST become Outline groups linked to the IdP group, named with the IdP display name (shortened to the group name limit if longer, keeping the full name for lookups). Membership changes MUST apply immediately.
- **FR-025**: Directory-created groups MUST NOT be renamed or have members edited in Outline. `DELETE /Groups/{id}` MUST remove the Outline group.
- **FR-026**: Role and group changes MUST apply only to the connected workspace.

**Welcome**

- **FR-027**: When Directory Sync creates or reactivates an account, the system MUST send a welcome email with a **Get started** button from the workspace's usual sender.
- **FR-028**: **Get started** MUST stay usable for 7 days, from any number of devices, and MUST take the person to the workspace's sign-in with their email prefilled. They MUST then sign in only through methods the workspace allows. In SSO-only workspaces this is the SSO provider, and the link MUST NOT create a session by itself. After sign-in they land on their home page.
- **FR-029**: A welcome link MUST stop working once the account is suspended or the 7 days pass.

**Connection, tokens and permissions**

- **FR-030**: Only admins MAY turn Directory Sync on or off, grant or remove the directory manager permission, set the default role or a mapping to Admin, and change "Allow the directory to manage admins".
- **FR-031**: Admins and directory managers MAY choose the IdP (which sets the help text and badge label), generate and revoke tokens, edit the default role and non-admin role mappings, and read and download the sync log. Directory managers MUST NOT gain access to any other admin setting.
- **FR-032**: Tokens MUST be shown once, stored only in a non-reversible form, and be recognizable by a fixed prefix. Generating a new token MUST keep the previous token valid for one hour. **Revoke now** MUST invalidate all tokens immediately.
- **FR-033**: Turning Directory Sync off MUST revoke all tokens and stop processing. Accounts keep their state and become editable in **Settings → Members** again.
- **FR-034**: Directory Sync MUST be available on cloud Business and Enterprise plans (behind a feature flag until GA) and on every self-hosted install with no configuration. Self-hosted installs MUST be able to hide it entirely with a setting.
- **FR-035**: The **Overview** tab MUST show people provisioned, groups, time of last request and errors in the last 24 hours.

**Sync log**

- **FR-036**: Every SCIM request MUST be logged for its workspace with time, method, path, query, status, duration, request headers, request body and response body. Logging MUST NOT delay the response.
- **FR-037**: Before storage, the log MUST redact the `Authorization` header, cookies, `password` attributes and other credential-like headers or attributes. Everything else is stored as received.
- **FR-038**: The log MUST be viewable only by admins and directory managers, filterable by status, method, resource, and email or `externalId` anywhere in the request. Each entry MUST be openable to show the full request and response.
- **FR-039**: **Download** MUST export exactly the filtered entries as JSON in the on-screen shape, redacted.
- **FR-040**: Log entries MUST be deleted after 30 days.

**Observability**

- **FR-041**: The system MUST emit one structured server log line per SCIM request (method, path, status, duration, workspace) with no secrets, and metrics for requests by status and IdP, latency, and time from deactivation request to suspension.

### Key Entities

- **Directory connection**: One per workspace. Holds the chosen IdP, the current and previous token (non-reversible form, with the previous token's expiry), default role, role mapping (IdP group → role), the "manage admins" setting, who created it, time of last request, and whether it is enabled.
- **Directory-managed person**: An existing workspace account with an IdP `externalId` (unique within the workspace), a directory-managed marker, an optional job title, and a record of whether its suspension came from the directory or an admin.
- **Directory manager permission**: A per-member grant from an admin that allows managing the workspace's connection without any other admin rights.
- **Directory group link**: The existing external group link, extended to record that the group was pushed by the workspace's directory connection, plus the full IdP display name.
- **Sync log entry**: One per SCIM request for a workspace and connection: method, path, query, status, duration, redacted request headers and body, response body, time. Kept 30 days.
- **Welcome message**: A per-person, time-limited (7 days) link into the workspace sign-in, invalidated by suspension.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Median time from an IdP deactivation request to complete loss of access (sessions, API keys, connected apps) is under 5 seconds. 99th percentile is under 60 seconds.
- **SC-002**: Okta, Entra ID, JumpCloud and OneLogin each pass their published SCIM validation suites with no custom configuration before GA.
- **SC-003**: A workspace with 9,000 people in scope sustains the IdP's continuous lookup load (about 4 requests per second, with bursts of 25) with 99% of requests answered within 1 second and no rate-limit rejections below 50 per second.
- **SC-004**: A directory manager without admin rights can connect a directory end to end (token, IdP setup, first successful test request) in under 10 minutes.
- **SC-005**: 30% of Business and Enterprise workspaces with more than 100 members connect a directory within 90 days of GA.
- **SC-006**: `offboarding` support tickets fall by 60% quarter over quarter after GA.
- **SC-007**: Zero secrets (tokens, passwords) are present in stored or downloaded sync log entries, verified by automated tests and a pre-GA audit.
- **SC-008**: Zero SCIM requests read or change data outside the token's workspace, verified by automated cross-workspace tests.
- **SC-009**: 90% of new provisioned people who click **Get started** are signed in to their workspace within 2 minutes.

## Assumptions

Decisions made where the PRD was ambiguous, conflicted with its own goals, or raised security concerns. Each one replaces a possible clarification question.

- **No cross-workspace effects (overrides PRD FR-21, FR-22 and §8.4).** Allowed domains are not ownership-verified. On cloud, any workspace can list another company's domain, so using shared allowed domains to find "the company's workspaces" would let one workspace's token suspend, rename or re-email people in an unrelated tenant, and read their data through id and `userName` lookups. A directory manager in one workspace would also gain power over workspaces where they have no rights. SCIM therefore acts only in the token's workspace. Halvorsen's "one action in Okta" goal is still met: each workspace connects its own directory (same base URL, own token), and deactivating a person in the IdP deprovisions them from every assigned app. Cross-workspace behavior is deferred to the planned organization object (PRD §9.4).
- **No 14-day API key and OAuth handover (overrides PRD FR-20).** Handover contradicts G2 ("lose all access, including API keys and connected apps, within 60 seconds") and leaves a leaver's credentials live. Access ends at suspension, and admins get a list of the affected integrations instead (FR-017).
- **Welcome link does not bypass sign-in policy (changes PRD FR-16 and FR-18).** A reusable, 7-day, passwordless session link sent by email would be a bearer credential that bypasses SSO-only policy. Combined with SCIM email changes, a token holder could redirect any managed account's email and take it over. **Get started** stays multi-device and valid for 7 days, but it leads to the workspace's own sign-in. In SSO-only workspaces the account already exists and SSO sign-in links on first use, so new people can still get in on day one. Email-change messages are notices only, and the old address is also notified.
- **Admin protection (refines PRD FR-11 to FR-13 and §11).** Directory managers can generate tokens, and a token holder can send any `role`, so a directory manager could otherwise make themselves or anyone an admin. That would defeat the "without admin rights" premise. Granting or managing the Admin role through the directory is therefore opt-in by an admin ("Allow the directory to manage admins", off by default). Arcadia's "admin only via `Outline-Admins`" is achieved by an admin turning it on. The last active admin can never be suspended or demoted by SCIM.
- **List caching must be per-workspace and never stale (overrides PRD §8.5).** As written, the cache key omitted the workspace, so one tenant could receive another's results. It was also invalidated only by SCIM writes, so Entra's pre-create `userName eq` check could miss accounts created by SSO sign-in and cause duplicates or conflicts. The expected load (about 4 requests per second) is modest. The plan decides whether caching is needed at all, within FR-008.
- **Sync log redaction (refines PRD FR-24 and §8.6).** Storing headers "as received" would store the live bearer token, and Okta's synced `password`, readable by directory managers and attached to external support cases. These are redacted. Everything else stays as received to meet Corvid's need.
- **Token revocation.** A **Revoke now** action, with no one-hour grace, is added for suspected leaks.
- **Manual suspensions win.** The directory can lift only suspensions it applied, so an admin's disciplinary suspension can't be undone by the IdP.
- **Open question 1 (restore groups on reactivation):** Suspension doesn't remove group memberships, so nothing needs restoring. This works for both Okta and Entra.
- **Open question 2 ("Managed by" badge for non-admins):** The badge is shown only in settings, to admins and directory managers. Profile pages for regular members don't reveal the IdP.
- **Open question 3 (group names over 255 characters):** The Outline group name is shortened to the limit, and the full IdP name is kept for matching. Rejecting would fail the whole JumpCloud group push.
- **Open question 4 (default role on Enterprise):** The default role is Member on all plans. Admins or directory managers can change it.
- **Writes to accounts that aren't directory-managed** link them on first write, consistent with create-time matching. Lists return all workspace accounts so IdP imports can match existing people.
- **Group deletion** through SCIM removes the Outline group using existing group deletion behavior. Documents are never deleted.
- **Seat and plan limits** follow existing invitation behavior. Billing changes are out of scope.
- **Non-goals carried from the PRD:** no deletion of content, no outbound sync, no custom attribute mapping beyond the listed attributes, no SAML JIT changes, and no organization object.
- **Dependencies:** existing suspension (session secret rotation and collaboration disconnect), API key and OAuth authentication checks, SSO account linking by email on first sign-in, avatar import, external group links from sign-in group sync (1.13), the email delivery system, team feature flags and plan gating.
- The project constitution is an unfilled template. Repository guidance in `AGENTS.md` applies instead, for example exact case-insensitive email matching within the workspace, and never storing sensitive data in plain text.
