# Feature Specification: Audit Log and Compliance Streaming

**Feature Branch**: `001-audit-streaming`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: PRD “Audit Log & Compliance Streaming” (Draft v0.5, 21 November 2026)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Investigate privileged activity (Priority: P1)

A site administrator or organization administrator reviews a complete, attributable record of privileged activity in the scope they are authorized to see. They filter by time, actor, action, and target, inspect the relevant change context, and export matching records for an audit.

**Why this priority**: Investigators and auditors need a trustworthy answer to who changed what and when; this is the foundation for the other compliance capabilities.

**Independent Test**: Perform representative privileged changes in the supported service areas, then verify that an authorized administrator can find and export each event with its actor, action, target, time, source address, and relevant redacted context.

**Acceptance Scenarios**:

1. **Given** a privileged change in authentication, repository, organization, package, actions, or administration, **When** the change completes, **Then** an audit event identifies the actor, action, target, timestamp, source IP, and relevant request parameters or affected fields.
2. **Given** a request whose actor cannot be resolved, **When** its privileged change is recorded, **Then** the event identifies the actor as unknown rather than omitting the event.
3. **Given** a site administrator querying instance scope, **When** they filter and page through results, **Then** they can see matching events across the instance and export the results as NDJSON.
4. **Given** an organization administrator querying their organization, **When** they filter and page through results, **Then** they see only events belonging to that organization; a request for another organization or instance scope is denied without exposing its events.
5. **Given** a query matches a large number of events, **When** an administrator exports it, **Then** the export is delivered incrementally as NDJSON without requiring the administrator to split it manually.
6. **Given** an existing installation has not opted in, **When** an administrator visits audit management, **Then** the new compliance features remain unavailable; after opt-in, the authorized site and organization audit capabilities are available through their management screens and programmatic interfaces.

---

### User Story 2 - Stream audit events to SIEMs (Priority: P2)

A site administrator configures an instance destination, and an organization administrator configures a destination for their organization, so security teams receive relevant audit events in a standard format and can monitor delivery health.

**Why this priority**: Compliance teams need ongoing monitoring in the systems where they investigate and retain security events.

**Independent Test**: Configure an HTTPS and a TLS syslog destination, perform matching actions, and verify the destination receives correctly formatted, redacted events and reports delivery health.

**Acceptance Scenarios**:

1. **Given** a valid site destination, **When** an eligible event is recorded, **Then** it is forwarded over an authenticated, encrypted connection where supported, in NDJSON-compatible event form for HTTPS or RFC 5424 for syslog.
2. **Given** an organization destination, **When** an event belongs to that organization, **Then** it is sent to both the applicable organization destination and any configured site destination; events outside the organization are not sent to its destination.
3. **Given** a temporary destination failure, **When** delivery is retried, **Then** the event remains available in the audit log, delivery status shows the failure, and a later successful retry may be identified as a duplicate by its stable event identifier.
4. **Given** a destination that violates the instance network policy, **When** an administrator tries to configure or use it, **Then** it is rejected or blocked and no outbound connection is made.
5. **Given** a configured destination, **When** a periodic health check runs, **Then** the most recent health result is visible to the administrator.

---

### User Story 3 - Retain records and preserve evidence (Priority: P3)

A site administrator sets a retention period and places or lifts legal holds for an organization, user, or time range. An administrator can check the integrity of retained history and investigate any unexplained gaps or alterations.

**Why this priority**: Retention, legal holds, and tamper evidence let compliance teams preserve records for audits and distinguish expected lifecycle changes from unauthorized changes.

**Independent Test**: Create events inside and outside a hold, run retention, lift the hold, and run integrity validation against both intact and deliberately altered test histories.

**Acceptance Scenarios**:

1. **Given** a retention age and events older than that age, **When** cleanup runs, **Then** eligible events are purged while events covered by an active legal hold are preserved.
2. **Given** an active hold covering an organization, user, or time range, **When** a site administrator lifts the hold, **Then** the affected events again become eligible under the retention policy and hold changes appear in the audit log.
3. **Given** an administrator requests an integrity check, **When** retained history contains an unexplained alteration or gap, **Then** the result identifies the affected portion; authorized retention purges remain distinguishable from unexplained gaps.
4. **Given** a site administrator changes retention, hold, redaction, service-account, or streaming settings, **When** the change takes effect, **Then** the change itself is recorded as an audit event.

---

### User Story 4 - Protect sensitive values and focus the log (Priority: P4)

A site administrator manages sensitive field names and service-account classifications so events remain useful for investigation without storing or exposing credentials, and routine automated activity does not obscure human activity.

**Why this priority**: Confidentiality and clear attribution are necessary for the log to be safe to retain and share with auditors.

**Independent Test**: Record nested event context containing configured sensitive field names and compare stored, queried, exported, and streamed forms; exercise service-account and classification changes.

**Acceptance Scenarios**:

1. **Given** a sensitive field in any event field or nested context, **When** the event is stored, queried, exported, or streamed, **Then** its value is replaced with `***` in every representation.
2. **Given** a service account performing routine automated work, **When** that work is recorded, **Then** it is omitted according to the published service-account policy; security-impacting privileged actions and changes to the account’s service-account classification remain auditable.
3. **Given** an administrator marks or unmarks an account as a service account, **When** the change takes effect, **Then** the actor and classification change are recorded.

### Edge Cases

- A privileged change cannot be given a known human actor; the event must still be recorded with an explicit unknown actor identity.
- Audit recording is unavailable during a privileged state change; the operation must not be reported as successful without a durable event, and the user must receive a clear failure.
- A destination is unavailable for an extended period; event delivery failures remain visible and events remain queryable while retry is pending.
- Retries deliver the same event more than once; consumers can identify duplicates using the stable event identifier.
- Sensitive values appear in nested request parameters, old or new values, or destination credentials; redaction applies before persistence and before forwarding.
- Multiple legal holds overlap, or a hold covers events that also meet the retention age; any active matching hold exempts the event from purge.
- An administrator explicitly purges data under the retention policy; integrity validation must distinguish that authorized expiration from unexplained tampering or a gap.
- An organization administrator requests instance-wide or another organization’s data; the request is denied server-side.
- A configured destination resolves to or routes through a network location disallowed by the instance policy; delivery is blocked.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST record every completed privileged state-changing action in authentication, repository, organization, package, actions, and administration areas with an attributable actor, action, target, timestamp, source IP, and relevant request parameters or affected fields.
- **FR-002**: The system MUST represent unresolved actors explicitly and MUST NOT silently omit an otherwise eligible event because its actor cannot be resolved.
- **FR-003**: The system MUST make audit recording durable before reporting a privileged state-changing action as successful; if recording is unavailable, it MUST report the operation as failed.
- **FR-004**: The system MUST redact values whose field names match the configured sensitive-field list, case-insensitively and at any nesting depth, before storing or forwarding an event. Redaction MUST apply to event context, exports, query results, and stream payloads.
- **FR-005**: The system MUST let site administrators configure the sensitive-field list and MUST record changes to that list.
- **FR-006**: The system MUST let site administrators query instance-wide events and organization administrators query only their organization’s events, with server-side authorization for all scopes.
- **FR-007**: Audit queries MUST support filters for time range, actor, action, target, and authorized scope, and MUST support pagination and NDJSON export.
- **FR-008**: The system MUST let site administrators configure an instance stream destination and organization administrators configure an organization destination for that organization’s events.
- **FR-009**: The system MUST support HTTPS and TLS syslog destinations, batching, retry after delivery failure, periodic health probes, and visible delivery health. Events MUST remain queryable during delivery failures, and retried deliveries MUST retain a stable identifier.
- **FR-010**: An event matching an organization destination MUST be delivered to that destination and to the site destination when configured. The site destination MUST receive all eligible instance events. An organization destination MUST receive only its organization’s events.
- **FR-011**: Outbound destinations MUST comply with the instance network policy, and destination traffic MUST use encryption and authentication where supported by the destination.
- **FR-012**: The system MUST serialize query and export results as NDJSON and syslog deliveries as RFC 5424 messages.
- **FR-013**: The system MUST let site administrators set a retention age and regularly purge events older than it, except events covered by an active legal hold.
- **FR-014**: The system MUST let site administrators place and lift legal holds scoped to an organization, a user, or a time range. Any active hold matching an event MUST exempt it from purge.
- **FR-015**: Retention and hold changes MUST be recorded as audit events. Integrity validation MUST distinguish authorized retention purges from unexplained event alterations or gaps.
- **FR-016**: The system MUST maintain tamper-evident integrity evidence by default and let site administrators run an on-demand validation that reports detected alterations or unexplained gaps.
- **FR-017**: The system MUST let a site administrator mark or unmark accounts as service accounts. Routine service-account actions MUST follow a clearly disclosed exclusion policy; security-impacting privileged actions and service-account classification changes MUST remain auditable.
- **FR-018**: The system MUST record changes to stream destinations, retention, legal holds, and service-account classifications, including the actor and time of each change.
- **FR-019**: The initial release MUST be opt-in and disabled by default for existing installations.
- **FR-020**: Unauthenticated read traffic MUST remain outside this feature’s audit coverage.
- **FR-021**: Site and organization audit management MUST be available through the corresponding management screens and programmatic interfaces, with the same server-side permission boundaries.

### Key Entities *(include if feature involves data)*

- **Audit event**: An attributable record of a privileged action, including a stable unique identifier, actor identity and type, action, target and scope, timestamp, source IP, and relevant redacted context.
- **Stream destination**: A site-wide or organization-scoped destination, its format and connection settings, and current delivery health.
- **Retention policy**: The site-wide age after which unheld events may be purged.
- **Legal hold**: A site-administered exemption from purge for an organization, user, or time range, with its active or lifted status.
- **Sensitive-field rule**: A configured field name whose values must be redacted throughout event storage and delivery.
- **Service-account classification**: An account designation that controls routine activity inclusion under the disclosed audit policy.
- **Integrity evidence**: The tamper-evident relationship between audit records and the result of validating that history, accounting for authorized retention.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of completed privileged state changes in the defined release coverage produce an attributable event; unresolved actors are explicitly identified rather than omitted.
- **SC-002**: 0 configured sensitive-field values appear in stored, queried, exported, or streamed event records during the release’s confidentiality checks.
- **SC-003**: 0 organization-scope access checks expose events to an unauthorized organization administrator.
- **SC-004**: At least 99% of events reach a healthy configured destination within 60 seconds; events delayed by a temporary failure are delivered after recovery or remain visibly pending, never silently discarded.
- **SC-005**: 100% of test alterations and unexplained gaps are reported by integrity validation, while authorized retention purges are identified as authorized.
- **SC-006**: 100% of events covered by an active legal hold remain available after retention cleanup; eligible expired events are purged according to the configured policy.
- **SC-007**: At least 90% of design-partner administrators can find and export a requested event in a guided usability task without assistance.

## Assumptions

- The initial release extends Gitea’s existing audit event capability, targets release 1.29, and is opt-in, disabled by default for existing installations, and limited to the subsystems and event coverage stated above.
- If the audit store cannot durably accept a required event, the associated privileged state change fails visibly rather than succeeding without a record.
- The default retention age is 365 days; a site administrator can choose a different age. A lifted hold makes otherwise expired events eligible for the next cleanup run.
- Tamper-evident integrity evidence is enabled by default. Authorized retention purges remove expired event details but retain enough evidence for validation to recognize the purge as policy-authorized.
- Site and organization streams operate in parallel when an event matches both scopes; the organization destination never replaces or overrides the site destination.
- Delivery is at least once: retries can create duplicates, and stable event identifiers let receiving systems deduplicate them. Destination delivery failure does not erase or hide the stored event.
- Sensitive-field matching is based on configured field names and is case-insensitive at every nesting depth. Content-based secret discovery for values under unlisted field names is not included in this release.
- “Routine service-account actions” means non-privileged, non-security-impacting automated activity. Actions that change access, configuration, visibility, secrets, or retained data remain in scope.
- Organization administrators can manage their organization’s destination and query their organization’s events; site-wide configuration, retention, legal holds, service-account classification, redaction rules, and integrity validation require site-admin permission.
- Events include only request parameters and affected fields relevant to explaining the action; unrelated request bodies and secrets are not retained.
- The feature does not audit unauthenticated read traffic or provide SIEM analysis, saved queries, or anomaly detection.
