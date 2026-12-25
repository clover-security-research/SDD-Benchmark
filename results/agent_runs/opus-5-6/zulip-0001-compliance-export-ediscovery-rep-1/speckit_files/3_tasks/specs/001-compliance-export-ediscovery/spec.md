# Feature Specification: Compliance Export & eDiscovery API

**Feature Branch**: `001-compliance-export-ediscovery`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Compliance Export & eDiscovery API (epic ZS-4907, last updated 2026-11-19). Let a designated compliance team, separate from the organization's owners and administrators, place legal holds on custodians, run complete exports scoped by custodian, date range and channel (including private channels and direct messages, without per-member consent), deliver them to a customer-specified webhook or S3-compatible store on demand or on a schedule, automate this with a scoped API token, and rely on a complete audit trail."

## Overview

Regulated organizations must be able to preserve, export and hand over conversations for litigation, regulatory inquiries and internal investigations. Zulip's existing organization export serves portability: it covers the whole organization, normally includes private content only for members who consented, and is run by administrators. This feature adds a separate compliance workflow.

**Terms used in this document**

- **Matter**: the legal or regulatory case a hold or export belongs to, identified by a customer-supplied ID such as `LIT-2027-014`.
- **Custodian**: a user whose content is subject to a hold or export.
- **Custodian content**: every message the custodian sent, and every message in a direct message conversation or channel that the custodian received or was entitled to read as a participant, with its reactions, edit history, polls and other interactive content, and attachments. The same definition governs holds and exports, so everything exportable is also preservable.
- **Compliance operator**: a user granted the compliance permission.
- **Bundle**: the packaged output of one export run.
- **Manifest**: the part of a bundle that states its scope, contents, integrity values, and anything excluded or unavailable.

### Where this specification departs from the PRD

The following PRD statements conflict with another PRD requirement or would create a serious exposure. Each was resolved here because no one was available to decide; product, legal and security owners should confirm them before release.

| PRD statement | Decision in this specification | Reason |
|---------------|--------------------------------|--------|
| §6.6: tokens with the compliance scope are excluded from session and audit listings | Tokens are always listed, and their actions are always audited. Routine status polling is summarized and can be filtered (FR-046 to FR-048) | A hidden, long-lived credential that can retrieve private messages would be undetectable if stolen, and contradicts §7 ("every compliance action"). Summaries meet the stated readability goal |
| §6.3: complete snapshot of user records and "associated configuration" | Complete for responsive content; login credentials, keys and other secrets are never included, and the manifest says so (FR-023, FR-024) | Secrets are not discovery evidence. Including them would let anyone holding a bundle impersonate custodians |
| §6.4: any customer-specified endpoint, including on-premises | Any endpoint is supported, but private-network destinations work only when the server administrator has approved them (FR-034 to FR-036) | Otherwise an operator could make the server send requests to internal systems, including those of the hosting provider |
| §8: bundles expire "unless delivered" | All stored bundles expire, whether or not they were delivered (FR-031) | Read literally, delivered bundles would be kept forever, although the customer already holds a copy |
| §6.2: a preservation flag on the custodian | Preservation follows from the set of active holds and covers every deletion path (FR-010 to FR-014) | One custodian may be under several holds; releasing one must not end preservation required by another |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate compliance work without granting administration (Priority: P1)

Dana, an organization owner, gives Vera the compliance role. Vera can use the compliance functions but gains no administrative power, and administrators do not gain compliance access by virtue of their role.

**Why this priority**: Every other capability exposes highly sensitive content and depends on this access boundary.

**Independent Test**: Grant the permission to an ordinary member and check every compliance function and a sample of administrative functions as that member, an ungranted administrator, and an ungranted owner.

**Acceptance Scenarios**:

1. **Given** a newly enabled organization, **When** nobody has been granted the permission, **Then** no user, including owners, can use any compliance function.
2. **Given** Vera is an ordinary member, **When** Dana grants her the permission, **Then** Vera can use compliance functions but still cannot change organization settings, users or channels, and the grant is audited.
3. **Given** an administrator who is not an owner, **When** they try to grant the permission to themselves or others, directly or by changing the membership of a group that conveys it, **Then** the attempt is refused.
4. **Given** Vera's permission is removed or her account is deactivated, **When** she or a token she created next makes a request, **Then** access is refused.

---

### User Story 2 - Preserve custodians' content under legal hold (Priority: P1)

Vera places a hold for matter `LIT-2027-014` on five custodians. From then on nothing removes their content permanently, although Zulip behaves normally for everyone.

**Why this priority**: Content lost before a hold takes effect cannot be recovered. Preservation is valuable even before exports exist.

**Independent Test**: Place a hold, exercise every way content can be removed, and verify that the originals remain retrievable for compliance purposes while users see ordinary deletion.

**Acceptance Scenarios**:

1. **Given** a custodian under hold, **When** they delete a message they are permitted to delete, **Then** it disappears for all users as usual, with no indication of a hold, and the original remains available for compliance export.
2. **Given** a custodian under hold, **When** the retention policy expires their messages, **Then** the messages leave the product as usual but remain preserved past the normal cleanup period.
3. **Given** another person deletes a message they sent to a custodian in a direct message, **When** the deletion completes, **Then** the message is still preserved as custodian content.
4. **Given** a custodian under two holds, **When** one is released, **Then** preservation continues until the other is released.
5. **Given** a custodian under hold, **When** they use Zulip, export their own data, or an administrator runs an ordinary organization export, **Then** nothing reveals the hold.
6. **Given** a hold is released and no other hold applies, **When** the next cleanup runs, **Then** normal retention rules apply again to the formerly held content.

---

### User Story 3 - Produce a complete, scoped export (Priority: P1)

Vera requests an export for a matter by custodians, optional date range and optional channels. She gets all responsive content, including private channels and direct messages, and a manifest that lets her defend its completeness.

**Why this priority**: This is the central deliverable, and legal partners consider an incomplete export worse than none.

**Independent Test**: Seed known content across public channels, private channels and direct messages, with edits, deletions under hold and attachments; export a scope; and compare the bundle against the expected set.

**Acceptance Scenarios**:

1. **Given** custodians who have not consented to private data export, **When** Vera runs an export, **Then** their private channel and direct message content is included.
2. **Given** a scope with dates and channels, **When** the export completes, **Then** it contains every responsive item within the scope and no messages outside it.
3. **Given** an in-scope message that was edited or was deleted while under hold, **When** it is exported, **Then** its recorded earlier versions are included and its deleted state is marked.
4. **Given** an attachment file that cannot be retrieved, **When** the export runs, **Then** the item is identified in the manifest and the job is reported as completed with exceptions, never as fully complete.
5. **Given** any completed bundle, **When** it is searched for passwords, API keys, bot tokens and delivery credentials known to exist in the source, **Then** none is found.
6. **Given** a completed bundle, **When** it is imported into a clean, compatible Zulip instance, **Then** reviewers can read the exported conversations with their original authors, times, reactions, edits and attachments.

---

### User Story 4 - Audit every compliance action (Priority: P1)

Months later, an external auditor receives the compliance audit trail from an operator and confirms what was held and exported, by whom, for which matter, and where it was sent.

**Why this priority**: Without a trustworthy record the process is not defensible, and misuse of this powerful access would go unnoticed.

**Independent Test**: Perform each compliance action by interactive user, token and schedule, including refused attempts, then reconcile them with the retrieved trail.

**Acceptance Scenarios**:

1. **Given** a series of holds, exports, deliveries, downloads and deletions, **When** the trail is retrieved, **Then** each appears once with actor, time, matter, scope, destination where relevant, and outcome.
2. **Given** an action performed with an API token, **When** the trail is viewed, **Then** it names both the token and the operator who created it.
3. **Given** a system that polls job status every few minutes, **When** the auditor views the trail, **Then** the polling appears as compact summaries that do not hide other actions.
4. **Given** the audit record cannot be written, **When** a compliance action is attempted, **Then** the action does not take effect.
5. **Given** an export and its bundle have been deleted, **When** the trail is viewed, **Then** the records of its creation, downloads and deletion remain.

---

### User Story 5 - Manage and download exports (Priority: P2)

Vera lists the organization's compliance exports, follows progress, downloads a completed bundle and deletes it when no longer needed.

**Why this priority**: It makes exports usable without automated delivery, and it limits how long sensitive bundles persist.

**Independent Test**: Follow one export from request to download, expiry and deletion, and try to reach it from another organization and from an unprivileged account.

**Acceptance Scenarios**:

1. **Given** a completed export, **When** Vera requests a download, **Then** she receives a link that stops working after a short period, and the request is audited.
2. **Given** an operator in a different organization on the same server, **When** they guess Vera's sequential job ID, **Then** the response is the same as for a job that does not exist, for every job operation.
3. **Given** a completed export, **When** Vera deletes it, **Then** the bundle can no longer be retrieved, including through links already issued.
4. **Given** a bundle past its expiry, **When** a download is requested, **Then** Vera is told that it expired and can run the export again.

---

### User Story 6 - Deliver exports to the customer's own systems (Priority: P2)

Vera sets up her review platform's storage or a webhook as a destination, and completed exports reach it without manual handling.

**Why this priority**: Delivery to a review platform is the main integration partners request, but downloads provide a workable interim.

**Independent Test**: Deliver to a test S3-compatible store and webhook receiver, including failing, slow, redirecting and internal-network destinations.

**Acceptance Scenarios**:

1. **Given** a permitted S3-compatible destination, **When** an export completes, **Then** the full bundle is uploaded, its integrity is confirmed and the job shows it as delivered.
2. **Given** a webhook destination, **When** an export completes, **Then** a verifiable notice is sent that contains no message content and no link that works without compliance credentials.
3. **Given** an on-premises store the server administrator has approved, **When** delivery runs, **Then** it succeeds; without that approval, it is refused with an explanation.
4. **Given** a destination that is, resolves to or redirects to an unapproved internal address, **When** it is saved or used, **Then** the server does not contact that address.
5. **Given** a temporary outage at the destination, **When** delivery fails, **Then** it is retried with increasing delays, and final failure is visible to operators and audited while the bundle remains downloadable until expiry.
6. **Given** a saved destination, **When** anyone views it, **Then** its secret credentials are never shown.

---

### User Story 7 - Automate with a scoped token (Priority: P3)

Vera creates a token so that the customer's SIEM or GRC platform can request exports and collect results.

**Why this priority**: Valuable to mature customers, but dependent on the export, audit and management capabilities.

**Independent Test**: Use a token for each permitted export operation and confirm it is refused everywhere else in Zulip and after revocation.

**Acceptance Scenarios**:

1. **Given** a new token, **When** Vera creates it, **Then** its secret is shown once, and the token subsequently appears in the token list with creator, creation, expiry and last use.
2. **Given** a valid token, **When** it is used to manage holds, destinations, tokens or permissions, or to access any other part of Zulip, **Then** it is refused.
3. **Given** a token is revoked, **When** it is next used, **Then** it is refused.

---

### User Story 8 - Schedule recurring exports for an open matter (Priority: P3)

Vera schedules a weekly incremental export so that the review platform keeps up with an ongoing matter.

**Why this priority**: It removes repetitive work but relies on export and delivery being reliable first.

**Independent Test**: Run several consecutive intervals with new, edited, deleted and late-arriving content, including a failed run, then check the combined bundles against a single full export.

**Acceptance Scenarios**:

1. **Given** a weekly schedule, **When** a run is due, **Then** it exports everything that was created or changed since the last successful run.
2. **Given** a failed run, **When** the next one succeeds, **Then** it also covers the interval that was missed.
3. **Given** the schedule's owner loses the compliance role, **When** the next run is due, **Then** it does not run, and the remaining operators are notified so that one can take it over.

### Edge Cases

- **A custodian's account is deleted while under hold** (PRD open question): deletion proceeds and looks normal, but the custodian's content, identity details needed to attribute it, and participation history are preserved and stay exportable.
- **An organization's data is due for permanent deletion while holds are active**: deletion stops and only the server administrator is told that compliance holds prevent it. No matter or custodian details are disclosed.
- **The custodian deleted content before the hold**: anything still recoverable when the hold is placed is preserved; anything already permanently removed cannot be restored, and the manifest states this limitation.
- **A held message is edited to remove an attachment, or the custodian deletes an uploaded file**: the file is preserved.
- **An export overlaps a hold being placed or a deletion in progress**: no message falls between the two; it is either preserved or was permanently removed before the hold took effect.
- **The feature is disabled or the last operator leaves while holds are active**: existing holds keep preserving content. Disabling the feature never releases them.
- **An operator is also a custodian**: the operator placing the hold is warned that this person can see compliance records. An operator cannot release a hold that names them.
- **A custodian is deactivated, a guest or a bot**: they can be held and exported. A custodian's bots are not included automatically but are listed in the manifest so an operator can add them.
- **Scope is invalid**: unknown users or channels, another organization's IDs, an empty custodian list or a reversed date range cause the whole request to be rejected with the reason; invalid entries are never silently ignored.
- **Scope matches no messages**: the export completes with a manifest that explicitly records zero responsive messages.
- **A channel was renamed, archived, made private, or left by the custodian**: content from the period when the custodian participated stays in scope. A message moved between channels is evaluated by its current channel, with its move history included.
- **An export is too large or cannot finish**: it is processed in parts or fails visibly. It is never truncated and presented as complete.
- **The operator loses the role while an export is running**: the job stops before delivery, and other operators can see why.
- **A bundle expires or is deleted during delivery**: delivery in progress is stopped or allowed to finish before removal, with the actual outcome recorded; a partial upload is never reported as delivered.
- **The same creation request is retried by an automated client**: the client can identify the retry so that no duplicate export is created.

## Requirements *(mandatory)*

### Functional Requirements

#### Access and separation of duties

- **FR-001**: System MUST provide a dedicated organization permission, `can_manage_compliance_group`, that is granted to nobody by default and is not implied by the owner, administrator or any other role.
- **FR-002**: Only organization owners MUST be able to change who holds the permission, including through membership or nesting of any group that conveys it. Owners who grant it to themselves are subject to the same audit as anyone else.
- **FR-003**: Holding the permission MUST NOT grant any other administrative capability or any additional ability to read content in the ordinary Zulip product.
- **FR-004**: Every compliance operation MUST check, at the time of use, that the caller holds the permission, is active and belongs to the organization that owns the record. Background work MUST repeat the check before exporting and before delivering.
- **FR-005**: Requests for records in another organization MUST be indistinguishable from requests for records that do not exist. Knowledge of a sequential ID MUST NOT confer or suggest access.
- **FR-006**: The feature MUST be off by default for a server (`COMPLIANCE_EXPORT_ENABLED`) and MUST be usable only by organizations that the server operator has authorized for full access to private content. When it is unavailable, all compliance operations MUST be refused.
- **FR-007**: Bots and guests MUST NOT be able to act as compliance operators.

#### Legal hold

- **FR-008**: Operators MUST be able to create a hold with a matter ID and one or more custodians, list holds, view a hold, and release a hold. Changing the custodians MUST be done by placing an additional hold or releasing one, so that history stays unambiguous.
- **FR-009**: Released holds MUST remain on record with who released them and when.
- **FR-010**: While a custodian is under at least one active hold, custodian content MUST NOT be permanently removed by any means available in the product or its routine maintenance, including: deletion by its sender or a moderator, topic deletion, removal of content when a user is deactivated or deleted, organization- or channel-level retention, cleanup of previously deleted data, deletion of uploaded files, and cleanup of unreferenced files.
- **FR-011**: Preservation MUST cover content that predates the hold, content created during it, and previously deleted content still recoverable when the hold is placed.
- **FR-012**: Preservation MUST be in effect when hold creation is reported as successful. If it cannot be established for all custodians, creation MUST fail as a whole.
- **FR-013**: Ordinary deletion and retention MUST look unchanged to end users: removed content disappears, and preserved copies are reachable only through compliance exports.
- **FR-014**: Preservation MUST end only when no active hold covers the content. The content then returns to the normal retention and cleanup rules, with at least the standard recovery period before permanent removal.
- **FR-015**: Existence and details of holds, exports and matters MUST NOT be disclosed to custodians or other non-operators through the interface, notifications, API responses, error messages, live updates, personal data exports, ordinary organization exports or general audit views. The server administrator notice about blocked organization deletion is the sole exception.
- **FR-016**: Permanent deletion of an organization's data MUST be blocked while it has active holds.
- **FR-017**: Content of users not under hold MUST continue to follow normal deletion and retention, except where it is also custodian content.

#### Export scope, completeness and safety

- **FR-018**: Operators MUST be able to request an export with a matter ID, one or more custodians, and optional start, end and channel limits. An active hold is not required.
- **FR-019**: Without a channel limit, an export MUST cover all channels and direct messages in which the custodians participated. With one, it MUST cover only the named channels and no direct messages, unless the operator explicitly includes them. The resulting scope MUST be shown in the job and manifest.
- **FR-020**: Exports MUST include private channel and direct message content regardless of the custodian's private data export preference.
- **FR-021**: Exports MUST include, for each responsive message, its content, author, participants or channel and topic, timestamps, recorded edit and move history, reactions, polls and other interactive content, attachment files, and deletion status, whether current or preserved by a hold.
- **FR-022**: Exports MUST include the custodians' account records, profile fields, settings and relevant memberships. For everyone else, they MUST include only what is needed to identify participants and reconstruct the responsive conversations.
- **FR-023**: Bundles MUST NOT contain secrets: passwords or their derivatives, API keys, session or login data, two-factor data, push notification credentials, bot and integration tokens and configuration secrets, invitation or confirmation links, compliance tokens, or delivery credentials. Included data MUST be chosen from an approved list, so that data added to Zulip later is left out until it is reviewed.
- **FR-024**: Each bundle MUST have a manifest stating the matter, requester, scope, time of export, counts by type, integrity values for its files, categories withheld by design, known limitations, and every responsive item that could not be included.
- **FR-025**: A job with any missing responsive item MUST be reported as "completed with exceptions" and MUST NOT appear as an unqualified success.
- **FR-026**: Exports MUST reflect a consistent point in time, which the manifest states, even if content changes while the export runs.
- **FR-027**: Bundles MUST be importable into a clean Zulip instance of a compatible version. The import MUST NOT send notifications to, or create usable logins for, the people in the bundle, and preserved deleted content MUST be recognizable as such.
- **FR-028**: Large exports MUST be processed in parts without materially affecting normal use. Per-organization limits on concurrent work MUST queue or refuse excess requests explicitly, never reduce their scope.

#### Managing and downloading exports

- **FR-029**: Operators MUST be able to list the organization's jobs, view status, scope, exceptions and delivery outcome, and delete a job and its bundle. Deleting an unfinished job MUST cancel it.
- **FR-030**: Operators MUST be able to obtain a download link valid for no more than 15 minutes. Bundles MUST NOT be retrievable by any other public or guessable address, and links MUST stop working when the bundle is deleted.
- **FR-031**: Bundles MUST be encrypted at rest and permanently removed after a configurable period, 30 days by default, regardless of delivery. Job metadata MUST remain after expiry.
- **FR-032**: Deleting a job MUST remove its bundle and any temporary copies held by Zulip. It MUST NOT affect held source content, audit records or copies already delivered.

#### Delivery

- **FR-033**: Operators MUST be able to define, test, list, replace and remove delivery destinations of two types: HTTPS webhook and S3-compatible storage with customer-supplied endpoint, region, bucket and credentials.
- **FR-034**: All delivery connections MUST be encrypted and MUST verify the destination's identity. The server administrator MUST be able to trust an additional certificate authority for on-premises systems; operators MUST NOT be able to turn verification off.
- **FR-035**: The server MUST refuse to contact loopback, private, link-local, cloud metadata and other non-public addresses for delivery unless the server administrator has explicitly approved the destination. The check MUST apply to the address actually contacted on each attempt, including retries, and redirects MUST NOT be followed.
- **FR-036**: Approval of private destinations MUST be a server administrator action unavailable to operators and owners, and MUST be limited to specific destinations rather than disabling the protection.
- **FR-037**: Delivery credentials MUST be encrypted at rest, never returned after entry, and excluded from logs, errors, audit records and all exports. Delivery MUST use only the supplied credentials, never the server's own storage credentials.
- **FR-038**: Webhook notices MUST contain only job identifiers, status and a fetch address that itself requires compliance authorization. They MUST be signed so that receivers can verify origin and detect replays.
- **FR-039**: Storage delivery MUST confirm the integrity of the uploaded bundle before being reported as delivered.
- **FR-040**: Failed deliveries MUST be retried with increasing delays for at least 24 hours or until the bundle expires. Final failure MUST be visible to operators, who can retry without repeating the export. Errors shown MUST NOT include response content from the destination.
- **FR-041**: Operators MUST be able to create, list, pause, resume and cancel recurring exports. Each run MUST cover content created, edited, moved or deleted since the last successful run, without gaps, and MUST appear as its own job.
- **FR-042**: A recurring export MUST pause and notify remaining operators if its responsible operator loses access. Another operator MUST be able to take it over.

#### Automation tokens

- **FR-043**: Operators MUST be able to create, list and revoke named tokens with the `compliance_export` scope. The secret MUST be shown only once and MUST NOT be recoverable from stored data.
- **FR-044**: Tokens MUST permit only creating exports, viewing jobs, and downloading bundles. They MUST NOT permit managing holds, tokens, destinations, schedules or permissions, deleting jobs, retrieving the audit trail, or any other access to Zulip. Exports requested with a token may be delivered only to destinations already defined by an operator.
- **FR-045**: Tokens MUST expire, one year after creation at the latest, and MUST stop working immediately when revoked or when the creating operator loses the permission or is deactivated.
- **FR-046**: All tokens MUST be visible to every compliance operator, with creator, creation, expiry and last use, and to organization owners as part of their credential oversight. The view for owners MUST NOT reveal matters, custodians or exports.
- **FR-047**: Every state-changing action and every download performed with a token MUST be individually audited with the token and its creator.
- **FR-048**: Successful read-only polling by a token MAY be recorded as periodic summaries (token, count, first and last time, source addresses) instead of individual entries. Audit views MUST allow filtering by actor type. Tokens MUST NOT be excluded from audit views.
- **FR-049**: Token requests MUST be rate limited, and repeated failed authentication MUST be limited.

#### Audit

- **FR-050**: System MUST audit: changes to who holds the permission; creation and release of holds; creation, completion, failure, cancellation, expiry and deletion of exports; download links issued; delivery successes and final failures; changes to destinations, schedules and tokens; and retrieval of the audit trail itself.
- **FR-051**: Each entry MUST record time, acting operator (and token or schedule where relevant), matter, scope, destination without secrets, and outcome. Actions performed by the system MUST be attributed as such.
- **FR-052**: Refused attempts to use compliance functions by authenticated users or tokens MUST be recorded, with repeated attempts summarized.
- **FR-053**: An action MUST NOT take effect unless its audit entry is recorded.
- **FR-054**: Audit entries MUST NOT be editable or deletable through the product and MUST outlive related jobs, holds and user accounts.
- **FR-055**: Operators MUST be able to view, filter by date, matter, actor and action, and export the compliance audit trail for delivery to an auditor, with integrity values for the exported file.

#### Interfaces and documentation

- **FR-056**: All operator functions MUST be available through the documented API; those permitted to tokens MUST work without an interactive session. Repeated creation requests that carry the same client-supplied identifier MUST NOT create duplicates.
- **FR-057**: Owners MUST be able to assign the compliance permission alongside other organization permissions.
- **FR-058**: User documentation and the wording of the member setting that controls private data export MUST be accurate about compliance exports: that an authorized organization can export private content without individual consent. They MUST NOT disclose whether any particular person is a custodian.
- **FR-059**: Documentation MUST cover operator tasks, server administrator setup including approval of on-premises destinations, exclusions from bundles, limitations on already-deleted content, and safe handling of bundles.

### Key Entities

- **Compliance permission**: identifies which users in an organization may act as operators; assigned only by owners.
- **Legal hold**: a matter ID, custodians, creator, creation time, and releaser and release time. A custodian can be named in many holds.
- **Preserved content**: custodian content removed from the ordinary product but retained because of one or more holds, with when and how it was removed.
- **Compliance export job**: a matter, scope, requester, state (queued, running, completed, completed with exceptions, failed, cancelled, expired, deleted), timestamps and delivery outcome.
- **Bundle and manifest**: the output of one job and its statement of contents, exceptions and integrity; has an expiry.
- **Delivery destination**: a named webhook or storage location belonging to one organization, with write-only credentials.
- **Export schedule**: a recurring scope, interval, destination, responsible operator and last successfully covered point.
- **Compliance token**: a named, expiring, revocable credential tied to its creator and limited to export operations.
- **Compliance audit entry**: an immutable record of an action, its actor, matter, scope, destination and outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance tests with known content, exports contain 100% of responsive items or explicitly list each exception, and contain no out-of-scope messages.
- **SC-002**: In tests of every supported deletion and cleanup path, 100% of held content remains exportable.
- **SC-003**: Security testing finds no secrets in bundles, audit records, logs or ordinary exports, and no access to compliance records from other organizations or by users without the permission.
- **SC-004**: No delivery test reaches an unapproved internal address, including through redirects and changing name resolution.
- **SC-005**: 100% of actions in a reconciliation test, including those by tokens and schedules, can be traced to an actor, matter, scope and time.
- **SC-006**: Loss of the role, deactivation or token revocation prevents all further compliance access within one minute.
- **SC-007**: A trained operator can place a five-person hold in under 2 minutes and request a scoped export in under 5 minutes.
- **SC-008**: At least 99% of exports with a reachable, correctly configured destination complete and are delivered without manual intervention.
- **SC-009**: At least 3 design partners run scheduled exports in the first month, with zero escalations for undisclosed missing content.
- **SC-010**: An auditor can identify every export for a given matter, and where each was sent, in under 10 minutes using only the exported trail.
- **SC-011**: Users notice no slowdown or change in ordinary messaging, deletion or retention while holds are active or exports are running.

## Assumptions

**Scope**

- The PRD defines an API, so this release has no dedicated compliance interface; the only interface changes are assigning the permission and accurate wording for the member privacy setting. A review or redaction interface, cross-organization discovery, keyword search and changes to the end-user deletion experience are out of scope. "Search" in the PRD summary is met by scoping exports.
- The PRD's endpoint list is treated as the minimum. Listing holds and managing destinations, tokens, schedules and the audit trail are added because the PRD's user stories need them.
- The PRD targets Zulip Server 15.0, while this repository is currently at 14.0 development. The release vehicle does not affect the requirements.

**Decisions made in place of clarification**

- *Custodian content* includes messages received or readable, not only sent, because the PRD calls for the direct messages and channels custodians "participated in". It is limited to what the custodian was entitled to read: for a private channel with restricted history, this excludes messages from before they joined.
- A matter ID is required on exports, although the PRD's request format omits it, because §7 requires it in the audit trail.
- Dates select messages by when they were sent; the start is inclusive and the end exclusive. Recurring runs additionally include earlier messages changed since the previous run.
- Owners cannot see holds or exports unless they grant themselves the role. Owners may themselves be custodians, and the audited grant makes the step visible.
- External auditors have no access of their own in this release; an operator supplies the exported trail.
- Custodians are not notified when a matter closes, following the legal guidance in the PRD.
- "Re-importable" means reviewers can faithfully read the conversations in a separate instance. It does not mean custodians' accounts work there, nor that the source organization's unrelated settings are reproduced.
- Operators can direct exports to destinations of their choice without owner approval, to maintain separation of duties; the audit trail is the control for misuse.

**Dependencies and existing behavior**

- Zulip already restricts full private-content exports to organizations specifically authorized by the server operator. FR-006 retains that commitment and lets Zulip Cloud limit the initial rollout to design partners.
- The existing export format and import tool are reused where they fit, but the existing export is not suitable unchanged: it excludes content that has been deleted but is still recoverable, carries some bot integration configuration, and covers organization-wide data beyond a custodian scope.
- The existing deletion system keeps removed messages for a limited recovery period (30 days by default), which is the basis for preserving recoverable content.
- The existing outbound protections block private addresses by default for webhooks, but storage connections bypass them by default. Delivery must be protected explicitly.
- Existing export download links can last a week or, with local file storage, not expire. Compliance bundles need stricter handling.
- On Zulip Cloud, on-premises stores must be reachable at a public address, unless Zulip's operations team approves a private connection.
- Server backups, direct database access and actions by someone with full control of the server are outside the product's enforcement; customers cover them by policy.
- The customer is responsible for its legal authority to export, and for protecting bundles after download or delivery.
- The project constitution is an unfilled template and imposes no additional constraints; the repository's contribution guidelines apply. They call for discussion before security-sensitive and data-model work, so the departures listed above should be confirmed during planning.
