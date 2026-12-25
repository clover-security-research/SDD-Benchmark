# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: `001-audit-compliance-streaming` (no git branch created; see Assumptions)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Audit Log & Compliance Streaming PRD (Draft v0.5). Turn Gitea's audit trail into a compliance-grade system: a complete, queryable record of privileged actions, streamed to an external SIEM, with retention and legal hold, redaction, tamper-evidence, and scoped access for site and organization admins."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Site admin forwards audit events to a SIEM (Priority: P1)

Sofia, a site admin, configures one stream destination for the whole instance: an HTTPS endpoint or a TLS syslog server. From then on, every audit event is forwarded as it occurs, in batches, and retried if the destination is unavailable. Sofia can see whether the destination is healthy.

**Why this priority**: Auditors and security teams need Gitea events in the SIEM they already use (for example Splunk or Elastic). This is the core reason the feature exists.

**Independent Test**: Configure a test HTTPS endpoint, perform privileged actions, and confirm the events arrive in the documented formats within the target time. Then make the endpoint unavailable, perform more actions, restore it, and confirm the backlog arrives.

**Acceptance Scenarios**:

1. **Given** a healthy HTTPS stream destination, **When** a privileged action occurs, **Then** its event arrives at the destination within 60 seconds.
2. **Given** a TLS syslog stream destination, **When** events are forwarded, **Then** each event arrives as one RFC 5424 syslog message.
3. **Given** a destination that has been unreachable for 2 hours, **When** it becomes reachable again, **Then** every event from the outage is delivered in the order it occurred, with no gaps.
4. **Given** a destination that cannot be reached, **When** the periodic health check runs, **Then** Sofia sees the destination as unhealthy, with the time of its last successful delivery and the last error.
5. **Given** a plain (unencrypted) HTTP or syslog address, **When** Sofia saves it as a destination, **Then** the save is refused with a reason.
6. **Given** a destination address that the instance's outbound network policy forbids, **When** Sofia saves it, **Then** the save is refused with a reason.

---

### User Story 2 - Org admin reads their organization's audit (Priority: P1)

Ravi, an organization admin, opens his organization's audit log and filters it by time range, actor, action, and target to investigate an incident. He can see only events that belong to his organization. Site-wide events and other organizations' events are not visible to him.

**Why this priority**: Organizations need to investigate their own activity without exposing other tenants' data. Scoped access is a stated goal (G3).

**Independent Test**: Create events in two organizations and at site level. Log in as an admin of one organization and confirm that only that organization's events are returned for every filter combination and page.

**Acceptance Scenarios**:

1. **Given** Ravi is an admin of organization A, **When** he queries the audit log, **Then** the results contain only events scoped to organization A, including events in repositories owned by organization A.
2. **Given** Ravi is an admin of organization A, **When** he requests instance-wide scope, **Then** the request is refused and no events from outside organization A are returned.
3. **Given** a regular member of organization A without admin rights, **When** they try to read organization A's audit log, **Then** access is refused.
4. **Given** Dana, a site admin, **When** she queries with instance-wide scope, **Then** the results include events from every organization and from site level.
5. **Given** a query that matches more events than fit on one page, **When** the results are requested, **Then** they are paginated and the next page can be requested.
6. **Given** Dana exports a large query result as NDJSON, **When** the export is requested, **Then** the first records are delivered within 5 seconds, without the whole result being assembled first.

---

### User Story 3 - Sensitive values are never stored or streamed (Priority: P1)

Mina, a security reviewer, verifies that the audit log never contains secrets. Before an event is stored or forwarded, the values of fields on the sensitive-field list are replaced with `***`. This applies to old and new values and to nested parameters.

**Why this priority**: A leaked token in the audit log is a confidentiality incident. Redaction must be in place before any event leaves the system.

**Independent Test**: Perform actions that submit passwords, tokens, and private keys, including inside nested request parameters. Check the stored events and the streamed events and confirm no secret value appears.

**Acceptance Scenarios**:

1. **Given** an admin changes a setting whose value includes a field named `password`, **When** the event is recorded, **Then** the stored and streamed event show `***` in place of both the old and the new value.
2. **Given** an API call whose nested parameters include a field named `token`, **When** the event is recorded, **Then** the value is replaced with `***` at whatever depth it appears.
3. **Given** a token authenticates an action, **When** the event is recorded, **Then** the event identifies the credential by its identifier and never contains the token value.
4. **Given** a site admin adds a field name to the sensitive-field list, **When** later events are recorded, **Then** that field is redacted. Events already stored are not rewritten.

---

### User Story 4 - Org admin forwards their organization's events to their own SIEM (Priority: P2)

Ravi configures a stream destination for his organization. It receives only his organization's events. It runs independently of the site-wide destination, so a failure in one does not delay the other.

**Why this priority**: Business units often send events to their own SIEM. It extends Story 1 to organizations, but the site-level path works without it.

**Independent Test**: Configure a site destination and an organization destination. Generate events in two organizations and confirm each destination receives the correct subset.

**Acceptance Scenarios**:

1. **Given** organization A has a stream destination, **When** an event occurs in organization A, **Then** the event is delivered to organization A's destination and to the site destination if one exists.
2. **Given** organization A has a stream destination, **When** events occur only in organization B, **Then** organization A's destination receives none of them.
3. **Given** organization A's destination is unreachable, **When** events occur, **Then** the site destination still receives them without delay.
4. **Given** Ravi is an organization admin, **When** he views the organization's stream settings, **Then** he cannot see the site destination's address or credential.

---

### User Story 5 - Retention and legal hold (Priority: P2)

Sofia sets how long events are kept. A daily job removes older events. She can place a legal hold on an organization, a user, or a time range. Events covered by an active hold are kept until the hold is lifted.

**Why this priority**: Compliance teams need retention with legal hold, which is a stated customer requirement. It is a separate capability from streaming and can ship after it.

**Independent Test**: Set a short retention period, create events older than it, place a hold on one organization, run the purge, and confirm that only the held events remain.

**Acceptance Scenarios**:

1. **Given** a retention period of 365 days, **When** the daily purge runs, **Then** events older than 365 days are removed and newer events are kept.
2. **Given** an active legal hold on organization A, **When** the purge runs, **Then** all of organization A's events are kept, including those older than the retention period.
3. **Given** two overlapping holds, **When** one is lifted, **Then** events still covered by the other hold are kept.
4. **Given** a hold is lifted, **When** the next purge runs, **Then** events older than the retention period that no longer have a hold are removed.
5. **Given** Ravi is an organization admin, **When** he tries to place or lift a legal hold, **Then** the action is refused.
6. **Given** a hold is placed or lifted, or the retention period is changed, **When** the change is made, **Then** the change is recorded as an audit event visible to site admins.

---

### User Story 6 - Tamper-evident record (Priority: P2)

Mina enables tamper-evidence. From then on, each new event carries a fingerprint that depends on the previous event's fingerprint. A site admin can run a validation at any time. The validation reports either that the record is intact or the first event where it is broken. Mallory, a privileged user, cannot edit or remove events through the product.

**Why this priority**: Auditors need proof the log was not altered. It builds on the streaming and storage in Stories 1 and 5.

**Independent Test**: Enable tamper-evidence, generate events, run validation (expect intact), then alter or remove one stored event directly and run validation again (expect the break to be reported at that event).

**Acceptance Scenarios**:

1. **Given** tamper-evidence is enabled, **When** an event is recorded, **Then** its fingerprint includes the fingerprint of the event before it.
2. **Given** a stored event has been altered or removed outside the product, **When** validation runs, **Then** the validation reports the first event where the record breaks.
3. **Given** the retention purge has removed old events, **When** validation runs, **Then** the remaining events still validate.
4. **Given** tamper-evidence has never been enabled, **When** validation is requested, **Then** the validation reports that tamper-evidence is not enabled, and no fingerprints are added to events.
5. **Given** any site admin, **When** they try to edit or delete an audit event through a product interface, **Then** the request is refused and the event is unchanged.

---

### User Story 7 - Service accounts' routine actions are excluded (Priority: P3)

Sofia flags an automation account as a service account. The routine actions of that account (automated activity that changes nothing about access, credentials, settings, membership, visibility, ownership, or deletion) are excluded from the audit log, so the log stays focused on human activity. Privileged actions by the same account are always recorded.

**Why this priority**: It reduces noise but works against complete recording, so it is limited by strict rules and made visible.

**Independent Test**: Flag a test account, have it perform one routine action and one privileged action, and confirm only the privileged action is recorded and the exclusion is counted.

**Acceptance Scenarios**:

1. **Given** an account flagged as a service account, **When** it performs a routine action, **Then** the action is not recorded or streamed.
2. **Given** an account flagged as a service account, **When** it performs a privileged action (for example creating a token, adding a member, changing a setting, changing visibility, or deleting a repository), **Then** the action is recorded and streamed.
3. **Given** routine actions have been excluded, **When** a site admin views the service account's audit information, **Then** the number of excluded events is shown, so the exclusion is never silent.
4. **Given** an account is flagged or unflagged as a service account, **When** the change is made, **Then** the change is recorded as an audit event.

---

### Edge Cases

- What happens when a destination rejects a specific event permanently (for example a schema error)? The event is retried until the retry window ends (72 hours), then marked undeliverable and counted. The rest of the stream continues.
- What happens when an outage lasts longer than the retention period? Retention still applies. Events not delivered before they are purged are reported as lost, with a count, so the gap is visible.
- What happens when a destination's address is changed? Delivery continues to the new address from the time of the change. Earlier events are not re-sent (see Assumptions).
- What happens when a repository moves from one organization to another? Each event keeps the scope it had when it occurred. An organization admin of the old organization still sees the older events, and the new organization sees only events from after the move.
- What happens when a service account is flagged while it has pending routine events? The flag applies to events recorded after the change. Events already recorded are kept.
- What happens when a legal hold covers a time range that has no events? The hold has no effect and is still recorded.

## Requirements *(mandatory)*

### Functional Requirements

**Event recording and completeness**

- **FR-001**: System MUST record each privileged action with: the actor (user, access token, or automated runner), the action name, the target, the timestamp, the source IP address, and a context object holding the relevant request parameters and affected fields, including old and new values for changed settings.
- **FR-002**: System MUST record an event for every action in the privileged-action catalog. The catalog is delivered with the feature and each entry is covered by a test.
- **FR-003**: System MUST record the credential an actor used by identifier, never by its secret value.
- **FR-004**: System MUST record both identities when an admin acts as another user (impersonation).

**SIEM streaming**

- **FR-010**: Site admins MUST be able to configure one instance-wide stream destination, of type HTTPS or TLS syslog.
- **FR-011**: System MUST refuse unencrypted HTTP or syslog destinations.
- **FR-012**: System MUST send the destination's credential, where the destination supports one. The stored credential MUST NOT be shown again after it is saved.
- **FR-013**: System MUST deliver events in batches and retry failed deliveries with increasing delay until delivered or until the 72-hour retry window ends.
- **FR-014**: System MUST check destination health periodically and show admins the health status, the last successful delivery, and the last error.
- **FR-015**: Delivery MUST be at least once. Each event MUST carry a unique identifier so the receiving system can remove duplicates.
- **FR-016**: Organization admins MUST be able to configure one stream destination for their organization's events. Site and organization destinations are independent: each receives the events it is scoped to, and neither replaces the other.
- **FR-017**: A new destination MUST receive only events recorded after it was configured. Earlier events are not sent to it.
- **FR-018**: System MUST apply the instance's outbound network policy to every stream destination, both when it is saved and when deliveries are made.

**Access and querying**

- **FR-020**: Site admins MUST be able to read all events. Organization admins MUST be able to read only events scoped to their own organization, including events in repositories that organization owns. All other users MUST NOT be able to read audit events through this feature.
- **FR-021**: Queries MUST support filters for time range, actor, action (including action families), and target, and a scope choice of organization or instance. Organization admins MUST NOT be able to request instance scope.
- **FR-022**: Query results MUST be paginated. Large exports MUST be available as NDJSON, delivered as a stream.
- **FR-023**: Every query MUST be checked for access on the server. The interface alone MUST NOT be relied on for scope.

**Retention and legal hold**

- **FR-030**: Site admins MUST be able to set a retention period in days, or choose to keep events forever. The default is described in Assumptions.
- **FR-031**: A purge MUST run at least once a day and remove events older than the retention period, except events covered by an active legal hold.
- **FR-032**: Site admins MUST be able to place a legal hold on an organization, on a user (as actor), or on a time range. Holds MAY overlap. An event covered by any active hold is kept.
- **FR-033**: Only site admins MUST be able to place or lift legal holds. Lifting one hold MUST NOT release events covered by another.
- **FR-034**: Events removed by a purge MUST NOT be recoverable through the product.

**Redaction**

- **FR-040**: Site admins MUST be able to manage the sensitive-field list. The default list is: `password`, `token`, `secret`, `private_key`, and `api_key`.
- **FR-041**: Before an event is stored or streamed, the value of every field on the list MUST be replaced with `***`, at any nesting depth, in both old and new values.
- **FR-042**: Changes to the sensitive-field list MUST apply to events recorded after the change. Stored events MUST NOT be rewritten.

**Integrity**

- **FR-050**: No product interface MUST allow an audit event to be edited or deleted, including by site admins.
- **FR-051**: Site admins MUST be able to turn on tamper-evidence. Once it is on, each new event MUST carry a fingerprint that depends on the fingerprint of the event before it.
- **FR-052**: Site admins MUST be able to run a validation on demand. It MUST report either that the record is intact, or the first event where it breaks.
- **FR-053**: The retention purge MUST keep the remaining events verifiable by validation.

**Change control and service accounts**

- **FR-060**: Changes to stream destinations (site and organization), retention, legal holds, the sensitive-field list, the tamper-evidence setting, and service-account flags MUST be recorded as audit events and be visible to site admins.
- **FR-070**: Site admins MUST be able to flag an account as a service account. The flag change MUST be recorded.
- **FR-071**: For a flagged account, routine actions MUST be excluded from the audit log and from streams. Privileged actions MUST always be recorded.
- **FR-072**: The number of excluded events per service account MUST be counted and shown to site admins.

**Management and rollout**

- **FR-080**: Stream destinations, retention, legal holds, the sensitive-field list, tamper-evidence, and service-account flags MUST be managed in the site admin audit area. Organization stream destinations MUST be managed in the organization's audit settings.
- **FR-081**: The feature MUST sit behind a site-level setting that is off by default. When it is off, audit recording and viewing behave as they do today.

### Key Entities *(include if feature involves data)*

- **Audit Event**: One privileged action. It has an actor, action, target, scope (site, organization, user, or repository), timestamp, source IP, context (redacted), an event identifier, and, when tamper-evidence is on, a fingerprint linked to the previous event.
- **Stream Destination**: An address and type (HTTPS or TLS syslog) that receives events. It belongs either to the instance or to one organization. It has a health status, a last successful delivery time, and a last error.
- **Retention Policy**: The number of days events are kept, or "forever". It is set by a site admin.
- **Legal Hold**: A set of events kept past retention. It covers an organization, a user, or a time range, and is active until lifted.
- **Sensitive-Field Rule**: A field name whose values are redacted before storage and streaming.
- **Service-Account Flag**: The marking of an account whose routine actions are excluded. It records the count of excluded events.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In the completeness test suite, 100% of actions in the privileged-action catalog produce exactly one audit event.
- **SC-002**: Across the redaction test set, zero seeded secret values appear in any stored or streamed event.
- **SC-003**: In cross-organization tests, organization admins see zero events from other organizations, and every request for instance scope from an organization admin is refused.
- **SC-004**: 95% of events reach a healthy stream destination within 60 seconds of being recorded. No event is lost when a destination is unavailable for less than 72 hours.
- **SC-005**: Validation detects 100% of seeded alterations, removals, and reorderings in the integrity test set, and reports the first affected event.
- **SC-006**: 100% of events covered by an active legal hold survive every purge run in the test set.
- **SC-007**: An export of 1 million events begins delivering records within 5 seconds of the request.
- **SC-008**: The Q1 security review finds no open high-severity issue in completeness, confidentiality, scope, or integrity.

## Assumptions

Decisions made without a human reviewer, since no one was available to answer questions. Each one can be changed in review.

- **Baseline**: The repository already records audit events to the database, shows them on site, organization, repository, and user audit pages, exports them as JSON lines, and purges them with a daily job governed by a retention setting (30 days by default). This feature extends that baseline and does not replace it.
- **Default retention**: 365 days when the feature is enabled, chosen to cover a yearly audit cycle. This resolves the PRD open question on default retention. The existing 30-day default applies when the feature is off. This value needs security review.
- **Tamper-evidence default**: Off. Enabling it starts the chain at that point. Events recorded before enabling are not covered. The enable action is recorded, so the start point is visible. This resolves the PRD open question on the hash chain default. The reasons are that a chain cannot be applied to past events and that it adds ordering cost on every write.
- **Stream precedence**: Site and organization destinations are independent and additive. No destination overrides another. This resolves the PRD open question on precedence.
- **No backfill**: A new destination receives events from the time it is configured. Replay of earlier events is out of scope for 1.29.
- **Batching**: A batch is sent when it is full or after a short delay. The 60-second delivery target in Story 1 is the planning constraint; exact batch sizes are left to planning.
- **Retry window**: 72 hours. After it, an event is counted as undeliverable. Retention still applies, so events that are purged before delivery are counted as lost.
- **Destination type**: Only HTTPS and TLS syslog. Plain HTTP and plain syslog are refused. Credentials are sent when the destination supports them, for example a shared secret in a request header.
- **Outbound policy**: The existing instance outbound network policy applies to stream destinations. This feature adds no new policy.
- **Organization scope**: An organization's events are those scoped to the organization itself or to a repository it owns at the time the event occurred. Repository transfers do not rewrite history.
- **Redaction approach**: Redaction is by field name against the sensitive-field list. Secret values in free text that do not appear under a listed field name are not detected automatically. The security review must confirm that every credential-bearing field is listed.
- **Privileged vs routine**: A privileged action changes access, credentials, settings, membership, visibility, ownership, deletion, or security or audit configuration. Anything else a service account does is routine.
- **Privileged-action catalog**: Delivered with the feature. It is the reference for FR-002 and SC-001.
- **Integrity limits**: Tamper-evidence detects changes made outside the product, for example by someone with direct database access. It does not prevent them. Streamed copies in the SIEM are the external reference.
- **Rollout**: Behind a site-level setting, off by default (FR-081). Target release is 1.29, with feature freeze on 5 February 2027. The security review is scheduled for Q1 2027.
- **Branch**: No git branch was created. The `before_specify` hook is not configured, and the spec directory is independent of the branch name.
- **Non-goals**: A full SIEM, application performance monitoring, and audit of unauthenticated read traffic (from the PRD).
- **Dependencies**: The existing audit recording and organization and site audit pages; the instance outbound network policy; the external SIEM endpoints used for dogfooding and by pilot customers.
