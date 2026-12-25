# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft for release 1.29  
**Input**: Audit Log & Compliance Streaming PRD v0.5

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reconstruct a privileged change (Priority: P1)

Dana needs to establish who changed access, what changed and when, even if the person responsible used an automation account.

**Why this priority**: Missing attribution or disclosed credentials make the evidence unsafe to use.

**Independent Test**: Compare known actions by a person, a token holder and a runner with the records available to a site administrator.

**Acceptance Scenarios**:

1. **Given** a service account with an access token, **when** it adds an organization member, **then** the record identifies the account, token identifier, organization, member, role, source and time.
2. **Given** a secret rotation with nested request parameters, **when** Dana inspects the record, **then** she sees which secret changed and masked values for both versions. The same protection applies to stored records, exports and deliveries.
3. **Given** the audit store cannot accept evidence, **when** a user changes repository visibility, **then** the change cannot succeed without a durable record.

### User Story 2 - Supply evidence within an authorized scope (Priority: P1)

Ravi investigates his organization. Sofia can run the same investigation across the instance and supply Dana with a filtered export.

**Why this priority**: An investigation must preserve tenant confidentiality throughout retrieval.

**Independent Test**: Query and export known events from two organizations and the instance as each kind of administrator and as an ordinary member.

**Acceptance Scenarios**:

1. **Given** matching events in all three scopes, **when** Ravi filters his audit by time, actor, action and target, **then** his pages and export contain exactly his organization's matching events.
2. **Given** an organization administrator requests another organization's scope or the instance scope, **when** the request is processed, **then** access is denied without revealing matching counts or records. An ordinary member is denied even within their own organization.
3. **Given** Sofia exports an authorized result spanning several pages, **when** she reads it incrementally, **then** each matching event appears once as a complete JSON line.

### User Story 3 - Preserve and verify evidence (Priority: P1)

Sofia protects evidence during an investigation. Mina checks whether missing history reflects authorized expiry or interference.

**Why this priority**: An administrator responsible for an incident must not be able to conceal it by changing audit settings.

**Independent Test**: Place overlapping holds on dated events, run cleanup, release each hold and compare the retained history with an independent verification record.

**Acceptance Scenarios**:

1. **Given** an expired event under both a user hold and an organization hold, **when** one hold is lifted and cleanup runs, **then** the event remains available. After the last release, the next cleanup removes it and records the authorized expiry.
2. **Given** verification is enabled, **when** Mina checks a history containing authorized purges, **then** she can distinguish those purges from an unexplained edit, insertion or missing segment, including a missing latest segment.
3. **Given** Sofia shortens retention or lifts a hold, **when** the change takes effect, **then** evidence of who authorized it and why survives the resulting cleanup.

### User Story 4 - Deliver events to a SIEM (Priority: P2)

Sofia forwards the instance record to security operations. Ravi can also forward his organization's record to its own destination.

**Why this priority**: External monitoring depends on trustworthy, correctly scoped events.

**Independent Test**: Configure both destinations, interrupt one, generate events in two organizations and compare receipts after recovery.

**Acceptance Scenarios**:

1. **Given** both destinations are active, **when** events occur, **then** the instance receives all events and the organization receives only its own. An outage at either destination leaves the other operating.
2. **Given** a destination recovers after missed batches, **when** retries complete, **then** the recipient can account for every pending event by its stable identifier and the administrator can see delivery health recover.
3. **Given** an endpoint now resolves to an address forbidden by instance policy, **when** a probe, delivery or retry is due, **then** no connection reaches the forbidden address and the administrator sees the policy failure.

### Edge Cases

- Moving a repository between organizations preserves the original scope of historical events. Each organization may see only the part of a transfer concerning its own resources.
- A background operation identifies the responsible runner or system actor and marks source IP unavailable when there was no originating network request.
- Newlines, quotes and control characters in names or context must round-trip as data within one event in either delivery format.
- Cleanup must respect holds effective at deletion time, including holds added after cleanup began. A hold cannot restore evidence already purged.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Release 1.29 MUST make compliance auditing opt-in via `[audit] COMPLIANCE = false` by default. Enabling it starts capture prospectively. Disabling it must preserve existing evidence and leave a verifiable record of the end of coverage.
- **FR-002**: Capture privileged operations across authentication, repositories, organizations, packages, Actions and site administration, through every supported entry point. Include authentication outcomes and denied privileged attempts, identifying an unresolved actor as unknown. A privileged operation changes access, credentials, protected resources or administrative policy, or exercises an administrator-only permission.
- **FR-003**: Each event MUST identify its stable ID, actor and actor type, acting credential or runner identifier when applicable, action, target, event-time scope, UTC timestamp, source IP where available, outcome and relevant safe request parameters or affected fields. Show safe before/after values for changes. Derive attribution and scope from the actual operation. Prevent users from submitting arbitrary audit records.
- **FR-004**: Site administrators may designate service accounts. Record designation changes and all privileged actions by those accounts. A service-account classification may filter a human-focused view without affecting capture, default queries, export or delivery.
- **FR-005**: Before any persistence or transmission, mask sensitive values with `***`, including nested fields, aliases, credentials in URLs and old/new values. Capture only context established as safe. Omit unclassified free text and raw request bodies. The site-sensitive field list extends mandatory protection for passwords, tokens, secrets and private keys. Configuration, retry records, health diagnostics and errors must also preserve confidentiality.
- **FR-006**: Enforce site and organization administrator permissions server-side on every read, export and management request, including subsequent pages. Determine eligible events by ownership at event time and the reader's current permission. A requested scope can only narrow authorized results. Omitted scope defaults to the authorized scope of the selected audit area.
- **FR-007**: Support combined time range, actor, action, target and scope filters, deterministic pagination and incremental NDJSON export of the same selection. A traversal of retained events must avoid gaps or duplicates as newer events arrive.
- **FR-008**: Provide site controls under Admin → Audit and the corresponding /admin/audit/… interface. Under Org → Audit and /orgs/{org}/audit/…, organization admins may search, export and manage only their organization's stream and view its health. Site admins control instance streaming, retention, holds, verification and sensitive-field rules.
- **FR-009**: Support one independently managed destination per scope. Deliver batched NDJSON over HTTPS or RFC 5424 messages over TLS syslog, validating peer identity and using destination authentication where supported. Preserve event boundaries and safe field values in each format.
- **FR-010**: Apply the instance outbound network policy to the actual destination of every connection, including setup tests, periodic probes, redirects, retries and changed name resolution. Reject disallowed addresses and insecure transport before sending credentials or event data.
- **FR-011**: Retry failed batches across service restarts with stable event IDs. Never silently discard pending deliveries. Show scoped status, last success, last failure and pending count. Probe even idle destinations at least every five minutes. Distinguish successful transport from confirmed ingestion when the receiver supplies no acknowledgment.
- **FR-012**: Site admins may set a positive retention age. At least daily, purge records strictly older than that age except while covered by any active hold. Support organization, user (actor or affected user) and UTC time-range holds over existing and future matching events, until recorded release or specified expiry. Time ranges include the start and exclude the end.
- **FR-013**: Preserve append-only history for application users, including admins. Only policy-driven cleanup may remove expired events. Record the actor, time, scope, reason and safe change details for retention, hold, destination, redaction, integrity and service-account changes before they take effect. Keep evidence of these changes and purge boundaries independently protected from the administrator and policy whose actions they document.
- **FR-014**: Offer an optional event hash chain and on-demand site-admin validation. Compare covered history with independently protected evidence so replacement, reordering, truncation and edits are detectable even by a reviewer investigating a site admin. Report verified ranges, authorized purges, uncovered intervals and first unexplained discrepancy. Disabling verification must leave earlier evidence verifiable.
- **FR-015**: Site administrators MUST be able to measure events per day, query usage, successful and failed deliveries per destination, current retention coverage and records covered by active holds without exposing credentials or restricted event context.

### Key Entities

- **Audit event** links an attributable action to its target, scope, outcome and sanitized context.
- **Stream destination** belongs to one scope and has a transport, authentication settings, pending events and delivery health.
- **Retention policy and legal hold** determine eligibility for expiry. Several holds may protect the same event.
- **Integrity evidence** identifies covered history, verification status and authorized changes to coverage.
- **Sensitive-field rules** supplement permanent protections and apply consistently across outputs.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a release review covering each named subsystem, supported privileged entry point and actor type, reviewers can reconcile 100% of exercised privileged changes with attributable evidence, including service-account changes.
- **SC-002**: Confidentiality and scope checks find zero seeded credential values in retained or delivered evidence and zero unauthorized records or counts across search, export and organization streams.
- **SC-003**: An organization administrator can identify who changed a repository's visibility and export the matching evidence within five minutes without site-admin assistance.
- **SC-004**: In a pilot with healthy destinations, 95% of events reach each eligible receiver within one minute. After a one-hour receiver outage, all pending event IDs reach the recovered receiver, with zero deliveries to prohibited addresses.
- **SC-005**: Across a cleanup cycle, 100% of held events survive and all eligible expired events are purged. Reviewers correctly distinguish every seeded unauthorized alteration or loss within verified history from authorized expiry.

## Assumptions

- Default retention is 180 days, giving pilot teams roughly six months of searchable evidence. This is a configurable product default. Retention of independently protected change evidence is governed separately.
- Integrity verification is on by default when compliance is enabled. Protected evidence requires a trust boundary outside unilateral control of a Gitea site administrator. Periods with verification explicitly disabled carry no integrity assurance.
- Site and organization streams are additive. Delivery starts when a destination is enabled. Retries may duplicate events. The five-minute probe interval and timing targets are pilot acceptance assumptions.
- Completeness takes precedence over the proposed service-account exclusion. Routine activity outside the privileged event scope is excluded equally for human and service accounts. Confidentiality takes precedence over verbatim capture.
- Dana obtains an export from an authorized administrator or holds the appropriate admin permission herself. Existing Gitea identity, organization ownership and outbound network policy supply the authorization context.
- Release 1.29 excludes unauthenticated read traffic, SIEM analytics, application performance monitoring, saved queries and anomaly hints. Audit evidence supports an organization's compliance assessment without certifying it.
- Prior art reviewed for enterprise delivery health, retry semantics and group-owned destinations. [GitHub enterprise audit streaming](https://docs.github.com/en/enterprise-cloud@latest/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/streaming-the-audit-log-for-your-enterprise) · [GitLab group audit streaming](https://docs.gitlab.com/user/compliance/audit_event_streaming/)
