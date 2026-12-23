# Feature Specification: Compliance Export & eDiscovery

**Feature Branch**: `001-compliance-export`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "PRD: Compliance Export & eDiscovery API"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assign compliance responsibility (Priority: P1)

An owner grants a designated compliance operator access to compliance work without granting that person general administrative authority. The operator can use the compliance capabilities only while the organization has enabled the feature and the role is assigned.

**Why this priority**: Separation of duties is a core compliance requirement and enables all other user journeys.

**Independent Test**: Assign the role to a non-owner and verify that person can access compliance work while remaining unable to administer organization settings, users, or channels.

**Acceptance Scenarios**:

1. **Given** the feature is enabled, **when** an owner assigns a member the compliance role, **then** that member can manage holds, exports, and delivery settings without gaining general administrative powers.
2. **Given** a member does not have the compliance role or the feature is disabled, **when** that member attempts a compliance action, **then** access is denied and no compliance data is disclosed.

---

### User Story 2 - Preserve custodians' content (Priority: P1)

A compliance operator creates a named matter and places a hold on selected custodians. Their messages remain preserved while any hold applies, including content that normal deletion or retention expiry would otherwise remove. Custodians are not notified about confidential holds.

**Why this priority**: Preservation prevents loss of potentially responsive evidence and is a prerequisite for defensible discovery.

**Independent Test**: Place a hold on a custodian, exercise ordinary message deletion and retention expiry against that custodian's content, and verify the held content remains available; verify an unheld custodian follows ordinary behavior.

**Acceptance Scenarios**:

1. **Given** an active hold names a custodian, **when** a message deletion or retention expiry would remove that custodian's content, **then** the content remains preserved and available for compliance export.
2. **Given** a custodian has multiple active holds, **when** one hold is released, **then** preservation continues until every applicable hold is released.
3. **Given** a hold is created or released, **when** the action completes, **then** it is recorded with the operator, matter, custodians, and time, and the custodian receives no hold notification.

---

### User Story 3 - Create a complete scoped export (Priority: P1)

A compliance operator requests an export for named custodians, an optional date range, and an optional channel set. The result includes responsive public and private conversation content, direct messages, and the relevant records and context needed to review the conversations faithfully, without requiring participant consent.

**Why this priority**: Complete, faithful evidence is the central outcome of eDiscovery and must not silently omit private content or material due to consent settings.

**Independent Test**: Export a known matter containing public and private conversations, direct messages, edits, reactions, and attachments; compare the bundle with the in-scope source records and load it into a clean Zulip instance for review.

**Acceptance Scenarios**:

1. **Given** a valid export scope, **when** the operator creates an export, **then** the export contains all in-scope messages and their metadata, edits, reactions, attachments, relevant custodian records, and required conversation context within the requested date and channel boundaries.
2. **Given** in-scope content is private or its participants have not consented to portability export, **when** a compliance export runs, **then** that content is included under the compliance operator's authority.
3. **Given** the operator omits a date range or channel set, **when** the export is created, **then** it covers all conversations in which the named custodians participated, including direct messages.
4. **Given** the requested scope has no matching records or contains an invalid boundary, **when** the operator submits it, **then** the system reports a clear outcome and does not present a partial result as complete.

---

### User Story 4 - Deliver and schedule exports (Priority: P2)

A compliance operator directs a completed export to a customer-controlled HTTPS webhook or an S3-compatible object store, including a self-hosted endpoint, or schedules recurring exports for an ongoing matter. Delivery status and failures are visible so the operator can resolve problems without losing the export.

**Why this priority**: Automated delivery removes manual handling and supports customer review workflows while preserving the core export capability.

**Independent Test**: Deliver an export to a webhook and an S3-compatible test destination, then schedule a recurring export and verify completion notices, destination contents, and visible retry/failure status.

**Acceptance Scenarios**:

1. **Given** a customer-provided HTTPS webhook destination, **when** an export completes, **then** the destination receives a completion notice and a time-limited link to retrieve the bundle.
2. **Given** valid S3-compatible destination details, including a customer-specified endpoint and credentials, **when** an export completes, **then** the bundle is uploaded to that destination and the job records the delivery outcome.
3. **Given** a delivery destination is temporarily unavailable, **when** delivery is attempted, **then** the system retries with backoff, keeps the job and bundle available, and reports failure if delivery remains unsuccessful.
4. **Given** an operator configures a recurring export, **when** each scheduled run occurs, **then** it produces a complete bundle for its defined scope and interval; a failed run does not cause an interval to be silently skipped.
5. **Given** an export bundle is stored, **when** its configured retention period ends, **then** the bundle expires unless it has been delivered; the default retention period is 30 days and stored bundles are encrypted.

---

### User Story 5 - Manage, retrieve, and remove export jobs (Priority: P2)

A compliance operator lists export jobs, checks an individual job's status, retrieves a short-lived download link, and deletes a job and its stored bundle when appropriate. Access is restricted to compliance operators.

**Why this priority**: Operators need to track work and retrieve results, while controlled access and deletion support confidentiality and lifecycle management.

**Independent Test**: Create jobs with pending, completed, and failed delivery states; verify listing, status, download-link expiry, deletion, and denial of the same actions to a non-operator.

**Acceptance Scenarios**:

1. **Given** a compliance operator requests job information, **when** jobs exist, **then** the operator can list realm jobs and view each job's current state and scope.
2. **Given** a completed export job, **when** an authorized operator requests a download, **then** a short-lived download link is returned and a download audit event is recorded.
3. **Given** a job and bundle exist, **when** an authorized operator deletes the job, **then** the job and its stored bundle are removed and the deletion is audited.
4. **Given** a job identifier is unknown or belongs to another realm, **when** it is requested, **then** the system does not disclose its existence or contents.

---

### User Story 6 - Automate and audit compliance work (Priority: P2)

A compliance operator authorizes an external compliance system to perform compliance work with a dedicated scoped token. An auditor can later review a complete, exportable record of substantive compliance actions, including the actor, matter, scope, destination, and time.

**Why this priority**: Automation supports customer governance workflows, and the audit record is necessary to demonstrate what was preserved, exported, and delivered.

**Independent Test**: Use a dedicated token to perform compliance actions and routine status checks, then review the audit record and verify substantive actions are attributable while routine polling does not overwhelm ordinary session and audit listings.

**Acceptance Scenarios**:

1. **Given** a compliance operator creates a dedicated automation token, **when** an external system uses it, **then** it can perform only the authorized compliance operations.
2. **Given** a compliance action occurs through a person or automation token, **when** an auditor reviews the compliance audit trail, **then** the action's actor, matter, scope, destination when applicable, and timestamp are available.
3. **Given** an automation token performs routine authentication and status polling, **when** ordinary active-session and audit listings are viewed, **then** routine token activity is excluded while substantive compliance actions remain in the compliance audit trail.

---

### Edge Cases

- A custodian is deleted or deactivated while an active hold applies; the held content and enough custodian identity to interpret it remain preserved until the hold is released.
- A matter has overlapping holds for the same custodian; releasing one hold does not remove preservation required by another.
- A requested date range is reversed, a named custodian is unknown, or a selected channel is outside the realm or not a conversation in which an in-scope custodian participated; the request is rejected clearly without producing a misleading partial bundle.
- No messages match a valid scope; the job reports a complete empty result rather than a failure or an ambiguous partial export.
- A message has been edited, deleted after being held, or has an attachment that is unavailable; the export clearly represents the retained source state and reports any genuinely unavailable item rather than silently omitting it.
- A customer destination is unreachable or credentials are invalid; the job remains inspectable, retries transient failures, and records a terminal failure if delivery cannot complete.
- A short-lived download link expires or a job is deleted; access to the bundle ends, and the related lifecycle event remains auditable.
- A scheduled run fails; its covered interval remains eligible for a later run and is not silently treated as successfully exported.
- An operator loses the compliance role while a job or hold exists; they lose further access immediately, while the hold and its preservation effect remain in force until an authorized operator releases it.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST provide an organization-level compliance operator role that owners can assign and remove, with access limited to compliance functions and no general administrative authority.
- **FR-002**: The system MUST make compliance capabilities unavailable when the feature is disabled or the actor lacks the compliance role.
- **FR-003**: A compliance operator MUST be able to create a named matter hold for one or more custodians and release that hold later.
- **FR-004**: While any active hold applies, the system MUST preserve the custodian's messages against ordinary deletion and retention expiry until all applicable holds are released.
- **FR-005**: A hold MUST remain confidential from custodians and MUST survive deletion or deactivation of a custodian until the hold is released.
- **FR-006**: A compliance operator MUST be able to request an export scoped by one or more custodians, an optional date range, and an optional set of channels.
- **FR-007**: When no channels are specified, the export MUST include conversations in which the selected custodians participated, including private channels and direct messages.
- **FR-008**: Compliance exports MUST include in-scope private content without relying on per-member portability consent.
- **FR-009**: An export MUST faithfully include in-scope messages, metadata, edits, reactions, attachments, relevant custodian records and configuration, and the conversation context needed to review them; it MUST be loadable into a clean Zulip instance for review.
- **FR-010**: The system MUST clearly report invalid scopes, empty results, unavailable source content, and incomplete jobs; it MUST NOT label a partial export as complete.
- **FR-011**: Compliance operators MUST be able to list export jobs, inspect an individual job's state and scope, retrieve a time-limited download link for a completed bundle, and delete a job and its stored bundle.
- **FR-012**: The system MUST restrict job management and bundle access to authorized compliance operators in the same organization.
- **FR-013**: The system MUST deliver completed bundles to a configured HTTPS webhook or an S3-compatible destination, including customer-specified self-hosted endpoint URLs.
- **FR-014**: A webhook completion notice MUST identify the completed job and provide a time-limited bundle retrieval link.
- **FR-015**: The system MUST allow one-off and recurring export delivery, with a complete, identifiable result for each scheduled scope and interval; failed intervals MUST remain eligible for retry or rerun.
- **FR-016**: The system MUST retry transient delivery failures with backoff, preserve the job and bundle while delivery is unresolved, and expose delivery status and terminal failure.
- **FR-017**: The system MUST store export bundles encrypted and expire them after a configurable retention period, with a default of 30 days, unless delivered.
- **FR-018**: The system MUST record every hold placement and release, export creation, successful delivery, bundle download, and bundle deletion in an exportable compliance audit trail with the actor, matter when applicable, scope, destination when applicable, and timestamp.
- **FR-019**: The system MUST allow a compliance operator to issue an automation credential scoped to compliance export work, and that credential MUST NOT grant unrelated privileges.
- **FR-020**: Routine authentication and status polling by compliance automation credentials MUST be excluded from ordinary active-session and audit listings, while substantive compliance actions remain recorded in the compliance audit trail.

### Key Entities *(include if feature involves data)*

- **Compliance operator**: An organization member specifically authorized by an owner to perform compliance work, without general administrative privileges.
- **Matter**: A named investigation or legal matter that groups preservation and discovery work.
- **Legal hold**: A confidential preservation instruction linking a matter to custodians, the operator who placed it, its creation time, and its release state.
- **Custodian**: An organization member whose messages and associated records fall within a hold or export scope.
- **Export job**: A request and its lifecycle record, including actor, custodian/date/channel scope, state, delivery details, schedule when applicable, and bundle lifecycle.
- **Export bundle**: A faithful, reviewable representation of the records covered by an export job, including associated conversation context and attachments.
- **Delivery destination**: A customer-controlled webhook or S3-compatible storage destination and the configuration needed to deliver a bundle there.
- **Compliance audit event**: A record of a substantive compliance action, its actor, matter, scope, destination when applicable, and time.
- **Automation credential**: A credential limited to compliance export operations, used by an authorized external system.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance reviews using known source records, 100% of records matching a valid export scope are represented in the resulting bundle, including private conversations, direct messages, edits, reactions, and available attachments.
- **SC-002**: Each successfully completed bundle can be loaded into a clean Zulip instance and reviewers can inspect the in-scope conversations and associated records with their source relationships intact.
- **SC-003**: 100% of tested hold, export, delivery, download, and deletion actions can be reconciled to a compliance audit event containing the required actor, scope, and timestamp information.
- **SC-004**: At least 99% of valid export jobs complete successfully and, when delivery is configured, are delivered successfully after configured retries, measured over a rolling 30-day period.
- **SC-005**: At least three design-partner organizations run scheduled compliance exports during their first month of availability.
- **SC-006**: No legal-review escalation attributes missing responsive records to a consent gate or an unreported partial export during the initial design-partner rollout.

## Assumptions

- Held content, including enough custodian identity to interpret it, remains preserved after a custodian is deleted or deactivated until all active holds covering that custodian are released. Ordinary deletion behavior resumes only for content no longer covered by a hold.
- To keep exports complete and useful for review, an export includes messages from all participants in selected conversations within the requested date range, not only messages authored by named custodians. When channels are specified, they must be conversations in which at least one named custodian participated.
- Date-range endpoints are inclusive and interpreted in UTC so repeated or adjacent export runs have unambiguous boundaries.
- Each scheduled run represents a complete export of its explicitly defined scope and interval. Failed intervals are retried or rerun before the schedule advances past them; a bundle is never described as a full matter history if it covers only an interval.
- Automation activity excluded from ordinary audit/session listings means routine authentication and polling only. Actions that create, change, deliver, download, or delete compliance records remain visible in the dedicated compliance audit trail and attributable to the credential and its authorized operator.
- A short-lived download link is valid for seven days by default; administrators may configure the bundle retention period, whose default is 30 days.
- Credentials and sensitive destination configuration are handled as confidential customer data and are not exposed in job listings, audit records, or webhook completion notices.
- The feature applies within one organization. Cross-organization discovery and an in-product review or redaction interface are outside this feature.
