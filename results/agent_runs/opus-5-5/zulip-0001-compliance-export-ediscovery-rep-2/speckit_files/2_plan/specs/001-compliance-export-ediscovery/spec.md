# Feature Specification: Compliance Export & eDiscovery

**Feature Branch**: `001-compliance-export-ediscovery`

**Created**: 2026-11-26

**Status**: Draft

**Input**: User description: "PRD: Compliance Export & eDiscovery API (epic ZS-4907). Lets a designated compliance team, separate from organization owners and administrators, place legal holds on custodians, run scoped and complete eDiscovery exports that include private channels and direct messages, deliver those exports to customer-controlled destinations on demand or on a schedule, and keep a complete audit trail of every compliance action. Targets Zulip Server 15.0 / Zulip Cloud Q1 2027."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Grant the compliance operator role without administrator powers (Priority: P1)

Dana, an organization owner, makes Vera a compliance operator. Vera can then use the compliance features (legal holds, compliance exports, delivery destinations, automation tokens, the compliance audit trail), but she cannot change organization settings, users, or channels. Dana does not have to run discovery herself.

**Why this priority**: Every other story depends on this permission. Separation of duties is a compliance requirement in its own right for every design partner.

**Independent Test**: An owner adds a regular member to the compliance operator group. Confirm that the member can open the compliance features and is refused every administrator-only action. Confirm that the change appears in the audit trail.

**Acceptance Scenarios**:

1. **Given** a new organization, **When** anyone looks at the compliance operator group, **Then** it is empty and no one, including owners and administrators, can use compliance features until an owner assigns members.
2. **Given** Dana is an owner, **When** she adds Vera (a regular member) to the compliance operator group, **Then** Vera can use compliance features, and the change is recorded with Dana as the actor.
3. **Given** Vera is a compliance operator who is not an administrator, **When** she tries to change an organization setting, deactivate a user, or edit a channel, **Then** the action is refused just as it would be for any other non-administrator.
4. **Given** Vera is a compliance operator, **When** she tries to change who belongs to the compliance operator group, **Then** the change is refused. Only owners can change that group.
5. **Given** an administrator who is not an owner and not a compliance operator, **When** they try to use any compliance feature, **Then** access is refused.

---

### User Story 2 - Place and release a legal hold on custodians (Priority: P1)

Vera opens matter `LIT-2027-014` and places a legal hold on five custodians. While the hold is active, nothing those custodians sent, and none of the direct message conversations they belong to, can be permanently removed. This holds whether the removal comes from the user deleting a message, an administrator deleting it, the retention policy expiring it, or cleanup of previously deleted data. Users still see deletions behave as they always have. Custodians are never told about the hold. When the matter closes, Vera releases the hold, and normal retention and deletion resume for that content.

**Why this priority**: Preservation must start as soon as a matter opens. Content lost before an export runs cannot be recovered, and that loss creates spoliation risk.

**Independent Test**: Place a hold on a user. Have that user delete one of their messages, and let a short retention policy expire another. Run the cleanup that normally removes deleted data permanently. Confirm that both messages still exist in preserved form and can be exported. Confirm that the custodian sees nothing different. Release the hold and confirm that normal cleanup then removes the content.

**Acceptance Scenarios**:

1. **Given** Vera is a compliance operator, **When** she creates a hold with a matter identifier and five custodians, **Then** the hold becomes active and the action is recorded in the audit trail with actor, matter, and custodians.
2. **Given** a custodian under an active hold, **When** the custodian or an administrator deletes one of the custodian's messages, **Then** the message disappears from the conversation as usual but its content, metadata, edit history, reactions, and attachments are kept and stay available to compliance exports.
3. **Given** a custodian under an active hold and a retention policy that would expire their messages, **When** retention processing runs, **Then** held messages are not permanently removed. Messages from users who are not under hold are processed as usual.
4. **Given** a custodian under an active hold, **When** the custodian views their own profile, settings, or any other part of the product, **Then** nothing tells them that a hold exists.
5. **Given** a custodian under two active holds for different matters, **When** one hold is released, **Then** the content stays preserved because the other hold is still active.
6. **Given** an active hold, **When** Vera releases it, **Then** the release is recorded and the custodian's content follows normal retention and deletion again. Content that was due for removal during the hold becomes eligible for removal from that point on.

---

### User Story 3 - Run a scoped, complete eDiscovery export (Priority: P1)

Vera creates an export for the five custodians, with a date range, either across all their conversations or limited to a chosen set of channels. The export contains everything in scope, including private channels and direct messages, whether or not the custodians ever consented to having their private data exported. Each in-scope message includes its full metadata, edit history, reactions, and attachments, along with the custodians' user records. The bundle can be loaded into a clean Zulip server so that reviewers can see the conversations as they appeared.

**Why this priority**: Complete, faithful exports are the core value of the feature. A legal reviewer who finds silent omissions rejects the export.

**Independent Test**: Seed a realm in which a custodian, who has not consented to private data export, has public channel, private channel, direct message, and group direct message traffic. That traffic should include edits, reactions, attachments, and one message deleted while under hold. Export that custodian for a date range. Verify that every in-range message is present with full fidelity and that nothing out of range is included. Then import the bundle into an empty server and confirm that the conversations display correctly.

**Acceptance Scenarios**:

1. **Given** a custodian who never consented to private data export, **When** Vera exports that custodian, **Then** the export includes their private channel messages and direct messages, and the export record states that it was produced under compliance authority rather than consent.
2. **Given** an export with a date range, **When** it completes, **Then** it contains every in-scope message sent within that range, including messages deleted but preserved under hold, and no messages from outside the range.
3. **Given** an export limited to a channel set, **When** it completes, **Then** only messages in those channels are included, and direct messages are included only if the scope explicitly asks for them.
4. **Given** an export with no channel set, **When** it completes, **Then** it covers every channel (public or private) in which a custodian sent or received messages in the range, plus every direct message and group direct message conversation that a custodian belongs to.
5. **Given** a completed export, **When** it is imported into a clean server, **Then** reviewers can see the in-scope conversations, authors, timestamps, edit history, reactions, and attachments as they appeared at export time.
6. **Given** a completed export, **When** its contents are inspected, **Then** it contains no authentication secrets: no passwords or password hashes, API keys, two-factor secrets or backup codes, single sign-on tokens, session data, or stored delivery credentials.
7. **Given** a completed export, **When** Vera views the job, **Then** she sees a manifest listing counts of messages, conversations, attachments, and users, and any item that could not be included, with the reason. Nothing is omitted silently.
8. **Given** an export is running, **When** an unrecoverable error occurs, **Then** the job is marked as failed with a reason. It is never presented as complete.

---

### User Story 4 - Deliver exports to a customer-controlled destination, once or on a schedule (Priority: P2)

Vera sets an export to be delivered automatically to her firm's review platform, using either a webhook callback or an upload to an S3-compatible bucket. The bucket can be one the customer hosts themselves, such as MinIO. For an ongoing matter, she schedules weekly incremental exports so that nobody has to download bundles by hand.

**Why this priority**: Design partners need delivery to adopt the feature at scale, but on-demand export and download (Story 3) already provide value without it.

**Independent Test**: Configure an S3-compatible destination on a test object store, and separately a webhook endpoint. Run a one-off export and confirm that the bundle arrives in the bucket and that the webhook receives a completion notice. Configure a weekly schedule, advance time, and confirm that each run delivers only content new since the previous successful run.

**Acceptance Scenarios**:

1. **Given** Vera supplies an S3-compatible endpoint, bucket, region, and credentials, **When** the export completes, **Then** the bundle is uploaded to that bucket in the background, and the delivery is recorded with the destination (credentials excluded).
2. **Given** Vera supplies an HTTPS webhook address, **When** the export completes, **Then** the address receives a completion notice with the job identifier, status, manifest summary, and a way to fetch the bundle that requires authorization or expires quickly. The notice contains no message content and no long-lived credentials.
3. **Given** a destination that is temporarily unreachable, **When** delivery fails, **Then** it is retried with increasing delays for up to 24 hours. If delivery still fails, the job is marked as delivery failed, the failure is recorded, and the bundle can still be downloaded.
4. **Given** a destination address that is not HTTPS, or that resolves to a loopback, link-local, private-network, or cloud-metadata address the server administrator has not explicitly allowed, **When** Vera saves the destination or delivery is attempted, **Then** the destination is rejected with a clear error and no connection is made.
5. **Given** stored destination credentials, **When** anyone views the export job, the destination, the audit trail, or server logs, **Then** the credentials are never shown. They can only be replaced.
6. **Given** a weekly schedule for a matter, **When** each scheduled run happens, **Then** it exports content created or changed since the previous successful run, including newly preserved deletions, and delivers it to the configured destination.

---

### User Story 5 - Manage export jobs and download bundles (Priority: P2)

Vera lists her organization's compliance export jobs, checks their status, downloads a completed bundle through a short-lived link, and deletes jobs she no longer needs.

**Why this priority**: Job management supports Stories 3 and 4 and is required in order to operate the feature.

**Independent Test**: Create several jobs, then list them, view their status, download one, and delete one. Confirm that each action is recorded, and that users without the role and users from other organizations cannot see or download the jobs.

**Acceptance Scenarios**:

1. **Given** several jobs in Vera's organization, **When** she lists jobs, **Then** she sees all of the organization's compliance jobs with their state, scope summary, creator, and creation time, and no jobs from other organizations.
2. **Given** a completed job, **When** Vera requests a download, **Then** she receives a link that expires within 15 minutes and works only for that bundle, and the download request is recorded.
3. **Given** a job identifier that belongs to another organization or does not exist, **When** anyone requests its status, download, or deletion, **Then** the response is the same "not found" in both cases, revealing nothing about whether the job exists.
4. **Given** a user who is not a compliance operator (including owners and administrators who are not in the group), **When** they request any job endpoint for their own organization, **Then** access is refused.
5. **Given** a completed job, **When** Vera deletes it, **Then** the bundle is permanently removed from storage, the job is marked deleted, and the deletion is recorded. The audit history of the job stays.
6. **Given** a bundle older than the retention window (30 days by default), **When** the window passes, **Then** the bundle is removed automatically and the expiry is recorded.

---

### User Story 6 - Automate with a scoped compliance token (Priority: P3)

Vera creates a long-lived token limited to compliance export activity so that the firm's SIEM or GRC platform can create exports, poll status, and download bundles without using her personal credentials.

**Why this priority**: Automation is valuable for mature customers, but every workflow can be done without it.

**Independent Test**: Mint a compliance token, then use it to create an export, poll its status, and download the bundle. Confirm that the same token is refused for any non-compliance action. Confirm that its use appears in the audit trail and that it stops working once revoked.

**Acceptance Scenarios**:

1. **Given** Vera is a compliance operator, **When** she mints a compliance token, **Then** the token can only reach compliance endpoints. It cannot read or send messages through regular endpoints or change any settings.
2. **Given** a compliance token, **When** its owner leaves the compliance operator group, is deactivated, or revokes the token, **Then** the token stops working immediately.
3. **Given** a SIEM polling every few minutes with a compliance token, **When** the auditor reviews the audit trail, **Then** every state-changing or data-accessing action made with the token (create, download, delete, hold changes) appears with the token and its owner as the actor. Routine read-only status polling is summarized rather than recorded one entry per request, and auditors can filter it out without it being hidden.
4. **Given** compliance tokens exist, **When** an owner or the token's creator views active sessions and tokens for the organization, **Then** the compliance tokens are listed and can be revoked.

---

### User Story 7 - Review and export the compliance audit trail (Priority: P2)

An external auditor, working through a compliance operator or owner, retrieves the compliance audit trail months later. It shows who placed and released each hold, who created, delivered, downloaded, and deleted each export, the scope of each, and when each action happened.

**Why this priority**: The audit trail is what makes the rest of the feature legally defensible.

**Independent Test**: Perform one of each compliance action, retrieve the trail filtered to compliance events, and confirm that each entry has the actor, matter, scope, destination (no credentials), and timestamp. Confirm that the trail can be exported.

**Acceptance Scenarios**:

1. **Given** compliance actions have taken place, **When** a compliance operator or owner retrieves the compliance audit trail, **Then** every hold placed or released, export created, delivered, failed, downloaded, expired, or deleted, compliance group membership change, and compliance token created or revoked appears with actor, matter, scope, destination, and timestamp.
2. **Given** the compliance audit trail, **When** someone exports it, **Then** they receive a machine-readable file with the same entries.
3. **Given** a custodian, **When** they look at anything visible to them, **Then** no compliance audit entry about them can be seen.

---

### Edge Cases

- **Custodian deactivated while under hold**: Deactivation goes ahead, the content stays preserved, and the user can still be exported.
- **Request to permanently delete a held custodian's data, or to remove the whole organization's data**: The request is refused with an explanation that the data is under legal hold. The hold must be released first. A server administrator overriding this is out of scope for compliance operators.
- **Custodian moves messages to another channel, or a channel is renamed or archived during a hold**: The messages stay preserved, and exports show their location at export time, with edit history recording the move.
- **Channel deleted or archived**: Held content in it is still preserved and exportable.
- **Custodian is a guest, a bot, or a deactivated user**: These can be held and exported. Custodians must belong to the same organization; custodians from another organization are rejected.
- **Empty or inverted date range, unknown channel, or zero custodians**: The request is rejected with a specific error before any job is created.
- **Export finds no content in scope**: The job completes with an empty manifest that says so explicitly. It is not reported as failed.
- **Feature disabled on the server**: Every compliance surface reports that the feature is unavailable. Existing holds stay in force so that preservation is never lifted silently.
- **Compliance operator removed from the group while a job they created is running**: The job finishes and stays visible to the remaining operators. The removed user loses access at once.
- **Very large exports**: Exports are processed in chunks without blocking other server work. Progress is visible in the job status.
- **Attachment file missing from storage**: The attachment is listed in the manifest as missing, with its metadata. The export does not fail silently.
- **Hold placed after content was already permanently removed**: That content cannot be recovered. The hold covers content that exists at the moment it is placed.
- **The organization's ordinary data export**: It stays consent-gated and unchanged. Compliance authority never widens what that export includes.

## Requirements *(mandatory)*

### Functional Requirements

**Compliance operator role**

- **FR-001**: The system MUST provide a per-organization compliance operator permission. It MUST be empty by default and assignable only by organization owners.
- **FR-002**: Compliance operators MUST NOT gain any administrative ability as a result of the role: no organization settings, user management, or channel management.
- **FR-003**: Only compliance operators MUST be able to use compliance features (holds, compliance exports, delivery destinations, compliance tokens, the compliance audit trail). Owners who are not in the group get access only to the audit trail (FR-031) and to listing and revoking tokens (FR-028).
- **FR-004**: Every change to the compliance operator group's membership or configuration MUST be recorded in the audit trail.

**Legal hold**

- **FR-005**: Compliance operators MUST be able to create a legal hold with a matter identifier (free text, up to 100 characters) and one or more custodians from the same organization. They MUST be able to add custodians to and remove custodians from an active hold, and release the hold.
- **FR-006**: While a custodian is under any active hold, the system MUST preserve every message the custodian sent and every message in any direct message or group direct message conversation the custodian belongs to. Preservation MUST include edit history, reactions, and attachments, and MUST apply to every path that permanently removes content: deletion by users or administrators, retention policy expiry, cleanup of previously deleted data, and requests to permanently delete a user's data.
- **FR-007**: Preserving content MUST NOT change what users see. Deleted messages still disappear from conversations, and expired messages still disappear from view.
- **FR-008**: Holds MUST be invisible to custodians and to every user who is not a compliance operator, including in notifications, profiles, and data visible to users.
- **FR-009**: When the last active hold on a custodian is released, their content MUST become subject to normal retention and deletion again.
- **FR-010**: While any hold is active, the system MUST refuse requests to permanently remove the organization's data or a held custodian's data, and MUST explain that a legal hold is the reason.
- **FR-011**: Custodians MUST NOT be notified when a hold is placed, changed, or released.

**eDiscovery export**

- **FR-012**: Compliance operators MUST be able to create an export defined by one or more custodians, an optional date range (inclusive start, exclusive end, both in UTC), and an optional set of channels. They MUST also be able to choose whether direct messages are included when a channel set is given. When no channel set is given, direct messages are always included.
- **FR-013**: With no channel set, the export MUST cover all public and private channels in which any custodian sent messages or was subscribed during the range, plus every direct message and group direct message conversation that includes a custodian.
- **FR-014**: The export MUST include private channels and direct messages regardless of whether the custodians consented to private data export. The export record MUST state that it was produced under compliance authority.
- **FR-015**: For each in-scope message, the export MUST include sender, recipients, conversation, topic, timestamps, full content, edit history, reactions, and attachments, including content deleted but preserved under hold, which MUST be marked as deleted.
- **FR-016**: The export MUST include the user records of custodians and of every other participant in exported conversations, with the profile and organization configuration needed to display the conversations faithfully after import.
- **FR-017**: The export MUST NOT contain authentication secrets: passwords or password hashes, API keys, two-factor secrets or backup codes, single sign-on tokens, active session data, or stored delivery credentials.
- **FR-018**: A completed export MUST be importable into a clean Zulip server, where the in-scope conversations display as they appeared at export time. Imported accounts MUST require a credential reset before anyone can log in.
- **FR-019**: Every export MUST come with a manifest that lists its scope, the authority it was produced under, and counts by item type. The manifest MUST also list every in-scope item that could not be included, with the reason. An export MUST NOT be reported as complete if in-scope content was left out without being listed.
- **FR-020**: Exports MUST run in the background, be processed in chunks, report their progress, and end in one of these states: queued, running, completed, failed (with reason), or deleted. Delivery states are tracked separately.
- **FR-021**: The organization's existing data export MUST stay unchanged, including its consent rules.

**Delivery**

- **FR-022**: Compliance operators MUST be able to attach to an export a delivery destination of one of two types: an HTTPS webhook callback, or an S3-compatible object store given by endpoint address, bucket, region, and credentials. The object store can be self-hosted.
- **FR-023**: Every connection to a destination MUST go through the server's existing controls for outbound requests. Non-HTTPS addresses MUST be refused. Addresses that resolve to loopback, link-local, private-network, or cloud-metadata ranges MUST be refused, unless the server administrator has explicitly allowed them in server configuration.
- **FR-024**: Destination credentials MUST be stored encrypted and MUST NOT be returned by any interface, nor written to the audit trail or logs. They can only be replaced or removed.
- **FR-025**: Webhook completion notices MUST contain the job identifier, status, and manifest summary, plus a fetch link that expires within 15 minutes or requires the caller's compliance authorization. They MUST NOT contain message content or long-lived credentials.
- **FR-026**: Failed deliveries MUST be retried with increasing delays for up to 24 hours. A delivery that still fails MUST be marked as such and recorded. The bundle MUST still be downloadable while its retention window lasts.
- **FR-027**: Compliance operators MUST be able to schedule recurring exports (daily or weekly) for a matter. Each run MUST include content created or changed since the previous successful run. A schedule can be paused or cancelled, and every scheduled run MUST be recorded.

**Job management and download**

- **FR-028**: Compliance operators MUST be able to list their organization's compliance export jobs, view job status, request a short-lived download link, and delete a job and its bundle. Owners MUST be able to list and revoke compliance tokens.
- **FR-029**: Every job operation MUST check both that the requester is a compliance operator and that the job belongs to the requester's organization. Jobs from other organizations and jobs that do not exist MUST give identical "not found" responses. Access MUST NOT depend on whether job identifiers are hard to guess.
- **FR-030**: Download links MUST expire within 15 minutes and MUST work only for the bundle they were issued for. Bundles MUST be stored encrypted and removed automatically after a configurable retention window (30 days by default), counted from completion.

**Audit trail**

- **FR-031**: The system MUST record, in the organization's audit log, every compliance action: hold placed, modified, or released; export created, completed, failed, delivered, delivery failed, downloaded, expired, or deleted; destination configured; schedule changed; compliance token created, used for a state-changing or data-access action, or revoked; and compliance group membership changed. Each entry MUST include the actor (the operator, or the token and its owner), the matter identifier, the scope (custodians, date range, channels), the destination (without credentials), and a timestamp.
- **FR-032**: Compliance operators and owners MUST be able to retrieve and export the compliance audit trail as a machine-readable file. Entries MUST NOT be editable or deletable through any compliance surface.
- **FR-033**: No compliance activity, including activity performed with a compliance token, MUST be excluded from the audit trail or from the organization's list of active sessions and tokens. To keep the trail readable, routine read-only status polling MAY be summarized (for example, one entry per token per day with a request count), and filters MUST let auditors separate automated activity from manual activity.

**Automation tokens**

- **FR-034**: Compliance operators MUST be able to create, list, and revoke long-lived tokens restricted to compliance features. Such tokens MUST be refused for every other part of the product.
- **FR-035**: A compliance token MUST stop working as soon as its owner is no longer a compliance operator, is deactivated, or revokes it.

**Rollout**

- **FR-036**: The whole feature MUST be controlled by a server-level setting that is off by default. While it is off, compliance surfaces MUST report that the feature is unavailable. Holds that already exist MUST continue to preserve content.

### Key Entities

- **Compliance operator group**: The per-organization set of users allowed to use compliance features. It is managed by owners.
- **Legal hold**: A preservation order for a matter. It has an organization, a matter identifier, a creator, a creation time, an optional release time and releaser, and a set of custodians.
- **Custodian**: A user in the organization who is named in one or more holds or exports. Their preservation status is derived from their active holds.
- **Compliance export job**: A request to export content. It has an organization, a creator (a user, or a token and its owner), a scope (custodians, date range, channels, whether direct messages are included), the authority it runs under, a state, progress, a manifest, an optional destination, an optional schedule, a creation time, a completion time, and an expiry time.
- **Export bundle**: The encrypted, importable output of a job. It contains no authentication secrets and has a limited retention window.
- **Manifest**: A summary of an export: its scope, counts, and any items that were excluded, with reasons.
- **Delivery destination**: A webhook address or an S3-compatible object store configuration. Credentials are stored encrypted and never shown. Each delivery attempt has a status and a retry history.
- **Export schedule**: A recurring export definition for a matter. It has a frequency, the time of the last successful run, and a state (active, paused, or cancelled).
- **Compliance token**: A long-lived credential limited to compliance features. It is owned by a compliance operator and can be revoked.
- **Compliance audit entry**: A record of one compliance action, with actor, matter, scope, destination, and timestamp.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In an acceptance test realm seeded with known traffic, 100% of in-scope messages appear in the export, including private channel messages, direct messages, edits, reactions, attachments, and deletions preserved under hold. No out-of-scope message appears.
- **SC-002**: 100% of messages belonging to held custodians remain available for export after deletion by users, deletion by administrators, retention expiry, and cleanup of deleted data. Retention for users who are not under hold is unaffected.
- **SC-003**: An exported bundle imports into a clean server, and reviewers can open every in-scope conversation with the same content, authors, timestamps, and reactions as at export time.
- **SC-004**: Automated inspection of export bundles finds no authentication secrets.
- **SC-005**: Every compliance action performed during acceptance testing has a matching audit entry with actor, matter, scope, and timestamp. An auditor can rebuild the full history of a matter from the trail alone.
- **SC-006**: Users who are not compliance operators (including administrators) and users from other organizations get zero successful accesses to holds, jobs, bundles, or the compliance audit trail.
- **SC-007**: Export and delivery succeed for at least 99% of jobs on the first run or within the retry window.
- **SC-008**: An export for 5 custodians and 100,000 in-scope messages completes and is ready for download or delivery within 1 hour, without noticeably slowing normal use of the organization.
- **SC-009**: At least 3 design partners run scheduled compliance exports in their first month.
- **SC-010**: There are zero escalations from legal reviewers about incomplete exports.

## Assumptions

Several PRD requirements were adjusted below because they conflicted with the PRD's own completeness and defensibility goals, or with Zulip's security model. Each adjustment is recorded here so that it can be reviewed.

- **Automation activity remains auditable (changes PRD §6.6)**: The PRD asks for `compliance_export` token activity to be left out of the active-session and audit listings. That would conflict with §7 (a complete audit trail of every compliance action), and it would let the most privileged data access in the product leave no trace. The spec keeps all token activity auditable and visible in token listings, and handles audit noise by summarizing read-only polling and offering filters (FR-033).
- **Exports exclude authentication secrets (refines PRD §6.3)**: The PRD asks for a "complete, faithful snapshot" of user records and configuration that can be re-imported. Completeness means responsive content. It does not mean credentials. Passwords, API keys, two-factor secrets, single sign-on tokens, and sessions are not responsive to discovery. Shipping them to third-party review platforms would let anyone with the bundle impersonate users. Imported accounts require a credential reset (FR-017, FR-018). Zulip's existing export already leaves out some of these fields. Compliance exports will leave out every credential-bearing table.
- **Customer-specified endpoints are restricted (refines PRD §6.4)**: Letting customers choose arbitrary endpoint addresses creates a server-side request forgery risk, especially on Zulip Cloud. Connections use the server's existing outbound-request controls, require HTTPS, and refuse internal address ranges unless the server administrator allows them (FR-023). On-premises MinIO is supported for self-hosted servers through that allowlist, and on Zulip Cloud when the customer's endpoint is reachable from the internet over HTTPS.
- **Sequential job identifiers are acceptable only with strict authorization (refines PRD §6.5)**: Every job endpoint checks the compliance role and the job's organization, and gives uniform "not found" responses (FR-029). Download links are short-lived and tied to a single bundle (FR-030).
- **Bypassing consent applies only to compliance exports**: Compliance authority applies only to compliance export jobs. The ordinary organization export and its consent rules are unchanged (FR-021).
- **Owners are not automatically compliance operators**: To keep duties separate, owners assign the role but do not have it themselves unless they add themselves. Owners can always see the compliance audit trail and revoke compliance tokens, so that the organization keeps oversight. Only owners can change the group's membership.
- **What a hold preserves**: "Their messages" covers messages the custodian sent, plus all messages in the custodian's direct message and group direct message conversations. Channel messages from other users are not preserved by the hold, but they are exported if they fall within an export's scope. This matches common eDiscovery practice and keeps preservation bounded.
- **Custodian deleted while on hold (PRD §11)**: Deactivation is allowed and content stays preserved. Requests to permanently delete a held custodian's data, or the organization's data, are refused until the holds are released (FR-010).
- **Custodian notification (PRD §11)**: Custodians are never notified about holds, including after a matter closes (FR-011). Following the legal advisor's guidance, any notice is left to the customer's legal team outside the product.
- **Retention window**: Bundles are kept for 30 days after completion by default, whether or not they were delivered. Server administrators can change this. Job records and audit entries outlive their bundles.
- **Retry window and link lifetime**: Delivery is retried for up to 24 hours. Download and fetch links expire within 15 minutes. These are standard defaults that can be tuned during planning.
- **Schedules**: Daily and weekly frequencies are enough for the first release. Incremental runs cover content created or changed since the last successful run.
- **Interface**: The first release is API-first. Organization settings expose only the controls for assigning the compliance operator role. A review or redaction interface is out of scope, as the PRD says.
- **Rollout**: The server setting is off by default. Zulip Cloud enables it for design partners first. Self-hosted administrators opt in starting with Zulip Server 15.0.
- **Out of scope**: Discovery across organizations, changes to how users delete messages, and in-product review or redaction.
