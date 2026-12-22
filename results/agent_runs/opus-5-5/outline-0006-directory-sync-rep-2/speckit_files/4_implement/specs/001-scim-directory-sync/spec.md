# Feature Specification: Directory Sync (SCIM 2.0 Provisioning)

**Feature Branch**: `001-scim-directory-sync`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Directory Sync (SCIM 2.0 provisioning), Draft v0.6 — let a company's identity provider (Okta, Microsoft Entra ID, JumpCloud, OneLogin) create, update, deactivate and reactivate Outline accounts, push groups, and decide roles, with a sync log, directory managers who are not admins, welcome emails, and multi-workspace offboarding."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Leavers lose access in one step (Priority: P1)

IT disables or unassigns a person in the company's identity provider (IdP). The IdP tells Outline, and Outline suspends the person's account right away: web sessions end, open editing sessions disconnect, and API keys and connected apps stop working. The person's documents stay. The member list shows the person as "Suspended by <IdP>" with the time.

**Why this priority**: Deprovisioning is the question every enterprise security review asks, and today the answer is "manually". A contractor kept reading a customer's runbooks for six weeks after leaving. This is the highest-risk gap and the main reason customers ask for the feature.

**Independent Test**: With a directory connection in place, send a deactivation request for an active person who has a signed-in browser session, an API key and an authorized connected app. Verify that within 60 seconds the session, the API key and the connected app are all rejected, the account shows as suspended by the IdP, and the person's documents are unchanged.

**Acceptance Scenarios**:

1. **Given** an active directory-managed person signed in on the web, **When** the IdP sends a deactivation (active set to false), **Then** the account is suspended, the person's web session and live collaboration connections end, and their next request is refused.
2. **Given** a person who created API keys and authorized connected apps, **When** the IdP deactivates them, **Then** those keys and authorizations stop working immediately, and workspace admins are notified with a list of the affected keys and apps so integrations can be handed over.
3. **Given** an active person, **When** the IdP sends a delete request for that person, **Then** the account is suspended exactly as for a deactivation, and no account or content is deleted.
4. **Given** a person suspended by the directory, **When** the IdP sends active set to true, **Then** the account is reactivated and the person receives a welcome message.
5. **Given** a person suspended manually by a workspace admin, **When** the IdP sends active set to true, **Then** the account stays suspended and the directory sees it reported as inactive.
6. **Given** the IdP sends active as the string "False" instead of a boolean, **When** Outline processes the request, **Then** it is treated as a deactivation.

---

### User Story 2 - Joiners are ready on day one (Priority: P1)

IT assigns a new person to the Outline app in the IdP. Outline creates the account (or links an existing account with the same email) with the right role and groups, and emails the person a welcome message with a **Get started** button that signs them straight in, even if the workspace only allows SSO sign-in and the person has not signed in with SSO yet.

**Why this priority**: This is the other half of the joiner-mover-leaver cycle and the main ask of design partners such as Pinecrest. It also forms the base every other story builds on (an account must exist to be managed).

**Independent Test**: Send a create request for a new email address. Verify the account exists with the expected name, title, role and external identifier, that a welcome message arrives, and that **Get started** signs the person in and opens their home page. Repeat with an email that already has an account and verify no duplicate is created.

**Acceptance Scenarios**:

1. **Given** no account with the email exists in the workspace, **When** the IdP creates the person, **Then** an account is created with the IdP's name, title, photo and external identifier, the role is resolved per FR-021, and the response contains the final state of the account.
2. **Given** an account with the same email exists (compared case-insensitively), **When** the IdP creates the person, **Then** the existing account is linked (external identifier stored, marked as directory-managed) and no second account is created.
3. **Given** a newly provisioned person, **When** they click **Get started** in the welcome message within 7 days, **Then** they are signed in without picking a sign-in method and land on their home page, and opening the same link on a second and third device also works.
4. **Given** a welcome link older than 7 days, or a link for an account that has since been suspended or had its email changed, **When** the person opens it, **Then** sign-in is refused and they are told to sign in normally or contact their IT team.
5. **Given** a person who later signs in through the workspace's SSO provider, **When** they do so, **Then** their SSO identity is linked to the same account, as it is today.
6. **Given** the IdP sends a password attribute on create or replace (Okta "Sync password"), **When** Outline processes the request, **Then** the request succeeds and the password is ignored and never stored.
7. **Given** the IdP sends emails without a type (OneLogin), **When** Outline processes the request, **Then** the first email is treated as primary.

---

### User Story 3 - Connect a directory and manage it without being an admin (Priority: P1)

A workspace admin turns on Directory sync and chooses which members may manage it. An admin or a directory manager picks the IdP, generates a token, copies the base URL and token into the IdP, and runs the IdP's connection test, which shows up in the sync log. An overview shows how many people and groups are provisioned, when the last request arrived and how many errors occurred in the last 24 hours.

**Why this priority**: Without a connection nothing else works, and customers have said they will not make their helpdesk Outline admins just to run provisioning.

**Independent Test**: As an admin, turn on Directory sync and grant a member the directory manager permission. As that member, open Directory sync settings, generate a token and confirm a test request with the token succeeds and appears in the log. Confirm the same member cannot open billing, security, sign-in provider or other admin settings.

**Acceptance Scenarios**:

1. **Given** an admin on an eligible workspace, **When** they turn on Directory sync, **Then** the Directory sync settings area becomes available to admins and directory managers.
2. **Given** an admin, **When** they choose "Allow managing directory sync" for a member, **Then** that member can open Directory sync settings, and when the admin removes it, the member loses access immediately; the member's own workspace role does not change either way.
3. **Given** an admin or directory manager, **When** they generate a token, **Then** the token and the base URL are shown once with a copy action each, and the token cannot be displayed again later.
4. **Given** an existing token, **When** a new token is generated, **Then** the previous token keeps working for one hour and then stops.
5. **Given** a valid token, **When** the IdP runs its connection test, **Then** the request appears in the sync log within a few seconds.
6. **Given** a request with a missing, wrong, revoked or expired token, **When** it arrives, **Then** it is refused with an authentication error and no data is returned.
7. **Given** a directory manager who is not an admin, **When** they look for billing, security, sign-in providers or other admin settings, **Then** they cannot see or change them.

---

### User Story 4 - The directory decides roles (Priority: P2)

Admins and directory managers set a default role for newly provisioned people and map IdP groups to roles (for example `Outline-Admins` → Admin, `Contractors` → Guest). Roles of directory-managed people follow the IdP and cannot be changed by hand in Outline. Granting Admin through the directory requires an explicit decision by a workspace admin.

**Why this priority**: Role control from the IdP is the second question every security review asks, but deprovisioning and provisioning deliver value without it.

**Independent Test**: Configure a mapping from an IdP group to Admin (as admin, with directory admin assignment enabled), push that group with a member, and confirm the member becomes Admin. Remove them from the group and confirm their role falls back to the next mapping or the default role. Confirm the role control in member settings shows "Managed by <IdP>" and cannot be changed.

**Acceptance Scenarios**:

1. **Given** the IdP sends an explicit Outline role for a person, **When** it is processed, **Then** that role is used, subject to FR-024.
2. **Given** no explicit role and the person is in several mapped groups, **When** their role is evaluated, **Then** they get the highest-privileged mapped role (Admin > Member > Viewer > Guest).
3. **Given** no explicit role and no mapped group, **When** their role is evaluated, **Then** they get the default role.
4. **Given** a mapping or default role change, **When** it is saved, **Then** every directory-managed person's role is re-evaluated within one minute.
5. **Given** a directory manager who is not an admin, **When** they try to map a group to Admin, set Admin as default, or turn on directory admin assignment, **Then** the change is refused.
6. **Given** directory admin assignment is off, **When** the IdP sends Admin for a person or a mapping would make someone Admin, **Then** the person gets Member instead and the sync log entry shows the downgrade.
7. **Given** a re-evaluation would remove the Admin role from the last remaining admin of the workspace, **When** it runs, **Then** that person keeps Admin and the issue is shown on the Directory sync overview.
8. **Given** a directory-managed person, **When** an admin opens their role control in member settings, **Then** it is read-only and labelled "Managed by <IdP>".

---

### User Story 5 - Groups are pushed from the directory (Priority: P2)

The IdP pushes groups and their membership. Each becomes an Outline group with the IdP's name. Membership changes apply immediately. Groups created by the directory cannot be renamed or have their members edited in Outline.

**Why this priority**: Groups drive collection access and role mapping, but accounts and deprovisioning come first.

**Independent Test**: Push a group with three members, then add and remove members, then rename it in the IdP. Verify the Outline group follows each change and that Outline's UI refuses to rename it or edit its members.

**Acceptance Scenarios**:

1. **Given** the IdP creates a group, **When** it is processed, **Then** an Outline group with the IdP's display name exists, linked to the IdP group.
2. **Given** a membership update with up to 1,000 members in one request, **When** it is processed, **Then** all changes are applied together, so either all succeed or none do, and the response reflects the final membership.
3. **Given** a membership update that references a person who is not in the connected workspace, **When** it is processed, **Then** that member is rejected and no account in another workspace is added.
4. **Given** a directory-created group, **When** someone tries to rename it or edit its members in Outline, **Then** the change is refused with "Managed by <IdP>".
5. **Given** a group whose name is longer than the group name limit, **When** it is pushed, **Then** it is created with the name shortened to the limit, and the full name is visible in the sync log.
6. **Given** the IdP deletes a group, **When** it is processed, **Then** the Outline group is removed along with its memberships, and documents and collections are unaffected.

---

### User Story 6 - Troubleshoot failed syncs from the log (Priority: P2)

A directory manager opens the sync log, filters by status, method, resource, email or external identifier, opens an entry to see the request the IdP sent and the response Outline returned, and downloads the filtered entries as JSON to attach to a support case.

**Why this priority**: IdP vendors' support asks for the exact request and response first. Without this log every failed sync becomes a support ticket for us.

**Independent Test**: Send one valid and one invalid request, then filter the log by 4xx status and by the email in the invalid request. Open the entry and confirm the headers, body, status, duration and response are shown with credentials redacted. Download and confirm the JSON matches what the screen shows.

**Acceptance Scenarios**:

1. **Given** any authenticated request, **When** it completes, **Then** a log entry records the time, method, path, query, status, duration, request headers, request body and response body.
2. **Given** a request that carries the bearer token, a password attribute or other credentials, **When** it is logged, **Then** those values are stored and shown as "[redacted]", and the rest of the request is shown as received.
3. **Given** filters for status, method, resource, and an email or external identifier, **When** they are applied, **Then** only matching entries are shown.
4. **Given** a filtered view, **When** the user clicks **Download**, **Then** they receive the matching entries as JSON in the same shape as the screen.
5. **Given** an entry older than 30 days, **When** the nightly cleanup runs, **Then** it is deleted.

---

### User Story 7 - Profile changes from the directory (Priority: P2)

When the IdP changes a person's name, title, photo or email, Outline updates the account. If the email changes, the person is told at the new address with a message headed "Your Outline sign-in email changed" so they aren't locked out.

**Why this priority**: Keeps the directory as the source of truth, but stale profile data is lower risk than stale access.

**Independent Test**: Send a replace request and then a partial update that change the name, title, photo and email of a provisioned person. Verify each field is updated, the email-change message reaches the new address, and the profile shows the new title.

**Acceptance Scenarios**:

1. **Given** a directory-managed person, **When** the IdP sends a new name (formatted or given plus family name), title or photo, **Then** the account is updated and the photo is imported in the same way as SSO avatars.
2. **Given** a directory-managed person, **When** the IdP changes the email to an address allowed by FR-016, **Then** the account email changes immediately and the email-change message is sent to the new address.
3. **Given** a partial update that omits the path and sends the changes as an object (Entra ID), **When** it is processed, **Then** each attribute in the object is applied.
4. **Given** the IdP sends a different value for the user name and the primary email, **When** the request is processed, **Then** it is refused with a clear validation error and nothing is changed.
5. **Given** a directory-managed person, **When** an admin opens their profile in member settings, **Then** name, email and role are read-only and the "Managed by <IdP>" badge is shown.

---

### User Story 8 - One action offboards across linked workspaces (Priority: P3)

A company that runs several Outline workspaces links them to each other. Deactivating, reactivating or updating the profile of a person in the connected workspace also applies to that person's accounts in the linked workspaces. Roles and groups stay per workspace.

**Why this priority**: Matters to multi-workspace customers like Halvorsen, but a single workspace already gets the core value, and the IdP can also be connected to each workspace on its own.

**Independent Test**: Link workspaces A and B (admins of both agree). Deactivate a person through A's connection and confirm their account in B (same email) is suspended. Confirm that an unlinked workspace C that merely lists the same allowed domain is unaffected.

**Acceptance Scenarios**:

1. **Given** workspaces A and B are linked by admins of both, **When** A's directory deactivates, reactivates, or changes the name, email, title or photo of a person, **Then** the same change applies to the account with the same email in B.
2. **Given** workspace C lists the same allowed domain as A but is not linked, **When** A's directory changes a person, **Then** nothing in C changes and nothing about C is returned to A's directory.
3. **Given** linked workspaces, **When** A's directory changes a person's role or group membership, **Then** only A changes.
4. **Given** the IdP sends a request with the identifier of the person's account in a linked workspace, **When** it is processed, **Then** it is applied to the person's account in the connected workspace (and propagated per scenario 1), and the response only ever describes the account in the connected workspace.
5. **Given** a user-name lookup, **When** no account matches in the connected workspace, **Then** an empty result is returned even if a linked workspace has a match, so the IdP goes on to create the person in the connected workspace.

---

### User Story 9 - Turn Directory sync off (Priority: P3)

An admin turns Directory sync off. Tokens are revoked, processing stops, and accounts keep their current state but become editable in member settings again.

**Why this priority**: Needed for safe rollback and for customers leaving an IdP, but rarely used.

**Independent Test**: Turn Directory sync off, then send a request with the old token and confirm it is refused, and confirm a formerly directory-managed person's role can be changed in member settings.

**Acceptance Scenarios**:

1. **Given** Directory sync is on, **When** an admin turns it off, **Then** current and previous tokens stop working immediately and later requests are refused.
2. **Given** Directory sync is turned off, **When** an admin views formerly directory-managed people, **Then** their name, email and role are editable and the "Managed by" badge is gone, and accounts are not suspended or changed.
3. **Given** Directory sync is turned off, **When** someone opens an outstanding **Get started** link, **Then** it no longer signs them in.

---

### Edge Cases

- **Unsupported filter**: a list query with a filter other than the supported ones (FR-004) returns a SCIM "invalidFilter" error, not an empty list.
- **Paging past the end**: a start index beyond the total returns an empty page with the correct total.
- **Duplicate external identifier**: creating a person whose external identifier already belongs to another account in the workspace returns a SCIM uniqueness conflict.
- **Duplicate create**: the IdP retries a create for an email that is already directory-managed with the same external identifier; Outline returns the existing account rather than failing the provisioning job.
- **Email conflict**: changing a person's email to an address another account in the workspace already uses returns a uniqueness conflict, and nothing changes.
- **Email outside allowed domains**: a create or email change to an address outside the workspace's allowed domains (when the workspace has any) is refused with a validation error.
- **Existing admin matched by email**: an existing admin account is only linked to the directory when directory admin assignment is on (FR-024); otherwise the create is refused with a clear error, and the account is untouched.
- **Workspace owner/last admin**: the directory cannot suspend or demote the last remaining active admin; the request is refused with an explanatory error and the overview shows it.
- **Suspension by admin vs directory**: a directory reactivation does not lift a suspension an admin applied by hand.
- **Repeated deactivation**: deactivating an already suspended person succeeds without changing the original suspension time.
- **Stale reads**: a list response never shows a person as active, or a group membership as present, after a change to that person or group has been committed, from any source (SCIM, admin action, SSO sign-in or a linked workspace).
- **Rate limits**: a connection that exceeds the request limit receives a SCIM "too many requests" response with a retry-after hint, and nothing is processed for those requests.
- **Token rotation overlap**: during the hour after rotation, both tokens work. After that only the new token works. Rotating again ends the earlier token's grace period at once.
- **Photo import failure**: an unreachable, oversized or non-image photo URL leaves the previous photo in place and does not fail the request.
- **Group name too long**: truncated as in User Story 5. If the shortened name collides with an existing group, a uniqueness conflict is returned.
- **Unknown attributes**: attributes Outline doesn't support (including `password`) are ignored, not rejected.
- **Feature disabled or plan not eligible**: requests are refused with an authentication error. Settings are hidden.
- **Log write failure**: if a log entry can't be written, the IdP still gets its response. The failure is recorded in server logs.
- **Welcome email to an SSO-linked person**: once a person has signed in through SSO, further welcome messages (for example after reactivation) still sign them in, as long as the account is active.

## Requirements *(mandatory)*

### Functional Requirements

**Connection, tokens and access**

- **FR-001**: Workspace admins MUST be able to turn Directory sync on and off. It MUST be available on Business and Enterprise plans on cloud (behind a rollout flag until general availability) and on every self-hosted install, unless the operator disables it with a configuration setting, in which case it MUST be hidden entirely.
- **FR-002**: Workspace admins MUST be able to grant and remove a per-person "Manage directory sync" permission for members from member settings. Holding it MUST NOT change the person's workspace role or give access to any other admin setting.
- **FR-003**: Admins and directory managers MUST be able to choose the IdP (Okta, Entra ID, JumpCloud, OneLogin or Other), which sets setup help text and the "Managed by <IdP>" label, and to generate or rotate a connection token. The token MUST be shown only once, MUST be stored only in a non-reversible form, and the previous token MUST remain valid for one hour after rotation.
- **FR-004**: Outline MUST expose a single SCIM 2.0 base URL for all workspaces, identify the workspace by the token presented, and refuse requests with a missing, unknown, revoked or expired token without revealing whether a workspace exists.
- **FR-005**: Each connection MUST be limited to 50 requests per second across its current and previous tokens. Requests over the limit MUST receive a SCIM "too many requests" response.
- **FR-006**: The Directory sync overview MUST show the number of people provisioned, the number of groups, the time of the last request, and the number of errors in the last 24 hours.

**SCIM protocol**

- **FR-007**: Outline MUST implement the SCIM 2.0 Users and Groups resources (read one, list with filter/start index/count/attributes, create, replace, partial update, delete) and the ServiceProviderConfig, ResourceTypes and Schemas discovery endpoints, with SCIM-format errors.
- **FR-008**: List queries MUST support these filters: user name equals, external identifier equals, work email value equals, group display name equals, and id equals. Any other filter MUST return a SCIM "invalidFilter" error.
- **FR-009**: Outline MUST accept the documented IdP variations: string booleans (Okta), the password attribute on create and replace, which is ignored and never stored (Okta), partial updates without a path whose value is an object (Entra ID), emails without a type, where the first email is primary (OneLogin), and replace requests used for every change including deactivation (JumpCloud).
- **FR-010**: Every write MUST be applied completely or not at all, and the response MUST show the resource's final state.
- **FR-011**: The four supported IdPs MUST be able to provision against Outline with no custom attribute configuration beyond the base URL and token.

**People**

- **FR-012**: Creating a person MUST first look for an existing account in the connected workspace with the same email (exact, case-insensitive). If one exists, it MUST link that account (store the external identifier, mark as directory-managed) instead of creating a second one, subject to FR-024.
- **FR-013**: The user name and primary email MUST be the same address. Requests where they differ MUST be refused with a validation error.
- **FR-014**: Outline MUST apply name (formatted, or given plus family name), title and photo from the directory. Title MUST be shown on the person's profile. Photos MUST be imported with the same safeguards as SSO avatars, and a failed import MUST NOT fail the request.
- **FR-015**: An email change from the directory MUST update the account email immediately and send the email-change message (FR-030) to the new address.
- **FR-016**: When the workspace has allowed domains configured, the directory MUST NOT create accounts with, or change emails to, addresses outside those domains.
- **FR-017**: Setting active to false, deleting a person, or unassigning them MUST suspend the account. Outline MUST NOT delete accounts or content through Directory sync.
- **FR-018**: Setting active to true MUST reactivate an account only if the directory suspended it. Suspensions applied by an admin MUST remain until an admin lifts them.
- **FR-019**: Name, email and role of directory-managed people MUST be read-only in member settings, with a "Managed by <IdP>" badge visible to admins and directory managers.

**Roles**

- **FR-020**: The default role for new directory-managed people MUST be configurable (initially Member) by admins and directory managers, within the limits of FR-024.
- **FR-021**: A directory-managed person's role MUST be, in order: the explicit Outline role sent by the IdP, if any; otherwise the highest-privileged role mapped from the IdP groups they belong to; otherwise the default role. Allowed roles are Admin, Member, Viewer and Guest.
- **FR-022**: Admins and directory managers MUST be able to edit group-to-role mappings, within the limits of FR-024. After a change to mapping or default role, every directory-managed person's role MUST be re-evaluated within one minute.
- **FR-023**: Re-evaluation and directory requests MUST NOT remove Admin from, or suspend, the last remaining active admin of a workspace.
- **FR-024**: The directory MUST NOT grant Admin, or take over an existing admin account, unless a workspace admin has turned on "Directory may assign Admin". Only admins can turn that setting on or off, map a group to Admin, or set Admin as the default role. While it is on, only admins can generate or rotate the token, so a directory manager cannot give themselves Admin. When it is off, any Admin resolved by FR-021 MUST become Member, and the sync log MUST show this.

**Groups**

- **FR-025**: Groups pushed by the directory MUST become Outline groups linked to the IdP group, named with the IdP's display name, shortened to the group name limit if needed.
- **FR-026**: Membership changes MUST apply immediately. A single request with up to 1,000 membership changes MUST be applied completely or not at all. Members MUST be accounts in the connected workspace.
- **FR-027**: Directory-created groups MUST NOT be renamed or have their members changed in Outline while Directory sync is on. The directory MUST NOT change groups it did not create.
- **FR-028**: Deactivation MUST NOT remove group memberships. On reactivation, memberships stay as they were, and the IdP's later pushes apply as usual.

**Welcome and email-change messages**

- **FR-029**: When the directory creates or reactivates an account, Outline MUST send a welcome message from the workspace's usual sender with a **Get started** button.
- **FR-030**: When the directory changes an email, Outline MUST send the same message, headed "Your Outline sign-in email changed", to the new address.
- **FR-031**: **Get started** MUST sign the person into that workspace and open their home page without asking for a password or sign-in method, including in workspaces that allow only SSO.
- **FR-032**: A **Get started** link MUST work on several devices for up to 7 days. It MUST stop working earlier when the account is suspended, its email changes, a newer link is sent, or Directory sync is turned off.

**Deactivation effects**

- **FR-033**: Suspension through the directory MUST end web sessions and live collaboration connections immediately and MUST make the person's API keys and connected app authorizations stop working, all within 60 seconds of the request.
- **FR-034**: When the directory suspends a person who owns API keys or connected app authorizations, workspace admins MUST receive a notification listing them so they can be handed over. Keys and authorizations MUST NOT be deleted, so they work again if the person is reactivated.

**Linked workspaces**

- **FR-035**: Admins MUST be able to link their workspace to other workspaces of the same company. A link MUST only take effect after an admin of each workspace has agreed to it, and the two workspaces MUST share at least one allowed domain. Either side MUST be able to remove the link at any time.
- **FR-036**: Deactivation, reactivation and changes to name, email, title and photo MUST also apply to the account with the same email in each linked workspace. Role and group changes MUST stay in the connected workspace. Linked-workspace changes MUST follow the protections in FR-018, FR-023 and FR-024 of the linked workspace.
- **FR-037**: Reads, updates and partial updates MUST accept the identifier of the person's account in a linked workspace and act on that person's account in the connected workspace. Responses and list results MUST only describe accounts and groups of the connected workspace.

**Sync log**

- **FR-038**: Every authenticated request MUST be logged with time, method, path, query, status, duration, request headers, request body and response body, without slowing the response. Bearer tokens, authorization and cookie headers and password attributes MUST be stored as "[redacted]".
- **FR-039**: Admins and directory managers MUST be able to view the log and filter it by status, method, resource, and by email or external identifier anywhere in the request.
- **FR-040**: **Download** MUST export the entries matching the current filter as JSON, in the same shape as the screen.
- **FR-041**: Log entries MUST be deleted after 30 days.

**Performance and auditing**

- **FR-042**: Repeated identical list queries from an IdP MUST be answered fast enough for a 9,000-person directory polled every 40 minutes. Any reuse of earlier results MUST be scoped to the workspace and MUST NOT return data changed after a commit from any source.
- **FR-043**: Changes made by the directory MUST be recorded in the workspace's audit events as made by "Directory sync", with the connection identified. Token generation, mapping changes, directory manager grants, linking and turning Directory sync on and off MUST be recorded with the person who did it.
- **FR-044**: Turning Directory sync off MUST revoke all tokens, stop processing, leave accounts as they are, and make them editable in member settings again.

### Key Entities *(include if feature involves data)*

- **Directory connection**: One per workspace. Its IdP type, current token and previous token (stored non-reversibly, with when the previous one expires), default role, group-to-role mappings, the "Directory may assign Admin" setting, who created it, and when it last received a request.
- **Directory-managed person**: An existing workspace account with an external identifier (unique in the workspace), a directory-managed marker, an optional title, and whether the directory suspended it.
- **Directory manager permission**: A per-person permission granted by admins that allows managing the directory connection without any other admin rights.
- **Directory group**: An Outline group linked to an IdP group and to the connection that created it.
- **Role mapping**: A pair of an IdP group and an Outline role.
- **Workspace link**: A mutual link between two workspaces of the same company, agreed by an admin of each, that allows deactivation and profile changes to propagate.
- **Sync log entry**: One per request: connection, workspace, time, method, path, query, status, duration, redacted request headers, request body, response body.
- **Welcome link**: A sign-in link for one person in one workspace, multi-use, valid up to 7 days, invalidated by suspension, email change, a newer link or turning Directory sync off.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The median time from an IdP deactivation request to the person losing all access (web, live editing, API keys, connected apps) is under 5 seconds, and the 99th percentile is under 60 seconds.
- **SC-002**: Okta, Entra ID, JumpCloud and OneLogin each complete their published SCIM test suites against Outline with no failures and no custom configuration, before general availability.
- **SC-003**: 30% of Business and Enterprise workspaces with more than 100 members connect a directory within 90 days of general availability.
- **SC-004**: Support tickets tagged `offboarding` fall by 60% quarter over quarter after general availability.
- **SC-005**: A 9,000-person directory polled every 40 minutes (about 4 requests per second all day) gets 99% of responses in under 1 second with no rate-limit errors.
- **SC-006**: A directory manager who is not an admin can set up a connection, change role mappings (other than Admin) and find the failed request for a given person in the log in under 5 minutes, without any admin setting.
- **SC-007**: 95% of newly provisioned people who click **Get started** reach their home page on the first try.
- **SC-008**: Zero cases in which one workspace's directory reads or changes an account in a workspace that has not linked to it, and zero tokens or passwords visible in the sync log or its downloads.

## Assumptions

- **Allowed domains are not proof of ownership** (resolves PRD §8.4, FR-21, FR-22): any workspace admin can add any domain to allowed domains today, without verification. Using a shared allowed domain alone would let one workspace suspend, rename or re-email (and then sign in as) people in another company's workspace, and read their data. Cross-workspace effects therefore need an explicit link agreed by an admin of each workspace (FR-035), with a shared allowed domain as an extra check. Responses never describe accounts outside the connected workspace.
- **User-name lookups stay in the connected workspace** (resolves PRD FR-22): returning a match from another workspace would make Entra ID believe the person already exists and skip creating them in the connected workspace. Ids from linked workspaces are still accepted for updates and resolved to the connected workspace's account.
- **API keys and connected apps stop at suspension** (resolves the conflict between PRD G2 and FR-20): G2 requires that leavers lose API and connected-app access within 60 seconds, and a 14-day window would recreate the "contractor kept reading runbooks" problem through tokens. The handover need is met by notifying admins with the list of affected keys and apps, and by keeping keys so reactivation restores them. A grace window can be added later as an explicit, admin-enabled option.
- **Admin by directory is opt-in, admin-controlled** (security interpretation of PRD §5, §11, FR-11): a directory manager controls the token, so without FR-024 they could send Admin for themselves or take over an existing admin account by email matching and then an email change plus welcome link, which contradicts G4 ("without full admin rights").
- **Directory email restricted to allowed domains** (when configured): limits an email change plus welcome link being used to move an account's sign-in to an outside address.
- **Welcome link lifetime**: kept at 7 days and multi-use per the PRD (FR-17), unlike today's 10-minute email sign-in links. It is invalidated when the account is suspended, the email changes, a newer link is sent, or Directory sync is turned off.
- **Credentials are redacted in the sync log** (interpretation of PRD §8.6 "as received"): storing the bearer token or Okta-synced passwords would expose secrets to everyone who can read or download the log. Everything else is stored as received.
- **Cached list results are per workspace and invalidated by every change** (correction to PRD §8.5): a cache key without the workspace would leak one workspace's results to another, and invalidating only on SCIM writes would show stale state after admin actions, SSO sign-ins or linked-workspace changes.
- **Rate limit per connection**, counting current and previous token together, so rotation does not double the limit.
- **Admin suspensions are respected**: directory reactivation only lifts directory suspensions, so a manual suspension (for example, during an investigation) isn't undone by the IdP.
- **Last admin protection**: directory changes never leave a workspace without an active admin.
- **PRD open question 1 (restore groups on reactivation)**: deactivation doesn't remove memberships, so nothing needs restoring. The IdP's pushes remain authoritative.
- **PRD open question 2 (badge for non-admins)**: the "Managed by <IdP>" badge is shown only in member settings to admins and directory managers, not on profiles visible to all members.
- **PRD open question 3 (long group names)**: names are shortened to the limit rather than rejected, because rejecting fails the IdP's whole provisioning job. The full name stays in the sync log.
- **PRD open question 4 (default role on Enterprise)**: the default role is Member on every plan and can be changed per workspace.
- **Unauthenticated requests** are not written to any workspace's sync log because they can't be tied to a workspace. They appear only in server logs.
- **Log size**: downloads are limited to the entries matching the filter within the 30-day retention period.
- **Sign-in providers are unchanged**: SSO linking on first SSO sign-in works as today. SAML just-in-time provisioning is out of scope.
- **Out of scope**: deleting content of deprovisioned people, outbound sync to the IdP, custom attribute mapping beyond name, email, title, photo, active, external identifier and role, and an organization object. When an organization object exists (planned 2027 H2), it replaces workspace links.
- **Dependencies**: existing suspension behavior (session revocation and collaboration disconnect), existing external group links from sign-in group sync, existing avatar import, existing email delivery, and existing allowed domains.
