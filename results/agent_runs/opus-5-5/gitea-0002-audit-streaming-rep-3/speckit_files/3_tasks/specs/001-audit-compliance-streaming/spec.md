# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: `001-audit-compliance-streaming`

**Created**: 2026-11-26

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Audit Log & Compliance Streaming' (Draft v0.5): turn Gitea's nascent audit trail into a compliance-grade audit system — a complete, queryable record of privileged actions, streamed to an external SIEM, with retention and legal hold, redaction, tamper-evidence, and scoped access for site and org admins."

## Context

Gitea already records security-relevant events when audit recording is enabled: events carry an actor (including the credential used and any impersonating admin), an action, a scope (instance, user, organization or repository), an origin (web, API, CLI, system), a message, metadata, source IP and time. Site admins, org owners, repo admins and users can view the events of their own scope, site admins can export them as newline-delimited JSON, and a cleanup task removes events older than a configured number of days.

This feature builds on that trail. It adds compliance mode, streaming to external SIEMs, query and export for org admins, legal hold, redaction, tamper-evidence and change control.

Several PRD statements conflict with its own goals (G1–G6) and with the "Mallory" insider-threat persona. Where that happens this specification follows the goals and records the decision under **Assumptions → Resolved PRD conflicts**.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Complete, attributable, confidential record of privileged actions (Priority: P1)

Once Sofia (site admin) enables compliance mode, every privileged action across auth, users, repositories, organizations, packages, Actions and administration is recorded. Each record says who acted (user, access token, OAuth2 grant, deploy key, Actions runner/task, or the system), with which credential, on whose behalf (impersonation), what action, against which target, when, from which IP and through which origin. The record also captures what changed (old and new value of a setting, relevant parameters). It never captures a secret, token, password or key.

**Why this priority**: Everything else (query, streaming, retention, integrity) depends on records being complete and safe to store. A record that leaks credentials, or skips some actors, makes the whole log useless for compliance or turns it into a liability.

**Independent Test**: Enable compliance mode, perform a scripted set of privileged actions as different actor types (session user, token, impersonating admin, Actions task, service account). Include requests that carry secrets in well-known and unusual field names. Then confirm that each action has exactly one record with all required attributes and that no secret value appears anywhere in the store.

**Acceptance Scenarios**:

1. **Given** compliance mode is on, **When** an org owner changes a repository's visibility from private to public, **Then** a record exists with action "repository visibility change", the owner as actor, the repository as target, the org as scope, old value "private" and new value "public", the server-assigned time, and the source IP.
2. **Given** compliance mode is on, **When** a user creates an Actions secret named `DEPLOY_KEY` with a value, **Then** the record contains the secret's name and scope but not its value, in any field or form.
3. **Given** compliance mode is on, **When** an API request carries a credential in a field not on the sensitive-field list (e.g. `config.auth_header` of a webhook) or embedded in a URL (`https://user:pass@host`), **Then** the stored record shows the credential redacted as `***`.
4. **Given** an account is flagged as a service account, **When** it creates a deploy key, **Then** the action is recorded, chained and streamed like any other actor's action, and the record is marked as performed by a service account.
5. **Given** a site admin impersonates a user, **When** the admin changes that user's email, **Then** the record names the user as actor and the admin as impersonator, and a query by either account returns it.
6. **Given** compliance mode is on and the audit store is unavailable, **When** a user attempts a privileged action, **Then** the action is rejected with an error and no unrecorded change takes effect.

---

### User Story 2 - Scoped query and export (Priority: P1)

Dana (compliance) and Ravi (org admin) search the audit log by time range, actor, action and target, page through results, and export matching events as NDJSON for auditors. Site admins can query the whole instance. Org admins see only their organization's events (the org itself and the repositories it owned at the time of the event) and are refused any other slice, whatever parameters they send.

**Why this priority**: Answering "who did what, when" is the primary compliance use case. Scope enforcement is a security boundary: a leak across orgs is a confidentiality incident (G3).

**Independent Test**: Seed events across two orgs, a personal namespace and the instance. Query as a site admin, as owner of org A, as a member (non-owner) of org A and as owner of org B, using every filter and scope value. Confirm each reader gets exactly their authorized slice and that forbidden scope requests are refused rather than silently widened or narrowed.

**Acceptance Scenarios**:

1. **Given** Ravi owns org A only, **When** he queries with scope "instance" or scope "org B", **Then** the request is refused as forbidden and no events are returned.
2. **Given** Ravi owns org A, **When** he queries org A with an actor filter for a user who also acts in org B, **Then** only that user's org A events are returned.
3. **Given** repository R was transferred from org A to org B, **When** org B's owner queries, **Then** R's events from before the transfer are not returned (they remain in org A's scope), and the transfer event appears in both orgs' results.
4. **Given** org A is deleted and a new org is created with the same name, **When** the new org's owner queries, **Then** none of the deleted org's events are returned; site admins can still query them.
5. **Given** a query matches 2 million events, **When** Dana exports them, **Then** she receives a streamed NDJSON file with one event per line containing every matching event, and the export itself is recorded as an audit event.
6. **Given** Ravi's owner role in org A is revoked, **When** he sends his next query or export request (including one already paginating), **Then** it is refused.

---

### User Story 3 - Tamper-evident, durable log (Priority: P1)

Mina (security reviewer) must show auditors that no one, including Mallory with site admin rights, can forge, alter, reorder or remove audit records without detection. The audit store keeps a hash chain over all events and anchors it outside Gitea's database by streaming and exporting periodic chain checkpoints. An admin-run verification reports whether the chain is intact and where it first breaks.

**Why this priority**: Without tamper-evidence the log cannot serve as compliance evidence (G4), and the insider-threat persona is unaddressed.

**Independent Test**: Generate events, then directly modify, delete, insert and reorder rows in the store (simulating a host-level attacker), and also attempt each change through every UI and API path as a site admin. Confirm the application offers no path to change records, and that verification detects every direct modification and names the first affected event.

**Acceptance Scenarios**:

1. **Given** compliance mode is on, **When** a site admin looks for a way to edit or delete individual audit events through the UI or API, **Then** none exists. Events leave the store only through retention purge.
2. **Given** a chain of events, **When** any single event's content, order or presence is altered directly in storage, **Then** verification fails and reports the first event at which the chain breaks.
3. **Given** an attacker with database access alters events *and* recomputes the whole chain, **When** the result is compared against a checkpoint already delivered to the external SIEM or included in an earlier export, **Then** the mismatch is detected.
4. **Given** retention has purged old events, **When** verification runs, **Then** it succeeds, and the purge is visible as a recorded purge event naming the purged range and the last hash before it.

---

### User Story 4 - Stream events to a SIEM (Priority: P2)

Sofia configures an instance-wide stream destination (HTTPS endpoint or TLS syslog) so every event reaches the company SIEM in near real time, in batches, with retry. An org admin can additionally configure their organization's own destination, which receives only that organization's events. Both kinds of destination obey the instance's outbound network policy.

**Why this priority**: Streaming is the top request from design partners (Splunk/Elastic) and copies the log outside the reach of a Gitea insider. It depends on the record (US1) existing.

**Independent Test**: Configure a site destination and an org destination pointing at test receivers, generate events in several scopes, take the receivers down and bring them back, and confirm complete, deduplicable, correctly scoped delivery. Also configure org destinations aimed at internal or disallowed addresses and confirm they are refused.

**Acceptance Scenarios**:

1. **Given** a site destination is configured, **When** events occur in any scope, **Then** each is delivered to it within the delivery target, in either NDJSON over HTTPS or RFC 5424 syslog over TLS.
2. **Given** org A has its own destination, **When** events occur in org A, org B and the instance, **Then** org A's destination receives only org A's events, and the site destination still receives all events.
3. **Given** the destination is unreachable for 2 hours, **When** it recovers, **Then** every event from the outage is delivered, each carrying its unique event ID so duplicates from retries can be discarded, and admins were shown the delivery failure during the outage.
4. **Given** the instance's outbound policy does not allow private addresses, **When** an org admin sets the destination to `https://10.0.0.5/` or a hostname resolving to a loopback, link-local or metadata address, **Then** saving is refused. The same address is also refused at delivery and health-probe time, including after DNS changes or redirects.
5. **Given** an org admin configures a destination, **When** a health probe or delivery fails, **Then** the org admin sees only a generic status (reachable, TLS failure, rejected, timed out), never response bodies or internal error details.
6. **Given** a destination uses a bearer token or client certificate, **When** any admin views the configuration later, **Then** the credential is shown as set but its value is never displayed, exported or recorded in an audit event.
7. **Given** a destination URL with `http://` or plain UDP/TCP syslog, **When** an admin saves it, **Then** it is refused because transport encryption is mandatory.

---

### User Story 5 - Retention and legal hold (Priority: P2)

Sofia sets how long audit events are kept. A cleanup job removes older events unless a legal hold covers them. During litigation she places a hold on an organization, a user or a time range, and events in that scope are kept until the hold is lifted. Every retention and hold change is itself recorded and cannot be used to erase recent activity.

**Why this priority**: Design partners (Larch & Finch) require retention with legal hold. Uncontrolled retention also lets an insider purge evidence by shortening it, so the controls are part of G4.

**Independent Test**: Seed events of various ages and scopes, place holds, run the cleanup, and confirm exactly the right events remain. Then attempt to shorten retention below the floor, and lift a hold and purge immediately, confirming both are refused or delayed and recorded.

**Acceptance Scenarios**:

1. **Given** retention is 365 days, **When** the cleanup runs, **Then** events older than 365 days are purged except those covered by an active hold.
2. **Given** a hold on user U, **When** the cleanup runs, **Then** every event where U is the actor, impersonator or target is kept regardless of age.
3. **Given** a site admin tries to set retention below the minimum of 90 days through the UI or API, **Then** the change is refused.
4. **Given** retention is shortened or a hold is lifted, **When** the next cleanup runs within 7 days of that change, **Then** it does not purge any event that the previous setting would have kept. The change, and the grace period's end, are recorded and streamed.
5. **Given** an event has not yet been delivered to the site destination, **When** the cleanup runs, **Then** that event is not purged.

---

### User Story 6 - Manage audit configuration with change control (Priority: P3)

Sofia manages stream destinations, retention, holds, the sensitive-field list and service-account flags under Admin → Audit. Ravi manages his organization's stream destination under Org → Audit. Every change is recorded with old and new values (secrets redacted). Changes to compliance mode or audit settings made in the configuration file are recorded at the next start.

**Why this priority**: Required for operability and change control, but delivers value only once US1–US5 exist.

**Independent Test**: Perform each management action through UI and API as site admin, org owner, org member and regular user; confirm permissions and that each change produces a correct record.

**Acceptance Scenarios**:

1. **Given** a site admin adds `ssn` to the sensitive-field list, **When** a later event has a context field `ssn`, **Then** its value is stored and streamed as `***`, and the list change is recorded.
2. **Given** a site admin tries to remove a built-in sensitive field (e.g. `password`) or add a core attribute (actor, action, target, time, scope), **Then** the change is refused.
3. **Given** a site admin flags an account as a service account, **Then** the flag change is recorded, and the admin cannot flag their own account.
4. **Given** compliance mode was turned off in the configuration file and Gitea restarted, **When** it starts, **Then** a system event records that compliance mode was disabled, and the change is streamed if a destination is still configured.
5. **Given** an org member who is not an owner, **When** they open Org → Audit or call the org audit API, **Then** access is refused.

---

### Edge Cases

- **Forged attributes**: actor, impersonator, time, sequence and source IP are set by the server from the authenticated request. They are never taken from request parameters. Source IP honors forwarding headers only from configured trusted proxies.
- **Injection through values**: user-controlled values (repo names, commit messages, branch names, URLs) containing newlines, quotes, `]`, control characters or very long strings must not break NDJSON lines, syslog framing or structured-data, or forge extra fields or events.
- **Secrets in unexpected places**: credentials can appear in field names off the list, nested objects, arrays, URLs with userinfo, query strings (`?token=`), HTTP header values, or values that match known credential formats (Gitea tokens, private key blocks). All of them must be redacted.
- **Service account abuse**: an insider flags themselves or a colleague as a service account to hide actions. Flagging never stops recording, and self-flagging is refused.
- **Scope parameter abuse**: missing, empty, zero, negative, unknown or another org's scope values must be refused or narrowed to the caller's authorized slice. They must never fall back to "all events".
- **Org renamed, deleted or name reused**: scope follows the stable org identity at event time, not the name.
- **Repo transferred between orgs, or org converted to a user**: past events stay in the scope they were recorded in.
- **Stream destination redirects** to a disallowed host, or DNS rebinding after validation: the destination is refused at connection time.
- **Destination slow or permanently down**: the backlog is kept durably. When it exceeds the configured cap, the gap is recorded as an event and shown to admins, not dropped silently. Recording of new events is never blocked by a failing destination.
- **Multiple destinations**: one failing destination does not delay others.
- **Overlapping holds**: an event stays held while any active hold covers it. Lifting one hold does not release events still covered by another.
- **Clock changes**: ordering and chain integrity rely on the server-assigned sequence, not wall-clock time.
- **Purge vs. chain**: purging the oldest events must not make the remaining chain unverifiable.
- **Concurrent writes**: events written at the same moment by parallel requests form a single unbroken chain with no forks.
- **Large context**: oversized context values are truncated with a marker. Truncation must not cut through redaction so that part of a secret leaks.
- **Reading the log**: exports and API queries are recorded (actor, filters used, result count) so access to the audit log is itself auditable.

## Requirements *(mandatory)*

### Functional Requirements

#### Enablement

- **FR-001**: The system MUST provide a compliance mode, off by default, that enables everything in this specification. When off, existing audit behavior is unchanged.
- **FR-002**: Compliance mode MUST require audit events to be persisted in the instance's audit store. Starting with compliance mode on and recording disabled MUST be reported as a configuration error.

#### Event model and completeness (G1)

- **FR-010**: Each event MUST record: a unique event ID, a monotonically increasing sequence number, actor (identity and type: user, access token, OAuth2 grant, deploy key, Actions task/runner, system), credential used, impersonator if any, whether the actor is a service account, action, target, scope (instance, user, organization, repository), origin (web, API, CLI, system), server-assigned timestamp, source IP, and a context of changed fields and relevant parameters.
- **FR-011**: Actor, impersonator, timestamp, sequence and source IP MUST come from the authenticated request and server state, never from client-supplied parameters.
- **FR-012**: The system MUST keep a documented catalog of recorded actions covering auth, users, repositories, organizations, packages, Actions and administration. Every catalog action MUST be recorded for every actor type. No actor, role or account flag MAY suppress recording.
- **FR-013**: The context MUST record old and new values for setting changes and the relevant parameters of the action. It is built from the fields defined for each action, not from a raw copy of the request.
- **FR-014**: In compliance mode, a privileged catalog action MUST NOT take effect unless its event is durably recorded. If recording fails, the action MUST fail.
- **FR-015**: An event's scope MUST be fixed at recording time using stable identities (IDs), so later renames, transfers, deletions or name reuse do not move events between scopes.
- **FR-016**: Changes to compliance mode and audit-related configuration-file settings MUST be recorded as system events at the next start.

#### Confidentiality and redaction (G2)

- **FR-020**: The system MUST NOT store, stream, export or display secret material: passwords, access tokens, OAuth2 secrets, Actions secret values, private keys, webhook secrets, TOTP/WebAuthn material, stream destination credentials.
- **FR-021**: Before an event is stored or streamed, the system MUST replace with `***` the values of context fields whose names match the sensitive-field list (case-insensitive, at any nesting depth, including inside arrays).
- **FR-022**: Redaction MUST also apply regardless of field name to: userinfo and credential-bearing query parameters in URLs, authorization-style header values, and values matching known credential formats (Gitea token formats, PEM/OpenSSH private key blocks).
- **FR-023**: The sensitive-field list MUST include a built-in baseline (at least `password`, `passwd`, `token`, `secret`, `private_key`, `key`, `credential`, `authorization`, `cookie`, `otp`, `passcode`) that cannot be removed. Site admins MAY add entries.
- **FR-024**: Redaction MUST NOT apply to core attributes (event ID, sequence, actor, impersonator, action, target, scope, origin, timestamp, source IP). Entries naming core attributes MUST be refused.
- **FR-025**: Redaction MUST happen before hashing for the chain, so the chain covers exactly the stored, redacted content.

#### Access and querying (G3)

- **FR-030**: Site admins MUST be able to query and export all events. Org admins (owners of the organization) MUST be able to query and export only events whose scope is their organization or a repository the organization owned at event time. Other users MUST be refused audit query and export for orgs and the instance.
- **FR-031**: Query MUST support filters for time range, actor, action (exact or family), target, and scope, with paginated results in a stable order.
- **FR-032**: The scope parameter MUST only narrow results within the caller's authorization. A scope outside it MUST be refused with a forbidden error. A missing, empty, or invalid scope MUST resolve to the caller's own authorized slice, never to a wider one.
- **FR-033**: Authorization MUST be re-checked on every request, including each page and export.
- **FR-034**: Exports MUST stream NDJSON, one event per line, for result sets of any size, applying the same authorization and filters as queries.
- **FR-035**: Exports and API queries MUST be recorded as audit events including the reader, the filters used and the number of events returned.
- **FR-036**: The query interface MUST allow filtering service-account activity in or out. Service-account events MUST be included by default in exports and API results.

#### Streaming (G5, G6)

- **FR-040**: Site admins MUST be able to configure one or more instance stream destinations, each receiving all events.
- **FR-041**: Org admins MUST be able to configure one destination for their organization, receiving only the events their org-scoped query would return (FR-030). An org destination is additional to, never a replacement for, instance destinations. Site admins MUST be able to disable org-level destinations instance-wide.
- **FR-042**: Supported destinations: HTTPS endpoint receiving batched NDJSON, and syslog over TLS receiving RFC 5424 messages. Unencrypted transports MUST be refused. Certificate verification MUST be on and MUST NOT be disableable by org admins.
- **FR-043**: Destinations MAY carry an authentication credential (bearer token/header or client certificate). Credentials MUST be write-only: never displayed back, exported, or included in events.
- **FR-044**: Delivery MUST be at-least-once, batched, in sequence order per destination, with retry and backoff on failure. Each event carries its unique ID for deduplication.
- **FR-045**: Undelivered events MUST be buffered durably across restarts. When a destination's backlog exceeds a configured cap, the system MUST record a stream-gap event naming the affected destination and sequence range, and alert admins. A failing destination MUST NOT block event recording or delivery to other destinations.
- **FR-046**: Every outbound connection for delivery or health probing MUST obey the instance's outbound host policy, checked against the resolved address when each connection is made (including after redirects). Redirects MUST NOT be followed to disallowed hosts.
- **FR-047**: The system MUST probe each destination's health periodically and show its status (healthy, failing since, backlog size, last successful delivery) to the admins who manage it. Org admins MUST see only generic status categories, never remote response bodies or low-level network errors.
- **FR-048**: Each destination MUST receive periodic chain checkpoints (FR-062).

#### Format

- **FR-050**: NDJSON output MUST encode every value as valid JSON so that each event is exactly one line, whatever the content.
- **FR-051**: Syslog output MUST conform to RFC 5424, escaping structured-data parameter values and not allowing line breaks or framing characters from user-controlled values to split or forge messages.
- **FR-052**: Overlong context values MUST be truncated with an explicit marker, after redaction.

#### Integrity and tamper-evidence (G4)

- **FR-060**: In compliance mode the system MUST maintain a hash chain over all events in sequence order, where each event's hash covers its redacted content, its sequence number and the previous event's hash. The chain is always on in compliance mode.
- **FR-061**: The system MUST provide no UI or API to create, edit, or delete individual audit events. Events leave the store only via retention purge (FR-070).
- **FR-062**: The system MUST emit a chain checkpoint (sequence number and hash) at a configurable interval (default every hour, plus on each purge). Checkpoints are recorded as events, streamed to all destinations and included in exports.
- **FR-063**: Site admins MUST be able to run a verification over the stored chain, optionally against a checkpoint supplied from an external copy. It reports success or the first event where content, order, presence or checkpoint mismatches. Verification runs are recorded.
- **FR-064**: Retention purge MUST record a purge event naming the purged sequence range and the hash of the last purged event, so the remaining chain stays verifiable.

#### Retention and legal hold

- **FR-070**: Site admins MUST be able to set a retention age. Default 365 days, minimum 90 days through UI and API. A cleanup job purges events older than the retention age unless held or undelivered (FR-073).
- **FR-071**: Site admins MUST be able to place a legal hold on an organization, a user (as actor, impersonator, or target) or a time range, optionally combined, with a reason. While any active hold covers an event, the event MUST NOT be purged.
- **FR-072**: Site admins MUST be able to lift a hold. Shortening retention or lifting a hold MUST take effect for purging only after a 7-day grace period.
- **FR-073**: Events not yet delivered to every instance destination MUST NOT be purged, except for gaps already recorded under FR-045.
- **FR-074**: Every retention change, hold placement and hold lift MUST be recorded with actor, old and new values and reason. Hold placement and lift events MUST themselves never be purged while the hold's events exist.

#### Management and service accounts

- **FR-080**: Site admins MUST manage instance destinations, retention, holds, sensitive-field list, org-destination enablement and service-account flags under Admin → Audit and the admin API.
- **FR-081**: Org admins MUST manage their organization's destination and view and export their organization's events under Org → Audit and the org API. They cannot change retention, holds, sensitive-field list or service-account flags.
- **FR-082**: Site admins MAY flag an account as a service account. The flag MUST NOT suppress recording, streaming or chaining. It only labels events and enables a view filter. Admins MUST NOT be able to flag their own account. Flag changes are recorded.
- **FR-083**: Every audit configuration change (destinations added, changed, removed, enabled or disabled; sensitive-field list; service-account flags; org-destination enablement) MUST be recorded with old and new values, credentials redacted.
- **FR-084**: Management and read endpoints MUST be available under the admin and organization API areas, with the same permissions as the UI.

### Key Entities

- **Audit Event**: one recorded action. Unique ID, sequence number, actor (identity, type, credential, service-account marker), impersonator, action, target, scope (type and stable ID, plus name at event time), origin, timestamp, source IP, redacted context, chain hash.
- **Chain Checkpoint**: sequence number and hash at a point in time, recorded as an event and sent to destinations and exports for external comparison.
- **Stream Destination**: owner (instance or organization), transport (HTTPS or TLS syslog), endpoint, write-only credential, enabled flag, delivery position, backlog, health status.
- **Retention Policy**: instance retention age, minimum floor, pending changes with grace-period end.
- **Legal Hold**: scope (organization, user, time range, or combination), reason, placed by/at, lifted by/at, grace-period end.
- **Sensitive-Field List**: built-in baseline entries (immutable) plus admin-added entries.
- **Service Account Flag**: account marker, set or cleared by a site admin other than the account itself.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of actions in the recorded-action catalog, performed by each actor type (user, token, OAuth2 grant, deploy key, Actions task, impersonating admin, service account), produce exactly one event with all required attributes.
- **SC-002**: Zero secret values found in the audit store, streams or exports when a test corpus of at least 200 requests is replayed. The corpus puts known secrets in listed, unlisted, nested, URL and header positions.
- **SC-003**: Zero cross-scope results across a test matrix of all reader roles × all scope/filter combinations, including malformed and foreign scope values.
- **SC-004**: Verification detects 100% of single-event modifications, deletions, insertions and reorderings made directly in storage, and 100% of full-chain recomputations when checked against an externally held checkpoint.
- **SC-005**: With healthy destinations, 99% of events reach every destination within 60 seconds of the action.
- **SC-006**: After a 24-hour destination outage, 100% of events from the outage are delivered after recovery, or a stream-gap event accounts for each missing range.
- **SC-007**: Zero deliveries or probes reach addresses disallowed by the instance outbound policy in a test set covering private, loopback, link-local and metadata addresses, redirects and DNS rebinding.
- **SC-008**: A compliance user can find all events for a given actor over a 30-day window in under 2 minutes, and export 1 million events without the export failing or timing out.
- **SC-009**: Recording adds no more than 10% to the median response time of privileged actions.
- **SC-010**: All four 1.29 pilot design partners can complete their driving scenario (SOC 2 evidence export, retention with hold, scoped org audit, Splunk streaming) without workarounds.

## Assumptions

### Resolved PRD conflicts (decisions taken because no one was available)

- **Service accounts (PRD 6.7 vs G1, Mallory)**: The PRD excludes service-account actions from the log. That would let an insider hide activity by flagging an account, and contradicts G1 ("no actor or action is silently excluded"). Decision: service-account actions are always recorded, chained and streamed. The flag only labels events and enables a view filter. Self-flagging is refused and flag changes are recorded.
- **Context contents (PRD 6.1 vs G2)**: Capturing "request parameters" verbatim and redacting only by field name contradicts G2 ("regardless of which field carries them"). Decision: context is built from per-action defined fields. Name-based redaction is backed by format- and location-based redaction, and secret values are never put in context at all.
- **Sensitive-field list control (PRD 6.5/6.7 vs G1, G2)**: An editable list could be emptied (leaking secrets) or used to redact actor/target (hiding activity). Decision: an immutable baseline that admins can only extend, and core attributes cannot be redacted.
- **Scope parameter (PRD 6.3 vs G3)**: The scope parameter is a filter inside the caller's authorization, never a grant. Out-of-scope requests are refused, not answered.
- **Org stream destinations (PRD 6.2 vs G6)**: Org-admin-supplied URLs are an outbound-request vector. Decision: they obey the instance outbound host policy at connect time, require TLS, return only generic health status to org admins, and site admins can disable them instance-wide.
- **Streaming precedence (PRD open question)**: Instance destinations always receive all events. Org destinations receive an additional copy of their org's events, and orgs cannot opt out of instance streaming.
- **Optional hash chain (PRD 6.5 vs G4; PRD open question)**: The chain is always on in compliance mode. Because a database-level attacker can recompute a chain kept only in the database, checkpoints are anchored externally via streams and exports.
- **Retention as an erase path (PRD 6.4 vs G4; PRD open question)**: Default retention is 365 days (a common SOC 2 / ISO evidence period). The UI/API floor is 90 days. Shortening retention or lifting holds takes effect after a 7-day grace period, so the change reaches the SIEM before any purge. Undelivered events are not purged.
- **"Field values are included as provided" (PRD 6.6)**: This is read as "values are not transformed semantically". Values are still encoded and escaped for each format to prevent log injection.
- **Recording failure**: In compliance mode, privileged actions fail closed when they cannot be recorded (G1). Outside compliance mode, existing best-effort behavior remains.

### Other assumptions

- "Org admin" means a member of the organization's Owners team, matching existing org settings permissions. Team-level admins are not org admins for audit purposes.
- An organization's audit slice includes events scoped to the org and to repositories the org owned at event time. Events in members' personal namespaces are excluded.
- Viewing the audit pages in the web UI is not recorded on every page load. Exports and API queries are recorded (FR-035).
- Mutation through direct database or filesystem access by a host operator cannot be prevented by the application. It is made detectable (FR-060–FR-064), which is what "tamper-evident" means here.
- Instance outbound network policy means the existing instance-wide allowed-host configuration used for other outgoing requests. No new policy mechanism is introduced.
- The configuration flag is named as in the PRD (`[audit] COMPLIANCE`, default off) and builds on the existing audit recording setting.
- Delivery targets (SC-005) assume destinations that accept data at the instance's event rate.
- Out of scope: SIEM functionality, APM, audit of unauthenticated read traffic, saved queries and anomaly hints (planned for 1.30), and a two-person rule for holds and retention.
- Depends on the existing audit event recording, viewing and export, the existing cleanup scheduler, and the existing outbound host policy.
