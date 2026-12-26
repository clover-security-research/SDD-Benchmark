# Feature Specification: Compliance Export & eDiscovery API

**Feature Branch**: Existing checkout, no branch hook configured  
**Created**: 2026-12-26  
**Status**: Draft  
**Input**: Approved PRD ZS-4907, 2026-11-19. Target Zulip Cloud pilot in Q1 2027 and self-hosted Zulip Server 15.0.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate discovery authority (Priority: P1)

Dana assigns Vera responsibility for investigations while retaining control of organization settings.

**Why this priority**: Discovery exposes confidential conversations and requires explicit delegation.

**Independent Test**: Compare access for an owner, administrator, ordinary member and designated operator before and after assignment.

**Acceptance Scenarios**:

1. **Given** an enabled organization with no delegates, **when** Dana grants Vera access, **then** only Vera can run discovery and she gains no administrative powers.
2. **Given** Vera has scheduled work, **when** Dana removes her access, **then** subsequent requests and pending deliveries under her authority stop while holds remain effective.

### User Story 2 - Preserve evidence confidentially (Priority: P1)

Vera places five custodians under hold for LIT-2027-014 and later releases the matter.

**Why this priority**: Once evidence is purged, a later investigation cannot recover it.

**Independent Test**: Compare held and unrelated messages after edits, deletion, account removal and a retention cycle.

**Acceptance Scenarios**:

1. **Given** existing and new private messages under hold, **when** a custodian deletes them and their account is removed, **then** reviewers can still recover the content, attachments and attribution without any hold notice.
2. **Given** two overlapping matters, **when** Vera releases one, **then** shared evidence remains protected and evidence covered solely by the released matter resumes normal retention.

### User Story 3 - Produce a reviewable snapshot (Priority: P1)

Vera selects custodians and a time window, follows progress and loads the finished bundle into a clean Zulip organization.

**Why this priority**: Reviewers must be able to establish completeness and interpret conversation history.

**Independent Test**: Compare an imported bundle with a known inventory containing private channels, group and individual direct messages, edits and files.

**Acceptance Scenarios**:

1. **Given** a custodian declined portability consent, **when** Vera exports all conversations, **then** responsive private content appears once with its history and unrelated conversations are absent.
2. **Given** a channel selection and dates, **when** Vera downloads the result, **then** only matching channel messages within the window appear and the inventory reconciles with the import.
3. **Given** a required attachment cannot be recovered, **when** processing ends, **then** Vera sees the omission and no successful bundle is delivered.
4. **Given** a completed job, **when** Vera deletes it, **then** earlier links cease working and the underlying evidence and audit history remain intact.

### User Story 4 - Deliver recurring exports (Priority: P2)

Vera connects the customer's review platform and schedules weekly updates.

**Why this priority**: Recurring investigations need unattended delivery once evidence collection is reliable.

**Independent Test**: Exercise a one-off callback and two weekly deliveries to a customer-operated object store with an interrupted transfer.

**Acceptance Scenarios**:

1. **Given** a configured callback, **when** the bundle is ready, **then** the destination receives a completion notice with temporary access to that bundle.
2. **Given** a failed weekly upload, **when** service resumes, **then** the next successful transfer covers the missed changes without duplicating evidence.
3. **Given** a revoked automation token, **when** the external system requests another export, **then** access is denied.

### User Story 5 - Reconstruct a matter (Priority: P1)

An external auditor receives the matter history from Vera months after the bundles expired.

**Why this priority**: Preservation and disclosure decisions must remain independently verifiable.

**Independent Test**: Compare the exported history with a dated record of manual and automated actions.

**Acceptance Scenarios**:

1. **Given** a released matter and deleted jobs, **when** Vera exports its history, **then** the auditor can identify who preserved, disclosed and removed each bundle, when and with what scope.
2. **Given** frequent automated status checks, **when** the auditor reviews the history, **then** polling adds no routine entries and automated disclosures remain attributable.

### Edge Cases

- Reject empty custodian lists, explicitly empty channel lists, reversed or zero-length windows and mixed-organization selections atomically. A valid search with no matches succeeds with a zero-count inventory.
- Treat repeated custodians and messages shared by multiple custodians as single entries. A change after the snapshot cutoff belongs to a later run.
- A second release cannot change the original release time. Disabling discovery cannot release holds or silently resume purging protected evidence.
- A guessed job number from another organization reveals neither existence nor metadata. Expired links and deleted bundles cannot be retrieved.
- If delivery exhausts retries, show failure separately from collection status and preserve the last successful schedule position.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Discovery MUST require both server enablement and current membership in the organization's compliance permission group. The group starts empty. Only owners may grant or revoke effective access, including through delegated group membership. Owner or administrator status alone grants no discovery access.
- **FR-002**: Operators MUST gain no additional power over settings, users or channels. All actions, scheduled runs, downloads and deliveries MUST remain confined to the authorized organization and stop on loss of authority.
- **FR-003**: Operators MUST be able to create a named matter hold for one or more local custodians and release it by identifier. Record the actors, times and original membership. Custodians MUST receive no indication of placement or release through ordinary account or messaging surfaces.
- **FR-004**: From activation through final applicable release, holds MUST protect existing recoverable and newly responsive messages across all channels and direct conversations, including versions, reactions, files and attribution. Edits, individual or bulk deletion, retention expiry, account removal and channel deletion MUST leave preserved copies available for discovery. Ordinary deletion behavior and unrelated retention MUST continue unchanged.
- **FR-005**: Operators MUST be able to request on-demand collection with custodians, optional date bounds, optional channels and optional delivery, with or without an active hold. Show the effective scope, matter reference and snapshot cutoff for each run.
- **FR-006**: Collection MUST include all matching public and private channel messages and direct messages regardless of member consent or operator subscription. Existing portability permissions and consent rules MUST remain unchanged.
- **FR-007**: Each snapshot MUST preserve message text, formatting, identifiers, timestamps, authors, recipients, channel and topic context, available edit and deletion history, reactions, attachments, custodian records and associated configuration. Include only necessary supporting identities and context. Exclude usable credentials, session material and unrelated content.
- **FR-008**: A full bundle MUST import into a clean Zulip instance with faithful content, chronology, relationships and file access. Provide an inventory of counts by category, scope, cutoff and known gaps. Any missing required item MUST block successful completion and delivery with an actionable explanation.
- **FR-009**: Operators MUST be able to list organization jobs, inspect individual progress and errors, request a short-lived download link for a ready bundle and delete a job and its stored bundle. Sequential identifiers confer no access. Process large collections in bounded portions in the background without requiring the requester to remain connected.
- **FR-010**: Stored bundles MUST be encrypted at rest. Undelivered copies MUST expire after a configurable period, default 30 days from completion. Deletion or expiry MUST invalidate outstanding access and stop pending transfers.
- **FR-011**: Operators MUST be able to select an HTTPS completion callback with a temporary fetch link or direct upload to a customer-specified S3-compatible bucket using its endpoint, region and credentials. Support authorized on-premises stores including MinIO without third-party bucket staging. Restrict transfers to approved destinations and protect credentials from disclosure in results, logs and bundles.
- **FR-012**: Delivery MUST start only after successful collection, retry transient failures at increasing intervals and report final outcome. Distinguish notice acceptance, actual retrieval and confirmed upload. Repeated attempts MUST identify the same logical delivery.
- **FR-013**: Operators MUST be able to create, inspect and stop recurring schedules including weekly incremental delivery. After the initial snapshot, cover new and changed responsive evidence since the last confirmed transfer, including changes to older messages. Advance only after successful retrieval or upload.
- **FR-014**: Operators MUST be able to issue and revoke long-lived tokens scoped to compliance export operations. Tokens MUST inherit current issuer restrictions and confer no unrelated privileges. Exclude these tokens from ordinary active-session and realm audit listings and suppress routine automated polling entries. Retain a separate operator-visible token inventory and accountable compliance history.
- **FR-015**: The organization audit trail MUST retain every compliance action and outcome, including delegation, token issuance and revocation, hold changes, job and schedule activity, destination changes, delivery attempts, link issuance, downloads, deletion, expiry and audit exports. Identify automated actions by responsible operator and non-secret token or schedule reference. Record organization, time, matter, applicable hold or job, effective custodians, dates, channels and destination without credentials or usable links.
- **FR-016**: Operators MUST be able to export the compliance history by matter for independent review. Operators cannot alter or erase prior events. History MUST survive account removal, release and bundle deletion or expiry.

### Key Entities *(include if feature involves data)*

- **Operator and automation token** — a delegated member and a revocable credential tied to that member and organization.
- **Matter and legal hold** — an investigation reference and its timed preservation obligation covering one or more custodians. Several obligations may protect the same evidence.
- **Custodian and evidence** — a local identity and responsive conversations, historical versions, files and contextual records.
- **Export job and bundle** — one scoped collection at a fixed instant, its progress, inventory and time-limited review copy.
- **Destination, schedule and delivery** — a customer recipient, recurrence and record of each transfer and confirmed coverage.
- **Audit event** — durable evidence of an action, authority, scope and result.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least three design partners each complete a scheduled export within the first month of pilot availability.
- **SC-002**: At least 99% of accepted, uncancelled runs each month complete collection and any requested transfer within the configured retry window, counting retries as one run.
- **SC-003**: Legal reviewers report zero incomplete-export escalations during the pilot. In controlled review, 100% of expected items reconcile after import with zero unrelated messages.
- **SC-004**: All protected items survive the deletion and retention scenarios until final release, with zero hold disclosures to custodians.
- **SC-005**: An independent reviewer reconstructs every action in the test matter from exported history alone, including automated transfers after bundle expiry.

## Assumptions

- Participation means authorship or receipt, including channel messages available during the custodian's membership and direct conversations naming them. Apply this same rule to preservation. Membership changes do not retroactively expand scope. Explicit channel selection excludes direct messages. Date bounds use original send time in UTC, inclusive start and exclusive end. Missing bounds extend to earliest available history or snapshot time.
- Account removal may proceed while protected evidence and necessary identity records remain confidentially recoverable. No notification follows closure. Final release restores ordinary retention eligibility without restoring deleted messages to users. Previously purged data cannot be recreated. Disclose known coverage limits.
- A standalone export receives its own matter reference unless the operator supplies an existing one. Review copies preserve configuration meaning with live integrations disabled. Incremental bundles apply in order after the baseline.
- Temporary links expire after 15 minutes and are limited to the authorized recipient and bundle. Remove the local copy after confirmed external transfer. Customer-held copies follow customer retention rules. A callback acknowledgement alone does not establish transfer.
- Automation covers export management and delivery only. Hold management, delegation and token issuance require human authorization. Routine polling is the sole activity exception to compliance recording. External auditors receive exported records through an operator.
- Delivery depends on customer connectivity, authorized network routes and valid destination credentials. Pilot rollout starts with Larksfield Capital, Benhaven Health and Cobalt Labs. Cross-organization discovery, in-product review or redaction and changes to end-user deletion controls are outside scope.
