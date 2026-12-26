# Feature Specification: Directory Sync

**Feature Branch**: Detached checkout (feature directory `001-directory-sync`)

**Created**: 2026-12-25

**Status**: Draft

**Input**: Directory Sync (SCIM 2.0 provisioning), PRD v0.6, 8 December 2026. Target release 1.16.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Offboard a colleague across workspaces (Priority: P1)

An IT operator disables a departing colleague once in Okta. The colleague loses interactive access across the company and their documents remain available to authorized teammates.

**Why this priority**: Manual suspension has left former staff with access for weeks.

**Independent Test**: Start with a linked person signed in to two participating workspaces, an active editing session, a publishing integration and an unrelated workspace. Deactivate the person from one connection.

**Acceptance Scenarios**

1. **Given** those accounts, **when** Okta sends a deactivation, **then** both participating workspaces disconnect the person, reject further sign-in and show the provider and suspension time. The unrelated workspace keeps its prior state.
2. **Given** an integration in handover, **when** an admin receives the daily notice, **then** they can reassign it to an active authorized owner. An unreassigned integration stops at the end of day 14.
3. **Given** a suspended person, **when** the directory reactivates them, **then** they can return to their retained documents with their current directory memberships and role.

### User Story 2 - Welcome a joiner (Priority: P1)

IT assigns someone to Outline before their first sign-in. Their welcome message opens the right workspace with their assigned collections available.

**Why this priority**: Pre-provisioning only helps a joiner if they can use the account.

**Independent Test**: Assign one new person and one existing SSO user in a workspace with email sign-in disabled. Compare their account IDs, access and messages.

**Acceptance Scenarios**

1. **Given** a new assignment, **when** provisioning and group push succeed, **then** Get started opens the person's home with the assigned access, even before SSO linking. First SSO sign-in uses the same account.
2. **Given** an existing account whose email differs only in case, **when** IT assigns it twice, **then** its ID, content and SSO link survive and there is one directory-managed account.
3. **Given** a directory email change, **when** the person opens the message delivered to the new address, **then** it signs them into the existing account. The previous address’s welcome link no longer works.

### User Story 3 - Delegate connection setup (Priority: P1)

A workspace admin enables Directory Sync and delegates it to a helpdesk member. The member connects the IdP and verifies that its test request arrived.

**Why this priority**: IT needs to operate the connection without workspace-wide administrative access.

**Independent Test**: Grant the permission to a member, complete setup with the provider preset, rotate the token, then remove the grant.

**Acceptance Scenarios**

1. **Given** an enabled connection and the grant, **when** the member generates a token, **then** they can copy it and the base URL, run Test connection and see the request within one second. Billing, security, authentication settings and delegation remain admin-only.
2. **Given** a revoked grant, **when** the member returns to Directory sync or requests a log download directly, **then** access is denied.
3. **Given** a token rotation in progress, **when** an admin turns sync off, **then** both tokens immediately cease to authorize requests and current accounts become editable.

### User Story 4 - Keep roles and groups current (Priority: P2)

IT maps directory groups to workspace roles and pushes membership changes between sign-ins.

**Why this priority**: Access should follow job changes without manual edits in each workspace.

**Independent Test**: Push two overlapping groups, assign different roles to them, remove the higher-ranked membership and change the default role.

**Acceptance Scenarios**

1. **Given** multiple applicable mappings, **when** membership changes, **then** the highest remaining mapped role takes effect locally unless the person has an explicit directory role.
2. **Given** a mapping change, **when** one minute elapses, **then** every affected person has the new effective role. Another workspace’s mappings and manually maintained groups keep their state.
3. **Given** a pushed group, **when** an admin tries to rename it or edit its members locally, **then** Outline directs them to the named provider and preserves the directory values.

### User Story 5 - Diagnose a failed provisioning request (Priority: P2)

A directory manager finds the failed operation in Outline and shares the evidence with provider support.

**Why this priority**: A status code alone cannot tell helpdesk staff which field the provider sent.

**Independent Test**: Submit a failed update with an unexpected attribute, filter for the person and download the matching log.

**Acceptance Scenarios**

1. **Given** successful and failed requests, **when** the manager selects errors and searches by email, **then** the matching entry shows the unexpected attribute, response and timing.
2. **Given** that filter, **when** the manager downloads JSON, **then** its entries have the same fields and redactions as the screen, and exclude other workspaces and nonmatching requests.

### Edge Cases

- A conflicting external identity or a new email already in use fails with a uniqueness conflict and leaves all affected accounts unchanged. Matching uses exact case-insensitive email equality.
- A failed operation within a 1,000-member group update leaves the entire membership unchanged. Repeating a successful addition, suspension or reactivation produces no duplicate memberships, notifications or handover extensions.
- Unsupported filters fail explicitly. A valid search with no result returns an empty list. Consecutive imports from different workspace tokens must each return only authorized records, including when query parameters are identical.
- A directory group name over 255 characters fails validation with a field-specific error. Existing groups retain their names and memberships.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-001 | Expose SCIM 2.0 Users and Groups at the shared host path `/scim/v2`. Support create, read by ID, list, full replacement, partial update and delete, plus ServiceProviderConfig, ResourceTypes and Schemas discovery. Return SCIM-formatted results and errors using `application/scim+json` under RFC 7643/7644. |
| FR-002 | Support list pagination with one-based startIndex and count, attribute selection, and equality filters for id, externalId, userName, work email (`emails[type eq "work"].value`) and group displayName where applicable. Return 400 invalidFilter for unsupported filters. |
| FR-003 | Authenticate each request with the workspace’s bearer token. Allow one connection per workspace. Show the secret once with copy controls for it and the base URL. Generate tokens with the ol_scim_ prefix and 40 random characters, retain only a non-recoverable verifier, and accept only the current token and its immediate predecessor for up to one hour after rotation. Limit traffic to 50 requests per second per token and return 429 for excess requests. |
| FR-004 | User deletion suspends the account. Preserve accounts and authored content through deactivation, deletion and reactivation. |
| FR-005 | Provide setup guides and presets for Okta, Entra ID, JumpCloud and OneLogin. Accept Okta string booleans and ignore supplied passwords on create or replace. Accept Entra pathless object-valued changes, OneLogin untyped email lists (first address is primary), and JumpCloud full replacements including deactivation. |
| FR-006 | On create, link an exact case-insensitive email match in the connected workspace before creating an account. Preserve the account ID, record directory ownership and bind the supplied externalId uniquely within that workspace. |
| FR-007 | Use userName as the account email and reject a supplied primary email that disagrees after case normalization. |
| FR-008 | Apply formatted name, falling back to given and family names, show title on the profile, and import the photo identified by type photo under existing SSO avatar rules. Return memberships on the person as read-only. |
| FR-009 | Apply a valid email change immediately to the same account and notify the new address. Directory-managed name, email and role show a “Managed by <provider>” label in Settings → Members and resist local edits through every entry point. |
| FR-010 | Deactivation or unassignment suspends the person. An active=true update reactivates a suspended directory-managed account. Show “Suspended by <provider>” and the time in Members. |
| FR-011 | Resolve role from the role attribute in urn:ietf:params:scim:schemas:extension:outline:2.0:User first, then the highest applicable pushed-group mapping, then the configured default. Rank admin, member, viewer and guest in descending order. Reject unsupported roles. |
| FR-012 | Admins and directory managers edit the default and group-to-role assignments in Settings → Directory sync → Roles. Re-evaluate all directory-managed people within one minute of a configuration change. |
| FR-013 | Display the directory as role authority in Members. Sign-in group sync and local role controls must preserve the effective directory role and pushed memberships. |
| FR-014 | Identify pushed groups by a stable external group link in the connected workspace. Apply create, rename, deletion and membership changes immediately, including resulting collection access. Only the directory may rename or edit membership of a pushed group. Group replacement or deletion removes obsolete memberships and recalculates affected roles. |
| FR-015 | Send one welcome email from the workspace’s usual sender after successful creation or reactivation. An active account linked by email retains its sign-in experience. |
| FR-016 | Get started signs the recipient directly into their workspace home, including in SSO-only workspaces. A subsequent SSO sign-in links to that account under existing identity-linking rules. |
| FR-017 | An active recipient can reuse Get started on multiple devices for seven days from issuance. Reject expired links and links issued before suspension or an email change. |
| FR-018 | After an email change send the same sign-in experience to the new address with the heading “Your Outline sign-in email changed”. |
| FR-019 | On suspension end all web and live collaboration sessions, reject sign-in and invalidate outstanding sign-in links across affected accounts within 60 seconds of the request. |
| FR-020 | Existing API keys and OAuth authorizations continue with their prior scopes for 14 days from suspension. Email workspace admins daily with the affected integrations, deadline and Reassign action. Reassignment requires an active owner and cannot expand access. At the deadline deny use of every unreassigned credential. |
| FR-021 | Propagate suspension, reactivation, name, email, title and photo to matching existing accounts in participating workspaces. Match using the pre-change email for renames. Never create a sibling account as a side effect. |
| FR-022 | Resolve user reads by ID, replacements and partial updates using an account ID in any participating workspace. For userName equality, prefer a connected-workspace match, then the first participating sibling match. Return resource-not-found for out-of-scope IDs. |
| FR-023 | Apply role and group changes only in the connected workspace, including when a sibling ID identifies the person. Unfiltered lists describe the connected workspace. |
| FR-024 | Record each attributable SCIM request with timestamp, method, path, query, status, duration, request headers and body, and response body. Preserve unexpected fields and received value shapes. Redact credentials, including bearer tokens, cookies and supplied passwords, before retention or disclosure. Logging must not delay the provider response. |
| FR-025 | Restrict connection overview and logs to workspace admins and delegated directory managers. Show provisioned people and group counts, last request and errors in the past 24 hours. Support combined status (including 4xx/5xx), method, resource and request-wide email or externalId filters. |
| FR-026 | Export all matching entries as JSON using the displayed detail shape and the same access controls and redactions. |
| FR-027 | Make entries available for 30 days, then expire them from search and download and purge expired records nightly. |
| FR-028 | Only admins can enable or disable sync in Settings → Authentication or grant and revoke “Allow managing directory sync” per person in Settings → Members. A manager keeps their ordinary role outside directory settings. Enforce permissions on direct actions as well as screens. |
| FR-029 | On disable, revoke both tokens, stop processing, preserve current accounts, roles and memberships, and release local edit restrictions. Require a fresh token on reconnect. |
| FR-030 | Offer cloud access behind directorySync to Halvorsen, Arcadia and Pinecrest from 15 March 2027, then all Business and Enterprise workspaces at GA. Include the feature by default in self-hosted 1.16. SCIM_ENABLED=false hides settings and disables provisioning. |
| FR-031 | Complete each resource write atomically before reporting success. Handle at least 1,000 members per change. Initiate avatar import, email and mapping-wide role recalculation only after successful changes. Repeated list queries may reuse results for ten minutes within the authorized scope. Changes must invalidate affected results, including cross-workspace lookups. Read by ID always returns current state. |
| FR-032 | Attribute person and group changes to “Directory sync”, with source scim and the connection identity. Attribute token generation and mapping edits to the acting user. Report request counts by provider and status, median and 99th-percentile latency, list-cache hit rate and suspension delay. Record method, path, status, duration and attributable workspace per request in operational logs. |

### Key Entities

- **Directory connection** belongs to one workspace and identifies the provider, credential validity periods, delegation context, default role, group mappings and last request.
- **Provisioned person** has a workspace account ID, optional directory ID, managed profile, effective role, active state and memberships. A directory manager is a member with a separately revocable permission.
- **Pushed group** links a directory group identity to a workspace group, its members and any role mapping. Its name can change without breaking the mapping.
- **Handover item** identifies an existing integration credential, its workspace, owner, suspension deadline and reassignment outcome.
- **Sync log entry** belongs to one connection and records an individual exchange with its retention deadline.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Within 90 days of GA, at least 30% of Business and Enterprise workspaces with more than 100 members have connected a directory.
- **SC-002** From receipt of a deactivation, median time to suspension is under five seconds and the 99th percentile is under 60 seconds. Every affected interactive session loses access within 60 seconds.
- **SC-003** Offboarding support tickets decrease by at least 60% in the first full quarter after GA compared with the preceding quarter.
- **SC-004** Before GA, all four providers pass their published provisioning validation suites or provider validation flows using the documented preset, including the Okta Runscope suite and Entra validator, without custom attribute mappings.
- **SC-005** A helpdesk member can connect, rotate, map roles, find a failed update and export its evidence using only the delegated permission. A new user in each provider’s acceptance run reaches their assigned workspace from the welcome email before linking SSO.
- **SC-006** A 9,000-person directory completes a lookup per person within a 40-minute cycle while accepting bursts of 25 requests per second. A paged import of 100 people per page returns every in-scope account once for a stable directory.

## Assumptions

- **Reactivation** retains the last directory memberships and honors changes received while suspended. Suspension blocks access regardless of membership. Reactivation restores only current entitlements, so providers need not push an unchanged group again.
- **Badge visibility** is limited to authorized management views. Ordinary members see the usual profile and title.
- **Long group names** are rejected with a 400 invalidValue error so distinct names cannot silently collapse into the same displayed name.
- **Default role** is Member on every plan, including Enterprise, until the operator chooses another role.
- **Offboarding and handover** use FR-020 as the explicit exception to G2’s all-access deadline. The 60-second measure covers human sessions and sign-in. Existing integration credentials remain usable during handover, including by anyone already holding them. Admins can revoke them earlier.
- **Workspace authority** requires a directly shared allowed domain as described in the PRD. Because an allowed sign-in domain alone does not establish common administration, an admin of each workspace must approve the named peer in Directory sync settings before cross-workspace lookup or mutation. Either admin can withdraw approval to end access immediately. No transitive domain matches. For multiple sibling matches use stable workspace-ID order. Single-workspace installations require no setup.
- **Diagnostic fidelity** preserves all non-secret fields. The workspace token and ignored passwords must never appear in stored, displayed or downloaded diagnostics. Requests without an attributable connection appear only in operational metrics and sanitized server logs.
- **Scope and dependencies** include existing workspace roles, SSO account linking, group-based collection access, suspension, workspace email delivery and plan entitlements. Directory authority applies between sign-ins. Outbound sync, general-purpose attribute mapping, content deletion, changes to SAML just-in-time provisioning and a billing organization object are outside release 1.16. Target freeze is 7 May 2027 and GA is 1 June 2027.
