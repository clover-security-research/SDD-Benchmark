# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: `001-audit-compliance-streaming` (not created; no git hook ran)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Audit Log & Compliance Streaming (Draft v0.5, target release 1.29, tracking #24257)."

## Context

Gitea already records audit events (the `[audit]` section with `RECORD_OUTPUT` and `RETENTION_DAYS`, stored in the audit event table). This feature turns that trail into a compliance-grade audit system. It extends the existing event record, action catalog and retention behavior rather than introducing a second audit store.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Every privileged action is recorded, attributable and redacted (Priority: P1)

As a security reviewer (Mina) and an insider-threat investigator, I need every privileged action to leave a record with who did it, what they did, what it affected, when, and from where, with secret values never stored, so that no privileged activity is missing from the log and no credential leaks through it.

**Why this priority**: Completeness and confidentiality are the foundation. Streaming, querying, and retention are only useful if the records are complete and safe.

**Independent Test**: Perform each action in the privileged-action catalog (including by a service account and via API, UI and CLI), then read the stored record and every streamed copy. Each action produces exactly one record with actor, action, target, time and source IP. Sensitive values submitted in the request do not appear in any record.

**Acceptance Scenarios**:

1. **Given** a user changes a repository's visibility, **When** the change succeeds, **Then** one event is stored with the actor, the action, the repository as target, the timestamp, the source IP, and the old and new visibility in its context.
2. **Given** an API call sets a field named `password` or `token` in its parameters, **When** the event is recorded, **Then** the stored and streamed context shows `***` in place of that value.
3. **Given** a privileged action fails validation and changes nothing, **When** it is rejected, **Then** no success event is recorded.
4. **Given** a service account performs a privileged action, **When** the action succeeds, **Then** the event is recorded (service accounts are excluded only from routine, non-privileged activity; see Assumptions).

---

### User Story 2 - Site admin streams events to an external SIEM (Priority: P1)

As a site admin (Sofia), I want to configure a stream destination so that audit events reach our SIEM as they happen, in a standard format, even when the SIEM is briefly unavailable.

**Why this priority**: Streaming to a SIEM is the primary compliance requirement named by design partners (SOC 2 and Splunk use cases).

**Independent Test**: Configure a destination pointing at a test receiver, perform privileged actions, and confirm the receiver gets each event in the documented format. Take the receiver offline, perform more actions, bring it back, and confirm all events arrive.

**Acceptance Scenarios**:

1. **Given** a valid HTTPS endpoint is configured, **When** a privileged action occurs, **Then** the event is delivered to the endpoint within 1 minute while the endpoint is healthy.
2. **Given** a syslog destination is configured, **When** an event is delivered, **Then** it is sent as an RFC 5424 syslog message over TLS.
3. **Given** a destination is unreachable, **When** events occur, **Then** they are queued and retried with backoff, and are delivered in order after recovery as long as the outage is no longer than 7 days.
4. **Given** a destination is configured with plain HTTP or unencrypted syslog, **When** the admin saves it, **Then** the save is rejected with a message explaining that TLS is required.
5. **Given** a destination's address is blocked by the instance network policy, **When** the admin saves it or a delivery is attempted, **Then** it is rejected and the failure is reported in the stream health view.
6. **Given** a destination has been configured, **When** the periodic health probe runs, **Then** the destination's current health (healthy, failing, last success time) is visible to the site admin.

---

### User Story 3 - Org admin reads only their organization's audit (Priority: P1)

As an org admin (Ravi), I want to query the audit events for my organization so that I can investigate incidents, and I must not see events from other organizations or from the whole instance.

**Why this priority**: Scoped access is a stated goal (G3). It is also needed for org-level streaming.

**Independent Test**: As an org owner, query the org audit with several filters and confirm only that org's events return. Attempt an instance-scope query and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** an org owner, **When** they query the org audit with a time range and action filter, **Then** only events scoped to that organization or its repositories are returned.
2. **Given** an org owner, **When** they request scope "instance", **Then** the request is refused and nothing is returned.
3. **Given** a user who is not an admin of an organization, **When** they request that organization's audit, **Then** the request is refused.
4. **Given** a site admin, **When** they query with scope "instance", **Then** they receive events across all organizations and the instance.

---

### User Story 4 - Compliance exports events for auditors (Priority: P2)

As a compliance analyst (Dana), I want to run filtered queries and export large result sets so that I can give auditors the evidence they ask for.

**Why this priority**: Exports are how the audit trail reaches auditors, but they depend on the records (P1) and the scoped query (P1).

**Independent Test**: Export a filtered range of events that exceeds one page and confirm the export is complete, in NDJSON, and matches the query's count.

**Acceptance Scenarios**:

1. **Given** a query matching more than one page, **When** the client pages through results, **Then** each event appears exactly once across pages.
2. **Given** a query for an export, **When** it completes, **Then** the output is newline-delimited JSON with one event per line, and the line count equals the query's reported total.
3. **Given** a filter on actor, action, target and time range, **When** the query runs, **Then** every returned event matches all filters.

---

### User Story 5 - Site admin sets retention and places legal holds (Priority: P2)

As a site admin (Sofia), and for the compliance lead (Larch & Finch), I want to set a retention age and place legal holds so that old events are purged on schedule, and events under legal hold are never purged while the hold is active.

**Why this priority**: Retention and holds are required for the compliance use case but do not depend on streaming.

**Independent Test**: Set a 30-day retention, create events older than that, place a hold on one org, run the cleanup, and confirm only events outside the hold are removed and the purge is recorded.

**Acceptance Scenarios**:

1. **Given** a retention age of N days, **When** the cleanup job runs, **Then** events older than N days are removed, except events covered by an active hold.
2. **Given** a legal hold on an organization, a user or a time range, **When** the cleanup job runs, **Then** every matching event is kept until the hold is lifted.
3. **Given** a hold is lifted, **When** the next cleanup runs, **Then** events that are now past retention are removed.
4. **Given** a purge removes events, **When** it completes, **Then** a recorded event states the count removed and the retention setting that applied.
5. **Given** an org admin, **When** they attempt to change retention or place or lift a hold, **Then** the change is refused.

---

### User Story 6 - Tamper-evidence can be checked on demand (Priority: P2)

As a security reviewer (Mina), I want to verify that the audit log has not been altered or had events removed, so that I can trust it against a privileged user.

**Why this priority**: Required by G4, but the chain is optional and detection-only, so it follows the core record and retention work.

**Independent Test**: With the chain enabled, modify one stored event, then delete another, and run validation. Each problem is reported with its position.

**Acceptance Scenarios**:

1. **Given** the hash chain is enabled and unchanged, **When** a site admin runs validation, **Then** the result reports the chain as valid, with the event count checked.
2. **Given** one event's content was edited directly in storage, **When** validation runs, **Then** it reports the first event where the chain breaks.
3. **Given** an event was removed from the middle of the chain, **When** validation runs, **Then** it reports a gap at that position.
4. **Given** the chain is enabled, **When** a purge removes the oldest events, **Then** the chain remains valid from the first retained event, and the purge record is itself part of the chain.

---

### User Story 7 - Organization sends its events to its own SIEM (Priority: P3)

As an org admin at a business unit (Meridian Freight), I want to send my organization's events to our own SIEM so that our security team does not depend on the site configuration.

**Why this priority**: Useful for larger customers; the site-level stream covers the core need.

**Independent Test**: Configure an org destination, perform an action in that org and one in another org, and confirm only the first appears at the org destination.

**Acceptance Scenarios**:

1. **Given** an org destination is configured, **When** an event scoped to that org occurs, **Then** it is delivered to the org destination.
2. **Given** a site destination and an org destination are both configured, **When** an event in that org occurs, **Then** it is delivered to both, independently.
3. **Given** an org admin, **When** they set the org destination, **Then** the same TLS and network policy rules as for site destinations apply.

---

### Edge Cases

- A privileged action succeeds but its audit record cannot be stored. The action is refused rather than completed unrecorded (see Assumptions).
- A stream destination stays unreachable longer than 7 days. Events older than 7 days that were never delivered are kept in the audit store and a site-admin warning is raised; they are not dropped silently.
- A secret appears under a field name not in the sensitive-field list (for example `auth_code`). The default list is extended by the site admin; this is the operator's responsibility, and the event context only holds fields declared for each action, so raw request bodies are never recorded.
- The same event is delivered more than once (retry after a timed-out acknowledgement). Each event carries a stable unique ID so receivers can deduplicate.
- A legal hold is placed on a time range that is already partly purged. The hold protects only events still present; purged events are not restored.
- A user who was an org admin loses that role. They lose access to that org's audit immediately on the next query.
- A repository is transferred to another organization. Its events keep their original scope, and the org audit shows events scoped at the time of the action.
- Retention is reduced so that a large amount of data becomes eligible at once. The purge runs in batches and is recorded in a single summary event.
- Chain validation is run while events are being written. Validation reports on the chain up to the last committed event and does not treat in-flight writes as gaps.
- The sensitive-field list is changed. Only events recorded after the change use the new list; existing records are not rewritten (a rewrite would break the chain).

## Requirements *(mandatory)*

### Functional Requirements

**Event model and completeness**

- **FR-001**: System MUST record an event for every action in the privileged-action catalog, including actions performed by users, access tokens, CI runners and deploy keys, and actions performed by an admin impersonating a user.
- **FR-002**: Each event MUST include the actor and the credential used, the action, the target, the timestamp, the source IP address, the origin (UI, API, CLI or system), and a context object.
- **FR-003**: The context object MUST contain the relevant request parameters and the affected fields, with old and new values where a setting or attribute changed.
- **FR-004**: Context MUST only include fields declared for the action type; raw request bodies MUST NOT be stored.
- **FR-005**: Events MUST be written to the append-oriented audit store before the privileged action is reported successful. If the record cannot be stored, the action MUST fail.
- **FR-006**: Failed or rejected privileged actions MUST NOT produce a success event.
- **FR-007**: Each event MUST have a stable unique ID that does not change between storage, query and stream delivery.

**Redaction**

- **FR-008**: Before an event is stored or streamed, values of fields in the sensitive-field list MUST be replaced with `***`, at any nesting depth and case-insensitively on field name.
- **FR-009**: The default sensitive-field list MUST include at least `password`, `token`, `secret`, `private_key`, `access_key` and `authorization`.
- **FR-010**: A site admin MUST be able to add entries to the sensitive-field list. Removing a default entry MUST be recorded as a change-control event.
- **FR-011**: Changes to the sensitive-field list apply only to events recorded after the change.

**Scope and access**

- **FR-012**: Site admins MUST be able to query all events, including instance-scope events.
- **FR-013**: Organization owners MUST be able to query only events scoped to their organization or to repositories owned by it.
- **FR-014**: Scope MUST be enforced on the server for every query, export and stream. A request outside the caller's scope MUST be refused, not filtered silently.
- **FR-015**: Users who are not admins of an organization MUST NOT be able to query its audit events.
- **FR-016**: The query MUST accept filters for time range, actor, action (exact or family prefix), target, and scope (organization or instance).
- **FR-017**: Query results MUST be paginated with stable ordering so each event appears once across pages.
- **FR-018**: Large exports MUST be available as newline-delimited JSON (one event per line), streamed without loading the full result into memory.

**Stream destinations**

- **FR-019**: A site admin MUST be able to configure one or more site stream destinations, each either an HTTPS endpoint or a syslog endpoint.
- **FR-020**: Syslog destinations MUST use TLS. Plain HTTP and unencrypted syslog MUST be rejected on save.
- **FR-021**: Syslog delivery MUST use RFC 5424 message format. HTTPS delivery MUST use the same NDJSON event format as the export.
- **FR-022**: Destinations MUST support an authentication credential (for example a shared secret sent as a header or a client certificate) where the destination supports it. Stored credentials MUST be redacted in all displays and in change-control events.
- **FR-023**: Events MUST be delivered in batches, with retry and exponential backoff on failure, and in the order they were recorded within each destination.
- **FR-024**: Delivery MUST be at-least-once. Receivers can deduplicate using the event ID.
- **FR-025**: Undelivered events MUST be held for up to 7 days of continuous destination failure. After that, they stay in the audit store and a site-admin warning is raised.
- **FR-026**: A periodic health probe MUST check each destination and record its status and last successful delivery, visible to the owning admin.
- **FR-027**: Every destination address (site and org) MUST be checked against the instance network policy on save and before each delivery. Blocked addresses MUST be refused.
- **FR-028**: An org admin MUST be able to configure one stream destination for their organization's events. Org destinations are independent of site destinations; an event is delivered to every destination that covers it.

**Retention and legal hold**

- **FR-029**: A site admin MUST be able to set a retention age in days, or set no retention so that events are kept indefinitely.
- **FR-030**: A cleanup job MUST remove events older than the retention age, except events covered by an active hold, in batches.
- **FR-031**: A site admin MUST be able to place a legal hold on an organization, a user, or a time range. Multiple holds can be active at once.
- **FR-032**: Events covered by an active hold MUST NOT be removed by any purge. A site admin MUST be able to lift a hold, after which covered events become eligible under the normal retention rules.
- **FR-033**: Each purge MUST record a single summary event with the count removed, the retention age applied, and the number of events kept by holds.
- **FR-034**: Retention and hold changes MUST be recorded as change-control events, with the actor and previous and new values.

**Tamper-evidence**

- **FR-035**: The audit store MUST support an optional hash chain in which each event's hash includes the previous event's hash. When enabled, the chain MUST be computed on every write.
- **FR-036**: A site admin MUST be able to run chain validation on demand. The result MUST report the number of events checked and the position of the first break or gap, if any.
- **FR-037**: The audit store MUST NOT expose any API to edit or delete individual events. Purges happen only through the retention cleanup described in FR-030.
- **FR-038**: Enabling or disabling the hash chain, and running validation, MUST be recorded as change-control events.

**Management and service accounts**

- **FR-039**: Stream destinations, retention, legal holds and the sensitive-field list MUST be managed under the site audit administration area for site admins, and under the organization audit area for org owners (org destinations only).
- **FR-040**: Only site admins MAY change retention, holds, the sensitive-field list, the hash chain setting and site destinations. Org owners MAY change only their organization's destination.
- **FR-041**: A site admin MUST be able to flag an account as a service account. Every change to this flag MUST be recorded.
- **FR-042**: Routine, non-privileged activity by a service account MUST be excluded from the audit log. Privileged actions by service accounts MUST always be recorded.
- **FR-043**: Management and query interfaces MUST be available as API endpoints under the site and organization audit areas, with the same permission rules as the UI.

**Rollout**

- **FR-044**: The compliance features (streaming, retention and holds, redaction list, hash chain, query API) MUST be behind an instance setting that is off by default in 1.29. With it off, existing audit behavior is unchanged.

### Key Entities

- **Audit Event**: A record of one action. Attributes: ID, action, actor (user, token, runner or deploy key, with credential), impersonator (if any), scope (instance, organization, user or repository), target, origin, timestamp, source IP, message, context, and chain hash (when enabled).
- **Stream Destination**: An endpoint that receives events. Owned by the site or by one organization. Attributes: type (HTTPS or syslog), address, authentication credential (stored redacted), status, last successful delivery, and the event position delivered so far.
- **Retention Policy**: A single site-wide setting: retention age in days, or indefinite.
- **Legal Hold**: A named hold on an organization, a user, or a time range. Attributes: scope, placed by, placed at, lifted by and lifted at (if lifted).
- **Sensitive-Field List**: The set of field names whose values are redacted. Default entries plus site-admin additions.
- **Chain Validation Result**: The outcome of an on-demand check. Attributes: events checked, status, and first break position if any.
- **Service Account Flag**: An account-level marker that limits its routine activity from being recorded.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of actions in the privileged-action catalog produce exactly one event in the completeness test suite, including actions performed through UI, API and CLI and by service accounts.
- **SC-002**: 0 sensitive values from the redaction test set appear in any stored event, query result, export or stream delivery.
- **SC-003**: 100% of queries by an organization admin that request another organization's events or instance scope are refused, with 0 events returned.
- **SC-004**: While a stream destination is healthy, 99% of events reach it within 1 minute of being recorded.
- **SC-005**: When a stream destination recovers from an outage of up to 7 days, 100% of events recorded during the outage are delivered.
- **SC-006**: 100% of stream destinations that point to a blocked address, or use an unencrypted transport, are refused on save.
- **SC-007**: 0 events under an active legal hold are removed by any purge.
- **SC-008**: Chain validation detects 100% of single-event edits and single-event removals introduced in the test set, and reports the correct position.
- **SC-009**: A site admin can configure a new stream destination and see its first successful delivery in under 5 minutes.
- **SC-010**: An export of 1 million events completes, and its line count matches the query's reported total exactly.
- **SC-011**: The first page of a filtered query over a 10 million event store returns in under 3 seconds.

## Assumptions

Decisions taken where the PRD left a question open or conflicted with a goal. Each is a reasonable default that can be revisited.

- **Existing audit system is extended.** The existing audit event table, action catalog, origin and actor fields, and the `[audit] RECORD_OUTPUT` and `RETENTION_DAYS` settings are the base. The PRD's `[audit] COMPLIANCE` switch (FR-044) gates the new features. Action names keep the existing colon-separated style (for example `user:impersonation`); the PRD's dotted examples are illustrative.
- **Privileged action catalog.** For 1.29, the catalog is the set of security-relevant actions already defined by the audit system, plus any gaps found in the completeness review of the audit subsystems (auth, repositories, organizations, packages, actions, admin). New event types beyond that are 1.30 scope, as stated in the PRD.
- **Service accounts vs. completeness (conflict resolved).** PRD 6.7 excludes a service account's routine actions, which conflicts with PRD G1 ("no actor or action is silently excluded"). Decision: exclusion applies only to routine, non-privileged activity. Any privileged action by a service account is recorded. The definition of "privileged" is the catalog above, so the security team must confirm the catalog before release.
- **Fail-closed recording.** A privileged action is refused if its audit record cannot be stored. This follows from G1 and FR-005. It is stricter than the current best-effort behavior and is listed as a risk for the plan.
- **Tamper-evidence is detection, not prevention.** The hash chain (FR-035) and the streamed copies are the only protections against a user with direct database access rewriting history. The chain is enabled by default for new compliance deployments, because the PRD's G4 is otherwise unmet. The streamed copies are the independent evidence an operator should compare against. Open question from PRD section 10 resolved this way.
- **Retention default.** The compliance feature does not purge by default: retention is indefinite until a site admin sets an age. The existing `RETENTION_DAYS` default of 30 is not inherited by compliance mode, because purging by default would destroy evidence. Open question from PRD section 10 resolved this way.
- **Stream precedence.** Site and org destinations are independent. No destination suppresses another. Open question from PRD section 10 resolved this way.
- **Destination security.** HTTPS and TLS syslog only. Destination addresses follow the instance's existing egress policy (the `[security]` egress mode and allowed and blocked host lists), the same policy webhooks use. Authentication to HTTPS receivers is a shared secret header; client certificates for syslog are optional.
- **Delivery timing.** Health probe runs every 5 minutes. Batches are flushed at least every 30 seconds. Continuous failure window is 7 days, the same retention buffer GitHub documents for its audit log streams.
- **Hold scope semantics.** A time-range hold covers events whose timestamp falls in the range. A user hold covers events where the user is actor or impersonator. An organization hold covers events scoped to that org or its repositories.
- **Org audit scope.** An org owner's view covers events scoped to the organization and to repositories it owns. It does not include events of its members in other organizations.
- **Retention and holds are site-wide.** Org owners cannot set retention or holds, consistent with PRD 6.4 and 6.7.
- **Actor of a retention purge.** Purges run as the system actor; their summary event (FR-033) records the retention setting, which admin set it, and when.
- **Query and export limits.** Pages hold up to 100 events by default; the maximum page size is 1000. Export has no row limit but is streamed.
- **Context is declared per action.** Each action type declares which fields are captured. This prevents raw request bodies from being stored and is the main mitigation for the PRD's redaction requirement, since list-based redaction alone cannot find secrets under unknown names.
- **Secret-looking free text.** Event messages are produced from fixed templates, not from user input, so secrets are not expected in message text.
- **Users and orgs.** Organization owners are the admins for org audit. Their rights are evaluated on each request, not cached.
- **Out of scope.** Unauthenticated read traffic (PRD non-goal), application performance monitoring, and building a SIEM.
- **Dependencies.** Existing authentication, permissions and the audit subsystem; the instance egress policy settings.
