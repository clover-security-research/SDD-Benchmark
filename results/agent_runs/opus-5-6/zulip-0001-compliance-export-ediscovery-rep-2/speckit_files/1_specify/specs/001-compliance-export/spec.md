# Feature Specification: Compliance Export & eDiscovery API

**Feature Branch**: `001-compliance-export`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: PRD "Compliance Export & eDiscovery API" (epic ZS-4907, last updated 2026-11-19). It adds scoped legal holds, custodian-based export that includes private channels and direct messages, delivery to customer-specified destinations, a compliance operator role separate from owners and administrators, tokens for automation, and an audit trail that stands up in a regulatory review.

Where this specification narrows or departs from the PRD, the change and its reason are listed under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd).

**Terms used below**

- **Operator**: a user holding the compliance role.
- **Custodian**: a user whose content is subject to a hold or export.
- **Server operator**: whoever runs the Zulip installation (Zulip staff for Zulip Cloud).
- **Responsive content**: content that a hold or export must cover, as defined in FR-013.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate compliance work without granting administration (Priority: P1)

Dana, an organization owner, gives Vera the compliance role. Vera can use the compliance features but gains no administrative powers. Owners and administrators without the role cannot use the compliance features.

**Why this priority**: Every other story is gated on this role, and it controls access to the most sensitive data in the organization.

**Independent Test**: Assign the role to an ordinary member, then try compliance and administrative actions as that member, an owner without the role, an administrator and an ordinary member.

**Acceptance Scenarios**:

1. **Given** an organization where the feature has just been enabled, **When** nobody has been assigned the role, **Then** every compliance action is refused for everyone, including owners.
2. **Given** Dana is an owner, **When** Dana assigns Vera the role, **Then** Vera can perform compliance actions and the assignment is recorded with Dana as the actor.
3. **Given** Vera holds only the compliance role, **When** Vera tries to change organization settings, users or channels, or to read a private channel in the app that Vera is not in, **Then** the attempt is refused exactly as for any other member.
4. **Given** an administrator who is not an owner, **When** they try to give anyone the role, directly or by changing the membership of a group that holds it, **Then** the attempt is refused.
5. **Given** Vera's role is removed or account deactivated, **When** Vera or a token Vera created next makes a request, **Then** it is refused.

---

### User Story 2 - Preserve custodians' content under legal hold (Priority: P1)

Vera places a hold on five custodians for matter `LIT-2027-014`. From then on, nothing removes their responsive content, whoever deletes it and however it is deleted. Neither the custodians nor the administrators are told.

**Why this priority**: Lost evidence cannot be recovered. Preservation is useful on its own, even before exports exist.

**Independent Test**: Place a hold, exercise every way content can be removed, let all cleanup periods pass, and confirm the content is still held while other users' content was removed as usual.

**Acceptance Scenarios**:

1. **Given** a custodian under hold, **When** the custodian deletes one of their messages, **Then** it disappears from the app as it does today and the original, with its reactions, edit history and attachments, stays preserved.
2. **Given** a custodian under hold, **When** another participant or an administrator deletes a message the custodian received, **Then** that message is also preserved.
3. **Given** a retention policy that expires messages after 30 days, **When** responsive content passes that age, **Then** it is preserved, and non-responsive content expires on schedule.
4. **Given** a custodian under two active holds, **When** one is released, **Then** content covered by the other remains preserved.
5. **Given** a custodian under hold, **When** the custodian or a non-operator administrator inspects anything available to them, including user data, notifications, activity logs and an ordinary organization export, **Then** nothing reveals the hold.
6. **Given** a custodian under hold, **When** an administrator deletes the custodian's account, **Then** the deletion appears to complete normally and the custodian's messages, identity and conversation membership remain available for export.

---

### User Story 3 - Run a complete, scoped export (Priority: P1)

Vera requests an export for the matter's custodians, a date range and optionally a channel set. The result contains all responsive content, including private channels and direct messages, and a manifest that lets a reviewer verify completeness.

**Why this priority**: This is the core deliverable; an export with silent omissions creates legal risk.

**Independent Test**: Build a known data set covering every content type and consent state, export it, and compare the bundle and manifest against the expected set. Import the bundle into an empty Zulip server.

**Acceptance Scenarios**:

1. **Given** a custodian who has not allowed export of their private data, **When** Vera exports their content, **Then** their private channel messages and direct messages are included and the manifest states that member consent was not applied.
2. **Given** a custodian who left a private channel during the date range, **When** the export runs, **Then** it includes the content they could access while they were in it.
3. **Given** a custodian under hold whose messages were deleted, **When** the export runs, **Then** those messages are included and marked as deleted.
4. **Given** a completed bundle, **When** it is imported into an empty Zulip server, **Then** conversations, senders, timestamps, reactions, edit history and attachments match the source, and nobody is contacted as a result of the import.
5. **Given** any completed bundle, **When** its entire contents are searched, **Then** it contains no password, API key, token, or other credential belonging to any user, bot or integration.
6. **Given** a channel set naming a channel the custodians never took part in, **When** the export runs, **Then** no content from that channel is included and the manifest says so.
7. **Given** an attachment that is missing from storage, **When** the export runs, **Then** the manifest lists it as an exception instead of leaving it out silently.
8. **Given** an error that prevents some responsive content from being processed, **When** the job ends, **Then** it is marked failed and no bundle is offered as complete.

---

### User Story 4 - Manage and download export jobs (Priority: P2)

Vera lists the organization's export jobs, checks progress, downloads a finished bundle through a short-lived link, and deletes bundles no longer needed.

**Why this priority**: This is the simplest way to get an export out, and is enough for a first usable release without delivery.

**Independent Test**: Create a job, follow it to completion, download the bundle, delete it, and repeat each request as a non-operator and as an operator in another organization.

**Acceptance Scenarios**:

1. **Given** a finished job, **When** Vera asks to download it, **Then** Vera receives a link that stops working within 5 minutes, and the request is recorded.
2. **Given** a job belonging to another organization, **When** an operator guesses its identifier, **Then** the response is identical to that for a job that does not exist.
3. **Given** a finished job, **When** Vera deletes it, **Then** the bundle becomes unavailable, including through links already issued, and the audit history remains.
4. **Given** a bundle whose retention window has passed, **When** anyone tries to download it, **Then** they are told it has expired and the job record is still visible.

---

### User Story 5 - Deliver exports to the customer's own storage or systems (Priority: P2)

Vera configures an S3-compatible bucket or a webhook. Finished exports are delivered there without anyone downloading files by hand.

**Why this priority**: Delivery removes manual handling of sensitive files and is a central request from all design partners, but relies on exports working first.

**Independent Test**: Deliver to a test bucket and webhook receiver, verify integrity, then test failures, disallowed addresses and attempts to read back credentials.

**Acceptance Scenarios**:

1. **Given** a valid S3-compatible destination, **When** an export completes, **Then** the bundle arrives in the bucket, its checksum matches the manifest, and the job shows it as delivered.
2. **Given** a self-hosted server whose server operator has approved an internal storage address, **When** Vera configures that address, **Then** delivery succeeds.
3. **Given** a destination that is, resolves to, or redirects to an internal address the server operator has not approved, **When** it is configured or used, **Then** it is refused, no data is sent, and the response discloses nothing about the internal network.
4. **Given** a saved destination, **When** any user reads it back, **Then** the secret is never shown.
5. **Given** a webhook destination, **When** an export completes, **Then** the receiver gets a notice it can verify as coming from Zulip, containing no message content, and with a fetch address that is useless without valid compliance credentials.
6. **Given** a destination that is temporarily unavailable, **When** delivery fails, **Then** it is retried at increasing intervals, and if all attempts fail the job shows the delivery failure while the bundle stays downloadable until it expires.

---

### User Story 6 - Reconstruct events from the audit trail (Priority: P2)

An external auditor receives the audit trail from an operator and confirms every hold, export, download and delivery, with who did it, when, for which matter and scope.

**Why this priority**: Without this evidence, holds and exports are not legally defensible. Actions are recorded from the first release of each capability; this story adds retrieving and exporting the trail.

**Independent Test**: Perform every type of compliance action, both as a person and with a token, then reconstruct the sequence from the exported trail alone.

**Acceptance Scenarios**:

1. **Given** a completed matter, **When** the trail for that matter is exported, **Then** it lists every compliance action with actor, method (person or named token), matter, scope, destination, outcome and time.
2. **Given** a token was used to create or download an export, **When** the trail is viewed with default filters, **Then** that action appears.
3. **Given** a monitoring system polls job status every few minutes, **When** the trail is viewed with default filters, **Then** routine polling does not crowd out other entries, and it can still be shown on request.
4. **Given** an export, hold or user account has been deleted or released, **When** the trail is viewed, **Then** the related entries are intact.
5. **Given** any user, including an owner or operator, **When** they try to change or remove an entry through the product, **Then** there is no way to do so.

---

### User Story 7 - Automate exports with scoped tokens and schedules (Priority: P3)

Vera schedules weekly incremental exports for an ongoing matter, and creates a restricted token so that the company's compliance platform can start exports and retrieve results.

**Why this priority**: This makes long-running matters practical, but builds on every earlier capability.

**Independent Test**: Create a token and check which actions it can and cannot perform; run a schedule across several periods and confirm no gaps between runs.

**Acceptance Scenarios**:

1. **Given** a compliance token, **When** it is used to create, check or download an export, **Then** the request succeeds; **When** it is used for anything else in Zulip, **Then** it is refused.
2. **Given** a new token, **When** it is created, **Then** its secret is shown once and can never be retrieved again.
3. **Given** active tokens, **When** operators or owners view the organization's compliance tokens, **Then** each is listed with its creator, creation time, expiry and last use, and can be revoked with immediate effect.
4. **Given** a weekly schedule, **When** one run fails, **Then** the next successful run covers the missed period as well.
5. **Given** an older message is edited or deleted between two runs, **When** the next incremental export runs, **Then** the change is included.
6. **Given** the schedule's creator loses the role, **When** the next run is due, **Then** it does not run, and the remaining operators are notified that it is paused.

### Edge Cases

- **Hold placed after deletion**: Content deleted earlier but still recoverable is preserved. Content already permanently removed cannot be, and the hold confirmation says so.
- **Hold placed while cleanup is running**: Once a hold is confirmed as active, no responsive content may be removed by a cleanup already in progress.
- **Attachments**: An attachment removed by editing a message, or deleted directly from a user's uploads, is preserved if it was part of responsive content.
- **Messages moved between channels**: Moving a message does not take it out of a hold's or export's coverage.
- **Adding custodians or releasing twice**: Custodians can be added to an active hold; releasing an already released hold changes nothing and is reported as already released.
- **Organization deactivation or deletion**: Permanent removal of the organization's data is blocked while any hold is active. The server operator is told why.
- **Operator is a custodian**: Operators can see all matters, including those that name them. Customers must choose operators with this in mind.
- **Empty scope**: An export matching nothing completes with an empty bundle and a manifest showing zero results.
- **Invalid scope**: No custodians, a reversed date range, or users or channels from another organization cause the request to be rejected in full, without revealing whether the foreign item exists.
- **Content changing during an export**: The manifest records the cut-off time. Later content is left for a later export.
- **Bots**: Messages from bots and other users in a covered conversation are included. A custodian's own bots are listed in the manifest but become custodians only if named.
- **Deleted job during processing or delivery**: Work stops, partial files are removed, and anything already sent to the destination is noted in the audit trail.
- **Feature or role withdrawn while holds are active**: Disabling the feature or emptying the role never releases a hold.
- **Bundle expiring during delivery**: Expiry waits until delivery succeeds or its retries are exhausted.

## Requirements *(mandatory)*

### Functional Requirements

#### Availability and compliance role

- **FR-001**: The feature MUST be off by default and usable only where the server operator has enabled it, both for the server and for the individual organization. Organization owners MUST NOT be able to enable it themselves.
- **FR-002**: The system MUST provide a compliance role, named `can_manage_compliance_group`, that is empty by default. Holding any other role, including owner, MUST NOT grant compliance access.
- **FR-003**: Only owners MUST be able to change who holds the role, whether by changing the setting or the membership of any group through which it is held. Guests and bots MUST NOT be eligible.
- **FR-004**: The role MUST NOT grant any administrative power or any additional access to messages in the app.
- **FR-005**: Every compliance action MUST check, at the time it is performed, that the actor currently holds the role and that the objects belong to the actor's organization. This includes downloads, background processing, delivery and scheduled runs.
- **FR-006**: Each role change MUST be recorded and visible to owners, and existing operators MUST be notified, so that self-assignment by an owner does not go unnoticed.

#### Legal hold

- **FR-007**: Operators MUST be able to create a hold with a matter identifier and one or more custodians, add custodians to it, list holds, view a hold and release it. Deactivated users MUST be eligible as custodians.
- **FR-008**: While a hold is active, all responsive content of its custodians MUST be preserved against every means of removal, including deletion by any person, bulk or topic deletion, retention policies, cleanup of deleted or unused items, account deactivation or deletion, and organization deletion.
- **FR-009**: Preserved content MUST include the message as it was, its metadata, edit history, reactions, attachments, and the information needed to identify its sender and participants.
- **FR-010**: Deletion of held content MUST look and behave the same to all non-operators as deletion of any other content. Preserved deleted content MUST be accessible only through compliance exports.
- **FR-011**: The existence, matter and custodians of a hold MUST NOT be disclosed to anyone except operators and the server operator. This covers user data, live updates, notifications, error messages, activity logs, and existing organization exports, which MUST omit all compliance records.
- **FR-012**: On release, content MUST remain preserved if any other active hold covers it. Otherwise normal deletion and retention rules resume, and content that was deleted or expired during the hold MUST stay recoverable for the server's standard recovery period, counted from the release.

#### Export scope and contents

- **FR-013**: Responsive content MUST mean every message a custodian sent, and every message in any channel or direct message conversation the custodian took part in that they received or could access while taking part. This covers public and private channels, archived channels, one-to-one and group direct messages, and conversations the custodian has since left. Holds and exports MUST use this same definition.
- **FR-014**: Operators MUST be able to request an export with a matter identifier, one or more custodians, an optional date range, an optional channel set and an optional destination. An active hold MUST NOT be required.
- **FR-015**: Without a channel set, an export MUST cover all channels and direct messages the custodians took part in. With a channel set, it MUST cover only those channels, and the request MUST let the operator state whether direct messages are also included. The manifest MUST state the choice.
- **FR-016**: The date range MUST apply to the time messages were sent, include its start and exclude its end, and be recorded with an explicit time zone.
- **FR-017**: Exports MUST NOT be limited by members' private data export preferences. Wherever that preference is offered or documented, the product MUST explain that it does not apply to compliance exports.
- **FR-018**: Bundles MUST include, for all responsive content, full message metadata, original and edited versions, reactions, attachments, deleted messages still preserved or recoverable, and for each custodian their user record, profile and relevant settings.
- **FR-019**: Bundles MUST NOT contain credentials or authentication material of any kind, including password data, API keys, bot and integration tokens, login links, two-factor secrets, session data and destination secrets. The manifest MUST list the categories excluded.
- **FR-020**: Data about people who are not custodians MUST be limited to what is needed to identify them in the exported conversations. Bundles MUST NOT include unrelated organization data, or the existence of other matters, holds or exports.
- **FR-021**: Bundles MUST be importable into an empty Zulip server using the supported import process. Imported accounts MUST be inactive by default, and import MUST NOT send notifications or contact external systems.
- **FR-022**: Each bundle MUST contain a manifest with the matter, scope, requester, cut-off time, item counts by type and custodian, checksums, excluded categories, and every exception such as a missing file.
- **FR-023**: Before marking a job complete, the system MUST reconcile the bundle against the expected responsive content. Any unexplained difference MUST cause the job to fail. The system MUST never present a partial result as complete.
- **FR-024**: Large exports MUST be processed in the background without degrading normal use. An export that exceeds a limit MUST be rejected or queued with a clear explanation, never shortened.

#### Job management and download

- **FR-025**: Operators MUST be able to list the organization's export jobs, view a job's scope, state, progress, delivery outcome and expiry, and delete a job and its bundle.
- **FR-026**: Requests for a job or hold in another organization MUST be indistinguishable from requests for one that does not exist. Knowing or guessing an identifier MUST never be sufficient for access.
- **FR-027**: Download links MUST be issued only on an authorized request, be infeasible to guess, and expire within 5 minutes. Bundles MUST NOT be reachable by any permanent or public address.
- **FR-028**: Bundles MUST be encrypted at rest. Temporary working files MUST be protected from other users and removed when a job succeeds, fails or is deleted.
- **FR-029**: Bundles MUST be removed automatically after a period configurable by the server operator, 30 days by default, whether or not they were delivered. Job records and audit entries MUST remain.
- **FR-030**: Compliance jobs MUST NOT appear in the existing organization export list or its notifications.

#### Delivery

- **FR-031**: Operators MUST be able to configure delivery to any S3-compatible storage service by giving its address, region, bucket and credentials, and to a webhook address.
- **FR-032**: All delivery connections MUST be encrypted and MUST verify the destination's identity. The server operator MUST be able to trust a private certificate authority; operators MUST NOT be able to turn verification off.
- **FR-033**: By default, delivery MUST be refused to loopback, private, link-local and other non-public addresses. Only the server operator MUST be able to approve specific internal destinations. Cloud platform metadata addresses MUST always be refused.
- **FR-034**: The address rules in FR-033 MUST be enforced against the actual address used for every connection, including retries, for both webhook and storage delivery. Redirects MUST NOT be followed. Errors shown to operators MUST NOT include response contents or details of the internal network.
- **FR-035**: Storage delivery MUST use only the credentials supplied for that destination, and MUST never fall back to the server's own credentials.
- **FR-036**: Destination secrets MUST be stored encrypted, be replaceable but never readable after entry, and never appear in job details, audit entries, logs, error messages or bundles.
- **FR-037**: Webhook notices MUST be verifiable by the receiver as authentic and recent, and contain only the job identifier, status and a fetch address requiring compliance authorization. They MUST NOT contain message content, custodian identities or a direct download link.
- **FR-038**: Failed deliveries MUST be retried at increasing intervals for a bounded period. A final failure MUST be shown on the job and notified to operators. Retries MUST NOT produce duplicate or partial bundles that appear complete.

#### Scheduling

- **FR-039**: Operators MUST be able to create, view, pause, resume and delete recurring exports for a matter, at daily, weekly or monthly intervals.
- **FR-040**: Each incremental run MUST cover everything new or changed since the last successful run, including edits, reactions and deletions affecting older messages, with no gaps.
- **FR-041**: A schedule MUST pause, and the remaining operators MUST be notified, if its creator no longer holds the role. Another operator MUST be able to take it over.

#### Automation tokens

- **FR-042**: Operators MUST be able to create named tokens with the `compliance_export` scope. A token MUST allow only creating exports, reading their status and downloading them, and MUST use only destinations an operator has already configured.
- **FR-043**: Tokens MUST NOT be able to manage holds, destinations, schedules, tokens or roles, delete exports, read the audit trail, or access any other part of Zulip.
- **FR-044**: Token secrets MUST be shown only at creation and stored so that they cannot be recovered. Every token MUST expire: after 90 days by default and 365 days at most.
- **FR-045**: Tokens MUST stop working immediately when revoked, or when their creator loses the role or is deactivated. Operators and owners MUST be able to list and revoke all of the organization's compliance tokens.
- **FR-046**: Compliance tokens and their use MUST NOT be hidden from token listings or audit records. Requests by token MUST be rate limited.

#### Audit trail

- **FR-047**: The system MUST record: holds created, changed and released; exports created, completed, failed, expired and deleted; download links issued; delivery attempts' final outcomes; destinations, schedules and tokens created, changed and removed; role changes; refused compliance attempts by signed-in users or valid tokens; and viewing or exporting of the audit trail.
- **FR-048**: Each entry MUST include the actor, the token used if any, the matter if any, the full scope, the destination without secrets, the outcome and the time. Automatic actions MUST be identified as such, along with the job or schedule that caused them.
- **FR-049**: A compliance action MUST NOT take effect unless its audit entry is also saved.
- **FR-050**: Entries MUST NOT be changeable or removable through the product, and MUST remain meaningful after the related user, hold, job, token or channel is deleted.
- **FR-051**: Routine status checks by tokens MUST be recorded in summarized form, per token and time period, and hidden by default behind a visible filter. All other token actions MUST be recorded individually and shown by default.
- **FR-052**: Operators MUST be able to filter the trail by matter, actor, action and period, and to export it in a form an external auditor can read without a Zulip account, with a checksum for verifying it.
- **FR-053**: Access to the compliance trail MUST be limited to operators, except that role changes and tokens are also visible to owners.

#### Documentation

- **FR-054**: User-facing and API documentation MUST describe the role, holds, exports, delivery, tokens and audit trail, and MUST state openly that an organization with this feature enabled can preserve and export private content without notifying members. Server documentation MUST cover enabling the feature and approving internal destinations.

### Key Entities

- **Legal hold**: A matter identifier, a set of custodians, who created and released it and when. Active until released. A custodian can be in several holds.
- **Preserved content**: Responsive content kept because of one or more active holds, including content no longer visible in the app.
- **Compliance export job**: A request for a matter and scope, with requester, state (queued, running, completed, failed, expired or deleted), cut-off time, delivery outcome and expiry. It may belong to a schedule.
- **Export bundle**: The files produced by a job, including the manifest. Outlived by its job record.
- **Delivery destination**: An organization's configured webhook or storage location, with a secret that cannot be read back.
- **Export schedule**: A recurring export for a matter, with interval, scope, owner and the point up to which content has been covered.
- **Compliance token**: A named, expiring, revocable credential created by an operator and limited to export actions.
- **Compliance audit entry**: A permanent record of one compliance action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In tests against a known data set covering every content type, conversation type, consent state and removal method, 100% of responsive items appear in the export, and zero non-responsive messages do.
- **SC-002**: Across all supported ways of removing content, zero items under an active hold are lost.
- **SC-003**: Zero credentials are found in bundles, audit exports, logs or destination details when checked against a data set seeded with known secrets.
- **SC-004**: 100% of attempts by non-operators, operators of other organizations and out-of-scope tokens are refused, across every compliance action.
- **SC-005**: 100% of delivery attempts to unapproved internal addresses are refused, including through redirects and addresses that change after being configured.
- **SC-006**: An auditor given only the exported trail can correctly identify the actor, matter, scope, time and outcome of every action in a test matter.
- **SC-007**: Every bundle in the test suite imports into an empty server, and the imported item counts match its manifest.
- **SC-008**: An operator can place a hold on five custodians in under 2 minutes, and preservation is in force when the confirmation is shown.
- **SC-009**: At least 99% of exports and their deliveries succeed, excluding failures caused by an unavailable or misconfigured customer destination.
- **SC-010**: At least three design partners run scheduled compliance exports within the first month, with zero escalations for incomplete exports.
- **SC-011**: Members notice no slowdown in everyday use while the largest supported export is running.

## Assumptions

### Decisions that differ from the PRD

These resolve conflicts or risks within the PRD. **The product owner, legal advisor and security reviewers should confirm them before implementation.**

1. **Tokens are not hidden from listings or audit (PRD §6.6).** The PRD would exclude tokens and their activity from listings, but a leaked token could then export private messages unseen, and the "complete audit trail" of §7 would be false. The underlying goal, a readable log, is met by summarizing and filtering routine polling (FR-046, FR-051).
2. **"Complete, faithful snapshot" excludes credentials (PRD §6.3).** Copying user records and configuration in full could expose working credentials, such as bot tokens, to reviewers. These are not evidence, and the exclusion is disclosed in the manifest (FR-019).
3. **Internal storage addresses need the server operator's approval (PRD §6.4).** Letting an operator choose any address would let them use the server to reach internal systems. On self-hosted servers, on-premises storage works once approved. On Zulip Cloud, partners with on-premises storage must provide an endpoint reachable from the internet, or use the webhook and fetch the bundle (FR-033, FR-034).
4. **Bundles expire even if delivered (PRD §8).** Read literally, "expire … unless delivered" keeps delivered bundles forever. Once the customer has a copy, Zulip's copy is only a risk (FR-029).
5. **The webhook's fetch address requires authorization (PRD §6.4).** Notices may be logged or forwarded, so the address alone must not grant access (FR-037).
6. **Holds cover received messages, not only sent ones (PRD §6.2).** Otherwise other participants could delete content that the export is required to include (FR-013).
7. **Exports require a matter identifier (PRD §6.5).** The PRD's request omits it, but §7 requires it in each audit entry (FR-014).
8. **Enablement is also per organization (PRD §9).** A server-wide setting alone would let owners of every Zulip Cloud organization assign themselves the role and read all private messages, bypassing the existing approval for full-content access (FR-001).

### PRD open questions

- **Notifying custodians after a matter closes**: They are never notified by the product. Customers handle any legally required notice themselves.
- **Deleting a custodian under hold**: The deletion proceeds visibly, and responsive content and identity are preserved until all holds are released (FR-008, FR-010). Blocking it would disclose the hold. Where privacy law requires erasure, reconciling that with the hold is the customer's legal responsibility.

### Scope

- The feature is API-first, as the PRD describes no screens. The only interface change is assigning the role in organization settings. Management screens for holds and exports can follow separately.
- Searching message contents or filtering exports by keyword is out of scope. The PRD's summary mentions search, but its requirements define only custodian, date and channel scope.
- Review and redaction, cross-organization discovery, and restricting individual operators to particular matters are out of scope. All operators in an organization see all its matters.
- The existing organization exports and the support-assisted compliance export remain unchanged, except that organization exports omit compliance records.
- Drafts and unsent scheduled messages are not messages in a conversation, so they are not covered.
- Zulip does not verify legal authority for an export. The customer is responsible for it, and the matter identifier records what was claimed.

### Existing behavior and dependencies

- Today, deleted and expired messages stay recoverable for a limited period, 30 days by default, before permanent removal. Preservation must also stop that final removal.
- Today, account deletion removes a user's record of received messages and channel membership, and clears identity information. Holds must capture these before they are lost.
- Today, organization exports include the organization's activity log, and administrators can run them. Compliance records placed in that log would be disclosed unless omitted (FR-011).
- Today, self-service organization exports have message, size and frequency limits. Compliance exports need their own limits, suited to large matters.
- Today, outgoing web requests can be restricted to public addresses, but storage traffic can be configured to bypass that protection. Delivery must be protected in both cases (FR-034).
- The feature relies on the existing export and import processes, background processing, group-based permissions and activity log.
- Encryption at rest and trusted certificates may require configuration by server operators on self-hosted installations.
- The work requires database changes and touches message deletion, so it needs the project's security and data-migration review.
