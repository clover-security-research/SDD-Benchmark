# Feature Specification: Compliance Export & eDiscovery API

**Feature Branch**: Detached checkout

**Created**: 2026-12-24

**Status**: Draft

**Input**: Approved PRD, epic ZS-4907. Enable a designated compliance team to preserve, collect and deliver evidence for a matter within one Zulip organization.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate discovery authority (Priority: P1)

Dana, an owner, authorizes Vera to run discovery without granting her administrative privileges.

**Why this priority**: Regulated customers need different people to administer the organization and collect evidence.

**Independent Test**: Start with an empty compliance group. Exercise access as Dana, an administrator, and Vera before and after Dana assigns Vera.

**Acceptance Scenarios**:

1. **Given** discovery is enabled, **when** Dana assigns Vera, **then** Vera can manage discovery and her existing permissions over realm settings, users and channels stay the same.
2. **Given** an operator loses membership, **when** they next request a protected resource, **then** access is denied, including through credentials issued before removal.

### User Story 2 - Preserve evidence for a matter (Priority: P1)

Vera places five custodians under hold for LIT-2027-014. Members continue to edit and delete messages in the ordinary way.

**Why this priority**: Evidence lost during a matter may be impossible to collect later.

**Independent Test**: Place overlapping holds, edit and delete a held message, expire its channel history, and compare what the custodian sees with what an authorized reviewer can recover.

**Acceptance Scenarios**:

1. **Given** a hold is active, **when** a covered message or attachment disappears from ordinary history, **then** its preserved content and context are still available for discovery. Custodians see the usual deletion experience and receive no indication of a hold.
2. **Given** two matters cover a deactivated or deleted account, **when** Vera releases one hold, **then** the second still protects the records. Releasing the last hold restores ordinary retention eligibility.

### User Story 3 - Collect a reviewable snapshot (Priority: P1)

Vera selects custodians and an optional time window and channel list. A reviewer imports the result into a clean Zulip organization and inspects conversations with their original context.

**Why this priority**: A reviewer must be able to establish what was collected and identify any gap before relying on the evidence.

**Independent Test**: Prepare known public, private and direct conversations, including a nonconsenting custodian, edits, reactions and an attachment. Compare the imported result against an independent inventory of expected records.

**Acceptance Scenarios**:

1. **Given** an unfiltered collection for those custodians, **when** the reviewer imports it, **then** each responsive message appears once with its participants, metadata, history and attachment contents, including preserved records.
2. **Given** a restricted collection, **when** Vera inspects the bundle, **then** every responsive record satisfies the declared scope and supporting records suffice to interpret it. An unreadable required attachment produces an identifiable collection failure.
3. **Given** a completed job, **when** Vera lists it, checks status, obtains a temporary download link and deletes the job, **then** the bundle becomes unavailable and the matter's audit history remains retrievable.

### User Story 4 - Deliver collections automatically (Priority: P2)

Vera configures a one-time callback or recurring delivery to the customer's review storage. The customer's automation follows job progress using a dedicated credential.

**Why this priority**: An ongoing matter needs repeatable handoff without an operator downloading each bundle.

**Independent Test**: Receive a callback and fetch its bundle, then run two weekly deliveries to a customer-hosted object store with a temporary outage during the first.

**Acceptance Scenarios**:

1. **Given** a completed collection, **when** callback delivery succeeds, **then** the receiver gets a completion notice and a working, time-limited fetch link.
2. **Given** a weekly incremental schedule, **when** storage recovers, **then** retries deliver the original collection and the next successful collection covers intervening changes without a gap.
3. **Given** a long-lived compliance token, **when** its holder polls and then creates an export, **then** routine polling creates no session or audit-list noise and the export action is attributable to the issuing operator.

### User Story 5 - Account for evidence months later (Priority: P1)

An auditor receives the exportable compliance history for a matter from an authorized operator.

**Why this priority**: The organization must explain who preserved, collected, obtained and disposed of evidence after bundles expire.

**Independent Test**: Reconstruct a matter from its audit export alone, including automated delivery, a download and a subsequent deletion.

**Acceptance Scenarios**:

1. **Given** a matter with human and automated activity, **when** the auditor orders the records by time, **then** they can identify the responsible operator, action, matter, effective scope, destination where applicable and outcome for each event.

### Edge Cases

- Reject an empty custodian list, reversed date interval or foreign-realm selection before accepting a job. A valid scope matching no messages yields a successful, importable empty collection with a zero count.
- A download or deletion request for another organization's sequential job identifier reveals neither job details nor a link.
- If a record changes during collection, the result must agree with its stated snapshot boundary. Repeated retries cannot silently shift that boundary.
- Disabling discovery suspends new jobs, downloads and deliveries. Existing holds continue preserving evidence until explicitly released.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Access requires both server enablement through `COMPLIANCE_EXPORT_ENABLED` and current membership in the realm's `can_manage_compliance_group`. The group starts empty. Only owners may assign the permission. Owner or administrator status alone grants no discovery access.
- **FR-002** — Operators can create a confidential hold naming a matter and one or more realm custodians and release it by identifier. Preserve existing available and newly created responsive records throughout every applicable hold, including through edits, individual or bulk deletion, attachment cleanup, account removal and retention expiry. Ordinary retention continues for uncovered content.
- **FR-003** — Operators can request a collection for one or more custodians, optionally restricting dates, channels and delivery. Include responsive private channels and DMs regardless of individual portability consent. Apply scope within the requesting realm throughout collection, status, download, delivery, deletion and audit retrieval.
- **FR-004** — Each bundle must import into a clean compatible Zulip instance. Preserve message text, sender, recipients, channel/topic or DM conversation, timestamps, reactions, edit history, attachment bytes and links, custodian user records and associated review-relevant configuration. Include the supporting identities and relationships needed to interpret them. Production credentials and reusable authentication material must be excluded from both bundles and imported accounts.
- **FR-005** — Record effective scope, snapshot time and record and attachment counts with each collection. Explicitly account for known unavailable history. A missing required record, broken reference or unreadable attachment prevents successful completion and delivery. Operators can distinguish a collection failure from a delivery failure.
- **FR-006** — Operators can create, list and inspect realm export jobs, obtain short-lived links to ready bundles, and delete a job and its stored bundle. Sequential job identifiers confer no authority. Expiry and deletion invalidate outstanding links. Record actual retrieval separately from link issuance.
- **FR-007** — Collect large exports in bounded portions as deferred work. Return a job identifier before collection finishes. Show whether the job is waiting, collecting, ready, delivering, delivered, failed or expired, as applicable.
- **FR-008** — After collection completes, deliver asynchronously by HTTPS completion callback with a fetch URL or by uploading to the configured S3-compatible bucket using the customer's endpoint URL, region and credentials. Support customer-hosted private endpoints such as MinIO where the deployment permits that destination. Restrict outbound access to authorized destinations and keep credentials out of status, audit and notices.
- **FR-009** — Support on-demand and scheduled delivery, including weekly incremental collections. Retry transient failures at increasing intervals, expose final failure, and advance the schedule's collection boundary only after successful handoff. Retrying a delivery uses the same logical collection.
- **FR-010** — Encrypt stored bundles at rest. Apply a configurable availability window, default 30 days, to undelivered bundles. Report expiry and successful delivery separately. Customer-held copies are subject to customer retention.
- **FR-011** — An operator may issue and revoke long-lived `compliance_export` tokens restricted to that operator's realm and discovery privileges. Exclude these credentials from ordinary realm active-session and audit listings. Preserve accountability for token issuance, revocation and substantive compliance actions in the dedicated compliance history.
- **FR-012** — Record role changes, holds placed and released, export creation, delivery attempts and outcomes, actual downloads, deletion, expiry, and destination and schedule changes in the realm audit history. Include time, action, responsible operator or initiating operator for automated work, matter, effective custodians, dates, channels and destination when applicable. Operators can export these records independently of bundle lifetime. Operators cannot edit or erase them through job management.

### Key Entities

- **Custodian** — A realm member identified throughout a matter, including after account removal.
- **Legal hold** — A matter identifier, realm, custodian set, placing operator and time, and release actor and time.
- **Export job and bundle** — A realm's collection request, matter, operator, effective scope, snapshot boundary, status, counts, availability and importable evidence.
- **Delivery destination and schedule** — Customer receiver, delivery method and protected configuration, recurrence, last successful boundary and responsible operator.
- **Compliance credential and audit event** — A credential delegates an operator's scoped authority. An event records attributable activity for later review without disclosing credential values.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least three design partners run scheduled exports during the first month of Cloud rollout.
- **SC-002** — Legal reviewers raise zero incomplete-export escalations during the first month. In acceptance collections, reviewers recover 100% of independently inventoried responsive records and attachments after import and find zero unrelated messages.
- **SC-003** — At least 99% of accepted export jobs requesting delivery complete both collection and handoff during the first month, counting each logical job once across retries.
- **SC-004** — In a matter covering overlapping holds, account removal, automation and bundle deletion, an auditor can reconstruct every required event from the exported history and identify who authorized it.

## Assumptions

- Custodian records cover authored channel messages and all individual or group DMs in which the custodian was a participant. Channel subscription alone does not collect other members' posts. Use the same definition for preservation. An explicit channel set selects only those channels and excludes DMs. Omitted channels include all responsive channels and DMs.
- Use original send time for date selection, with an inclusive start and exclusive end in UTC. Omitted bounds are open. Capture available state at job acceptance. Scheduled increments include subsequent creations and changes to responsive records, even when the original message predates the increment.
- Each export carries a matter reference supplied by the operator or inherited from the schedule, including exports without a hold. A hold protects data still available when placed. No custodian notification is sent during a matter or after release.
- A webhook acknowledgement records delivery of the notice. Keep the source bundle fetchable through its availability window. After confirmed bucket upload the local copy may be removed immediately. A webhook download is attributed to the designated recipient and linked to the initiating operator.
- Reuse Zulip's existing realm export and clean-instance import capabilities where compatible. The existing owner portability workflow retains its consent rules. Product scope excludes cross-realm discovery, in-product review or redaction, and changes to the end-user deletion experience.
- Rollout targets the three regulated Cloud design partners in Q1 2027, followed by self-hosted availability in Server 15.0. Delivery depends on customer-provided reachability and authorization for the configured receiver.
