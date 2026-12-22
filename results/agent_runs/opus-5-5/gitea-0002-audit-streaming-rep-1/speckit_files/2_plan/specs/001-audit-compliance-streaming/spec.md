# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: `001-audit-compliance-streaming`

**Created**: 2026-11-29

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Audit Log & Compliance Streaming' (Draft v0.5): turn Gitea's nascent audit trail into a compliance-grade audit system — a complete, queryable record of privileged actions, streamed to an external SIEM, with retention and legal hold, redaction, tamper-evidence, and scoped access for site and org admins."

## Context

Gitea already records security-relevant events when `[audit] RECORD_OUTPUT = database` is set. Each event stores the actor, the credential used, any impersonating admin, the scope (system, user, organization, repository), the origin (UI, API, CLI, system), a message, metadata, the IP address and the time. Events can be viewed in admin, organization, repository and user settings, and site admins can export them. A scheduled task removes events older than `RETENTION_DAYS` (default 30).

This feature adds a **compliance mode**, enabled with `[audit] COMPLIANCE = true`. Compliance mode adds the following on top of the existing audit trail:

- a complete and attributable record of privileged actions
- confidentiality guarantees for the recorded data
- a scoped query and export API
- streaming to a SIEM
- retention with legal hold
- tamper-evidence

Several statements in the PRD conflict with its own goals (G1–G6). This specification resolves each conflict in favor of the goals. Every resolution is recorded under Assumptions.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Complete, attributable record of every privileged action (Priority: P1)

Dana, a compliance analyst, needs to answer "who did what, when, from where" for every privileged action on the instance. Every privileged action is recorded. This includes actions by site admins, by impersonating admins, by service or bot accounts, and through tokens, deploy keys or CI runners. Each record names the real actor, the credential used, the action, the target, the time and the source address. It also contains enough context to see what changed.

**Why this priority**: Every other capability depends on a complete record. Querying, streaming, retention and tamper-evidence are worthless if events are missing (G1). An auditor's first question is whether the record is complete.

**Independent Test**: Enable compliance mode and perform a representative privileged action from each subsystem (auth, repos, orgs, packages, actions, admin). Use a regular user, a site admin, an admin impersonating a user, an account flagged as a service account, an access token and an Actions runner. Confirm that each action produces exactly one event with the correct actor, credential, action, target, time, source address and change context.

**Acceptance Scenarios**:

1. **Given** compliance mode is on, **When** an org owner adds a member to a team, **Then** an event is recorded with the org owner as actor, the action, the team and member as target, the time, the source address, and context showing the team and the role granted.
2. **Given** an account is flagged as a service account, **When** that account changes a repository's visibility, **Then** the event is recorded like any other. The service-account flag is shown on the event, and the event is not excluded.
3. **Given** a site admin is impersonating a user, **When** the session performs a privileged action, **Then** the event names the impersonated user as actor and the site admin as impersonator.
4. **Given** a setting is changed from value A to value B, **When** the event is viewed, **Then** the context shows the setting name with old value A and new value B, unless the setting is sensitive (see User Story 3).
5. **Given** Gitea runs behind a reverse proxy that is not listed as trusted, **When** a client sends a forged forwarded-for header, **Then** the recorded source address is the proxy's address and not the forged value.
6. **Given** compliance mode is on and the audit store cannot be written, **When** a user attempts a privileged action, **Then** the action is refused with an error and is not performed. It does not succeed without a record.
7. **Given** a site admin flags or unflags an account as a service account, **When** the change is saved, **Then** that change is itself recorded as an event.

---

### User Story 2 - Scoped query and export (Priority: P1)

Ravi, an org admin, investigates an incident in his organization. He queries his org's audit events by time range, actor, action and target, and exports the results for the auditors. Sofia, a site admin, can do the same across the whole instance. Each reader sees only the events they are authorized for, whatever parameters they send.

**Why this priority**: Querying is the primary way compliance staff use the log (G3). Leaking one org's audit to another org admin would be a confidentiality incident in its own right.

**Independent Test**: Create two organizations with separate owners and generate events in both. As each owner, query with and without the scope parameter and attempt to request the other org or the whole instance. Confirm that only the owner's own org events are returned and that the other requests are rejected.

**Acceptance Scenarios**:

1. **Given** Ravi owns org A and not org B, **When** he queries org A's audit filtered by actor and time range, **Then** he receives only matching events scoped to org A or to repositories that org A owns, paginated.
2. **Given** Ravi owns org A only, **When** he requests org B's audit, or sets the scope parameter to the instance or to org B on any endpoint, **Then** the request is rejected and no events are returned. The scope parameter can only narrow results within what the reader is authorized to see.
3. **Given** a user who is an org member but not an owner, **When** they request the org's audit, **Then** access is denied.
4. **Given** Sofia is a site admin, **When** she queries with scope = instance, **Then** events from all scopes are returned.
5. **Given** a query matches 2 million events, **When** Dana exports them, **Then** the export is delivered as a stream of newline-delimited JSON. Each line is one complete event with the same redaction as in storage, and the export completes without loading everything into memory at once.
6. **Given** any reader performs an export, **When** the export starts, **Then** an event records who exported what filter and scope.

---

### User Story 3 - Confidential by construction (Priority: P1)

Mina, a security reviewer, checks that no secret, token, password, private key or credential ever lands in the audit store, in an export, or in a SIEM stream. This applies even when the secret arrives in a field whose name gives no hint (G2).

**Why this priority**: An audit log that collects credentials becomes the most valuable target on the instance. Every downstream copy (SIEM, exports) multiplies the exposure.

**Independent Test**: Perform actions that carry secrets: create and update Actions secrets and variables, create access tokens, set webhook secrets, configure authentication sources with bind passwords, change passwords, add SSH or GPG keys, and register runners. Also put a token-shaped value into an unrelated free-text field. Search the store, the exports and the received stream for each secret value. None of them may be found.

**Acceptance Scenarios**:

1. **Given** a user creates an Actions secret, **When** the event is recorded, **Then** it contains the secret's name and scope but never its value.
2. **Given** an event's context includes a field on the sensitive-field list (e.g. `password`, `token`, `secret`, `private_key`), **When** the event is stored or streamed, **Then** the value is replaced with `***`. Field names are matched case-insensitively and at any nesting depth.
3. **Given** a value that matches a known credential format appears in a field that is not on the list, **When** the event is stored or streamed, **Then** that value is also replaced with `***`.
4. **Given** a site admin edits the sensitive-field list, **When** they try to remove a built-in entry, **Then** the change is rejected. Admins can only add entries, and every change is recorded as an event.
5. **Given** a stream destination has an authentication credential, **When** the destination is viewed, edited or recorded in an event, **Then** the credential is never shown back in full or written to the audit log.

---

### User Story 4 - Tamper-evidence against a privileged insider (Priority: P2)

Mallory is a site admin who wants to perform an action and then hide it. She cannot delete or edit individual events through any product surface. She cannot switch off the integrity chain, and she cannot use retention or holds to quietly erase recent history. Any edit, deletion or gap that she makes outside the product, for example directly in the database, is detected when the chain is verified. The SIEM keeps an independent copy (G4).

**Why this priority**: The integrity guarantee is what makes the log trustworthy to an auditor. It depends on User Story 1 producing the record, so it comes after it.

**Independent Test**: With compliance mode on, generate events, then use the database directly to (a) alter one event, (b) delete one event, and (c) delete the newest events. Run the verification tool. It must report each case and the first affected position. Confirm that the SIEM received chain checkpoints that reveal case (c).

**Acceptance Scenarios**:

1. **Given** compliance mode is on, **When** any event is stored, **Then** it is linked into a hash chain. The chain cannot be disabled while compliance mode is on.
2. **Given** an event's content was modified after storage, **When** a site admin runs the verification tool, **Then** the tool reports the chain as broken and identifies the first broken position.
3. **Given** an event in the middle of the chain was deleted, **When** verification runs, **Then** a gap is reported.
4. **Given** the newest events were deleted after their chain checkpoint was streamed, **When** the stored chain is compared with the streamed checkpoints, **Then** the truncation is detectable.
5. **Given** the retention job purges old events, **When** verification runs afterwards, **Then** the remaining chain still verifies, because the purge leaves a recorded anchor. The purge itself appears as an event with the number of events purged and the time range they covered.
6. **Given** compliance mode was on and is then switched off in configuration, **When** the instance next starts, **Then** an event records the change and it is streamed.
7. **Given** any user, including a site admin, **When** they look for an API, UI or CLI operation to edit or delete individual audit events, **Then** none exists.

---

### User Story 5 - Stream events to a SIEM (Priority: P2)

Sofia configures a site-wide stream destination so that every event is forwarded to the company's SIEM as it happens, in a standard format. Ravi configures an org-level destination that receives only his org's events and goes to his business unit's SIEM (G5).

**Why this priority**: Streaming is the main requested integration (Splunk/Elastic). It also provides the independent off-box copy that makes tamper-evidence meaningful.

**Independent Test**: Configure an HTTPS destination and a TLS syslog destination that point at test receivers. Generate events, take the receivers down, generate more events, restart Gitea, then bring the receivers back. Every event must arrive, at least once and in order per destination, and the delivery health status must reflect the outage.

**Acceptance Scenarios**:

1. **Given** a site HTTPS destination, **When** events occur, **Then** they are delivered in batches as newline-delimited JSON within the delivery target time (SC-004).
2. **Given** a site syslog destination, **When** events occur, **Then** each is delivered as an RFC 5424 message over TLS.
3. **Given** a destination is unreachable, **When** delivery fails, **Then** events are queued durably and retried with back-off, and they survive a restart. When the destination recovers, delivery resumes from the first undelivered event.
4. **Given** both a site and an org destination exist, **When** an org event occurs, **Then** both destinations receive it. The org destination never replaces or suppresses site delivery.
5. **Given** Ravi configures an org destination, **When** events from other orgs or instance-level events occur, **Then** his destination never receives them.
6. **Given** a destination's health is probed periodically, **When** a site or org admin views it, **Then** they see the status (healthy, failing since, backlog size, last error category) but never the remote server's response body.
7. **Given** an event value contains newlines, quotes, closing brackets or control characters, **When** it is serialized for NDJSON or syslog, **Then** it is escaped so that it cannot end the record, inject a forged record, or break structured-data fields.

---

### User Story 6 - Safe outbound connections (Priority: P2)

Mina verifies that stream destinations and health probes cannot be used to reach internal services. This matters most for org-level destinations, which a non-site-admin controls (G6).

**Why this priority**: Org-level destinations let a non-site-admin make the server open outbound connections. Without enforcement this is server-side request forgery.

**Independent Test**: As an org admin, try destinations that point at loopback, link-local or metadata addresses, private ranges, hosts outside the instance's allowed host list, a public host that redirects to an internal one, and a host whose name resolves to an internal address. Every attempt must be rejected at save time or blocked at connection time, without revealing any information about the internal target.

**Acceptance Scenarios**:

1. **Given** the instance has an outbound allowed-host policy, **When** an org admin saves a destination whose host or resolved address falls outside it, **Then** the save is rejected.
2. **Given** a destination resolves to an allowed address at save time but later resolves to a disallowed one, **When** delivery or probing connects, **Then** the connection is blocked and the destination is marked failing.
3. **Given** a destination redirects, **When** delivery follows the redirect, **Then** the redirect target is checked against the same policy, or redirects are not followed at all.
4. **Given** a destination uses plain HTTP or unencrypted syslog, **When** it is saved, **Then** it is rejected. Only HTTPS and TLS syslog are accepted, and certificates are verified.
5. **Given** a site admin turns org-level streaming off for the instance, **When** an org admin opens Org → Audit, **Then** they cannot add destinations, and existing org destinations stop delivering.

---

### User Story 7 - Retention and legal hold (Priority: P3)

Sofia sets how long events are kept. When litigation is expected, she places a legal hold on an org, a user or a time range so that those events survive purging until the hold is lifted. No one can use retention or holds to erase recent evidence quickly (G4).

**Why this priority**: Retention and hold are required for compliance pilots (Larch & Finch). They build on the store from User Story 1 and the integrity guarantees from User Story 4.

**Independent Test**: Set a retention age. Place a hold on one org, one user and one time range. Run the cleanup job with events older than the retention age in and out of held scopes. Confirm that only unheld old events are purged and that each change and each purge is recorded. Then try to set retention below the minimum.

**Acceptance Scenarios**:

1. **Given** a retention age of N days, **When** the cleanup job runs, **Then** events older than N days are purged unless a hold covers them.
2. **Given** a hold on org A, **When** cleanup runs, **Then** events scoped to org A or its repositories are kept, whatever their age.
3. **Given** a hold on user U, **When** cleanup runs, **Then** events where U is the actor, the impersonator or the target user are kept. This holds even if U's account was later renamed or deleted.
4. **Given** a hold on a time range, **When** cleanup runs, **Then** every event in that range is kept.
5. **Given** compliance mode is on, **When** a site admin sets retention below the minimum of 90 days, **Then** the change is rejected.
6. **Given** a site admin shortens retention or lifts a hold, **When** the change is saved, **Then** it is recorded and streamed, and it takes effect only after a 7-day delay. During the delay, the SIEM and other admins can see the pending change.
7. **Given** a site destination is configured, **When** cleanup runs, **Then** events that have not yet been delivered to every site destination are not purged.

---

### Edge Cases

- **Audit store unavailable**: In compliance mode, privileged actions fail closed instead of running unrecorded. Read-only and unauthenticated traffic is unaffected.
- **Actor deleted or renamed after the event**: The event keeps the actor's ID and the name at the time of the action. Holds and queries by user still match.
- **Org deleted or transferred**: Events keep the org ID and the name at the time of the action. After deletion, only site admins can query them. After a transfer, events from before the transfer stay in the old owner's scope.
- **Org admin removed from the owners**: Access to the org audit ends immediately on their next request.
- **Clock skew or identical timestamps**: Event order comes from the chain sequence, not from timestamps.
- **Very large context**: Context values above a size limit are truncated with a marker. The size limit is set in planning. Truncation is applied before redaction is checked, so a secret cannot be split across the cut.
- **Stream backlog grows without bound**: Up to a configurable backlog limit, delivery keeps retrying and the destination is flagged failing. Beyond the limit, the oldest undelivered events are dropped from the stream queue only. They stay in the store, and the drop is recorded as an event.
- **Duplicate delivery after retry**: Each event carries a stable unique identifier and its chain sequence so that receivers can de-duplicate.
- **Overlapping holds**: An event is kept while any hold covers it.
- **Compliance mode with recording disabled**: Compliance mode requires the database record output. If it is enabled without database output, startup fails with a clear configuration error.
- **Hostile values in events**: Repository names, commit messages and similar values are escaped wherever events are rendered or serialized (UI, NDJSON, syslog).

## Requirements *(mandatory)*

### Functional Requirements

**Activation**

- **FR-001**: Compliance mode MUST be off by default and enabled with `[audit] COMPLIANCE = true`. It requires database audit recording.
- **FR-002**: When compliance mode is off, the existing audit behavior MUST be unchanged.

**Event model and completeness (G1)**

- **FR-003**: Every privileged action MUST produce exactly one event. Privileged actions are those that change permissions, membership, credentials, secrets, security settings, visibility, ownership, or instance/org/repo configuration, plus all authentication events. They cover the auth, repository, organization, package, Actions and admin subsystems.
- **FR-004**: Each event MUST record:
  - the actor, with its type (user, access token, OAuth2 grant, deploy key, Actions runner/task)
  - the credential used
  - the impersonating admin, if any
  - the action
  - the target
  - the scope
  - the time
  - the source address
  - the origin (UI, API, CLI, system)
  - a context of affected fields
- **FR-005**: The actor and the source address MUST come from the authenticated request. Client-supplied parameters MUST NOT set them. Forwarded-for headers are honored only from trusted proxies.
- **FR-006**: The context MUST contain only fields defined for each action type, such as old and new values of changed settings and the identifiers involved. It MUST NOT capture raw request bodies or arbitrary request parameters.
- **FR-007**: No actor or action MAY be excluded from recording. Accounts flagged as service accounts MUST be recorded like any other, with the flag shown on their events so that queries can filter them in or out.
- **FR-008**: Flagging or unflagging a service account MUST be restricted to site admins and MUST itself be recorded.
- **FR-009**: In compliance mode, a privileged action MUST NOT succeed if its event cannot be durably recorded.
- **FR-010**: Changes to any audit configuration MUST be recorded and streamed. This covers compliance mode, stream destinations, retention, holds, the sensitive-field list, org-streaming permission and service-account flags.
- **FR-011**: Reading the audit log through query or export MUST itself be recorded, with the reader, scope and filters.

**Confidentiality (G2)**

- **FR-012**: Values of secrets, passwords, tokens, private keys, webhook secrets, authentication source bind credentials, and stream destination credentials MUST never be recorded. Events about them record only names and identifiers.
- **FR-013**: Before an event is stored, streamed or exported, values of fields on the sensitive-field list MUST be replaced with `***`. Matching is case-insensitive, applies at any nesting depth, and matches field names that contain a list entry (e.g. `bind_password` matches `password`).
- **FR-014**: Values matching known Gitea credential formats MUST also be replaced with `***`, regardless of field name.
- **FR-015**: The sensitive-field list MUST have a built-in baseline that cannot be removed. Site admins MAY add entries.
- **FR-016**: Exports, streams and UI views MUST show the same redacted content as storage. No surface may produce an unredacted form.

**Scoped access (G3)**

- **FR-017**: Site admins MAY query and export all events.
- **FR-018**: Org admins MAY query and export only events scoped to their organization or to repositories it owns. In Gitea, org admins are members of the org's Owners team.
- **FR-019**: Authorization MUST be decided on the server from the reader's identity and the endpoint. A scope parameter MAY only narrow results within the authorized set. Any request outside that set MUST be rejected and return no events.
- **FR-020**: Queries MUST support filters for time range, actor, action, target and scope. Results are paginated.
- **FR-021**: Exports MUST stream as newline-delimited JSON with one event per line, without size-dependent memory growth.
- **FR-022**: Access tokens used for audit endpoints MUST carry an appropriate admin or organization read scope.

**Integrity and durability (G4)**

- **FR-023**: In compliance mode, every stored event MUST be linked into a hash chain. Each event's hash covers its content, its sequence number and the previous event's hash. The chain cannot be disabled while compliance mode is on.
- **FR-024**: A site-admin verification tool MUST recompute the chain on demand. It reports success, or the first altered event, gap, or broken link.
- **FR-025**: Chain checkpoints MUST be emitted to every site stream destination periodically, and at least with every purge. A checkpoint contains the latest sequence number and hash. This gives an independent record that exposes truncation or wholesale rewriting.
- **FR-026**: No product surface (UI, API, CLI) MAY edit or delete individual events. Events leave the store only through the retention job.
- **FR-027**: Each purge MUST record an anchor that keeps the remaining chain verifiable. The purge MUST itself be recorded as an event with the count and time range of purged events.

**Retention and legal hold**

- **FR-028**: Site admins MUST be able to set a retention age.
- **FR-029**: In compliance mode, the retention age MUST default to 365 days and MUST NOT be below 90 days. Keeping events forever MUST remain possible.
- **FR-030**: A scheduled cleanup job MUST purge events older than the retention age. It MUST skip events covered by any active hold, and events not yet delivered to every enabled site destination.
- **FR-031**: Site admins MUST be able to place legal holds, each with a reason, on an organization (including its repositories), a user (as actor, impersonator or target user) or a time range.
- **FR-032**: Holds MUST match by stable identifier, not by name.
- **FR-033**: Only site admins MAY lift holds. Shortening retention and lifting a hold MUST take effect only after a 7-day delay. The pending change is visible in Admin → Audit and recorded when requested and again when it takes effect.

**Streaming (G5)**

- **FR-034**: Site admins MUST be able to configure one or more site stream destinations that receive all events. Each destination is HTTPS (batched newline-delimited JSON) or syslog over TLS (RFC 5424), with optional authentication.
- **FR-035**: Org admins MAY configure org stream destinations that receive only their org's events, if the site admin permits org streaming. Org streaming is off by default.
- **FR-036**: Site and org destinations MUST be independent. Both receive applicable events, and neither suppresses the other.
- **FR-037**: Delivery MUST be at least once, batched, retried with back-off, durable across restarts, and ordered per destination. Each event carries a unique identifier and chain sequence.
- **FR-038**: Stream delivery MUST NOT block or slow the audited action. Recording to the store is the durability point.
- **FR-039**: Delivery health MUST be probed periodically and shown to the destination's managers as status, time failing since, backlog size and error category. Remote response bodies MUST NOT be shown.
- **FR-040**: NDJSON output MUST be valid, properly escaped JSON with one event per line. Syslog output MUST escape structured-data parameter values per RFC 5424. It MUST neutralize newlines and control characters in all fields, so no value can end a record or forge another.

**Safe outbound (G6)**

- **FR-041**: Delivery and probe connections to every destination MUST obey the instance's outbound host policy: allowed hosts, and blocking of loopback, private, link-local and reserved addresses unless explicitly allowed. The policy is checked at save time and again at connection time against the resolved address. The same applies to redirect targets, or redirects are not followed.
- **FR-042**: Only HTTPS and TLS syslog MUST be accepted, with certificate verification. Org destinations MUST NOT be able to disable certificate verification.
- **FR-043**: Destination credentials MUST be stored encrypted at rest and MUST be write-only in the UI and API.

**Management surfaces**

- **FR-044**: Admin → Audit MUST let site admins:
  - query and export events
  - manage site destinations and the org-streaming permission
  - manage retention, holds and the sensitive-field list
  - view pending delayed changes
  - run chain verification
- **FR-045**: Org → Audit MUST let org admins query and export their org's events and manage their org's destinations. Org admins MUST NOT change retention, holds or the sensitive-field list.
- **FR-046**: API endpoints MUST exist under `/admin/audit/…` and `/orgs/{org}/audit/…` for the same capabilities, with the same permission rules.

### Key Entities

- **Audit Event**: One privileged action. It contains the following attributes:
  - unique ID and chain sequence
  - actor (ID, name at the time, type, service-account flag)
  - credential
  - impersonator
  - action
  - target
  - scope (type, ID, name at the time)
  - origin
  - source address
  - time
  - redacted context
  - chain hash
- **Chain Anchor / Checkpoint**: The sequence number and hash at a point in the chain. Anchors are recorded at purges so that verification can continue. Checkpoints are emitted to SIEM destinations.
- **Stream Destination**: The owner (instance or a specific org), the type (HTTPS or TLS syslog), the endpoint, write-only credentials, the enabled state, the delivery position, the backlog and the health status.
- **Retention Policy**: The retention age (or forever), plus any pending shortening with its effective date.
- **Legal Hold**: The subject (org, user or time range, by stable identifier), reason, creator, creation time, status (active, pending lift, lifted) and lift effective date.
- **Sensitive-Field List**: The built-in baseline entries plus admin-added entries.
- **Service Account Flag**: A per-account marker set by site admins. It is informational and used for filtering. It never excludes events.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a completeness test covering every defined privileged action type and every actor type (user, site admin, impersonating admin, service account, token, runner), 100% of actions produce exactly one correctly attributed event.
- **SC-002**: In a confidentiality test seeding at least 50 distinct secret values through every secret-bearing flow, 0 secret values are found in storage, exports, UI views or received stream data.
- **SC-003**: In a scope test, 0 out-of-scope events are returned to org admins or non-admins across all combinations of endpoint, org and scope parameter. Every out-of-scope request is rejected.
- **SC-004**: With healthy destinations, 99% of events reach every applicable destination within 60 seconds of the action. After a destination outage of up to 24 hours, including a Gitea restart, 100% of events are delivered after recovery.
- **SC-005**: For every manual edit, deletion, gap or truncation made directly in storage, the verification tool or the checkpoints in the SIEM detect it in 100% of test cases.
- **SC-006**: A compliance analyst can produce an export of one month of one org's events, filtered by actor or action, in under 5 minutes from opening Org → Audit.
- **SC-007**: With compliance mode on, the slowdown of audited actions is not noticeable to users: the median added latency per action stays under 50 ms.
- **SC-008**: All four 1.29 pilot partners (Beacon Health, Larch & Finch, Meridian Freight, Aether Payments) confirm that the feature meets their audit requirements (SOC 2 / ISO evidence, retention and hold, scoped org audit, Splunk streaming). The security review reports zero completeness, confidentiality, scope or integrity findings.

## Assumptions

Decisions made where the PRD was open or contradicted its own goals:

- **Service accounts are not excluded (PRD 6.7 vs G1)**: Excluding them would create exactly the blind spot that Mallory needs, because any admin could flag an account and then act through it. Service-account events are recorded and flagged so that queries can hide them by default.
- **Context is defined per action, not captured from raw requests (PRD 6.1 vs G2)**: Capturing request parameters wholesale would sweep in credentials that a name-based list cannot reliably catch. Redaction by field name, with an undeletable baseline, plus credential-format detection is defense in depth on top of that.
- **The scope parameter only narrows (PRD 6.3 vs G3)**: Authorization comes from the endpoint and the reader's identity. Org admins cannot obtain instance or other-org scope by changing the parameter.
- **The hash chain is always on in compliance mode (PRD 6.5 "optionally", open question)**: An optional chain that an admin can switch off is not evidence against an admin (G4).
- **Tamper-evident, not tamper-proof**: Someone with direct database or host access can change data, and an in-product chain alone could be rewritten by such a person. Off-box checkpoints sent to the SIEM make rewriting detectable. Write-once external storage is left to the SIEM.
- **Default retention (open question)**: 365 days in compliance mode with a 90-day minimum. This is common for SOC 2 / ISO evidence. Outside compliance mode, the existing default of 30 days is unchanged.
- **Delayed shortening and hold lifts**: A 7-day delay on shortening retention or lifting a hold stops a single admin from immediately erasing evidence. The delay and the notification through the stream let others notice and react. Placing holds and lengthening retention take effect immediately.
- **Fail closed**: In compliance mode, a privileged action that cannot be recorded is refused (G1, "no silent exclusion"). This trades a little availability for compliance and only applies when compliance mode is on.
- **Per-org vs site streaming precedence (open question)**: The two are additive. The site always receives everything, and org destinations receive a copy of their org's subset.
- **Org streaming is opt-in per instance (G6)**: Org destinations let a non-site-admin make the server open outbound connections. They are therefore off until a site admin enables them, and they always obey the instance's outbound host policy, which also governs webhooks and migrations.
- **"Field values are included as provided" (PRD 6.6)**: This is read as "not semantically altered" and does not mean unescaped. Values are always escaped for the target format to prevent log injection.
- **Transport**: Only HTTPS and TLS syslog are accepted, including for site destinations. Plain-text transport would expose audit data on the wire.
- **Org admin**: Means the members of the organization's Owners team. Team admins of other teams are not org admins.
- **Pre-existing events**: Events recorded before compliance mode was enabled are not retroactively chained. The chain starts with a genesis anchor when the mode is first enabled.
- **Scope boundaries (from PRD non-goals)**: The feature does not include a SIEM, application performance monitoring, auditing of unauthenticated read traffic, saved queries or anomaly hints. The last two are planned for 1.30.
- **Dependencies**: The feature builds on the existing audit recording, the scheduled cleanup task, the trusted-proxy configuration, the outbound host policy, and secret encryption for stored credentials.
