# Feature Specification: Audit Log and Compliance Streaming

**Feature Branch**: `001-audit-log-streaming`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "PRD: Audit Log & Compliance Streaming"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Investigate privileged activity (Priority: P1)

A site administrator or organization administrator searches a queryable audit history to understand who performed a privileged action, what it affected, and when it happened. Site administrators can search the whole instance; organization administrators can search only their organization. Investigators can filter by time, actor, action, target, and scope, then page through results or export them.

**Why this priority**: A useful, scoped record of privileged activity is the foundation for investigations and compliance evidence.

**Independent Test**: Perform a privileged change, then find its event with filters as a site administrator and as an organization administrator. Confirm the organization administrator cannot retrieve events outside their organization.

**Acceptance Scenarios**:

1. **Given** a privileged action in an organization, **When** a site administrator searches by its actor, action, target, or time range, **Then** the matching event appears with its actor, action, target, timestamp, source address, outcome, scope, and relevant context.
2. **Given** an organization administrator and events for multiple organizations, **When** they query the instance or another organization, **Then** no events outside their authorized organization are returned or exposed in export results.
3. **Given** more matching events than fit on one page, **When** an authorized reader requests the next page or an NDJSON export, **Then** the remaining matching events are available without omissions caused by pagination.
4. **Given** an action that changes a setting, **When** an investigator opens its event, **Then** the event identifies the affected field and its prior and resulting values where applicable, with sensitive values redacted.
5. **Given** the published list of privileged actions covered in the initial release, **When** each action is completed or denied, **Then** an attributable event for it can be found in the audit history.
6. **Given** an actor or target has since been renamed, disabled, or removed, **When** an investigator queries its older event, **Then** the event still identifies it as it was known when the action occurred.
7. **Given** an authorized reader uses either the web interface or programmatic interface, **When** they submit the same filters, **Then** both return the same authorized event set.

---

### User Story 2 - Send events to a SIEM (Priority: P1)

A site administrator or organization administrator configures a trusted destination so the appropriate audit events reach the organization's SIEM promptly. The administrator can see whether delivery is healthy and whether events are waiting after a destination failure.

**Why this priority**: Compliance and incident-response teams need Gitea activity in their existing monitoring service, including when a local investigator is not signed in.

**Independent Test**: Configure an HTTPS or TLS syslog destination, perform a privileged action, and confirm a correctly formatted, redacted event arrives. Make the destination temporarily unavailable and confirm delivery is retried and health is visible.

**Acceptance Scenarios**:

1. **Given** an active site destination, **When** an instance or organization event is recorded, **Then** the destination receives it in the configured standard format after sensitive values are redacted.
2. **Given** an active organization destination, **When** an event belongs to that organization, **Then** that destination receives the event and receives no unrelated organization events.
3. **Given** both a site destination and an organization destination, **When** an event belongs to that organization, **Then** each destination receives its configured copy.
4. **Given** a destination temporarily fails, **When** delivery is retried, **Then** the event remains available for delivery and the destination's degraded health is visible until delivery recovers or an administrator resolves it.
5. **Given** a destination that violates instance outbound network policy or lacks the required secure transport, **When** an administrator attempts to configure or use it, **Then** it is rejected or blocked and no event is sent to it.
6. **Given** delivery is retried or an event is sent to both site and organization destinations, **When** a recipient receives the event, **Then** its stable event identity lets the recipient recognize another delivery of the same event.

---

### User Story 3 - Preserve and verify audit evidence (Priority: P2)

A site administrator sets the period for retaining audit records and places or lifts legal holds for an organization, user, or time range. The administrator can ask for an integrity check and review whether the stored event sequence appears complete and unchanged.

**Why this priority**: Compliance investigations need evidence to remain available for the required period and need a way to detect tampering or gaps.

**Independent Test**: Set a retention period, place a hold over records that would otherwise expire, run cleanup, and verify held records remain. Validate an intact event sequence, then verify the checker reports an intentionally altered or missing event.

**Acceptance Scenarios**:

1. **Given** records older than the configured retention age and no matching hold, **When** retention cleanup runs, **Then** those records are removed from the queryable audit history.
2. **Given** records that match an active legal hold, **When** they exceed the retention age and cleanup runs, **Then** they remain available until the hold is lifted.
3. **Given** an administrator places or lifts a hold or changes retention, **When** the change is completed, **Then** the change itself is recorded in the audit history with the responsible actor and scope.
4. **Given** an intact audit history, **When** an administrator requests integrity validation, **Then** the result reports a valid sequence; when a stored event has been altered, removed, or reordered, **Then** validation reports a detectable integrity failure.

---

### User Story 4 - Manage audit scope and confidentiality (Priority: P2)

Site and organization administrators manage the audit controls available to their scope. Sensitive values are removed before events are stored or sent, and routine service-account activity is handled according to an explicit policy without hiding privileged activity.

**Why this priority**: Audit data is itself sensitive. It must be safe to store and share, and administrators need clear control over who can read or change it.

**Independent Test**: Configure sensitive field names, generate events whose nested context contains those fields, and confirm stored, queried, and streamed forms contain only the redaction marker. Mark a service account and confirm routine activity is excluded while privileged activity and the designation change remain recorded.

**Acceptance Scenarios**:

1. **Given** a sensitive-field policy, **When** an event contains a matching field at any nesting level, **Then** its value is replaced with `***` before storage, query, export, or streaming.
2. **Given** an organization administrator, **When** they manage organization audit settings, **Then** they can manage only their organization's destination and cannot change instance-wide retention, holds, redaction, or access settings.
3. **Given** an account is marked as a service account, **When** it performs a routine non-privileged action, **Then** that action is excluded under the stated policy; when it performs a privileged action or its service-account designation changes, **Then** the action is recorded.
4. **Given** a change to a stream destination, redaction policy, hold, retention setting, integrity setting, or service-account designation, **When** the change succeeds, **Then** an audit event records who changed it and when, without exposing credentials.
5. **Given** the initial release has not been enabled by an operator, **When** an administrator opens the audit management area, **Then** the feature is shown as inactive and does not claim that compliance audit functions are running.

### Edge Cases

- A hold may match records by more than one attribute, such as an organization and time range; any active matching hold exempts the record from retention cleanup.
- When a hold is lifted, records already older than the retention age become eligible for the next cleanup run.
- A destination may accept an event and fail before confirming delivery; retries may deliver a duplicate, so each event has a stable identity that lets recipients recognize duplicates.
- A site destination receives organization events even when that organization also has its own destination; the organization destination receives only its own organization's events.
- A sensitive field may appear inside nested event context or under different letter casing; the configured sensitive-field names are matched without regard to case at every nesting level.
- A deleted, renamed, or disabled actor may still appear in historical events; the event retains enough identity information to attribute the action at the time it occurred.
- If the integrity check finds a gap or mismatch, administrators can still query unaffected records, and the failure remains visible until addressed.
- The system does not audit unauthenticated read traffic, consistent with the stated non-goals.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST publish the privileged actions covered in the initial release and record every such action in the supported authentication, repository, organization, package, actions, and administration areas, including actions performed by users, tokens, and runners. The event MUST identify the action outcome so successful and denied or failed privileged attempts can be distinguished.
- **FR-002**: Each event MUST include the actor, action, target, timestamp, source address, and organization or instance scope. It MUST include relevant request parameters and affected fields, including before-and-after values when a change makes them available.
- **FR-003**: The event record MUST preserve the actor and target identity as they were known when the action occurred, even if the related account or resource is later renamed, disabled, or removed.
- **FR-004**: Authorized readers MUST be able to use the web interface or a programmatic interface to filter events by time range, actor, action, target, and scope, and page through matching results.
- **FR-005**: Site administrators MUST be able to query instance-wide and organization events. Organization administrators MUST be limited to events belonging to their own organization, including through exports and all other read paths.
- **FR-006**: Authorized readers MUST be able to export matching events as newline-delimited JSON (NDJSON). Stream destinations MUST support NDJSON over HTTPS and RFC 5424 over TLS syslog.
- **FR-007**: Site administrators MUST be able to configure an instance-wide stream destination. Organization administrators MUST be able to configure a destination for their organization's events. Each destination MUST support batching, retries after temporary failures, and periodic delivery-health checks.
- **FR-008**: When both a site destination and an organization destination apply, each MUST receive its configured events. Delivery health and failures MUST be visible to the administrator responsible for that destination.
- **FR-009**: Outbound delivery MUST use secure transport and authentication where supported by the destination. It MUST comply with the instance's outbound network policy.
- **FR-010**: The system MUST redact values whose field names match the configured sensitive-field list before storing, querying, exporting, or streaming events. Matching MUST include nested fields and be case-insensitive. The default list MUST include common password, token, secret, and private-key field names.
- **FR-011**: The system MUST maintain tamper-evident integrity evidence for the event sequence by default and provide a site-administrator action to validate it. Validation MUST report detected missing, changed, or reordered records. Disabling integrity validation MUST be an explicit, audited site-administrator change.
- **FR-012**: Site administrators MUST be able to set a retention age. Cleanup MUST remove only records older than that age which are not covered by an active legal hold.
- **FR-013**: Site administrators MUST be able to place and lift legal holds scoped to an organization, user, or time range. Every matching active hold MUST exempt an event from cleanup.
- **FR-014**: Changes to retention, legal holds, destinations, sensitive-field policy, integrity settings, and service-account status MUST themselves be audited.
- **FR-015**: Site administrators MUST manage instance-wide audit settings, and organization administrators MUST manage only the destination for their own organization. All read and management permissions MUST be enforced on the server.
- **FR-016**: A site administrator MUST be able to designate and remove service-account status. Routine non-privileged service-account activity MUST be excluded; privileged service-account actions and service-account status changes MUST always be recorded.
- **FR-017**: The feature MUST be opt-in for the initial release. When disabled, it MUST not claim that the compliance audit history, streaming, retention, hold, or integrity functions are active.
- **FR-018**: Each event MUST have a stable identity that remains the same when delivery is retried or sent to more than one destination.

### Key Entities *(include if feature involves data)*

- **Audit event**: An attributable record of a privileged action, its target, scope, time, outcome, source address, and relevant context.
- **Audit scope**: The instance or organization boundary used to control event visibility and destination routing.
- **Stream destination**: A site-wide or organization-specific receiver, with format, secure transport, delivery status, and configuration owner.
- **Retention policy**: The site-wide age after which unheld audit events may be removed.
- **Legal hold**: A site-administered exemption for events matching an organization, user, or time range.
- **Sensitive-field policy**: The configurable set of field names whose values are replaced before event storage or delivery.
- **Service-account designation**: An administrative status that controls exclusion of routine non-privileged account activity.
- **Integrity status**: The result of checking whether the recorded event sequence has detectable gaps or changes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every privileged action in the release event catalogue is searchable with the actor, action, target, and timestamp within 5 seconds of completion.
- **SC-002**: 100% of values under configured sensitive-field names are replaced with `***` in stored records, query results, exports, and delivered events.
- **SC-003**: 100% of cross-organization read attempts by an organization administrator return no events or event details outside that administrator's organization.
- **SC-004**: At least 95% of events reach a healthy configured destination within 60 seconds of being recorded.
- **SC-005**: 100% of events covered by an active legal hold remain available after retention cleanup, while expired unheld events are removed by the next cleanup run.
- **SC-006**: Integrity validation identifies every tested alteration, deletion, or reordering of an event in the checked sequence.
- **SC-007**: At least 90% of pilot administrators can complete a filtered search and export, configure a destination, and place and lift a hold without assistance.

## Assumptions

- The initial release records new events from the time the feature is enabled; it does not backfill older activity from existing logs.
- The default retention age is 365 days. Site administrators can change it; active holds take precedence over age-based cleanup.
- Integrity evidence is enabled by default. A site administrator may disable it only through an explicit audited change, and the current integrity status remains visible.
- Site and organization destinations receive events independently: the site destination receives the full instance stream, while an organization destination receives only that organization's subset. An event in both scopes is delivered to both.
- “Routine service-account activity” means non-privileged actions. Privileged actions and changes to service-account status remain in the audit history to preserve privileged-action coverage.
- The product protects records from editing and deletion through normal product controls. Integrity validation detects changes that invalidate the recorded evidence; an independently retained SIEM copy can provide a separate reference if the local store is tampered with.
- The feature is introduced behind an operator-controlled opt-in for the initial release, as described in the rollout plan.
- SIEM delivery depends on an administrator configuring a reachable destination that accepts the selected secure format and transport; recipients may receive duplicate deliveries and can use event identity to recognize them.
- Query and management surfaces are available to signed-in site or organization administrators according to their scope; unauthenticated read traffic remains outside this feature.
