# Feature Specification: Compliance Export & eDiscovery API

**Feature Branch**: `001-compliance-ediscovery`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Approved PRD for the Compliance Export & eDiscovery API, targeting Zulip Server 15.0 and Zulip Cloud Q1 2027.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Grant compliance access (Priority: P1)

As a realm owner, Dana grants Vera the compliance operator role so Vera can manage legal holds and exports without becoming an administrator.

**Why this priority**: The role establishes the required separation of duties and is the prerequisite for compliance operators to use the feature.

**Independent Test**: An owner grants and revokes the role for a member; that member gains access only to compliance operations while a regular member and an administrator without the role do not gain that access.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and Vera is a realm member without administrative privileges, **When** an owner grants Vera the compliance operator role, **Then** Vera can access compliance operations without gaining realm administration capabilities.
2. **Given** a member does not have the compliance operator role, **When** they attempt a compliance operation, **Then** the operation is denied and no compliance data is disclosed.
3. **Given** Vera has the compliance operator role, **When** an owner revokes it, **Then** Vera can no longer access compliance operations.
4. **Given** the feature is disabled for the realm, **When** any member attempts a compliance operation, **Then** the operation is unavailable regardless of role.

---

### User Story 2 - Preserve custodians' content (Priority: P1)

As a compliance operator, Vera places a named legal hold on custodians for a matter and releases it when the matter closes, preserving their messages while the hold is active.

**Why this priority**: Preserving potentially responsive material is essential to prevent its loss while an investigation or legal matter is open.

**Independent Test**: Place a hold on a custodian, exercise normal deletion and retention expiry, and confirm the held content remains available; release the hold and confirm normal deletion and retention rules may apply again.

**Acceptance Scenarios**:

1. **Given** Vera is an authorized compliance operator and the named custodians are members of the realm, **When** she creates a hold for a matter and selects those custodians, **Then** the hold records the matter, its custodian set, its creator, and its creation time.
2. **Given** a custodian is covered by at least one active hold, **When** a message authored by that custodian would otherwise be deleted or expire under retention rules, **Then** the message remains preserved and available for compliance export.
3. **Given** a custodian is covered by overlapping holds, **When** one hold is released but another remains active, **Then** the custodian's held content remains preserved.
4. **Given** all holds for a custodian have been released, **When** ordinary deletion or retention processing applies, **Then** it may proceed under the realm's normal rules without the hold causing immediate deletion.
5. **Given** a custodian is under an active hold, **When** they use Zulip, **Then** they receive no notice or indication of the confidential hold.

---

### User Story 3 - Run a complete scoped export (Priority: P1)

As a compliance operator, Vera creates an export associated with a matter for named custodians, an optional date range, and an optional channel set, then retrieves a complete bundle suitable for review or restoration.

**Why this priority**: A complete and faithful export is the core eDiscovery outcome; missing private conversations or silently omitting responsive content would make the result unfit for legal review.

**Independent Test**: Create an export for test custodians with public and private channel activity, direct messages, edits, reactions, and attachments; compare the resulting bundle with the defined scope and restore it into a clean Zulip realm to confirm fidelity.

**Acceptance Scenarios**:

1. **Given** Vera supplies a matter identifier, valid custodians, and a date range with no channel set, **When** she creates an export, **Then** it covers the custodians' participated-in channels and direct-message conversations for that range and is associated with that matter.
2. **Given** Vera supplies a channel set, **When** she creates an export, **Then** it covers the selected channels in which the custodians participated, along with their direct-message conversations, within the requested date range.
3. **Given** in-scope content is in a private channel or direct message and its participants have not consented to a portability export, **When** Vera creates a compliance export, **Then** that content is still included and no per-member consent is required.
4. **Given** an export is processing, **When** Vera checks its job, **Then** she can distinguish queued, in-progress, completed, and failed work and can identify any scope or content that prevented a complete result.
5. **Given** an export reports successful completion, **When** Vera downloads and restores its bundle into a clean Zulip realm, **Then** the in-scope messages, metadata, edits, reactions, attachments, custodians' user records and associated configuration, and required conversation context are present and faithful to the source.
6. **Given** a requested custodian, date range, or channel cannot be fully processed, **When** the export finishes, **Then** it reports the incomplete result explicitly and does not present it as a complete successful export.
7. **Given** an export job has completed and Vera remains authorized, **When** she requests a download, **Then** she receives a short-lived URL for the bundle.

---

### User Story 4 - Deliver exports automatically (Priority: P2)

As a compliance operator, Vera configures a one-time or scheduled export delivery to a customer endpoint so her review platform can receive results without manual tarball handling.

**Why this priority**: Automated delivery makes recurring compliance work practical and allows regulated customers to keep discovery data in their chosen environment.

**Independent Test**: Configure a one-time and a recurring export to a test webhook and an S3-compatible store, then verify successful delivery, retry behavior, and the recorded destination and outcome.

**Acceptance Scenarios**:

1. **Given** Vera configures a webhook destination using HTTPS, **When** an export completes, **Then** Zulip sends a completion notice with a short-lived bundle fetch URL.
2. **Given** Vera configures an S3-compatible bucket and customer-provided endpoint, region, and credentials, **When** an export completes, **Then** Zulip uploads the bundle to that destination, including when it is a reachable customer-hosted endpoint such as MinIO.
3. **Given** Vera configures a recurring schedule, **When** each scheduled run completes, **Then** the resulting export is delivered and its status is available to compliance operators.
4. **Given** a destination is temporarily unavailable, **When** delivery fails, **Then** Zulip retries with backoff, reports delivery as unsuccessful until confirmed, and preserves the export for later retrieval or retry.
5. **Given** a scheduled run fails, **When** a later run is scheduled, **Then** the failed run does not cause content to be skipped from the next successful incremental export.

---

### User Story 5 - Automate compliance work (Priority: P2)

As a compliance operator, Vera creates a narrowly scoped long-lived token for an approved SIEM or GRC system to run compliance workflows without generating routine session-list noise.

**Why this priority**: Automation supports the frequent polling and scheduled workflows used by customers while keeping operator activity attributable and reviewable.

**Independent Test**: Mint and revoke a compliance-scoped token, use it for authorized compliance operations, verify that it cannot perform unrelated realm administration, and confirm routine token polling does not appear as session or audit-list noise.

**Acceptance Scenarios**:

1. **Given** Vera is a compliance operator, **When** she creates an automation token limited to compliance export operations, **Then** the token can be used for those operations and cannot perform unrelated realm administration.
2. **Given** an automation token is revoked or its associated operator loses compliance access, **When** it is next used, **Then** access to compliance operations is denied.
3. **Given** a compliance-scoped token makes routine requests, **When** users review active-session and ordinary audit listings, **Then** those listings are not flooded by routine token activity, while material compliance actions remain present in the compliance audit trail.

---

### User Story 6 - Review the compliance audit trail (Priority: P1)

As an external auditor, I review or export the compliance audit trail to verify who performed each action, when it occurred, and what matter and scope it covered.

**Why this priority**: A defensible audit trail is necessary to demonstrate how holds and exports were managed and what data was delivered or removed.

**Independent Test**: Perform a hold, export, delivery, download, and deletion, then have an authorized reviewer inspect the audit trail and match each action to its actor, matter, scope, destination where applicable, and timestamp.

**Acceptance Scenarios**:

1. **Given** a compliance action occurs, **When** an auditor reviews the audit trail, **Then** the record identifies the acting operator, action, matter when applicable, custodian/date/channel scope, destination when applicable, and timestamp.
2. **Given** a bundle is delivered, downloaded, or deleted, **When** an auditor reviews the audit trail, **Then** each event is recorded even if the corresponding job or bundle is later removed.
3. **Given** an auditor is authorized to access the compliance audit trail, **When** they request an audit export, **Then** they can obtain a complete, reviewable record for the requested realm and period.

### Edge Cases

- A hold includes a deactivated realm member: the hold can be created and preserves the member's content. A user who is unknown to the realm or belongs to another realm is rejected rather than silently ignored.
- A custodian is deleted while under a hold: deletion must not remove held content or the identity information needed to interpret and export it; the hold remains active until explicitly released.
- A custodian has several active holds: content remains preserved until every applicable hold has been released.
- A date range has an end before its start, or a supplied channel or custodian is invalid: the request is rejected with a clear validation error and no partial job is created.
- The requested scope has no matching content: the job completes with a valid empty result that clearly indicates the scope was processed, rather than treating emptiness as a processing failure.
- An export contains content from a private channel, a direct message, or a customer-hosted object store: privacy settings and endpoint type do not silently exclude the content or destination.
- An export cannot include an attachment, edit, reaction, or other required item: the job identifies the omission and cannot be reported as complete.
- A webhook or bucket is unreachable, rejects credentials, or returns an error: delivery is marked failed, retries follow the configured backoff behavior, and the export remains available for retrieval or retry.
- A delivery endpoint contains sensitive credentials or a secret: credentials are not exposed in audit records, ordinary logs, or completion notices.
- An operator loses the role while a job is queued or running: new operations and downloads are denied; already accepted work retains its recorded initiating actor and outcome.
- A recurring export's preceding run fails: its next successful run includes all content since the last successful run boundary.
- A bundle is deleted or expires under its retention policy: the bundle is no longer downloadable, but its audit history remains available.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST provide a compliance operator role that is empty by default and can be granted or revoked by realm owners.
- **FR-002**: The compliance operator role MUST authorize compliance operations only; it MUST NOT grant the ability to administer realm settings, users, or channels.
- **FR-003**: The system MUST make compliance operations unavailable when compliance exports are disabled for a realm.
- **FR-004**: Compliance operators MUST be able to create a legal hold with a matter identifier and one or more realm custodians, and to release that hold.
- **FR-005**: The system MUST preserve messages associated with each custodian while any hold on that custodian is active, regardless of ordinary message deletion or retention expiry.
- **FR-006**: A hold MUST remain confidential from custodians and MUST NOT generate a notification to them during or after the matter.
- **FR-007**: The system MUST retain the identity information and held content needed for export when a custodian is deleted while under an active hold; releasing one hold MUST NOT end preservation while another hold remains active.
- **FR-008**: Compliance operators MUST be able to create an export associated with a matter and scoped by one or more custodians, an optional date range, and an optional set of channels.
- **FR-009**: When no channel set is specified, an export MUST cover the custodians' participated-in channels and direct-message conversations. A supplied channel set MUST narrow the channel portion of the scope without excluding the custodians' direct-message conversations.
- **FR-010**: An export MUST include responsive content in public and private channels and direct messages without requiring per-member portability consent.
- **FR-011**: A successfully completed export MUST faithfully include in-scope messages and their available metadata, reactions, edits, attachments, custodian user records and associated configuration, and the conversation context needed to review and restore the export.
- **FR-012**: The system MUST reject invalid custodians, channels, or date ranges before creating an export job, and MUST clearly report an empty but successfully processed scope.
- **FR-013**: An export MUST NOT be reported as complete when any in-scope content or required export component was omitted; the job MUST identify known incompleteness.
- **FR-014**: Compliance operators MUST be able to list export jobs, inspect an individual job's status and scope, obtain a short-lived download URL for a completed bundle, and delete a job and its bundle.
- **FR-015**: Compliance operators MUST be able to configure one-time and recurring export delivery to either an HTTPS webhook or a customer-configured S3-compatible destination, including customer-hosted endpoints reachable from the service.
- **FR-016**: A webhook completion notice MUST provide a short-lived bundle fetch URL. S3-compatible delivery MUST use the customer-provided endpoint, region, and credentials.
- **FR-017**: The system MUST retry temporary delivery failures with backoff, expose delivery status, and retain an undelivered bundle for retrieval or retry.
- **FR-018**: A failed scheduled run MUST NOT advance the successful-run boundary used to determine the contents of the next incremental export.
- **FR-019**: Export bundles MUST be encrypted at rest and follow a configurable expiry policy with a 30-day default for bundles not successfully delivered. Delivered bundles MUST remain available until explicitly deleted or otherwise removed by the applicable configured policy.
- **FR-020**: Compliance operators MUST be able to create and revoke long-lived automation credentials limited to compliance operations.
- **FR-021**: Routine activity from credentials carrying the compliance export scope MUST NOT flood active-session or ordinary audit listings; material compliance operations performed with them MUST still be represented in the compliance audit trail.
- **FR-022**: The system MUST record every hold creation or release, export creation, delivery, download, and deletion with the actor, applicable matter and scope, destination when applicable, and timestamp.
- **FR-023**: Authorized reviewers MUST be able to retrieve or export the compliance audit trail, and job or bundle deletion MUST NOT remove its audit history.
- **FR-024**: The system MUST protect delivery credentials from disclosure in audit records, ordinary logs, or webhook completion notices.

### Key Entities *(include if feature involves data)*

- **Compliance operator**: A realm member granted authority to manage compliance holds and exports without general administrative privileges.
- **Custodian**: A realm member whose messages and related information are included in a hold or export scope.
- **Legal hold**: A confidential matter record with a matter identifier, custodians, creator, creation time, and release state.
- **Export job**: A record of its matter, requested scope, initiating operator, progress and outcome, and any configured delivery.
- **Export bundle**: A faithful, downloadable or delivered representation of the content and records in a completed export scope.
- **Delivery destination**: Customer-provided webhook or S3-compatible destination details and the outcome of each delivery attempt.
- **Automation credential**: A revocable long-lived credential limited to compliance export operations and associated with an authorized operator.
- **Compliance audit event**: A durable record of a compliance action, actor, applicable matter and scope, destination where relevant, and time.
- **Export schedule**: A recurring instruction for producing and delivering exports for a matter and scope.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In validation samples, 100% of content and required components in a completed export's declared scope are present, or any omission is explicitly reported and the export is not labeled complete.
- **SC-002**: 100% of hold, export, delivery, download, and deletion actions are traceable in the compliance audit trail to an actor, timestamp, and applicable scope.
- **SC-003**: At least 99% of export and delivery jobs succeed when their source data and configured destination are available and valid.
- **SC-004**: A completed export can be restored into a clean Zulip realm with all in-scope messages and required conversation context faithful to the source.
- **SC-005**: At least three regulated design partners run scheduled compliance exports during the first month of rollout.
- **SC-006**: In an auditor review exercise, reviewers can identify the actor, time, matter, scope, and destination for every sampled compliance action from the audit trail without relying on supplementary operator records.

## Assumptions

- Compliance operations are enabled only for realms where the server feature setting is enabled; owner assignment of the compliance role is required before an operator can act.
- A custodian may be an active or deactivated member of the realm. Unknown or cross-realm users are invalid. When a custodian is deleted under an active hold, the identity details and content required for compliance export remain preserved until all holds are released.
- A date range includes both its start and end dates and is interpreted in the realm's time zone. An omitted boundary is unbounded.
- Every export is associated with a matter identifier so its actions can be attributed in the audit trail; the matter need not have an active legal hold unless the customer requires one.
- Custodians define the relevant channels and direct-message conversations. Within those selected conversations, the export includes the complete in-range discussion, including messages from other participants, so that context can be reviewed and restored faithfully. It includes only the additional participant identity and conversation information required to represent those messages.
- A supplied channel set narrows channel coverage but does not exclude the custodians' direct-message conversations, since the PRD names direct messages as required content.
- Releasing the final hold makes preserved content subject to normal deletion and retention behavior; release does not itself delete content.
- A delivered bundle remains available in Zulip until explicitly deleted or removed by the applicable configured policy; undelivered bundles expire after 30 days by default. Audit history follows the realm's audit retention policy.
- Recurring incremental exports continue from the last successful run. Failed runs do not advance that boundary.
- Customer delivery endpoints use HTTPS, and customer-hosted endpoints must be reachable from the Zulip service. Endpoint validation must allow reachable customer-hosted S3-compatible services, not only public cloud providers.
- Automation credentials can be revoked. Their routine authentication or polling is omitted from active-session and ordinary audit listings, but compliance actions performed with them remain auditable under the associated operator's identity.
- Audit trail access is limited to compliance-authorized users and credentials. External auditors receive a customer-approved audit export or use an integration authorized for compliance access; they do not receive realm administration privileges.
- Delivery credentials are treated as secrets and are never included in ordinary audit details or customer-facing completion notices.
- The feature covers preservation, discovery, export, delivery, job management, and auditability. It does not provide an in-product review or redaction interface, cross-realm discovery, or changes to end-user deletion controls.
