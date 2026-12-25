# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: `001-audit-compliance-streaming`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Turn Gitea's existing audit trail into a compliance-grade audit system: a complete, queryable record of privileged actions, streamed to an external SIEM, with retention and legal hold, redaction, tamper-evidence, and scoped access for site and org admins (PRD: Audit Log & Compliance Streaming, v0.5)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Complete, trustworthy record of privileged actions (Priority: P1)

Mina (security reviewer) and Dana (compliance) need to answer "who did what, when" for every privileged action across authentication, repositories, organizations, packages, Actions and administration. Each event names the actor (user, access token, or runner), the action, the target, the time, the source IP, and a context showing exactly what changed (old and new values, call parameters). No actor and no action category is silently left out, and the record must not contain secrets.

**Why this priority**: Every other capability (query, stream, retain, verify) depends on the record being complete, attributable and confidential. It is the core of the compliance value.

**Independent Test**: With compliance auditing enabled, perform one privileged action in each subsystem (including as a service account and via an admin impersonating a user) and confirm each produces exactly one event with correct actor, action, target, time, IP and context, with no secret values present.

**Acceptance Scenarios**:

1. **Given** compliance auditing is enabled, **When** an org admin changes a repository's visibility, **Then** an event is recorded with the actor, the `repo.visibility.change` action, the repository as target, the time, the source IP, and the old and new values in its context.
2. **Given** an account flagged as a service account, **When** it performs a privileged action, **Then** the action is recorded like any other actor's and the event identifies the actor as a service account.
3. **Given** a site admin impersonates a user or acts through an access token, **When** they perform a privileged action, **Then** the event identifies the real acting identity (and the token or impersonated user where relevant), never only the impersonated one.
4. **Given** a request carries a password, token, secret or private key in any field (top-level, nested, a changed-value pair, or a free-text value that looks like a credential), **When** the event is recorded, **Then** the stored context holds `***` in place of the value.
5. **Given** a privileged action whose audit record cannot be durably written, **When** compliance auditing is enabled, **Then** the action is not carried out silently without a record (it fails with an error or is held until the record is stored).
6. **Given** a client supplies spoofed identity or forwarding headers, **When** it performs an action, **Then** the actor comes from the authenticated identity and the source IP from the instance's trusted-proxy configuration, not from client-supplied values.

---

### User Story 2 - Scoped querying and export (Priority: P1)

Ravi (org admin) investigates an incident in his organization and sees only that organization's events. Sofia (site admin) and Dana query across the whole instance and export large result sets for auditors. Queries filter by time range, actor, action and target, and take a scope selecting organization or instance.

**Why this priority**: Without query access the record has no value to users, and scope leaks are a confidentiality incident on their own.

**Independent Test**: As an org admin, request the org slice, another org's slice, and the instance slice. Only the first succeeds. As a site admin, query each slice and export a large result as NDJSON.

**Acceptance Scenarios**:

1. **Given** events exist in orgs A and B and at instance level, **When** an admin of org A queries with scope org A, **Then** only org A events are returned.
2. **Given** the same data, **When** the org A admin sets the scope to org B, to the instance, or omits or malforms it, **Then** the request is rejected or returns only org A events, never other data. Authorization is checked against the requested scope on the server, regardless of client input.
3. **Given** a non-admin user, an org member who is not an admin, or an unauthenticated caller, **When** they query audit data, **Then** access is denied without revealing whether matching events exist.
4. **Given** a site admin, **When** they filter by time range, actor, action and target, **Then** only matching events are returned, in pages.
5. **Given** a result set of millions of events, **When** a site admin or org admin exports it, **Then** it streams as NDJSON without loading the whole set into memory, and respects the same scope rules.
6. **Given** event values containing newlines, quotes or control characters, **When** serialized to NDJSON, **Then** each event stays exactly one line and the value cannot create or alter other records.

---

### User Story 3 - Stream events to a SIEM (Priority: P2)

Sofia configures a destination (HTTPS or TLS syslog) and events are forwarded as they occur, batched, with retry. Delivery health is probed periodically and shown. An org admin configures a separate destination for their organization's events only, so a business unit can feed its own SIEM.

**Why this priority**: Streaming is the headline integration (Splunk/Elastic) but works on top of the record in P1.

**Independent Test**: Point a site destination and an org destination at test receivers. Generate site-wide and org events. Verify each receiver gets exactly its events, in the right format, and that failures recover without loss or duplication beyond at-least-once semantics.

**Acceptance Scenarios**:

1. **Given** a site destination, **When** events occur, **Then** they are forwarded in batches within the configured delay, as NDJSON over HTTPS or RFC 5424 over TLS syslog.
2. **Given** the destination is unavailable, **When** delivery fails, **Then** events are retried with backoff and none are lost across the outage or an instance restart. Persistent failure shows as unhealthy, is itself recorded, and is visible to the admin.
3. **Given** an org destination, **When** events occur in that org, **Then** the org receives only its own events. Events from other orgs and instance-level events never reach it.
4. **Given** both site and org destinations, **When** an org event occurs, **Then** it is delivered to both. The site destination always receives all events, and an org admin cannot disable, redirect or filter what the site stream receives.
5. **Given** a destination URL that resolves to a loopback, private, link-local or metadata address, or to a host outside the instance's allowed outbound hosts, **When** an admin or org admin saves it, **Then** it is rejected. The same policy is re-applied at delivery time, including after redirects and DNS changes.
6. **Given** a plaintext (non-TLS) HTTP or syslog URL, **When** it is saved, **Then** it is rejected.
7. **Given** a destination credential or authentication header, **When** configuration is read back, listed, audited or streamed, **Then** the secret value is never shown.
8. **Given** event values containing line breaks or syslog-structured characters, **When** formatted as syslog, **Then** the values are escaped so they cannot forge or split messages.

---

### User Story 4 - Retention and legal hold (Priority: P2)

Sofia sets how long events are kept. Events older than that are purged by a scheduled job. For litigation or investigation, she places a legal hold on an org, a user or a time range so matching events are exempt from purge until the hold is lifted.

**Why this priority**: Required for the compliance story (Larch & Finch), but only meaningful once events exist.

**Independent Test**: Set a short retention, create old events across scopes, place a hold on one scope, run the cleanup job, and confirm only unheld expired events are removed and the purge itself is recorded.

**Acceptance Scenarios**:

1. **Given** a retention age, **When** the cleanup job runs, **Then** events older than the age that are not under hold are purged, and newer events are untouched.
2. **Given** a hold on an org, a user or a time range, **When** the cleanup job runs, **Then** events matching the hold are kept even if older than the retention age, and events matched by any active hold are kept.
3. **Given** an active hold, **When** a site admin lifts it, **Then** the lift is recorded and previously held events become purgeable at the next run.
4. **Given** a retention change, hold placement, hold lift, or a purge run, **When** it happens, **Then** it is recorded as an audit event (actor, previous and new values, number of events purged) that is itself subject to retention.
5. **Given** a site admin who sets retention to a very low value to erase activity, **When** they save it, **Then** it is rejected below a minimum floor, and a shortened retention applies only to events older than the new age after a grace delay, so a purge cannot be used to erase a recent incident the same day.
6. **Given** any user including a site admin, **When** they attempt to edit or delete individual events through any exposed interface, **Then** no such operation exists. Events leave the store only by the retention job.
7. **Given** org admins, **When** they try to view or change retention or holds, **Then** they can see the policy that applies to their org but cannot change it.

---

### User Story 5 - Tamper-evidence and integrity verification (Priority: P2)

Mina must be able to prove the log was not altered, forged or truncated, even by a privileged user. Events are chained so that each includes the previous one's hash. An admin tool verifies the chain on demand and reports gaps, edits and reordering.

**Why this priority**: Core to the "trust" requirement, but it builds on the stored record.

**Independent Test**: Record events, verify (passes), then modify, delete, insert, and reorder events directly in storage in separate trials, and confirm each is detected and located.

**Acceptance Scenarios**:

1. **Given** a healthy log, **When** an admin runs verification, **Then** it reports the chain valid with the range checked.
2. **Given** an event is edited, removed from the middle, or inserted, **When** verification runs, **Then** the first affected position is reported.
3. **Given** the newest events are truncated from the end, **When** verification runs, **Then** it is detected, using an externally held checkpoint (for example the stream destination's last received hash).
4. **Given** a legitimate retention purge, **When** verification runs, **Then** the purge does not break verification: the chain is anchored at a recorded purge checkpoint.
5. **Given** concurrent events, **When** they are recorded, **Then** each gets a distinct place in a single sequence and the chain stays valid.

---

### User Story 6 - Manage audit settings from the UI and API (Priority: P3)

Sofia manages destinations, retention, holds and the sensitive-field list under Admin → Audit. Ravi manages his org's destination under Org → Audit. Equivalent API endpoints exist under the admin and organization audit paths, require the matching admin permission, and mirror the UI.

**Why this priority**: Usability layer over the P1 and P2 capabilities. Initial configuration can also be done via the config file.

**Independent Test**: Perform each management action through UI and API as the appropriate admin, and confirm that unauthorized roles are refused and each change is recorded.

**Acceptance Scenarios**:

1. **Given** a site admin, **When** they open Admin → Audit, **Then** they can manage stream destinations, retention, holds, the sensitive-field list, and run chain verification.
2. **Given** an org admin, **When** they open Org → Audit, **Then** they see only their org's events and destination, and cannot reach site-level settings.
3. **Given** a site admin edits the sensitive-field list, **When** they try to remove built-in entries (`password`, `token`, `secret`, `private_key`), **Then** removal is refused. Entries can only be added to.
4. **Given** an admin marks or unmarks an account as a service account, **When** the change is saved, **Then** it is recorded as an audit event, and the account's actions keep being recorded in all cases.
5. **Given** the compliance feature flag is off, **When** any new endpoint or page is requested, **Then** it is unavailable, and existing audit behavior is unchanged.

---

### Edge Cases

- Sensitive value inside a field with an unexpected name (for example `api_key_value`, `Authorization`, a URL with embedded credentials, a changed-value pair of a sensitive setting): redaction covers names case-insensitively, nested and arrayed values, and well-known credential value shapes. A sensitive field's old and new values are both redacted.
- A user is renamed or deleted: events keep the original actor identifier plus the name at the time, so past events stay attributable.
- An org is deleted or renamed: its events remain retrievable by site admins, and are not exposed to anyone who later reuses the name.
- A former org admin loses permission: access ends immediately, including for in-progress exports.
- Clock skew or backwards clocks: ordering relies on the sequence, not just timestamps.
- Destination slower than the event rate: events queue durably with bounded memory, and backlog size is visible. Events are never dropped to relieve pressure.
- An event larger than a limit (huge parameters): it is truncated by field with a visible marker, rather than dropped.
- Streaming is configured, the hold is placed on a time range that is later than "now": the hold covers future events in that range.
- Overlapping holds and holds lifted while a purge is running: the purge treats an event as held if any hold was active when the run began.
- Enabling the feature on an instance that already has events from the existing audit trail: existing events are kept and the chain begins from a recorded starting point.
- Actions by unauthenticated users (reads): out of scope, not recorded.

## Requirements *(mandatory)*

### Functional Requirements

**Event model and completeness**

- **FR-001**: Each event MUST record actor (user, access token, or runner, with the owning user where applicable), action name, target, timestamp, source IP, and a context with request parameters and affected fields, including the old and new value of changed settings.
- **FR-002**: The system MUST record privileged actions across authentication, repositories, organizations, packages, Actions and administration, building on the existing audit trail.
- **FR-003**: The system MUST NOT exclude any actor class, including service accounts, runners, tokens and impersonating admins, from the audit. Events from service accounts MUST be marked as such.
- **FR-004**: The system MUST derive the actor from the authenticated identity and the source IP from trusted-proxy configuration, never from client-supplied fields.
- **FR-005**: When compliance auditing is enabled, a privileged action MUST NOT complete without its event durably stored.
- **FR-006**: Events MUST be append-only: no interface, including the admin UI, API and admin CLI, may edit or delete individual events.

**Confidentiality**

- **FR-007**: Before an event is stored, streamed or exported, the system MUST replace sensitive values with `***`, matching field names from the sensitive-field list case-insensitively at any nesting depth, and matching common credential value patterns regardless of field name.
- **FR-008**: The built-in sensitive-field entries MUST NOT be removable. Admins may add entries.
- **FR-009**: Redaction MUST apply identically to stored events, query results, NDJSON export, syslog and the audit events about audit configuration.
- **FR-010**: Destination credentials MUST be stored so they can't be read back, and MUST NOT appear in any API or UI response, log or event.

**Access and querying**

- **FR-011**: Site admins MUST be able to query all events, and org admins only their own organization's events.
- **FR-012**: Queries MUST support time range, actor, action and target filters and a scope (organization or instance), with pagination.
- **FR-013**: The system MUST authorize the requested scope on the server for every request and every page or export chunk. A scope the caller is not entitled to MUST be refused.
- **FR-014**: Large exports MUST stream as NDJSON with one event per line, with values escaped so one event can never span or forge lines.
- **FR-015**: Audit read and management MUST require the matching admin permission. Everyone else is denied.

**Streaming**

- **FR-016**: Site admins MUST be able to configure a destination reachable over HTTPS or TLS syslog, and events MUST be forwarded as they occur, batched, with retry and backoff.
- **FR-017**: Delivery MUST be at-least-once: events survive outages and restarts until delivered, with a visible backlog.
- **FR-018**: Delivery health MUST be probed periodically and shown to admins. Sustained failure MUST be recorded as an event.
- **FR-019**: Org admins MUST be able to configure one destination for their org. It receives only that org's events. Site destinations always receive all events, and org configuration can never reduce, redirect or filter them.
- **FR-020**: Every destination URL MUST be validated at save time and again at delivery time, including redirects, against the instance's outbound network policy (allowed hosts, blocking of loopback, private, link-local and metadata addresses). Non-TLS URLs MUST be rejected.
- **FR-021**: Events MUST serialize to NDJSON and, for syslog, to RFC 5424, with escaping of all values.

**Retention and hold**

- **FR-022**: Site admins MUST be able to set a retention age, enforced by a scheduled cleanup job, subject to a minimum floor, with a shortened age taking effect only after a grace delay.
- **FR-023**: Site admins MUST be able to place and lift legal holds on an org, a user, or a time range. Held events MUST be exempt from purge while any matching hold is active.
- **FR-024**: Retention changes, hold changes, purge runs (with counts) and stream configuration changes MUST themselves be recorded as events, and MUST be as tamper-evident as other events.

**Integrity**

- **FR-025**: When compliance auditing is enabled, events MUST be chained by hash so edits, removals, insertions and reordering are detectable.
- **FR-026**: An admin tool MUST verify the chain on demand and report validity or the first broken position. Retention purges MUST leave a verifiable checkpoint.
- **FR-027**: Chain verification SHOULD be able to detect tail truncation by comparing against an externally held checkpoint such as the last streamed hash.

**Management and rollout**

- **FR-028**: Destinations, retention, holds and the sensitive-field list MUST be manageable under Admin → Audit, and the org destination under Org → Audit, with equivalent API endpoints under the admin and organization audit paths.
- **FR-029**: Flagging an account as a service account MUST be an admin-only action and MUST be recorded as an event.
- **FR-030**: All new behavior MUST be off by default behind a `[audit] COMPLIANCE` setting (initially false). With it off, existing audit behavior is unchanged.

### Key Entities

- **Audit Event**: One immutable record of a privileged action: actor, action, target, scope (org or instance), time, source IP, redacted context, sequence number, hash link.
- **Actor**: The identity behind an event: user, access token, runner, or service account, with the effective identity when impersonating.
- **Stream Destination**: A site or org endpoint with format, health status, backlog, and a write-only credential.
- **Retention Policy**: The site-wide age after which unheld events are purged.
- **Legal Hold**: A scope (org, user, or time range) with who placed it, when, and its lifted state, which exempts events from purge.
- **Sensitive-Field List**: Built-in plus admin-added field names whose values are redacted.
- **Integrity Checkpoint**: A recorded chain anchor created at purges and at enablement, used by verification.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a review exercise that performs a privileged action of every audited kind, 100% of actions produce a correct event, including for service accounts and impersonation, with zero exclusions.
- **SC-002**: Seeded secrets in any field name, nesting, or value shape appear in 0 stored events, query results, exports, syslog messages or configuration views.
- **SC-003**: In scope testing, 0 of the attempts by an org admin to read another org's or instance-level events (by scope, filter, pagination or export manipulation) succeed.
- **SC-004**: 100% of seeded edits, deletions, insertions, reorderings and truncations of the log are detected by verification, and the unmodified log verifies clean, including after a purge.
- **SC-005**: No attempt by any user, including a site admin, to erase or alter specific events through the product succeeds, and 100% of retention, hold and destination changes appear as events.
- **SC-006**: Streaming destinations receive 99.9% of events within 60 seconds under normal conditions, and 100% after an outage of up to 24 hours ends, with no loss across restarts.
- **SC-007**: 100% of destination URLs pointing at internal, disallowed or non-TLS targets are rejected, at save and at delivery.
- **SC-008**: An admin can find a specific event by actor and time in under 1 minute, and a multi-million-event export completes without timing out the session.
- **SC-009**: Design-partner pilots (Beacon Health Co-op, Larch & Finch Retail, Meridian Freight, Aether Payments) each complete their audit-driver scenario (SOC 2 evidence, retention and hold, scoped org audit, Splunk streaming) without a completeness, confidentiality, scope or integrity incident.

## Assumptions

- Builds on Gitea's existing audit trail and its configuration, retention job and admin and org views, rather than replacing it. New behavior is gated by `[audit] COMPLIANCE = false` for 1.29.
- **PRD conflict, service accounts**: PRD 6.7 excludes service-account actions, which contradicts goal G1 ("no actor or action is silently excluded"). Decision: G1 wins, service accounts are recorded and labeled, and the flag only changes labeling and filtering.
- **PRD conflict, "field values as provided" (6.6)** contradicts G2 (redaction) and safe parsing. Decision: values are redacted first and escaped for each format.
- **PRD conflict, scope parameter (6.3)**: the scope selects a slice only within what the caller is already authorized for (G3).
- **PRD conflict, admin tamper-resistance (G4) vs. admin-set retention and holds**: addressed by the retention floor, grace delay, mandatory recording of changes and purge checkpoints. Total immunity of storage from someone with direct database access is not claimed. The chain and external checkpoints make it detectable.
- **Open question, default retention**: 365 days when compliance mode is on (the existing 30-day default is too short for SOC 2 evidence). Minimum floor 90 days. Grace delay 7 days.
- **Open question, hash chain default**: on whenever compliance mode is enabled. The "optional" setting in the PRD is dropped, because an optional chain leaves the integrity goal unmet by default.
- **Open question, precedence**: no precedence. Site and org destinations are independent, and an org event goes to both. The site stream is never overridden.
- Only one destination per org and a small number per site in 1.29. Each destination chooses HTTPS (NDJSON) or TLS syslog.
- Destination authentication is a bearer token or custom header (HTTPS) or TLS (syslog), and the credential is write-only.
- Compliance mode is fail-closed (FR-005). If this proves too disruptive for operators, relaxation is a decision for the product owner, not a default.
- Saved queries, anomaly hints and further event types are 1.30 and out of scope, as are a built-in SIEM, performance monitoring and audit of unauthenticated reads.
- Admin tooling is in the web UI and API plus an admin command-line verification command.
