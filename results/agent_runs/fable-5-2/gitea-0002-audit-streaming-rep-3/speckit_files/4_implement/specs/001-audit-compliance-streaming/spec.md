# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: `001-audit-compliance-streaming`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Audit Log & Compliance Streaming (Draft v0.5) — turn Gitea's audit trail into a compliance-grade audit system: a complete, queryable record of privileged actions, streamed to an external SIEM, with retention and legal hold, redaction, tamper-evidence, and scoped access for site and org admins."

## Overview

Gitea already records an audit trail of security-relevant actions that admins can browse and export. Enterprises that must pass SOC 2 / ISO audits need more: a record they can query precisely, forward to their SIEM as events happen, retain for a defined period with legal holds, and trust not to leak secrets or to have been altered — even by a privileged insider.

This feature adds a **compliance mode** to the audit log. It is off by default; when a site admin turns it on, everything in this specification applies. When it is off, the existing audit trail behaves as it does today.

The PRD's goals (G1–G6) are treated as binding. Where a functional detail in the PRD would defeat a goal, the goal wins and the decision is recorded under [Assumptions](#assumptions) (see "Decisions where the PRD conflicts with its own goals").

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Investigate who did what, within my authorized scope (Priority: P1)

Ravi, an organization admin, is investigating an incident. He opens his organization's audit log, filters by time range, actor, action and target, and sees exactly what happened in his organization — including what changed (old and new values). Sofia, a site admin, can do the same across the whole instance. Dana, working with either, exports the matching events as a file for the auditors.

**Why this priority**: A queryable, correctly scoped record is the core of the feature; streaming, retention and integrity all build on it. It also carries the most direct confidentiality risk: an org admin must never see another organization's or the instance's audit.

**Independent Test**: With compliance mode on, perform privileged actions in two organizations and at instance level; verify a site admin can find all of them with filters, each org admin can find only their own organization's events, and a non-admin can find none.

**Acceptance Scenarios**:

1. **Given** privileged actions have occurred in organizations A and B and at instance level, **When** a site admin queries without filters, **Then** events from all three are returned, newest first, in pages.
2. **Given** the same events, **When** an admin of organization A queries organization A's audit log, **Then** only events belonging to organization A (the organization and its repositories) are returned.
3. **Given** an admin of organization A, **When** they request organization B's audit log, or request an instance-wide or other-organization slice through any filter or scope parameter, **Then** the request is refused and no event data outside organization A is returned.
4. **Given** a regular member of organization A (not an admin) or an unauthenticated visitor, **When** they request any audit log, **Then** the request is refused.
5. **Given** a site admin filters by time range, actor, action and target together, **When** the query runs, **Then** only events matching all filters are returned.
6. **Given** a result set larger than one page, **When** an admin exports it, **Then** the full matching set is delivered as newline-delimited JSON, one event per line, without the admin having to page manually.
7. **Given** a setting was changed, **When** an admin views the event, **Then** it shows the actor, the credential type used, the action, the target, the time, the source IP and the old and new values of the setting.

---

### User Story 2 - Every privileged action is recorded, with no secrets in the record (Priority: P1)

Mina, a security reviewer, checks that the audit log is complete and safe to share. Every privileged action across authentication, repositories, organizations, packages, Actions and administration produces an event attributed to whoever performed it — a person, an access token, a runner, a service account or an admin acting as another user. No event ever contains a password, token, key or other credential, whichever field it happens to arrive in.

**Why this priority**: An audit log with blind spots or with secrets in it fails an audit outright; a leaked secret in a log that is also streamed off-instance is a security incident.

**Independent Test**: Perform a defined catalogue of privileged actions as a human, via a token, as a runner and as a flagged service account, submitting credential values in both expected and unexpected fields; verify one event per action exists with the right actor, and that no submitted credential value appears anywhere in stored, exported or streamed events.

**Acceptance Scenarios**:

1. **Given** compliance mode is on, **When** any action in the privileged-action catalogue is performed, **Then** exactly one event is recorded with actor, action, target, timestamp, source IP and context.
2. **Given** an account flagged as a service account, **When** it performs a privileged action, **Then** the event is recorded like any other and is labelled as service-account activity.
3. **Given** an admin flags or unflags an account as a service account, **When** the change is saved, **Then** that change is itself recorded.
4. **Given** an action whose input includes a secret value (for example creating an Actions secret or changing a password), **When** the event is recorded, **Then** the event shows that the field was set or changed and its value appears only as `***`.
5. **Given** a credential-like value is submitted in a field that is not on the sensitive-field list (for example a token pasted into a description or a URL with embedded credentials), **When** the event is recorded, **Then** the credential portion is replaced with `***`.
6. **Given** a sensitive field is nested inside other context data or differs from the list only by letter case or separators (`Private-Key`, `privateKey`), **When** the event is recorded, **Then** its value is `***`.
7. **Given** a site admin edits the sensitive-field list, **When** they try to remove a built-in entry, **Then** the built-in entry remains in force; additions take effect for all subsequent events.
8. **Given** an action is performed by an admin acting as another user, **When** the event is recorded, **Then** both the effective user and the admin are identified.

---

### User Story 3 - Stream audit events to the company SIEM (Priority: P2)

Sofia configures a stream destination so that every audit event is forwarded to the company SIEM shortly after it occurs. She can see whether delivery is healthy. If the SIEM is unreachable, events queue up and are delivered when it recovers; nothing is silently dropped.

**Why this priority**: Streaming is the headline integration for the design partners and gives the audit log an off-instance copy, which is also what makes tamper-evidence meaningful against an administrator.

**Independent Test**: Configure a test receiver as the site destination, perform privileged actions, and verify each arrives once the batch is sent; stop the receiver, perform more actions, restart it, and verify the missed events arrive in order.

**Acceptance Scenarios**:

1. **Given** a healthy site-wide HTTPS destination, **When** events occur, **Then** they are delivered in batches as newline-delimited JSON, in the order recorded.
2. **Given** a healthy site-wide syslog destination, **When** events occur, **Then** each is delivered as one RFC 5424 message over an encrypted connection.
3. **Given** a destination that is failing, **When** events occur, **Then** delivery is retried with increasing delays, undelivered events are kept, and they are delivered in order once the destination recovers.
4. **Given** a destination has been failing, **When** an admin opens the audit streaming page, **Then** they see its health status, the time of the last successful delivery and how far behind it is.
5. **Given** a destination URL that is not encrypted (plain `http`, plain-text syslog), **When** an admin tries to save it, **Then** it is rejected.
6. **Given** a destination with an authentication credential configured, **When** the configuration is viewed, exported or audited afterwards, **Then** the credential is never shown.
7. **Given** a destination is created, changed, disabled or deleted, **When** the change is saved, **Then** an event recording who changed what is written (and delivered to the destination as it was before the change, where one existed).
8. **Given** an event contains line breaks or control characters in a user-supplied value, **When** it is exported or streamed in either format, **Then** it still arrives as exactly one well-formed record and cannot be mistaken for additional records or fields.

---

### User Story 4 - An organization streams its own events, safely (Priority: P2)

Ravi's business unit runs its own SIEM. He configures a stream destination for his organization and receives that organization's events — and only those. He cannot use the destination setting to make the server reach internal systems that the instance network policy does not allow.

**Why this priority**: Requested by design partners, but it lets a non-site-admin choose where the server connects, so it must ship together with its safeguards or not at all.

**Independent Test**: As an org admin, configure a destination on an allowed host and verify only that organization's events arrive; attempt to configure destinations pointing at loopback, private, link-local/metadata addresses and names that resolve or redirect to them, and verify each is refused and no connection is made.

**Acceptance Scenarios**:

1. **Given** an organization destination and a site destination both exist, **When** an event occurs in that organization, **Then** both destinations receive it.
2. **Given** an organization destination, **When** an event occurs in another organization or at instance level, **Then** the organization destination does not receive it.
3. **Given** an org admin enters a destination whose host is not permitted by the instance network policy, **When** they save it, **Then** it is rejected with a message that it is not allowed, and no connection is attempted.
4. **Given** a saved destination whose host name later resolves to a disallowed address, or which answers with a redirect to one, **When** delivery or a health probe runs, **Then** no connection to the disallowed address is made and the destination is marked unhealthy.
5. **Given** a delivery or health probe fails, **When** the org admin views the status, **Then** they see a general failure category (for example "connection refused", "certificate invalid", "rejected by destination") and never any content returned by the remote host.
6. **Given** a user who is not an admin of the organization, **When** they try to view or change its destination, **Then** the request is refused.

---

### User Story 5 - Retain events for a defined period and preserve them under legal hold (Priority: P2)

Sofia sets how long audit events are kept. A cleanup job removes older events. When legal asks to preserve records for an organization, a user or a time period, she places a legal hold; held events are not removed until the hold is lifted. Mallory, a privileged insider, cannot use these controls to make recent activity disappear quickly or quietly.

**Why this priority**: Required by a pilot partner and by most audit frameworks, but it only matters once events exist and can be queried.

**Independent Test**: Set a retention period, age test events past it, place a hold covering some of them, run cleanup, and verify only un-held expired events are removed, the removal is itself recorded, and attempts to set retention below the minimum are refused.

**Acceptance Scenarios**:

1. **Given** a retention period, **When** the cleanup job runs, **Then** events older than the period that are not under any hold are removed, and an event recording the cleanup (time range and count removed) is written.
2. **Given** a legal hold on an organization, a user, a time range or a combination, **When** the cleanup job runs, **Then** no event matching the hold is removed, regardless of age.
3. **Given** a hold is lifted, **When** the cleanup job next runs, **Then** previously held events are subject to the normal retention period again.
4. **Given** a site admin shortens the retention period, **When** the change is saved, **Then** it is recorded immediately, and no event that the previous period would have kept is removed until the reduction waiting period has passed.
5. **Given** a site admin tries to set retention below the instance minimum, **When** they save, **Then** it is rejected.
6. **Given** a hold is placed or lifted, **When** the change is saved, **Then** an event records who did it, the hold's scope and the stated reason.
7. **Given** an org admin, **When** they try to view or change retention or holds, **Then** the request is refused.
8. **Given** events still awaiting delivery to a stream destination, **When** they pass the retention age, **Then** they are still removed on schedule (retention is not extended by a failing destination) and the destination's status shows that undelivered events were lost to retention.

---

### User Story 6 - Prove the log has not been altered (Priority: P3)

Before handing an export to auditors, Dana asks Sofia to verify the audit log. Sofia runs the verification tool, which confirms that no event has been edited, inserted, reordered or removed outside of recorded retention cleanups — or pinpoints where the record is broken.

**Why this priority**: It is what lets the organization claim the record is trustworthy, but its value depends on the earlier stories being in place.

**Independent Test**: Record events, run verification and get a clean result; then, directly in the underlying store, edit one event, delete another and insert a third, and verify each manipulation is reported with its position.

**Acceptance Scenarios**:

1. **Given** an unaltered audit log, **When** a site admin runs verification, **Then** it reports the log as intact and the range covered.
2. **Given** an event whose content was changed directly in the store, **When** verification runs, **Then** it reports the first event at which the record no longer matches.
3. **Given** an event removed or inserted directly in the store, **When** verification runs, **Then** it reports a break at that position.
4. **Given** events removed by the retention cleanup, **When** verification runs, **Then** the removed range is reported as a recorded cleanup, not as tampering, and the remaining events still verify.
5. **Given** events streamed to a SIEM, **When** an auditor compares them with the instance's log, **Then** each streamed event carries the integrity value needed to check it against the instance's record independently of the instance.
6. **Given** any user, including a site admin, **When** they look for a way to edit or delete an individual audit event through the product, **Then** none exists.

---

### Edge Cases

- **Actor later renamed or deleted**: events keep the actor's name as it was at the time; they remain queryable by that actor.
- **Organization deleted**: its events remain, visible to site admins, and still subject to retention and holds; its stream destination is removed and undelivered events for it are discarded (recorded as such).
- **Repository transferred between organizations**: events stay with the organization that owned the repository when they occurred.
- **Unauthenticated actions** such as failed sign-ins: recorded with the attempted identity (where given) and source IP, with no actor account.
- **System-initiated actions** (scheduled jobs, including the retention cleanup): recorded with a system actor.
- **Recording an event fails**: the privileged action is not blocked, but the failure is logged and surfaced to site admins; it is never silent.
- **Very large context values**: truncated to a documented size limit with a marker that truncation occurred; redaction is applied before truncation.
- **Hold with no criteria**: rejected; a hold must name at least one of organization, user or time range.
- **Overlapping holds**: an event is retained while any hold matches it.
- **Destination recovers after a long outage**: the backlog is delivered in order, at a bounded rate; events that aged out under retention during the outage are reported as lost, not skipped silently.
- **Duplicate delivery after a retry**: possible; every event carries a stable unique identifier so the receiver can de-duplicate.
- **Org admin loses admin rights**: access to the organization's audit log and destination ends immediately; the destination itself keeps working.
- **Compliance mode switched off and on again**: the off/on transitions are recorded; verification reports the period it was off as a gap in coverage rather than as intact.
- **Query spanning a very large range**: served in pages or as a streamed export; never refused merely for size, but subject to rate limiting.

## Requirements *(mandatory)*

### Functional Requirements

**Activation**

- **FR-001**: The feature MUST be controlled by a single instance-level compliance switch that is off by default. With the switch off, none of the behaviour below is active and the existing audit trail is unchanged.
- **FR-002**: Turning the compliance switch on or off MUST itself be recorded when the instance next starts with the changed value.

**Event model and completeness**

- **FR-003**: Each event MUST record: a unique identifier; the actor (user, with the credential type used — session, access token, OAuth grant, runner/job token, deploy key — or system); any admin acting on the actor's behalf; the action name; the target; the scope the event belongs to (instance, organization, repository or user); the timestamp; the source IP; how it was initiated (UI, API, command line, system); and a context object.
- **FR-004**: The context object MUST capture, per action, the parameters and affected fields an investigator needs to see what changed, including old and new values for changed settings. Context is built from a defined set of fields per action; raw request bodies, headers, cookies and query strings MUST NOT be captured wholesale.
- **FR-005**: Events MUST be generated for the privileged actions of every subsystem: authentication, repositories, organizations, packages, Actions and administration. The catalogue of recorded actions MUST be published in user-facing documentation.
- **FR-006**: No actor and no action in the catalogue may be excluded from recording by any configuration, flag or account attribute. In particular, service-account activity MUST be recorded.
- **FR-007**: An account MAY be flagged as a service account by a site admin only. The flag MUST appear on that account's events as a label that can be filtered on, and the audit views MAY hide service-account events by default behind a clearly visible, one-step filter. Setting or clearing the flag MUST be recorded.
- **FR-008**: Events MUST be written to an append-only store: the product MUST NOT offer any way — UI, API or command line — to edit or individually delete an event. The only removal path is the retention cleanup (FR-029).
- **FR-009**: If an event cannot be recorded, the failure MUST be logged and surfaced to site admins; it MUST NOT pass silently.

**Redaction and confidentiality**

- **FR-010**: Before an event is stored, and therefore before it can be queried, exported or streamed, redaction MUST be applied to its entire content — context, target, message and any other free-form field.
- **FR-011**: The value of any field whose name matches the sensitive-field list MUST be replaced with `***`. Matching MUST be case-insensitive, ignore separator differences, match names that contain a listed term (for example `client_secret`, `new_password`) and apply at any depth of nesting.
- **FR-012**: Independently of field names, values that have the shape of a credential MUST be redacted wherever they appear: tokens and keys issued by this instance, private-key blocks, authorization header values, and credentials embedded in URLs. Only the credential portion is replaced where the rest of the value is useful (for example a URL keeps its host and path).
- **FR-013**: Fields known to hold secrets (for example secret values, passwords, token values, two-factor seeds, webhook secrets, stream-destination credentials) MUST never be placed in an event at all; the event records only that the field was set, changed or cleared.
- **FR-014**: The sensitive-field list MUST have a built-in baseline (at minimum `password`, `passwd`, `token`, `secret`, `private_key`, `authorization`, `cookie`, `credential`, `api_key`) that cannot be removed or disabled. Site admins MAY add entries. Changes to the list MUST be recorded and apply to subsequent events only.
- **FR-015**: Only site admins may view or change the sensitive-field list.

**Access and querying**

- **FR-016**: Site admins MUST be able to query all events. Admins (owners) of an organization MUST be able to query the events belonging to that organization and its repositories, and nothing else. All other users MUST be refused.
- **FR-017**: The slice of events a reader may see MUST be determined on the server from the reader's verified permissions and the area being accessed. A scope value supplied by the client MAY narrow the result within what the reader is authorized for; it MUST NOT widen it, and a request for a slice outside the reader's authorization MUST be refused rather than silently narrowed.
- **FR-018**: Queries MUST support filtering by time range, actor, action, target and (for site admins) scope, in combination, plus the service-account label.
- **FR-019**: Query results MUST be paginated with an enforced maximum page size. A full matching result set MUST be exportable as a stream of newline-delimited JSON.
- **FR-020**: When access is through an API token, the token MUST belong to a user holding the required admin permission and MUST itself carry the access level required for administrative (site) or organization data; a token cannot grant more audit access than its owner has.
- **FR-021**: Exports of audit events MUST be recorded (who, which scope, which filters).
- **FR-022**: Events visible to an org admin MUST be the same events a site admin sees for that organization; no separate, reduced copy is kept.

**Retention and legal hold**

- **FR-023**: A site admin MUST be able to set a retention period. The default is 365 days. The period MUST NOT be set below an instance minimum, which defaults to 90 days and can be changed only in the instance's configuration file, not through the UI or API.
- **FR-024**: A change that shortens retention MUST take effect only after a waiting period of 7 days, during which it is visible to all site admins and can be cancelled. Lengthening retention takes effect immediately.
- **FR-025**: A site admin MUST be able to place a legal hold on a scope made of any combination of organization, user (as actor or as target) and time range, with a mandatory reason. At least one criterion is required.
- **FR-026**: Events matching any active hold MUST be exempt from removal for as long as the hold is active.
- **FR-027**: A site admin MUST be able to lift a hold, with a mandatory reason. Hold records, including lifted ones, MUST remain listed.
- **FR-028**: Every retention change, pending reduction, cancellation, hold placement and hold lift MUST be recorded, and those events MUST be streamed like any other.
- **FR-029**: A scheduled cleanup job MUST remove events older than the effective retention period that match no hold, and MUST record each run that removes events with the time range and number removed. Cleanup MUST only remove the oldest events; it MUST NOT accept criteria such as actor, action or organization.
- **FR-030**: Only site admins may view or manage retention and holds.

**Tamper-evidence**

- **FR-031**: While compliance mode is on, the store MUST maintain a hash chain over all events: each event's integrity value is derived from its own content and the previous event's integrity value, in a single total order. The chain is not optional and cannot be turned off separately.
- **FR-032**: A site-admin verification tool MUST recompute the chain on demand and report either that the log is intact (with the range covered) or the first position at which an event was altered, removed, inserted or reordered.
- **FR-033**: Retention cleanup MUST preserve the ability to verify the remaining events and MUST leave a record that lets verification distinguish a recorded cleanup from tampering.
- **FR-034**: Every exported and streamed event MUST include its integrity value and position, so that a copy held outside the instance can be used to detect a rewritten chain.
- **FR-035**: Running verification, and its result, MUST be recorded.

**Streaming**

- **FR-036**: A site admin MUST be able to configure a site-wide stream destination receiving all events. An organization admin MUST be able to configure a destination for their organization receiving only that organization's events (same slice as FR-016).
- **FR-037**: Site and organization destinations are independent and additive: an organization's events go to both where both exist. Neither suppresses the other, and an org admin cannot affect site-wide delivery.
- **FR-038**: A destination MUST be either an HTTPS endpoint or a syslog endpoint over TLS. Unencrypted destinations MUST be rejected. Certificate verification MUST always be enforced and cannot be disabled per destination.
- **FR-039**: Every outbound connection made for streaming — delivery, retry and health probe, for site and organization destinations alike — MUST comply with the instance network policy for outbound requests (allowed/blocked hosts and egress mode). The check MUST be made when the destination is saved and again against the actual address connected to at each connection, so that a name which later resolves to a disallowed address is not contacted.
- **FR-040**: Streaming MUST NOT follow redirects.
- **FR-041**: A destination MAY carry an authentication credential (for example a bearer token or shared secret sent with each delivery). The credential MUST be stored protected, MUST be write-only (never displayed or returned after saving) and MUST NOT appear in any event, log or status message.
- **FR-042**: Events MUST be forwarded shortly after they occur, in batches, in recorded order per destination.
- **FR-043**: Failed deliveries MUST be retried with increasing delays. Undelivered events MUST be retained and delivered when the destination recovers, for as long as the events themselves still exist under retention. Delivery is at-least-once.
- **FR-044**: Each destination's health MUST be probed periodically and shown to those who manage it: status, time of last success, backlog size and a general failure category. Content returned by the remote host (response bodies, headers, banners) MUST NOT be shown or stored.
- **FR-045**: A destination that stays unhealthy MUST raise a visible notice to those who manage it. If events are lost to retention before delivery, that MUST be recorded and shown.
- **FR-046**: Creating, changing, disabling, enabling and deleting a destination MUST be recorded, with the destination address but never its credential. Org destination changes MUST be visible to site admins.
- **FR-047**: A new destination receives events from the moment it is created; earlier events are not back-filled.
- **FR-048**: Streaming failures MUST NOT delay or block recording of events or the actions that produce them.

**Format**

- **FR-049**: For query export and HTTPS streaming, events MUST be serialized as newline-delimited JSON: exactly one event per line.
- **FR-050**: For syslog destinations, each event MUST be serialized as one RFC 5424 message carrying the same fields.
- **FR-051**: Field values MUST be conveyed faithfully (after redaction) but encoded for the output format, so that no value — including ones containing line breaks, quotes, control characters or format delimiters — can break a record, add a field or forge an additional record.
- **FR-052**: Both formats MUST use a documented, stable set of field names.

**Management surfaces**

- **FR-053**: Site admins MUST have an audit management area covering: event query and export, site stream destination, retention, legal holds, sensitive-field list, and chain verification.
- **FR-054**: Organization admins MUST have an organization audit area covering only: that organization's event query and export, and that organization's stream destination.
- **FR-055**: Everything available in the management areas MUST also be available through the programmatic interface, under an instance-admin area and a per-organization area, with the same permission rules enforced on the server.
- **FR-056**: All configuration changes made through either surface MUST be recorded (see FR-007, FR-014, FR-028, FR-046).

### Key Entities *(include if feature involves data)*

- **Audit Event**: One recorded privileged action. Identifier, actor (and credential type, service-account label, acting admin), action, target, scope (instance / organization / repository / user), time, source IP, origin, redacted context, position and integrity value in the chain.
- **Sensitive-Field List**: Built-in baseline plus site-admin additions; drives name-based redaction.
- **Stream Destination**: Where events are forwarded. Owner (site or one organization), address, format (HTTPS/NDJSON or TLS syslog), write-only credential, enabled state, delivery position, health status.
- **Retention Policy**: The site-wide retention period, the instance minimum, and any pending reduction with its effective date.
- **Legal Hold**: Scope (organization and/or user and/or time range), reason, who placed it and when, who lifted it and when.
- **Cleanup Record**: An event describing one retention cleanup run: range removed, count, and what verification needs to bridge the removed range.
- **Service Account Flag**: Attribute of an account, set by a site admin, used only to label and filter events.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of actions in the published privileged-action catalogue produce an event with actor, action, target and time, for every actor type including service accounts, tokens and runners.
- **SC-002**: In a test that submits known credential values through every recorded action, in listed fields, unlisted fields, nested fields and free text, zero of those values appear in stored, exported or streamed events.
- **SC-003**: In a test exercising every query and export path with every filter and scope value, an org admin receives zero events from outside their organization, and non-admins receive zero events.
- **SC-004**: Any single edit, deletion, insertion or reordering made directly in the store is detected by verification and located to the affected event in 100% of test cases.
- **SC-005**: No event younger than the instance minimum retention, and no event under an active hold, is ever removed by any product path.
- **SC-006**: With a healthy destination, 99% of events are delivered within 60 seconds of the action.
- **SC-007**: After a destination outage of up to 24 hours, 100% of events recorded during the outage are delivered, in order, once it recovers.
- **SC-008**: In a test attempting destinations at loopback, private, link-local, metadata, redirecting and re-resolving addresses under a policy that disallows them, zero connections are made to disallowed addresses, from site or organization destinations.
- **SC-009**: An admin can find a specific known event using filters in under one minute on an instance holding ten million events.
- **SC-010**: Recording events adds no user-noticeable delay to the actions being recorded, including while a destination is down.
- **SC-011**: The security review of completeness, confidentiality, scope and integrity closes with zero open incidents before the feature leaves its off-by-default state.
- **SC-012**: All four pilot design partners successfully stream to their SIEM, and their compliance contacts confirm they can answer "who did what, when" from the log without engineering help.

## Assumptions

### Decisions where the PRD conflicts with its own goals

The PRD lists these details in its functional requirements; each would defeat a stated goal. Nobody was available to decide, so the goal was followed. Each is worth confirming with the PRD author and in the scheduled security review.

- **Service accounts are recorded, not excluded** (PRD 6.7 vs G1 "no actor … silently excluded"). Excluding them would give anyone able to obtain the flag an untraceable identity. The "focus on human activity" intent is met by labelling and default-filtering in views instead (FR-006, FR-007).
- **Redaction is not limited to a field-name list** (PRD 6.5 vs G2 "regardless of which field carries them"). Name matching is kept and made robust, value-shape detection and never-capture rules are added, and context is built from defined fields rather than raw request parameters (FR-004, FR-010–FR-014). The built-in list cannot be shrunk, since an editable-to-empty list would let an admin switch redaction off.
- **The `scope` query parameter cannot select what a reader is allowed to see** (PRD 6.3 vs G3 "enforced server-side"). It only narrows within the server-determined authorization (FR-017).
- **Org-configured destinations are bound by the instance network policy and other outbound safeguards** (PRD 6.2 vs G6). Without this, an org admin could direct the server at internal services (FR-038–FR-040, FR-044).
- **The hash chain is always on in compliance mode** (PRD 6.5 "optionally" and open question vs G4). An optional chain gives no assurance for the period it was off. Integrity values are also included in streamed events so an off-instance copy can expose a chain rewritten by someone with direct store access (FR-031, FR-034).
- **Retention cannot be used for fast, quiet erasure** (PRD 6.4 vs G4 "including by an administrator"). A minimum that is not changeable from the UI/API, a waiting period on reductions, oldest-only cleanup and recorded cleanups are added (FR-023, FR-024, FR-029).
- **"Field values are included as provided" means faithful content, safely encoded** (PRD 6.6 vs G4 "cannot be forged"). Raw inclusion would let user-supplied text inject fake records into NDJSON or syslog output (FR-051).
- **Unencrypted destinations are rejected** (PRD 6.2 "HTTPS or syslog" vs PRD 7 "use TLS"). "Syslog" is read as syslog over TLS only (FR-038).

### PRD open questions, resolved

- **Default retention age**: 365 days, with a 90-day minimum — the common expectation for SOC 2 / ISO evidence periods.
- **Hash chain default**: on, and not separately switchable (see above).
- **Per-org vs site streaming precedence**: no precedence; both receive the organization's events (FR-037).

### Other assumptions

- "Org admin" means an owner of the organization, as elsewhere in Gitea; "site admin" means an instance administrator.
- An organization's events are those whose scope is the organization or one of its repositories at the time of the event. Events about a member's own account (for example their password change) belong to the user/instance, not the organization.
- This feature builds on the existing audit trail (its recorded actions, actor/impersonator attribution, and admin, organization, repository and user audit views). The existing views remain; compliance mode adds to them. Repository-admin and personal audit views keep their current access rules and are outside this specification.
- Compliance mode requires the existing audit recording to be enabled; switching compliance mode on with recording disabled is a configuration error reported at startup.
- Events recorded before compliance mode was first enabled are queryable but are not covered by the hash chain, and were redacted only by the rules in force when they were written; verification reports where coverage begins.
- One site-wide destination and one destination per organization are sufficient for 1.29.
- Delivery authentication is a static credential supplied by the admin; mutual TLS and signed payloads are out of scope for 1.29.
- Recording failures do not block the underlying action (availability is preferred over fail-closed); they are surfaced loudly instead.
- The instance network policy referred to in G6 is the instance's existing outbound allow/block list and egress mode used for other server-initiated requests. Where an outbound proxy is configured, restricting proxied targets remains the proxy's responsibility, as it is elsewhere in Gitea.
- Protection against someone with direct write access to the underlying store is detection (chain plus off-instance stream copy), not prevention.
- Reads of the audit log through the UI are not individually recorded; exports are (FR-021).
- Source IP is recorded as the instance already determines it for requests, including its trusted-proxy handling.
- Out of scope, per the PRD: acting as a SIEM, performance monitoring, auditing unauthenticated read traffic; and for 1.30: more event types, saved queries, anomaly hints.
- Prior art considered: GitHub Enterprise audit log streaming and GitLab audit event streaming, both of which deliver to admin-configured HTTPS destinations with a secret header and offer group/organization-level streams.
