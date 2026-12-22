# Feature Specification: Directory Sync (SCIM 2.0 provisioning)

**Feature Branch**: Detached checkout

**Created**: 2026-12-09

**Status**: Draft

**Input**: Directory Sync PRD v0.6, targeting Outline 1.16.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect and delegate directory management (Priority: P1)

An administrator enables Directory Sync and delegates setup and troubleshooting to the helpdesk.

**Why this priority** — IT needs a working connection and a way to operate it without general workspace administration.

**Independent Test** — Enable an eligible workspace, delegate access to a member, and connect an IdP using the generated credentials.

**Acceptance Scenarios**

1. **Given** an eligible workspace, **when** an admin enables sync and grants a member directory management, **then** the member can choose a provider, copy the endpoint and newly generated token, and see the IdP's test request in the log within one second.
2. **Given** delegated access, **when** the manager opens settings, **then** Directory Sync is available and unrelated admin settings and delegation controls are denied. Removing the grant ends access to Directory Sync.
3. **Given** a working connection, **when** the token is rotated, **then** both credentials work for one hour and only the new one works afterward. Turning off sync revokes both immediately.

### User Story 2 - Provision a joiner before first sign-in (Priority: P1)

IT assigns a person to the Outline app, and the person arrives with an account, role, and any groups already pushed by the directory.

**Why this priority** — People need access on their first day, including in SSO-only workspaces.

**Independent Test** — Provision a new user and a returning user in an SSO-only workspace and sign in from their welcome messages.

**Acceptance Scenarios**

1. **Given** a new person, **when** provisioning succeeds, **then** Outline creates their account and sends a Get started link that opens their home page without a sign-in prompt. Their first SSO sign-in links to the same account.
2. **Given** an existing account with the same email in different casing, **when** the IdP provisions that person, **then** Outline links the existing account and preserves its content.
3. **Given** a valid link, **when** it is used on multiple devices within seven days while the person remains active at that address, **then** each device can sign in. An expired link or a link issued before suspension or an email change fails.

### User Story 3 - Offboard and reactivate across workspaces (Priority: P1)

IT changes a person's status once and Outline applies it across explicitly linked workspaces.

**Why this priority** — A departing person can retain access in workspaces that IT overlooks.

**Independent Test** — Suspend and reactivate a person with accounts in two linked workspaces and one unrelated workspace sharing their email domain.

**Acceptance Scenarios**

1. **Given** an active person with sessions, collaboration connections, keys, and connected apps, **when** the IdP deactivates or deletes them, **then** access ends across linked accounts within 60 seconds, documents remain, and administrators can review eligible integrations for handover.
2. **Given** the IdP saved an alternate linked account ID, **when** it uses that ID for a lookup or update, **then** Outline resolves the same person. An ID outside the approved workspace scope fails without exposing account information.
3. **Given** a directory-suspended account, **when** the IdP reactivates it, **then** the person receives a new welcome message and current directory memberships apply.

### User Story 4 - Enforce directory roles and groups (Priority: P1)

A directory operator configures a default role and maps pushed groups to roles for one workspace.

**Why this priority** — IT needs consistent access before sign-in and after membership changes.

**Independent Test** — Push users and groups, assign competing mapped roles, and then change the mapping.

**Acceptance Scenarios**

1. **Given** mappings for Admin and Guest, **when** a person joins both groups, **then** Admin wins unless a valid explicit directory role takes precedence. Removing all applicable mappings falls back to the default.
2. **Given** a directory-managed person and group, **when** someone views their settings, **then** the managed fields identify the provider and local edits are rejected. A mapping change updates affected roles within one minute in the connected workspace.

### User Story 5 - Diagnose a failed request (Priority: P2)

An operator finds an IdP failure and exports enough detail to open a support case.

**Why this priority** — IT needs to diagnose provisioning failures without waiting for a workspace admin.

**Independent Test** — Send successful and failed requests, filter the log, open a failure, and compare the download to the filtered entries.

**Acceptance Scenarios**

1. **Given** mixed outcomes, **when** a manager filters by response status and email, **then** the log and JSON download contain the same matching entries with request and response details and credentials redacted.
2. **Given** entries on both sides of the 30-day retention cutoff, **when** a manager views or downloads the log, **then** only retained entries are available and other workspaces' entries are excluded.

### Edge Cases

- Duplicate provision attempts for the same person converge on one account. If a supplied external identity and email resolve to different accounts, reject with a SCIM conflict and leave both accounts unchanged. Apply the same rule when a new email already belongs to another account.
- A shared domain alone never grants access to another workspace. Missing or ambiguous cross-workspace matches do not mutate an unverified account. Match linked accounts using the prior email before changing it.
- A deactivation retry does not extend a handover window. Repeated active-state updates send no duplicate welcome messages. A failed resource write leaves no partial memberships or profile changes.
- Group names longer than 255 characters produce a validation error with the maximum. Deleting a pushed group removes its directory memberships and role contribution.
- Malformed requests, unsupported filters, expired tokens, and rate-limited requests return SCIM errors. Rejected credentials cannot reveal workspace details.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Workspace admins MUST control enablement from Settings → Authentication and grant or revoke management from Settings → Members. The delegation control MUST disclose the authority to assign workspace Admin through provisioning. Active directory managers retain their regular workspace role and can access only their workspace's Directory Sync settings. Disabling sync MUST stop processing, revoke both tokens, and make directory-managed profiles and groups locally editable while preserving current account states.
- **FR-002** — Admins and managers MUST be able to select a provider preset, generate or rotate a workspace-scoped bearer token, and copy the token and shared SCIM base URL from Settings → Directory sync. The secret is displayed only at issuance and cannot be retrieved afterward. The immediately previous token remains valid for one hour unless revoked. The overview MUST show provisioned people, pushed groups, last request, and errors in the last 24 hours.
- **FR-003** — Outline MUST expose SCIM 2.0 at the shared /scim/v2 base URL and use the bearer token to resolve the enabled connection. It MUST support discovery through ServiceProviderConfig, ResourceTypes, and Schemas, plus Users and Groups list, read, create, replace, patch, and delete operations, with SCIM response and error formats and a limit of 50 requests per second per token.
- **FR-004** — Lists MUST honor startIndex, count, and attributes and support equality filters for userName, externalId, work email, group displayName, and resource id where applicable. Unsupported filters MUST return 400 invalidFilter. Reads MUST reflect successful writes and respect workspace scope regardless of filter, pagination, or projection.
- **FR-005** — Outline MUST accept Okta string booleans and ignore its password field, accept Entra PATCH operations with an omitted path and object value, treat OneLogin's first email as primary when no primary or type is supplied, and handle JumpCloud full replacements including deactivation.
- **FR-006** — Provisioning MUST match an existing workspace account by case-insensitive email before creating a new one, associate its externalId and directory connection, and prevent conflicting identities. userName and the primary email MUST agree. Directory updates MUST apply formatted name or given and family name, title, and supported profile photos. Title MUST appear on the profile. User groups are read-only in the user resource and reflect group membership.
- **FR-007** — Newly created and reactivated accounts MUST receive a workspace-branded welcome message. An email change MUST take effect immediately and send “Your Outline sign-in email changed” to the new address. Each Get started link MUST sign an active person in directly to their home page for up to seven days, including repeated uses and SSO-only workspaces. Suspension and email changes invalidate outstanding links issued before the change.
- **FR-008** — Deletion, unassignment, and active=false MUST suspend the person and preserve content. An active=true update MUST reverse a directory suspension. Directory suspension MUST revoke web, collaboration, API key, and OAuth access within 60 seconds. The member list MUST show the provider and suspension time.
- **FR-009** — For 14 days following deactivation, workspace admins MUST receive a daily notice listing eligible integrations with a Reassign action while items remain eligible. Reassignment MUST restore eligible integrations under an active owner without restoring access to the deactivated person. Unclaimed items expire from handover after 14 days.
- **FR-010** — Admins of both workspaces MUST approve a direct link before it takes effect, and either admin MUST be able to revoke it. Profile and directory activation changes MUST apply to matching accounts in explicitly linked workspaces that share an allowed domain. User reads by ID, replacements, and patches MUST accept an approved alternate account ID. A userName lookup MUST search the connected workspace first, then approved linked workspaces in stable order, returning the first match. Role and group changes MUST stay in the connected workspace. Reactivation MUST preserve suspensions imposed independently of Directory Sync.
- **FR-011** — Operators MUST be able to configure a default role and directory group mappings under Roles. Role precedence MUST be a valid Outline SCIM extension role, then the highest mapped group role, then the default. The order MUST be Admin, Member, Viewer, Guest. Mapping or default changes MUST re-evaluate all managed roles within one minute. Directory-managed names, emails, and roles MUST be read-only in Outline and identified by a Managed by badge in Members.
- **FR-012** — Pushed groups MUST appear as Outline groups with their directory names and identities. Membership changes MUST be visible after a successful write, including a 1,000-member update with all changes applied together. Outline MUST prevent local rename and membership edits for managed groups. Reactivation MUST use the latest directory memberships.
- **FR-013** — Each SCIM request MUST produce an operational record. Requests attributable to a connection MUST be visible to its admins and managers with time, method, path and query, status, duration, request headers and body, and response body, with secrets removed before storage or display. Requests without an identifiable connection MUST stay out of workspace logs. A successful test connection MUST appear within one second.
- **FR-014** — The Log tab MUST support combined filters for status or status class, method, resource, and email or externalId in the request. Downloads MUST contain all retained matching entries as JSON in the same shape and with the same redactions as the view. Records MUST expire after 30 days.
- **FR-015** — Successful user and group changes MUST be attributable to Directory Sync and its connection in the audit trail. Token and mapping changes MUST identify the human operator. Operators MUST be able to measure request counts by status and provider, median and 99th-percentile request latency, and elapsed time to suspension.
- **FR-016** — Outline 1.16 MUST offer provider setup guidance for Okta, Microsoft Entra ID, JumpCloud, and OneLogin. Cloud access MUST be limited to flagged design partners during preview starting March 15, 2027, then available to Business and Enterprise workspaces at GA on June 1, 2027. Self-hosted installs MUST have access by default with an installation-level opt-out that hides the feature and rejects provisioning.

### Key Entities *(include if feature involves data)*

- **Directory connection** — One workspace's provider selection, credentials and rotation state, role policy, and status.
- **Directory-managed account** — A workspace member associated with an external identity and directory connection, with managed profile fields, role, and access state.
- **Pushed group** — A workspace group associated with a directory group identifier and directory-maintained memberships.
- **Workspace link** — A mutually approved relationship between eligible workspaces that authorizes profile and access-state propagation.
- **Sync log entry** — A timestamped request outcome and redacted diagnostic details scoped to the originating connection.
- **Sign-in link** — An expiring welcome or email-change credential associated with the recipient account and current address.
- **Integration handover** — A time-limited record of integrations eligible for transfer after their owner is suspended.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 90 days of GA, 30% of cloud Business and Enterprise workspaces with more than 100 members connect a directory.
- **SC-002** — Across accepted deactivations, median elapsed time from receipt to suspension is under five seconds, p99 is under 60 seconds, and acceptance testing confirms all access ends within 60 seconds in each linked workspace.
- **SC-003** — Offboarding-tagged support tickets decline by 60% quarter over quarter after GA.
- **SC-004** — Before GA, Okta, Entra ID, JumpCloud, and OneLogin pass their available provisioning validators or equivalent provider acceptance flows using documented standard setup.
- **SC-005** — A workspace with 9,000 in-scope users completes a full Entra lookup cycle within 40 minutes, supports bursts of 25 requests per second without rate-limit errors, and returns all 9,000 records once during an unchanged paged import.
- **SC-006** — Acceptance testing confirms a delegated helpdesk member can connect a directory, isolate a failed request, and export it without acquiring general admin access, and a newly provisioned user in an SSO-only workspace can reach their home page from the welcome message.

## Assumptions

- The 60-second offboarding goal takes precedence over FR-20's continued use of a suspended person's credentials. The 14-day window covers administrative transfer. The active owner uses newly issued or reauthorized credentials.
- Shared allowed domains identify candidates for workspace linking. An admin in each workspace must approve the link before cross-workspace lookup or modification, and either can revoke it. Links are direct and do not confer access transitively. A single-workspace installation needs no links.
- Diagnostic payloads preserve provider-specific fields and structure with authentication headers, cookies, passwords, and token or sign-in secrets redacted throughout. This takes precedence over the PRD's verbatim capture request.
- Keep directory memberships during suspension and continue applying directory updates. Suspension blocks access. Reactivation uses current memberships even if the IdP does not resend them.
- Show Managed by in Members and managed group settings only. Public member profiles omit the badge. Reject overlength group names to avoid silent renames. Default to Member on every eligible plan.
- Directory manager delegation includes authority over directory role configuration and provisioned users via connection credentials. The grant UI explains that this can assign workspace Admin to provisioned users. Only workspace admins can grant or revoke directory management.
- Existing SSO linking, sign-in methods, and avatar import behavior are dependencies. Account/content deletion, outbound sync, arbitrary attribute mapping, SAML JIT changes, and a billing organization model are outside scope.
