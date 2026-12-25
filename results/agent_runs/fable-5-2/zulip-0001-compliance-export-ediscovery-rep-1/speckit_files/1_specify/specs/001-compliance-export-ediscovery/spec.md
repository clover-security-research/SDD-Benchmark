# Feature Specification: Compliance Export & eDiscovery API

**Feature Branch**: `001-compliance-export-ediscovery`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Compliance Export & eDiscovery API (epic ZS-4907, targeting Zulip Server 15.0 / Zulip Cloud Q1 2027). Add a compliance operator role narrower than organization owner, legal holds on named custodians, scoped eDiscovery exports (by custodian, date range, and channel set, including private channels and direct messages, not gated on per-member consent), programmatic delivery to a customer destination (webhook callback or S3-compatible bucket, on demand or scheduled), export job management and download, a scoped automation token, and a complete audit trail of every compliance action."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Owner delegates compliance work without granting administration (Priority: P1)

Dana, an organization owner at a regulated company, designates Vera as a
compliance operator. Vera can then reach the compliance features (holds,
exports, delivery, compliance audit trail) but gains no other administrative
power: she cannot change organization settings, manage users, or manage
channels. Nobody who lacks the compliance role, including administrators who
were not given it, can reach the compliance features.

**Why this priority**: Every other capability in this feature is reached
through this role. It is also the main safeguard: the role unlocks access to
private conversations across the organization, so who holds it, and who can
grant it, has to be correct before anything else is built.

**Independent Test**: An owner adds a non-administrator user to the compliance
role; that user can list compliance export jobs (an empty list) and is refused
when trying any administrator-only action; a user without the role, including
an administrator, is refused when listing compliance export jobs.

**Acceptance Scenarios**:

1. **Given** a new organization, **When** nobody has changed the compliance role, **Then** the role has no members and every compliance request from every user is refused.
2. **Given** Dana is an owner and Vera is an ordinary member, **When** Dana adds Vera to the compliance role, **Then** Vera can use the compliance features and the change is recorded in the audit trail with Dana as the actor.
3. **Given** Vera holds only the compliance role, **When** she attempts to change an organization setting, deactivate a user, or archive a channel, **Then** each attempt is refused.
4. **Given** an administrator who is not an owner, **When** they attempt to change who holds the compliance role, **Then** the attempt is refused.
5. **Given** Vera has the compliance role, **When** Dana removes her from it or her account is deactivated, **Then** Vera's next compliance request is refused, and so is any request made with an automation token she minted.
6. **Given** the compliance feature is switched off for the server, **When** any user, including a compliance operator, makes a compliance request, **Then** it is refused and no compliance work is started.

---

### User Story 2 - Operator runs a complete, scoped export and retrieves it (Priority: P1)

Vera creates an export for five custodians covering a date range. The export
contains every in-scope message those custodians took part in, including
private channels and direct messages, whether or not the custodians ever
consented to private data export. Vera watches the job's status, and when it
completes she requests a short-lived download link and retrieves the bundle.
Her reviewers can load the bundle into a clean Zulip instance and see the
conversations as they appeared in production.

**Why this priority**: This is the core value of the feature. A complete and
faithful export that an operator can retrieve is useful on its own, before
holds, delivery, or automation exist.

**Independent Test**: In an organization with public channels, private
channels, and direct messages, create an export for two custodians and a date
range; confirm the bundle contains exactly the in-scope conversations,
contains no credentials, and imports into a clean instance.

**Acceptance Scenarios**:

1. **Given** custodians who never consented to private data export, **When** Vera exports them, **Then** their private channel messages and direct messages in range are included.
2. **Given** an export with a date range, **When** it completes, **Then** every included message was sent inside the range and no in-scope message inside the range is missing.
3. **Given** an export with a channel set, **When** it completes, **Then** only messages from the listed channels that the custodians participated in are included, and direct messages are included only if the request asked for them.
4. **Given** a private channel that none of the named custodians ever participated in, **When** Vera lists it in the channel set, **Then** none of its content appears in the bundle and the job's result states that the channel was out of scope.
5. **Given** a completed export, **When** the bundle is inspected, **Then** it contains messages with their metadata, reactions, edit history, and attachments, and the custodians' user records and settings, and it contains no passwords, password hashes, API keys, tokens, or other credentials for any user, bot, or integration.
6. **Given** a completed export, **When** the bundle is imported into a clean instance, **Then** the import succeeds and the in-scope conversations are readable there.
7. **Given** a completed export, **When** Vera requests a download, **Then** she receives a link that works only for that bundle and stops working within minutes, and the request is recorded in the audit trail.
8. **Given** a job that belongs to a different organization, **When** Vera requests its status, download, or deletion by its id, **Then** she gets the same response as for an id that does not exist.
9. **Given** an export request naming a user or channel that is not in Vera's organization, **When** she submits it, **Then** the whole request is rejected and no job is created.
10. **Given** an export fails partway, **When** Vera checks the job, **Then** its status is failed with a reason, and no partial bundle is offered for download or delivery as if it were complete.
11. **Given** a completed export, **When** Vera deletes the job, **Then** the bundle can no longer be downloaded or delivered, existing download links for it stop working, and the audit record of the export remains.

---

### User Story 3 - Operator places and releases a legal hold (Priority: P2)

Vera places a hold on five custodians for matter `LIT-2027-014`. While the
hold is active, their content stays available for export even if someone
deletes it or a retention policy would have expired it. The custodians see
nothing different. When the matter closes, Vera releases the hold and normal
deletion and retention resume.

**Why this priority**: Preservation is what makes later exports defensible,
but an export of content that still exists is already valuable without it.

**Independent Test**: Place a hold on a custodian, delete one of their
messages and let a retention policy expire another, then run an export and
confirm both messages are in the bundle; release the hold and confirm
retention removes expired content again.

**Acceptance Scenarios**:

1. **Given** a custodian under an active hold, **When** they or a moderator delete one of the custodian's messages, **Then** the message disappears for end users exactly as it does today, and it remains available to compliance exports.
2. **Given** a custodian under an active hold, **When** a retention policy would expire their messages, **Then** the content is not permanently removed and remains available to compliance exports.
3. **Given** a custodian under an active hold, **When** one of their messages is edited, **Then** the earlier versions remain available to compliance exports.
4. **Given** a user who is not under any hold, **When** their messages are deleted or expire, **Then** deletion and retention behave exactly as they do today.
5. **Given** a custodian under two holds, **When** one hold is released, **Then** their content stays preserved until the other is released too.
6. **Given** a custodian under an active hold, **When** they use any part of the product or its API, **Then** nothing they can see or request reveals that a hold exists, and the same is true for every user outside the compliance role.
7. **Given** a custodian under an active hold, **When** their account is deactivated or deleted, **Then** their held content stays preserved until every hold naming them is released.
8. **Given** a hold has been released, **When** time passes, **Then** content that was kept only because of the hold becomes subject to normal deletion and retention again, and no notification is sent to the custodians.
9. **Given** a user without the compliance role, **When** they attempt to place, view, or release a hold, **Then** the attempt is refused.

---

### User Story 4 - Operator has exports delivered automatically (Priority: P2)

Vera configures an export to be delivered to her company's review platform:
either pushed to an S3-compatible bucket at an endpoint her company runs, or
announced with a completion notice sent to an HTTPS address. For an ongoing
matter she sets a weekly schedule, and each run delivers what is new since the
previous run.

**Why this priority**: Delivery removes manual handling of sensitive bundles
and is what design partners need for ongoing matters, but it depends on
exports existing first.

**Independent Test**: Configure an export with bucket delivery to a test
object store and confirm the bundle arrives; configure another with a
completion notice and confirm the notice arrives and can be verified;
configure a destination that points at the server's own internal network and
confirm it is rejected.

**Acceptance Scenarios**:

1. **Given** an export with bucket delivery configured, **When** the export completes, **Then** the bundle is uploaded to the configured bucket and the job shows it as delivered.
2. **Given** an export with a completion notice configured, **When** the export completes, **Then** a notice is sent to the configured HTTPS address that identifies the job and where an authorized operator can fetch it, and the receiver can verify the notice came from the Zulip server.
3. **Given** a completion notice has been received by a third party, **When** someone without compliance credentials uses the information in the notice, **Then** they cannot obtain the bundle.
4. **Given** a delivery destination that is not HTTPS, or that resolves to a loopback, link-local, private, or otherwise internal address that the server operator has not explicitly allowed, **When** Vera submits it, **Then** it is rejected and no connection is made to it.
5. **Given** a destination that was valid when configured, **When** at delivery time it resolves to an address that is not allowed, or redirects to one, **Then** the delivery is not made and the job records a delivery failure.
6. **Given** a delivery attempt fails, **When** the cause is temporary, **Then** it is retried with increasing delays up to a limit, after which the job is marked as delivery failed and the bundle remains available for download.
7. **Given** a delivery fails, **When** Vera reads the failure reason, **Then** it tells her the category of failure and does not reproduce content returned by the destination.
8. **Given** a destination with credentials has been saved, **When** anyone reads the job, lists jobs, or reads the audit trail, **Then** the credentials are never shown; only the destination's address and bucket are.
9. **Given** a weekly scheduled export, **When** each run happens, **Then** it covers the period since the previous successful run, produces its own job and audit records, and is delivered to the configured destination.
10. **Given** a scheduled export whose creator has lost the compliance role or been deactivated, **When** the next run is due, **Then** it does not run, and the schedule is shown as suspended until a current compliance operator takes it over or deletes it.

---

### User Story 5 - Auditor confirms what happened (Priority: P2)

Months later an external auditor asks what was held and exported. A
compliance operator or owner pulls the compliance audit trail. It shows every
hold placed and released, every export created, delivered, downloaded, and
deleted, each with who did it, when, for which matter, with what scope, and to
what destination. Activity by automation tokens appears there too.

**Why this priority**: The audit trail is what makes the rest defensible. It
is recorded as part of each action from the first story onward; this story is
about it being complete and retrievable.

**Independent Test**: Perform one of each compliance action, some
interactively and some with an automation token, then retrieve the audit trail
and confirm each action appears exactly once with actor, time, matter, scope,
and destination, and with no credentials.

**Acceptance Scenarios**:

1. **Given** each kind of compliance action has been performed, **When** the audit trail is retrieved, **Then** each action appears with the acting operator, timestamp, matter reference where one applies, scope (custodians, date range, channels), and delivery destination where one applies.
2. **Given** an action performed with an automation token, **When** the audit trail is retrieved, **Then** the action appears, attributed to the operator who minted the token and marked as performed by that token.
3. **Given** a request that was refused because the requester lacked the compliance role, **When** the audit trail is retrieved, **Then** the refused attempt to export or download is recorded.
4. **Given** an export job has been deleted, **When** the audit trail is retrieved, **Then** the records of its creation, any delivery and download, and its deletion are all still present.
5. **Given** a compliance operator, **When** they attempt to alter or remove an audit record through any compliance feature, **Then** there is no way to do so.
6. **Given** a user who is neither a compliance operator nor an owner, **When** they request the compliance audit trail, **Then** the request is refused.

---

### User Story 6 - External system drives compliance work with a scoped token (Priority: P3)

Vera's company runs its compliance workflow from a governance platform. Vera
mints a token limited to compliance export work and gives it to that platform,
which then creates exports and polls their status. The token can do nothing
else, shows up wherever the organization's credentials are listed, and stops
working when Vera revokes it or loses her role.

**Why this priority**: Automation is a convenience layered on a workflow that
already works interactively.

**Independent Test**: Mint a token, use it to create an export and read its
status, confirm it is refused for a non-compliance request, revoke it and
confirm it is refused for everything.

**Acceptance Scenarios**:

1. **Given** Vera is a compliance operator, **When** she mints a compliance export token, **Then** the token value is shown to her once, and the minting is recorded in the audit trail.
2. **Given** a valid token, **When** it is used for export job management, **Then** the request succeeds with the same rules that apply to Vera herself.
3. **Given** a valid token, **When** it is used for anything outside export job management (reading messages, changing settings, placing or releasing holds, minting tokens), **Then** the request is refused.
4. **Given** a token exists, **When** an owner or compliance operator lists the organization's compliance tokens, **Then** the token appears with who minted it, when, when it was last used, and when it expires; its value is not shown.
5. **Given** a token, **When** Vera or an owner revokes it, or it reaches its expiry, or Vera loses the compliance role or is deactivated, **Then** every later request with it is refused.
6. **Given** an external system polls job status every few minutes with a token, **When** the audit trail is retrieved, **Then** it is not filled with one record per poll, and every export created, bundle downloaded, and job deleted by that token is still recorded.

---

### Edge Cases

- A compliance operator is named as a custodian in a hold or export, including
  one they create themselves: allowed, and recorded like any other action, so
  an auditor can see it.
- A hold or export names a custodian who is deactivated: allowed; departed
  employees are common custodians.
- A hold or export names a bot or a system account shared across
  organizations: organization bots are allowed as custodians; accounts that do
  not belong to the organization are rejected.
- The same custodian list contains duplicates, or the custodian list is empty:
  duplicates are collapsed; an empty list is rejected.
- A date range whose start is after its end, or which lies entirely in the
  future: rejected.
- An export whose scope matches no messages: completes successfully with an
  empty bundle, and says so.
- A message is deleted by an end user before any hold is placed and has
  already been permanently removed: it cannot be recovered; a hold only
  preserves content that still exists when it is placed.
- A message was deleted before the hold but has not yet been permanently
  removed: the hold preserves it from that point.
- A channel in scope is renamed, archived, or changes from public to private
  during or after the range: it is still exported, identified as it currently
  is.
- A custodian was in a private channel for only part of the range: the export
  covers the channel content the custodian could access.
- A hold is released while an export of its custodians is running: the export
  finishes against the content available when it started.
- An export job is deleted while it is running or being delivered: the work
  stops, nothing further is delivered, and any partial bundle is removed.
- The compliance feature is switched off while holds are active: holds keep
  preserving content; nothing can be created, exported, delivered, or
  downloaded until it is switched on again.
- A bundle reaches its expiry while a delivery retry is pending: the retry is
  abandoned and the job is marked as delivery failed and expired.
- Many exports are requested at once: jobs beyond the organization's
  concurrency limit wait in line rather than degrading the service for other
  users.
- The destination bucket rejects the upload for size or permission reasons:
  treated as a permanent delivery failure with a clear category, without
  retrying indefinitely.
- An organization is deactivated or scheduled for deletion while holds are
  active: out of scope for this feature; existing organization deletion rules
  apply and are documented as taking precedence.

## Requirements *(mandatory)*

### Functional Requirements

**Compliance operator role**

- **FR-001**: The system MUST provide an organization-level compliance role, separate from the owner, administrator, and moderator roles, whose membership is empty by default.
- **FR-002**: Only organization owners MUST be able to change who holds the compliance role, and it MUST NOT be assignable to guests or to groups that include everyone in the organization or anyone on the internet.
- **FR-003**: Every compliance capability in this specification MUST be refused to anyone who does not currently hold the compliance role, regardless of their other roles, except where a requirement names owners explicitly.
- **FR-004**: Holding the compliance role MUST NOT grant any other administrative capability, and MUST NOT grant the ability to read other users' content through any means other than a compliance export.
- **FR-005**: Authorization MUST be checked on every request and at the start of every background run; losing the role or being deactivated MUST take effect immediately, including for automation tokens and schedules the user created.
- **FR-006**: All compliance capabilities MUST be unavailable when the server-level compliance setting is off, which is its default.
- **FR-007**: Every compliance object (hold, export job, schedule, destination, token) MUST belong to exactly one organization, and MUST be invisible and unreachable from any other organization. A request for an object in another organization MUST be indistinguishable from a request for one that does not exist.

**Legal hold**

- **FR-008**: Compliance operators MUST be able to place a hold that names a matter reference and one or more custodians from their own organization, and to release it.
- **FR-009**: While a custodian is under at least one active hold, the messages they sent in any channel or direct message conversation, the messages in direct message conversations they are a participant in, the prior versions of those messages, and their attachments MUST NOT be permanently removed by user deletion, moderator deletion, retention policy, or account deactivation or deletion.
- **FR-010**: Deleting held content MUST look and behave to end users exactly as deletion does today; preservation MUST be visible only through compliance exports.
- **FR-011**: Deletion and retention for users who are not under an active hold MUST be unchanged.
- **FR-012**: The existence of a hold, its matter reference, and its custodians MUST NOT be disclosed to custodians or to anyone outside the compliance role and the organization's owners, whether directly or through any difference in product behavior, API responses, notifications, or error messages.
- **FR-013**: After the last hold naming a custodian is released, content that was kept only because of holds MUST return to normal deletion and retention rules, and custodians MUST NOT be notified.
- **FR-014**: Compliance operators MUST be able to list the organization's holds, active and released, with matter reference, custodians, who placed and released each, and when.

**Export scope and content**

- **FR-015**: Compliance operators MUST be able to create an export defined by a non-empty set of custodians, an optional date range, an optional channel set, an optional matter reference, and an optional delivery configuration.
- **FR-016**: With no channel set, the export MUST cover every channel and direct message conversation the custodians participated in. With a channel set, it MUST cover only the listed channels, and the channel set MUST only ever narrow the scope: a channel no named custodian participated in contributes nothing.
- **FR-017**: The export MUST include in-scope private channel messages and direct messages regardless of whether any user has consented to private data export.
- **FR-018**: The export MUST include every in-scope message with its metadata, reactions, edit history, and attachments, and the custodians' user records and settings, including held content that end users have deleted. It MUST NOT omit in-scope content silently: anything requested that could not be included MUST be listed in the job's result.
- **FR-019**: The export MUST NOT contain passwords, password hashes, API keys, tokens, session data, two-factor secrets, push notification device identifiers, or integration and bot credentials for any account. This takes precedence over completeness.
- **FR-020**: For participants who are not custodians, the export MUST contain only what is needed to attribute their messages in the in-scope conversations, and MUST NOT contain their private settings or their other conversations.
- **FR-021**: The export MUST NOT contain data from any other organization.
- **FR-022**: The bundle MUST be importable into a clean Zulip instance, where the in-scope conversations are readable as they appeared in production; imported users obtain access there through that instance's normal account recovery, not through exported credentials.
- **FR-023**: Every custodian and channel named in a request MUST be validated as belonging to the requester's organization before any work starts, and the request MUST be rejected as a whole otherwise.

**Job management and download**

- **FR-024**: Compliance operators MUST be able to list their organization's export jobs, read one job's status and result, and delete a job together with its bundle.
- **FR-025**: A job MUST report a clear state (waiting, running, completed, failed, delivered, delivery failed, expired, deleted) and, on failure, a reason that does not expose content from other systems.
- **FR-026**: A failed or incomplete export MUST never be offered for download or delivered as if it were complete.
- **FR-027**: Compliance operators MUST be able to request a download link for a completed bundle. The link MUST be valid only for that bundle, be infeasible to guess, and expire within 5 minutes. Job identifiers being predictable MUST NOT make any bundle or job reachable by someone not authorized for it.
- **FR-028**: Deleting a job, or the bundle expiring, MUST make the bundle unobtainable through every route, including download links already issued and pending deliveries.
- **FR-029**: Bundles MUST be stored encrypted and MUST be removed automatically after a retention window that the server operator can configure, 30 days by default.
- **FR-030**: The system MUST limit how many compliance exports an organization can run at once and how often they can be requested, so that compliance work cannot degrade the service for other users.

**Delivery**

- **FR-031**: Compliance operators MUST be able to configure delivery of an export either as a push of the bundle to an S3-compatible bucket at a customer-specified endpoint (endpoint address, region, bucket, and credentials supplied by the customer) or as a completion notice sent to a customer-specified HTTPS address.
- **FR-032**: Delivery destinations MUST use HTTPS with certificate verification. A destination MUST be rejected, and MUST NOT be contacted, if it resolves to a loopback, link-local, private-network, cloud-metadata, or other internal address, unless the server operator has explicitly allowed that destination in server configuration. This check MUST be applied when the destination is saved and again each time a connection is made, including after any redirect.
- **FR-033**: All delivery traffic MUST go through the server's existing protections for outbound requests to user-supplied addresses.
- **FR-034**: Destination credentials MUST be stored protected, MUST be write-only (never returned by any request, shown in any listing, or written to audit records, logs, or error messages), and MUST be removed when the job or schedule that uses them is deleted.
- **FR-035**: Responses from a destination MUST NOT be relayed to the operator; delivery failures MUST be reported only as a category (for example: unreachable, refused, not authorized, not allowed, timed out).
- **FR-036**: A completion notice MUST identify the job and where to fetch it, MUST be verifiable by the receiver as coming from the Zulip server, and MUST NOT contain the bundle, message content, or anything that by itself grants access to the bundle. Fetching the bundle MUST require compliance credentials.
- **FR-037**: Delivery MUST happen in the background after the export completes, MUST retry temporary failures with increasing delays up to a bounded number of attempts, and MUST leave the bundle available for download if delivery finally fails.
- **FR-038**: Compliance operators MUST be able to make an export recurring on a schedule no more frequent than daily. Each run MUST cover the period since the last successful run, be a separate job with its own audit records, and be subject to the same authorization, scope, and destination checks as a one-off export at the time it runs.
- **FR-039**: A schedule MUST be suspended when its creator no longer holds the compliance role or is deactivated, until a current compliance operator takes it over or deletes it.

**Automation token**

- **FR-040**: Compliance operators MUST be able to mint a token restricted to export job management (create, list, read status, request download, delete). The token MUST NOT be usable for any other request, including hold management, token management, and all non-compliance capabilities.
- **FR-041**: A token MUST act with no more authority than the operator who minted it holds at the moment of each request, and MUST stop working when that operator loses the compliance role or is deactivated, when it is revoked by its minter or an owner, or when it expires. Tokens MUST have an expiry, one year at most, 90 days by default.
- **FR-042**: The token value MUST be shown only once at minting and MUST NOT be retrievable afterwards.
- **FR-043**: Tokens MUST appear, without their values, in a listing available to compliance operators and owners showing minter, creation time, last use, and expiry. Tokens MUST NOT be hidden from any listing of the organization's credentials or sessions.
- **FR-044**: Actions performed with a token MUST be recorded in the audit trail exactly as the same actions performed interactively are, attributed to the minting operator and identified as performed by that token.

**Audit trail**

- **FR-045**: The system MUST record, in the organization's audit log, each of: compliance role membership changed; hold placed; hold released; export created; export completed or failed; export delivered or delivery failed; download link issued; job deleted; bundle expired; schedule created, suspended, taken over, or deleted; token minted, revoked, or expired; and requests to create, download, or deliver an export that were refused for lack of authorization.
- **FR-046**: Each record MUST include the acting operator (and token, if any), a timestamp, the matter reference where one applies, the scope (custodians, date range, channels), and the delivery destination's address and bucket where one applies. Records MUST NOT contain credentials or message content.
- **FR-047**: Read-only requests that expose no content (listing jobs, reading job status) MUST NOT each create an audit record, whoever makes them. This is the only reduction of audit volume permitted; no credential type is exempt from auditing.
- **FR-048**: Compliance operators and owners MUST be able to retrieve and export the compliance audit trail for their organization, filtered by time range, matter reference, actor, and action type.
- **FR-049**: No compliance capability MUST allow an audit record to be changed or removed, and deleting a job, hold, schedule, or token MUST leave its audit records intact.

### Key Entities

- **Compliance role**: The organization-level permission that designates who
  may perform compliance work. Held by a set of users chosen by owners; empty
  by default.
- **Legal hold**: A preservation order for one matter. Has a matter reference,
  a set of custodians, who placed it and when, and who released it and when.
  Active from placement until release.
- **Custodian**: A user of the organization whose content is subject to a hold
  or an export. A user is "under hold" while at least one active hold names
  them.
- **Compliance export job**: One request to produce a bundle. Has a scope
  (custodians, optional date range, optional channel set), an optional matter
  reference, an optional delivery configuration, the operator who created it,
  a state, a result summary (including anything out of scope or not
  included), and timestamps.
- **Export bundle**: The stored, encrypted output of a completed job. Has an
  expiry. Reachable only through short-lived download links or delivery.
- **Delivery destination**: Where a bundle or completion notice is sent.
  Either a bucket (endpoint address, region, bucket, write-only credentials)
  or an HTTPS address for notices.
- **Export schedule**: A recurring export definition: a scope, a destination,
  a frequency, an owner, and a state (active or suspended). Produces one job
  per run.
- **Compliance token**: A credential limited to export job management. Has a
  minter, creation time, expiry, last-used time, and a revoked marker.
- **Compliance audit record**: An entry in the organization's audit log for
  one compliance action: actor, token if any, action, time, matter reference,
  scope, and destination.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An owner can give a non-administrator the compliance role in under 2 minutes, and that person can then create their first export without help from an administrator.
- **SC-002**: In verification against organizations with known content, 100% of in-scope messages (public channel, private channel, and direct message, including held content that end users deleted) appear in the export bundle, and 0 out-of-scope messages do.
- **SC-003**: Zero "incomplete export" escalations from legal reviewers at design partners in the first quarter after release.
- **SC-004**: 100% of exported bundles import into a clean instance without manual repair.
- **SC-005**: 0 credentials of any kind are found in any bundle, audit record, job listing, or failure message during security review.
- **SC-006**: 100% of content belonging to custodians under an active hold remains exportable after deletion and after retention expiry, for as long as the hold is active; users not under hold see no change in deletion or retention behavior.
- **SC-007**: At least 99% of exports that complete are delivered to their configured destination without operator intervention.
- **SC-008**: 100% of compliance actions, whether performed interactively or by token, can be matched to exactly one audit record giving actor, time, and scope; an auditor can answer "who exported which custodians, when, and where was it sent" for any matter in under 10 minutes.
- **SC-009**: In security testing, 0 requests by users without the compliance role, by users of another organization, or by revoked or expired tokens obtain any compliance data, and 0 delivery configurations cause the server to connect to an internal address that the server operator has not allowed.
- **SC-010**: At least 3 design partners run scheduled compliance exports in the first month after the feature is made available to them.
- **SC-011**: Running compliance exports causes no noticeable slowdown for other users of the organization.

## Assumptions

**Decisions where this specification departs from or tightens the PRD**

- **Automation tokens are fully audited and listed (PRD §6.6).** The PRD asks
  that `compliance_export` tokens be excluded from the organization's
  active-session and audit listings to reduce noise. This specification does
  not do that. It would leave the credential with the broadest access to
  private content as the only one whose use leaves no trace, and it
  contradicts PRD §7 ("every compliance action ... is written to
  `RealmAuditLog`") and the auditor persona. The stated goal, a readable
  audit log under frequent polling, is met instead by not auditing read-only
  status and list requests for any credential (FR-047) and by filters on the
  audit trail (FR-048). This needs confirmation from the PM and the legal
  advisor.
- **"Complete, faithful snapshot" excludes credentials (PRD §6.3).** "User
  records and associated configuration" is read as profile and settings data,
  not secrets. Passwords, API keys, and similar are never exported (FR-019),
  as in the existing organization export. Re-import does not need them.
- **Non-custodians are exported minimally (PRD §6.3).** People who merely
  took part in an in-scope conversation appear only as far as needed to
  attribute their messages (FR-020).
- **The channel set narrows scope and never widens it (PRD §6.3).** Scope is
  always anchored on the named custodians' participation (FR-016), so the
  channel set cannot be used to export a private channel unrelated to them.
- **Customer-specified endpoints are restricted (PRD §6.4).** "Any
  S3-compatible endpoint" is supported for endpoints reachable over HTTPS at
  non-internal addresses. Endpoints on internal addresses, which a
  self-hosted customer's on-premises object store may be, work only when the
  server operator has explicitly allowed that destination in server
  configuration (FR-032). Without this, a compliance operator could make the
  server connect to its own internal services. On Zulip Cloud, a customer's
  on-premises store must be reachable from the public internet.
- **The completion notice's fetch reference is not self-authorizing (PRD
  §6.4).** The "fetch URL" in the notice points to the job's download
  capability, which requires compliance credentials (FR-036). A link that
  granted access by itself would hand the bundle to whoever receives or
  intercepts the notice.
- **Sequential job ids are not relied on for anything (PRD §6.5).** Access is
  decided by role and organization on every request (FR-007, FR-027).
- **Bundle expiry applies to all bundles (PRD §8).** "Expire after a
  configurable window (default 30 days) unless delivered" is read as: the
  stored copy is removed at the end of the window whether or not it was
  delivered, to limit how long copies of sensitive data exist. An export can
  be run again if needed.

**Resolutions of the PRD's open questions**

- Custodians are never notified, including after a matter closes (FR-013),
  following the legal advisor's guidance.
- When a custodian's account is deactivated or deleted while under hold,
  their held content stays preserved until every hold naming them is released
  (FR-009).

**Other defaults chosen**

- Held content is the custodian's own messages plus the direct message
  conversations they are in, with prior versions and attachments. Other
  people's messages in channels the custodian belongs to are not held; they
  are exported if they still exist.
- A hold preserves only content that still exists when it is placed.
- Owners can read the compliance audit trail and the token listing and can
  revoke tokens, because they are accountable for the organization and
  control the role. Owners cannot run exports or manage holds unless they
  also hold the compliance role.
- An export may carry an optional matter reference so that its audit records
  can be tied to a matter; the PRD lists matter id in audit records but not in
  the export request.
- A participant's channel history is exported to the extent the custodian
  could access it.
- Schedules are defined as part of an export's delivery configuration, run no
  more often than daily, and are removed by deleting them; the PRD does not
  define separate schedule management.
- Download links expire within 5 minutes; tokens default to 90 days and are
  capped at one year; delivery retries are bounded. The server operator may
  tighten these.
- Switching the server-level setting off does not release holds.
- This version is API-only, apart from assigning the compliance role in the
  existing organization permission settings. A review or redaction interface,
  cross-organization discovery, and changes to end-user deletion behavior are
  out of scope, as in the PRD.
- The request shapes in PRD §6.5 are taken as the intended interface. The
  capabilities this specification adds that the PRD does not list (listing
  holds, retrieving the audit trail, listing and revoking tokens, taking over
  a schedule) are to be designed during planning.

**Dependencies**

- The existing organization export and import capability, which is reused for
  producing and loading bundles.
- The existing group-based permission settings, the organization audit log,
  the message retention and deletion system, the background job system, and
  the server's protections for outbound requests to user-supplied addresses.
- Because this feature adds stored data, changes deletion and retention
  behavior, and is security-sensitive, the plan needs review by the Data &
  Retention working group and a security review before implementation.
