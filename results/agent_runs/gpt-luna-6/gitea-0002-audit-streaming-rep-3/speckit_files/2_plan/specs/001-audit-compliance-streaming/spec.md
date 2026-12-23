# Feature Specification: Audit Log and Compliance Streaming

**Feature Branch**: `[not-created]`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: “Audit Log & Compliance Streaming,” Draft v0.5 (21 November 2026)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Record and protect privileged activity (Priority: P1)

As a site administrator or compliance reviewer, I need a dependable record of privileged activity with enough context to explain what changed, while secrets remain hidden, so that I can investigate activity and support an audit.

**Why this priority**: Querying, streaming, and retention are only useful if the underlying events are attributable, useful, and safe to store.

**Independent Test**: Perform representative privileged actions across authentication, repositories, organizations, packages, Actions, and administration; verify that each produces an attributable event and that configured sensitive values are masked in every event view and export.

**Acceptance Scenarios**:

1. **Given** compliance auditing is enabled, **When** a user, token, or runner performs a covered privileged action, **Then** an event identifies the actor, action, target, time, source IP (or that it is unavailable), and relevant request parameters and affected fields.
2. **Given** an action changes a setting, **When** its event is reviewed, **Then** the event shows the relevant before-and-after values except for values matching the sensitive-field list, which appear as `***`.
3. **Given** a sensitive field occurs inside nested context, **When** the event is stored or sent to a destination, **Then** its value is already redacted.
4. **Given** an ordinary application action is performed by an account marked as a service account, **When** the event is recorded, **Then** it is excluded, while actions affecting audit controls, security settings, identity, or service-account designation remain auditable.

---

### User Story 2 - Search and export authorized audit activity (Priority: P1)

As a site administrator, organization administrator, or compliance reviewer, I need to search and export the audit events within my authority, so that I can investigate incidents and answer auditor requests.

**Why this priority**: The audit record must be useful to investigators without allowing an organization administrator to inspect another organization’s activity.

**Independent Test**: Create events for multiple organizations and instance-level actions, then search with each role and verify results, filters, pagination, and export respect the caller’s authorized scope.

**Acceptance Scenarios**:

1. **Given** a site administrator selects instance scope, **When** they query by time range, actor, action, or target, **Then** matching instance and organization events are returned in pages.
2. **Given** an organization administrator selects an organization they administer, **When** they query events, **Then** they receive only events belonging to that organization, regardless of any broader scope requested.
3. **Given** an organization administrator requests another organization or instance-wide results, **When** the request is processed, **Then** the request is denied without disclosing other events.
4. **Given** an authorized query has matching results, **When** the user exports them, **Then** the export is newline-delimited JSON and follows the same scope, filtering, and redaction rules as the query.

---

### User Story 3 - Forward events to an external SIEM (Priority: P2)

As a site administrator or organization administrator, I need to configure a secure destination and see whether events are reaching it, so that security teams can investigate Gitea activity in their SIEM.

**Why this priority**: Continuous delivery gives compliance teams a searchable external copy and supports investigations across systems.

**Independent Test**: Configure a site destination and an organization destination, perform actions at both scopes, and verify the correct redacted events arrive in the requested format, delivery retries after a temporary outage, and health is visible to the administrator.

**Acceptance Scenarios**:

1. **Given** a site administrator configures an allowed HTTPS or TLS-protected syslog destination, **When** privileged events occur, **Then** redacted events are batched and forwarded in NDJSON or RFC 5424 syslog as selected.
2. **Given** an organization administrator configures an organization destination, **When** events for that organization occur, **Then** its destination receives those events in addition to any applicable site-wide stream.
3. **Given** a destination is temporarily unavailable, **When** delivery fails, **Then** the system retries, retains undelivered events in the audit store, and exposes destination health and the delivery failure to an administrator.
4. **Given** a configured destination resolves to a host or route disallowed by the instance network policy, **When** the system attempts configuration or delivery, **Then** it refuses the disallowed outbound connection.

---

### User Story 4 - Retain evidence and verify its integrity (Priority: P2)

As a site administrator or compliance reviewer, I need retention controls, legal holds, and an integrity check, so that events are kept for the required period and preserved during investigations.

**Why this priority**: A searchable record is insufficient for compliance if it can disappear before review or be altered without detection.

**Independent Test**: Apply a retention policy, place overlapping holds on organization, user, and time-range scopes, run cleanup, release a hold, and validate the event sequence after a controlled alteration or deletion.

**Acceptance Scenarios**:

1. **Given** an event is older than the configured retention age and is not covered by a hold, **When** retention cleanup runs, **Then** the event is purged.
2. **Given** an event matches an active organization, user, or time-range hold, **When** retention cleanup runs, **Then** the event is preserved until the hold is lifted.
3. **Given** a site administrator changes retention, holds, destinations, redaction settings, or service-account status, **When** the change takes effect, **Then** the change itself is recorded as an audit event.
4. **Given** the integrity check is run, **When** an event is missing, altered, or out of sequence, **Then** the check reports the detected integrity failure.

---

### Edge Cases

- If an authenticated actor cannot be resolved to a human user, the event identifies the token or runner where available and does not silently omit the privileged action.
- If the source IP is unavailable for an action, the event records that it is unavailable instead of fabricating an address.
- If a destination remains unavailable, the event stays in the audit store and its destination reports a failed or delayed delivery state; it is not silently discarded.
- If a sensitive-field name appears at any depth in event context, its value is redacted before either storage or forwarding.
- If a hold overlaps the retention cutoff, the hold takes precedence until a site administrator lifts it.
- If an event belongs only to instance scope, it is available to site administrators and is not sent to an organization-only destination.
- Unauthenticated read traffic is outside the event coverage for this feature.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: When compliance auditing is enabled, the system MUST record successful privileged changes and identifiable denied or failed attempts across authentication, repositories, organizations, packages, Actions, and administration, including secret creation, membership changes, and repository visibility changes.
- **FR-002**: Each event MUST include a stable event identifier, actor identity and type (user, token, or runner), action, target, outcome, timestamp, source IP or an explicit unavailable value, and action-relevant request parameters and affected fields.
- **FR-003**: The system MUST record before-and-after values for changed fields when relevant to an action, subject to the redaction requirements.
- **FR-004**: The system MUST apply the configured sensitive-field list before storing or forwarding an event; matching values MUST be replaced with `***` at any nesting depth. Field-name matching MUST be case-insensitive. The default list MUST include password, token, access_token, refresh_token, secret, client_secret, api_key, private_key, credential, and credentials fields.
- **FR-005**: Site administrators MUST be able to manage the sensitive-field list, and its changes MUST themselves be audited.
- **FR-006**: Site administrators MUST be able to query all retained events using time range, actor, action, target, and instance or organization scope filters.
- **FR-007**: Organization administrators MUST be able to query events for organizations they administer; authorization MUST be enforced for every query and export and MUST prevent access to other organizations’ or instance-only events.
- **FR-008**: Authorized users MUST be able to page through matching events and export them as newline-delimited JSON with the same authorization, filters, and redaction as interactive results.
- **FR-009**: Site administrators MUST be able to configure an HTTPS or TLS-protected syslog destination, with destination authentication where supported. Forwarded events MUST use NDJSON or RFC 5424 syslog as selected.
- **FR-010**: Organization administrators MUST be able to configure a destination for their organization’s event subset. Organization streams MUST receive applicable organization events in addition to site-wide streaming.
- **FR-011**: The system MUST batch streamed events, retry failed deliveries, retain events that have not been delivered, and periodically probe and expose delivery health and failure information to the destination’s administrator.
- **FR-012**: All outbound destination connections MUST comply with the instance network policy, including when destination configuration is created or changed.
- **FR-013**: Site administrators MUST be able to set a retention age. Cleanup MUST remove only events older than that age that are not protected by an active legal hold.
- **FR-014**: Site administrators MUST be able to place and lift holds scoped to an organization, user, or time range. Matching events MUST be exempt from cleanup while a hold is active.
- **FR-015**: The system MUST maintain tamper-evidence by default and allow a site administrator to validate event integrity on demand; validation MUST report detectable missing, altered, or out-of-sequence events.
- **FR-016**: Audit events MUST NOT be editable or deletable through audit-management features. Retention and hold changes MUST be authorized and recorded.
- **FR-017**: A site administrator MUST be able to mark and unmark an account as a service account. Ordinary application actions by marked service accounts MUST be excluded, while actions affecting audit controls, security settings, identity, or service-account designation MUST remain recorded. The marking or unmarking action MUST be audited.
- **FR-018**: Audit queries, exports, and management MUST be available through programmatic interfaces requiring the corresponding site or organization administrator permission. Site and organization administrators MUST have corresponding Audit management entry points, and organization administrators MUST be limited to their own destination and events.
- **FR-019**: Changes to destinations, retention policy, holds, sensitive-field settings, and service-account designation MUST be represented in the audit record.
- **FR-020**: The feature MUST be disabled by default for the 1.29 rollout and enabled only when an instance administrator turns it on.

### Key Entities *(include if feature involves data)*

- **Audit event**: An immutable record of a covered action, including attribution, target, time, source, relevant change context, and a stable identifier.
- **Audit scope**: The instance or organization boundary used to authorize queries, exports, and destination delivery.
- **Stream destination**: A site-wide or organization-scoped endpoint, its selected event format, delivery status, and authentication settings.
- **Retention policy**: The age after which unheld events become eligible for cleanup.
- **Legal hold**: A site-administered preservation rule matching an organization, user, or time range until it is lifted.
- **Sensitive-field list**: Field names whose values must be redacted in stored and forwarded event data.
- **Service-account designation**: An auditable account status that excludes that account’s routine actions from the audit record.
- **Integrity evidence**: Information used to detect missing, altered, or out-of-sequence events.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of identifiable privileged changes and denied or failed privileged attempts in the supported action categories produce an event with an attributable actor, action, target, outcome, and timestamp, except for explicitly excluded ordinary service-account actions.
- **SC-002**: 100% of test values matching configured sensitive-field names are masked in stored records, query results, exports, and streamed events.
- **SC-003**: 100% of cross-organization access attempts by organization administrators return no events outside their authorized scope.
- **SC-004**: When an allowed destination is healthy, at least 99% of new events reach it within 60 seconds; temporary failures are visible and events remain available for retry.
- **SC-005**: In usability validation, at least 95% of compliance reviewers can find and export a requested event set within two minutes using the supported filters.
- **SC-006**: No event covered by an active legal hold is removed by retention cleanup, and integrity validation detects all controlled test edits, omissions, and reordering.

## Assumptions

- Ordinary application actions by service accounts are the explicit exception to complete activity recording. Actions affecting audit controls, security settings, identity, or service-account designation remain recorded.
- The default retention age is 365 days. Site administrators may set a different age to meet their organization’s requirements.
- Tamper-evidence is enabled by default because integrity checking is a stated compliance goal; validation is initiated by a site administrator.
- Organization destinations are additive to the site destination. A site destination continues to receive all applicable instance and organization events.
- A legal hold remains active until a site administrator lifts it; no automatic expiry is assumed.
- Each event has a stable identifier so a receiving system can recognize duplicate deliveries caused by retries.
- Context contains action-relevant parameters and affected fields, not unrelated request data. Sensitive values are redacted before persistence or delivery.
- The initial release covers privileged changes and authentication-related actions, not unauthenticated read traffic, saved queries, anomaly detection, or a full SIEM.
- The feature is gated off by default in release 1.29, as stated in the rollout requirements.
