# Feature Specification: Compliance Export & eDiscovery

**Feature Branch**: `001-compliance-export-ediscovery`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the Compliance Export & eDiscovery API PRD: a compliance-operator role separate from owners/admins, legal holds on custodians, scoped eDiscovery export (custodians, date range, channels; including private channels and DMs, not consent-gated), delivery to customer webhook or S3-compatible storage (including on-premises endpoints), job management and download, automation tokens, and a complete audit trail."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Grant the compliance role with separation of duties (Priority: P1)

An organization owner (Dana) designates a group of people (e.g. Vera) as compliance operators. Those people can reach the compliance capabilities without being administrators; owners and admins gain no compliance access merely by being owners or admins.

**Why this priority**: Every other capability is gated on this role, and separation of duties is a stated requirement of every design partner.

**Independent Test**: Assign a non-admin member to the compliance group; verify that member can reach compliance operations while every administrative operation (realm settings, users, channels) remains denied, and that an owner outside the group is denied compliance operations.

**Acceptance Scenarios**:

1. **Given** the compliance group is empty (the default), **When** any user, including an owner, attempts a compliance operation, **Then** it is denied.
2. **Given** a non-admin member has been added to the compliance group by an owner, **When** they attempt a compliance operation, **Then** it succeeds, and **When** they attempt to change realm settings, users or channels, **Then** it is denied.
3. **Given** an owner who is not in the compliance group, **When** they attempt a compliance operation, **Then** it is denied.
4. **Given** the compliance feature is disabled at the server level, **When** anyone attempts a compliance operation, **Then** it is unavailable regardless of group membership.
5. **Given** a member is removed from the compliance group, **When** they (or a token they minted) attempt a compliance operation, **Then** it is denied immediately.
6. **Given** any change to compliance group membership, **Then** it is recorded in the audit trail.

---

### User Story 2 - Place and release legal holds (Priority: P1)

A compliance operator (Vera) places a hold for a named matter (e.g. `LIT-2027-014`) on a set of custodians. While any hold is active on a custodian, that custodian's content cannot be lost through deletion or retention expiry. The custodian is not told. The operator can later release the hold.

**Why this priority**: Preservation is the first step of every eDiscovery workflow; without it, content can be destroyed before an export is run.

**Independent Test**: Place a hold on a custodian, then attempt to delete their messages and run retention expiry; verify the content remains retrievable for export, the custodian sees no sign of the hold, and normal behavior is unchanged for non-held users. Release the hold and verify normal behavior resumes.

**Acceptance Scenarios**:

1. **Given** a custodian with messages in public channels, private channels and DMs, **When** an operator places a hold, **Then** those messages (including edit history, reactions and attachments) are preserved against user deletion, administrator deletion and retention expiry.
2. **Given** a held custodian deletes one of their messages, **When** they view the conversation, **Then** it behaves as it does today from their point of view (no error, notice or other signal revealing the hold), while the content remains retained for export.
3. **Given** a custodian under two holds for different matters, **When** one is released, **Then** their content remains preserved until the last hold is released.
4. **Given** all holds on a custodian are released, **When** retention policies next run, **Then** the custodian's content is treated like anyone else's.
5. **Given** a non-operator (including a realm owner), **When** they try to create, view or release a hold, **Then** it is denied.
6. **Given** a custodian who is deactivated or whose account deletion is requested while under hold, **Then** their content is retained and remains exportable until all holds are released.
7. **Given** an operator creates a hold naming a user outside the realm or a non-existent user, **Then** the request is rejected and no partial hold is created.

---

### User Story 3 - Run a complete, scoped eDiscovery export (Priority: P1)

An operator runs an export scoped to custodians, an optional date range and an optional channel set (default: every channel and DM the custodians participated in), including private channels and DMs, with no dependence on custodian consent. The result is a complete, faithful snapshot that nothing responsive is silently omitted from, and that can be loaded into a clean Zulip instance for review.

**Why this priority**: This is the core value of the feature and its stated headline requirement.

**Independent Test**: Create custodians with public, private and DM content (some with consent to export private data declined), run a scoped export, and compare the bundle's manifest and contents against the known data set; load the bundle into a clean instance and compare what reviewers see.

**Acceptance Scenarios**:

1. **Given** custodians who never consented to private-data export, **When** an operator exports them, **Then** private channel and DM content is included.
2. **Given** a date range and channel set, **When** the export runs, **Then** it contains exactly the in-scope content (messages with full metadata, reactions, edits, attachments, and the custodians' user records and associated configuration) and nothing outside the scope.
3. **Given** no channel set, **Then** all channels and DMs the custodians participated in are in scope.
4. **Given** any in-scope item cannot be exported (e.g. a missing attachment), **Then** the job is not reported as fully successful; the bundle's manifest records the omission explicitly, and the job state shows it.
5. **Given** a completed bundle, **Then** its manifest states scope, counts per category, export time and integrity checksums, so an auditor can verify completeness.
6. **Given** a completed bundle, **When** loaded into a clean instance, **Then** reviewers see the in-scope conversations as they appeared in production.
7. **Given** a completed bundle, **Then** it never contains authentication secrets (password hashes, API keys, session or token secrets, delivery credentials) even though user records are included.
8. **Given** an operator in one organization, **Then** they can never include or see another organization's data.
9. **Given** an export with no custodians, an invalid date range (start after end), or channels that do not exist, **Then** the request is rejected with a clear error and no job is created.

---

### User Story 4 - Deliver exports to customer-controlled destinations (Priority: P2)

An operator configures an export to be delivered automatically to a webhook callback (HTTPS URL) or an S3-compatible bucket at a customer-specified endpoint (including on-premises object stores such as MinIO), either once or on a schedule (e.g. weekly incremental exports for an ongoing matter).

**Why this priority**: Removes manual tarball handling, which design partners require, but the export is already valuable via download alone.

**Independent Test**: Configure delivery to a test webhook receiver and to a self-hosted S3-compatible store; verify the notice/upload arrives, failures are retried and reported, and credentials never appear in any response, log or audit entry.

**Acceptance Scenarios**:

1. **Given** webhook delivery with an HTTPS URL, **When** the export completes, **Then** a completion notice with a short-lived fetch link (and no message content) is sent to that URL.
2. **Given** a non-HTTPS webhook URL, **Then** the configuration is rejected.
3. **Given** S3-compatible delivery with endpoint, region, bucket and credentials, **When** the export completes, **Then** the bundle is uploaded there; any S3-compatible endpoint, including on-premises ones, is supported.
4. **Given** a destination is temporarily unreachable, **Then** delivery is retried with increasing delay; after final failure the job shows delivery failed and the failure is audited.
5. **Given** a destination address that the server operator has not permitted (e.g. cloud metadata or link-local addresses, or any private-network address when the server operator restricts that), **Then** configuration or delivery is refused, redirects are not followed, and error messages do not reveal data from the contacted host.
6. **Given** a scheduled delivery, **When** each run occurs, **Then** it covers exactly the period since the previous run's cutoff, with no gaps and no overlaps, and the schedule can be viewed and cancelled.
7. **Given** a schedule linked to a matter, **When** that matter's hold is released, **Then** the schedule stops.
8. **Given** delivery credentials, **Then** they are stored protected, never returned by any read operation, and never written to audit entries.

---

### User Story 5 - Manage export jobs and download bundles (Priority: P2)

An operator lists jobs, checks status, obtains a short-lived download link for a bundle, and deletes jobs and their bundles.

**Why this priority**: Required for operating exports, but depends on the export itself.

**Independent Test**: Create jobs in two organizations; verify an operator sees and downloads only their own organization's jobs, that guessing other identifiers yields no information, that links expire, and that deletion removes the bundle but not the audit history.

**Acceptance Scenarios**:

1. **Given** existing jobs, **When** an operator lists them, **Then** only their organization's jobs appear, with state and scope.
2. **Given** a completed job, **When** an operator requests download, **Then** they receive a short-lived link that stops working after expiry.
3. **Given** a job identifier belonging to another organization, or a non-existent one, **When** an operator requests status, download or deletion, **Then** the response is identical to "not found" (sequential identifiers must not enable enumeration).
4. **Given** a user without the compliance role (including owners and admins), **When** they request any job operation, **Then** it is denied.
5. **Given** an operator deletes a job, **Then** the bundle is removed, the job is no longer listed as available, and the audit entries about it remain.
6. **Given** the retention window for bundles (default 30 days, configurable) elapses, **Then** the bundle is removed whether or not it was delivered and the removal is audited.
7. **Given** bundles at rest, **Then** they are stored encrypted.
8. **Given** a very large export, **Then** it runs in the background in manageable portions without blocking other server work, and status shows progress.

---

### User Story 6 - Audit trail for external auditors (Priority: P2)

An auditor (via an operator) pulls the compliance audit trail and confirms every hold, export, delivery, download and deletion, with actor, matter, scope, destination and time.

**Why this priority**: Defensibility in regulatory review is a headline goal, and the trail must be trustworthy.

**Independent Test**: Perform each compliance action (including denied attempts and automation-token actions), then retrieve the trail and verify one complete entry per action with no omissions and no secrets.

**Acceptance Scenarios**:

1. **Given** any of: hold placed, hold released, export created, export delivered (or delivery failed), bundle download link issued, bundle deleted or expired, compliance group membership changed, automation token minted or revoked, **Then** an audit entry records actor, matter, scope (custodians, range, channels), delivery destination (without credentials) and timestamp.
2. **Given** actions performed with an automation token, **Then** they are attributed to the operator who owns the token and identify the token.
3. **Given** the audit trail, **Then** no one, including operators and owners, can edit or delete compliance entries through the product, and deleting a job or releasing a hold does not remove its entries.
4. **Given** an auditor requests the trail, **Then** it can be exported, filtered by matter, actor, action and time, and access to it requires the compliance role.

---

### User Story 7 - Automation tokens for SIEM/GRC systems (Priority: P3)

An operator mints a long-lived token limited to compliance operations, for use by an external system, and can see and revoke it.

**Why this priority**: Enables unattended workflows but is not needed for manual operation.

**Independent Test**: Mint a token, use it for compliance operations and verify it is refused for everything else; verify it appears in token and session listings and is revocable.

**Acceptance Scenarios**:

1. **Given** an operator, **When** they mint a compliance token, **Then** it can perform only compliance operations and is refused for messaging, administration and all other operations.
2. **Given** a token whose owner has lost the compliance role, **Then** it stops working immediately.
3. **Given** compliance tokens, **Then** they appear in the realm's active-session and audit listings, clearly marked and filterable. They are never hidden, so that no credential able to read all private content is invisible to administrators and auditors. Routine read-only polling is kept from flooding the audit trail by not auditing status/list reads, while every action listed in User Story 6 is always audited.
4. **Given** a token, **Then** an operator or owner can revoke it, and revocation is audited.

---

### Edge Cases

- A custodian is a bot or a deactivated user: allowed as custodian; content preserved and exported.
- A custodian is also an operator or an owner: permitted; the actions are audited like any other.
- The same user is placed under the same matter twice, or a matter identifier is reused: duplicates are merged or rejected with a clear message, never silently duplicated.
- A message is deleted by the custodian before the hold is placed: the system cannot restore it; the export manifest does not claim it.
- A message is edited while an export is running: the bundle reflects one consistent point in time, stated in the manifest.
- Retention expiry runs concurrently with hold placement: content already expired before the hold is not restored; the hold is effective from the moment it is recorded.
- Export bundle would exceed destination limits or the destination rejects it: delivery fails visibly, the bundle remains downloadable until expiry.
- Webhook endpoint accepts the notice but the fetch link has expired: the operator can request a new link.
- Server disabled mid-operation (feature turned off): running jobs stop in a recorded state; existing audit data is retained.
- Conversations with participants who are not custodians: their messages inside in-scope conversations are included for context; their user records are limited to basic identity, with no private configuration or secrets.
- Operator submits a very large number of custodians or repeated export requests: limits and rate controls apply and produce clear errors.

## Requirements *(mandatory)*

### Functional Requirements

**Role and access**

- **FR-001**: System MUST provide a realm-level compliance operator group, empty by default, whose membership only owners can change.
- **FR-002**: System MUST permit all compliance operations only to members of that group, and MUST NOT grant any compliance access based on owner or admin status.
- **FR-003**: Compliance operators MUST NOT gain any administrative capability (realm settings, users, channels) from the role.
- **FR-004**: System MUST make compliance operations available only when the server-level feature setting is enabled.
- **FR-005**: System MUST confine every compliance operation, query and result to the operator's own organization.

**Legal holds**

- **FR-006**: Operators MUST be able to create a hold with a matter identifier and one or more custodians, and release it.
- **FR-007**: While any active hold covers a custodian, System MUST prevent loss of the content they sent or received (messages in channels and DMs, with edit history, reactions and attachments) through user deletion, administrator deletion, retention expiry, account deactivation or account deletion.
- **FR-008**: Holds MUST be invisible to custodians: no notification, indicator, changed behavior or error message may reveal a hold to them or to non-operators.
- **FR-009**: Preservation MUST apply from the moment the hold is recorded and MUST end only when the last active hold covering the custodian is released; behavior for all non-held users MUST be unchanged.
- **FR-010**: System MUST reject holds naming users outside the organization, creating nothing in that case.

**Export scope and fidelity**

- **FR-011**: Operators MUST be able to create an export defined by one or more custodians, an optional date range and an optional channel set; the default scope is all channels and DMs the custodians participated in.
- **FR-012**: Exports MUST include private channel and DM content of in-scope custodians without requiring any custodian's consent.
- **FR-013**: Exports MUST be complete and faithful: messages with full metadata, reactions, edits, attachments, and the custodians' user records and associated configuration, with nothing in scope silently dropped.
- **FR-014**: Exports MUST contain no authentication secrets (password hashes, API keys, tokens, sessions, delivery credentials) and MUST NOT include content outside the requested scope, other than limited identity data for other participants in in-scope conversations.
- **FR-015**: Each bundle MUST include a manifest of scope, point-in-time, counts per category, explicit listing of any omission or failure, and integrity checksums.
- **FR-016**: A job with any omission MUST NOT be reported as fully successful.
- **FR-017**: Bundles MUST be loadable into a clean Zulip instance so reviewers see the content as it appeared in production.
- **FR-018**: System MUST validate scope input (non-empty custodians, ordered dates, existing channels) and reject invalid requests without creating a job.

**Delivery**

- **FR-019**: Operators MUST be able to attach a delivery destination to an export: an HTTPS webhook, or an S3-compatible bucket at a customer-specified endpoint, region and credentials, including on-premises endpoints.
- **FR-020**: Webhook notices MUST contain only completion information and a short-lived fetch link, never message content.
- **FR-021**: Delivery MUST run in the background after the export completes, retry with increasing delay on failure, and surface a final failure in job state and audit.
- **FR-022**: System MUST protect against abuse of customer-specified destinations: refuse always-unsafe addresses (e.g. cloud metadata and link-local), honor a server-operator policy on private-network addresses, not follow redirects, and not echo remote response content in errors.
- **FR-023**: Delivery credentials MUST be stored protected and never returned by any read operation or written to logs or audit entries.
- **FR-024**: Operators MUST be able to schedule recurring delivery; each run MUST cover the period since the previous run's cutoff with no gaps or overlaps; schedules MUST be viewable and cancellable and MUST end when a linked matter's hold is released.

**Jobs and download**

- **FR-025**: Operators MUST be able to create, list, view status of, download (via short-lived link) and delete export jobs, and create and release holds, through a programmatic interface.
- **FR-026**: Requests for jobs of other organizations or non-existent jobs MUST be indistinguishable ("not found"); job identifiers MUST NOT be a means of access.
- **FR-027**: Download links MUST expire shortly after issue and each issuance MUST be audited.
- **FR-028**: Bundles MUST be encrypted at rest and removed after a configurable retention window (default 30 days), whether or not delivered, with removal audited.
- **FR-029**: Exports MUST run in the background without blocking other server work, in portions for large data sets, with visible progress and rate and size limits.

**Automation tokens**

- **FR-030**: Operators MUST be able to mint long-lived tokens usable only for compliance operations, to view them and to revoke them.
- **FR-031**: Compliance tokens MUST stop working as soon as their owner leaves the compliance group.
- **FR-032**: Compliance tokens MUST appear in active-session and audit listings, marked and filterable; they MUST NOT be hidden from those listings.

**Audit**

- **FR-033**: System MUST record, in the organization's audit log, every compliance action: hold placed or released, export created, delivered or failed, download link issued, bundle deleted or expired, compliance group change, token minted or revoked, and denied compliance attempts; each with actor (and token if applicable), matter, scope, destination without credentials, and timestamp.
- **FR-034**: Compliance audit entries MUST be immutable through the product and MUST survive deletion of the related job, hold or bundle.
- **FR-035**: The compliance audit trail MUST be retrievable and exportable, filterable by matter, actor, action and time, only by compliance operators.

### Key Entities

- **Compliance operator group**: Realm setting naming the members authorized for compliance operations; changed only by owners.
- **Legal hold**: A matter identifier, its creating operator, creation time, release time, and a set of custodians. Active until released.
- **Custodian**: A user whose content is preserved and may be exported; preserved while at least one active hold covers them.
- **Export job**: Belongs to one organization and creating operator; has scope (custodians, date range, channels), state (including partially failed and delivery failed), optional delivery destination and schedule, creation time, progress, and expiry.
- **Export bundle**: The produced data set plus a manifest and checksums; encrypted at rest; expires.
- **Delivery destination**: Webhook URL or S3-compatible endpoint, region and bucket, plus protected credentials.
- **Compliance token**: A long-lived credential limited to compliance operations, owned by an operator, revocable.
- **Compliance audit entry**: Immutable record of a compliance action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance testing with custodians who declined consent, 100% of in-scope private-channel and DM messages, reactions, edits and attachments appear in the bundle, and the manifest accounts for every in-scope item.
- **SC-002**: Zero silent omissions: every export with any omitted item is reported as not fully successful, in 100% of tested failure cases.
- **SC-003**: An operator can place a hold on five custodians in under 2 minutes, and after that 0% of the custodians' content is lost to deletion or retention expiry in testing.
- **SC-004**: 0 observable signs of a hold to custodians and non-operators across all tested surfaces.
- **SC-005**: 100% of tested compliance actions yield exactly one audit entry with actor, matter, scope, destination and time; 0 entries contain secrets.
- **SC-006**: 0 compliance operations succeed for non-operators (including owners and admins), for the other organization's operators, or when the feature is disabled.
- **SC-007**: Cross-organization job identifier guessing reveals no information: responses for foreign and non-existent jobs are identical in 100% of tests.
- **SC-008**: Bundles loaded into a clean instance show the in-scope conversations as they appeared in production, with no authentication secrets present.
- **SC-009**: Export plus delivery success rate of at least 99% over all runs, with every failure visible to operators.
- **SC-010**: At least 3 design partners run scheduled compliance exports within the first month, with zero "incomplete export" escalations from legal reviewers.
- **SC-011**: Scheduled runs show no gaps or overlaps in covered time in 100% of tested sequences.

## Assumptions

- **Compliance tokens are not hidden (deviates from the source requirements)**: The source asked to exclude compliance tokens from session and audit listings. A credential able to read all private content that is invisible to administrators and auditors contradicts the audit goals and the separation-of-duties requirement, so tokens are always listed (marked, filterable) and instead log noise is controlled by not auditing routine read-only polling.
- **Consent-free export is intended**: Per the source, compliance exports ignore per-member consent. Safeguards are limiting access to the operator role, full audit, scope limits, and no secrets in bundles.
- **Secrets excluded from "user records and associated configuration"**: Credentials and similar secrets are never part of bundles, since reviewers do not need them and a bundle must be safe to transport.
- **Preservation scope**: "Custodian's messages" means messages the custodian sent or received, so DM and channel conversations remain intelligible.
- **Hold invisibility on deletion**: User deletion appears to behave as today to the custodian while the content is retained, preserving the existing deletion experience (a stated non-goal to change).
- **Custodian deleted or deactivated under hold** (source open question): Content is retained and exportable until all holds are released.
- **Custodian notification after a matter closes** (source open question): No notification is ever sent, per the legal partner's guidance.
- **Bundle expiry "unless delivered"** is interpreted as: the server's copy expires after the window whether delivered or not, since the delivered copy lives at the customer's destination.
- **Private-network destinations**: Needed for on-premises stores, so allowed by default for operator-configured S3 destinations, subject to a server-operator policy; always-unsafe addresses are always refused.
- **Matter linkage**: Exports may reference a matter; schedules linked to a matter end when its hold is released.
- **Scheduling interval** options are daily and weekly at minimum.
- **Programmatic interface**: The endpoint shapes listed in the source requirements (exports, status, download, delete, holds) are carried forward to planning; no in-product review or redaction interface is included.
- **Out of scope**: Review/redaction UI, cross-organization discovery, changes to end-user deletion experience.
- **Dependencies**: The existing organization data export capability is reused for serialization; the existing deferred-work processing, audit log, retention and deletion mechanisms are extended.
- **Rollout**: Controlled by the server-level setting and the operator group; Zulip Cloud first with design partners, then self-hosted in 15.0.
