# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: `001-audit-compliance-streaming`

**Created**: 2026-12-25

**Status**: Draft

**Input**: PRD "Audit Log & Compliance Streaming", draft v0.5 (21 November 2026), target release 1.29. In short: turn the existing audit trail into a compliance-grade audit system with a complete, queryable record of privileged actions, streaming to an external SIEM, retention and legal hold, redaction, tamper-evidence, and scoped access for site and organization admins.

## Context

Gitea already records many security-relevant events. Site admins can browse and export them, and organization, repository and user settings pages list the events of that one entity. This feature extends that audit trail; it does not replace it. The gaps it closes:

- No query API, and no time-range or target filter.
- The organization page shows only events on the organization itself, not on its repositories.
- No streaming, legal hold or tamper-evidence. Retention is a single age that defaults to 30 days.
- No redaction. Some events store addresses, such as webhook URLs, that can themselves contain credentials.
- If an event cannot be stored, the action still succeeds and the loss is noted only in the server log.

Where the PRD's detailed requirements conflict with its goals G1–G6, this specification follows the goals. Each such decision is listed under [Deviations from the PRD](#deviations-from-the-prd).

**Terms**

- **Compliance mode**: the state in which this feature is active, switched on by `[audit] COMPLIANCE = true`.
- **Site admin**: an instance administrator. **Org admin**: a member of an organization's Owners team.
- **Privileged action**: any action that changes access, credentials, security-relevant settings, ownership, visibility or audit configuration, or that destroys content, plus sign-in failures against an existing account and impersonation. FR-002 lists the areas covered.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Complete and confidential record (Priority: P1)

Mina, a security reviewer, needs every privileged action recorded with who did it, what changed, on what, when and from where, with no actor able to opt out and no secret ending up in the log.

**Why this priority**: Every other capability depends on the record. Streaming or retaining an incomplete or secret-bearing log makes matters worse.

**Independent Test**: Turn on compliance mode, perform one privileged action per covered area as a person, an access token, a runner, a service account and an impersonating admin, using recognizable fake secrets as inputs. Check the existing audit pages for one attributable event per action and no trace of the fake secrets.

**Acceptance Scenarios**:

1. **Given** compliance mode is on, **When** an admin changes a repository from private to public, **Then** one event records the actor, action, repository, time, source IP, and the old and new visibility.
2. **Given** an account marked as a service account, **When** it performs a privileged action, **Then** the event is recorded and streamed like any other and is labelled as coming from a service account.
3. **Given** an admin impersonating another user, **When** they perform a privileged action, **Then** the event names both the impersonated user and the admin.
4. **Given** a webhook whose URL contains a credential, **When** the webhook is created, **Then** the event identifies the webhook but the credential does not appear in the store, any page, any export or any stream.
5. **Given** a secret supplied in a field not on the sensitive-field list, such as an access token pasted into a description, **When** the change is recorded, **Then** the recognized credential is replaced with `***`.
6. **Given** the audit store cannot accept writes, **When** an admin attempts to add a team member, **Then** the change is refused with a clear error and membership is unchanged.

---

### User Story 2 - Scoped query and export (Priority: P1)

Ravi, an org admin, investigates an incident across his organization and its repositories. Dana, in compliance, answers auditors' "who did what, when" questions and hands them an export. Neither can see events outside their authorization.

**Why this priority**: Querying is the minimum that makes the record useful to auditors, and a scope leak between organizations would be a security incident.

**Independent Test**: Create events in two organizations and at instance level, then query and export as an owner of each organization, an ordinary member and a site admin, and compare the results with what each may see.

**Acceptance Scenarios**:

1. **Given** events in organizations A and B, **When** an owner of A queries A's audit log, **Then** they see events for A and for repositories, teams and packages belonging to A at the time of the event, and nothing else.
2. **Given** an owner of A, **When** they request instance scope, or organization B, through any parameter or path, **Then** the request is denied and no event data or counts are returned.
3. **Given** an org member who is not an owner, **When** they request the organization's audit log, **Then** they are denied.
4. **Given** a site admin, **When** they filter by time range, actor, action and target together, **Then** only events matching all the filters are returned, in stable pages.
5. **Given** a result of 1,000,000 events, **When** a site admin exports it, **Then** they receive one valid JSON object per line, can tell whether the export is complete, and the export itself is recorded.
6. **Given** a repository transferred from A to B, **When** owners of each query, **Then** A's owners see events from before the transfer, B's owners see events from after it, and both see the transfer.

---

### User Story 3 - Stream to the site SIEM (Priority: P2)

Sofia, a site admin, configures an HTTPS or TLS syslog destination. Events arrive within seconds, and survive a SIEM outage.

**Why this priority**: The most requested integration among design partners, and the off-instance copy is the strongest protection against a malicious administrator.

**Independent Test**: Configure a test receiver, generate events, stop the receiver, generate more, restart it, and confirm every event arrives.

**Acceptance Scenarios**:

1. **Given** a working HTTPS destination, **When** privileged actions occur, **Then** the events arrive in batches as NDJSON, already redacted, with the configured authentication.
2. **Given** a TLS syslog destination, **When** events occur, **Then** each arrives as a valid RFC 5424 message.
3. **Given** the destination is down for 24 hours, **When** it recovers, **Then** every event from the outage is delivered without manual action, and duplicates can be recognized by event identifier.
4. **Given** a destination that the instance network policy does not allow, **When** it is saved, tested, probed or delivered to, **Then** no connection is made and the admin sees that policy blocked it.
5. **Given** an allowed destination that later resolves or redirects to a disallowed address, **When** delivery is attempted, **Then** nothing is sent to that address.
6. **Given** a destination with stored credentials, **When** any admin views it, **Then** the credentials are never shown.
7. **Given** an active destination, **When** a site admin disables, changes or deletes it, **Then** the change is recorded and the event is sent to the old destination before it stops.

---

### User Story 4 - Retention and legal hold (Priority: P2)

Sofia sets how long events are kept and places a hold for litigation. Mallory, also a site admin, cannot use either control to quietly erase evidence.

**Why this priority**: Required by regulated design partners, but only useful once the record exists.

**Independent Test**: With events of various ages, set a retention age, place and lift holds, run the cleanup, and compare what remains with the policy. Then attempt to erase recent events using only site-admin access.

**Acceptance Scenarios**:

1. **Given** retention of 365 days, **When** cleanup runs, **Then** unheld events older than 365 days are removed and all others remain.
2. **Given** a hold on a user, **When** cleanup runs, **Then** events where that user is the actor, the impersonator or the target remain, whatever their age.
3. **Given** two overlapping holds, **When** one is lifted, **Then** events covered by the other remain.
4. **Given** a site admin sets retention below the minimum, **When** they save, **Then** it is rejected.
5. **Given** a site admin shortens retention or lifts a hold, **When** they save, **Then** it is recorded and streamed at once, all site admins are notified, and no event becomes eligible for removal because of it for 7 days, during which any site admin can cancel it.
6. **Given** a cleanup run removed events, **When** the log is reviewed, **Then** an event states how many were removed, over what range and under which policy.

---

### User Story 5 - Prove the log was not altered (Priority: P2)

Mina verifies that no record was edited, inserted, removed or reordered, including by someone with direct access to the store.

**Why this priority**: Auditors need evidence of integrity, and G4 explicitly covers privileged insiders.

**Independent Test**: Verify an intact log, then edit, delete, insert and reorder records directly in the store, and truncate its end, verifying after each.

**Acceptance Scenarios**:

1. **Given** an untouched log, **When** a site admin runs verification, **Then** it reports success and the range verified.
2. **Given** one record edited, deleted, inserted or reordered directly in the store, **When** verification runs, **Then** it fails and identifies the first affected position.
3. **Given** the newest records were deleted, **When** verification is run against a checkpoint previously received by the SIEM, **Then** the missing records are detected.
4. **Given** events were removed by the retention cleanup, **When** verification runs, **Then** the authorized removal is reported as such and not as tampering.
5. **Given** an attacker who can write to the store but does not hold the integrity key, **When** they rewrite records and recompute the chain, **Then** verification still fails.

---

### User Story 6 - Organization's own SIEM (Priority: P3)

Ravi sends his organization's events to his business unit's SIEM without a site admin's involvement and without affecting the site stream.

**Why this priority**: Builds on stories 2 and 3, and only some design partners need it.

**Independent Test**: Configure destinations for the site and two organizations, generate events in each, and compare what each receiver gets.

**Acceptance Scenarios**:

1. **Given** organization and site destinations, **When** an event occurs in the organization, **Then** both receive it.
2. **Given** organization A's destination, **When** events occur in B or at instance level, **Then** A's destination receives none of them.
3. **Given** an org admin enters an internal network address the instance policy does not allow, **When** they save or test it, **Then** it is refused, and the message does not reveal whether anything is listening there.
4. **Given** an organization's destination is failing, **When** events occur, **Then** other destinations and user actions are unaffected.

### Edge Cases

- **Hostile values**: line breaks, control characters or delimiters in names and other user-supplied values are encoded, so one event never produces two records or forges fields.
- **Very large changes**: oversized context is shortened and marked as shortened. Actor, action, target and time are never shortened.
- **Deleted or renamed accounts and organizations**: events are kept and show the name at the time. Someone who later takes a freed name gets no access to earlier events.
- **Organization deleted**: its events stay available to site admins under normal retention, its destination receives the deletion event and then stops, and its holds stay in force.
- **Org admin loses ownership**: access ends with the next request.
- **Actions without a person or request**: scheduled jobs, command-line administration and runners are recorded under a named non-human actor, without a source IP where there is none.
- **Unknown actor**: the event is recorded as unknown rather than dropped.
- **Action already happened**: where refusing is impossible, such as a failed sign-in, and the store is unavailable, the loss is itself recorded once writing recovers, and site admins are alerted.
- **Failed sign-in with an unknown name**: the submitted name is not recorded, because people type passwords into the name field.
- **Outage longer than retention**: undelivered events that reach retention age are removed, and the destination's status and the log state how many were not delivered.
- **Compliance mode turned off**: this takes server configuration access. The change is recorded at next start, existing events are kept, and removal of events is suspended while holds exist.
- **Events from before activation**: they are kept, redacted, and marked as predating integrity protection. Those that cannot be reliably tied to an organization are visible to site admins only.
- **Backup restored**: verification against an off-instance checkpoint reveals any events missing after a restore.

## Requirements *(mandatory)*

### Functional Requirements

**Event record**

- **FR-001**: Each event MUST record a unique identifier, actor, action, target, timestamp, origin, source IP where one exists, owning organization where one exists, and a context showing relevant parameters and the old and new values of changed settings, subject to redaction.
- **FR-002**: The system MUST record every privileged action in authentication, user accounts, repositories, organizations and teams, packages, Actions, and site administration, whether performed through the web, API, command line, Git access or a scheduled job.
- **FR-003**: The actor MUST identify the user, runner, deploy key or system process. When a token was used, the event MUST identify the token without containing its value. Impersonated actions MUST name both identities.
- **FR-004**: No account, role, flag or setting may exclude an actor or a privileged action from the record. Site admins MUST be able to mark an account as a service account; this MUST only label its events and allow readers to filter them, and changing the mark MUST be recorded.
- **FR-005**: In compliance mode, a privileged action MUST NOT take effect unless its event is durably recorded. Where the action cannot be refused, a failure to record MUST be recorded afterwards as a gap and alerted to site admins.
- **FR-006**: The system MUST record changes to stream destinations, retention, holds, sensitive-field additions and service-account marks, as well as exports, integrity verifications and cleanup runs.
- **FR-007**: A published inventory of recorded actions MUST exist, so reviewers can check completeness.

**Redaction**

- **FR-008**: Sensitive values MUST be replaced with `***` before an event is stored, so that pages, exports, streams and server logs of audit events never contain them.
- **FR-009**: Redaction MUST apply (a) to fields whose name matches the sensitive-field list, ignoring case and common separators, at any nesting depth, and (b) to any value recognized as a credential whichever field holds it, including credentials in URLs, authorization headers, private keys and tokens issued by this instance.
- **FR-010**: Values the system already knows to be secret, such as Actions secrets, passwords and webhook secrets, MUST never be passed to the audit log. The event MUST record only that the value changed. Webhook addresses MUST be recorded without any part that may carry a credential.
- **FR-011**: The sensitive-field list MUST have built-in entries, at least `password`, `token`, `secret` and `private_key`, that nobody can remove through the product. Site admins MUST be able to add entries for the instance and org admins for their organization; additions apply to later events.

**Access and query**

- **FR-012**: Site admins MUST be able to query all events. Org admins MUST be able to query only events of organizations they own. Everyone else MUST be denied organization and instance audit access.
- **FR-013**: The permitted scope MUST be determined on the server from the caller's current permissions. A requested scope may narrow it but never widen it; a request beyond it MUST be denied, not silently reduced.
- **FR-014**: An organization's events are those on the organization and on repositories, teams and packages it owned when the event occurred. Later transfers, renames or deletions MUST NOT change this. A transfer event belongs to both organizations.
- **FR-015**: Queries MUST support filtering by time range, actor, action, target and scope, in combination, with pagination that neither skips nor repeats events while new ones arrive. Invalid filters MUST be rejected rather than ignored.
- **FR-016**: Authorized readers MUST be able to export any query as NDJSON without a size limit that silently truncates, and MUST be able to detect an incomplete export.
- **FR-017**: Query, export and management MUST be available through `/admin/audit/…` and `/orgs/{org}/audit/…` API endpoints, and through **Admin → Audit** and **Org → Audit** pages. Access tokens MUST carry the matching admin or organization permission, with write permission for changes; tokens limited to public resources MUST be denied.
- **FR-018**: No page or API may create, edit or delete individual events.

**Streaming**

- **FR-019**: Site admins MUST be able to configure instance destinations, and org admins destinations for their own organization, of type HTTPS or syslog over TLS. Unencrypted destinations MUST be rejected and certificates MUST be verified.
- **FR-020**: Organization destinations MUST receive only that organization's events. They add to instance destinations and can neither replace nor suppress them.
- **FR-021**: Delivery MUST be batched, MUST retry with increasing delays, and MUST deliver each event at least once with a stable identifier for removing duplicates. Undelivered events MUST survive a restart and remain queued until delivered or removed by retention.
- **FR-022**: Slow or failing destinations MUST NOT delay user actions or other destinations.
- **FR-023**: Every outbound connection, including saves that connect, tests, health probes, retries and redirects, MUST obey the instance's outbound network policy, checked against the address actually connected to. Organization destinations MUST get no exemption.
- **FR-024**: Destinations MUST support authentication to the receiver. Credentials MUST be stored encrypted, be write-only after saving, and never be sent to a different host than the one they were entered for; changing the host requires re-entering them.
- **FR-025**: The system MUST probe each destination periodically and show its health, last success and backlog to those who manage it. It MUST notify them when a destination has been failing for more than 1 hour. Errors shown to org admins MUST be general categories and exclude response content and internal network details.
- **FR-026**: When a destination is changed, disabled or deleted, the event recording this MUST be sent to the previous configuration first. If that fails, the change still proceeds and the failure is recorded.

**Retention and legal hold**

- **FR-027**: Site admins MUST be able to set the retention age, default 365 days. The system MUST enforce a minimum, default 90 days, that can be changed only in server configuration. All removal paths, including the existing cleanup task, MUST honor the minimum and all holds.
- **FR-028**: Site admins MUST be able to place holds on an organization, a user, a time range, or a combination, with a reason. An event covered by any active hold MUST NOT be removed. A new hold MUST take effect immediately, including against a cleanup in progress.
- **FR-029**: Shortening retention and lifting or narrowing a hold MUST take effect only after a 7-day delay, MUST notify all site admins immediately, and MUST be cancellable by any site admin during the delay. Lengthening retention and placing holds MUST be immediate.
- **FR-030**: Org admins MUST be able to see the retention age and any holds on their organization, but not change them. Hold reasons MUST be visible to site admins only.
- **FR-031**: Deleting a user, organization or repository MUST NOT delete its events.

**Integrity**

- **FR-032**: In compliance mode, events MUST always be linked in a tamper-evident chain that cannot be turned off separately. Editing, inserting, removing or reordering events MUST be detectable.
- **FR-033**: Producing a valid chain MUST require a key that is kept outside the audit store and never exposed through the product.
- **FR-034**: The system MUST send integrity checkpoints to instance destinations at least hourly while events occur, so removal of the newest events or a complete rewrite can be detected from outside the instance.
- **FR-035**: Site admins MUST be able to verify the chain on demand, for all or part of the log, optionally against an external checkpoint. The result MUST identify the first inconsistency and distinguish authorized retention removals from tampering.

**Formats**

- **FR-036**: Query exports and HTTPS delivery MUST use NDJSON, and syslog delivery RFC 5424. All values MUST be encoded for the target format so that content cannot create extra records or fields.
- **FR-037**: The event format MUST be documented and remain compatible with the existing export: existing fields and action names keep their meaning.

**Rollout**

- **FR-038**: The feature MUST be off by default behind `[audit] COMPLIANCE`. While off, existing audit behavior MUST be unchanged, except as stated in Edge Cases for an instance where it was previously on.
- **FR-039**: Turning compliance mode on MUST turn on event recording, MUST redact existing events before protecting them, and MUST NOT remove any event because of the switch.
- **FR-040**: The system MUST report events per day, delivery success, query use, and the share of events under retention and hold to site admins.

### Key Entities

- **Audit event**: an immutable record of one action: identifier, actor (and impersonator), credential reference, action, target, owning organization at the time, timestamp, origin, source IP, redacted context, and position in the integrity chain.
- **Stream destination**: where events are sent: owner (instance or organization), type, address, credentials, enabled state, health and backlog.
- **Retention policy**: the current age, the minimum, and any pending reduction with its effective date.
- **Legal hold**: scope, reason, who placed it and when, and state (active, lift pending, lifted).
- **Sensitive-field list**: fixed built-in entries plus instance and organization additions.
- **Integrity checkpoint**: a statement of the chain's position and value at a point in time, used for outside verification.
- **Service-account mark**: a label on an account, shown on its events and usable as a filter.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of actions in the published inventory produce exactly one attributable event for every type of actor and entry point that can perform them.
- **SC-002**: None of a test set of recognizable secrets, placed in every recorded input including URLs, nested values and unlisted fields, appears in the store, pages, exports or streams.
- **SC-003**: In cross-scope testing of every audit page and endpoint, 0 events, counts or destination details are disclosed outside the caller's authorization.
- **SC-004**: A compliance user can answer "who did what to this target in this period" and hold an export in under 5 minutes, without help.
- **SC-005**: With 10 million stored events, 95% of filtered queries show their first page within 2 seconds.
- **SC-006**: 99% of events reach a healthy destination within 60 seconds of the action.
- **SC-007**: After a 24-hour destination outage including a Gitea restart, 100% of events are delivered with no manual action.
- **SC-008**: 100% of single-record edits, deletions, insertions and reorderings are detected, as is removal of the newest events when checked against an external checkpoint; an untampered log gives no false alarm.
- **SC-009**: With site-admin access only, no tested sequence of actions removes an event younger than the minimum retention, or a held event within 7 days of lifting its hold, and every attempt leaves a record.
- **SC-010**: No outbound connection reaches an address the network policy disallows in tests covering direct, redirected and re-resolved addresses.
- **SC-011**: Users notice no slowdown: privileged actions take at most 10% longer with compliance mode on.
- **SC-012**: All four pilot organizations confirm that the log meets their stated driver before the feature leaves its opt-in phase.

## Assumptions

### Deviations from the PRD

These need product confirmation. Each keeps the PRD's goal and changes a detail that would defeat it.

| PRD detail | Conflict | Decision |
|------------|----------|----------|
| 6.7: routine actions of service accounts are excluded | Breaks G1. An admin could mark an account and then act unseen | Always recorded; the mark is only a label and filter (FR-004) |
| 6.5: hash chain is optional and unkeyed | Breaks G4. An insider could leave it off, or rewrite the log and recompute it | Always on in compliance mode, keyed, with external checkpoints (FR-032 to FR-034) |
| 6.5: redaction by field name | Breaks G2, which says "regardless of which field" | Field names plus recognition of credential values; built-in names are fixed (FR-009, FR-011) |
| 6.4: retention can be set to any age and holds lifted at will | Breaks G4. A site admin could erase their own traces | Minimum age, 7-day delay and notification (FR-027, FR-029) |
| 6.3: scope parameter "selects the slice to return" | Could be read as trusting the caller, breaking G3 | Scope can only narrow the caller's permissions (FR-013) |
| 6.6: values "included as provided" | Permits forged records and exposes unredacted values | Values are redacted, then encoded for the format (FR-036) |
| 6.2: org admins set any destination address | Breaks G6. Would let them reach internal systems | Network policy applies to every connection (FR-023) |

### Open questions resolved

- **Default retention**: 365 days, which covers a yearly audit cycle, with a 90-day minimum. An existing `RETENTION_DAYS` value set explicitly is kept in compliance mode if it meets the minimum and raised to the minimum otherwise.
- **Hash chain default**: on whenever compliance mode is on.
- **Organization versus site streaming**: both receive the event; neither takes precedence.

### Other assumptions

- **Trust boundary**: the design prevents erasure by a site admin acting through the product, and detects tampering by someone with access to the store. Someone who controls the server itself, including its configuration and integrity key, cannot be prevented from altering local data; the copy and checkpoints in the external SIEM are the evidence in that case. Instances without an instance destination lack this protection, and Admin → Audit says so.
- A delay with notification was chosen over approval by two admins because many instances have a single site admin.
- Refusing privileged actions when they cannot be recorded favors completeness over availability. It applies only in compliance mode.
- Dana uses a site-admin or org-owner account. A separate read-only auditor role is out of scope for 1.29.
- Existing action names such as `repository:visibility:update` are kept. The names in the PRD are illustrative.
- Existing repository and user audit pages stay available to those who can see them today and show the same redacted events.
- Events on personal accounts and their repositories go to instance destinations only.
- Source IP comes from the instance's existing trusted-proxy handling. Org admins continue to see it for their organization's events, so operators should cover it in their privacy notice.
- When the instance sends outbound traffic through a proxy, the proxy restricts the final destination, as it does for webhooks today.
- "Privileged action" includes routine events already recorded, such as issue creation; nothing recorded today is dropped. Ordinary reads, including authenticated ones, are not recorded, except audit exports.
- Prior art: GitHub and GitLab both stream audit events to external destinations, GitHub with daily health checks and owner notification, and GitLab with separate instance and top-level group destinations and per-destination verification tokens. The streaming model here follows the same pattern.

### Out of scope

- SIEM features such as alerting, correlation and dashboards.
- Application performance monitoring.
- Auditing unauthenticated read traffic.
- Saved queries, anomaly hints and further event types beyond FR-002 (planned for 1.30).
- Vendor-specific streaming integrations; Splunk and Elastic are reached through HTTPS or syslog.

### Dependencies

- The existing audit trail, outbound network policy, permission and access-token model, scheduled tasks and admin notification channels.
- A security review, scheduled for Q1, before the feature is recommended for production use.
