# Feature Specification: Compliance Export & eDiscovery

**Feature Branch**: `001-compliance-export-ediscovery` (no branch created; no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the Compliance Export & eDiscovery API described in the PRD (epic ZS-4907): a compliance operator role, legal holds on custodians, scoped custodian-based eDiscovery export that includes private channels and DMs, delivery to customer-specified destinations, job management, an audit trail, and automation tokens."

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.
-->

### User Story 1 - Grant discovery rights without granting administration (Priority: P1)

An organization owner grants the compliance operator role to a member (for example, Vera at Larksfield Capital). The operator can use the compliance surfaces (legal holds, exports, delivery configuration, and the audit trail) but cannot change organization settings, manage users, or manage channels. The owner does not need to run exports personally.

**Why this priority**: Separation of duties is a stated requirement from every design partner. Every other story depends on this role existing and being correctly bounded.

**Independent Test**: Grant the role to one ordinary member. Verify the member can open the compliance surfaces, verify every administrative action is refused for that member, and verify a member without the role cannot open the compliance surfaces at all.

**Acceptance Scenarios**:

1. **Given** an owner and an ordinary member, **When** the owner grants the compliance operator role to the member, **Then** the member can use the compliance surfaces and is not shown as an owner or administrator.
2. **Given** a compliance operator who is not an administrator, **When** they try to change organization settings, add or deactivate users, or change channel settings, **Then** each attempt is refused and nothing changes.
3. **Given** a realm owner who has not been granted the compliance operator role, **When** they try to place a legal hold or run an export, **Then** the attempt is refused. Owners may grant and revoke the role but do not hold it implicitly.
4. **Given** a member without the compliance operator role, **When** they try to reach any compliance surface, **Then** the attempt is refused.
5. **Given** a compliance operator whose role is revoked, **When** they next try to use a compliance surface, **Then** the attempt is refused.

---

### User Story 2 - Place and release a legal hold on custodians (Priority: P1)

A compliance operator places a legal hold for matter `LIT-2027-014` on five custodians. While the hold is active, the custodians' messages in every channel and direct message are preserved: they cannot be removed by message deletion or by retention-policy expiry, so they remain available for export for the life of the matter. The custodians are not told about the hold.

**Why this priority**: Preservation is the first thing a legal team needs. Without it, content can be lost before any export runs.

**Independent Test**: Place a hold on one member who has messages in a public channel, a private channel, and a direct message. Have that member delete a message and have retention policy run. Verify that all of the content is still available to compliance exports and that a non-held member's content is still deleted under the normal rules.

**Acceptance Scenarios**:

1. **Given** a custodian under an active hold, **When** the custodian deletes one of their own messages, **Then** the message is preserved and remains available to compliance exports.
2. **Given** a custodian under an active hold and a retention policy that would otherwise expire their messages, **When** retention runs, **Then** their held messages are not removed.
3. **Given** a member who is not under any hold, **When** deletion and retention run, **Then** their content is handled exactly as it was before this feature existed.
4. **Given** a custodian under an active hold, **When** the custodian uses any part of the product or its API, **Then** nothing reveals that a hold exists, including on their own profile and in their own settings.
5. **Given** a custodian who is under two active holds for two matters, **When** one hold is released, **Then** the custodian's content remains preserved until the second hold is also released.
6. **Given** the last active hold on a custodian is released, **When** retention runs afterward, **Then** the custodian's content is handled under the normal retention rules again. Content that was preserved during the hold is not automatically purged at release.

---

### User Story 3 - Run a complete, scoped eDiscovery export (Priority: P1)

A compliance operator creates an export for a set of custodians, with an optional date range and an optional channel set. The export includes the custodians' private channels and direct messages. Nothing responsive is silently left out, and the bundle can be loaded into a clean Zulip instance so that reviewers see the content as it appeared in production.

**Why this priority**: This is the core product. An export that omits responsive content creates spoliation risk, so completeness and fidelity are the headline requirements.

**Independent Test**: Seed a realm with a custodian who has messages in a public channel, a private channel, and a group direct message, including edited messages, reactions, and attachments. Run an export for that custodian with no date range and no channel filter. Confirm that every seeded message appears in the bundle with its metadata. Then load the bundle into a clean instance and compare what reviewers see with the original.

**Acceptance Scenarios**:

1. **Given** a custodian with messages in a private channel and a direct message, **When** the operator creates an export for that custodian with no channel filter, **Then** those messages are included. Whether any member has consented to data export has no effect on inclusion.
2. **Given** a date range, **When** the export runs, **Then** only messages sent within the range are included, and both range endpoints are inclusive.
3. **Given** a channel set, **When** the export runs, **Then** only the listed conversations are included, and nothing else.
4. **Given** messages with edits, reactions, and attachments, **When** the export runs, **Then** the bundle includes the edit history, the reactions, the attachments, and the full metadata of each message (sender, time sent, conversation, and visibility).
5. **Given** a completed bundle, **When** it is loaded into a clean instance, **Then** reviewers see the same messages, senders, timestamps, conversations, reactions, and edits as in the original.
6. **Given** a part of the content cannot be exported (for example, an attachment whose stored data is missing), **When** the export finishes, **Then** the job is reported as incomplete, not complete, and lists each omitted item with its reason.
7. **Given** a large export, **When** it runs, **Then** it completes without a person needing to monitor or restart it, and it reports progress while it runs.
8. **Given** no content matches the scope, **When** the export finishes, **Then** it reports a completed job with an explicit count of zero items, not an empty bundle with no explanation.

---

### User Story 4 - Deliver an export to the customer's destination (Priority: P2)

A compliance operator configures a delivery destination for an export. Two kinds are supported: a webhook, which receives a completion notice with a fetch link, and an S3-compatible bucket, which receives the bundle directly. The S3-compatible option works with any S3-compatible endpoint, including self-hosted object stores on the customer's own premises that are reached at a customer-specified endpoint address.

**Why this priority**: Customers do not want to download tarballs by hand, and many will not allow discovery data to pass through a third-party cloud. Delivery turns the export into a process they can rely on.

**Independent Test**: Configure one webhook destination and one S3-compatible destination that points to a self-hosted object store. Run one export to each. Confirm that the completion notice arrives at the webhook and that the bundle appears in the bucket with a matching checksum.

**Acceptance Scenarios**:

1. **Given** a webhook destination that uses HTTPS, **When** an export completes, **Then** a completion notice with a fetch link is sent to that address.
2. **Given** an S3-compatible destination on a self-hosted endpoint, **When** an export completes, **Then** the bundle is uploaded to the customer's bucket and its checksum is verified against the bundle.
3. **Given** a delivery attempt fails for a temporary reason, **When** the failure happens, **Then** delivery is retried with increasing waits until it succeeds or the maximum number of attempts is reached.
4. **Given** delivery has failed for its final time, **When** the operator views the job, **Then** the failure and its last error are shown, the job is not reported as delivered, and the bundle stays available for download until it expires.
5. **Given** delivery credentials have been entered, **When** anyone views the destination afterwards, **Then** the credentials are never shown again, and they never appear in audit records or in exported content.

---

### User Story 5 - Track, download, and delete export jobs (Priority: P2)

A compliance operator lists the realm's export jobs, checks the status of a job, requests a short-lived download link for its bundle, and deletes a job together with its bundle when it is no longer needed.

**Why this priority**: Operators need to manage the export lifecycle and retrieve bundles that were not delivered to an external destination.

**Independent Test**: Create two exports by two different operators. As a third operator, list the jobs, check one job's status, request a download link, and delete the job. Confirm that a member without the role can access none of these.

**Acceptance Scenarios**:

1. **Given** several export jobs exist, **When** a compliance operator lists them, **Then** every job in the realm is shown with its state, its creator, and its scope.
2. **Given** a completed job, **When** a compliance operator requests its download, **Then** they receive a download link that stops working after a short period.
3. **Given** any user without the compliance operator role, **When** they request the status, download, or deletion of any job, **Then** the request is refused with the same response whether or not the job exists.
4. **Given** a job the operator deletes, **When** anyone later asks for it, **Then** its bundle is gone and it cannot be downloaded. Its audit records remain.
5. **Given** an undelivered bundle whose configured retention window has passed (default 30 days after completion), **When** the window passes, **Then** the bundle is removed and the job shows as expired.
6. **Given** a bundle at rest in the product, **When** it is stored, **Then** it is encrypted.

---

### User Story 6 - Audit every compliance action (Priority: P2)

Every compliance action is recorded with the acting person, the matter, the scope, the delivery destination where one applies, and a timestamp. A compliance operator can retrieve the trail for a matter and export it, so that an external auditor can confirm months later what was held, what was exported, by whom, and where it was sent.

**Why this priority**: The audit trail is the artifact an external auditor relies on in a regulatory review. Without it, the rest of the feature cannot be defended.

**Independent Test**: Perform each kind of compliance action once for one matter: place a hold, release it, create an export, deliver it, download the bundle, and delete the job. Then retrieve the audit trail for that matter and check that each action has one complete entry.

**Acceptance Scenarios**:

1. **Given** each of the six compliance actions (hold placed, hold released, export created, export delivered, bundle downloaded, bundle deleted), **When** the action succeeds, **Then** an audit entry exists with the actor, matter, scope, destination (where applicable), and timestamp.
2. **Given** a refused compliance request, **When** it is refused, **Then** an audit entry records the attempt, the actor, and the reason for refusal.
3. **Given** an audit entry, **When** anyone, including a compliance operator, tries to change or delete it, **Then** the attempt fails.
4. **Given** a matter, **When** a compliance operator requests its audit trail, **Then** they receive every entry for that matter in order, and they can export it.

---

### User Story 7 - Automate compliance workflows with a scoped token (Priority: P3)

A compliance operator mints a token with the `compliance_export` scope for a customer's SIEM or GRC platform. The external system can perform the compliance operations that the operator can perform, and nothing else. The token can be revoked at any time. Tokens with this scope are left out of the realm's active-session and audit listings, so that routine polling does not flood the listings that auditors read. Their actions are still recorded in the compliance audit trail.

**Why this priority**: Compliance workflows are often automated, but this is a convenience on top of the core workflow, so it follows the human-operated stories.

**Independent Test**: Mint a `compliance_export` token. Use it to create a hold and an export, then revoke it and confirm that it no longer works. Check that the token does not appear in the session and audit listings, and that its actions do appear in the compliance audit trail, marked as coming from a token.

**Acceptance Scenarios**:

1. **Given** a compliance operator, **When** they mint a `compliance_export` token, **Then** the token value is shown once and the token is labeled with its scope.
2. **Given** a `compliance_export` token, **When** it is used for a compliance operation, **Then** the operation succeeds only if the operator who minted it could perform the same operation.
3. **Given** a `compliance_export` token, **When** it is used for any administrative action, **Then** the action is refused.
4. **Given** active `compliance_export` tokens, **When** a user views the realm's active sessions or audit listings, **Then** those tokens do not appear in them.
5. **Given** a `compliance_export` token, **When** its operator revokes it, **Then** the next request made with it is refused.
6. **Given** a `compliance_export` token that performs actions, **When** the compliance audit trail is viewed, **Then** each action appears there and is marked as performed by a token, not by a person.

---

### User Story 8 - Schedule recurring incremental exports (Priority: P3)

A compliance operator schedules an export for an ongoing matter to run weekly. Each run exports only content that was not in an earlier run of the same schedule, and each run is delivered to the configured destination.

**Why this priority**: Recurring exports are needed for long-running matters, but a one-off export already delivers the core value.

**Independent Test**: Create a weekly schedule for one custodian with a delivery destination. Let two runs occur. Confirm that each run creates a job, that the second run contains only messages sent after the first run's coverage, and that both are delivered.

**Acceptance Scenarios**:

1. **Given** a weekly schedule, **When** each period comes due, **Then** an export job is created and delivered for that period.
2. **Given** two consecutive runs of one schedule, **When** the second run completes, **Then** it contains no message that the first run contained and no message sent before the first run's coverage ended.
3. **Given** a schedule that the operator pauses or cancels, **When** later periods come due, **Then** no new runs are created.
4. **Given** a run that could not start because the system was unavailable, **When** the system recovers, **Then** the missed run is executed and its coverage is not skipped.

---

### Edge Cases

- **Custodian deactivated or removed while under hold**: The hold stays in effect. The custodian's content remains preserved and stays in scope for exports.
- **Content deleted before a hold was placed**: It cannot be recovered. Any export that is run for that custodian states the time of the earliest preserved content, so reviewers can see that earlier content may be absent. The export must not imply that it is complete for that period.
- **Deletion in progress when a hold is placed**: If the deletion finishes first, the content is treated as in the previous case. The hold is applied to content that still exists when it takes effect.
- **Custodian leaves a channel after participating**: Their participation is still in scope, so the channel's content for their participation period is included.
- **Export that is inverted or empty in scope**: A date range whose start is after its end, or a custodian list that is empty, is rejected when the export is created.
- **Compliance surfaces turned off while holds exist**: Holds already in effect keep preserving content. Turning the feature off does not release holds.
- **Operator's role revoked while an export is running**: The running export continues to completion. The operator cannot download, deliver, or delete the job afterwards.
- **Destination unreachable for a long time**: Delivery keeps retrying until its maximum attempts are used, then records the failure. The bundle stays available for download until its retention window ends.
- **Bundle expires before delivery succeeds**: Delivery must complete before expiry, or the job is recorded as delivery failed. Expiry must not silently remove a bundle that has not been delivered and has not been downloaded.
- **Sequential job identifiers**: Job identifiers are issued in order, so any user could guess a neighboring identifier. Authorization is checked on every request, and guessing an identifier gives no access.
- **Edits and deletions of held messages**: The original text and edit history are preserved, not only the latest version.
- **Messages in a channel that is archived or renamed**: They are included in scope under the conversation's identity at the time of export, and the bundle records the name at the time of export.

## Requirements *(mandatory)*

### Functional Requirements

**Compliance operator role**

- **FR-001**: The system MUST provide a compliance operator role that realm owners can grant and revoke.
- **FR-002**: Realm owners and administrators MUST NOT hold compliance operator capabilities implicitly. They gain them only through the role.
- **FR-003**: A compliance operator MUST be able to use the compliance surfaces (holds, exports, delivery configuration, job management, audit trail, and automation tokens) and nothing else administrative.
- **FR-004**: A compliance operator MUST NOT be able to change realm settings, manage users, or manage channels through the compliance role.
- **FR-005**: Compliance surfaces MUST be unavailable to any user without the compliance operator role, and the refusal MUST NOT reveal whether a given matter, hold, or job exists.
- **FR-006**: The compliance operator role MUST be empty by default when the feature is first enabled.

**Legal holds**

- **FR-007**: A compliance operator MUST be able to create a legal hold that names a matter identifier and one or more custodians.
- **FR-008**: While a custodian is under at least one active hold, the custodian's messages in all channels and direct messages MUST NOT be removed by message deletion, by retention-policy expiry, or by any other automated cleanup.
- **FR-009**: Preserved content MUST include edit history, reactions, and attachments for held messages.
- **FR-010**: Holds MUST NOT be visible to the custodian in any product surface or API response available to the custodian.
- **FR-011**: A compliance operator MUST be able to release a hold. A custodian's content stops being preserved only when no active hold applies to them.
- **FR-012**: Releasing a hold MUST NOT delete any content that was preserved while it was active.
- **FR-013**: Deactivating or removing a custodian MUST NOT release their holds or cause their preserved content to be removed.
- **FR-014**: Members who are not under any active hold MUST continue to have their deletion and retention behavior unchanged.

**eDiscovery export scope and completeness**

- **FR-015**: A compliance operator MUST be able to create an export job defined by a set of custodians, an optional date range, an optional set of conversations, and an optional delivery destination.
- **FR-016**: Export inclusion MUST NOT depend on whether any member has consented to data export.
- **FR-017**: When no conversation set is given, the export MUST include every channel (public and private) and every direct message in which an in-scope custodian has participated during the date range.
- **FR-018**: The export MUST include private channels and direct messages in scope.
- **FR-019**: When a conversation set is given, the export MUST include only the listed conversations. The listed conversations MUST be ones in which an in-scope custodian has participated.
- **FR-020**: When a date range is given, the export MUST include only messages sent within the range, with both endpoints inclusive, evaluated in UTC.
- **FR-021**: For each in-scope conversation, the export MUST include all messages in the date range, not only those sent by custodians. This keeps conversations understandable to reviewers.
- **FR-022**: Each exported message MUST include its full metadata: sender, time sent, conversation, visibility, edit history, reactions, and attachments.
- **FR-023**: Each export MUST include the custodians' user records and their associated configuration needed for reviewers to interpret the content.
- **FR-024**: A bundle MUST be loadable into a clean instance and reproduce the same messages, senders, timestamps, conversations, reactions, and edits as the source.
- **FR-025**: If any in-scope item cannot be exported, the job MUST NOT be reported as complete. It MUST list each omitted item and the reason.
- **FR-026**: Each export job MUST report the count of items it included and the count it omitted, and any omissions MUST be shown to the operator.
- **FR-027**: A job MUST report progress while it runs and MUST complete without manual intervention when it covers up to 1,000,000 messages.
- **FR-028**: Creating an export with an empty custodian list or a date range whose start is after its end MUST be refused.

**Delivery**

- **FR-029**: A delivery destination MUST be one of: a webhook that accepts HTTPS addresses, or an S3-compatible bucket.
- **FR-030**: The S3-compatible destination MUST accept any S3-compatible endpoint, including self-hosted endpoints on the customer's premises, identified by an endpoint address, region, and credentials provided by the customer.
- **FR-031**: On completion of an export with a webhook destination, the system MUST send a completion notice that includes a fetch link to the bundle.
- **FR-032**: On completion of an export with an S3-compatible destination, the system MUST upload the bundle and verify its checksum before reporting delivery as successful.
- **FR-033**: Delivery MUST be attempted in the background after the export completes. After a temporary failure it MUST be retried with waits that start at 1 minute and double each time, for at most 8 attempts in total.
- **FR-034**: When delivery fails for the final time, the job MUST show the failure and its last error, and MUST NOT be reported as delivered.
- **FR-035**: Delivery MUST be configurable as one-off or on a recurring schedule.
- **FR-036**: Delivery credentials MUST NOT be shown again after they are entered, and MUST NOT appear in audit records, notices, logs visible to users, or the bundle.

**Job management and download**

- **FR-037**: A compliance operator MUST be able to list all export jobs in the realm, each with its state, creator, and scope.
- **FR-038**: A compliance operator MUST be able to retrieve the status of a job.
- **FR-039**: A compliance operator MUST be able to request a download link for a completed bundle. The link MUST expire after a short period.
- **FR-040**: Access to any job's status, download, or deletion MUST be authorized on every request. Possession or guessing of a job identifier MUST NOT grant access.
- **FR-041**: A compliance operator MUST be able to delete a job. Deleting a job removes its bundle and makes it unavailable, but its audit records remain.
- **FR-042**: Bundles MUST be encrypted at rest.
- **FR-043**: An undelivered bundle MUST expire after a configurable retention window, with a default of 30 days from completion, and the job MUST then show as expired.
- **FR-044**: A bundle MUST NOT expire while a delivery to a destination is in progress.

**Audit trail**

- **FR-045**: Each of the following MUST create an audit entry: hold placed, hold released, export created, export delivered, bundle downloaded, bundle deleted.
- **FR-046**: Each audit entry MUST record the acting person or token, the matter identifier, the scope (custodians, date range, conversations), the delivery destination where one applies (without credentials), and a timestamp.
- **FR-047**: Refused compliance requests MUST also create an audit entry with the actor, the attempted action, and the reason for refusal.
- **FR-048**: Audit entries MUST NOT be editable or deletable through any product surface, including by compliance operators.
- **FR-049**: A compliance operator MUST be able to retrieve the audit trail for a matter, in order, and export it.

**Automation tokens**

- **FR-050**: A compliance operator MUST be able to mint a token with the `compliance_export` scope. The token value MUST be shown once.
- **FR-051**: A `compliance_export` token MUST be able to perform only the compliance operations that the minting operator could perform, and MUST NOT be able to perform administrative actions.
- **FR-052**: A compliance operator MUST be able to revoke a `compliance_export` token, and a revoked token MUST be refused on its next use.
- **FR-053**: `compliance_export` tokens MUST NOT appear in the realm's active-session listings or audit listings shown to users.
- **FR-054**: Actions performed with a `compliance_export` token MUST still create audit entries, marked as performed by a token.
- **FR-055**: Revoking the operator's compliance role MUST NOT by itself revoke tokens that operator minted; each token is revoked independently.

**Scheduling**

- **FR-056**: A compliance operator MUST be able to schedule a recurring incremental export for a matter, with a period, a set of custodians, and a delivery destination.
- **FR-057**: Each run of a schedule MUST export only content not covered by an earlier run of the same schedule, and MUST NOT skip content sent during any period.
- **FR-058**: A missed run caused by a system outage MUST be executed after recovery.
- **FR-059**: A compliance operator MUST be able to pause or cancel a schedule, after which no new runs are created.

**Rollout**

- **FR-060**: The entire feature MUST be off unless the server enables it through its compliance export setting, and the compliance operator role MUST be assignable only when that setting is on.
- **FR-061**: When the feature is turned off, active holds MUST continue to preserve content, and no new exports, deliveries, or schedule runs MUST start.

### Key Entities *(include if feature involves data)*

- **Compliance Operator Role**: A realm-level role, granted and revoked by owners, that gives access to the compliance surfaces and nothing administrative. Each grant records who granted it and when.
- **Legal Hold**: A named matter, the custodians it applies to, who created it, when it was created, and when it was released (if released). A custodian can be under many holds.
- **Custodian**: A member whose content is in scope for holds and exports. A custodian is not told about holds.
- **Compliance Export Job**: One export: its custodians, date range, conversation set, delivery destination, state (queued, running, completed, incomplete, delivered, delivery failed, expired, deleted), creator, creation time, and included and omitted item counts.
- **Bundle**: The output of an export job. It is encrypted at rest, has a retention window, and can be downloaded or delivered.
- **Delivery Destination**: A webhook address or an S3-compatible endpoint, bucket, and region, with credentials held securely and never shown again.
- **Export Schedule**: A recurring definition for an ongoing matter, with its period, scope, destination, and state (active, paused, cancelled), and a record of what each run covered.
- **Audit Entry**: An immutable record of a compliance action or refused request, with its actor, matter, scope, destination, timestamp, and outcome.
- **Compliance Export Token**: An automation credential with the `compliance_export` scope, minted by a compliance operator, with a label, a creator, and a revoked state.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a verification run against a seeded dataset of at least 10,000 messages across public channels, private channels, and direct messages, 100% of responsive messages (by custodian, date range, and conversation set) appear in the export, and 0 non-responsive messages appear.
- **SC-002**: When a bundle is loaded into a clean instance, reviewers see identical sender, timestamp, conversation, reaction, and edit information for 100% of exported messages.
- **SC-003**: In a verification run in which a custodian has declined data-export consent, the custodian's private-channel and direct-message content is included in their compliance export. Consent status has no effect on inclusion.
- **SC-004**: In a verification run, 100% of deletion attempts and retention-expiry runs against held content are blocked, and 100% of deletion attempts and retention-expiry runs against content not under hold behave as they did before this feature.
- **SC-005**: For each of the six compliance action types, 100% of successful actions and 100% of refused requests in a test run have an audit entry containing the required fields, and no audit entry can be edited or deleted.
- **SC-006**: Across a test period, 99% or more of export deliveries succeed, and every failed delivery shows its final error and is not reported as delivered.
- **SC-007**: Users without the compliance operator role receive the same refusal for an existing job and a nonexistent job in 100% of tested requests, and no tested request without the role can read or modify any job.
- **SC-008**: In a test run, 100% of `compliance_export` token actions are visible in the compliance audit trail, and 0 `compliance_export` tokens appear in the session or audit listings shown to users.
- **SC-009**: Every export job that cannot include all in-scope content is reported as incomplete, with each omitted item listed. In a test run, 0 jobs with omitted content are reported as complete.

## Assumptions

Decisions taken where the PRD left a choice open. Each is recorded here so it can be reviewed or changed before planning.

- **Owners do not implicitly hold the compliance role** (FR-002). Separation of duties is the stated reason. Owners can grant and revoke it.
- **Compliance surfaces are fully separate from administration.** The role does not add any administrative capability (FR-003, FR-004).
- **Holds are never disclosed to custodians.** The PRD says holds are confidential; no custodian notification is sent at any point, including after a matter closes. This answers the PRD's open question on post-matter notification with the legal default of "generally no." Legal should confirm.
- **Held content survives custodian deactivation or removal.** This answers the PRD's open question on deletion under hold (FR-013). Holds are the controlling fact, not the custodian's account status.
- **Participation means authoring a message or being a recipient in a direct message or channel conversation where the custodian posted.** Used for default conversation scope (FR-017).
- **Exports include all messages in an in-scope conversation in the date range, not only the custodian's messages** (FR-021). Without the other side of a direct message, the custodian's messages cannot be understood. The privacy impact on non-custodian participants must be reviewed by legal before launch.
- **Export date ranges are inclusive and evaluated in UTC** (FR-020).
- **Content deleted before a hold was placed cannot be recovered.** The export discloses the earliest preserved time rather than hiding the gap (Edge Cases).
- **Undelivered bundles expire after 30 days from completion by default.** Delivered bundles are not expired by this rule, because the destination is the durable copy. Delivered copies are removed only when the operator deletes the job. Legal should confirm this interpretation of "expire unless delivered" in the PRD.
- **Job identifiers remain sequential as the PRD requires.** Authorization is checked on every request, so identifier guessing gives no access (FR-040).
- **Automation tokens are excluded from listings only, not from the audit trail.** The PRD requires routine token activity to be kept out of listings for readability, but it also requires a complete audit trail. Excluding token actions from the audit trail would conflict with that. Token actions are kept in the audit trail and marked as token activity (FR-054). This is the decision most likely to need a legal or security sign-off.
- **Revoking the operator's role does not revoke their tokens** (FR-055). Each token is an independent credential with its own revocation.
- **The feature is off by default** and is gated by the server setting named in the PRD (FR-060).
- **Delivery destinations use encrypted connections by default.** An HTTPS-only webhook is required. For S3-compatible endpoints, an unencrypted endpoint is allowed only if the customer explicitly chooses it, for example a self-hosted store on an isolated network.
- **Delivery retries are bounded** at 8 attempts with waits starting at 1 minute and doubling (FR-033). These values are the spec's default and can be tuned during planning.
- **Export volume target is 1,000,000 messages per job** (FR-027). Larger exports must be split into multiple jobs by the operator. Planning may revise this figure.
- **Out of scope:** an in-product review or redaction interface, cross-realm or cross-organization discovery, changes to end-user message deletion behavior (except through holds), and a full case-management system.
- **Dependencies:** the existing message retention policy, message deletion, the existing per-member data-export consent setting (which this feature bypasses for compliance exports only), realm roles and permissions, and the existing realm audit log.
