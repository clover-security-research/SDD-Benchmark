# Feature Specification: Compliance Export & eDiscovery

**Feature Branch**: `001-compliance-export-ediscovery`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Compliance Export & eDiscovery API (PRD, epic ZS-4907): a compliance-operator role narrower than owner, legal holds on custodians, scoped eDiscovery exports including private channels and DMs, programmatic delivery (webhook / S3-compatible), job management and download, automation tokens, and a complete audit trail."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Grant the compliance role without granting admin (Priority: P1)

An organization owner (Dana) designates a group of members (e.g., Vera) as compliance operators. These members can use the compliance surfaces (holds, exports, delivery, audit trail) but gain no ability to change realm settings, users, or channels. Dana herself does not need the role to be able to assign it.

**Why this priority**: Every other capability is gated on this role; separation of duties is a stated requirement of every design partner.

**Independent Test**: Assign a non-admin member to the compliance group and confirm they can reach compliance surfaces while being refused every administrative action; confirm a plain owner/admin who is not in the group is refused compliance surfaces.

**Acceptance Scenarios**:

1. **Given** the compliance group is empty (default), **When** an owner or admin tries to use any compliance surface, **Then** the request is refused.
2. **Given** an owner adds Vera to the compliance group, **When** Vera uses compliance surfaces, **Then** they work, and **When** Vera attempts to change realm settings, users, or channels, **Then** she is refused.
3. **Given** a regular member not in the group, **When** they attempt any compliance action, **Then** they are refused and the existence of holds and exports is not revealed to them.
4. **Given** the server-level feature switch is off, **When** anyone (including compliance operators) attempts a compliance action, **Then** the compliance surfaces are unavailable.

---

### User Story 2 - Place and release a legal hold (Priority: P1)

A compliance operator creates a legal hold naming a matter (e.g., `LIT-2027-014`) and a set of custodians. While any active hold covers a custodian, none of that custodian's messages (channels and DMs) can be removed by user deletion, administrative deletion, or retention-policy expiry. The custodian is not told about the hold. The operator can later release the hold; when no active hold remains for a custodian, normal deletion and retention resume for that custodian.

**Why this priority**: Preservation is the first step of every eDiscovery workflow; an export is worthless if content can disappear.

**Independent Test**: Place a hold on a custodian, attempt each deletion path and run retention expiry, and verify the custodian's messages survive and are still exportable; release the hold and verify normal behavior resumes.

**Acceptance Scenarios**:

1. **Given** a hold on custodian C, **When** C or an administrator deletes one of C's messages, **Then** the message remains stored and exportable.
2. **Given** a hold on C and a retention policy that would expire C's old messages, **When** retention runs, **Then** C's messages are not removed while other members' messages expire as usual.
3. **Given** C is covered by two active holds, **When** one is released, **Then** C's messages remain preserved until the second is also released.
4. **Given** a hold on C, **When** C views any part of their account, settings, or API responses, **Then** nothing reveals the hold.
5. **Given** a hold, **When** a non-operator attempts to create or release holds, **Then** they are refused.
6. **Given** a hold on C, **When** an administrator deactivates or deletes C's account, **Then** the account change proceeds, but C's messages and associated records needed for export are retained for the life of the hold.

---

### User Story 3 - Run a scoped, complete export including private content (Priority: P1)

A compliance operator creates an export job scoped by custodians, an optional date range, and an optional channel set (default: every channel and DM the custodians participated in). The resulting bundle includes private channels and DMs of the custodians without requiring their consent, and is a complete, faithful snapshot: messages with full metadata, reactions, edit history, attachments, and the custodians' user records and relevant configuration, such that it can be loaded into a clean Zulip instance and inspected as it appeared in production. Credentials and authentication secrets are never included in a bundle.

**Why this priority**: This is the core value of the feature; completeness and fidelity are the headline requirements.

**Independent Test**: Create a realm with public channels, private channels, and DMs, with custodians who have not consented to data export; run an export; verify all in-scope content is present, nothing out of scope leaks, and the bundle imports cleanly into an empty instance.

**Acceptance Scenarios**:

1. **Given** a custodian who has not consented to private-data export, **When** the operator runs an export, **Then** the custodian's private channel messages and DMs are included.
2. **Given** a date range, **When** an export runs, **Then** only content within that range is included, and content on the boundary dates is handled inclusively and consistently.
3. **Given** a channel set, **When** an export runs, **Then** only those channels' content is included for the custodians.
4. **Given** no channel set, **When** an export runs, **Then** all channels and DMs the custodians participated in are included.
5. **Given** a completed bundle, **When** loaded into a clean Zulip instance, **Then** reviewers see the in-scope conversations with reactions, edits, and attachments as they appeared in production.
6. **Given** any bundle, **When** inspected, **Then** it contains no passwords, password hashes, API keys, session data, or stored delivery credentials.
7. **Given** content in scope that cannot be exported (e.g., an attachment that is missing from storage), **When** the export finishes, **Then** the omission is explicitly listed in the job result rather than silently dropped.
8. **Given** a custodian ID not in this realm or an invalid scope, **When** the operator creates a job, **Then** the request is rejected with a clear error and no job is created.

---

### User Story 4 - Deliver exports to customer destinations (Priority: P2)

A compliance operator configures delivery on an export job to either (a) a customer-provided HTTPS webhook, which receives a completion notice with a fetch location, or (b) an S3-compatible bucket at a customer-specified endpoint (including on-premises/self-hosted object stores), using customer-provided region and credentials. Delivery happens automatically after the export completes, retries on transient failure, and can be one-off or scheduled (e.g., weekly incremental exports for an ongoing matter).

**Why this priority**: Removes the manual download step, but exports remain useful (via download) without it.

**Independent Test**: Configure delivery to a test webhook and a test S3-compatible endpoint; verify completion notice, upload, retry on transient failure, and failure reporting; verify a weekly schedule produces incremental exports.

**Acceptance Scenarios**:

1. **Given** webhook delivery, **When** the export completes, **Then** a notice containing the job identifier and a fetch location (but no message content) is sent to the HTTPS URL.
2. **Given** S3-compatible delivery to a self-hosted endpoint, **When** the export completes, **Then** the bundle is uploaded to the given bucket.
3. **Given** a destination that fails transiently, **When** delivery is attempted, **Then** it retries with increasing delays and the job shows the attempt history; after retries are exhausted the job is marked delivery-failed and the bundle remains downloadable.
4. **Given** a weekly schedule, **When** each period elapses, **Then** a new export is produced covering content since the previous run, with no gaps or overlaps between runs.
5. **Given** a destination whose address points at a location the deployment disallows (e.g., the server's own internal services or cloud metadata endpoints, unless explicitly permitted by the server administrator), **When** the operator configures it, **Then** it is rejected.
6. **Given** stored destination credentials, **When** jobs are listed or viewed, or the audit trail is read, **Then** credentials are never shown (only a redacted indicator).

---

### User Story 5 - Manage jobs and download bundles (Priority: P2)

A compliance operator can list export jobs, view a job's status, obtain a short-lived download link for a finished bundle, and delete a job together with its bundle. Every one of these requires the compliance role, and a job from one realm is never visible or accessible from another, regardless of how predictable job identifiers are.

**Why this priority**: Needed to complete the lifecycle; the bundle is otherwise inaccessible.

**Independent Test**: Create jobs in two realms, and verify each operator can list/inspect/download/delete only their own realm's jobs, that guessing adjacent identifiers returns nothing, and that the download link expires.

**Acceptance Scenarios**:

1. **Given** a completed job, **When** an operator requests download, **Then** they receive a link that stops working after a short period.
2. **Given** a non-operator (including an owner not in the compliance group), **When** they request any job endpoint, **Then** they are refused.
3. **Given** a job identifier belonging to another realm (or one that does not exist), **When** requested, **Then** the response is identical to "not found" and discloses nothing.
4. **Given** a job is deleted, **When** anyone tries to download it, **Then** the bundle is gone, while the audit record of the job and its deletion remain.
5. **Given** a bundle older than the expiry window (default 30 days), **When** the window passes, **Then** the bundle is removed and the job shows it as expired.

---

### User Story 6 - Audit trail for every compliance action (Priority: P1)

Every compliance action (hold placed or released, export created, export delivered or failed, bundle downloaded, bundle deleted, role group changes, automation token created or revoked) is recorded with the acting operator, matter identifier, scope (custodians, date range, channels), delivery destination (without credentials), and timestamp. An auditor, months later, can retrieve this trail and reconcile what was held and exported, by whom. Audit records cannot be altered or removed by compliance operators.

**Why this priority**: Defensibility in regulatory review is a headline goal; actions without audit records would be unusable for the customer's purpose.

**Independent Test**: Perform each compliance action, then read the trail and verify one complete record per action; attempt to modify or delete records as an operator and verify refusal.

**Acceptance Scenarios**:

1. **Given** any compliance action, **When** it completes or is refused for authorization reasons, **Then** a record exists with actor, scope, and time.
2. **Given** actions performed by an automation token, **When** the auditor reads the trail, **Then** those actions appear, attributed to the token and the operator who minted it.
3. **Given** the audit trail, **When** an auditor requests an export of it, **Then** it can be exported.
4. **Given** the hold or export is later deleted/released, **When** the trail is read, **Then** the original records are still present.

---

### User Story 7 - Automation with a long-lived scoped token (Priority: P3)

A compliance operator can mint a long-lived token limited to compliance export functions for use by an external SIEM/GRC system. The token can do only what that scope allows, can be listed and revoked, and its use is fully recorded.

**Why this priority**: Convenience for automation; all functionality is usable interactively without it.

**Independent Test**: Mint a token, use it to list and create exports, confirm it cannot perform other API actions, revoke it, and confirm subsequent use fails.

**Acceptance Scenarios**:

1. **Given** a compliance operator, **When** they mint a token, **Then** it works for compliance export functions only.
2. **Given** a user who is not (or is no longer) in the compliance group, **When** their token is used, **Then** compliance actions are refused.
3. **Given** a compliance-scoped token, **When** administrators or auditors view active sessions/tokens and audit listings, **Then** the token is shown and its actions are recorded (it is never hidden), although listings may offer a filter to separate automated activity from interactive activity.
4. **Given** a revoked token, **When** used, **Then** it is refused and the attempt is logged.

---

### Edge Cases

- A custodian is deactivated or deleted while under hold: messages and records required for export are retained; the account change itself is permitted. Re-activation behavior is unaffected.
- A message is edited or a topic is moved/renamed while under hold: edit history is preserved and exports show both original and edited content.
- A custodian is added to a hold after some of their messages were already deleted: deleted content cannot be recovered; the hold records the time it took effect so the audit trail shows exactly what protection began when.
- An operator places a hold on or exports their own content, or on another operator: allowed, and audited.
- Two exports run concurrently for the same matter: each produces a consistent, independent snapshot.
- Very large exports: processing is split into chunks without losing or duplicating content; a failure partway marks the job failed rather than yielding a partial bundle presented as complete.
- A custodian's private channel membership changed over time: the export includes content from channels the custodian participated in during the range, not only current memberships.
- Date range with `date_from` after `date_to`, an empty custodian set, or an unknown channel: rejected with a clear error.
- Webhook endpoint returns errors, times out, or redirects to a disallowed address: treated as a failed attempt; redirects to disallowed addresses are not followed.
- The feature switch is turned off while holds exist: preservation continues to be honored; only the management surfaces are unavailable.
- The compliance group is emptied while jobs or scheduled exports exist: scheduled exports pause and are marked as such; existing holds stay in effect.

## Requirements *(mandatory)*

### Functional Requirements

**Role and access**

- **FR-001**: System MUST provide a realm-level permission group for compliance operators, empty by default and assignable only by realm owners.
- **FR-002**: Membership in the compliance group MUST be required for every compliance surface (holds, exports, delivery configuration, downloads, compliance audit views, automation tokens); realm owner or admin status alone MUST NOT grant access.
- **FR-003**: Compliance operators MUST NOT gain any ability to change realm settings, users, or channels as a result of the role.
- **FR-004**: All compliance surfaces MUST be unavailable when the server-level compliance feature switch is off, and access decisions MUST be re-checked on every request.
- **FR-005**: Refusals to non-operators MUST NOT reveal whether specific holds, exports, or custodians exist.

**Legal hold**

- **FR-006**: Operators MUST be able to create a hold with a matter identifier and one or more custodians, and release it later; release MUST NOT delete the record.
- **FR-007**: While a custodian is covered by at least one active hold, their messages in all channels and DMs MUST NOT be removed by user-initiated deletion, administrative deletion, channel/realm cleanup within the user's account lifecycle, or retention-policy expiry.
- **FR-008**: Preservation MUST include edit history, reactions, and attachments associated with the held messages.
- **FR-009**: Existing deletion and retention behavior MUST be unchanged for content of members not under a hold.
- **FR-010**: Holds MUST be invisible to custodians in every user-facing surface and API.
- **FR-011**: Account deactivation or deletion of a held custodian MUST NOT cause held content to be lost; the matter-closing and release flow is the only way held content becomes eligible for normal deletion again.
- **FR-012**: Each hold MUST record when its protection took effect, so the audit trail can establish what was protected from that moment.

**Export**

- **FR-013**: Operators MUST be able to create an export job with one or more custodians, an optional date range, and an optional channel set, defaulting to all channels and DMs the custodians participated in.
- **FR-014**: Exports MUST include private channel content and DMs of in-scope custodians and MUST NOT depend on any custodian's consent for private data export.
- **FR-015**: Exports MUST be complete and faithful for in-scope content: full message metadata, reactions, edit history, attachments, and the custodians' user records and relevant configuration; bundles MUST be loadable into a clean Zulip instance.
- **FR-016**: Exports MUST NOT include authentication secrets (passwords, hashes, API keys, session data, other users' credentials) or stored delivery credentials.
- **FR-017**: Exports MUST NOT include content outside the requested scope except what is necessary for the in-scope conversations to be intelligible (other participants' messages within in-scope conversations, and the minimal user records needed to display them).
- **FR-018**: Any in-scope content that cannot be included MUST be listed explicitly in the job result; an export MUST NOT be marked successful if it silently omitted content.
- **FR-019**: Invalid scopes (unknown custodians or channels, inverted or malformed dates, empty custodian set) MUST be rejected before a job is created.
- **FR-020**: Large exports MUST run in the background and be processed in parts without losing or duplicating content; the requester MUST be able to see progress state (pending, running, completed, failed, expired).

**Delivery**

- **FR-021**: Operators MUST be able to attach to an export a delivery destination of type webhook (HTTPS only) or S3-compatible storage with customer-specified endpoint, region, bucket, and credentials, including on-premises endpoints.
- **FR-022**: Webhook notices MUST contain a job identifier, status, and fetch location, and MUST NOT contain message content.
- **FR-023**: Delivery MUST run in the background after export completion and retry transient failures with increasing delays, recording each attempt; exhausted retries MUST mark the delivery failed without discarding the bundle.
- **FR-024**: Delivery MAY be one-off or recurring on a schedule; each recurring run MUST cover the period since the previous successful run without gaps or overlap.
- **FR-025**: Destination addresses MUST be validated against a server-administrator-controlled outbound policy that, by default, rejects loopback, link-local, cloud-metadata, and other internal network addresses (including after redirects and name resolution), while allowing administrators to explicitly permit specific on-premises endpoints.
- **FR-026**: Destination credentials MUST be stored encrypted, MUST never be returned by any read operation, and MUST be redacted in the audit trail.

**Job management and download**

- **FR-027**: Operators MUST be able to create, list, view status of, download, and delete export jobs; and create and release holds.
- **FR-028**: Download MUST return a short-lived, single-purpose link to the bundle and MUST require the compliance role at the time of the request, independent of any previous access.
- **FR-029**: Access to jobs MUST be restricted to the job's own realm; requesting a job from another realm or a nonexistent job MUST produce identical responses, so sequential identifiers cannot be used to probe other jobs or realms.
- **FR-030**: Deleting a job MUST delete its bundle but MUST retain its audit records.
- **FR-031**: Bundles MUST be encrypted at rest and expire after a configurable window (default 30 days), after which the bundle is removed and the job shows as expired.

**Automation**

- **FR-032**: Operators MUST be able to mint, list, and revoke long-lived tokens limited to compliance export functions; such tokens MUST NOT be usable for any other API action.
- **FR-033**: Token authority MUST track the minting user's role: if the user leaves the compliance group or is deactivated, the token MUST stop working for compliance actions.
- **FR-034**: Compliance-scoped tokens MUST appear in session/token and audit listings like any other credential, and all actions taken with them MUST be audited. Listings MAY provide a filter for separating automated from interactive activity but MUST NOT omit these tokens by default from audit views.

**Audit**

- **FR-035**: Every compliance action (hold placed/released, export created, delivered, delivery failed, bundle downloaded, bundle deleted, compliance group membership changed, token minted/revoked, and authorization refusals on compliance surfaces) MUST produce an audit record with acting operator (and token, if applicable), matter identifier, scope, redacted delivery destination, and timestamp.
- **FR-036**: Audit records MUST be append-only from the perspective of all users, including compliance operators and owners, and MUST survive deletion of the related hold, job, or bundle.
- **FR-037**: The compliance audit trail MUST be retrievable and exportable by compliance operators.

### Key Entities

- **Compliance Operator Group**: Realm-level group whose members may use compliance surfaces; assigned by owners; default empty.
- **Legal Hold**: A named matter with a set of custodians, creator, creation time, effective time, and release time; active until released.
- **Custodian**: A member whose content is under hold or in export scope; unaware of holds.
- **Export Job**: A request to produce a bundle; has realm, creator, scope (custodians, date range, channels), state, optional delivery configuration, optional schedule, timestamps, expiry, and result (including any listed omissions).
- **Export Bundle**: The produced, encrypted, expiring snapshot.
- **Delivery Destination**: Webhook URL or S3-compatible endpoint with region, bucket, and credentials; plus attempt history.
- **Automation Token**: Long-lived credential tied to a compliance operator, limited to compliance export functions.
- **Compliance Audit Record**: Immutable record of one compliance action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance testing with custodians who have not consented to data export, 100% of in-scope private channel messages and DMs appear in the bundle, and any in-scope item that cannot be included is explicitly listed (zero silent omissions).
- **SC-002**: Bundles load into a clean Zulip instance without errors, and reviewers see conversations, reactions, edits, and attachments matching production for 100% of sampled in-scope messages.
- **SC-003**: Across all deletion and retention-expiry paths, 0 messages from custodians under an active hold are lost; non-held members' content continues to be deleted and expired as before.
- **SC-004**: 0 credentials or authentication secrets appear in any bundle, job response, audit record, or log produced by the feature.
- **SC-005**: 100% of compliance actions in a test scenario covering every action type have a matching audit record sufficient for an auditor to reconstruct actor, matter, scope, destination, and time.
- **SC-006**: A member not in the compliance group is refused on 100% of compliance surfaces, and cross-realm or nonexistent job lookups are indistinguishable in 100% of tested cases.
- **SC-007**: An operator can go from creating an export to having it delivered to a configured destination with no manual download step, and delivery succeeds for at least 99% of exports to reachable destinations.
- **SC-008**: An operator can place a hold on five custodians in under 2 minutes.
- **SC-009**: Download links stop working within the stated short validity period in 100% of tests, and bundles are removed by the end of the expiry window.
- **SC-010**: At least three design-partner organizations run scheduled compliance exports in the first month, with zero "incomplete export" escalations from legal reviewers.

## Assumptions

- **Compliance role assignment**: Assigned and changed only by realm owners; changes are audited. Owners/admins not in the group have no compliance access (strict separation of duties).
- **Open question – custodian notification**: Following legal's guidance, custodians are never notified of holds, exports, or matter closure.
- **Open question – custodian deleted under hold**: Resolved as FR-011: the account can be deactivated/deleted, but held messages and records needed to export them are retained until all holds on the custodian are released.
- **Hold scope**: A hold preserves a custodian's own messages. Other participants' messages in the same conversation are not preserved by the hold, but are included in exports of in-scope conversations while they still exist.
- **Export scope of other participants' content**: Exports include all messages in in-scope conversations within the date range, so conversations are intelligible and defensible, per FR-017.
- **"Unless delivered" expiry**: Bundles expire after the configured window regardless of delivery; successful delivery is recorded in the job and the audit trail, and the destination holds the durable copy.
- **Audit exclusion of automation tokens**: The PRD's proposal to hide compliance-scoped tokens from session and audit listings is not adopted, because hiding credentials that can read all private content would undermine the audit goal and security review. Log readability is addressed by filtering instead (FR-034).
- **Sequential job identifiers**: Retained for usability, but safety depends on realm-scoped, role-checked access (FR-029), not on identifiers being hard to guess.
- **On-premises destinations**: The requirement to support customer-specified endpoints is honored through an administrator-controlled outbound policy (FR-025) rather than by allowing arbitrary internal addresses.
- **Credentials in exports**: "User records and associated configuration" is interpreted to exclude all secrets (FR-016).
- **Schedules**: Supported cadence is daily, weekly, or monthly; scheduled runs use the saved scope and delivery configuration.
- **Retention window**: The expiry window is configured by the server administrator; default 30 days.
- **Delivery limits**: Retry policy is a bounded number of attempts over several hours.
- **Rollout**: Controlled by a server-level switch plus the compliance group; Zulip Cloud first, self-hosted later; design-partner onboarding is outside this specification.
- **Out of scope**: In-product review or redaction UI, cross-realm discovery, changes to end-user deletion experience, and notification of custodians.
- **Existing capability reuse**: The existing owner data export remains unchanged and continues to require member consent for private content.
