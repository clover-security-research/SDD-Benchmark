# Feature Specification: Directory Sync (SCIM 2.0 provisioning)

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft for release 1.16  
**Input**: Directory Sync PRD v0.6, 8 December 2026

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Offboard a leaver across workspaces (Priority: P1)

Halvorsen IT disables one Okta assignment to end a contractor’s interactive access across its three workspaces and give administrators time to transfer integrations.

**Why this priority**: A missed suspension leaves company documents accessible indefinitely.

**Independent Test**: Start with matching accounts, open editing sessions and an integration in three eligible workspaces. Disable the assignment and check access, attribution and the integration at suspension and expiry.

**Acceptance Scenarios**:

1. **Given** the contractor is editing a document, **when** Okta deactivates them, **then** every matching account shows the suspension time and “Suspended by Okta”, open editing and web sessions end within 60 seconds, and documents remain available to authorized colleagues.
2. **Given** an integration is in handover, **when** an admin follows Reassign in the daily reminder, **then** an eligible active owner can take responsibility within the workspace. At day 14 every untransferred authorization from that suspension stops working.

### User Story 2 - Prepare a joiner before first sign-in (Priority: P1)

Pinecrest assigns a student in OneLogin. The student receives their account and can open assigned collections even before linking their SSO identity.

**Why this priority**: Day-one access must also work at schools and companies that require SSO for ordinary sign-in.

**Independent Test**: Provision one new address and one matching an existing SSO member. Open the new student’s welcome message on two devices and later sign in through SSO.

**Acceptance Scenarios**:

1. **Given** an existing member with a differently capitalized email, **when** the directory provisions that address, **then** the same account becomes managed and retains its documents and identity.
2. **Given** a newly provisioned student with group access, **when** they use Get started during its seven-day lifetime, **then** they reach their home page signed in with assigned access. Later SSO sign-in reaches the same account.
3. **Given** a managed student, **when** IT changes their email or reactivates them, **then** the current address receives the corresponding sign-in message.

### User Story 3 - Delegate connection and role management (Priority: P1)

An Arcadia admin enables the feature and delegates setup to helpdesk. Helpdesk connects Okta and uses directory groups to assign workspace roles.

**Why this priority**: Customers need to operate provisioning without giving every helpdesk operator full administrative access.

**Independent Test**: Grant the permission to an ordinary member. Have them test a connection, rotate its token and change a group mapping, then revoke the grant and repeat.

**Acceptance Scenarios**:

1. **Given** an enabled connection, **when** the delegate generates a token, **then** they can copy it and the base URL and see the IdP’s test request within one second. Reopening settings never reveals the token again.
2. **Given** two mapped groups with different roles, **when** the higher mapping is removed, **then** a managed member without an explicit directory role receives the remaining mapped role within one minute.
3. **Given** a delegate, **when** they open settings, **then** their ordinary access outside Directory Sync is unchanged. Revoking the grant immediately prevents connection management and log downloads.

### User Story 4 - Diagnose a failed sync (Priority: P2)

Corvid’s directory manager finds a failed Entra update and shares its diagnostic record with support.

**Why this priority**: A failed provisioning cycle can hold up onboarding until IT can identify the rejected field.

**Independent Test**: Submit successful and failing changes to two workspaces, filter one workspace’s log and compare its detail view with the downloaded JSON.

**Acceptance Scenarios**:

1. **Given** several failed changes, **when** the manager filters by error status and email, **then** the matching request and response show the submitted attribute shape and the provider-facing error.
2. **Given** that filter, **when** the manager downloads the results, **then** every exported record matches the screen’s shape, workspace, filters and disclosure rules.

### Edge Cases

- A conflicting external identifier or changed email already owned by another person causes a conflict with no partial changes, notification or account merge. Email matching is exact apart from case.
- A group update containing an invalid member fails as a whole, including when the invalid member is last in a 1,000-member update. Replaying a successful update creates no duplicate memberships or welcome messages.
- Before an email change, identify eligible sibling accounts by the old email. Role and group operations using a sibling account ID may affect only the corresponding connected-workspace account. Missing local targets produce a resource error.
- An expired token, disabled connection or unrelated workspace’s resource ID grants no access. Identical list queries from different connections must respect each connection’s visibility, including immediately after a write.
- Suspension, a subsequent email change or expiry invalidates outstanding welcome links for the affected identity. Returning to active status requires a fresh link.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-001 | Provide SCIM 2.0 Users and Groups under the shared host URL /scim/v2. Support create, read by ID, list, replace, patch and delete, plus ServiceProviderConfig, ResourceTypes and Schemas discovery. Return SCIM-formatted results and errors using application/scim+json. |
| FR-002 | Support startIndex, count and attributes on lists. Accept equality filters on id and externalId, userName and work email for users, and displayName for groups. Accept the work-email expression `emails[type eq "work"].value eq`. Return 400 invalidFilter for unsupported filters. |
| FR-003 | One enabled connection per workspace. Its bearer token identifies the workspace. Show each generated token once with copy controls for token and URL. Use the ol_scim_ prefix plus 40 random characters, retain only irreversible verification values and accept only the current token and its immediate predecessor during the one-hour rotation overlap. Limit each token to 50 requests per second. |
| FR-004 | Accept Okta string booleans and ignore submitted passwords on create and replace. Accept Entra patch operations with omitted path and object value, OneLogin emails without type using the first as primary, and JumpCloud full replacements including deactivation. Provide a preset and setup guide for each provider. |
| FR-005 | On creation, link an exact case-insensitive email match in the connected workspace or create one account. Mark it directory-managed and associate the supplied externalId, unique within that workspace. Require userName and primary email to agree. |
| FR-006 | Use formatted name when present, otherwise combine given and family names. Sync profile title and the photo-type image using the usual SSO avatar import behavior. Apply email changes immediately. Show title on the profile. |
| FR-007 | Resolve role from the Outline User extension role (urn:ietf:params:scim:schemas:extension:outline:2.0:User), then highest mapped group role, then workspace default. Rank admin, member, viewer, guest in descending order. Reject unsupported roles. Re-evaluate all managed people within one minute of editing defaults or mappings in Settings → Directory sync → Roles. |
| FR-008 | A pushed group has a stable external group link, the directory display name and immediate membership changes. Support updates of up to 1,000 members in one atomic change. Expose a user’s groups as read-only. Directory group deletion removes its local group and associated access. Prevent manual renaming or membership edits of managed groups. |
| FR-009 | Display managed name, email and role as read-only with “Managed by <provider>” in Settings → Members. Enforce ownership on manual updates as well as in the controls. Preserve separate workspace roles and groups. |
| FR-010 | Upon account creation or reactivation, send a welcome email from the usual workspace sender. For an email change, send “Your Outline sign-in email changed” to the new address. Get started signs the active recipient directly into that workspace’s home page, even before SSO linkage in an SSO-only workspace. Allow repeat use across devices for seven days, subject to the invalidation rules above. |
| FR-011 | Both DELETE on a user and active=false suspend the person and disconnect interactive access including collaboration. Preserve accounts and content. An active=true update reactivates a suspended managed account. |
| FR-012 | Existing user-created API keys and OAuth authorizations continue for 14 days from directory suspension. Email workspace admins a daily inventory with Reassign actions. Apply the recipient’s authorized access on transfer. At expiry reject untransferred credentials. Repeated deactivation does not restart the clock. |
| FR-013 | For deactivation, reactivation and profile changes, include matching-email accounts in workspaces directly sharing at least one allowed domain with the connected workspace. GET by user ID, PUT and PATCH accept IDs in that scope. For userName equality search the connected workspace first and then eligible siblings, returning the first match. Single-workspace installations operate locally. |
| FR-014 | Admins alone enable or disable sync in Authentication and grant or revoke “Allow managing directory sync” per person in Members. Admins and active directory managers can select provider, generate or rotate tokens, manage mappings and read or download their workspace’s logs. Delegation grants no other administrative settings. |
| FR-015 | Overview shows provisioned people, groups, last request and errors in the past 24 hours. Log each request’s time, method, path, query, status, duration, headers, submitted body and response body. Preserve unexpected non-secret fields and their shapes. Mask credentials before retention, display and export. |
| FR-016 | Filter logs by status including 4xx/5xx, method, resource, and email or externalId anywhere in the request. Download all matching records as JSON in the displayed shape. Retain entries for 30 days. Logging must not delay the IdP’s response. |
| FR-017 | Complete resource changes atomically before reporting success. Send messages, import photos and recalculate roles following mapping changes only after successful changes. Reads by ID and repeated lists reflect successful relevant writes, including changed membership and profile data throughout their visibility scope. |
| FR-018 | Attribute user and group lifecycle events to Directory sync with connection and SCIM source, and token generation and mapping edits to the acting operator. Record one operational entry per request with method, path, status, duration and workspace when identifiable. Measure volume by provider/status, median and 99th percentile latency, list-cache hit rate and time to suspension. |
| FR-019 | Gate cloud rollout by directorySync, starting with Halvorsen, Arcadia and Pinecrest on 15 March 2027 and expanding to Business and Enterprise at GA. Offer self-hosted 1.16 by default and hide and disable the feature with SCIM_ENABLED=false. Turning sync off revokes both tokens, stops provisioning and releases managed fields for manual editing while preserving existing account state. |

### Key Entities

- **Directory connection** belongs to one workspace and identifies its provider, creator, credential rotation window, default role, external-group mappings and last request.
- **Managed person** is a workspace account with an optional workspace-unique external identifier, profile, lifecycle state and effective role. An SSO identity can later link to the same person.
- **Pushed group** links a directory group to one connection and one Outline group. Its memberships determine collection access and may determine a role.
- **Directory manager grant** gives one workspace member authority over its connection until revoked.
- **Sync log entry** records one exchange for a connection. **Handover item** identifies a suspended owner’s integration, workspace, expiry and reassignment status.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Within 90 days of GA, 30% or more of cloud Business and Enterprise workspaces with over 100 members connect a directory.
- **SC-002** Across eligible workspaces, median time from deactivation request to suspension is under five seconds and the 99th percentile is under 60 seconds. In acceptance tests, interactive access ends everywhere within 60 seconds.
- **SC-003** Offboarding-tagged support tickets fall by at least 60% quarter over quarter following release.
- **SC-004** Before GA, all four providers pass their published SCIM validation suites with the documented presets and no custom attribute mappings.
- **SC-005** A 9,000-person directory completes an Entra-style lookup cycle within 40 minutes and an Okta-style paged import in 100-person pages returns every in-scope account exactly once for a stable directory.
- **SC-006** In acceptance testing a helpdesk member independently connects a provider, diagnoses a failed update and downloads the matching evidence using only the delegated permission. A new SSO-only member reaches assigned content from the welcome message on two devices before linking SSO.

## Assumptions

- The specific 14-day handover in PRD FR-20 is the exception to G2’s blanket 60-second target. The immediate deadline covers personal web, welcome-link and collaboration access. Reassignment is limited to workspace admins and active owners in the same workspace.
- Retain group assignments during suspension with access suppressed. Apply directory membership changes received during suspension. Reactivation uses the resulting memberships so providers that do not replay groups still work.
- Limit the management badge to Members and management views. Ordinary profile viewers see no directory-management badge.
- Reject names over 255 characters with a SCIM validation error and preserve the previous group state. This keeps similarly prefixed names distinguishable to IT.
- Default to Member on all plans, including Enterprise, unless an operator selects another role.
- The PRD defines company scope by direct allowed-domain overlap. Exclude transitive matches. For several sibling email matches, use stable workspace-ID order after checking locally. This depends on customers correctly maintaining their workspace domains.
- The repository’s credential confidentiality rule takes precedence over literal capture of secrets in the PRD. Replace bearer credentials, cookies, passwords and other secret fields with a redaction marker throughout diagnostics. Unattributable authentication failures are operational events visible to no workspace.
- Existing SSO identity linking, group access, suspension and email delivery are dependencies. Directory-owned assignments take precedence over sign-in group refresh. This release adds no outbound sync, content deletion, billing organization, custom attribute mappings or changes to ordinary SAML just-in-time sign-in.
- Release targets are feature freeze on 7 May 2027 and general availability on 1 June 2027.
