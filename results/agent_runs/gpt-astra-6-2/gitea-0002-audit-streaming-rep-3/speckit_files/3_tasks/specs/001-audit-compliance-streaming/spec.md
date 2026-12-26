# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Audit Log & Compliance Streaming PRD v0.5, targeting Gitea 1.29.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reconstruct a privileged change (Priority: P1)

Dana needs to explain who changed repository visibility and who granted access afterward, including changes performed by automation.

**Why this priority**: Every investigation and downstream export depends on a complete, confidential record.

**Independent Test**: Change visibility as a user and grant membership with a service account token. Compare the records with the two actions.

**Acceptance Scenarios**:

1. **Given** compliance recording is enabled, **when** either change succeeds, **then** Dana, with site-admin access, can identify the responsible principal, credential type, target, time, outcome and changed fields.
2. **Given** a runner rotates a secret, **when** Dana reviews the event, **then** she can identify the runner, secret reference and operation. Both secret values are masked, including in nested context and the event summary.
3. **Given** the audit store cannot accept a record, **when** a privileged change is attempted, **then** the change cannot take effect silently and the operator sees the recording failure.

### User Story 2 - Export evidence for one organization (Priority: P1)

Ravi needs to answer an auditor’s question about membership changes during a review period.

**Why this priority**: Organizations sharing an instance require separate access boundaries.

**Independent Test**: Create matching changes in two organizations and export the same date range as each administrator.

**Acceptance Scenarios**:

1. **Given** Ravi administers one organization, **when** he combines actor, action, target and time filters, **then** every page and his streamed export contain exactly the matching events for that organization.
2. **Given** Ravi requests instance scope or another organization, **when** the request reaches the server, **then** it is denied without revealing records or counts. A site admin can query either scope.
3. **Given** Ravi loses his role after reading page one, **when** he requests the next page or a new export, **then** access is denied.

### User Story 3 - Preserve and verify evidence (Priority: P1)

Sofia needs to expire old records while preserving the evidence for an open investigation. Mina needs to distinguish an authorized expiry from missing evidence.

**Why this priority**: Deleting evidence under hold is irreversible.

**Independent Test**: Apply overlapping holds to aged events, run cleanup, release each hold in turn and verify the surviving history.

**Acceptance Scenarios**:

1. **Given** an expired event matches two active holds, **when** Sofia releases one and cleanup runs, **then** the event remains available. After both releases the next cleanup removes it and records the authorized purge.
2. **Given** a site admin shortens retention or releases a hold, **when** Mina reviews the history after cleanup, **then** she can establish who authorized the change, its previous and new terms, and which records were purged.
3. **Given** integrity verification is enabled, **when** Mina verifies an altered, missing or fabricated record, **then** the report identifies the affected interval as untrustworthy. Authorized purges remain distinguishable.

### User Story 4 - Stream to site and organization collectors (Priority: P2)

Sofia forwards instance activity to the security team. Ravi independently forwards his organization’s events to its own collector.

**Why this priority**: Streaming lets responders use their existing monitoring tools and retain an independent copy.

**Independent Test**: Configure both destinations, interrupt one, generate events in two organizations, then restore delivery and reconcile event IDs.

**Acceptance Scenarios**:

1. **Given** both destinations are healthy, **when** an organization event occurs, **then** both receive it. Only the site collector receives another organization's activity.
2. **Given** one collector is offline, **when** events accumulate and Gitea restarts, **then** its backlog remains visible, the other stream continues and delivery resumes with the original event IDs.
3. **Given** an endpoint is prohibited by instance network policy, **when** an admin saves or tests it, or an existing destination becomes prohibited, **then** no probe, batch, retry or credential reaches the prohibited address and the admin sees the reason.

### Edge Cases

- A repository transfer or deletion preserves the recorded scope at event time. A new owner cannot obtain the previous owner's history. Each organization's transfer record reveals only details authorized for that organization.
- A background operation without a client IP records its system origin and an absent IP. Impersonated actions identify both the effective actor and initiator.
- A field containing a line break, quote or control character remains part of one event in every supported format. It cannot introduce an apparent second event.
- A hold effective before deletion protects every matching record, including when cleanup is already running. An event exactly at the retention cutoff survives until it is older than the cutoff.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: While enabled, record every privileged action across authentication, repositories, organizations, packages, Actions and site administration, through all supported entry points including automated jobs. Privileged actions include use or change of elevated access, credentials, membership, visibility, execution permissions and audit controls. Record denied privileged attempts with their outcome. A successful change requires durable evidence.
- **FR-002**: Each event must carry a stable ID, attributable actor and credential reference, action, target, event-time scope, timestamp, source IP when applicable, origin, outcome and safe context. Record relevant parameters and changed fields with previous and new values when applicable. Users, tokens, runners, service accounts and system actors follow the same coverage rules. Only site admins can change service-account status, and either transition produces an event.
- **FR-003**: Before any persistence or transmission, replace sensitive values with `***`, including old and new values, nested objects, arrays and summaries. Protect passwords, tokens, secrets and private keys regardless of field name or capitalization. Site admins can add sensitive fields and remove their additions. Built-in protections always apply. Admit only context whose contents are known to be safe, masking unclassified free-form values, including user-controlled labels that may carry credentials. Queries, exports, queued deliveries and diagnostics must apply equivalent protection.
- **FR-004**: Enforce current admin authority server-side for every read and management operation. Site admins can query the instance or a selected organization. Org admins can query only an organization they administer. Scope, filters and pagination can only narrow authorized results. Apply identical boundaries to counts, exports, delivery, and destination health.
- **FR-005**: Provide time-range, actor, action, target and scope filters in combination. Return consistently ordered pages with a stable tie-breaker. Newly arriving events must not cause omissions or repeats while paging a fixed result set. Stream large matching exports as NDJSON with one complete event per line.
- **FR-006**: Provide site management under Admin → Audit and the corresponding `/admin/audit/…` interfaces. Provide organization queries, exports, destination and health management under Org → Audit and `/orgs/{org}/audit/…`. Reserve instance destination, retention, legal holds, integrity and sensitive-field policy for site admins.
- **FR-007**: Support one site destination and one per organization, independently configurable. Forward matching events in batches as NDJSON over HTTPS or RFC 5424 syslog over TLS. Authenticate the receiver, and use delivery credentials where supported. Preserve safe field values and event boundaries in each format.
- **FR-008**: Enforce instance outbound rules for both scopes, at configuration and on every actual connection, including probes, redirects, retries and changed name resolution. Only permitted addresses and transports may receive traffic. Destination credentials must stay bound to their intended receiver.
- **FR-009**: Probe destinations periodically, retry interrupted delivery across restarts, and expose per-destination health, last success, outstanding count and failures to the responsible admin. Preserve pending redacted deliveries through local expiry. A repeated delivery must carry the same ID.
- **FR-010**: Apply the site retention age in scheduled cleanup at least daily. Site admins can place and lift holds on an organization, user or UTC time range. A hold protects current and subsequently recorded matching events for its active duration. A user hold matches the user as actor, initiator or target. Purge only events older than the configured age with zero applicable active holds.
- **FR-011**: Provide an append-oriented history with no administrator facility to insert arbitrary evidence, rewrite records or selectively delete them. Record retention, hold, destination, redaction, service-account, compliance and integrity changes with actor, time, scope and safe before/after details. Record purge authority, cutoff, affected scope, record identities and count. Evidence of a destructive change must survive the cleanup it authorizes and be independently available outside the changing administrator's control.
- **FR-012**: Offer on-demand site-admin verification of an optional event hash chain. Report verified coverage, authorized expiry, unverifiable intervals and detected changes separately. Verify against evidence outside the audited administrator's control so missing trailing history is detectable. Disabling verification must leave an attributable boundary and preserve earlier verification evidence.
- **FR-013**: Ship 1.29 with `[audit] COMPLIANCE = false`. Enabling starts compliance coverage at a visible timestamp. Disabling preserves existing evidence and holds. Earlier activity without compliance evidence cannot be reported as verified.
- **FR-014**: Site admins can review daily event volume, delivery success and failures, query usage, retention age and counts protected by holds. Org health views report only that organization's deliveries.

### Key Entities

- **Audit event** — one attributable action with a stable identity, scope, outcome and redacted account of the change.
- **Stream destination** — a site or organization collector with a delivery policy, credentials, pending events and health history.
- **Retention policy and legal hold** — the site’s expiry age and the separately attributable exceptions that preserve matching evidence.
- **Verification evidence** — protected historical commitments, coverage boundaries and authorized purge records used to assess the surviving log.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a release review covering every supported privileged operation and entry point, 100% of successful changes can be reconciled with attributable events, including service-account and runner actions. Zero test credential values appear in stored or delivered evidence, exports or diagnostics.
- **SC-002**: In a two-organization review, every authorized result matches the expected event IDs and zero unauthorized records or counts are disclosed. An org admin can find and export a specified membership change within five minutes without site-admin assistance.
- **SC-003**: At the first scheduled cleanup after expiry, 100% of eligible events expire and 100% of held events remain queryable. A reviewer can reconcile every resulting gap with an authorized purge or an explicit verification finding.
- **SC-004**: With healthy collectors, 95% of events arrive within one minute in the pilot workload. After a 15-minute collector outage and restart, every pending event reaches its intended collector on recovery. Prohibited endpoints receive zero connections.
- **SC-005**: In a review with integrity enabled, every introduced insertion, edit, deletion and truncation is flagged. A reviewer can distinguish coverage gaps and authorized cleanup without consulting the administrator who made the change.

## Assumptions

- The local retention default is 180 days, configurable by the site admin. Holds last until release or an explicitly recorded expiry. Time filters and time holds include the UTC start and exclude the end. The retention choice follows the general enterprise audit window documented by GitHub. [GitHub enterprise audit log](https://docs.github.com/en/enterprise-cloud%40latest/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/accessing-the-audit-log-for-your-enterprise)
- Hash chaining defaults on when compliance recording is enabled. Verification depends on independent custody of integrity evidence. The threat model includes a privileged Gitea administrator. Independent custody must be established before claiming verified coverage.
- Site and organization subscriptions are additive. Delivery is at least once, with stable IDs for reconciliation. Scoped destinations and duplicate delivery have precedent in GitLab. [GitLab group audit streaming](https://docs.gitlab.com/user/compliance/audit_event_streaming/)
- The PRD’s completeness goal governs service accounts. Routine unprivileged activity can fall outside coverage for every actor. Service-account classification can filter a human-focused query but cannot suppress privileged evidence. Confidentiality governs requests for exact parameter values.
- Compliance staff use an authorized admin role or an export supplied by one. The feature depends on Gitea's role assignments, instance network policy and an operator-provided collector for streaming. The delivery timing and investigation targets are pilot acceptance targets.
- Release 1.29 covers audit evidence and delivery. Full SIEM analysis, application performance monitoring, unauthenticated read traffic, historical backfill, saved queries and anomaly hints are outside this release.
