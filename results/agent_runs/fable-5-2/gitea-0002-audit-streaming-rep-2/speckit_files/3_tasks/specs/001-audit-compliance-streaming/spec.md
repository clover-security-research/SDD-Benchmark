# Feature Specification: Audit Log & Compliance Streaming

**Feature Branch**: `001-audit-compliance-streaming`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Audit Log & Compliance Streaming (Draft v0.5, target release 1.29) — turn the existing audit trail into a compliance-grade audit system: a complete, queryable record of privileged actions, streamed to an external SIEM, with retention and legal hold, redaction, tamper-evidence, and scoped access for site and organization admins."

## Context

The instance already records security-relevant events in an audit store and shows them in the admin, organization, repository and user settings, with a fixed retention period and a site-wide export. This feature builds on that trail. It adds a richer event context, a query and export interface, streaming to external SIEMs, administrable retention with legal hold, redaction, tamper-evidence, and service-account labelling. Everything new is delivered behind a compliance mode that is off by default; with it off, the instance behaves as it does today.

The PRD's goals (G1–G6) are treated as binding. Where a functional detail in the PRD would defeat a goal, the goal wins and the detail is adjusted; each such adjustment is listed under [Assumptions](#assumptions) as a "PRD reconciliation".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A complete, attributable and confidential record (Priority: P1)

Mina, a security reviewer, needs to be sure that every privileged action on the instance leaves a record saying who did it, with which credential, to what, when and from where, together with what changed, and that the record never contains a secret. Mallory, a privileged insider, must not be able to act without leaving such a record.

**Why this priority**: Every other capability (querying, streaming, retention, integrity) is only as good as the record itself. A log with gaps or leaked credentials fails an audit outright and creates a new liability.

**Independent Test**: With compliance mode on, perform a representative privileged action in each subsystem (authentication, repositories, organizations, packages, actions, administration) as a user, through an access token, and from an automation runner, including actions whose inputs contain secrets. Confirm one event per action with the full set of attributes and no secret value anywhere in it.

**Acceptance Scenarios**:

1. **Given** compliance mode is on, **When** an org owner changes a repository's visibility, **Then** an event is recorded with the actor, the action, the target repository, the time, the source address, and a context showing the old and new visibility.
2. **Given** a user acts through an access token, **When** the action is recorded, **Then** the event identifies both the user and the credential used, without including the credential's value.
3. **Given** an administrator acts on behalf of another user, **When** the action is recorded, **Then** the event identifies both the effective actor and the administrator behind it.
4. **Given** a user creates an automation secret, **When** the event is recorded, **Then** the context shows the secret's name and owner but its value is absent or replaced by `***`.
5. **Given** a request parameter named in the sensitive-field list appears nested inside the context, in any letter case, **When** the event is stored, **Then** its value is `***`.
6. **Given** a credential appears in a field that is not on the sensitive-field list (for example a clone address with an embedded password, or a token pasted into a description), **When** the event is stored, **Then** the credential portion is `***`.
7. **Given** an account flagged as a service account performs a privileged action, **When** the action completes, **Then** an event is recorded exactly as for any other account and is marked as originating from a service account.

---

### User Story 2 - Scoped querying and export (Priority: P1)

Sofia, a site admin, and Dana, working on an auditor's request, need to answer "who did what, when" across the whole instance. Ravi, an org admin, investigates incidents inside his organization and must see his organization's events and nothing else. All three filter by time range, actor, action and target, page through results, and export large result sets for evidence.

**Why this priority**: A record that cannot be queried does not answer an auditor's question, and a query that returns another organization's events is a confidentiality incident. This is the first thing design partners will use.

**Independent Test**: Seed events in two organizations and at instance level. Run the same filters as a site admin and as an owner of one organization, through the management pages and the programmatic interface, and compare the results with the expected slices. Attempt every way of asking for a wider slice as the org owner.

**Acceptance Scenarios**:

1. **Given** events exist for several organizations, **When** a site admin queries without a scope, **Then** events from the whole instance are returned, newest first, in pages.
2. **Given** a site admin sets the scope to one organization, **When** the query runs, **Then** only that organization's events are returned.
3. **Given** Ravi owns organization A only, **When** he queries organization A's audit, **Then** he receives events for organization A and its repositories and no others.
4. **Given** Ravi owns organization A only, **When** he requests the instance scope, or organization B's scope, by any parameter or address, **Then** the request is refused and no event outside organization A is returned.
5. **Given** a signed-in user who is neither a site admin nor an owner of the organization, **When** they request any audit query or export, **Then** the request is refused.
6. **Given** a query with a time range, an actor, an action and a target, **When** it runs, **Then** only events matching all filters are returned.
7. **Given** a query with an unrecognised or malformed filter, **When** it runs, **Then** it is rejected with an explanation instead of returning unfiltered results.
8. **Given** a result set too large for one page, **When** the reader requests an export, **Then** the events arrive as a continuous download with one event per line, restricted to the same slice the reader may query.
9. **Given** compliance mode is off, **When** anyone calls the new query, export or management interfaces, **Then** they are unavailable and the existing audit pages work as before.

---

### User Story 3 - Streaming to the instance SIEM (Priority: P2)

Sofia configures a destination so that every audit event is forwarded to the company SIEM as it occurs. She can see whether delivery is healthy, and trust that temporary outages do not lose events.

**Why this priority**: Streaming is the headline ask from design partners and the external copy is what makes the log trustworthy against local tampering, but it depends on the record (Story 1).

**Independent Test**: Configure a destination pointing at a test collector, perform privileged actions, and confirm the collector receives them in order and in the expected format. Make the collector unavailable, perform more actions, restore it, and confirm nothing is missing.

**Acceptance Scenarios**:

1. **Given** a site admin has configured a secure web destination, **When** privileged actions occur, **Then** the events are delivered to it in batches, one event per line, shortly after they occur.
2. **Given** a site admin has configured a secure syslog destination, **When** privileged actions occur, **Then** each event is delivered as one standard syslog message.
3. **Given** the destination is unreachable, **When** events occur, **Then** delivery is retried with increasing delay, and once the destination recovers all retained events are delivered in their original order.
4. **Given** a destination has been failing, **When** a site admin opens the audit management page, **Then** it shows the destination as unhealthy, the time of the last successful delivery and the size of the backlog.
5. **Given** a destination address that the instance network policy does not allow (for example an internal or loopback address that is not on the allow list), **When** a site admin saves it, **Then** it is rejected and nothing is sent to it.
6. **Given** a destination whose name later resolves to a disallowed address, or which answers with a redirect, **When** a delivery or health probe is attempted, **Then** no connection is made to the disallowed or redirected address and the attempt is reported as failed.
7. **Given** a destination address that does not use an encrypted transport, **When** a site admin saves it, **Then** it is rejected.
8. **Given** a destination is configured with an authentication credential, **When** anyone later views the configuration or the audit events about it, **Then** the credential is never shown.
9. **Given** a site admin changes or removes the destination, **When** the change is saved, **Then** an event recording who changed what is stored and is also delivered to the destination that was in effect before the change.

---

### User Story 4 - Retention and legal hold (Priority: P2)

Sofia sets how long audit events are kept. When legal asks to preserve evidence, she places a hold on an organization, a user, or a time range so that matching events survive cleanup until the hold is lifted. Mallory must not be able to use retention or holds to erase traces.

**Why this priority**: Retention with hold is a named driver for a pilot partner and a standard audit control, and it is the one sanctioned way events leave the store, so it needs the strongest guard rails.

**Independent Test**: Seed events of different ages, set a retention age, place a hold covering some of the old events, run cleanup, and confirm exactly the unheld old events are gone. Lift the hold, run cleanup again, and confirm the rest are purged. Verify each configuration change and each cleanup left its own event.

**Acceptance Scenarios**:

1. **Given** a retention age is set, **When** the cleanup job runs, **Then** events older than that age and not under a hold are purged and newer events remain.
2. **Given** a hold on organization A, **When** cleanup runs, **Then** no event belonging to organization A is purged, whatever its age.
3. **Given** a hold on a user, **When** cleanup runs, **Then** no event in which that user is the actor, the administrator acting on their behalf, or the target is purged.
4. **Given** a hold on a time range, **When** cleanup runs, **Then** no event with a timestamp inside the range is purged.
5. **Given** a hold is lifted, **When** the next cleanup runs, **Then** events it protected become subject to the normal retention age.
6. **Given** a site admin sets, changes or removes the retention age, or places or lifts a hold, **When** the change is saved, **Then** an event records who made the change, the old and new values, and the stated reason for a hold.
7. **Given** a site admin tries to set the retention age below the instance's configured minimum, **When** they save, **Then** the change is refused.
8. **Given** an org admin or ordinary user, **When** they try to view or change retention or holds, **Then** the request is refused.
9. **Given** a cleanup run purges events, **When** it finishes, **Then** an event records the number of events purged and the time range they covered.
10. **Given** any user, including a site admin, **When** they look for a way to edit or delete individual audit events through the pages or the programmatic interface, **Then** none exists.

---

### User Story 5 - Tamper-evidence (Priority: P2)

Mina wants proof the log was not altered. Each event is linked to the one before it so that an edit, an insertion or a silent removal is detectable. A site admin can run a verification on demand and get a clear verdict.

**Why this priority**: "Proof the log wasn't altered" is an explicit partner requirement and a stated goal, but it only has value once events are complete and retained properly.

**Independent Test**: Record a series of events, run verification and get a pass. Then, directly in the underlying storage, alter one event, delete another and insert a forged one; run verification after each and confirm it reports the failure and where it occurred. Run a legitimate retention cleanup and confirm verification still passes.

**Acceptance Scenarios**:

1. **Given** compliance mode is on with default settings, **When** events are recorded, **Then** each carries an integrity value derived from its own content and the preceding event's integrity value.
2. **Given** an unmodified store, **When** a site admin runs verification, **Then** it reports success and the range of events checked.
3. **Given** an event's content was altered outside the application, **When** verification runs, **Then** it reports failure and identifies the first affected event.
4. **Given** an event was removed outside the sanctioned cleanup, or a forged event was inserted, **When** verification runs, **Then** it reports failure and identifies where the sequence breaks.
5. **Given** events were purged by the retention cleanup, **When** verification runs, **Then** the purge is recognised as legitimate and the remaining events verify.
6. **Given** events are streamed, **When** they arrive at the destination, **Then** each includes its integrity value so the external copy can be checked independently of the instance.
7. **Given** user-supplied text containing line breaks or other control characters ends up in an event (for example a repository description), **When** the event is exported or streamed, **Then** it still occupies exactly one line or one message and cannot be mistaken for a second event.

---

### User Story 6 - An organization's own stream (Priority: P3)

Ravi's business unit runs its own SIEM. As org admin he configures a destination for his organization's events only, without site-admin involvement and without gaining any network reach he would not otherwise have.

**Why this priority**: Valuable for larger customers, but the instance-level stream already satisfies the compliance need, and letting a non-site-admin choose an outbound address carries the most risk, so it follows once the site stream is solid.

**Independent Test**: As an org owner, configure a destination to a test collector, generate events in that organization and in another, and confirm the collector receives only the first organization's events while the site destination still receives everything. Try disallowed addresses and confirm they are refused without revealing anything about the internal network.

**Acceptance Scenarios**:

1. **Given** Ravi owns organization A, **When** he configures a destination under the organization's audit settings, **Then** events for organization A and its repositories are forwarded there, and events from anywhere else never are.
2. **Given** both a site destination and an organization destination exist, **When** an event occurs in that organization, **Then** it is delivered to both.
3. **Given** Ravi enters a destination that the instance network policy does not allow, **When** he saves, **Then** it is refused under exactly the same rules as for a site admin, and the message does not reveal whether anything is listening at that address.
4. **Given** an organization destination is failing, **When** Ravi views its health, **Then** he sees a general failure category and timing, and never the content of whatever answered.
5. **Given** Ravi creates, changes or removes the organization destination, **When** the change is saved, **Then** an event is recorded that is visible to both organization and site admins.
6. **Given** a site admin reviews audit settings, **When** they list destinations, **Then** every organization's destination is visible and can be disabled by the site admin.
7. **Given** a member of organization A who is not an owner, **When** they try to view or change the organization's destination, **Then** the request is refused.

---

### User Story 7 - Service accounts without blind spots (Priority: P3)

Sofia flags automation accounts as service accounts so investigators can separate machine activity from human activity when reading the log. Mallory must not be able to use the flag to make an account invisible.

**Why this priority**: It is a usability refinement for noisy instances. The record is complete without it.

**Independent Test**: Flag an account, perform routine and privileged actions with it, and confirm all events exist and are marked. Apply the "human activity only" filter and confirm they are hidden from that view only. Confirm the flag change itself is recorded.

**Acceptance Scenarios**:

1. **Given** a site admin flags or unflags an account as a service account, **When** the change is saved, **Then** an event records who changed the flag on which account.
2. **Given** a flagged account acts, **When** a reader queries without an actor-kind filter, **Then** its events are included and marked as service-account activity.
3. **Given** a reader applies the "human activity only" filter, **When** results are shown, **Then** service-account events are left out and the view states that the filter is active.
4. **Given** a flagged account acts, **When** events are streamed or exported without an explicit filter, **Then** its events are included.
5. **Given** a user who is not a site admin, **When** they try to flag an account, including their own, **Then** the request is refused.

---

### Edge Cases

- **Recording failure**: if an event cannot be written, the privileged action still completes, as it does today, and the failure is reported prominently to operators. This is an accepted limitation; see Assumptions.
- **Long outage of a destination**: events purged by retention before the destination recovers cannot be delivered. The backlog and the gap are visible in the destination's health, and a gap is recorded as an event when delivery resumes past it.
- **Duplicates at the destination**: after a retry the destination may receive an event twice. Each event carries a stable identifier so the receiver can de-duplicate.
- **Renamed or deleted actors and targets**: events keep the name recorded at the time and remain queryable by the stable identity; deleting a user, organization or repository does not delete its events.
- **Repository moved between owners**: an event belongs to the organization that owned the repository when the event occurred; earlier events do not become visible to the new owner.
- **User who loses org ownership**: access to the organization's audit and stream settings ends immediately, including for exports in progress.
- **Hold on a deleted user or organization**: the hold keeps protecting matching events until lifted.
- **Overlapping holds**: an event is protected while at least one hold covers it.
- **Shortening retention**: events older than the new age are purged at the next cleanup unless held; the change is recorded and streamed before that cleanup runs.
- **Sensitive-field list edits**: additions apply to events recorded afterwards; already stored events are not rewritten.
- **Very large context**: context is capped in size; when the cap is reached the event is still recorded and marked as truncated.
- **Turning compliance mode or the integrity chain off and on again**: the interruption is recorded and verification reports the period without integrity coverage instead of passing silently.
- **Removing a destination that has a backlog**: undelivered events remain in the store and are not delivered; the removal event is still sent to the outgoing destination where possible.

## Requirements *(mandatory)*

### Functional Requirements

**Event model and completeness**

- **FR-001**: With compliance mode on, the system MUST record an event for every privileged action in the authentication, repository, organization, package, actions and administration subsystems, including every change to audit configuration itself.
- **FR-002**: Each event MUST record the actor, the kind of actor (user, token-authenticated user, automation runner, system), the credential used where one applies (by identifier, never by value), any administrator acting on the actor's behalf, the action, the target, the timestamp, the source address when the action arrived over the network, and a context object.
- **FR-003**: The context MUST show what changed: the old and new values of affected settings and the relevant parameters of the request. Only parameters relevant to the action are captured; raw request bodies, headers and cookies are never captured wholesale.
- **FR-004**: No actor, account type or action MAY be exempted from recording by any setting available in the application. Service accounts are recorded like every other actor.
- **FR-005**: Events MUST be written to an append-only store. No page or programmatic interface may modify or delete an individual event, for any user including site admins. Events leave the store only through the retention cleanup (FR-030).
- **FR-006**: Each event MUST carry a stable unique identifier and a position in the recording order.

**Confidentiality and redaction**

- **FR-007**: Secret values (passwords, tokens, keys, automation secrets, client secrets, recovery codes, destination credentials) MUST NOT be placed into an event's context at the point of capture; the event records that the value was set or changed, not the value.
- **FR-008**: Before an event is stored, streamed, displayed or exported, the value of every context field whose name matches the sensitive-field list MUST be replaced with `***`. Matching MUST be case-insensitive, apply at any nesting depth, and cover names that contain a listed term (for example `new_password`, `client_secret`).
- **FR-009**: Independently of field names, values that have the form of a credential MUST be redacted wherever they appear in an event, including free-text fields and the human-readable message: at minimum the instance's own token formats, authorization header values, private key blocks, and the credential part of addresses.
- **FR-010**: The sensitive-field list MUST have a built-in baseline (at least `password`, `passwd`, `token`, `secret`, `private_key`, `authorization`, `cookie`, `credential`) that cannot be removed or emptied. Site admins MAY add entries; only site admins may manage the list; every change MUST be recorded as an event.
- **FR-011**: Redaction MUST happen once, before storage, so that every reader, export and stream sees the same redacted event and no unredacted copy exists anywhere in the audit system.

**Access and querying**

- **FR-012**: Site admins MUST be able to query all events. Owners of an organization MUST be able to query the events belonging to that organization, defined as events whose target is the organization or a repository it owned at the time of the event. Nobody else is granted access by this feature.
- **FR-013**: The slice a reader may see MUST be determined on the server from the reader's verified permissions. The scope parameter may narrow a site admin's results to one organization or to instance-level events; it MUST NOT widen anyone's results. A request for a scope the reader is not authorized for MUST be refused, not answered with a reduced or empty result.
- **FR-014**: Queries MUST support filtering by time range, actor, action (single action or action family), target and actor kind, in any combination, and return results in pages with a stable order and a bounded page size.
- **FR-015**: Unrecognised or malformed filters MUST cause the query to be rejected.
- **FR-016**: Readers MUST be able to export the full result of a query as newline-delimited JSON delivered as a stream, subject to the same authorization and scope rules as querying.
- **FR-017**: Programmatic access MUST require a credential that carries the corresponding administrative permission; read-only credentials MUST NOT be able to change audit configuration.
- **FR-018**: Each export, and each run of integrity verification, MUST itself be recorded as an event.
- **FR-019**: Query and management interfaces MUST be offered both as pages (site: Admin → Audit; organization: Org → Audit) and programmatically (site: under `/admin/audit/…`; organization: under `/orgs/{org}/audit/…`).

**Streaming**

- **FR-020**: A site admin MUST be able to configure, test, change, disable and remove an instance stream destination that receives every event. An organization owner MUST be able to do the same for an organization destination that receives only that organization's events (as defined in FR-012).
- **FR-021**: A destination consists of an address, a transport (HTTPS, or syslog over TLS) and an optional authentication credential. Addresses using an unencrypted transport MUST be rejected. Certificate validation MUST NOT be possible to turn off from the application.
- **FR-022**: Every outbound connection made for streaming, including health probes and connection tests, MUST comply with the instance's outbound network policy regardless of who configured the destination. The policy MUST be enforced when the destination is saved and again on every connection against the address actually connected to. Redirects MUST NOT be followed.
- **FR-023**: Destination credentials MUST be stored protected, MUST be write-only (never returned or displayed after saving) and MUST NOT appear in events, logs or error messages. They MUST only ever be sent to the destination they were configured for.
- **FR-024**: Events MUST be forwarded as they occur, in batches, in recording order per destination, with at-least-once delivery. Failed deliveries MUST be retried with increasing delay, and delivery MUST resume after a restart from the last confirmed event.
- **FR-025**: When both a site and an organization destination apply to an event, it MUST be delivered to both; neither replaces nor suppresses the other. Streams MUST always carry the complete slice; no filter may drop events from a stream.
- **FR-026**: The system MUST probe each destination periodically and show, to those who may manage it, its health, last successful delivery, backlog size and the general category of the last failure. Information shown to organization owners MUST NOT include response content or details that reveal what exists on the instance's internal network.
- **FR-027**: Creating, changing, disabling or removing a destination MUST be recorded as an event visible to site admins (and to the organization's owners for an organization destination). When an existing destination is changed or removed, that event MUST also be sent to the outgoing destination before the change takes effect, on a best-effort basis.
- **FR-028**: Site admins MUST be able to list all organization destinations and disable any of them.

**Retention and legal hold**

- **FR-029**: A site admin MUST be able to set the retention age for audit events, including "keep forever". The age MUST NOT be settable below a minimum defined in the instance's deployment configuration, which cannot be changed from the application.
- **FR-030**: A scheduled cleanup job MUST purge events older than the retention age, except events covered by an active legal hold and except as needed to keep the remaining events verifiable (FR-038). Each run that purges events MUST record an event stating how many were purged and the time range they covered.
- **FR-031**: A site admin MUST be able to place a legal hold defined by an organization, a user, a time range, or a combination of these, with a mandatory reason or case reference. Only site admins may view, place or lift holds.
- **FR-032**: While a hold is active, every event it covers MUST be exempt from purge. A user hold covers events where the user is the actor, the administrator acting on behalf of the actor, or the target. An organization hold covers the organization's events as defined in FR-012.
- **FR-033**: A site admin MUST be able to lift a hold; events it protected then follow the normal retention age from the next cleanup.
- **FR-034**: Every change to the retention age and every placement or lifting of a hold MUST be recorded as an event with the actor, old and new values and reason, and MUST be stored and queued for streaming before the change can affect any cleanup run.

**Integrity**

- **FR-035**: The system MUST maintain an integrity chain over events in which each event's integrity value covers its own content and the preceding event's integrity value. The chain is on by default whenever compliance mode is on. It can be turned off only in the instance's deployment configuration, not from the application.
- **FR-036**: A site admin MUST be able to run verification on demand, from the administration pages and from the server's command-line administration tool. Verification MUST report success with the range covered, or failure with the first event at which an alteration, a missing event or an inserted event is detected.
- **FR-037**: Each event's integrity value MUST be included when the event is exported or streamed, so that a copy held outside the instance can be verified and compared independently.
- **FR-038**: Sanctioned purges MUST leave the remaining events verifiable and MUST be distinguishable by verification from unsanctioned removal.
- **FR-039**: Periods during which the chain was not maintained MUST be recorded and reported by verification as unverified, not as passing.

**Format**

- **FR-040**: For query results, exports and HTTPS destinations, each event MUST serialize to exactly one line of JSON. For syslog destinations, each event MUST serialize to exactly one RFC 5424 message.
- **FR-041**: Field values MUST be carried faithfully after redaction, but encoded for the output format so that no value, whatever characters it contains, can end a record early, start a new record, or add or alter fields of the record.
- **FR-042**: The same event MUST have the same content and field names wherever it is read: page, query, export or stream.

**Service accounts**

- **FR-043**: A site admin MUST be able to flag and unflag an account as a service account. Nobody else may do so. Each change MUST be recorded as an event.
- **FR-044**: Events from service accounts MUST be marked as such, and readers MUST be able to filter views, queries and exports by actor kind (for example "human activity only"). The filter is off by default, and views MUST indicate when it is active.

**Rollout and change control**

- **FR-045**: All capabilities in this specification MUST be gated by the instance setting `[audit] COMPLIANCE`, default `false`. With it off, the new interfaces are unavailable and existing audit behaviour is unchanged.
- **FR-046**: Events recorded before compliance mode was turned on MUST remain readable through the new query and export interfaces, and are reported by verification as predating integrity coverage.
- **FR-047**: Operators MUST be able to observe events recorded per day, delivery success per destination, query and export usage, and how many events are covered by holds.

### Key Entities

- **Audit event**: one privileged action. Has an identifier and position, actor and actor kind, credential identifier, optional administrator acting on behalf, action, target and the organization it belongs to (if any), timestamp, source address, context (what changed, redacted), service-account marker, truncation marker and integrity value. Immutable once recorded.
- **Stream destination**: where events are forwarded. Belongs to the instance or to one organization. Has an address, transport, protected credential, enabled state, delivery position, health and last-failure category.
- **Retention policy**: the single instance-wide retention age, bounded below by a deployment-configured minimum.
- **Legal hold**: a site-admin instruction exempting events from purge. Has a scope (organization, user, time range, or combination), a reason, who placed it and when, and who lifted it and when.
- **Sensitive-field list**: the built-in baseline plus site-admin additions that drive name-based redaction.
- **Integrity chain**: the linkage across events and the markers left by sanctioned purges and by periods without coverage, which together let verification tell legitimate history from tampering.
- **Service-account flag**: an attribute of an account, set by a site admin, used to label and filter its events.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For a catalogue of privileged actions covering all six subsystems, 100% produce exactly one event with actor, action, target and time, whether performed by a person, a token, a runner or a service account.
- **SC-002**: In a test corpus of events built from inputs seeded with credentials in listed fields, unlisted fields, nested structures and free text, zero credentials are present in the store, in query results, in exports or at stream destinations.
- **SC-003**: In access testing, an organization owner retrieves zero events from outside their organization across every query, export and stream path, and every attempt to request a wider scope is refused.
- **SC-004**: Every alteration, removal or insertion of an event made outside the application in testing is detected by verification, with the first affected event identified, and zero sanctioned purges are reported as tampering.
- **SC-005**: Under normal conditions 99% of events reach a healthy destination within 60 seconds of the action; after a destination outage of up to 24 hours, 100% of retained events are delivered, in order, once it recovers.
- **SC-006**: Zero streaming connections, including probes and tests, are made to addresses the instance network policy disallows, across a test set of internal, loopback, redirecting and re-resolving destinations.
- **SC-007**: Zero events covered by an active hold are purged, and 100% of retention, hold, destination, sensitive-field and service-account-flag changes have a corresponding event.
- **SC-008**: An investigator can find all actions by a given actor in a given week on an instance with ten million events and see the first page of results in under 3 seconds.
- **SC-009**: A site admin can set up and confirm a working stream destination in under 5 minutes without consulting documentation beyond the on-page help.
- **SC-010**: With compliance mode off, behaviour and performance of the instance are indistinguishable from the previous release.
- **SC-011**: The scheduled security review reports zero completeness, confidentiality, scope or integrity findings against this specification.

## Assumptions

**PRD reconciliations** (a functional detail in the PRD conflicted with a stated goal; the goal was followed)

- **Service accounts are labelled, not excluded** (PRD 6.7 vs G1). The PRD asks that a service account's routine actions be excluded from the log; G1 forbids silently excluding any actor, and the flag would give a privileged insider a way to act without trace. Events are always recorded and marked; "focus on human activity" is met by a reader-side filter (FR-004, FR-043, FR-044).
- **Redaction is not only a configurable field-name list** (PRD 6.5 vs G2). G2 requires redaction regardless of which field carries the value, so the spec adds exclusion at capture, value-pattern redaction and a baseline list that cannot be emptied (FR-007 to FR-011).
- **The scope parameter narrows, never selects** (PRD 6.3 vs G3). The reader's slice comes from their permissions on the server; the parameter only narrows a site admin's view (FR-013).
- **The integrity chain is on by default in compliance mode** (PRD 6.5 and open question vs G4). It remains optional only in the sense that an operator can turn it off in deployment configuration, and gaps are reported (FR-035, FR-039).
- **Retention has a floor that administrators cannot lower in the application** (PRD 6.4 vs G4), so retention cannot be used to erase recent activity. Changes are recorded and queued for streaming before they take effect (FR-029, FR-034).
- **Organization-chosen destinations are bound by the instance network policy** (PRD 6.2 vs G6), as are probes, with no redirects and limited error detail (FR-022, FR-026).
- **"Field values are included as provided" means faithful but encoded** (PRD 6.6 vs G2 and G4). Values are redacted first and then encoded so they cannot break or forge records (FR-041).
- **Only encrypted transports are accepted** (PRD 6.2 says "HTTPS or syslog"; PRD 7 says TLS). Plain syslog is rejected (FR-021).

**Decisions on the PRD's open questions**

- **Default retention age**: 365 days when compliance mode is on, a common expectation for SOC 2 and ISO 27001 evidence. The deployment-configured minimum defaults to 90 days. With compliance mode off, the existing 30-day default is unchanged.
- **Hash chain default**: on (see above).
- **Per-org versus site streaming precedence**: no precedence; both destinations receive the event (FR-025).

**Other assumptions**

- Compliance mode builds on the existing audit recording and requires it to be enabled; existing audit pages for repositories and users remain as they are and are not extended by this feature.
- "Org admin" means an owner of the organization. No new compliance-reader role is introduced in 1.29; Dana works as a site admin or organization owner, or with a credential issued by one.
- One instance destination and one destination per organization in 1.29. Multiple destinations per scope can follow later.
- Organization owners manage only their destination and read their events. Retention, holds, the sensitive-field list and service-account flags are site-admin only, and holds are not visible to organization owners.
- The service-account flag may build on the existing bot account type; whether it is the same attribute is a planning decision.
- The instance's existing outbound network policy (the allow list and egress mode already applied to webhooks) is the policy streaming must respect. If the instance routes outbound traffic through a proxy, restricting proxied targets remains the proxy's responsibility, as today.
- If recording an event fails, the action still completes and the failure is reported to operators, as today. Blocking privileged actions when the audit store is unavailable was judged too disruptive for 1.29; this should be confirmed in the security review.
- Tamper-evidence means detection, not prevention: someone with direct access to the underlying storage can still alter it, and the chain together with the external streamed copy is what exposes this. Protecting the storage and host is the operator's responsibility.
- Delivery is at-least-once; receivers de-duplicate by event identifier.
- Viewing individual pages of the audit log is not itself recorded; exports and verification runs are.
- Out of scope, per the PRD: SIEM functionality (search, correlation, alerting), performance monitoring, auditing of unauthenticated read traffic, and the 1.30 items (more event types, saved queries, anomaly hints).
- The security review scheduled for Q1 will validate the completeness catalogue and the redaction test corpus referenced in the success criteria.
