# Feature Specification: Compliance Export & eDiscovery

**Feature Branch**: `001-compliance-ediscovery-export`

**Created**: 2026-11-27

**Status**: Draft

**Input**: User description: "Create the feature specification for the Compliance Export & eDiscovery API described in the PRD (epic ZS-4907): a compliance-operator role narrower than realm owner, legal holds on custodians, scoped eDiscovery exports including private channels and DMs, programmatic delivery (webhook / S3-compatible), job management and download, a complete audit trail, and scoped tokens for automation."

## Overview

Regulated organizations (finance, healthcare, public sector) need a designated compliance team — distinct from the organization's owners and administrators — to **preserve** the content of named people ("custodians") while a legal matter is open, **export** a complete and defensible record of those custodians' conversations (including private channels and direct messages), and **deliver** that record to the organization's own review platform or storage. Every compliance action must leave an audit trail an external auditor can rely on.

Zulip's existing organization data export serves portability: it is all-or-nothing, owner-only, depends on per-member consent for private content, and is delivered as a manual download. This feature adds a separate, purpose-built compliance workflow.

### Deliberate deviations from the PRD

While turning the PRD into testable requirements, several PRD statements were found to conflict with the PRD's own headline goals (defensibility, a complete audit trail, separation of duties) or with Zulip's existing security guarantees. The specification resolves them as follows; each is also recorded under Assumptions.

1. **Automation tokens are NOT hidden from the audit trail (PRD §6.6).** Excluding activity by `compliance_export`-scoped tokens from audit and active-session listings would let the most powerful data-access credential in the system act invisibly, contradicting §7 ("every compliance action is written to the audit log") and the auditor persona. Instead, every compliance action is audited regardless of credential type; read-only status polling is not a "compliance action" and is not audited per request, and audit views can be filtered by actor/credential so routine automation does not drown out human activity.
2. **Exports exclude secrets (PRD §6.3 "complete, faithful snapshot … user records and associated configuration").** Content completeness is preserved, but authentication secrets (password hashes, API keys, two-factor secrets, session data, scoped tokens, delivery credentials) are never exported. The existing organization export already omits these and remains re-importable; exporting them would let anyone holding a bundle impersonate custodians.
3. **Customer-specified endpoints are subject to outbound-request protections (PRD §6.4).** Webhook URLs and S3-compatible endpoint URLs are attacker-influenceable server-side request targets. They use the same outbound protections Zulip applies to outgoing webhooks: internal, loopback, link-local, and cloud-metadata addresses are refused. Reaching an on-premises store at a private address requires the **server administrator** (not an organization user) to allowlist that destination.
4. **Download authorization is per-organization, not just per-role (PRD §6.5).** Sequential job identifiers combined with a role-only check would let a compliance operator in one organization fetch another organization's bundle. Every job, hold, and bundle operation is restricted to the caller's own organization, and other-organization and nonexistent identifiers are indistinguishable.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Owner grants the compliance role without granting admin (Priority: P1)

Dana, an organization owner, grants Vera access to compliance features. Vera gains access to legal holds, compliance exports, and the compliance audit trail — and nothing else: she cannot change organization settings, users, or channels, and cannot change who holds the compliance role.

**Why this priority**: Every other story depends on a correctly scoped compliance role; separation of duties is a stated requirement of every design partner.

**Independent Test**: As an owner, add a regular member to the compliance group; verify the member can reach compliance features and is refused on administrative actions; verify a non-member is refused on compliance features.

**Acceptance Scenarios**:

1. **Given** a newly created or upgraded organization, **When** an owner inspects compliance permissions, **Then** no user holds the compliance role (default empty), including owners and administrators.
2. **Given** Dana is an owner, **When** she adds Vera (a member) to the compliance role, **Then** Vera can list holds and exports, and the grant is recorded in the audit trail.
3. **Given** Vera holds only the compliance role, **When** she attempts to change an organization setting, deactivate a user, change a channel, or modify membership of the compliance role, **Then** each request is refused.
4. **Given** Vera is removed from the compliance role or deactivated, **When** she (or any token she minted) next calls a compliance feature, **Then** the request is refused.
5. **Given** the server-wide compliance feature switch is off, **When** anyone calls a compliance feature, **Then** it is unavailable, regardless of role.

---

### User Story 2 - Place and release a legal hold (Priority: P1)

Vera places a legal hold for matter `LIT-2027-014` on five custodians. While the hold is active, those custodians' content cannot be permanently removed by message deletion, retention-policy expiry, or account deletion. The custodians are not told. When the matter closes, Vera releases the hold and normal retention resumes.

**Why this priority**: Preservation must be in place before export is meaningful; failing to preserve creates spoliation risk, the most severe legal outcome the PRD identifies.

**Independent Test**: Place a hold on a user, have that user delete a message and run retention expiry; verify the content still exists in preserved storage and appears in a compliance export, while it is gone from all normal user views. Release the hold; verify the content becomes eligible for normal cleanup.

**Acceptance Scenarios**:

1. **Given** Vera has the compliance role, **When** she creates a hold with matter id `LIT-2027-014` and five custodians, **Then** the hold is active, each custodian is marked as preserved, and an audit entry records the actor, matter, and custodians.
2. **Given** custodian Carl is under an active hold, **When** Carl deletes one of his messages, **Then** the message disappears from all user-facing views exactly as it does today, but its content, edit history, reactions, and attachments remain preserved and exportable.
3. **Given** the organization has a message retention policy and Carl is under hold, **When** retention expiry runs, **Then** Carl's in-scope messages are not permanently removed; other users' out-of-scope messages are processed normally.
4. **Given** Carl is under hold, **When** Carl views his own profile, settings, or any user-facing surface, or other non-compliance users view Carl, **Then** nothing reveals the hold.
5. **Given** a hold is released and Carl is under no other active hold, **When** retention and deletion cleanup next run, **Then** Carl's previously preserved content is processed under normal rules.
6. **Given** Carl is under two holds, **When** one is released, **Then** his content remains preserved.
7. **Given** a user without the compliance role, **When** they attempt to create, list, view, or release a hold, **Then** the request is refused.

---

### User Story 3 - Run a complete scoped eDiscovery export (Priority: P1)

Vera exports the content of specific custodians for a date range, optionally limited to certain channels. The export includes the custodians' private channels and direct messages regardless of the custodians' personal data-export consent setting, and is complete and faithful enough for reviewers to load it into a clean Zulip instance and see the conversations as they appeared.

**Why this priority**: The export is the core deliverable of eDiscovery; completeness is the headline requirement.

**Independent Test**: Create a custodian with public-channel, private-channel, direct, and group direct messages, edits, reactions, attachments, and deleted-but-held messages, with data-export consent disabled. Run an export; verify every in-scope item is present, out-of-scope items are absent, no secrets are present, and the bundle imports into a clean server.

**Acceptance Scenarios**:

1. **Given** custodian Carl has not consented to private data export, **When** Vera runs an export scoped to Carl, **Then** Carl's private channel messages, direct messages, and group direct messages are included.
2. **Given** an export scoped to Carl with a date range, **When** it completes, **Then** it contains exactly the in-scope messages sent within the range (inclusive), with full metadata, edit history, reactions, and attachments; nothing outside the range or the custodian set is included except the context described in FR-024.
3. **Given** a channel set is supplied, **When** the export runs, **Then** only those channels' messages are included, plus direct messages only if the request explicitly includes them; when no channel set is supplied, all channels and direct-message conversations the custodians participated in are included.
4. **Given** Carl deleted a message while under hold, **When** an export covering it runs, **Then** the message is included and marked as deleted, with when it was deleted.
5. **Given** a completed export, **When** its contents are inspected, **Then** it contains no password hashes, API keys, two-factor secrets, session data, scoped tokens, or delivery credentials.
6. **Given** a completed export bundle, **When** it is imported into a clean Zulip server, **Then** the import succeeds and reviewers can read the custodians' conversations as they appeared.
7. **Given** an export request referencing a user, channel, or hold that does not belong to Vera's organization, **When** it is submitted, **Then** it is refused without revealing whether the referenced object exists elsewhere.
8. **Given** an export finishes, **When** Vera views its status, **Then** it shows a manifest summarizing counts of messages, conversations, and attachments per custodian, and any item that could not be included is listed explicitly (the export never silently omits content).

---

### User Story 4 - Deliver exports to the customer's destination, on demand or on a schedule (Priority: P2)

Vera configures an export to be pushed to her organization's S3-compatible review store, or to notify a webhook with a fetch link, and optionally to repeat on a schedule (e.g., weekly incremental) while the matter is open.

**Why this priority**: Removes manual download handling for ongoing matters; valuable but the export itself (P1) is usable without it.

**Independent Test**: Configure a reachable S3-compatible test destination and a webhook test receiver; run an export; verify the bundle arrives, the webhook receives a completion notice with a short-lived link, retries occur on transient failure, and destinations at internal addresses are refused unless allowlisted by the server administrator.

**Acceptance Scenarios**:

1. **Given** an export configured with an S3-compatible destination (endpoint URL, region, bucket, credentials), **When** the export completes, **Then** the bundle is uploaded to that destination and a "delivered" audit entry is recorded with the destination (credentials redacted).
2. **Given** an export configured with a webhook (HTTPS only), **When** it completes, **Then** Zulip sends a completion notice containing the job identifier and a short-lived fetch link, and records the delivery.
3. **Given** the destination is temporarily unavailable, **When** delivery fails, **Then** it is retried with increasing delays up to a bounded number of attempts; after the final failure, the job shows "delivery failed" with the reason and the bundle remains available for download until expiry.
4. **Given** a destination URL that resolves to a loopback, private, link-local, or cloud-metadata address, **When** it is configured or used, **Then** the request is refused unless the server administrator has explicitly allowlisted that destination.
5. **Given** a delivery configuration with credentials, **When** jobs are listed, viewed, or audited, **Then** credentials are never shown; they can be replaced but not read back.
6. **Given** a weekly schedule for matter `LIT-2027-014`, **When** each run occurs, **Then** it exports content created or changed since the previous successful run, and each run is a separately audited job.
7. **Given** a schedule whose creating operator has lost the compliance role, **When** the next run is due, **Then** the run does not occur and the schedule is marked suspended until another compliance operator re-confirms it.

---

### User Story 5 - Manage export jobs and download bundles (Priority: P2)

Vera lists her organization's export jobs, checks status, obtains a short-lived download link, and deletes jobs and bundles she no longer needs.

**Why this priority**: Needed to retrieve exports without a delivery destination and to clean up; builds on Story 3.

**Independent Test**: Create jobs in two organizations; verify an operator in one sees and downloads only their own organization's jobs, links expire, and deletion removes the bundle and is audited.

**Acceptance Scenarios**:

1. **Given** completed jobs in organizations A and B, **When** an operator in A lists jobs, **Then** only A's jobs appear.
2. **Given** a job belonging to organization B, **When** an operator in A requests its status, download, or deletion using its identifier, **Then** the response is identical to that for a nonexistent job.
3. **Given** a completed job in A, **When** an operator in A requests a download, **Then** they receive a link that expires within a short window, and a "bundle downloaded" audit entry is recorded at the time the link is issued.
4. **Given** an issued download link, **When** it is used after expiry or by anyone after the job is deleted, **Then** access is refused.
5. **Given** a job, **When** an operator deletes it, **Then** the bundle is removed from storage, the job record shows it as deleted, and a "bundle deleted" audit entry is recorded; the audit entries about the job are not deleted.
6. **Given** an undelivered bundle older than the configured expiry window (default 30 days), **When** cleanup runs, **Then** the bundle is removed and the expiry is recorded in the audit trail.

---

### User Story 6 - Audit every compliance action (Priority: P2)

An external auditor, months later, reviews the compliance audit trail to confirm what was held and exported, by whom, with what scope, and where it was delivered.

**Why this priority**: The audit trail is what makes the process defensible; the data is recorded as part of Stories 1–5, and this story covers reviewing and exporting it.

**Independent Test**: Perform each compliance action via both an interactive session and an automation token; verify each produces exactly one audit entry with actor, credential type, matter, scope, destination, and timestamp, and that the trail can be filtered and exported.

**Acceptance Scenarios**:

1. **Given** any of: role granted/revoked, hold placed/released, export created, export completed/failed, export delivered/delivery failed, bundle downloaded, bundle deleted/expired, schedule created/changed/suspended, automation token minted/revoked, **When** it occurs, **Then** an audit entry records the acting user, whether a session or automation token was used (and which token), matter id, scope (custodians, range, channels), destination (redacted of secrets), and timestamp.
2. **Given** an action performed via an automation token, **When** the audit trail is viewed, **Then** the action appears, attributed to the token and its owning operator.
3. **Given** the audit trail, **When** an operator or owner filters it by matter, actor, action type, or date range, or exports it, **Then** the result contains all matching entries.
4. **Given** a compliance operator, **When** they attempt to edit or delete an audit entry, **Then** no such capability exists.

---

### User Story 7 - Automation token for SIEM/GRC integration (Priority: P3)

Vera mints a long-lived token restricted to compliance features so her organization's SIEM or GRC platform can create exports and poll status without a human session.

**Why this priority**: Enables automation; all functionality is usable interactively without it.

**Independent Test**: Mint a token; verify it works only for compliance features, is shown once, can be revoked, stops working when the minting operator loses the role, and its use is audited.

**Acceptance Scenarios**:

1. **Given** Vera has the compliance role, **When** she mints a compliance token, **Then** the token value is shown once, and the token appears (without its value) in her token list and in the active credentials list visible to owners.
2. **Given** a compliance token, **When** it is used to read messages, send messages, change settings, or call any non-compliance feature, **Then** the request is refused.
3. **Given** a compliance token, **When** Vera or an owner revokes it, or Vera loses the compliance role or is deactivated, **Then** the token stops working immediately.
4. **Given** a SIEM polls job status every few minutes, **When** an auditor views the audit trail, **Then** polling (read-only status checks) does not create per-request audit entries, but any state-changing action or download by the token does.

---

### Edge Cases

- **Custodian deletion while under hold** (PRD open question): permanent deletion of a held custodian's account is refused with an explanation naming that a compliance hold prevents it (without naming the matter to non-compliance users); deactivation is still allowed and preserves content.
- **Organization deletion or server-administrator data scrubbing** while holds are active: not blocked by this feature (server-level operations are outside the organization's control), but the server administrator is warned that active holds exist, and the action is logged.
- **Custodian is a bot**: bots can be custodians; their messages are held and exported the same way.
- **Custodian deactivated**: holds and exports work for deactivated users.
- **Message moved between channels or topics**: the export reflects the current location and includes the move/edit history.
- **Messages in a conversation between a custodian and non-custodians**: all messages in direct-message conversations the custodian participates in are in scope (both sides), since a one-sided conversation is not defensible; non-custodians' own private content outside those conversations is not included.
- **Channel set includes a channel the custodian never accessed**: no content from that channel is exported for that custodian; the manifest notes zero items.
- **Date range invalid** (end before start, or entirely in the future): request refused with a clear error.
- **Empty export** (no matching content): the job completes successfully with an empty, clearly labeled manifest.
- **Very large export**: processed in chunks in the background; status shows progress; no request-time timeout affects it.
- **Duplicate/overlapping exports**: allowed; each is a separate audited job.
- **Hold placed after content was already permanently removed**: the hold preserves only content still present; it cannot restore removed content, and this is documented.
- **Delivery destination redirects** to another host: redirects are not followed to destinations that would fail the outbound-address checks.
- **Compliance operator places a hold on or exports themselves, an owner, or another compliance operator**: allowed (legal authority covers any member), and audited like any other action.
- **Feature switch turned off with jobs in flight**: in-flight jobs stop at the next safe point and are marked cancelled; holds remain in force (preservation is never silently dropped).

## Requirements *(mandatory)*

### Functional Requirements

**Compliance role and availability**

- **FR-001**: The system MUST provide an organization-level "manage compliance" permission whose default membership is empty for new and existing organizations.
- **FR-002**: Only organization owners MUST be able to change the membership of the compliance permission; holding the compliance permission MUST NOT grant the ability to change it.
- **FR-003**: Holding the compliance permission MUST NOT grant any administrative capability (organization settings, user management, channel management) and MUST NOT grant access to message content through any non-compliance surface.
- **FR-004**: Owners and administrators MUST NOT have compliance capabilities unless they are explicitly members of the compliance permission.
- **FR-005**: All compliance features MUST be unavailable unless the server administrator has enabled them server-wide.
- **FR-006**: Each compliance request MUST re-check the caller's current compliance permission and active status; removed or deactivated operators, and their tokens, MUST lose access immediately.

**Legal holds**

- **FR-007**: Compliance operators MUST be able to create a hold with a matter identifier (free text, required) and one or more custodians from their own organization, and to release it; released holds MUST remain viewable.
- **FR-008**: While a user is under any active hold, the system MUST preserve the in-scope content: messages the custodian sent, all messages in direct-message and group direct-message conversations the custodian participates in, their edit histories, reactions, and attachments.
- **FR-009**: User-initiated or administrator-initiated message deletion of preserved content MUST continue to remove it from all user-facing views as today, while retaining it in preserved storage that is accessible only through compliance export.
- **FR-010**: Retention-policy expiry and periodic permanent cleanup of deleted content MUST skip preserved content while any covering hold is active, and MUST resume normal processing after the last covering hold is released.
- **FR-011**: Permanent deletion of a custodian's account MUST be refused while the custodian is under an active hold.
- **FR-012**: The existence of a hold MUST NOT be revealed to the custodian or to any user without the compliance permission through any user-facing surface, notification, or API response; organization owners MAY see that holds exist (count and matter ids) for oversight, but not edit them.
- **FR-013**: Preservation MUST NOT change deletion or retention behavior for content not covered by an active hold.

**Scoped export**

- **FR-014**: Compliance operators MUST be able to request an export specifying one or more custodians, an optional inclusive date range, an optional channel set, and whether direct messages are included (default: included).
- **FR-015**: Compliance exports MUST include in-scope private-channel and direct-message content regardless of the custodians' personal data-export consent settings.
- **FR-016**: Each export MUST include, for in-scope messages: content, sender, recipients/conversation, timestamps, edit history, moves, reactions, attachments, and deleted-while-held status with deletion time.
- **FR-017**: Each export MUST include the custodians' user records and associated configuration (profile, custom profile fields, channel memberships and their history, settings) as needed for faithful review.
- **FR-018**: Exports MUST NOT include authentication or authorization secrets: password hashes, API keys, two-factor secrets and recovery codes, session data, compliance tokens, or delivery credentials.
- **FR-019**: Export bundles MUST be importable into a clean Zulip server such that reviewers can read the in-scope conversations as they appeared.
- **FR-020**: Each completed export MUST include a manifest listing scope, counts per custodian and conversation, and an explicit list of any items that could not be included with the reason; an export MUST NOT complete as "succeeded" while silently omitting in-scope content.
- **FR-021**: All custodians, channels, holds, and jobs referenced in a request MUST belong to the caller's organization; references to anything else MUST be refused with the same response as a nonexistent reference.
- **FR-022**: Exports MUST run in the background, MUST support exports larger than can be processed in one step, and MUST expose status (queued, running, succeeded, failed, cancelled) and progress.
- **FR-023**: The system MUST refuse invalid scopes (no custodians, end date before start date) with a clear error.
- **FR-024**: Exports MUST include the minimum identity information (name, email, user id) of non-custodian participants in exported conversations needed to make the conversations readable and importable, and MUST NOT include those participants' private content outside in-scope conversations or their configuration.

**Delivery**

- **FR-025**: Compliance operators MUST be able to attach an optional delivery destination to an export: a webhook URL (HTTPS required) or an S3-compatible destination (endpoint URL, region, bucket, optional path prefix, credentials).
- **FR-026**: Webhook delivery MUST send a completion notice containing the job identifier, status, manifest summary, and a short-lived fetch link; the notice MUST NOT contain message content.
- **FR-027**: S3-compatible delivery MUST upload the bundle and manifest to the specified bucket at any S3-compatible endpoint the server permits.
- **FR-028**: All outbound delivery requests MUST apply the same outbound-address protections the server uses for other user-configured outbound requests: requests (including after redirects and DNS resolution) to loopback, private, link-local, and cloud-metadata addresses MUST be refused unless the destination is on a server-administrator-maintained allowlist.
- **FR-029**: Delivery credentials MUST be stored encrypted, MUST be write-only (never returned by any interface, log, or audit entry), and MUST be deleted when the export/schedule they belong to is deleted.
- **FR-030**: Failed deliveries MUST be retried with increasing delay up to a bounded number of attempts (default 5 over about 24 hours); final failure MUST be reflected in job status and the audit trail.
- **FR-031**: Compliance operators MUST be able to create, pause, edit, and delete recurring export schedules (daily, weekly, or monthly) tied to a matter; each run MUST export content created or changed since the previous successful run and MUST be a separate audited job.
- **FR-032**: A schedule MUST be suspended automatically when its creating operator loses the compliance permission or is deactivated, until another operator re-confirms it.

**Job management and download**

- **FR-033**: Compliance operators MUST be able to list their organization's export jobs, view a job's status and manifest, obtain a download link, and delete a job and its bundle.
- **FR-034**: Download links MUST be valid only for a short window (default 15 minutes), MUST be bound to the specific job, and MUST stop working once the job is deleted or the bundle expires.
- **FR-035**: Job and hold identifiers presented to clients MUST NOT allow access to or enumeration of other organizations' objects; authorization MUST check organization ownership on every operation.
- **FR-036**: Bundles MUST be stored encrypted at rest and MUST be automatically removed after a configurable window (default 30 days) whether or not delivered, unless the operator deletes them sooner.
- **FR-037**: Deleting a job MUST remove the bundle but MUST NOT remove audit entries about that job.

**Audit**

- **FR-038**: Every compliance action listed in User Story 6 scenario 1 MUST produce an audit entry containing the acting user, credential type and token identity (if any), matter id, scope, destination with secrets redacted, outcome, and timestamp.
- **FR-039**: Actions performed with compliance tokens MUST be audited identically to interactive actions; no credential type MUST be excluded from the audit trail or from owners' view of active credentials.
- **FR-040**: Read-only status and list requests MUST NOT create per-request audit entries; downloads MUST always be audited.
- **FR-041**: Compliance operators and organization owners MUST be able to view, filter (by matter, actor, credential, action, date range), and export the compliance audit trail; no user MUST be able to edit or delete compliance audit entries through the product.
- **FR-042**: Changes to compliance-permission membership MUST be audited.

**Automation tokens**

- **FR-043**: Compliance operators MUST be able to mint, name, list, and revoke compliance tokens; the token value MUST be shown only at creation.
- **FR-044**: Compliance tokens MUST authorize only compliance features and MUST be refused everywhere else.
- **FR-045**: Compliance tokens MUST be invalidated immediately when revoked by their creator or an owner, or when the creator loses the compliance permission or is deactivated.
- **FR-046**: Owners MUST be able to see and revoke all compliance tokens in their organization.

**Abuse resistance**

- **FR-047**: Compliance features MUST be rate-limited per user and per token, with export creation limited more strictly than status reads.
- **FR-048**: Compliance surfaces MUST be documented for owners, including that exports bypass per-member consent and that holds are confidential.

### Key Entities

- **Compliance permission**: An organization setting naming which users/groups are compliance operators. Default empty; owner-managed.
- **Legal hold**: A matter identifier, organization, creator, creation time, release time (if released), releaser, and set of custodians. Active when not released.
- **Custodian preservation status**: Derived from whether a user is in any active hold; drives preservation of in-scope content.
- **Compliance export job**: Organization, creator (user and credential), optional matter/hold reference, scope (custodians, date range, channel set, include-DMs), state, progress, manifest, bundle location, expiry time, optional delivery configuration reference, optional schedule reference, timestamps.
- **Delivery destination**: Type (webhook or S3-compatible), non-secret settings (URL/endpoint, region, bucket, prefix), and encrypted write-only credentials; delivery attempt history.
- **Export schedule**: Organization, matter, scope, frequency, last successful run cutoff, state (active, paused, suspended), creator.
- **Compliance token**: Name, owning operator, organization, creation time, last-used time, revocation time; restricted to compliance features.
- **Compliance audit entry**: Action type, actor, credential, matter, scope, redacted destination, outcome, timestamp; immutable through the product.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 3 design-partner organizations run scheduled compliance exports within the first month of availability.
- **SC-002**: Zero "incomplete export" escalations from legal reviewers; in acceptance testing, 100% of seeded in-scope items (including private-channel, direct, group direct, edited, reacted, attachment-bearing, and deleted-while-held messages) appear in the export.
- **SC-003**: 100% of seeded secrets (password hashes, API keys, two-factor secrets, tokens, delivery credentials) are absent from export bundles, audit entries, and job views.
- **SC-004**: Export plus delivery success rate is at least 99% over rolling 30 days, excluding failures caused by customer destinations being misconfigured.
- **SC-005**: 100% of compliance actions (by session or token) in acceptance testing produce exactly one corresponding audit entry; an auditor can answer "what was exported, by whom, for which matter, and where it was sent" for any job from the audit trail alone.
- **SC-006**: 0 content items covered by an active hold are permanently removed by deletion, retention, or cleanup during testing.
- **SC-007**: 0 cross-organization accesses succeed in authorization testing across all compliance operations.
- **SC-008**: 0 delivery requests reach loopback, private, link-local, or cloud-metadata addresses that are not on the server administrator's allowlist.
- **SC-009**: A compliance operator can place a hold and start a scoped export in under 5 minutes; an export of a custodian with 100,000 messages completes within 1 hour.
- **SC-010**: Completed bundles import into a clean server without errors in 100% of acceptance runs.

## Assumptions

- **Automation token visibility (PRD §6.6 overridden)**: Compliance-token activity is not hidden from audit or active-credential listings, because hiding it would contradict PRD §7 and the auditor persona and would let a powerful credential act invisibly. Log noise is addressed by not auditing read-only polling and by filtering.
- **Secrets excluded from export (PRD §6.3 narrowed)**: "Complete, faithful snapshot … user records and associated configuration" is read as complete *content and configuration*, excluding authentication secrets, matching how the existing organization export already omits API keys and passwords while remaining importable.
- **Outbound protections for destinations (PRD §6.4 qualified)**: On-premises/private-address S3-compatible endpoints (e.g., MinIO) are supported only via a server-administrator allowlist; on Zulip Cloud, partners' endpoints are allowlisted during onboarding. This preserves the on-prem requirement without exposing internal services to organization users.
- **Organization-scoped identifiers (PRD §6.5 qualified)**: Identifiers may remain sequential internally; security relies on per-organization authorization on every operation, with indistinguishable "not found" responses.
- **Consent bypass**: Bypassing per-member export consent is retained as the PRD's deliberate legal-authority policy, bounded by the explicit, owner-granted, audited compliance role and documented for owners.
- **Hold scope**: "A custodian's messages" means messages they sent plus all messages in direct/group-direct conversations they participate in. Channel messages sent by others are not held, because they are not the custodian's content.
- **Export context**: An "in-scope conversation" is a direct/group-direct conversation the custodian participates in, or a topic in an in-scope channel in which the custodian sent a message within the date range; all messages in those conversations within the range are exported so reviewers see both sides. Direct messages between non-custodians are never included.
- **Custodian deletion (PRD open question)**: Permanent account deletion of a held custodian is refused; deactivation is allowed.
- **Custodian notification after matter close (PRD open question)**: Custodians are not notified, per legal guidance.
- **Owner oversight**: Owners can see holds exist and view the compliance audit trail and tokens (oversight without operating), consistent with separation of duties.
- **Defaults**: download links 15 minutes; bundle expiry 30 days (configurable by the server administrator); delivery retries 5 attempts over ~24 hours; schedule frequencies daily/weekly/monthly; all configurable by the server administrator.
- **Date range semantics**: Inclusive, interpreted in UTC, applied to message send time; edits to in-range messages are included regardless of edit time.
- **Feature switch**: Off by default on self-hosted servers; enabled per design partner on Zulip Cloud first.
- **Out of scope**: in-product review/redaction UI; cross-organization discovery; changes to end-user deletion UX; custodian notification; content search within exports.
- **Dependencies**: reuses the existing organization export serialization, the existing message archive used for deletion/retention, existing outbound-request protections for user-configured URLs, the existing organization audit log, and the existing background job infrastructure.
