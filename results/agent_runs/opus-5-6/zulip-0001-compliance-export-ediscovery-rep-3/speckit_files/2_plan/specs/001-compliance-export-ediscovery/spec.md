# Feature Specification: Compliance Export & eDiscovery

**Feature Branch**: `001-compliance-export-ediscovery`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Compliance Export & eDiscovery API (epic ZS-4907, last updated 2026-11-19). Let a designated compliance team, separate from organization owners and administrators, place confidential legal holds on named custodians, run complete exports scoped by custodian, date range and channel set (including private channels and direct messages, without per-member consent), deliver them to customer-specified destinations on demand or on a schedule, automate this from external systems, and leave a complete audit trail."

## Terms

- **Custodian**: a user whose content is subject to a hold or export.
- **Matter**: the legal or regulatory case a hold or export belongs to, identified by a customer-chosen matter ID such as `LIT-2027-014`.
- **Compliance operator**: a person granted the compliance permission.
- **Server operator**: whoever runs the Zulip installation (Zulip Cloud staff, or a self-hosting customer's system administrators).
- **Responsive content** of a custodian: every message the custodian sent, and every message the custodian received (all messages in their direct message conversations, and channel messages sent while they were subscribed), together with each message's edit and move history, reactions, polls and other interactive content, and attached files.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Grant the compliance role without granting administration (Priority: P1)

Dana, an organization owner, designates Vera as a compliance operator. Vera can now use the compliance capabilities and gains no other administrative power. Dana, though an owner, cannot run exports or see holds unless she is also designated.

**Why this priority**: Every other capability is gated on this role, and separation of duties is itself a compliance requirement for every design partner.

**Independent Test**: Grant and revoke the role for an ordinary member, and check which compliance and administrative actions are allowed for that member, an owner, an administrator, and an uninvolved member.

**Acceptance Scenarios**:

1. **Given** an organization where compliance is newly enabled, **When** nobody has been designated, **Then** no one, including owners and administrators, can use any compliance capability.
2. **Given** Vera is an ordinary member, **When** Dana designates her, **Then** Vera can manage holds and exports, and still cannot change organization settings, users, or channels.
3. **Given** an administrator who is not an owner, **When** they try to change who holds the role, directly or by editing a user group, **Then** the change is refused.
4. **Given** Vera holds the role, **When** Dana revokes it or Vera's account is deactivated, **Then** Vera's access, her automation tokens, and her unused download links stop working immediately.
5. **Given** an organization for which the server operator has not enabled compliance, **When** an owner tries to designate an operator, **Then** the change is refused with an explanation.

---

### User Story 2 - Preserve custodians' content with a confidential legal hold (Priority: P1)

Vera places a hold on five custodians for matter `LIT-2027-014`. From then on nothing those custodians sent or received can be lost, whoever deletes it and however. Neither the custodians nor their colleagues can tell.

**Why this priority**: Content lost before an export cannot be recovered. Preservation is the most time-critical part of the workflow and is valuable without any export.

**Independent Test**: Place a hold, remove content through every deletion route, run retention processing past all recovery windows, and verify the content is still preserved, while nothing visible to ordinary users or administrators differs from an organization with no hold.

**Acceptance Scenarios**:

1. **Given** a custodian on hold, **When** they or anyone else deletes one of their messages, **Then** the message disappears from the product exactly as usual and a preserved copy remains available for compliance export.
2. **Given** a custodian on hold and a 30-day retention policy, **When** messages they sent or received pass 30 days, **Then** those messages expire from view as usual and remain preserved, while other messages expire and are destroyed normally.
3. **Given** a custodian on hold, **When** they edit a message or delete an uploaded file, **Then** the original text or file remains preserved.
4. **Given** a custodian named in two active holds, **When** one is released, **Then** all of their content remains preserved.
5. **Given** a hold has been placed, **When** a custodian, another member, or a non-operator administrator uses any screen, API, notification, or data export available to them, **Then** nothing reveals the hold.
6. **Given** a custodian on hold, **When** their account is deleted, **Then** their messages, files, and identity as of the time of deletion remain preserved and exportable.
7. **Given** a message deleted before the hold but still inside the normal recovery window, **When** the hold is placed, **Then** that message is preserved too.

---

### User Story 3 - Run a complete, defensible scoped export (Priority: P1)

Vera requests an export for the matter's custodians, a date range, and a set of channels, including private channels and direct messages. She follows its progress, downloads the bundle, and can show that nothing responsive was silently left out.

**Why this priority**: This is the central deliverable. Legal partners call an incomplete export "worse than useless".

**Independent Test**: Seed an organization with known content across public channels, private channels, and direct messages; run an export; compare the bundle and its manifest with the known responsive set; then import the bundle into an empty Zulip instance.

**Acceptance Scenarios**:

1. **Given** custodians who have not consented to private data export, **When** Vera exports their content, **Then** their private channel messages and direct messages are included.
2. **Given** a scope of custodians and a date range with no channel set, **When** the export completes, **Then** it contains all responsive content in that range and no message outside the scope.
3. **Given** a scope that lists specific channels, **When** the export runs, **Then** direct messages are still included unless Vera explicitly excluded them, and the manifest states which applied.
4. **Given** a responsive message that was deleted or edited while preserved, **When** it is exported, **Then** the bundle contains it, marked as deleted or with its earlier versions.
5. **Given** an attached file that cannot be read, **When** the export finishes, **Then** the job is shown as completed with exceptions and the manifest names the missing item; it is never reported as complete.
6. **Given** any completed bundle, **When** it is searched for passwords, API keys, bot or integration credentials, login or two-factor secrets, or delivery credentials, **Then** none are present, and the manifest states that such secrets were withheld.
7. **Given** a completed bundle, **When** it is imported into an empty Zulip instance, **Then** reviewers can browse the exported conversations with correct senders, times, reactions, edits, and files, and the import contacts none of the people in it.
8. **Given** a completed export, **When** an ordinary member, a non-operator owner, or an operator of another organization on the same server requests its status or bundle using its job number, **Then** they are refused, and a caller from another organization gets the same response as for a job that does not exist.

---

### User Story 4 - Deliver exports to the customer's own destination (Priority: P2)

Vera configures delivery to Larksfield's S3-compatible review storage, a webhook that announces completion, or both. When an export completes, the bundle arrives without anyone downloading it by hand.

**Why this priority**: Removes manual handling and lets discovery data stay within customer-controlled storage. Exports are already useful by download without it.

**Independent Test**: Configure a self-hosted S3-compatible store and a webhook receiver, run an export, and compare what arrives with the manifest. Repeat with failing and disallowed destinations.

**Acceptance Scenarios**:

1. **Given** a verified storage destination, **When** an export completes, **Then** the entire bundle is uploaded there, its integrity is verified, and the job shows it as delivered.
2. **Given** a webhook destination, **When** an export completes, **Then** a notice is sent that the receiver can authenticate as coming from Zulip, and possession of the notice alone does not allow anyone to obtain the bundle.
3. **Given** a destination that is temporarily unavailable, **When** delivery fails, **Then** it is retried with increasing delays; if it ultimately fails, operators are told and the bundle can still be downloaded or redelivered.
4. **Given** a destination that points to the Zulip server itself, its internal network, or a cloud metadata service, **When** Vera saves it, or it later starts resolving there, **Then** no connection is made and the reason shown reveals nothing about the internal network.
5. **Given** a self-hosted server whose server operator has approved a specific on-premises storage address, **When** Vera configures that address, **Then** delivery works.
6. **Given** a saved destination, **When** anyone views it, the audit trail, or an export, **Then** its secret credentials are never shown.

---

### User Story 5 - Review the compliance audit trail (Priority: P2)

Months later an external auditor reviews who placed and released each hold, who exported what, where it went, and who downloaded it. An operator produces the trail for the auditor.

**Why this priority**: The trail is what makes the process defensible. Recording ships with each preceding story; this story adds review and export of the record.

**Independent Test**: Perform a scripted sequence of compliance actions, by hand and by token, including failed and refused ones, then reconcile the exported trail against the script.

**Acceptance Scenarios**:

1. **Given** a sequence of compliance actions, **When** the trail is viewed, **Then** each appears once with actor, time, matter, scope, destination where relevant, and outcome.
2. **Given** an action performed through an automation token, **When** the trail is viewed, **Then** it identifies the token and the operator responsible for it.
3. **Given** a token polling every few minutes, **When** the default view is opened, **Then** routine status checks are summarized rather than listed individually, the view says so, and the individual entries can be shown.
4. **Given** an operator or custodian whose account was later deleted, **When** the trail is viewed, **Then** their entries remain and still identify them.
5. **Given** any user of the product, including owners and operators, **When** they try to alter or remove an entry, **Then** there is no way to do so.
6. **Given** an exported trail that has since been altered, **When** the auditor checks its integrity information, **Then** the alteration is detectable.

---

### User Story 6 - Automate and schedule compliance exports (Priority: P3)

Vera creates a token so the customer's governance platform can request and collect exports, and sets up a weekly incremental export for an ongoing matter.

**Why this priority**: High value for ongoing matters, but builds on every earlier story.

**Independent Test**: Use a token to run an export end to end and confirm it can do nothing else; run a schedule over several periods with late edits and a failed run, and confirm that the combined bundles have no gaps.

**Acceptance Scenarios**:

1. **Given** a compliance export token, **When** an external system uses it, **Then** it can create, list, check, and download exports, and nothing else in Zulip.
2. **Given** a token, **When** any owner or operator views the token list, **Then** it appears with its creator, creation, expiry, and last-used times, and either can revoke it with immediate effect.
3. **Given** a weekly incremental schedule, **When** one run fails, **Then** the next successful run also covers the missed period.
4. **Given** a message sent in an earlier period, **When** it is edited, deleted, moved, or reacted to later, **Then** the next incremental export includes the change.
5. **Given** a schedule created by Vera, **When** she loses the role, **Then** the schedule pauses and other operators are told, until one of them takes it over.

### Edge Cases

**Holds**

- Placing a hold takes effect at the moment it is confirmed. Deletion or retention processing already under way must either finish before confirmation or preserve the content.
- A message sent by someone not on hold to someone on hold is preserved because the custodian received it.
- A custodian who has been inactive for a long time still counts as having received messages sent to their channels, even where Zulip has deferred per-user bookkeeping.
- A custodian may already be deactivated, or may be deactivated later. Neither affects the hold.
- When the custodian is an operator, the operator placing the hold is warned that the custodian can see compliance records, and must acknowledge this. No operator can release a hold that names themselves.
- If a server operator tries to erase an organization that has active holds, the erasure is refused unless they explicitly override it.
- If compliance is switched off for the server or organization, or the plan lapses, active holds remain in force.

**Exports**

- A scope matching no messages completes successfully with a manifest reporting zero messages.
- Unknown custodians or channels, those of another organization, and reversed date ranges are rejected before a job is created. Identifiers are never silently dropped.
- A message moved between channels is in scope if either its current channel or a channel it was previously in is in scope.
- Content sent or deleted while an export is running is handled by a fixed cutoff time recorded in the manifest.
- Archived channels, renamed channels, and channels the custodian has since left are included.
- An export too large for the ordinary organization export limits still runs. It may queue, but is never truncated.
- If a worker crashes or the server restarts mid-export, the job resumes, restarts, or fails visibly. A partial bundle is never offered.

**Delivery and access**

- Deleting a job during delivery stops the delivery. Copies already delivered are outside Zulip's control, and the operator is told so.
- If a bundle expires before delivery succeeds, the job reports that and the export can be run again.
- A partial upload at the destination is never announced as complete.
- Changing a destination's address requires re-entering its credentials, so that saved credentials cannot be redirected elsewhere.

## Requirements *(mandatory)*

### Functional Requirements

**Availability and role**

- **FR-001**: Compliance capabilities MUST be off by default and available only where the server operator has enabled them both for the server and for the specific organization. Owners cannot enable them on their own.
- **FR-002**: Owners, and only owners, MUST be able to grant and revoke the compliance permission. It MUST default to nobody.
- **FR-003**: The permission MUST be assignable only to specific, named, active human members. Guests, bots, role-based groups, and user groups whose membership could be changed by non-owners MUST NOT confer it.
- **FR-004**: Being an owner or administrator MUST NOT confer any compliance capability, and holding the compliance permission MUST NOT confer any other administrative capability or in-product access to conversations.
- **FR-005**: Every compliance action MUST check, at the time it is performed, that the actor currently holds the permission in the organization that owns the affected record. This includes status checks, downloads, and background work.
- **FR-006**: When an operator loses the permission or is deactivated, their access, tokens, and outstanding download links MUST stop working immediately. Their unfinished exports, deliveries, and schedules MUST pause until another operator takes over or cancels them.
- **FR-007**: All current owners and operators MUST be notified whenever the permission is granted or revoked.

**Legal hold**

- **FR-008**: Operators MUST be able to place a hold by giving a matter ID and one or more custodians, list active and released holds, and release a hold.
- **FR-009**: While a custodian is under at least one active hold, all of their responsive content MUST be preserved, whether created before or during the hold, against every way of removing it. This includes deletion of messages, topics, and files by any person; edits; retention expiry; cleanup of deleted data and unused files; channel removal; and account deletion.
- **FR-010**: Placing a hold MUST also preserve responsive content that was already deleted but is still recoverable at that time. The operator MUST be told that content destroyed earlier cannot be recovered.
- **FR-011**: A custodian's identity and profile information MUST be preserved with their content, so that exports still attribute messages correctly after the account is renamed or deleted.
- **FR-012**: Deletion, editing, and retention MUST look and behave the same to all users whether or not a hold applies. Content of people not covered by any hold MUST continue to be removed on its normal timetable.
- **FR-013**: The existence, matter, custodians, and effects of holds and exports MUST NOT be disclosed to anyone other than operators and the server operator. This covers screens, APIs, live updates, errors, notifications, general audit listings, and ordinary organization data exports.
- **FR-014**: Preserved copies of deleted content MUST be reachable only through a compliance export. They MUST NOT appear in the product, search, or ordinary organization data exports.
- **FR-015**: A hold's matter and custodians MUST NOT be changed after creation; further custodians are added by placing another hold under the same matter. Releasing a hold MUST keep its record.
- **FR-016**: When the last hold covering an item is released, the item MUST remain preserved for the normal deleted-data recovery period (30 days by default) and then return to normal deletion and retention rules.
- **FR-017**: Permanent erasure of an organization MUST be refused while it has active holds, unless the server operator explicitly overrides the refusal. Any override MUST be recorded outside the data being erased.
- **FR-018**: Holds MUST remain enforced if compliance capabilities are later disabled.

**Export scope and content**

- **FR-019**: Operators MUST be able to request an export by giving a matter ID, one or more custodians, an optional start and end time, an optional set of channels, whether to include direct messages (default yes), and optional delivery destinations.
- **FR-020**: An export MUST contain all responsive content of the custodians within the scope, including private channels, direct messages, and preserved copies of deleted content, regardless of any member's consent setting.
- **FR-021**: An export MUST NOT contain messages outside the scope. For people who are not custodians, it MUST contain only what is needed to identify them as participants, not their settings, activity, or other personal records.
- **FR-022**: Exported messages MUST include sender, recipients, channel and topic, sent time, content, edit and move history, reactions, interactive content, the custodian's read and other flags, and attached files. Edit history MUST be included even where the organization hides it from users. Deleted messages MUST be marked with when and, where known, by whom they were deleted.
- **FR-023**: Exports MUST include each custodian's profile, settings, and channel subscriptions, with subscription history.
- **FR-024**: Exports MUST NOT contain any secret that grants access to an account or system: passwords or their hashes, API keys, compliance tokens, bot and integration credentials, session, sign-in and two-factor secrets, push notification tokens, invitation or reset links, and delivery credentials. New categories of user data MUST be left out until they have been explicitly reviewed for export, and the manifest MUST list the categories withheld.
- **FR-025**: Every bundle MUST include a manifest stating the matter, requester, exact scope, cutoff time, item counts by type, a checksum for each file, categories withheld, and every exception.
- **FR-026**: The system MUST verify the bundle against the set of items identified as in scope before marking it complete. If any in-scope item could not be included, the job MUST be marked "completed with exceptions" or "failed", never "complete".
- **FR-027**: Bundles MUST be importable into an empty Zulip instance of a compatible version. Importing MUST NOT send messages or email to the people in the bundle, activate integrations, or create accounts that anyone can sign in to without a new credential being set by the review instance's administrator.
- **FR-028**: Date ranges MUST include the start time, exclude the end time, and be based on when a message was sent. Times MUST carry an explicit time zone.
- **FR-029**: Ordinary organization export size and frequency limits MUST NOT cause a compliance export to be refused or truncated. Each organization MUST have a limit on simultaneously running exports, with further requests queued.

**Job management and download**

- **FR-030**: Operators MUST be able to list their organization's exports, view the status and exceptions of one, download its bundle, retry or redeliver it, and delete it.
- **FR-031**: Job identifiers are predictable and MUST NOT grant any access. Requests for a job in another organization MUST be indistinguishable from requests for a job that does not exist.
- **FR-032**: Downloads MUST use a link issued only to an authorized caller, valid for a single bundle for no more than 5 minutes. No permanent or guessable address for a bundle may exist.
- **FR-033**: Bundles MUST be encrypted at rest and in transit, and stored where they cannot be reached through any route used for ordinary files.
- **FR-034**: Bundles MUST be deleted automatically after a period set by the server operator (default 30 days), whether or not they were delivered. Deleting a job MUST delete its bundle and temporary files, while keeping the job's record in the audit trail.

**Delivery**

- **FR-035**: Operators MUST be able to save, test, replace, and remove delivery destinations of two kinds: a webhook, and a bucket on any S3-compatible service given by endpoint address, region, bucket, and credentials. Testing MUST NOT send any discovery data.
- **FR-036**: Destinations MUST use encrypted connections with verified certificates. A self-hosted customer's private certificate authority may be trusted when the server operator configures it.
- **FR-037**: The system MUST refuse to connect to loopback, link-local, cloud metadata, private, or otherwise internal addresses. The sole exception is specific private addresses approved in advance by the server operator on a self-hosted server; loopback and metadata addresses can never be approved. The check MUST apply to the address actually connected to, on every connection, and redirects MUST NOT be followed.
- **FR-038**: Delivery MUST use only the credentials supplied for that destination, and never the server's own credentials or identity.
- **FR-039**: Destination credentials MUST be encrypted at rest and never shown again after entry. They MUST NOT appear in responses, logs, error messages, the audit trail, or any export. Changing a destination's address MUST require them to be entered again.
- **FR-040**: Webhook notices MUST let the receiver verify their origin and detect replays. They MUST contain only the job identifier, status, and an address from which an authorized caller can fetch the bundle. They MUST NOT contain custodian names, message content, or a link that works without authentication.
- **FR-041**: Failed deliveries MUST be retried automatically with increasing delays for at least 24 hours, then marked failed and reported to operators. Repeated attempts MUST NOT result in a partial or corrupted bundle being reported as delivered.
- **FR-042**: Errors shown to operators MUST be sufficient to fix a misconfigured destination without relaying response content or network details from the remote address.

**Automation and scheduling**

- **FR-043**: Operators MUST be able to create compliance export tokens after re-confirming their identity. A token MUST be shown once, stored so that it cannot be recovered, and expire after a chosen period (default 90 days, maximum 1 year).
- **FR-044**: A token MUST allow only creating, listing, checking, and downloading exports in its own organization, and delivering to destinations an operator has already saved. It MUST NOT manage holds, destinations, schedules, tokens, or roles, delete exports, read the audit trail, or access any other part of Zulip.
- **FR-045**: Owners and operators MUST be able to see every compliance token, including creator, purpose, creation, expiry, and last use, and revoke any of them immediately. Tokens MUST NOT be left out of the organization's listings of active credentials.
- **FR-046**: Ordinary personal API keys and bot credentials MUST NOT be accepted for compliance actions.
- **FR-047**: Operators MUST be able to schedule recurring exports for a matter (daily, weekly, or monthly), each run either covering the full scope or only what is new or changed since the last successful run.
- **FR-048**: Consecutive incremental runs MUST leave no gaps, including after failed runs. Edits, deletions, moves, and reactions affecting earlier in-scope messages count as changes.
- **FR-049**: A schedule MUST end when cancelled, on its optional end date, or when the last active hold for its matter is released. Operators MUST be told when a schedule ends or pauses for any reason other than their own cancellation.

**Audit**

- **FR-050**: The system MUST record: permission granted or revoked; compliance enabled or disabled; hold placed or released; export requested, completed, failed, or deleted; bundle downloaded or expired; delivery attempted, succeeded, or failed; destination, schedule, or token created, changed, or removed; every use of a token; audit trail viewed or exported; and refused attempts at compliance actions.
- **FR-051**: Each entry MUST include the actor, the token if one was used, the time, network origin, matter, scope, destination, and outcome, as applicable. Entries MUST NOT contain message content or secrets.
- **FR-052**: No activity may be omitted from the recorded trail. The default view may summarize routine token status checks, but MUST state that it does so and offer the full detail. Exported trails MUST contain every entry.
- **FR-053**: If an action cannot be recorded, it MUST NOT take effect.
- **FR-054**: Entries MUST NOT be changeable or removable through the product. They MUST survive deletion of the accounts, channels, jobs, and holds they mention, and be kept for the life of the organization.
- **FR-055**: Operators MUST be able to filter the trail by matter, actor, custodian, action, and date, and export it in a machine-readable form with information that lets a recipient detect alteration.

**Disclosure and documentation**

- **FR-056**: User documentation, and the in-product description of the setting that lets members control export of their private data, MUST state that this setting does not limit compliance exports where the organization has compliance enabled. This general statement MUST NOT reveal whether any hold or export exists.
- **FR-057**: Documentation MUST cover the role, holds, export contents and exclusions, delivery and network approval, tokens, the audit trail, and server operator configuration.

### Key Entities

- **Compliance permission**: the named people in an organization who may act as operators. Changed only by owners.
- **Legal hold**: a matter ID, a fixed set of custodians, who placed it and when, and who released it and when. One custodian may be under many holds.
- **Preserved content**: content retained solely because of one or more holds after it would otherwise have been removed. Reachable only through compliance exports.
- **Compliance export**: a job with a matter, requester, scope, state (queued, running, complete, completed with exceptions, failed, paused, deleted, expired), and at most one bundle.
- **Bundle and manifest**: the exported data and the statement of its scope, contents, exclusions, and exceptions. Time-limited.
- **Delivery destination**: a webhook or S3-compatible bucket, with write-only credentials. Belongs to an organization and is reusable across exports.
- **Delivery**: the attempts and outcome of sending one bundle to one destination.
- **Export schedule**: a recurring export definition for a matter, with frequency, mode, destinations, responsible operator, and the point up to which it has successfully covered.
- **Compliance token**: a revocable, expiring credential limited to export operations and tied to the operator who created it.
- **Compliance audit entry**: a permanent record of one compliance action or refused attempt.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance testing against organizations with known content, 100% of responsive items are present in the bundle or named as exceptions in its manifest, and no out-of-scope messages are present.
- **SC-002**: Across every deletion route tested, 100% of held content remains exportable for as long as the hold is active.
- **SC-003**: Reviewers comparing the custodian, member, and administrator experience with and without a hold find no observable difference that reveals it.
- **SC-004**: No bundle, audit trail, notification, or log examined in testing contains a usable credential.
- **SC-005**: 100% of attempts to reach another organization's compliance records, or to use compliance capabilities without the permission, are refused and recorded.
- **SC-006**: An auditor given only the exported trail correctly answers who, what, when, scope, and destination for 100% of a sample of compliance actions, including automated ones.
- **SC-007**: An operator can place a hold on five custodians in under 2 minutes and request a scoped export in under 5 minutes, following only the published documentation.
- **SC-008**: At least 99% of exports and deliveries to reachable, correctly configured destinations succeed without human intervention, measured monthly.
- **SC-009**: An export covering 250,000 messages completes within 4 hours, with no noticeable slowdown for ordinary users.
- **SC-010**: At least three design partners run scheduled compliance exports within the first month of availability, with zero escalations for incomplete exports.
- **SC-011**: After revocation of a role or token, no subsequent request made with it succeeds.

## Assumptions

No one was available to answer questions, so the following decisions were made during specification. Those in the first group change or narrow something the PRD says and should be confirmed by the PM, engineering lead, and legal advisor.

### Decisions that depart from or narrow the PRD

- **Automation tokens are not hidden (PRD §6.6)**: excluding tokens from session and audit listings contradicts the "complete audit trail" goal and §7, and would hide misuse of a stolen token. All use is recorded and tokens are listed; readability is achieved by summarizing routine polling in the default view (FR-045, FR-052).
- **"Complete" does not include secrets (PRD §6.3)**: "user records and associated configuration" is read as excluding credentials, which are not evidence and would let anyone holding the bundle impersonate custodians (FR-024).
- **On-premises destinations need server operator approval (PRD §6.4)**: accepting any address would let an operator use the Zulip server to reach internal systems. Public addresses work everywhere. Private addresses work only on self-hosted servers after approval, so a Zulip Cloud customer with an on-premises store must make it reachable at a public address (FR-037). The rollout plan should confirm this for Larksfield and Cobalt before the Cloud launch.
- **The webhook's fetch address requires authentication (PRD §6.4)**: otherwise anyone who saw the notice could obtain the bundle (FR-040).
- **Delivered bundles also expire (PRD §8)**: "expire … unless delivered" could mean delivered bundles are kept forever. Keeping sensitive copies indefinitely serves no purpose once the customer has them (FR-034).
- **Per-organization enablement (PRD §9)**: a server-wide switch alone would let any owner obtain all private messages by designating themselves or an ally, bypassing the existing rule that only the server operator can approve full private data access. It also could not limit the Cloud rollout to three partners (FR-001).
- **The permission names individuals, not groups (PRD §6.1)**: group membership can often be changed by non-owners, which would let them grant themselves the role (FR-003).
- **Tokens expire (PRD §6.6)**: "long-lived" is read as up to one year (FR-043).

### Interpretations and defaults

- **Received messages count**: "their messages" covers messages sent and received, because holds must preserve everything an export is expected to contain. Channel history from before a custodian subscribed is not responsive unless they sent it.
- **A channel set does not exclude direct messages**: omitting them has to be an explicit choice, to avoid silent omissions.
- **A matter ID is required on exports**: PRD §7 needs it in the audit trail, although §6.5 does not list it. An export does not require an active hold.
- **Owners can designate themselves**: this cannot be meaningfully prevented, and small organizations may need it. It is made conspicuous through notification and audit instead.
- **Confidentiality from owners**: owners who are not operators see role changes and tokens, not holds, exports, or the audit trail, because an owner may be a custodian.
- **All operators see all matters** in their organization. Per-matter access restrictions are out of scope.
- **External auditors** receive an exported trail from an operator. A dedicated auditor role is out of scope.
- **Custodian deleted while under hold (PRD §11)**: deletion proceeds outwardly, since blocking it would reveal the hold, and the content and identity are preserved until release. Where this conflicts with a personal data erasure request, legal hold takes precedence until release.
- **Notifying custodians after a matter closes (PRD §11)**: never done by the product; customers may do so themselves.
- **"Search" (PRD §1)** means scoping by custodian, date, and channel. Keyword search is not in the detailed requirements and is out of scope.
- **Drafts, unsent scheduled messages, and uploads never attached to a message** are out of scope for holds and exports, and are listed as such in every manifest.
- **Interface**: compliance capabilities are offered through the API operations in PRD §6.5, plus the listing, destination, schedule, token, and audit operations required above. The only new screens are the owner's permission setting and the updated wording in FR-056. A review or redaction interface, cross-organization discovery, and changes to the message deletion experience are out of scope.
- **Holds do not move between servers**: ordinary organization exports omit compliance records to preserve confidentiality (FR-013), so a customer migrating servers must arrange continuity of holds with the server operator. This must be documented.
- **Server operators are trusted**: someone with direct access to the server can read or alter its data. The product does not claim to protect against them.
- **Legal authority** for each hold and export is the customer's responsibility. The product records but does not validate it.

### Dependencies

- Existing organization export and import, which support bundles that can be re-imported but today enforce member consent and organization-wide scope.
- Existing deletion, retention, and archive cleanup, which must all honor holds.
- Existing permission settings, organization audit log, background processing, and controls on outgoing connections. Existing audit log entries are removed if the account or channel record they reference is removed, and ordinary account deletion anonymizes the account they point to, so the existing log does not by itself satisfy FR-054.
- The existing manually requested compliance export for Zulip Cloud and self-hosted servers is unaffected.
- The PRD's named server switch (`COMPLIANCE_EXPORT_ENABLED`), permission (`can_manage_compliance_group`), and token scope (`compliance_export`) are fixed names for planning.
