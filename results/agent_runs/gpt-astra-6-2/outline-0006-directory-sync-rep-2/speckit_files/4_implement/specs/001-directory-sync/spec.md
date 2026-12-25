# Feature Specification: Directory Sync (SCIM 2.0 provisioning)

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft for release 1.16  
**Input**: Directory Sync PRD v0.6, 8 December 2026

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Offboard a colleague in one step (Priority: P1)

IT removes a contractor from the Outline app in Okta. Their open documents disconnect across the company’s workspaces. Colleagues keep the contractor’s work.

**Why this priority**: A departed contractor can otherwise retain access until each workspace admin acts.  
**Independent Test**: Open a session in each of three linked workspaces, keep a document open for editing, then unassign the contractor once.

**Acceptance Scenarios**:

1. **Given** the contractor has accounts in all three workspaces, **when** the directory deactivates them, **then** all three show “Suspended by Okta” and the suspension time, web and collaboration access ends within 60 seconds, and documents remain available to authorized colleagues.
2. **Given** the contractor owned an integration, **when** an admin receives the daily handover email, **then** they can reassign it before expiry. An integration left unassigned stops working at the 14-day deadline.

### User Story 2 - Start with the right account (Priority: P1)

A new hire receives a workspace welcome message and can reach their home page before linking their SSO identity.

**Why this priority**: Provisioning must deliver usable access on day one.  
**Independent Test**: Assign a new hire in OneLogin, open the email on two devices, then sign in through SSO.

**Acceptance Scenarios**:

1. **Given** an SSO-only workspace, **when** the new hire opens Get started, **then** they land signed in with their assigned role, groups and collection access. First SSO sign-in links to that same account.
2. **Given** an existing account with a case variation of the submitted email, **when** the directory provisions it, **then** the existing person becomes directory-managed and retains their documents.
3. **Given** a managed person changes email, **when** the update succeeds, **then** the new address is immediately visible and receives the email-change message.

### User Story 3 - Govern roles and groups from the directory (Priority: P1)

An admin maps the IT administrators group to Admin and the contractors group to Guest. Changing assignments in the directory changes access without waiting for sign-in.

**Why this priority**: Removing an assignment must remove the access it granted.  
**Independent Test**: Push both groups, add a person to both, then remove the higher assignment and inspect their effective role.

**Acceptance Scenarios**:

1. **Given** both memberships and no explicit role, **when** the Admin membership is removed, **then** the person becomes Guest in that workspace. Other workspaces retain their own assignments.
2. **Given** a directory-managed group, **when** a workspace admin opens its settings, **then** they can see its directory name and members and cannot rename it or edit membership locally.

### User Story 4 - Delegate setup and diagnose a failure (Priority: P2)

An admin enables sync and delegates it to a helpdesk lead. The lead connects Entra ID and uses the sync log to investigate a failed update.

**Why this priority**: Routine support should require only the permissions needed to manage the connection.  
**Independent Test**: As a delegated member, connect the provider, rotate its token, change a mapping and download one filtered failure.

**Acceptance Scenarios**:

1. **Given** a delegated member, **when** they run the provider’s connection test, **then** the request appears in the log within one second. Their billing, security and sign-in management permissions remain those of a member.
2. **Given** successes and failures for several people, **when** the lead filters failures by email and downloads them, **then** the JSON contains exactly the displayed matching entries and the same diagnostic fields.
3. **Given** the admin removes the delegation, **when** the lead next attempts any connection management or log operation, **then** access is denied.

### Edge Cases

- A conflicting email or directory identifier must fail the entire change without merging distinct people. An identical retry must preserve account identity and avoid duplicate membership or welcome mail.
- An empty page returns an empty resource list. Repeating the same search in two workspaces must return only records within each caller’s authorized scope, including after another workspace has already run the search.
- An invalid member in a 1,000-member change must leave the whole group as it was. Updates received during suspension must govern access on reactivation.
- Expired welcome links, links for a superseded address and links issued before suspension must fail, including after reactivation.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-001 | At the shared host URL `/scim/v2`, support SCIM 2.0 Users and Groups under RFC 7643/7644. Support retrieval by ID, list, create, replace, patch and delete, plus ServiceProviderConfig, ResourceTypes and Schemas discovery. Return SCIM-formatted errors using `application/scim+json`. |
| FR-002 | Support list pagination with one-based startIndex and count, attribute selection with attributes, and equality filters on userName, externalId, work email (`emails[type eq "work"].value`), group displayName and resource id as applicable. Return 400 invalidFilter for unsupported filters. |
| FR-003 | Authenticate using the workspace’s bearer token. Admins and directory managers can select the provider, copy the base URL, generate and copy a token shown once, and rotate it. Use the ol_scim_ prefix followed by 40 random characters. Only the immediately previous token remains valid for one hour after rotation. Enforce 50 requests per second per token. |
| FR-004 | Treat deleting a user as suspension. Preserve their account, authorship and content. |
| FR-005 | Accept Okta string booleans and ignore Okta passwords on create and replace. Accept Entra patches with an omitted path and an object value, OneLogin untyped emails (first address is primary), and JumpCloud full replacements including deactivation. Provide a preset and setup guide for each provider. |
| FR-006 | On creation, match by exact case-insensitive email in the connected workspace. Link the match or create one account, record the supplied externalId (unique in that workspace), and mark the person directory-managed. |
| FR-007 | Require userName and the primary email to identify the same address and use that address as the account email. Reject disagreements without changing the account. |
| FR-008 | Use formatted name when supplied, otherwise combine given and family names. Show title on the profile and import the photo of type photo as for SSO avatars. Return group memberships as a read-only user attribute. |
| FR-009 | Apply email changes immediately, including notification under FR-018. |
| FR-010 | Deactivation and unassignment suspend the person. An active=true update reactivates a suspended directory-managed account. |
| FR-011 | Use a supplied role from the Outline user extension (`urn:ietf:params:scim:schemas:extension:outline:2.0:User`), otherwise the highest mapped membership role, otherwise the workspace default. Rank roles Admin, Member, Viewer, Guest from highest to lowest. Reject unrecognized role values. |
| FR-012 | In Settings → Directory sync → Roles, allow admins and directory managers to set a default and map external group identities to roles. Re-evaluate every managed person within one minute of a configuration change. |
| FR-013 | In Settings → Members, show managed names, emails and roles as read-only with “Managed by <provider>”. Enforce directory ownership on manual edits, including self-service profile edits to managed fields. |
| FR-014 | Link pushed groups to Outline groups by stable external identity, use their display names, and apply membership changes by the time the request succeeds. Directory-owned groups are editable only by the directory. Deleting one removes its group access and recomputes affected roles without deleting people. |
| FR-015 | Creation and reactivation each trigger one welcome email from the workspace’s usual sender after the change succeeds. |
| FR-016 | Get started opens the active recipient’s workspace home page signed in, including in SSO-only workspaces, before their first SSO identity link. |
| FR-017 | The recipient can use the link on multiple devices for seven days from issuance, subject to continued account and address validity. |
| FR-018 | After an email change send the same sign-in action to the new address with the heading “Your Outline sign-in email changed”. |
| FR-019 | Suspension immediately invalidates web sessions and disconnects collaboration sessions in each affected workspace. Prevent new interactive access while suspended. |
| FR-020 | Existing API keys and OAuth authorizations retain their existing access for a 14-day handover. Email workspace admins daily with the affected credentials and a Reassign action. Reassignment transfers responsibility to an active eligible owner. At expiry reject all remaining credentials of the suspended owner. |
| FR-021 | Propagate deactivation, reactivation, name, email, title and photo to existing same-email accounts in workspaces directly sharing an allowed domain with the connected workspace. Match using the pre-change email. A single workspace requires no additional setup. |
| FR-022 | Within that scope accept a sibling account ID on user retrieval, replacement and patch. Search userName in the connected workspace first, then return the first sibling match. Ordinary lists and group operations are workspace-local. |
| FR-023 | Apply role and group changes only in the connected workspace, including when a sibling ID identifies the person. If a local account is required for a local change and none exists, fail without partial changes. |
| FR-024 | Record each attributable request’s timestamp, method, path, query, status, duration, request headers and body, and response body. Preserve unexpected fields and provider-specific value shapes subject to the credential redaction assumption below. Diagnostic recording must not delay the response. |
| FR-025 | Admins and directory managers can inspect workspace log entries and combine status or status class, method, resource, and email or externalId filters across the request. |
| FR-026 | Download all matching entries as JSON using the same fields and redaction as the on-screen detail. |
| FR-027 | Retain diagnostic entries for 30 days and remove expired entries in the daily cleanup. |
| FR-028 | Only admins can enable or disable sync in Settings → Authentication or grant and revoke individual directory managers via Settings → Members. The delegation applies only in that workspace. Disabling revokes both tokens immediately, stops provisioning and restores local editing while preserving account state. |
| FR-029 | Overview shows provisioned people, groups, last request and errors in the last 24 hours. Provider selection determines help text and badge labels. |
| FR-030 | Make each resource change all-or-nothing, including large membership pushes. Report committed state on success. Deliver mail, import photos and apply mapping changes after successful changes only. Repeated list queries may reuse results for ten minutes. Invalidate affected results on writes, including related memberships and sibling profile changes. Reads by ID always reflect current state. |
| FR-031 | Attribute user and group lifecycle events to Directory sync with source scim and connection identity. Attribute token generation and mapping changes to the acting person. Record method, path, status, duration and workspace per attributable request, and measure request counts by status and provider, median and p99 latency, list cache hit rate and time to suspension. |
| FR-032 | Target cloud design partners Halvorsen, Arcadia and Pinecrest on 15 March 2027 behind directorySync, feature freeze on 7 May and general availability for cloud Business and Enterprise on 1 June. Self-hosted 1.16 requires no configuration to offer the feature. SCIM_ENABLED=false hides and disables it. |

### Key Entities

- **Directory connection** — one per workspace, with a provider, token rotation window, creator, last activity, default role and mappings from external groups to roles.
- **Managed person** — a workspace account with directory identity, profile, role, active state and memberships. One person can have separate accounts in several workspaces.
- **Directory manager** — an individual workspace member with a revocable delegation independent of their role.
- **External group** — the link between a directory group and an Outline group, its owning connection and its current members.
- **Sync log entry** — a time-limited diagnostic exchange belonging to one workspace and connection.
- **Handover item** — an existing integration credential with an owner, reassignment action and suspension-based expiry.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Within 90 days of GA, at least 30% of cloud Business and Enterprise workspaces with over 100 members have connected a directory.
- **SC-002** — Across deactivation requests, median time from receipt to suspension is under five seconds and the 99th percentile is under 60 seconds. Verify interactive access termination across all affected workspaces.
- **SC-003** — Offboarding-tagged support tickets fall at least 60% in the first full quarter following GA relative to the preceding quarter.
- **SC-004** — Before GA, all four named providers pass their published provisioning validation suites with the documented preset and without custom mappings for basic operation.
- **SC-005** — A 9,000-person workspace completes its 40-minute reconciliation cycle, supports a 100-person paged import without missing or duplicating unchanged accounts, and accepts 25 requests per second in bursts and 1,000-member updates.
- **SC-006** — A delegated helpdesk member completes setup, mapping, rotation and filtered failure export without requiring an admin role. A provisioned person reaches their home page on two devices from the same welcome email before first SSO sign-in.

## Assumptions

- **Reactivation** preserves the latest directory membership state while suspension blocks access. Apply removals received during suspension and restore access only to current assignments. This works even when Entra does not resend a group.
- **Badge visibility** is limited to management views. Ordinary profile viewers see the title and name without the provider badge.
- **Long group names** above 255 characters receive a SCIM validation error with the limit and no partial update. This avoids collapsing distinct names into the same visible label.
- **Default role** starts at Member on all plans, including Enterprise, until a manager changes it.
- **Handover precedence** follows the explicit FR-20 exception to G2. The 60-second access cutoff covers interactive sessions. Existing integration credentials are the only 14-day exception.
- **Credential confidentiality** qualifies the PRD’s exact-log request under the repository’s prohibition on plaintext secrets. Preserve diagnostic structure and mark credential values as redacted before persistence, display or export, including authorization headers, cookies, passwords and tokens. Requests with no identifiable workspace contribute only to service diagnostics.
- **Workspace scope** follows the PRD’s direct domain-overlap rule without transitive expansion. Multiple sibling matches use stable workspace ID order. This release depends on allowed-domain configuration accurately identifying the company’s workspaces.
- **Delegated authority** includes all listed role mappings, including Admin. Directory sign-in links are an explicit provisioning entry point. Existing SSO linking and ordinary sign-in methods retain their current behavior.
- **Scope boundaries** are inbound provisioning and the listed attributes only. Content deletion, outbound synchronization, arbitrary attribute mapping, changes to SAML just-in-time provisioning and a new billing organization entity are outside this release.
