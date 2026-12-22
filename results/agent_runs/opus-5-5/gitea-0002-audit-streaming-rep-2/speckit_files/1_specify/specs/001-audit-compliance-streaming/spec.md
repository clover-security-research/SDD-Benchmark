# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: `001-audit-compliance-streaming`

**Created**: 2026-11-26

**Status**: Draft

**Input**: User description: "PRD: Audit Log & Compliance Streaming (Draft v0.5). Turn Gitea's audit trail into a compliance-grade audit system: a complete, queryable record of privileged actions, streamed to an external SIEM, with retention and legal hold, redaction, tamper-evidence, and scoped access for site and org admins."

## Context

Gitea already records security-relevant events to a database-backed audit log (`[audit] RECORD_OUTPUT = database`), shows them in admin, organization, repository and user settings, exports them as JSON lines, and prunes them after `RETENTION_DAYS`. This feature builds on that log rather than replacing it. Everything below applies only when the compliance mode switch (`[audit] COMPLIANCE`, off by default) is enabled; with it off, today's behavior is unchanged.

The PRD states six goals (G1 to G6). Several of its functional details conflict with those goals. In each case this spec follows the goal and records the decision under Assumptions (A-xx):

- Leaving service-account actions out of the log conflicts with G1.
- Redacting only fields on a name list conflicts with G2.
- A caller-chosen query scope conflicts with G3.
- An optional hash chain, and purges and hold lifts done by an admin alone, conflict with G4.
- Org-chosen stream URLs and health probes conflict with G6.
- Including field values "as provided" lets someone inject fake lines into the log.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Complete, attributable, secret-free record of privileged actions (Priority: P1)

Dana (compliance) needs to answer "who did what, when, from where, and what changed" for every privileged action on the instance. Each event has to name the real actor, including when that actor is an access token, an Actions runner or task, a deploy key, a bot or service account, an admin impersonating a user, the command line, or the system itself. It also has to name the target and show the before and after values of what changed. No secret may appear anywhere in it.

**Why this priority**: Every other capability (querying, streaming, retention, integrity) only matters if the underlying record is complete and safe to share. This is the SOC 2 / ISO baseline.

**Independent Test**: With compliance mode on, perform a set of privileged actions (change a repository's visibility, add an org member, create and update an Actions secret, create an access token, change a user's admin flag, mark an account as a service account) as a human, through a token, as an impersonating admin and as a service account. Then check that each action produced one event with actor, credential, impersonator, target, time, source IP and before/after values, and that no secret value, token or key appears in the stored event or in any export.

**Acceptance Scenarios**:

1. **Given** compliance mode is on, **When** an org owner changes a repository from private to public, **Then** the event records the actor, the repository, the time, the source IP, and the old and new visibility.
2. **Given** a user updates an Actions secret through the API with an access token, **When** the event is recorded, **Then** it identifies the user and the token used, names the secret, and contains neither the old nor the new secret value in any field, including free-text fields.
3. **Given** an account is flagged as a service account, **When** it performs a privileged action, **Then** the action is recorded like any other actor's action and is marked as coming from a service account.
4. **Given** a site admin is impersonating a user, **When** the session performs a privileged action, **Then** the event names both the impersonated user and the admin.
5. **Given** a request carries a value that matches a credential format (for example a Gitea access token, a private key block or a password) in a field that is not on the sensitive-field list, **When** the event is recorded, **Then** that value is masked as `***`.

---

### User Story 2 - Scoped querying and export (Priority: P1)

Ravi (org admin) investigates an incident in his organization and must see only his organization's events. Sofia (site admin) and Dana (compliance, acting with site-admin rights) query across the whole instance. Both filter by time range, actor, action and target, page through results, and export large result sets as newline-delimited JSON for auditors.

**Why this priority**: Querying is how the record gets used. Getting scoping wrong is a confidentiality incident (G3).

**Independent Test**: Create events in two organizations and at instance level. As an owner of org A, query through the UI and the API, including requests that name org B or the instance scope, and confirm that only org A's events come back. As a site admin, confirm that all events are visible and that an export of 100,000 events completes as NDJSON.

**Acceptance Scenarios**:

1. **Given** Ravi owns org A only, **When** he queries the audit log of org A, **Then** he sees events for org A and for repositories owned by org A, and nothing else.
2. **Given** Ravi owns org A only, **When** he requests org B's audit log, or the instance scope, or passes any scope or target filter that points outside org A, **Then** the request is refused or returns no events, and the refusal is not distinguishable from "no matching events" for targets outside his scope.
3. **Given** Ravi is a regular member of org A, not an owner, **When** he requests org A's audit log, **Then** access is denied.
4. **Given** Dana filters by actor, action family, target and a time range, **When** she exports the results, **Then** she receives every matching event as one JSON object per line, in a stable order, with no duplicates or gaps between pages.
5. **Given** anyone views or exports audit events, **When** the read completes, **Then** a "view/export audit log" event recording who read which scope and filters is itself added to the log.

---

### User Story 3 - Stream events to an external SIEM (Priority: P2)

Sofia configures an instance-wide stream destination (an HTTPS collector or a TLS syslog receiver) so every audit event reaches the company SIEM shortly after it happens. Ravi configures his organization's own destination for his organization's events. Delivery survives destination outages without losing events, and both admins can see delivery health.

**Why this priority**: Streaming is the main enterprise ask (Splunk/Elastic). It is also the off-box copy that makes tampering detectable (G4).

**Independent Test**: Point an instance destination and an org destination at test receivers. Generate events, stop the receivers for an hour, restart them, and confirm that each receiver gets exactly its own slice, in order, with no gaps. Then try to set an org destination to an internal or loopback address and confirm it is rejected.

**Acceptance Scenarios**:

1. **Given** an instance HTTPS destination is configured, **When** a privileged action happens, **Then** the event is delivered to it within 60 seconds under normal conditions.
2. **Given** the destination is unreachable for up to 7 days, **When** it comes back, **Then** every event from the outage is delivered in order, and none is lost or duplicated, apart from at-least-once retries that carry the same event ID.
3. **Given** org A has its own destination, **When** events occur in org A, org B and at instance level, **Then** org A's destination receives only org A's events, and the instance destination still receives all events.
4. **Given** Ravi (org owner, not site admin) enters a destination URL that resolves to a loopback, private, link-local or otherwise disallowed address, or to a host outside the instance outbound allowlist, **When** he saves it, sends a test event, or a delivery or health probe follows a redirect or re-resolves DNS to such an address, **Then** the connection is refused. The org admin sees only a generic failure and never any response content from the target.
5. **Given** a destination URL uses plain HTTP or unencrypted syslog, **When** an admin saves it, **Then** it is rejected.
6. **Given** a destination is configured with an authentication token or client credential, **When** any admin views the destination, the configuration change appears in the audit log, or the configuration is exported, **Then** the credential is never shown back and is stored protected at rest.

---

### User Story 4 - Retention and legal hold (Priority: P2)

Sofia sets how long events are kept. When litigation or an investigation starts, she places a legal hold on an organization, a user or a time range, so matching events are not purged until the hold is lifted.

**Why this priority**: Required by design partners (Larch & Finch) and by most compliance frameworks. Purging is also the main way an insider could erase a trail, so it must be controlled.

**Independent Test**: Set a short retention in a test instance, place a hold on user X, run the cleanup job, and confirm that only events older than retention that are not covered by any hold, and have been delivered to every active destination, are removed. Confirm the purge left a verifiable record.

**Acceptance Scenarios**:

1. **Given** retention is 365 days, **When** the cleanup job runs, **Then** events older than 365 days that are not under a hold and have reached every active destination are removed, and a "purge" event records the count, the time range and the integrity checkpoint at which the purge happened.
2. **Given** a hold on user X exists, **When** the cleanup job runs, **Then** every event where X is the actor, the impersonator or the target is kept, whatever its age.
3. **Given** a site admin tries to set retention below the minimum floor fixed in the server configuration file, **When** they save, **Then** the change is rejected.
4. **Given** a site admin lowers retention or lifts a hold, **When** the change is saved, **Then** it is recorded and streamed immediately, and it does not take effect for purging until a grace period of 7 days has passed.
5. **Given** an event is still waiting to reach a configured destination, **When** it passes the retention age, **Then** it is not purged until it has been delivered or the destination has been removed. Removing a destination is itself an audited action.

---

### User Story 5 - Tamper evidence that holds even against an administrator (Priority: P2)

Mina (security reviewer) has to show auditors that no one, including a site admin or someone with direct database access, can forge, alter, reorder or delete audit events without it being detected.

**Why this priority**: This is G4 and the "proof the log wasn't altered" requirement. Without it, the log cannot be trusted against Mallory.

**Independent Test**: Generate events, then use direct database access to edit one event, delete another and insert a forged one. Run the verification tool and confirm it reports each change with its position. Also confirm that a legitimate retention purge does not cause a false alarm.

**Acceptance Scenarios**:

1. **Given** compliance mode is on, **When** events are recorded, **Then** each event is linked into an integrity chain that covers its full content and its position. This cannot be turned off while compliance mode is on.
2. **Given** a stored event was edited, deleted, inserted or reordered outside the application, **When** an admin runs verification, **Then** the tool reports the first broken position and the affected range.
3. **Given** retention has purged old events, **When** verification runs, **Then** the chain verifies from the purge checkpoint onward without reporting a false break.
4. **Given** an attacker with database access rewrites the entire chain so that it is self-consistent again, **When** verification compares it against chain checkpoints already delivered to a stream destination, **Then** the mismatch is detected.
5. **Given** any user, including a site admin, uses the UI or API, **When** they try to edit or delete individual audit events, **Then** no such capability exists.

---

### User Story 6 - Manage compliance settings with change control (Priority: P3)

Sofia manages stream destinations, retention, holds and the sensitive-field list under Admin → Audit. Ravi manages his organization's destination under the organization's Audit settings. Every configuration change is itself an audited, streamed event.

**Why this priority**: These are management screens for the capabilities above, so they deliver value only once those exist.

**Independent Test**: Change each setting from the UI and the API. Confirm each change produces an event with old and new values, with credentials masked, and that org owners cannot reach site-level settings.

**Acceptance Scenarios**:

1. **Given** Sofia adds a field name to the sensitive-field list, **When** she saves, **Then** new events redact that field and the change is audited.
2. **Given** Sofia tries to remove a built-in sensitive field (for example `password`, `token`, `secret`, `private_key`), **When** she saves, **Then** the removal is rejected. Built-in entries can't be removed. Admins can only add entries.
3. **Given** Ravi is an org owner without site-admin rights, **When** he opens site Audit settings or calls site audit management endpoints, **Then** access is denied.
4. **Given** an admin flags or unflags an account as a service account, **When** the change is saved, **Then** it is recorded as an audited action. The flag never stops that account's actions from being recorded.

---

### Edge Cases

- **Log injection**: actor names, repository names, commit messages, branch names and other user-controlled values may contain line breaks, control characters, syslog structured-data delimiters or JSON-like text. Every output format must escape them so that one event is always exactly one record and no one can forge or split a record.
- **Oversized values**: very large context values (for example long descriptions) are truncated to a bounded size, with a marker showing that truncation happened. The event is never dropped.
- **Destination outage longer than the buffer horizon** (more than 7 days, or beyond buffer capacity): events stay in the audit store, so nothing is lost. Delivery resumes from the last acknowledged position, and admins are warned by health status and a notice.
- **Destination accepts some events and rejects others**: delivery for that destination stops at the first rejected event and retries it. Later events are never skipped silently.
- **Org renamed, transferred or deleted**: events stay tied to the organization by stable identity. Old events show the name as it was when they were recorded. When an org is deleted, its events stay readable by site admins, and its org-level destination and access go away.
- **Repository transferred between orgs**: events recorded before the transfer stay in the old org's slice and are not exposed to the new owner.
- **User demoted from org owner**: they lose audit read and management access to that org right away, including pages of results they have not fetched yet.
- **Clock skew or multiple app nodes**: event order and the integrity chain must stay consistent when several Gitea processes record events at the same time.
- **Recording failure**: if a privileged action's audit event cannot be stored, the action must not complete silently unaudited. See FR-006.
- **Hold and retention overlap**: an event covered by several holds is kept while any of them is active.
- **Source IP behind a reverse proxy**: the client IP is taken only from proxies the instance trusts. Otherwise the connecting address is used.
- **Compliance mode turned off and on again**: turning it off is itself recorded as the last event before the change. The chain resumes with an explicit gap marker when the mode is turned back on.

## Requirements *(mandatory)*

### Functional Requirements

#### Event model and completeness (G1)

- **FR-001**: The system MUST record an event for every privileged action in authentication, user, organization, repository, package, Actions, and site administration areas. This covers at least every action the audit log records today, plus the audit feature's own configuration, read and export actions.
- **FR-002**: Each event MUST include:
  - action type
  - actor identity, plus actor kind (user, bot or service account, access token, OAuth2 grant, Actions task or runner, deploy key, command line, or system)
  - the credential used
  - the impersonating admin, if any
  - the target, plus the organization or user it belongs to
  - time
  - source IP
  - origin (UI, API, command line, or system)
  - a context holding the relevant before and after values and parameters
- **FR-003**: Context MUST be built from fields declared for each action type, never from raw request bodies, headers or form data.
- **FR-004**: No actor, account type or action MUST be left out of recording, including accounts flagged as service accounts, bots, admins and impersonated sessions. Service-account events MUST be identifiable so readers can filter them in or out when viewing.
- **FR-005**: Each event MUST have a unique, stable identifier that stays the same in storage, query results and every stream delivery.
- **FR-006**: If an audit event for a privileged action cannot be durably recorded, the system MUST NOT let that action complete without a record. It MUST either fail the action or record the failure in a way that still reaches the audit store and the operator log.

#### Confidentiality and redaction (G2)

- **FR-007**: Secret values MUST NOT be stored in, streamed in or exported from any audit field, including the message, context, target name and actor credential fields. This covers secret and variable values marked secret, passwords, access tokens, OAuth2 client secrets, private keys, two-factor seeds and recovery codes, webhook secrets, and destination credentials. Events about secrets record that a change happened and which secret by name, never the value.
- **FR-008**: Before storing or streaming, the system MUST replace with `***` both of the following:
  - any context value whose field name matches the sensitive-field list, case-insensitively and at any nesting depth
  - any value, in any field, that matches a known credential format, such as Gitea access tokens, OAuth2 tokens, PEM or OpenSSH private key blocks, and credentials embedded in URLs
- **FR-009**: The sensitive-field list MUST start from a built-in set that cannot be removed (at least `password`, `passwd`, `token`, `secret`, `private_key`, `api_key`, `authorization`, `credential`). Site admins can add entries. Changes apply to events recorded after the change.
- **FR-010**: Credentials for stream destinations MUST be stored protected at rest. They MUST be write-only in UI and API, so they can be replaced but never read back.

#### Scoped access (G3)

- **FR-011**: The readable scope MUST be decided on the server from the caller's identity and permissions. A scope, organization or target parameter from the client can only narrow results within that authorized scope, never widen them.
- **FR-012**: Site admins MUST be able to read all events. Organization owners MUST be able to read events scoped to their organization and to repositories the organization owned when each event was recorded. No other role can read organization audit through this feature.
- **FR-013**: Access tokens used for audit reading or management MUST carry an explicit permission scope for it: admin scope for site audit, organization scope for org audit. Tokens without it MUST be refused.
- **FR-014**: Reading and exporting the audit log MUST itself be recorded, with the reader, the scope and the filters used.

#### Querying and export

- **FR-015**: Queries MUST support filters for time range, actor, action or action family, target, and actor kind. Results MUST come back paginated in a stable order, with no duplicates or gaps across pages while new events keep arriving.
- **FR-016**: Exports MUST stream results as NDJSON with one event per line, and MUST handle at least 1,000,000 events without exhausting server memory.
- **FR-017**: The same scope, filter and redaction rules MUST apply to the web UI, the API and exports.

#### Streaming (G5, G6)

- **FR-018**: Site admins MUST be able to configure one or more instance stream destinations that receive all events. Supported types are HTTPS endpoints (NDJSON batches) and TLS syslog (RFC 5424).
- **FR-019**: Organization owners MUST be able to configure a stream destination for their organization. It receives only that organization's slice, as defined in FR-012. An org destination adds to the instance destinations and never replaces or suppresses them.
- **FR-020**: Destinations MUST require TLS with certificate verification. They MAY authenticate with a bearer token or header secret (HTTPS) or a client certificate (syslog).
- **FR-021**: Every outbound connection for streaming, test sends and health probes MUST follow the instance outbound network policy (egress mode and allowed host list):
  - The check runs on every connection, including after DNS resolution and after redirects.
  - Org-level destinations are additionally refused non-public addresses unless a site admin has explicitly allowed them.
  - Error details shown to org owners MUST NOT include response bodies or details of internal network reachability.
- **FR-022**: Delivery MUST be at-least-once and in order for each destination, with batching and retry with backoff. Each destination keeps its own delivery position, so an outage of one destination never blocks or drops events for another.
- **FR-023**: Each destination MUST expose its health: last success, last error, backlog size and lag. A periodic probe updates this status. A site admin MUST be notified when any destination has been failing for more than 1 hour.
- **FR-024**: Instance destinations MUST periodically receive the integrity chain checkpoint, so an off-instance copy exists to verify against (see FR-030).

#### Retention and legal hold (G4)

- **FR-025**: Site admins MUST be able to set a retention age. It MUST NOT go below a minimum floor set in the server configuration file. The cleanup job removes only events that meet all of the following:
  - older than the retention age
  - not covered by any active hold
  - acknowledged by every active destination
- **FR-026**: Site admins MUST be able to place legal holds on an organization, a user (as actor, impersonator or target) or a time range. Each hold has a required reason. Holds can be listed and lifted.
- **FR-027**: Changes that reduce protection, meaning a lower retention age, a lifted hold or a removed destination, MUST be recorded and streamed right away. They MUST NOT take effect for purging until a 7-day grace period has passed. Changes that increase protection take effect immediately.
- **FR-028**: Each purge MUST record an event with the number of events removed, their time range and the chain checkpoint the remaining chain continues from.

#### Integrity (G4)

- **FR-029**: In compliance mode, every event MUST be linked into a tamper-evident chain that covers the full stored content and position of the event. The chain is always on in compliance mode and cannot be disabled separately.
- **FR-030**: Site admins MUST have a verification tool, available from the command line and the admin UI, that recomputes the chain over a chosen range. It reports success, or the first broken position and the type of break (altered, missing, inserted or reordered). It also compares against checkpoints previously delivered to destinations or exported, when those are available.
- **FR-031**: The UI and API MUST NOT offer any way to edit or delete individual audit events. Removal happens only through the retention purge described above.

#### Formats

- **FR-032**: NDJSON output MUST be valid JSON with exactly one event per line. Syslog output MUST follow RFC 5424, with all user-controlled values escaped for structured-data parameters and no raw line breaks. Values are included as recorded after redaction and escaping. Output is never copied raw from the input.

#### Management and rollout

- **FR-033**: Site audit settings (destinations, retention, holds, sensitive-field list, verification) MUST be available under Admin → Audit and through the admin API, for site admins only. Org audit settings (that org's destination and the org audit view) MUST be available under the organization's Audit settings and through the org API, for org owners only.
- **FR-034**: Every configuration change in FR-033 and every service-account flag change MUST be recorded, with old and new values and credentials masked.
- **FR-035**: The whole feature MUST sit behind an instance setting that is off by default. With it off, current audit behavior is unchanged. Turning it on or off MUST be recorded.

### Key Entities

- **Audit Event**: one recorded privileged action.
  - Fields: ID, action, actor (with kind and credential), impersonator, target and owning scope (organization, user, repository or instance), time, source IP, origin, redacted context, chain link.
  - Append-only from the application's point of view.
- **Stream Destination**: where events are delivered.
  - Fields: owner (instance or one organization), type (HTTPS or TLS syslog), endpoint, write-only credential, enabled flag, delivery position, health status.
- **Retention Policy**: instance-wide retention age, the minimum floor from server configuration, and any reductions waiting out the grace period.
- **Legal Hold**: a protection rule with a scope (organization, user or time range), a reason, who placed it, when, and its state (active, lift pending, lifted).
- **Sensitive-Field List**: the built-in field names, which cannot be removed, plus field names added by admins. Used for redaction.
- **Chain Checkpoint**: a periodic summary of the integrity chain at a position. Written on purge and delivered to destinations so the chain can be verified externally.
- **Service Account Flag**: an attribute of an account. It marks automated activity for filtering when viewing events and never stops recording.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a completeness test of every privileged action type, 100% produce exactly one event with actor, action, target, time and source IP, including actions by tokens, runners, service accounts and impersonating admins.
- **SC-002**: In a confidentiality test that seeds known secret values into every input that reaches audited actions, 0 seeded values appear in stored events, exports, UI pages or stream deliveries.
- **SC-003**: In a scope test, an org owner gets 0 events from outside their organization, whatever parameters they send.
- **SC-004**: Verification detects 100% of single-event edits, deletions, insertions and reorderings made directly in storage, and reports 0 false breaks after legitimate purges.
- **SC-005**: Under normal conditions, 95% of events reach a healthy destination within 60 seconds of the action. After a destination outage of up to 7 days, 100% of events from the outage are delivered once it recovers.
- **SC-006**: 0 stream or probe connections reach addresses disallowed by the instance outbound policy in a network-policy test suite (loopback, private, link-local, metadata endpoints, DNS rebinding, redirects).
- **SC-007**: An investigator can find every action by a given actor in a given organization over a 30-day window, and export it, in under 2 minutes, on an instance with 10 million stored events.
- **SC-008**: No more than 5% added latency on audited actions at the 95th percentile compared with compliance mode off.
- **SC-009**: The security review (G1 to G6) closes with zero open findings for completeness, confidentiality, scope or integrity before the 1.29 release.

## Assumptions

- **A-01 Service accounts (PRD 6.7 vs G1)**: Excluding service-account actions from the log would create a way for an insider to act without a trace. Service-account actions are always recorded and tagged. "Focus on human activity" is met with a view filter, not by leaving events out. Gitea's existing bot account type counts as a service account.
- **A-02 Redaction by name only (PRD 6.5 vs G2)**: A name list alone misses secrets in unexpected fields. Redaction therefore combines three layers: (a) context is captured only from declared fields per action, (b) secret-bearing actions never capture values at all, and (c) masking applies both by field name and by known credential format. Built-in list entries cannot be removed.
- **A-03 "Request parameters" in context (PRD 6.1)**: Read as the parameters relevant to each action, chosen when that action is defined. Raw requests are never captured.
- **A-04 Query scope parameter (PRD 6.3 vs G3)**: The scope parameter only narrows within the authorized scope. Organization-scope access means org owners (members of the Owners team), matching how Gitea guards org settings today. It is also how GitHub and GitLab limit org- and group-level audit logs to owners.
- **A-05 Org slice**: An organization's slice covers events whose scope was the organization, or a repository the organization owned when the event happened. It does not cover the personal activity of org members elsewhere.
- **A-06 Hash chain optional (PRD 6.5 vs G4)**: The chain is mandatory in compliance mode. This also answers PRD open question 2 (on by default). A database-local chain alone can't stop a fully privileged attacker from rewriting it. Checkpoints are therefore streamed off-instance, so a rewrite can be detected against the external copy.
- **A-07 Admin-controlled purge and hold lift (PRD 6.4 vs G4)**: Site admins keep control, as the PRD requires. Protection-reducing changes are audited, streamed and delayed by 7 days, retention has a floor set in the configuration file, and undelivered events are never purged. An admin therefore can't quietly erase a recent trail. Requiring two admins to approve was considered and deferred, because small instances often have only one admin.
- **A-08 Default retention (PRD open question 1)**: With compliance mode on, the default is 365 days and the configuration floor defaults to 90 days. This is common SOC 2 / ISO practice. The existing 30-day default still applies when compliance mode is off.
- **A-09 Per-org vs site streaming precedence (PRD open question 3)**: The two are additive. Instance destinations always receive every event, and an org destination receives its org's slice as well. An org cannot opt out of instance streaming.
- **A-10 Org-set destination URLs (PRD 6.2 vs G6)**: Org-chosen URLs are treated as untrusted. They follow the same instance outbound policy as webhooks and migrations, checked on every connection. They are also denied non-public targets unless a site admin allows them, so the feature can't be used to probe internal networks.
- **A-11 "Values included as provided" (PRD 6.6)**: Read as "values are not transformed beyond redaction". Format-correct escaping is always applied to prevent forged or split records.
- **A-12 Transport**: Only TLS transports are accepted (HTTPS and syslog over TLS). Plain UDP or TCP syslog is out of scope for 1.29.
- **A-13 Action naming**: The PRD's dotted names (`secret.create`) are illustrative. The existing colon-separated hierarchical action names (for example `organization:member:remove`) and their family filters are kept, for continuity with current exports.
- **A-14 Delivery buffer horizon**: Delivery is guaranteed through outages of up to 7 days. Events are never lost beyond that, because the audit store is the source of truth and delivery resumes from the last acknowledged position.
- **A-15 Out of scope** (per PRD non-goals and 1.30 plan): SIEM features, application performance monitoring, auditing unauthenticated reads, saved queries, anomaly hints, and auditing non-privileged authenticated reads other than reads of the audit log itself.
- **A-16 Dependencies**: This feature builds on the existing audit store, action catalogue, impersonation attribution, export, cron cleanup task, instance outbound host policy, trusted reverse-proxy settings and secret encryption at rest.
