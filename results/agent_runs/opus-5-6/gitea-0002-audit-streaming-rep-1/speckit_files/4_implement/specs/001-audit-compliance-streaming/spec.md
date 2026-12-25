# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: `001-audit-compliance-streaming`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Audit Log & Compliance Streaming (Draft v0.5, 21 November 2026, target release 1.29). Turn Gitea's audit trail into a compliance-grade audit system: a complete, queryable record of privileged actions, streamed to an external SIEM, with retention and legal hold, redaction, tamper-evidence, and scoped access for site and org admins."

## Context: what exists today

The PRD says Gitea has no queryable audit store. This repository already has a basic one, so this feature extends it and must not build a second one beside it.

| Area | Already present | Missing for this feature |
|---|---|---|
| Recording | Events with actor, credential used, impersonating admin, action, scope, origin, IP address, time and metadata; off by default | Some privileged actions (for example password sign-ins, successful or failed); old and new values for most changes; protection against lost events (a failed write is only logged) |
| Viewing | Audit pages for site, organization, repository and user settings, filtered by action, actor and origin | Time and target filters; a query API; organization views that include the organization's repositories |
| Export | Newline-delimited JSON, site admins only | Organization export |
| Retention | One age limit, 30 days by default, enforced by a daily job | Legal hold, minimum retention, controlled changes |
| Confidentiality | Call sites choose what they record; there is no central redaction, and webhook URLs, which often embed credentials, are recorded in full | Redaction of every event |
| Streaming, tamper-evidence | None | Everything |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Complete, confidential record of privileged actions (Priority: P1)

Mina, a security reviewer, needs every privileged action recorded with who, what, on what and when, including actions by service accounts, tokens, runners and site admins, without any credential ending up in the log.

**Why this priority**: Every other capability depends on the record being complete and safe to share. Streaming or retaining an incomplete or secret-bearing log makes matters worse.

**Independent Test**: Enable compliance mode, perform each action in the privileged-action inventory with known marker secrets in the inputs, then confirm that each action has one attributable event and no marker appears in the log.

**Acceptance Scenarios**:

1. **Given** compliance mode is on, **When** an admin changes a repository from private to public, **Then** an event records the actor, credential type, action, repository, time, source IP, and the old and new visibility.
2. **Given** an account flagged as a service account, **When** it adds a deploy key, **Then** the event is recorded and marked as a service account action.
3. **Given** a site admin is impersonating another user, **When** they change a setting, **Then** the event names both the impersonated user and the admin.
4. **Given** a webhook whose URL contains a credential, **When** it is created, **Then** the event identifies the webhook but the credential is absent from every part of the event, including its readable message.
5. **Given** the audit store cannot accept writes, **When** a user attempts a privileged change, **Then** the change is refused with a clear error and does not take effect.

---

### User Story 2 - Scoped querying and export (Priority: P1)

Dana queries and exports instance-wide events for auditors. Ravi, an organization owner, investigates incidents using only his organization's events.

**Why this priority**: Answering "who did what, when" is the main request from customers, and a scope leak between organizations would be a serious incident.

**Independent Test**: Create events in two organizations. Query as a site admin, as each organization's owner and as an ordinary member, and compare each result with the events that reader is entitled to see.

**Acceptance Scenarios**:

1. **Given** events in organizations A and B, **When** the owner of A queries with any combination of filters, **Then** only events belonging to A, including those of its repositories, are returned.
2. **Given** the owner of A, **When** they request the instance scope or organization B, **Then** the request is refused, not silently narrowed, and the response does not reveal whether matching events exist.
3. **Given** a site admin, **When** they filter by time range, actor, action and target together, **Then** only events matching all filters are returned, in a stable order across pages.
4. **Given** a large result set, **When** a reader exports it, **Then** they receive one JSON object per line and can tell a complete export from a truncated one.
5. **Given** a repository was transferred from A to B, **When** both owners query, **Then** A sees the events from before the transfer, B sees those from after it, and both see the transfer itself.

---

### User Story 3 - Stream events to the company SIEM (Priority: P2)

Sofia configures an HTTPS or syslog destination so that events reach the SIEM as they happen, and can see whether delivery is healthy.

**Why this priority**: Streaming drives several pilots, and an off-instance copy is the strongest protection against an insider erasing evidence.

**Independent Test**: Point a destination at a test receiver, generate events, interrupt the receiver and restore it, then confirm that every event arrives.

**Acceptance Scenarios**:

1. **Given** a healthy destination, **When** a privileged action occurs, **Then** its event arrives in the chosen format.
2. **Given** the destination is down for several hours, **When** it recovers, **Then** all events from the outage are delivered without intervention.
3. **Given** a destination address the instance network policy forbids, **When** it is saved, tested, probed or delivered to, **Then** no connection is made and the admin sees that policy blocked it.
4. **Given** a saved destination with a credential, **When** an admin views it, **Then** the credential is never shown; **When** they change its address, **Then** they must enter the credential again.
5. **Given** a site admin removes the destination, **When** the change is saved, **Then** the removal is recorded, sent to the outgoing destination, and notified to the other site admins.

---

### User Story 4 - Retention and legal hold (Priority: P2)

Sofia sets how long events are kept and places holds on an organization, user or time range during litigation. Mallory, a privileged insider, must not be able to use the same controls to erase evidence quickly or quietly.

**Why this priority**: Pilots need retention with holds, but uncontrolled retention is the easiest way to destroy the log.

**Independent Test**: Create events of different ages, place overlapping holds, run cleanup, and check exactly which events remain. Then shorten retention and lift a hold, and confirm that nothing newly eligible is purged during the waiting period.

**Acceptance Scenarios**:

1. **Given** a retention age of 365 days and no holds, **When** cleanup runs, **Then** older events are removed, newer ones are kept, and the purge is itself recorded.
2. **Given** an expired event covered by two holds, **When** one is lifted, **Then** the event is still kept.
3. **Given** a site admin shortens retention or lifts a hold, **When** the change is saved, **Then** it is recorded, other site admins are notified, and no additional event becomes purgeable for 7 days, during which any site admin can cancel it.
4. **Given** a minimum retention set by the server operator, **When** a site admin sets a lower value, **Then** it is rejected.
5. **Given** an organization owner, **When** they try to change retention or a hold, **Then** they are refused.

---

### User Story 5 - Prove the log was not altered (Priority: P2)

Mina or an outside auditor verifies that no event was edited, inserted, removed or reordered, even by someone with write access to the database.

**Why this priority**: "Proof the log wasn't altered" is an explicit customer requirement and the basis for trusting the rest.

**Independent Test**: Verify an intact log. Then, directly in storage, edit one event, delete one, insert one and cut off the newest events, verifying after each change.

**Acceptance Scenarios**:

1. **Given** an untouched log, **When** verification runs, **Then** it passes and states the range covered.
2. **Given** an event was edited, inserted, removed or reordered directly in storage, **When** verification runs, **Then** it fails and identifies the first affected position.
3. **Given** the newest events were removed from storage, **When** the log is verified against a checkpoint held in the SIEM, **Then** the missing range is reported.
4. **Given** events were purged by the retention policy, **When** verification runs, **Then** it passes and reports the purge as authorized, distinct from tampering.

---

### User Story 6 - Organization-owned streaming (Priority: P3)

Ravi forwards his organization's events to his business unit's own SIEM without involving the site admin.

**Why this priority**: This serves decentralized companies and builds on the site stream, but it lets less-trusted users choose outbound addresses, so the site stream's safeguards must exist first.

**Independent Test**: Configure destinations for two organizations and the site, generate events in each, and compare what each receiver gets.

**Acceptance Scenarios**:

1. **Given** destinations for the site and organization A, **When** an event occurs in A, **Then** both receive it; **When** one occurs in B, **Then** A's destination does not.
2. **Given** an organization owner enters an internal address that is not allowed, **When** they save or test it, **Then** it is refused without revealing whether anything is listening there.
3. **Given** organization A's destination is slow or down, **When** events occur elsewhere, **Then** other destinations are not delayed.
4. **Given** an organization owner removes their destination, **When** later events occur, **Then** the site destination still receives them, along with the removal event.

### Edge Cases

- **Actor, organization or repository deleted or renamed**: events keep the identity recorded at the time. A new organization reusing an old name gains no access to the old one's events.
- **Reader loses their role while paging or exporting**: each new request is checked against current permissions. An export already running ends within 60 seconds of the loss.
- **Existing log at the time of enabling**: earlier events stay readable but are reported as predating verification. Earlier repository events do not record the owning organization, so only site admins see them in organization or instance queries.
- **Compliance mode turned off again**: streaming and the new management screens stop, but holds, minimum retention and waiting periods still bind cleanup, so turning it off cannot release held events. If the ordinary retention limit is shorter, it applies only after the 7-day wait. The gap in coverage is visible in verification.
- **Compliance mode on while recording is disabled**: the server refuses to start with a message explaining the conflict.
- **Actions that cannot be undone or refused** (for example a failed sign-in, or repository files already deleted): the event is kept durably and written when the store recovers. If anything is lost, the log contains an explicit gap entry.
- **Event values containing line breaks, control characters or text that looks like another log entry**: output stays one entry per event.
- **Oversized values**: shortened with a visible marker, after redaction, so that truncation cannot expose part of a secret.
- **Events purged before a long-failing destination received them**: the affected range is recorded as undelivered and shown in delivery health.
- **Cleanup runs as a hold is being placed**: once a hold is confirmed to the admin, no event it covers is purged.
- **Database restored from backup**: verification reports the discontinuity. An admin can acknowledge it with a reason, but the report continues to show it.
- **Delivery failures**: only changes in health are recorded as events, never each attempt, so an outage cannot flood the log.

## Requirements *(mandatory)*

### Functional Requirements

#### Recording

- **FR-001**: System MUST record one event for every completed privileged action, whether made through the web, API, command line, Git operations or a background job. Privileged actions are those that change authentication, access, visibility, credentials, security settings, ownership or audit configuration, or that delete repositories, packages or organizations.
- **FR-002**: The project MUST maintain an inventory of privileged actions covering authentication, repositories, organizations, packages, Actions and administration, with an automated check that each entry produces an event. Successful and failed sign-ins MUST be in the inventory.
- **FR-003**: Each event MUST have a unique identifier, actor, actor kind (user, service account, token, runner or system), credential reference, impersonating admin if any, action, target, owning organization if any, origin, time, source IP if any, and context.
- **FR-004**: Context MUST show the old and new value of each changed setting, except that sensitive or potentially sensitive values are shown only as changed.
- **FR-005**: No actor, role or account type may be exempt from recording, and no setting may create such an exemption. An unidentified actor MUST be recorded as unknown, not skipped.
- **FR-006**: Site admins MUST be able to mark an account as a service account. The mark MUST only label events and allow readers to filter them, and changing it MUST be recorded.
- **FR-007**: In compliance mode, a privileged change MUST NOT take effect unless its event is durably recorded. If an action cannot be refused, its event MUST be kept durably until recorded, and any loss MUST appear as an explicit gap entry.
- **FR-008**: Source IP MUST come from the connection, or from forwarding information supplied by a trusted proxy only.

#### Confidentiality

- **FR-009**: Only context fields explicitly chosen for each action may be recorded. Complete request bodies, authentication headers and cookies MUST never be recorded.
- **FR-010**: Before an event is stored, system MUST replace sensitive values with `***` in every part of it, including names, nested values and the readable message. A value is sensitive if its field name is on the sensitive-field list (ignoring case and separators) or if its content is recognizably a credential in any field, including Gitea tokens, private keys, authorization values, and credentials in URLs.
- **FR-011**: Webhook and stream destination addresses in events MUST be reduced to scheme and host, because their paths and parameters can be credentials. The event MUST still identify which webhook or destination was affected.
- **FR-012**: Values of Actions secrets and variables MUST never be recorded.
- **FR-013**: The sensitive-field list MUST have a built-in core, including at least password, token, secret and private key, that nobody can remove. Site admins MUST be able to add to it.
- **FR-014**: Redaction MUST also apply whenever events are displayed, queried, exported or streamed, so that events stored before this feature or before a list change are covered. Stored events MUST NOT be rewritten.

#### Access and querying

- **FR-015**: Site admins MUST be able to read all events. Organization owners MUST be able to read events belonging to organizations they own, including those of the organization's repositories. This feature MUST NOT give anyone else access.
- **FR-016**: System MUST determine the permitted scope from the caller's current permissions on every request. A requested scope can only narrow it, and a scope beyond the caller's permission MUST be refused.
- **FR-017**: An access token MUST NOT read audit data unless both its owner and its granted scopes permit it. Tokens limited to public resources MUST be refused.
- **FR-018**: An event MUST belong to the organization that owned the target when it occurred. A transfer MUST be visible to both the old and the new owner.
- **FR-019**: Queries MUST support filtering by time range, actor, action or action family, target, service account mark, and scope, with filters combined. An invalid filter MUST be rejected, not ignored.
- **FR-020**: Results MUST be paginated with a maximum page size and stable ordering.
- **FR-021**: Readers MUST be able to export events matching their filters, within their scope, as newline-delimited JSON, and detect an incomplete export. Each export MUST be recorded with its requester, scope and filters.
- **FR-022**: Query and export MUST be available through the web interface and through the API under the admin and organization audit areas.

#### Streaming

- **FR-023**: Site admins MUST be able to create, view, test, pause and remove destinations that receive all events. Organization owners MUST be able to do so for destinations that receive only their organization's events.
- **FR-024**: Destinations MUST be either HTTPS, receiving newline-delimited JSON, or syslog over TLS, receiving RFC 5424 messages. Unencrypted destinations MUST be rejected, and server certificates MUST be verified with no option to skip.
- **FR-025**: Every outbound connection (save-time check, test, health probe, delivery and retry) MUST comply with the instance network policy, checked against the address actually connected to. Redirects MUST NOT be followed.
- **FR-026**: Each event MUST be delivered to each applicable destination at least once, with batching and increasing delays between retries, for as long as the event is retained. Receivers MUST be able to detect duplicates by event identifier.
- **FR-027**: Each destination MUST be delivered to independently. An organization destination MUST NOT replace, filter or delay the site destination.
- **FR-028**: System MUST probe each destination at least daily and show its state, last success, last error and number of waiting events. It MUST notify the responsible admins when a destination becomes unhealthy and when it recovers.
- **FR-029**: Errors shown to organization owners MUST NOT include response content or details that would allow them to explore the internal network.
- **FR-030**: Destinations MUST support an authentication credential. It MUST be encrypted at rest, never displayed again, never recorded, and entered again when the destination address changes. Credentials embedded in the address MUST be rejected.
- **FR-031**: Site admins MUST be able to view and pause organization destinations.
- **FR-032**: Pausing, removing or redirecting a destination MUST be recorded, and system MUST attempt to deliver that event to the old destination before stopping.

#### Retention and legal hold

- **FR-033**: Site admins MUST be able to set a retention age, and a scheduled job MUST purge older events that are not held. No other means of deleting events may be offered to any role.
- **FR-034**: The server operator MUST be able to set a minimum retention age in the server configuration. Lower retention ages MUST be rejected.
- **FR-035**: Site admins MUST be able to place a hold, with a required reason, on an organization, a user, a time range, or a combination. A user hold MUST cover events where the user is actor, impersonating admin or target. An organization hold MUST cover its repositories' events.
- **FR-036**: Held events MUST NOT be purged by any cleanup path, including the existing cleanup job. An event is purgeable only when no hold covers it.
- **FR-037**: Shortening retention or lifting a hold MUST require a reason, take effect only after 7 days, and be cancellable by any site admin during that time.
- **FR-038**: Each purge MUST be recorded with its time range, number of events and the policy applied. Purge records MUST NOT be purged.
- **FR-039**: Organization owners MUST be able to see the retention age and any hold placed on their whole organization, excluding its reason, but not change them.

#### Integrity

- **FR-040**: In compliance mode, every event MUST be cryptographically linked to the previous one. This MUST NOT be optional while compliance mode is on.
- **FR-041**: The links MUST depend on a key kept outside the database, so that database write access alone is not enough to produce a valid altered log.
- **FR-042**: System MUST send integrity checkpoints to site destinations at least hourly, so that truncation or a complete rewrite can be detected from outside the instance.
- **FR-043**: Site admins and server operators MUST be able to verify the log on demand, optionally against an external checkpoint. The result MUST distinguish intact, altered or missing, purged by policy, and predating verification. Each run and its result MUST be recorded.
- **FR-044**: No interface may allow any role to create, edit or delete individual events.

#### Management and change control

- **FR-045**: Site settings MUST be grouped under Admin → Audit and organization settings under Org → Audit. Existing audit page addresses MUST continue to work.
- **FR-046**: Every change to destinations, retention, holds, the sensitive-field list or service account marks MUST be recorded with old and new values, subject to redaction, and MUST fail if it cannot be recorded.
- **FR-047**: All other active site admins MUST be notified when a site destination is paused, removed or redirected, when a hold is lifted, and when retention is shortened.
- **FR-048**: Compliance mode MUST be off by default and controlled only by the server configuration. Its state MUST be recorded at every start. On an instance that has never enabled it, existing audit behavior MUST be unchanged. After it has been enabled and turned off, existing holds, minimum retention and waiting periods MUST still apply.
- **FR-049**: Every output MUST encode event values so that a value cannot create, split or impersonate another entry or field.

### Key Entities

- **Audit Event**: An immutable record of one action, with the attributes in FR-003 and its integrity link. Belongs to the instance and, where applicable, to one organization.
- **Privileged-Action Inventory**: The list of actions that must be recorded, each with the context fields it may capture.
- **Stream Destination**: An outbound target owned by the site or one organization, with its type, address, credential, state, health and delivery position.
- **Retention Policy**: The current retention age, the operator's minimum, and any pending reduction.
- **Legal Hold**: A protected scope with its reason, creator, start, and pending or completed lift.
- **Purge Record**: Permanent evidence of an authorized purge, which lets verification span the removed range.
- **Integrity Checkpoint**: A statement of the log's position and integrity value at a point in time, stored externally.
- **Sensitive-Field List**: The fixed core plus site additions.
- **Service Account Mark**: A label on an account, used only to classify and filter events.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of actions in the privileged-action inventory produce exactly one event with the correct actor, target and time, for every actor kind.
- **SC-002**: In a test that places marker secrets in every accepted input of every inventoried action, no marker appears in stored, displayed, exported or streamed events.
- **SC-003**: Across all tested combinations of role, scope and filter, readers receive no events outside their permission.
- **SC-004**: With a healthy destination, 99% of events arrive within 60 seconds of the action.
- **SC-005**: After a 72-hour destination outage, 100% of retained events are delivered with no manual action.
- **SC-006**: 100% of test alterations made directly in storage (edit, insert, delete, reorder, truncate) are detected, given an external checkpoint for truncation, with no false alarms on an intact or policy-purged log.
- **SC-007**: No held event, and no event within a waiting period, is removed in any cleanup test.
- **SC-008**: No connection reaches a forbidden address in any test of saving, testing, probing, delivering or redirecting.
- **SC-009**: A compliance user can find who performed a given action on a given target and export the evidence in under 3 minutes.
- **SC-010**: With 10 million stored events, the first page of a query filtered by organization and time range appears within 2 seconds.
- **SC-011**: Users notice no slowdown in ordinary privileged actions: recording adds no more than 100 milliseconds for 95% of them.
- **SC-012**: All four 1.29 pilot organizations complete an audit evidence request using this feature alone.

## Assumptions

### Where this specification departs from the PRD

The PRD's goals (section 3) were treated as binding where its detailed requirements conflict with them. Product and security owners should confirm these decisions.

| PRD statement | Decision | Reason |
|---|---|---|
| 6.7: service accounts' routine actions are excluded | Recorded, labelled and filterable | Exclusion contradicts G1, and an admin could flag their own account to act unseen |
| 6.5: redaction by configured field names | Field names plus content recognition, with a core list that cannot be removed | G2 requires redaction "regardless of which field carries them" |
| 6.1: context captures request parameters | Only fields chosen for each action | Raw parameters carry secrets that no list can fully anticipate |
| 6.6: field values are included as provided | Redacted and safely encoded | Raw values break G2 and allow forged log entries |
| 6.5: hash chain is optional | Always on in compliance mode, keyed, with external checkpoints | G4 covers administrators, and anyone with database access could recompute an unkeyed chain |
| 6.4: site admins freely change retention and lift holds | Operator minimum, 7-day wait, reason and notifications | G4 says admins cannot erase records to hide activity |
| 6.3: a scope parameter selects the slice | It can only narrow what the caller may already read | G3 requires server-side enforcement |

### PRD open questions

- **Default retention**: 365 days in compliance mode, with a default operator minimum of 90 days. The existing 30-day default still applies when compliance mode is off. Enabling compliance mode never makes existing events purgeable sooner.
- **Hash chain default**: always on in compliance mode, as above.
- **Site and organization streaming precedence**: neither takes precedence; both receive the events that apply to them.

### Other assumptions

- "Org admin" means a member of the organization's Owners team, which is who can open organization settings today.
- A second-person approval was considered for retention and hold changes but not required, because many instances have one site admin. The waiting period, notifications and external copy provide the control instead.
- Tamper-evidence means alteration is detectable, not impossible. Someone who controls both the server and its key can forge the local log; only comparison with externally stored events and checkpoints reveals that. Sites needing protection from server operators must configure a destination those operators do not control.
- Changes made directly in the database, outside Gitea, produce no events. Alterations to the audit log itself are still detected.
- Audit events are kept when an account is deleted. Operators are responsible for reflecting this in their privacy notices.
- Existing action names (such as `repository:visibility:update`) are kept, instead of the PRD's illustrative dotted names, so that current log consumers keep working.
- "Instance network policy" is the existing setting that governs outbound requests such as webhooks. When a proxy is configured, the proxy is responsible for restricting the final target, as it is today. Syslog connections that the proxy cannot carry are checked directly.
- Existing repository and user audit pages stay available to the same people and gain redaction in compliance mode. With compliance mode off, webhook URLs continue to be recorded in full as today; whether to fix that separately is a decision for the maintainers.
- Ordinary page views of the audit log are not recorded; exports (FR-021) and verification runs (FR-043) are.
- GitHub and GitLab were checked as prior art. [GitHub](https://docs.github.com/en/enterprise-cloud@latest/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/streaming-the-audit-log-for-your-enterprise) checks stream health every 24 hours and notifies owners, which FR-028 follows. [GitLab](https://docs.gitlab.com/user/compliance/audit_event_streaming/) lets group owners stream events for their group and its projects, which FR-015 and FR-023 follow.

### Out of scope

- SIEM features such as correlation and alerting, performance monitoring, and auditing of unauthenticated reads.
- Saved queries, anomaly hints and further event types beyond the inventory, all planned for 1.30.
- Vendor-specific integrations; Splunk and Elastic are reached through HTTPS or syslog.

### Dependencies

- Security review by Dilan Abeywardena (scheduled Q1) before the 5 February 2027 feature freeze, including the departures above.
- The existing audit log, network policy, notification email, scheduled jobs and secret encryption.
