# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: `001-audit-compliance-streaming`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Audit Log & Compliance Streaming (Draft v0.5, 21 November 2026). Turn Gitea's nascent audit trail into a compliance-grade audit system: a complete, queryable record of privileged actions, streamed to an external SIEM, with retention and legal hold, redaction, tamper-evidence, and scoped access for site and org admins."

## Overview

Gitea already has an optional audit trail. It records about 170 kinds of event with actor, credential, impersonator, scope, origin and IP address. It has admin, organization, repository and user views, an admin-only export, and a single age-based cleanup.

This feature builds on that trail. It closes the completeness and confidentiality gaps and adds a query API, organization-wide visibility, streaming, governed retention with legal holds, and proof of integrity. All of it sits behind a **compliance mode** that is off by default.

The PRD contradicts itself in several places, where a detailed requirement would defeat a stated goal. This spec follows the goals (G1–G6). Each departure is listed under [Assumptions](#departures-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Every privileged action leaves a complete, secret-free record (Priority: P1)

Mina, the security reviewer, needs every privileged action to produce one attributable event showing what changed, with no secrets in it. This must hold whoever acted and whichever route they used: web, API, command line, automation or a background job.

**Why this priority**: Querying, streaming and integrity are worthless if the record has holes, and harmful if it leaks credentials.

**Independent Test**: Enable compliance mode, perform each cataloged action by each supported route using planted secret values, then check that each action has its event and that no planted value appears anywhere.

**Acceptance Scenarios**:

1. **Given** compliance mode is on, **When** an admin makes a private repository public, **Then** one event records the admin, action, repository, owning organization, time, source IP, and old and new visibility.
2. **Given** a request made with an access token or by an Actions job, **When** it performs a privileged action, **Then** the event identifies both the account and the specific credential or job, never the credential's value.
3. **Given** an admin is impersonating another user, **When** they perform a privileged action, **Then** the event names both the impersonated user and the admin.
4. **Given** a webhook URL with a token in its path or query, **When** the webhook is added, **Then** neither the event's fields nor its readable message contain the token.
5. **Given** a secret is submitted in a field whose name is not on the sensitive-field list, **When** the action is recorded, **Then** the secret value is still absent from the event.
6. **Given** the audit store cannot accept writes, **When** a user attempts a privileged settings change, **Then** the change is refused with a clear error and is not applied.
7. **Given** a sign-in succeeds, or fails for an existing account, **When** the audit log is queried, **Then** the attempt appears with its source IP and without the submitted password.

---

### User Story 2 - Query and export only what I am authorized to see (Priority: P1)

Dana queries the whole instance for auditors. Ravi investigates an incident in his organization and must see everything about it, including its repositories, and nothing else.

**Why this priority**: This delivers the "who did what, when" answer that customers asked for. A scope leak between organizations would be a security incident.

**Independent Test**: Seed events for two organizations and the instance, then query and export as a site admin, each organization's owner, a member and an outsider, trying every filter and scope combination.

**Acceptance Scenarios**:

1. **Given** events across several organizations, **When** a site admin filters by time range, actor, action and target, **Then** exactly the matching events are returned, in pages.
2. **Given** Ravi owns organization A only, **When** he queries its audit log, **Then** he sees events for A and for repositories A owned when each event occurred, and none from elsewhere.
3. **Given** Ravi owns organization A only, **When** he requests instance scope or organization B, by any parameter or identifier, **Then** the request is refused and does not reveal whether matching events exist.
4. **Given** a repository moved from A to B, **When** each owner queries, **Then** A's owner sees events up to and including the transfer, and B's owner sees the transfer and later events.
5. **Given** an actor's account was renamed or deleted, **When** a reader filters by the name in use at the time or by the account's identifier, **Then** the earlier events are still found.
6. **Given** a large result set, **When** Dana exports it while new events arrive, **Then** she receives one JSON object per line with no duplicates or omissions, and can tell if the export was cut short.
7. **Given** an export was requested, **When** the audit log is queried, **Then** the export itself is recorded with its requester, scope and filters.

---

### User Story 3 - Prove the log was not altered (Priority: P1)

An auditor asks for proof that no one edited or removed audit records. Sofia runs a verification and gets a definite result. Mallory, who has admin rights, cannot change or erase events without being detected.

**Why this priority**: Tamper evidence against privileged users is a primary goal and an explicit customer request. It must exist from the first recorded event, because it cannot be added retroactively.

**Independent Test**: Record events, verify them, then change, delete, insert, reorder and truncate records directly in storage. Verification must report each case.

**Acceptance Scenarios**:

1. **Given** an untouched log, **When** a site admin runs verification, **Then** it reports success, the range covered and the number of events checked.
2. **Given** a stored event was altered, removed, inserted or reordered outside Gitea, **When** verification runs, **Then** it fails and identifies the first affected position.
3. **Given** someone can write to the database but does not hold the server's integrity key, **When** they rewrite an event and every later integrity value, **Then** verification still fails.
4. **Given** the newest events were deleted from storage, **When** the log is verified against a previously saved or streamed checkpoint, **Then** the missing tail is reported.
5. **Given** retention has purged old events, **When** verification runs, **Then** it succeeds and lists the authorized purges separately from any unexplained gap.
6. **Given** any role, including site admin, **When** they use any web, API or command-line function, **Then** there is no way to edit an event or delete a chosen event.

---

### User Story 4 - Stream events to our SIEM reliably (Priority: P2)

Sofia points Gitea at the company's SIEM over HTTPS or TLS syslog. Events arrive within seconds, survive outages at either end, and never become a way to reach internal systems.

**Why this priority**: This is the main driver for several design partners, but it depends on a complete, redacted event record.

**Independent Test**: Configure a test receiver of each type, generate events, interrupt the receiver and restart Gitea, and confirm that every event arrives. Separately, attempt destinations that the network policy forbids.

**Acceptance Scenarios**:

1. **Given** a working HTTPS or TLS syslog destination, **When** privileged actions occur, **Then** the matching events arrive in batches in the documented format.
2. **Given** the destination is down, **When** it recovers, **Then** all events recorded meanwhile are delivered without operator action, even if Gitea restarted during the outage.
3. **Given** a batch was delivered but its acknowledgment was lost, **When** it is sent again, **Then** each event carries the same unique identifier so the receiver can discard duplicates.
4. **Given** a destination that is, resolves to, or redirects to an address forbidden by the instance network policy, **When** it is saved, tested, probed or used, **Then** no connection to that address is made and the failure is shown.
5. **Given** a destination using plain HTTP, unencrypted syslog, or an untrusted certificate, **When** it is saved or used, **Then** it is refused.
6. **Given** a destination has a stored credential, **When** any admin views or fetches the configuration, **Then** the credential is shown only as set or not set.
7. **Given** Mallory redirects or disables the site stream, **When** the change is saved, **Then** an event describing it is queued to the previous destination, and other site admins are notified.

---

### User Story 5 - Control retention and place legal holds (Priority: P2)

Sofia sets how long events are kept. When litigation starts, she places a hold on an organization, user or time range so that nothing relevant is purged. Neither control can be used to quietly destroy evidence.

**Why this priority**: This is required for compliance, but the default retention is safe until an admin changes it.

**Independent Test**: Seed events of different ages, apply policies and overlapping holds, run cleanup at simulated dates, and check exactly what remains.

**Acceptance Scenarios**:

1. **Given** a retention age of 365 days, **When** cleanup runs, **Then** events older than 365 days with no hold are removed, and one event records the purge range and count.
2. **Given** a hold on organization A, **When** cleanup runs, **Then** all of A's events, including its repositories' events, are kept regardless of age.
3. **Given** two holds cover the same event, **When** one is lifted, **Then** the event is still kept.
4. **Given** a site admin shortens retention or lifts a hold, **When** they confirm, **Then** the change takes effect only after a 7-day waiting period, is recorded at once, is notified to all site admins, and can be canceled by any of them meanwhile.
5. **Given** the server operator has set a minimum retention, **When** a site admin chooses a shorter one, **Then** it is refused.
6. **Given** a hold targets a user or organization, **When** that user or an owner of that organization views their audit pages, **Then** the hold is not disclosed.

---

### User Story 6 - Send my organization's events to our own SIEM (Priority: P3)

Ravi's business unit runs its own SIEM. He configures a destination for his organization and receives only that organization's events. The site-wide stream is unaffected.

**Why this priority**: This matters to larger instances, but it extends the site streaming capability.

**Independent Test**: Configure a site destination and two organization destinations, generate events in both organizations, and compare what each receiver gets.

**Acceptance Scenarios**:

1. **Given** both site and organization destinations exist, **When** an event occurs in the organization, **Then** each destination receives it independently.
2. **Given** an organization destination fails, **When** events occur, **Then** delivery to every other destination is unaffected.
3. **Given** Ravi enters an internal address, **When** he saves or tests it, **Then** it is refused under the instance network policy, without revealing what exists at that address.
4. **Given** organization streaming is disabled by a site admin, **When** an organization owner opens their audit settings, **Then** they cannot configure a destination and existing organization destinations stop receiving events.

---

### User Story 7 - Focus on human activity without losing automation (Priority: P3)

Dana wants to review human activity without noise from automation accounts. Sofia marks those accounts as service accounts, and Dana filters them out of her view. Their events are still recorded.

**Why this priority**: This is a convenience for reviewers. The underlying record is unaffected.

**Independent Test**: Mark an account as a service account, act with it, and compare the filtered view, the unfiltered view and the stream.

**Acceptance Scenarios**:

1. **Given** a service account performs a privileged action, **When** the log is queried without filters, **Then** the event is present and labeled as service-account activity.
2. **Given** the reader selects human activity only, **When** results are shown, **Then** service-account events are hidden and the view says a filter is active.
3. **Given** a site admin marks or unmarks an account, **When** the change is saved, **Then** it is recorded and the labels on earlier events do not change.

### Edge Cases

- **Compliance mode is enabled on an instance with existing events**: They remain queryable, are redacted whenever shown, exported or streamed, and are reported as predating integrity protection. Repository events with no recorded owning organization are left out of organization queries, exports and streams; site admins can still query them.
- **Compliance mode or audit recording is switched off in server configuration**: Stored events, holds and the retention policy remain in force. The change is recorded at the next startup where recording is possible, and re-enabling it marks the uncovered interval.
- **An action partly completes, then fails**: The event states the actual outcome. A failed change is never shown as successful.
- **A bulk action affects many targets**: Each target gets its own event.
- **An organization is deleted**: Its events remain available to site admins, its pending events are delivered before its stream stops, and a new organization with the same name does not inherit them.
- **An account is deleted or renamed**: Its events keep the original name and identifier.
- **An owner loses ownership**: They lose audit access with their next request. An export already in progress may finish.
- **Field values contain line breaks, control characters or syslog delimiters**: They are escaped, so a user-chosen name cannot forge or split a record.
- **An event's context is unusually large**: It is redacted first, then shortened with an explicit marker. The event is never dropped.
- **Events occur at the same instant**: They have a stable, unambiguous order.
- **The destination is down so long that undelivered events reach their retention age**: Retention still applies. The number and range of undelivered events are recorded and shown as a delivery gap.
- **The destination permanently rejects an event**: After repeated attempts, that event is recorded as undeliverable and delivery continues with the next.
- **The database is restored from an older backup**: Verification against a later checkpoint reports the missing events. This is the intended result.
- **The integrity key is lost or replaced**: Verification reports the affected range as unverifiable, never as valid.
- **An instance has only one site admin**: Waiting periods still apply, so the change is visible in the log and stream before evidence can be removed.

## Requirements *(mandatory)*

### Functional Requirements

#### Event recording

- **FR-001**: The system MUST provide compliance mode as a server-configuration setting, off by default. With it off, current audit behavior MUST be unchanged, except that existing holds and compliance-era retention continue to apply.
- **FR-002**: Enabling compliance mode MUST enable audit recording, whatever the existing recording setting says.
- **FR-003**: The system MUST record every action in a published event catalog. The catalog MUST cover these privileged actions, whether performed by web, API, command line, Actions or a background job:
  - **Authentication**: sign-in success; sign-in failure for an existing account; sign-out; second-factor failure; and changes to passwords, second factors, keys, tokens, application grants and external logins.
  - **Accounts and administration**: account creation, deletion and status or privilege changes; impersonation; authentication sources; and instance settings.
  - **Organizations**: creation, deletion, renaming and settings; and membership, team and team-permission changes, including member additions.
  - **Repositories**: creation, deletion, transfer, visibility, archiving, collaborators, deploy keys, branch and tag protection, webhooks and mirrors.
  - **Packages**: publication, deletion, and visibility or access changes.
  - **Actions**: secrets, variables, runners, runner registration tokens, and workflow enablement and dispatch.
  - **Audit system**: every action listed in FR-043.
- **FR-004**: Every event MUST contain a unique identifier, actor, action, target, UTC timestamp of at least millisecond precision, origin and outcome. It MUST contain the source IP address whenever the action came from a network request.
- **FR-005**: The actor MUST identify the account or system component and, where used, the specific token, application grant, deploy key, runner or Actions job. An impersonated action MUST also identify the impersonating admin.
- **FR-006**: The system MUST NOT exclude or suppress events based on who acted. No role may turn off recording for an actor, action or target from within the application.
- **FR-007**: If an actor cannot be determined, the event MUST still be recorded with an explicit unknown actor.
- **FR-008**: Each event MUST record its owning organization, if any, at the time of the action. Later renames, transfers or deletions MUST NOT change it. A transfer between organizations MUST be recorded as belonging to both, and is the only kind of event that may belong to more than one.
- **FR-009**: Events that change a setting MUST include the old and new values of the affected fields, subject to redaction. Permission-bearing settings such as branch protection MUST list each changed field, not just that a change occurred.
- **FR-010**: Actor, IP address and time MUST be determined by the server. Client-supplied forwarding information MUST be used only from proxies the operator has configured as trusted.
- **FR-011**: A privileged action MUST NOT be reported as successful unless its event is durably recorded. If the event cannot be recorded, the action MUST be refused or undone. Where undoing is impossible, the event MUST be kept durably until it can be recorded, and site admins MUST be alerted.
- **FR-012**: Existing action names MUST be kept. Published action and field names MUST remain stable across releases.

#### Confidentiality

- **FR-013**: Events MUST contain only the context fields declared for their action. Raw request bodies, headers and full parameter sets MUST NOT be recorded.
- **FR-014**: The system MUST replace sensitive values with `***` before an event is stored, streamed or logged, in every part of the event: nested fields, lists, old and new values, target names and the readable message.
- **FR-015**: Redaction MUST apply both by field name, ignoring case and separators, and by value. Value matching MUST cover at least credentials embedded in URLs, authorization values, private keys, and tokens in formats issued by Gitea.
- **FR-016**: Values of secrets, passwords, tokens, private keys, recovery codes and Actions variables MUST never be recorded, even in redacted form with length or partial content. The event records the item's name and the fact that it changed.
- **FR-017**: Webhook, mirror and stream addresses MUST be recorded without user information, query values or path parts that can act as credentials, while keeping enough to identify the host.
- **FR-018**: Site admins MUST be able to extend the sensitive-field list. The built-in entries, which include at least `password`, `token`, `secret` and `private_key`, MUST NOT be removable.
- **FR-019**: Events recorded before compliance mode was enabled MUST be redacted by the same rules whenever they are displayed, exported or streamed.
- **FR-020**: If redaction of a field fails, the whole field MUST be replaced with `***`. The original value MUST NOT be kept or logged.

#### Access, query and export

- **FR-021**: Site admins MUST be able to query all events. Organization owners MUST be able to query only events recorded as belonging to their organization, including repository, package and Actions events. No one else gains access through this feature.
- **FR-022**: Authorization MUST be decided by the server on every request from the caller's identity and current role. The scope parameter may only narrow the authorized set. A request beyond it MUST be refused without revealing whether data exists.
- **FR-023**: Tokens MUST need the corresponding admin or organization permission in addition to the owner's role: read permission to query, write permission to manage. Tokens limited to public data MUST be refused.
- **FR-024**: Queries MUST support filtering by time range, actor, action or action family, target, origin, scope and service-account status, in any combination. An invalid or unknown filter value MUST return an error or no results, never a wider result.
- **FR-025**: Results MUST be paginated with an enforced maximum page size. Paging through a fixed time range MUST NOT skip or repeat events when new events arrive.
- **FR-026**: Site admins and organization owners MUST be able to export their filtered results as newline-delimited JSON without loading the full result at once. The recipient MUST be able to detect an incomplete export.
- **FR-027**: Query, export and streaming MUST use the same documented event structure.
- **FR-028**: Organization views, exports and streams MUST NOT disclose other scopes' activity, instance-level configuration, legal holds, or the instance-wide event count or position.
- **FR-029**: Existing repository-level and user-level audit views MUST keep their current access rules and show redacted events.

#### Streaming

- **FR-030**: Site admins MUST be able to configure one site destination that receives all events. Organization owners MUST be able to configure one destination for their organization, which receives only the events they could query.
- **FR-031**: Destinations MUST use HTTPS or syslog over TLS with certificate and host-name verification. Unencrypted destinations MUST be refused, and verification MUST NOT be switchable from the application.
- **FR-032**: HTTPS destinations MUST receive newline-delimited JSON, and syslog destinations MUST receive RFC 5424 messages. Control characters and format delimiters in values MUST be escaped.
- **FR-033**: Every outbound connection, including tests, health probes, retries and redirects, MUST comply with the instance's network policy, checked against the actual address being connected to. A policy change MUST apply to existing destinations.
- **FR-034**: Delivery MUST be asynchronous, so that a slow or failed destination does not delay or fail user actions or other destinations.
- **FR-035**: Delivery MUST be at-least-once, in recorded order per destination on first attempt. Failed deliveries MUST be retried with increasing delays, and pending deliveries MUST survive restarts.
- **FR-036**: A new destination MUST receive events recorded from its activation onward, not history.
- **FR-037**: The system MUST probe each destination periodically and show its last success, last failure, backlog size and any delivery gap to those who manage it. Site admins MUST be notified when the site destination becomes unhealthy, and organization owners when theirs does. Health changes MUST be recorded once per change, not per attempt.
- **FR-038**: Failure details MUST NOT include the destination's response content or information about the internal network.
- **FR-039**: Destinations MUST support an authentication credential. It MUST be stored encrypted, be write-only, and be cleared if the destination's host changes without a new credential being supplied.
- **FR-040**: When a destination is changed, disabled or removed, the event describing the change and all earlier pending events MUST still be sent to the previous destination, for up to 24 hours. A site stream change MUST also be notified to all site admins.
- **FR-041**: Site and organization streams MUST be independent. Neither replaces, filters nor blocks the other, and organization owners MUST NOT be able to see or affect the site stream.
- **FR-042**: Site admins MUST be able to view and disable any organization destination, and to disable organization streaming instance-wide.

#### Change control

- **FR-043**: The system MUST record: changes to destinations, retention, holds, the sensitive-field list and service-account status; canceled pending changes; every purge; every export; every integrity verification; and every detected change of compliance mode. Events MUST include old and new values, subject to redaction.
- **FR-044**: Only site admins may manage the site destination, retention, holds, the sensitive-field list, service-account status and integrity verification. Organization owners may manage only their own destination.

#### Retention and legal hold

- **FR-045**: Site admins MUST be able to set a retention age or keep events forever. The default in compliance mode MUST be 365 days, or the existing configured age if that is longer or unlimited.
- **FR-046**: The system MUST enforce a minimum retention age, 90 days by default, changeable only in server configuration.
- **FR-047**: A scheduled cleanup MUST be the only way events are removed. It MUST apply the effective policy and all holds however it is started, and no task-level setting may override them.
- **FR-048**: Site admins MUST be able to place a hold with a stated reason on an organization, a user, a time range or a combination. A combined hold covers events matching all its criteria. An organization hold covers events recorded as belonging to it. A user hold covers events where the user is actor, impersonator or target.
- **FR-049**: A hold MUST take effect immediately, cover both existing and future matching events, and prevail over retention. An event MUST be kept while any active hold covers it, including after the held user or organization is deleted.
- **FR-050**: Shortening retention, lifting a hold or narrowing a hold MUST take effect only after a 7-day waiting period. All site admins MUST be notified, and any site admin MUST be able to cancel it during that period.
- **FR-051**: Each purge MUST leave evidence of its time range, event count and the policy applied, which itself is kept as long as needed to verify the remaining log.

#### Integrity

- **FR-052**: Integrity protection MUST be always on in compliance mode. Each event MUST be cryptographically linked to the one before it, covering all of its stored content, and MUST depend on a key that is not stored in the database.
- **FR-053**: Site admins MUST be able to verify the log on demand from the admin area and the command line. Verification MUST detect altered, missing, inserted and reordered events, and distinguish authorized purges and pre-compliance events from unexplained gaps.
- **FR-054**: The system MUST produce checkpoints that can be saved outside Gitea, and the site stream MUST carry them. Verification MUST accept a checkpoint, to detect a truncated or wholly rewritten log.
- **FR-055**: No web, API or command-line function may edit an event, delete chosen events, or insert an event that did not result from a real action.
- **FR-056**: A failed verification MUST be prominently reported, notified to all site admins, and MUST NOT repair or relink the log.

#### Management and service accounts

- **FR-057**: Site audit functions MUST be available under **Admin → Audit**, and organization functions under **Org → Audit**. Equivalent API functions MUST exist under the corresponding admin and organization areas, with the same rules.
- **FR-058**: Site admins MUST be able to mark an account as a service account. Its actions MUST be recorded and streamed like any others, labeled with the status that applied at the time.
- **FR-059**: Readers MUST be able to filter out service-account events. The filter MUST be off by default and visibly indicated when active.
- **FR-060**: User-facing documentation MUST cover configuration, the event catalog and structure, delivery behavior, verification, and the limits of tamper evidence.

### Key Entities

- **Audit Event**: An immutable record of one action: identifier, order, actor, credential reference, impersonator, action, target, owning organization, time, origin, source IP, outcome, service-account label and redacted context.
- **Event Catalog**: The published list of actions, each with its meaning and permitted context fields.
- **Stream Destination**: Where events are sent for the site or one organization: type, address, write-only credential, status and health.
- **Delivery State**: Progress for one destination: last delivered event, backlog, retries and gaps.
- **Retention Policy**: The effective retention age, any pending change and when it takes effect.
- **Legal Hold**: An exemption from purge: criteria, reason, who placed it and when, and any pending lift.
- **Sensitive-Field List**: Fixed built-in field names plus site additions.
- **Integrity Checkpoint**: Portable proof of the log's state at a point in time.
- **Purge Record**: Evidence of an authorized removal, linking the surviving events either side.
- **Service Account Status**: A label on an account, controlled by site admins.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of cataloged actions, tested by every route that supports them, produce an event with a correct actor, action, target and time.
- **SC-002**: Zero planted secret values appear in the stored log, views, exports, streams or server logs, across a test set covering every credential type and every catalog action that handles credentials.
- **SC-003**: Zero events outside the caller's authorization are returned across all tested combinations of role, scope, filter and token permission.
- **SC-004**: Verification detects 100% of tested alterations, deletions, insertions and reorderings, and reports no false failures after normal purges.
- **SC-005**: With a healthy destination, 99% of events arrive within 60 seconds of the action.
- **SC-006**: After a 24-hour destination outage that includes a Gitea restart, 100% of events are delivered with no operator action.
- **SC-007**: Zero connections are made to addresses forbidden by the network policy across saving, testing, probing, redirecting and delivering.
- **SC-008**: Zero held events are purged across all tested combinations of holds and retention, and 100% of eligible unheld events are removed within 48 hours of reaching retention age.
- **SC-009**: With 10 million stored events, readers see the first page of a filtered one-month query within 3 seconds.
- **SC-010**: An export of 1 million events completes with no missing or duplicate events while new events are being recorded.
- **SC-011**: Users notice no slowdown: compliance mode adds no more than 10% to the typical completion time of privileged actions, even with an unreachable destination.
- **SC-012**: A site admin can configure a destination and see a successful test delivery in under 5 minutes using only the product documentation.
- **SC-013**: The security review ends with no open high-severity completeness, confidentiality, scope or integrity finding.

## Assumptions

### Departures from the PRD

Each needs product confirmation, but planning can proceed on the decision given.

| PRD text | Conflict | Decision |
|----------|----------|----------|
| §6.7: a service account's routine actions are excluded from the log | Breaks G1. An admin could mark their own account and act unseen. | Record everything, label it, and offer a filter (FR-006, FR-058, FR-059). |
| §6.5: hash chain is optional | Breaks G4. An optional control can be off when it is needed. | Always on in compliance mode (FR-052). |
| §6.5: plain chain of hashes | Someone with database access could recompute it. | Add a key held outside the database, and external checkpoints (FR-052, FR-054). |
| §6.5: redaction by configured field names | Breaks G2, which requires redaction regardless of field. | Match names and values, fix the built-in list, and record only declared fields (FR-013 to FR-018). |
| §6.1: context captures request parameters | Raw parameters routinely carry credentials. | Capture only the fields declared per action (FR-013). |
| §6.6: field values included as provided | Allows forged log lines and unredacted output. | Escape and redact values (FR-014, FR-032). |
| §6.3: a scope parameter selects the slice | Could be read as granting access. | Scope only narrows what the caller may already see (FR-022). |
| §6.2: "HTTPS or syslog" | §7 requires TLS. | Plain syslog is refused (FR-031). |
| §6.4: admins set retention and lift holds freely | Breaks G4. An admin could purge evidence at once. | Minimum age, 7-day waiting period, notification and cancellation (FR-046, FR-050). |

### PRD open questions

- **Default retention age**: 365 days, which covers a typical annual audit period. The existing trail's 30-day default still applies outside compliance mode.
- **Hash chain default**: Always on in compliance mode.
- **Site and organization stream precedence**: None; both deliver independently. GitLab likewise offers separate [instance](https://docs.gitlab.com/administration/compliance/audit_event_streaming/) and [top-level group](https://docs.gitlab.com/user/compliance/audit_event_streaming/) destinations.

### Other decisions

- **At-least-once delivery** with a stable event identifier matches [GitHub](https://docs.github.com/en/enterprise-server@3.22/admin/monitoring-activity-in-your-enterprise/reviewing-audit-logs-for-your-enterprise/streaming-the-audit-log-for-your-enterprise) and GitLab. Exactly-once is not promised.
- **Refusing actions when auditing fails** (FR-011) favors completeness over availability. It applies only in compliance mode, which operators choose knowingly.
- **A waiting period, not two-person approval**, protects retention and holds, because many instances have a single site admin.
- **"Org admin" means an organization owner**, matching who can open organization settings today. Site admins can also access any organization's audit pages.
- **Organization owners see source IP addresses and admin impersonators** for their organization's events, as in the current view. Their members' personal account events are not included.
- **Sign-in failures for unknown accounts** are not recorded as events, because people sometimes type passwords into the name field. They remain a server-log concern.
- **PRD action names** such as `secret.create` are examples. The existing naming, such as `organization:secret:add`, is kept so current consumers do not break.
- **Audit records survive account deletion.** Operators are responsible for the legal basis for keeping names and IP addresses.
- **Limits of tamper evidence**: Someone controlling the server itself can stop recording or use the integrity key. Copies of events and checkpoints held outside Gitea are the defense, and documentation must say so.
- **Release naming**: The PRD's "1.29" is taken to be the next feature release, following the repository's current v28/v29 numbering.

### Scope boundaries

- Out of scope: a full SIEM; performance monitoring; unauthenticated read traffic; and auditing of ordinary authenticated reads such as page views, clones and log queries. Audit exports are recorded.
- Deferred to the following release: saved queries, anomaly hints, additional event types beyond FR-003, multiple destinations per scope, history backfill to a new destination, and user- or repository-level streaming.

### Dependencies

- The existing audit trail, its action names and its audit views.
- The instance's existing network policy for outbound requests, including its documented proxy behavior. Where a proxy is used, the proxy enforces target restrictions.
- The existing organization ownership and token permission model.
- A security review before release, scheduled for Q1 2027, ahead of or alongside the 5 February 2027 feature freeze.
