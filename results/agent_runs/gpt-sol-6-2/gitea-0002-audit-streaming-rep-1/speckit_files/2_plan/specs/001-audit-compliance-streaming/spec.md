# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: Detached checkout

**Created**: 2026-11-29

**Status**: Draft

**Input**: Audit Log & Compliance Streaming PRD v0.5 for Gitea 1.29

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Investigate privileged activity (Priority: P1)

As a site or organization administrator, I want to find and export attributable audit records so I can reconstruct changes and provide evidence to auditors.

**Why this priority**. Investigation requires complete, confidential evidence with consistent access controls.

**Independent Test**. Perform privileged actions across two organizations and the instance, then query and export as administrators and as a regular user.

**Acceptance Scenarios**

1. **Given** privileged operations across the covered subsystems by users, service accounts, tokens and runners, **when** a site administrator searches by time, actor, action and target, **then** each matching operation has an attributable record with its outcome and safe change details.
2. **Given** events from multiple organizations and the instance, **when** an organization administrator pages through or exports results, **then** only records scoped to their organization are returned. Requests for other scopes are denied. A regular user is denied audit access.
3. **Given** credentials in nested fields, arrays or unexpected parameters, **when** an event is recorded, queried, exported or streamed, **then** confidential values are absent and permitted details remain usable.

### User Story 2 - Retain and verify audit evidence (Priority: P1)

As a site administrator, I want to preserve records under legal hold and verify their integrity so I can account for changes and authorized deletions.

**Why this priority**. Evidence must survive routine cleanup and attempted tampering.

**Independent Test**. Apply overlapping holds to aged records, run cleanup, lift holds, and verify integrity before and after a controlled modification of stored evidence.

**Acceptance Scenarios**

1. **Given** expired held and unheld records, **when** cleanup runs, **then** it purges only the unheld records. After the last matching hold is lifted, the next cleanup purges newly eligible records.
2. **Given** integrity verification is enabled, **when** an administrator verifies records after authorized cleanup, **then** verification succeeds. If a protected record is edited, forged or removed, including at the end of the log, verification reports the affected range or an unverifiable history.
3. **Given** an attempted audit-record edit or deletion through the application, **when** even a site administrator submits it, **then** the operation is denied. Authorized changes to audit controls produce protected audit events.

### User Story 3 - Forward evidence to a SIEM (Priority: P2)

As an administrator, I want to deliver audit events to a SIEM within my scope and see delivery health so I can investigate centrally and recover from interruptions.

**Why this priority**. Streaming makes the evidence available to existing compliance operations.

**Independent Test**. Configure instance and organization destinations, interrupt one receiver, and observe routing, health and recovery.

**Acceptance Scenarios**

1. **Given** both destinations are active, **when** an organization event occurs, **then** both receive it with the same stable event ID. Instance-only and other organizations' events reach only their eligible destinations.
2. **Given** a receiver is temporarily unavailable, **when** events accumulate and delivery resumes, **then** the backlog is retried, any repeated copies retain their IDs, and health reflects recovery.
3. **Given** a prohibited destination or a destination that becomes prohibited after configuration, **when** delivery or health probing would contact it, **then** no connection is made to the prohibited address and the administrator sees the failure.
4. **Given** permitted HTTPS and TLS syslog receivers, **when** each receives events, **then** it can read the specified format and the configured authentication is applied.

### Edge Cases

- A repository transfer produces scope-safe records for each affected organization. Previously recorded events keep their original scope.
- If durable audit recording is unavailable, privileged mutations fail before taking effect. Privileged access that depends on recording is denied until recording recovers.
- Cleanup respects every active matching hold, including a hold placed before the purge takes effect. Pending delivery survives local retention cleanup.
- An in-progress export stops returning records when the caller loses permission. New events do not move records between pages of an existing result set.
- If integrity evidence is missing or verification cannot finish, the administrator sees an inconclusive or failed result with the affected coverage.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**. While enabled, maintain an append-only record of privileged actions across authentication, repositories, organizations, packages, Actions and site administration. Cover privileged changes and sensitive administrative access, including denied or failed privileged attempts. Publish the event catalog with actions, scopes and outcomes. Treat any uncovered privileged action as a coverage defect.
- **FR-002**. Record a stable event ID, attributed actor and actor type, action, target, UTC timestamp, source IP when available, event-time scope and outcome. Context reports relevant permitted inputs and changed fields, including safe old and new values. Use a non-secret credential identifier for token attribution and explicitly represent unavailable source information.
- **FR-003**. Exclude secrets, tokens and credentials from every audit output, including persistence, pending deliveries, queries, exports, diagnostics and streams. Replace sensitive-field values with `***` at every nesting level. Enforce built-in redaction rules and a site-managed additive list. Include only explicitly permitted, validated context values and omit or mask fields whose safety cannot be established, including unstructured input. Preserve safe values with format-appropriate escaping and one event per serialized record.
- **FR-004**. Enforce scope server-side for queries, exports and management. Site administrators can select the entire instance or an organization. Organization administrators can select only their own organization's events and manage only that organization's destination. Reject unauthorized scopes and requests from users lacking the required role.
- **FR-005**. Expose paginated queries with combinable time range, actor, action, target and scope filters, deterministic ordering and consistent continuation. Support streamed newline-delimited JSON (NDJSON) exports using the same filters and authorization. An interrupted export is identifiable as incomplete.
- **FR-006**. Provide management in Admin → Audit and Org → Audit, with corresponding audit APIs under `/admin/audit/…` and `/orgs/{org}/audit/…`. Restrict instance controls, integrity verification and service-account designation to site administrators.
- **FR-007**. Let site administrators set a retention age and enforce it through scheduled cleanup. Let them create and lift holds by organization, user or time range, with optional combined criteria. A record is protected while any matching hold is active. Show active holds and the effective retention policy.
- **FR-008**. Protect records against direct changes and manual deletion through Gitea. Record audit queries and exports and changes to retention, holds, destinations, redaction, integrity settings and service-account designations, including actor, scope, outcome and safe change details. Reject privileged mutations if they cannot be durably recorded.
- **FR-009**. Offer on-demand site-admin verification of an optional event hash chain. Enabled verification uses trusted integrity evidence outside the control of ordinary Gitea administrators and independent of the live audit store. Detect forged, modified, missing or reordered records within protected coverage, including lost trailing records and rollback. Account for authorized retention deletions and report the periods covered and any gaps in coverage.
- **FR-010**. Support one destination per instance and one per organization. Send new eligible events independently to every applicable active destination. Deliver HTTPS batches as NDJSON and TLS syslog as RFC 5424 messages with safely serialized event fields. Validate server identity, require TLS and support authentication where the destination supports it.
- **FR-011**. Enforce the site outbound network policy for every destination, delivery, retry, and health probe, including the resolved address and any redirect target. An organization administrator cannot override instance policy. Destination credentials are write-only in management and excluded from audit content. Health information visible to organization administrators is confined to their own stream and excludes response bodies and confidential connection details.
- **FR-012**. Batch and retry deliveries independently per destination. Retain pending deliveries across restarts and transient failures. Expose periodic health results, backlog and outstanding delivery failures. Retried copies retain the event ID. Changing a destination starts a new delivery stream for future events. Outstanding deliveries cannot be silently dropped or automatically sent to the replacement endpoint. An authorized cancellation is visible and audited.
- **FR-013**. Allow site administrators to label service accounts and retain the label as audit classification. Apply the same capture rules to service accounts, humans, tokens and runners.
- **FR-014**. Ship the 1.29 feature disabled by default under `[audit] COMPLIANCE = false`. When enabled, report daily event volume, delivery successes and failures, query and export usage, and retention and hold coverage to site administrators. Pilot against an external SIEM before broad rollout. Later event types, saved queries, anomaly hints, SIEM analysis, performance monitoring and unauthenticated read traffic are outside this release.

### Key Entities *(include if feature involves data)*

- **Audit event**. Attributed action, target, outcome, timestamp, source, event-time scope and redacted context.
- **Stream destination**. Scope, endpoint, transport, authentication, health and delivery state.
- **Retention policy and legal hold**. Age-based cleanup rule and an independently managed exemption with matching criteria and history.
- **Redaction policy**. Built-in protections and administrator-managed sensitive-field additions.
- **Integrity evidence**. Verification coverage and evidence of record order and authorized expiry.
- **Service-account designation**. Audited classification associated with an account.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**. In release acceptance, 100% of exercised privileged actions in the published 1.29 catalog produce durable, attributable events with the expected outcome across supported actor types.
- **SC-002**. The release acceptance suite finds zero exposed seeded credentials and zero out-of-scope records across queries, exports, retained audit data and stream payloads.
- **SC-003**. At least 90% of pilot administrators locate and export evidence for a specified organization and incident within five minutes on their first attempt.
- **SC-004**. In a pilot workload of 10,000 events per day, 95% reach a healthy receiver within one minute. Following a ten-minute receiver outage at that rate, all pending events reach the recovered receiver within ten minutes, with stable IDs for any repeats.
- **SC-005**. At the next scheduled cleanup, all expired and unheld test records are purged and all held records remain. With integrity protection active, verification detects all seeded edits, forgeries, gaps and rollbacks and accepts authorized purges.
- **SC-006**. Release acceptance records zero completeness, confidentiality, access-scope or evidence-integrity defects in the exercised scenarios.

## Assumptions

- Retention defaults to 180 days from the event timestamp, with daily cleanup. Holds take precedence until explicitly lifted. User holds match the audited actor's account or a user who is the target, including actions attributed through that account's credentials. Combined hold criteria are conjunctive.
- Integrity verification is on by default when compliance auditing is enabled. The operator must establish an independently controlled trust reference before reporting verified coverage. Optional disablement is audited and appears as a coverage gap. Gitea site-admin authority is within the threat model. The integrity guarantee depends on independent control of the trust reference and does not extend to simultaneous compromise of that reference and the live store.
- Instance and organization streaming are additive. A newly enabled destination starts with new events, and outstanding records remain assigned to their original destination. Delivery is at least once and depends on receiver availability and the outbound policy. The receiver owns its downstream retention and hold controls.
- The completeness goal takes precedence over the PRD's routine service-account exclusion. Service-account labeling supports classification without suppressing evidence.
- The confidentiality goal takes precedence over verbatim serialization and raw request capture. Permitted values preserve their meaning after redaction and encoding. Event coverage begins at enablement. Historical events are outside the import scope.
- Compliance staff use authorized administrator access or receive an authorized export. No separate auditor role is introduced in 1.29.
- The 180-day default uses GitHub's documented enterprise web-event retention as a comparison. Scoped destinations and retry identifiers follow the operating patterns documented by GitLab. [GitHub enterprise audit retention](https://docs.github.com/en/enterprise-cloud@latest/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/accessing-the-audit-log-for-your-enterprise) · [GitLab instance streaming](https://docs.gitlab.com/administration/compliance/audit_event_streaming/) · [GitLab group streaming](https://docs.gitlab.com/user/compliance/audit_event_streaming/)
