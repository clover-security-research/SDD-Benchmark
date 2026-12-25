# Feature Specification: Compliance Export & eDiscovery

**Feature Branch**: `001-compliance-export-ediscovery`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Compliance Export & eDiscovery API — a compliance-operator role, legal holds on custodians, scoped eDiscovery export (including private channels and DMs, not consent-gated), delivery to a webhook or S3-compatible destination (including on-premises object stores), job management and download, automation tokens, and a complete audit trail. Targeting Zulip Server 15.0 / Zulip Cloud Q1 2027."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Grant a separate compliance operator role (Priority: P1)

An organization owner (Dana) designates a group of people (e.g. Vera) as compliance operators. These people can use the compliance surfaces but gain no other administrative power: they cannot change organization settings, users, or channels. The owner does not need to run discovery herself.

**Why this priority**: Every other capability is gated on this role. Separation of duties is a requirement from every design partner.

**Independent Test**: Assign a non-admin member to the compliance group. Confirm they can reach compliance functions and still cannot perform any administrator-only action. Confirm a member outside the group, and an owner not in the group, cannot reach compliance functions.

**Acceptance Scenarios**:

1. **Given** the compliance group is empty (the default), **When** any user, including an owner, attempts a compliance action, **Then** it is denied.
2. **Given** a member is added to the compliance group by an owner, **When** they perform compliance actions, **Then** the actions succeed.
3. **Given** a compliance operator who is not an administrator, **When** they attempt to change realm settings, users, or channels, **Then** the attempt is denied.
4. **Given** a compliance operator, **When** they try to add themselves or anyone else to the compliance group, **Then** it is denied; only owners can assign the role.
5. **Given** the feature is disabled at the server level, **When** anyone attempts a compliance action, **Then** it is unavailable regardless of group membership.

---

### User Story 2 - Place and release a legal hold (Priority: P1)

A compliance operator places a legal hold for a named matter (e.g. `LIT-2027-014`) on one or more custodians. While any active hold covers a custodian, that custodian's content cannot be lost through deletion or retention-policy expiry. The custodian is not told about the hold. The operator can later release the hold.

**Why this priority**: Preservation is the first step of the eDiscovery workflow and prevents spoliation.

**Independent Test**: Place a hold on a custodian, then attempt to delete their messages and run retention expiry. Confirm the held messages remain and non-held users' content is still deleted and expired normally. Release the hold and confirm normal rules apply again.

**Acceptance Scenarios**:

1. **Given** a custodian under an active hold, **When** the custodian, another user, or an administrator deletes one of the custodian's messages, **Then** the message is not removed from the stored record and remains exportable.
2. **Given** a custodian under an active hold, **When** a retention policy would expire their messages, **Then** those messages are retained.
3. **Given** a user not under any hold, **When** deletion or retention expiry applies, **Then** behavior is unchanged.
4. **Given** a custodian under two overlapping holds, **When** one is released, **Then** their content stays preserved until the second is released.
5. **Given** an active hold, **When** the custodian uses the product, **Then** nothing in what they can see or retrieve reveals the hold.
6. **Given** a hold is released, **When** retention next runs, **Then** the former custodian's content becomes subject to the ordinary rules, and the release is recorded in the audit trail.

---

### User Story 3 - Run a scoped, complete eDiscovery export (Priority: P1)

A compliance operator creates an export job scoped by custodians, an optional date range, and an optional channel set. The result is a complete and faithful bundle that includes private channels and direct messages of the custodians, with no dependence on custodian consent. The bundle includes messages with full metadata, reactions, edit history, attachments, and the custodians' user records and associated configuration, so reviewers can load it into a clean Zulip instance and see it as it appeared in production.

**Why this priority**: This is the core value of the feature. An incomplete export creates legal risk.

**Independent Test**: Create a realm with public channels, private channels, and DMs involving a custodian who has not consented to data export. Run a scoped export. Verify every in-scope item is present, nothing out of scope is present, and the bundle loads into an empty instance.

**Acceptance Scenarios**:

1. **Given** a custodian who never consented to data export, **When** an export is run for them, **Then** their private-channel and DM content is included.
2. **Given** a date range, **When** an export is run, **Then** only content inside the range is included, and no in-range content is omitted.
3. **Given** no channel set, **When** an export is run, **Then** all channels and DMs the custodians participated in are included.
4. **Given** an explicit channel set, **When** an export is run, **Then** content outside that set is excluded.
5. **Given** a completed bundle, **When** it is loaded into a clean Zulip instance, **Then** messages, reactions, edits, and attachments appear as in production.
6. **Given** any item that cannot be included, **When** the export finishes, **Then** the job is reported as failed or incomplete with the reason, and is never reported as successful.
7. **Given** a custodian's user records, **When** they are exported, **Then** credentials and secrets (passwords, API keys, tokens, and similar) are never included.
8. **Given** a custodian or channel that is not in the operator's organization, **When** it is named in a scope, **Then** the request is rejected.

---

### User Story 4 - Deliver exports to a customer destination (Priority: P2)

A compliance operator configures an export to be delivered automatically. The destination is either a webhook notification to an HTTPS URL or a push to an S3-compatible bucket at a customer-specified endpoint, including on-premises object stores. Delivery can be one-off or scheduled (e.g. weekly incremental exports for an ongoing matter).

**Why this priority**: Delivery removes the manual download step. Download (Story 5) already gives a usable MVP without it.

**Independent Test**: Configure a one-off bucket delivery to a test object store and a webhook delivery to a test receiver. Confirm the bundle arrives and the notice is posted. Force a transient failure and confirm retry with backoff.

**Acceptance Scenarios**:

1. **Given** webhook delivery, **When** the export completes, **Then** a completion notice with a fetch location is sent to the HTTPS URL. The notice contains no message content.
2. **Given** S3-compatible delivery with an endpoint, region, and credentials, **When** the export completes, **Then** the bundle is uploaded to the customer's bucket.
3. **Given** a transient delivery failure, **When** delivery is attempted, **Then** it is retried with increasing delay and its final state is recorded.
4. **Given** a scheduled delivery for an ongoing matter, **When** each scheduled run occurs, **Then** it exports exactly the content added since the previous successful run, with no gaps and no duplicates.
5. **Given** a destination that is non-HTTPS (for webhooks), or that resolves to an address not permitted by server policy, **When** it is configured, **Then** it is rejected with a clear reason.
6. **Given** destination credentials, **When** a job, its status, the job list, or the audit trail is read, **Then** the credentials are never shown.

---

### User Story 5 - Manage export jobs and download bundles (Priority: P2)

A compliance operator can list export jobs, check a job's status, obtain a short-lived download link for a completed bundle, and delete a job together with its bundle.

**Why this priority**: This is the baseline way to obtain a bundle and to see what was run.

**Independent Test**: Create jobs, list them, read the status of each, download a bundle through the short-lived link, wait for the link to expire, then delete the job.

**Acceptance Scenarios**:

1. **Given** jobs in the operator's organization, **When** they list jobs, **Then** they see only that organization's jobs.
2. **Given** a completed job, **When** the operator requests a download, **Then** they receive a link that stops working after a short time.
3. **Given** a job in another organization, or a user without the compliance role, **When** a status or download is requested, **Then** access is denied without revealing whether the job exists.
4. **Given** a job, **When** it is deleted, **Then** the bundle is removed, and the audit entries about the job remain.
5. **Given** a bundle older than the retention window, **When** the window passes, **Then** the bundle is removed and the job shows that it expired.

---

### User Story 6 - Audit every compliance action (Priority: P1)

An external auditor, working through a compliance operator, can retrieve a complete trail of compliance actions. The trail covers hold placed and released, export created, delivered and failed, bundle downloaded and deleted, and token minted and revoked. Each entry shows the actor, matter, scope, delivery destination, and time.

**Why this priority**: The audit trail is the artifact that makes the feature defensible in a regulatory review.

**Independent Test**: Perform each compliance action, then read the trail and confirm one entry per action with all required fields, and that entries cannot be altered or removed through the product.

**Acceptance Scenarios**:

1. **Given** any compliance action, **When** it occurs, **Then** an audit entry is recorded with actor, matter, scope (custodians, range, channels), delivery destination (without credentials), and timestamp.
2. **Given** a denied compliance attempt, **When** it occurs, **Then** the denial is also recorded.
3. **Given** audit entries, **When** anyone, including compliance operators and owners, tries to edit or delete them, **Then** the product does not allow it.
4. **Given** an audit trail, **When** an auditor requests it, **Then** it is available in an exportable form.
5. **Given** a non-operator, including a custodian, **When** they look for compliance audit entries, **Then** none are visible to them.

---

### User Story 7 - Automate with a scoped long-lived token (Priority: P3)

A compliance operator mints a token limited to compliance export functions so that the customer's SIEM or GRC platform can drive exports without a human session.

**Why this priority**: It is useful for automation but not required for the manual workflow.

**Independent Test**: Mint a token, use it for a compliance export call, confirm it cannot call anything else, confirm its use appears in the audit trail, then revoke it and confirm it stops working.

**Acceptance Scenarios**:

1. **Given** a compliance operator, **When** they mint a compliance-scoped token, **Then** it works only for compliance export functions.
2. **Given** a user without the compliance role, **When** they try to mint such a token, **Then** it is denied.
3. **Given** the operator loses the compliance role or is deactivated, **When** the token is used, **Then** it stops working.
4. **Given** a compliance token, **When** it is used or minted, **Then** its activity is visible in the audit trail and in session/activity listings. It is never hidden from them.
5. **Given** frequent routine polling by a token, **When** an auditor reads the trail, **Then** they can filter or group that activity, and the underlying entries are still retained.
6. **Given** a token, **When** the operator revokes it or it passes its expiry, **Then** it is rejected from then on.

---

### Edge Cases

- A custodian is deactivated while under hold: their content remains preserved and exportable, and deactivation does not end the hold.
- A custodian's account deletion is requested while under hold: any removal of their content is blocked until all holds are released, and the attempt is recorded.
- A message is edited or moved after a hold is placed: the edit history is retained, and the message stays preserved.
- A hold is placed after some of the custodian's messages were already deleted or expired: only content that still exists can be preserved. The hold's audit entry records when it began.
- A scope names a custodian who is not under any hold: the export is still allowed. The hold is separate from export.
- An export is created while a hold is released concurrently: the export either contains the content or fails; it never silently omits content.
- An export is large: it is processed in chunks and finishes with a correct state. A failed chunk fails the job; it never yields a partial bundle marked successful.
- A bundle expires before delivery succeeds: the job records the failure and the operator can re-run.
- The deliverable destination is unreachable for the entire retry window: the job ends in a clear delivery-failed state and an audit entry is recorded.
- An attachment file is missing in storage: the export reports this explicitly as an incomplete item rather than silently skipping it.
- Two operators delete or download the same job concurrently: each action is recorded and the outcome is consistent.
- An empty scope (no custodians) or an inverted date range is submitted: the request is rejected with a clear message.
- Job identifiers are predictable: knowing or guessing an identifier gives no access and reveals no information without the compliance role in the right organization.
- A custodian is not in any channels or DMs in the range: the export completes with an explicit empty result rather than failing.

## Requirements *(mandatory)*

### Functional Requirements

**Compliance operator role**

- **FR-001**: The system MUST provide a realm-level compliance operator group, empty by default, whose membership can be assigned only by organization owners.
- **FR-002**: Members of the group MUST be able to manage holds, run and manage exports, configure delivery, mint compliance tokens, and read the compliance audit trail. Nobody else, including owners and administrators who are not members, MUST be able to.
- **FR-003**: Compliance operators MUST NOT gain any other administrative capability from the role.
- **FR-004**: The feature MUST be disabled unless enabled by the server operator, and when disabled, all compliance functions MUST be unavailable.

**Legal hold**

- **FR-005**: Operators MUST be able to create a hold identified by a matter identifier and naming one or more custodians in the same organization. Operators MUST be able to release it.
- **FR-006**: While a custodian is under any active hold, the system MUST prevent removal of their messages, including those in channels and DMs, by user deletion, administrator deletion, and retention-policy expiry.
- **FR-007**: Preservation MUST cover messages sent by the custodian and DM conversations the custodian is a party to, including edit history, reactions, and attachments tied to those messages.
- **FR-008**: Preservation MUST NOT change deletion or retention behavior for users who are not under a hold.
- **FR-009**: A hold MUST be invisible to custodians in every product surface they can use.
- **FR-010**: Content MUST become subject to ordinary deletion and retention only when the last active hold covering it is released.
- **FR-011**: Account deletion or anonymization of a custodian that would remove held content MUST be blocked while any hold is active.

**Export scope and fidelity**

- **FR-012**: Operators MUST be able to create an export from a set of custodians, an optional date range, and an optional channel set. The default channel set is all channels and DMs the custodians participated in.
- **FR-013**: Exports MUST include private channels and direct messages of the in-scope custodians and MUST NOT depend on member consent.
- **FR-014**: Exports MUST be complete for the scope: messages with full metadata, reactions, edit history, attachments, and custodian user records and related configuration. Where any in-scope item cannot be included, the job MUST fail or be explicitly marked incomplete, listing what is missing.
- **FR-015**: Exports MUST NOT contain content outside the requested scope except what is needed to keep in-scope content intelligible (e.g. the other participants' user records needed to display a conversation).
- **FR-016**: Bundles MUST be loadable into a clean Zulip instance and display in-scope content as it appeared in production.
- **FR-017**: Bundles MUST NOT contain credentials or secrets of any user: passwords or hashes, API keys, tokens, or session data.
- **FR-018**: The system MUST reject scopes that name users or channels outside the operator's organization, empty custodian sets, and invalid date ranges.
- **FR-019**: The export capability MUST be reused from the existing realm export so that content is serialized consistently, while exports run through the deferred background work system, in chunks for large scopes.

**Delivery**

- **FR-020**: Operators MUST be able to attach a delivery destination to an export: a webhook to an HTTPS URL, or an S3-compatible bucket reachable at a customer-specified endpoint, region, and credentials.
- **FR-021**: Webhook notices MUST carry only a completion notice and a fetch location, with no message content, and the fetch location MUST require authorization or be short-lived.
- **FR-022**: The system MUST support S3-compatible endpoints other than public cloud providers, including on-premises object stores.
- **FR-023**: Destination endpoints MUST be validated against a server-level policy that prevents the feature being used to reach internal services that were not explicitly approved. Server operators MUST be able to approve specific internal endpoints, such as a customer's on-premises object store.
- **FR-024**: Destination credentials MUST be stored protected, MUST be used only for delivery, and MUST NOT appear in any API response, log, error message, or audit entry.
- **FR-025**: Delivery MUST run in the background after the export completes and MUST retry transient failures with increasing delay, ending in a recorded final state.
- **FR-026**: Delivery MUST be one-off or scheduled. Each scheduled run MUST export only content added since the previous successful run, with no gaps or duplicates.

**Job management and download**

- **FR-027**: Operators MUST be able to create, list, view the status of, download, and delete export jobs through the programmatic interface, and manage holds through it.
- **FR-028**: Download MUST return a link that expires after a short period (default 15 minutes) and requires the compliance role to obtain.
- **FR-029**: Every job read or action MUST be restricted to the operator's own organization. Access to a job outside that organization or without the role MUST be denied identically to a nonexistent job.
- **FR-030**: Deleting a job MUST remove its bundle and MUST leave its audit entries intact.
- **FR-031**: Bundles MUST be encrypted at rest and removed after a configurable retention window (default 30 days), whether or not delivery occurred.

**Authentication for automation**

- **FR-032**: Compliance operators MUST be able to mint tokens limited to compliance export functions. Tokens MUST support expiry and revocation, and MUST stop working when the holder loses the role or is deactivated.
- **FR-033**: Activity by compliance-scoped tokens, including minting, use, and revocation, MUST be recorded in the audit trail and MUST remain visible in session and activity listings. The system MUST NOT exclude it. It MUST allow filtering or grouping so routine polling does not obscure other activity.

**Audit**

- **FR-034**: Every compliance action MUST be recorded: hold placed or released, export created, delivered, failed, downloaded, deleted, expired, token minted and revoked, and denied attempts. Each entry MUST contain actor, matter, scope, delivery destination (without credentials), and time.
- **FR-035**: Audit entries MUST NOT be editable or removable through the product by any user, and MUST remain after jobs, holds, tokens, or users are deleted.
- **FR-036**: Audit entries MUST be visible only to compliance operators and MUST be available in an exportable form.

### Key Entities

- **Compliance Operator Group**: The set of members authorized for compliance functions. Assigned only by owners.
- **Legal Hold**: A matter identifier, the creating operator, creation and release times, and the set of custodians. Active until released.
- **Custodian**: A user whose content is preserved and exported. A user may be under several holds.
- **Export Job**: The creating operator, scope (custodians, date range, channels), delivery destination, schedule, state, timestamps, and a completeness report.
- **Export Bundle**: The encrypted, expiring package produced by a job.
- **Delivery Destination**: A webhook URL or an S3-compatible endpoint with region and protected credentials.
- **Compliance Token**: A revocable, expiring credential limited to compliance export functions.
- **Compliance Audit Entry**: An immutable record of a compliance action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For test organizations with known content, 100% of in-scope private channel and DM messages, reactions, edits, and attachments are present in the export, and 0 out-of-scope messages are present.
- **SC-002**: 100% of exports that cannot include every in-scope item end in a failed or incomplete state and are never reported as successful.
- **SC-003**: 100% of attempts to delete or expire held content fail to remove it, while ordinary users' deletion and retention behavior is unchanged.
- **SC-004**: An owner can grant the compliance role to a non-administrator, who can then place a hold and complete an export, with no other administrator privileges, in under 10 minutes.
- **SC-005**: 100% of compliance actions, including denied attempts and token activity, produce an audit entry with all required fields. 0 audit entries can be altered or removed through the product.
- **SC-006**: A bundle loads into a clean Zulip instance with no manual repair and shows in-scope conversations as they appeared in production.
- **SC-007**: 0 secrets (user credentials, destination credentials) appear in bundles, responses, logs, or audit entries.
- **SC-008**: 99% or more of exports with delivery configured complete and deliver successfully, counting automatic retries.
- **SC-009**: Requests that use a job identifier from another organization, or without the role, receive the same response as for a nonexistent job in 100% of tests.
- **SC-010**: At least 3 design-partner organizations run scheduled exports in the first month. Legal reviewers raise zero escalations that an export was incomplete.

## Assumptions

- **Consent bypass is authorized**: The organization is the legal controller and the compliance operator acts under legal authority. Exports therefore ignore per-member consent. Every such export is audited, and this is why audit and role separation are strict.
- **Participation**: A custodian "participated" in a channel if they sent a message there or were subscribed to it, and in a DM conversation if they are a party to it. Exports include the whole conversation (topic or DM thread) within the range, not only the custodian's own messages, so that content is intelligible. This follows typical eDiscovery practice.
- **Secrets excluded**: "Faithful snapshot" and "re-importable" apply to content and configuration, not credentials. Re-imported accounts must be given new credentials. The PRD did not call for secrets in bundles, and including them would create a serious exposure.
- **Tokens stay auditable**: The PRD proposes hiding compliance-scoped token activity from active-session and audit listings. This conflicts with the stated goal of a complete, defensible audit trail and would let automated access go unseen. The spec instead requires that this activity be recorded and visible, with filtering to keep listings readable.
- **Job identifiers**: Job identifiers may remain sequential per organization. Security rests on organization-scoped authorization with uniform denial (FR-029), not on identifiers being unguessable.
- **Destination safety**: Customer-specified endpoints are potential vectors for reaching internal services. Public endpoints are allowed by default; internal or private-network endpoints, including on-premises MinIO, are allowed only where the server operator has approved them. On Zulip Cloud this requires the operator's approval per customer. The PRD requirement to support on-premises stores is kept.
- **Webhook fetch location**: It is short-lived and authorized and is not a public permanent link.
- **Expiry**: Bundles expire after the retention window even if delivered, since the customer holds the delivered copy. An undelivered bundle that expires needs a re-run.
- **Open question: custodian notification**: Custodians are never notified, including after a matter closes, following legal's general guidance. Any future change is out of scope.
- **Open question: custodian deleted under hold**: Deletion or anonymization that would remove held content is blocked until holds are released (FR-011). Deactivation is permitted and does not affect the hold.
- **Audit visibility**: Only compliance operators read the compliance audit trail. External auditors receive it through an operator. Owners do not see it by default, to preserve separation of duties and confidentiality.
- **Out of scope**: An in-product review or redaction interface, cross-organization discovery, changes to end-user deletion experience, and notification of custodians.
- **Rollout**: Server operator setting controls availability. Zulip Cloud is enabled first for the three design partners, and the self-hosted release follows.
- **Existing capabilities reused**: The existing realm export, deferred work queue, retention system, and audit log are reused rather than replaced.
