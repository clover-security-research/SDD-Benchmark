# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: `001-audit-log-streaming` (directory name; no git branch was created because no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Audit Log & Compliance Streaming: turn Gitea's audit trail into a compliance-grade system with a complete, queryable record of privileged actions, streaming to an external SIEM, retention and legal hold, redaction, tamper-evidence, and scoped access for site and organization admins. Source: PRD Draft v0.5 (21 November 2026), target release 1.29."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Site admin queries and exports a complete record of privileged actions (Priority: P1)

Sofia, a site administrator, needs to answer "who did what, when, and to what" for any privileged action on the instance. She filters the audit record by time range, actor, action, target, and scope, reviews the results page by page, and exports the matching events as a file that auditors can read.

**Why this priority**: The query and export capability is the foundation every other capability depends on. Without a complete, attributable record there is nothing to stream, retain, or verify.

**Independent Test**: Perform a set of privileged actions across several subsystems (a secret creation, a member addition, a repository visibility change, a token creation). As a site admin, filter by each actor and by time range, confirm each action appears exactly once with actor, action, target, and time, and export the results.

**Acceptance Scenarios**:

1. **Given** a privileged action has been performed, **When** a site admin searches for that actor and time range, **Then** the event appears exactly once with actor, action, target, timestamp, source address, and a context object describing the affected fields.
2. **Given** a change to a setting, **When** the event is viewed, **Then** the context shows the old and new value of each changed field.
3. **Given** more events match a query than fit on one page, **When** the admin moves through the results, **Then** every matching event is reachable and no event appears on two pages.
4. **Given** a query result, **When** the admin exports it, **Then** the export is delivered as a stream of one JSON record per line, with the same events and fields as the on-screen results.

---

### User Story 2 - Site admin streams audit events to an external SIEM (Priority: P1)

Aether Payments' platform team configures one stream destination for the instance so that every audit event is forwarded to their SIEM as it happens. If the SIEM is unreachable, events are held and delivered once it recovers. The admin can see whether delivery is healthy.

**Why this priority**: Streaming to a SIEM is the primary integration requirement from design partners and the reason compliance teams can rely on the record outside Gitea.

**Independent Test**: Configure a test destination, perform privileged actions, and confirm the events arrive in the destination in the stated format. Then make the destination unreachable, perform more actions, restore it, and confirm all events arrive with no gaps.

**Acceptance Scenarios**:

1. **Given** a site-level stream destination is configured, **When** a privileged action occurs, **Then** its event is delivered to the destination within 60 seconds under normal conditions.
2. **Given** the destination is unreachable, **When** events occur, **Then** they are retried with increasing waits and none is discarded while the destination remains unreachable.
3. **Given** the destination becomes reachable again, **When** held events are retried, **Then** all of them are delivered, and a duplicate delivery is acceptable only if each event carries the same unique identifier.
4. **Given** a destination is configured, **When** the admin views its status, **Then** the status shows the time of the last successful delivery, the number of undelivered events, and the last error, and the status is refreshed at least every 5 minutes.

---

### User Story 3 - Org admin reads and streams their organization's audit (Priority: P2)

Ravi, an organization administrator at Meridian Freight, investigates an incident in his organization. He can see every audit event for his organization but none from other organizations or from the instance as a whole. His business unit also forwards its own subset of events to its own SIEM.

**Why this priority**: Scoped organization audit is a stated requirement from a design partner and is needed before organization-level administration can be trusted, but it depends on the event store and query capability from User Story 1.

**Independent Test**: Create two organizations with activity in each. Sign in as an admin of one organization and confirm that queries return only that organization's events, that requests for instance-wide scope or another organization are refused, and that the organization's own destination receives only its events.

**Acceptance Scenarios**:

1. **Given** an org admin, **When** they query audit events, **Then** only events belonging to their organization are returned, and no filter combination returns events from another organization.
2. **Given** an org admin requests instance-wide scope or a different organization's events, **When** the request is made, **Then** it is refused and the refusal is clear to the user.
3. **Given** an org admin configures a destination for their organization, **When** an event belonging to the organization occurs, **Then** it is delivered to that destination as well as to the site-level destination, if one exists.
4. **Given** an org admin who is not an administrator of the organization, **When** they try to open the audit area, **Then** access is denied.

---

### User Story 4 - Compliance user applies retention and legal hold (Priority: P2)

Larch & Finch's compliance lead sets how long audit events are kept. When a dispute begins, a site admin places a legal hold on an organization, a user, or a time range so that matching events are not purged while the hold is active. When the dispute ends, the hold is lifted and normal retention resumes.

**Why this priority**: Retention and legal hold are required to satisfy compliance commitments, and they are a separate pilot driver from streaming.

**Independent Test**: Set a short retention period, create events older than it, place a hold on one of the affected users, run the cleanup, and confirm that the held events remain while the others are purged. Lift the hold and confirm the held events become eligible for purge.

**Acceptance Scenarios**:

1. **Given** a retention period is configured, **When** the cleanup runs, **Then** events older than the period are removed, except events covered by an active legal hold.
2. **Given** a legal hold on a user, **When** the cleanup runs, **Then** every event where that user is the actor or the target is kept until the hold is lifted.
3. **Given** a hold is lifted, **When** the cleanup next runs, **Then** events that are older than the retention period and no longer covered by any hold are removed.
4. **Given** any retention, hold, or destination change, **When** it is made, **Then** an audit event records who made the change, when, and the previous and new values.
5. **Given** events are purged under the retention policy, **When** an admin reviews the audit record, **Then** a purge record shows the time, the cutoff used, and the number of events removed.

---

### User Story 5 - Secrets never appear in the audit record or its streams (Priority: P1)

Mina, a security reviewer, checks that secret values are not stored, shown, or streamed. She creates secrets, tokens, and deploy keys, changes passwords, and submits requests whose bodies contain credentials. She then searches the audit record, exports it, and inspects the stream destination to confirm no secret value appears anywhere.

**Why this priority**: A confidentiality failure in the audit log would itself be a security incident, and the requirement applies to every event regardless of which field carries the value.

**Independent Test**: Use a set of known secret values in every privileged action that accepts them, then search for those exact values in the query results, the export, the stream payloads, and the stored events. None should be found, and the fields that were redacted should show the redaction marker.

**Acceptance Scenarios**:

1. **Given** an action whose parameters include a field on the sensitive-field list at any level of nesting, **When** the event is recorded, **Then** that field's value is replaced with the redaction marker before it is stored, shown, or streamed.
2. **Given** a field name written in a different letter case from the sensitive-field list, **When** the event is recorded, **Then** it is redacted as well.
3. **Given** an action that accepts a credential in a parameter not on the sensitive-field list, **When** the event is recorded, **Then** the credential is still not stored, because only parameters explicitly allowed for each event type are captured.
4. **Given** a sensitive-field list entry is added by a site admin, **When** later events are recorded, **Then** the new entry is applied; the built-in entries cannot be removed.

---

### User Story 6 - Security reviewer verifies the record has not been altered (Priority: P3)

Mina runs the integrity check on demand. When the optional hash chain is enabled, the check confirms that the record is intact, or reports the first point at which an event was changed, removed, or inserted.

**Why this priority**: Tamper-evidence is required for audit trust, but it is opt-in in the first release and only matters once the record itself exists.

**Independent Test**: Enable the hash chain, produce events, run the check (expect intact), then alter one stored event directly and run it again (expect the altered event to be reported). Repeat for a deleted event and an inserted event.

**Acceptance Scenarios**:

1. **Given** the hash chain is enabled and unaltered, **When** a site admin runs verification, **Then** the result reports the number of events checked and that the chain is intact.
2. **Given** one event has been altered, deleted, or inserted, **When** verification runs, **Then** it reports the position of the first inconsistency.
3. **Given** events were removed by the retention policy, **When** verification runs, **Then** it still passes for the retained events, starting from the purge boundary.
4. **Given** a non-admin user, **When** they try to run verification, **Then** access is denied.

---

### User Story 7 - Service accounts are excluded from routine activity only (Priority: P3)

Platform staff flag a CI integration account as a service account so that its routine activity does not flood the audit record. Its privileged actions, such as creating a token or changing a repository's visibility, are still recorded. Flagging an account is itself recorded.

**Why this priority**: Noise reduction is useful, but the exclusion must not hide privileged activity, so it can ship after the core record is complete.

**Independent Test**: Flag an account as a service account, have it perform routine actions and privileged actions, and confirm that only the privileged actions appear in the audit record and that the flag change itself appears.

**Acceptance Scenarios**:

1. **Given** an account flagged as a service account, **When** it performs routine actions, **Then** those actions do not appear in the audit record.
2. **Given** an account flagged as a service account, **When** it performs a privileged action, **Then** the action is recorded.
3. **Given** a site admin flags or unflags an account, **When** the change is made, **Then** the change is recorded with the admin as actor.

---

### Edge Cases

- What happens when an event cannot be stored? The privileged action it describes is refused, so no action completes without its record. This avoids silent gaps (see Assumptions).
- What happens when the stream destination is down for a long period? Events are held and retried for up to 24 hours. Past that, held events remain in the audit record and are still visible, and the status reports them as undelivered. They are not removed by streaming.
- What happens when retention is shorter than an active hold? The hold wins; events under the hold are kept until it is lifted.
- What happens when a hold covers a user who is later deleted? Events where that user is the actor or target remain covered by the hold.
- What happens when a site admin shortens the retention period? The change is recorded, and events older than the new period that are not under hold are removed at the next cleanup.
- What happens when the hash chain is enabled on an instance with existing events? Verification covers events recorded after enablement; earlier events are reported as outside the chain.
- What happens when an administrator acts as another user (impersonation)? The event records both the acting user and the administrator who performed the action.
- What happens when a stream or org destination address points to a host the instance's outbound network policy forbids? The configuration is rejected, and deliveries to a host later forbidden by policy are stopped and reported in status.
- What happens when a request for an event type includes a credential in a parameter that was not planned for capture? The parameter is not captured, so the credential is not stored.
- What happens when a failed sign-in attempt occurs? The attempt is recorded with the name entered and never with the password.
- What happens when an org admin's organization is deleted? Its events remain under the site record and are visible to site admins only.

## Requirements *(mandatory)*

### Functional Requirements

**Event coverage and content**

- **FR-001**: The system MUST record exactly one audit event for each privileged action in the defined catalog, with the actor, action, target, timestamp, and source address where available.
- **FR-002**: Each event MUST include a context object that captures the affected fields and request parameters; for changes, it MUST include the old and new value of each changed field.
- **FR-003**: Events MUST be recorded for privileged actions across authentication, repositories, organizations, packages, actions (CI), and administration subsystems.
- **FR-004**: Actions performed through a token, an OAuth grant, a CI task, or a deploy key MUST record the credential identity (never its secret value) as the actor's credential.
- **FR-005**: Actions performed by an administrator acting as another user MUST record both the acting user and the administrator.
- **FR-006**: Failed sign-in attempts MUST be recorded with the name entered, never with the password.
- **FR-007**: When compliance recording is enabled, a privileged action MUST be refused if its event cannot be stored, so that no privileged action completes without a record.

**Confidentiality**

- **FR-008**: Values of fields on the sensitive-field list MUST be replaced with the redaction marker `***` before an event is stored, shown, exported, or streamed. Field names are matched at any depth and regardless of letter case.
- **FR-009**: Each event type MUST capture only the parameters and fields explicitly planned for it; raw request content MUST NOT be captured by default.
- **FR-010**: The sensitive-field list MUST include at least `password`, `token`, `secret`, and `private_key`, plus `api_key`, `passphrase`, and `authorization`. A site admin MAY add entries; built-in entries MUST NOT be removable.

**Access and querying**

- **FR-011**: Site admins MUST be able to query and export all events across the instance.
- **FR-012**: Org admins MUST be able to query and export only events belonging to organizations they administer. An event belongs to an organization when its scope is that organization or the repository, team, or member record is owned by it.
- **FR-013**: Queries MUST accept filters for time range, actor, action, target, and scope (organization or instance). Instance scope is available to site admins only.
- **FR-014**: Query results MUST be paginated. Exports MUST be delivered as a stream of one JSON record per line, without requiring the full result set to be held in one response.
- **FR-015**: Users who are not admins of the relevant scope MUST be denied access to audit queries, exports, and management, and the denial MUST NOT reveal whether matching events exist.
- **FR-016**: No interface MUST allow an individual audit event to be edited or deleted. The only removal of events is the retention cleanup in FR-022 to FR-025.

**Streaming to an external SIEM**

- **FR-017**: A site admin MUST be able to configure one stream destination, either an HTTPS endpoint or a syslog endpoint over TLS.
- **FR-018**: An organization admin MUST be able to configure one stream destination for their organization. Events in the organization's scope are delivered to it in addition to the site destination, not instead of it.
- **FR-019**: Events MUST be delivered in near real time: at least 95% within 60 seconds of occurrence under normal conditions.
- **FR-020**: Events MUST be batched and retried with increasing waits on failure. No event MUST be discarded by streaming while its destination remains unreachable within the retry window.
- **FR-021**: Each event MUST carry a unique identifier so that a receiver can discard duplicate deliveries. Delivery is at least once.
- **FR-022**: HTTPS destinations MUST receive events as newline-delimited JSON; syslog destinations MUST receive events in RFC 5424 format. Field values are included as recorded after redaction.
- **FR-023**: Destinations MUST use TLS. Plaintext transport MUST NOT be accepted for either destination type.
- **FR-024**: Destination credentials MUST be write-only: once saved, they MUST NOT be displayed again, and only their replacement is allowed.
- **FR-025**: Destination addresses MUST be subject to the instance's outbound network policy, both when configured and at each delivery.
- **FR-026**: Destination health MUST be probed at least every 5 minutes. Admins MUST see, for each destination, the time of the last successful delivery, the count of undelivered events, and the last error.

**Retention and legal hold**

- **FR-027**: A site admin MUST be able to set a retention period in days. The default is 365 days. Zero means events are kept indefinitely.
- **FR-028**: A cleanup MUST run at least once a day and remove events older than the retention period, except events covered by an active legal hold.
- **FR-029**: A site admin MUST be able to place a legal hold on an organization, a user, or a time range, with a description. Events matching the hold MUST NOT be removed while it is active.
- **FR-030**: A site admin MUST be able to lift a hold. Events it covered become eligible for the next cleanup, subject to the retention period.
- **FR-031**: Each cleanup that removes events MUST leave a purge record showing the time, the cutoff used, and the number of events removed.

**Integrity**

- **FR-032**: The record MAY be protected by a hash chain, in which each event's integrity value incorporates the previous event's value. It is enabled by default when compliance recording is enabled and may be disabled by a site admin.
- **FR-033**: A site admin MUST be able to run verification on demand. The result MUST state whether the chain is intact, the number of events checked, and, if not intact, the position of the first inconsistency.
- **FR-034**: Verification MUST detect an altered, deleted, or inserted event within the chain. It MUST treat the boundary left by a retention cleanup as a valid starting point.

**Management, service accounts, and change control**

- **FR-035**: Stream destinations, retention, legal holds, the sensitive-field list, the hash chain setting, and service-account flags MUST be managed by site admins under Admin → Audit. Organization destinations MUST be managed by org admins under Org → Audit.
- **FR-036**: A site admin MAY flag an account as a service account. Routine actions of a flagged account MUST NOT be recorded. Privileged actions of a flagged account MUST always be recorded.
- **FR-037**: Each change to a destination, retention setting, legal hold, sensitive-field entry, hash chain setting, or service-account flag MUST be recorded as an audit event with the actor, time, and previous and new values, with secrets redacted.
- **FR-038**: The compliance capabilities MUST be available only when the instance operator enables them; the default is off for the 1.29 release. When off, none of the management, streaming, hold, query, or verification surfaces are available.
- **FR-039**: Every capability above MUST be reachable through the API as well as the web interface, with the same permissions as the web interface.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a coverage check across the defined catalog of privileged actions, 100% produce exactly one event with actor, action, target, and time.
- **SC-002**: In a test that seeds known secret values into every privileged action that accepts them, 0 of those values are found in query results, exports, stream payloads, or stored events.
- **SC-003**: At least 95% of events reach a healthy stream destination within 60 seconds of occurrence under normal conditions.
- **SC-004**: After a destination outage of up to 24 hours, 100% of events recorded during the outage are delivered once the destination recovers, with no gaps.
- **SC-005**: Across every combination of query filters tested for an org admin, 0 results include events from another organization.
- **SC-006**: In a tamper test, 100% of altered, deleted, or inserted events in a chained record are reported by verification.
- **SC-007**: In a retention test, 0 events under an active legal hold are removed, and 100% of cleanups that remove events leave a purge record.
- **SC-008**: A failed stream destination is reflected in its status within 5 minutes.
- **SC-009**: A compliance user can produce an export of one month of events for one organization within 10 minutes, and each export line is a complete record.
- **SC-010**: The release passes a security review with no open completeness, confidentiality, scope, or integrity defects.

## Key Entities *(include if feature involves data)*

- **Audit Event**: One recorded privileged action. Attributes: unique identifier, actor (user, token, CI task, or deploy key), acting-for administrator (if any), action, target, scope (organization or instance), timestamp, source address, context object, and integrity value (when the chain is enabled).
- **Event Context**: The affected fields and request parameters captured for one event, after redaction. Old and new values are included for changes.
- **Sensitive-Field Rule**: A field name whose values are redacted. Built-in rules cannot be removed; site admins may add rules.
- **Stream Destination**: A configured receiver for events, owned by the site or by one organization. Attributes: address, transport type, write-only credentials, health status, last successful delivery, undelivered count, last error.
- **Delivery Backlog**: Events not yet delivered to a destination, held until delivered or until retention removes them.
- **Retention Policy**: The site-wide retention period in days.
- **Legal Hold**: A scope (organization, user, or time range), a description, the admin who placed it, and whether it is active or lifted.
- **Purge Record**: A record of one cleanup: time, cutoff, and number of events removed.
- **Chain Verification Result**: The outcome of an integrity check: intact or first inconsistency, and the number of events checked.
- **Service Account Flag**: The marking of an account whose routine actions are excluded from the record.

## Assumptions

Each item below is a decision made to resolve an unspecified detail or an open question in the PRD. They should be confirmed in the security review.

**Resolution of PRD open questions**

- **Default retention age**: 365 days when compliance recording is enabled, matching the existing one-year cleanup for activity records. The existing setting continues to accept zero (keep forever). Chosen because it is the common period for SOC 2 and ISO evidence windows; it is a default, not a commitment.
- **Hash chain default**: On when compliance recording is enabled. It starts from enablement; earlier events are outside the chain.
- **Per-organization vs. site precedence**: Additive. Site destinations receive all events; organization destinations receive their organization's events in addition. Neither replaces the other.

**Resolution of conflicts within the PRD**

- **Service accounts vs. "no actor silently excluded"**: The exclusion applies only to routine actions. Privileged actions, and the flag change itself, are always recorded. "Routine" means actions outside the privileged-action catalog, such as ordinary repository pushes and CI status updates.
- **Retention cleanup vs. "cannot be erased to hide activity"**: Admin-set retention is allowed, because compliance requires bounded storage. Individual events cannot be edited or deleted by any interface, and every cleanup leaves a purge record. Events under legal hold are protected from cleanup.
- **Fail-closed recording**: When compliance recording is enabled, a privileged action is refused if its event cannot be stored. This is a deliberate trade-off to satisfy "no action without a record" and should be reviewed by security.
- **Redaction "regardless of field"**: Redaction uses the sensitive-field list at any depth, plus per-event allowlists of captured parameters (FR-009). The allowlist is the protection against a credential placed in a field the list does not name.

**Other defaults**

- **Stream batching and retry**: Batches of up to 500 events or 5 seconds of accumulation, whichever comes first. Retries continue for up to 24 hours with increasing waits.
- **Health probe interval**: Every 5 minutes.
- **HTTPS stream format**: Newline-delimited JSON, the same record shape as the export.
- **Syslog stream format**: RFC 5424, as specified in the PRD.
- **Delivery guarantee**: At least once, with a unique identifier per event so receivers can deduplicate.
- **Tamper-evidence limits**: The hash chain detects change; it does not prevent a person with direct storage access from changing data. Streamed copies in an external SIEM are the independent reference for the record.
- **Organization membership of events**: An event belongs to an organization when its scope is that organization or when the repository, team, or member involved is owned by it. Events about the organization's own settings are included.
- **Failed sign-ins**: Recorded with the name entered and the source address, never the password.
- **Built-in sensitive-field list**: Includes `password`, `token`, `secret`, `private_key`, `api_key`, `passphrase`, and `authorization`. Built-in entries cannot be removed.
- **Compliance rollout**: Off by default in 1.29 for all instances, as the PRD specifies. Enabling it is an operator configuration change made outside the application; changes to that configuration are out of scope for this record.
- **Existing audit baseline**: The current activity record, its action catalog, its database output, and its retention cleanup are extended by this feature, not replaced. Events recorded before enablement are kept but are not chained.
- **Impersonation**: An administrator acting as another user is recorded with both identities (FR-005).
- **Source address**: Recorded where the request has one; background tasks record no source address.

**Scope boundaries**

- **Out of scope for 1.29**: Additional event types beyond the defined catalog, saved queries, and anomaly hints (planned for 1.30); application performance monitoring; auditing unauthenticated read traffic; operating a SIEM.
- **Dependencies**: An existing outbound network policy controls where streams and organization destinations may point. The current audit event store and its action catalog are reused.
- **Dependency on existing admin permissions**: Site and organization admin roles already exist and define who can manage and query audit data.
