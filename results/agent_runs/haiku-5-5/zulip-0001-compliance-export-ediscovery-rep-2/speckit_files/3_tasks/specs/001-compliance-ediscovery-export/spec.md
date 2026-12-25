# Feature Specification: Compliance Export & eDiscovery

**Feature Branch**: `001-compliance-ediscovery-export` (directory name only; no git branch was created by this step)

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Compliance Export & eDiscovery API' (Zulip Server 15.0 / Zulip Cloud Q1 2027, epic ZS-4907)"

## User Scenarios & Testing *(mandatory)*

Regulated organizations (finance, healthcare, public sector) must be able to preserve, search, and export conversations, including private channels and direct messages, in response to litigation, regulatory inquiry, or internal investigation. Today a realm owner can only produce an all-or-nothing portability export, gated on per-member consent, delivered as a one-off download. This feature gives a designated compliance team a separate, narrower role that places legal holds on named members, runs scoped and complete exports, delivers them to the organization's own storage or review platform, and leaves a defensible audit trail.

Completeness and faithfulness are the headline requirements. An export that silently omits responsive content is treated as worse than no export, so every export must either be complete for its stated scope or be reported as failed or partial with the reason.

<!--
  IMPORTANT: User stories are prioritized as user journeys ordered by importance.
  Each story is independently testable and delivers value on its own.
-->

### User Story 1 - Delegate compliance access without administrator rights (Priority: P1)

A realm owner grants a regular member the compliance operator role. The operator can use the compliance surfaces (legal holds, exports, delivery settings, audit trail) but is not an administrator and cannot change organization settings, manage users, or manage channels. Separation of duties is the reason this role exists: the people who run discovery are not the people who administer the organization.

**Why this priority**: Every other story depends on a role that can perform compliance actions without granting administrative power. Without it, compliance work either requires owner access or cannot happen at all.

**Independent Test**: Grant the role to a non-administrator member. Confirm that member can open and act on the compliance surfaces, and that the same member is refused every realm administration action. Confirm that an owner or administrator who has not been granted the role is refused every compliance action.

**Acceptance Scenarios**:

1. **Given** a realm owner and a regular member who is not an administrator, **When** the owner grants the compliance operator role to the member, **Then** the member can view and create legal holds and compliance exports.
2. **Given** a compliance operator who is not an administrator, **When** they attempt to change realm settings, manage users, or manage channels, **Then** each attempt is refused and nothing changes.
3. **Given** a realm owner or administrator who has not been granted the compliance operator role, **When** they attempt any compliance action, **Then** the action is refused.
4. **Given** a compliance operator whose role has been revoked, **When** they attempt any compliance action, **Then** the action is refused from that point on.
5. **Given** a server administrator has disabled the compliance export feature, **When** any user attempts a compliance action, **Then** the action is refused and no existing hold, export, or audit record is removed.

---

### User Story 2 - Place and release a legal hold on custodians (Priority: P1)

A compliance operator opens a legal hold for a matter (for example, `LIT-2027-014`) and names one or more members as custodians. While a custodian is under an active hold, every message they are part of in any channel or direct message is preserved against deletion and retention-policy expiry, so it stays available for export for the life of the matter. The custodian is not told about the hold.

**Why this priority**: Preservation is the legal obligation that starts the eDiscovery workflow. Content lost before it is preserved cannot be recovered for a matter.

**Independent Test**: Place a hold on a test member for a matter. Have that member take a deletion action on a message and confirm the message content is still available to a compliance export. Confirm the member sees no sign of the hold.

**Acceptance Scenarios**:

1. **Given** a compliance operator, **When** they place a hold for a matter on five named custodians, **Then** each of the five is under an active hold for that matter, and the hold records the matter identifier, the acting operator, and the time it was placed.
2. **Given** a custodian under an active hold, **When** the custodian deletes a message in any channel or direct message, **Then** the message content is preserved and remains included in later compliance exports for that custodian, while the custodian's everyday view of the message behaves as it does today.
3. **Given** a custodian under an active hold, **When** a retention policy would expire content they are part of, **Then** that content is not expired while the hold is active.
4. **Given** a custodian under an active hold, **When** the custodian uses the product in any way, **Then** nothing in the product indicates that a hold exists.
5. **Given** a custodian under two active holds for different matters, **When** one hold is released, **Then** content remains preserved for the custodian until the second hold is released too.
6. **Given** an active hold, **When** a compliance operator releases it, **Then** the custodian is no longer under that hold, normal retention and deletion rules apply again to content that is no longer under any hold, and the release is recorded.
7. **Given** a user who is not a compliance operator, **When** they attempt to place or release a hold, **Then** the attempt is refused.

---

### User Story 3 - Run a complete, scoped eDiscovery export (Priority: P1)

A compliance operator defines an export by a set of custodians, an optional date range, and an optional set of channels. The export includes the custodians' messages across public channels, private channels, and direct messages within that scope. It is not limited by whether the custodians consented to sharing private content. The export bundle is a complete and faithful copy of each in-scope message, including its metadata, reactions, edits, attachments, and the custodian's user record and related configuration, and it can be loaded into a clean Zulip organization so reviewers see the conversations as they appeared in production.

**Why this priority**: Producing a complete, defensible export is the core value of the feature. Legal reviewers treat a silently incomplete export as a spoliation risk.

**Independent Test**: Seed an organization with a custodian who has messages in a public channel, a private channel, and a direct message, and who never consented to private-content sharing. Run an export scoped to that custodian. Confirm all three sources are present, check the manifest, and load the bundle into a clean organization to confirm the conversation appears as it did.

**Acceptance Scenarios**:

1. **Given** custodians and no channel filter, **When** the operator runs an export, **Then** the bundle contains every message the custodians sent or received in public channels, private channels, and direct messages within the date range.
2. **Given** a custodian who never consented to sharing private content, **When** an export includes that custodian, **Then** their private channel and direct message content is included.
3. **Given** a date range, **When** the export runs, **Then** messages dated on the first and last day of the range are included, messages outside the range are excluded, and the range is interpreted in UTC.
4. **Given** a channel set, **When** the export runs, **Then** channel messages are limited to the named channels, and direct messages of the custodians remain in scope. The manifest states this.
5. **Given** a message that was edited, reacted to, or has attachments, **When** the export runs, **Then** the bundle contains the message's edit history, reactions, and attachments.
6. **Given** a completed export, **When** a reviewer loads the bundle into a clean organization, **Then** the messages, senders, timestamps, edits, reactions, attachments, and custodian user records appear as they did in production.
7. **Given** a completed export, **When** the operator views its manifest, **Then** the manifest lists, for each custodian and each channel, the message counts, the scope applied, and a fingerprint of the bundle contents that a reviewer can use to verify the bundle has not changed.
8. **Given** a custodian who has no in-scope messages, **When** the export runs, **Then** the export completes and the manifest states zero messages for that custodian. It does not omit the custodian.
9. **Given** an export that cannot be completed for any reason, **When** it fails, **Then** the job is marked failed or partial with the reason recorded, and no bundle is presented as complete.
10. **Given** a large scope, **When** the export runs, **Then** it proceeds in the background without timing out and the operator can see its progress and state.

---

### User Story 4 - Audit trail for every compliance action (Priority: P1)

An external auditor months later reviews what was held, exported, delivered, downloaded, and deleted, by whom, and within what scope. Every compliance action produces an audit record that compliance operators, owners, and administrators cannot edit or delete through the product, and the auditor can retrieve and export the trail.

**Why this priority**: The audit trail is the artifact an external auditor relies on. Without it, holds and exports cannot be defended in a regulatory review.

**Independent Test**: Perform one of each action (place hold, release hold, create export, deliver export, download bundle, delete bundle). Retrieve the audit trail as an auditor and confirm each action appears with the actor, matter, scope, destination where applicable, and time. Attempt to edit or delete a record and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** a hold is placed or released, **When** the action completes, **Then** an audit record exists with the acting operator, matter identifier, custodians affected, and time.
2. **Given** an export is created, **When** the job is accepted, **Then** an audit record exists with the acting operator, matter identifier, scope (custodians, date range, channels), delivery destination if any, and time.
3. **Given** an export is delivered or delivery fails, **When** the final delivery outcome is known, **Then** an audit record exists with the destination, the outcome, and time.
4. **Given** a bundle is downloaded, **When** the download is issued, **Then** an audit record exists with the requester, the job, and time.
5. **Given** a bundle is deleted, **When** the deletion completes, **Then** an audit record exists with the actor, the job, and time, and the job's history remains visible.
6. **Given** any audit record, **When** any user attempts to change or delete it through the product, **Then** the attempt is refused.
7. **Given** an auditor, **When** they request the compliance audit trail for a date range, **Then** they receive all compliance records in that range in an exportable form.
8. **Given** a compliance operator whose role is later revoked, or a custodian who is later deleted from the organization, **When** the auditor reviews the trail, **Then** the earlier records remain.

---

### User Story 5 - Deliver exports to the customer's destination, once or on a schedule (Priority: P2)

A compliance operator configures delivery so that, when an export completes, the bundle or a notice is sent to a destination the customer controls. Two destination types are supported: an HTTPS webhook that receives a completion notice with a fetch link, and an S3-compatible object store, including self-hosted stores on the customer's own premises, reached at a customer-specified endpoint. Operators can run an export once or on a recurring schedule, such as weekly incremental exports for an ongoing matter.

**Why this priority**: Delivery removes manual tarball downloads and is what regulated customers need for their review platforms. It depends on exports (P1) existing first.

**Independent Test**: Configure an S3-compatible destination pointing at a test object store and a webhook pointing at a test HTTPS receiver. Run an export with each. Confirm the bundle arrives in the bucket, the webhook receives its notice, and both outcomes are recorded. Then set up a weekly schedule and confirm the second run covers only the period since the first successful run.

**Acceptance Scenarios**:

1. **Given** an S3-compatible destination with endpoint, region, and credentials, **When** an export completes, **Then** the bundle is uploaded to the customer's bucket and the job shows the delivery as successful.
2. **Given** a self-hosted object store reachable at a customer-specified endpoint, **When** delivery runs, **Then** delivery succeeds without the bundle passing through any third-party cloud service.
3. **Given** a webhook destination, **When** an export completes, **Then** the receiver gets a completion notice that identifies the job and includes a fetch link to the bundle.
4. **Given** a delivery attempt fails, **When** the failure is transient, **Then** delivery is retried with increasing waiting periods until it succeeds or the retry limit is reached.
5. **Given** delivery has failed after all retries, **When** an operator views the job, **Then** the job shows delivery failed with the reason, and the bundle remains available until it expires.
6. **Given** a scheduled export, **When** each run completes successfully, **Then** the next run covers only messages after the period covered by the last successful run, and that boundary is stated in the manifest.
7. **Given** delivery configuration with credentials, **When** an operator views or edits the configuration later, **Then** the stored credentials are never shown again in full.
8. **Given** a destination URL or endpoint that is not an encrypted (HTTPS) address, **When** an operator saves it, **Then** saving is refused.

---

### User Story 6 - Automate compliance workflows with a scoped token (Priority: P3)

A compliance operator mints a long-lived token with only the compliance export scope, so that a customer's SIEM or governance platform can run holds, exports, and downloads without a person signing in. Routine automated polling must not flood the compliance audit views that auditors rely on.

**Why this priority**: Important for customers with automated governance tooling, but the feature is usable by people without it.

**Independent Test**: Mint a compliance-export token, use it to create and check an export, and confirm it cannot perform any administrative action. Confirm its routine session activity does not appear in default session and audit listings, while every compliance action it performs still appears in the audit trail.

**Acceptance Scenarios**:

1. **Given** a compliance operator, **When** they mint a compliance-export token, **Then** the token is shown once and can perform compliance actions only.
2. **Given** a compliance-export token, **When** it attempts an administrative action such as changing realm settings or managing users, **Then** the attempt is refused.
3. **Given** a compliance-export token, **When** it is revoked by an operator or an owner, **Then** further use is refused.
4. **Given** a compliance-export token that polls the service repeatedly, **When** someone views the default session and audit listings, **Then** the token's routine activity is not shown there.
5. **Given** the same token's compliance actions, **When** an auditor retrieves the full compliance audit trail, **Then** every compliance action the token performed is included.

---

### Edge Cases

- A custodian is deleted from the organization while under an active hold: the hold and all content it preserves remain, stay exportable, and remain in the audit trail until the hold is released.
- A custodian's content was removed before the hold was placed: the hold does not restore it, and the export manifest must not claim it was included.
- A hold is released while an export that includes the custodian is still running: the running export completes for the scope it was created with and records the hold state at its start.
- An export job is deleted while a hold on the same custodians is active: the hold is unaffected, and the deletion is audited.
- A bundle expires before it is delivered or downloaded: the job shows expired, and a new export must be run to obtain the content. Expiry is never silent.
- A custodian has messages both inside and outside the date range, or in channels excluded by the channel set: only in-scope content is included, and the manifest lists the scope so omissions are explainable.
- A message is deleted by its sender after the export started: the export reflects the state at the time it captured the message, and the manifest records the export's start time.
- A member is a custodian in several holds with overlapping date ranges: each hold and each export is independent; releasing one does not change another.
- An operator enters a destination that cannot be reached or rejects credentials: the job records delivery failure and does not mark the export delivered.
- The compliance feature is switched off while a delivery is scheduled: scheduled runs stop, and the schedule is preserved for when the feature is switched back on.

## Requirements *(mandatory)*

### Functional Requirements

**Compliance role and access**

- **FR-001**: The system MUST provide a realm permission group named "compliance operators" (internal name `can_manage_compliance_group`) that is empty by default and can be changed only by realm owners.
- **FR-002**: Members of the compliance operator group MUST be able to use all compliance surfaces: legal holds, compliance exports, delivery configuration, and the compliance audit trail.
- **FR-003**: Compliance operators MUST NOT gain administrator or owner privileges by virtue of the group, and MUST be refused any action to change realm settings, manage users, or manage channels.
- **FR-004**: Realm owners and administrators MUST NOT gain access to compliance surfaces by virtue of their role alone. They can use compliance surfaces only if they are also in the compliance operator group.
- **FR-005**: Revoking group membership MUST take effect for all subsequent requests.
- **FR-006**: The compliance feature MUST be controlled by a server-level switch. When the switch is off, compliance surfaces MUST be unavailable to all users, and no existing hold, export, delivery configuration, or audit record may be removed.

**Legal holds**

- **FR-007**: A legal hold MUST name a matter identifier and one or more custodians, and MUST record the acting operator and the time it was placed.
- **FR-008**: While a custodian is under at least one active hold, all messages in which the custodian participates, in public channels, private channels, and direct messages, MUST be preserved against user deletion and against retention-policy expiry.
- **FR-009**: Preservation under a hold MUST NOT change how the custodian's everyday view of messages behaves.
- **FR-010**: Holds MUST NOT be visible to the custodian. Holds MUST be visible only to compliance operators, and owners and administrators MUST NOT see or release holds unless they are also compliance operators.

- **FR-011**: A hold MUST be released explicitly by a compliance operator. Holds MUST NOT expire automatically.
- **FR-012**: A custodian MAY be under several holds at once. Content remains preserved until every hold covering it has been released.
- **FR-013**: When a hold is released, normal retention and deletion rules MUST apply again to content that is no longer under any hold.
- **FR-014**: Deleting a custodian's account from the organization MUST NOT release or remove any hold or any content preserved by it.

**Export scope and completeness**

- **FR-015**: A compliance export MUST be defined by one or more custodians, an optional date range, and an optional set of channels.
- **FR-016**: When no channel set is given, the export MUST include every public channel, private channel, and direct message in which a custodian participated.
- **FR-017**: When a channel set is given, channel messages MUST be limited to the named channels. Direct messages in which a custodian participated MUST remain in scope. The manifest MUST state this.
- **FR-018**: Exports MUST NOT be limited by whether a custodian consented to sharing private channel or direct message content.
- **FR-019**: Date range boundaries MUST be inclusive and interpreted in UTC. An export with no date range MUST include all in-scope content regardless of date.
- **FR-020**: Each exported message MUST include its content, sender, recipients or channel, timestamps, edit history, reactions, and attachments.
- **FR-021**: Each export MUST include the user records and related configuration of each custodian.
- **FR-022**: The export bundle MUST be loadable into a clean Zulip organization so that reviewers see conversations as they appeared in production.
- **FR-023**: Each export MUST include a manifest that states the scope applied, the export's start time, per-custodian and per-channel message counts, and a fingerprint of the bundle contents.
- **FR-024**: An export MUST NEVER be reported as complete if any in-scope content could not be captured. Such an export MUST be marked failed or partial, with the reason recorded.
- **FR-025**: A custodian with no in-scope content MUST still appear in the manifest, with a zero count.
- **FR-026**: Large exports MUST run in the background, proceed without a request timing out, and expose their progress and state to operators.

**Export jobs and bundles**

- **FR-027**: Operators MUST be able to create an export job, list export jobs for their organization, view a job's status and manifest, and delete a job together with its bundle.
- **FR-028**: Every access to a job or bundle MUST be authorized on each request. Knowledge of a job identifier MUST NOT grant access. Job identifiers are not secret.
- **FR-029**: Operators MUST be able to request a download of a bundle. The download link MUST be valid for a short period (default 15 minutes) and MUST be issued only to compliance operators.
- **FR-030**: Bundles MUST be stored encrypted at rest.
- **FR-031**: Bundles MUST expire after a server-configurable period (default 30 days). Delivery to a customer destination does not extend this period. An expired bundle MUST be shown as expired and MUST NOT be silently replaced.

**Delivery**

- **FR-032**: An export MAY be delivered to a customer-specified destination of one of two types: an HTTPS webhook, or an S3-compatible object store, including self-hosted stores reachable at a customer-specified endpoint.
- **FR-033**: For a webhook, the system MUST send a completion notice identifying the job and including a fetch link to the bundle. The fetch link MUST follow the authorization rules of FR-028 and FR-029.
- **FR-034**: For an S3-compatible destination, the customer MUST supply the endpoint, region, and credentials. The system MUST upload the bundle to the customer's bucket.
- **FR-035**: Destination endpoints and webhook URLs MUST use encrypted HTTPS. Saving a destination that does not use HTTPS MUST be refused.
- **FR-036**: Stored destination credentials MUST be write-only: they MUST NOT be displayed again in full after they are saved.
- **FR-037**: Failed delivery attempts MUST be retried with increasing waiting periods. After the retry limit is reached, the job MUST show delivery failed with the reason, and the bundle MUST remain available until it expires.
- **FR-038**: An export job MUST be shown as delivered only after the destination has confirmed receipt.
- **FR-039**: Operators MUST be able to schedule recurring exports, at minimum daily and weekly. Each scheduled run after the first MUST cover only the period since the last successfully completed run, and its manifest MUST state that period.
- **FR-040**: Scheduled runs MUST stop while the compliance feature is switched off, and their schedules MUST be kept for when the feature is switched back on.

**Audit trail**

- **FR-041**: Each of the following MUST produce an audit record: hold placed, hold released, export created, export completed or failed, delivery succeeded or failed, bundle download issued, bundle deleted, delivery configuration changed, scheduled run started and completed, and compliance-export token minted or revoked.
- **FR-042**: Each audit record MUST include the acting operator (or token), the matter identifier where applicable, the scope (custodians, date range, channels), the delivery destination where applicable, and the time.
- **FR-043**: Audit records MUST NOT contain stored credentials or the content of messages.
- **FR-044**: Audit records MUST NOT be editable or deletable through the product by any user, including owners and administrators.
- **FR-045**: Audit records MUST persist after the actor's role is revoked, the actor's account is deactivated or deleted, and the job or bundle is deleted.
- **FR-046**: Auditors MUST be able to retrieve the compliance audit trail for a date range and export it in a complete, machine-readable form.

**Automation tokens**

- **FR-047**: Compliance operators MUST be able to mint a token that carries only the compliance export scope. The token MUST be shown once at creation.
- **FR-048**: A compliance-export token MUST be refused any action outside the compliance export scope, including every administrative action.
- **FR-049**: Compliance operators and owners MUST be able to revoke a compliance-export token, and revocation MUST take effect for all subsequent requests.
- **FR-050**: Routine activity of compliance-export tokens MUST be omitted from the default active-session and audit listings. Each compliance action performed by such a token MUST still be recorded in the compliance audit trail under FR-041 through FR-046.

### Key Entities

- **Compliance Operator Group**: The set of members authorized for compliance surfaces. Separate from owner and administrator roles. Changed only by owners.
- **Legal Hold**: A named matter, the custodians it covers, who placed it and when, and when (if ever) it was released. A custodian can be under several holds.
- **Custodian**: A member of the organization whose messages are subject to one or more holds and whose content can be included in exports. Custodians are generally unaware of holds.
- **Export Scope**: The custodians, optional date range, and optional channel set that define a compliance export, together with how the scope was applied.
- **Export Job**: One requested export: its scope, state (for example, queued, running, completed, partial, failed, expired, delivered, delivery failed), start time, manifest, optional delivery destination, and the bundle it produced. Jobs can be scheduled to recur.
- **Export Bundle**: The encrypted, self-contained copy of exported content and its manifest, available until it expires or is deleted.
- **Delivery Destination**: A customer-owned webhook URL or S3-compatible store, with its write-only credentials and delivery history.
- **Compliance Audit Record**: An immutable record of one compliance action, with actor, matter, scope, destination, outcome, and time.
- **Compliance Export Token**: A long-lived credential limited to compliance export actions, with its scope and revocation state.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In acceptance testing, 100% of compliance actions in the test matrix (hold placed, hold released, export created, export delivered, bundle downloaded, bundle deleted) produce an audit record containing the required fields.
- **SC-002**: In acceptance testing, a custodian's messages in public channels, private channels, and direct messages are all present in an export, for 100% of custodians tested, including custodians who never consented to sharing private content.
- **SC-003**: In acceptance testing, when a bundle is loaded into a clean organization, reviewers can see the same messages, senders, timestamps, edits, reactions, and attachments as in production for 100% of sampled messages.
- **SC-004**: Zero exports are reported as complete when content in scope was not captured, across all failure-injection tests.
- **SC-005**: In acceptance testing, 100% of content from a custodian under an active hold is still available for export after the custodian deletes it and after a retention policy would otherwise expire it.
- **SC-006**: A compliance operator who is not an administrator can complete a full workflow (place hold, run scoped export, deliver it, download and delete the bundle) without being granted any administrative privilege, and every administrative action is refused for that operator in testing.
- **SC-007**: Across the first month of operation with design partners, at least three partners run scheduled compliance exports, and delivery succeeds on at least 99% of attempted deliveries.
- **SC-008**: Legal reviewers at design partners report zero "incomplete export" escalations attributable to the feature in the first quarter of use.

## Assumptions

- **Holds are confidential, and owners and administrators are not implicitly privileged.** The PRD says holds are invisible to custodians and only compliance operators can manage them. It is silent on whether owners and administrators can see holds. This spec gives them no implicit access (FR-004, FR-010), which follows the separation-of-duties goal. The realm owner who grants the role can still add themself to the group if they need access.
- **Compliance access is granted only through the compliance operator group.** Owners and administrators do not get compliance access by default. This is the most literal reading of separation of duties in the PRD (§6.1).
- **Holds do not expire automatically and are released only by an operator.** The PRD does not set a maximum duration. Holds last for the life of the matter, as §6.2 states.
- **Custodian deletion does not release holds (resolves the open question in PRD §11).** When a custodian leaves or is deleted while under hold, the hold and its preserved content remain and stay exportable. This is the choice that avoids spoliation risk.
- **Custodians are not notified, including after a matter closes (resolves PRD §11).** Legal advice in the PRD is that custodians generally should not be notified. No notification feature is in scope.
- **Content removed before a hold is placed is not recovered.** A hold preserves content from the moment it is placed. Content already deleted or expired beyond recovery before that point is outside its guarantee. The manifest must not claim such content was exported. Whether any deleted content remains recoverable at all is an implementation question for planning, and this spec does not depend on it.
- **Channel set does not exclude direct messages.** The PRD says the channel set is optional and defaults to all channels and DMs. This spec reads a channel set as narrowing channel content only, so direct messages of custodians stay in scope and the manifest states this. The alternative, excluding DMs whenever a channel set is given, would risk silent omission.
- **Date range boundaries are inclusive and use UTC.** Operators in other time zones should specify the range accordingly. The manifest records the boundaries used.
- **Scheduled runs are incremental after the first run.** The first run covers the full requested scope. Later runs cover only the period since the last successfully completed run. Daily and weekly cadences are sufficient for v1.
- **Delivered bundles still expire on the same schedule.** The PRD says bundles expire "unless delivered". This spec reads that as delivery not extending retention, so the customer's destination is the system of record. Operators who need longer Zulip-side retention can rely on their own destination.
- **Download links last 15 minutes.** The PRD says "short-lived" without a number. 15 minutes is a reasonable default.
- **Destinations must use HTTPS.** Self-hosted object stores on customer premises are supported, provided they are served over encrypted transport. Plaintext destinations are refused (FR-035).
- **Compliance-export token activity is hidden from default listings but not from the audit trail (resolves a tension in PRD §6.6 and §7).** The PRD asks for token activity to be excluded from the session and audit listings, but also requires every compliance action to be in the audit trail, and auditors rely on the trail. This spec keeps all compliance records in the audit trail (FR-050) and only omits routine token activity from default listing views.
- **Compliance records are not subject to the feature's own bundle expiry.** Audit records are kept for at least as long as the realm's audit records are kept, and never shorter than the matter they relate to. The exact retention period is a planning decision.
- **The server-level switch is named `COMPLIANCE_EXPORT_ENABLED`**, as the PRD specifies, and the permission group is named as in PRD §6.1.
- **Scope is Zulip Cloud and self-hosted organizations.** Cross-organization discovery, in-product review or redaction, and changes to end-user deletion behavior are out of scope (PRD §3, non-goals).
- **Dependencies:** the existing realm data export and its serialization paths are the basis for exported content, filtered by custodian and date range. Permission-group, audit-logging, background-work, and scheduling capabilities already in the product are reused. Planning will confirm these dependencies.
- **Reliance on existing consent and export features:** the owner portability export and its consent gating are unchanged by this feature.
- **Design partners are the first users.** Zulip Cloud is the first rollout target, followed by self-hosted organizations in Zulip Server 15.0.
