# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: Detached checkout  
**Created**: 2026-11-27  
**Status**: Draft  
**Input**: Audit Log & Compliance Streaming PRD, draft v0.5

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Investigate privileged activity (Priority: P1)

Site and organization admins can reconstruct who performed a privileged action, when it happened, and what changed. They can share scoped evidence with auditors.

**Why this priority**: Complete, confidential records support every investigation and compliance review.

**Independent Test**: Exercise privileged actions in two organizations and at the instance level, then search and export as each type of administrator.

**Acceptance Scenarios**:

1. **Given** audit is enabled, **when** a human, service account, token, or runner performs a covered action, **then** the event records its attributable identity, outcome, target, time, scope, and safe context. If the audit record cannot be durably captured, a covered privileged change must not succeed.
2. **Given** two organizations, **when** an org admin supplies another org or instance scope or reuses a page reference from another scope, **then** access is denied without disclosing event data or counts.
3. **Given** matching events across multiple pages and credentials in nested or unexpected inputs, **when** a site admin filters and exports the results, **then** each matching event appears once in the export and credentials are absent from stored and returned records.

### User Story 2 - Stream evidence to a SIEM (Priority: P2)

Site and org admins can forward their audit records to their respective SIEMs and see whether delivery is healthy.

**Why this priority**: Compliance teams need evidence in the systems they already monitor.

**Independent Test**: Configure both scopes against test receivers and interrupt one receiver before restoring it.

**Acceptance Scenarios**:

1. **Given** site and org destinations, **when** an org event and an instance-only event occur, **then** the site receiver gets both and the org receiver gets only its org's event.
2. **Given** an unavailable receiver, **when** delivery fails and Gitea restarts, **then** the admin sees degraded health and pending events are retried after recovery with unchanged event identifiers. Other receivers continue receiving events.
3. **Given** a destination forbidden by instance policy or presenting an invalid TLS identity, **when** an admin saves it or an existing destination is probed or contacted for delivery, **then** no event or destination credential is sent and the failure is visible to the corresponding admin.

### User Story 3 - Preserve evidence and verify integrity (Priority: P3)

Site admins can enforce retention, preserve records covered by legal holds, and verify that retained evidence has not been altered.

**Why this priority**: Auditors need to distinguish authorized expiry from evidence loss.

**Independent Test**: Create overlapping holds over aged events, run cleanup, lift the holds individually, and verify integrity before and after authorized purge and simulated record corruption.

**Acceptance Scenarios**:

1. **Given** expired records with and without active holds, **when** cleanup runs, **then** eligible unheld records expire and held records remain queryable until all matching holds are lifted.
2. **Given** integrity verification is enabled, **when** an admin verifies the log, **then** authorized expiry is distinguishable from unexplained insertion, changes, reordering or deletion, including removal of the newest records.
3. **Given** an admin changes retention, holds, redaction or streaming settings, **when** the change succeeds, **then** an attributable record identifies the change without exposing secret values. Application admins cannot directly edit or delete individual events.

### Edge Cases

- Recorded scope follows ownership at event time. Repository transfers produce separately scoped evidence for the source and destination, with each org entry limited to facts within that org's authorization.
- Missing source IP is represented as unavailable for operations with no network client. Deleted actors and targets remain attributable using stable historical identifiers.
- Current authorization applies to each page and to ongoing exports. Losing access stops further disclosure.
- Cleanup observes active holds at the time of purge. Pending deliveries survive ordinary retention cleanup until their retry window ends. Removing or replacing a destination cancels its pending deliveries with a visible, audited disposition. The replacement starts with new events.
- An enabled feature starts recording at activation. Integrity status distinguishes verified coverage, periods without verification, and unexplained changes.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: While enabled, Gitea MUST durably record privileged actions across authentication, repositories, organizations, packages, Actions, and site administration. Coverage includes authentication outcomes, credential and secret lifecycle changes, privilege and membership changes, repository creation, deletion, transfer and visibility changes, protected settings and refs, package publication and deletion, runner lifecycle, privileged workflow operations, and audit administration. Record successful actions and denied privileged requests, including requests whose actor cannot be identified. Service-account designation MUST be restricted to site admins and audited. All covered service-account activity remains in scope.
- **FR-002**: Each event MUST carry a stable event identifier, actor type and stable identity when known, action, outcome, target, UTC timestamp, source IP when available, event-time scope and safe context of relevant parameters and affected fields, including safe before and after values for changes. Token and runner identifiers MUST be non-secret. A privileged change MUST fail if its audit record cannot be captured durably.
- **FR-003**: Before persistence or transmission, Gitea MUST restrict context to fields and value types reviewed as safe for each event type. Unknown inputs and arbitrary free-form request data MUST be omitted. A mandatory baseline and site-configured additions MUST mask sensitive fields with `***` at any nesting depth. Credentials and secret-bearing values MUST be excluded or masked wherever they occur, including other event fields. Apply the same sanitized record to reads, exports, retries and delivery diagnostics. Destination authentication material MUST never appear in audit records.
- **FR-004**: Site admins MUST have instance-wide access with optional org selection. Org admins MUST have access only to events recorded for the authorized organization. Server-side scope and role checks MUST apply to queries, counts, pages, exports and management. The scope selector MUST reject unauthorized scopes. Ordinary members MUST be denied.
- **FR-005**: Queries MUST support combined time range, actor, action, target and scope filters, with stable ordering and pagination. Large exports MUST stream the same scoped, filtered results as NDJSON, with one sanitized event per line.
- **FR-006**: Site admins MUST be able to manage the site destination, retention, holds and redaction under **Admin → Audit**. Org admins MUST be able to query, export and manage their own destination under **Org → Audit**. Corresponding admin-only audit interfaces MUST be available under `/admin/audit/…` and `/orgs/{org}/audit/…`. Audit settings and their prior safe values MUST be traceable through attributable change events, including changes to integrity verification.
- **FR-007**: Each scope MUST support one destination. The site destination receives all events and each org destination receives only events visible to that org. HTTPS delivery uses NDJSON and TLS syslog uses RFC 5424. Both MUST validate the destination's TLS identity and support delivery authentication where offered by the receiver. Values MUST serialize safely as data, preserving sanitized content. Outbound policy MUST apply to configuration checks, resolved addresses, probes and every delivery attempt, including retries and any redirect targets. Only site operators may change instance network policy.
- **FR-008**: Delivery MUST batch events, keep pending work through restart and retry failures independently per destination for up to seven days from the first failed attempt. Retries may repeat events with the same ID. Periodic probes and delivery outcomes MUST show destination health, last success, pending work and terminal failures to the corresponding admin. HTTPS success requires acceptance by the receiver. TLS syslog health reports transport success, with downstream ingestion confirmation dependent on the receiver.
- **FR-009**: A site admin MUST be able to set retention age. Scheduled cleanup MUST purge records older than that age only when no active hold matches. Site admins MUST be able to place and lift holds by org, user or time range, including combinations where all criteria within a hold must match. A user hold matches an event with that user as actor, attributable owner of the acting credential, or target. Holds apply to existing and future matching events until lifted.
- **FR-010**: Audit records MUST be append-only through application interfaces, including for site admins. When enabled, tamper-evidence MUST link events and support on-demand verification by site admins against integrity evidence protected from the privileges used for ordinary audit administration and record storage. Verification MUST report coverage and detect unexplained changes, insertion, reordering and missing events, including tail removal, while recognizing authorized retention purges. Purge evidence MUST survive removal of the affected records and contain no protected event payload.
- **FR-011**: The 1.29 release MUST ship with `[audit] COMPLIANCE = false`. Enabling it starts capture and permits compliance audit access and configuration. Disabling it requires instance operator control, stops capture and delivery, and preserves recorded evidence and active holds. Re-enabling MUST make the capture gap visible.
- **FR-012**: Site admins MUST be able to monitor aggregate daily event volume, query usage, delivery success and retention and hold coverage. Org admins may see delivery health only for their own destination.

### Key Entities *(include if feature involves data)*

- **Audit event** — Sanitized evidence of an action and outcome with stable identity, attribution, scope and context.
- **Stream destination** — Authorized receiver with protocol, scope, authentication settings, delivery status and pending events.
- **Retention policy** — Instance-wide age limit for eligible records.
- **Legal hold** — Active or lifted preservation directive with match criteria and attributable change history.
- **Integrity evidence** — Protected verification history covering event order, capture coverage and authorized purges.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every action in the 1.29 privileged-action acceptance inventory yields attributable evidence, including automated and denied actions. Release review finds zero scope, credential disclosure or silent evidence-loss failures in the acceptance suite.
- **SC-002**: With one million retained events and ten concurrent readers in the pilot workload, at least 95% of filtered first pages are returned within two seconds. A 100,000-event export delivers its first record within five seconds and returns all matches exactly once.
- **SC-003**: In a pilot with a healthy receiver and 10 events per second, at least 99% arrive within one minute. After a 30-minute outage, every queued event arrives within ten minutes of recovery in the same workload.
- **SC-004**: Cleanup preserves every held record and removes every eligible expired record in the test dataset. Verification detects every simulated unauthorized edit, insertion, reorder and deletion within verified coverage and reports zero authorized purges as unexplained.
- **SC-005**: At least four of five pilot admins complete a scoped investigation and export on their first attempt without support.

## Assumptions

- Default retention is **180 days**, informed by [GitHub enterprise audit history](https://docs.github.com/en/enterprise-cloud%40latest/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/accessing-the-audit-log-for-your-enterprise).
- Integrity verification is **on by default** when compliance audit is enabled. Turning it off requires operator control and leaves a visible gap. The threat model includes malicious Gitea admins and unauthorized changes to the event store. Verification depends on trusted evidence outside the authority that can alter that store. A party with control over both can invalidate the guarantee.
- Org delivery is **additive** to site delivery. Stable identifiers allow receivers to deduplicate retries. [GitLab instance and group streaming prior art](https://docs.gitlab.com/security/security_telemetry/)
- Completeness and confidentiality take precedence over the PRD's routine service-account exclusion and raw-field serialization. Service-account status provides an attribution label. Only safe context is retained, including for audit configuration events.
- Organization controls cover the org's destination and audit reads. Site retention, holds, the baseline redaction policy and instance network policy apply across organizations. Holds govern Gitea's retained evidence. External receivers enforce their own retention.
- Delivery starts with new events and assumes policy-permitted, trusted receivers. The seven-day retry window, event-time scope, hold matching and pilot performance targets are initial release defaults. A healthy receiver in the recovery test can accept the backlog alongside new traffic.
- 1.29 covers the privileged-action families above and a pilot SIEM rollout. Historical backfill, unauthenticated reads, full SIEM functionality and application performance monitoring are out of scope. Saved queries, anomaly hints and additional event types remain follow-up work.
