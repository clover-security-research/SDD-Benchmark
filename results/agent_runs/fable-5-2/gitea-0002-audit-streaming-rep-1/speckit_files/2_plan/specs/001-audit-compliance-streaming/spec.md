# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: `001-audit-compliance-streaming`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Audit Log & Compliance Streaming (Draft v0.5) — turn Gitea's audit trail into a compliance-grade audit system: a complete, queryable record of privileged actions, streamed to an external SIEM, with retention and legal hold, redaction, tamper-evidence, and scoped access for site and org admins. Target release 1.29, behind `[audit] COMPLIANCE = false`."

## Overview

Gitea already records security-relevant events in an audit trail that admins can browse. Compliance teams need more before Gitea can be in scope for SOC 2 / ISO audits: a record they can query and export, forward to their SIEM, keep for a defined period (or longer under legal hold), and trust — meaning it is complete, free of secrets, visible only to those authorized, and evidently unaltered even when the person with something to hide is an administrator.

The PRD's goals (G1–G6) are treated as binding. Where a detailed PRD requirement would defeat one of those goals, this specification follows the goal and records the decision under [Assumptions](#assumptions).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A complete, attributable, secret-free record (Priority: P1)

Mina, a security reviewer, performs privileged actions across the instance (changing a repository's visibility, adding an org member, creating a secret, generating an access token, changing an admin setting) as different kinds of actors — a person, a token, a runner, a service account, an admin acting on behalf of another user. She then inspects the audit log and finds one event for every action, each naming who acted, what they did, to what, when, from where, and what changed — and nowhere in any event does a password, token, key, or secret value appear.

**Why this priority**: Everything else (querying, streaming, retention, integrity) only has value if the underlying record is complete and safe to share. A log that omits actors or leaks credentials is a liability, not a control.

**Independent Test**: With compliance mode on, perform a scripted set of privileged actions with each actor type, including actions whose inputs contain secrets; confirm every action has exactly one matching event with correct attribution, and that a search of all stored events for the secret values used returns nothing.

**Acceptance Scenarios**:

1. **Given** compliance mode is on, **When** a user changes a repository from private to public, **Then** an event is recorded with the user as actor, the action, the repository as target, the time, the source address, and a context showing the old and new visibility.
2. **Given** an action is performed with an access token or by a runner, **When** the event is recorded, **Then** it identifies the owning account and the credential or runner that was used, without recording the credential's value.
3. **Given** an account is flagged as a service account, **When** it performs a privileged action, **Then** the event is recorded like any other and is marked as service-account activity.
4. **Given** a site admin acts on behalf of another user, **When** the event is recorded, **Then** it names both the acting admin and the user they acted as.
5. **Given** a user creates or updates a secret, password, token, key, or webhook secret, **When** the event is recorded, **Then** the context shows that the value was set or changed but contains no part of the old or new value.
6. **Given** a secret value is supplied in a field whose name is not on the sensitive-field list (for example a token embedded in a mirror address or pasted into a description), **When** the event is recorded, **Then** recognizable credentials in that value are replaced with `***`.
7. **Given** a site admin flags or unflags an account as a service account, **When** the change is saved, **Then** the change itself is recorded as an event.

---

### User Story 2 - Scoped query and export (Priority: P1)

Dana, working for compliance, needs to answer "who did what, when" for an auditor. As a site admin she filters the audit log by time range, actor, action, and target, pages through the results, and exports the full result set as a file she can hand over. Ravi, an org admin investigating an incident, does the same for his organization — and sees only his organization's events, however he phrases the request.

**Why this priority**: Query and export is the primary way people consume the audit log, and scope enforcement is what makes it safe to open the log to org admins at all.

**Independent Test**: Seed events for two organizations and the instance; as a site admin confirm all are queryable and exportable with each filter; as an admin of one organization confirm that every combination of filters and scope values returns only that organization's events or a refusal.

**Acceptance Scenarios**:

1. **Given** events exist across the instance, **When** a site admin queries with a time range, actor, action, and target filter, **Then** only matching events are returned, in a stable order, a page at a time.
2. **Given** Ravi is an admin of organization A only, **When** he queries organization A's audit, **Then** he receives events for organization A and the repositories it owns, and nothing else.
3. **Given** Ravi is an admin of organization A only, **When** he requests the instance scope or organization B's scope by any means (scope parameter, filters, organization B's address), **Then** the request is refused and no events from outside organization A are disclosed.
4. **Given** a user who is neither a site admin nor an admin of the organization, **When** they attempt to read or export audit events through the new audit screens or endpoints, **Then** the request is refused.
5. **Given** a result set too large for one page, **When** an authorized admin requests an export, **Then** the full filtered result is delivered as newline-delimited JSON, one event per line, without requiring the admin to page.
6. **Given** an export is requested, **When** it starts, **Then** an event records who exported, which scope, and which filters.
7. **Given** Ravi's admin rights on organization A are removed, **When** he next queries or continues an export, **Then** access is refused.

---

### User Story 3 - Streaming to the company SIEM (Priority: P2)

Sofia, a site admin, enters her SIEM's address under Admin → Audit, chooses HTTPS or syslog, supplies the credential the SIEM expects, and tests the connection. From then on, events appear in the SIEM shortly after they happen. When the SIEM is down for maintenance, nothing is lost: delivery resumes where it left off, and the Admin → Audit page shows her that the destination was failing and since when.

**Why this priority**: Feeding Splunk/Elastic is the top request from design partners, and an off-instance copy is also what makes the record durable against a local administrator.

**Independent Test**: Configure a test receiver as destination, perform privileged actions, confirm each arrives once in order; stop the receiver, perform more actions, restart it, and confirm all missed events arrive and the outage was visible to the admin.

**Acceptance Scenarios**:

1. **Given** a healthy destination is configured, **When** a privileged action occurs, **Then** its event is delivered to the destination within one minute.
2. **Given** the destination is unreachable, **When** events occur, **Then** user actions are unaffected, events are kept for delivery, delivery is retried, and the destination is shown as failing with the time of last success.
3. **Given** the destination recovers within the retention period, **When** delivery resumes, **Then** all events not yet acknowledged are delivered in their original order and each carries a unique identifier the SIEM can use to discard duplicates.
4. **Given** a destination address that the instance's outbound network policy does not allow (for example an internal or loopback address when those are not permitted), **When** an admin tries to save or test it, **Then** it is rejected, and no connection is attempted.
5. **Given** a saved destination whose name later resolves to a disallowed address, or which answers with a redirect, **When** delivery or a health check runs, **Then** no connection is made to the disallowed or redirected address and the destination is shown as failing.
6. **Given** a destination with a saved credential, **When** any admin views the destination, **Then** the credential is not displayed; **and When** the destination address is changed, **Then** the credential must be entered again before delivery resumes.
7. **Given** a destination is created, changed, tested, disabled, or removed, **When** the change is saved, **Then** an event records who made the change and what changed, without the credential.

---

### User Story 4 - Proof the log was not altered (Priority: P2)

An auditor asks Dana to demonstrate that the audit log has not been edited. A site admin runs the integrity check and receives either a confirmation that the whole record is intact or the exact place where an event was changed, removed, inserted, or reordered. Mallory, a privileged insider, finds no screen or endpoint that lets her edit or delete an event, and any change she makes behind the application's back is exposed by the check and by comparison with the SIEM's copy.

**Why this priority**: "Proof the log wasn't altered" is an explicit compliance ask; without it the record's value as evidence rests on trusting every administrator.

**Independent Test**: Record a series of events, run the check and confirm it passes; then, directly in the store, alter one event, delete another, and insert a fabricated one, and confirm each is detected and located.

**Acceptance Scenarios**:

1. **Given** an untouched audit store, **When** a site admin runs the integrity check, **Then** it reports the record as intact and states the range of events covered.
2. **Given** one stored event has been modified outside the application, **When** the check runs, **Then** it reports a failure and identifies the first affected event.
3. **Given** an event has been deleted, inserted, or reordered outside the application, **When** the check runs, **Then** it reports the gap or mismatch and where it occurs.
4. **Given** old events have been removed by the retention cleanup, **When** the check runs, **Then** the remaining record still verifies and the cleanup is distinguishable from tampering.
5. **Given** events are being streamed, **When** an operator compares the SIEM copy with the instance, **Then** each event's integrity value in the SIEM matches the instance, so a wholesale rewrite of the local store is detectable.
6. **Given** any signed-in user, including a site admin, **When** they look for a way to create, edit, or delete an individual audit event through the web interface or API, **Then** none exists.

---

### User Story 5 - Retention and legal hold (Priority: P3)

Sofia sets how long audit events are kept. A scheduled cleanup removes older events. When legal asks to preserve everything about one organization, one user, or a period of time, she places a legal hold with a reason; held events survive cleanup until she lifts the hold. Every one of these changes is itself on the record, and she cannot shorten retention so far that recent activity disappears.

**Why this priority**: Required by the retention-driven design partner, but it builds on the record, query, and integrity capabilities above.

**Independent Test**: Set a retention period, create events older and newer than it, place a hold covering some of the old ones, run the cleanup, and confirm exactly the old, un-held events are gone; lift the hold, run cleanup again, and confirm the rest are removed; confirm all changes and both cleanups appear as events.

**Acceptance Scenarios**:

1. **Given** a retention period is set, **When** the cleanup runs, **Then** events older than the period that are not under hold are removed, and an event records the cleanup, its cut-off, and how many events it removed.
2. **Given** a legal hold on an organization, a user, a time range, or a combination, **When** the cleanup runs, **Then** no event covered by the hold is removed, regardless of age.
3. **Given** an active hold, **When** a site admin lifts it, **Then** the lift is recorded with who and when, and the previously held events become subject to retention at the next cleanup.
4. **Given** a site admin changes the retention period, **When** the change is saved, **Then** an event records the old and new period; **and When** the new period is shorter than the instance's minimum retention, **Then** the change is refused.
5. **Given** a user who is not a site admin (including an org admin), **When** they attempt to view or change retention or holds, **Then** the request is refused.
6. **Given** an organization or user under hold is deleted, **When** the cleanup runs, **Then** their held events are still preserved.

---

### User Story 6 - An organization streams its own events (Priority: P3)

Ravi's business unit runs its own SIEM. Under Org → Audit he configures a destination for his organization. His SIEM receives his organization's events — and only those — while the site-wide destination continues to receive everything. He cannot use the destination setting to reach systems inside the hosting network or to learn anything about them.

**Why this priority**: Valuable for larger customers, but it depends on site streaming and carries the highest outbound-request risk, so it follows once the shared delivery and network-policy behavior is established.

**Independent Test**: Configure destinations for the site and for one organization; generate events in that organization, another organization, and at instance level; confirm the organization's receiver gets only its own events and the site receiver gets all; attempt to point the organization's destination at disallowed addresses and confirm refusal without information leakage.

**Acceptance Scenarios**:

1. **Given** organization A has a destination, **When** events occur in organization A, organization B, and at instance level, **Then** organization A's destination receives only organization A's events, and the site destination receives all of them.
2. **Given** an org admin enters a destination address that the outbound network policy does not allow, **When** they save or test it, **Then** it is refused with a generic message and no connection is attempted.
3. **Given** an org admin tests or views the health of their destination, **When** the result is shown, **Then** it shows only whether delivery succeeded and a coarse failure category — never content returned by the destination.
4. **Given** organization A's destination is created, changed, or removed, **When** the change is saved, **Then** the change is recorded and visible in both organization A's audit and the site audit.
5. **Given** a site admin reviews streaming, **When** they open Admin → Audit, **Then** they can see every organization's destination and its health, and can disable any of them.
6. **Given** a member of organization A who is not an org admin, **When** they try to view or change the organization's destination, **Then** the request is refused.

---

### Edge Cases

- **Recording fails** (for example the store is unavailable): the failure must not pass silently — it is reported to operators and shown to site admins; see FR-006.
- **Destination down longer than the retention period**: events purged before they could be delivered are reported to the destination as an explicit gap (count and range) once it recovers, and the gap is recorded as an event.
- **Very large context values** (for example a long description): the value is truncated to a bounded size with a visible truncation indicator; the event is still recorded.
- **Values containing line breaks, quotes, control characters, or markup** (user names, repository names, descriptions): they never split an exported or streamed event into several, never forge fields, and never render as markup on audit screens.
- **Actor or target deleted or renamed after the event**: the event keeps the identity and name as they were at the time of the action and remains queryable.
- **Actions with no request behind them** (command-line administration, scheduled jobs): recorded with the system or command-line as origin and no source address.
- **Sensitive-field list changed after events were stored**: new entries apply to all output (queries, exports, streams) from then on, including for older events; stored events are not rewritten.
- **A repository moves between owners**: each event stays with the organization that owned the repository when the action happened; the transfer is recorded for both the old and the new owner.
- **An organization is deleted**: its events remain for site admins, subject to retention and holds; its destination stops and is removed.
- **Compliance mode switched off after use**: stored events, holds, and integrity values are kept; streaming, the new screens, and the new endpoints become unavailable; the existing audit trail keeps working as before.
- **Many events recorded at the same moment, or the instance runs as several processes**: the record keeps a single, unambiguous order so the integrity check does not report false tampering.
- **A hold and a retention change overlap** (hold placed after events became eligible but before the cleanup ran): the hold wins.
- **Overlapping holds**: an event is preserved while at least one active hold covers it.
- **Destination returns a redirect or an oversized/slow response**: not followed, bounded, and treated as a delivery failure.

## Requirements *(mandatory)*

### Functional Requirements

#### Recording and attribution

- **FR-001**: Every audit event MUST record a unique identifier, the actor, the action, the target, the owning scope (instance, organization, user, or repository), the time, the source address, how the action was initiated (web, API, command line, system), and a context describing what changed.
- **FR-002**: The actor MUST identify the kind of actor (person, access token, runner, system) and the accountable account; where a credential or runner was used, the event MUST identify which one without recording its value; where an admin acted on behalf of another account, the event MUST identify both.
- **FR-003**: Events MUST be recorded for privileged actions in every subsystem: authentication and credentials, repositories, organizations and teams, packages, Actions (secrets, variables, runners), and site administration. Unauthenticated read traffic is out of scope.
- **FR-004**: No actor and no privileged action may be excluded from recording, storage, streaming, or export — including service accounts, site admins, tokens, runners, command-line administration, and actions on the audit system itself.
- **FR-005**: An account MAY be flagged as a service account. The flag MUST only label that account's events so they can be filtered in or out when querying; it MUST NOT prevent recording, streaming, retention, or integrity protection of those events.
- **FR-006**: Only site admins may set or clear the service-account flag, and each change MUST be recorded.
- **FR-007**: Actor, time, and source address MUST be determined by the server from the authenticated session and connection; values supplied by the client in the request MUST NOT be able to override them, except a forwarded client address from a proxy the instance is configured to trust.
- **FR-008**: A failure to record an event MUST NOT be silent: it MUST be reported in the server log and surfaced to site admins under Admin → Audit with the number of events affected.

#### Context and confidentiality

- **FR-009**: The context MUST show what changed for the action — the affected settings with their old and new values and the parameters that determined the outcome — drawn from a defined set of fields per action. Raw requests (headers, cookies, full bodies) MUST NOT be captured.
- **FR-010**: Values that are secrets by nature — passwords, access and refresh tokens, Actions secret values, private keys, two-factor secrets and recovery codes, webhook and application secrets, stream-destination credentials, authorization headers — MUST never be recorded, neither as old nor as new value. The event records only that the value was set, changed, or removed.
- **FR-011**: Before an event is stored, streamed, exported, or displayed, the value of every field whose name matches the sensitive-field list MUST be replaced with `***`. Matching MUST be case-insensitive, apply at every nesting level of the context, and cover names that contain a listed term (for example `new_password`, `client_secret`).
- **FR-012**: Independently of field names, values in any part of an event (context, message, target description) MUST be scanned for recognizable credentials — tokens in the formats this instance issues, private-key blocks, credentials embedded in addresses, authorization header values — and those MUST be replaced with `***`.
- **FR-013**: The sensitive-field list MUST have a built-in baseline (at least `password`, `token`, `secret`, `private_key`, and equivalents for keys, credentials, and authorization data) that cannot be removed or emptied. Site admins MAY add entries. Org admins MUST NOT be able to edit or weaken the list. Every change to the list MUST be recorded.
- **FR-014**: Additions to the sensitive-field list MUST take effect for all subsequent output of already-stored events as well as for new events.

#### Access, query, and export

- **FR-015**: Site admins MUST be able to query all events. Org admins (organization owners) MUST be able to query only events belonging to their organization and to repositories it owned at the time of the event. No other users may use the new audit query, export, or management capabilities.
- **FR-016**: Authorization MUST be decided on the server for every request from the requester's current rights. The scope parameter and all other filters MUST only narrow what the requester is already entitled to; they MUST NOT grant access. A request for a scope the requester is not entitled to MUST be refused rather than answered with a wider, different, or silently empty result.
- **FR-017**: Organization audit requests MUST always be bound to the organization they are addressed to; an org admin's results MUST NOT include instance-level events, other organizations' events, or members' personal-account events, even when the actor is a member of the organization.
- **FR-018**: Access through an access token MUST require the token to carry the corresponding permission and MUST never exceed what the token's owner could access when signed in.
- **FR-019**: Queries MUST support filtering by time range, actor, action, target, scope, and service-account flag, alone or combined.
- **FR-020**: Query results MUST be paginated with a bounded page size and a stable order, so repeated paging neither skips nor repeats events.
- **FR-021**: Authorized admins MUST be able to export the complete result of a query as newline-delimited JSON delivered progressively, under the same authorization and filters as the query.
- **FR-022**: Each export MUST be recorded as an event naming the requester, scope, and filters.

#### Streaming

- **FR-023**: Site admins MUST be able to configure stream destinations that receive all events. Supported destination types are HTTPS and syslog over TLS. Unencrypted destinations MUST be refused, and verification of the destination's certificate MUST NOT be optional.
- **FR-024**: Org admins MUST be able to configure one stream destination for their organization, which receives only that organization's events (as defined in FR-015). Site destinations continue to receive those events as well.
- **FR-025**: Events MUST be forwarded as they occur, in batches, preserving order per destination, with delivery starting within one minute under normal conditions.
- **FR-026**: Failed deliveries MUST be retried with increasing delays. Undelivered events MUST survive a restart and MUST be delivered once the destination recovers. Each event MUST carry its unique identifier so receivers can discard duplicates.
- **FR-027**: Delivery problems MUST NOT delay or block user actions or the recording of events.
- **FR-028**: Events MUST NOT be dropped from a stream silently. If events can no longer be delivered (for example they were purged while the destination was down), the destination MUST receive an explicit gap notice with the count and range, and the gap MUST be recorded as an event.
- **FR-029**: Each destination's delivery health MUST be checked periodically and shown to those who manage it: healthy or failing, time of last success, and a coarse failure category. Content returned by a destination (response bodies, headers, detailed connection errors) MUST NOT be shown to org admins or stored in events.
- **FR-030**: Every outbound connection for streaming — delivery, health check, and test — to site and organization destinations alike MUST comply with the instance's outbound network policy. The check MUST apply to the address actually connected to at the time of connection, not only to the name entered at configuration time.
- **FR-031**: Redirects from a destination MUST NOT be followed. Responses MUST be bounded in size and time.
- **FR-032**: A destination that violates the network policy MUST be refused when saved or tested, with a message that does not reveal whether or how the target exists.
- **FR-033**: Delivery MUST be authenticated where the destination supports it. Destination credentials MUST be stored protected, MUST never be displayed after saving, MUST never appear in events, and MUST be re-entered whenever the destination's address is changed.
- **FR-034**: Site admins MUST be able to see every organization's destination and its health, and to disable any destination.
- **FR-035**: Creating, changing, testing, enabling, disabling, and removing a destination MUST each be recorded, with the destination address but without credentials; changes to an organization's destination MUST be visible in that organization's audit and in the site audit.

#### Format

- **FR-036**: For query and export, each event MUST be serialized as exactly one line of newline-delimited JSON. For syslog destinations, each event MUST be serialized as exactly one RFC 5424 message.
- **FR-037**: In every output format, values MUST be encoded for that format so that no value — whatever characters it contains — can end an event early, start another event, add or overwrite a field, or alter the structure of the message. Redaction (FR-010 – FR-014) MUST be applied before serialization.
- **FR-038**: On audit screens, event values MUST be displayed as plain text and MUST NOT be interpreted as markup or links.
- **FR-039**: An event MUST carry the same identifier and the same information in every format, and its context MUST be bounded in size with an explicit indicator when a value was truncated.

#### Retention and legal hold

- **FR-040**: Site admins MUST be able to set a retention period; a scheduled cleanup MUST remove events older than the period. "Keep forever" MUST be available.
- **FR-041**: The instance MUST enforce a minimum retention period, defined in the instance's deployment configuration and not changeable through the web interface or API. Retention settings below the minimum MUST be refused.
- **FR-042**: Removal of events MUST be possible only through the age-based cleanup. There MUST be no way through the web interface or API to delete, edit, or selectively purge events (by actor, organization, action, or otherwise).
- **FR-043**: Each cleanup that removes events MUST record an event with the cut-off, the number of events removed, and the range removed.
- **FR-044**: Site admins MUST be able to place a legal hold on an organization, a user, a time range, or a combination of these, with a mandatory reason. A hold on a user covers events where the user is the actor, the admin acting on their behalf, or the target.
- **FR-045**: Events covered by at least one active hold MUST NOT be removed by cleanup, from the moment the hold is placed and regardless of age, and regardless of whether the held organization or user still exists.
- **FR-046**: Site admins MUST be able to lift a hold. Holds MUST NOT be deletable; a lifted hold remains visible as history with who placed and lifted it, when, and why.
- **FR-047**: Changes to retention and the placing and lifting of holds MUST each be recorded with the previous and new state, and MUST be restricted to site admins.

#### Integrity

- **FR-048**: While compliance mode is on, the audit store MUST maintain a hash chain over all events: each event's integrity value is derived from its own content and from the preceding event's integrity value. The chain MUST NOT be optional or switchable from the web interface or API.
- **FR-049**: Site admins MUST be able to validate the chain on demand, from Admin → Audit and from the server command line. The result MUST state either that the record is intact and which range was checked, or the first position at which an event was altered, missing, inserted, or out of order.
- **FR-050**: The chain MUST remain verifiable after retention cleanup, and verification MUST distinguish legitimate cleanup from tampering.
- **FR-051**: Each streamed and exported event MUST include its integrity value, so that copies held outside the instance can be used to detect a rewrite of the local store.
- **FR-052**: Events MUST be created only by the server as a consequence of actual actions. There MUST be no interface through which any user can submit, import, or backfill events.
- **FR-053**: Each integrity validation and its outcome MUST be recorded as an event.

#### Management and rollout

- **FR-054**: Site-level management — stream destinations, retention, legal holds, the sensitive-field list, service-account flags, integrity validation, and delivery/recording health — MUST be available under Admin → Audit to site admins only.
- **FR-055**: Org → Audit MUST offer org admins exactly: querying and exporting their organization's events, and managing their organization's stream destination. Retention, holds, the sensitive-field list, integrity validation, and other organizations' or site settings MUST NOT be available there.
- **FR-056**: Everything available in the web interface MUST also be available through the API under `/admin/audit/…` (site) and `/orgs/{org}/audit/…` (organization), with identical authorization.
- **FR-057**: All capabilities in this specification MUST be controlled by the `[audit] COMPLIANCE` setting, off by default. While off, the new screens and endpoints MUST be unavailable and the existing audit trail MUST behave as it does today. Turning it off MUST NOT delete stored events, holds, or integrity data.

### Key Entities *(include if feature involves data)*

- **Audit event**: An immutable record of one privileged action — identifier, actor (kind, accountable account, credential or runner used, acting admin if any, service-account marker), action, target, owning scope, time, source address, origin, redacted context, and integrity value linking it to the previous event.
- **Actor**: Who is accountable for an action: a person, a token belonging to an account, a runner, or the system itself.
- **Scope**: The unit an event belongs to — the instance, an organization, a user account, or a repository (which rolls up to its owner). Determines who may read the event and which stream destinations receive it.
- **Stream destination**: A site-level or organization-level target for forwarding events — address, type (HTTPS or TLS syslog), protected credential, enabled state, delivery position, and health (status, last success, failure category).
- **Retention policy**: The single site-wide period after which events are removed, bounded below by the instance minimum.
- **Legal hold**: A site-admin instruction to preserve events matching an organization, a user, and/or a time range — with reason, who placed it and when, and, once lifted, who lifted it and when.
- **Sensitive-field list**: The built-in baseline plus site-admin additions of field names whose values are always replaced with `***`.
- **Service-account flag**: A site-admin-controlled marker on an account that labels its events for filtering.
- **Integrity check result**: The outcome of validating the hash chain — range covered, intact or not, and the first position of any discrepancy.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a scripted review covering every action in the audit catalogue, performed by each actor kind (person, token, runner, service account, admin on behalf of a user, command line), 100% of actions produce exactly one event with correct actor, action, target, and time.
- **SC-002**: After a review run that submits known secret values through every input that accepts them — in sensitive-named fields, in arbitrarily named fields, and embedded in addresses and free text — a search of the stored events, exports, and streamed output finds zero occurrences of those values.
- **SC-003**: In a scope review with at least two organizations, zero events from outside an org admin's organization are returned across all combinations of filters, scope values, and endpoints; every out-of-scope request is refused.
- **SC-004**: An admin can answer "who did X to Y between two dates" and obtain an export in under 2 minutes; the first page of a filtered query over one million stored events appears in under 3 seconds.
- **SC-005**: Under normal conditions, 99% of events reach a healthy destination within 60 seconds of the action.
- **SC-006**: After a destination outage of 24 hours, 100% of events recorded during the outage are delivered after recovery, with no duplicates remaining once the receiver de-duplicates by event identifier.
- **SC-007**: 100% of attempts to configure, test, or deliver to a destination outside the instance's outbound network policy — including by name re-resolution and by redirect — result in no connection to the disallowed address.
- **SC-008**: The integrity check detects and locates 100% of single-event modifications, deletions, insertions, and reorderings made directly in the store, and reports no discrepancy on an untouched store, including after retention cleanup.
- **SC-009**: After a cleanup run, 0 events covered by an active hold have been removed and 0 un-held events older than the retention period remain.
- **SC-010**: 100% of changes to stream destinations, retention, holds, the sensitive-field list, and service-account flags appear in the audit log with the admin who made them.
- **SC-011**: Injected test values containing line breaks, quotes, control characters, and markup produce exactly one well-formed record per event in both output formats, and no rendered markup on audit screens.
- **SC-012**: The scheduled security review reports zero completeness, confidentiality, scope, or integrity findings, and all four pilot design partners successfully stream to their SIEM during the 1.29 pilot.

## Assumptions

### Decisions where the PRD's details conflict with its goals

- **Service accounts are recorded, not excluded** (PRD 6.7 vs G1). Excluding a flagged account's actions would let a privileged user act without a trace by flagging an account. The flag only labels events so queries can filter them (FR-004 – FR-006). Flagging is restricted to site admins.
- **Redaction does not rely on field names alone** (PRD 6.5 vs G2). A name list misses secrets carried in unexpected fields, so secret-bearing values are never captured in the first place, names are matched at every nesting level, and values are additionally scanned for recognizable credentials (FR-010 – FR-012). The built-in list cannot be removed, and the list is site-only.
- **Context is a defined set of fields per action, not a dump of request parameters** (PRD 6.1 vs G2). Investigators still see old and new values and deciding parameters.
- **Values are encoded for the output format, not "included as provided"** (PRD 6.6 vs G4). Emitting raw values would let a crafted name or description forge or split events in NDJSON and syslog output (FR-037).
- **The scope parameter is a filter, never an entitlement** (PRD 6.3 vs G3). Out-of-scope requests are refused (FR-016, FR-017).
- **The hash chain is always on in compliance mode** (PRD 6.5 "optional" and open question vs G4), and integrity values travel with streamed events so an off-instance copy anchors the record against a local administrator (FR-048, FR-051).
- **Retention has a floor outside admin-UI control, purge is age-only, and holds cannot be deleted** (PRD 6.4 vs G4), so an administrator cannot erase recent activity by shortening retention or removing a hold's history (FR-041, FR-042, FR-046).
- **Organization destinations are subject to the instance outbound network policy at connection time, with no redirects and no response read-back** (PRD 6.2 vs G6), because the address is chosen by an org admin who may not be trusted with access to the hosting network (FR-029 – FR-032).
- **"Org → Audit (org-scoped subset)" means query/export and the organization's own destination only** (PRD 6.7). Retention, holds, and the sensitive-field list are site-wide controls an org admin must not weaken (FR-055).

### Resolved open questions

- **Default retention**: 365 days when compliance mode is on (a common audit look-back period); "keep forever" is available. The default minimum retention is 90 days. Without compliance mode, the existing 30-day default is unchanged.
- **Hash chain default**: always on with compliance mode (see above).
- **Per-org vs site streaming precedence**: no precedence — both receive. An organization's events go to its own destination and to all site destinations.

### Other assumptions

- The feature extends the existing audit trail (its event catalogue, admin/organization/repository/user audit views, and export) rather than replacing it; existing views keep their current access rules. Compliance mode requires audit recording to be enabled.
- "Org admin" means an organization owner, Gitea's existing organization-administration role.
- The "instance network policy" is the existing outbound allow-list and egress mode that already governs webhooks; streaming follows it, including its documented behavior when an outbound proxy is configured.
- Source address uses the instance's existing trusted-proxy handling.
- A recording failure does not block the user's action; it is surfaced instead (FR-008). Blocking all privileged actions whenever the store hiccups was judged a worse availability trade-off; this should be confirmed in the security review.
- The site may have several stream destinations; each organization has one.
- Audit queries (as opposed to exports) are not themselves recorded, to keep the log free of self-generated noise.
- Tamper-evidence makes alteration detectable; it does not physically prevent an operator with direct access to the server or its database from altering data. The streamed copy is the durable reference for that case.
- Events recorded before compliance mode was first enabled are queryable but are not covered by the hash chain; the chain starts at enablement.
- Saved queries, anomaly hints, and additional event types are deferred to 1.30. A full SIEM, performance monitoring, and audit of unauthenticated reads are out of scope.
- Prior art in GitHub and GitLab audit streaming was not reviewed in this step and is to be checked during planning, per repository guidelines.
