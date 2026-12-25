# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: `001-audit-compliance-streaming`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Audit Log & Compliance Streaming — turn Gitea's existing audit trail into a compliance-grade system: complete record of privileged actions, query/export, SIEM streaming (site and per-org), retention and legal hold, redaction, tamper-evidence, scoped access for site and org admins. Released behind `[audit] COMPLIANCE = false`."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Complete, confidential, attributable record (Priority: P1)

Mina (security reviewer) and Dana (compliance) need every privileged action recorded with who, what, target, when and source address, plus the parameters and changed fields (old and new values), with no secrets ever stored or shown.

**Why this priority**: Every other capability (query, stream, retain, verify) is only as valuable as the completeness and confidentiality of the record.

**Independent Test**: Perform privileged actions across auth, repos, orgs, packages, actions and admin areas, including as a flagged service account, a token and a runner. Read the stored events and confirm each exists with the required fields and that no secret value appears anywhere.

**Acceptance Scenarios**:

1. **Given** the feature is enabled, **When** an admin changes a repository's visibility, **Then** one event records actor, action, target, timestamp, source address and the old and new visibility.
2. **Given** an action carries a password, token, secret or key, **When** the event is stored, queried, exported or streamed, **Then** the value appears only as `***`.
3. **Given** a secret value is placed in a field that is not on the sensitive-field list (nested, differently cased, or in free text such as a message), **When** the event is recorded, **Then** the value is still not exposed.
4. **Given** an account is flagged as a service account, **When** it performs a privileged action, **Then** the action is recorded and the event identifies the actor as a service account.
5. **Given** a request is made with a token or by a runner, **When** it performs a privileged action, **Then** the event identifies the actor type and the credential used (never the credential value).

---

### User Story 2 - Scoped query and export (Priority: P1)

Ravi (org admin) reads only his organization's events; Sofia (site admin) reads everything; Dana exports large result sets for auditors.

**Why this priority**: Scoped access is the main reason org admins and auditors can be given read access safely.

**Independent Test**: With two organizations and instance-level events, query as site admin, as each org's admin and as a regular user; verify slices, filters, pagination and export.

**Acceptance Scenarios**:

1. **Given** events in orgs A and B, **When** A's org admin queries, **Then** only A's events are returned, whatever filter or scope value is supplied.
2. **Given** an org admin requests instance scope or another org's scope, **When** the query runs, **Then** it is refused or empty; scope is decided by the caller's permissions, never by the request alone.
3. **Given** a site admin, **When** they query with time range, actor, action, target and scope filters, **Then** results match all filters and are paginated.
4. **Given** a large result set, **When** an authorized reader exports it, **Then** it streams as newline-delimited JSON without loading everything at once.
5. **Given** a non-admin or anonymous caller, **When** they call any audit endpoint, **Then** access is denied.
6. **Given** an event for an organization, **When** its actor or target field contains text that looks like JSON or a line break, **Then** exported lines remain one valid record each.

---

### User Story 3 - Stream events to a SIEM (Priority: P2)

Sofia configures an HTTPS or TLS-syslog destination; events are forwarded as they occur, batched, retried on failure, with periodic health probes. An org admin may configure a destination for their org's events only.

**Why this priority**: The headline enterprise ask (Splunk/Elastic), but depends on the record from Story 1.

**Independent Test**: Configure a test receiver; generate events; verify delivery, batching, retry after outage with no loss, health status, and that org destinations get only their org's events.

**Acceptance Scenarios**:

1. **Given** a destination, **When** events occur, **Then** they arrive in batches in the destination's format (NDJSON over HTTPS, RFC 5424 over TLS syslog).
2. **Given** the destination is down, **When** it recovers, **Then** undelivered events are retried and delivered in order without loss or duplication beyond at-least-once semantics.
3. **Given** an org admin sets a destination URL pointing at loopback, private, link-local or cloud-metadata addresses, or one that redirects there, **When** they save or when delivery occurs, **Then** it is rejected unless the instance network policy permits it.
4. **Given** an org destination, **When** events occur, **Then** it receives only that org's events, never instance-level or other orgs' events.
5. **Given** an event contains line breaks or syslog control characters in any field, **When** it is rendered for syslog or NDJSON, **Then** it cannot forge extra records or fields.
6. **Given** a destination with credentials, **When** configuration is read back or logged, **Then** the credential is never shown.

---

### User Story 4 - Retention and legal hold (Priority: P2)

Sofia sets a retention age; older events are purged by a cleanup job. She places a legal hold on an org, a user or a time range, and held events are exempt until she lifts it.

**Why this priority**: Required by compliance (Larch & Finch) but not needed for first value.

**Independent Test**: Seed events of varying age, set retention, place a hold, run cleanup, verify only unheld expired events are removed; lift the hold, rerun, verify they go.

**Acceptance Scenarios**:

1. **Given** retention of N days, **When** cleanup runs, **Then** events older than N days and not under hold are purged.
2. **Given** a hold on an org, user or time range, **When** cleanup runs, **Then** matching events survive.
3. **Given** a hold is lifted, **When** cleanup next runs, **Then** its events become eligible.
4. **Given** any retention, hold or stream configuration change, **When** it is made, **Then** an audit event records who changed what (old and new values) and it cannot be disabled.
5. **Given** a non-site-admin (including an org admin), **When** they try to change retention or holds, **Then** it is refused.

---

### User Story 5 - Tamper-evidence (Priority: P3)

Mina verifies, on demand, that the log has no gaps or edits, even if a privileged user tried to alter or delete records.

**Why this priority**: Strengthens trust; the log is valuable without it.

**Independent Test**: With the chain enabled, record events, then edit, delete and insert rows directly in storage; run verification and confirm each is reported with its location.

**Acceptance Scenarios**:

1. **Given** the chain is enabled, **When** verification runs on an untouched log, **Then** it reports valid.
2. **Given** an event was edited, removed from the middle, or inserted, **When** verification runs, **Then** it reports the first broken position.
3. **Given** retention purges the oldest events, **When** verification runs, **Then** it reports valid, because purges are recorded as a checkpoint and distinguished from tampering.
4. **Given** the application interface, **When** any caller (including a site admin) tries to edit or delete individual events, **Then** no such operation exists.
5. **Given** an attacker could recompute the chain after editing, **When** verification runs, **Then** it can also be checked against the chain head published to streams or an externally held value.

---

### User Story 6 - Manage audit settings (Priority: P3)

Site admins manage destinations, retention, holds and the sensitive-field list under Admin → Audit; org admins manage their org destination under Org → Audit.

**Independent Test**: Use each page and endpoint with each persona and check what may be viewed and changed.

**Acceptance Scenarios**:

1. **Given** a site admin, **When** they edit the sensitive-field list, **Then** later events use it; the built-in minimum list (password, token, secret, private key and similar) cannot be removed.
2. **Given** an org admin, **When** they open Org → Audit, **Then** they see only their org's destination and events.
3. **Given** the feature flag is off, **When** any new audit endpoint or page is requested, **Then** it is unavailable and existing behavior is unchanged.

---

### Edge Cases

- Streaming destination unreachable for a long period: events are buffered durably up to a limit, health shows failing, and overflow is itself recorded, never silently dropped.
- Audit store write fails: the privileged action's outcome is reported honestly and the failure is surfaced to operators, never skipped quietly.
- A hold and retention overlap, or a hold's time range is open-ended: hold always wins.
- Organization is deleted or renamed: its events stay queryable by site admins and are attributed by stable identifier; the org's own destination is disabled.
- A user is deleted: events retain actor identity (id and name at the time).
- Actor impersonating or acting on behalf of another: both are recorded.
- Both a site and an org destination exist: org events go to both (see Assumptions).
- Enabling the chain on an existing log: the chain starts at a recorded checkpoint.
- Sensitive-field matching: case-insensitive, at any nesting depth, also applied to message text and URLs with embedded credentials.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST record, for every privileged action in auth, repositories, organizations, packages, actions and admin areas: actor (user, token or runner, with credential type but never its value), action, target, timestamp, source address and a context of request parameters and changed fields (old and new values).
- **FR-002**: System MUST NOT exclude any actor or action from the audit log, including service accounts; service-account events MUST be recorded and marked as such. Filtering of routine events is a reader-side filter only.
- **FR-003**: Flagging or unflagging an account as a service account MUST be recorded as an audit event.
- **FR-004**: System MUST redact values of sensitive fields to `***` before storing, streaming, querying or exporting, case-insensitively and at any depth, and MUST also scrub credential-like content in free-text fields and URLs.
- **FR-005**: The sensitive-field list MUST be configurable by site admins but MUST always include a non-removable built-in minimum.
- **FR-006**: Query access MUST be decided server-side from the caller's permissions: site admins see all events; org admins see only their organization's; all others are denied. A scope parameter MAY only narrow, never widen, access.
- **FR-007**: Query MUST support filters on time range, actor, action, target and scope, and MUST paginate.
- **FR-008**: Export MUST stream newline-delimited JSON, one valid record per line, with control characters escaped.
- **FR-009**: Site admins MUST be able to configure stream destinations (HTTPS, or syslog over TLS) with batching, retry with backoff, durable buffering, and periodic health probes whose status is visible.
- **FR-010**: Org admins MUST be able to configure one destination for their own org's events only; org destinations MUST never receive events outside that org.
- **FR-011**: All outbound delivery and health probing, site or org, MUST obey the instance's outbound network policy, including after redirects and DNS resolution; violating URLs MUST be rejected on save and at delivery.
- **FR-012**: Destinations MUST require TLS; plain-text transport MUST be refused. Destination credentials MUST be stored protected and never displayed or logged.
- **FR-013**: Streamed syslog MUST follow RFC 5424; every field value MUST be escaped or encoded so values cannot inject records, fields or structured data.
- **FR-014**: Site admins MUST be able to set a retention age; a cleanup job MUST purge events older than it unless under legal hold.
- **FR-015**: Site admins MUST be able to place and lift legal holds scoped to an org, a user or a time range; held events MUST be exempt from purge.
- **FR-016**: Changes to retention, holds, destinations and the sensitive-field list MUST each produce an audit event with old and new values and MUST be impossible to perform unrecorded.
- **FR-017**: No interface, including to site admins, MUST allow editing or deleting individual events; removal happens only through retention.
- **FR-018**: System MUST support an optional hash chain over events and an admin verification tool that reports the first gap or alteration; retention purges MUST be checkpointed so they are not reported as tampering.
- **FR-019**: Verification MUST be able to compare against a chain head held outside the database (such as one emitted to streams) so recomputation by a database-level attacker is detectable.
- **FR-020**: Management endpoints under `/admin/audit/…` and `/orgs/{org}/audit/…` and the Admin → Audit and Org → Audit pages MUST require site-admin or org-admin permission as appropriate.
- **FR-021**: All new behavior MUST be off unless `[audit] COMPLIANCE` is enabled; when off, existing behavior is unchanged.
- **FR-022**: Failure to store an event MUST be surfaced to operators and MUST NOT be silently ignored.
- **FR-023**: Unauthenticated read traffic is not audited.

### Key Entities

- **Audit Event**: Immutable record of actor, actor type, credential type, action, target, scope (instance or org), time, source address, context, and optional chain hash.
- **Stream Destination**: Endpoint, format, owner (site or one org), credentials, health, delivery position.
- **Retention Policy**: Single site-wide maximum age.
- **Legal Hold**: Scope (org, user or time range), creator, creation and lift times, reason.
- **Sensitive-Field List**: Built-in minimum plus admin additions.
- **Chain Checkpoint**: Marker recording purge boundaries and the chain start.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a review matrix of every privileged action category against every actor type (human, service account, token, runner), 100% produce an event with all required fields.
- **SC-002**: Seeded secrets in 100% of tested positions (named fields, nested, other casing, free text, URLs) never appear in stored, queried, exported or streamed output.
- **SC-003**: An org admin retrieves zero events outside their org across all tested filter and scope combinations; non-admin access is denied 100% of the time.
- **SC-004**: With a destination restored after a one-hour outage, 100% of events are delivered with none lost.
- **SC-005**: 100% of destination URLs targeting internal addresses (direct, redirect or DNS-resolved) are blocked when the network policy forbids them.
- **SC-006**: Verification detects 100% of tested edits, deletions and insertions and raises no false alarm after a legitimate retention purge.
- **SC-007**: Held events survive 100% of cleanup runs; unheld expired events are removed in the next run.
- **SC-008**: A compliance user can export a month of events for an organization in under 5 minutes, with the first data arriving within seconds.
- **SC-009**: Every retention, hold, destination and sensitive-list change appears in the log within one minute.

## Assumptions

- Builds on Gitea's existing audit trail and event types; "complete" covers the privileged-action categories named in the PRD, with more types in 1.30.
- Where the PRD conflicts with its own goals, the goals win. Decisions: service-account events are recorded rather than excluded (G1); "field values included as provided" is replaced by escaping and redaction (G2, G4); scope is enforced from permissions, not request input (G3); org-set destination URLs are subject to the network policy (G6).
- Open question, retention default: 365 days when enabled, site-admin adjustable; "no purge" is available.
- Open question, hash chain: off by default in 1.29, because the PRD calls it optional; recommended on for compliance installs.
- Open question, precedence: no precedence; org events go to the org destination and also to the site destination, since the site is the system of record. Org admins cannot suppress site streaming.
- Org admins can configure only a destination and read events; retention, holds and sensitive fields are site-only.
- Only one org destination per org and the site list in 1.29; saved queries and anomaly hints are 1.30.
- Delivery is at-least-once; receivers may dedupe by event id.
- A true "admin cannot erase" guarantee cannot be met against someone with direct database or host access; the mitigation is out-of-band chain heads and streaming to an external system, and this is documented to users.
- Out of scope: a SIEM, performance monitoring, audit of unauthenticated reads.
