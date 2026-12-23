# Feature Specification: Compliance Export & eDiscovery API

**Feature Branch**: Not created (specification-only step)

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Product requirements document for Compliance Export & eDiscovery API (approved for implementation, targeting Zulip Server 15.0 / Zulip Cloud Q1 2027)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Grant a compliance operator role (Priority: P1)

An organization owner assigns a designated compliance team member the ability to manage legal holds and compliance exports without granting that person administrative control over the organization.

**Why this priority**: Separation of duties is a core compliance requirement. Operators need a distinct, least-privilege role before they can use the feature.

**Independent Test**: An owner grants and revokes the compliance role for a member. That member can use compliance capabilities while remaining unable to administer organization settings, members, or channels.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and a member has no compliance role, **When** an owner grants the role, **Then** the member can access compliance functions and receives no additional administrative privileges.
2. **Given** a member has the compliance role, **When** an owner revokes it, **Then** the member can no longer access compliance functions.
3. **Given** the feature is disabled, **When** a member attempts to use a compliance function, **Then** the function is unavailable regardless of their role.

### User Story 2 - Preserve custodians' content under legal hold (Priority: P1)

A compliance operator creates a matter-specific hold for named custodians. Their messages remain available for the life of the hold, including content in private channels and direct messages, even when ordinary deletion or retention rules would otherwise remove it.

**Why this priority**: Preserving responsive content is essential to avoid loss of evidence while a matter is open.

**Independent Test**: Place a hold on a custodian, exercise ordinary deletion and retention expiry against that custodian's messages, and confirm the content remains available. Release the hold and confirm normal deletion and retention behavior can resume.

**Acceptance Scenarios**:

1. **Given** an authorized operator and a named matter, **When** the operator places a hold on one or more custodians, **Then** the hold records its matter, custodians, creator, and creation time.
2. **Given** a custodian has at least one active hold, **When** a message deletion or retention expiry would remove their content, **Then** the held content remains preserved across channels and direct messages.
3. **Given** a custodian is covered by multiple active holds, **When** one hold is released, **Then** the other active hold continues to preserve their content.
4. **Given** a custodian's last active hold is released, **When** ordinary deletion or retention rules apply afterward, **Then** those rules may resume without the release itself silently deleting content.
5. **Given** a custodian is under hold, **When** that custodian uses Zulip, **Then** they are not notified of the confidential hold.

### User Story 3 - Run a complete scoped export (Priority: P1)

A compliance operator requests an export for named custodians, optionally limiting it to a date range and selected channels. The resulting bundle faithfully includes responsive content from private channels and direct messages without requiring individual consent.

**Why this priority**: This is the central eDiscovery workflow. An export that silently omits responsive private content is not fit for legal or regulatory review.

**Independent Test**: Create a known set of messages, edits, reactions, attachments, user records, and configuration for custodians across public channels, private channels, and direct messages. Request an export with and without filters, then compare its contents and fidelity to the known in-scope records.

**Acceptance Scenarios**:

1. **Given** an operator has selected custodians and no channel or date filters, **When** they create an export, **Then** it includes the custodians' content from all channels and direct messages in which they participated.
2. **Given** an operator selects a date range and channel set, **When** they create an export, **Then** only records within that date range and selected channel scope are included, while direct messages involving the custodians remain included as defined in Assumptions.
3. **Given** responsive content is in a private channel or direct message and one or more participants did not consent to private-content export, **When** an authorized operator exports it, **Then** the content is included without a consent gate.
4. **Given** an export completes successfully, **When** the bundle is reviewed or loaded into a clean Zulip instance, **Then** it contains the in-scope messages and their full metadata, edits, reactions, attachments, custodian user records, and associated configuration, faithfully enough for review as they appeared in production.
5. **Given** the requested scope cannot be fully exported, **When** processing finishes, **Then** the job is identified as failed or incomplete with an explanation and is never represented as a complete successful export.

### User Story 4 - Deliver and manage exports (Priority: P2)

A compliance operator requests a one-time or scheduled export and directs it to a customer-controlled webhook or S3-compatible destination, including an on-premises or self-hosted object store. The operator can track jobs and retrieve a short-lived download link when needed.

**Why this priority**: Automated delivery removes manual handling and supports customers whose review platforms and storage are customer-controlled.

**Independent Test**: Configure each supported destination type, submit a one-time export and a scheduled export, and verify delivery, job status, retry behavior, and download access.

**Acceptance Scenarios**:

1. **Given** an operator creates an export with a webhook destination, **When** the export completes, **Then** the destination receives a completion notice and a short-lived fetch URL.
2. **Given** an operator creates an export with an S3-compatible destination, **When** the export completes, **Then** the bundle is delivered to the configured bucket using the customer-provided endpoint, region, and credentials, including when the endpoint is self-hosted or on-premises.
3. **Given** a delivery attempt fails temporarily, **When** the delivery service retries, **Then** it retries with increasing delays and reports the final delivery status accurately.
4. **Given** an operator schedules recurring exports, **When** each scheduled run occurs, **Then** a new job is created for the matter's configured scope and the run covers new or changed responsive content since the prior successful scheduled export.
5. **Given** an operator requests the job list, a job's status, a download link, or deletion of a job, **When** the request is authorized, **Then** the response reflects the job's current state and an expired or deleted bundle cannot be downloaded.
6. **Given** a member lacks the compliance role, **When** they attempt to list, inspect, download, create, or delete a compliance export, **Then** access is denied.

### User Story 5 - Review the compliance audit trail and automate workflows (Priority: P2)

An auditor reviews an exportable record of compliance actions, while an authorized operator can use a long-lived, narrowly scoped token for automation without routine polling cluttering ordinary active-session listings.

**Why this priority**: A defensible record of who acted and what was in scope is required for later regulatory review; automation is needed for customer SIEM and GRC workflows.

**Independent Test**: Perform representative hold, export, delivery, download, deletion, and token actions, then verify that an auditor can retrieve accurate action records and that routine token activity does not appear as active user sessions.

**Acceptance Scenarios**:

1. **Given** a compliance action occurs, **When** an auditor retrieves the compliance audit trail, **Then** the record includes the actor, matter where applicable, custodians and other scope, destination where applicable, action, and timestamp.
2. **Given** a compliance operator mints a token for compliance automation, **When** the token is used for permitted compliance actions, **Then** those actions are attributed and audited, while routine token authentication does not create entries in active-session listings.
3. **Given** a compliance token is used, **When** it attempts an action outside its compliance-export scope, **Then** the action is denied.

### Edge Cases

- A requested custodian or selected channel is no longer available when the export begins; the job reports the issue and does not claim complete success if responsive content may be missing.
- A custodian has no messages in the requested date range, or the requested scope matches no content; the export completes with a clear empty result rather than an unexplained failure.
- The start date is later than the end date, or a requested date range has a boundary that falls on a daylight-saving transition; the request is rejected if invalid, and accepted boundaries are applied consistently.
- A channel selection includes a private channel the operator cannot ordinarily view; the compliance export still includes responsive content when the operator is authorized and the channel is in scope.
- A destination is unreachable, rejects credentials, or returns an error; the job records delivery failure and retry outcome without falsely reporting delivery success.
- A hold is released while an export or scheduled run is in progress; the export's recorded scope and point-in-time content boundary remain clear in its audit record, and the hold release does not corrupt the job.
- A custodian is deactivated or deleted while a hold is active; preserved content remains subject to the hold and available for export until the hold is released.
- A bundle reaches its expiry window or a job is deleted; any download link stops working and the deletion or expiry is auditable.
- A scheduled export's prior run failed; the next run does not silently treat the failed run as a successful completeness baseline.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The feature MUST be available only when enabled by the deployment-level feature setting and MUST default to disabled unless the deployment administrator enables that setting.
- **FR-002**: An owner MUST be able to grant and revoke a dedicated compliance-operator role. The role MUST be empty by default and MUST NOT grant authority to administer organization settings, members, or channels.
- **FR-003**: Only authorized compliance operators and valid compliance-scoped automation credentials MUST be able to create, view, manage, download, deliver, or audit compliance exports and holds.
- **FR-004**: A compliance operator MUST be able to create a legal hold that identifies a matter and one or more custodians, and later release that hold.
- **FR-005**: While any active hold covers a custodian, the organization MUST preserve that custodian's messages across all channels and direct messages against ordinary deletion and retention-policy expiry.
- **FR-006**: Holds MUST remain confidential from affected custodians and MUST NOT cause them to receive a hold notification.
- **FR-007**: A compliance operator MUST be able to create an export for one or more custodians with an optional date range and optional channel selection. Without a channel selection, the scope MUST include all channels and direct messages in which the custodians participated.
- **FR-008**: Compliance exports MUST include in-scope private-channel and direct-message content without requiring consent from any participant.
- **FR-009**: A successful export MUST faithfully include responsive messages and their metadata, edits, reactions, attachments, custodian user records, and associated configuration, and MUST be suitable for re-import into a clean Zulip instance for review.
- **FR-010**: The system MUST make any inability to include responsive content visible in the job result and MUST NOT label a partial or uncertain export complete.
- **FR-011**: An authorized operator MUST be able to list export jobs, inspect a job's status, request a short-lived download link, and delete a job and its bundle.
- **FR-012**: Operators MUST be able to direct completed bundles to a customer-configured HTTPS webhook or an S3-compatible destination, including self-hosted and on-premises endpoints, using customer-provided endpoint details and credentials.
- **FR-013**: Webhook delivery MUST provide a completion notice and a short-lived fetch URL. S3-compatible delivery MUST upload the export bundle to the configured destination.
- **FR-014**: The system MUST support one-time and recurring exports. A recurring export MUST create distinct run records and continue from the previous successful run without representing a failed run as a successful baseline.
- **FR-015**: Delivery MUST retry transient failures with backoff and MUST expose the final delivery outcome to authorized operators.
- **FR-016**: Export bundles MUST be encrypted while stored. Undelivered bundles MUST expire after a configurable period that defaults to 30 days. Delivered bundles MUST follow the delivered-bundle retention policy described in Assumptions.
- **FR-017**: Every hold placement or release, export creation, export delivery, bundle download, and bundle deletion MUST create an auditable record including the actor, timestamp, applicable matter, scope, and delivery destination.
- **FR-018**: The compliance audit trail MUST be retrievable by authorized auditors or operators and MUST itself be exportable for external review.
- **FR-019**: Compliance operators MUST be able to mint an automation credential limited to compliance-export actions. Routine authentication using that credential MUST be excluded from ordinary active-session listings, while compliance actions performed with it remain auditable and attributable.
- **FR-020**: All date-range boundaries MUST be applied consistently; invalid ranges MUST be rejected before a job is accepted.

### Key Entities *(include if data involved)*

- **Compliance operator**: An organization member granted the separate authority to manage legal holds and compliance exports.
- **Legal hold**: A confidential, matter-specific preservation instruction with one or more custodians, a creator, creation time, and optional release time.
- **Custodian**: An organization member whose content is included in a hold or export scope.
- **Compliance export job**: A request to create a scoped export, with its creator, matter and scope, status, timestamps, delivery configuration, and resulting bundle where available.
- **Export bundle**: A faithful package of responsive messages, related content, custodian records, and configuration, with a storage and expiry state.
- **Delivery destination**: A customer-controlled webhook or S3-compatible endpoint, including the connection details needed to deliver an export.
- **Scheduled export**: A recurring export configuration associated with a scope and destination, with distinct records for its individual runs.
- **Compliance audit record**: A timestamped record of a compliance action, its actor, matter, scope, destination, and outcome where relevant.
- **Compliance automation credential**: A long-lived credential restricted to compliance-export actions and attributable to its issuing operator.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a verification set with known responsive records, every successfully completed export contains all in-scope messages, edits, reactions, attachments, user records, and associated configuration, with zero silent omissions.
- **SC-002**: At least 99% of valid export and delivery jobs complete successfully over the first 30 days of partner rollout; all unsuccessful jobs expose a failure or incomplete state.
- **SC-003**: At least three regulated design partners run scheduled compliance exports during their first month of availability.
- **SC-004**: In role-based acceptance checks, compliance operators can complete hold and export tasks without being able to administer organization settings, users, or channels.
- **SC-005**: An auditor can use the compliance audit trail to identify the actor, matter, scope, destination, and time for every recorded hold and export action, including downloads and deletions.
- **SC-006**: A scheduled run can be delivered to each configured customer destination without requiring a person to download and re-upload the bundle.

## Assumptions

- Deployment administrators control the deployment-level feature setting. Owners are the only members who can grant or revoke the compliance-operator role; compliance operators cannot grant the role to themselves or others.
- A hold remains active until an authorized operator explicitly releases it. Deactivation or deletion of a custodian does not release a hold or make preserved content unavailable for export.
- Releasing a hold ends its preservation protection but does not itself delete content; ordinary deletion and retention behavior may apply afterward.
- For a requested date range, the start and end are inclusive and interpreted consistently in the organization's configured time zone. Invalid or reversed ranges are rejected.
- Selecting channels narrows channel content; custodians' direct messages remain in scope for compliance exports because the PRD provides no separate direct-message exclusion control and requires direct-message coverage.
- A scheduled export performs a complete initial run, then includes new or changed responsive content since the last successful scheduled run. Weekly scheduling is supported for the initial release; a failed run does not advance the baseline.
- Compliance actions performed with an automation credential remain in the compliance audit trail. Excluding the credential from ordinary active-session listings does not suppress records of actions that change or retrieve compliance data.
- The default 30-day expiry applies to bundles that have not been delivered. A delivered bundle is exempt from that default expiry and remains available until an operator deletes it or the organization configures a retention window for delivered bundles.
- The webhook receives a short-lived fetch URL as stated in the PRD; S3-compatible delivery is performed directly to the customer endpoint. The customer is responsible for providing valid HTTPS endpoints and credentials.
- “Complete and faithful” means the export reflects the responsive content available within the requested scope at the export's recorded content boundary; the job reports any inaccessible or missing source content rather than implying completeness.
