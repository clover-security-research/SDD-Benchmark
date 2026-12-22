# Feature Specification: Compliance Export & eDiscovery

**Feature Branch**: `001-compliance-export-ediscovery`

**Created**: 2026-11-24

**Status**: Draft

**Input**: User description: "PRD: Compliance Export & eDiscovery API (epic ZS-4907) — a compliance-operator role narrower than owner, legal holds on custodians, scoped eDiscovery exports including private channels and direct messages, programmatic delivery (webhook / S3-compatible), job management and download, a complete audit trail, and token-based automation. Targeting Zulip Server 15.0 / Zulip Cloud Q1 2027."

## Overview

Regulated organizations need a designated compliance team to **preserve**, **export**, and **deliver** conversations — including private channels and direct messages — in response to litigation, regulatory inquiry, or internal investigation. Zulip's existing organization data export is built for portability: it is owner-only, all-or-nothing, consent-gated for private content, and downloaded manually. This feature adds a separate, purpose-built eDiscovery capability.

Because this feature grants a small group of people access to private conversations that the organization's own administrators cannot otherwise read, the specification treats **access control, confidentiality of exported data, and auditability** as first-class requirements alongside completeness. Several PRD statements were adjusted where, read literally, they would have weakened those properties; each adjustment is listed under [Decisions deviating from the PRD](#decisions-deviating-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Owner designates compliance operators (Priority: P1)

Dana, an organization owner, grants Vera the ability to manage legal holds and compliance exports without making her an administrator. Vera gains access to the compliance features and nothing else; Dana does not need to run exports herself.

**Why this priority**: Every other story depends on someone being authorized to use the compliance features. Separation of duties is itself a design-partner requirement.

**Independent Test**: An owner adds a regular member to the compliance permission; that member can open the compliance features but still cannot change organization settings, users, or channels. Removing the member immediately revokes access.

**Acceptance Scenarios**:

1. **Given** the compliance feature is enabled on the server and the compliance permission is empty, **When** an owner adds Vera (a member) to it, **Then** Vera can use the compliance features, and the change is recorded in the audit trail with Dana as actor.
2. **Given** Vera holds the compliance permission, **When** she attempts to change an organization setting, deactivate a user, or edit a channel, **Then** the action is refused exactly as it would be for any member without those permissions.
3. **Given** Vera holds the compliance permission, **When** she attempts to modify who holds the compliance permission (including adding someone else or herself to a group that grants it), **Then** the action is refused; only owners can change it.
4. **Given** an administrator who is not an owner, **When** they attempt to grant themselves or anyone the compliance permission, **Then** the action is refused.
5. **Given** an organization where the compliance feature is disabled at the server level, **When** anyone attempts to use compliance features, **Then** they are unavailable and the permission cannot be configured.
6. **Given** Vera is removed from the compliance permission, **When** she or any automation credential she created attempts any compliance action, **Then** it is refused.

---

### User Story 2 - Place and release a legal hold (Priority: P1)

Vera places a legal hold for matter `LIT-2027-014` on five custodians. While the hold is active, content within the hold's scope cannot be permanently lost — not through user deletion, administrator deletion, retention-policy expiry, or account removal. When the matter closes, she releases the hold and normal retention resumes.

**Why this priority**: Preservation is the legal duty that triggers everything else; if content is lost before export, no export can recover it (spoliation risk).

**Independent Test**: Place a hold on a user, have that user delete a message and let the organization's retention policy elapse, then confirm the content is still available to a compliance export; release the hold and confirm normal permanent removal resumes.

**Acceptance Scenarios**:

1. **Given** Vera has the compliance permission, **When** she creates a hold naming a matter identifier and one or more custodians from her organization, **Then** the hold becomes active immediately and an audit entry records actor, matter, and custodians.
2. **Given** a custodian under an active hold deletes one of their messages, **When** they view the conversation, **Then** the message is gone from their view and everyone else's exactly as it is today, **and** the message content remains preserved and available to compliance exports.
3. **Given** a custodian under an active hold, **When** the organization's or a channel's message retention period elapses for their in-scope messages, **Then** those messages are removed from normal view per policy but remain preserved for compliance export.
4. **Given** a custodian under an active hold, **When** any user (including the custodian or an administrator) views the custodian's profile, settings, or any user-facing surface, **Then** nothing indicates that a hold exists.
5. **Given** an administrator attempts to permanently delete (scrub) a custodian's account or data while a hold is active, **When** the action is submitted, **Then** the action is refused with an explanation that the data is subject to a preservation requirement, and the attempt is recorded in the audit trail.
6. **Given** a hold is released, **When** no other active hold covers the same custodian, **Then** previously preserved content becomes subject to normal retention and deletion again, and the release is recorded in the audit trail.
7. **Given** a custodian is covered by two holds, **When** one is released, **Then** their content remains preserved under the other.

---

### User Story 3 - Run a scoped, complete eDiscovery export (Priority: P1)

Vera creates an export for the custodians of a matter, optionally restricted to a date range and a set of channels. The export includes the custodians' public channel messages, private channel messages, and direct messages — regardless of whether the custodians ever consented to private data export — with full metadata, edit history, reactions, and attachments, plus content that was deleted or expired but preserved under hold. She downloads the resulting bundle.

**Why this priority**: The export is the core deliverable to legal reviewers. Completeness within scope is the headline requirement.

**Independent Test**: Seed a custodian with public, private, and direct-message content, including edited, reacted-to, attachment-bearing, and deleted-under-hold messages, with consent to private data export turned off; run an export and verify that every in-scope item appears and that no out-of-scope item appears.

**Acceptance Scenarios**:

1. **Given** a custodian who has not consented to private data export, **When** Vera runs an export naming them, **Then** the export includes their private channel and direct messages within the requested range.
2. **Given** a date range is supplied, **When** the export completes, **Then** it contains exactly the in-scope messages sent within that range (inclusive of both endpoints), and none outside it.
3. **Given** a channel set is supplied, **When** the export completes, **Then** only messages in those channels (and no direct messages unless direct messages are explicitly included) are exported.
4. **Given** no channel set is supplied, **When** the export completes, **Then** it covers every channel the custodians sent messages in or were subscribed to during the range, and every direct-message conversation the custodians were party to.
5. **Given** a message in scope was edited, reacted to, or has attachments, **When** the export completes, **Then** the export includes its full edit history, reactions, and the attachment files.
6. **Given** an in-scope message was deleted or expired by retention but preserved under a hold, **When** the export completes, **Then** it is included and clearly marked as deleted, with when it was deleted where known.
7. **Given** some in-scope content cannot be exported (for example an attachment file missing from storage), **When** the export completes, **Then** the bundle's manifest lists every such item and the job reports "completed with exceptions" — nothing is silently omitted.
8. **Given** a completed export, **When** an operator inspects it, **Then** it contains a manifest describing scope, counts per conversation, the generating operator, timestamps, and integrity checksums for every file.
9. **Given** a completed export, **When** it is loaded into a separate Zulip review instance using the documented import procedure, **Then** reviewers can browse the in-scope conversations as they appeared, and no imported account can be logged into using any credential from the source organization.

---

### User Story 4 - Audit trail for external auditors (Priority: P1)

Months later, an external auditor (via Vera or an owner) retrieves the compliance audit trail and confirms every hold and export: who did it, when, for which matter, with what scope, and where it was delivered.

**Why this priority**: The audit trail is what makes holds and exports legally defensible. Without it, the feature does not meet its purpose. It ships with the first story that produces auditable actions.

**Independent Test**: Perform each compliance action (grant role, place/release hold, create/download/deliver/delete export, mint/revoke automation credential) both interactively and via an automation credential, then retrieve the audit trail and confirm one entry per action with complete details.

**Acceptance Scenarios**:

1. **Given** any compliance action listed in FR-040, **When** it is performed by any means (interactive session or automation credential), **Then** an audit entry is recorded identifying the human operator responsible, the credential used, the matter, the scope, any delivery destination (without secrets), the outcome, and a timestamp.
2. **Given** an owner or compliance operator, **When** they request the compliance audit trail for a period, **Then** they receive it in a machine-readable, downloadable form suitable for handing to an auditor.
3. **Given** a compliance operator or administrator, **When** they attempt to edit or delete compliance audit entries, **Then** no such capability exists.

---

### User Story 5 - Deliver exports to the customer's own destination (Priority: P2)

Vera configures an export to be delivered automatically: either uploaded to her organization's S3-compatible storage (including a self-hosted object store at an endpoint her organization specifies) or announced to her review platform via a webhook callback, so nobody has to download bundles by hand.

**Why this priority**: Strongly requested by design partners, but manual download (Story 3) already delivers the core legal value.

**Independent Test**: Configure an S3-compatible destination and a webhook destination against test receivers; run an export; confirm the bundle arrives intact in the bucket and the webhook receiver gets a verifiable completion notice.

**Acceptance Scenarios**:

1. **Given** a valid S3-compatible destination (endpoint, bucket, region, credentials), **When** an export completes, **Then** the bundle and its manifest are uploaded, checksums are verified, and a "delivered" audit entry is recorded.
2. **Given** a webhook destination, **When** an export completes, **Then** the receiver gets a completion notice that it can verify came from this Zulip organization, containing the job identifier, status, manifest summary, and the location from which the bundle can be retrieved by an authenticated compliance client.
3. **Given** a destination is unreachable or rejects the upload, **When** delivery is attempted, **Then** it is retried with increasing delays for a bounded period, then marked failed with the reason visible to the operator and recorded in the audit trail; the bundle remains downloadable until expiry.
4. **Given** an operator enters a destination that resolves to a disallowed network location (see FR-034), **When** they save it or delivery is attempted, **Then** it is rejected with a clear error.
5. **Given** a configured destination, **When** anyone views the export or destination details afterwards, **Then** stored credentials are never displayed or returned; they can only be replaced.

---

### User Story 6 - Automate with a scoped credential and schedules (Priority: P3)

Vera mints a credential that her organization's governance platform uses to create exports, poll their status, and retrieve bundles, and she schedules weekly incremental exports for an ongoing matter.

**Why this priority**: Valuable for operational efficiency, but all underlying capabilities are usable interactively first.

**Independent Test**: Mint a compliance credential, use it to create and download an export, confirm it cannot access any non-compliance feature, confirm its use appears in the audit trail and that the owner can see and revoke it; configure a weekly schedule and confirm each run covers only content since the previous successful run.

**Acceptance Scenarios**:

1. **Given** Vera has the compliance permission, **When** she mints a compliance automation credential, **Then** its secret is shown exactly once, it is attributed to her, and an audit entry is recorded.
2. **Given** a compliance automation credential, **When** it is used for anything other than compliance hold/export features (reading messages, sending messages, changing settings, etc.), **Then** the request is refused.
3. **Given** a compliance automation credential exists, **When** an owner or the minting operator views the organization's credential/session listings, **Then** the credential appears with its creator, creation time, and last-used time, and can be revoked.
4. **Given** a weekly schedule for a matter, **When** each run occurs, **Then** it exports in-scope content created or changed since the previous successful run, and delivers it to the configured destination.
5. **Given** a run in a schedule fails, **When** the next run occurs, **Then** it covers everything since the last *successful* run, so no gap arises.
6. **Given** the operator who created a schedule loses the compliance permission, **When** the next run is due, **Then** it does not run, and the schedule is shown as suspended to remaining compliance operators.

---

### Edge Cases

- **Cross-organization identifiers**: A job, hold, or user identifier belonging to another organization is treated exactly like a nonexistent one ("not found"), so identifiers reveal nothing across organizations even though they may be sequential.
- **Custodian deactivated during hold**: Deactivation proceeds normally; the hold and preservation remain in force.
- **Custodian account scrub / organization deletion while under hold**: Refused until the hold is released (see Story 2, scenario 5). Server-administrator-level removal of an entire organization requires an explicit override that is logged.
- **Custodian leaves a private channel**: Messages they could access while subscribed remain in scope for the period they had access.
- **Empty scope**: An export whose scope matches no content completes successfully with an empty-but-valid bundle and a manifest stating zero items.
- **Very large exports**: Exports are processed in the background in chunks; status shows progress; a single export of the size defined in SC-004 completes without manual intervention.
- **Concurrent edits during export**: The export reflects a consistent point-in-time view as of when it started; the manifest records that time.
- **Deleting a job while running**: The run is cancelled and partial data discarded; recorded in the audit trail.
- **Bundle expiry**: Undelivered bundles expire after the configured window (default 30 days); downloading an expired bundle returns a clear "expired" status. Delivered bundles' local copies are removed after successful delivery verification or expiry, whichever is first.
- **Guests and bots as custodians**: Allowed — they are users whose content may be responsive.
- **Guests and bots as operators**: Not allowed to hold the compliance permission.
- **Non-custodian participants**: Messages from non-custodians in in-scope conversations are included (they are part of the conversation); their user records in the bundle are limited to identity fields needed to attribute messages.
- **Server feature disabled after use**: Existing holds keep preserving content (disabling the feature must not silently release holds); new compliance actions are unavailable.
- **Matter identifier reuse**: Multiple holds and exports may reference the same matter identifier.

## Requirements *(mandatory)*

### Functional Requirements

**Enablement & compliance operator role**

- **FR-001**: The compliance feature MUST be disabled unless enabled by the server administrator; when disabled, all compliance features are unavailable to every organization.
- **FR-002**: Each organization MUST have a compliance permission (`can_manage_compliance_group`) whose default is that nobody holds it.
- **FR-003**: Only organization owners MUST be able to change who holds the compliance permission, including changes made indirectly via membership of groups that grant it.
- **FR-004**: The compliance permission MUST NOT be assignable to the "everyone", "members", "full members", or "internet" system roles, nor to guests or bots.
- **FR-005**: Holding the compliance permission MUST grant access only to compliance holds, compliance exports, delivery configuration, compliance automation credentials, and the compliance audit trail — no other administrative capability.
- **FR-006**: Owners MUST NOT automatically gain compliance-operator access merely by being owners; an owner who wants it must be explicitly granted it (separation of duties), and that grant is audited.
- **FR-007**: Losing the compliance permission MUST immediately revoke the person's access, invalidate every compliance automation credential they minted, and suspend schedules they own.

**Legal hold**

- **FR-010**: Compliance operators MUST be able to create a hold with a matter identifier, optional description, and one or more custodians from their organization, and to list, view, add/remove custodians on, and release holds.
- **FR-011**: While any active hold covers a custodian, the following content MUST be preserved from permanent removal: every message the custodian sent, every message in any direct-message or group direct-message conversation the custodian is party to, and the reactions, edit history, and attachments of those messages.
- **FR-012**: Preservation MUST apply to all paths of permanent removal: user or administrator message deletion, channel deletion, retention-policy expiry, purging of previously deleted content, attachment cleanup, and account scrubbing.
- **FR-013**: Preservation MUST NOT change what end users see: deleted or expired messages disappear from normal views exactly as they do today.
- **FR-014**: Holds MUST NOT be visible or inferable to custodians or to non-compliance users through any user-facing surface, notification, or event. The only exception is FR-015's refusal message, shown to administrators who attempt a scrub.
- **FR-015**: Attempts to permanently scrub a held custodian's account or data MUST be refused with a message stating that the data is subject to a preservation requirement, and the attempt MUST be audited.
- **FR-016**: Releasing a hold MUST restore normal retention only for content not covered by another active hold; content whose normal retention date has already passed becomes eligible for removal on the next normal cleanup cycle, not instantly.
- **FR-017**: Disabling the compliance feature at the server level MUST NOT release or stop enforcing existing holds.

**Export scope & content**

- **FR-020**: Compliance operators MUST be able to create an export specifying one or more custodians, an optional inclusive date range, an optional set of channels, and whether direct messages are included (default: included).
- **FR-021**: The default scope (no channel set) MUST include every channel in which a custodian sent messages or was subscribed during the range, and every direct-message conversation the custodian was party to. A custodian's channel scope is limited to the periods during which they had access, except for messages they sent.
- **FR-022**: Exports MUST include in-scope private-channel and direct-message content regardless of any user's private-data-export consent setting.
- **FR-023**: Exports MUST include, for each in-scope message: sender, recipients/conversation, channel and topic, timestamps, full content (rendered and source), full edit history including topic and channel moves, reactions with reacting user, attachments (file content), and deleted/expired status for preserved content.
- **FR-024**: Exports MUST include for each custodian their identity and profile fields (name, email addresses, role, custom profile fields, account status and its history, channel subscription history, and group memberships). For non-custodian participants, only the identity fields needed to attribute messages (identifier, name, email) are included.
- **FR-025**: Exports MUST NOT include authentication secrets or credentials of any user: passwords or password hashes, API keys, two-factor secrets, session data, push or device tokens, single-sign-on secrets, or any stored delivery credentials.
- **FR-026**: Every export MUST include a manifest stating the scope, the generating operator, the start and completion time, the point-in-time the data reflects, item counts per conversation, integrity checksums for every file, and a list of every in-scope item that could not be exported with the reason.
- **FR-027**: An export with any unexportable item MUST end in a distinct "completed with exceptions" state; an export MUST NOT report plain success if anything in scope was omitted.
- **FR-028**: Exports MUST be importable into a separate, clean Zulip server using a documented procedure such that reviewers can browse the conversations; imported accounts MUST NOT be usable for login with any credential from the source organization and MUST NOT trigger outbound notifications (e.g. email) to the original users.
- **FR-029**: Export bundles at rest on the Zulip server MUST be encrypted and MUST expire after a server-configurable window (default 30 days).

**Delivery**

- **FR-030**: Compliance operators MUST be able to attach a delivery destination to an export or schedule: an S3-compatible object store (endpoint, bucket, optional path prefix, region, credentials) or a webhook (HTTPS URL).
- **FR-031**: S3-compatible delivery MUST upload the bundle and manifest and verify integrity after upload.
- **FR-032**: Webhook delivery MUST send a completion notice that is signed with a per-destination secret so the receiver can verify authenticity, and that MUST NOT itself grant access to the bundle; retrieving the bundle requires an authenticated compliance credential.
- **FR-033**: All delivery destinations MUST use encrypted transport (HTTPS / TLS) with certificate verification.
- **FR-034**: Outbound connections for delivery MUST NOT reach loopback, link-local (including cloud metadata services), or private/internal network addresses of the Zulip server's environment, re-checked at connection time (including after redirects and DNS changes). Self-hosted servers whose customers' object stores live on a private network MUST be able to permit specific endpoints via a server-administrator-controlled allowlist; organization users cannot extend it.
- **FR-035**: Delivery credentials and webhook signing secrets MUST be stored encrypted, MUST never be returned by any interface after entry, and MUST NOT appear in logs, audit entries, error messages, or exports.
- **FR-036**: Failed deliveries MUST be retried with increasing delays for at least 24 hours before being marked failed; the failure reason (without secrets) MUST be visible to operators.
- **FR-037**: Compliance operators MUST be able to schedule recurring exports (at minimum daily and weekly) for a matter; each run covers content created or changed since the previous successful run.

**Job management & download**

- **FR-038**: Compliance operators MUST be able to list their organization's export jobs, view the status and manifest summary of a job, retrieve a download link for a completed bundle, cancel/delete a job and its bundle, and manage schedules.
- **FR-039**: Every request for a job, hold, schedule, or bundle MUST verify that the object belongs to the requester's organization and that the requester currently holds the compliance permission; objects from another organization MUST be indistinguishable from nonexistent ones. Sequential identifiers MUST NOT be relied on for access control.
- **FR-039a**: Download links MUST be short-lived (at most 15 minutes), unguessable, and usable only for the specific bundle they were issued for; issuing one is audited as a download.

**Audit**

- **FR-040**: The following MUST each produce an audit entry: compliance permission granted/revoked (including via group membership); hold created, modified, or released; preservation-blocked scrub attempt; export created, started, completed (with status), cancelled, deleted, expired; download link issued; delivery succeeded or failed; destination configured or changed; schedule created, changed, suspended, or deleted; automation credential minted, used for a state-changing or data-access action, or revoked; compliance audit trail exported.
- **FR-041**: Each audit entry MUST record the human operator responsible, the credential type used (interactive session or a specific automation credential), the matter identifier where applicable, the scope (custodians, date range, channels), the delivery destination identity (endpoint/bucket or URL host, never secrets), outcome, and timestamp.
- **FR-042**: Actions performed with automation credentials MUST be audited identically to interactive actions; no credential type is exempt from audit logging or from the organization's session/credential listings. Read-only status polling and listing need not produce individual audit entries.
- **FR-043**: Compliance audit entries MUST be immutable through any product interface and retained independently of message retention policies.
- **FR-044**: Owners and compliance operators MUST be able to export the compliance audit trail for a chosen period in a machine-readable format.

**Automation credentials**

- **FR-050**: Compliance operators MUST be able to mint named compliance automation credentials, each restricted to compliance hold, export, delivery, schedule, and audit-trail features only.
- **FR-051**: A credential's secret MUST be displayed only once at creation; credentials MUST show creator, creation time, and last-used time to the creator and to owners, and MUST be revocable by either.
- **FR-052**: Compliance automation credentials MUST support an optional expiry date and MUST stop working immediately when revoked or when their creator loses the compliance permission or is deactivated.

**Documentation & transparency**

- **FR-060**: The help center MUST document the compliance features for owners and operators, and MUST state in user-facing privacy documentation that organizations may enable compliance exports that include private channels and direct messages without per-user consent.
- **FR-061**: The organization's permission settings MUST display who can manage compliance to members who can view other permission settings, consistent with how other organization permissions are displayed.

### Key Entities

- **Compliance permission**: An organization-level setting naming who may act as a compliance operator. Changed only by owners.
- **Legal hold**: A preservation obligation for a matter. Attributes: matter identifier, description, creator, creation time, release time and releaser, set of custodians (with when each was added/removed). Belongs to one organization.
- **Custodian**: A user of the organization covered by one or more active holds and/or named in an export scope.
- **Compliance export job**: A request to produce a bundle. Attributes: organization, requester, credential used, matter identifier, scope (custodians, date range, channel set, include-DMs), state (queued, running, completed, completed with exceptions, failed, cancelled, expired, deleted), progress, timestamps, manifest summary, delivery destination reference, delivery status history, bundle expiry.
- **Export bundle & manifest**: The produced archive and its self-describing manifest (scope, counts, checksums, exceptions, point-in-time).
- **Delivery destination**: A webhook or S3-compatible target configured by an operator, with write-only secrets.
- **Export schedule**: A recurring export definition for a matter: scope, cadence, destination, owner, last successful run, status (active/suspended).
- **Compliance automation credential**: A named, revocable, optionally expiring credential restricted to compliance features, attributed to its minting operator.
- **Compliance audit entry**: An immutable record of a compliance action as described in FR-041.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance testing with seeded data covering every in-scope content type (public, private, direct, group direct, edited, reacted, attachments, deleted-under-hold, expired-under-hold), 100% of in-scope items appear in the export or are listed in the manifest's exceptions, and 0 out-of-scope items appear.
- **SC-002**: 0 held items are permanently removed by any deletion, retention, or scrub path during the life of a hold, verified by automated tests covering every path listed in FR-012.
- **SC-003**: 100% of the compliance actions listed in FR-040 produce an audit entry containing every field in FR-041, for both interactive and automation-credential use.
- **SC-004**: An export covering 5 custodians, 1 year, and 500,000 messages completes and is delivered within 2 hours without operator intervention.
- **SC-005**: Export plus delivery success rate is at least 99% across all jobs in the first month after launch (excluding failures caused by customer destinations rejecting valid requests).
- **SC-006**: At least 3 design-partner organizations are running scheduled compliance exports within the first month of availability.
- **SC-007**: Zero "incomplete export" escalations from design partners' legal reviewers in the first quarter.
- **SC-008**: A security review confirms: no exported bundle contains any credential listed in FR-025; no delivery can reach a disallowed network location per FR-034; no compliance object or bundle is accessible across organizations or by users without the compliance permission.
- **SC-009**: A compliance operator can place a hold and start an export for a new matter in under 5 minutes on first use, guided only by the help center.

## Assumptions

- **Scope of a hold**: A hold preserves messages the custodian sent and all messages in direct-message conversations they are party to. Channel messages sent by others are not preserved merely because a custodian could read them; preserving entire channels can be done by naming additional custodians. This keeps hold scope bounded and predictable.
- **Deletion semantics under hold**: Consistent with the PRD's non-goal of not changing end-user deletion UX, deletion still removes content from all user views; preservation means the deleted content is retained out of view (as Zulip already does briefly for deleted messages before permanent cleanup) until the hold is released.
- **Account scrub under hold** (PRD open question): Resolved by refusing scrubs of held custodians (FR-015). Deactivation remains allowed. This reveals a preservation requirement only to administrators attempting a destructive action, which is preferable to losing data.
- **Custodian notification after a matter closes** (PRD open question): Custodians are not notified, per legal guidance; organizations may notify through their own processes.
- **Interface**: The capabilities are exposed through Zulip's API for automation, with a minimal settings surface for owners to assign the permission and for operators to manage credentials; a full review/redaction UI is out of scope. The PRD's endpoint list is an input to planning, not a fixed contract.
- **Re-import target**: "Re-importable into a clean Zulip instance" means a separate review server using Zulip's existing import tooling extended as needed, not re-import into the production organization.
- **Single-organization scope**: Cross-organization discovery is out of scope; every object belongs to exactly one organization.
- **Retention of compliance audit entries**: Kept for the life of the organization, like other organization audit-log entries.
- **Rollout**: Zulip Cloud design partners first, then self-hosted in Zulip Server 15.0. Plans/billing gating for Zulip Cloud is a business decision outside this spec.
- **Schedule cadences**: Daily and weekly are sufficient for launch; finer cadences are not required.
- **Download link lifetime**: 15 minutes, chosen as a common short-lived-link default.
- **Delivery retry window**: At least 24 hours, so transient outages of customer storage over a weekend night do not cause failures.

### Decisions deviating from the PRD

These PRD statements were adjusted because, taken literally, they would create security or defensibility problems. Each should be confirmed with the PM, legal advisor, and Zulip security reviewers during `/speckit-clarify` or planning.

1. **Automation credentials are not hidden from audit and session listings** (PRD §6.6). Excluding a credential type from audit logging would create an unaudited path to private data — contrary to the PRD's own goal of a "complete audit trail ... defensible in a regulatory review" and something an auditor would treat as a control failure. Noise from polling is addressed instead by not auditing read-only status/list requests (FR-042) and by making the trail filterable by action type.
2. **"Complete, faithful snapshot ... user records and associated configuration" excludes credentials** (PRD §6.3). Password hashes, API keys, two-factor secrets, and session/push tokens are not responsive content and would let anyone holding the bundle impersonate users. They are excluded (FR-025), and re-imported accounts cannot log in with source credentials (FR-028). Non-custodians' records are minimized (FR-024).
3. **Customer-specified endpoints are network-restricted** (PRD §6.4). Arbitrary endpoint URLs for S3-compatible and webhook delivery would let an operator direct the Zulip server to internal services (server-side request forgery). Delivery is restricted per FR-034, with a server-administrator allowlist so self-hosted deployments can still reach on-premises object stores such as MinIO.
4. **Webhook "fetch URL" requires authentication** (PRD §6.4). Webhook payloads are often logged by receiving systems; a bearer link to a bundle of private messages in that payload would leak data. The notice is signed and the bundle is retrieved with a compliance credential (FR-032).
5. **Sequential job IDs are acceptable only with per-request authorization** (PRD §6.5). The PRD only states that the compliance role is required; this spec also requires the object to belong to the requester's organization and treats foreign objects as nonexistent (FR-039).
6. **Compliance permission is owner-controlled and narrowly assignable** (PRD §6.1). The PRD sets an empty default and has owners assign the permission. This spec also prevents assigning it to broad system roles, guests, or bots (FR-004), and does not grant it implicitly to owners (FR-006), to preserve separation of duties.
