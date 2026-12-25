# Feature Specification: Compliance Export & eDiscovery

**Feature Branch**: `001-compliance-export-ediscovery`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Compliance Export & eDiscovery API, from the approved PRD (epic ZS-4907, target Zulip Server 15.0 / Zulip Cloud Q1 2027)"

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.
-->

### User Story 1 - Grant a compliance operator role without admin rights (Priority: P1)

A realm owner grants selected members a compliance operator role. Those members can place legal holds, run exports, and configure delivery. The role gives them no administrative power over the organization.

**Why this priority**: Every other compliance capability depends on a role that is separate from administration. Separation of duties is a stated requirement of every design partner.

**Independent Test**: Grant the role to one member. Verify that member can open the compliance surfaces, cannot change realm settings, users, or channels, and that a realm administrator who is not in the role cannot open the compliance surfaces.

**Acceptance Scenarios**:

1. **Given** a realm owner and a member with no administrative role, **When** the owner adds the member to the compliance operator group, **Then** the member can use the compliance surfaces and the change is recorded in the audit trail.
2. **Given** a compliance operator, **When** they try to change realm settings, manage users, or manage channels, **Then** each attempt is refused.
3. **Given** a realm administrator who is not in the compliance operator group, **When** they try to create, list, or download a compliance export, **Then** the attempt is refused.
4. **Given** the compliance feature is disabled by the server setting, **When** any user tries to use a compliance surface, **Then** the attempt is refused and no compliance data changes.

---

### User Story 2 - Place and release a legal hold on custodians (Priority: P1)

A compliance operator opens a legal hold for a matter and names custodians. While a custodian is under an active hold, that custodian's messages in channels and direct messages are preserved, even if the custodian deletes them or a retention policy would otherwise remove them. The custodian is never told about the hold.

**Why this priority**: Preservation is the first obligation when litigation or a regulatory inquiry opens. Without it, no export can be defensible.

**Independent Test**: Place a hold on a test member. Have that member delete some messages and run a retention policy that would expire their other messages. Confirm every held message remains available to a compliance export, while the same actions for a non-held member behave exactly as they do today.

**Acceptance Scenarios**:

1. **Given** a custodian with messages in a public channel, a private channel, and a direct message, **When** a hold is placed for matter `LIT-2027-014`, **Then** all of those messages are preserved.
2. **Given** a held custodian, **When** they delete one of their messages, **Then** the message disappears for end users as it does today, and the message remains available to compliance export.
3. **Given** a retention policy that would expire a held custodian's messages, **When** the policy runs, **Then** the held messages are not removed.
4. **Given** a member who is not under any active hold, **When** deletion or retention runs, **Then** behavior is unchanged from today.
5. **Given** a custodian under two active holds, **When** one hold is released, **Then** the custodian's content remains preserved until the second hold is also released.
6. **Given** a held custodian or any non-compliance user, **When** they look at any end-user surface, **Then** no indication of the hold is visible.

---

### User Story 3 - Run a complete, scoped export including private channels and DMs (Priority: P1)

A compliance operator defines an export by custodians, an optional date range, and an optional channel set. The export contains every responsive conversation, including private channels and direct messages, with full message metadata, reactions, edit history, attachments, and the custodians' user records and configuration. The export does not depend on any member's consent to private-content export. The result can be loaded into a clean Zulip instance and shows content as it appeared in production.

**Why this priority**: This is the core eDiscovery deliverable. Legal reviewers reject exports that omit responsive content.

**Independent Test**: Seed a test realm with custodians who have public, private, and direct-message content, including one custodian who has not consented to private-content export by the owner portability process. Run an export, confirm every in-scope message is present with its reactions, edits, and attachments, then load the bundle into a clean instance and compare.

**Acceptance Scenarios**:

1. **Given** custodians with messages in public channels, private channels, and direct messages, **When** an export is run with no date range and no channel set, **Then** every conversation in which a custodian participated is included in full.
2. **Given** a custodian who has not consented to private-content export, **When** a compliance export is run, **Then** that custodian's private-channel and direct-message content is included.
3. **Given** a date range, **When** the export runs, **Then** only messages sent within the range are included, the range boundaries are inclusive and interpreted in UTC, and the bundle records the exact range used.
4. **Given** a channel set, **When** the export runs, **Then** only conversations in that set in which a custodian participated are included.
5. **Given** a completed bundle, **When** it is loaded into a clean instance, **Then** message text, reactions, edit history, attachments, and custodian user records match what was in production.
6. **Given** a custodian with no responsive messages, **When** the export runs, **Then** the job completes and the bundle states a zero message count for that custodian.
7. **Given** any in-scope content that cannot be captured during processing, **When** processing finishes, **Then** the job is reported as failed with a reason, and no partial bundle is presented as complete.
8. **Given** a completed job, **When** the operator requests a download, **Then** they receive a short-lived link to the bundle.

---

### User Story 4 - Deliver exports automatically to a customer destination (Priority: P2)

A compliance operator configures a delivery destination: an HTTPS webhook that receives a completion notice, or an S3-compatible bucket, including on-premises object stores reachable at a customer-specified address. Delivery runs after an export completes. Delivery can be one-off or scheduled, for example weekly for an ongoing matter.

**Why this priority**: Manual tarball downloads are the workflow customers are trying to stop. This story removes that manual step, but it depends on the export itself working first.

**Independent Test**: Configure a test webhook receiver and run an export; confirm the receiver gets a completion notice with a working fetch link. Configure a test S3-compatible store and confirm the bundle arrives intact. Simulate a temporary destination outage and confirm retries and the final failure state.

**Acceptance Scenarios**:

1. **Given** a webhook destination, **When** an export completes, **Then** the destination receives a completion notice containing the job identifier, its state, and a fetch link that works without a Zulip login and expires.
2. **Given** an S3-compatible destination, **When** an export completes, **Then** the bundle is uploaded and its integrity can be verified against the checksum recorded in the export's manifest.
3. **Given** a destination that is temporarily unavailable, **When** delivery fails, **Then** delivery is retried with increasing waits, and the job shows "delivered" once a retry succeeds.
4. **Given** delivery retries are exhausted, **When** the final attempt fails, **Then** the job shows "delivery failed", the operator is notified, and the bundle remains downloadable until it expires.
5. **Given** a weekly schedule for a matter, **When** each interval elapses, **Then** a new export job runs covering content created since the previous successful run for that schedule, within the same scope.
6. **Given** a webhook address that does not use HTTPS, **When** the operator saves the destination, **Then** the save is refused.
7. **Given** a saved destination credential, **When** any operator views the delivery configuration, **Then** the credential is never shown in full again.

---

### User Story 5 - Audit every compliance action (Priority: P2)

An external auditor reviews the compliance audit trail months after the fact. For every hold placed or released, export created, delivery attempted, bundle downloaded, and bundle deleted, the trail shows who acted, the matter, the scope, the destination, the time, and the outcome. The trail itself can be exported.

**Why this priority**: The audit trail is the artifact the auditor relies on. Without it, the rest of the feature is not defensible in a regulatory review.

**Independent Test**: Perform each compliance action once, retrieve the audit trail for the matter, and confirm each action appears with every required field. Attempt to alter or remove an audit record through every compliance surface and confirm each attempt is refused.

**Acceptance Scenarios**:

1. **Given** any compliance action, **When** it completes or fails, **Then** an audit record exists with actor, matter, scope, destination (if any), timestamp, and outcome.
2. **Given** an existing audit record, **When** any compliance operator tries to edit or delete it, **Then** the attempt is refused.
3. **Given** an export job that is later deleted, **When** the auditor reviews the trail, **Then** the creation, delivery, and deletion records still exist.
4. **Given** actions performed with an automation credential (User Story 6), **When** the auditor reviews the trail, **Then** those actions appear alongside all others and are attributed to the credential and to the operator who minted it.
5. **Given** a matter and a time window, **When** an authorized user exports the audit trail, **Then** the export contains every matching record.

---

### User Story 6 - Automate compliance workflows with a scoped credential (Priority: P3)

A compliance operator mints a long-lived credential that can only perform compliance actions, so that a customer's SIEM or GRC platform can create holds, run exports, and check job status without a human session. The operator can revoke the credential at any time.

**Why this priority**: Important for customers with mature security tooling, but the feature is usable without it.

**Independent Test**: Mint a credential, use it to create an export and read its status, attempt a realm settings change with it, revoke it, and confirm subsequent use is refused. Confirm every use appears in the audit trail.

**Acceptance Scenarios**:

1. **Given** a compliance operator, **When** they mint a credential, **Then** the credential works for compliance actions only.
2. **Given** a credential, **When** it attempts any action outside compliance actions, **Then** the attempt is refused.
3. **Given** a revoked credential, **When** it is used, **Then** the request is refused immediately.
4. **Given** a credential that polls job status every few minutes, **When** the compliance activity listing is viewed, **Then** those actions are present and can be filtered out by the viewer, and no record is removed from the audit trail.

---

### Edge Cases

- A custodian is deactivated or removed from the realm while under hold. The hold stays active, the content stays preserved, and the content stays exportable.
- A custodian deletes a message after a hold is placed. The end-user deletion succeeds visibly; a preserved copy is retained for export.
- A hold is placed after some of a custodian's messages were already removed by deletion or retention. Those messages cannot be recovered. The hold record shows its placement time so counsel can see where preservation coverage begins.
- A custodian has an edit history. Every prior version that still exists at the time of export is included, including versions created after the hold was placed.
- An export is requested for a custodian who was never a participant in any conversation in the date range. The job completes with zero messages for that custodian.
- A channel in the channel set is one in which no custodian participated. It contributes nothing to the export.
- A custodian is a member of a private channel they were later removed from. Messages sent while they were a participant remain in scope.
- An export is so large that it cannot finish in one pass. Processing continues in chunks, progress is visible to the operator, and the job is either complete with everything or failed.
- A destination is reachable but rejects the upload (for example, wrong credentials or a full bucket). Each rejection counts as a failed attempt, and the job reports the rejection reason.
- A scheduled export's matter has all of its holds released. No further scheduled runs are created for that matter.
- An operator deletes an export job while its bundle is still being delivered. Delivery is stopped, the bundle is removed, and the deletion is audited.
- A bundle reaches its expiry window while still undelivered. The bundle is removed, the job shows "expired", and the audit record remains.
- A fetch link is opened after it expires, or by a different person than the one it was issued to. The link is refused.
- An operator from realm A attempts to access an export job from realm B, including by guessing a sequential job identifier. The attempt is refused and looks identical to a request for a non-existent job.

## Requirements *(mandatory)*

### Functional Requirements

**Access and roles**

- **FR-001**: The system MUST provide a compliance operator role as a realm permission group that is empty by default and can be assigned only by realm owners.
- **FR-002**: The system MUST allow members of the compliance operator group to use the compliance surfaces defined in this specification, and MUST refuse those surfaces to every other user.
- **FR-003**: Membership in the compliance operator group MUST NOT grant realm settings, user management, or channel management capabilities.
- **FR-004**: Realm owners and administrators MUST NOT gain compliance surface access implicitly; they MUST be members of the compliance operator group to use it.
- **FR-005**: The compliance feature MUST be available only when a server-level setting enables it. When it is disabled, every compliance surface MUST refuse requests and MUST NOT change any compliance data.
- **FR-006**: Every request for a specific export job, bundle, hold, or schedule MUST be checked against the requester's realm and compliance role. Knowing or guessing an identifier MUST NOT grant access. A request for another realm's object MUST be indistinguishable from a request for a non-existent object.

**Legal holds**

- **FR-007**: Compliance operators MUST be able to create a legal hold that names a matter identifier and one or more custodians, and to release that hold.
- **FR-008**: While a custodian is under at least one active hold, every message that custodian authored, in any channel or direct message, MUST be preserved against deletion by any user action and against retention-policy expiry.
- **FR-009**: Preservation MUST retain content that is deleted after the hold was placed, along with all prior versions of edited messages that still exist at export time.
- **FR-010**: Held content MUST remain available for compliance export until every hold covering its custodian has been released.
- **FR-011**: The hold record MUST show its placement time. Content removed before placement MUST NOT be described as preserved.
- **FR-012**: Hold status MUST NOT be visible to custodians or to any user outside the compliance operator group through any surface.
- **FR-013**: Deletion and retention behavior MUST be unchanged for members who are not under any active hold.
- **FR-014**: Releasing the last active hold on a custodian MUST return that custodian's content to normal retention behavior from that point forward.
- **FR-015**: Deactivating or removing a custodian from the realm MUST NOT release any hold on them.

**Export scope and content**

- **FR-016**: Compliance operators MUST be able to define an export by one or more custodians, an optional date range, and an optional channel set. Date range boundaries are inclusive and interpreted in UTC.
- **FR-017**: An export's scope MUST include every public channel, private channel, and direct message (one-to-one or group) in which an in-scope custodian participated during the date range, including all participants' messages in those conversations.
- **FR-018**: When a channel set is provided, the export MUST be limited to conversations within that set.
- **FR-019**: Compliance exports MUST NOT be gated on any member's consent to private-content export.
- **FR-020**: Each export MUST include, for every in-scope conversation: messages with full metadata, reactions, edit history, and attachments; the in-scope custodians' user records and their associated configuration; and a manifest that records the scope actually used, per-custodian and per-conversation counts, and a checksum for each part of the bundle.
- **FR-021**: A bundle MUST be loadable into a clean instance of the product, where it reproduces the content as it appeared in production. This is verified by round-trip testing.
- **FR-022**: A job MUST be reported as complete only when every in-scope item was captured. If any part cannot be captured, the job MUST be reported as failed with a reason, and no partial bundle may be presented as complete.
- **FR-023**: Operators MUST be able to list export jobs for their realm and view a job's state, progress, scope, and outcome.
- **FR-024**: Operators MUST be able to request a download link for a completed bundle. The link MUST be short-lived (default: 15 minutes) and MUST be issued only to the requesting operator.
- **FR-025**: Operators MUST be able to delete an export job and its bundle. Deletion MUST NOT affect any hold, and the job's audit records MUST remain.

**Delivery**

- **FR-026**: The system MUST support two delivery destination types: an HTTPS webhook callback, and an S3-compatible bucket. The S3-compatible destination MUST accept any compatible endpoint, including on-premises object stores reachable at a customer-specified address, along with a customer-specified region and credentials.
- **FR-027**: Webhook destinations MUST use HTTPS. Saving a webhook destination with any other scheme MUST be refused.
- **FR-028**: Destination credentials MUST be stored encrypted, and MUST NOT be displayed in full after they are saved.
- **FR-029**: Destinations at private or internal network addresses MUST be refused unless a server administrator has explicitly enabled them at the server level. This setting is independent of realm roles.
- **FR-030**: Delivery MUST run after the export completes. Failed attempts MUST be retried with increasing waits. After retries are exhausted, the job MUST show "delivery failed" and the operator MUST be notified.
- **FR-031**: The webhook completion notice MUST include the job identifier, the job state, and a fetch link. The fetch link MUST work without a Zulip login, MUST expire, and MUST be usable only for the job it was issued for.
- **FR-032**: For S3-compatible delivery, the job MUST be reported as delivered only after the destination confirms the upload and the integrity check against the manifest checksum succeeds.
- **FR-033**: Operators MUST be able to create a recurring schedule for a scope (for example, weekly). Each run creates a job covering content created since the previous successful run of that schedule, within the same scope.
- **FR-034**: A schedule MUST stop creating runs once every hold on its matter has been released. Operators MUST be able to pause, resume, and delete schedules.

**Storage and retention of bundles**

- **FR-035**: Bundles MUST be stored encrypted at rest.
- **FR-036**: An undelivered bundle MUST expire after a configurable window (default: 30 days). An expired bundle MUST be removed, and its job MUST show "expired".
- **FR-037**: A bundle MUST be removed from the product's storage once its delivery to the destination is confirmed. The job record and manifest remain.

**Audit**

- **FR-038**: Every compliance action MUST produce an audit record. The actions are: role granted or revoked; hold placed or released; export created; export completed or failed; delivery attempted, succeeded, or failed; bundle downloaded; bundle deleted or expired; schedule created, changed, paused, resumed, or deleted; credential minted or revoked. Each record MUST include the actor, matter (when applicable), scope, destination (when applicable, without credentials), timestamp, and outcome.
- **FR-039**: Audit records MUST be append-only. No compliance surface may edit or delete an audit record.
- **FR-040**: Authorized users MUST be able to export the audit trail filtered by matter and time window, and the export MUST contain every matching record.
- **FR-041**: Actions performed with an automation credential MUST be recorded in the audit trail and attributed to both the credential and the operator who minted it. They MUST NOT be excluded from the audit trail.

**Automation credential**

- **FR-042**: Compliance operators MUST be able to mint a credential whose permitted actions are limited to compliance actions. A credential MUST NOT expire automatically unless the operator sets an expiry.
- **FR-043**: Compliance operators MUST be able to revoke a credential. A revoked credential MUST be refused on its next use.
- **FR-044**: Credentials MUST be refused for any action outside the compliance actions defined in this specification.

### Key Entities *(include if feature involves data)*

- **Legal Hold**: A matter identifier, the set of custodians it covers, the operator who created it, the placement time, and the release time (if released). A custodian is preserved while at least one of their holds is active.
- **Custodian**: A realm member named on one or more holds. Custodians are not notified.
- **Compliance Export Job**: The scope (custodians, date range, channel set), the state (queued, running, completed, failed, expired, deleted), the creating operator, timestamps, the manifest (counts, checksums, scope actually used), and the delivery outcome.
- **Export Schedule**: A recurring definition for a scope and a matter, with the last successful run and its state (active, paused, stopped, deleted).
- **Delivery Destination**: The destination type (webhook or S3-compatible), its address and region, and its credentials (stored encrypted and never shown in full).
- **Audit Record**: Actor, action, matter, scope, destination, timestamp, and outcome. Append-only.
- **Automation Credential**: The operator who minted it, its permitted scope (compliance actions only), its status (active or revoked), and its expiry, if set.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance tests with custodians who have public, private, and direct-message content, 100% of in-scope messages appear in the export. Zero "incomplete export" reports from legal reviewers during the first 90 days of pilot use.
- **SC-002**: 100% of exported messages, with their reactions, edit history, and attachments, reproduce identically when the bundle is loaded into a clean instance.
- **SC-003**: In hold tests covering deletion by the custodian and retention expiry, zero held messages are removed while the hold is active.
- **SC-004**: An operator can place a hold on five custodians in under 2 minutes, and can define and start an export for those custodians in under 3 minutes.
- **SC-005**: Export and delivery succeed for at least 99% of jobs over a 30-day pilot window.
- **SC-006**: 100% of compliance actions in the test suite produce an audit record with actor, matter, scope, destination (when applicable), timestamp, and outcome.
- **SC-007**: Test scenarios with a compliance operator who is not an administrator show zero successful attempts to change realm settings, users, or channels.
- **SC-008**: Test scenarios with a job identifier from another realm, a guessed identifier, or an expired or revoked link show zero successful accesses.
- **SC-009**: Zero custodians or non-compliance users can see hold status in any surface, verified by test.
- **SC-010**: Three design partners run scheduled exports in the first month after launch.

## Assumptions

<!--
  The following decisions were made without a clarification round, since no one was available to answer questions.
  Each one is a reasonable default chosen from the approved PRD (ZS-4907) and its open questions. Items marked
  "Needs sign-off" should be confirmed by the PM and the Deputy GC before implementation starts.
-->

### Decisions made without clarification

- **Consent (Needs sign-off, Legal)**: Compliance exports are not gated on per-member consent, as stated in PRD §6.3. This is a deliberate difference from the owner portability export, which remains consent-gated.
- **Conversation scope (Needs sign-off, Legal)**: An export includes the full content of every conversation in which an in-scope custodian participated during the date range, including messages from other participants. A custodian's own messages are not treated as the only responsive content. The alternative (custodian-authored messages only) would split conversations and reduce completeness, which the PRD rules out.
- **Audit listing deviation (Needs sign-off, PM)**: PRD §6.6 asks that automation-credential activity be excluded from audit listings. This specification does not adopt that exclusion. Excluding it would remove records from the audit trail that auditors rely on (PRD §7). The readability concern is handled by a viewer-side filter (FR-041 and User Story 6). This is a deliberate change from the PRD, not an oversight.
- **Hold and custodian lifecycle**: Custodian deactivation or removal does not release holds (answers the PRD §11 retention question). Custodians are never notified about holds, including after a matter closes (answers the PRD §11 notification question, following the Legal guidance in that section).
- **Realm owners are not implicit operators**: Realm owners and administrators do not receive compliance access by virtue of their role (FR-004). This preserves separation of duties. Whether one person may hold both roles is left to each customer's policy and is not enforced by the product.
- **Private-network destinations (Needs security review)**: Destinations at private or internal addresses are disabled by default and enabled only by a server administrator (FR-029). This is needed for on-premises object stores while limiting the risk that the server is used to reach internal services. This is security-sensitive and should be reviewed before implementation.
- **Bundle retention (Needs sign-off, Legal)**: An undelivered bundle expires after 30 days by default (PRD §8). A delivered bundle is removed from product storage once delivery is confirmed (FR-037), because the customer's destination becomes the system of record. The PRD's phrase "unless delivered" is read this way. Legal should confirm that this matches their retention expectations.
- **Scheduled exports**: "Incremental" means content created since the previous successful run of the same schedule. A schedule stops once every hold on its matter has been released (FR-034).
- **Date ranges**: Boundaries are inclusive and interpreted in UTC. The bundle records the exact range used.
- **Partial output**: A job that cannot capture all in-scope content fails rather than completing with partial output (FR-022). This follows the "no silent omissions" requirement in PRD §2.
- **Download and fetch link lifetimes**: Operator download links last 15 minutes. Webhook fetch links expire within a configurable window and are bound to a single job.
- **Sequential job identifiers**: Identifiers may be sequential, as the PRD specifies. They are never an access control (FR-006).
- **Audit trail export**: Compliance operators and realm owners can export the audit trail. The external auditor receives it through the customer's operator, so the auditor needs no product account.
- **Automation credential expiry**: Credentials are long-lived by default, as the PRD requires. The operator can set an expiry (FR-042).
- **Rollout**: The feature is off unless a server-level setting enables it. The compliance operator group is empty by default (FR-005, FR-001).

### Scope boundaries

- No in-product review, redaction, or search UI. Customers use their own review platforms.
- No cross-realm or cross-organization discovery.
- No change to end-user message deletion or editing behavior, other than the preservation described in User Story 2.
- No change to the existing owner realm data export.

### Dependencies

- Existing realm data export serialization, reused for compliance exports, filtered by custodian and date range.
- Existing message deletion and retention-policy behavior, which the hold must override only for held custodians.
- Existing background job processing, used for export work and delivery.
- Existing realm audit logging, extended to cover compliance actions.
- Customer-supplied destinations (HTTPS endpoint, or S3-compatible bucket with region and credentials) that accept uploads.

### Interface note

The product-facing interface requirements are stated as capabilities. Concrete endpoints, field names, and internal data structures are for the planning step. The S3-compatible and HTTPS requirements are named because customers specify them as contract requirements, not as internal implementation choices.
