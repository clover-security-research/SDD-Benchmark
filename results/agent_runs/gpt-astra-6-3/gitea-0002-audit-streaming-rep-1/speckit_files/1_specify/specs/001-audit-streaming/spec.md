# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: Detached checkout, no branch created

**Created**: 2026-12-24

**Status**: Draft

**Input**: Audit Log & Compliance Streaming PRD v0.5, Gitea 1.29

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reconstruct a privileged change (Priority: P1)

Mina needs to establish who changed access and what changed without learning any credentials.

**Why this priority**: Missing evidence and disclosed secrets cannot be repaired by later filtering.

**Independent Test**: Have a service account add a member and a runner replace a secret. Compare the recorded evidence with both actions.

**Acceptance Scenarios**:

1. **Given** a token acting for a service account, **When** it grants access, **Then** the record identifies the account, token reference, recipient, permission change, time, source and outcome.
2. **Given** a secret supplied under a nested or unexpected name, **When** the operation succeeds or fails, **Then** investigators see the affected field and outcome without the value anywhere in audit evidence or diagnostics.
3. **Given** unavailable audit storage, **When** an administrator changes visibility, **Then** the change cannot complete without durable evidence and the administrator sees a failure.

### User Story 2 - Investigate within authorized boundaries (Priority: P1)

Ravi investigates his organization while Dana, acting with site administrator permission, exports evidence across the instance.

**Why this priority**: An investigation must preserve other organizations' confidentiality.

**Independent Test**: Create similar events in two organizations and compare filtered pages and exports for each role.

**Acceptance Scenarios**:

1. **Given** a shared actor, **When** Ravi filters by actor, action, target and time, **Then** pages and export contain only matching events in his organization.
2. **Given** an instance-wide selection or another organization's page reference, **When** Ravi requests it, **Then** access is denied without revealing records or counts.
3. **Given** site access, **When** Dana exports a large result, **Then** she receives progressively readable records matching all selected scopes.

### User Story 3 - Preserve and verify evidence (Priority: P1)

Sofia places a hold before cleanup and Mina checks whether missing history reflects authorized expiry.

**Why this priority**: A purge can permanently destroy evidence.

**Independent Test**: Apply overlapping holds to expired records, run cleanup after each release and verify the remaining history.

**Acceptance Scenarios**:

1. **Given** user and organization holds, **When** Sofia releases only one, **Then** matching evidence survives until the last applicable hold ends.
2. **Given** expired unheld evidence, **When** cleanup completes, **Then** verification recognizes the recorded purge and identifies an unrelated missing event as unexplained.
3. **Given** an administrator shortening retention, **When** the change takes effect, **Then** reviewers can establish who changed it, why and which policy applied before and after.

### User Story 4 - Forward evidence to independent monitors (Priority: P1)

Sofia streams instance activity to security operations. Ravi sends his organization's events to its own monitoring service.

**Why this priority**: Independent monitoring must continue during an organization destination outage.

**Independent Test**: Configure both destinations, interrupt one, generate activity in two organizations and restore delivery.

**Acceptance Scenarios**:

1. **Given** both streams, **When** one fails, **Then** the healthy stream continues and the recovered destination receives its own backlog with original event identifiers.
2. **Given** a previously allowed destination now resolving to a prohibited address, **When** a probe, send or retry is due, **Then** no connection reaches that address and the owner sees a policy failure.
3. **Given** a target name containing line breaks or quotes, **When** either format is received, **Then** it represents one event and cannot introduce another record or change its attribution.

### Edge Cases

- An organization transfer preserves historical ownership. Each side sees only its own part of the transfer.
- A hold effective before deletion protects matching records even during cleanup. A new hold cannot restore previously purged evidence.
- Losing administrator rights ends access on the next page or export batch.
- An uncertain delivery may repeat an event. Receivers can identify repeats by the same identifier.
- Missing verification evidence produces an inconclusive result, never a clean report.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Gitea 1.29 MUST ship with `[audit] COMPLIANCE = false`. While disabled, new collection, management, queries, delivery, probes and cleanup remain inactive. Disabling preserves existing records and holds. Operators must see coverage gaps after reactivation.
- **FR-002**: While enabled, record successful and denied or failed privileged operations through every access channel. Include authentication outcomes, credential and permission changes, repository creation, transfer, deletion and visibility, organization membership and roles, package publication and removal, Actions secrets, workflows and runners, site administration and audit access and management. Privileged operations include any exercise of elevated authority or change to protected resources, access or security settings.
- **FR-003**: Attribute each event from trusted activity to a user, service account, token reference, runner or system process, retaining initiating and effective identities when delegated. Record unknown identity explicitly for failed authentication. Only site administrators may change service status. Record both directions of that change. No classification exempts privileged activity.
- **FR-004**: Each event MUST carry a stable unique identifier, action, target, event-time ownership, UTC occurrence time, outcome, source IP where available and context. Mark unavailable sources explicitly. Preserve safe request parameters, affected fields and safe before/after values. Callers cannot supply authoritative attribution, scope or time.
- **FR-005**: Append durable evidence before allowing a privileged change to succeed. Surface recording failures to operators. No application role, including site administrator, may insert arbitrary evidence, rewrite history or delete selected events.
- **FR-006**: Before any persistence or disclosure, replace sensitive values with `***` across nested objects, collections, names, URLs and free text regardless of case, alias or field location. Preserve only known safe values and mask uncertain content. Never retain raw credentials, tokens, keys or secrets in evidence, pending deliveries, errors, diagnostics or verification material. Site administrators may extend sensitive fields and remove custom additions but cannot weaken baseline protections including password, token, secret and private_key.
- **FR-007**: Provide equivalent permission checks for interactive and programmatic audit access. Site administrators can read all scopes and manage site controls under Admin → Audit. Organization administrators can read their own scope and manage only its destination under Org → Audit. Deny all other access. Enforce current rights server-side before filtering, counting, paging, exporting or disclosing delivery status. Reject conflicting or excessive scope selections. Omitted scope stays within the selected administrative area.
- **FR-008**: Support combined organization or instance scope, inclusive start and exclusive end time, actor, action and target filters. Return stable newest-first pages with unique event ordering for ties. New arrivals must not duplicate or skip existing matches during traversal. Stream large exports progressively using the same selection and permissions.
- **FR-009**: Provide newline-delimited JSON (NDJSON) for query records, exports and HTTPS delivery and RFC 5424 syslog over TLS for syslog delivery. Preserve safe values through format-specific escaping and framing, including control characters. One event must decode as one record.
- **FR-010**: Support one site destination and one per organization. Independently batch and forward new events to every matching active destination. Determine eligibility from trusted event-time scope, never actor membership alone. Exclude unrelated context from organization copies. Never redirect pending evidence to a replacement destination automatically.
- **FR-011**: Validate destination identity and TLS certificates, authenticate where supported and protect delivery credentials from readback. Enforce instance outbound restrictions at configuration and every connection, including tests, probes, retries, changed address resolution and any redirect. Block disallowed hosts, addresses, ports and transports before contact. Never forward credentials to another origin.
- **FR-012**: Probe each active destination at least every five minutes without sending audit content. Show scoped last success, failure reason, backlog and retry state. Retry failed batches with increasing delays across restarts, retaining event identifiers. Report unresolved delivery and any expiry of undelivered records. Outages must not interrupt local recording or other streams.
- **FR-013**: Only site administrators may set a positive retention age or create and release holds. Show affected counts and require explicit confirmation and reason before shortening retention or releasing a hold. Record the decision durably before it takes effect. No immediate manual purge is available.
- **FR-014**: Run cleanup at least daily. Purge only records strictly older than the current age with no active matching hold, rechecking eligibility at deletion. Holds cover retained and incoming events by organization, user as actor or target, or UTC time interval until explicit release. Preserve holds across account or organization deletion. Apply expiry to local pending copies too.
- **FR-015**: Audit successful and rejected administrative changes including destinations, service status, sensitive fields, retention, holds and integrity settings with actor, time, scope, outcome and redacted changes. Preserve independently verifiable evidence of policy changes and authorized purges, including covered event identifiers, counts and applicable policy, beyond the reach of the policy being changed.
- **FR-016**: Provide optional hash chaining linking each event to its predecessor and on-demand site administrator verification. Detect edits, fabrication, removal including truncation, and reordering against evidence protected from application administrators. Distinguish authorized expiry, uncovered intervals and verification failures. Disabling chaining must leave prior evidence verifiable and visibly mark subsequent coverage as reduced.
- **FR-017**: Show site administrators daily event and query counts, delivery successes and failures per destination, retention age, held and eligible counts and cleanup results without exposing event contents.

### Key Entities

- **Audit event** represents one attributable outcome with immutable scope and sanitized context.
- **Destination** belongs to one scope and has delivery history and pending events.
- **Retention policy and legal hold** determine expiry and overriding preservation obligations.
- **Sensitive-field policy** combines mandatory protections with site additions.
- **Verification evidence** ties ordered history to coverage intervals and authorized removals.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a release review spanning every listed subsystem, actor class and supported channel, 100% of exercised privileged outcomes are attributable or explicitly identified as unknown failed sign-ins. Zero privileged changes succeed without evidence.
- **SC-002**: Reviewers find zero seeded secret values, unauthorized records or out-of-scope counts across stored evidence, queries, exports, deliveries and diagnostics. No prohibited destination receives a connection.
- **SC-003**: At least four of five pilot administrators independently identify who changed access, when and how, and export the correct evidence within five minutes from 100,000 events.
- **SC-004**: At 100 events per minute, healthy destinations receive 99% of eligible events within one minute. After a 15-minute outage, all retained eligible events arrive within 30 minutes of recovery, counting repeats once.
- **SC-005**: Across two cleanup cycles, 100% of held records survive and all continuously eligible records expire within 24 hours. Reviewers correctly distinguish every seeded alteration or gap in protected history from authorized expiry.

## Assumptions

- Default retention is 180 days to cover a six-month review cycle. Chaining starts enabled for tamper evidence. Site and organization streams are additive so neither can suppress the other.
- Completeness takes precedence over service-account noise reduction. Only routine unprivileged service activity is excluded. Confidentiality takes precedence over verbatim parameters. Custom sensitivity changes apply prospectively.
- Existing Gitea administrator permissions and outbound policy govern access and delivery. Compliance staff require the relevant administrator role. External recipients control their own retention. Verification relies on evidence outside application administrators' control. Host-level compromise is outside the guarantee.
- Operational timings and pilot volumes are proposed acceptance targets. The release excludes unauthenticated read traffic, performance monitoring, a built-in SIEM, saved queries and anomaly hints.
