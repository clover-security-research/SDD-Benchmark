# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: `001-audit-compliance-streaming`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Audit Log & Compliance Streaming — a compliance-grade audit system: complete, queryable record of privileged actions, streamed to an external SIEM, with retention and legal hold, redaction, tamper-evidence, and scoped access for site and org admins. Released behind `[audit] COMPLIANCE = false`."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Complete, attributable record of privileged actions (Priority: P1)

Mina (security reviewer) and Dana (compliance) need to answer "who did what, when" for every privileged action across authentication, repositories, organizations, packages, Actions and administration. Each recorded event names the actor (user, access token or runner), the action, the target, the time, the source IP and a context describing exactly what changed (for example old and new value of a setting).

**Why this priority**: Everything else (streaming, retention, scoping) is built on a complete and trustworthy record.

**Independent Test**: With the feature enabled, perform one privileged action per subsystem (including as a service account and as an administrator) and confirm each appears with all attributes.

**Acceptance Scenarios**:

1. **Given** auditing is enabled, **When** a user changes a repository's visibility, **Then** an event records actor, action, target, timestamp, source IP and old and new visibility.
2. **Given** an API token is used to add an organization member, **Then** the event identifies both the token and its owning user as actor.
3. **Given** an account flagged as a service account performs a privileged action, **Then** the action is recorded and marked as coming from a service account.
4. **Given** a runner performs a privileged action, **Then** the runner is recorded as actor.
5. **Given** an action fails authorization or is denied, **Then** the attempt is recorded as denied.

---

### User Story 2 - Secrets never appear in the audit log (Priority: P1)

Mina needs assurance that passwords, tokens, keys and other credentials are never stored, streamed, exported or shown, whichever field carries them, in whichever representation.

**Why this priority**: Leaking secrets through a log read by many people is a security incident in itself.

**Independent Test**: Trigger actions whose parameters contain secrets in listed fields, in unlisted fields, nested objects, and free-text values; inspect storage, query results, exports and streamed output.

**Acceptance Scenarios**:

1. **Given** an action carries a value in a sensitive-listed field (such as `password`, `token`, `secret`, `private_key`), **Then** the stored, queried and streamed value is `***`.
2. **Given** a field name is listed in a different case, nested, or inside an array, **Then** it is still redacted.
3. **Given** a secret-looking value (access token, private key block, credential embedded in a URL) is in a field that is not on the list, **Then** it is still redacted.
4. **Given** the sensitive-field list is edited, **Then** the change applies to newly recorded events and the edit itself is audited.
5. **Given** the old and new value of a changed secret setting would be captured, **Then** neither value is recorded, only that it changed.

---

### User Story 3 - Scoped querying and export (Priority: P1)

Sofia (site admin) queries all events. Ravi (org admin) queries only his organization's events. Dana exports large result sets for auditors. Filters: time range, actor, action, target, scope.

**Why this priority**: Access control over the audit log is a core security property and the main way the log is consumed.

**Independent Test**: As each persona, query with every filter, with crafted scope values, and export a large range.

**Acceptance Scenarios**:

1. **Given** Ravi administers org A only, **When** he queries with scope instance, scope org B, or no scope, **Then** he receives only org A events or an authorization error, never other scopes' data.
2. **Given** a non-admin or anonymous user, **When** they query, **Then** access is denied.
3. **Given** Sofia queries, **Then** she can see all events and filter to one organization or the instance.
4. **Given** more matching events than one page, **Then** results are paginated with stable ordering and no skipped or duplicated events.
5. **Given** a large export, **Then** it streams as NDJSON without loading the full result in memory, and honors the same scope checks and redaction.
6. **Given** Ravi loses org admin rights, **Then** he loses audit access immediately.

---

### User Story 4 - Tamper-evident, durable log (Priority: P1)

Mallory (insider, possibly a site admin) must not be able to forge, alter or erase audit records to hide activity. Mina can verify integrity on demand.

**Why this priority**: Compliance value depends on trust in the log, including against administrators.

**Independent Test**: As site admin, attempt to edit, delete, reorder or inject events through every exposed interface, then run chain validation.

**Acceptance Scenarios**:

1. **Given** any user including a site admin, **Then** no interface edits or deletes individual events; only the retention process removes events, and only per policy and holds.
2. **Given** integrity protection is on, **When** an event is modified, removed or inserted directly in storage, **Then** on-demand validation reports the first broken position.
3. **Given** integrity protection is on, **When** validation runs on an untouched log, **Then** it reports success.
4. **Given** events are purged by retention, **Then** validation distinguishes legitimate purge from tampering via a recorded purge checkpoint.
5. **Given** users can supply input that reaches events (names, messages), **Then** they cannot forge another actor, action or an event boundary.

---

### User Story 5 - Stream events to a SIEM (Priority: P2)

Sofia configures an HTTPS or TLS syslog destination; events are forwarded as they occur, batched, retried on failure, with periodic health probes. Aether Payments forwards to Splunk. An organization may configure its own destination for its own events.

**Why this priority**: Primary integration value, but depends on the record (P1).

**Independent Test**: Configure destinations against a test receiver, produce events, interrupt the receiver, and restore it.

**Acceptance Scenarios**:

1. **Given** a destination is configured, **When** events occur, **Then** they are delivered in order, batched, in NDJSON (HTTPS) or RFC 5424 (syslog).
2. **Given** the destination is down, **Then** delivery is retried with backoff, no events are lost or duplicated beyond at-least-once semantics, and health is shown as unhealthy.
3. **Given** a destination URL is plain HTTP, non-TLS, or targets a disallowed address (loopback, link-local, private networks, cloud metadata) under the instance network policy, **Then** it is rejected on save and again at delivery time, including after redirects and DNS changes.
4. **Given** an org admin sets an org destination, **Then** only that org's events are sent there, and the URL is subject to the same network policy and TLS rules, and the destination's credentials are never readable back.
5. **Given** an event is streamed, **Then** it has already been redacted and sanitized.
6. **Given** the audit log is unaffected when a destination fails, **Then** recording never blocks or fails user actions.

---

### User Story 6 - Retention and legal hold (Priority: P2)

Sofia sets how long events are kept; a cleanup job purges older events. Larch & Finch place legal holds on an org, a user or a time range, exempting those events from purge until lifted.

**Why this priority**: Required for compliance, but depends on the record.

**Independent Test**: Set short retention with and without holds and run cleanup.

**Acceptance Scenarios**:

1. **Given** retention is N days, **When** cleanup runs, **Then** unheld events older than N days are removed and newer ones are kept.
2. **Given** an active hold covers an event, **Then** cleanup keeps it regardless of age.
3. **Given** a hold is lifted, **Then** its events become purgeable on the next run.
4. **Given** a non-site-admin, **Then** they cannot change retention or holds.
5. **Given** any retention, hold or destination change, **Then** an audit event records actor, old value and new value.
6. **Given** retention is shortened, **Then** the change is confirmed explicitly and cannot silently purge held events.

---

### User Story 7 - Manage audit settings in the UI (Priority: P3)

Sofia manages destinations, retention, holds and the sensitive-field list under Admin → Audit; Ravi manages his org's destination and views his org's events under Org → Audit.

**Why this priority**: Convenience; the same operations are available through the API.

**Independent Test**: Perform each management operation in the UI as each persona.

**Acceptance Scenarios**:

1. **Given** Sofia opens Admin → Audit, **Then** she can manage all settings and view events and destination health.
2. **Given** Ravi opens Org → Audit, **Then** he sees only org-scoped controls and events.
3. **Given** the feature flag is off, **Then** no new pages, endpoints or behavior are exposed.

---

### Edge Cases

- Event volume spikes: recording and streaming must not block user actions; backlog is bounded and overflow is itself reported, never silent.
- Audit store unavailable: privileged actions either fail closed or the loss is detected; a gap is never silent.
- Event context contains oversized, binary or control-character values: truncated and sanitized; syslog and NDJSON framing cannot be broken by newlines or delimiters in values.
- An actor is later deleted or renamed: events keep a durable actor identity.
- An organization is deleted: its events remain queryable by site admins and remain subject to retention and holds.
- A hold range overlaps retention boundary or hold scope covers a deleted user.
- Clock skew or events recorded out of order: ordering uses a monotonic sequence, not only timestamps.
- Both site and org destinations exist: org events go to both; the org destination never receives other orgs' events and cannot suppress the site stream.
- Event for which an actor is unknown (failed login): recorded with attempted identity and source IP.
- Enabling the flag on an instance with existing audit records: existing records are retained and chain starts from a recorded checkpoint.

## Requirements *(mandatory)*

### Functional Requirements

**Event model and completeness**

- **FR-001**: System MUST record, for every privileged action, an event with actor (user, token or runner), action, target, timestamp, source IP and a context of request parameters and affected fields (including old and new values).
- **FR-002**: System MUST cover privileged actions across authentication, repositories, organizations, packages, Actions and administration, using stable action names such as `secret.create`, `member.add`, `repo.visibility.change`.
- **FR-003**: System MUST NOT exclude any actor or action from the log. Actions by service accounts MUST be recorded and identifiable as such; no setting may suppress recording.
- **FR-004**: System MUST record denied and failed privileged attempts, marked with outcome.
- **FR-005**: System MUST attribute events to a durable actor identity that survives rename or deletion, including the acting token and owning user.
- **FR-006**: Flagging or unflagging an account as a service account MUST be an administrative action, audited, with old and new value.

**Confidentiality**

- **FR-007**: System MUST redact values before storage, streaming, export and display, replacing them with `***`.
- **FR-008**: Redaction MUST apply by field name (case-insensitive, at any nesting depth, including arrays) and by value pattern for recognizable credentials (tokens, private keys, credentials in URLs, authorization headers), regardless of the field carrying them.
- **FR-009**: Changes to secret-bearing settings MUST record that a change occurred, never the old or new secret value.
- **FR-010**: Site admins MUST be able to extend the sensitive-field list, but MUST NOT be able to remove built-in entries. Edits are audited.
- **FR-011**: Stored destination credentials MUST NOT be returned by any read interface.

**Access and querying**

- **FR-012**: Site admins MUST be able to query all events; org admins MUST be able to query only their own organization's events; no one else may read the log.
- **FR-013**: Scope MUST be enforced on the server from the caller's authorization; a client-supplied scope parameter may only narrow the result to a slice the caller is already authorized for, and an unauthorized scope MUST yield an authorization error without revealing whether data exists.
- **FR-014**: Queries MUST support filters on time range, actor, action, target and scope, with stable pagination and bounded page size.
- **FR-015**: Exports MUST stream as NDJSON with the same authorization, scope and redaction as queries.
- **FR-016**: Reads of the audit log by an admin MUST themselves be recorded.
- **FR-017**: Query and export interfaces MUST be available at admin and organization paths for audit (`/admin/audit/…`, `/orgs/{org}/audit/…`), requiring the matching admin permission for management.

**Tamper evidence and durability**

- **FR-018**: System MUST offer no interface to edit or delete individual events, and no interface to insert events from external input.
- **FR-019**: System MUST support a hash chain over events that includes each event's predecessor and a monotonic sequence, so edits, removals and insertions are detectable.
- **FR-020**: An administrator MUST be able to validate the chain on demand and receive the position of the first inconsistency; validation MUST account for legitimate retention purges via recorded checkpoints.
- **FR-021**: Chain validation runs and purge operations MUST themselves be recorded.
- **FR-022**: Values from user input MUST be sanitized or encoded so they cannot forge fields, events or serialization boundaries.
- **FR-023**: If an event cannot be durably recorded, the system MUST NOT lose it silently: it MUST either fail the action or retain the event for later recording and raise a visible alert.

**Streaming**

- **FR-024**: Site admins MUST be able to configure a destination (HTTPS or TLS syslog) to which events are forwarded as they occur, in batches, with retry and backoff on failure.
- **FR-025**: System MUST probe destination health periodically and show status and last-success time to admins.
- **FR-026**: Orgs MAY configure their own destination for their organization's events only; org events also continue to reach the site destination.
- **FR-027**: Destination URLs, whether site or org level, MUST require TLS and MUST be validated against the instance network policy at save time and at every delivery attempt, including redirects and resolved addresses.
- **FR-028**: Delivery MUST authenticate to the destination where it supports authentication (for example a token or client certificate).
- **FR-029**: Events MUST be redacted and sanitized before streaming; failure of streaming MUST NOT block or fail user actions.

**Format**

- **FR-030**: Events MUST serialize to NDJSON for query, export and HTTPS streaming, and to RFC 5424 syslog for syslog destinations, with values escaped per each format so they cannot break framing.

**Retention and legal hold**

- **FR-031**: Site admins MUST be able to set a retention age; a scheduled cleanup MUST remove events older than it, except events under an active hold.
- **FR-032**: Site admins MUST be able to place a hold on an organization, a user or a time range, and lift it.
- **FR-033**: Only site admins can change retention, holds and destinations (org admins only their own org's destination); every change MUST be audited with actor, old value and new value.
- **FR-034**: Retention and hold changes MUST require explicit confirmation and be rejected if they would shorten retention below a configurable safe minimum.

**Management and rollout**

- **FR-035**: Destinations, retention, holds and the sensitive-field list MUST be manageable under Admin → Audit and, org-scoped, Org → Audit.
- **FR-036**: The whole capability MUST be off by default behind `[audit] COMPLIANCE = false`; with it off, existing behavior is unchanged and none of the new interfaces are reachable.

### Key Entities

- **Audit Event**: One recorded privileged action. Attributes: sequence number, timestamp, actor identity (user, token, runner; service-account marker), action, target, organization scope, outcome, source IP, context, hash and previous hash.
- **Stream Destination**: Endpoint, type (HTTPS/syslog), owner (instance or organization), authentication credential (write-only), health status and last success.
- **Retention Policy**: The instance-wide retention age and safe minimum.
- **Legal Hold**: Scope (organization, user or time range), placed-by, placed and lifted times, reason.
- **Sensitive-Field List**: Built-in and admin-added field names.
- **Integrity Checkpoint**: Record of chain state at purge or enablement time, used to validate across purges.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In security review, 100% of the in-scope privileged actions (one test per subsystem and per actor type, including service accounts and denied attempts) appear in the log with all required attributes.
- **SC-002**: Zero secret values found in stored events, query results, exports or streamed output across a test corpus covering listed fields, unlisted fields, nesting and value patterns.
- **SC-003**: Zero cross-scope reads: every attempt by an org admin, non-admin or anonymous user to obtain another scope's events is refused.
- **SC-004**: 100% of simulated tampering (edit, delete, insert, reorder) is detected by chain validation, and an untouched log validates cleanly.
- **SC-005**: No interface exists through which an administrator can remove or alter an individual event, and every retention, hold, destination, sensitive-list and service-account change appears in the log.
- **SC-006**: With a healthy destination, 99% of events are delivered within 30 seconds; after an outage of up to one hour, 100% of events are delivered once the destination recovers.
- **SC-007**: 100% of destination URLs that are non-TLS or violate the instance network policy are rejected, at save and at delivery.
- **SC-008**: Auditors can run a filtered query returning the first page in under 5 seconds on a log of 10 million events, and export 1 million events without failure.
- **SC-009**: Cleanup removes 100% of eligible events and 0% of held events in test runs.
- **SC-010**: With the flag off, the existing test suite's behavior is unchanged and new endpoints are unreachable.

## Assumptions

- The feature builds on the repository's existing audit trail rather than replacing it; existing recorded events are preserved.
- **Service accounts (PRD 6.7)**: the PRD's exclusion of service-account actions conflicts with goal G1 and with the insider threat model (a privileged account could be flagged to act untraced). Decision: service-account actions are recorded and labeled, not excluded.
- **Field values "as provided" (PRD 6.6)**: conflicts with redaction (G2) and framing safety. Decision: values are escaped and sanitized per format after redaction.
- **Redaction by name only (PRD 6.5)**: insufficient for G2. Decision: add value-pattern redaction and never capture old/new values of secret settings; built-in list entries cannot be removed.
- **Scope parameter (PRD 6.3)**: treated as a narrowing filter only; authorization derives from the caller.
- **Per-org destination (PRD 6.2)**: org-admin-supplied URLs are untrusted; same TLS and network policy checks as site destinations, with write-only credentials.
- **Admin tampering (G4)**: absence of an edit/delete interface is not sufficient; a hash chain plus audited retention changes and purge checkpoints are required. Direct database access by an operator is detectable but not preventable; external streaming provides an independent copy.
- **Hash chain default (open question)**: on by default whenever `COMPLIANCE = true`; it remains optionally disabled only via explicit configuration, and disabling is itself audited.
- **Default retention (open question)**: 365 days, with a configurable safe minimum of 90 days.
- **Site vs org streaming precedence (open question)**: not exclusive; events for an org go to both the site destination and the org's own destination.
- Delivery semantics are at-least-once; receivers deduplicate using the event sequence number.
- Non-goals: a full SIEM, performance monitoring, auditing of unauthenticated read traffic. Saved queries and anomaly hints are deferred to the next release.
- Target release 1.29; the capability ships disabled by default.
