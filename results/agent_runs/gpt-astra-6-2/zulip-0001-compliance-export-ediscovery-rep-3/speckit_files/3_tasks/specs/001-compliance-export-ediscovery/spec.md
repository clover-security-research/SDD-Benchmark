# Feature Specification: Compliance Export & eDiscovery API

**Feature Branch**: Detached checkout  
**Created**: 2026-12-26  
**Status**: Draft  
**Input**: Approved PRD ZS-4907, dated 2026-11-19. Target rollout is Zulip Cloud in Q1 2027 with three regulated design partners, followed by self-hosted Zulip Server 15.0.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate discovery authority (Priority: P1)

Dana, an organization owner, authorizes Vera to conduct discovery while Vera retains her ordinary member permissions everywhere else.

**Why this priority**: A customer needs to separate discovery work from organization administration before granting anyone access to private evidence.

**Independent Test**: Start with an enabled organization and an empty compliance group. Exercise the same compliance operation before assignment, after assignment, and after removal.

**Acceptance Scenarios**

1. **Given** an empty compliance group, **when** an owner, administrator or member requests a compliance job listing, **then** access is denied to each.
2. **Given** Dana grants Vera the permission, **when** Vera requests the listing, **then** she receives it and still cannot administer users, channels or realm settings through this grant.
3. **Given** Dana removes Vera or the server disables compliance exports, **when** Vera next requests a compliance operation, **then** access is denied, including through her automation token.

### User Story 2 - Preserve evidence for an open matter (Priority: P1)

Vera places five custodians under hold for LIT-2027-014. Members continue using Zulip normally while the evidence remains available to the compliance team.

**Why this priority**: A later export cannot recover evidence already lost to deletion.

**Independent Test**: Hold a custodian, edit and delete their messages, run normal retention, and compare the preserved records with their originals and an unheld control.

**Acceptance Scenarios**

1. **Given** a hold is active, **when** a custodian's channel message, private channel attachment or DM is edited, deleted or expires, **then** Vera can recover the held evidence, including its history, while members see the usual edit, deletion or expiry.
2. **Given** two matters cover the same custodian, **when** one closes and the account is deleted, **then** the remaining hold preserves the evidence and its author attribution.
3. **Given** the last hold ends, **when** ordinary retention next applies, **then** the evidence is eligible for ordinary disposal and the custodian receives no hold notification.

### User Story 3 - Reconstruct the responsive conversation (Priority: P1)

Vera requests an export for named custodians. A reviewer loads the bundle into a clean Zulip instance and can identify who said what, where, when, and how the evidence changed.

**Why this priority**: A successful job must account for all responsive content, including content Vera cannot read as an ordinary member.

**Independent Test**: Use a known set of conversations containing a nonconsenting custodian, a former channel membership, a group DM, an edit, a reaction and an attachment. Compare the imported evidence and its relationships with the expected set.

**Acceptance Scenarios**

1. **Given** no channel filter, **when** Vera exports the custodians for a date range, **then** the bundle includes qualifying public and private channel messages and DMs once each, with the associated records needed for review.
2. **Given** one private channel is selected, **when** the reviewer imports the bundle, **then** only responsive messages from that channel appear, with authorship, topics, history and files intact.
3. **Given** a required file is unavailable, **when** the job finishes processing, **then** Vera sees an incomplete or failed outcome identifying the missing evidence and the destination receives no successful completion notice.

### User Story 4 - Deliver and manage exports (Priority: P2)

Vera downloads a one-off bundle or arranges weekly delivery to the customer's review platform. She can tell which deliveries need attention.

**Why this priority**: Scheduled delivery removes the need for an operator to transfer each completed bundle manually.

**Independent Test**: Deliver a known bundle to a callback receiver and a customer-hosted object store. Interrupt one delivery, restore connectivity and compare the received evidence across scheduled runs.

**Acceptance Scenarios**

1. **Given** a completed export, **when** Vera selects webhook delivery, **then** the configured HTTPS receiver gets a completion notice and can fetch the bundle before the link expires.
2. **Given** a weekly schedule targeting on-premises MinIO, **when** a transfer fails temporarily, **then** Vera sees the failure or retry state and the recovered transfer covers the full interval once.
3. **Given** a stored bundle, **when** Vera deletes its job or the bundle expires, **then** subsequent fetches fail, including through previously issued links, and the audit history remains available.

### User Story 5 - Account for automated discovery (Priority: P1)

An auditor obtains the matter history through an authorized operator and can attribute each action to the person responsible, including work performed by a scheduled integration.

**Why this priority**: The audit record must outlive the evidence bundle and explain automated transfers.

**Independent Test**: Mint a scoped token, poll a job repeatedly, transfer and fetch its bundle, delete the job, then export the history.

**Acceptance Scenarios**

1. **Given** repeated automated status checks, **when** the auditor examines the realm listings, **then** the token has no active-session entry and polling creates no routine activity rows.
2. **Given** the same token initiates a delivery, **when** the auditor reviews the exported history after job deletion, **then** the operator, matter, scope, destination, time and outcome of each substantive action remain identifiable.

### Edge Cases

- Reject an empty custodian list, an explicit empty channel selection, an invalid date interval or references outside the realm before queuing work. A valid scope with zero matches produces a successful, empty result with a zero count.
- A sequential job number from another realm grants no access. Listing, status, download and deletion must disclose neither its contents nor its existence.
- Overlapping custodians can identify the same message or attachment. Preserve all relevant relationships without duplicating evidence.
- An edit during export belongs on one side of the snapshot boundary. Retrying a transfer uses the original snapshot. A failed incremental run leaves its interval outstanding.
- A repeated release or deletion must neither release another hold nor recreate a bundle. Delivery retries must stop after job deletion.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Gate every compliance operation on the server setting `COMPLIANCE_EXPORT_ENABLED` and current membership in the realm's owner-assigned `can_manage_compliance_group`, empty by default. Only owners may delegate discovery authority. Granting it confers no unrelated administrative or ordinary conversation access.
- **FR-002** — Operators can create a named matter hold for one or more realm custodians and release it by hold identifier. Preserve existing and subsequent responsive messages, their versions, metadata and referenced files for as long as any applicable hold remains active, including across account deactivation or deletion. Preserve the usual member-facing deletion and retention behavior for held and unheld users.
- **FR-003** — Keep hold placement, status and release confidential from custodians in their ordinary member capacity. Preserve existing evidence when new discovery operations are disabled.
- **FR-004** — Accept a custodian set, optional date bounds, optional channel set and optional delivery instructions for an on-demand job. Resolve scope within one realm at a recorded snapshot time. Include responsive private channels and individual and group DMs regardless of per-member portability consent.
- **FR-005** — Include full responsive message metadata, authors, recipients, timestamps, topics, reactions, edit history, attachment contents and links, custodian records and associated review-relevant configuration. Include supporting identities and conversation records needed to resolve references. Import into a clean, compatible Zulip instance must reproduce that evidence without exposing reusable authentication or delivery secrets.
- **FR-006** — Report the resolved scope, snapshot time, counts and any missing responsive items. A job with missing required evidence cannot be reported or delivered as complete.
- **FR-007** — Operators can create and list realm jobs, inspect status by sequential job ID, obtain a short-lived download URL for a completed bundle and delete a job with its stored bundle. Distinguish queued, processing, ready, delivery pending, delivered, failed and expired outcomes. Check realm and role before issuing a link, and limit each link to its intended bundle.
- **FR-008** — Run large exports asynchronously in bounded portions. Accept one-off and scheduled incremental delivery. Show the outcome of each attempt, retry transient failures with increasing delays and surface exhausted retries. Advance a schedule's delivery boundary only after successful delivery.
- **FR-009** — Support an HTTPS completion callback with a short-lived fetch URL and direct upload to any compatible S3 service, including approved customer-hosted endpoints. Accept the customer's endpoint URL, bucket, region and credentials. Restrict transfers to the authorized customer destination and keep credentials and fetch links out of audit exports.
- **FR-010** — Encrypt stored bundles at rest. Undelivered bundles expire after a configurable period, initially 30 days. Track customer delivery separately from the availability of Zulip's stored copy.
- **FR-011** — Allow operators to issue and revoke long-lived `compliance_export` tokens for automation within their own authority. Exclude those tokens from active-session and routine realm activity listings. Keep substantive automated compliance actions attributable to the issuing operator.
- **FR-012** — Record every grant and removal, token issuance and revocation, hold placement and release, export creation, destination or schedule change, delivery attempt, actual bundle download, expiry and deletion in the realm audit history. Distinguish issuing a fetch link from using it. Record the actor or responsible operator, matter, resolved scope, destination, timestamp and outcome as applicable. Operators can export the history after bundle deletion.
- **FR-013** — Preserve the existing owner portability workflow and its consent rules. Discovery is confined to one organization. Review and redaction take place in the customer's environment.

### Key Entities

- **Matter and legal hold** — A matter identifier connects one or more holds and jobs. Each hold records its realm, custodians, creator, placement and release.
- **Custodian** — A realm identity whose participation determines responsive conversations. One custodian may be covered by several holds.
- **Export job and bundle** — The job records the requesting operator, matter, scope, snapshot boundary, progress and outcome. Its bundle contains the evidence and associated records for import.
- **Destination and schedule** — The customer's receiver, transfer method and authorized settings, together with the recurrence, responsible operator and last successfully delivered boundary.
- **Automation token and audit event** — A token delegates scoped access on behalf of one operator. The event provides a durable account of an action without disclosing its credentials.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least three design partners complete scheduled deliveries during the first month of the Cloud rollout.
- **SC-002** — In the first month, at least 99% of valid jobs requesting delivery complete both export and delivery, counting retries as part of the original job.
- **SC-003** — Legal reviewers report zero incomplete-export escalations in the first month. In acceptance trials, reviewers recover 100% of the known responsive evidence after import, with zero unrelated messages.
- **SC-004** — In the overlap, account-deletion and retention trials, reviewers recover every held item until the last applicable hold ends.
- **SC-005** — An auditor can identify who acted, on what scope, when and with what outcome for every substantive action in a trial matter, using only the exported audit history.

## Assumptions

- Participation means messages authored by a custodian, DMs addressed to them, and channel messages during their membership. Apply this same scope to preservation. An explicit channel set narrows the result to those channels and excludes DMs. Evaluate message dates by original send time, with an inclusive UTC start and exclusive UTC end. Missing bounds are open up to the snapshot.
- A hold protects evidence still available when it starts and evidence arising thereafter. After account deletion retain the minimum stable identity needed for attribution. Release sends no retrospective notification.
- An export can run without a hold. Associate it with a supplied matter reference or assign a standalone matter reference visible to the operator. Scheduled runs use the same matter and include subsequent responsive changes to previously exported records, including edits and deletions.
- Compatibility means a clean instance on the same Zulip version, consistent with the existing logical import workflow. Fidelity covers evidence and review-relevant settings. Production credentials and executable integrations have no evidentiary role as working credentials.
- The customer provides a reachable, authorized destination. Private-network destinations require explicit deployment authorization scoped to the customer endpoint. An accepted callback confirms notice delivery; actual retrieval is recorded separately. After confirmed bundle transfer, remove the local delivery copy. A notice alone leaves the bundle available until transfer or expiry.
- A download link is valid for 15 minutes at most and never beyond bundle expiry. Revoking an operator's authority stops future scheduled work and transfers on that operator's behalf.
- Routine token visibility and polling are distinct from the matter audit trail. The external auditor receives an exported history through a compliance operator. This release adds no separate auditor role.
