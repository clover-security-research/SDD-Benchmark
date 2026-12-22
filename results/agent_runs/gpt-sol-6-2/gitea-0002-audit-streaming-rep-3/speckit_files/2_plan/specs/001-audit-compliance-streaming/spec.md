# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: Detached at `23836eb610`

**Created**: 2026-11-27

**Status**: Draft

**Input**: Audit Log & Compliance Streaming PRD, draft v0.5

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Investigate privileged activity (Priority: P1)

As a site or organization administrator, I can establish who performed a privileged action, what changed, and when, and export the evidence I am authorized to see.

**Why this priority**: Reliable, confidential records are the basis for incident investigation and compliance review.

**Independent Test**: Perform representative privileged actions across two organizations and at instance scope, then investigate using each administrative role.

**Acceptance Scenarios**

1. Given actions across the supported subsystems, including automation and a failed privileged attempt, when a site administrator searches by time, actor, action, and target, then every matching action appears with its attribution, outcome, and safe context across pages and in the export.
2. Given two organizations and an instance-wide event, when an org administrator requests the other organization or instance scope through a query or export, then access is denied. Filtering, counts, and pagination reveal only the authorized organization's records.
3. Given credentials in nested parameters, old and new values, or a free-text field, when an event is captured, queried, exported, or delivered, then no credential appears in any representation. Safe investigation details remain available.
4. Given audit capture is required but unavailable, when a privileged change is attempted, then it cannot complete without a durable record and the capture failure is surfaced.

### User Story 2 - Deliver audit records to a SIEM (Priority: P1)

As a site or organization administrator, I can send audit records to my authorized SIEM and see when delivery is impaired.

**Why this priority**: Compliance teams need a continuous feed for centralized investigations.

**Independent Test**: Use site and org receivers, cause a receiver outage and a service restart, and verify routing, backlog recovery, and health status.

**Acceptance Scenarios**

1. Given a site stream and one org stream, when actions occur in both organizations and at instance scope, then the site receives all events and the org receives only its events, using the configured format over authenticated transport where supported.
2. Given a temporary outage followed by recovery, when the sender restarts with pending deliveries, then it shows degraded health during the outage and delivers the backlog after recovery, with stable identifiers on retries.
3. Given a destination disallowed by instance policy at configuration or connection time, when an administrator saves it or a probe or delivery would reach it, then the prohibited connection is blocked and the failure is visible within that administrator's scope.

### User Story 3 - Preserve evidence and verify integrity (Priority: P1)

As a site administrator, I can apply retention, preserve records under legal hold, and verify that retained evidence has not been changed.

**Why this priority**: Evidence must survive preservation orders and reveal unauthorized changes.

**Independent Test**: Age records past retention, apply overlapping holds, run cleanup, and verify retained history before and after controlled corruption.

**Acceptance Scenarios**

1. Given expired records and overlapping holds, when cleanup runs, then only unheld records are eligible. Releasing one hold leaves records covered by another hold protected.
2. Given an authorized purge, when a site administrator verifies integrity, then the report distinguishes that purge from missing evidence. Editing, inserting, reordering, truncating, or removing retained records without authorization produces an integrity failure when checked against trusted evidence.
3. Given an administrator changes retention, holds, streaming, redaction, verification settings, or service-account classification, when the change is applied, then the change is attributable and its safe prior and new state can be investigated.

### Edge Cases

- Renaming, deleting, or transferring an actor or target preserves historical attribution and scope. A transfer is visible to each affected organization only as its own scoped activity.
- A missing or indeterminate org association is visible to site administrators only. A missing source IP is explicitly unavailable.
- A hold acknowledged before cleanup removes a matching record protects that record. A new hold applies to available evidence and cannot recover purged records.
- Destination health checks carry no audit records. Disabling or replacing a destination stops delivery to the previous endpoint and makes any undelivered backlog disposition visible.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: When enabled, record privileged actions and security-relevant attempts across authentication, repositories, organizations, packages, Actions, and instance administration. Coverage includes privileged sign-ins and authentication configuration, credential and secret lifecycle, access and membership changes, repository visibility and lifecycle, package publication and deletion, workflow and runner administration, and instance and audit configuration. Capture outcomes including denied privileged attempts where observable.
- **FR-002**: Each event MUST have a stable event identifier, actor type and identity, action, affected target, UTC timestamp, source IP when available, outcome, scope, and safe context showing relevant parameters and affected fields, including safe old and new values. Attribute user, token, runner, service account, and system actions without recording credential material. Record unknown attribution explicitly where identity cannot be established.
- **FR-003**: Every privileged action MUST remain auditable regardless of service-account classification. Site administrators MAY classify accounts for investigation, and readers MAY filter routine automation from a view while retaining the complete record and stream. A privileged change MUST either yield durable audit evidence or fail with a visible error. Capture failures for attempts that cannot be rolled back MUST be surfaced.
- **FR-004**: Before persistence, delivery, export, or diagnostic output, retain only context approved for the event type and safe to disclose. Mask credential material and values of built-in and site-configured sensitive fields with `***` wherever they occur, including nested arrays and objects, alternate key casing, and before/after values. Omit opaque or unrestricted content whose safety cannot be established. Site customization may extend mandatory protections. Changes apply prospectively.
- **FR-005**: Site administrators MUST be able to select all events across the instance or an individual organization. Org administrators MUST be limited to their own organization. Enforce current permissions and event scope server-side across Audit views, programmatic access, query, pagination, export, and stream management. Requested scope and filters cannot grant access.
- **FR-006**: Authorized readers MUST be able to combine time range, actor, action, target, and scope filters, paginate in stable order, and stream a complete filtered NDJSON export without a page-size limit. Audit query results MUST support NDJSON serialization. Equivalent authorized queries and exports over the same records yield the same event set and redaction.
- **FR-007**: Admin → Audit MUST provide site administrators with instance queries and controls for the site destination, retention, holds, sensitive fields, and integrity validation. Org → Audit MUST provide org administrators with scoped queries and their organization's destination controls. Corresponding programmatic capabilities MUST be available under the admin and organization audit namespaces in the PRD.
- **FR-008**: Each site and each organization MAY configure one destination. The site stream receives every event and org streams independently receive only events authorized for their scope at event time. Each destination MUST support HTTPS with NDJSON or TLS syslog with RFC 5424 messages, authenticated delivery where supported, certificate validation, and format-safe encoding of sanitized values.
- **FR-009**: Site network policy MUST apply to destination configuration, every connection, and periodic health probes, including resolved addresses and any redirect target. Org administrators cannot override policy. Failed policy checks MUST prevent transmission and surface a scoped diagnostic without disclosing credentials.
- **FR-010**: Delivery MUST batch events, retry transient failures, and preserve pending deliveries across restarts. Each destination MUST expose health, backlog and failures independently. Events MAY be delivered more than once with the same identifier. Terminal failures and any permanently undelivered records MUST be visible. Cleanup MUST preserve pending records until delivery succeeds or the failure is explicitly recorded as terminal.
- **FR-011**: Site administrators MUST be able to set instance retention age and create or lift holds for organization, actor user, and time range, individually or combined. Combined selectors match by intersection and any matching active hold prevents purge. Scheduled cleanup MUST purge eligible records older than the configured age, with accountable evidence of each purge.
- **FR-012**: Records MUST be append-oriented and immutable through audit management, including for site admins. Automatic purge under audited retention rules is the supported removal path. Audit policy changes MUST be recorded durably before taking effect. Turning compliance off MUST preserve existing evidence and held records.
- **FR-013**: The optional hash chain MUST be enabled by default when compliance is enabled. A site administrator MUST be able to verify retained history on demand against trusted integrity evidence protected from modification by administrators whose actions are audited. Verification MUST report validity, gaps or edits, authorized removals, and periods for which verification is unavailable. Disabling and re-enabling verification MUST leave an auditable boundary.
- **FR-014**: Site administrators MUST be able to review events per day, query usage, delivery success and failure, retention cleanup, and hold coverage without exposing sensitive event values.
- **FR-015**: Version 1.29 MUST ship with `[audit] COMPLIANCE = false` by default and support opt-in SIEM dogfooding. A full SIEM, application performance monitoring, unauthenticated read traffic, saved queries, anomaly hints, and post-1.29 event expansion are outside this release.

### Key Entities

- **Audit event** — Attributable activity with stable identity, historical scope, outcome, and sanitized context.
- **Stream destination and delivery status** — Scope, connection and format settings, health, and pending or failed delivery evidence.
- **Retention policy and legal hold** — Record age threshold and active preservation criteria.
- **Redaction policy** — Mandatory protections and additive site-defined sensitive fields.
- **Integrity evidence and verification report** — Evidence for validating the history and distinguishing authorized purge from unaccounted changes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every privileged action in the release acceptance inventory has a durable attributable record or a visible failure that prevents the change. The inventory covers all six subsystems and human and automated actors.
- **SC-002**: Security review observes zero credential disclosures, cross-scope disclosures, and successful prohibited outbound connections across the agreed acceptance cases.
- **SC-003**: In a pilot exercise with 100,000 retained events, at least 95% of representative searches return their first page within two seconds. At least 9 of 10 pilot administrators can find and export a specified event in under five minutes without assistance.
- **SC-004**: At 10 events per second, at least 99% of eligible events reach healthy pilot receivers within 60 seconds. After a five-minute receiver outage, all pending events reach the recovered receiver within ten minutes, allowing identifiable duplicates.
- **SC-005**: In acceptance trials, no held records are purged, every eligible record is removed by the next successful cleanup, and verification detects every seeded unauthorized change while recognizing every authorized purge.

## Assumptions

- Default local retention is 180 days, using GitHub's web audit retention as prior art. [GitHub enterprise audit log](https://docs.github.com/en/enterprise-cloud@latest/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/accessing-the-audit-log-for-your-enterprise)
- Site and org streams run in parallel. The site feed retains full coverage when an org enables a stream. Stable event IDs support deduplication, consistent with GitLab's scope and delivery model. [GitLab instance streaming](https://docs.gitlab.com/administration/compliance/audit_event_streaming/) · [GitLab group streaming](https://docs.gitlab.com/user/compliance/audit_event_streaming/)
- Integrity verification defaults on. The threat model includes malicious Gitea admins and unauthorized changes to application audit storage. Verification depends on a trust boundary that separates audit administration from custody of integrity evidence. Compromise of that trust boundary is outside the guarantee.
- Completeness takes precedence over service-account exclusion. Confidentiality takes precedence over verbatim parameter capture or serialization. Site-controlled sensitive-field rules apply to both site and org activity.
- Collection starts at enablement with no historical backfill. Destinations start with new events, and external copies are governed by the receiving system's retention and hold controls.
- The pilot workload and usability targets are acceptance assumptions pending production measurements.
