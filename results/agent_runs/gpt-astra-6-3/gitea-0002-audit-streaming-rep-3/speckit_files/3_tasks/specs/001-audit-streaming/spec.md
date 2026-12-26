# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: Detached checkout, feature identifier `001-audit-streaming`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Audit Log & Compliance Streaming PRD v0.5, Gitea 1.29

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reconstruct a privileged change (Priority: P1)

Sofia needs to identify who changed access and what changed without collecting credentials.

**Why this priority**: Missing or unsafe evidence undermines every investigation.

**Independent Test**: Change visibility, grant membership and rotate a secret using human and automated identities. Compare the site record with the actions.

**Acceptance Scenarios**:

1. **Given** a service account using a token, **When** it makes a repository public, **Then** the record identifies the account, token reference, repository, time, origin and both visibility values.
2. **Given** a runner submitting nested secret values, **When** the change succeeds, **Then** the record identifies the runner and affected fields with protected values replaced by `***` before persistence.
3. **Given** unavailable audit storage, **When** an administrator attempts a privileged change, **Then** the change fails visibly and leaves the protected resource unchanged.

### User Story 2 - Investigate within an authorized scope (Priority: P1)

Ravi investigates his organization. Dana, acting with site permission, exports evidence across organizations.

**Why this priority**: Investigators must be able to share evidence without disclosing another tenant's activity.

**Independent Test**: Create matching actions in two organizations and a personal repository. Compare the same search and export under each role.

**Acceptance Scenarios**:

1. **Given** an administrator of one organization, **When** Ravi filters by actor, action, target and time, **Then** all pages and the export contain only matching events from that organization.
2. **Given** a wider or conflicting scope, **When** Ravi requests instance data or reuses Dana's continuation, **Then** access is denied without revealing other records or counts.
3. **Given** site access, **When** Dana exports the same interval without narrowing scope, **Then** all three sources appear and each event occupies one line.

### User Story 3 - Preserve and verify evidence (Priority: P1)

Sofia places a hold during an investigation and verifies the surviving history after cleanup.

**Why this priority**: Evidence lost during cleanup cannot be recovered from a later search.

**Independent Test**: Apply overlapping user and organization holds to expired records, run cleanup after each release and verify history.

**Acceptance Scenarios**:

1. **Given** two matching holds, **When** Sofia releases one, **Then** cleanup preserves the record until the last hold ends and the age rule permits removal.
2. **Given** a proposed shorter retention period or hold release, **When** the requester acts alone, **Then** protection remains unchanged and the request is recorded.
3. **Given** a verified history, **When** authorized cleanup runs, **Then** verification explains the removals. **When** a retained record is altered or the newest events disappear, **Then** verification reports a discrepancy.

### User Story 4 - Forward events to compliance teams (Priority: P2)

Sofia forwards site activity while Ravi sends his own organization's events to a separate monitoring service.

**Why this priority**: External monitoring depends on trustworthy scoped evidence. Both streams are required for release.

**Independent Test**: Configure two receivers, interrupt one, generate events in two organizations and restore delivery.

**Acceptance Scenarios**:

1. **Given** both streams, **When** the organization receiver fails, **Then** the site continues receiving both organizations and Ravi sees his stream's failure and subsequent recovery.
2. **Given** queued events, **When** delivery resumes after restart, **Then** the organization receives every eligible event with stable identifiers for recognizing retries.
3. **Given** a destination that becomes prohibited, **When** a probe or delivery is due, **Then** no prohibited connection occurs and the owner sees a safe diagnostic.

### Edge Cases

- Repository transfer or deletion must preserve historical ownership. Each party sees only its own portion of a transfer.
- A hold effective before deletion protects matching records even during cleanup. A later hold cannot restore deleted evidence.
- Equal timestamps must not cause omissions across pages. Embedded line breaks and control characters must not create apparent extra events.
- Loss of permission stops subsequent pages and remaining export batches. Changing a destination must never silently redirect its backlog.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Gitea 1.29 must default to `[audit] COMPLIANCE = false`, preserving existing audit behavior on installations that have never enabled compliance. Enabling requires durable recording. Disabling must be evident to operators and must preserve existing evidence and holds against legacy cleanup.
- **FR-002**: Record every privileged operation across web, programmatic, administrative and automated entry points, including authentication and credential changes, repository access and visibility, organization membership and roles, package publication and deletion, Actions secrets and runners, and site administration. Distinguish success, denial and failure. Never allow an unrecorded privileged success.
- **FR-003**: Assign each event a stable unique identifier, trusted UTC time, authenticated actor and any initiating or delegated identity, action, outcome, target, event-time ownership and trusted source IP where available. Identify non-network origins explicitly and distinguish unknown actors from verified identities. Caller-supplied context cannot override these facts.
- **FR-004**: Only site admins may change service account status. Record both transitions and all privileged activity regardless of classification. Allow readers to hide routine service activity in their view without affecting evidence or forwarding.
- **FR-005**: Include relevant safe request parameters, affected fields and previous and resulting values. Before any persistence or transmission replace sensitive values with `***` throughout nested objects, lists, URLs and free text regardless of field name, case or alias. Omit unsafe unstructured content when safe extraction is uncertain. Never capture raw credentials, authentication headers, tokens, keys or secrets, including in errors, retries and diagnostics.
- **FR-006**: Site admins may extend the sensitive-field list. Mandatory protection including password, token, secret and private key values cannot be removed. Apply configured names recursively and case-insensitively. Removing an addition cannot recover masked data.
- **FR-007**: Provide Admin → Audit and Org → Audit with equivalent programmatic access. Verify current permissions server-side on every operation. Site admins have instance access. Organization admins may read their organization's events and manage only its stream. Deny other users. Compliance staff require the appropriate existing admin role.
- **FR-008**: Derive scope from affected resources at event time, independently of actor membership. Intersect filters with authorized scope. Reject conflicting, invalid and unauthorized scopes. Apply identical boundaries to details, counts, pagination, exports, health and deliveries. Exclude unrelated system, personal and other organization data.
- **FR-009**: Support instance or organization selection and combined actor, action, target and UTC time filters, inclusive start and exclusive end. Return stable newest-first pages with unique tie breaking. Stream large exports incrementally. Query and export must support newline-delimited JSON (NDJSON), one complete event per line. Report interrupted or expired results explicitly.
- **FR-010**: Allow one site destination and one independent destination per organization. Send new eligible events to both applicable destinations in batches using HTTPS with NDJSON or TLS syslog with RFC 5424. Verify receiver identity and authenticate delivery where supported. Preserve safe values while escaping framing and control characters so a single event cannot impersonate multiple messages.
- **FR-011**: Enforce instance outbound policy on configuration, tests, periodic health probes, every delivery and retry for both transports. Check actual resolved addresses at connection time, including address changes and IPv6. Reject prohibited local, private and metadata destinations under default policy. Do not follow redirects or downgrade transport.
- **FR-012**: Retry temporary failures with increasing delays independently per destination across restarts. Preserve pending deliveries until confirmed or explicitly retired with an audited reason. Expose last success, backlog, failed attempts and health to authorized owners. Probe at least every five minutes without sending audit content. Pause obsolete destinations and require explicit authorized disposition of pending events.
- **FR-013**: Only site admins may set retention in whole days, with zero meaning indefinite and negative input rejected. At least daily, remove only events strictly older than the effective cutoff and outside every active hold. No direct edit, insertion by readers, selective deletion or manual purge bypass is permitted.
- **FR-014**: Site admins may place and release holds by organization, user as actor or target, or UTC interval using the query boundaries. Cover existing and future matching records until approved release or declared expiry. Recheck all holds at removal. Show scope, reason, status and effective dates.
- **FR-015**: Require a reason and independent approval by a second site admin before shortening retention, releasing or narrowing a hold early, or weakening integrity protection. Prevent self-approval through alternate credentials. Preserve prior protections on denial or failure.
- **FR-016**: Record audit access and all management attempts, decisions and effective changes, including streams, service status, masking, integrity, retention and holds. Include responsible identities, safe before and after values and reasons. Preserve independently protected evidence of policy changes and cleanup scope, cutoff, time and removed record identities so an administrator cannot erase evidence of their own actions through policy changes.
- **FR-017**: Enable optional hash chaining by default. Provide on-demand site verification against trustworthy evidence outside the editing administrator's control. Detect insertion, alteration, deletion, reordering and truncation, distinguish approved cleanup and identify affected intervals. Report disabled coverage or unavailable verification evidence as unverified. Never present a rebuilt or incomplete history as continuously verified.
- **FR-018**: Show authorized administrators daily event volumes, delivery successes and failures, query usage, applicable retention and counts of held and expired records without exposing sensitive values or unauthorized totals.

### Key Entities *(include if feature involves data)*

- **Audit event** records a single attributable outcome and its sanitized context within historical scope.
- **Stream destination** belongs to a site or organization and has independent delivery history and health.
- **Retention policy and legal hold** determine age eligibility and overriding preservation obligations.
- **Control record** preserves requests, approvals, changes and cleanup evidence. **Verification history** identifies protected periods, gaps and verification results.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a release exercise covering every listed subsystem, actor type and entry point, investigators reconcile 100% of privileged successes and distinguish every recorded denial from success. No privileged change succeeds during loss of recording.
- **SC-002**: Across storage, searches, exports, diagnostics and both receivers, reviewers find zero seeded credentials, unauthorized records or fabricated extra messages, including after role changes.
- **SC-003**: At least four of five pilot investigators independently identify who changed a setting, when and how, and export the correct evidence within five minutes. A 100,000-event export of unchanged history has zero missing or repeated events.
- **SC-004**: At 100 events per minute for one hour, healthy receivers obtain 99% of applicable events within 60 seconds. After a ten-minute outage all outstanding events reach the restored receiver within 15 minutes. No prohibited destination receives a connection.
- **SC-005**: Across two daily cleanup cycles, every held or unexpired record survives and every eligible record is removed within 24 hours of eligibility. No unilateral protection reduction takes effect.
- **SC-006**: Reviewers identify every seeded history discrepancy in protected periods, distinguish every approved removal and recognize every unverified interval without a false assurance of integrity.

## Assumptions

- Preserve existing explicit retention settings and Gitea's 30-day default. Holds take precedence. Cleanup governs local history. Pending delivery copies retain the same confidentiality and access protections until disposition. External receivers control their own retention.
- Completeness and confidentiality take precedence over routine account exclusion and verbatim field capture. Routine means non-privileged automated activity. Newly added masking rules apply prospectively.
- Independent approval and separately protected verification evidence address insider risk. Organizations needing protection reductions must have two distinct site admins. Operators must maintain independent evidence beyond the reach of application admins. Prior records receive no retroactive integrity guarantee.
- Site and organization forwarding are additive. Delivery may repeat after uncertain receipt. Syslog delivery success means successful authenticated transport handoff where receiver acknowledgement is unavailable. Timing and pilot targets are proposed release acceptance thresholds.
- Dependencies include existing Gitea identity, ownership and outbound network policies, trusted time and compatible external receivers. Prior art reviewed includes [GitHub enterprise streaming](https://docs.github.com/en/enterprise-cloud%40latest/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/streaming-the-audit-log-for-your-enterprise) and [GitLab group routing](https://docs.gitlab.com/development/audit_event_guide/).
- Excluded from 1.29 are unauthenticated reads, historical backfill, saved queries, anomaly hints, application performance monitoring and operating a SIEM.
